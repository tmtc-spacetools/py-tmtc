<template>
  <div>
    <v-row>
      <v-col cols="12">
        <h1 class="text-h4 mb-4">
          <v-icon size="large" class="mr-2">mdi-serial-port</v-icon>
          Serial Configuration
        </h1>
      </v-col>
    </v-row>

    <!-- Serial Status Card -->
    <v-row>
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>Serial Connection Status</v-card-title>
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

            <div v-if="serialInfo">
              <v-table density="compact">
                <tbody>
                  <tr>
                    <td><strong>Port:</strong></td>
                    <td>{{ serialInfo.port || 'Not configured' }}</td>
                  </tr>
                  <tr>
                    <td><strong>Baudrate:</strong></td>
                    <td>{{ serialInfo.baudrate }}</td>
                  </tr>
                  <tr>
                    <td><strong>Bytes Received:</strong></td>
                    <td>{{ formatBytes(serialInfo.bytes_received || 0) }}</td>
                  </tr>
                  <tr>
                    <td><strong>Bytes Sent:</strong></td>
                    <td>{{ formatBytes(serialInfo.bytes_sent || 0) }}</td>
                  </tr>
                  <tr>
                    <td><strong>Errors:</strong></td>
                    <td>{{ serialInfo.errors || 0 }}</td>
                  </tr>
                </tbody>
              </v-table>
            </div>

            <div class="mt-4">
              <v-btn
                v-if="!isConnected"
                @click="connectSerial"
                color="success"
                block
                :loading="loading"
                :disabled="!config.port || config.port === 'No devices available'"
              >
                <v-icon start>mdi-connection</v-icon>
                Connect
              </v-btn>
              <v-btn
                v-else
                @click="disconnectSerial"
                color="error"
                block
                :loading="loading"
              >
                <v-icon start>mdi-connection</v-icon>
                Disconnect
              </v-btn>
            </div>
          </v-card-text>
        </v-card>
      </v-col>

      <!-- Configuration Form -->
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>Serial Settings</v-card-title>
          <v-card-text>
            <v-form ref="form" @submit.prevent="updateConfig">
              <v-select
                v-model="config.port"
                :items="availablePorts"
                label="Serial Port"
                :loading="loadingPorts"
                :disabled="isConnected"
                :hint="availablePorts.length === 1 && availablePorts[0] === 'No devices available' ? 'No serial devices detected. Click refresh to scan again.' : ''"
                persistent-hint
              >
                <template v-slot:prepend v-if="availablePorts.length === 1 && availablePorts[0] === 'No devices available'">
                  <v-icon color="warning">mdi-alert-circle</v-icon>
                </template>
                <template v-slot:append>
                  <v-btn
                    icon="mdi-refresh"
                    size="small"
                    variant="text"
                    @click="refreshPorts"
                    :loading="loadingPorts"
                  ></v-btn>
                </template>
              </v-select>

              <v-select
                v-model="config.baudrate"
                :items="baudrates"
                label="Baudrate"
                :disabled="isConnected"
              ></v-select>

              <v-select
                v-model="config.bytesize"
                :items="[5, 6, 7, 8]"
                label="Data Bits"
                :disabled="isConnected"
              ></v-select>

              <v-select
                v-model="config.parity"
                :items="parities"
                label="Parity"
                :disabled="isConnected"
              ></v-select>

              <v-select
                v-model="config.stopbits"
                :items="stopbits"
                label="Stop Bits"
                :disabled="isConnected"
              ></v-select>

              <v-text-field
                v-model.number="config.timeout"
                label="Timeout (seconds)"
                type="number"
                step="0.1"
                :disabled="isConnected"
              ></v-text-field>

              <v-switch
                v-model="config.auto_reconnect"
                label="Auto-reconnect on disconnect"
                color="primary"
              ></v-switch>

              <div class="mt-4">
                <v-btn
                  type="submit"
                  color="primary"
                  block
                  :loading="loading"
                  :disabled="isConnected"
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
const loadingPorts = ref(false)
const serialInfo = ref<any>(null)
const availablePorts = ref<string[]>([])
const snackbar = ref(false)
const snackbarMessage = ref('')
const snackbarColor = ref('success')

