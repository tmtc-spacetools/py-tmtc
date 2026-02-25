# Network TMTC Demo with Bit-Packed Fields

This demo extends the basic network TMTC example to show how to work with **bit-level fields** - values smaller than 8 bits packed into single bytes.

## Overview

The demo includes:
- **Bit-field codec module** for encoding/decoding sub-byte fields
- **Network sender** that packs multiple fields into single bytes
- **Network receiver** that unpacks and visualizes bit-level fields
- **Protocol definition** with bit-field specifications in JSON

## What Are Bit-Packed Fields?

Bit-packing allows you to store multiple small values in a single byte:

```
Byte value: 0x25 (00100101 in binary)

Bits 7-4 (upper nibble): 0010 = 2    ← mode field (4-bit uint)
Bits 3-2:                00   = 0    ← level field (2-bit uint)
Bit  1:                  1    = True ← error_flag (1-bit bool)
Bit  0:                  1    = True ← ready_flag (1-bit bool)
```

This is common in embedded systems and protocols where bandwidth/storage is limited.

## Files

### Core Implementation
- **`bitfield_codec.py`** - Encoder/decoder for bit-packed fields
- **`network_protocol_bitpacked.json`** - Protocol with bit-field definitions
- **`network_sender_bitpacked.py`** - Sender with bit-packing
- **`network_receiver_bitpacked.py`** - Receiver with bit-field decoding

### From Basic Demo
Uses the `network-interface` package from the basic network demo.

## Protocol Definition

The protocol includes two bit-packed bytes in the payload:

### Status Byte (pos=12, 1 byte)
```json
{
  "name": "status_byte",
  "pos": 12,
  "length": 1,
  "type": "uint8",
  "bitfield": true,
  "bitfields": [
    {
      "name": "mode",
      "bit_offset": 4,
      "bit_length": 4,
      "type": "uint",
      "enum": {
        "0": "IDLE",
        "1": "STANDBY",
        "2": "ACTIVE",
        "3": "ERROR"
      }
    },
    {
      "name": "level",
      "bit_offset": 2,
      "bit_length": 2,
      "type": "uint"
    },
    {
      "name": "error_flag",
      "bit_offset": 1,
      "bit_length": 1,
      "type": "bool"
    },
    {
      "name": "ready_flag",
      "bit_offset": 0,
      "bit_length": 1,
      "type": "bool"
    }
  ]
}
```

**Field Types:**
- **4-bit uint WITH enum** (`mode`): Values 0-15, displayed as enum names (IDLE, STANDBY, etc.)
- **2-bit uint** (`level`): Values 0-3, displayed as raw numbers
- **1-bit bool** (`error_flag`, `ready_flag`): true/false

### Counters Byte (pos=13, 1 byte)
```json
{
  "name": "counters_byte",
  "pos": 13,
  "length": 1,
  "type": "uint8",
  "bitfield": true,
  "bitfields": [
    {
      "name": "counter_a",
      "bit_offset": 4,
      "bit_length": 4,
      "type": "uint"
    },
    {
      "name": "counter_b",
      "bit_offset": 0,
      "bit_length": 4,
      "type": "uint"
    }
  ]
}
```

**Field Types:**
- **4-bit uint WITHOUT enum** (`counter_a`, `counter_b`): Values 0-15, displayed as raw numbers

This demonstrates pure 4-bit unsigned integers without enum interpretation.

## Running the Demo

### Prerequisites
```bash
cd tmtc-application/examples
# Make sure network-interface is installed (from basic demo)
```

### Start Receiver
```bash
../../.pyenv/bin/python3 network_receiver_bitpacked.py
```

The receiver:
- Starts TCP server on port 10000
- Waits for client connection
- Receives and decodes frames with bit-packed fields
- Displays detailed frame breakdown with bit-field visualization

### Start Sender
In another terminal:
```bash
../../.pyenv/bin/python3 network_sender_bitpacked.py
```

The sender:
- Connects to receiver
- Sends TM frames at 1 Hz
- Generates simulated telemetry with bit-packed status and counters
- Displays sent frame information

### Command-Line Options

**Receiver:**
```bash
../../.pyenv/bin/python3 network_receiver_bitpacked.py \
  --protocol network_protocol_bitpacked.json \
  --host 0.0.0.0 \
  --port 10000
```

**Sender:**
```bash
../../.pyenv/bin/python3 network_sender_bitpacked.py \
  --host 127.0.0.1 \
  --port 10000 \
  --rate 1.0
```

