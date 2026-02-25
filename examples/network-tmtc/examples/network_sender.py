#!/usr/bin/env python3
"""
Network Sender - Sends raw TMTC frames over TCP at 1 Hz.

This script acts as a telemetry source, sending encoded TM frames
over a TCP connection at 1 Hz.
"""

import time
import struct
import logging
from pathlib import Path

from tmtc.core import TMTCHandler
from tmtc.interfaces.network import NetworkConfig, NetworkHandler, Protocol, Role

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)


class NetworkSender:
    """Sends TM frames over network at 1 Hz."""

    def __init__(self, protocol_file: str, host: str, port: int):
        """
        Initialize network sender.

        Args:
            protocol_file: Path to protocol JSON file
            host: Server host to connect to
            port: Server port
        """
        # Load protocol
        protocol_path = Path(protocol_file)
        if not protocol_path.exists():
            raise FileNotFoundError(f"Protocol file not found: {protocol_file}")

        logger.info(f"Loading protocol from {protocol_file}")
        self.protocol = TMTCHandler.from_file(str(protocol_path))

        # Configure network
        self.network_config = NetworkConfig(
            protocol=Protocol.TCP,
            host=host,
            port=port,
            role=Role.CLIENT,
            auto_reconnect=True,
            reconnect_delay=2.0,
            max_reconnect_attempts=0  # Infinite reconnection
        )

        self.network = NetworkHandler(self.network_config)

        # State
        self.running = False
        self.frame_count = 0

        # Simulated sensor data
        self.timestamp = int(time.time())
        self.temperature_raw = 250  # Raw ADC value (will be calibrated to 25.0°C)
        self.voltage_raw = 2800  # Raw value (will be calibrated to 28.0V)
        self.status = 0x01

    def start(self):
        """Start the sender."""
        logger.info("=" * 70)
        logger.info("Network Sender Starting")
        logger.info("=" * 70)
        logger.info(f"Protocol: {self.network_config.protocol.value.upper()}")
        logger.info(f"Target: {self.network_config.host}:{self.network_config.port}")
        logger.info(f"Send rate: 1 Hz")
        logger.info("=" * 70)

        # Connect to server
        logger.info("\nConnecting to server...")
        if not self.network.connect():
            logger.error("Failed to connect to server")
            return False

        logger.info("✓ Connected to server")
        self.running = True
        return True

    def stop(self):
        """Stop the sender."""
        logger.info("\nStopping sender...")
        self.running = False
        self.network.disconnect()
        logger.info("✓ Sender stopped")

    def generate_telemetry(self) -> dict:
        """
        Generate simulated telemetry data.

        Returns:
            Dictionary with telemetry values
        """
        # Update simulated values
        self.timestamp = int(time.time())

        # Temperature varies between 24-26°C (raw: 240-260)
        import math
        self.temperature_raw = int(250 + 10 * math.sin(time.time() / 5.0))

        # Voltage varies between 27-29V (raw: 2700-2900)
        self.voltage_raw = int(2800 + 100 * math.cos(time.time() / 7.0))

        # Status alternates
        self.status = 0x01 if (self.frame_count % 2 == 0) else 0x02

        return {
            'timestamp': self.timestamp,
            'temperature': self.temperature_raw,
            'voltage': self.voltage_raw,
            'status': self.status
        }

    def send_frame(self):
        """Generate and send one TM frame."""
        # Generate telemetry data
        telemetry = self.generate_telemetry()

        # Manually encode TM frame
        # Frame structure: sync(2) + length(2) + msg_id(1) + payload(13)
        msg_id = 0x10

        # Encode payload according to protocol
        payload = struct.pack('>I', telemetry['timestamp'])  # uint32 big endian
        payload += struct.pack('>f', float(telemetry['temperature']))  # float32 big endian
        payload += struct.pack('>f', float(telemetry['voltage']))  # float32 big endian
        payload += struct.pack('B', telemetry['status'])  # uint8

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
                       f"volt_raw={telemetry['voltage']}, "
                       f"status=0x{telemetry['status']:02X}")
        else:
            logger.error("Failed to send frame")

    def run(self):
        """Main sender loop - sends at 1 Hz."""
        if not self.start():
            return

        try:
            logger.info("\nStarting transmission (1 Hz)...")
            logger.info("Press Ctrl+C to stop\n")

            while self.running:
                self.send_frame()
                time.sleep(1.0)  # 1 Hz

        except KeyboardInterrupt:
            logger.info("\n\nInterrupted by user")
        finally:
            self.stop()

            # Statistics
            logger.info("\n" + "=" * 70)
            logger.info("Statistics")
            logger.info("=" * 70)
            logger.info(f"Total frames sent: {self.frame_count}")
            stats = self.network.get_statistics()
            logger.info(f"Total bytes sent: {stats['bytes_sent']}")
            logger.info(f"Average frame size: {stats['bytes_sent'] / max(self.frame_count, 1):.1f} bytes")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='Network TM Sender (1 Hz)')
    parser.add_argument(
        '--protocol',
        default='network_protocol.json',
        help='Protocol JSON file (default: network_protocol.json)'
    )
    parser.add_argument(
        '--host',
        default='127.0.0.1',
        help='Server host (default: 127.0.0.1)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=10000,
        help='Server port (default: 10000)'
    )

    args = parser.parse_args()

    # Create and run sender
    sender = NetworkSender(args.protocol, args.host, args.port)
    sender.run()


if __name__ == '__main__':
    main()
