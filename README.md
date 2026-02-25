# py-tmtc

A Python library for Telemetry/Telecommand (TM/TC) protocol handling with serial, CAN, and network communication support.

## 📦 Package Overview

A single installable Python package (`tmtc`) with the following sub-modules:

| Module | Import path | Description |
|--------|-------------|-------------|
| **core** | `tmtc.core` | Protocol encoding/decoding, calibration, frame sync |
| **serial** | `tmtc.interfaces.serial` | Cross-platform serial communication |
| **can** | `tmtc.interfaces.can` | CAN frame handling (software layer) |
| **network** | `tmtc.interfaces.network` | TCP/UDP network communication |

**Examples:**
| Example | Location | Description |
|---------|----------|-------------|
| serial_tm_plotter | `examples/serial_tm_plotter/` | Serial TM plotter, CAN plotter |
| network-tmtc | `examples/network-tmtc/` | Network TM sender/receiver demos |

## ⚡ Quick Start

```bash
git clone <repository-url>
cd py-tmtc
pip install -e ".[all]"
```

Verify:
```bash
python3 -c "from tmtc.core import TMTCHandler; print('ok')"
```

## 🚀 Installation

### Prerequisites

- **Python 3.8+**

### Install

```bash
# Core only
pip install -e .

# With serial interface (pyserial)
pip install -e ".[serial]"

# Everything (recommended)
pip install -e ".[all]"
```

### Run Examples

**Serial TM Plotter:**
```bash
cd examples/serial_tm_plotter
python3 serial_tm_plotter.py --protocol serial_tm_protocol.json --port /dev/ttyUSB0
```

**Network Demo (two terminals):**
```bash
# Terminal 1 - Receiver
python3 examples/network-tmtc/examples/network_receiver.py

# Terminal 2 - Sender
python3 examples/network-tmtc/examples/network_sender.py
```

## 🎨 Features

### Core Library

- **Protocol Handler** - Flexible JSON/YAML-defined TM/TC protocols
- **Frame Synchronization** - Sync marker detection and frame extraction
- **Calibration** - Polynomial and linear calibration curves
- **Bit-field Support** - Sub-byte field packing/unpacking

### Serial Interface

- Cross-platform (Linux, Windows, macOS)
- Async read with callbacks
- Auto-reconnect support
- Ring buffer for efficient data handling

### CAN Interface

- CAN frame encoding/decoding (standard and extended IDs)
- CAN-FD support
- Configurable ID filters

### Network Interface

- TCP and UDP support
- Server and client roles
- Auto-reconnect for clients

## 📋 Architecture

```
Application
    │
    ▼
TMTCHandler (protocol decode / TC encode)
    │
    ▼
FrameSynchronizer (sync marker detection)
    │
    ▼
SerialHandler / NetworkHandler / CANHandler
    │
    ▼
Hardware / Network
```

## 📊 Key Capabilities

### Protocol Definition (JSON)

```json
{
  "protocol_name": "MyProtocol",
  "messages": {
    "tm": {
      "0x0100": {
        "name": "sensor_data",
        "payload": [
          {"type": "float32", "name": "temperature"},
          {"type": "uint16", "name": "pressure"}
        ]
      }
    }
  }
}
```

### Calibration

```json
{
  "calibrations": {
    "temperature": {
      "type": "polynomial",
      "coefficients": [0, 0.1, 0]
    }
  }
}
```

### CAN Frame Handling

```python
from tmtc.interfaces.can import CANFrame, CANHandler

frame = CANFrame(can_id=0x123, data=b'\x01\x02\x03', dlc=3)
```

## 🎓 Use Cases

1. **Satellite Ground Station** - Monitor telemetry, send commands
2. **Vehicle Testing** - CAN bus monitoring and logging
3. **Industrial IoT** - Serial device monitoring
4. **Robotics** - Real-time control and telemetry
5. **Research Projects** - Custom protocol handling

## 🧪 Testing

```bash
# Run all tests
pytest tests/

# Run specific module tests
pytest tests/core/
pytest tests/interfaces/
```

## 🐛 Troubleshooting

### Import Error

```bash
# Reinstall the package
pip install -e ".[all]" --force-reinstall
```

### Serial Port Access Denied (Linux)

```bash
sudo usermod -a -G dialout $USER
# Logout and login again
```

## 📚 Documentation

- [QUICKSTART.md](QUICKSTART.md) - Quick start with code examples
- [PACKAGE.md](PACKAGE.md) - Detailed API documentation
- [INSTALL_GUIDE.md](INSTALL_GUIDE.md) - Installation guide

## 🤝 Contributing

1. Follow existing patterns
2. Add tests for new features
3. Update documentation
4. Submit changes

## 📄 License

MIT License - see LICENSE file for details

---

**Version**: 0.1.0
