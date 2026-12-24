<script setup lang="ts">
import { computed, defineAsyncComponent, nextTick, onUnmounted, ref, watch } from 'vue'
import AppLink from './components/AppLink.vue'
import { baht, openDays } from './format'
import AboutPage from './pages/AboutPage.vue'
import CartPage from './pages/CartPage.vue'
import ContactPage from './pages/ContactPage.vue'
import HomePage from './pages/HomePage.vue'
import MenuPage from './pages/MenuPage.vue'
import OrderPage from './pages/OrderPage.vue'
import { route } from './router'
import { cartCups, cartTotal, loadCatalog, store } from './store'

const pages = {
  '/': { title: 'หน้าแรก', view: HomePage },
  '/menu': { title: 'เมนู', view: MenuPage },
  '/about': { title: 'เกี่ยวกับเรา', view: AboutPage },
  '/contact': { title: 'ติดต่อเรา', view: ContactPage },
  '/order': { title: 'ออเดอร์ของฉัน', view: OrderPage },
  '/cart': { title: 'ตะกร้า', view: CartPage },
  '/shop': { title: 'หน้าร้าน', view: defineAsyncComponent(() => import('./admin/ShopPage.vue')) },
}
const menu = ['/', '/menu', '/about', '/contact', '/order'] as const

const page = computed(() => pages[route.path as keyof typeof pages])
const menuOpen = ref(false)
const main = ref<HTMLElement>()

watch(
  [() => route.path, () => store.catalog?.shop.name],
  ([, name]) => (document.title = [page.value?.title ?? 'ไม่พบหน้านี้', name].filter(Boolean).join(' | ')),
  { immediate: true },
)
watch(() => route.path, async () => {
  menuOpen.value = false
  await nextTick()
  main.value?.focus({ preventScroll: true })
})

loadCatalog()
// ร้านปิดหรือเมนูหมดระหว่างที่ลูกค้าเปิดหน้าค้างไว้
const timer = setInterval(() => document.hidden || loadCatalog(), 60_000)
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <header class="site-header">
    <div class="wrap">
      <AppLink to="/" class="brand"><img src="/favicon.svg" alt="" />{{ store.catalog?.shop.name ?? 'Rainbow Drink' }}</AppLink>
      <button class="menu-button" :aria-expanded="menuOpen" aria-controls="menu" @click="menuOpen = !menuOpen">
        {{ menuOpen ? 'ปิด' : 'เมนูเว็บ' }}
      </button>
      <nav id="menu" :class="{ open: menuOpen }" aria-label="เมนูหลัก">
        <AppLink v-for="path in menu" :key="path" :to="path">{{ pages[path].title }}</AppLink>
        <AppLink to="/cart">ตะกร้า<span v-if="cartCups" class="count">{{ cartCups }}</span></AppLink>
      </nav>
    </div>
  </header>

  <main ref="main" tabindex="-1">
    <div v-if="!page" class="wrap page">
      <h1>ไม่พบหน้านี้</h1>
      <p>ลิงก์อาจเปลี่ยนไปแล้ว</p>
      <AppLink to="/" class="button">กลับหน้าแรก</AppLink>
    </div>
    <component :is="page.view" v-else-if="store.catalog" :key="route.path" />
    <div v-else-if="store.error" class="wrap page">
      <h1>เปิดข้อมูลร้านไม่ได้</h1>
      <p role="alert">{{ store.error }}</p>
      <button class="button" @click="loadCatalog">ลองใหม่</button>
    </div>
    <p v-else class="wrap page" role="status">กำลังเปิดร้าน…</p>
  </main>

  <div v-if="cartCups && store.catalog && route.path === '/menu'" class="cart-bar">
    <AppLink to="/cart" class="button"><span>ดูตะกร้า {{ cartCups }} แก้ว</span><span>{{ baht(cartTotal) }}</span></AppLink>
  </div>

  <footer v-if="store.catalog && route.path !== '/shop'" class="site-footer">
    <div class="wrap">
      <p><strong>{{ store.catalog.shop.name }}</strong><br />{{ store.catalog.shop.address }}</p>
      <p>
        {{ store.catalog.shop.open_time }}–{{ store.catalog.shop.close_time }} น.<br />
        {{ openDays(store.catalog.shop.closed_weekdays) }}
      </p>
      <p><a :href="`tel:${store.catalog.shop.phone}`">โทร {{ store.catalog.shop.phone }}</a><br /><AppLink to="/shop">สำหรับร้านค้า</AppLink></p>
    </div>
  </footer>
</template>
