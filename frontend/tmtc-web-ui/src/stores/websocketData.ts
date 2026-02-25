// stores/websocketData.ts - WebSocket streaming data

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { websocket } from '@/services/websocket'
import type { UnifiedMessage, TMMessage, CANFrame, SystemEvent } from '@/types'

export const useWebSocketDataStore = defineStore('websocketData', () => {
  // State
  const connected = ref(false)
  const tmMessages = ref<UnifiedMessage[]>([])
  const canFrames = ref<UnifiedMessage[]>([])
  const systemEvents = ref<UnifiedMessage[]>([])
  const serialData = ref<UnifiedMessage[]>([])
  const maxHistory = 100

  // Statistics
  const stats = ref({
    tmCount: 0,
    canCount: 0,
    eventCount: 0,
    serialCount: 0,
    totalMessages: 0
  })

  // Computed
  const latestTM = computed(() => tmMessages.value.slice(-10).reverse())
  const latestCAN = computed(() => canFrames.value.slice(-10).reverse())
  const latestEvents = computed(() => systemEvents.value.slice(-10).reverse())
  const latestSerial = computed(() => serialData.value.slice(-50).reverse())

  // Actions
  async function connect(url?: string) {
    try {
      await websocket.connect(url)
      connected.value = true
      setupHandlers()
    } catch (e) {
      console.error('Failed to connect WebSocket:', e)
      throw e
    }
  }

  function disconnect() {
    websocket.disconnect()
    connected.value = false
  }

  function setupHandlers() {
    // Handle all messages
    websocket.onMessage((message: UnifiedMessage) => {
      stats.value.totalMessages++

      if (message.type === 'tm') {
        stats.value.tmCount++
        tmMessages.value.push(message)
        if (tmMessages.value.length > maxHistory) {
          tmMessages.value.shift()
        }
      } else if (message.type === 'can') {
        stats.value.canCount++
        canFrames.value.push(message)
        if (canFrames.value.length > maxHistory) {
          canFrames.value.shift()
        }
      } else if (message.type === 'event') {
        stats.value.eventCount++
        systemEvents.value.push(message)
        if (systemEvents.value.length > maxHistory) {
          systemEvents.value.shift()
        }
      } else if (message.type === 'serial') {
        stats.value.serialCount++
        serialData.value.push(message)
        if (serialData.value.length > maxHistory) {
          serialData.value.shift()
        }
      }
    })
  }

  function subscribe(topics: string[]) {
    websocket.subscribeMultiple(topics)
  }

  function subscribeAll() {
    websocket.subscribeAllTM()
    websocket.subscribeAllCAN()
    websocket.subscribeAllEvents()
    websocket.subscribeSerial()
  }

  function clearTM() {
    tmMessages.value = []
    stats.value.tmCount = 0
  }

  function clearCAN() {
    canFrames.value = []
    stats.value.canCount = 0
  }

  function clearEvents() {
    systemEvents.value = []
    stats.value.eventCount = 0
  }

  function clearSerial() {
    serialData.value = []
    stats.value.serialCount = 0
  }

  function clearAll() {
    clearTM()
    clearCAN()
    clearEvents()
    clearSerial()
    stats.value.totalMessages = 0
  }

  return {
    // State
    connected,
    tmMessages,
    canFrames,
    systemEvents,
    serialData,
    stats,
    // Computed
    latestTM,
    latestCAN,
    latestEvents,
    latestSerial,
    // Actions
    connect,
    disconnect,
    subscribe,
    subscribeAll,
    clearTM,
    clearCAN,
    clearEvents,
    clearSerial,
    clearAll
  }
})
