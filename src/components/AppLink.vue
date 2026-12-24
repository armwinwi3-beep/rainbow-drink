<script setup lang="ts">
import { computed } from 'vue'
import { go, route } from '../router'

const props = defineProps<{ to: string }>()
const current = computed(() => (route.path === props.to ? 'page' : undefined))

function click(event: MouseEvent) {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
  event.preventDefault()
  go(props.to)
}
</script>

<template>
  <a :href="to" :aria-current="current" @click="click"><slot /></a>
</template>
