// Cross-checks extracted problems against tile counts and the shanten engine.
// Usage: node tools/verify.ts 301   →  books/301.json (clean) and work/301.flags.json
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { analyze } from '../app/src/engine/ukeire.ts'
import { kind, sameKind } from '../app/src/engine/tiles.ts'
import { parseTranslation, readTranslations } from './translate.ts'

type P = any
const valid = (t: string) => /^[0-9][mps]$|^[1-7]z$/.test(t)

/** Accept rows use tiny pictures. A misread one is replaced when exactly one unlisted tile of its suit has the printed count. */
export function repairAccepts(p: P, opts: ReturnType<typeof analyze>): void {
  for (const a of p.accepts) for (const i of a.items) {
    if (i.kan || opts.some((o) => sameKind(o.discard, i.tile) && o.total === i.count && o.shanten === a.shanten)) continue
    const fit = opts.filter((o) => o.shanten === a.shanten && o.total === i.count && o.discard[1] === i.tile[1] && !a.items.some((x: any) => sameKind(x.tile, o.discard)))
    if (fit.length === 1) { console.log(`  第 ${p.no} 题进张行 ${i.tile} → ${fit[0].discard}（${i.count} 枚）`); i.tile = fit[0].discard }
  }
}

export function check(p: P): string[] {
  const out: string[] = []
  const all = [...p.hand, p.draw]
  const seen = [...all, ...p.melds.flat()]
  if (seen.some((t: string) => !valid(t))) return ['有没认出的牌']
  if (all.length + 3 * p.melds.length !== 14) out.push(`张数不对：手牌 ${all.length}，副露 ${p.melds.length}`)
  const n = new Map<number, number>()
  for (const t of [...seen, ...p.dora]) n.set(kind(t), (n.get(kind(t)) ?? 0) + 1)
  for (const [k, c] of n) if (c > 4) out.push(`同一种牌超过 4 张：${k}`)
  for (const r of ['0m', '0p', '0s']) if (seen.filter((t: string) => t === r).length > 1) out.push(`赤五重复：${r}`)
  if (!all.includes(p.answer)) out.push(`答案不在手牌：${p.answer}`)
  if (!p.accepts.length) out.push('没有进张行')
  const opts = analyze(all, p.melds)
  repairAccepts(p, opts)
  for (const a of p.accepts) for (const i of a.items) {
    if (i.kan) continue
    const o = valid(i.tile) ? opts.find((x) => sameKind(x.discard, i.tile)) : undefined
    if (!o) out.push(`进张行的牌不在手牌：${i.tile}`)
    else if (o.shanten !== a.shanten) out.push(`打 ${i.tile}：书 ${a.shanten} 向听，程序 ${o.shanten}`)
    else if (o.total !== i.count) out.push(`打 ${i.tile}：书 ${i.count} 枚，程序 ${o.total}`)
  }
  if (!p.explanation?.length) out.push('没有讲解')
  return out
}

const id = process.argv[2]
if (id) {
  const raw = JSON.parse(readFileSync(`work/${id}.raw.json`, 'utf8'))
  const fixes: Record<string, any> = existsSync(`work/${id}.fixes.json`) ? JSON.parse(readFileSync(`work/${id}.fixes.json`, 'utf8')) : {}
  const zh = existsSync(`books/${id}.zh.txt`) ? readTranslations(readFileSync(`books/${id}.zh.txt`, 'utf8')) : undefined
  const flags: Record<string, string[]> = {}
  const problems = raw.problems.map((p: P) => {
    const f = fixes[p.no] ?? {}
    const q = { ...p, ...f.set }
    const why = f.ok ? [] : [...(f.set ? [] : p.flags ?? []), ...(q.hand ? check(q) : [])]
    const { flags: _f, ahand: _a, src: _s, ...clean } = q
    if (zh) {
      const t = parseTranslation(zh.get(p.no) ?? '', q.explanation)
      if (!zh.has(p.no)) why.push('没有译文')
      else why.push(...t.problems)
      clean.zh = t.segs
    }
    if (why.length) flags[p.no] = why
    return clean
  })
  mkdirSync('books', { recursive: true })
  writeFileSync(`books/${id}.json`, JSON.stringify({ id: raw.id, title: raw.title, lang: raw.lang, problems }))
  writeFileSync(`work/${id}.flags.json`, JSON.stringify(flags, null, 1))
  const items = problems.flatMap((p: P) => (p.accepts ?? []).flatMap((a: any) => a.items)).length
  console.log(`${raw.title}: ${problems.length} 题，进张 ${items} 项，待检查 ${Object.keys(flags).length} 题`)
  for (const [no, w] of Object.entries(flags).slice(0, 40)) console.log(no, w.slice(0, 3).join('；'))
}
