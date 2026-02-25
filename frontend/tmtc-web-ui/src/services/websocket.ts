// services/websocket.ts - WebSocket service with unified protocol

import { io, Socket } from 'socket.io-client'
import type { UnifiedMessage, TMMessage, CANFrame, SystemEvent } from '@/types'

export type MessageCallback = (message: UnifiedMessage) => void
export type TMCallback = (data: TMMessage) => void
export type CANCallback = (data: CANFrame) => void
export type EventCallback = (data: SystemEvent) => void

class WebSocketService {
  private socket: Socket | null = null
  private messageCallbacks: MessageCallback[] = []
  private tmCallbacks: TMCallback[] = []
  private canCallbacks: CANCallback[] = []
  private eventCallbacks: EventCallback[] = []
  private connected = false
  private subscribedTopics: Set<string> = new Set()

  connect(url: string = 'http://localhost:5000'): Promise<void> {
    return new Promise((resolve, reject) => {
      this.socket = io(url, {
        transports: ['websocket', 'polling']
      })

      this.socket.on('connect', () => {
        console.log('WebSocket connected')
        this.connected = true
        resolve()
      })

      this.socket.on('disconnect', () => {
        console.log('WebSocket disconnected')
        this.connected = false
      })

      this.socket.on('connect_error', (error) => {
        console.error('WebSocket connection error:', error)
        reject(error)
      })

      // Legacy event handlers (backward compatibility)
      this.socket.on('tm_message', (data: any) => {
        const message: UnifiedMessage = {
          topic: `tmtc/tm/${data.name}`,
          timestamp: data.timestamp,
          type: 'tm',
          data: {
            message_id: data.message_id,
            name: data.name,
            fields: data.fields,
            raw: data.raw
          }
        }
        this.handleMessage(message)
      })

      this.socket.on('can_frame', (data: any) => {
        const message: UnifiedMessage = {
          topic: `tmtc/can/${data.can_id_hex || '0x' + data.can_id.toString(16)}`,
          timestamp: data.timestamp,
          type: 'can',
          data: {
            can_id: data.can_id,
            can_id_hex: data.can_id_hex || '0x' + data.can_id.toString(16),
            dlc: data.dlc,
            data: data.data,
            data_hex: data.data.map((b: number) => b.toString(16).padStart(2, '0')).join(''),
            id_type: data.id_type
          }
        }
        this.handleMessage(message)
      })

      this.socket.on('system_event', (data: any) => {
        const message: UnifiedMessage = {
          topic: `tmtc/system/${data.event_type}`,
          timestamp: data.timestamp,
          type: 'event',
          data: {
            event: data.event_type,
            subsystem: data.event_type.split('_')[0],
            details: data.data
          }
        }
        this.handleMessage(message)
      })

      // New unified message handler
      this.socket.on('message', (message: UnifiedMessage) => {
        this.handleMessage(message)
      })

      this.socket.on('status', (data: any) => {
        console.log('Status:', data)
      })

      // Raw serial data handler
      this.socket.on('serial_data', (data: any) => {
        const message: UnifiedMessage = {
          topic: 'tmtc/serial/raw',
          timestamp: data.timestamp,
          type: 'serial',
          data: {
            raw: data.data,
            hex: data.hex,
            length: data.length
          }
        }
        this.handleMessage(message)
      })
    })
  }

  disconnect(): void {
    if (this.socket) {
      this.socket.disconnect()
      this.socket = null
      this.connected = false
      this.subscribedTopics.clear()
    }
  }

  isConnected(): boolean {
    return this.connected
  }

  // Subscribe to topic (unified protocol)
  subscribe(topic: string): void {
    if (!this.socket) return

    // Legacy subscription (backward compatibility)
    const topicParts = topic.split('/')
    if (topicParts[0] === 'tmtc') {
      const category = topicParts[1]
      if (['tm', 'can', 'events'].includes(category)) {
        this.socket.emit('subscribe', { topics: [category] })
      }
    }

    // New unified subscription
    this.socket.emit('subscribe', { topic })
    this.subscribedTopics.add(topic)
  }

  // Unsubscribe from topic
  unsubscribe(topic: string): void {
    if (!this.socket) return

    this.socket.emit('unsubscribe', { topic })
    this.subscribedTopics.delete(topic)
  }

  // Subscribe to multiple topics
  subscribeMultiple(topics: string[]): void {
    topics.forEach(topic => this.subscribe(topic))
  }

  // Subscribe to all TM messages
  subscribeAllTM(): void {
    this.subscribe('tmtc/tm/#')
  }

  // Subscribe to all CAN frames
  subscribeAllCAN(): void {
    this.subscribe('tmtc/can/#')
  }

  // Subscribe to all system events
  subscribeAllEvents(): void {
    this.subscribe('tmtc/system/#')
  }

  // Subscribe to raw serial data
  subscribeSerial(): void {
    if (!this.socket) return
    this.socket.emit('subscribe', { topics: ['serial'] })
    this.subscribedTopics.add('tmtc/serial/raw')
  }

  // Handle unified message
  private handleMessage(message: UnifiedMessage): void {
    // Notify all message callbacks
    this.messageCallbacks.forEach(cb => cb(message))

    // Notify type-specific callbacks
    if (message.type === 'tm') {
      this.tmCallbacks.forEach(cb => cb(message.data as TMMessage))
    } else if (message.type === 'can') {
      this.canCallbacks.forEach(cb => cb(message.data as CANFrame))
    } else if (message.type === 'event') {
      this.eventCallbacks.forEach(cb => cb(message.data as SystemEvent))
    }
  }

  // Register callbacks
  onMessage(callback: MessageCallback): () => void {
    this.messageCallbacks.push(callback)
    return () => {
      const index = this.messageCallbacks.indexOf(callback)
      if (index > -1) this.messageCallbacks.splice(index, 1)
    }
  }

  onTM(callback: TMCallback): () => void {
    this.tmCallbacks.push(callback)
    return () => {
      const index = this.tmCallbacks.indexOf(callback)
      if (index > -1) this.tmCallbacks.splice(index, 1)
    }
  }

  onCAN(callback: CANCallback): () => void {
    this.canCallbacks.push(callback)
    return () => {
      const index = this.canCallbacks.indexOf(callback)
      if (index > -1) this.canCallbacks.splice(index, 1)
    }
  }

  onEvent(callback: EventCallback): () => void {
    this.eventCallbacks.push(callback)
    return () => {
      const index = this.eventCallbacks.indexOf(callback)
      if (index > -1) this.eventCallbacks.splice(index, 1)
    }
  }

  // Get subscribed topics
  getSubscribedTopics(): string[] {
    return Array.from(this.subscribedTopics)
  }

  // Request statistics
  requestStats(): void {
    if (this.socket) {
      this.socket.emit('get_stats')
    }
  }
}

export const websocket = new WebSocketService()
