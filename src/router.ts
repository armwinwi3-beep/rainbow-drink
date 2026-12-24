import { reactive } from 'vue'

const read = () => ({ path: location.pathname.replace(/\/+$/, '') || '/', query: new URLSearchParams(location.search) })

export const route = reactive(read())

export function go(url: string) {
  history.pushState(null, '', url)
  Object.assign(route, read())
  scrollTo(0, 0)
}

addEventListener('popstate', () => Object.assign(route, read()))
