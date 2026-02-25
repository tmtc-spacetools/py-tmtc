<template>
  <div>
    <v-row>
      <v-col cols="12">
        <h1 class="text-h4 mb-4">
          <v-icon size="large" class="mr-2">mdi-lan</v-icon>
          WebSocket Configuration
        </h1>
      </v-col>
    </v-row>

    <!-- WebSocket Status Card -->
    <v-row>
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>WebSocket Server Status</v-card-title>
          <v-card-text>
            <div class="text-center pa-4">
              <v-icon :color="statusColor" size="64">
                {{ statusIcon }}
              </v-icon>
              <div class="text-h5 mt-2" :class="`text-${statusColor}`">
                {{ status }}
              </div>
            </div>

            <v-divider class="my-4"></v-divider>

            <div v-if="wsInfo">
              <v-table density="compact">
                <tbody>
                  <tr>
                    <td><strong>Running:</strong></td>
                    <td>
                      <v-chip :color="wsInfo.running ? 'success' : 'error'" size="small">
                        {{ wsInfo.running ? 'Yes' : 'No' }}
                      </v-chip>
                    </td>
                  </tr>
                  <tr>
                    <td><strong>Port:</strong></td>
                    <td>{{ wsInfo.port || 9000 }}</td>
                  </tr>
                  <tr>
                    <td><strong>Connected Clients:</strong></td>
                    <td>{{ wsInfo.clients || 0 }}</td>
                  </tr>
                  <tr>
                    <td><strong>Messages Sent:</strong></td>
                    <td>{{ wsInfo.messages_sent || 0 }}</td>
                  </tr>
                  <tr>
                    <td><strong>Uptime:</strong></td>
                    <td>{{ formatUptime(wsInfo.uptime) }}</td>
                  </tr>
                </tbody>
              </v-table>
            </div>

            <div class="mt-4">
              <v-btn
                v-if="!wsInfo?.running"
                @click="startWebSocket"
                color="success"
                block
                :loading="loading"
              >
                <v-icon start>mdi-play</v-icon>
                Start Server
              </v-btn>
              <v-btn
                v-else
                @click="stopWebSocket"
                color="error"
                block
                :loading="loading"
              >
                <v-icon start>mdi-stop</v-icon>
                Stop Server
              </v-btn>
            </div>
          </v-card-text>
        </v-card>
      </v-col>

      <!-- Configuration Form -->
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>WebSocket Settings</v-card-title>
          <v-card-text>
            <v-form ref="form" @submit.prevent="updateConfig">
              <v-switch
                v-model="config.enabled"
                label="Enable WebSocket Server"
                color="primary"
                :disabled="wsInfo?.running"
              ></v-switch>

              <v-text-field
                v-model.number="config.port"
                label="Port"
                type="number"
                :disabled="wsInfo?.running"
              ></v-text-field>

              <v-text-field
                v-model="config.host"
                label="Host"
                :disabled="wsInfo?.running"
              ></v-text-field>

              <v-switch
                v-model="config.auto_start"
                label="Auto-start on application startup"
                color="primary"
              ></v-switch>

              <v-divider class="my-4"></v-divider>

              <div class="text-subtitle-2 mb-2">Message Filtering</div>

              <v-switch
                v-model="config.broadcast_tm"
                label="Broadcast TM Messages"
                color="primary"
              ></v-switch>

              <v-switch
                v-model="config.broadcast_can"
                label="Broadcast CAN Frames"
                color="primary"
              ></v-switch>

              <v-switch
                v-model="config.broadcast_events"
                label="Broadcast System Events"
                color="primary"
              ></v-switch>

              <div class="mt-4">
                <v-btn
                  type="submit"
                  color="primary"
                  block
                  :loading="loading"
                >
                  <v-icon start>mdi-content-save</v-icon>
                  Update Configuration
                </v-btn>
              </div>
            </v-form>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Connected Clients -->
    <v-row class="mt-4">
      <v-col cols="12">
        <v-card>
          <v-card-title>
            Connected Clients
            <v-spacer></v-spacer>
            <v-btn size="small" @click="refreshWSInfo" icon="mdi-refresh" :loading="loading"></v-btn>
          </v-card-title>
          <v-card-text>
            <v-table density="compact" v-if="clients.length > 0">
              <thead>
                <tr>
                  <th>Client ID</th>
                  <th>Remote Address</th>
                  <th>Connected Since</th>
                  <th>Messages Received</th>
                  <th>Subscriptions</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="client in clients" :key="client.id">
                  <td><code>{{ client.id }}</code></td>
                  <td>{{ client.address }}</td>
                  <td>{{ formatTimestamp(client.connected_at) }}</td>
                  <td>{{ client.message_count }}</td>
                  <td>
                    <v-chip size="small">{{ client.subscriptions?.length || 0 }}</v-chip>
                  </td>
                </tr>
              </tbody>
            </v-table>
            <div v-else class="text-center pa-4 text-grey">
              No clients connected
            </div>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Topic Statistics -->
    <v-row class="mt-4">
      <v-col cols="12">
        <v-card>
          <v-card-title>Topic Statistics</v-card-title>
          <v-card-text>
            <v-table density="compact" v-if="topicStats.length > 0">
              <thead>
                <tr>
                  <th>Topic</th>
                  <th>Messages</th>
                  <th>Subscribers</th>
                  <th>Last Message</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="topic in topicStats" :key="topic.name">
                  <td><code>{{ topic.name }}</code></td>
                  <td>{{ topic.message_count }}</td>
                  <td>{{ topic.subscriber_count }}</td>
                  <td>{{ formatTimestamp(topic.last_message) }}</td>
                </tr>
              </tbody>
            </v-table>
            <div v-else class="text-center pa-4 text-grey">
              No topic activity
            </div>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Snackbar for notifications -->
    <v-snackbar v-model="snackbar" :color="snackbarColor" :timeout="3000">
      {{ snackbarMessage }}
    </v-snackbar>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:5000/api/v1'

