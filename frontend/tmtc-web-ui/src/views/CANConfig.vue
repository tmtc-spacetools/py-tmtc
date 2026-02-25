<template>
  <div>
    <v-row>
      <v-col cols="12">
        <h1 class="text-h4 mb-4">
          <v-icon size="large" class="mr-2">mdi-car-connected</v-icon>
          CAN Configuration
        </h1>
      </v-col>
    </v-row>

    <!-- CAN Status Card -->
    <v-row>
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>CAN Interface Status</v-card-title>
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

            <div v-if="canInfo">
              <v-table density="compact">
                <tbody>
                  <tr>
                    <td><strong>Enabled:</strong></td>
                    <td>
                      <v-chip :color="canInfo.enabled ? 'success' : 'error'" size="small">
                        {{ canInfo.enabled ? 'Yes' : 'No' }}
                      </v-chip>
                    </td>
                  </tr>
                  <tr>
                    <td><strong>RX Message:</strong></td>
                    <td>{{ canInfo.rx_message_name || 'Not set' }}</td>
                  </tr>
                  <tr>
                    <td><strong>TX Message:</strong></td>
                    <td>{{ canInfo.tx_message_name || 'Not set' }}</td>
                  </tr>
                  <tr>
                    <td><strong>Frames Received:</strong></td>
                    <td>{{ canInfo.frames_received || 0 }}</td>
                  </tr>
                  <tr>
                    <td><strong>Frames Sent:</strong></td>
                    <td>{{ canInfo.frames_sent || 0 }}</td>
                  </tr>
                  <tr>
                    <td><strong>Errors:</strong></td>
                    <td>{{ canInfo.errors || 0 }}</td>
                  </tr>
                </tbody>
              </v-table>
            </div>

            <div class="mt-4">
              <v-btn
                @click="toggleCAN"
                :color="canInfo?.enabled ? 'error' : 'success'"
                block
                :loading="loading"
              >
                <v-icon start>{{ canInfo?.enabled ? 'mdi-stop' : 'mdi-play' }}</v-icon>
                {{ canInfo?.enabled ? 'Disable' : 'Enable' }}
              </v-btn>
            </div>
          </v-card-text>
        </v-card>
      </v-col>

      <!-- Configuration Form -->
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>CAN Settings</v-card-title>
          <v-card-text>
            <v-form ref="form" @submit.prevent="updateConfig">
              <v-switch
                v-model="config.enabled"
                label="Enable CAN Interface"
                color="primary"
              ></v-switch>

              <v-text-field
                v-model="config.rx_message_name"
                label="RX Message Name"
                hint="TM message name for incoming CAN frames"
                persistent-hint
              ></v-text-field>

              <v-text-field
                v-model="config.tx_message_name"
                label="TX Message Name"
                hint="TC message name for outgoing CAN frames"
                persistent-hint
              ></v-text-field>

              <v-divider class="my-4"></v-divider>

              <div class="text-subtitle-2 mb-2">CAN ID Filter</div>

              <v-select
                v-model="config.filter_mode"
                :items="filterModes"
                label="Filter Mode"
              ></v-select>

              <v-combobox
                v-model="config.filter_ids"
                label="CAN IDs (hex)"
                multiple
                chips
                clearable
                hint="Enter CAN IDs in hex format (e.g., 0x100)"
                persistent-hint
              >
                <template v-slot:chip="{ props, item }">
                  <v-chip
                    v-bind="props"
                    :text="item.value"
                    closable
                  ></v-chip>
                </template>
              </v-combobox>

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

    <!-- Active CAN IDs -->
    <v-row class="mt-4">
      <v-col cols="12">
        <v-card>
          <v-card-title>
            Active CAN IDs
            <v-spacer></v-spacer>
            <v-btn size="small" @click="refreshCANInfo" icon="mdi-refresh" :loading="loading"></v-btn>
          </v-card-title>
          <v-card-text>
            <v-table density="compact" v-if="activeIDs.length > 0">
              <thead>
                <tr>
                  <th>CAN ID</th>
                  <th>Frame Count</th>
                  <th>Last Seen</th>
                  <th>Extended</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="id in activeIDs" :key="id.can_id">
                  <td>
                    <code>{{ formatCANID(id.can_id) }}</code>
                  </td>
                  <td>{{ id.count }}</td>
                  <td>{{ formatTimestamp(id.last_seen) }}</td>
                  <td>
                    <v-chip :color="id.extended ? 'info' : 'default'" size="small">
                      {{ id.extended ? 'Extended' : 'Standard' }}
                    </v-chip>
                  </td>
                </tr>
              </tbody>
            </v-table>
            <div v-else class="text-center pa-4 text-grey">
              No CAN activity detected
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
const canInfo = ref<any>(null)
const activeIDs = ref<any[]>([])
const snackbar = ref(false)
const snackbarMessage = ref('')
const snackbarColor = ref('success')

const config = ref({
  enabled: false,
  rx_message_name: 'can_rx',
  tx_message_name: 'can_tx',
  filter_mode: 'accept',
  filter_ids: [] as string[]
})

const filterModes = [
  { title: 'Accept Listed IDs', value: 'accept' },
  { title: 'Reject Listed IDs', value: 'reject' },
  { title: 'Accept All', value: 'all' }
]

// Computed
const status = computed(() => {
  if (canInfo.value?.enabled) return 'Enabled'
  return 'Disabled'
})

const statusColor = computed(() => {
  if (canInfo.value?.enabled) return 'success'
  return 'error'
})

const statusIcon = computed(() => {
  if (canInfo.value?.enabled) return 'mdi-check-circle'
  return 'mdi-close-circle'
})

// Methods
const formatCANID = (id: number): string => {
  return '0x' + id.toString(16).toUpperCase().padStart(3, '0')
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

const loadCANInfo = async () => {
  try {
    const response = await axios.get(`${API_BASE}/can/config`)
    canInfo.value = {
      ...response.data,
      frames_received: 0,
      frames_sent: 0,
      errors: 0
    }

    // Update config from current settings
    config.value.enabled = response.data.enabled || false
    config.value.rx_message_name = response.data.rx_message_name || 'can_rx'
    config.value.tx_message_name = response.data.tx_message_name || 'can_tx'
  } catch (error) {
    console.error('Failed to load CAN info:', error)
  }
}

const refreshCANInfo = async () => {
  loading.value = true
  try {
    await loadCANInfo()
    // Active IDs API not yet implemented
    activeIDs.value = []
  } finally {
    loading.value = false
  }
}

const toggleCAN = async () => {
  loading.value = true
  try {
    const newState = !canInfo.value?.enabled
    // Update config to toggle enabled state
    await axios.put(`${API_BASE}/can/config`, { ...config.value, enabled: newState })
    showMessage(`CAN interface ${newState ? 'enabled' : 'disabled'}`)
    await loadCANInfo()
  } catch (error: any) {
    console.error('Failed to toggle CAN:', error)
    showMessage(error.response?.data?.error || 'Failed to toggle CAN', 'error')
  } finally {
    loading.value = false
  }
}

const updateConfig = async () => {
  loading.value = true
  try {
    await axios.put(`${API_BASE}/can/config`, config.value)
    showMessage('Configuration updated successfully')
    await loadCANInfo()
  } catch (error: any) {
    console.error('Failed to update config:', error)
    showMessage(error.response?.data?.error || 'Failed to update configuration', 'error')
  } finally {
    loading.value = false
  }
}

// Lifecycle
onMounted(async () => {
  await refreshCANInfo()
})
</script>
