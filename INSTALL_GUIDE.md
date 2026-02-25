# TMTC Installation Guide

## Quick Start

```bash
# Clone the repository
git clone <repository-url>
cd py-tmtc

# Install with all extras (recommended)
pip install -e ".[all]"

# Or core only (no pyserial)
pip install -e .
```

## Important Notes

### 1. Virtual Environment

Using a virtual environment is recommended.

```bash
# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate       # Linux/Mac
.venv\Scripts\activate          # Windows

# Then install
pip install -e ".[all]"
```

### 2. Editable Installation

The package is installed in "editable" mode (`-e` flag), meaning:
- Changes to source code are immediately available
- No need to reinstall after modifying code
- Perfect for development

### 3. Extras

| Extra | Installs | Use when |
|-------|----------|----------|
| *(none)* | core only | No serial port needed |
| `serial` | pyserial | Using `tmtc.interfaces.serial` |
| `all` | pyserial | Full feature set |

## Installation Methods

### Method 1: Single command (Recommended)

```bash
pip install -e ".[all]"
```

### Method 2: With virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[all]"
```

### Method 3: Core only

```bash
pip install -e .
```

## Verification

### Quick Test

```bash
python3 -c "
from tmtc.core import TMTCHandler, FrameSynchronizer
from tmtc.interfaces.serial import SerialHandler
from tmtc.interfaces.can import CANFrame
from tmtc.interfaces.network import NetworkHandler
print('✓ All imports successful!')
"
```

### Run Tests

```bash
pytest tests/
```

### Check Installed Package

```bash
pip show tmtc
```

Expected output:
```
Name: tmtc
Version: 0.1.0
Location: /path/to/py-tmtc/src
```

## Running Examples

### CAN TM Plotter

```bash
# Using config file
python3 examples/serial_tm_plotter/can_tm_plotter.py \
    --config examples/serial_tm_plotter/can_tm_config_example.yaml

# Using CLI arguments
python3 examples/serial_tm_plotter/can_tm_plotter.py \
    --protocol examples/serial_tm_plotter/can_tm_protocol.yaml \
    --port /dev/ttyUSB0 \
    --baudrate 115200
```

### Serial TM Plotter

```bash
python3 examples/serial_tm_plotter/serial_tm_plotter.py \
    --protocol examples/serial_tm_plotter/serial_tm_protocol.yaml \
    --port /dev/ttyUSB0 \
    --plot-config examples/serial_tm_plotter/plot_config.json
```

### Network Demo

```bash
# Terminal 1: Start receiver
python3 examples/network-tmtc/examples/network_receiver.py \
    --protocol examples/network-tmtc/examples/network_protocol.json

# Terminal 2: Start sender
python3 examples/network-tmtc/examples/network_sender.py \
    --protocol examples/network-tmtc/examples/network_protocol.json
```

## Troubleshooting

### "ModuleNotFoundError: No module named 'tmtc'"

**Solution:** Ensure the package is installed:
```bash
pip install -e ".[all]"
```

### Serial Port Permission Denied (Linux)

```bash
# Add user to dialout group
sudo usermod -a -G dialout $USER
# Logout and login again
```

### "No module named 'serial'"

**Solution:** Install with the serial extra:
```bash
pip install -e ".[serial]"
```

### Package Not Found After Installation

Check you're using the correct Python:
```bash
python3 -c "import sys; print(sys.executable)"
pip show tmtc
```

Reinstall if needed:
```bash
pip install -e ".[all]" --force-reinstall
```

## Development Workflow

### After Making Changes

No reinstallation needed — editable mode means changes are immediately available:

```bash
# Edit source code
vim src/tmtc/core/frame/synchronizer.py

# Use immediately (no reinstall needed)
python3 -c "from tmtc.core import FrameSynchronizer"
```

### Running Tests

```bash
# Run all tests
pytest tests/

# Run specific module tests
pytest tests/core/
pytest tests/interfaces/
```

### Code Formatting

```bash
# Format code
black .

# Lint code
ruff check .
```

## Next Steps

- See [QUICKSTART.md](QUICKSTART.md) for usage examples
- See [PACKAGE.md](PACKAGE.md) for API documentation
- Check [examples/](examples/) for example scripts
- Run `pytest tests/` to verify everything works
