# TM/TC Data Simulation and Virtual Serial Port Guide

## Overview

This guide shows you how to:
1. Create virtual serial ports for testing
2. Run the test data generator
3. Receive and visualize the simulated data

## Quick Start

### 1. Create Virtual Serial Port (Linux/macOS)

```bash
# Install socat if not already installed
# Ubuntu/Debian: sudo apt-get install socat
# macOS: brew install socat

# Terminal 1: Create virtual serial port pair
socat -d -d pty,raw,echo=0 pty,raw,echo=0

# Output will show two devices, for example:
# 2024/02/02 15:30:00 socat[12345] N PTY is /dev/pts/3
# 2024/02/02 15:30:00 socat[12345] N PTY is /dev/pts/4
# Note: Keep this terminal open!
```

### 2. Run Data Generator

```bash
# Terminal 2: Start data generator on first port
cd examples/serial_tm_plotter

# Using virtual environment
../../.pyenv/bin/python3 test_data_generator.py \
    --port /dev/pts/3 \
    --protocol serial_tm_protocol.yaml \
    --config generator_config.json \
    --rate 10

# Or if in active venv
python3 test_data_generator.py \
    --port /dev/pts/3 \
    --protocol serial_tm_protocol.yaml \
    --config generator_config.json \
    --rate 10
```

### 3. Run CAN TM Plotter (Receiver)

```bash
# Terminal 3: Start receiver on second port
cd examples/serial_tm_plotter

../../.pyenv/bin/python3 can_tm_plotter.py \
    --protocol can_tm_protocol.yaml \
    --port /dev/pts/4 \
    --baudrate 115200
```

Or using config file:

```bash
# First, create a config with the virtual port
cat > test_config.yaml << 'EOF'
serial:
  port: /dev/pts/4  # Second virtual port
  baudrate: 115200
  timeout: 1.0
  auto_reconnect: true

mode:
  framesync: true
  can: true

protocol_file: can_tm_protocol.yaml

can:
  rx_message_name: can_rx
EOF

# Then run
../../.pyenv/bin/python3 can_tm_plotter.py --config test_config.yaml
```

## Detailed Instructions

### Virtual Serial Ports

#### Linux (socat)

**Method 1: Basic virtual serial port pair**
```bash
socat -d -d pty,raw,echo=0 pty,raw,echo=0
```

**Method 2: Named symlinks (easier to remember)**
```bash
socat -d -d \
    pty,raw,echo=0,link=/tmp/vserial1 \
    pty,raw,echo=0,link=/tmp/vserial2

# Then use /tmp/vserial1 and /tmp/vserial2
```

**Method 3: With permissions**
```bash
socat -d -d \
    pty,raw,echo=0,mode=666,link=/tmp/vserial1 \
    pty,raw,echo=0,mode=666,link=/tmp/vserial2
```

#### Linux (tty0tty - permanent solution)

```bash
# Install tty0tty kernel module
git clone https://github.com/freemed/tty0tty.git
cd tty0tty/module
make
sudo make install

# Load module
sudo modprobe tty0tty

# Creates /dev/tnt0 and /dev/tnt1 (pair 0)
#         /dev/tnt2 and /dev/tnt3 (pair 1), etc.
```

#### macOS (socat)

Same as Linux socat method above.

#### Windows (com0com)

1. Download com0com from https://sourceforge.net/projects/com0com/
2. Install and configure virtual COM port pairs
3. Use COM ports like `COM3` and `COM4`

### Test Data Generator

#### Basic Usage

```bash
python3 test_data_generator.py \
    --port /dev/pts/3 \
    --protocol serial_tm_protocol.yaml \
    --config generator_config.json \
    --rate 10  # 10 messages per second
```

#### Generator Configuration

The `generator_config.json` file defines what data to generate. Example:

```json
{
  "messages": [
    {
      "name": "sensor_data",
      "rate_hz": 10,
      "fields": {
        "timestamp": {
          "type": "timestamp_ms"
        },
        "temperature": {
          "type": "sinusoidal",
          "base": 25.0,
          "amplitude": 5.0,
          "frequency": 0.1,
          "noise_stddev": 0.5
        },
        "voltage": {
          "type": "sinusoidal",
          "base": 12.0,
          "amplitude": 0.5,
          "frequency": 0.2,
          "noise_stddev": 0.1
        },
        "current": {
          "type": "random_gaussian",
          "mean": 2.0,
          "stddev": 0.3
        },
        "pressure": {
          "type": "ramp",
          "min": 100000,
          "max": 101000,
          "period": 20
        },
        "status": {
          "type": "constant",
          "value": 1
        },
        "sequence": {
          "type": "counter",
          "modulo": 256
        }
      }
    }
  ]
}
```

#### Field Generator Types

- **`constant`**: Fixed value
  ```json
  {"type": "constant", "value": 42}
  ```

- **`counter`**: Incrementing counter
  ```json
  {"type": "counter", "modulo": 256}
  ```

- **`timestamp_ms`**: Millisecond timestamp
  ```json
  {"type": "timestamp_ms"}
  ```

- **`sinusoidal`**: Sine wave
  ```json
  {
    "type": "sinusoidal",
    "base": 25.0,
    "amplitude": 5.0,
    "frequency": 0.1,
    "noise_stddev": 0.5
  }
  ```

- **`random_gaussian`**: Random with normal distribution
  ```json
  {
    "type": "random_gaussian",
    "mean": 0.0,
    "stddev": 1.0
  }
  ```

- **`random_uniform`**: Random in range
  ```json
  {
    "type": "random_uniform",
    "min": 0,
    "max": 100
  }
  ```

- **`ramp`**: Linear ramp
  ```json
  {
    "type": "ramp",
    "min": 0,
    "max": 100,
    "period": 10
  }
  ```

