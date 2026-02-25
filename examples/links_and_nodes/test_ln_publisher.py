#!/usr/bin/env python3
"""
Test Links-and-Nodes publisher to send TM messages.

This script demonstrates publishing telemetry messages to the
Links-and-Nodes middleware that will be received by the TMTC application.

Prerequisites:
    - ln_manager daemon running
    - links_and_nodes library installed
    - Message definitions compiled

Usage:
    python3 test_ln_publisher.py
"""

import time
import sys
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Publish test telemetry messages via Links-and-Nodes."""
    try:
        import links_and_nodes as ln
    except ImportError:
        logger.error("❌ links_and_nodes library not found!")
        logger.error("Please install from submodules/links_and_nodes")
        logger.error("See LINKS_AND_NODES_HANDBOOK.md for instructions")
        return 1

    logger.info("=" * 60)
    logger.info("Links-and-Nodes Test Publisher")
    logger.info("=" * 60)

    try:
        # Create LN client
        logger.info("Creating LN client 'test_publisher'...")
        client = ln.client("test_publisher")
        logger.info("✓ Client created")

        # Get message type for sensor_data
        logger.info("Getting message type 'sensor_data'...")
        try:
            sensor_msg_type = client.get_message("sensor_data", "outbound")
            logger.info("✓ Message type retrieved")
        except Exception as e:
            logger.error(f"❌ Could not get message type: {e}")
            logger.error("Make sure message definitions are compiled and ln_manager is running")
            return 1

        # Create publisher
        logger.info("Creating publisher on 'tm.sensor_data'...")
        pub = client.get_publisher("tm.sensor_data", sensor_msg_type)
        logger.info("✓ Publisher created")

        logger.info("\n📤 Publishing sensor data messages...")
        logger.info("(These should appear in TMTC application if middleware enabled)\n")

        for i in range(5):
            # Create message
            msg = sensor_msg_type()

            # Set fields (adjust based on your message definition)
            temperature = 20.0 + i
            pressure = 1013.25 + i * 0.1
            humidity = 45.0 + i
            timestamp = int(time.time())

            try:
                msg.set_temperature(temperature)
                msg.set_pressure(pressure)
                msg.set_humidity(humidity)
                msg.set_timestamp(timestamp)
            except AttributeError as e:
                logger.warning(f"Field setter not found: {e}")
                logger.warning("Adjust script based on your message definition")

            # Publish
            pub.write(msg)
            logger.info(f"  Message {i+1}: temp={temperature:.1f}°C, "
                       f"pressure={pressure:.2f}hPa, humidity={humidity:.1f}%")

            time.sleep(1)

        logger.info("\n✅ Publishing complete!")
        logger.info("Check TMTC application logs to verify messages were received")

        return 0

    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
