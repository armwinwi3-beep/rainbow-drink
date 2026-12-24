import { nextTick, type Directive } from 'vue'

export const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches

/** เปลี่ยนหน้าจอโดยให้ชิ้นที่มี view-transition-name เดียวกันแปลงร่างต่อเนื่องกัน กดซ้ำระหว่างทางได้ */
export function morph(update: () => void): Promise<void> {
  const run = async () => {
    update()
    await nextTick()
  }
  if (calm() || !document.startViewTransition) return run()
  const transition = document.startViewTransition(run)
  // ถูกตัดกลางทางเพราะกดหน้าอื่นต่อ ถือว่าปกติ
  transition.ready.catch(() => {})
  transition.finished.catch(() => {})
  return transition.updateCallbackDone
}

const seen = new WeakMap<HTMLElement, string | null>()

/** กะพริบพื้นหลังเมื่อข้อความข้างในเปลี่ยน กันลูกค้ามองไม่เห็นว่าค่าเปลี่ยนแล้ว */
export const vFlash: Directive<HTMLElement> = {
  mounted: (el) => void seen.set(el, el.textContent),
  updated(el) {
    if (seen.get(el) === el.textContent) return
    seen.set(el, el.textContent)
    if (!calm()) el.animate([{ backgroundColor: '#fff' }, { backgroundColor: 'transparent' }], { duration: 900, easing: 'ease-out' })
  },
}

const PULL = 110
const rubber = (over: number) => Math.sign(over) * PULL * (1 - 1 / ((Math.abs(over) * 0.55) / PULL + 1))

/** ลากแถบด้วยเมาส์แล้วเหวี่ยงได้ สุดขอบแล้วยืดแบบหนังยาง ส่วนนิ้วบนจอสัมผัสใช้การเลื่อนของเครื่องเอง */
export const vFling: Directive<HTMLElement> = {
  mounted(el) {
    let at = 0 // ตำแหน่งที่ลากไป เกินขอบได้
    let speed = 0 // px ต่อวินาที
    let limit = 0
    let frame = 0
    let held = false
    let moved = false
    let startX = 0
    let lastX = 0
    let lastTime = 0

    const inside = (x: number) => Math.min(limit, Math.max(0, x))
    const place = (x: number) => {
      at = x
      el.scrollLeft = inside(x)
      el.style.setProperty('--pull', `${rubber(inside(x) - x)}px`)
    }
    const rest = () => {
      cancelAnimationFrame(frame)
      frame = 0
      el.classList.remove('dragging')
      el.style.removeProperty('--pull')
    }
    const settle = () => {
      const [first, second] = el.children as unknown as HTMLElement[]
      const step = second ? second.getBoundingClientRect().left - first.getBoundingClientRect().left : 1
      const target = inside(Math.round((at + speed * 0.3) / step) * step)
      if (calm()) return place(target), rest()
      let before = performance.now()
      const tick = (now: number) => {
        // คำนวณทีละ 4 มิลลิวินาที เครื่องช้าจะเห็นเฟรมน้อยลง แต่หยุดในเวลาเท่ากัน
        let x = at
        for (let left = Math.min(200, now - before); left > 0; left -= 4) {
          const dt = Math.min(4, left) / 1000
          speed += ((target - x) * 190 - speed * 27) * dt
          x += speed * dt
        }
        before = now
        place(x)
        if (Math.abs(speed) < 6 && Math.abs(target - at) < 0.5) return place(target), rest()
        frame = requestAnimationFrame(tick)
      }
      frame = requestAnimationFrame(tick)
    }

    const move = (event: PointerEvent) => {
      if (!moved && Math.abs(event.clientX - startX) < 6) return
      if (!moved) {
        moved = true
        el.classList.add('dragging')
      }
      const dx = lastX - event.clientX
      const dt = Math.max(1, event.timeStamp - lastTime) / 1000
      speed = speed * 0.4 + (dx / dt) * 0.6
      lastX = event.clientX
      lastTime = event.timeStamp
      place(at + dx)
    }
    const drop = (event: PointerEvent) => {
      if (!held) return
      held = false
      stopListening()
      if (event.timeStamp - lastTime > 80) speed = 0 // หยุดค้างก่อนปล่อย ไม่ใช่การเหวี่ยง
      if (el.classList.contains('dragging')) settle()
    }
    const stopListening = () => {
      removeEventListener('pointermove', move)
      removeEventListener('pointerup', drop)
      removeEventListener('pointercancel', drop)
    }

    el.addEventListener('pointerdown', (event) => {
      const gliding = frame !== 0
      cancelAnimationFrame(frame)
      frame = 0
      moved = false
      if (event.pointerType !== 'mouse' || event.button !== 0) return gliding ? rest() : undefined
      held = true
      if (!gliding) {
        limit = el.scrollWidth - el.clientWidth
        at = el.scrollLeft
      }
      speed = 0
      startX = lastX = event.clientX
      lastTime = event.timeStamp
      addEventListener('pointermove', move)
      addEventListener('pointerup', drop)
      addEventListener('pointercancel', drop)
    })
    el.addEventListener('wheel', () => frame && rest(), { passive: true })
    // ลากเสร็จแล้วปล่อยเมาส์บนแก้วไหน ต้องไม่ถือว่ากดเลือกแก้วนั้น
    el.addEventListener('click', (event) => {
      if (!moved) return
      event.preventDefault()
      event.stopPropagation()
    }, true)

    cleanups.set(el, () => {
      stopListening()
      cancelAnimationFrame(frame)
    })
  },
  unmounted: (el) => cleanups.get(el)?.(),
}
const cleanups = new WeakMap<HTMLElement, () => void>()

