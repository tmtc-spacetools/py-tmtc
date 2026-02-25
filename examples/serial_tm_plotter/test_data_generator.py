#!/usr/bin/env python3
"""
Test Data Generator for Serial TM Plotter

Generates simulated TM frames and sends them over a serial port.
Uses protocol definition and generator config JSON files.

Usage with virtual serial ports:
    # Terminal 1: Create virtual serial port pair
    socat -d -d pty,raw,echo=0 pty,raw,echo=0
    # Note the two /dev/pts/X devices created

    # Terminal 2: Run generator on one port
    python test_data_generator.py --port /dev/pts/3 --config generator_config.json

    # Terminal 3: Run plotter on the other port
    python serial_tm_plotter.py --protocol serial_tm_protocol.json --port /dev/pts/4
"""

import argparse
import json
import math
import random
import struct
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import serial
except ImportError:
    print("pyserial not installed. Install with: pip install pyserial")
    sys.exit(1)


class FieldGenerator:
    """Generates values for a single field based on configuration."""

    def __init__(self, name: str, config: Dict[str, Any], start_time: float):
        self.name = name
        self.config = config
        self.start_time = start_time
        self.counter = 0
        self.gen_type = config.get('type', 'constant')

    def generate(self) -> float:
        """Generate the next value for this field."""
        t = time.time()
        elapsed = t - self.start_time

        if self.gen_type == 'constant':
            return self.config.get('value', 0)

        elif self.gen_type == 'counter':
            value = self.counter
            modulo = self.config.get('modulo', 256)
            self.counter = (self.counter + 1) % modulo
            return value

        elif self.gen_type == 'timestamp_ms':
            return int(elapsed * 1000) & 0xFFFFFFFF

        elif self.gen_type == 'elapsed_seconds':
            return int(elapsed)

        elif self.gen_type == 'sinusoidal':
            base = self.config.get('base', 0)
            amplitude = self.config.get('amplitude', 1)
            frequency = self.config.get('frequency', 1)
            noise = self.config.get('noise_stddev', 0)
            value = base + amplitude * math.sin(t * frequency)
            if noise > 0:
                value += random.gauss(0, noise)
            return value

        elif self.gen_type == 'sinusoidal_abs':
            base = self.config.get('base', 0)
            amplitude = self.config.get('amplitude', 1)
            frequency = self.config.get('frequency', 1)
            noise = self.config.get('noise_stddev', 0)
            value = base + amplitude * abs(math.sin(t * frequency))
            if noise > 0:
                value += random.gauss(0, noise)
            return value

        elif self.gen_type == 'random_gaussian':
            mean = self.config.get('mean', 0)
            stddev = self.config.get('stddev', 1)
            return random.gauss(mean, stddev)

        elif self.gen_type == 'random_uniform':
            min_val = self.config.get('min', 0)
            max_val = self.config.get('max', 100)
            return random.uniform(min_val, max_val)

        elif self.gen_type == 'ramp':
            min_val = self.config.get('min', 0)
            max_val = self.config.get('max', 100)
            period = self.config.get('period', 10)
            phase = (elapsed % period) / period
            return min_val + (max_val - min_val) * phase

        else:
            return 0


