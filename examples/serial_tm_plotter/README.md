# Serial TM Plotter

Receives serial data, processes TM frames using `tmtc.core` protocol definitions, and plots decoded field values in the console using real-time ASCII graphs.

This example is equivalent in functionality to `network_receiver.py` but designed for serial CAN input.

## Features

- **Serial Reception**: Asynchronous serial data reception using `serial-interface`
- **Frame Synchronization**: Automatic sync marker detection and frame extraction
- **TM Decoding**: Protocol-based decoding using `tmtc.core` with calibration support
- **Real-time Plotting**: ASCII graphs showing field values over time
- **Configurable**: Plot specific fields, customize display, adjust refresh rate

## Data Flow

```
Serial Port
    │
    ▼
SerialHandler (async read)
    │
    ▼
FrameSynchronizer (sync marker detection)
    │
    ▼
TMTCHandler (protocol decode + calibration)
    │
    ▼
MultiFieldPlotter (ASCII visualization)
    │
    ▼
Terminal Display
```

## Requirements

Install the required packages:

```bash
# From the tmtc root directory
pip install -e ".[all]"
```

## Testing Without Hardware

Use virtual serial ports to test the plotter without physical hardware:

```bash
# Terminal 1: Create virtual serial port pair
socat -d -d pty,raw,echo=0,link=/tmp/ttyV0 pty,raw,echo=0,link=/tmp/ttyV1

# Terminal 2: Run the test data generator
cd examples/serial_tm_plotter
python3 test_data_generator.py --port /tmp/ttyV0 --rate 10

# Terminal 3: Run the plotter
cd examples/serial_tm_plotter
python3 serial_tm_plotter.py --protocol serial_tm_protocol.json --port /tmp/ttyV1
```

The test_data_generator.py generates simulated sensor data with realistic variations.

## Usage

### Basic Usage

```bash
# Auto-detect and plot all numeric fields
python serial_tm_plotter.py --protocol serial_tm_protocol.json --port /dev/ttyUSB0

# Specify baud rate
python serial_tm_plotter.py --protocol serial_tm_protocol.json --port /dev/ttyUSB0 --baudrate 500000
```

### Plot Specific Fields

```bash
# Plot only temperature and voltage
python serial_tm_plotter.py --protocol serial_tm_protocol.json --port /dev/ttyUSB0 \
    --fields temperature,voltage
```

### Use Plot Configuration File

```bash
# Use detailed plot configuration with ranges and units
python serial_tm_plotter.py --protocol serial_tm_protocol.json --port /dev/ttyUSB0 \
    --plot-config plot_config.json
```

### Customize Display

```bash
# Wider plots, faster refresh
python serial_tm_plotter.py --protocol serial_tm_protocol.json --port /dev/ttyUSB0 \
    --width 80 --height 10 --refresh 0.2
```

## Command Line Options

| Option | Default | Description |
|--------|---------|-------------|
| `--protocol`, `-p` | (required) | Path to protocol JSON file |
| `--port` | (required) | Serial port (e.g., /dev/ttyUSB0, COM3) |
| `--baudrate`, `-b` | 115200 | Serial baud rate |
| `--fields`, `-f` | (all) | Comma-separated list of fields to plot |
| `--plot-config` | (none) | Path to plot configuration JSON/YAML |
| `--width`, `-w` | 60 | Plot width in characters |
| `--height` | 6 | Plot height in lines |
| `--refresh`, `-r` | 0.5 | Display refresh rate (seconds) |
| `--debug`, `-d` | false | Enable debug logging |

## Configuration Files

### Protocol File (serial_tm_protocol.json)

Defines the TM/TC protocol structure:

