import { nextTick, reactive } from 'vue'
import { morph } from './motion'
import { go, route } from './router'
import type { Drink } from './types'

/** แผ่นเลือกแบบเครื่องดื่ม from = แก้วที่กดเปิด, landing = แก้วกำลังลงตะกร้า */
export const sheet = reactive({ drink: undefined as Drink | undefined, from: 0, landing: false, last: 0 })

export async function openSheet(drink: Drink, event: MouseEvent) {
  const box = (event.currentTarget as HTMLElement).getBoundingClientRect()
  // แผ่นโตออกมาจากแก้วที่กด
  document.documentElement.style.setProperty('--from-x', `${(((box.left + 56) / innerWidth) * 100).toFixed(1)}%`)
  document.documentElement.style.setProperty('--from-y', `${(((box.top + box.height / 2) / innerHeight) * 100).toFixed(1)}%`)
  sheet.landing = false
  sheet.from = drink.id
  await nextTick()
  await morph(() => void (sheet.drink = drink))
}

export const closeSheet = () => morph(() => void (sheet.drink = undefined))

/** ปิดแผ่นแล้วส่งแก้วลงแถบตะกร้าที่หน้าเมนู */
export function dropInCart() {
  const land = () => {
    sheet.last = sheet.drink?.id ?? 0
    sheet.landing = true
    sheet.drink = undefined
  }
  return route.path === '/menu' ? morph(land) : go('/menu', land)
}
