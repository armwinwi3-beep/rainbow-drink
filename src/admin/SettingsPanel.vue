<script setup lang="ts">
import { reactive, ref } from 'vue'
import { api, messageOf } from '../api'
import { WEEKDAYS } from '../format'
import type { ShopSettings } from '../types'

const props = defineProps<{ shop: ShopSettings }>()
const emit = defineEmits<{ saved: [] }>()
const { accepting: _, ...editable } = props.shop
const form = reactive({ ...editable, closed_weekdays: [...props.shop.closed_weekdays] })
const message = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  busy.value = true
  message.value = error.value = ''
  try {
    await api('/admin/shop', 'PUT', { ...form, accepting: props.shop.accepting })
    message.value = 'บันทึกแล้ว ลูกค้าเห็นข้อมูลใหม่ทันที'
    emit('saved')
  } catch (e) {
    error.value = messageOf(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <form class="settings" @submit.prevent="submit">
    <h1>ข้อมูลร้าน</h1>
    <h2>รับเงินและเวลาเปิด</h2>
    <label>เลขพร้อมเพย์<input v-model="form.promptpay" inputmode="numeric" maxlength="30" placeholder="เบอร์มือถือ หรือเลขประจำตัว 13 หลัก" /></label>
    <p class="hint">เว้นว่างเพื่อปิดรับพร้อมเพย์ ใส่แล้วลองสแกนดูชื่อบัญชีก่อนใช้จริง</p>
    <div class="pair">
      <label>เปิด<input v-model="form.open_time" type="time" required /></label>
      <label>ปิดรับออเดอร์<input v-model="form.close_time" type="time" required /></label>
    </div>
    <fieldset>
      <legend>วันหยุดประจำ</legend>
      <div class="chips"><label v-for="(day, i) in WEEKDAYS" :key="day"><input v-model="form.closed_weekdays" type="checkbox" :value="i" /><span>{{ day }}</span></label></div>
    </fieldset>
    <h2>ข้อความบนเว็บ</h2>
    <label>ชื่อร้าน<input v-model="form.name" required maxlength="80" /></label>
    <label>คำโปรยหน้าแรก<input v-model="form.tagline" maxlength="200" /></label>
    <label>เรื่องของร้าน<textarea v-model="form.story" rows="5" maxlength="2000"></textarea></label>
    <h2>ติดต่อ</h2>
    <label>เบอร์โทร<input v-model="form.phone" type="tel" maxlength="30" /></label>
    <label>อีเมล<input v-model="form.email" type="email" maxlength="120" /></label>
    <label>ที่อยู่<textarea v-model="form.address" rows="2" maxlength="300"></textarea></label>
    <label>ลิงก์ LINE<input v-model="form.line_url" type="url" maxlength="300" /></label>
    <label>ลิงก์ Facebook<input v-model="form.facebook_url" type="url" maxlength="300" /></label>
    <label>ลิงก์ Instagram<input v-model="form.instagram_url" type="url" maxlength="300" /></label>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="message" class="notice" role="status">{{ message }}</p>
    <button class="button" :disabled="busy">บันทึกข้อมูลร้าน</button>
  </form>
</template>
