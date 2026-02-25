// stores/system.ts - System state management

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/services/api'
import type { SystemInfo, HealthStatus, SystemStats } from '@/types'

export const useSystemStore = defineStore('system', () => {
  // State
  const info = ref<SystemInfo | null>(null)
  const health = ref<HealthStatus | null>(null)
  const stats = ref<SystemStats | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  // Computed
  const isHealthy = computed(() => health.value?.status === 'healthy')
  const uptime = computed(() => {
    if (!info.value) return '0s'
    const seconds = Math.floor(info.value.uptime)
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    const secs = seconds % 60
    return `${hours}h ${minutes}m ${secs}s`
  })

  // Actions
  async function fetchInfo() {
    loading.value = true
    error.value = null
    try {
      info.value = await api.getSystemInfo()
    } catch (e: any) {
      error.value = e.message
      console.error('Failed to fetch system info:', e)
    } finally {
      loading.value = false
    }
  }

  async function fetchHealth() {
    try {
      health.value = await api.getHealthStatus()
    } catch (e: any) {
      console.error('Failed to fetch health status:', e)
    }
  }

  async function fetchStats() {
    try {
      stats.value = await api.getSystemStats()
    } catch (e: any) {
      console.error('Failed to fetch stats:', e)
    }
  }

  async function refreshAll() {
    await Promise.all([
      fetchInfo(),
      fetchHealth(),
      fetchStats()
    ])
  }

  return {
    // State
    info,
    health,
    stats,
    loading,
    error,
    // Computed
    isHealthy,
    uptime,
    // Actions
    fetchInfo,
    fetchHealth,
    fetchStats,
    refreshAll
  }
})
