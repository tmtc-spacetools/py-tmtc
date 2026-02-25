#!/usr/bin/env python3
"""
Test Links-and-Nodes subscriber to receive TC commands.

This script demonstrates subscribing to telecommand messages from the
TMTC application via Links-and-Nodes middleware.

Prerequisites:
    - ln_manager daemon running
    - links_and_nodes library installed
    - Message definitions compiled
    - TMTC application running with LN middleware enabled

Usage:
    python3 test_ln_subscriber.py
"""

import sys
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Subscribe to TC commands via Links-and-Nodes."""
    try:
        import links_and_nodes as ln
    except ImportError:
        logger.error("❌ links_and_nodes library not found!")
        logger.error("Please install from submodules/links_and_nodes")
        logger.error("See LINKS_AND_NODES_HANDBOOK.md for instructions")
        return 1

    logger.info("=" * 60)
    logger.info("Links-and-Nodes Test Subscriber")
    logger.info("=" * 60)

    try:
        # Create LN client
        logger.info("Creating LN client 'test_subscriber'...")
        client = ln.client("test_subscriber")
        logger.info("✓ Client created")

        # Get message type for set_mode command
        logger.info("Getting message type 'set_mode'...")
        try:
            cmd_msg_type = client.get_message("set_mode", "inbound")
            logger.info("✓ Message type retrieved")
        except Exception as e:
            logger.error(f"❌ Could not get message type: {e}")
            logger.error("Make sure message definitions are compiled and ln_manager is running")
            return 1

        # Create subscriber
        logger.info("Creating subscriber on 'tc.set_mode'...")
        sub = client.get_subscriber("tc.set_mode", cmd_msg_type)
        logger.info("✓ Subscriber created")

        logger.info("\n👂 Listening for TC commands...")
        logger.info("Send commands from TMTC application or another LN client")
        logger.info("Press Ctrl+C to stop\n")

        message_count = 0

        try:
            while True:
                # Read with timeout (non-blocking)
                msg = sub.read(timeout=1.0)

                if msg is not None:
                    message_count += 1

                    # Extract fields (adjust based on your message definition)
                    try:
                        mode = msg.get_mode()
                        parameter = msg.get_parameter()
                        logger.info(f"📥 Received command #{message_count}: "
                                   f"set_mode(mode={mode}, parameter={parameter})")
                    except AttributeError as e:
                        logger.warning(f"Field getter not found: {e}")
                        logger.warning("Adjust script based on your message definition")

        except KeyboardInterrupt:
            logger.info(f"\n\n✅ Stopped (received {message_count} messages)")

        return 0

    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