class MessageGenerator:
    """Generates frames for a single message type."""

    def __init__(
        self,
        name: str,
        message_id: int,
        msg_config: Dict[str, Any],
        protocol_fields: List[Dict[str, Any]],
        sync_marker: bytes,
        start_time: float
    ):
        self.name = name
        self.message_id = message_id
        self.msg_config = msg_config
        self.protocol_fields = protocol_fields
        self.sync_marker = sync_marker
        self.rate_divider = msg_config.get('rate_divider', 1)

        # Create field generators
        self.field_generators: Dict[str, FieldGenerator] = {}
        field_configs = msg_config.get('fields', {})
        for field_name, field_cfg in field_configs.items():
            self.field_generators[field_name] = FieldGenerator(
                field_name, field_cfg, start_time
            )

        # Store current values for display
        self.current_values: Dict[str, Any] = {}

    def _get_calibration(self, field_def: Dict[str, Any]) -> tuple:
        """Get calibration slope and offset from protocol field definition."""
        cal = field_def.get('calibration', {})
        slope = cal.get('slope', 1.0)
        offset = cal.get('offset', 0.0)
        return slope, offset

    def _pack_field(self, field_def: Dict[str, Any], value: float) -> bytes:
        """Pack a field value according to protocol definition."""
        field_type = field_def.get('type', 'uint8')
        length = field_def.get('length', 1)

        # Apply reverse calibration
        slope, offset = self._get_calibration(field_def)
        if slope != 0:
            raw_value = int((value - offset) / slope)
        else:
            raw_value = int(value)

        # Pack based on type
        if field_type == 'uint8':
            return struct.pack('>B', raw_value & 0xFF)
        elif field_type == 'int8':
            return struct.pack('>b', max(-128, min(127, raw_value)))
        elif field_type == 'uint16':
            return struct.pack('>H', raw_value & 0xFFFF)
        elif field_type == 'int16':
            return struct.pack('>h', max(-32768, min(32767, raw_value)))
        elif field_type == 'uint32':
            return struct.pack('>I', raw_value & 0xFFFFFFFF)
        elif field_type == 'int32':
            return struct.pack('>i', raw_value)
        else:
            return b'\x00' * length

    def generate_frame(self) -> bytes:
        """Generate a complete frame for this message."""
        # Sort fields by position
        sorted_fields = sorted(self.protocol_fields, key=lambda f: f.get('pos', 0))

        # Generate payload
        payload = bytearray()
        for field_def in sorted_fields:
            field_name = field_def.get('name')
            if field_name in self.field_generators:
                value = self.field_generators[field_name].generate()
                self.current_values[field_name] = value
            else:
                value = 0
                self.current_values[field_name] = value

            packed = self._pack_field(field_def, value)
            payload.extend(packed)

        # Build frame: sync + length + msg_id + payload
        length = len(payload) + 1  # +1 for msg_id

        frame = self.sync_marker
        frame += struct.pack('>H', length)
        frame += struct.pack('B', self.message_id)
        frame += bytes(payload)

        return frame


class TMFrameGenerator:
    """Generates simulated TM frames based on configuration files."""

    def __init__(self, config_file: str, protocol_file: Optional[str] = None):
        self.start_time = time.time()

        # Load generator config
        config_path = Path(config_file)
        if not config_path.exists():
            raise FileNotFoundError(f"Config file not found: {config_file}")

        with open(config_path, 'r') as f:
            self.config = json.load(f)

        # Determine protocol file path
        if protocol_file:
            proto_path = Path(protocol_file)
        else:
            proto_file = self.config.get('protocol_file', 'serial_tm_protocol.json')
            proto_path = config_path.parent / proto_file

        if not proto_path.exists():
            raise FileNotFoundError(f"Protocol file not found: {proto_path}")

        with open(proto_path, 'r') as f:
            self.protocol = json.load(f)

        # Parse sync marker
        sync_str = self.config.get('sync_marker', '0xEB90')
        sync_int = int(sync_str, 16)
        self.sync_marker = sync_int.to_bytes(2, 'big')

        # Create message generators
        self.message_generators: Dict[str, MessageGenerator] = {}
        self._setup_message_generators()

        self.frame_count = 0

    def _setup_message_generators(self):
        """Create generators for each enabled message type."""
        tm_messages = self.protocol.get('messages', {}).get('tm', {})
        gen_messages = self.config.get('messages', {})

        for msg_name, msg_cfg in gen_messages.items():
            if not msg_cfg.get('enabled', True):
                continue

            # Find message in protocol
            msg_id_str = msg_cfg.get('message_id', '')
            msg_id = int(msg_id_str, 16) if msg_id_str else 0

            # Look up protocol definition by ID or name
            proto_def = None
            for proto_id, proto_msg in tm_messages.items():
                proto_id_int = int(proto_id, 16)
                if proto_id_int == msg_id or proto_msg.get('name') == msg_name:
                    proto_def = proto_msg
                    if not msg_id:
                        msg_id = proto_id_int
                    break

            if proto_def is None:
                print(f"Warning: Message '{msg_name}' not found in protocol, skipping")
                continue

            protocol_fields = proto_def.get('payload', [])

            self.message_generators[msg_name] = MessageGenerator(
                name=msg_name,
                message_id=msg_id,
                msg_config=msg_cfg,
                protocol_fields=protocol_fields,
                sync_marker=self.sync_marker,
                start_time=self.start_time
            )

    def generate_frames(self) -> List[bytes]:
        """Generate frames for all enabled messages (respecting rate dividers)."""
        frames = []
        self.frame_count += 1

        for name, generator in self.message_generators.items():
            if self.frame_count % generator.rate_divider == 0:
                frames.append(generator.generate_frame())

        return frames

    def get_current_values(self) -> Dict[str, Dict[str, Any]]:
        """Get current values from all message generators."""
        values = {}
        for name, generator in self.message_generators.items():
            values[name] = generator.current_values.copy()
        return values

    def get_default_rate(self) -> float:
        """Get default rate from config."""
        return self.config.get('default_rate_hz', 10.0)


