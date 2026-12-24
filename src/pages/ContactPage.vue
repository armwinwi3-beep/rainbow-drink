<script setup lang="ts">
import { computed } from 'vue'
import { openDays } from '../format'
import { store } from '../store'

const shop = computed(() => store.catalog!.shop)
const map = computed(() => `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${shop.value.name} ${shop.value.address}`)}`)
const social = computed(() => [['LINE', shop.value.line_url], ['Facebook', shop.value.facebook_url], ['Instagram', shop.value.instagram_url]].filter(([, url]) => url))
</script>

<template>
  <div class="wrap page">
    <h1>ติดต่อเรา</h1>
    <dl class="contact">
      <div><dt>ที่อยู่</dt><dd>{{ shop.address }}<br /><a :href="map" target="_blank" rel="noopener">เปิดแผนที่</a></dd></div>
      <div><dt>เวลาเปิด</dt><dd>{{ shop.open_time }}–{{ shop.close_time }} น. {{ openDays(shop.closed_weekdays) }}</dd></div>
      <div v-if="shop.phone"><dt>โทร</dt><dd><a :href="`tel:${shop.phone}`">{{ shop.phone }}</a></dd></div>
      <div v-if="shop.email"><dt>อีเมล</dt><dd><a :href="`mailto:${shop.email}`">{{ shop.email }}</a></dd></div>
      <div v-if="social.length"><dt>ช่องทางอื่น</dt><dd class="actions"><a v-for="[name, url] in social" :key="name" class="button plain" :href="url" target="_blank" rel="noopener">{{ name }}</a></dd></div>
    </dl>
  </div>
</template>
