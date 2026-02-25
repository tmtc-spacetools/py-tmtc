#!/usr/bin/env python3
"""
CAN TM Receiver

Receives CAN frames embedded in TM messages over serial.
Supports flexible configuration via YAML file or CLI arguments.

Configuration Modes:
- framesync: true/false - Use FrameSynchronizer or raw pass-through
- can: true/false - Extract CAN frames or process all TM messages

Usage:
    # With config file (recommended):
    python3 can_tm_plotter.py --config config.yaml

    # With CLI arguments (backwards compatible):
    python3 can_tm_plotter.py -p protocol.yaml --port /dev/ttyUSB0
"""

import argparse
import signal
import sys
import time
import yaml
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from tmtc.interfaces.serial import SerialHandler, SerialConfig
from tmtc.core import TMTCHandler, FrameSynchronizer
from tmtc.interfaces.can import CANFrame, CANHandler


@dataclass
class ModeConfig:
    """Processing mode configuration."""
    framesync: bool = True
    can: bool = True


@dataclass
class CANConfig:
    """CAN-specific configuration."""
    rx_message_name: str = 'can_rx'
    field_mapping: Optional[Dict[str, str]] = None


@dataclass
class CANTMConfig:
    """Complete configuration for CAN TM Receiver."""
    serial: SerialConfig
    mode: ModeConfig
    protocol_file: str
    can: CANConfig

    @classmethod
    def from_yaml(cls, yaml_path: str) -> 'CANTMConfig':
        """
        Load configuration from YAML file.

        Args:
            yaml_path: Path to YAML configuration file

        Returns:
            CANTMConfig instance

        Raises:
            FileNotFoundError: If config file not found
            ValueError: If config is invalid
        """
        path = Path(yaml_path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {yaml_path}")

        with open(path, 'r') as f:
            data = yaml.safe_load(f)

        # Validate structure
        if not isinstance(data, dict):
            raise ValueError("Config must be a YAML dictionary")

        # Validate required fields
        errors = []
        if 'serial' not in data:
            errors.append("Missing required section: 'serial'")
        elif 'port' not in data['serial']:
            errors.append("Missing required field: 'serial.port'")

        if 'protocol_file' not in data:
            errors.append("Missing required field: 'protocol_file'")

        if errors:
            raise ValueError("Configuration validation failed:\n  " + "\n  ".join(errors))

        # Parse serial config
        serial_data = data.get('serial', {})
        serial_config = SerialConfig(**serial_data)

        # Parse mode config
        mode_data = data.get('mode', {})
        mode_config = ModeConfig(
            framesync=mode_data.get('framesync', True),
            can=mode_data.get('can', True)
        )

        # Parse protocol file (resolve relative paths)
        protocol_file = data.get('protocol_file')

        # Resolve relative to config file location
        if not Path(protocol_file).is_absolute():
            protocol_file = str(path.parent / protocol_file)

        # Parse CAN config
        can_data = data.get('can', {})
        can_config = CANConfig(
            rx_message_name=can_data.get('rx_message_name', 'can_rx'),
            field_mapping=can_data.get('field_mapping')
        )

        return cls(
            serial=serial_config,
            mode=mode_config,
            protocol_file=protocol_file,
            can=can_config
        )

    @classmethod
    def from_cli_args(cls, args) -> 'CANTMConfig':
        """
        Create config from command-line arguments (backwards compatibility).

        Args:
            args: Parsed command-line arguments

        Returns:
            CANTMConfig instance
        """
        serial_config = SerialConfig(
            port=args.port,
            baudrate=args.baudrate,
            buffer_size=1024 * 1024,
            auto_reconnect=True
        )

        mode_config = ModeConfig(
            framesync=True,  # Always enabled for CLI mode
            can=True         # Always enabled for CLI mode
        )

        can_config = CANConfig(
            rx_message_name=args.can_message,
            field_mapping=None
        )

        return cls(
            serial=serial_config,
            mode=mode_config,
            protocol_file=args.protocol,
            can=can_config
        )


class CANTMReceiver:
    """
    CAN TM receiver with configurable processing modes.

    Supports:
    - Frame synchronization or raw pass-through
    - CAN-specific or generic TM processing
    - Callback-based output (no internal printing)
    """

    def __init__(
        self,
        config: CANTMConfig,
        callback: Optional[Callable[[Optional[CANFrame], Dict[str, Any]], None]] = None
    ):
        """
        Initialize receiver with configuration.

        Args:
            config: Complete configuration object
            callback: Callback for processed data
                     (can_frame, decoded_fields) where can_frame may be None
        """
        self.config = config
        self.callback = callback

        # Load protocol
        protocol_path = Path(config.protocol_file)
        if not protocol_path.exists():
            raise FileNotFoundError(f"Protocol file not found: {config.protocol_file}")

        self.tmtc_handler = TMTCHandler.from_file(str(protocol_path))

        # CAN handler (only if mode.can = True)
        if config.mode.can:
            self.can_handler = CANHandler({
                'rx': config.can.rx_message_name,
                'tx': 'can_tx'  # Not used in receiver
            })
        else:
            self.can_handler = None

        # Frame synchronizer (only if mode.framesync = True)
        if config.mode.framesync:
            # Extract sync marker from protocol
            frame_config = self.tmtc_handler.protocol.frame_config
            if frame_config and frame_config.sync_patterns:
                sync_marker = frame_config.sync_patterns[0].bytes_value
            else:
                sync_marker = b'\xEB\x90'

            # Create synchronizer
            self.synchronizer = FrameSynchronizer(
                sync_marker=sync_marker,
                length_offset=0,
                length_size=2,
                length_endian='big',
                header_size=3  # length(2) + msg_id(1)
            )
        else:
            self.synchronizer = None

        # Serial handler
        self.serial_handler = SerialHandler(config.serial)

        # Raw mode buffer (only used when framesync=false)
        self.buffer = bytearray()
        self.running = False

    def _on_data(self, data: bytes):
        """Handle received serial data."""
        if self.config.mode.framesync:
            # Use FrameSynchronizer
            frames = self.synchronizer.add_data(data)
            for frame in frames:
                self._process_frame(frame)
        else:
            # Raw pass-through mode
            self.buffer.extend(data)
            self._process_raw_buffer()

    def _process_raw_buffer(self):
        """Process buffer in raw mode (no synchronization)."""
        # Try to decode whatever is in the buffer
        try:
            messages = self.tmtc_handler.decode_tm(bytes(self.buffer))
            if messages:
                # Clear buffer after successful decode
                self.buffer.clear()
                for msg in messages:
                    self._process_message(msg)
        except Exception:
            # Decode failed - keep accumulating
            # Prevent unbounded growth
            if len(self.buffer) > 10000:
                # Clear old data
                self.buffer = self.buffer[-1000:]

    def _process_frame(self, frame: bytes):
        """Process a synchronized frame."""
        try:
            messages = self.tmtc_handler.decode_tm(frame)
            for msg in messages:
                self._process_message(msg)
        except Exception:
            pass  # No printing

    def _process_message(self, msg):
        """Process a decoded TM message."""
        # Extract decoded fields (exclude internal fields)
        fields = {k: v for k, v in msg.items() if not k.startswith('_')}

        if self.config.mode.can:
            # CAN mode: only process configured CAN message
            if msg.name == self.config.can.rx_message_name:
                # Extract CAN frame
                can_frame = self.can_handler.extract_can_frame_from_tm(msg)
                if can_frame and self.callback:
                    self.callback(can_frame, fields)
        else:
            # Generic mode: process all TM messages
            if self.callback:
                self.callback(None, fields)

    def start(self) -> bool:
        """Start receiver."""
        self.serial_handler.add_data_callback(self._on_data)
        if not self.serial_handler.connect():
            return False
        self.serial_handler.start_async_read()
        self.running = True
        return True

    def stop(self):
        """Stop receiver."""
        self.running = False
        self.serial_handler.stop_async_read()
        self.serial_handler.disconnect()

    def run(self) -> bool:
        """
        Main loop.

        Returns:
            True if successful, False if connection failed
        """
        if not self.start():
            return False

        def signal_handler(sig, frame):
            self.running = False

        signal.signal(signal.SIGINT, signal_handler)

        try:
            while self.running:
                time.sleep(0.1)
        finally:
            self.stop()

        return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='CAN TM Receiver - Receive CAN frames over serial',
        epilog="""
Examples:
  # Using config file (recommended):
  python3 can_tm_plotter.py --config can_tm_config.yaml

  # Using CLI arguments (backwards compatible):
  python3 can_tm_plotter.py --protocol protocol.yaml --port /dev/ttyUSB0

  # Config file overrides CLI args if both provided
        """
    )

    # Config file argument (new, optional)
    parser.add_argument(
        '--config', '-c',
        help='Path to YAML configuration file'
    )

    # Backwards compatibility arguments (optional if config provided)
    parser.add_argument('--protocol', '-p', help='Protocol file (YAML/JSON)')
    parser.add_argument('--port', help='Serial port')
    parser.add_argument('--baudrate', '-b', type=int, default=115200)
    parser.add_argument('--can-message', default='can_rx', help='CAN RX message name')

    args = parser.parse_args()

    # Load configuration
    if args.config:
        # Config file mode (new)
        config = CANTMConfig.from_yaml(args.config)
    else:
        # CLI mode (backwards compatible)
        if not args.protocol or not args.port:
            parser.error("--protocol and --port required when not using --config")
        config = CANTMConfig.from_cli_args(args)

    # Define callback with printing (application layer)
    def print_frame(can_frame: Optional[CANFrame], fields: Dict[str, Any]):
        if can_frame:
            # CAN frame: print raw hex and ASCII
            data_hex = ' '.join(f'{b:02X}' for b in can_frame.data)
            data_ascii = ''.join(chr(b) if 32 <= b < 127 else '.' for b in can_frame.data)
            print(f"CAN 0x{can_frame.can_id:03X} [{can_frame.dlc}] {data_hex:24s} |{data_ascii}|")

            # Print decoded fields (exclude CAN-specific fields)
            parts = [f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}"
                     for k, v in fields.items() if k not in ('can_id', 'dlc', 'data')]
            if parts:
                print(f"    {' | '.join(parts)}")
        else:
            # Generic TM message
            parts = [f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}"
                     for k, v in fields.items()]
            if parts:
                print(' | '.join(parts))

    # Create and run receiver
    receiver = CANTMReceiver(config=config, callback=print_frame)

    # Print startup message (application layer)
    print(f"Receiving on {config.serial.port}... (Ctrl+C to stop)")

    success = receiver.run()

    if not success:
        print(f"Failed to connect to {config.serial.port}")
        sys.exit(1)