## Example Output

### Receiver Display
```
======================================================================
FRAME #2
======================================================================
Time since last frame: 1.001s (1.00 Hz)

--- FRAME STRUCTURE ---
Total length: 19 bytes
Raw hex: eb90000f106978952243820000453220001513

Frame breakdown:
  [00-01] Sync marker:  eb90                  (0xEB90)
  [02-03] Frame length: 000f                  (15 bytes)
  [04-04] Message ID:   10                    (0x10 = 'telemetry_data')
  [05-18] Payload:
    [05-08] timestamp   : 69789522              raw=1769510178, cal=1769510178
    [09-12] temperature : 43820000              raw=260.0, cal=260.0
    [13-16] voltage     : 45322000              raw=2850.0, cal=2850.0
    [17-17] status_byte : 15                    byte=0x15 (binary: 00010101)
                      └─ mode        : bits 4:7    uint  value=1 (STANDBY)
                      └─ level       : bits 2:3    uint  value=1
                      └─ error_flag  : bits 1:1    bool  value=False
                      └─ ready_flag  : bits 0:0    bool  value=True
    [18-18] counters_byte: 13                    byte=0x13 (binary: 00010011)
                      └─ counter_a   : bits 4:7    uint  value=1
                      └─ counter_b   : bits 0:3    uint  value=3

--- DECODED DATA (JSON) ---
{
  "timestamp": 1769510178,
  "temperature": 260.0,
  "voltage": 2850.0,
  "status_byte": 21,
  "status_byte_bitfields": {
    "mode": 1,
    "level": 1,
    "error_flag": false,
    "ready_flag": true
  },
  "counters_byte": 19,
  "counters_byte_bitfields": {
    "counter_a": 1,
    "counter_b": 3
  }
}

--- ENGINEERING VALUES ---
  Temperature: 260.0 °C
  Voltage:     2850.00 V
  Timestamp:   1769510178 (2026-01-27 11:36:18)
======================================================================
```

### Sender Display
```
[Frame #2] Sent 19 bytes
  Raw hex: eb90000f106978952243820000453220001513
  Data: timestamp=1769510178, temp_raw=260, volt_raw=2850
  Status byte: 0x15 (mode=1, level=1, error=False, ready=True)
  Counters: counter_a=1, counter_b=3
```

## Using the Bit-Field Codec

### Decoding Bit-Fields

```python
from bitfield_codec import BitFieldCodec

# Load codec from protocol JSON
codec = BitFieldCodec.from_file('network_protocol_bitpacked.json')

# Decode a byte with bit-fields
status_byte = 0x25  # Binary: 00100101
decoded = codec.decode_bitfield_byte('status_byte', status_byte)
# Result: {'mode': 2, 'level': 1, 'error_flag': False, 'ready_flag': True}

# Get display info (includes enum names)
display_info = codec.get_bitfield_display_info('status_byte', status_byte)
# Result includes: value=2 (ACTIVE) for mode field
```

### Encoding Bit-Fields

```python
# Encode bit-fields to byte
field_values = {
    'mode': 2,           # 4-bit value: 0-15
    'level': 1,          # 2-bit value: 0-3
    'error_flag': False, # 1-bit bool
    'ready_flag': True   # 1-bit bool
}
byte_value = codec.encode_bitfield_byte('status_byte', field_values)
# Result: 0x25 (00100101)
```

## Bit-Field Specification Format

To add bit-fields to your protocol:

```json
{
  "name": "field_name",
  "pos": 12,
  "length": 1,
  "type": "uint8",
  "bitfield": true,  // ← Mark as bit-field
  "bitfields": [
    {
      "name": "subfield_name",
      "bit_offset": 4,      // ← Bit position (0=LSB, 7=MSB)
      "bit_length": 4,      // ← Number of bits
      "type": "uint",       // ← "uint" or "bool"
      "description": "...",
      "enum": {             // ← Optional enum (only for uint)
        "0": "NAME_0",
        "1": "NAME_1"
      }
    }
  ]
}
```

**Supported Types:**
- **`"uint"`**: N-bit unsigned integer (1-8 bits)
  - With enum: Display as "value (NAME)"
  - Without enum: Display as raw number
- **`"bool"`**: 1-bit boolean (true/false)

**Bit Offset:**
- Bit 0 = LSB (rightmost bit)
- Bit 7 = MSB (leftmost bit)

