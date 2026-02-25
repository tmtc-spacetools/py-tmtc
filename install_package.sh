#!/bin/bash
# TMTC Package Installation Script

set -e  # Exit on error

echo "========================================="
echo "  TMTC Package Installation"
echo "========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Detect pip command (prefer virtual environment)
if [ -f ".pyenv/bin/pip" ]; then
    PIP_CMD=".pyenv/bin/pip"
    PYTHON_CMD=".pyenv/bin/python3"
    echo -e "${GREEN}Using virtual environment:${NC} .pyenv/"
elif [ -n "$VIRTUAL_ENV" ]; then
    PIP_CMD="pip"
    PYTHON_CMD="python3"
    echo -e "${GREEN}Using active virtual environment:${NC} $VIRTUAL_ENV"
else
    PIP_CMD="pip3"
    PYTHON_CMD="python3"
    echo -e "${YELLOW}No virtual environment detected, using system pip${NC}"
    echo "Consider creating a virtual environment first:"
    echo "  python3 -m venv .venv"
    echo "  source .venv/bin/activate"
    echo ""
    read -p "Continue with system pip? [y/N]: " CONTINUE
    if [[ ! $CONTINUE =~ ^[Yy]$ ]]; then
        echo "Installation cancelled"
        exit 0
    fi
fi
echo ""

# Check Python version
echo -n "Checking Python version... "
PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
REQUIRED_VERSION="3.8"

if $PYTHON_CMD -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)"; then
    echo -e "${GREEN}OK${NC} (Python $PYTHON_VERSION)"
else
    echo -e "${RED}FAILED${NC}"
    echo "Python 3.8 or higher is required. Found: $PYTHON_VERSION"
    exit 1
fi

# Check pip
echo -n "Checking pip... "
if command -v $PIP_CMD &> /dev/null; then
    echo -e "${GREEN}OK${NC}"
else
    echo -e "${RED}FAILED${NC}"
    echo "pip is required but not found"
    exit 1
fi

echo ""
echo "Installation Options:"
echo "  1) Core package only"
echo "  2) All extras (includes serial support)"
echo "  3) Development mode (all extras + dev tools + examples)"
echo "  4) Custom (select extras manually)"
echo ""

read -p "Select option [1-4] (default: 1): " INSTALL_OPTION
INSTALL_OPTION=${INSTALL_OPTION:-1}

case $INSTALL_OPTION in
    1)
        echo ""
        echo -e "${YELLOW}Installing TMTC package...${NC}"
        $PIP_CMD install -e .
        ;;
    2)
        echo ""
        echo -e "${YELLOW}Installing TMTC package with all extras...${NC}"
        $PIP_CMD install -e ".[all]"
        ;;
    3)
        echo ""
        echo -e "${YELLOW}Installing development environment...${NC}"
        $PIP_CMD install -e ".[dev,all,examples]"
        ;;
    4)
        echo ""
        echo "Available extras:"
        echo "  - serial (pyserial support)"
        echo "  - all    (all interface extras)"
        echo "  - dev    (development tools)"
        echo "  - examples (matplotlib for plotting examples)"
        echo ""

        EXTRAS=""

        read -p "Include serial extra? [Y/n]: " INSTALL_SERIAL
        INSTALL_SERIAL=${INSTALL_SERIAL:-Y}
        if [[ $INSTALL_SERIAL =~ ^[Yy]$ ]]; then
            EXTRAS="${EXTRAS:+$EXTRAS,}serial"
        fi

        read -p "Include dev tools? [y/N]: " INSTALL_DEV
        if [[ $INSTALL_DEV =~ ^[Yy]$ ]]; then
            EXTRAS="${EXTRAS:+$EXTRAS,}dev"
        fi

        read -p "Include examples extra? [y/N]: " INSTALL_EXAMPLES
        if [[ $INSTALL_EXAMPLES =~ ^[Yy]$ ]]; then
            EXTRAS="${EXTRAS:+$EXTRAS,}examples"
        fi

        echo ""
        echo -e "${YELLOW}Installing TMTC package...${NC}"
        if [ -n "$EXTRAS" ]; then
            $PIP_CMD install -e ".[$EXTRAS]"
        else
            $PIP_CMD install -e .
        fi
        ;;
    *)
        echo -e "${RED}Invalid option!${NC}"
        exit 1
        ;;
esac

echo ""
echo -e "${GREEN}========================================="
echo "  Installation Complete!"
echo "=========================================${NC}"
echo ""
echo "Installed packages:"
$PIP_CMD list | grep -i tmtc || echo "  (No TMTC packages found in pip list)"

echo ""
echo "Quick test:"
echo "  $PYTHON_CMD -c 'import tmtc; print(\"✓ tmtc works!\")'"
echo ""

echo "Try the examples:"
if [ "$PIP_CMD" = ".pyenv/bin/pip" ]; then
    echo "  cd examples/serial_tm_plotter"
    echo "  $PYTHON_CMD can_tm_plotter.py --help"
else
    echo "  cd examples/serial_tm_plotter"
    echo "  python3 can_tm_plotter.py --help"
fi
echo ""

echo "Documentation:"
echo "  - QUICKSTART.md  - Quick start guide"
echo "  - PACKAGE.md     - API documentation"
echo "  - INSTALL_GUIDE.md - Detailed installation help"
echo ""

if [ "$PIP_CMD" = "pip3" ]; then
    echo -e "${YELLOW}Note: You installed with system pip.${NC}"
    echo "If you get import errors, make sure you're using the correct Python:"
    echo "  which python3"
    echo "  python3 -m site"
fi
