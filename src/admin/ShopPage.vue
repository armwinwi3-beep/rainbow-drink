<script setup lang="ts">
import { ref } from 'vue'
import { api, ApiError, messageOf } from '../api'
import { loadCatalog } from '../store'
import type { Catalog, ShopSettings } from '../types'
import MenuPanel from './MenuPanel.vue'
import OrdersPanel from './OrdersPanel.vue'
import QrPanel from './QrPanel.vue'
import ReportPanel from './ReportPanel.vue'
import SettingsPanel from './SettingsPanel.vue'

const tabs = { orders: 'ออเดอร์', menu: 'เมนู', report: 'ยอดขาย', settings: 'ข้อมูลร้าน', qr: 'QR Code' }
const tab = ref<keyof typeof tabs>('orders')
const state = ref<'loading' | 'login' | 'ready'>('loading')
const catalog = ref<Catalog<ShopSettings>>()
const password = ref('')
const error = ref('')
const busy = ref(false)

async function load() {
  error.value = ''
  try {
    catalog.value = await api('/admin/catalog')
    state.value = 'ready'
  } catch (e) {
    const expired = e instanceof ApiError && e.status === 401
    if (expired || state.value !== 'ready') state.value = 'login'
    if (!expired) error.value = messageOf(e)
  }
}

/** บันทึกแล้วโหลดใหม่ทั้งฝั่งร้านและฝั่งลูกค้าในแท็บนี้ */
const refresh = () => Promise.all([load(), loadCatalog()])

async function login() {
  busy.value = true
  error.value = ''
  try {
    await api('/admin/login', 'POST', { password: password.value })
    password.value = ''
    await load()
  } catch (e) {
    error.value = messageOf(e)
  } finally {
    busy.value = false
  }
}

async function logout() {
  try {
    await api('/admin/logout', 'POST')
    state.value = 'login'
  } catch (e) {
    error.value = messageOf(e)
  }
}

load()
</script>

<template>
  <p v-if="state === 'loading'" class="wrap page" role="status">กำลังเปิดหน้าร้าน…</p>

  <div v-else-if="state === 'login'" class="wrap page narrow">
    <h1>เข้าหน้าร้าน</h1>
    <form class="panel" @submit.prevent="login">
      <label>รหัสผ่านร้าน<input v-model="password" type="password" required autocomplete="current-password" /></label>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <button class="button" :disabled="busy">เข้าสู่ระบบ</button>
    </form>
  </div>

  <div v-else-if="catalog" class="wrap page admin">
    <div class="admin-head">
      <div class="tabs">
        <button v-for="(label, key) in tabs" :key="key" :aria-pressed="tab === key" @click="tab = key">{{ label }}</button>
      </div>
      <button class="link" @click="logout">ออกจากระบบ</button>
    </div>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <OrdersPanel v-show="tab === 'orders'" :shop="catalog.shop" @saved="refresh" @expired="state = 'login'" />
    <MenuPanel v-if="tab === 'menu'" :catalog="catalog" @saved="refresh" />
    <ReportPanel v-else-if="tab === 'report'" />
    <SettingsPanel v-else-if="tab === 'settings'" :shop="catalog.shop" @saved="refresh" />
    <QrPanel v-else-if="tab === 'qr'" :shop-name="catalog.shop.name" />
  </div>
</template>
