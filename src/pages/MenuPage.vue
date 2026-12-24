<script setup lang="ts">
import { computed, ref } from 'vue'
import DrinkCard from '../components/DrinkCard.vue'
import { vFlash } from '../motion'
import { route } from '../router'
import { store } from '../store'

const chosen = ref(Number(route.query.get('category')) || 0)
const search = ref('')

const groups = computed(() => {
  const { categories, drinks } = store.catalog!
  return categories.map((c) => ({ ...c, drinks: drinks.filter((d) => d.category_id === c.id) })).filter((g) => g.drinks.length)
})
const shown = computed(() => {
  const word = search.value.trim().toLowerCase()
  return groups.value
    .filter((g) => word || !chosen.value || g.id === chosen.value)
    .map((g) => ({ ...g, drinks: g.drinks.filter((d) => `${d.name} ${d.description}`.toLowerCase().includes(word)) }))
    .filter((g) => g.drinks.length)
})
</script>

<template>
  <div class="wrap page menu-page">
    <div class="menu-head">
      <h1>เมนู</h1>
      <label class="search"><span class="sr-only">ค้นหาเมนู</span><input v-model="search" type="search" placeholder="ค้นหา เช่น ชาไทย" /></label>
    </div>
    <p v-if="store.catalog!.closed_reason" v-flash class="notice">{{ store.catalog!.closed_reason }} เลือกใส่ตะกร้าไว้ก่อนได้</p>
    <div class="filters" role="group" aria-label="หมวด">
      <button :aria-pressed="!chosen" @click="chosen = 0">ทุกสี</button>
      <button v-for="g in groups" :key="g.id" :data-color="g.color" :aria-pressed="chosen === g.id" @click="chosen = g.id">{{ g.name }}</button>
    </div>

    <section v-for="g in shown" :key="`${chosen}-${g.id}`" class="group" :data-color="g.color">
      <h2>{{ g.name }}</h2>
      <div class="drinks">
        <DrinkCard v-for="(d, i) in g.drinks" :key="d.id" class="rise" :style="{ '--i': i }" :drink="d" :color="g.color" />
      </div>
    </section>
    <p v-if="!shown.length">{{ search ? `ไม่มีเมนูที่ตรงกับ “${search}” ลองคำอื่น` : 'ร้านยังไม่ได้ลงเมนูในหมวดนี้' }}</p>
  </div>
</template>
