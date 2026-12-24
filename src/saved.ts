/** อ่านและเขียน localStorage โดยไม่ล้มเมื่อเบราว์เซอร์ปิดกั้นหรือข้อมูลเสีย */
export function readSaved<T>(key: string, valid: (value: unknown) => boolean, fallback: T): T {
  try {
    const value = JSON.parse(localStorage.getItem(key) ?? 'null')
    return valid(value) ? value : fallback
  } catch {
    return fallback
  }
}

export function save(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    // โหมดส่วนตัวหรือพื้นที่เต็ม ใช้ต่อได้แต่ไม่จำข้ามการเปิดเว็บ
  }
}
