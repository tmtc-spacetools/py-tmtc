#!/usr/bin/env python3
"""
Send TC command via Links-and-Nodes.

This script sends a telecommand that will be received by the TMTC
application and forwarded to the serial/CAN interface.

Prerequisites:
    - ln_manager daemon running
    - links_and_nodes library installed
    - Message definitions compiled
    - TMTC application running with LN middleware enabled

Usage:
    python3 send_tc_command.py [mode] [parameter]

    Default: mode=2, parameter=100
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
    """Send TC command via Links-and-Nodes."""
    # Parse command line arguments
    mode = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    parameter = int(sys.argv[2]) if len(sys.argv) > 2 else 100

    try:
        import links_and_nodes as ln
    except ImportError:
        logger.error("❌ links_and_nodes library not found!")
        logger.error("Please install from submodules/links_and_nodes")
        logger.error("See LINKS_AND_NODES_HANDBOOK.md for instructions")
        return 1

    logger.info("=" * 60)
    logger.info("Links-and-Nodes TC Command Sender")
    logger.info("=" * 60)

    try:
        # Create LN client
        logger.info("Creating LN client 'command_sender'...")
        client = ln.client("command_sender")
        logger.info("✓ Client created")

        # Get message type
        logger.info("Getting message type 'set_mode'...")
        try:
            cmd_msg_type = client.get_message("set_mode", "outbound")
            logger.info("✓ Message type retrieved")
        except Exception as e:
            logger.error(f"❌ Could not get message type: {e}")
            logger.error("Make sure message definitions are compiled and ln_manager is running")
            return 1

        # Create publisher
        logger.info("Creating publisher on 'tc.set_mode'...")
        pub = client.get_publisher("tc.set_mode", cmd_msg_type)
        logger.info("✓ Publisher created")

        # Create command message
        logger.info(f"\n📤 Sending command: set_mode(mode={mode}, parameter={parameter})")
        msg = cmd_msg_type()

        try:
            msg.set_mode(mode)
            msg.set_parameter(parameter)
        except AttributeError as e:
            logger.warning(f"Field setter not found: {e}")
            logger.warning("Adjust script based on your message definition")

        # Publish
        pub.write(msg)
        logger.info("✅ Command sent successfully!")
        logger.info("Check TMTC application logs to verify command was processed")

        return 0

    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
