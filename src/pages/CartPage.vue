<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { api, ApiError, messageOf } from '../api'
import AppLink from '../components/AppLink.vue'
import DrinkPicture from '../components/DrinkPicture.vue'
import RollingText from '../components/RollingText.vue'
import Stepper from '../components/Stepper.vue'
import { baht } from '../format'
import { vFlash } from '../motion'
import { go } from '../router'
import { readSaved, save } from '../saved'
import { cartRows, cartTotal, ICE, loadCatalog, MAX_CUPS, rememberOrder, SIZES, store } from '../store'
import type { Order, Payment } from '../types'

const customer = readSaved('rainbow-customer', (v) => typeof (v as { name?: unknown })?.name === 'string' && typeof (v as { phone?: unknown }).phone === 'string', { name: '', phone: '' })
const form = reactive({ ...customer, note: '', payment: 'cash' as Payment })
const busy = ref(false)
const error = ref('')
const blocked = computed(() => store.catalog!.closed_reason ?? (cartRows.value.some((r) => r.problem) ? 'ลบรายการที่สั่งไม่ได้ออกก่อน' : ''))

// ตะกร้าเดิมส่งซ้ำได้ออเดอร์เดียว ถ้าแก้อะไรถือเป็นออเดอร์ใหม่
let sent = { body: '', id: '' }
const newId = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, '0')).join('')

async function submit() {
  busy.value = true
  error.value = ''
  const body = {
    customer_name: form.name, phone: form.phone, note: form.note, payment: form.payment,
    expected_total: cartTotal.value, lines: store.cart,
  }
  const text = JSON.stringify(body)
  if (sent.body !== text) sent = { body: text, id: newId() }
  try {
    const order = await api<Order>('/orders', 'POST', { ...body, request_id: sent.id })
    rememberOrder(order, form.phone)
    save('rainbow-customer', { name: form.name, phone: form.phone })
    go(`/order?code=${order.code}`, () => void (store.cart = []))
  } catch (e) {
    error.value = messageOf(e)
    if (e instanceof ApiError && e.status === 409) await loadCatalog()
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="wrap page">
    <h1>ตะกร้า</h1>
    <template v-if="!store.cart.length">
      <p>ยังไม่มีเครื่องดื่มในตะกร้า</p>
      <AppLink to="/menu" class="button">เลือกเครื่องดื่ม</AppLink>
    </template>
    <div v-else class="checkout">
      <TransitionGroup tag="ul" name="cart-row" class="cart">
        <li v-for="(row, i) in cartRows" :key="JSON.stringify({ ...row.line, quantity: 0 })">
          <span class="cart-art"><DrinkPicture v-if="row.drink" :drink="row.drink" /></span>
          <div>
            <strong>{{ row.drink?.name ?? 'เมนูที่เลิกขาย' }}</strong>
            <p>
              {{ SIZES[row.line.size] }} หวาน {{ row.line.sweetness }}%<template v-if="row.drink?.ice_options"> น้ำแข็ง{{ ICE[row.line.ice] }}</template>
              <template v-if="row.toppings.length"><br />เพิ่ม{{ row.toppings.join(' ') }}</template>
            </p>
            <p v-if="row.problem" class="error">{{ row.problem }}</p>
            <div class="cart-actions">
              <Stepper v-model="row.line.quantity" :max="MAX_CUPS" :label="`จำนวน ${row.drink?.name ?? ''}`" />
              <button class="link" @click="store.cart.splice(i, 1)">ลบ</button>
            </div>
          </div>
          <b><RollingText :text="baht(row.amount)" /></b>
        </li>
        <li key="more" class="cart-more"><AppLink to="/menu">เลือกเพิ่ม</AppLink></li>
      </TransitionGroup>

      <form class="panel" @submit.prevent="submit">
        <h2>ข้อมูลรับเครื่องดื่ม</h2>
        <label>ชื่อที่ใช้เรียก<input v-model="form.name" required maxlength="80" autocomplete="name" /></label>
        <label>เบอร์โทร<input v-model="form.phone" required type="tel" inputmode="tel" maxlength="30" autocomplete="tel" /></label>
        <label>หมายเหตุถึงร้าน (ไม่ใส่ก็ได้)<textarea v-model="form.note" rows="2" maxlength="200"></textarea></label>
        <fieldset>
          <legend>จ่ายเงิน</legend>
          <div class="chips">
            <label><input v-model="form.payment" type="radio" name="payment" value="cash" /><span>จ่ายที่ร้านตอนรับ</span></label>
            <label v-if="store.catalog!.shop.promptpay"><input v-model="form.payment" type="radio" name="payment" value="promptpay" /><span>พร้อมเพย์</span></label>
          </div>
        </fieldset>
        <p class="total"><span>รวม</span><strong><RollingText :text="baht(cartTotal)" /></strong></p>
        <p v-if="blocked" v-flash class="notice">{{ blocked }}</p>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
        <button class="button big" :class="{ filling: busy }" :disabled="busy || !!blocked">{{ busy ? 'กำลังเช็กของและออกเลขคิว…' : 'ส่งออเดอร์' }}</button>
      </form>
    </div>
  </div>
</template>
