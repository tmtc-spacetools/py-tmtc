# Links-and-Nodes Example Scripts

Example scripts for testing TMTC integration with Links-and-Nodes middleware.

## Prerequisites

1. **Build and install links_and_nodes**:
   ```bash
   cd ../../submodules/links_and_nodes
   scons --prefix=$HOME/.local
   sudo scons --prefix=$HOME/.local install
   export PYTHONPATH=$HOME/.local/lib/python3/dist-packages:$PYTHONPATH
   ```

2. **Start ln_manager daemon**:
   ```bash
   ln_manager --verbose &
   ```

3. **Install middleware packages**:
   ```bash
   cd ../..
   pip install -e middleware/middleware-core
   pip install -e middleware/ln-interface
   ```

## Scripts

### test_ln_publisher.py
Publishes test telemetry messages to TMTC via Links-and-Nodes.

**Usage:**
```bash
python3 test_ln_publisher.py
```

**What it does:**
- Connects to ln_manager as "test_publisher" node
- Creates publisher on "tm.sensor_data"
- Sends 5 sensor data messages (temperature, pressure, humidity)
- Messages appear in TMTC application if LN middleware enabled

---

### test_ln_subscriber.py
Subscribes to telecommand messages from TMTC.

**Usage:**
```bash
python3 test_ln_subscriber.py
```

**What it does:**
- Connects to ln_manager as "test_subscriber" node
- Subscribes to "tc.set_mode" commands
- Displays received commands in real-time
- Press Ctrl+C to stop

---

### send_tc_command.py
Sends a single TC command to TMTC.

**Usage:**
```bash
# Send default command (mode=2, parameter=100)
python3 send_tc_command.py

# Send custom command
python3 send_tc_command.py 5 200
```

**What it does:**
- Connects to ln_manager as "command_sender" node
- Publishes command on "tc.set_mode"
- TMTC receives it, encodes it, and sends to serial/CAN

---

### monitor_all.py
Monitors all TM messages from TMTC in real-time.

**Usage:**
```bash
python3 monitor_all.py
```

**What it does:**
- Connects to ln_manager as "tm_monitor" node
- Subscribes to all TM topics (sensor_data, housekeeping)
- Displays messages as they arrive
- Shows message counts every 10 seconds
- Press Ctrl+C to stop

---

## Complete Test Procedure

### Terminal 1: Start ln_manager
```bash
ln_manager --verbose
```

### Terminal 2: Start TMTC Application
```bash
cd ../..
python -m tmtc_application config.yaml
```

Make sure `config.yaml` has:
```yaml
middleware:
  links_and_nodes:
    enabled: true
```

### Terminal 3: Monitor TM Messages
```bash
cd examples/links_and_nodes
python3 monitor_all.py
```

### Terminal 4: Publish Test Messages
```bash
cd examples/links_and_nodes
python3 test_ln_publisher.py
```

You should see messages appear in:
- Terminal 2 (TMTC app receiving via middleware)
- Terminal 3 (Monitor seeing the messages)

### Terminal 5: Subscribe to TC Commands
```bash
cd examples/links_and_nodes
python3 test_ln_subscriber.py
```

### Terminal 6: Send TC Command
```bash
cd examples/links_and_nodes
python3 send_tc_command.py 3 150
```

You should see:
- Terminal 5: Command received
- Terminal 2: TMTC processing and forwarding to serial

---

## Troubleshooting

### ImportError: No module named 'links_and_nodes'
**Solution:** Install links_and_nodes library:
```bash
export PYTHONPATH=$HOME/.local/lib/python3/dist-packages:$PYTHONPATH
```

### Could not get message type
**Solution:**
1. Make sure ln_manager is running
2. Check that message definitions are compiled
3. Restart ln_manager after adding new messages

### No messages received
**Solution:**
1. Check TMTC middleware is enabled in config.yaml
2. Verify message name mappings match
3. Check ln_manager logs for errors

---

## Message Definitions

These scripts expect the following message definitions in Links-and-Nodes:

**sensor_data:**
```
double temperature
double pressure
double humidity
uint32_t timestamp
```

**housekeeping:**
```
double cpu_usage
uint32_t memory_free
uint32_t uptime
uint32_t error_count
```

**set_mode:**
```
uint32_t mode
uint32_t parameter
```

Adjust scripts if your message definitions differ.

---

## Next Steps

1. Create your own message definitions
2. Modify scripts for your protocol
3. Integrate with your hardware
4. Set up systemd service for ln_manager

See `../../LINKS_AND_NODES_HANDBOOK.md` for complete guide.
