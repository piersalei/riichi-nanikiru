import { shanten } from './shanten.ts'
import { fromKind, toCounts } from './tiles.ts'

export type Option = { discard: string; shanten: number; tiles: { tile: string; count: number }[]; total: number }

/**
 * Every discard with its shanten and accepting tiles. Follows the books' counting rule:
 * only tiles still held (or in melds) are subtracted, not the dora indicator or the discard itself.
 */
export function analyze(hand: string[], melds: string[][]): Option[] {
  const c = toCounts(hand)
  const called = toCounts(melds.flat())
  const out: Option[] = []
  for (let d = 0; d < 34; d++) {
    if (!c[d]) continue
    c[d]--
    const base = shanten(c, melds.length)
    const tiles: Option['tiles'] = []
    for (let k = 0; k < 34; k++) {
      const left = 4 - c[k] - called[k]
      if (left <= 0) continue
      c[k]++
      if (shanten(c, melds.length) < base) tiles.push({ tile: fromKind(k), count: left })
      c[k]--
    }
    c[d]++
    out.push({ discard: fromKind(d), shanten: base, tiles, total: tiles.reduce((a, t) => a + t.count, 0) })
  }
  return out.sort((a, b) => a.shanten - b.shanten || b.total - a.total)
}
