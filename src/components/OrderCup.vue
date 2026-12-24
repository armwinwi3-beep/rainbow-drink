<script setup lang="ts">
import { computed, useId } from 'vue'
import type { Status } from '../types'

/** แก้วรุ้งเติมขึ้นตามสถานะจริงของออเดอร์ */
const props = defineProps<{ status: Status }>()
const clip = useId()
const colors = ['#a884f2', '#2fa4f0', '#3dbe6c', '#ffd02e', '#ff8a1f', '#f0425a'] // ก้นแก้วขึ้นปากแก้ว
const filled = computed(() => ({ pending: 1, making: 4, ready: 6, done: 0, cancelled: 0 })[props.status])
</script>

<template>
  <div v-if="status !== 'cancelled'" class="order-cup" :data-status="status" aria-hidden="true">
    <svg viewBox="0 0 116 144">
      <clipPath :id="clip"><path d="M18 22H98L87 132Q86 138 80 138H36Q30 138 29 132Z" /></clipPath>
      <path d="M66 60L78 2" stroke="#3a1446" stroke-width="6" stroke-linecap="round" />
      <path d="M18 22H98L87 132Q86 138 80 138H36Q30 138 29 132Z" fill="#fff" />
      <g :clip-path="`url(#${clip})`">
        <rect v-for="(color, i) in colors" :key="color" class="band" :style="{ '--i': i, transform: i < filled ? 'none' : 'scaleY(0)' }"
          x="0" :y="120 - i * 18" width="116" height="18.5" :fill="color" />
      </g>
      <path d="M12 22H104" stroke="#3a1446" stroke-width="6" stroke-linecap="round" />
    </svg>
    <template v-if="status === 'ready'">
      <i v-for="n in 18" :key="n" class="drop" :style="{ '--a': `${n * 20 + (n % 3) * 7}deg`, '--far': `${90 + (n % 4) * 26}px`, background: colors[n % 6] }"></i>
    </template>
  </div>
</template>