const squashing = new WeakMap<Element, Animation>()

/** บีบแล้วยืดแก้ว เริ่มใหม่ได้ทันทีเมื่อกดรัว */
export function squash(el: Element | null | undefined) {
  if (!el || calm()) return
  squashing.get(el)?.cancel()
  squashing.set(el, el.animate(
    [{ scale: '1' }, { scale: '1.12 .86', offset: 0.3 }, { scale: '.95 1.07', offset: 0.6 }, { scale: '1' }],
    { duration: 380, easing: 'ease-out' },
  ))
}

/** จับส่วนหัวแล้วปัดแผ่นลงเพื่อปิด ดึงขึ้นจะยืดแบบหนังยาง ปล่อยก่อนถึงระยะจะเด้งกลับ */
export const vPullDown: Directive<HTMLElement, () => void> = {
  mounted(handle, { value: close }) {
    const sheet = handle.closest('dialog')!
    let startY = 0
    let y = 0
    let speed = 0
    let lastTime = 0
    let pointer = -1
    handle.addEventListener('pointerdown', (event) => {
      if (pointer !== -1 || event.button !== 0 || (event.target as Element).closest('button')) return
      pointer = event.pointerId
      handle.setPointerCapture(pointer)
      // คว้าแผ่นได้แม้กำลังเด้งกลับอยู่
      y = parseFloat(getComputedStyle(sheet).translate.split(' ')[1] ?? '') || 0
      startY = event.clientY - y
      speed = 0
      lastTime = event.timeStamp
      sheet.style.transition = 'none'
      sheet.style.translate = `0 ${y}px`
    })
    handle.addEventListener('pointermove', (event) => {
      if (event.pointerId !== pointer) return
      const raw = event.clientY - startY
      const next = raw < 0 ? rubber(raw) : raw
      speed = speed * 0.4 + ((next - y) / (Math.max(1, event.timeStamp - lastTime) / 1000)) * 0.6
      lastTime = event.timeStamp
      y = next
      sheet.style.translate = `0 ${y}px`
    })
    const drop = (event: PointerEvent) => {
      if (event.pointerId !== pointer) return
      pointer = -1
      if (event.timeStamp - lastTime > 80) speed = 0
      if (event.type === 'pointerup' && (y > 140 || (y > 20 && speed > 700))) return close()
      sheet.style.transition = ''
      sheet.style.translate = ''
    }
    handle.addEventListener('pointerup', drop)
    handle.addEventListener('pointercancel', drop)
  },
}
