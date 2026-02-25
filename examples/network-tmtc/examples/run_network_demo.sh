#!/bin/bash
# Network Demo Launcher
# Starts receiver and sender in parallel

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 not found"
    exit 1
fi

# Use virtual environment if available
if [ -f "../../.pyenv/bin/python3" ]; then
    PYTHON="../../.pyenv/bin/python3"
else
    PYTHON="python3"
fi

echo "=========================================="
echo "  Network TMTC Demo"
echo "=========================================="
echo ""
echo "This demo will:"
echo "  1. Start receiver (TCP server on port 10000)"
echo "  2. Start sender (connects and sends at 1 Hz)"
echo ""
echo "Protocol: network_protocol.json"
echo "Connection: localhost:10000 (TCP)"
echo ""
echo "Press Ctrl+C to stop both processes"
echo ""

# Cleanup function
cleanup() {
    echo ""
    echo "Stopping processes..."
    kill $RECEIVER_PID 2>/dev/null || true
    kill $SENDER_PID 2>/dev/null || true
    wait $RECEIVER_PID 2>/dev/null || true
    wait $SENDER_PID 2>/dev/null || true
    echo "Done."
    exit 0
}

trap cleanup SIGINT SIGTERM

# Start receiver in background
echo "Starting receiver..."
$PYTHON network_receiver.py --protocol network_protocol.json --host 0.0.0.0 --port 10000 &
RECEIVER_PID=$!
echo "  Receiver PID: $RECEIVER_PID"

# Wait for receiver to start
sleep 2

# Start sender in background
echo "Starting sender..."
$PYTHON network_sender.py --protocol network_protocol.json --host 127.0.0.1 --port 10000 &
SENDER_PID=$!
echo "  Sender PID: $SENDER_PID"

echo ""
echo "=========================================="
echo "Both processes running"
echo "=========================================="
echo "Receiver PID: $RECEIVER_PID"
echo "Sender PID:   $SENDER_PID"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Wait for processes
wait
