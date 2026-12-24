<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { baht } from '../format'
import { addToCart, ICE, MAX_CUPS, SIZES, store, SWEETNESS, unitPrice } from '../store'
import type { Drink, Line, Size } from '../types'
import DrinkCup from './DrinkCup.vue'
import Stepper from './Stepper.vue'

const props = defineProps<{ drink: Drink }>()
const emit = defineEmits<{ close: []; added: [] }>()

const dialog = ref<HTMLDialogElement>()
const error = ref('')
const line = reactive<Line>({ drink_id: props.drink.id, size: 'regular', sweetness: 100, ice: 'normal', topping_ids: [], quantity: 1 })
const sizes = computed(() => (props.drink.large_extra === null ? ['regular'] : ['regular', 'large']) as Size[])
const total = computed(() => unitPrice(props.drink, line) * line.quantity)

function add() {
  error.value = addToCart({ ...line, topping_ids: [...line.topping_ids] }) ?? ''
  if (error.value) return
  emit('added')
  dialog.value?.close()
}
onMounted(() => dialog.value?.showModal())
</script>

<template>
  <dialog ref="dialog" class="sheet" :aria-label="`เลือกแบบของ${drink.name}`" @close="$emit('close')" @click.self="dialog?.close()">
    <form class="sheet-body" @submit.prevent="add">
      <div class="sheet-art">
        <DrinkCup :top="drink.color_top" :bottom="drink.color_bottom" :ice="drink.ice_options ? line.ice : 'none'"
          :pearls="line.topping_ids.length" :large="line.size === 'large'" />
        <button type="button" class="button plain close" @click="dialog?.close()">ปิด</button>
      </div>
      <div class="sheet-options">
        <h2>{{ drink.name }}</h2>
        <p>{{ drink.description }}</p>

        <fieldset v-if="sizes.length > 1">
          <legend>ขนาด</legend>
          <div class="chips">
            <label v-for="s in sizes" :key="s"><input v-model="line.size" type="radio" name="size" :value="s" />
              <span>{{ SIZES[s] }}<template v-if="s === 'large' && drink.large_extra"> +{{ drink.large_extra }}</template></span></label>
          </div>
        </fieldset>
        <fieldset>
          <legend>ความหวาน</legend>
          <div class="chips">
            <label v-for="s in SWEETNESS" :key="s"><input v-model="line.sweetness" type="radio" name="sweetness" :value="s" /><span>{{ s }}%</span></label>
          </div>
        </fieldset>
        <fieldset v-if="drink.ice_options">
          <legend>น้ำแข็ง</legend>
          <div class="chips">
            <label v-for="(label, key) in ICE" :key="key"><input v-model="line.ice" type="radio" name="ice" :value="key" /><span>{{ label }}</span></label>
          </div>
        </fieldset>
        <fieldset v-if="store.catalog?.toppings.length">
          <legend>ท็อปปิง (เลือกได้ไม่เกิน 5 อย่าง)</legend>
          <div class="chips">
            <label v-for="t in store.catalog.toppings" :key="t.id">
              <input v-model="line.topping_ids" type="checkbox" :value="t.id"
                :disabled="t.sold_out || (line.topping_ids.length >= 5 && !line.topping_ids.includes(t.id))" />
              <span>{{ t.name }} {{ t.sold_out ? 'หมด' : `+${t.price}` }}</span></label>
          </div>
        </fieldset>
      </div>
      <div class="sheet-foot">
        <p v-if="error" class="error" role="alert">{{ error }}</p>
        <Stepper v-model="line.quantity" :max="MAX_CUPS" label="จำนวนแก้ว" />
        <button class="button">ใส่ตะกร้า {{ baht(total) }}</button>
      </div>
    </form>
  </dialog>
</template>
