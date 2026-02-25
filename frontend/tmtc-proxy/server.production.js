/**
 * Production Proxy Configuration
 * 
 * This configuration assumes the Vue3 app is built and served statically.
 * Use this when deploying to production.
 */

const express = require('express');
const { createProxyMiddleware } = require('http-proxy-middleware');
const path = require('path');

const app = express();

const config = {
  port: process.env.PORT || 8080,
  backend: process.env.BACKEND_URL || 'http://localhost:5000',
  staticDir: process.env.STATIC_DIR || path.join(__dirname, '../tmtc-web-ui/dist')
};

// Logging
app.use((req, res, next) => {
  console.log(`[${new Date().toISOString()}] ${req.method} ${req.url}`);
  next();
});

// Health check
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'tmtc-proxy',
    version: '1.0.0',
    mode: 'production',
    uptime: process.uptime()
  });
});

// API and WebSocket proxy
const apiProxy = createProxyMiddleware({
  target: config.backend,
  changeOrigin: true,
  ws: true,
  logLevel: 'info',
  onError: (err, req, res) => {
    console.error('Backend error:', err.message);
    res.status(502).json({
      error: 'Bad Gateway',
      message: 'Backend server unavailable'
    });
  }
});

app.use('/api', apiProxy);
app.use('/socket.io', apiProxy);

// Serve static files (built Vue3 app)
app.use(express.static(config.staticDir));

// SPA fallback - serve index.html for all other routes
app.get('*', (req, res) => {
  res.sendFile(path.join(config.staticDir, 'index.html'));
});

// Start server
const server = app.listen(config.port, () => {
  console.log('\n╔════════════════════════════════════════════════════════════╗');
  console.log('║     TMTC Proxy Server (Production Mode)                   ║');
  console.log('╚════════════════════════════════════════════════════════════╝\n');
  console.log(`  🚀 Server running on: http://localhost:${config.port}`);
  console.log(`  📁 Static files from: ${config.staticDir}`);
  console.log(`  📡 Backend API:       ${config.backend}`);
  console.log('');
  console.log('  Press Ctrl+C to stop\n');
});

// WebSocket upgrade
server.on('upgrade', (req, socket, head) => {
  apiProxy.upgrade(req, socket, head);
});

// Graceful shutdown
['SIGTERM', 'SIGINT'].forEach(signal => {
  process.on(signal, () => {
    console.log(`\n🛑 Received ${signal}, shutting down...`);
    server.close(() => {
      console.log('✅ Server closed');
      process.exit(0);
    });
  });
});

module.exports = app;
