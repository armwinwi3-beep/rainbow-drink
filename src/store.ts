import { computed, reactive, watch } from 'vue'
import { api, messageOf } from './api'
import { readSaved, save } from './saved'
import type { Drink, Ice, Line, Order, PublicCatalog, Size } from './types'

export const SIZES: Record<Size, string> = { regular: 'แก้วปกติ', large: 'แก้วใหญ่' }
export const ICE: Record<Ice, string> = { normal: 'ปกติ', less: 'น้อย', none: 'ไม่ใส่' }
export const SWEETNESS = [0, 25, 50, 75, 100]
export const MAX_CUPS = 20
export const MAX_LINES = 20

const isLine = (l: Line) =>
  Number.isInteger(l?.drink_id) && l.size in SIZES && l.ice in ICE && SWEETNESS.includes(l.sweetness) &&
  Array.isArray(l.topping_ids) && l.quantity >= 1 && l.quantity <= MAX_CUPS

export const store = reactive({
  // เปิดเว็บครั้งถัดไปเห็นเมนูทันที แล้วค่อยแทนด้วยข้อมูลล่าสุด
  catalog: readSaved<PublicCatalog | null>('rainbow-catalog-1', (v) => !!(v as PublicCatalog)?.shop && Array.isArray((v as PublicCatalog).drinks), null),
  error: '',
  cart: readSaved<Line[]>('rainbow-cart', (v) => Array.isArray(v) && v.every(isLine), []),
})
watch(() => store.cart, (cart) => save('rainbow-cart', cart), { deep: true })

export async function loadCatalog() {
  try {
    store.catalog = await api<PublicCatalog>('/shop')
    store.error = ''
    save('rainbow-catalog-1', store.catalog)
  } catch (error) {
    store.error = messageOf(error)
  }
}

const same = (a: Line, b: Line) =>
  a.drink_id === b.drink_id && a.size === b.size && a.sweetness === b.sweetness && a.ice === b.ice &&
  [...a.topping_ids].sort().join() === [...b.topping_ids].sort().join()

/** คืนข้อความเมื่อใส่ตะกร้าไม่ได้ */
export function addToCart(line: Line): string | undefined {
  const found = store.cart.find((l) => same(l, line))
  if (found) {
    if (found.quantity + line.quantity > MAX_CUPS) return `สั่งแบบเดียวกันได้ไม่เกิน ${MAX_CUPS} แก้ว`
    found.quantity += line.quantity
    return
  }
  if (store.cart.length >= MAX_LINES) return 'ตะกร้าเต็มแล้ว สั่งรอบนี้ก่อนแล้วค่อยสั่งเพิ่ม'
  store.cart.push(line)
}

export function unitPrice(drink: Drink, line: Pick<Line, 'size' | 'topping_ids'>) {
  const toppings = store.catalog?.toppings.filter((t) => line.topping_ids.includes(t.id)) ?? []
  return drink.price + (line.size === 'large' ? drink.large_extra ?? 0 : 0) + toppings.reduce((sum, t) => sum + t.price, 0)
}

/** ตะกร้าพร้อมราคาปัจจุบัน และเหตุผลถ้าแถวไหนสั่งไม่ได้แล้ว */
export const cartRows = computed(() => {
  const { drinks = [], toppings = [] } = store.catalog ?? {}
  return store.cart.map((line) => {
    const drink = drinks.find((d) => d.id === line.drink_id)
    const chosen = line.topping_ids.map((id) => toppings.find((t) => t.id === id))
    let problem = ''
    if (!drink) problem = 'ร้านเลิกขายเมนูนี้แล้ว'
    else if (drink.sold_out) problem = 'เมนูนี้หมดแล้ว'
    else if (line.size === 'large' && drink.large_extra === null) problem = 'เมนูนี้ไม่มีแก้วใหญ่แล้ว'
    else if (chosen.some((t) => !t || t.sold_out)) problem = 'ท็อปปิงที่เลือกหมดแล้ว'
    return { line, drink, toppings: chosen.flatMap((t) => t?.name ?? []), problem, amount: drink ? unitPrice(drink, line) * line.quantity : 0 }
  })
})
export const cartTotal = computed(() => cartRows.value.reduce((sum, r) => sum + r.amount, 0))
export const cartCups = computed(() => store.cart.reduce((sum, l) => sum + l.quantity, 0))

export interface SavedOrder {
  code: string
  phone: string
  queue_no: number
  order_day: string
}
const isSaved = (o: SavedOrder) => typeof o?.code === 'string' && typeof o.phone === 'string' && typeof o.order_day === 'string'
export const myOrders = reactive(readSaved<SavedOrder[]>('rainbow-orders', (v) => Array.isArray(v) && v.every(isSaved), []))

export function rememberOrder({ code, queue_no, order_day }: Order, phone: string) {
  const rest = myOrders.filter((o) => o.code !== code)
  myOrders.splice(0, myOrders.length, { code, phone, queue_no, order_day }, ...rest.slice(0, 9))
  save('rainbow-orders', myOrders)
}
