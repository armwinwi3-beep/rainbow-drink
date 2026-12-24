<script setup lang="ts">
import { useId } from 'vue'
import type { Ice } from '../types'

withDefaults(defineProps<{ top: string; bottom: string; ice?: Ice; pearls?: number; large?: boolean }>(), {
  ice: 'less', pearls: 0, large: false,
})
const clip = useId()
const cubes = [[34, 40, -12], [62, 36, 14], [48, 58, 6], [70, 60, -18]]
const dots = [[40, 128], [52, 131], [64, 128], [76, 131], [46, 120], [58, 122], [70, 120], [40, 113], [64, 113], [76, 114]]
</script>

<template>
  <svg class="cup" :class="{ large }" viewBox="0 0 116 144" aria-hidden="true">
    <clipPath :id="clip"><path d="M18 22H98L87 132Q86 138 80 138H36Q30 138 29 132Z" /></clipPath>
    <path d="M66 60L78 2" stroke="#3a1446" stroke-width="6" stroke-linecap="round" />
    <path d="M18 22H98L87 132Q86 138 80 138H36Q30 138 29 132Z" fill="#fff" />
    <g :clip-path="`url(#${clip})`">
      <path d="M0 32H116V144H0Z" :fill="top" />
      <path d="M0 80Q29 68 58 80T116 80V144H0Z" :fill="bottom" />
      <template v-if="ice !== 'none'">
        <rect v-for="([x, y, r], i) in ice === 'normal' ? cubes : cubes.slice(0, 2)" :key="x" class="plop" :style="{ '--i': i }" :x="x" :y="y" width="17" height="17" rx="4"
          fill="#fff" fill-opacity=".62" :transform="`rotate(${r} ${x + 8} ${y + 8})`" />
      </template>
      <circle v-for="([x, y], i) in dots.slice(0, pearls * 2)" :key="`${x}-${y}`" class="plop" :style="{ '--i': i % 2 }" :cx="x" :cy="y" r="5.5" fill="#3a1446" />
    </g>
    <path d="M12 22H104" stroke="#3a1446" stroke-width="6" stroke-linecap="round" />
  </svg>
</template>
