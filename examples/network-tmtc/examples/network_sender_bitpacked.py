#!/usr/bin/env python3
"""
Network TM Frame Sender with Bit-Packed Fields

Sends TM frames with bit-level field packing over TCP at 1 Hz.
Demonstrates encoding 4-bit uint values and sub-byte fields.
"""

import argparse
import logging
import struct
import sys
import time
from pathlib import Path

from tmtc.interfaces.network import NetworkHandler, NetworkConfig, Protocol, Role
from bitfield_codec import BitFieldCodec

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)


class NetworkSenderBitPacked:
    """Sends TM frames with bit-packed fields over network."""

    def __init__(self, host: str = "127.0.0.1", port: int = 10000, rate: float = 1.0):
        """
        Initialize sender.

        Args:
            host: Target host
            port: Target port
            rate: Send rate in Hz
        """
        self.host = host
        self.port = port
        self.rate = rate
        self.frame_count = 0
        self.start_time = int(time.time())

        # Load bit-field codec
        self.bitfield_codec = BitFieldCodec.from_file('network_protocol_bitpacked.json')

        # Initialize network handler
        config = NetworkConfig(
            protocol=Protocol.TCP,
            role=Role.CLIENT,
            host=host,
            port=port,
            auto_reconnect=True
        )
        self.network = NetworkHandler(config)

        logger.info("NetworkHandler initialized: %s", config)

    def generate_telemetry(self) -> dict:
        """
        Generate simulated telemetry data.

        Returns:
            Dictionary of telemetry values
        """
        timestamp = self.start_time + self.frame_count

        # Simulate varying values
        temp_raw = int(250 + 10 * (self.frame_count % 10))
        volt_raw = int(2800 + 50 * (self.frame_count % 10))

        # Bit-packed status byte fields
        mode = (self.frame_count % 4)  # Cycle through 0-3 (IDLE, STANDBY, ACTIVE, ERROR)
        level = (self.frame_count % 4)  # Power level 0-3
        error_flag = (self.frame_count % 5 == 0)  # Error every 5th frame
        ready_flag = (self.frame_count % 2 == 1)  # Alternate

        # Counter bytes (two 4-bit counters)
        counter_a = (self.frame_count % 16)  # 4-bit counter 0-15
        counter_b = ((self.frame_count * 3) % 16)  # Different 4-bit counter

        return {
            'timestamp': timestamp,
            'temperature': temp_raw,
            'voltage': volt_raw,
            'status_byte': {
                'mode': mode,
                'level': level,
                'error_flag': error_flag,
                'ready_flag': ready_flag
            },
            'counters_byte': {
                'counter_a': counter_a,
                'counter_b': counter_b
            }
        }

    def send_frame(self):
        """Generate and send one TM frame."""
        # Generate telemetry data
        telemetry = self.generate_telemetry()

        # Manually encode TM frame
        # Frame structure: sync(2) + length(2) + msg_id(1) + payload(14)
        msg_id = 0x10

        # Encode payload according to protocol
        payload = struct.pack('>I', telemetry['timestamp'])  # uint32 big endian
        payload += struct.pack('>f', float(telemetry['temperature']))  # float32 big endian
        payload += struct.pack('>f', float(telemetry['voltage']))  # float32 big endian

        # Encode bit-packed status byte
        status_byte = self.bitfield_codec.encode_bitfield_byte(
            'status_byte',
            telemetry['status_byte']
        )
        payload += struct.pack('B', status_byte)  # uint8

        # Encode bit-packed counters byte
        counters_byte = self.bitfield_codec.encode_bitfield_byte(
            'counters_byte',
            telemetry['counters_byte']
        )
        payload += struct.pack('B', counters_byte)  # uint8

        # Build complete frame
        sync = bytes.fromhex('EB90')  # Sync marker
        length = struct.pack('>H', len(payload) + 1)  # Length field (payload + msg_id)
        tm_data = sync + length + bytes([msg_id]) + payload

        # Send over network
        if self.network.send(tm_data):
            self.frame_count += 1

            # Display sent frame
            logger.info(f"\n[Frame #{self.frame_count}] Sent {len(tm_data)} bytes")
            logger.info(f"  Raw hex: {tm_data.hex()}")
            logger.info(f"  Data: timestamp={telemetry['timestamp']}, "
                       f"temp_raw={telemetry['temperature']}, "
                       f"volt_raw={telemetry['voltage']}")
            logger.info(f"  Status byte: 0x{status_byte:02X} (mode={telemetry['status_byte']['mode']}, "
                       f"level={telemetry['status_byte']['level']}, "
                       f"error={telemetry['status_byte']['error_flag']}, "
                       f"ready={telemetry['status_byte']['ready_flag']})")
            logger.info(f"  Counters: counter_a={telemetry['counters_byte']['counter_a']}, "
                       f"counter_b={telemetry['counters_byte']['counter_b']}")
        else:
            logger.error("Failed to send frame")

    def run(self):
        """Main sender loop."""
        logger.info("=" * 70)
        logger.info("Network Sender Starting (Bit-Packed)")
        logger.info("=" * 70)
        logger.info(f"Protocol: TCP")
        logger.info(f"Target: {self.host}:{self.port}")
        logger.info(f"Send rate: {self.rate} Hz")
        logger.info("=" * 70)

        # Connect to server
        logger.info("\nConnecting to server...")
        if not self.network.connect():
            logger.error("Failed to connect to server")
            return

        logger.info("✓ Connected to server")
        logger.info(f"\nStarting transmission ({self.rate} Hz)...")
        logger.info("Press Ctrl+C to stop\n")

        try:
            interval = 1.0 / self.rate

            while True:
                self.send_frame()
                time.sleep(interval)

        except KeyboardInterrupt:
            logger.info("\n\nStopping sender...")

        finally:
            self.network.disconnect()
            logger.info(f"\nSummary:")
            logger.info(f"  Total frames sent: {self.frame_count}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Network TM frame sender with bit-packed fields"
    )
    parser.add_argument(
        '--host',
        default='127.0.0.1',
        help='Target host (default: 127.0.0.1)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=10000,
        help='Target port (default: 10000)'
    )
    parser.add_argument(
        '--rate',
        type=float,
        default=1.0,
        help='Send rate in Hz (default: 1.0)'
    )

    args = parser.parse_args()

    sender = NetworkSenderBitPacked(
        host=args.host,
        port=args.port,
        rate=args.rate
    )
    sender.run()


if __name__ == "__main__":
    main()