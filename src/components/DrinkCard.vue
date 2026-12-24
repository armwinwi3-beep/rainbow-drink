<script setup lang="ts">
import { baht } from '../format'
import type { Color, Drink } from '../types'
import DrinkPicture from './DrinkPicture.vue'

defineProps<{ drink: Drink; color: Color }>()
defineEmits<{ pick: [] }>()
</script>

<template>
  <button class="drink" :data-color="color" :disabled="drink.sold_out" @click="$emit('pick')">
    <span class="drink-art"><DrinkPicture :drink="drink" /></span>
    <span class="drink-text">
      <strong>{{ drink.name }}</strong>
      <span>{{ drink.description }}</span>
      <b>{{ drink.sold_out ? 'หมดแล้ว' : baht(drink.price) }}</b>
    </span>
  </button>
</template>
