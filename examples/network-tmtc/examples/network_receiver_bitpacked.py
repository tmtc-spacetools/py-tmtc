#!/usr/bin/env python3
"""
Network Receiver - Receives raw TMTC frames with bit-packed fields.

This script acts as a telemetry receiver, accepting TCP connections,
synchronizing frames, decoding them (including bit-packed fields),
and displaying the results with frame structure visualization.
"""

import time
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, List

from tmtc.core import TMTCHandler
from tmtc.interfaces.network import NetworkConfig, NetworkHandler, Protocol, Role
from bitfield_codec import BitFieldCodec

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)


class FrameSynchronizer:
    """Synchronizes TM frames from raw byte stream."""

    def __init__(self, sync_marker: bytes = b'\xEB\x90'):
        """
        Initialize frame synchronizer.

        Args:
            sync_marker: Frame synchronization marker
        """
        self.sync_marker = sync_marker
        self.buffer = bytearray()
        self.sync_state = 'SEARCHING'
        self.frames_found = 0
        self.sync_errors = 0

    def add_data(self, data: bytes) -> List[bytes]:
        """
        Add received data and extract synchronized frames.

        Args:
            data: Received raw data

        Returns:
            List of synchronized frames
        """
        self.buffer.extend(data)
        frames = []

        while len(self.buffer) > 0:
            if self.sync_state == 'SEARCHING':
                # Look for sync marker
                idx = self.buffer.find(self.sync_marker)

                if idx == -1:
                    # No sync marker found, keep last N bytes
                    if len(self.buffer) > 1000:
                        discarded = len(self.buffer) - 100
                        self.buffer = self.buffer[-100:]
                        self.sync_errors += discarded
                    break

                if idx > 0:
                    # Discard bytes before sync marker
                    self.sync_errors += idx
                    self.buffer = self.buffer[idx:]

                self.sync_state = 'SYNCED'

            if self.sync_state == 'SYNCED':
                # Need at least sync + length field (2 + 2 bytes)
                if len(self.buffer) < 4:
                    break

                # Extract frame length (2 bytes after sync marker)
                frame_length = int.from_bytes(self.buffer[2:4], byteorder='big')

                # Total frame size: sync(2) + length(2) + payload(frame_length)
                total_size = 4 + frame_length

                if len(self.buffer) < total_size:
                    # Wait for complete frame
                    break

                # Extract complete frame
                frame = bytes(self.buffer[:total_size])
                frames.append(frame)
                self.frames_found += 1

                # Remove frame from buffer
                self.buffer = self.buffer[total_size:]

                # Back to searching for next frame
                self.sync_state = 'SEARCHING'

        return frames

    def get_stats(self) -> dict:
        """Get synchronization statistics."""
        return {
            'frames_found': self.frames_found,
            'sync_errors': self.sync_errors,
            'buffer_size': len(self.buffer)
        }


