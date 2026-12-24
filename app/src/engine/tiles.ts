const SUITS = 'mpsz'

/** 0–33: 1m–9m, 1p–9p, 1s–9s, then the seven honours. Red fives share the normal five's kind. */
export function kind(t: string): number {
  const n = t[0] === '0' ? 5 : Number(t[0])
  return SUITS.indexOf(t[1]) * 9 + n - 1
}

export function fromKind(k: number): string {
  return `${(k % 9) + 1}${SUITS[Math.floor(k / 9)]}`
}

export const isRed = (t: string) => t[0] === '0'
export const sameKind = (a: string, b: string) => kind(a) === kind(b)

export function parseHand(s: string): string[] {
  const out: string[] = []
  for (const [, digits, suit] of s.matchAll(/(\d+)([mpsz])/g)) for (const d of digits) out.push(d + suit)
  return out
}

export function toCounts(tiles: string[]): number[] {
  const c = new Array<number>(34).fill(0)
  for (const t of tiles) c[kind(t)]++
  return c
}

const HONOURS = ['东', '南', '西', '北', '白', '发', '中']
export function tileName(t: string): string {
  if (t[1] === 'z') return HONOURS[Number(t[0]) - 1]
  return (isRed(t) ? '赤5' : t[0]) + { m: '万', p: '筒', s: '索' }[t[1] as 'm' | 'p' | 's']
}

/** The dora shown by an indicator tile. */
export function doraOf(indicator: string): string {
  const k = kind(indicator)
  if (k < 27) return fromKind(Math.floor(k / 9) * 9 + ((k % 9) + 1) % 9)
  return k < 31 ? fromKind(27 + ((k - 27 + 1) % 4)) : fromKind(31 + ((k - 31 + 1) % 3))
}
