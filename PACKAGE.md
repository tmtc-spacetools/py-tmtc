# TMTC Python Package

Complete Python package for TM/TC (Telemetry/Telecommand) protocol handling with serial, CAN, and network interfaces.

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd py-tmtc

# Core only
pip install -e .

# With serial interface (pyserial)
pip install -e ".[serial]"

# Everything
pip install -e ".[all]"
```

## Quick Start

### 1. Using TMTC Core for Protocol Handling

```python
from tmtc.core import TMTCHandler

# Load protocol from YAML/JSON file
handler = TMTCHandler.from_file('protocol.yaml')

# Decode telemetry
tm_data = b'\xEB\x90...'  # Raw TM frame
messages = handler.decode_tm(tm_data)

for msg in messages:
    print(f"Message: {msg.name}")
    print(f"Fields: {msg.calibrated_values}")

# Encode telecommand
tc_frame = handler.encode_tc('set_mode', {'mode': 1, 'flags': 0})
```

### 2. Using Serial Interface

```python
from tmtc.interfaces.serial import SerialHandler, SerialConfig

# Configure serial port
config = SerialConfig(
    port='/dev/ttyUSB0',
    baudrate=115200,
    auto_reconnect=True
)

# Create handler
serial = SerialHandler(config)

# Add data callback
def on_data(data: bytes):
    print(f"Received: {data.hex()}")

serial.add_data_callback(on_data)

# Connect and start reading
serial.connect()
serial.start_async_read()
```

### 3. Using CAN Interface

```python
from tmtc.interfaces.can import CANFrame, CANHandler

# Create CAN handler
can_handler = CANHandler({'rx': 'can_rx', 'tx': 'can_tx'})

# Extract CAN frame from TM message
can_frame = can_handler.extract_can_frame_from_tm(tm_message)

print(f"CAN ID: 0x{can_frame.can_id:03X}")
print(f"Data: {can_frame.data.hex()}")
print(f"DLC: {can_frame.dlc}")
```

### 4. Using Frame Synchronizer

```python
from tmtc.core import FrameSynchronizer

# Create synchronizer
sync = FrameSynchronizer(
    sync_marker=b'\xEB\x90',
    length_offset=0,
    length_size=2,
    length_endian='big',
    header_size=3
)

# Process incoming data
frames = sync.add_data(raw_serial_data)

for frame in frames:
    # Process complete frame
    process_frame(frame)

# Get statistics
stats = sync.get_stats()
print(f"Frames found: {stats.frames_found}")
print(f"Sync errors: {stats.sync_errors}")
```

### 5. Complete Example: CAN TM Receiver

```python
from tmtc.core import TMTCHandler, FrameSynchronizer
from tmtc.interfaces.serial import SerialHandler, SerialConfig
from tmtc.interfaces.can import CANFrame, CANHandler

# Load configuration
config = SerialConfig(port='/dev/ttyUSB0', baudrate=115200)
tmtc = TMTCHandler.from_file('protocol.yaml')
can_handler = CANHandler({'rx': 'can_rx'})

# Create frame synchronizer
sync = FrameSynchronizer(
    sync_marker=b'\xEB\x90',
    length_offset=0,
    length_size=2,
    length_endian='big',
    header_size=3
)

# Set up serial handler
serial = SerialHandler(config)

def on_data(data: bytes):
    # Synchronize frames
    frames = sync.add_data(data)

    for frame in frames:
        # Decode TM
        messages = tmtc.decode_tm(frame)

        for msg in messages:
            if msg.name == 'can_rx':
                # Extract CAN frame
                can_frame = can_handler.extract_can_frame_from_tm(msg)
                print(f"CAN 0x{can_frame.can_id:03X}: {can_frame.data.hex()}")

serial.add_data_callback(on_data)
serial.connect()
serial.start_async_read()

# Keep running
try:
    while True:
        time.sleep(0.1)
except KeyboardInterrupt:
    serial.stop_async_read()
    serial.disconnect()
```

### 6. Using Configuration Files (YAML)

```yaml
# can_config.yaml
serial:
  port: /dev/ttyUSB0
  baudrate: 115200
  timeout: 1.0
  auto_reconnect: true

mode:
  framesync: true  # Use frame synchronization
  can: true        # Extract CAN frames

protocol_file: protocol.yaml

can:
  rx_message_name: can_rx
```

```python
# Load and use configuration
from examples.serial_tm_plotter.can_tm_plotter import CANTMConfig, CANTMReceiver

config = CANTMConfig.from_yaml('can_config.yaml')

def print_frame(can_frame, fields):
    if can_frame:
        print(f"CAN 0x{can_frame.can_id:03X}: {can_frame.data.hex()}")

receiver = CANTMReceiver(config=config, callback=print_frame)
receiver.run()
```

## Command-Line Tools

### CAN TM Plotter

```bash
# Using config file
can-tm-plotter --config can_config.yaml

# Using CLI arguments (backwards compatible)
can-tm-plotter --protocol protocol.yaml --port /dev/ttyUSB0 --baudrate 115200
```

## Package Structure

```
py-tmtc/
├── src/tmtc/
│   ├── __init__.py
│   ├── core/                  # Protocol handling
│   │   ├── protocol/          # Protocol definitions
│   │   ├── tm/                # Telemetry decoder
│   │   ├── tc/                # Telecommand encoder
│   │   ├── frame/             # Frame synchronization
│   │   ├── calibration/       # Calibration support
│   │   └── datatypes/         # Data type handling
│   └── interfaces/
│       ├── serial/            # Serial communication
│       ├── can/               # CAN frame handling
│       └── network/           # TCP/UDP networking
├── tests/
│   ├── core/                  # Core tests
│   └── interfaces/            # Interface tests
├── examples/
│   └── serial_tm_plotter/     # Example applications
│       ├── can_tm_plotter.py
│       ├── serial_tm_plotter.py
│       └── can_tm_config_example.yaml
└── pyproject.toml             # Package metadata
```

## Development

### Running Tests

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run all tests
pytest tests/

# Run tests for specific module
pytest tests/core/
pytest tests/interfaces/
```

### Code Formatting

```bash
# Format code with black
black .

# Lint with ruff
ruff check .
```

### Type Checking

```bash
# Run mypy
mypy src/tmtc/
```

## Dependencies

### Core Dependencies
- `pydantic>=2.0.0` - Data validation
- `pyyaml>=6.0` - YAML configuration support

### Optional Dependencies
- `pyserial>=3.5` - Serial communication (`pip install -e ".[serial]"`)

### Development Dependencies
- `pytest>=7.0.0` - Testing framework
- `black>=23.0.0` - Code formatting
- `mypy>=1.0.0` - Static type checking
- `matplotlib>=3.5.0` - Plotting (examples)

## Protocol Definition Format

TMTC uses YAML/JSON protocol definitions:

```yaml
protocol_name: MyProtocol
version: "1.0"
endianness: big

frame:
  sync_patterns:
    - pattern: "0xEB90"
      length: 2
  length:
    pos: 0
    length: 2
    type: uint16
  message_id:
    pos: 2
    length: 1
    type: uint8

messages:
  tm:
    "0x01":
      name: sensor_data
      length: 10
      payload:
        - name: temperature
          pos: 0
          length: 2
          type: int16
          unit: celsius
          calibration:
            slope: 0.01
            offset: 0.0
```

## License

MIT License - See LICENSE file for details

## Contributing

Contributions are welcome! Please see CONTRIBUTING.md for guidelines.

## Support

- Documentation: See README.md and QUICKSTART.md
- Issues: GitHub Issues
- Examples: Check `examples/` directory
