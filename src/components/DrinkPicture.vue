<script setup lang="ts">
import type { Drink } from '../types'
import DrinkCup from './DrinkCup.vue'

defineProps<{ drink: Drink }>()
</script>

<template>
  <img v-if="drink.image_url" class="photo" :src="drink.image_url" alt="" loading="lazy" />
  <DrinkCup v-else :top="drink.color_top" :bottom="drink.color_bottom" />
</template>
