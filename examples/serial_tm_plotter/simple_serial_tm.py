#!/usr/bin/env python3
"""
Simple Serial TM Receiver

Minimal example showing how to receive and decode TM frames over serial.
Provides decoded messages as key-value dictionaries via callback.

Usage:
    from simple_serial_tm import SerialTMReceiver

    def on_message(msg):
        print(f"Received: {msg}")

    receiver = SerialTMReceiver(
        protocol_file="serial_tm_protocol.json",
        port="/dev/ttyUSB0",
        callback=on_message
    )
    receiver.run()  # Blocks until Ctrl+C
"""

import signal
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from tmtc.interfaces.serial import SerialHandler, SerialConfig
from tmtc.core import TMTCHandler


class SerialTMReceiver:
    """Simple serial TM receiver that decodes frames to dictionaries."""

    def __init__(
        self,
        protocol_file: str,
        port: str,
        baudrate: int = 115200,
        callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ):
        """
        Initialize receiver.

        Args:
            protocol_file: Path to protocol JSON file
            port: Serial port (e.g., /dev/ttyUSB0, COM3)
            baudrate: Serial baud rate
            callback: Function called with decoded message dict
        """
        # Load protocol
        protocol_path = Path(protocol_file)
        if not protocol_path.exists():
            raise FileNotFoundError(f"Protocol file not found: {protocol_file}")

        self.tmtc_handler = TMTCHandler.from_file(str(protocol_path))

        # Extract sync marker
        frame_config = self.tmtc_handler.protocol.frame_config
        if frame_config and frame_config.sync_patterns:
            self.sync_marker = frame_config.sync_patterns[0].bytes_value
        else:
            self.sync_marker = b'\xEB\x90'

        # Serial setup
        self.serial_config = SerialConfig(
            port=port,
            baudrate=baudrate,
            buffer_size=1024 * 1024,
            auto_reconnect=True
        )
        self.serial_handler = SerialHandler(self.serial_config)

        # Frame buffer and sync state
        self.buffer = bytearray()
        self.callback = callback
        self.running = False

    def _on_data(self, data: bytes):
        """Process incoming serial data."""
        self.buffer.extend(data)

        while True:
            # Find sync marker
            idx = self.buffer.find(self.sync_marker)
            if idx == -1:
                # Keep last byte in case sync spans chunks
                if len(self.buffer) > len(self.sync_marker):
                    self.buffer = self.buffer[-(len(self.sync_marker) - 1):]
                break

            if idx > 0:
                self.buffer = self.buffer[idx:]

            # Need at least sync + length(2) + msg_id(1)
            if len(self.buffer) < len(self.sync_marker) + 3:
                break

            # Extract frame length
            length_start = len(self.sync_marker)
            frame_length = int.from_bytes(
                self.buffer[length_start:length_start + 2], 'big'
            )

            # Total frame size: sync + length(2) + payload
            total_size = len(self.sync_marker) + 2 + frame_length
            if len(self.buffer) < total_size:
                break

            # Extract and process frame
            frame = bytes(self.buffer[:total_size])
            self.buffer = self.buffer[total_size:]

            self._process_frame(frame)

    def _process_frame(self, frame: bytes):
        """Decode frame and call callback with result dict."""
        try:
            messages = self.tmtc_handler.decode_tm(frame)
            for msg in messages:
                # Bitfields are already expanded by tmtc-core
                result = {k: v for k, v in msg.items() if not k.startswith('_')}

                if self.callback:
                    self.callback(result)

        except Exception:
            pass  # Skip decode errors silently

    def start(self) -> bool:
        """Start receiving. Returns True if connected."""
        self.serial_handler.add_data_callback(self._on_data)
        if not self.serial_handler.connect():
            return False
        self.serial_handler.start_async_read()
        self.running = True
        return True

    def stop(self):
        """Stop receiving."""
        self.running = False
        self.serial_handler.stop_async_read()
        self.serial_handler.disconnect()

    def run(self):
        """Run until interrupted (blocking)."""
        if not self.start():
            print(f"Failed to connect to {self.serial_config.port}")
            return

        def signal_handler(sig, frame):
            self.running = False

        signal.signal(signal.SIGINT, signal_handler)

        print(f"Receiving on {self.serial_config.port}... (Ctrl+C to stop)")
        try:
            while self.running:
                time.sleep(0.1)
        finally:
            self.stop()


# Example usage
if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Simple Serial TM Receiver')
    parser.add_argument('--protocol', '-p', default='serial_tm_protocol.json')
    parser.add_argument('--port', required=True)
    parser.add_argument('--baudrate', '-b', type=int, default=115200)
    args = parser.parse_args()

    def print_message(msg: Dict[str, Any]):
        parts = [f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}"
                 for k, v in msg.items()]
        print(" | ".join(parts))

    receiver = SerialTMReceiver(
        protocol_file=args.protocol,
        port=args.port,
        baudrate=args.baudrate,
        callback=print_message
    )
    receiver.run()
