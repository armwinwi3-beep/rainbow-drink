<script setup lang="ts">
import { computed, ref } from 'vue'
import AppLink from '../components/AppLink.vue'
import DrinkCard from '../components/DrinkCard.vue'
import DrinkDialog from '../components/DrinkDialog.vue'
import { go } from '../router'
import { store } from '../store'
import type { Drink } from '../types'

const catalog = computed(() => store.catalog!)
const filled = computed(() => catalog.value.categories.filter((c) => catalog.value.drinks.some((d) => d.category_id === c.id)))
/** หนึ่งแก้วจากแต่ละหมวด */
const picks = computed(() =>
  filled.value.map((c) => ({ color: c.color, drink: catalog.value.drinks.find((d) => d.category_id === c.id && !d.sold_out) }))
    .filter((p): p is { color: typeof p.color; drink: Drink } => !!p.drink),
)
const open = ref<Drink>()
</script>

<template>
  <section class="hero">
    <div class="wrap">
      <div class="hero-text">
        <h1>วันนี้อยากดื่มสีอะไร</h1>
        <p class="lead">{{ catalog.shop.tagline }}</p>
        <div class="actions">
          <AppLink to="/menu" class="button big">สั่งเครื่องดื่ม</AppLink>
          <AppLink to="/order" class="button plain big">เช็กออเดอร์</AppLink>
        </div>
        <p class="open-state" :class="{ closed: catalog.closed_reason }">
          {{ catalog.closed_reason ?? `เปิดรับออเดอร์อยู่ ถึง ${catalog.shop.close_time} น.` }}
        </p>
      </div>
      <nav class="tower" aria-label="เลือกหมวดตามสี">
        <i class="tower-straw"></i>
        <i class="tower-rim"></i>
        <div class="tower-glass">
          <AppLink v-for="c in filled" :key="c.id" :to="`/menu?category=${c.id}`" :data-color="c.color">{{ c.name }}</AppLink>
        </div>
      </nav>
    </div>
  </section>

  <section v-if="picks.length" class="wrap block">
    <h2>ลองสีละแก้ว</h2>
    <div class="drinks">
      <DrinkCard v-for="p in picks" :key="p.drink.id" :drink="p.drink" :color="p.color" @pick="open = p.drink" />
    </div>
  </section>

  <section class="how">
    <div class="wrap block">
      <h2>สั่งแล้วมารับ</h2>
      <ol>
        <li><strong>เลือกแก้วที่ชอบ</strong>ปรับความหวาน น้ำแข็ง และท็อปปิงได้ทุกแก้ว</li>
        <li><strong>ส่งออเดอร์</strong>จ่ายที่ร้าน{{ catalog.shop.promptpay ? 'หรือสแกนพร้อมเพย์' : 'ตอนมารับ' }} แล้วรับเลขคิว</li>
        <li><strong>รอให้ขึ้นว่าพร้อมรับ</strong>ดูสถานะจากมือถือ แล้วแจ้งเลขคิวที่ร้าน</li>
      </ol>
    </div>
  </section>

  <DrinkDialog v-if="open" :drink="open" @close="open = undefined" @added="go('/menu')" />
</template>
