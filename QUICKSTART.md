# TMTC Quick Start Guide

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd py-tmtc

# Install the package (with serial support)
pip install -e ".[all]"

# Core only (no pyserial dependency)
pip install -e .
```

## Verify Installation

```bash
python3 -c "from tmtc.core import TMTCHandler; print('✓ tmtc.core works!')"
python3 -c "from tmtc.interfaces.serial import SerialHandler; print('✓ serial works!')"
python3 -c "from tmtc.interfaces.can import CANFrame; print('✓ can works!')"
python3 -c "from tmtc.interfaces.network import NetworkHandler; print('✓ network works!')"
```

## Quick Examples

### 1. Decode TM Protocol

```python
from tmtc.core import TMTCHandler

# Load protocol
handler = TMTCHandler.from_file('protocol.yaml')

# Decode telemetry
raw_data = b'\xEB\x90\x00\x04\x01\x12\x34'
messages = handler.decode_tm(raw_data)

for msg in messages:
    print(f"{msg.name}: {msg.calibrated_values}")
```

### 2. Read Serial Port

```python
from tmtc.interfaces.serial import SerialHandler, SerialConfig
import time

config = SerialConfig(port='/dev/ttyUSB0', baudrate=115200)
serial = SerialHandler(config)

def on_data(data):
    print(f"Received: {data.hex()}")

serial.add_data_callback(on_data)
serial.connect()
serial.start_async_read()

try:
    while True:
        time.sleep(0.1)
except KeyboardInterrupt:
    serial.stop_async_read()
    serial.disconnect()
```

### 3. CAN TM Receiver (Using Config File)

Create `my_config.yaml`:
```yaml
serial:
  port: /dev/ttyUSB0
  baudrate: 115200
mode:
  framesync: true
  can: true
protocol_file: protocol.yaml
can:
  rx_message_name: can_rx
```

Run the receiver:
```bash
python3 examples/serial_tm_plotter/can_tm_plotter.py --config my_config.yaml
```

Or use CLI arguments:
```bash
python3 examples/serial_tm_plotter/can_tm_plotter.py \
    --protocol protocol.yaml \
    --port /dev/ttyUSB0 \
    --baudrate 115200
```

### 4. Frame Synchronization

```python
from tmtc.core import FrameSynchronizer

# Create synchronizer with your protocol's parameters
sync = FrameSynchronizer(
    sync_marker=b'\xEB\x90',
    length_offset=0,
    length_size=2,
    length_endian='big',
    header_size=3
)

# Process incoming data stream
raw_data = serial.read()
frames = sync.add_data(raw_data)

for frame in frames:
    # Each frame is a complete, synchronized message
    process_frame(frame)
```

## Protocol Definition Example

Create `protocol.yaml`:
```yaml
protocol_name: MyDevice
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
      name: can_rx
      length: 13
      payload:
        - name: can_id
          pos: 0
          length: 4
          type: uint32
        - name: dlc
          pos: 4
          length: 1
          type: uint8
        - name: data
          pos: 5
          length: 8
          type: uint8_array
```

## Common Tasks

### List Serial Ports
```python
from serial.tools import list_ports

for port in list_ports.comports():
    print(f"{port.device}: {port.description}")
```

### Check Protocol Validity
```python
from tmtc.core import ProtocolLoader

try:
    protocol = ProtocolLoader.load_from_file('protocol.yaml')
    print(f"✓ Protocol '{protocol.protocol_name}' loaded successfully")
    print(f"  TM messages: {len(protocol.tm_messages)}")
    print(f"  TC messages: {len(protocol.tc_messages)}")
except Exception as e:
    print(f"✗ Protocol error: {e}")
```

### Monitor Raw Serial Data
```python
from tmtc.interfaces.serial import SerialHandler, SerialConfig

config = SerialConfig(port='/dev/ttyUSB0', baudrate=115200)
serial = SerialHandler(config)

def print_hex(data):
    print(' '.join(f'{b:02X}' for b in data))

serial.add_data_callback(print_hex)
serial.connect()
serial.start_async_read()
```

## Troubleshooting

### Import Errors
```bash
# If you get "ModuleNotFoundError", ensure the package is installed
pip list | grep tmtc

# Reinstall
pip install -e ".[all]"
```

### Serial Port Permission Denied (Linux)
```bash
# Add user to dialout group
sudo usermod -a -G dialout $USER

# Or change permissions temporarily
sudo chmod 666 /dev/ttyUSB0
```

### Protocol Loading Errors
- Check YAML syntax with: `python3 -m yaml protocol.yaml`
- Validate required fields: protocol_name, endianness, messages
- Ensure file paths are correct

## Next Steps

- See [PACKAGE.md](PACKAGE.md) for detailed API documentation
- Check [examples/](examples/) for more examples
- Run `pytest tests/` to verify the installation
- See [README.md](README.md) for the full system documentation

## Getting Help

- Check the examples directory: `examples/serial_tm_plotter/`
- Look at test files: `tests/core/`, `tests/interfaces/`
- Read the source code docstrings
- Create an issue on GitHub
