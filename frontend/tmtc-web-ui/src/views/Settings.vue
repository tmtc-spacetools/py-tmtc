<template>
  <div>
    <v-row>
      <v-col cols="12">
        <h1 class="text-h4 mb-4">
          <v-icon size="large" class="mr-2">mdi-cog</v-icon>
          Settings
        </h1>
      </v-col>
    </v-row>

    <!-- Application Settings -->
    <v-row>
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>Application Settings</v-card-title>
          <v-card-text>
            <v-form @submit.prevent="saveSettings">
              <div class="text-subtitle-2 mb-2">Appearance</div>

              <v-select
                v-model="settings.theme"
                :items="themes"
                label="Theme"
              ></v-select>

              <v-switch
                v-model="settings.darkMode"
                label="Dark Mode"
                color="primary"
              ></v-switch>

              <v-divider class="my-4"></v-divider>

              <div class="text-subtitle-2 mb-2">Data Display</div>

              <v-text-field
                v-model.number="settings.maxDataPoints"
                label="Maximum Data Points"
                type="number"
                hint="Number of data points to display in charts"
                persistent-hint
              ></v-text-field>

              <v-text-field
                v-model.number="settings.refreshInterval"
                label="Refresh Interval (ms)"
                type="number"
                hint="How often to refresh data displays"
                persistent-hint
              ></v-text-field>

              <v-switch
                v-model="settings.autoScroll"
                label="Auto-scroll data displays"
                color="primary"
              ></v-switch>

              <v-divider class="my-4"></v-divider>

              <div class="text-subtitle-2 mb-2">Notifications</div>

              <v-switch
                v-model="settings.notifyErrors"
                label="Notify on errors"
                color="primary"
              ></v-switch>

              <v-switch
                v-model="settings.notifyWarnings"
                label="Notify on warnings"
                color="primary"
              ></v-switch>

              <v-switch
                v-model="settings.soundEnabled"
                label="Enable sounds"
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
                  Save Settings
                </v-btn>
              </div>
            </v-form>
          </v-card-text>
        </v-card>
      </v-col>

      <!-- System Information -->
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>System Information</v-card-title>
          <v-card-text>
            <v-table density="compact" v-if="systemInfo">
              <tbody>
                <tr>
                  <td><strong>Application:</strong></td>
                  <td>{{ systemInfo.name }}</td>
                </tr>
                <tr>
                  <td><strong>Version:</strong></td>
                  <td>{{ systemInfo.version }}</td>
                </tr>
                <tr>
                  <td><strong>Backend API:</strong></td>
                  <td><code>{{ apiUrl }}</code></td>
                </tr>
                <tr>
                  <td><strong>WebSocket:</strong></td>
                  <td><code>{{ wsUrl }}</code></td>
                </tr>
                <tr>
                  <td><strong>Platform:</strong></td>
                  <td>{{ systemInfo.platform?.system }} {{ systemInfo.platform?.release }}</td>
                </tr>
                <tr>
                  <td><strong>Python:</strong></td>
                  <td>{{ systemInfo.platform?.python }}</td>
                </tr>
              </tbody>
            </v-table>
          </v-card-text>
        </v-card>

        <!-- Actions Card -->
        <v-card class="mt-4">
          <v-card-title>Actions</v-card-title>
          <v-card-text>
            <v-btn
              @click="clearCache"
              color="warning"
              block
              class="mb-2"
              :loading="loading"
            >
              <v-icon start>mdi-delete-sweep</v-icon>
              Clear Cache
            </v-btn>

            <v-btn
              @click="resetSettings"
              color="error"
              block
              class="mb-2"
              :loading="loading"
            >
              <v-icon start>mdi-restore</v-icon>
              Reset to Defaults
            </v-btn>

            <v-btn
              @click="exportConfig"
              color="info"
              block
              class="mb-2"
            >
              <v-icon start>mdi-download</v-icon>
              Export Configuration
            </v-btn>

            <v-btn
              @click="showImportDialog = true"
              color="success"
              block
            >
              <v-icon start>mdi-upload</v-icon>
              Import Configuration
            </v-btn>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Logs Viewer -->
    <v-row class="mt-4">
      <v-col cols="12">
        <v-card>
          <v-card-title>
            Application Logs
            <v-spacer></v-spacer>
            <v-btn size="small" @click="loadLogs" icon="mdi-refresh" :loading="loadingLogs"></v-btn>
            <v-btn size="small" @click="clearLogs" icon="mdi-delete" class="ml-2"></v-btn>
          </v-card-title>
          <v-card-text>
            <v-select
              v-model="logLevel"
              :items="logLevels"
              label="Log Level Filter"
              density="compact"
              @update:modelValue="loadLogs"
            ></v-select>

            <div class="logs-container mt-2">
              <div v-if="logs.length > 0" class="logs">
                <div
                  v-for="(log, index) in logs"
                  :key="index"
                  :class="['log-entry', `log-${log.level}`]"
                >
                  <span class="log-time">{{ formatTime(log.timestamp) }}</span>
                  <span class="log-level">{{ log.level }}</span>
                  <span class="log-message">{{ log.message }}</span>
                </div>
              </div>
              <div v-else class="text-center pa-4 text-grey">
                No logs available
              </div>
            </div>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Import Dialog -->
    <v-dialog v-model="showImportDialog" max-width="500">
      <v-card>
        <v-card-title>Import Configuration</v-card-title>
        <v-card-text>
          <v-file-input
            v-model="importFile"
            label="Configuration File"
            accept=".json"
          ></v-file-input>
        </v-card-text>
        <v-card-actions>
          <v-spacer></v-spacer>
          <v-btn @click="showImportDialog = false">Cancel</v-btn>
          <v-btn
            @click="importConfig"
            color="primary"
            :disabled="!importFile"
            :loading="loading"
          >
            Import
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Snackbar for notifications -->
    <v-snackbar v-model="snackbar" :color="snackbarColor" :timeout="3000">
      {{ snackbarMessage }}
    </v-snackbar>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:5000/api/v1'
