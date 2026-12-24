import { kanName, type Problem } from '../book'
import { sameKind, tileName } from '../engine/tiles.ts'
import type { Option } from '../engine/ukeire.ts'

export const shantenName = (n: number) => (n < 0 ? '和了' : n === 0 ? '听牌' : `${n} 向听`)

/** Plain-Chinese comparison written from the computed numbers only. */
export function summarize(p: Problem, choice: string, opts: Option[]): string[] {
  const find = (t: string) => opts.find((o) => sameKind(o.discard, t))!
  const best = opts[0], ans = find(p.answer), mine = find(choice)
  const out: string[] = []
  if (p.action === 'kan') return [`这题选择${kanName(p, p.answer)}${tileName(p.answer)}，下面是普通切牌的进张对比，供参考。`]
  const an = tileName(p.answer)
  if (ans.shanten > best.shanten) out.push(`打${an}后是${shantenName(ans.shanten)}，比最快的打法慢一步。这题看的不只是进张，要看讲解里的理由。`)
  else if (ans.total === best.total) out.push(`打${an}后${shantenName(ans.shanten)}，进张 ${ans.total} 枚，是${opts.filter((o) => o.shanten === best.shanten && o.total === best.total).length > 1 ? '并列' : ''}最多的打法。`)
  else out.push(`打${an}进张 ${ans.total} 枚，比打${tileName(best.discard)}少 ${best.total - ans.total} 枚。这题看的不只是进张，要看讲解里的理由。`)
  if (!sameKind(choice, p.answer)) {
    if (mine.shanten > ans.shanten) out.push(`你打的${tileName(choice)}会退到${shantenName(mine.shanten)}。`)
    else if (mine.shanten < ans.shanten) out.push(`你打的${tileName(choice)}更快，进张 ${mine.total} 枚。`)
    else {
      const lost = ans.tiles.filter((t) => !mine.tiles.some((m) => m.tile === t.tile)).map((t) => tileName(t.tile))
      const d = ans.total - mine.total
      out.push(`你打的${tileName(choice)}进张 ${mine.total} 枚，${d > 0 ? `少 ${d} 枚` : d < 0 ? `多 ${-d} 枚` : '枚数相同'}${lost.length ? `，进不了${lost.join('、')}` : ''}。`)
    }
  }
  return out
}
