// Checks books/pk.json with the shanten engine. Usage: node tools/verify_pk.ts
import { readFileSync } from 'node:fs'
import { shanten } from '../app/src/engine/shanten.ts'
import { fromKind, kind, sameKind, toCounts } from '../app/src/engine/tiles.ts'
import { analyze } from '../app/src/engine/ukeire.ts'

const b = JSON.parse(readFileSync('books/pk.json', 'utf8'))
const valid = (t: string) => /^[0-9][mps]$|^[1-7]z$/.test(t)
let bad = 0, counts = 0
const say = (l: string, m: string) => { bad++; console.log(l, m) }
const key = (ts: string[]) => ts.map(kind).sort((a, c) => a - c).map(fromKind).join(' ')
/** Tiles that bring 13 tiles one step closer (waits when tenpai). */
export const nexts = (hand: string[], melds: number) => {
  const c = toCounts(hand), base = shanten(c, melds)
  return [...Array(34).keys()].filter((k) => { if (c[k] >= 4) return false; c[k]++; const s = shanten(c, melds); c[k]--; return s < base }).map(fromKind)
}
for (const p of b.problems) {
  const n = p.hand.length + p.melds.filter((m: string[]) => m.length).length * 3, want = p.ask ? 13 : p.melds.length === 2 ? 8 : 14
  if (n !== want) say(p.label, `张数 ${n}，应为 ${want}`)
  if (![...p.hand, ...p.melds.flat(), ...p.dora].every(valid)) say(p.label, '有没认出的牌')
  const c = toCounts([...p.hand, ...p.melds.flat()]); if (c.some((x) => x > 4)) say(p.label, '同一种牌超过 4 张')
  if (p.ask) {
    const got = nexts(p.hand, 0), s = shanten(toCounts(p.hand), 0)
    if (s !== (p.ask === 'wait' ? 0 : 1)) say(p.label, `向听数 ${s}`)
    if (key(got) !== key(p.tiles)) say(p.label, `书 ${key(p.tiles)}，程序 ${key(got)}`)
    continue
  }
  for (const a of [p.answer, ...(p.alt ?? [])]) if (!p.hand.includes(a)) say(p.label, `答案不在手牌：${a}`)
  if (p.waits) {
    const o = analyze(p.hand, p.melds).find((x) => sameKind(x.discard, p.answer))!
    if (o.shanten !== 0 || key(o.tiles.map((t) => t.tile)) !== key(p.waits)) say(p.label, `书听 ${key(p.waits)}，程序 ${o.shanten} 向听 ${key(o.tiles.map((t) => t.tile))}`)
    const best = analyze(p.hand, p.melds)[0]; if (best.total > o.total) say(p.label, `程序认为打 ${best.discard} 更宽 ${best.total} > ${o.total}`)
  }
}
// "打7m…1m4m…（9种35枚）" and "打8s8种25枚" lines are recomputed from the example they follow.
const text = (s: any[]) => s.map((x) => x.text ?? x.tile ?? `[${x.hand.join('')}]`).join('')
for (const l of b.lessons) {
  let hand: any = null
  for (const x of l.zh) {
    if (x.q) { const p = b.problems[x.q - 1]; hand = p.ask ? null : p; continue }
    if (x.open) { hand = { hand: x.open, melds: [] }; continue }
    if (!x.p || !hand) continue
    if (x.p.some((s: any) => s.hand)) { if (/^打/.test(text(x.p)) || text(x.p).startsWith('[')) hand = null; continue }
    const t = text(x.p), opts = analyze(hand.hand, hand.melds)
    const check = (d: string, kinds: number | null, total: number, list?: string[]) => {
      const o = opts.find((v) => sameKind(v.discard, d)); counts++
      if (!o) return say(`主题 ${l.no}`, `打 ${d} 不在手牌`)
      if (o.total !== total || (kinds !== null && o.tiles.length !== kinds)) say(`主题 ${l.no}`, `打 ${d}：书 ${kinds ?? ''}种${total}枚，程序 ${o.tiles.length}种${o.total}枚`)
      if (list && key(list) !== key(o.tiles.map((v) => v.tile))) say(`主题 ${l.no}`, `打 ${d} 进张牌：书 ${key(list)}，程序 ${key(o.tiles.map((v) => v.tile))}`)
    }
    for (const m of t.matchAll(/打([0-9][mpsz])(?:（[^）]*）)?…((?:[0-9][mpsz])+)（(\d+)种(\d+)枚）/g)) check(m[1], +m[3], +m[4], m[2].match(/../g)!)
    for (const m of t.matchAll(/打([0-9][mpsz])(\d+)种(\d+)枚/g)) check(m[1], +m[2], +m[3])
    for (const m of t.matchAll(/打([0-9][mpsz])(\d+)枚/g)) check(m[1], null, +m[2])
  }
}
// Tiles named in each translated section against the original. A few lessons differ on purpose.
const named = (blocks: any[]) => JSON.stringify(blocks).match(/"[0-9][mpsz]"/g)?.sort().join('') ?? ''
const parts = (blocks: any[]) => blocks.reduce((a: any[][], x) => { if (x.q || x.open) a.push([]); else a[a.length - 1].push(x); return a }, [[]])
for (const l of b.lessons.filter((x: any) => x.ja)) {
  const z = parts(l.zh), j = parts(l.ja.blocks)
  z.forEach((s: any[], i: number) => { if (named(s) !== named(j[i] ?? [])) console.log(`提示：主题 ${l.no} 第 ${i + 1} 段，译文和原文提到的牌不同`) })
}
console.log(`${b.lessons.length} 节，${b.problems.length} 题，核对书里的进张 ${counts} 处，问题 ${bad} 处`)
