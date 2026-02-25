# TMTC Web UI

Modern Vue3 web interface for TM/TC system configuration and monitoring with real-time WebSocket data streaming.

## Technology Stack

- **Vue 3** - Composition API with `<script setup>`
- **TypeScript** - Full type safety
- **Pinia** - State management
- **Vue Router** - Navigation
- **Vuetify 3** - Material Design components (Dark theme)
- **Vite** - Fast build tool
- **Socket.IO Client** - WebSocket communication
- **Axios** - HTTP client
- **Chart.js** - Data visualization (ready to use)

## Features

### Layout
- ✅ **Dark Theme** by default (Vuetify Material Design)
- ✅ **Top App Bar** with system status
- ✅ **Left Navigation Drawer** with all views
- ✅ **Responsive** design

### Views

1. **Dashboard** (`/`)
   - System information
   - Health status
   - Statistics overview
   - Quick actions

2. **Data Monitor** (`/data`)
   - Real-time TM messages display
   - Real-time CAN frames display
   - System events timeline
   - WebSocket connection control
   - Message statistics

3. **Serial Configuration** (`/serial`)
   - Port selection
   - Baudrate configuration
   - Connection management
   - Available ports list

4. **CAN Configuration** (`/can`)
   - CAN filter management
   - Frame sending interface
   - Configuration options

5. **Protocol Configuration** (`/protocol`)
   - Protocol management
   - Upload/delete protocols
   - Active protocol selection

6. **WebSocket Configuration** (`/websocket`)
   - Start/stop streaming
   - Client management
   - Configuration options

7. **Settings** (`/settings`)
   - General application settings

## Unified Messaging Protocol

All middleware (WebSocket, MQTT, ROS2, Links-and-Nodes) uses a unified message format:

```typescript
{
  topic: string        // e.g., "tmtc/tm/sensor_data"
  timestamp: string    // ISO8601
  type: string         // "tm", "can", "event", "config", "command"
  data: any           // Type-specific payload
}
```

### Topic Hierarchy

```
tmtc/
├── tm/<message_name>      # Telemetry
├── can/<can_id>           # CAN frames
├── system/<event>         # System events
├── config/<component>     # Configuration
└── command/<type>         # Commands
```

See `MESSAGING_PROTOCOL.md` for complete specification.

## Installation

```bash
# Install dependencies
npm install

# Development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

## Development

### Project Structure

```
src/
├── components/       # Reusable Vue components
├── views/           # Page views
├── stores/          # Pinia stores
│   ├── system.ts    # System state
│   ├── serial.ts    # Serial configuration
│   └── websocketData.ts  # WebSocket data
├── services/        # API services
│   ├── api.ts       # REST API client
│   └── websocket.ts # WebSocket client
├── types/           # TypeScript types
├── router/          # Vue Router
├── plugins/         # Vue plugins
│   └── vuetify.ts   # Vuetify theme
├── App.vue          # Main app component
└── main.ts          # Entry point
```

### Adding a New View

1. Create view in `src/views/MyView.vue`
2. Add route in `src/router/index.ts`:
```typescript
{
  path: '/myview',
  name: 'MyView',
  component: () => import('@/views/MyView.vue'),
  meta: { title: 'My View', icon: 'mdi-icon-name' }
}
```

3. View automatically appears in navigation drawer

### Using Stores

```vue
<script setup lang="ts">
import { useSystemStore } from '@/stores/system'

const systemStore = useSystemStore()

// Access state
const info = computed(() => systemStore.info)

// Call actions
await systemStore.fetchInfo()
</script>
```

### WebSocket Integration

```vue
<script setup lang="ts">
import { useWebSocketDataStore } from '@/stores/websocketData'

const wsStore = useWebSocketDataStore()

// Connect
await wsStore.connect()

// Subscribe to topics
wsStore.subscribeAll()

// Access data
const messages = computed(() => wsStore.latestTM)
</script>
```

## API Endpoints

All endpoints are proxied through Vite dev server to `/api/v1/*`

### REST API

- System: `/api/v1/system/*`
- TMTC: `/api/v1/tmtc/*`
- WebSocket Control: `/api/v1/websocket/*`

### WebSocket

Connect to: `http://localhost:5000` (or your backend URL)

## Configuration

### Backend URL

Update in `vite.config.ts`:

```typescript
server: {
  proxy: {
    '/api': {
      target: 'http://your-backend:5000',
      changeOrigin: true
    }
  }
}
```

### WebSocket URL

Update in components or use environment variable:

```typescript
await wsStore.connect('http://your-backend:5000')
```

## Theme Customization

Edit `src/plugins/vuetify.ts`:

```typescript
const tmtcDark = {
  dark: true,
  colors: {
    primary: '#2196F3',    // Blue
    secondary: '#00BCD4',  // Cyan
    // ... customize colors
  }
}
```

## Building for Production

```bash
# Build
npm run build

# Output in dist/
# Deploy dist/ folder to web server
```

## Docker Deployment

```dockerfile
FROM node:18 as build
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

## Future Enhancements

Planned features (not yet implemented):

- [ ] SerialConfig.vue - Complete serial configuration
- [ ] CANConfig.vue - Complete CAN configuration
- [ ] ProtocolConfig.vue - Protocol upload/management
- [ ] WebSocketConfig.vue - WebSocket configuration
- [ ] Settings.vue - Application settings
- [ ] Charts for data visualization
- [ ] Data export functionality
- [ ] User authentication
- [ ] Theme switcher (light/dark)

## Browser Support

- Chrome/Edge 90+
- Firefox 88+
- Safari 14+

## Development Server

```bash
npm run dev
```

Access at: http://localhost:3000

Backend API at: http://localhost:5000

## License

MIT
