<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from 'vue'
import { api, ApiError, messageOf } from '../api'
import { baht, clock, PAYMENT_STATUS, STATUS, thaiDay, today } from '../format'
import type { ShopOrder, ShopSettings, Status } from '../types'
import { chime, enableSound } from './chime'

const props = defineProps<{ shop: ShopSettings }>()
const emit = defineEmits<{ expired: []; saved: [] }>()

const date = ref(today())
const orders = ref<ShopOrder[]>([])
const loaded = ref(false)
const error = ref('')
const busy = ref(false)
const cancelId = ref<number>()
const slip = ref<ShopOrder>()
const sound = ref(false)
let followToday = true

const lanes = computed(() =>
  (['pending', 'making', 'ready'] as const).map((status) => ({ status, orders: orders.value.filter((o) => o.status === status) })),
)
const closed = computed(() => orders.value.filter((o) => o.status === 'done' || o.status === 'cancelled').reverse())
const next = { pending: ['making', 'รับออเดอร์'], making: ['ready', 'ทำเสร็จแล้ว'], ready: ['done', 'ลูกค้ารับแล้ว'] } as const
const owes = (o: ShopOrder) => o.payment === 'promptpay' && o.payment_status !== 'paid'

function fail(e: unknown) {
  if (e instanceof ApiError && e.status === 401) emit('expired')
  else error.value = messageOf(e)
}

async function load() {
  const day = date.value
  if (!day) return
  try {
    const rows = await api<ShopOrder[]>(`/admin/orders?date=${day}`)
    if (day !== date.value) return
    const known = new Set(orders.value.map((o) => o.id))
    if (loaded.value && rows.some((o) => o.status === 'pending' && !known.has(o.id))) chime()
    orders.value = rows
    error.value = ''
  } catch (e) {
    fail(e)
  } finally {
    loaded.value = true
  }
}

async function act(work: () => Promise<unknown>) {
  if (busy.value) return
  busy.value = true
  let problem: unknown
  try {
    await work()
  } catch (e) {
    problem = e
  }
  await load()
  if (problem) fail(problem)
  cancelId.value = undefined
  busy.value = false
}
const move = (o: ShopOrder, status: Status) => act(() => api(`/admin/orders/${o.id}/status`, 'PATCH', { status }))
const settle = (o: ShopOrder, payment_status: 'paid' | 'rejected') =>
  act(() => api(`/admin/orders/${o.id}/payment`, 'PATCH', { payment_status })).then(() => (slip.value = undefined))
const toggleAccepting = () =>
  act(async () => {
    await api('/admin/shop', 'PUT', { ...props.shop, accepting: !props.shop.accepting })
    emit('saved')
  })

async function toggleSound() {
  if (!sound.value) await enableSound()
  sound.value = !sound.value
  if (sound.value) chime()
}

