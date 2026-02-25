/**
 * TMTC Reverse Proxy Server
 * 
 * Bundles all services into a single port:
 * - Web UI (Vue3 frontend)
 * - REST API (Python backend)
 * - WebSocket (Socket.IO)
 * - API Documentation (Swagger)
 */

const express = require('express');
const { createProxyMiddleware } = require('http-proxy-middleware');
const cors = require('cors');

const app = express();

// Configuration
const config = {
  port: process.env.PORT || 8080,
  webUI: process.env.WEB_UI_URL || 'http://localhost:3000',
  backend: process.env.BACKEND_URL || 'http://localhost:5000',
  enableCors: process.env.ENABLE_CORS !== 'false'
};

// Enable CORS if configured
if (config.enableCors) {
  app.use(cors());
}

// Logging middleware
app.use((req, res, next) => {
  console.log(`[${new Date().toISOString()}] ${req.method} ${req.url}`);
  next();
});

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'tmtc-proxy',
    version: '1.0.0',
    uptime: process.uptime(),
    endpoints: {
      webUI: config.webUI,
      backend: config.backend
    }
  });
});

// Proxy configuration for backend API and WebSocket
const apiProxy = createProxyMiddleware({
  target: config.backend,
  changeOrigin: true,
  ws: true, // Enable WebSocket proxying
  logLevel: 'info',
  onError: (err, req, res) => {
    console.error('Proxy Error:', err.message);
    res.status(502).json({
      error: 'Bad Gateway',
      message: 'Backend server unavailable',
      backend: config.backend
    });
  },
  onProxyReq: (proxyReq, req, res) => {
    // Log proxied requests
    if (req.url.startsWith('/api') || req.url.startsWith('/socket.io')) {
      console.log(`  → Proxying to backend: ${config.backend}${req.url}`);
    }
  }
});

// Proxy configuration for Web UI
const webUIProxy = createProxyMiddleware({
  target: config.webUI,
  changeOrigin: true,
  ws: true, // Enable hot reload WebSocket
  logLevel: 'silent', // Less verbose for UI assets
  onError: (err, req, res) => {
    console.error('Web UI Error:', err.message);
    res.status(502).send(`
      <!DOCTYPE html>
      <html>
        <head>
          <title>TMTC - Service Unavailable</title>
          <style>
            body {
              font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
              background: #1a1a1a;
              color: #fff;
              display: flex;
              align-items: center;
              justify-content: center;
              height: 100vh;
              margin: 0;
            }
            .container {
              text-align: center;
              max-width: 600px;
              padding: 40px;
              background: #2a2a2a;
              border-radius: 8px;
              box-shadow: 0 4px 6px rgba(0,0,0,0.3);
            }
            h1 { color: #ff5252; margin-bottom: 20px; }
            .code { 
              background: #1a1a1a;
              padding: 15px;
              border-radius: 4px;
              margin: 20px 0;
              font-family: monospace;
              color: #4caf50;
            }
            .status { color: #ffc107; }
          </style>
        </head>
        <body>
          <div class="container">
            <h1>⚠️ Web UI Unavailable</h1>
            <p>The frontend development server is not running.</p>
            <div class="status">
              <strong>Expected at:</strong> ${config.webUI}
            </div>
            <div class="code">
              <div>cd tmtc-web-ui</div>
              <div>npm install</div>
              <div>npm run dev</div>
            </div>
            <p><small>Proxy server is running on port ${config.port}</small></p>
          </div>
        </body>
      </html>
    `);
  }
});

// Route ordering is important!

// 1. API endpoints (REST + WebSocket)
app.use('/api', apiProxy);
app.use('/socket.io', apiProxy);

// 2. Web UI (must be last - catches all remaining routes)
app.use('/', webUIProxy);

// Start server
const server = app.listen(config.port, () => {
  console.log('\n╔════════════════════════════════════════════════════════════╗');
  console.log('║           TMTC Reverse Proxy Server                       ║');
  console.log('╚════════════════════════════════════════════════════════════╝\n');
  console.log(`  🚀 Server running on: http://localhost:${config.port}`);
  console.log(`  📡 Health check:      http://localhost:${config.port}/health`);
  console.log('');
  console.log('  Proxying:');
  console.log(`    • Web UI:           ${config.webUI} → /`);
  console.log(`    • REST API:         ${config.backend} → /api/*`);
  console.log(`    • WebSocket:        ${config.backend} → /socket.io/*`);
  console.log(`    • API Docs:         ${config.backend}/api/docs → /api/docs`);
  console.log('');
  console.log('  Quick Links:');
  console.log(`    • Dashboard:        http://localhost:${config.port}/`);
  console.log(`    • Data Monitor:     http://localhost:${config.port}/data`);
  console.log(`    • API Docs:         http://localhost:${config.port}/api/docs`);
  console.log(`    • Health Check:     http://localhost:${config.port}/health`);
  console.log('');
  console.log('  Press Ctrl+C to stop\n');
});

// Enable WebSocket upgrade handling
server.on('upgrade', (req, socket, head) => {
  if (req.url.startsWith('/socket.io')) {
    console.log(`WebSocket upgrade: ${req.url} → ${config.backend}`);
    apiProxy.upgrade(req, socket, head);
  } else {
    // Vite HMR WebSocket
    webUIProxy.upgrade(req, socket, head);
  }
});

// Graceful shutdown
process.on('SIGTERM', () => {
  console.log('\n🛑 Received SIGTERM, shutting down gracefully...');
  server.close(() => {
    console.log('✅ Server closed');
    process.exit(0);
  });
});

process.on('SIGINT', () => {
  console.log('\n🛑 Received SIGINT, shutting down gracefully...');
  server.close(() => {
    console.log('✅ Server closed');
    process.exit(0);
  });
});

// Handle uncaught errors
process.on('uncaughtException', (err) => {
  console.error('❌ Uncaught Exception:', err);
  process.exit(1);
});

process.on('unhandledRejection', (reason, promise) => {
  console.error('❌ Unhandled Rejection at:', promise, 'reason:', reason);
  process.exit(1);
});
