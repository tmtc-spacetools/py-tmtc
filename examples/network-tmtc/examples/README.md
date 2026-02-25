# TMTC Application Examples

This directory contains example applications demonstrating various features of the TMTC system.

## Available Examples

### 1. Network TMTC Demo
**Files:** `network_sender.py`, `network_receiver.py`, `network_protocol.json`, `run_network_demo.sh`

Basic network communication demo showing:
- TCP/UDP frame transmission at 1 Hz
- Frame synchronization from byte stream
- TMTC protocol encoding/decoding
- Frame structure visualization
- JSON data extraction

**Documentation:** [NETWORK_DEMO_README.md](NETWORK_DEMO_README.md)

**Quick start:**
```bash
bash run_network_demo.sh
```

### 2. Network TMTC with Bit-Packed Fields
**Files:** `network_sender_bitpacked.py`, `network_receiver_bitpacked.py`, `network_protocol_bitpacked.json`, `bitfield_codec.py`

Advanced demo showing bit-level field packing:
- 4-bit unsigned integers (with and without enums)
- 2-bit unsigned integers
- 1-bit boolean fields
- Multiple fields packed in single bytes
- Binary visualization with bit breakdown

**Documentation:** [BITPACKED_DEMO_README.md](BITPACKED_DEMO_README.md)

**Quick start:**
```bash
# Terminal 1
../../.pyenv/bin/python3 network_receiver_bitpacked.py

# Terminal 2
../../.pyenv/bin/python3 network_sender_bitpacked.py
```

### 3. TCP Demo (Simple)
**Files:** `tcp_demo.py`

Simple TCP echo demonstration from network-interface package.

**Quick start:**
```bash
../../.pyenv/bin/python3 tcp_demo.py
```

## Feature Comparison

| Feature | Network Demo | Bit-Packed Demo |
|---------|-------------|-----------------|
| TCP/UDP communication | ✓ | ✓ |
| Frame synchronization | ✓ | ✓ |
| Protocol encoding/decoding | ✓ | ✓ |
| Standard fields (uint8, uint32, float32) | ✓ | ✓ |
| Bit-level fields (4-bit, 2-bit, 1-bit) | ✗ | ✓ |
| Enum support for bit-fields | ✗ | ✓ |
| Binary visualization | ✗ | ✓ |
| Bandwidth efficiency | Standard | Optimized |

## Common Use Cases

### Use Network Demo When:
- Learning the basics of TMTC over network
- Standard field sizes (8-bit, 16-bit, 32-bit) are sufficient
- Bandwidth is not a concern
- Simple protocol structure

### Use Bit-Packed Demo When:
- Bandwidth/frame size optimization is important
- You have many small values (flags, modes, small counters)
- Working with embedded systems with limited resources
- Protocol has bit-level field definitions
- Need to pack multiple status flags in one byte

## Protocol Files

- **`network_protocol.json`**: Basic protocol with standard field types
- **`network_protocol_bitpacked.json`**: Extended protocol with bit-field definitions

## Dependencies

All examples require the `tmtc` package (protocol handling, network interface).

Install with:
```bash
# From the repository root
pip install -e ".[all]"
```

## Architecture

```
┌─────────────────┐         Network          ┌─────────────────┐
│     Sender      │◄──────(TCP/UDP)────────►│    Receiver     │
│                 │                          │                 │
│ • Generate data │                          │ • Synchronize   │
│ • Encode frames │                          │ • Decode frames │
│ • Bit-pack      │                          │ • Bit-unpack    │
│ • Send @ 1 Hz   │                          │ • Visualize     │
└─────────────────┘                          └─────────────────┘
```

## Output Examples

### Basic Network Demo
```
======================================================================
FRAME #5
======================================================================

--- FRAME STRUCTURE ---
Total length: 18 bytes
Raw hex: eb90000e106977ea41437300004530400001

Frame breakdown:
  [00-01] Sync marker:  eb90
  [02-03] Frame length: 000e                  (14 bytes)
  [04-04] Message ID:   10                    (0x10 = 'telemetry_data')
  [05-17] Payload:
    [05-08] timestamp   : 6977ea41              raw=1769466433
    [09-12] temperature : 43730000              raw=243.0, cal=243.0
    [13-16] voltage     : 45304000              raw=2820.0, cal=2820.0
    [17-17] status      : 01                    raw=1, cal=1

--- DECODED DATA (JSON) ---
{
  "timestamp": 1769466433,
  "temperature": 243.0,
  "voltage": 2820.0,
  "status": 1
}
```

### Bit-Packed Demo
```
======================================================================
FRAME #2
======================================================================

--- FRAME STRUCTURE ---
Total length: 19 bytes

Frame breakdown:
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
  "status_byte_bitfields": {
    "mode": 1,
    "level": 1,
    "error_flag": false,
    "ready_flag": true
  },
  "counters_byte_bitfields": {
    "counter_a": 1,
    "counter_b": 3
  }
}
```

## Development

### Adding New Examples

1. Create your example script(s)
2. Create a protocol JSON if needed
3. Add documentation (README file)
4. Update this file with a reference

### Testing

Test each example independently:
```bash
# Network demo
bash run_network_demo.sh

# Bit-packed demo
../../.pyenv/bin/python3 network_receiver_bitpacked.py &
../../.pyenv/bin/python3 network_sender_bitpacked.py
```

## Troubleshooting

### "ModuleNotFoundError: No module named 'tmtc'"
Install the package from the repository root:
```bash
pip install -e ".[all]"
```

### "Connection refused"
Start receiver before sender.

### "Address already in use"
Change port number:
```bash
../../.pyenv/bin/python3 network_receiver.py --port 10001
../../.pyenv/bin/python3 network_sender.py --port 10001
```

## Additional Resources

- Network Interface documentation: `../../network-interface/README.md`
- TMTC Core documentation: `../../tmtc-core/README.md`
- Bit-field codec implementation: `bitfield_codec.py`

## License

See main project LICENSE file.
