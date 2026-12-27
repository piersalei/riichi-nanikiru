import { beforeEach, describe, expect, it } from 'vitest'
import type { Book, Problem, Push } from '../book'
import { addDays, review, type Card } from './srs'
import { gradePush, siblings } from './push'
import { answer, buildQueue, grade, learn, markRead, startSession } from './session'
import { applySyncSnapshot, emptyProgress, exportProgress, importProgress, loadProgress, parseSnapshot, saveProgress, toggleStar } from './store'

const T = '2026-12-22'
const P = (no: number, extra: Partial<Problem> = {}): Problem => ({
  no, round: '东1局', seat: '东', turn: 6, dora: ['1m'], hand: [], draw: '9s', melds: [], answer: '5p', action: 'discard', accepts: [], explanation: [], ...extra,
})
const book: Book = { id: 'b', title: 'b', lang: 'zh', problems: Array.from({ length: 50 }, (_, i) => P(i + 1)) }

describe('srs', () => {
  it('steps through 1, 3, 7, 14, 30, 60 days and stays at 60', () => {
    let c: Card | undefined, day = T
    const gaps: number[] = []
    for (let i = 0; i < 7; i++) {
      c = review(c, true, day)
      gaps.push((Date.parse(c.due) - Date.parse(day)) / 864e5)
      day = c.due
    }
    expect(gaps).toEqual([1, 3, 7, 14, 30, 60, 60])
  })
  it('a wrong answer stays due today and restarts at one day', () => {
    let c = review(review(undefined, true, T), true, T)
    c = review(c, false, T)
    expect(c).toMatchObject({ due: T, step: 0, wrong: 1 })
    expect(review(c, true, T).due).toBe(addDays(T, 1))
  })
  it('crosses month and year ends', () => expect(addDays('2026-12-31', 1)).toBe('2027-01-01'))
})

describe('grade', () => {
  it('separates exact, red-five and wrong picks', () => {
    expect(grade(P(1), '5p')).toBe('right')
    expect(grade(P(1), '0p')).toBe('right-red')
    expect(grade(P(1), '5s')).toBe('wrong')
  })
  it('needs the kan choice when the answer is a kan', () => {
    const k = P(1, { answer: '3m', action: 'kan' })
    expect(grade(k, '3m')).toBe('wrong')
    expect(grade(k, '3m', true)).toBe('right')
    expect(grade(P(1), '5p', true)).toBe('wrong')
  })
})

describe('session', () => {
  it('puts due reviews first, then new problems up to the daily limit', () => {
    const p = emptyProgress('b')
    p.cards[7] = { due: T, step: 1, seen: 1, wrong: 0 }
    p.cards[8] = { due: addDays(T, 2), step: 1, seen: 1, wrong: 0 }
    expect(buildQueue(book, p, T, 3)).toEqual([7, 1, 2, 3])
  })
  it('brings a wrong problem back a few places later', () => {
    let p = startSession(book, emptyProgress('b'), T, 6)
    p = answer(p, false, T)
    expect(p.session!.queue).toEqual([2, 3, 4, 5, 1, 6])
    expect(p.session!.done).toBe(0)
    p = answer(p, true, T)
    expect(p.session).toMatchObject({ queue: [3, 4, 5, 1, 6], done: 1, total: 6 })
  })
  it('does not hand out extra new problems on the same day or when the clock goes back', () => {
    let p = startSession(book, emptyProgress('b'), T, 2)
    p = answer(answer(p, true, T), true, T)
    expect(p.session!.queue).toEqual([])
    expect(buildQueue(book, p, T, 2)).toEqual([])
    expect(buildQueue(book, p, addDays(T, -3), 2)).toEqual([])
    expect(buildQueue(book, p, addDays(T, 1), 2)).toEqual([1, 2, 3, 4])
  })
  it('resumes an unfinished session today and rebuilds it the next day', () => {
    let p = answer(startSession(book, emptyProgress('b'), T, 5), true, T)
    expect(startSession(book, p, T, 5).session!.queue).toEqual([2, 3, 4, 5])
    p = startSession(book, p, addDays(T, 1), 5)
    expect(p.session).toMatchObject({ queue: [1, 2, 3, 4, 5, 6], done: 0 })
  })
})

