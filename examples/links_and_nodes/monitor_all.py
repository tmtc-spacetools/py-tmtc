#!/usr/bin/env python3
"""
Monitor all TM messages from TMTC via Links-and-Nodes.

This script subscribes to multiple TM message types and displays
them in real-time.

Prerequisites:
    - ln_manager daemon running
    - links_and_nodes library installed
    - Message definitions compiled
    - TMTC application running with LN middleware enabled

Usage:
    python3 monitor_all.py
"""

import sys
import logging
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Monitor all TM messages via Links-and-Nodes."""
    try:
        import links_and_nodes as ln
    except ImportError:
        logger.error("❌ links_and_nodes library not found!")
        logger.error("Please install from submodules/links_and_nodes")
        logger.error("See LINKS_AND_NODES_HANDBOOK.md for instructions")
        return 1

    logger.info("=" * 60)
    logger.info("Links-and-Nodes TM Monitor")
    logger.info("=" * 60)

    try:
        # Create LN client
        logger.info("Creating LN client 'tm_monitor'...")
        client = ln.client("tm_monitor")
        logger.info("✓ Client created")

        # Subscribe to sensor_data
        subscribers = {}

        try:
            logger.info("Setting up subscriber for 'sensor_data'...")
            sensor_type = client.get_message("sensor_data", "inbound")
            sensor_sub = client.get_subscriber("tm.sensor_data", sensor_type)
            subscribers['sensor_data'] = sensor_sub
            logger.info("✓ Subscribed to tm.sensor_data")
        except Exception as e:
            logger.warning(f"Could not subscribe to sensor_data: {e}")

        try:
            logger.info("Setting up subscriber for 'housekeeping'...")
            hk_type = client.get_message("housekeeping", "inbound")
            hk_sub = client.get_subscriber("tm.housekeeping", hk_type)
            subscribers['housekeeping'] = hk_sub
            logger.info("✓ Subscribed to tm.housekeeping")
        except Exception as e:
            logger.warning(f"Could not subscribe to housekeeping: {e}")

        if not subscribers:
            logger.error("❌ No subscribers created - check message definitions")
            return 1

        logger.info(f"\n👀 Monitoring {len(subscribers)} TM topic(s)...")
        logger.info("Press Ctrl+C to stop\n")

        message_counts = {name: 0 for name in subscribers.keys()}
        last_status_time = time.time()

        try:
            while True:
                messages_received = False

                # Check sensor_data
                if 'sensor_data' in subscribers:
                    msg = subscribers['sensor_data'].read(timeout=0.01)
                    if msg is not None:
                        message_counts['sensor_data'] += 1
                        messages_received = True
                        try:
                            temp = msg.get_temperature()
                            pressure = msg.get_pressure()
                            humidity = msg.get_humidity()
                            logger.info(f"📊 sensor_data: temp={temp:.1f}°C, "
                                       f"pressure={pressure:.2f}hPa, humidity={humidity:.1f}%")
                        except AttributeError:
                            logger.info(f"📊 sensor_data message received")

                # Check housekeeping
                if 'housekeeping' in subscribers:
                    msg = subscribers['housekeeping'].read(timeout=0.01)
                    if msg is not None:
                        message_counts['housekeeping'] += 1
                        messages_received = True
                        try:
                            cpu = msg.get_cpu_usage()
                            memory = msg.get_memory_free()
                            uptime = msg.get_uptime()
                            logger.info(f"📊 housekeeping: CPU={cpu:.1f}%, "
                                       f"mem={memory}KB, uptime={uptime}s")
                        except AttributeError:
                            logger.info(f"📊 housekeeping message received")

                # Print status every 10 seconds
                current_time = time.time()
                if current_time - last_status_time >= 10:
                    logger.info(f"\n📈 Status: " +
                               ", ".join([f"{name}={count}"
                                        for name, count in message_counts.items()]))
                    last_status_time = current_time

                # Small delay if no messages
                if not messages_received:
                    time.sleep(0.1)

        except KeyboardInterrupt:
            logger.info("\n\n✅ Monitoring stopped")
            logger.info("Message counts:")
            for name, count in message_counts.items():
                logger.info(f"  {name}: {count}")

        return 0

    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
