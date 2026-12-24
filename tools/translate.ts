// Reads books/<id>.zh.txt: one line per problem, "#12 译文". Tiles are written as 5m, hands of the
// original as {A}, {B}… in order of appearance, line breaks as ⏎.
import type { Seg } from '../app/src/book.ts'

const TILE = /[0-9][mps]|[1-7]z/g
const COUNT = /\d+(?=枚|種|种|点|分|番|ハン|巡|第|％|%|符|倍)/g

export function readTranslations(text: string): Map<number, string> {
  return new Map([...text.matchAll(/^#(\d+) (.+)$/gm)].map((m) => [Number(m[1]), m[2]]))
}

const same = (a: string[], b: string[]) => [...a].sort().join() === [...b].sort().join()
const prose = (segs: Seg[]) => segs.map((s) => ('text' in s ? s.text : '·')).join('')

/** Turns a translated line into segments, and lists anything that does not match the original. */
export function parseTranslation(line: string, original: Seg[]): { segs: Seg[]; problems: string[] } {
  const hands = original.flatMap((s) => ('hand' in s ? [s.hand] : []))
  const problems: string[] = []
  const used: string[] = []
  const segs: Seg[] = []
  for (const part of line.replaceAll('⏎', '\n').split(/(\{[A-Z]\}|[0-9][mps]|[1-7]z)/)) {
    if (!part) continue
    if (/^\{[A-Z]\}$/.test(part)) {
      const hand = hands[part.charCodeAt(1) - 65]
      used.push(part[1])
      if (hand) segs.push({ hand })
    } else if (part.match(TILE)?.[0] === part) segs.push({ tile: part })
    else segs.push({ text: part })
  }
  const tiles = (x: Seg[]) => x.flatMap((s) => ('tile' in s ? [s.tile] : []))
  if (!same(used, hands.map((_, i) => String.fromCharCode(65 + i)))) problems.push('译文的牌型和原文不一致')
  if (!same(tiles(segs), tiles(original))) problems.push('译文的牌和原文不一致')
  if (!same(prose(segs).match(COUNT) ?? [], prose(original).match(COUNT) ?? [])) problems.push('译文的数字和原文不一致')
  return { segs, problems }
}