describe('store', () => {
  beforeEach(() => localStorage.clear())
  it('round-trips progress per book', () => {
    saveProgress(answer(startSession(book, emptyProgress('b'), T, 5), true, T))
    expect(loadProgress('b').session!.done).toBe(1)
    expect(loadProgress('other').cards).toEqual({})
  })
  it('exports and imports', () => {
    saveProgress(answer(startSession(book, emptyProgress('b'), T, 5), true, T))
    const text = exportProgress(['b'])
    localStorage.clear()
    importProgress(text, ['b'])
    expect(loadProgress('b').cards[1].step).toBe(1)
  })
  it.each(['not json', '{}', '{"app":"qiepai","version":1,"books":{"zzz":{"cards":{}}}}', '{"app":"qiepai","version":1,"books":{"b":{"cards":{"1":{"due":5}}}}}'])(
    'rejects a bad file and keeps current progress: %s', (bad) => {
      saveProgress(answer(startSession(book, emptyProgress('b'), T, 5), true, T))
      const before = localStorage.getItem('qiepai:b')
      expect(() => importProgress(bad, ['b'])).toThrow(/没有导入/)
      expect(localStorage.getItem('qiepai:b')).toBe(before)
    })
  it('survives corrupted storage', () => {
    localStorage.setItem('qiepai:b', '{oops')
    expect(loadProgress('b').cards).toEqual({})
  })
  it('records review timestamps and monotonic starLog entries even within the same millisecond', () => {
    const c = review(undefined, true, T, 1000)
    expect(c.at).toBe(1000)
    let p = toggleStar(emptyProgress('b'), 5, 2000)
    expect(p.stars).toEqual([5])
    expect(p.starLog).toEqual({ 5: 2000 })
    p = toggleStar(p, 5, 2000)
    expect(p.stars).toEqual([])
    expect(p.starLog).toEqual({ 5: -2001 })
    p = toggleStar(p, 5, 2000)
    expect(p.stars).toEqual([5])
    expect(p.starLog).toEqual({ 5: 2002 })
    saveProgress(p)
    expect(loadProgress('b').starLog).toEqual({ 5: 2002 })
  })
  it('ignores unknown books only when parsing sync snapshots and keeps untouched local books', async () => {
    saveProgress({ ...emptyProgress('other'), read: [9] })
    const raw = { app: 'qiepai', version: 1, books: { b: { ...emptyProgress('b'), read: [1, 2] }, zzz: emptyProgress('zzz') } }
    expect(() => importProgress(JSON.stringify(raw), ['b'])).toThrow(/书架上没有「zzz」/)
    expect(parseSnapshot(raw, ['b'], { ignoreUnknown: true }).map((x) => x.book)).toEqual(['b'])
    const written = await applySyncSnapshot(raw, ['b'])
    expect(written).toBe(1)
    expect(loadProgress('b').read).toEqual([1, 2])
    expect(loadProgress('other').read).toEqual([9])
  })
})

describe('push or fold', () => {
  const push = (over: Partial<Push>): Push => ({ no: 1, type: 0, shape: 0, han: 1, danger: 0, rel: 0, extra: 0, sit: 0, turn: 5, hand: [], tile: '1m', dora: '1m', oya: 0, riichi: [], seen: [], call: '', res: [[0, 0, 0, 0, 0, 0, 500, 1, 2], [0, 0, 0, 0, 0, 0, -500, 0.9, 4]], ...over })
  it('grades by the chosen measure and accepts both sides of a near tie', () => {
    const p = push({})
    expect([gradePush(p, true, 'round'), gradePush(p, false, 'round')]).toEqual(['right', 'wrong'])
    expect([gradePush(p, true, 'pt'), gradePush(p, false, 'pt')]).toEqual(['wrong', 'right'])
    expect([gradePush(p, true, 'half'), gradePush(p, false, 'half')]).toEqual(['near', 'near'])
  })
  it('finds the same situation at other turns and values', () => {
    const all = [push({ no: 1 }), push({ no: 2, turn: 9 }), push({ no: 3, han: 3 }), push({ no: 4, turn: 7, sit: 2 })]
    const s = siblings(all)
    expect(s.turns(all[0]).map((p) => p.no)).toEqual([1, 2])
    expect(s.hans(all[0]).map((p) => p.no)).toEqual([1, 3])
  })
})

describe('course', () => {
  it('plans a review for a lesson example once, and keeps lessons read', () => {
    let p = learn(emptyProgress('pk'), 7, false, '2026-12-22')
    expect(p.cards[7]).toMatchObject({ due: '2026-12-22', wrong: 1 })
    p = learn(p, 7, true, '2026-12-23')
    expect(p.cards[7].step).toBe(0)
    p = markRead(markRead(p, 3), 3)
    saveProgress(p)
    expect(loadProgress('pk').read).toEqual([3])
  })
})
