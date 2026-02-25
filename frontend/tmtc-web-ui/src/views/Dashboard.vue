<template>
  <div>
    <v-row>
      <v-col cols="12">
        <h1 class="text-h4 mb-4">
          <v-icon size="large" class="mr-2">mdi-view-dashboard</v-icon>
          Dashboard
        </h1>
      </v-col>
    </v-row>

    <!-- System Overview -->
    <v-row>
      <v-col cols="12" md="8">
        <v-card>
          <v-card-title>System Information</v-card-title>
          <v-card-text>
            <v-table density="compact" v-if="info">
              <tbody>
                <tr>
                  <td><strong>Name</strong></td>
                  <td>{{ info.name }}</td>
                </tr>
                <tr>
                  <td><strong>Version</strong></td>
                  <td>{{ info.version }}</td>
                </tr>
                <tr>
                  <td><strong>Uptime</strong></td>
                  <td>{{ uptime }}</td>
                </tr>
                <tr>
                  <td><strong>Platform</strong></td>
                  <td>{{ info.platform.system }} {{ info.platform.release }}</td>
                </tr>
                <tr>
                  <td><strong>Python</strong></td>
                  <td>{{ info.platform.python }}</td>
                </tr>
              </tbody>
            </v-table>
          </v-card-text>
        </v-card>
      </v-col>

      <v-col cols="12" md="4">
        <v-card>
          <v-card-title>Health Status</v-card-title>
          <v-card-text>
            <div class="text-center pa-4">
              <v-icon :color="healthColor" size="64">
                {{ healthIcon }}
              </v-icon>
              <div class="text-h5 mt-2" :class="`text-${healthColor}`">
                {{ systemHealth }}
              </div>
            </div>

            <v-divider class="my-4"></v-divider>

            <div v-if="health">
              <div v-for="(status, component) in health.components" :key="component" class="mb-2">
                <div class="d-flex justify-space-between">
                  <span class="text-capitalize">{{ component }}</span>
                  <v-chip size="small" :color="getComponentColor(status)">
                    {{ status }}
                  </v-chip>
                </div>
              </div>
            </div>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Statistics -->
    <v-row class="mt-4">
      <v-col cols="12">
        <v-card>
          <v-card-title>System Statistics</v-card-title>
          <v-card-text>
            <v-row v-if="stats">
              <!-- Serial Stats -->
              <v-col cols="12" md="4" v-if="stats.serial">
                <v-card variant="tonal" color="primary">
                  <v-card-title class="text-h6">
                    <v-icon class="mr-2">mdi-serial-port</v-icon>
                    Serial
                  </v-card-title>
                  <v-card-text>
                    <div class="mb-2">
                      <strong>Bytes Received:</strong> {{ formatBytes(stats.serial.bytes_received) }}
                    </div>
                    <div class="mb-2">
                      <strong>Bytes Sent:</strong> {{ formatBytes(stats.serial.bytes_sent) }}
                    </div>
                    <div>
                      <strong>Errors:</strong> {{ stats.serial.errors }}
                    </div>
                  </v-card-text>
                </v-card>
              </v-col>

              <!-- CAN Stats -->
              <v-col cols="12" md="4" v-if="stats.can">
                <v-card variant="tonal" color="secondary">
                  <v-card-title class="text-h6">
                    <v-icon class="mr-2">mdi-car-connected</v-icon>
                    CAN
                  </v-card-title>
                  <v-card-text>
                    <div class="mb-2">
                      <strong>Frames Received:</strong> {{ stats.can.frames_received }}
                    </div>
                    <div class="mb-2">
                      <strong>Frames Sent:</strong> {{ stats.can.frames_sent }}
                    </div>
                    <div>
                      <strong>Filtered:</strong> {{ stats.can.frames_filtered }}
                    </div>
                  </v-card-text>
                </v-card>
              </v-col>

              <!-- Protocol Stats -->
              <v-col cols="12" md="4" v-if="stats.protocol">
                <v-card variant="tonal" color="success">
                  <v-card-title class="text-h6">
                    <v-icon class="mr-2">mdi-file-cog</v-icon>
                    Protocol
                  </v-card-title>
                  <v-card-text>
                    <div class="mb-2">
                      <strong>TM Messages:</strong> {{ stats.protocol.tm_messages }}
                    </div>
                    <div class="mb-2">
                      <strong>TC Messages:</strong> {{ stats.protocol.tc_messages }}
                    </div>
                    <div>
                      <strong>Errors:</strong> {{ stats.protocol.errors }}
                    </div>
                  </v-card-text>
                </v-card>
              </v-col>
            </v-row>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Quick Actions -->
    <v-row class="mt-4">
      <v-col cols="12">
        <v-card>
          <v-card-title>Quick Actions</v-card-title>
          <v-card-text>
            <v-row>
              <v-col cols="auto">
                <v-btn
                  color="primary"
                  prepend-icon="mdi-lan-connect"
                  :disabled="serialConnected"
                  @click="connect"
                  :loading="connecting"
                >
                  Connect Serial
                </v-btn>
              </v-col>
              <v-col cols="auto">
                <v-btn
                  color="error"
                  prepend-icon="mdi-lan-disconnect"
                  :disabled="!serialConnected"
                  @click="disconnect"
                >
                  Disconnect Serial
                </v-btn>
              </v-col>
              <v-col cols="auto">
                <v-btn
                  color="secondary"
                  prepend-icon="mdi-chart-line"
                  to="/data"
                >
                  View Data Monitor
                </v-btn>
              </v-col>
              <v-col cols="auto">
                <v-btn
                  color="info"
                  prepend-icon="mdi-cog"
                  to="/serial"
                >
                  Configure Serial
                </v-btn>
              </v-col>
            </v-row>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useSystemStore } from '@/stores/system'
import { useSerialStore } from '@/stores/serial'

const systemStore = useSystemStore()
const serialStore = useSerialStore()

const connecting = ref(false)

const info = computed(() => systemStore.info)
const health = computed(() => systemStore.health)
const stats = computed(() => systemStore.stats)
const uptime = computed(() => systemStore.uptime)
const systemHealth = computed(() => health.value?.status || 'unknown')
const serialConnected = computed(() => serialStore.isConnected)

const healthColor = computed(() => {
  switch (systemHealth.value) {
    case 'healthy': return 'success'
    case 'degraded': return 'warning'
    case 'unhealthy': return 'error'
    default: return 'grey'
  }
})

const healthIcon = computed(() => {
  switch (systemHealth.value) {
    case 'healthy': return 'mdi-check-circle'
    case 'degraded': return 'mdi-alert'
    case 'unhealthy': return 'mdi-close-circle'
    default: return 'mdi-help-circle'
  }
})

function getComponentColor(status: string): string {
  if (status === 'healthy') return 'success'
  if (status === 'degraded' || status === 'not_initialized') return 'warning'
  if (status === 'unhealthy') return 'error'
  return 'grey'
}

function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

async function connect() {
  connecting.value = true
  try {
    await serialStore.connect()
  } catch (e) {
    console.error('Failed to connect:', e)
  } finally {
    connecting.value = false
  }
}

async function disconnect() {
  try {
    await serialStore.disconnect()
  } catch (e) {
    console.error('Failed to disconnect:', e)
  }
}
</script>
