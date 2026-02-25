#!/bin/bash
# Quick installation check script

echo "TMTC Installation Check"
echo "========================"
echo ""

# Detect Python command
if [ -f ".pyenv/bin/python3" ]; then
    PYTHON=".pyenv/bin/python3"
    PIP=".pyenv/bin/pip"
    echo "Using virtual environment: .pyenv/"
elif [ -n "$VIRTUAL_ENV" ]; then
    PYTHON="python3"
    PIP="pip"
    echo "Using active virtual environment: $VIRTUAL_ENV"
else
    PYTHON="python3"
    PIP="pip3"
    echo "Using system Python"
fi
echo ""

# Python version
echo "Python version:"
$PYTHON --version
echo ""

# Check which Python is being used
echo "Python location:"
which $PYTHON || echo $PYTHON
echo ""

# List installed TMTC packages
echo "Installed TMTC packages:"
$PIP list 2>/dev/null | grep -E "(tmtc|pyyaml|pyserial|pydantic)" || echo "  None found"
echo ""

# Test imports
echo "Testing imports..."
echo ""

test_import() {
    local module=$1
    local message=$2

    if $PYTHON -c "import $module" 2>/dev/null; then
        echo "  ✓ $message"
        return 0
    else
        echo "  ✗ $message - FAILED"
        $PYTHON -c "import $module" 2>&1 | head -3 | sed 's/^/    /'
        return 1
    fi
}

FAILED=0

test_import "tmtc" "tmtc" || ((FAILED++))
test_import "tmtc.core" "tmtc.core" || ((FAILED++))
test_import "tmtc.core.frame" "tmtc.core.frame" || ((FAILED++))
test_import "tmtc.interfaces.serial" "tmtc.interfaces.serial" || ((FAILED++))
test_import "tmtc.interfaces.can" "tmtc.interfaces.can" || ((FAILED++))
test_import "yaml" "pyyaml" || ((FAILED++))

echo ""

if [ $FAILED -eq 0 ]; then
    echo "✓ All checks passed!"
    echo ""
    echo "You can now use the package:"
    echo "  $PYTHON -c 'from tmtc.core.frame import FrameSynchronizer'"
    echo "  $PYTHON -c 'from tmtc.interfaces.serial import SerialHandler'"
    echo "  $PYTHON -c 'from tmtc.interfaces.can import CANFrame'"
    echo ""
    echo "Run examples:"
    echo "  $PYTHON examples/serial_tm_plotter/can_tm_plotter.py --help"
else
    echo "✗ $FAILED checks failed!"
    echo ""
    echo "Try reinstalling:"
    echo "  ./install_package.sh"
    echo ""
    echo "Or install manually:"
    echo "  $PIP install -e ."
    echo ""
    echo "For more help, see:"
    echo "  - INSTALL_GUIDE.md"
    echo "  - QUICKSTART.md"
fi
