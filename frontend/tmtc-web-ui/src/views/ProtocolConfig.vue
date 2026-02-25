<template>
  <div>
    <v-row>
      <v-col cols="12">
        <h1 class="text-h4 mb-4">
          <v-icon size="large" class="mr-2">mdi-file-cog</v-icon>
          Protocol Configuration
        </h1>
      </v-col>
    </v-row>

    <!-- Protocol Status Card -->
    <v-row>
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>Current Protocol</v-card-title>
          <v-card-text>
            <div v-if="protocolInfo">
              <v-table density="compact">
                <tbody>
                  <tr>
                    <td><strong>Protocol Name:</strong></td>
                    <td>{{ protocolInfo.name || 'Unknown' }}</td>
                  </tr>
                  <tr>
                    <td><strong>Version:</strong></td>
                    <td>{{ protocolInfo.version || 'N/A' }}</td>
                  </tr>
                  <tr>
                    <td><strong>File:</strong></td>
                    <td><code class="text-caption">{{ protocolInfo.file || 'Not loaded' }}</code></td>
                  </tr>
                  <tr>
                    <td><strong>TM Messages:</strong></td>
                    <td>{{ protocolInfo.tm_count || 0 }}</td>
                  </tr>
                  <tr>
                    <td><strong>TC Messages:</strong></td>
                    <td>{{ protocolInfo.tc_count || 0 }}</td>
                  </tr>
                  <tr>
                    <td><strong>Loaded:</strong></td>
                    <td>
                      <v-chip :color="protocolInfo.loaded ? 'success' : 'error'" size="small">
                        {{ protocolInfo.loaded ? 'Yes' : 'No' }}
                      </v-chip>
                    </td>
                  </tr>
                </tbody>
              </v-table>

              <div class="mt-4">
                <v-btn
                  @click="reloadProtocol"
                  color="primary"
                  block
                  :loading="loading"
                >
                  <v-icon start>mdi-refresh</v-icon>
                  Reload Protocol
                </v-btn>
              </div>
            </div>
            <div v-else class="text-center pa-4 text-grey">
              No protocol loaded
            </div>
          </v-card-text>
        </v-card>
      </v-col>

      <!-- Protocol File Upload -->
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>Upload Protocol</v-card-title>
          <v-card-text>
            <v-file-input
              v-model="protocolFile"
              label="Protocol JSON File"
              accept=".json"
              prepend-icon="mdi-file-document"
              :loading="loading"
            ></v-file-input>

            <v-btn
              @click="uploadProtocol"
              color="success"
              block
              :disabled="!protocolFile"
              :loading="loading"
            >
              <v-icon start>mdi-upload</v-icon>
              Upload Protocol
            </v-btn>
          </v-card-text>
        </v-card>

        <!-- Protocol Editor Link -->
        <v-card class="mt-4">
          <v-card-title>Protocol Editor</v-card-title>
          <v-card-text>
            <p class="text-body-2 mb-4">
              Edit the protocol definition directly as JSON. Be careful - invalid JSON will prevent the system from loading the protocol.
            </p>
            <v-btn
              @click="showEditor = !showEditor"
              color="info"
              block
              variant="outlined"
            >
              <v-icon start>{{ showEditor ? 'mdi-close' : 'mdi-pencil' }}</v-icon>
              {{ showEditor ? 'Close Editor' : 'Open Editor' }}
            </v-btn>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Protocol Editor -->
    <v-row v-if="showEditor" class="mt-4">
      <v-col cols="12">
        <v-card>
          <v-card-title>
            Protocol JSON Editor
            <v-spacer></v-spacer>
            <v-btn size="small" @click="downloadProtocol" icon="mdi-download" title="Download"></v-btn>
          </v-card-title>
          <v-card-text>
            <v-textarea
              v-model="protocolJSON"
              label="Protocol Definition (JSON)"
              rows="20"
              :loading="loading"
              variant="outlined"
              class="code-editor"
            ></v-textarea>

            <v-btn
              @click="saveProtocolJSON"
              color="primary"
              :loading="loading"
            >
              <v-icon start>mdi-content-save</v-icon>
              Save Protocol
            </v-btn>

            <v-btn
              @click="validateJSON"
              color="info"
              class="ml-2"
            >
              <v-icon start>mdi-check</v-icon>
              Validate JSON
            </v-btn>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- TM Messages -->
    <v-row class="mt-4">
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>
            TM Messages
            <v-spacer></v-spacer>
            <v-chip>{{ tmMessages.length }}</v-chip>
          </v-card-title>
          <v-card-text>
            <v-list v-if="tmMessages.length > 0" density="compact">
              <v-list-item
                v-for="msg in tmMessages"
                :key="msg.id"
                :title="msg.name"
                :subtitle="`ID: ${msg.id} | ${msg.field_count} fields`"
              >
                <template v-slot:prepend>
                  <v-icon>mdi-message-text</v-icon>
                </template>
              </v-list-item>
            </v-list>
            <div v-else class="text-center pa-4 text-grey">
              No TM messages defined
            </div>
          </v-card-text>
        </v-card>
      </v-col>

      <!-- TC Messages -->
      <v-col cols="12" md="6">
        <v-card>
          <v-card-title>
            TC Messages
            <v-spacer></v-spacer>
            <v-chip>{{ tcMessages.length }}</v-chip>
          </v-card-title>
          <v-card-text>
            <v-list v-if="tcMessages.length > 0" density="compact">
              <v-list-item
                v-for="msg in tcMessages"
                :key="msg.id"
                :title="msg.name"
                :subtitle="`ID: ${msg.id} | ${msg.field_count} fields`"
              >
                <template v-slot:prepend>
                  <v-icon>mdi-message-arrow-right</v-icon>
                </template>
              </v-list-item>
            </v-list>
            <div v-else class="text-center pa-4 text-grey">
              No TC messages defined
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
import { ref, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:5000/api/v1'

// Data
const loading = ref(false)
const protocolInfo = ref<any>(null)
const protocolFile = ref<File | null>(null)
const protocolJSON = ref('')
const showEditor = ref(false)
const tmMessages = ref<any[]>([])
const tcMessages = ref<any[]>([])
const snackbar = ref(false)
const snackbarMessage = ref('')
const snackbarColor = ref('success')

// Methods
const showMessage = (message: string, color: string = 'success') => {
  snackbarMessage.value = message
  snackbarColor.value = color
  snackbar.value = true
}

const loadProtocolInfo = async () => {
  loading.value = true
  try {
    // Get list of protocols
    const response = await axios.get(`${API_BASE}/protocols`)
    const protocols = response.data.protocols || []

    if (protocols.length > 0) {
      // Load first protocol details
      const firstProtocol = protocols[0]
      const detailResp = await axios.get(`${API_BASE}/protocols/${firstProtocol.id}`)

      protocolInfo.value = {
        name: detailResp.data.protocol_name || 'Unknown',
        version: detailResp.data.version || 'N/A',
        file: 'protocol.json',
        tm_count: Object.keys(detailResp.data.messages?.tm || {}).length,
        tc_count: Object.keys(detailResp.data.messages?.tc || {}).length,
        loaded: true
      }

      // Extract TM and TC messages
      const tmDef = detailResp.data.messages?.tm || {}
      const tcDef = detailResp.data.messages?.tc || {}

      tmMessages.value = Object.entries(tmDef).map(([id, msg]: [string, any]) => ({
        id,
        name: msg.name,
        field_count: msg.payload?.length || 0
      }))

      tcMessages.value = Object.entries(tcDef).map(([id, msg]: [string, any]) => ({
        id,
        name: msg.name,
        field_count: msg.payload?.length || 0
      }))

      protocolJSON.value = JSON.stringify(detailResp.data, null, 2)
    } else {
      protocolInfo.value = {
        name: 'None',
        version: 'N/A',
        file: 'None',
        tm_count: 0,
        tc_count: 0,
        loaded: false
      }
    }
  } catch (error) {
    console.error('Failed to load protocol info:', error)
  } finally {
    loading.value = false
  }
}

const reloadProtocol = async () => {
  loading.value = true
  try {
    await loadProtocolInfo()
    showMessage('Protocol reloaded successfully')
  } catch (error: any) {
    console.error('Failed to reload protocol:', error)
    showMessage(error.response?.data?.error || 'Failed to reload protocol', 'error')
  } finally {
    loading.value = false
  }
}

const uploadProtocol = async () => {
  if (!protocolFile.value) return

  loading.value = true
  try {
    const text = await protocolFile.value.text()
    const protocolData = JSON.parse(text)

    // Create or update protocol
    await axios.post(`${API_BASE}/protocols`, protocolData)

    showMessage('Protocol uploaded successfully')
    protocolFile.value = null
    await loadProtocolInfo()
  } catch (error: any) {
    console.error('Failed to upload protocol:', error)
    if (error instanceof SyntaxError) {
      showMessage('Invalid JSON: ' + error.message, 'error')
    } else {
      showMessage(error.response?.data?.error || 'Failed to upload protocol', 'error')
    }
  } finally {
    loading.value = false
  }
}

const saveProtocolJSON = async () => {
  loading.value = true
  try {
    // Validate JSON first
    const protocolData = JSON.parse(protocolJSON.value)

    // Update protocol
    const protocolId = protocolData.protocol_name || 'default'
    await axios.put(`${API_BASE}/protocols/${protocolId}`, protocolData)

    showMessage('Protocol saved successfully')
    await loadProtocolInfo()
  } catch (error: any) {
    console.error('Failed to save protocol:', error)
    if (error instanceof SyntaxError) {
      showMessage('Invalid JSON: ' + error.message, 'error')
    } else {
      showMessage(error.response?.data?.error || 'Failed to save protocol', 'error')
    }
  } finally {
    loading.value = false
  }
}

const validateJSON = () => {
  try {
    JSON.parse(protocolJSON.value)
    showMessage('JSON is valid', 'success')
  } catch (error: any) {
    showMessage('Invalid JSON: ' + error.message, 'error')
  }
}

const downloadProtocol = () => {
  try {
    const blob = new Blob([protocolJSON.value], { type: 'application/json' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'protocol.json'
    a.click()
    window.URL.revokeObjectURL(url)
    showMessage('Protocol downloaded')
  } catch (error) {
    showMessage('Failed to download protocol', 'error')
  }
}

// Lifecycle
onMounted(async () => {
  await loadProtocolInfo()
})
</script>

<style scoped>
.code-editor :deep(textarea) {
  font-family: 'Courier New', monospace;
  font-size: 12px;
}
</style>
