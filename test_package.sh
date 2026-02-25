#!/bin/bash
# TMTC Package Test Script
# Tests that all packages are properly installed and importable

set -e

echo "========================================="
echo "  TMTC Package Test Suite"
echo "========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

TESTS_PASSED=0
TESTS_FAILED=0

# Function to run a test
run_test() {
    local test_name="$1"
    local test_command="$2"

    echo -n "Testing $test_name... "

    if eval "$test_command" > /dev/null 2>&1; then
        echo -e "${GREEN}PASS${NC}"
        ((TESTS_PASSED++))
        return 0
    else
        echo -e "${RED}FAIL${NC}"
        ((TESTS_FAILED++))
        return 1
    fi
}

echo "=== Import Tests ==="
echo ""

run_test "tmtc-core import" \
    "python3 -c 'from tmtc_core import TMTCHandler'"

run_test "tmtc-core FrameSynchronizer" \
    "python3 -c 'from tmtc_core import FrameSynchronizer, SynchronizerStats'"

run_test "serial-interface import" \
    "python3 -c 'from serial_interface import SerialHandler, SerialConfig'"

run_test "can-interface import" \
    "python3 -c 'from can_interface import CANFrame, CANHandler'"

echo ""
echo "=== Functional Tests ==="
echo ""

# Test FrameSynchronizer functionality
run_test "FrameSynchronizer creation" \
    "python3 -c 'from tmtc_core import FrameSynchronizer; sync = FrameSynchronizer()'"

run_test "FrameSynchronizer stats" \
    "python3 -c 'from tmtc_core import FrameSynchronizer; sync = FrameSynchronizer(); stats = sync.get_stats(); assert hasattr(stats, \"frames_found\")'"

run_test "SerialConfig creation" \
    "python3 -c 'from serial_interface import SerialConfig; cfg = SerialConfig(port=\"/dev/null\", baudrate=115200)'"

run_test "CANFrame creation" \
    "python3 -c 'from can_interface import CANFrame; frame = CANFrame(can_id=0x123, data=b\"\\x01\\x02\\x03\", dlc=3)'"

echo ""
echo "=== Example Files Test ==="
echo ""

run_test "can_tm_plotter.py exists" \
    "test -f examples/serial_tm_plotter/can_tm_plotter.py"

run_test "can_tm_plotter.py imports" \
    "python3 -c 'import sys; sys.path.insert(0, \"examples/serial_tm_plotter\"); import can_tm_plotter'"

run_test "example config exists" \
    "test -f examples/serial_tm_plotter/can_tm_config_example.yaml"

run_test "example protocol exists" \
    "test -f examples/serial_tm_plotter/can_tm_protocol.yaml"

echo ""
echo "=== Package Files Test ==="
echo ""

run_test "pyproject.toml exists" \
    "test -f pyproject.toml"

run_test "requirements.txt exists" \
    "test -f requirements.txt"

run_test "PACKAGE.md exists" \
    "test -f PACKAGE.md"

run_test "QUICKSTART.md exists" \
    "test -f QUICKSTART.md"

echo ""
echo "========================================="
echo "  Test Results"
echo "========================================="
echo ""
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"
echo ""

if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "${GREEN}All tests passed! ✓${NC}"
    echo ""
    echo "The TMTC package is properly installed and ready to use."
    echo ""
    echo "Try the quick start guide:"
    echo "  cat QUICKSTART.md"
    echo ""
    echo "Run an example:"
    echo "  python3 examples/serial_tm_plotter/can_tm_plotter.py --help"
    exit 0
else
    echo -e "${RED}Some tests failed!${NC}"
    echo ""
    echo "Try reinstalling:"
    echo "  ./install_package.sh"
    echo ""
    echo "Or install manually:"
    echo "  pip install -r requirements.txt"
    exit 1
fi
