<script setup lang="ts">
import { reactive, ref } from 'vue'
import { api, messageOf } from '../api'
import DrinkPicture from '../components/DrinkPicture.vue'
import { baht } from '../format'
import { shrinkImage } from '../image'
import type { Catalog, Category, Color, Drink, ShopSettings, Topping } from '../types'

const props = defineProps<{ catalog: Catalog<ShopSettings> }>()
const emit = defineEmits<{ saved: [] }>()

const COLORS: Record<Color, string> = { red: 'แดง', orange: 'ส้ม', yellow: 'เหลือง', green: 'เขียว', blue: 'ฟ้า', violet: 'ม่วง' }
type New<T> = Omit<T, 'id'> & { id?: number }

const drink = ref<New<Drink>>()
const hasLarge = ref(false)
const topping = ref<New<Topping>>()
const category = ref<New<Category>>()
const error = ref('')
const busy = ref(false)

const inCategory = (id: number) => props.catalog.drinks.filter((d) => d.category_id === id)

function editDrink(source?: Drink, categoryId = props.catalog.categories[0]?.id ?? 0) {
  error.value = ''
  drink.value = reactive(source ? { ...source } : {
    category_id: categoryId, name: '', description: '', price: 50, large_extra: 10, ice_options: true,
    image_url: '', color_top: '#ffffff', color_bottom: '#2fa4f0', sold_out: false, active: true,
  })
  hasLarge.value = drink.value!.large_extra !== null
}

async function run(work: () => Promise<unknown>) {
  busy.value = true
  error.value = ''
  try {
    await work()
    return true
  } catch (e) {
    error.value = messageOf(e)
    return false
  } finally {
    busy.value = false
  }
}

async function put(table: string, { id, ...data }: { id?: number }) {
  await api(`/admin/${table}${id ? `/${id}` : ''}`, id ? 'PUT' : 'POST', data)
  emit('saved')
}
async function saveDrink() {
  const data = { ...drink.value!, large_extra: hasLarge.value ? drink.value!.large_extra ?? 0 : null }
  if (await run(() => put('drinks', data))) drink.value = undefined
}
async function saveTopping() {
  if (await run(() => put('toppings', topping.value!))) topping.value = undefined
}
async function saveCategory() {
  if (await run(() => put('categories', category.value!))) category.value = undefined
}
const mark = (table: string, row: Drink | Topping) =>
  run(async () => {
    await api(`/admin/${table}/${row.id}`, 'PATCH', { sold_out: !row.sold_out })
    emit('saved')
  })

async function upload(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  await run(async () => {
    const body = new FormData()
    body.append('file', await shrinkImage(file), 'drink.jpg')
    const { url } = await api<{ url: string }>('/admin/images', 'POST', body)
    if (drink.value) drink.value.image_url = url
  })
  input.value = ''
}
</script>

