// types.ts - Type definitions for TMTC Web UI

export interface UnifiedMessage {
  topic: string
  timestamp: string
  type: 'tm' | 'can' | 'event' | 'config' | 'command'
  data: any
}

export interface TMMessage {
  message_id: string
  name: string
  fields: Record<string, any>
  raw?: Record<string, any>
}

export interface CANFrame {
  can_id: number
  can_id_hex: string
  dlc: number
  data: number[]
  data_hex: string
  id_type: 'standard' | 'extended'
}

export interface SystemEvent {
  event: string
  subsystem: string
  details: Record<string, any>
}

export interface SerialConfig {
  port: string
  baudrate: number
  timeout?: number
  auto_reconnect?: boolean
  reconnect_delay?: number
  buffer_size?: number
  auto_connect?: boolean
}

export interface CANConfig {
  enabled: boolean
  rx_message_name: string
  tx_message_name: string
}

export interface CANFilter {
  mode: 'accept' | 'reject'
  ids: number[]
}

export interface WebSocketConfig {
  enabled: boolean
  max_clients: number
  buffer_size: number
  rate_limit: number | null
  auto_start: boolean
}

export interface ProtocolInfo {
  id: string
  name: string
  version: string
  active: boolean
}

export interface SerialPort {
  port: string
  description: string
  hwid?: string
}

export interface ConnectionStatus {
  connected: boolean
  port: string
  state?: string
  uptime?: number
}

export interface SystemStats {
  serial?: {
    bytes_received: number
    bytes_sent: number
    errors: number
  }
  can?: {
    frames_received: number
    frames_sent: number
    frames_filtered: number
  }
  protocol?: {
    tm_messages: number
    tc_messages: number
    errors: number
  }
}

export interface WebSocketStats {
  enabled: boolean
  connected_clients: number
  messages_sent: number
  tm_messages_sent: number
  can_frames_sent: number
  events_sent: number
}

export interface SystemInfo {
  name: string
  version: string
  uptime: number
  platform: {
    system: string
    release: string
    python: string
  }
}

export interface HealthStatus {
  status: 'healthy' | 'degraded' | 'unhealthy'
  components: Record<string, string>
  timestamp: string
}
