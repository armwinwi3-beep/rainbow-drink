export type Color = 'red' | 'orange' | 'yellow' | 'green' | 'blue' | 'violet'
export type Size = 'regular' | 'large'
export type Ice = 'normal' | 'less' | 'none'
export type Payment = 'cash' | 'promptpay'
export type PaymentStatus = 'unpaid' | 'review' | 'rejected' | 'paid'
export type Status = 'pending' | 'making' | 'ready' | 'done' | 'cancelled'

interface ShopBase {
  name: string
  tagline: string
  story: string
  phone: string
  email: string
  address: string
  line_url: string
  facebook_url: string
  instagram_url: string
  open_time: string
  close_time: string
  closed_weekdays: number[] // 0 = จันทร์ ... 6 = อาทิตย์
  accepting: boolean
}
export type Shop = ShopBase & { promptpay: boolean }
export type ShopSettings = ShopBase & { promptpay: string }

export interface Category {
  id: number
  name: string
  color: Color
}

export interface Drink {
  id: number
  category_id: number
  name: string
  description: string
  price: number
  large_extra: number | null
  ice_options: boolean
  image_url: string
  color_top: string
  color_bottom: string
  sold_out: boolean
  active: boolean
}

export interface Topping {
  id: number
  name: string
  price: number
  sold_out: boolean
  active: boolean
}

export interface Catalog<S = Shop> {
  shop: S
  categories: Category[]
  drinks: Drink[]
  toppings: Topping[]
}
export type PublicCatalog = Catalog & { closed_reason: string | null }

export interface Line {
  drink_id: number
  size: Size
  sweetness: number
  ice: Ice
  topping_ids: number[]
  quantity: number
}

export interface OrderItem {
  drink_id: number
  name: string
  options: string[]
  toppings: string[]
  quantity: number
  unit_price: number
  amount: number
}

interface OrderBase {
  code: string
  queue_no: number
  order_day: string
  customer_name: string
  note: string
  items: OrderItem[]
  total: number
  payment: Payment
  payment_status: PaymentStatus
  status: Status
  created_at: string
}
export type Order = OrderBase & { ahead: number; promptpay_payload: string | null }
export type ShopOrder = OrderBase & { id: number; phone: string }

export interface Report {
  days: { date: string; total: number; orders: number }[]
  total: number
  orders: number
  cups: number
  best: { name: string; quantity: number }[]
}