**Example Layouts:**
```
8-bit byte: [bit7][bit6][bit5][bit4][bit3][bit2][bit1][bit0]

4+4 bits:   [---- counter_a ----][---- counter_b ----]
            bit_offset=4, len=4   bit_offset=0, len=4

4+2+1+1:    [--- mode ---][level][err][rdy]
            offset=4,len=4 off=2  off=1 off=0
                          len=2   len=1 len=1
```

## Frame Structure

Complete frame: **19 bytes**

```
[0-1]   Sync marker:  0xEB90 (2 bytes)
[2-3]   Length:       0x000F (2 bytes) = 15 bytes (msg_id + payload)
[4]     Message ID:   0x10   (1 byte)  = TM message 0x10
[5-8]   Timestamp:    uint32 (4 bytes)
[9-12]  Temperature:  float32 (4 bytes)
[13-16] Voltage:      float32 (4 bytes)
[17]    Status byte:  uint8 with 4 bit-fields (1 byte)
[18]    Counters:     uint8 with 2×4-bit counters (1 byte)
```

## Integration with Your Protocol

### Step 1: Add Bit-Field to Protocol JSON

```json
{
  "name": "control_byte",
  "pos": X,
  "length": 1,
  "type": "uint8",
  "bitfield": true,
  "bitfields": [
    {"name": "field1", "bit_offset": 4, "bit_length": 4, "type": "uint"},
    {"name": "field2", "bit_offset": 0, "bit_length": 4, "type": "uint"}
  ]
}
```

### Step 2: Encode in Sender

```python
from bitfield_codec import BitFieldCodec

codec = BitFieldCodec.from_file('your_protocol.json')

# Encode bit-fields
control_byte = codec.encode_bitfield_byte('control_byte', {
    'field1': 15,
    'field2': 3
})

# Add to payload
payload += struct.pack('B', control_byte)
```

### Step 3: Decode in Receiver

The receiver (`network_receiver_bitpacked.py`) automatically:
1. Detects fields with `"bitfield": true`
2. Decodes sub-fields using `BitFieldCodec`
3. Displays binary representation and bit-field breakdown
4. Includes decoded values in JSON output

## Common Use Cases

### Status/Control Bytes
Pack multiple status flags and mode values:
```
[mode: 3 bits][priority: 2 bits][enabled: 1 bit][ready: 1 bit][error: 1 bit]
```

### Configuration Bytes
Pack configuration parameters:
```
[channel: 4 bits][gain: 3 bits][filter: 1 bit]
```

### Multiple Small Counters
Pack several small counters:
```
[counter1: 4 bits][counter2: 4 bits]
```

### GPIO States
Pack multiple GPIO pin states:
```
[pin7][pin6][pin5][pin4][pin3][pin2][pin1][pin0]
```

## Benefits

1. **Bandwidth Efficiency**: Reduce frame size by packing multiple values
2. **Backward Compatible**: Works with existing tmtc-core (uses uint8 fields)
3. **Self-Documenting**: JSON protocol clearly defines bit layout
4. **Easy Integration**: Simple codec API for encoding/decoding
5. **Visual Debugging**: Receiver shows binary representation and bit breakdown

## Limitations

- Maximum 8 bits per field (one byte)
- Fields cannot span byte boundaries
- Must manually manage bit packing (not handled by tmtc-core)

## Troubleshooting

### "ValueError: 'bitfield' is not a valid FieldType"
**Solution**: Use `"type": "uint8"` with `"bitfield": true` flag, not `"type": "bitfield"`

### Bit-fields not decoded
**Solution**: Ensure protocol JSON has `"bitfield": true` and `bitfields` array

### Wrong values decoded
**Solution**: Check bit_offset and bit_length. Remember bit 0 = LSB (rightmost)

### Multiple fields in one byte
**Solution**: Make sure bit ranges don't overlap:
```python
# Good:
field1: bit_offset=4, bit_length=4  (bits 4-7)
field2: bit_offset=0, bit_length=4  (bits 0-3)

# Bad (overlap):
field1: bit_offset=4, bit_length=4  (bits 4-7)
field2: bit_offset=3, bit_length=4  (bits 3-6) ← overlaps!
```

## Additional Resources

- Basic network demo: `NETWORK_DEMO_README.md`
- Protocol definition guide: See tmtc-core documentation
- Bit operations tutorial: See `bitfield_codec.py` implementation

## Summary

This demo shows how to efficiently pack multiple sub-byte values into protocol fields while maintaining clear protocol definitions and visualization. The bit-field codec provides a reusable solution for any protocol needing bit-level field packing.
