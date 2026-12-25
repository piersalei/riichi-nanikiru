import { useEffect } from 'react'

/**
 * Shortcuts press the button that is on screen, so a key can never do more than a click could.
 * Enter: main button. Arrows: pick a tile while a hand is open, otherwise turn pages. 1–9: choices. Z: zoom. Up, down, space: scroll.
 */
export function useKeys() {
  useEffect(() => {
    const press = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return
      const from = e.target instanceof Element ? e.target : document.body
      const desk = document.querySelector('.desk:not([hidden])')
      if (!desk || from.closest('input, textarea, select')) return
      const onControl = !!from.closest('button, summary, a')
      const all = (css: string) => [...desk.querySelectorAll<HTMLElement>(css)].filter((el) => !el.closest('[inert]'))
      const click = (el?: HTMLElement) => { if (!el) return; e.preventDefault(); el.click() }
      const scroll = (by: number) => { e.preventDefault(); desk.querySelector('.paper.zoomed, .reading')?.scrollBy?.({ top: by }) }
      const screenful = desk.clientHeight * 0.8

      if (e.key === 'ArrowUp') return scroll(-90)
      if (e.key === 'ArrowDown') return scroll(90)
      if (e.key === 'PageUp') return scroll(-screenful)
      if (e.key === 'PageDown' || (e.key === ' ' && !onControl)) return scroll(screenful)
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        const right = e.key === 'ArrowRight', hand = all('.hand button:not(:disabled)')
        if (!hand.length) return click(all(right ? '[data-key=next]' : '[data-key=prev]')[0])
        const at = hand.findIndex((b) => b.getAttribute('aria-pressed') === 'true')
        const to = at < 0 ? (right ? 0 : hand.length - 1) : Math.min(hand.length - 1, Math.max(0, at + (right ? 1 : -1)))
        return to === at ? undefined : click(hand[to])
      }
      if (e.repeat) return
      if (e.key === 'Enter' && !onControl) return click(all('.dock .primary:not(:disabled)')[0])
      if (e.key.toLowerCase() === 'z') return click(all('[data-key=zoom]')[0])
      if (/^[1-9]$/.test(e.key)) return click(all('.decisions button:not(:disabled), .dock .choice-btn')[Number(e.key) - 1])
    }
    // A mouse click leaves its button focused, and Enter would then press that button again.
    const release = (e: MouseEvent) => {
      const el = document.activeElement
      if (e.detail > 0 && el instanceof HTMLElement && el.closest('button')) el.blur()
    }
    addEventListener('keydown', press)
    addEventListener('click', release)
    return () => { removeEventListener('keydown', press); removeEventListener('click', release) }
  }, [])
}
