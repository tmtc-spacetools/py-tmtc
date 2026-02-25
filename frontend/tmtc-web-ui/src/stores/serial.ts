// stores/serial.ts - Serial configuration state

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/services/api'
import type { SerialConfig, SerialPort, ConnectionStatus } from '@/types'

export const useSerialStore = defineStore('serial', () => {
  // State
  const config = ref<SerialConfig>({
    port: 'COM3',
    baudrate: 115200,
    timeout: 1.0,
    auto_reconnect: true,
    buffer_size: 1048576
  })
  const ports = ref<SerialPort[]>([])
  const connectionStatus = ref<ConnectionStatus>({
    connected: false,
    port: ''
  })
  const loading = ref(false)
  const error = ref<string | null>(null)

  // Computed
  const isConnected = computed(() => connectionStatus.value.connected)
  const availablePorts = computed(() => ports.value.map(p => p.port))

  // Actions
  async function fetchConfig() {
    loading.value = true
    error.value = null
    try {
      config.value = await api.getSerialConfig()
    } catch (e: any) {
      error.value = e.message
      console.error('Failed to fetch serial config:', e)
    } finally {
      loading.value = false
    }
  }

  async function updateConfig(newConfig: SerialConfig) {
    loading.value = true
    error.value = null
    try {
      await api.updateSerialConfig(newConfig)
      config.value = newConfig
    } catch (e: any) {
      error.value = e.message
      throw e
    } finally {
      loading.value = false
    }
  }

  async function fetchPorts() {
    try {
      ports.value = await api.getSerialPorts()
    } catch (e: any) {
      console.error('Failed to fetch serial ports:', e)
    }
  }

  async function fetchConnectionStatus() {
    try {
      connectionStatus.value = await api.getConnectionStatus()
    } catch (e: any) {
      console.error('Failed to fetch connection status:', e)
    }
  }

  async function connect() {
    loading.value = true
    error.value = null
    try {
      await api.connect()
      await fetchConnectionStatus()
    } catch (e: any) {
      error.value = e.message
      throw e
    } finally {
      loading.value = false
    }
  }

  async function disconnect() {
    loading.value = true
    error.value = null
    try {
      await api.disconnect()
      await fetchConnectionStatus()
    } catch (e: any) {
      error.value = e.message
      throw e
    } finally {
      loading.value = false
    }
  }

  return {
    // State
    config,
    ports,
    connectionStatus,
    loading,
    error,
    // Computed
    isConnected,
    availablePorts,
    // Actions
    fetchConfig,
    updateConfig,
    fetchPorts,
    fetchConnectionStatus,
    connect,
    disconnect
  }
})
