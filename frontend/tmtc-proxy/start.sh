#!/bin/bash

# TMTC System Startup Script
# Starts all services in the correct order

set -e

echo "╔════════════════════════════════════════════════════════════╗"
echo "║           TMTC System Startup Script                      ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if Python backend is installed
echo -e "${YELLOW}[1/4] Checking Python backend...${NC}"
if [ ! -d "../tmtc-application" ]; then
    echo -e "${RED}Error: tmtc-application not found${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Python backend found${NC}"
echo ""

# Check if Vue3 frontend is installed
echo -e "${YELLOW}[2/4] Checking Vue3 frontend...${NC}"
if [ ! -d "../tmtc-web-ui" ]; then
    echo -e "${RED}Error: tmtc-web-ui not found${NC}"
    exit 1
fi

if [ ! -d "../tmtc-web-ui/node_modules" ]; then
    echo "Installing Vue3 dependencies..."
    cd ../tmtc-web-ui
    npm install
    cd ../tmtc-proxy
fi
echo -e "${GREEN}✓ Vue3 frontend ready${NC}"
echo ""

# Install proxy dependencies
echo -e "${YELLOW}[3/4] Installing proxy dependencies...${NC}"
if [ ! -d "node_modules" ]; then
    npm install
fi
echo -e "${GREEN}✓ Proxy dependencies installed${NC}"
echo ""

# Start services
echo -e "${YELLOW}[4/4] Starting services...${NC}"
echo ""

# Start Python backend in background
echo "Starting Python backend (port 5000)..."
cd ../tmtc-application
python3 -m tmtc_application.main --config config/config.yaml > ../tmtc-proxy/logs/backend.log 2>&1 &
BACKEND_PID=$!
echo "  Backend PID: $BACKEND_PID"
cd ../tmtc-proxy

# Wait for backend to start
sleep 3

# Start Vue3 frontend in background
echo "Starting Vue3 frontend (port 3000)..."
cd ../tmtc-web-ui
npm run dev > ../tmtc-proxy/logs/frontend.log 2>&1 &
FRONTEND_PID=$!
echo "  Frontend PID: $FRONTEND_PID"
cd ../tmtc-proxy

# Wait for frontend to start
sleep 5

# Start proxy server
echo "Starting reverse proxy (port 8080)..."
echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}All services started successfully!${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
echo ""
echo "Access the application at:"
echo "  • Main UI:       http://localhost:8080"
echo "  • Data Monitor:  http://localhost:8080/data"
echo "  • API Docs:      http://localhost:8080/api/docs"
echo "  • Health Check:  http://localhost:8080/health"
echo ""
echo "Individual services:"
echo "  • Backend:       http://localhost:5000"
echo "  • Frontend:      http://localhost:3000"
echo ""
echo "Logs are available in:"
echo "  • Backend:       logs/backend.log"
echo "  • Frontend:      logs/frontend.log"
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Save PIDs for cleanup
echo $BACKEND_PID > .backend.pid
echo $FRONTEND_PID > .frontend.pid

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "Stopping services..."
    
    if [ -f .backend.pid ]; then
        BACKEND_PID=$(cat .backend.pid)
        kill $BACKEND_PID 2>/dev/null || true
        rm .backend.pid
        echo "  ✓ Backend stopped"
    fi
    
    if [ -f .frontend.pid ]; then
        FRONTEND_PID=$(cat .frontend.pid)
        kill $FRONTEND_PID 2>/dev/null || true
        rm .frontend.pid
        echo "  ✓ Frontend stopped"
    fi
    
    echo "  ✓ Proxy stopped"
    echo ""
    echo "All services stopped."
    exit 0
}

# Register cleanup on exit
trap cleanup SIGINT SIGTERM EXIT

# Start proxy server (this blocks)
npm start