### CAN Frame Simulation

For CAN frame testing, create a generator config for CAN messages:

```json
{
  "messages": [
    {
      "name": "can_rx",
      "rate_hz": 20,
      "fields": {
        "can_id": {
          "type": "counter",
          "modulo": 8,
          "offset": 0x100
        },
        "dlc": {
          "type": "constant",
          "value": 8
        },
        "data": {
          "type": "random_bytes",
          "length": 8
        }
      }
    }
  ]
}
```

## Complete Example Workflow

### Setup (One Time)

```bash
# 1. Navigate to examples directory
cd /home/nh/git/projects/tmtc/examples/serial_tm_plotter

# 2. Make sure the package is installed
pip show tmtc
```

### Run Simulation

```bash
# Terminal 1: Create virtual ports
socat -d -d pty,raw,echo=0,link=/tmp/tx pty,raw,echo=0,link=/tmp/rx

# Wait for output showing the symlinks created, for example:
# PTY is /dev/pts/3, symlink: /tmp/tx
# PTY is /dev/pts/4, symlink: /tmp/rx
```

```bash
# Terminal 2: Start data generator
cd /home/nh/git/projects/tmtc/examples/serial_tm_plotter

../../.pyenv/bin/python3 test_data_generator.py \
    --port /tmp/tx \
    --protocol serial_tm_protocol.yaml \
    --config generator_config.json \
    --rate 10

# You should see:
# "Starting TM generator on /tmp/tx (115200 baud)"
# "Generating 1 message types"
# "Press Ctrl+C to stop"
```

```bash
# Terminal 3: Start receiver
cd /home/nh/git/projects/tmtc/examples/serial_tm_plotter

# Option A: CLI mode
../../.pyenv/bin/python3 can_tm_plotter.py \
    --protocol can_tm_protocol.yaml \
    --port /tmp/rx \
    --baudrate 115200

# Option B: Config file mode
# (First edit can_tm_config.yaml to set port: /tmp/rx)
../../.pyenv/bin/python3 can_tm_plotter.py \
    --config can_tm_config.yaml

# You should see messages being received and printed
```

## Troubleshooting

### Issue: "Permission denied" on /dev/pts/X

**Solution:**
```bash
# Add execute permission
sudo chmod 666 /dev/pts/3
sudo chmod 666 /dev/pts/4

# Or run socat with mode parameter:
socat -d -d pty,raw,echo=0,mode=666 pty,raw,echo=0,mode=666
```

### Issue: "Device or resource busy"

**Solution:** The port is already in use. Find and kill the process:
```bash
lsof /dev/pts/3
# Kill the process ID shown
kill <PID>
```

### Issue: Generator not sending data

**Check:**
1. Generator is running: `ps aux | grep test_data_generator`
2. Correct port: Match generator port with receiver port
3. Protocol file exists: `ls -la serial_tm_protocol.yaml`
4. Config file exists: `ls -la generator_config.json`

### Issue: Receiver shows "Connection failed"

**Check:**
1. Virtual serial ports are active: `ls -la /dev/pts/` or `ls -la /tmp/vserial*`
2. Port specified correctly in command
3. socat still running in Terminal 1

### Issue: No data received

**Debug:**
```bash
# Monitor data on the wire
cat /dev/pts/4 | hexdump -C

# Or use screen
screen /dev/pts/4 115200

# Check if generator is writing
lsof /dev/pts/3
```

## Advanced: Multiple Message Types

Edit `generator_config.json` to generate multiple message types:

```json
{
  "messages": [
    {
      "name": "sensor_data",
      "rate_hz": 10,
      "fields": { /* ... */ }
    },
    {
      "name": "imu_data",
      "rate_hz": 50,
      "fields": { /* ... */ }
    },
    {
      "name": "housekeeping",
      "rate_hz": 1,
      "fields": { /* ... */ }
    }
  ]
}
```

## Testing CAN TM Plotter Specifically

```bash
# Terminal 1: Virtual ports
socat -d -d pty,raw,echo=0,link=/tmp/can_tx pty,raw,echo=0,link=/tmp/can_rx

# Terminal 2: Generate CAN data
../../.pyenv/bin/python3 test_data_generator.py \
    --port /tmp/can_tx \
    --protocol can_tm_protocol.yaml \
    --config can_generator_config.json \
    --rate 20

# Terminal 3: Receive with CAN TM plotter
../../.pyenv/bin/python3 can_tm_plotter.py \
    --protocol can_tm_protocol.yaml \
    --port /tmp/can_rx

# You should see CAN frames being decoded and printed
```

## Cleanup

```bash
# Stop all processes
# Terminal 2: Ctrl+C (stop generator)
# Terminal 3: Ctrl+C (stop receiver)
# Terminal 1: Ctrl+C (stop socat)

# Remove temporary files
rm -f /tmp/vserial* /tmp/tx /tmp/rx /tmp/can_*
```

## References

- **socat**: https://linux.die.net/man/1/socat
- **test_data_generator.py**: Current directory
- **generator_config.json**: Example configuration in current directory
- **Protocol files**: `serial_tm_protocol.yaml`, `can_tm_protocol.yaml`

## Quick Reference

```bash
# Create virtual ports
socat -d -d pty,raw,echo=0,link=/tmp/tx pty,raw,echo=0,link=/tmp/rx

# Generate data
../../.pyenv/bin/python3 test_data_generator.py --port /tmp/tx --protocol serial_tm_protocol.yaml --config generator_config.json --rate 10

# Receive data
../../.pyenv/bin/python3 can_tm_plotter.py --protocol can_tm_protocol.yaml --port /tmp/rx
```
