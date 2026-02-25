@echo off
REM TMTC System Startup Script for Windows
REM Starts all services in the correct order

echo ================================================================
echo            TMTC System Startup Script
echo ================================================================
echo.

echo [1/4] Checking Python backend...
if not exist "..\tmtc-application" (
    echo Error: tmtc-application not found
    exit /b 1
)
echo OK: Python backend found
echo.

echo [2/4] Checking Vue3 frontend...
if not exist "..\tmtc-web-ui" (
    echo Error: tmtc-web-ui not found
    exit /b 1
)

if not exist "..\tmtc-web-ui\node_modules" (
    echo Installing Vue3 dependencies...
    cd ..\tmtc-web-ui
    call npm install
    cd ..\tmtc-proxy
)
echo OK: Vue3 frontend ready
echo.

echo [3/4] Installing proxy dependencies...
if not exist "node_modules" (
    call npm install
)
echo OK: Proxy dependencies installed
echo.

echo [4/4] Starting services...
echo.

REM Create logs directory
if not exist "logs" mkdir logs

REM Start Python backend
echo Starting Python backend (port 5000)...
cd ..\tmtc-application
start "TMTC Backend" /min cmd /c "python -m tmtc_application.main --config config\config.yaml > ..\tmtc-proxy\logs\backend.log 2>&1"
cd ..\tmtc-proxy

REM Wait for backend
timeout /t 3 /nobreak > nul

REM Start Vue3 frontend
echo Starting Vue3 frontend (port 3000)...
cd ..\tmtc-web-ui
start "TMTC Frontend" /min cmd /c "npm run dev > ..\tmtc-proxy\logs\frontend.log 2>&1"
cd ..\tmtc-proxy

REM Wait for frontend
timeout /t 5 /nobreak > nul

REM Start proxy
echo Starting reverse proxy (port 8080)...
echo.
echo ===============================================================
echo All services started successfully!
echo ===============================================================
echo.
echo Access the application at:
echo   • Main UI:       http://localhost:8080
echo   • Data Monitor:  http://localhost:8080/data
echo   • API Docs:      http://localhost:8080/api/docs
echo   • Health Check:  http://localhost:8080/health
echo.
echo Individual services:
echo   • Backend:       http://localhost:5000
echo   • Frontend:      http://localhost:3000
echo.
echo Logs are available in:
echo   • Backend:       logs\backend.log
echo   • Frontend:      logs\frontend.log
echo.
echo Press Ctrl+C to stop the proxy server
echo (Note: Backend and Frontend will continue running in separate windows)
echo.

call npm start