```json
{
  "protocol_name": "SerialTMDemo",
  "frame": {
    "sync_patterns": [{"pattern": "0xEB90", "length": 2}],
    "length": {"pos": 0, "length": 2, "type": "uint16", "endianness": "big"},
    "message_id": {"pos": 2, "length": 1, "type": "uint8"}
  },
  "messages": {
    "tm": {
      "0x0010": {
        "name": "sensor_data",
        "length": 16,
        "payload": [
          {"name": "temperature", "pos": 4, "length": 2, "type": "int16",
           "calibration": {"slope": 0.01, "offset": 0.0}}
        ]
      }
    }
  }
}
```

**Frame structure:** `[sync(2)] [length(2)] [msg_id(1)] [payload(n)]`

The length field enables frame synchronization independent of message definitions, allowing unknown message IDs to be properly framed.

### Plot Configuration File (plot_config.json)

Customizes plot appearance:

```json
{
  "plot_fields": [
    {
      "name": "temperature",
      "title": "Temperature",
      "min": -40,
      "max": 85,
      "unit": "C"
    }
  ]
}
```

## Example Output

```
======================================================================
Serial TM Plotter - /dev/ttyUSB0
======================================================================
Frame rate: 10.2 Hz | Frames: 1234 | Messages: 1234 | Errors: 0
Bytes received: 24680 | Sync errors: 0
----------------------------------------------------------------------

Latest values:
  timestamp: 123456
  temperature: 25.5000
  voltage: 12.3400
  current: 1.2300
  pressure: 101325.0000

┌─ Temperature: 25.50 C ─────────────────────────────────────────┐
│                                                            █   │
│                                                          ▆ █   │
│                                                    ▃   ▃ █ █   │
│ ▁ ▁   ▁ ▁ ▂ ▂ ▃ ▃ ▄ ▄ ▅ ▅ ▆ ▆ ▇ █ █ █ █ █ █ █ █ █ █ █ █ █   │
│                                                                │
│                                                                │
└─ min:-40.0 max:85.0 ───────────────────────────────────────────┘
┌─ Bus Voltage: 12.34 V ─────────────────────────────────────────┐
│ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █   │
│ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █   │
│ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █ █   │
│ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅ ▅   │
│                                                                │
│                                                                │
└─ min:0.0 max:36.0 ─────────────────────────────────────────────┘

----------------------------------------------------------------------
Press Ctrl+C to stop
```

## Architecture

The example demonstrates the same architectural patterns as `network_receiver.py`:

1. **Callback-based Reception**: Serial data arrives via `add_data_callback()`
2. **Frame Synchronization**: `FrameSynchronizer` extracts complete frames
3. **Protocol Decoding**: `TMTCHandler.decode_tm()` decodes with calibration
4. **Visualization Loop**: Main loop updates display at configured rate

### Comparison with network_receiver.py

| Aspect | network_receiver.py | serial_tm_plotter.py |
|--------|---------------------|----------------------|
| Input | TCP socket | Serial port |
| Handler | NetworkHandler | SerialHandler |
| Sync | FrameSynchronizer | FrameSynchronizer |
| Decode | TMTCHandler | TMTCHandler |
| Display | Frame structure viz | ASCII plots |

## Extending

### Adding Custom Field Types

```python
# In _process_decoded_message()
if field_name == 'status':
    # Custom handling for status flags
    status_str = decode_status_flags(value)
    logger.info(f"Status: {status_str}")
```

### Adding CAN Frame Extraction

To extract CAN frames from the TM stream (like can-plotter):

```python
from tmtc.interfaces.can import CANFrame

# After decoding TM message
if msg.name == 'can_rx':
    can_frame = CANFrame(
        can_id=msg['can_id'],
        data=bytes(msg['data']),
        dlc=msg['dlc']
    )
    # Process CAN frame...
```

## Troubleshooting

### No Data Received
- Check serial port permissions: `sudo chmod 666 /dev/ttyUSB0`
- Verify baud rate matches the transmitter
- Check cable connections

### Sync Errors Increasing
- Verify sync pattern in protocol matches transmitted data
- Check for noise on the serial line
- Reduce baud rate if errors persist

### Decode Errors
- Verify protocol JSON matches the transmitted format
- Check message IDs are correct
- Enable debug mode: `--debug`