// Data
const loading = ref(false)
const wsInfo = ref<any>(null)
const clients = ref<any[]>([])
const topicStats = ref<any[]>([])
const snackbar = ref(false)
const snackbarMessage = ref('')
const snackbarColor = ref('success')

const config = ref({
  enabled: false,
  port: 9000,
  host: '0.0.0.0',
  auto_start: false,
  broadcast_tm: true,
  broadcast_can: true,
  broadcast_events: true
})

// Computed
const status = computed(() => {
  if (wsInfo.value?.running) return 'Streaming'
  return 'Stopped'
})

const statusColor = computed(() => {
  if (wsInfo.value?.running) return 'success'
  return 'error'
})

const statusIcon = computed(() => {
  if (wsInfo.value?.running) return 'mdi-check-circle'
  return 'mdi-close-circle'
})

// Methods
const formatUptime = (seconds: number): string => {
  if (!seconds) return 'N/A'
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const secs = Math.floor(seconds % 60)
  return `${hours}h ${minutes}m ${secs}s`
}

const formatTimestamp = (timestamp: string): string => {
  if (!timestamp) return 'Never'
  try {
    return new Date(timestamp).toLocaleString()
  } catch {
    return timestamp
  }
}

const showMessage = (message: string, color: string = 'success') => {
  snackbarMessage.value = message
  snackbarColor.value = color
  snackbar.value = true
}

const loadWSInfo = async () => {
  try {
    // Get WebSocket status from API
    const statusResponse = await axios.get(`${API_BASE}/websocket/status`)
    const statsResponse = await axios.get(`${API_BASE}/websocket/stats`)
    const clientsResponse = await axios.get(`${API_BASE}/websocket/clients`)

    wsInfo.value = {
      running: statusResponse.data.enabled,
      clients: statsResponse.data.connected_clients || 0,
      messages_sent: statsResponse.data.messages_sent || 0,
      uptime: 0
    }

    // Update clients list
    clients.value = clientsResponse.data.clients?.map((id: string) => ({
      id: id,
      address: 'N/A',
      connected_at: null,
      message_count: 0,
      subscriptions: []
    })) || []

    // Update topic stats from subscriptions
    const subs = statsResponse.data.subscriptions || {}
    topicStats.value = Object.entries(subs).map(([name, count]) => ({
      name,
      message_count: 0,
      subscriber_count: count,
      last_message: null
    }))

  } catch (error) {
    console.error('Failed to load WebSocket info:', error)
    // Fallback to defaults if API not available
    wsInfo.value = {
      running: false,
      clients: 0,
      messages_sent: 0,
      uptime: 0
    }
  }
}

const refreshWSInfo = async () => {
  loading.value = true
  try {
    await loadWSInfo()
  } finally {
    loading.value = false
  }
}

const startWebSocket = async () => {
  loading.value = true
  try {
    await axios.post(`${API_BASE}/websocket/start`)
    showMessage('WebSocket streaming started', 'success')
    await loadWSInfo()
  } catch (error: any) {
    console.error('Failed to start WebSocket:', error)
    showMessage(error.response?.data?.error || 'Failed to start WebSocket streaming', 'error')
  } finally {
    loading.value = false
  }
}

const stopWebSocket = async () => {
  loading.value = true
  try {
    await axios.post(`${API_BASE}/websocket/stop`)
    showMessage('WebSocket streaming stopped', 'success')
    await loadWSInfo()
  } catch (error: any) {
    console.error('Failed to stop WebSocket:', error)
    showMessage(error.response?.data?.error || 'Failed to stop WebSocket streaming', 'error')
  } finally {
    loading.value = false
  }
}

const updateConfig = async () => {
  loading.value = true
  try {
    await axios.put(`${API_BASE}/websocket/config`, {
      max_clients: 100,
      rate_limit: null
    })
    showMessage('Configuration updated', 'success')
  } catch (error: any) {
    console.error('Failed to update config:', error)
    showMessage(error.response?.data?.error || 'Failed to update configuration', 'error')
  } finally {
    loading.value = false
  }
}

// Lifecycle
onMounted(async () => {
  await refreshWSInfo()
})
</script>
