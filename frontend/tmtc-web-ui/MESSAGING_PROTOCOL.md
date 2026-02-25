# Unified Messaging Protocol Specification

## Overview

A simple, extensible messaging protocol compatible with WebSocket, MQTT, ROS2, and Links-and-Nodes.

## Message Format

All messages follow this structure:

```json
{
  "topic": "string",
  "timestamp": "ISO8601",
  "type": "string",
  "data": {}
}
```

### Fields

- **topic**: Hierarchical topic identifier (MQTT-style)
- **timestamp**: ISO8601 timestamp
- **type**: Message type identifier
- **data**: Payload (type-specific)

## Topic Hierarchy

```
tmtc/
├── tm/                      # Telemetry messages
│   ├── <message_name>       # e.g., sensor_data, status
│   └── all                  # All TM messages
├── can/                     # CAN frames
│   ├── <can_id>             # e.g., 0x100, 0x200
│   └── all                  # All CAN frames
├── system/                  # System events
│   ├── serial/              # Serial events
│   ├── connection/          # Connection events
│   └── error/               # Error events
├── config/                  # Configuration updates
│   ├── protocol/
│   ├── serial/
│   └── can/
└── command/                 # Commands (TC)
    ├── tc/                  # Telecommand
    └── can/                 # CAN send
```

## Message Types

### 1. Telemetry (TM)

**Topic**: `tmtc/tm/<message_name>` or `tmtc/tm/all`

```json
{
  "topic": "tmtc/tm/sensor_data",
  "timestamp": "2026-01-13T12:00:00.000Z",
  "type": "tm",
  "data": {
    "message_id": "0x0100",
    "name": "sensor_data",
    "fields": {
      "temperature": 25.5,
      "pressure": 1013.25
    },
    "raw": {
      "temperature": 255,
      "pressure": 101325
    }
  }
}
```

### 2. CAN Frame

**Topic**: `tmtc/can/<can_id>` or `tmtc/can/all`

```json
{
  "topic": "tmtc/can/0x100",
  "timestamp": "2026-01-13T12:00:00.000Z",
  "type": "can",
  "data": {
    "can_id": 256,
    "can_id_hex": "0x100",
    "dlc": 4,
    "data": [1, 2, 3, 4],
    "data_hex": "01020304",
    "id_type": "standard"
  }
}
```

### 3. System Event

**Topic**: `tmtc/system/<subsystem>/<event>`

```json
{
  "topic": "tmtc/system/serial/connected",
  "timestamp": "2026-01-13T12:00:00.000Z",
  "type": "event",
  "data": {
    "event": "serial_connected",
    "subsystem": "serial",
    "details": {
      "port": "COM3",
      "baudrate": 115200
    }
  }
}
```

### 4. Configuration Update

**Topic**: `tmtc/config/<component>`

```json
{
  "topic": "tmtc/config/serial",
  "timestamp": "2026-01-13T12:00:00.000Z",
  "type": "config",
  "data": {
    "component": "serial",
    "config": {
      "port": "COM3",
      "baudrate": 115200
    }
  }
}
```

### 5. Command (TC/CAN Send)

**Topic**: `tmtc/command/<type>`

```json
{
  "topic": "tmtc/command/tc",
  "timestamp": "2026-01-13T12:00:00.000Z",
  "type": "command",
  "data": {
    "command": "send_tc",
    "message_name": "set_mode",
    "fields": {
      "mode": "active"
    }
  }
}
```

## Subscription Patterns

### WebSocket
```javascript
// Subscribe to specific topic
socket.emit('subscribe', {topic: 'tmtc/tm/sensor_data'});

// Subscribe to all TM
socket.emit('subscribe', {topic: 'tmtc/tm/all'});

// Wildcard subscription
socket.emit('subscribe', {topic: 'tmtc/can/#'});
```

### MQTT
```python
# Subscribe to specific topic
client.subscribe('tmtc/tm/sensor_data')

# Subscribe to all TM
client.subscribe('tmtc/tm/all')

# Wildcard subscription
client.subscribe('tmtc/can/#')
```

### ROS2
```python
# Subscribe to topic (converted to ROS2 topic name)
subscription = node.create_subscription(
    TmtcMessage,
    'tmtc_tm_sensor_data',
    callback,
    10
)
```

## Protocol Mapping

### WebSocket ↔ Internal

WebSocket uses Socket.IO rooms for topics:
- Join room = Subscribe to topic
- Emit to room = Publish to topic

### MQTT ↔ Internal

Direct mapping:
- MQTT topic = Protocol topic
- MQTT message = Protocol message (JSON)

### ROS2 ↔ Internal

Topic name conversion:
- `/` → `_` (e.g., `tmtc/tm/sensor_data` → `tmtc_tm_sensor_data`)
- Auto-generate .msg files from protocol

### Links-and-Nodes ↔ Internal

Custom mapping based on LN protocol:
- LN nodes → TMTC topics
- LN messages → Protocol messages

## Quality of Service (QoS)

### Levels

0. **Best Effort**: Fire and forget (default)
1. **At Least Once**: Guaranteed delivery
2. **Exactly Once**: Guaranteed delivery, no duplicates

### Per-Protocol Support

| Protocol | QoS 0 | QoS 1 | QoS 2 |
|----------|-------|-------|-------|
| WebSocket | ✓ | ✓ | - |
| MQTT | ✓ | ✓ | ✓ |
| ROS2 | ✓ | ✓ | - |
| LN | ✓ | - | - |

## Rate Limiting

Per-client rate limits:
- Default: Unlimited
- Configurable per topic
- Burst allowance

## Compression

Optional message compression:
- WebSocket: Socket.IO compression
- MQTT: Binary payload
- ROS2: Native serialization
- LN: Custom serialization

## Example: Complete Flow

```
1. Sensor data received via serial
   ↓
2. tmtc-core decodes to TM message
   ↓
3. Message broker publishes:
   {
     "topic": "tmtc/tm/sensor_data",
     "timestamp": "...",
     "type": "tm",
     "data": {...}
   }
   ↓
4. Distributed to:
   - WebSocket clients (room: "tmtc/tm/sensor_data")
   - MQTT topic: "tmtc/tm/sensor_data"
   - ROS2 topic: "tmtc_tm_sensor_data"
   - LN node: mapped node
```

## Implementation

See `middleware/message-broker/` for unified message broker implementation.
