# TMTC Reverse Proxy

Simple Node.js reverse proxy that bundles all TMTC services into a single port.

## What It Does

Combines three separate services into one unified URL:

```
Port 8080 (Proxy)
├── /                    → Vue3 Web UI (port 3000)
├── /api/*               → Python Backend (port 5000)
├── /socket.io/*         → WebSocket (port 5000)
└── /api/docs            → Swagger UI (port 5000)
```

## Features

- ✅ **Single Port Access** - Everything on port 8080
- ✅ **WebSocket Support** - Full Socket.IO proxying
- ✅ **Auto-Reconnect** - Handles backend restarts
- ✅ **CORS Enabled** - Cross-origin support
- ✅ **Health Check** - Monitor service status
- ✅ **Error Pages** - Helpful error messages
- ✅ **Logging** - Request logging
- ✅ **Graceful Shutdown** - Clean exit

## Quick Start

### Option 1: All-in-One Script (Recommended)

**Linux/Mac:**
```bash
cd tmtc-proxy
chmod +x start.sh
./start.sh
```

**Windows:**
```batch
cd tmtc-proxy
start.bat
```

This automatically:
1. Checks dependencies
2. Starts Python backend (port 5000)
3. Starts Vue3 frontend (port 3000)
4. Starts reverse proxy (port 8080)

**Access at:** http://localhost:8080

### Option 2: Manual Start

**Terminal 1 - Backend:**
```bash
cd tmtc-application
tmtc-app --config config/config.yaml
# Runs on port 5000
```

**Terminal 2 - Frontend:**
```bash
cd tmtc-web-ui
npm install
npm run dev
# Runs on port 3000
```

**Terminal 3 - Proxy:**
```bash
cd tmtc-proxy
npm install
npm start
# Runs on port 8080
```

## Installation

```bash
cd tmtc-proxy
npm install
```

## Usage

### Development Mode

```bash
npm start
# or
node server.js
```

**Environment Variables:**
```bash
PORT=8080                              # Proxy port
WEB_UI_URL=http://localhost:3000       # Vue3 dev server
BACKEND_URL=http://localhost:5000      # Python backend
ENABLE_CORS=true                       # CORS enabled
```

### Production Mode

For production, build the Vue3 app first:

```bash
# Build frontend
cd tmtc-web-ui
npm run build

# Start production proxy
cd tmtc-proxy
NODE_ENV=production node server.production.js
```

Production mode serves built static files instead of proxying to Vite.

## Endpoints

### Proxy Endpoints

| URL | Proxied To | Description |
|-----|------------|-------------|
| `http://localhost:8080/` | `http://localhost:3000` | Vue3 Web UI |
| `http://localhost:8080/api/*` | `http://localhost:5000/api/*` | REST API |
| `http://localhost:8080/socket.io/*` | `http://localhost:5000/socket.io/*` | WebSocket |
| `http://localhost:8080/health` | *(proxy itself)* | Health check |

### Direct Access (Bypassing Proxy)

| Service | URL | Purpose |
|---------|-----|---------|
| Backend | `http://localhost:5000` | Direct API access |
| Frontend | `http://localhost:3000` | Direct UI access (dev) |
| Proxy | `http://localhost:8080` | Unified access |

## Health Check

```bash
curl http://localhost:8080/health
```

Response:
```json
{
  "status": "healthy",
  "service": "tmtc-proxy",
  "version": "1.0.0",
  "uptime": 123.45,
  "endpoints": {
    "webUI": "http://localhost:3000",
    "backend": "http://localhost:5000"
  }
}
```

## Error Handling

### Backend Unavailable

If Python backend is not running, API requests return:

```json
{
  "error": "Bad Gateway",
  "message": "Backend server unavailable",
  "backend": "http://localhost:5000"
}
```

**Fix:** Start the backend server

### Frontend Unavailable

If Vue3 dev server is not running, shows a helpful error page with instructions.

