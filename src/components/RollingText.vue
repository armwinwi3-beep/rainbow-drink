<script setup lang="ts">
import { computed } from 'vue'

// ตัวเลขแต่ละหลักหมุนไปหาค่าใหม่ เปลี่ยนกลางทางได้เพราะใช้ CSS transition
const props = defineProps<{ text: string }>()
const chars = computed(() =>
  [...props.text].map((char, i, all) => ({ char, place: all.length - i, digit: /\d/.test(char) ? Number(char) : null })),
)
</script>

<template>
  <span class="rolling">
    <span class="sr-only">{{ text }}</span>
    <template v-for="c in chars" :key="c.place">
      <span v-if="c.digit !== null" class="digit" aria-hidden="true">
        <span :style="{ transform: `translateY(${c.digit * -10}%)` }"><i v-for="n in 10" :key="n">{{ n - 1 }}</i></span>
      </span>
      <span v-else class="char" aria-hidden="true">{{ c.char }}</span>
    </template>
  </span>
</template>