class NetworkReceiver:
    """Receives, synchronizes, and decodes TM frames."""

    def __init__(self, protocol_file: str, host: str, port: int):
        """
        Initialize network receiver.

        Args:
            protocol_file: Path to protocol JSON file
            host: Host to listen on
            port: Port to listen on
        """
        # Load protocol
        protocol_path = Path(protocol_file)
        if not protocol_path.exists():
            raise FileNotFoundError(f"Protocol file not found: {protocol_file}")

        logger.info(f"Loading protocol from {protocol_file}")
        self.protocol = TMTCHandler.from_file(str(protocol_path))
        self.bitfield_codec = BitFieldCodec.from_file(str(protocol_path))

        # Load raw JSON for checking bitfield flags
        with open(protocol_path, 'r') as f:
            self.protocol_json = json.load(f)

        # Configure network server
        self.network_config = NetworkConfig(
            protocol=Protocol.TCP,
            host=host,
            port=port,
            role=Role.SERVER,
            timeout=1.0
        )

        self.network = NetworkHandler(self.network_config)

        # Frame synchronizer
        self.synchronizer = FrameSynchronizer()

        # State
        self.running = False
        self.frame_count = 0
        self.last_frame_time = None

    def start(self):
        """Start the receiver."""
        logger.info("=" * 70)
        logger.info("Network Receiver Starting")
        logger.info("=" * 70)
        logger.info(f"Protocol: {self.network_config.protocol.value.upper()}")
        logger.info(f"Listening on: {self.network_config.host}:{self.network_config.port}")
        logger.info("=" * 70)

        # Setup callbacks
        self.network.add_data_callback(self.on_data_received)
        self.network.add_connection_callback(self.on_client_connected)
        self.network.add_disconnection_callback(self.on_client_disconnected)

        # Start server
        logger.info("\nStarting TCP server...")
        if not self.network.connect():
            logger.error("Failed to start server")
            return False

        logger.info("✓ Server listening")
        logger.info("Waiting for client connection...\n")
        self.running = True
        return True

    def stop(self):
        """Stop the receiver."""
        logger.info("\nStopping receiver...")
        self.running = False
        self.network.disconnect()
        logger.info("✓ Receiver stopped")

    def on_client_connected(self, addr):
        """Handle client connection."""
        logger.info(f"\n{'='*70}")
        logger.info(f"CLIENT CONNECTED: {addr}")
        logger.info(f"{'='*70}\n")

    def on_client_disconnected(self, addr):
        """Handle client disconnection."""
        logger.info(f"\n{'='*70}")
        logger.info(f"CLIENT DISCONNECTED: {addr}")
        logger.info(f"{'='*70}\n")

    def on_data_received(self, data: bytes, addr):
        """
        Handle received data.

        Args:
            data: Raw received data
            addr: Client address
        """
        # Add to synchronizer
        frames = self.synchronizer.add_data(data)

        # Process each synchronized frame
        for frame in frames:
            self.process_frame(frame)

    def visualize_frame(self, frame: bytes, decoded: dict):
        """
        Visualize frame structure and decoded data.

        Args:
            frame: Raw frame bytes
            decoded: Decoded frame data
        """
        print("\n" + "=" * 70)
        print(f"FRAME #{self.frame_count}")
        print("=" * 70)

        # Timing
        current_time = time.time()
        if self.last_frame_time:
            interval = current_time - self.last_frame_time
            print(f"Time since last frame: {interval:.3f}s ({1.0/interval:.2f} Hz)")
        self.last_frame_time = current_time

        # Frame structure visualization
        print("\n--- FRAME STRUCTURE ---")
        print(f"Total length: {len(frame)} bytes")
        print(f"Raw hex: {frame.hex()}")

        # Break down frame structure
        print("\nFrame breakdown:")
        idx = 0

        # Sync marker (2 bytes)
        sync = frame[idx:idx+2]
        print(f"  [00-01] Sync marker:  {sync.hex():20s}  (0x{sync.hex().upper()})")
        idx += 2

        # Length field (2 bytes)
        length_bytes = frame[idx:idx+2]
        length = int.from_bytes(length_bytes, byteorder='big')
        print(f"  [02-03] Frame length: {length_bytes.hex():20s}  ({length} bytes)")
        idx += 2

        # Message ID (1 byte)
        msg_id = frame[idx]
        print(f"  [04-04] Message ID:   {msg_id:02x}                       (0x{msg_id:02X} = '{decoded.get('_message_name', 'unknown')}')")
        idx += 1

        # Payload fields
        print(f"  [05-{len(frame)-1:02d}] Payload:")

        # Show each field
        field_info = decoded.get('_field_info', {})
        for field_name, field_data in field_info.items():
            if field_name.startswith('_'):
                continue

            start = field_data.get('offset', 0) + 5  # +5 for header
            size = field_data.get('size', 0)
            end = start + size - 1

            field_bytes = frame[start:start+size]
            raw_value = field_data.get('raw_value', 'N/A')
            calibrated = field_data.get('calibrated_value', raw_value)

            # Check if this field has bitfields
            bitfields = field_data.get('bitfields')
            if bitfields:
                print(f"    [{start:02d}-{end:02d}] {field_name:12s}: {field_bytes.hex():20s}  "
                      f"byte=0x{raw_value:02X} (binary: {raw_value:08b})")
                # Show sub-fields
                for bf_name, bf_info in bitfields.items():
                    print(f"                      └─ {bf_name:12s}: bits {bf_info['bits']:5s}  "
                          f"{bf_info['type']:4s}  value={bf_info['display']}")
            else:
                print(f"    [{start:02d}-{end:02d}] {field_name:12s}: {field_bytes.hex():20s}  "
                      f"raw={raw_value}, cal={calibrated}")

        # Decoded data as JSON
        print("\n--- DECODED DATA (JSON) ---")

        # Clean decoded data (remove internal fields)
        display_data = {k: v for k, v in decoded.items() if not k.startswith('_')}

        # Pretty print with units
        print(json.dumps(display_data, indent=2))

        # Additional formatted output
        print("\n--- ENGINEERING VALUES ---")
        if 'temperature' in display_data:
            print(f"  Temperature: {display_data['temperature']:.1f} °C")
        if 'voltage' in display_data:
            print(f"  Voltage:     {display_data['voltage']:.2f} V")
        if 'status' in display_data:
            status_val = display_data['status']
            status_str = f"0x{status_val:02X}"
            if status_val == 0x01:
                status_str += " (NOMINAL)"
            elif status_val == 0x02:
                status_str += " (WARNING)"
            print(f"  Status:      {status_str}")
        if 'timestamp' in display_data:
            ts = display_data['timestamp']
            dt = datetime.fromtimestamp(ts)
            print(f"  Timestamp:   {ts} ({dt.strftime('%Y-%m-%d %H:%M:%S')})")

        print("=" * 70 + "\n")

    def process_frame(self, frame: bytes):
        """
        Process one synchronized frame.

        Args:
            frame: Complete frame with sync marker
        """
        try:
            self.frame_count += 1

            # Frame structure: sync(2) + length(2) + message_id(1) + payload(n)
            msg_id = frame[4]
            payload = frame[5:]

            # Get message definition from protocol
            # Access the protocol definition from TMTCHandler
            protocol_def = self.protocol.protocol
            message_def = protocol_def.get_tm_message(f"0x{msg_id:02X}")

            if not message_def:
                logger.error(f"No message definition for ID 0x{msg_id:02X}")
                logger.error(f"Frame hex: {frame.hex()}")
                return

            # Manually decode payload using message definition
            import struct
            decoded = {
                '_message_name': message_def.name,
                '_message_id': f"0x{msg_id:02X}"
            }

            decoded['_field_info'] = {}

            # Get protocol JSON to check for bitfield types
            tm_msg_def_json = None
            for msg_id_key, msg_data in self.protocol_json.get('messages', {}).get('tm', {}).items():
                if msg_data.get('name') == message_def.name:
                    tm_msg_def_json = msg_data
                    break

            for field in message_def.payload:
                if field.pos + field.length > len(payload):
                    logger.warning(f"Field {field.name} extends beyond payload")
                    continue

                field_data = payload[field.pos:field.pos + field.length]

                # Check if this is a bitfield in the JSON definition
                is_bitfield = False
                if tm_msg_def_json:
                    for field_json in tm_msg_def_json.get('payload', []):
                        if field_json.get('name') == field.name:
                            if field_json.get('bitfield') == True or field_json.get('type') == 'bitfield':
                                is_bitfield = True
                                break

                if is_bitfield and self.bitfield_codec.has_bitfield(field.name):
                    # Decode bit-packed field
                    byte_value = field_data[0]
                    bitfield_values = self.bitfield_codec.decode_bitfield_byte(field.name, byte_value)
                    bitfield_display = self.bitfield_codec.get_bitfield_display_info(field.name, byte_value)

                    # Store the byte value and bit-field sub-values
                    decoded[field.name] = byte_value
                    decoded[field.name + '_bitfields'] = bitfield_values
                    decoded['_field_info'][field.name] = {
                        'offset': field.pos,
                        'size': field.length,
                        'raw_value': byte_value,
                        'calibrated_value': byte_value,
                        'bitfields': bitfield_display
                    }
                else:
                    # Use field's decode method for regular fields
                    raw_value = field.decode(field_data, apply_calibration=False)
                    calibrated_value = field.decode(field_data, apply_calibration=True)

                    decoded[field.name] = calibrated_value
                    decoded['_field_info'][field.name] = {
                        'offset': field.pos,
                        'size': field.length,
                        'raw_value': raw_value,
                        'calibrated_value': calibrated_value
                    }

            # Visualize frame and decoded data
            self.visualize_frame(frame, decoded)

        except Exception as e:
            logger.error(f"Failed to decode frame: {e}")
            logger.error(f"Frame hex: {frame.hex()}")
            import traceback
            logger.error(traceback.format_exc())

    def run(self):
        """Main receiver loop."""
        if not self.start():
            return

        try:
            logger.info("Receiver running. Press Ctrl+C to stop\n")

            while self.running:
                time.sleep(1.0)

        except KeyboardInterrupt:
            logger.info("\n\nInterrupted by user")
        finally:
            self.stop()

            # Statistics
            logger.info("\n" + "=" * 70)
            logger.info("Statistics")
            logger.info("=" * 70)
            logger.info(f"Total frames decoded: {self.frame_count}")

            sync_stats = self.synchronizer.get_stats()
            logger.info(f"Frames synchronized: {sync_stats['frames_found']}")
            logger.info(f"Sync errors: {sync_stats['sync_errors']} bytes")
            logger.info(f"Buffer size: {sync_stats['buffer_size']} bytes")

            net_stats = self.network.get_statistics()
            logger.info(f"Total bytes received: {net_stats['bytes_received']}")
            if self.frame_count > 0:
                logger.info(f"Average frame size: {net_stats['bytes_received'] / self.frame_count:.1f} bytes")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='Network TM Receiver with Frame Sync & Decode')
    parser.add_argument(
        '--protocol',
        default='network_protocol_bitpacked.json',
        help='Protocol JSON file (default: network_protocol_bitpacked.json)'
    )
    parser.add_argument(
        '--host',
        default='0.0.0.0',
        help='Host to listen on (default: 0.0.0.0)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=10000,
        help='Port to listen on (default: 10000)'
    )

    args = parser.parse_args()

    # Create and run receiver
    receiver = NetworkReceiver(args.protocol, args.host, args.port)
    receiver.run()


if __name__ == '__main__':
    main()
