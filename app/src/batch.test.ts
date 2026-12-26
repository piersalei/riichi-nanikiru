/// <reference types="node" />
import { describe, it, expect } from 'vitest'
import { existsSync } from 'node:fs'
import { allTiles, loadBooks, sectionOf, type Scan, type Seg } from './book'
import { fromKind, sameKind, toCounts } from './engine/tiles'
import { shanten } from './engine/shanten'
import { grade } from './study/session'
import { analyze } from './engine/ukeire'

const batch: Record<string, number> = { '365': 365, hajime: 126, yaku: 211, gundo: 84, jissen: 48, muteki: 30, muhai: 29, tesuji: 150, hitome: 51, agari: 117, chin: 87, two: 65, naki: 80, majin: 45, digital: 74, weak: 147, menzen: 100, call: 52 }
const scans = (s: Scan) => {
  for (let i = s.page; i <= (s.end ?? s.page); i++) {
    const path = 'public/reader/' + s.book + '/' + i + '.webp'
    expect(existsSync(path), path).toBe(true)
  }
}
const tiles = (s: Seg[]) => s.flatMap(x => 'tile' in x ? [x.tile] : 'hand' in x ? x.hand : []).sort()
describe('expanded bookshelf', async () => {
  const books = await loadBooks()
  it('loads only books as shelf entries', () => {
    expect(books.every(b => b.id && b.title && b.problems.length)).toBe(true)
    expect(new Set(books.map(b => b.id)).size).toBe(books.length)
  })
  for (const [id, n] of Object.entries(batch)) it(id + ' has reachable answers, explanations and scans', () => {
    const b = books.find(b => b.id === id)
    if (!b || b.kind === 'push') throw Error(id)
    expect(b.problems.length).toBe(n)
    if (b.kind === 'course') {
      const blocks = b.lessons.flatMap(l => l.zh)
      expect(blocks.flatMap(x => 'q' in x ? [x.q] : []).sort((a,b) => a-b)).toEqual(b.problems.map(p => p.no))
      for (const x of blocks) if ('scan' in x) scans(x.scan)
    }
    b.problems.forEach((p,i) => {
      const at = id + ' #' + p.no
      expect(p.no).toBe(i+1)
      if (b.kind === 'course') {
        const l = b.lessons.find(l => l.no === p.lesson)!
        expect(sectionOf(l.zh,p.no).length, at).toBeGreaterThan(0)
      } else if (id === 'agari') {
        scans(p.answerScan!)
        expect(p.zh!.length, at).toBeGreaterThan(3)
        expect(p.answerScan!.page).toBe(p.no)
        for (const t of p.alt ?? []) expect(allTiles(p)).toContain(t)
      } else expect(tiles(p.zh!), at).toEqual(tiles(p.explanation))
      if (p.scan) scans(p.scan)
      const hand = allTiles(p), physical = [...hand,...p.melds.flat()]
      expect(physical.every(t => /^([0-9][mps]|[1-7]z)$/.test(t)), at).toBe(true)
      expect(Math.max(...toCounts(physical)), at).toBeLessThanOrEqual(4)
      if (p.choices) {
        expect(p.choices[p.pick!], at).toBeTruthy()
        expect(p.prompt?.length, at).toBeGreaterThan(0)
      } else if (p.open) expect(p.say?.length, at).toBeGreaterThan(0)
      else if (p.ask) {
        const waits = Array.from({length:34},(_,j) => fromKind(j)).filter(t =>
          hand.filter(x => sameKind(t,x)).length < 4 && shanten(toCounts([...hand,t]), (13-hand.length)/3) === -1)
        expect(p.tiles!.slice().sort(),at).toEqual(waits.sort())
      } else {
        expect(hand.length + p.melds.length*3,at).toBe(14)
        expect(p.tag === '出' ? p.hand : hand,at).toContain(p.answer)
        if (p.action === 'kan') expect(physical.filter(t => sameKind(t,p.answer)).length,at).toBe(4)
      }
    })
  })
  it('keeps alternate solutions, red fives and the original wait counts', () => {
    const book = books.find(b => b.id === 'agari')
    if (!book || book.kind) throw Error('agari')
    const ps = book.problems
    expect(ps.filter(p => p.alt).map(p => p.no)).toEqual([21,117])
    expect(grade(ps[20],'8m')).toBe('right-alt')
    expect(grade(ps[116],'8s')).toBe('right-alt')
    expect(allTiles(ps[13])).toContain('0m')
    expect(allTiles(ps[42])).toContain('0p')
    expect(allTiles(ps[46])).toContain('0s')
    for (const [no, total] of [[1,8], [21,11], [47,22], [117,12]]) {
      const p = ps[no-1]
      const best = analyze(allTiles(p),[]).find(o => o.discard === p.answer)!
      expect(best.total).toBe(total)
      expect(tiles(p.zh!)).toEqual([p.answer,...best.tiles.map(t => t.tile)].sort())
    }
  })
  it('preserves the decision and the solution page for each illustrated exercise', () => {
    for (const id of ['tesuji','hitome']) {
      const b = books.find(b => b.id === id)
      if (b?.kind !== 'course') throw Error(id)
      expect(b.lessons.length).toBe(id === 'tesuji' ? 50 : 51)
      for (const p of b.problems) {
        const section = sectionOf(b.lessons[p.lesson!-1].zh,p.no)
        const images = section.flatMap(x => 'scan' in x ? [x.scan] : [])
        expect(images).toHaveLength(1)
        const scan = images[0]
        expect(scan.book).toBe(id)
        expect(p.scan!.page).not.toBe(scan.page)
        expect(scan.end! - scan.page).toBe(id === 'hitome' && p.no <= 44 ? 2 : 0)
        expect(p.hand.length + p.melds.length*3 + Number(!!p.draw)).toBe(id === 'hitome' && p.no >= 50 ? 13 : 14)
        if (p.choices && p.draw) expect(p.tag).toBe('出')
      }
      if (id === 'tesuji') {
        const call = b.problems[63]
        expect(call.choices![call.pick!]).toBe('吃三四赤五万，打二万')
        expect(call.hand).toContain('0m')
        expect(grade(b.problems[103],'5m',true)).toBe('right')
      } else {
        expect(b.problems.slice(44).every(p => p.scan?.expanded)).toBe(true)
        expect(b.problems[50].melds).toEqual([['5m','4m','6m']])
      }
    }
  })
  it('pairs each third-batch question with a separate solution and the right chapter', () => {
    for (const [id, sizes] of Object.entries({
      chin: [12,12,10,15,10,10,10,8], two: [3,10,19,8,18,7], naki: [21,20,19,20],
    })) {
      const book = books.find(b => b.id === id)
      if (book?.kind !== 'course') throw Error(id)
      expect(book.chapters.map((_,c) => book.lessons.filter(l => l.chapter === c).length)).toEqual(sizes)
      for (const p of book.problems) {
        expect(p.lesson).toBe(p.no)
        expect(p.scan).toMatchObject({ book: id, page: 1000+p.no })
        const [q, note, ...rest] = book.lessons[p.no-1].zh
        expect(q).toEqual({ q: p.no })
        expect(rest.at(-1)).toMatchObject({ scan: { book: id, page: p.no } })
        if (id !== 'chin' || p.no > 79) {
          expect(new Set(p.choices).size).toBe(2)
          expect('p' in note && JSON.stringify(note.p)).toContain(p.choices![p.pick!])
          if (id === 'chin') expect(p.tag).toBe('出')
        }
      }
    }
  })
  it('separates reading checks from the original exercises and solutions', () => {
    for (const [id, sizes, drills] of [
      ['majin', [15,10,20], [0,0,5]],
      ['digital', [18,23,14,14,5], [12,16,8,8,0]],
    ] as const) {
      const b = books.find(book => book.id === id)
      if (b?.kind !== 'course') throw Error(id)
      expect(b.chapters.map((_,c) => b.lessons.filter(l => l.chapter === c).length)).toEqual(sizes)
      expect(b.chapters.map((_,c) => b.lessons.filter(l => l.chapter === c && b.problems[l.no-1].scan).length)).toEqual(drills)
      for (const p of b.problems) {
        const l = b.lessons[p.no-1]
        expect(l.no).toBe(p.lesson)
        const [answer, ...extra] = sectionOf(l.zh,p.no)
        expect('p' in answer && JSON.stringify(answer.p)).toContain(p.choices![p.pick!])
        if (p.scan) {
          expect(l.zh[0]).toEqual({ q: p.no })
          expect(p.scan).toMatchObject({ book: id, page: 1000+p.no })
          expect(extra).toMatchObject([{ scan: { book: id, page: 2000+p.no } }])
        } else {
          expect(l.zh[2]).toEqual({ q: p.no })
          const reading = l.zh[1]
          expect('scan' in reading && reading.scan.end! > reading.scan.page).toBe(true)
          expect(JSON.stringify(p.prompt)).toContain('读后自测')
          expect(extra).toEqual([])
        }
      }
    }
  })
  it('keeps every drill of the attack and defence books beside its own question and solution page', () => {
    for (const [id, chapters, drills, reading] of [
      ['weak', [17, 16, 18, 19, 14], 147, 11], ['menzen', [21, 21, 21, 21, 21], 100, 5], ['call', [4, 9, 8, 5, 6, 20], 20, 32],
    ] as const) {
      const b = books.find(b => b.id === id)
      if (b?.kind !== 'course') throw Error(id)
      expect(b.chapters.map((_, c) => b.lessons.filter(l => l.chapter === c).length), id).toEqual(chapters)
      const printed = b.problems.filter(p => p.scan)
      expect(printed.map(p => p.scan!.page), id).toEqual(Array.from({ length: drills }, (_, i) => 1001 + i))
      for (const p of printed) {
        const [note, scan] = sectionOf(b.lessons[p.lesson! - 1].zh, p.no)
        expect(scan, id + ' #' + p.no).toMatchObject({ scan: { book: id, page: p.scan!.page + 1000 } })
        expect('p' in note && JSON.stringify(note.p), id + ' #' + p.no).toContain(p.choices ? p.choices[p.pick!] : '切')
      }
      const read = b.lessons.flatMap(l => l.zh).flatMap(x => 'scan' in x && x.scan.page < 1000 ? [x.scan] : [])
      expect(read.length, id).toBe(reading)
    }
  })
  it('agrees with the wait counts the drill book prints', () => {
    const ps = (books.find(b => b.id === 'weak') as { problems: Parameters<typeof allTiles>[0][] }).problems
    for (const [no, tile, kinds, total] of [[7, '3m', 3, 7], [9, '7m', 2, 7], [24, '4s', 13, 42], [24, '2s', 5, 18]] as const) {
      const o = analyze(allTiles(ps[no - 1]), []).find(o => o.discard === tile)!
      expect([o.tiles.length, o.total], '#' + no).toEqual([kinds, total])
    }
  })
  it('checks the precomputed flush waits and the corrected tie in exercise 73', () => {
    const book = books.find(b => b.id === 'chin')
    if (book?.kind !== 'course') throw Error('chin')
    for (const p of book.problems.slice(0,79)) {
      const hand = allTiles(p)
      expect(new Set(p.analysis!.map(o => o.discard))).toEqual(new Set(hand))
      hand.splice(hand.indexOf(p.answer),1)
      const waits = Array.from('123456789', n => n + p.answer[1]).filter(t =>
        hand.filter(x => t === x).length < 4 && shanten(toCounts([...hand,t]),0) === -1)
      const line = p.analysis!.find(o => o.discard === p.answer)!
      expect(line.shanten).toBe(0)
      expect(line.tiles.map(t => t.tile)).toEqual(waits)
      expect(line.total).toBe(waits.reduce((s,t) => s+4-hand.filter(x => x === t).length,0))
    }
    const tie = book.problems[72]
    expect(grade(tie,'7p')).toBe('right-alt')
    const lines = tie.analysis!.slice(0,2)
    expect(lines.map(o => [o.discard,o.total])).toEqual([['3p',13],['7p',13]])
    expect(lines[1].tiles).toContainEqual({tile:'3p',count:2})
    expect(book.problems[75].analysis!.find(o => o.discard === '3m')?.total).toBe(12)
  })
  it('translates the original pages, without kana or broken tiles', () => {
    // Pages that hold only a photo, a hand or a board have nothing to translate.
    const least: Record<string, number> = { jissen: 150, muteki: 158, muhai: 151, tesuji: 295, hitome: 180, agari: 117, chin: 87, two: 129, naki: 160, majin: 180, digital: 218, weak: 332, menzen: 205, call: 218 }
    for (const [id, n] of Object.entries(least)) {
      const b = books.find(b => b.id === id)
      if (!b || b.kind === 'push') throw Error(id)
      const all = [...(b.kind === 'course' ? b.lessons.flatMap(l => l.zh).flatMap(x => 'scan' in x ? [x.scan] : []) : []),
        ...b.problems.flatMap(p => [p.scan, p.answerScan].filter(s => !!s))]
      const pages = new Map(all.flatMap(s => Object.entries(s.translation ?? {}).map(([p, t]) => {
        expect(+p >= s.page && +p <= (s.end ?? s.page), id + ' ' + p).toBe(true)
        return [p, t] as const
      })))
      expect(pages.size, id).toBeGreaterThanOrEqual(n)
      for (const [p, t] of pages) {
        const words = t.flat().map(s => 'text' in s ? s.text : '').join('')
        expect(words, id + ' ' + p).not.toMatch(/[ぁ-ゖァ-ヺ[\]]|\b\d[mps]\b/)
        for (const x of tiles(t.flat())) expect(x, id + ' ' + p).toMatch(/^([0-9][mps]|[1-7]z)$/)
      }
    }
  })
  it('reproduces the two widest discards in 365 #85', () => {
    const p = books.find(b => b.id === '365')!.problems[84]
    expect(analyze(p.hand,[]).slice(0,3).map(o => [o.discard,o.total])).toEqual([['5s',20],['8s',20],['6m',19]])
  })
})
