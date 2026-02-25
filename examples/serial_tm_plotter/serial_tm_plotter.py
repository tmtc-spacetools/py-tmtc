#!/usr/bin/env python3
"""
Serial TM Plotter - Receives serial CAN data, processes TM frames, and plots in console.

This example demonstrates the complete data flow:
1. Receive raw bytes over serial
2. Synchronize and extract TM frames
3. Decode TM messages using tmtc-core protocol
4. Plot decoded field values in real-time ASCII graphs

Equivalent in functionality to the network_receiver loop but for serial CAN input.
"""

import argparse
import json
import logging
import signal
import sys
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from tmtc.interfaces.serial import SerialHandler, SerialConfig
from tmtc.core import TMTCHandler, FrameSynchronizer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)


# ============================================================================
# ASCII Plotter (equivalent to can-plotter functionality)
# ============================================================================

class AsciiPlotter:
    """Real-time ASCII plotter for terminal display."""

    CHARS = ['▁', '▂', '▃', '▄', '▅', '▆', '▇', '█']

    def __init__(
        self,
        width: int = 60,
        height: int = 8,
        min_val: float = 0,
        max_val: float = 100,
        title: str = "Data",
        unit: str = ""
    ):
        self.width = width
        self.height = height
        self.min_val = min_val
        self.max_val = max_val
        self.title = title
        self.unit = unit
        self.data: deque = deque(maxlen=width)
        self.auto_scale = (min_val == max_val)

    def add_value(self, value: float):
        """Add a single value to the plot."""
        self.data.append(value)
        if self.auto_scale and len(self.data) > 1:
            self.min_val = min(self.data)
            self.max_val = max(self.data)
            if self.min_val == self.max_val:
                self.min_val -= 1
                self.max_val += 1

    def _scale_value(self, value: float) -> int:
        """Scale a value to plot height."""
        if self.max_val == self.min_val:
            return self.height // 2
        normalized = (value - self.min_val) / (self.max_val - self.min_val)
        normalized = max(0, min(1, normalized))
        return int(normalized * (self.height - 1))

    def _get_char(self, value: float) -> str:
        """Get the appropriate character for a value."""
        if self.max_val == self.min_val:
            return self.CHARS[len(self.CHARS) // 2]
        normalized = (value - self.min_val) / (self.max_val - self.min_val)
        normalized = max(0, min(1, normalized))
        idx = int(normalized * (len(self.CHARS) - 1))
        return self.CHARS[idx]

    def render(self) -> str:
        """Render the plot as a string."""
        if not self.data:
            return f"  {self.title}: No data yet..."

        lines = []
        plot_data = list(self.data)

        # Pad data to fill width
        while len(plot_data) < self.width:
            plot_data.insert(0, self.min_val)
        plot_data = plot_data[-self.width:]

        # Title line
        current_val = plot_data[-1] if plot_data else 0
        unit_str = f" {self.unit}" if self.unit else ""
        title_line = f"┌─ {self.title}: {current_val:.2f}{unit_str} "
        title_line += "─" * (self.width - len(title_line) + 3) + "┐"
        lines.append(title_line)

        # Plot rows (top to bottom)
        for row in range(self.height - 1, -1, -1):
            line = "│"
            for value in plot_data:
                scaled = self._scale_value(value)
                if scaled == row:
                    line += self._get_char(value)
                elif scaled > row:
                    line += '█'
                else:
                    line += ' '
            line += "│"
            lines.append(line)

        # Bottom with min/max
        bottom = f"└─ min:{self.min_val:.1f} max:{self.max_val:.1f} "
        bottom += "─" * (self.width - len(bottom) + 3) + "┘"
        lines.append(bottom)

        return '\n'.join(lines)


class MultiFieldPlotter:
    """Manages multiple field plotters for TM message visualization."""

    def __init__(self, width: int = 60, height: int = 6):
        self.width = width
        self.height = height
        self.plotters: Dict[str, AsciiPlotter] = {}
        self.field_configs: Dict[str, Dict[str, Any]] = {}

    def configure_field(
        self,
        field_name: str,
        min_val: float = 0,
        max_val: float = 100,
        unit: str = "",
        title: Optional[str] = None
    ):
        """Configure a field for plotting."""
        self.field_configs[field_name] = {
            'min_val': min_val,
            'max_val': max_val,
            'unit': unit,
            'title': title or field_name
        }

    def add_value(self, field_name: str, value: float):
        """Add a value to a specific field's plotter."""
        if field_name not in self.plotters:
            config = self.field_configs.get(field_name, {})
            self.plotters[field_name] = AsciiPlotter(
                width=self.width,
                height=self.height,
                min_val=config.get('min_val', value - 10),
                max_val=config.get('max_val', value + 10),
                title=config.get('title', field_name),
                unit=config.get('unit', '')
            )
        self.plotters[field_name].add_value(value)

    def render(self) -> str:
        """Render all field plots."""
        if not self.plotters:
            return "No data received yet..."
        return '\n'.join(p.render() for p in self.plotters.values())


# ============================================================================
# Frame Synchronizer (equivalent to network_receiver functionality)
# ============================================================================

# ============================================================================
# Serial TM Receiver (main class - equivalent to network loop)
# ============================================================================

@dataclass
class PlotConfig:
    """Configuration for a plottable field."""
    field_name: str
    min_val: float = 0.0
    max_val: float = 100.0
    unit: str = ""
    title: str = ""


class SerialTMPlotter:
    """
    Receives TM frames over serial, decodes them, and plots values.

    This is the main class that combines:
    - Serial reception (like can-plotter)
    - Frame synchronization and TM decoding (like network_receiver)
    - Real-time ASCII plotting
    """

    def __init__(
        self,
        protocol_file: str,
        port: str,
        baudrate: int = 115200,
        plot_fields: Optional[List[PlotConfig]] = None,
        plot_width: int = 60,
        plot_height: int = 6,
        refresh_rate: float = 0.5
    ):
        """
        Initialize the Serial TM Plotter.

        Args:
            protocol_file: Path to protocol JSON file
            port: Serial port (e.g., /dev/ttyUSB0, COM3)
            baudrate: Serial baud rate
            plot_fields: List of fields to plot (None = auto-detect numeric fields)
            plot_width: Width of ASCII plots
            plot_height: Height of each plot
            refresh_rate: Display refresh rate in seconds
        """
        # Load protocol
        protocol_path = Path(protocol_file)
        if not protocol_path.exists():
            raise FileNotFoundError(f"Protocol file not found: {protocol_file}")

        logger.info(f"Loading protocol from {protocol_file}")
        self.tmtc_handler = TMTCHandler.from_file(str(protocol_path))
        self.protocol_def = self.tmtc_handler.protocol

        # Extract sync pattern from protocol for display
        frame_config = self.protocol_def.frame_config
        if frame_config and frame_config.sync_patterns:
            sync_pattern = frame_config.sync_patterns[0]
            self.sync_marker = sync_pattern.bytes_value
        else:
            self.sync_marker = b'\xEB\x90'

        # Frame synchronizer configuration
        # Default: length field at pos 0 (after sync), 2 bytes, big-endian
        # Header size includes length field + message_id
        length_offset = 0
        length_size = 2
        length_endian = 'big'
        header_size = 3  # length(2) + msg_id(1)

        # Create frame synchronizer (length-field based, protocol-agnostic)
        self.synchronizer = FrameSynchronizer(
            sync_marker=self.sync_marker,
            length_offset=length_offset,
            length_size=length_size,
            length_endian=length_endian,
            header_size=header_size
        )

        # Serial configuration
        self.serial_config = SerialConfig(
            port=port,
            baudrate=baudrate,
            buffer_size=1024 * 1024,
            auto_reconnect=True
        )
        self.serial_handler = SerialHandler(self.serial_config)

        # Plotting
        self.plotter = MultiFieldPlotter(width=plot_width, height=plot_height)
        self.plot_fields = plot_fields
        self.refresh_rate = refresh_rate

        # Configure plot fields if provided
        if plot_fields:
            for pf in plot_fields:
                self.plotter.configure_field(
                    pf.field_name,
                    min_val=pf.min_val,
                    max_val=pf.max_val,
                    unit=pf.unit,
                    title=pf.title or pf.field_name
                )

        # State
        self.running = False
        self.frame_count = 0
        self.last_frame_time: Optional[float] = None
        self.last_display_time: float = 0
        self.decoded_values: Dict[str, Any] = {}

        # Statistics
        self.bytes_received = 0
        self.messages_decoded = 0
        self.decode_errors = 0

    def start(self) -> bool:
        """Start the receiver."""
        logger.info("=" * 70)
        logger.info("Serial TM Plotter Starting")
        logger.info("=" * 70)
        logger.info(f"Protocol: {self.protocol_def.protocol_name}")
        logger.info(f"Port: {self.serial_config.port} @ {self.serial_config.baudrate} baud")
        logger.info(f"Sync marker: 0x{self.sync_marker.hex().upper()}")
        logger.info(f"TM messages defined: {len(self.protocol_def.tm_messages)}")
        logger.info("=" * 70)

        # Register serial callback
        self.serial_handler.add_data_callback(self._on_serial_data)

        # Connect
        logger.info("\nConnecting to serial port...")
        if not self.serial_handler.connect():
            logger.error(f"Failed to connect to {self.serial_config.port}")
            return False

        logger.info("Connected - Starting async read...")
        self.serial_handler.start_async_read()

        self.running = True
        logger.info("Receiver running. Press Ctrl+C to stop\n")
        return True

    def stop(self):
        """Stop the receiver."""
        logger.info("\nStopping receiver...")
        self.running = False

        if self.serial_handler:
            self.serial_handler.stop_async_read()
            self.serial_handler.disconnect()

        logger.info("Receiver stopped")

    def _on_serial_data(self, data: bytes):
        """Handle received serial data."""
        self.bytes_received += len(data)

        # Synchronize frames using length-field based synchronizer
        # This works even for undefined message IDs
        frames = self.synchronizer.add_data(data)

        # Process each synchronized frame
        for frame in frames:
            self._process_frame(frame)

    def _process_frame(self, frame: bytes):
        """Process a synchronized TM frame."""
        self.frame_count += 1

        try:
            # Try to decode using tmtc-core (if message is defined)
            messages = self.tmtc_handler.decode_tm(frame)

            for msg in messages:
                self.messages_decoded += 1
                self._process_decoded_message(msg)

        except Exception as e:
            self.decode_errors += 1
            logger.debug(f"Decode error for frame {frame.hex()}: {e}")

    def _process_decoded_message(self, msg):
        """Process a decoded TM message and update plots."""
        configured_names = [pf.field_name for pf in self.plot_fields] if self.plot_fields else None

        # Extract field values (bitfields are already expanded by tmtc-core)
        for field_name in msg.keys():
            if field_name.startswith('_'):
                continue

            value = msg[field_name]
            self.decoded_values[field_name] = value

            # Convert booleans to numeric for plotting
            if isinstance(value, bool):
                numeric_value = float(value)
                if configured_names is None:
                    self.plotter.add_value(field_name, numeric_value)
                elif field_name in configured_names:
                    self.plotter.add_value(field_name, numeric_value)
            # Only plot numeric values
            elif isinstance(value, (int, float)):
                if configured_names is None:
                    self.plotter.add_value(field_name, float(value))
                elif field_name in configured_names:
                    self.plotter.add_value(field_name, float(value))

    def _display_status(self):
        """Display current status and key-value pairs."""
        # Clear screen and move to top
        print("\033[2J\033[H", end="")

        # Header
        print("=" * 70)
        print(f"Serial TM Plotter - {self.serial_config.port}")
        print("=" * 70)

        # Statistics
        current_time = time.time()
        if self.last_frame_time:
            rate = 1.0 / (current_time - self.last_frame_time) if (current_time - self.last_frame_time) > 0 else 0
            print(f"Frame rate: {rate:.1f} Hz | ", end="")
        print(f"Frames: {self.frame_count} | Messages: {self.messages_decoded} | Errors: {self.decode_errors}")
        print(f"Bytes received: {self.bytes_received} | Sync errors: {self.synchronizer.sync_errors}")
        print("-" * 70)

        # Key-value pairs
        if self.decoded_values:
            for name, value in self.decoded_values.items():
                if isinstance(value, float):
                    print(f"{name}: {value:.4f}")
                else:
                    print(f"{name}: {value}")
        else:
            print("No data received yet...")

        print("-" * 70)
        print("Press Ctrl+C to stop")

        self.last_frame_time = current_time

    def run(self):
        """Main receiver loop (equivalent to network_receiver loop)."""
        if not self.start():
            return 1

        # Setup signal handler
        def signal_handler(sig, frame):
            self.running = False

        signal.signal(signal.SIGINT, signal_handler)

        try:
            while self.running:
                # Update display periodically
                current_time = time.time()
                if current_time - self.last_display_time >= self.refresh_rate:
                    self._display_status()
                    self.last_display_time = current_time

                time.sleep(0.05)  # Small sleep to prevent CPU spin

        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

            # Final statistics
            print("\n" + "=" * 70)
            print("Final Statistics")
            print("=" * 70)
            print(f"Total bytes received: {self.bytes_received}")
            print(f"Total frames synchronized: {self.frame_count}")
            print(f"Total messages decoded: {self.messages_decoded}")
            print(f"Decode errors: {self.decode_errors}")

            sync_stats = self.synchronizer.get_stats()
            print(f"Sync errors (bytes discarded): {sync_stats['sync_errors']}")
            print(f"Buffer remaining: {sync_stats['buffer_size']} bytes")
            print("=" * 70)

        return 0


# ============================================================================
# Configuration loading
# ============================================================================

def load_plot_config(config_file: str) -> List[PlotConfig]:
    """Load plot configuration from YAML/JSON file."""
    with open(config_file, 'r') as f:
        if config_file.endswith('.yaml') or config_file.endswith('.yml'):
            import yaml
            config = yaml.safe_load(f)
        else:
            config = json.load(f)

    plot_fields = []
    for field_cfg in config.get('plot_fields', []):
        plot_fields.append(PlotConfig(
            field_name=field_cfg['name'],
            min_val=field_cfg.get('min', 0),
            max_val=field_cfg.get('max', 100),
            unit=field_cfg.get('unit', ''),
            title=field_cfg.get('title', '')
        ))

    return plot_fields


# ============================================================================
# Main entry point
# ============================================================================

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Serial TM Plotter - Receive TM frames over serial and plot values',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with auto-detected fields
  serial_tm_plotter.py --protocol protocol.json --port /dev/ttyUSB0

  # Specify baud rate and refresh rate
  serial_tm_plotter.py --protocol protocol.json --port COM3 --baudrate 500000 --refresh 0.2

  # Plot specific fields only
  serial_tm_plotter.py --protocol protocol.json --port /dev/ttyUSB0 --fields temperature,voltage

  # Use plot configuration file
  serial_tm_plotter.py --protocol protocol.json --port /dev/ttyUSB0 --plot-config plots.json
        """
    )

    parser.add_argument(
        '--protocol', '-p',
        required=True,
        help='Path to protocol JSON file'
    )
    parser.add_argument(
        '--port',
        required=True,
        help='Serial port (e.g., /dev/ttyUSB0, COM3)'
    )
    parser.add_argument(
        '--baudrate', '-b',
        type=int,
        default=115200,
        help='Serial baud rate (default: 115200)'
    )
    parser.add_argument(
        '--fields', '-f',
        help='Comma-separated list of fields to plot (default: all numeric)'
    )
    parser.add_argument(
        '--plot-config',
        help='Path to plot configuration file (JSON/YAML)'
    )
    parser.add_argument(
        '--width', '-w',
        type=int,
        default=60,
        help='Plot width in characters (default: 60)'
    )
    parser.add_argument(
        '--height',
        type=int,
        default=6,
        help='Plot height in lines (default: 6)'
    )
    parser.add_argument(
        '--refresh', '-r',
        type=float,
        default=0.5,
        help='Display refresh rate in seconds (default: 0.5)'
    )
    parser.add_argument(
        '--debug', '-d',
        action='store_true',
        help='Enable debug logging'
    )

    args = parser.parse_args()

    # Set logging level
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # Load plot configuration
    plot_fields = None
    if args.plot_config:
        plot_fields = load_plot_config(args.plot_config)
    elif args.fields:
        # Simple field list from command line
        plot_fields = [PlotConfig(field_name=f.strip()) for f in args.fields.split(',')]

    # Create and run plotter
    plotter = SerialTMPlotter(
        protocol_file=args.protocol,
        port=args.port,
        baudrate=args.baudrate,
        plot_fields=plot_fields,
        plot_width=args.width,
        plot_height=args.height,
        refresh_rate=args.refresh
    )

    return plotter.run()


if __name__ == '__main__':
    sys.exit(main())