const WS_BASE = import.meta.env.VITE_WS_URL || 'ws://localhost:9000'

// Data
const loading = ref(false)
const loadingLogs = ref(false)
const systemInfo = ref<any>(null)
const logs = ref<any[]>([])
const logLevel = ref('INFO')
const showImportDialog = ref(false)
const importFile = ref<File | null>(null)
const snackbar = ref(false)
const snackbarMessage = ref('')
const snackbarColor = ref('success')

const apiUrl = ref(API_BASE)
const wsUrl = ref(WS_BASE)

const settings = ref({
  theme: 'default',
  darkMode: true,
  maxDataPoints: 100,
  refreshInterval: 1000,
  autoScroll: true,
  notifyErrors: true,
  notifyWarnings: false,
  soundEnabled: false
})

const themes = [
  { title: 'Default', value: 'default' },
  { title: 'Blue', value: 'blue' },
  { title: 'Green', value: 'green' },
  { title: 'Purple', value: 'purple' }
]

const logLevels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']

// Methods
const formatTime = (timestamp: string): string => {
  try {
    return new Date(timestamp).toLocaleTimeString()
  } catch {
    return timestamp
  }
}

const showMessage = (message: string, color: string = 'success') => {
  snackbarMessage.value = message
  snackbarColor.value = color
  snackbar.value = true
}

const loadSystemInfo = async () => {
  try {
    const response = await axios.get(`${API_BASE}/system/info`)
    systemInfo.value = response.data
  } catch (error) {
    console.error('Failed to load system info:', error)
  }
}

const loadSettings = () => {
  const saved = localStorage.getItem('tmtc-settings')
  if (saved) {
    try {
      Object.assign(settings.value, JSON.parse(saved))
    } catch (error) {
      console.error('Failed to load settings:', error)
    }
  }
}

const saveSettings = () => {
  try {
    localStorage.setItem('tmtc-settings', JSON.stringify(settings.value))
    showMessage('Settings saved successfully')
  } catch (error) {
    showMessage('Failed to save settings', 'error')
  }
}

const resetSettings = () => {
  if (confirm('Are you sure you want to reset all settings to defaults?')) {
    localStorage.removeItem('tmtc-settings')
    settings.value = {
      theme: 'default',
      darkMode: true,
      maxDataPoints: 100,
      refreshInterval: 1000,
      autoScroll: true,
      notifyErrors: true,
      notifyWarnings: false,
      soundEnabled: false
    }
    showMessage('Settings reset to defaults')
  }
}

const clearCache = () => {
  if (confirm('Are you sure you want to clear the cache?')) {
    localStorage.clear()
    sessionStorage.clear()
    showMessage('Cache cleared')
  }
}

const exportConfig = () => {
  try {
    const config = {
      settings: settings.value,
      apiUrl: apiUrl.value,
      wsUrl: wsUrl.value,
      exportedAt: new Date().toISOString()
    }
    const blob = new Blob([JSON.stringify(config, null, 2)], { type: 'application/json' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'tmtc-config.json'
    a.click()
    window.URL.revokeObjectURL(url)
    showMessage('Configuration exported')
  } catch (error) {
    showMessage('Failed to export configuration', 'error')
  }
}

const importConfig = async () => {
  if (!importFile.value) return

  loading.value = true
  try {
    const text = await importFile.value.text()
    const config = JSON.parse(text)

    if (config.settings) {
      Object.assign(settings.value, config.settings)
      saveSettings()
    }

    showMessage('Configuration imported successfully')
    showImportDialog.value = false
    importFile.value = null
  } catch (error) {
    showMessage('Failed to import configuration', 'error')
  } finally {
    loading.value = false
  }
}

const loadLogs = async () => {
  loadingLogs.value = true
  try {
    const response = await axios.get(`${API_BASE}/system/logs`, {
      params: { level: logLevel.value, limit: 100 }
    })
    logs.value = response.data.logs || []
  } catch (error) {
    console.error('Failed to load logs:', error)
    // Use mock logs if API not available
    logs.value = []
  } finally {
    loadingLogs.value = false
  }
}

const clearLogs = () => {
  logs.value = []
  showMessage('Logs cleared')
}

// Lifecycle
onMounted(async () => {
  loadSettings()
  await loadSystemInfo()
  await loadLogs()
})
</script>

<style scoped>
.logs-container {
  max-height: 400px;
  overflow-y: auto;
  background: #1e1e1e;
  border-radius: 4px;
  padding: 8px;
}

.logs {
  font-family: 'Courier New', monospace;
  font-size: 12px;
}

.log-entry {
  padding: 4px 8px;
  margin-bottom: 2px;
  border-left: 3px solid #555;
}

.log-DEBUG { border-left-color: #999; }
.log-INFO { border-left-color: #2196F3; }
.log-WARNING { border-left-color: #FF9800; }
.log-ERROR { border-left-color: #F44336; }
.log-CRITICAL { border-left-color: #9C27B0; }

.log-time {
  color: #666;
  margin-right: 8px;
}

.log-level {
  color: #fff;
  margin-right: 8px;
  font-weight: bold;
}

.log-message {
  color: #ccc;
}
</style>
