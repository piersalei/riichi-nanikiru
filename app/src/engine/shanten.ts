const ORPHANS = [0, 8, 9, 17, 18, 26, 27, 28, 29, 30, 31, 32, 33]

function standard(c: number[], melds: number): number {
  let best = 8
  const score = (sets: number, partials: number, pair: number) => {
    best = Math.min(best, 8 - 2 * sets - Math.min(partials, 4 - sets) - pair)
  }
  const walk = (i: number, sets: number, partials: number, pair: number) => {
    while (i < 34 && c[i] === 0) i++
    if (i === 34) return score(sets, partials, pair)
    const run = i < 27
    const n = i % 9
    const take = (ks: number[], s: number, p: number, h: number) => {
      for (const k of ks) c[k]--
      walk(i, sets + s, partials + p, pair + h)
      for (const k of ks) c[k]++
    }
    if (sets < 4) {
      if (c[i] >= 3) take([i, i, i], 1, 0, 0)
      if (run && n < 7 && c[i + 1] && c[i + 2]) take([i, i + 1, i + 2], 1, 0, 0)
    }
    if (c[i] >= 2 && !pair) take([i, i], 0, 0, 1)
    if (sets + partials < 4) {
      if (c[i] >= 2) take([i, i], 0, 1, 0)
      if (run && n < 8 && c[i + 1]) take([i, i + 1], 0, 1, 0)
      if (run && n < 7 && c[i + 2]) take([i, i + 2], 0, 1, 0)
    }
    c[i]--
    walk(i, sets, partials, pair)
    c[i]++
  }
  walk(0, melds, 0, 0)
  return best
}

function sevenPairs(c: number[]): number {
  const pairs = c.filter((n) => n >= 2).length
  const kinds = c.filter((n) => n > 0).length
  return 6 - pairs + Math.max(0, 7 - kinds)
}

function orphans(c: number[]): number {
  const kinds = ORPHANS.filter((k) => c[k] > 0).length
  return 13 - kinds - (ORPHANS.some((k) => c[k] >= 2) ? 1 : 0)
}

/** -1 is a complete hand, 0 is tenpai. `melds` is the number of called sets. */
export function shanten(counts: number[], melds: number): number {
  const n = standard([...counts], melds)
  return melds > 0 ? n : Math.min(n, sevenPairs(counts), orphans(counts))
}