const config = ref({
  port: '',
  baudrate: 115200,
  bytesize: 8,
  parity: 'N',
  stopbits: 1,
  timeout: 1.0,
  auto_reconnect: false
})

const baudrates = [
  9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600
]

const parities = [
  { title: 'None', value: 'N' },
  { title: 'Even', value: 'E' },
  { title: 'Odd', value: 'O' },
  { title: 'Mark', value: 'M' },
  { title: 'Space', value: 'S' }
]

const stopbits = [
  { title: '1', value: 1 },
  { title: '1.5', value: 1.5 },
  { title: '2', value: 2 }
]

// Computed
const isConnected = computed(() => serialInfo.value?.connected === true)

const status = computed(() => {
  if (isConnected.value) return 'Connected'
  return 'Disconnected'
})

const statusColor = computed(() => {
  if (isConnected.value) return 'success'
  return 'error'
})

const statusIcon = computed(() => {
  if (isConnected.value) return 'mdi-check-circle'
  return 'mdi-close-circle'
})

// Methods
const formatBytes = (bytes: number): string => {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

const showMessage = (message: string, color: string = 'success') => {
  snackbarMessage.value = message
  snackbarColor.value = color
  snackbar.value = true
}

const loadSerialInfo = async () => {
  try {
    // Get connection status
    const statusResponse = await axios.get(`${API_BASE}/serial/connection`)
    const configResponse = await axios.get(`${API_BASE}/serial/config`)

    serialInfo.value = {
      ...statusResponse.data,
      ...configResponse.data,
      bytes_received: 0,
      bytes_sent: 0,
      errors: 0
    }

    // Update config from current settings
    if (configResponse.data.port) config.value.port = configResponse.data.port
    if (configResponse.data.baudrate) config.value.baudrate = configResponse.data.baudrate
  } catch (error) {
    console.error('Failed to load serial info:', error)
  }
}

const refreshPorts = async () => {
  loadingPorts.value = true
  try {
    const response = await axios.get(`${API_BASE}/serial/ports`)
    const ports = response.data.ports || []

    if (ports.length === 0) {
      availablePorts.value = ['No devices available']
      // Clear selected port if current port is not available
      if (config.value.port && !ports.includes(config.value.port)) {
        config.value.port = ''
      }
    } else {
      availablePorts.value = ports
      // Only auto-select if no port is currently set
      if (!config.value.port || config.value.port === 'No devices available') {
        config.value.port = ports[0]
      }
    }
  } catch (error) {
    console.error('Failed to load ports:', error)
    availablePorts.value = ['No devices available']
    showMessage('Failed to load available ports', 'error')
  } finally {
    loadingPorts.value = false
  }
}

const connectSerial = async () => {
  loading.value = true
  try {
    await axios.post(`${API_BASE}/serial/connection`)
    showMessage('Serial connection established')
    await loadSerialInfo()
  } catch (error: any) {
    console.error('Failed to connect:', error)
    showMessage(error.response?.data?.error || 'Failed to connect', 'error')
  } finally {
    loading.value = false
  }
}

const disconnectSerial = async () => {
  loading.value = true
  try {
    await axios.delete(`${API_BASE}/serial/connection`)
    showMessage('Serial connection closed')
    await loadSerialInfo()
  } catch (error: any) {
    console.error('Failed to disconnect:', error)
    showMessage(error.response?.data?.error || 'Failed to disconnect', 'error')
  } finally {
    loading.value = false
  }
}

const updateConfig = async () => {
  loading.value = true
  try {
    await axios.put(`${API_BASE}/serial/config`, config.value)
    showMessage('Configuration updated successfully')
    await loadSerialInfo()
  } catch (error: any) {
    console.error('Failed to update config:', error)
    showMessage(error.response?.data?.error || 'Failed to update configuration', 'error')
  } finally {
    loading.value = false
  }
}

// Lifecycle
onMounted(async () => {
  await loadSerialInfo()
  await refreshPorts()
})
</script>