def main():
    parser = argparse.ArgumentParser(
        description='Generate test TM data for serial_tm_plotter',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example with virtual serial ports:
    # Terminal 1: Create virtual port pair
    socat -d -d pty,raw,echo=0 pty,raw,echo=0

    # Terminal 2: Run this generator
    python test_data_generator.py --port /dev/pts/3 --config generator_config.json

    # Terminal 3: Run the plotter
    python serial_tm_plotter.py --protocol serial_tm_protocol.json --port /dev/pts/4
        """
    )

    parser.add_argument(
        '--port', '-p',
        required=True,
        help='Serial port to write to'
    )
    parser.add_argument(
        '--config', '-c',
        default='generator_config.json',
        help='Path to generator config JSON file (default: generator_config.json)'
    )
    parser.add_argument(
        '--protocol',
        help='Path to protocol JSON file (overrides config file setting)'
    )
    parser.add_argument(
        '--baudrate', '-b',
        type=int,
        default=115200,
        help='Baud rate (default: 115200)'
    )
    parser.add_argument(
        '--rate', '-r',
        type=float,
        help='Frame rate in Hz (default: from config or 10)'
    )

    args = parser.parse_args()

    # Resolve config file path
    config_path = Path(args.config)
    if not config_path.is_absolute():
        # Try relative to script directory
        script_dir = Path(__file__).parent
        if (script_dir / args.config).exists():
            config_path = script_dir / args.config

    # Create generator
    try:
        generator = TMFrameGenerator(str(config_path), args.protocol)
    except FileNotFoundError as e:
        print(f"Error: {e}")
        return 1

    # Determine rate
    rate = args.rate if args.rate else generator.get_default_rate()
    interval = 1.0 / rate

    # Open serial port
    try:
        ser = serial.Serial(
            port=args.port,
            baudrate=args.baudrate,
            timeout=1.0
        )
        print(f"Opened {args.port} @ {args.baudrate} baud")
    except serial.SerialException as e:
        print(f"Failed to open {args.port}: {e}")
        return 1

    print(f"Config: {config_path}")
    print(f"Messages: {', '.join(generator.message_generators.keys())}")
    print(f"Generating TM frames at {rate} Hz")
    print("Press Ctrl+C to stop\n")

    frame_count = 0

    try:
        while True:
            # Generate and send frames
            frames = generator.generate_frames()
            for frame in frames:
                ser.write(frame)
                frame_count += 1

            # Status output
            values = generator.get_current_values()
            status_parts = [f"Frames: {frame_count}"]
            for msg_name, fields in values.items():
                for field_name, value in fields.items():
                    if isinstance(value, float):
                        status_parts.append(f"{field_name}={value:.2f}")
                    elif field_name not in ('timestamp', 'sequence', 'uptime'):
                        status_parts.append(f"{field_name}={value}")

            print(f"\r{' | '.join(status_parts[:6])}", end="", flush=True)

            time.sleep(interval)

    except KeyboardInterrupt:
        print(f"\n\nStopped. Total frames sent: {frame_count}")
    finally:
        ser.close()

    return 0


if __name__ == '__main__':
    sys.exit(main())
