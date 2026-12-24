<script setup lang="ts">
import { baht } from '../format'
import { openSheet, sheet } from '../sheet'
import type { Color, Drink } from '../types'
import DrinkPicture from './DrinkPicture.vue'

defineProps<{ drink: Drink; color: Color }>()
</script>

<template>
  <button class="drink" :data-color="color" :disabled="drink.sold_out" @click="openSheet(drink, $event)">
    <span class="drink-art" :style="{ viewTransitionName: sheet.from === drink.id && !sheet.drink && !sheet.landing ? 'cup' : 'none' }"><DrinkPicture :drink="drink" /></span>
    <span class="drink-text">
      <strong>{{ drink.name }}</strong>
      <span>{{ drink.description }}</span>
      <b>{{ drink.sold_out ? 'หมดแล้ว' : baht(drink.price) }}</b>
    </span>
  </button>
</template>
