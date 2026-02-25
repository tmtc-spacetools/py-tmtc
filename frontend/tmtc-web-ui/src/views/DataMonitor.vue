<template>
  <div>
    <v-row>
      <v-col cols="12">
        <v-card>
          <v-card-title class="d-flex align-center">
            <v-icon class="mr-2">mdi-chart-line</v-icon>
            Real-Time Data Monitor
            <v-spacer></v-spacer>
            <v-chip :color="wsConnected ? 'success' : 'error'" variant="flat" size="small" class="mr-2">
              <v-icon start size="small">mdi-web</v-icon>
              {{ wsConnected ? 'Streaming' : 'Disconnected' }}
            </v-chip>
            <v-btn
              v-if="!wsConnected"
              color="primary"
              @click="connectWebSocket"
              :loading="connecting"
            >
              Connect
            </v-btn>
            <v-btn
              v-else
              color="error"
              @click="disconnectWebSocket"
            >
              Disconnect
            </v-btn>
          </v-card-title>

          <v-card-text>
            <!-- Statistics -->
            <v-row dense>
              <v-col cols="6" sm="2">
                <v-card color="primary" variant="tonal">
                  <v-card-text>
                    <div class="text-h5">{{ stats.tmCount }}</div>
                    <div class="text-caption">TM Messages</div>
                  </v-card-text>
                </v-card>
              </v-col>
              <v-col cols="6" sm="2">
                <v-card color="secondary" variant="tonal">
                  <v-card-text>
                    <div class="text-h5">{{ stats.canCount }}</div>
                    <div class="text-caption">CAN Frames</div>
                  </v-card-text>
                </v-card>
              </v-col>
              <v-col cols="6" sm="2">
                <v-card color="warning" variant="tonal">
                  <v-card-text>
                    <div class="text-h5">{{ stats.eventCount }}</div>
                    <div class="text-caption">Events</div>
                  </v-card-text>
                </v-card>
              </v-col>
              <v-col cols="6" sm="3">
                <v-card color="success" variant="tonal">
                  <v-card-text>
                    <div class="text-h5">{{ stats.serialCount }}</div>
                    <div class="text-caption">Serial Packets</div>
                  </v-card-text>
                </v-card>
              </v-col>
              <v-col cols="12" sm="3">
                <v-card color="info" variant="tonal">
                  <v-card-text>
                    <div class="text-h5">{{ stats.totalMessages }}</div>
                    <div class="text-caption">Total Messages</div>
                  </v-card-text>
                </v-card>
              </v-col>
            </v-row>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Data Display Tabs -->
    <v-row class="mt-4">
      <v-col cols="12">
        <v-card>
          <v-tabs v-model="tab" bg-color="surface">
            <v-tab value="serial">
              <v-icon start>mdi-serial-port</v-icon>
              Raw Serial
            </v-tab>
            <v-tab value="tm">
              <v-icon start>mdi-message-text</v-icon>
              TM Messages
            </v-tab>
            <v-tab value="can">
              <v-icon start>mdi-car-connected</v-icon>
              CAN Frames
            </v-tab>
            <v-tab value="events">
              <v-icon start>mdi-alert-circle</v-icon>
              System Events
            </v-tab>
          </v-tabs>

          <v-card-text>
            <v-window v-model="tab">
              <!-- Raw Serial Tab -->
              <v-window-item value="serial">
                <div class="d-flex justify-space-between mb-4">
                  <div class="text-h6">Raw Serial Data</div>
                  <v-btn size="small" @click="clearSerial" color="error" variant="text">
                    Clear
                  </v-btn>
                </div>

                <div v-if="latestSerial.length > 0" class="serial-log">
                  <div v-for="(msg, idx) in latestSerial" :key="idx" class="serial-entry">
                    <span class="text-caption text-grey">{{ formatTimestamp(msg.timestamp) }}</span>
                    <span class="text-caption text-grey ml-2">[{{ msg.data.length }} bytes]</span>
                    <code class="ml-2">{{ msg.data.hex }}</code>
                  </div>
                </div>
                <v-alert v-else type="info" variant="tonal">
                  No serial data received yet. Make sure streaming is started and serial is connected.
                </v-alert>
              </v-window-item>

              <!-- TM Messages Tab -->
              <v-window-item value="tm">
                <div class="d-flex justify-space-between mb-4">
                  <div class="text-h6">Latest TM Messages</div>
                  <v-btn size="small" @click="clearTM" color="error" variant="text">
                    Clear
                  </v-btn>
                </div>

                <v-table density="compact" v-if="latestTM.length > 0">
                  <thead>
                    <tr>
                      <th>Timestamp</th>
                      <th>Topic</th>
                      <th>Message</th>
                      <th>Fields</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(msg, idx) in latestTM" :key="idx">
                      <td class="text-caption">{{ formatTimestamp(msg.timestamp) }}</td>
                      <td><v-chip size="small" variant="flat">{{ msg.topic }}</v-chip></td>
                      <td>{{ msg.data.name }}</td>
                      <td>
                        <code class="text-caption">{{ formatFields(msg.data.fields) }}</code>
                      </td>
                    </tr>
                  </tbody>
                </v-table>
                <v-alert v-else type="info" variant="tonal">
                  No TM messages received yet
                </v-alert>
              </v-window-item>

              <!-- CAN Frames Tab -->
              <v-window-item value="can">
                <div class="d-flex justify-space-between mb-4">
                  <div class="text-h6">Latest CAN Frames</div>
                  <v-btn size="small" @click="clearCAN" color="error" variant="text">
                    Clear
                  </v-btn>
                </div>

                <v-table density="compact" v-if="latestCAN.length > 0">
                  <thead>
                    <tr>
                      <th>Timestamp</th>
                      <th>CAN ID</th>
                      <th>DLC</th>
                      <th>Data</th>
                      <th>Type</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(msg, idx) in latestCAN" :key="idx">
                      <td class="text-caption">{{ formatTimestamp(msg.timestamp) }}</td>
                      <td>
                        <v-chip size="small" color="secondary">{{ msg.data.can_id_hex }}</v-chip>
                      </td>
                      <td>{{ msg.data.dlc }}</td>
                      <td><code>{{ msg.data.data_hex }}</code></td>
                      <td>
                        <v-chip size="x-small" variant="outlined">{{ msg.data.id_type }}</v-chip>
                      </td>
                    </tr>
                  </tbody>
                </v-table>
                <v-alert v-else type="info" variant="tonal">
                  No CAN frames received yet
                </v-alert>
              </v-window-item>

              <!-- Events Tab -->
              <v-window-item value="events">
                <div class="d-flex justify-space-between mb-4">
                  <div class="text-h6">System Events</div>
                  <v-btn size="small" @click="clearEvents" color="error" variant="text">
                    Clear
                  </v-btn>
                </div>

                <v-timeline density="compact" v-if="latestEvents.length > 0">
                  <v-timeline-item
                    v-for="(msg, idx) in latestEvents"
                    :key="idx"
                    :dot-color="getEventColor(msg.data.event)"
                    size="small"
                  >
                    <template v-slot:opposite>
                      <div class="text-caption">{{ formatTimestamp(msg.timestamp) }}</div>
                    </template>
                    <v-card>
                      <v-card-title class="text-subtitle-2">{{ msg.data.event }}</v-card-title>
                      <v-card-text class="text-caption">
                        <strong>Subsystem:</strong> {{ msg.data.subsystem }}<br>
                        <strong>Details:</strong> <code>{{ JSON.stringify(msg.data.details) }}</code>
                      </v-card-text>
                    </v-card>
                  </v-timeline-item>
                </v-timeline>
                <v-alert v-else type="info" variant="tonal">
                  No events received yet
                </v-alert>
              </v-window-item>
            </v-window>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useWebSocketDataStore } from '@/stores/websocketData'

