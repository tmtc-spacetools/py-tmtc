<template>
  <v-app>
    <!-- App Bar -->
    <v-app-bar
      color="surface"
      elevation="1"
      app
    >
      <v-app-bar-nav-icon @click="drawer = !drawer"></v-app-bar-nav-icon>
      
      <v-toolbar-title class="text-h6 font-weight-bold">
        <v-icon color="primary" size="32" class="mr-2">mdi-satellite-variant</v-icon>
        TM/TC Control Center
      </v-toolbar-title>

      <v-spacer></v-spacer>

      <!-- Connection Status -->
      <v-chip
        :color="serialConnected ? 'success' : 'error'"
        variant="flat"
        size="small"
        class="mr-2"
      >
        <v-icon start size="small">
          {{ serialConnected ? 'mdi-lan-connect' : 'mdi-lan-disconnect' }}
        </v-icon>
        {{ serialConnected ? 'Connected' : 'Disconnected' }}
      </v-chip>

      <!-- WebSocket Status -->
      <v-chip
        :color="wsConnected ? 'success' : 'grey'"
        variant="flat"
        size="small"
        class="mr-2"
      >
        <v-icon start size="small">mdi-web</v-icon>
        WS {{ wsConnected ? 'Live' : 'Offline' }}
      </v-chip>

      <!-- Health Status -->
      <v-chip
        :color="healthColor"
        variant="flat"
        size="small"
        class="mr-2"
      >
        <v-icon start size="small">mdi-heart-pulse</v-icon>
        {{ systemHealth }}
      </v-chip>

      <v-btn icon="mdi-refresh" @click="refreshAll" :loading="loading"></v-btn>
    </v-app-bar>

    <!-- Navigation Drawer -->
    <v-navigation-drawer
      v-model="drawer"
      color="surface"
      app
    >
      <v-list density="compact" nav>
        <v-list-item
          v-for="route in routes"
          :key="route.name"
          :to="route.path"
          :prepend-icon="route.meta.icon"
          :title="route.meta.title"
          :active="$route.name === route.name"
          link
        ></v-list-item>
      </v-list>

      <template v-slot:append>
        <div class="pa-4">
          <v-divider class="mb-4"></v-divider>
          <div class="text-caption text-disabled text-center">
            TMTC Web UI v0.1.0
          </div>
          <div class="text-caption text-disabled text-center">
            Uptime: {{ uptime }}
          </div>
        </div>
      </template>
    </v-navigation-drawer>

    <!-- Main Content -->
    <v-main>
      <v-container fluid>
        <router-view />
      </v-container>
    </v-main>

    <!-- Snackbar for notifications -->
    <v-snackbar
      v-model="snackbar"
      :color="snackbarColor"
      :timeout="3000"
    >
      {{ snackbarText }}
      <template v-slot:actions>
        <v-btn variant="text" @click="snackbar = false">Close</v-btn>
      </template>
    </v-snackbar>
  </v-app>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useSystemStore } from '@/stores/system'
import { useSerialStore } from '@/stores/serial'
import { useWebSocketDataStore } from '@/stores/websocketData'

const router = useRouter()
const systemStore = useSystemStore()
const serialStore = useSerialStore()
const wsDataStore = useWebSocketDataStore()

const drawer = ref(true)
const loading = ref(false)
const snackbar = ref(false)
const snackbarText = ref('')
const snackbarColor = ref('info')

const routes = computed(() => 
  router.getRoutes().filter(r => r.meta.title).map(r => ({
    name: r.name,
    path: r.path,
    meta: r.meta
  }))
)

const serialConnected = computed(() => serialStore.isConnected)
const wsConnected = computed(() => wsDataStore.connected)
const systemHealth = computed(() => systemStore.health?.status || 'unknown')
const uptime = computed(() => systemStore.uptime)

const healthColor = computed(() => {
  switch (systemStore.health?.status) {
    case 'healthy': return 'success'
    case 'degraded': return 'warning'
    case 'unhealthy': return 'error'
    default: return 'grey'
  }
})

async function refreshAll() {
  loading.value = true
  try {
    await Promise.all([
      systemStore.refreshAll(),
      serialStore.fetchConnectionStatus()
    ])
  } catch (e: any) {
    showNotification('Failed to refresh: ' + e.message, 'error')
  } finally {
    loading.value = false
  }
}

function showNotification(text: string, color: string = 'info') {
  snackbarText.value = text
  snackbarColor.value = color
  snackbar.value = true
}

onMounted(async () => {
  await refreshAll()
  
  // Auto-refresh every 5 seconds
  setInterval(() => {
    systemStore.fetchHealth()
    serialStore.fetchConnectionStatus()
  }, 5000)
})
</script>

<style scoped>
.v-app-bar-title {
  display: flex;
  align-items: center;
}
</style>
