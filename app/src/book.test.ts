import { describe, expect, it } from 'vitest'
import { parseTranslation } from '../../tools/translate'
import { loadBooks, sectionOf, type Block, type CourseBook, type PushBook, type Seg } from './book'
import { toCounts } from './engine/tiles'
import { shanten } from './engine/shanten'

const src: Seg[] = [{ tile: '1s' }, { text: 'と' }, { hand: ['2p', '3p'] }, { text: 'は16枚' }]

describe('translation', () => {
  it('turns tile names and {A} marks back into tiles and hands', () => {
    expect(parseTranslation('{A}和1s是16枚⏎好', src)).toEqual({
      segs: [{ hand: ['2p', '3p'] }, { text: '和' }, { tile: '1s' }, { text: '是16枚\n好' }], problems: [],
    })
  })
  it('reports a lost tile, a changed number and an unknown hand', () => {
    expect(parseTranslation('{A}是16枚', src).problems).toHaveLength(1)
    expect(parseTranslation('{A}和1s是15枚', src).problems).toHaveLength(1)
    expect(parseTranslation('{A}{B}和1s是16枚', src).problems).toHaveLength(1)
  })
  it('covers every problem of a Japanese book', async () => {
    const ja = (await loadBooks()).filter((b) => b.lang === 'ja' && !b.kind)
    expect(ja.length).toBeGreaterThan(0)
    const text = (s: Seg[]) => s.map((x) => ('text' in x ? x.text : '')).join('')
    for (const b of ja) if (!b.kind) for (const p of b.problems) expect(text(p.zh ?? []).length, `${b.id} 第 ${p.no} 题`).toBeGreaterThan(10)
  })
})

describe('course book', async () => {
  const book = (await loadBooks()).find((b) => b.kind === 'course') as CourseBook
  it('places every example in exactly one lesson, with an explanation in both languages', () => {
    const qs = book.lessons.flatMap((l) => l.zh.flatMap((b) => ('q' in b ? [b.q] : [])))
    expect([...qs].sort((a, b) => a - b)).toEqual(book.problems.map((p) => p.no))
    for (const p of book.problems) {
      const l = book.lessons.find((x) => x.no === p.lesson)!
      expect(l.zh.some((b) => 'q' in b && b.q === p.no), p.label).toBe(true)
      if (l.ja) for (const blocks of [l.zh, l.ja.blocks]) expect(sectionOf(blocks, p.no).length, p.label).toBeGreaterThan(0)
    }
  })
  it('takes the text after a run of examples as the explanation of each of them', () => {
    const b: Block[] = [{ p: [{ text: '前' }] }, { q: 1 }, { q: 2 }, { p: [{ text: '后' }] }, { q: 3 }]
    expect([sectionOf(b, 1), sectionOf(b, 2), sectionOf(b, 3)]).toEqual([[b[3]], [b[3]], []])
  })
})

describe('push book', async () => {
  const book = (await loadBooks()).find((b) => b.kind === 'push') as PushBook
  it('holds legal hands at the shanten its type says', () => {
    for (const p of book.problems) {
      const c = toCounts(p.hand), n = p.type === 3 ? 13 : 14
      expect(p.hand.length, String(p.no)).toBe(n)
      expect(Math.max(...c)).toBeLessThanOrEqual(4)
      expect(p.hand, String(p.no)).toContain(p.tile)
      for (const r of p.res) expect(Math.abs(r.slice(0, 6).reduce((a, b) => a + b, 0) - 100)).toBeLessThan(0.5)
    }
  })
  it('is tenpai after the pushed tile, or one away for the one-shanten types', () => {
    for (const p of book.problems.slice(0, 1500)) {
      const c = toCounts(p.hand)
      if (p.type !== 3) c[toCounts([p.tile]).indexOf(1)]--
      expect(shanten(c, 0), String(p.no)).toBe(p.type < 2 ? 0 : 1)
    }
  })
})
