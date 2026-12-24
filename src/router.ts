import { reactive } from 'vue'
import { morph } from './motion'

const read = () => ({ path: location.pathname.replace(/\/+$/, '') || '/', query: new URLSearchParams(location.search) })

export const route = reactive(read())

/** also: สิ่งที่ต้องเปลี่ยนพร้อมหน้าใหม่ในจังหวะเดียวกัน */
export function go(url: string, also?: () => void) {
  history.pushState(null, '', url)
  return morph(() => {
    also?.()
    Object.assign(route, read())
    scrollTo(0, 0)
  })
}

addEventListener('popstate', () => Object.assign(route, read()))
