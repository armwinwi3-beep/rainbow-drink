<script setup lang="ts">
import RollingText from './RollingText.vue'

defineProps<{ max: number; label: string }>()
const value = defineModel<number>({ required: true })
</script>

<template>
  <div class="stepper" role="group" :aria-label="label">
    <button type="button" aria-label="ลดหนึ่งแก้ว" :disabled="value <= 1" @click="value--">−</button>
    <output><RollingText :text="String(value)" /></output>
    <button type="button" aria-label="เพิ่มหนึ่งแก้ว" :disabled="value >= max" @click="value++">+</button>
  </div>
</template>