<template>
  <form v-if="drink" class="edit" @submit.prevent="saveDrink">
    <h1>{{ drink.id ? 'แก้เมนู' : 'เพิ่มเมนู' }}</h1>
    <div class="edit-cols">
      <div class="edit-art">
        <div class="drink-art"><DrinkPicture :drink="(drink as Drink)" /></div>
        <label class="button plain file">{{ drink.image_url ? 'เปลี่ยนรูป' : 'ใส่รูปจริง' }}<input type="file" accept="image/*" :disabled="busy" @change="upload" /></label>
        <button v-if="drink.image_url" type="button" class="link" @click="drink.image_url = ''">เอารูปออก</button>
        <div class="swatches">
          <label>สีบน<input v-model="drink.color_top" type="color" /></label>
          <label>สีล่าง<input v-model="drink.color_bottom" type="color" /></label>
        </div>
      </div>
      <div class="fields">
        <label>ชื่อเมนู<input v-model="drink.name" required maxlength="80" /></label>
        <label>คำอธิบาย<textarea v-model="drink.description" rows="2" maxlength="300"></textarea></label>
        <label>หมวด<select v-model="drink.category_id"><option v-for="c in catalog.categories" :key="c.id" :value="c.id">{{ c.name }}</option></select></label>
        <label>ราคาแก้วปกติ (บาท)<input v-model.number="drink.price" type="number" min="0" max="10000" step="1" required /></label>
        <label class="check"><input v-model="hasLarge" type="checkbox" />มีแก้วใหญ่</label>
        <label v-if="hasLarge">แก้วใหญ่เพิ่ม (บาท)<input v-model.number="drink.large_extra" type="number" min="0" max="10000" step="1" required /></label>
        <label class="check"><input v-model="drink.ice_options" type="checkbox" />ลูกค้าเลือกน้ำแข็งได้</label>
        <label class="check"><input v-model="drink.active" type="checkbox" />แสดงในเมนู</label>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
        <div class="actions">
          <button class="button" :disabled="busy">บันทึกเมนู</button>
          <button type="button" class="button plain" @click="drink = undefined">ไม่บันทึก</button>
        </div>
      </div>
    </div>
  </form>

  <section v-else>
    <div class="board-head">
      <h1>เมนู</h1>
      <button class="button" @click="editDrink()">เพิ่มเมนู</button>
      <button class="button plain" @click="category = reactive({ name: '', color: 'red' as Color })">เพิ่มหมวด</button>
    </div>
    <p v-if="error" class="error" role="alert">{{ error }}</p>

    <form v-if="category" class="panel inline" @submit.prevent="saveCategory">
      <label>ชื่อหมวด<input v-model="category.name" required maxlength="80" /></label>
      <label>สี<select v-model="category.color"><option v-for="(label, key) in COLORS" :key="key" :value="key">{{ label }}</option></select></label>
      <button class="button" :disabled="busy">บันทึกหมวด</button>
      <button type="button" class="button plain" @click="category = undefined">ไม่บันทึก</button>
    </form>

    <section v-for="c in catalog.categories" :key="c.id" class="group" :data-color="c.color">
      <div class="group-head"><h2>{{ c.name }}</h2><button class="link" @click="category = reactive({ ...c })">แก้หมวด</button><button class="link" @click="editDrink(undefined, c.id)">เพิ่มในหมวดนี้</button></div>
      <ul class="rows">
        <li v-for="d in inCategory(c.id)" :key="d.id">
          <span class="row-art"><DrinkPicture :drink="d" /></span>
          <span class="row-name"><strong>{{ d.name }}</strong><br />{{ baht(d.price) }}<template v-if="!d.active"> ซ่อนอยู่</template></span>
          <button class="button plain" :aria-pressed="d.sold_out" :disabled="busy" @click="mark('drinks', d)">{{ d.sold_out ? 'กลับมาขาย' : 'หมด' }}</button>
          <button class="button plain" @click="editDrink(d)">แก้</button>
        </li>
      </ul>
    </section>

    <section class="group">
      <div class="group-head"><h2>ท็อปปิง</h2><button class="link" @click="topping = reactive({ name: '', price: 10, sold_out: false, active: true })">เพิ่มท็อปปิง</button></div>
      <form v-if="topping" class="panel inline" @submit.prevent="saveTopping">
        <label>ชื่อท็อปปิง<input v-model="topping.name" required maxlength="80" /></label>
        <label>ราคา (บาท)<input v-model.number="topping.price" type="number" min="0" max="10000" step="1" required /></label>
        <label class="check"><input v-model="topping.active" type="checkbox" />แสดงในเมนู</label>
        <button class="button" :disabled="busy">บันทึกท็อปปิง</button>
        <button type="button" class="button plain" @click="topping = undefined">ไม่บันทึก</button>
      </form>
      <ul class="rows">
        <li v-for="t in catalog.toppings" :key="t.id">
          <span class="row-name"><strong>{{ t.name }}</strong><br />{{ baht(t.price) }}<template v-if="!t.active"> ซ่อนอยู่</template></span>
          <button class="button plain" :aria-pressed="t.sold_out" :disabled="busy" @click="mark('toppings', t)">{{ t.sold_out ? 'กลับมาขาย' : 'หมด' }}</button>
          <button class="button plain" @click="topping = reactive({ ...t })">แก้</button>
        </li>
      </ul>
    </section>
  </section>
</template>