const wsDataStore = useWebSocketDataStore()

const tab = ref('serial')
const connecting = ref(false)

const wsConnected = computed(() => wsDataStore.connected)
const stats = computed(() => wsDataStore.stats)
const latestTM = computed(() => wsDataStore.latestTM)
const latestCAN = computed(() => wsDataStore.latestCAN)
const latestEvents = computed(() => wsDataStore.latestEvents)
const latestSerial = computed(() => wsDataStore.latestSerial)

async function connectWebSocket() {
  connecting.value = true
  try {
    await wsDataStore.connect()
    wsDataStore.subscribeAll()
  } catch (e: any) {
    console.error('Failed to connect:', e)
  } finally {
    connecting.value = false
  }
}

function disconnectWebSocket() {
  wsDataStore.disconnect()
}

function clearTM() {
  wsDataStore.clearTM()
}

function clearCAN() {
  wsDataStore.clearCAN()
}

function clearEvents() {
  wsDataStore.clearEvents()
}

function clearSerial() {
  wsDataStore.clearSerial()
}

function formatTimestamp(ts: string): string {
  const date = new Date(ts)
  return date.toLocaleTimeString()
}

function formatFields(fields: any): string {
  return JSON.stringify(fields)
}

function getEventColor(event: string): string {
  if (event.includes('connected')) return 'success'
  if (event.includes('disconnected')) return 'error'
  if (event.includes('error')) return 'error'
  return 'info'
}

onMounted(async () => {
  // Auto-connect to WebSocket
  await connectWebSocket()
})

onUnmounted(() => {
  // Disconnect when leaving page
  if (wsConnected.value) {
    disconnectWebSocket()
  }
})
</script>

<style scoped>
code {
  background-color: rgba(255, 255, 255, 0.1);
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 0.85em;
}

.serial-log {
  font-family: monospace;
  background-color: #1a1a1a;
  padding: 12px;
  border-radius: 4px;
  max-height: 400px;
  overflow-y: auto;
}

.serial-entry {
  padding: 4px 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.serial-entry:last-child {
  border-bottom: none;
}
</style>
