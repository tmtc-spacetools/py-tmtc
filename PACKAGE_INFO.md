# TMTC Python Package - Complete Information

## Package Overview

A single installable Python package (`tmtc`) that provides Telemetry/Telecommand protocol handling with serial, CAN, and network communication support.

## Package Structure

```
py-tmtc/
├── pyproject.toml             # Package metadata and configuration
├── MANIFEST.in                # Distribution file inclusion rules
├── PACKAGE.md                 # Detailed package documentation and API reference
├── QUICKSTART.md              # Quick start guide with examples
├── INSTALL_GUIDE.md           # Installation guide
├── PACKAGE_INFO.md            # This file - complete package information
│
├── src/tmtc/                  # Main package source
│   ├── __init__.py
│   ├── core/                  # Core protocol handling
│   │   ├── __init__.py
│   │   ├── protocol/          # Protocol definitions
│   │   ├── tm/                # Telemetry decoder
│   │   ├── tc/                # Telecommand encoder
│   │   ├── frame/             # Frame synchronization
│   │   │   └── synchronizer.py
│   │   ├── calibration/       # Calibration support
│   │   └── datatypes/         # Data type handling
│   └── interfaces/
│       ├── __init__.py
│       ├── serial/            # Serial communication
│       │   ├── __init__.py
│       │   ├── handler.py
│       │   ├── config.py
│       │   └── buffer.py
│       ├── can/               # CAN frame handling
│       │   ├── __init__.py
│       │   ├── frame.py
│       │   ├── handler.py
│       │   └── filter.py
│       └── network/           # TCP/UDP networking
│           ├── __init__.py
│           ├── handler.py
│           └── config.py
│
├── tests/
│   ├── core/                  # Core tests
│   └── interfaces/            # Interface tests
│
└── examples/
    ├── serial_tm_plotter/     # Serial/CAN example applications
    │   ├── can_tm_plotter.py
    │   ├── serial_tm_plotter.py
    │   └── can_tm_config_example.yaml
    └── network-tmtc/          # Network TM demo
        └── examples/
            ├── network_sender.py
            └── network_receiver.py
```

## Installation

### Recommended

```bash
pip install -e ".[all]"
```

### Options

| Command | Installs |
|---------|----------|
| `pip install -e .` | Core only |
| `pip install -e ".[serial]"` | Core + pyserial |
| `pip install -e ".[all]"` | Core + all extras |

## Verification

```bash
python3 -c "
from tmtc.core import TMTCHandler, FrameSynchronizer
from tmtc.interfaces.serial import SerialHandler
from tmtc.interfaces.can import CANFrame
from tmtc.interfaces.network import NetworkHandler
print('✓ All imports successful!')
"
```

Run tests:

```bash
pytest tests/
```

## Import Paths

| Module | Import |
|--------|--------|
| Core handler | `from tmtc.core import TMTCHandler` |
| Frame sync | `from tmtc.core import FrameSynchronizer` |
| Protocol loader | `from tmtc.core import ProtocolLoader` |
| Serial handler | `from tmtc.interfaces.serial import SerialHandler, SerialConfig` |
| CAN frame | `from tmtc.interfaces.can import CANFrame, CANHandler` |
| Network handler | `from tmtc.interfaces.network import NetworkHandler, NetworkConfig` |

## Key Features

### FrameSynchronizer

```python
from tmtc.core import FrameSynchronizer, SynchronizerStats

sync = FrameSynchronizer(
    sync_marker=b'\xEB\x90',
    length_offset=0,
    length_size=2,
    length_endian='big',
    header_size=3
)

frames = sync.add_data(raw_data)
stats = sync.get_stats()  # Returns SynchronizerStats dataclass
```

### Configuration File Support (can_tm_plotter)

```yaml
serial:
  port: /dev/ttyUSB0
  baudrate: 115200
  auto_reconnect: true

mode:
  framesync: true   # Use FrameSynchronizer
  can: true         # Extract CAN frames

protocol_file: protocol.yaml

can:
  rx_message_name: can_rx
```

Usage:
```bash
python3 examples/serial_tm_plotter/can_tm_plotter.py --config config.yaml
```

## Dependencies

### Core Dependencies
- `pydantic>=2.0.0` - Data validation
- `pyyaml>=6.0` - YAML configuration

### Optional Dependencies
- `pyserial>=3.5` - Serial communication (`[serial]` / `[all]`)

### Development Dependencies
- `pytest>=7.0.0` - Testing
- `black>=23.0.0` - Code formatting
- `mypy>=1.0.0` - Type checking
- `ruff>=0.1.0` - Linting

## Package Distribution

### Building Distribution Packages

```bash
# Install build tools
pip install build

# Build wheel and sdist
python3 -m build

# Output in dist/ directory:
#   - tmtc-0.1.0-py3-none-any.whl
#   - tmtc-0.1.0.tar.gz
```

### Publishing to PyPI

```bash
pip install twine
twine upload dist/*
```

## Quick Usage Examples

### Decode TM

```python
from tmtc.core import TMTCHandler

handler = TMTCHandler.from_file('protocol.yaml')
messages = handler.decode_tm(raw_data)

for msg in messages:
    print(f"{msg.name}: {msg.calibrated_values}")
```

### Serial Communication

```python
from tmtc.interfaces.serial import SerialHandler, SerialConfig

config = SerialConfig(port='/dev/ttyUSB0', baudrate=115200)
serial = SerialHandler(config)

serial.add_data_callback(lambda data: print(data.hex()))
serial.connect()
serial.start_async_read()
```

### CAN TM Receiver (CLI)

```bash
python3 examples/serial_tm_plotter/can_tm_plotter.py \
    --config examples/serial_tm_plotter/can_tm_config_example.yaml
```

## Testing

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=tmtc

# Code quality
black .
ruff check .
mypy src/tmtc/
```

## Documentation

- **PACKAGE.md** - Detailed API documentation and examples
- **QUICKSTART.md** - Quick start guide with common tasks
- **README.md** - Complete system documentation
- **INSTALL_GUIDE.md** - Installation guide

## License

MIT License - See LICENSE file for details
