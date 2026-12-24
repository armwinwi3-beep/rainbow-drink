<script setup lang="ts">
import QRCode from 'qrcode'
import { computed, onUnmounted, reactive, ref, watch } from 'vue'
import { api, ApiError, messageOf } from '../api'
import AppLink from '../components/AppLink.vue'
import OrderCup from '../components/OrderCup.vue'
import RollingText from '../components/RollingText.vue'
import { baht, clock, STATUS, thaiDay } from '../format'
import { shrinkImage } from '../image'
import { vFlash } from '../motion'
import { go, route } from '../router'
import { myOrders, rememberOrder, store } from '../store'
import type { Order, Status } from '../types'

const steps: Status[] = ['pending', 'making', 'ready', 'done']
const order = ref<Order>()
const key = reactive({ code: '', phone: '' })
const error = ref('')
const busy = ref(false)
const confirming = ref(false)
const qr = ref('')
const opening = computed(() => busy.value && !!myOrders.find((o) => o.code === key.code))
const live = computed(() => !!order.value && !['done', 'cancelled'].includes(order.value.status))

const headline = computed(() => {
  const o = order.value!
  if (o.status === 'pending') return 'ส่งออเดอร์แล้ว รอร้านรับ'
  if (o.status === 'making') return 'ร้านกำลังทำเครื่องดื่มของคุณ'
  if (o.status === 'ready') return 'พร้อมรับแล้ว แจ้งเลขคิวที่ร้านได้เลย'
  if (o.status === 'done') return 'รับเครื่องดื่มแล้ว'
  return 'ออเดอร์นี้ถูกยกเลิก'
})

async function call(work: () => Promise<Order>) {
  const code = key.code
  busy.value = true
  try {
    const result = await work()
    if (code !== key.code) return
    order.value = result
    error.value = ''
  } catch (e) {
    if (code === key.code) error.value = messageOf(e)
    if (e instanceof ApiError && e.status === 409) refresh()
  } finally {
    busy.value = false
  }
}
const lookup = () => api<Order>('/orders/lookup', 'POST', { ...key })

/** อัปเดตเบื้องหลัง ไม่ลบข้อความเตือนที่ลูกค้ากำลังอ่าน */
async function refresh() {
  const code = key.code
  try {
    const result = await lookup()
    if (code === key.code) order.value = result
  } catch {
    // รอบหน้าลองใหม่เอง
  }
}

async function find() {
  key.code = key.code.trim().toUpperCase()
  await call(lookup)
  if (!order.value) return
  rememberOrder(order.value, key.phone)
  if (route.query.get('code') !== key.code) go(`/order?code=${key.code}`)
}
async function cancel() {
  await call(() => api<Order>('/orders/cancel', 'POST', { ...key }))
  confirming.value = false
}
async function sendSlip(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  await call(async () => {
    const body = new FormData()
    body.append('code', key.code)
    body.append('phone', key.phone)
    body.append('file', await shrinkImage(file, 1400), 'slip.jpg')
    return api<Order>('/orders/slip', 'POST', body)
  })
  input.value = ''
}

watch(() => route.query.get('code'), (code) => {
  if (route.path !== '/order' || (code && order.value?.code === code)) return
  order.value = undefined
  error.value = ''
  confirming.value = false
  key.code = code ?? ''
  key.phone = myOrders.find((o) => o.code === code)?.phone ?? ''
  if (key.code && key.phone) find()
}, { immediate: true })

watch(() => order.value?.promptpay_payload, async (payload) => {
  qr.value = payload ? await QRCode.toDataURL(payload, { width: 560, margin: 2 }) : ''
}, { immediate: true })

