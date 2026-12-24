import type { PaymentStatus, Status } from './types'

const timeZone = 'Asia/Bangkok'
const dayFormat = new Intl.DateTimeFormat('th-TH', { timeZone, weekday: 'long', day: 'numeric', month: 'long' })
const shortFormat = new Intl.DateTimeFormat('th-TH', { timeZone, weekday: 'short', day: 'numeric' })
const timeFormat = new Intl.DateTimeFormat('en-GB', { timeZone, hour: '2-digit', minute: '2-digit' })
const isoFormat = new Intl.DateTimeFormat('en-CA', { timeZone, year: 'numeric', month: '2-digit', day: '2-digit' })

export const WEEKDAYS = ['จันทร์', 'อังคาร', 'พุธ', 'พฤหัสบดี', 'ศุกร์', 'เสาร์', 'อาทิตย์']
export const STATUS: Record<Status, string> = {
  pending: 'รอร้านรับออเดอร์',
  making: 'กำลังทำ',
  ready: 'พร้อมรับ',
  done: 'รับแล้ว',
  cancelled: 'ยกเลิกแล้ว',
}
export const PAYMENT_STATUS: Record<PaymentStatus, string> = {
  unpaid: 'ยังไม่จ่าย',
  review: 'รอตรวจสลิป',
  rejected: 'สลิปไม่ผ่าน',
  paid: 'จ่ายแล้ว',
}

const noon = (iso: string) => new Date(`${iso}T12:00:00+07:00`)
export const today = () => isoFormat.format(Date.now())
export const thaiDay = (iso: string) => dayFormat.format(noon(iso))
export const shortDay = (iso: string) => shortFormat.format(noon(iso))
export const clock = (iso: string) => timeFormat.format(new Date(iso))
export const baht = (value: number) => `${value.toLocaleString('th-TH')} บาท`

export function openDays(closed: number[]) {
  if (!closed.length) return 'เปิดทุกวัน'
  return `หยุดวัน${[...closed].sort().map((d) => WEEKDAYS[d]).join(' ')}`
}
