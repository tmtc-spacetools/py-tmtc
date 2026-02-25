// router/index.ts - Vue Router configuration

import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'Dashboard',
    component: () => import('@/views/Dashboard.vue'),
    meta: { title: 'Dashboard', icon: 'mdi-view-dashboard' }
  },
  {
    path: '/data',
    name: 'DataMonitor',
    component: () => import('@/views/DataMonitor.vue'),
    meta: { title: 'Data Monitor', icon: 'mdi-chart-line' }
  },
  {
    path: '/serial',
    name: 'SerialConfig',
    component: () => import('@/views/SerialConfig.vue'),
    meta: { title: 'Serial Configuration', icon: 'mdi-serial-port' }
  },
  {
    path: '/can',
    name: 'CANConfig',
    component: () => import('@/views/CANConfig.vue'),
    meta: { title: 'CAN Configuration', icon: 'mdi-car-connected' }
  },
  {
    path: '/protocol',
    name: 'ProtocolConfig',
    component: () => import('@/views/ProtocolConfig.vue'),
    meta: { title: 'Protocol Configuration', icon: 'mdi-file-cog' }
  },
  {
    path: '/websocket',
    name: 'WebSocketConfig',
    component: () => import('@/views/WebSocketConfig.vue'),
    meta: { title: 'WebSocket Configuration', icon: 'mdi-lan' }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('@/views/Settings.vue'),
    meta: { title: 'Settings', icon: 'mdi-cog' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