watch(date, () => {
  followToday = date.value === today()
  orders.value = []
  loaded.value = false
  load()
}, { immediate: true })
// ทำงานต่อแม้สลับไปแท็บอื่น เพื่อให้เสียงเตือนยังดัง
const timer = setInterval(() => {
  if (followToday && date.value !== today()) date.value = today()
  else if (!busy.value) load()
}, 8_000)
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <section>
    <div class="board-head">
      <h1>{{ date ? thaiDay(date) : 'เลือกวัน' }}</h1>
      <label>ดูวันที่<input v-model="date" type="date" /></label>
      <button class="button plain" :aria-pressed="sound" @click="toggleSound">{{ sound ? 'ปิดเสียงเตือน' : 'เปิดเสียงเตือน' }}</button>
      <button class="button" :class="{ danger: shop.accepting }" :disabled="busy" @click="toggleAccepting">{{ shop.accepting ? 'พักรับออเดอร์' : 'กลับมารับออเดอร์' }}</button>
    </div>
    <p v-if="!shop.accepting" class="notice">ตอนนี้พักรับออเดอร์ ลูกค้าดูเมนูได้แต่ยังสั่งไม่ได้</p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>

    <div class="board">
      <section v-for="lane in lanes" :key="lane.status" class="lane" :data-status="lane.status">
        <h2>{{ STATUS[lane.status] }} <span class="count">{{ lane.orders.length }}</span></h2>
        <p v-if="!lane.orders.length" class="hint">{{ loaded ? 'ไม่มีออเดอร์' : 'กำลังโหลด…' }}</p>
        <article v-for="o in lane.orders" :key="o.id" class="job">
          <header>
            <strong class="job-no">{{ o.queue_no }}</strong>
            <div><strong>{{ o.customer_name }}</strong><br /><a :href="`tel:${o.phone}`">{{ o.phone }}</a></div>
            <time>{{ clock(o.created_at) }}</time>
          </header>
          <ul>
            <li v-for="(item, i) in o.items" :key="i">
              <strong>{{ item.quantity }} × {{ item.name }}</strong><br />{{ item.options.join(' ') }}
              <template v-if="item.toppings.length"><br />เพิ่ม{{ item.toppings.join(' ') }}</template>
            </li>
          </ul>
          <p v-if="o.note" class="notice">{{ o.note }}</p>
          <p class="job-pay">
            <strong>{{ baht(o.total) }}</strong> {{ o.payment === 'cash' ? 'เงินสด' : 'พร้อมเพย์' }}
            <span class="tag" :data-payment="o.payment_status">{{ PAYMENT_STATUS[o.payment_status] }}</span>
          </p>
          <div class="actions">
            <template v-if="cancelId === o.id">
              <button class="button danger" :disabled="busy" @click="move(o, 'cancelled')">ยืนยันยกเลิก</button>
              <button class="button plain" @click="cancelId = undefined">เก็บไว้</button>
              <p v-if="o.payment_status === 'paid'" class="hint">ลูกค้าจ่ายแล้ว ร้านต้องคืนเงินเอง</p>
            </template>
            <template v-else>
              <button v-if="o.payment_status === 'review'" class="button" @click="slip = o">ตรวจสลิป</button>
              <button v-if="!(o.status === 'ready' && owes(o))" class="button" :class="{ plain: o.payment_status === 'review' }" :disabled="busy" @click="move(o, next[lane.status][0])">{{ next[lane.status][1] }}</button>
              <button v-else-if="o.payment_status !== 'review'" class="button" :disabled="busy" @click="settle(o, 'paid')">ได้รับเงินแล้ว</button>
              <button class="link" @click="cancelId = o.id">ยกเลิก</button>
            </template>
          </div>
        </article>
      </section>
    </div>

    <details v-if="closed.length" class="closed-orders">
      <summary>ออเดอร์ที่จบแล้ว {{ closed.length }} รายการ</summary>
      <table>
        <thead><tr><th>คิว</th><th>ลูกค้า</th><th>รายการ</th><th>ยอด</th><th>สถานะ</th></tr></thead>
        <tbody>
          <tr v-for="o in closed" :key="o.id">
            <td>{{ o.queue_no }}</td><td>{{ o.customer_name }}<br />{{ o.phone }}</td>
            <td>{{ o.items.map((i) => `${i.quantity} × ${i.name}`).join(', ') }}</td>
            <td>{{ baht(o.total) }}</td>
            <td>{{ STATUS[o.status] }}<template v-if="o.status === 'cancelled' && o.payment_status !== 'unpaid'"><br />{{ PAYMENT_STATUS[o.payment_status] }}</template></td>
          </tr>
        </tbody>
      </table>
    </details>

    <div v-if="slip" class="overlay" role="dialog" aria-modal="true" aria-label="ตรวจสลิป" @keydown.esc="slip = undefined">
      <div class="slip">
        <h2>คิว {{ slip.queue_no }} ยอด {{ baht(slip.total) }}</h2>
        <p>เทียบยอดและเวลากับแอปธนาคารของร้านก่อนยืนยัน</p>
        <img :src="`/api/admin/orders/${slip.id}/slip`" :alt="`สลิปของ${slip.customer_name}`" />
        <div class="actions">
          <button class="button" :disabled="busy" @click="settle(slip, 'paid')">ได้รับเงินแล้ว</button>
          <button class="button danger" :disabled="busy" @click="settle(slip, 'rejected')">สลิปไม่ผ่าน</button>
          <button class="button plain" autofocus @click="slip = undefined">ปิด</button>
        </div>
      </div>
    </div>
  </section>
</template>
