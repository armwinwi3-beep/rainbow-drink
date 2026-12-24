<script setup lang="ts">
import QRCode from 'qrcode'
import { ref } from 'vue'
import { messageOf } from '../api'

defineProps<{ shopName: string }>()
const url = `${location.origin}/menu`
const isLocal = ['localhost', '127.0.0.1'].includes(location.hostname)
const image = ref('')
const error = ref('')

QRCode.toDataURL(url, { width: 800, margin: 2, color: { dark: '#3a1446', light: '#ffffff' } })
  .then((data) => (image.value = data))
  .catch((e) => (error.value = messageOf(e)))

const print = () => window.print()
</script>

<template>
  <section class="qr">
    <div class="qr-sheet">
      <h2>{{ shopName }}</h2>
      <img v-if="image" :src="image" :alt="`QR Code ไปที่ ${url}`" />
      <p><strong>สแกนเพื่อสั่งเครื่องดื่ม</strong><br />{{ url }}</p>
    </div>
    <div>
      <p>พิมพ์ติดหน้าร้าน หรือส่งรูปให้ลูกค้าทางแชท สแกนแล้วเข้าหน้าเมนูทันที</p>
      <p v-if="isLocal" class="hint">ตอนนี้เปิดจากเครื่องนี้ QR จึงใช้ได้แค่ในเครื่อง ให้สร้างใหม่จากเว็บจริงหลังขึ้น Vercel</p>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div v-if="image" class="actions">
        <a class="button" :href="image" download="rainbow-drink-qr.png">ดาวน์โหลดรูป</a>
        <button class="button plain" @click="print">พิมพ์</button>
      </div>
    </div>
  </section>
</template>