**Fix:** Start the frontend dev server

## Configuration

### Environment Variables

Create `.env` file:

```bash
PORT=8080
WEB_UI_URL=http://localhost:3000
BACKEND_URL=http://localhost:5000
ENABLE_CORS=true
```

### Custom Ports

```bash
# Use different ports
PORT=9000 \
WEB_UI_URL=http://localhost:3001 \
BACKEND_URL=http://localhost:5001 \
npm start
```

## Docker Deployment

### Development

```bash
docker-compose up
```

Services:
- Backend: `http://localhost:5000`
- Frontend: `http://localhost:3000`
- Proxy: `http://localhost:8080` ✅ **Use this**

### Production

```dockerfile
# Build frontend
docker build -t tmtc-frontend ../tmtc-web-ui

# Build backend
docker build -t tmtc-backend ../tmtc-application

# Build and run proxy
docker build -t tmtc-proxy .
docker run -p 8080:8080 \
  -e BACKEND_URL=http://backend:5000 \
  -e WEB_UI_URL=http://frontend:80 \
  tmtc-proxy
```

## Logs

Logs are saved to `logs/` directory when using startup scripts:

```bash
tail -f logs/backend.log    # Python backend logs
tail -f logs/frontend.log   # Vue3 dev server logs
```

Proxy logs go to stdout.

## Architecture

```
┌─────────────────────────────────────────┐
│      Client (Browser)                   │
│      http://localhost:8080              │
└──────────────┬──────────────────────────┘
               │
               ↓
┌─────────────────────────────────────────┐
│   Node.js Reverse Proxy (8080)          │
│   • Routes requests                     │
│   • Proxies WebSocket                   │
│   • Handles errors                      │
└──────────────┬──────────────────────────┘
               │
        ┌──────┴──────┐
        ↓             ↓
┌───────────┐   ┌─────────────┐
│ Vue3 UI   │   │ Python API  │
│ (3000)    │   │ (5000)      │
│ Frontend  │   │ Backend     │
└───────────┘   └─────────────┘
```

## Troubleshooting

### Port Already in Use

```bash
# Find process using port 8080
lsof -i :8080  # Mac/Linux
netstat -ano | findstr :8080  # Windows

# Kill process
kill -9 <PID>  # Mac/Linux
taskkill /PID <PID> /F  # Windows
```

### Backend Connection Issues

1. Check backend is running: `curl http://localhost:5000/api/v1/system/health`
2. Check proxy logs for errors
3. Verify `BACKEND_URL` environment variable

### Frontend Not Loading

1. Check frontend is running: `curl http://localhost:3000`
2. Check Node.js version: `node -v` (requires 18+)
3. Reinstall dependencies: `cd tmtc-web-ui && npm install`

### WebSocket Connection Failed

1. Check browser console for errors
2. Verify backend WebSocket is running
3. Test direct connection: `wscat -c ws://localhost:5000/socket.io`

## Development

### Watch Mode

```bash
npm run dev
```

Uses `nodemon` to auto-restart on file changes.

### Testing

```bash
# Test health endpoint
curl http://localhost:8080/health

# Test API proxy
curl http://localhost:8080/api/v1/system/info

# Test WebSocket (requires wscat)
npm install -g wscat
wscat -c ws://localhost:8080/socket.io
```

## Production Checklist

- [ ] Build Vue3 app: `cd tmtc-web-ui && npm run build`
- [ ] Use `server.production.js`
- [ ] Set `NODE_ENV=production`
- [ ] Configure production backend URL
- [ ] Enable HTTPS (use nginx/caddy in front)
- [ ] Set up process manager (PM2)
- [ ] Configure logging
- [ ] Set up monitoring

## PM2 Deployment

```bash
# Install PM2
npm install -g pm2

# Start with PM2
pm2 start server.js --name tmtc-proxy

# Save configuration
pm2 save

# Setup auto-restart on boot
pm2 startup
```

## License

MIT
