// services/api.ts - API service layer

import axios, { AxiosInstance } from 'axios'
import type {
  SerialConfig,
  SerialPort,
  ConnectionStatus,
  CANConfig,
  CANFilter,
  WebSocketConfig,
  WebSocketStats,
  ProtocolInfo,
  SystemStats,
  SystemInfo,
  HealthStatus,
  TMMessage,
  CANFrame
} from '@/types'

class ApiService {
  private client: AxiosInstance

  constructor(baseURL: string = '/api/v1') {
    this.client = axios.create({
      baseURL,
      headers: {
        'Content-Type': 'application/json'
      }
    })
  }

  // System endpoints
  async getSystemInfo(): Promise<SystemInfo> {
    const response = await this.client.get('/system/info')
    return response.data
  }

  async getHealthStatus(): Promise<HealthStatus> {
    const response = await this.client.get('/system/health')
    return response.data
  }

  // Protocol endpoints
  async getProtocols(): Promise<ProtocolInfo[]> {
    const response = await this.client.get('/protocols')
    return response.data
  }

  async getProtocol(id: string): Promise<any> {
    const response = await this.client.get(`/protocols/${id}`)
    return response.data
  }

  async uploadProtocol(protocol: any): Promise<void> {
    await this.client.post('/protocols', protocol)
  }

  async deleteProtocol(id: string): Promise<void> {
    await this.client.delete(`/protocols/${id}`)
  }

  async getActiveProtocol(): Promise<any> {
    const response = await this.client.get('/protocols/active')
    return response.data
  }

  async setActiveProtocol(id: string): Promise<void> {
    await this.client.put('/protocols/active', { protocol_id: id })
  }

  // Serial endpoints
  async getSerialPorts(): Promise<SerialPort[]> {
    const response = await this.client.get('/serial/ports')
    return response.data
  }

  async getSerialConfig(): Promise<SerialConfig> {
    const response = await this.client.get('/serial/config')
    return response.data
  }

  async updateSerialConfig(config: SerialConfig): Promise<void> {
    await this.client.put('/serial/config', config)
  }

  async getConnectionStatus(): Promise<ConnectionStatus> {
    const response = await this.client.get('/serial/connection')
    return response.data
  }

  async connect(): Promise<void> {
    await this.client.post('/serial/connection')
  }

  async disconnect(): Promise<void> {
    await this.client.delete('/serial/connection')
  }

  // CAN endpoints
  async getCANConfig(): Promise<CANConfig> {
    const response = await this.client.get('/can/config')
    return response.data
  }

  async updateCANConfig(config: CANConfig): Promise<void> {
    await this.client.put('/can/config', config)
  }

  async getCANFilters(): Promise<CANFilter> {
    const response = await this.client.get('/can/filters')
    return response.data
  }

  async setCANFilters(filters: CANFilter): Promise<void> {
    await this.client.put('/can/filters', filters)
  }

  async sendCANFrame(frame: Partial<CANFrame>): Promise<void> {
    await this.client.post('/can/send', frame)
  }

  // WebSocket endpoints
  async getWebSocketStatus(): Promise<WebSocketStats> {
    const response = await this.client.get('/websocket/status')
    return response.data
  }

  async startWebSocket(): Promise<void> {
    await this.client.post('/websocket/start')
  }

  async stopWebSocket(): Promise<void> {
    await this.client.post('/websocket/stop')
  }

  async getWebSocketConfig(): Promise<WebSocketConfig> {
    const response = await this.client.get('/websocket/config')
    return response.data
  }

  async updateWebSocketConfig(config: WebSocketConfig): Promise<void> {
    await this.client.put('/websocket/config', config)
  }

  async getWebSocketStats(): Promise<WebSocketStats> {
    const response = await this.client.get('/websocket/stats')
    return response.data
  }

  // Monitoring endpoints
  async getSystemStats(): Promise<SystemStats> {
    const response = await this.client.get('/monitoring/stats')
    return response.data
  }

  async getLatestTM(limit: number = 10): Promise<any[]> {
    const response = await this.client.get(`/monitoring/tm/latest?limit=${limit}`)
    return response.data
  }

  async getLatestCAN(limit: number = 10): Promise<any[]> {
    const response = await this.client.get(`/monitoring/can/latest?limit=${limit}`)
    return response.data
  }
}

export const api = new ApiService()