const timer = setInterval(() => live.value && !document.hidden && !busy.value && refresh(), 10_000)
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <div v-if="order" class="wrap page order">
    <section class="ticket" :data-status="order.status">
      <p>เลขคิว</p>
      <p class="queue-no"><RollingText :text="String(order.queue_no)" /></p>
      <OrderCup :status="order.status" />
      <h1 v-flash role="status">{{ headline }}</h1>
      <p v-if="order.ahead">มีอีก <RollingText :text="String(order.ahead)" /> คิวก่อนถึงคุณ</p>
      <p v-else-if="order.status === 'pending'">คุณเป็นคิวถัดไป</p>
      <p v-if="order.status === 'done'">ขอบคุณที่แวะมา ครั้งหน้าลองอีกสีนะ</p>
      <AppLink v-if="order.status === 'done'" to="/menu" class="button">สั่งแก้วถัดไป</AppLink>
      <ol v-if="order.status !== 'cancelled'" class="progress">
        <li v-for="(s, i) in steps" :key="s" :class="{ reached: i <= steps.indexOf(order.status) }" :aria-current="s === order.status ? 'step' : undefined">{{ STATUS[s] }}</li>
      </ol>
      <p v-if="order.status === 'cancelled' && order.payment_status === 'paid'">จ่ายเงินไปแล้ว โทรหาร้านเพื่อรับเงินคืนที่ <a :href="`tel:${store.catalog!.shop.phone}`">{{ store.catalog!.shop.phone }}</a></p>
    </section>
    <p v-if="error" class="error" role="alert">{{ error }}</p>

    <section v-if="order.payment === 'promptpay' && live" class="panel pay">
      <template v-if="order.payment_status === 'paid'"><h2>ร้านได้รับเงินแล้ว</h2></template>
      <template v-else-if="order.payment_status === 'review'">
        <h2>ส่งสลิปแล้ว รอร้านตรวจ</h2>
        <label class="button plain file">เปลี่ยนรูปสลิป<input type="file" accept="image/*" :disabled="busy" @change="sendSlip" /></label>
      </template>
      <template v-else>
        <h2>สแกนจ่าย {{ baht(order.total) }}</h2>
        <p v-if="order.payment_status === 'rejected'" class="error">ร้านตรวจสลิปไม่ผ่าน ตรวจยอดและส่งรูปใหม่ หรือโทร {{ store.catalog!.shop.phone }}</p>
        <img v-if="qr" :src="qr" :alt="`QR พร้อมเพย์ ยอด ${baht(order.total)}`" />
        <p v-else>ร้านปิดรับพร้อมเพย์แล้ว โทรหาร้านที่ {{ store.catalog!.shop.phone }}</p>
        <p>ตรวจชื่อผู้รับในแอปธนาคารก่อนโอน แล้วแนบรูปสลิป</p>
        <label class="button file">{{ busy ? 'กำลังส่ง…' : 'แนบสลิป' }}<input type="file" accept="image/*" :disabled="busy" @change="sendSlip" /></label>
      </template>
    </section>

    <section class="panel">
      <h2>รายการของ{{ order.customer_name }}</h2>
      <ul class="receipt">
        <li v-for="(item, i) in order.items" :key="i">
          <span><strong>{{ item.quantity }} × {{ item.name }}</strong><br />{{ item.options.join(' ') }}<template v-if="item.toppings.length"><br />เพิ่ม{{ item.toppings.join(' ') }}</template></span>
          <span>{{ baht(item.amount) }}</span>
        </li>
      </ul>
      <p v-if="order.note">หมายเหตุ: {{ order.note }}</p>
      <p class="total"><span>{{ order.payment === 'cash' ? 'จ่ายที่ร้าน' : 'พร้อมเพย์' }}</span><strong>{{ baht(order.total) }}</strong></p>
      <p class="hint">รหัสออเดอร์ {{ order.code }} สั่งเมื่อ {{ thaiDay(order.order_day) }} เวลา {{ clock(order.created_at) }} น.</p>
      <div v-if="order.status === 'pending' && ['unpaid', 'rejected'].includes(order.payment_status)" class="actions">
        <template v-if="confirming">
          <button class="button danger" :disabled="busy" @click="cancel">ยืนยันยกเลิก</button>
          <button class="button plain" @click="confirming = false">เก็บออเดอร์ไว้</button>
        </template>
        <button v-else class="button plain" @click="confirming = true">ยกเลิกออเดอร์</button>
      </div>
    </section>
    <p><AppLink to="/order">ดูออเดอร์อื่น</AppLink></p>
  </div>

  <div v-else-if="opening" class="wrap page order" role="status">
    <span class="sr-only">กำลังเปิดออเดอร์…</span>
    <i class="skeleton ticket-bone"></i><i class="skeleton block"></i>
  </div>

  <div v-else class="wrap page narrow">
    <h1>ออเดอร์ของฉัน</h1>
    <ul v-if="myOrders.length" class="recent">
      <li v-for="o in myOrders" :key="o.code"><AppLink :to="`/order?code=${o.code}`"><strong>คิว {{ o.queue_no }}</strong><span>{{ thaiDay(o.order_day) }}</span><span>{{ o.code }}</span></AppLink></li>
    </ul>
    <form class="panel" @submit.prevent="find">
      <h2>ค้นหาด้วยรหัส</h2>
      <label>รหัสออเดอร์<input v-model="key.code" required maxlength="20" autocomplete="off" autocapitalize="characters" /></label>
      <label>เบอร์โทรที่ใช้สั่ง<input v-model="key.phone" required type="tel" maxlength="30" autocomplete="tel" /></label>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <button class="button" :disabled="busy">ดูออเดอร์</button>
    </form>
  </div>
</template>
