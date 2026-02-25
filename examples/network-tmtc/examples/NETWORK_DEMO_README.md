# Network TMTC Demo

This example demonstrates network-based TMTC communication with frame synchronization, decoding, and visualization.

## Components

### 1. Protocol Definition
**File:** `network_protocol.json`

Defines a simple telemetry protocol with:
- Frame sync marker: `0xEB90`
- Frame length field (2 bytes)
- Message ID field (1 byte)
- Telemetry message (0x10) with:
  - timestamp (uint32) - Unix timestamp
  - temperature (float32) - Calibrated temperature in °C
  - voltage (float32) - Calibrated voltage in V
  - status (uint8) - System status flags

Total frame size: 19 bytes (2 sync + 2 length + 1 msg_id + 13 payload)

### 2. Network Sender
**File:** `network_sender.py`

TCP client that sends telemetry frames at 1 Hz.

Features:
- Connects to TCP server (127.0.0.1:10000 by default)
- Generates simulated sensor data
- Encodes TM frames using the protocol
- Sends at 1 Hz
- Auto-reconnection support
- Statistics tracking

Usage:
```bash
python3 network_sender.py [--host HOST] [--port PORT] [--protocol PROTOCOL_FILE]
```

Example output:
```
[Frame #1] Sent 19 bytes
  Raw hex: eb90000d10674db5fa441ae66743200000c801
  Data: timestamp=1737328119, temp_raw=250, volt_raw=2800, status=0x01
```

### 3. Network Receiver
**File:** `network_receiver.py`

TCP server that receives, synchronizes, decodes, and visualizes TM frames.

Features:
- Listens for TCP connections (0.0.0.0:10000 by default)
- Frame synchronization (finds sync markers in byte stream)
- Decodes TM frames
- Visualizes frame structure
- Extracts and displays decoded data as JSON
- Shows calibrated engineering values

Usage:
```bash
python3 network_receiver.py [--host HOST] [--port PORT] [--protocol PROTOCOL_FILE]
```

Example output:
```
======================================================================
FRAME #1
======================================================================
Time since last frame: 1.001s (0.99 Hz)

--- FRAME STRUCTURE ---
Total length: 19 bytes
Raw hex: eb90000d10674db5fa441ae66743200000c801

Frame breakdown:
  [00-01] Sync marker:  eb90                  (0xEB90)
  [02-03] Frame length: 000d                  (13 bytes)
  [04-04] Message ID:   10                    (0x10 = 'telemetry_data')
  [05-18] Payload:
    [05-08] timestamp    : 674db5fa            raw=1737328119, cal=1737328119
    [09-12] temperature  : 441ae666            raw=250, cal=25.0
    [13-16] voltage      : 43200000            raw=2800, cal=28.0
    [17-17] status       : 01                  raw=1, cal=1

--- DECODED DATA (JSON) ---
{
  "timestamp": 1737328119,
  "temperature": 25.0,
  "voltage": 28.0,
  "status": 1
}

--- ENGINEERING VALUES ---
  Temperature: 25.0 °C
  Voltage:     28.00 V
  Status:      0x01 (NOMINAL)
  Timestamp:   1737328119 (2026-01-19 22:21:59)
======================================================================
```

### 4. Demo Launcher
**File:** `run_network_demo.sh`

Bash script that starts both receiver and sender in parallel.

Usage:
```bash
./run_network_demo.sh
```

Press Ctrl+C to stop both processes.

## Running the Demo

### Option 1: Use the launcher script (recommended)

```bash
cd tmtc-application/examples
chmod +x run_network_demo.sh
./run_network_demo.sh
```

### Option 2: Manual startup

**Terminal 1 - Start receiver:**
```bash
cd tmtc-application/examples
python3 network_receiver.py
```

**Terminal 2 - Start sender:**
```bash
cd tmtc-application/examples
python3 network_sender.py
```

## How It Works

### Data Flow

```
Sender                      Network (TCP)              Receiver
======                      =============              ========
1. Generate telemetry  →
   (temp, voltage, etc)

2. Encode TM frame     →
   (add sync, length, ID)

3. Send via TCP        →    [Network Transport]    →  4. Receive bytes

                                                      5. Synchronize frame
                                                         (find sync marker)

                                                      6. Extract frame

                                                      7. Decode payload

                                                      8. Apply calibration

                                                      9. Visualize & display
```

### Frame Synchronization

The receiver implements a frame synchronizer that:
1. Searches for sync marker (0xEB90) in byte stream
2. Extracts frame length from header
3. Waits for complete frame based on length
4. Passes synchronized frame to decoder
5. Handles partial frames and sync errors

This allows the receiver to work even if:
- Multiple frames arrive in one TCP packet
- Frames are split across multiple packets
- Extra bytes are present in the stream

### Calibration

The receiver automatically applies calibrations defined in the protocol:

**Temperature:**
- Raw ADC value (0-4095)
- Calibration: `value * 0.1`
- Result in °C

**Voltage:**
- Raw value (0-65535)
- Calibration: `value * 0.01`
- Result in V

## Configuration

### Network Settings

Modify host/port via command line:

```bash
# Receiver on different port
python3 network_receiver.py --port 12345

# Sender connecting to remote host
python3 network_sender.py --host 192.168.1.100 --port 12345
```

### Protocol Modifications

Edit `network_protocol.json` to:
- Change sync marker
- Add/remove fields
- Modify calibrations
- Change data types

Example - add pressure field:
```json
{
  "name": "pressure",
  "pos": 13,
  "length": 4,
  "type": "float32",
  "unit": "hPa",
  "description": "Atmospheric pressure"
}
```

Don't forget to update the message length!

## Requirements

- Python 3.8+
- `tmtc` package (core + network interface)

Install from the repository root:
```bash
pip install -e ".[all]"
```

## Troubleshooting

**Connection refused:**
- Make sure receiver is started first
- Check firewall settings
- Verify port is not in use: `netstat -tuln | grep 10000`

**Protocol loading errors:**
- Verify JSON syntax
- Check all fields have `pos` and `length`
- Ensure message length matches payload size

**No frames received:**
- Check network connectivity
- Verify sender is connected (look for "Connected" message)
- Check receiver for sync errors in statistics

**Frame decode errors:**
- Verify protocol matches between sender/receiver
- Check endianness settings
- Ensure sync marker is correct

## Integration with tmtc-application

This demo can be integrated into tmtc-application config:

```yaml
network:
  enabled: true
  protocol: tcp
  host: 0.0.0.0
  port: 10000
  role: server  # or client

protocol:
  file: examples/network_protocol.json
```

Then the application can:
- Receive TM frames over network
- Decode using the protocol
- Forward to WebSocket clients
- Store in database
- Display in web UI

## Performance

Expected performance:
- Frame rate: 1 Hz (configurable)
- Frame size: 19 bytes
- Throughput: ~19 bytes/sec
- Latency: <10ms on localhost
- Frame sync overhead: ~2ms per frame

For higher rates, modify `time.sleep(1.0)` in sender to desired interval.

## License

MIT
