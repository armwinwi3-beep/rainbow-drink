<script setup lang="ts">
import { ref, watch } from 'vue'
import { api, messageOf } from '../api'
import { baht, shortDay } from '../format'
import type { Report } from '../types'

const ranges = { 1: 'วันนี้', 7: '7 วัน', 30: '30 วัน' }
const days = ref(7)
const report = ref<Report>()
const error = ref('')

watch(days, async (wanted) => {
  try {
    const result = await api<Report>(`/admin/report?days=${wanted}`)
    if (wanted !== days.value) return
    report.value = result
    error.value = ''
  } catch (e) {
    error.value = messageOf(e)
  }
}, { immediate: true })
</script>

<template>
  <section>
    <div class="board-head">
      <h1>ยอดขาย</h1>
      <div class="chips">
        <label v-for="(label, key) in ranges" :key="key"><input v-model="days" type="radio" name="days" :value="Number(key)" /><span>{{ label }}</span></label>
      </div>
    </div>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <template v-if="report">
      <p class="lead">รับเงินแล้ว <strong>{{ baht(report.total) }}</strong> จาก {{ report.orders }} ออเดอร์ รวม {{ report.cups }} แก้ว</p>
      <p class="hint">นับเฉพาะออเดอร์ที่จ่ายแล้วและไม่ถูกยกเลิก</p>
      <div class="report">
        <table>
          <thead><tr><th>วัน</th><th>ออเดอร์</th><th>ยอด</th></tr></thead>
          <tbody><tr v-for="d in [...report.days].reverse()" :key="d.date"><td>{{ shortDay(d.date) }}</td><td>{{ d.orders }}</td><td>{{ baht(d.total) }}</td></tr></tbody>
        </table>
        <div>
          <h2>เมนูขายดี</h2>
          <ol v-if="report.best.length" class="best"><li v-for="b in report.best" :key="b.name"><span>{{ b.name }}</span><strong>{{ b.quantity }} แก้ว</strong></li></ol>
          <p v-else>ยังไม่มียอดขายในช่วงนี้</p>
        </div>
      </div>
    </template>
  </section>
</template>
