<script setup lang="ts">
import AppLink from '../components/AppLink.vue'
import DrinkCup from '../components/DrinkCup.vue'
import { store } from '../store'
</script>

<template>
  <div class="wrap page">
    <h1>เกี่ยวกับ {{ store.catalog!.shop.name }}</h1>
    <div class="story">
      <p v-for="(text, i) in store.catalog!.shop.story.split('\n').filter(Boolean)" :key="i">{{ text }}</p>
    </div>
    <div class="shelf" aria-hidden="true">
      <DrinkCup v-for="d in store.catalog!.drinks.filter((_, i) => i % 3 === 0)" :key="d.id" :top="d.color_top" :bottom="d.color_bottom" />
    </div>
    <AppLink to="/menu" class="button">ดูเมนูทั้งหมด</AppLink>
  </div>
</template>
