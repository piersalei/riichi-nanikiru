import { useState } from 'react'
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { loadBooks, type Block, type CourseBook, type Problem, type ProblemBook } from '../book'
import { parseHand } from '../engine/tiles'
import { startSession } from '../study/session'
import { today } from '../study/srs'
import { emptyProgress, loadProgress, saveProgress, type Progress } from '../study/store'
import { Desktop } from './Desktop'
import { Drill } from './Drill'
import { useKeys } from './keys'
import { nameOf, partsOf } from './split'
import { Reading } from './Reading'

afterEach(cleanup)
beforeEach(() => { localStorage.clear(); history.replaceState(null, '') })

const P = (over: Partial<Problem>): Problem => ({ no: 1, lesson: 1, round: '', seat: '', turn: 0, dora: [], hand: [], draw: '', melds: [], answer: '', action: 'discard', accepts: [], explanation: [], ...over })
const choice = (over: Partial<Problem> = {}) => P({ choices: ['押', '弃'], pick: 1, prompt: [[{ text: '怎么办？' }]], ...over })
const cut = (over: Partial<Problem> = {}) => P({ hand: parseHand('123456789m12p11s'), draw: '9p', answer: '9p', explanation: [{ text: '书里的讲解' }], ...over })
const page = (n: number) => ({ [n]: [[{ text: `第${n}页译文` }]] })
const read: Block = { scan: { book: 'c', page: 30, end: 32, caption: '原书', translation: { ...page(30), ...page(31), ...page(32) } } }
const solution: Block = { scan: { book: 'c', page: 7, caption: '解答', translation: page(7) } }
const course = (zh: Block[], problems: Problem[]): CourseBook => ({ id: 'c', title: '课', lang: 'zh', kind: 'course', chapters: ['基础'], lessons: [{ no: 1, chapter: 0, title: '01　里筋', zh }], problems })

const click = (name: string | RegExp) => fireEvent.click(screen.getByRole('button', { name }))
const key = (k: string) => fireEvent.keyDown(document.activeElement ?? document.body, { key: k })
const image = () => screen.getByRole('img', { name: /原书|题图|解答|原页/ }).getAttribute('src')
const picks = () => within(screen.getByRole('group', { name: '手牌' })).getAllByRole('button')

function Keyed({ children }: { children: React.ReactNode }) { useKeys(); return children }
const openLesson = (zh: Block[], problems: Problem[] = [], progress = emptyProgress('c')) => {
  const save = vi.fn(), finish = vi.fn(), book = course(zh, problems)
  render(<Keyed><Reading book={book} lesson={book.lessons[0]} last={false} progress={progress} onProgress={save} onFinish={finish} /></Keyed>)
  return { save, finish }
}

describe('splitting a lesson', () => {
  const p: Block = { p: [{ text: '要点' }] }
  it('starts a new part at each question and after each run of pages', () => {
    expect(partsOf([p, read, { q: 1 }, p])).toEqual([{ text: [p], scan: (read as { scan: object }).scan }, { q: 1, text: [p] }])
    expect(partsOf([{ q: 1 }, p, solution, { q: 2 }, p, solution]).map((x) => [x.q, x.text.length, !!x.scan])).toEqual([[1, 1, true], [2, 1, true]])
  })
  it('keeps every block of every illustrated book exactly once', async () => {
    let lessons = 0
    for (const b of await loadBooks()) if (b.kind === 'course' && b.lessons.some((l) => l.zh.some((x) => 'scan' in x))) for (const l of b.lessons) {
      const parts = partsOf(l.zh)
      expect(parts.reduce((n, x) => n + x.text.length + (x.scan ? 1 : 0) + (x.q ? 1 : 0), 0), `${b.id} ${l.no}`).toBe(l.zh.length)
      expect(parts.every((x) => x.scan || x.q), `${b.id} ${l.no}`).toBe(true)
      lessons++
    }
    expect(lessons).toBe(530)
  })
  it('takes the printed number out of a title', () => {
    const l = { no: 9, chapter: 0, zh: [] }
    expect(nameOf({ ...l, title: '06　里筋要看切牌时机' })).toEqual({ mark: '06', name: '里筋要看切牌时机' })
    expect(nameOf({ ...l, title: '章末练习 2 · 字牌' })).toEqual({ mark: '练', name: '2 · 字牌' })
    expect(nameOf({ ...l, title: '平和' })).toEqual({ mark: '9', name: '平和' })
  })
})

describe('reading original pages', () => {
  it('turns the page and its translation together, and finishes only from the last page', () => {
    const { save, finish } = openLesson([{ p: [{ text: '导读' }] }, read])
    expect(image()).toBe('/reader/c/30.webp')
    expect(screen.getByText('导读')).toBeTruthy()
    key('ArrowRight')
    expect(image()).toBe('/reader/c/31.webp')
    expect(screen.getByText('第31页译文')).toBeTruthy()
    expect(screen.queryByText('第30页译文')).toBeNull()
    expect(screen.queryByText('导读')).toBeNull()
    expect(screen.queryByRole('button', { name: /学完本节/ })).toBeNull()
    click('32')
    key('ArrowRight')
    key('ArrowRight')
    expect(image()).toBe('/reader/c/32.webp')
    expect(save).not.toHaveBeenCalled()
    key('Enter')
    expect(save.mock.calls[0][0].read).toEqual([1])
    expect(finish).toHaveBeenCalledTimes(1)
  })
  it('keeps the pages at hand during the question that follows them', () => {
    const { save } = openLesson([read, { q: 1 }, { p: [{ text: '自测要点' }] }], [choice()])
    click('32')
    key('Enter')
    expect(screen.getByText('怎么办？')).toBeTruthy()
    expect(image()).toBe('/reader/c/30.webp')
    key('ArrowRight')
    expect(image()).toBe('/reader/c/31.webp')
    expect(screen.getByText('怎么办？')).toBeTruthy()
    key('2')
    key('Enter')
    expect(save.mock.calls[0][0].cards[1].step).toBe(1)
    expect(screen.getByText('自测要点')).toBeTruthy()
    click('读原页')
    expect(image()).toBe('/reader/c/32.webp')
    click('做题')
    expect(screen.getByText('正确')).toBeTruthy()
  })
})

describe('a question with its picture', () => {
  const zh: Block[] = [{ q: 1 }, { p: [{ text: '要点在此' }] }, solution]
  const shown = { scan: { book: 'c', page: 1007, translation: page(1007) } }
  it('hides the solution until it is answered, then swaps the picture', () => {
    const { save } = openLesson(zh, [choice(shown)])
    expect(image()).toBe('/reader/c/1007.webp')
    expect(screen.queryByText('要点在此')).toBeNull()
    expect(screen.queryByRole('button', { name: '原书解答' })).toBeNull()
    click('押')
    expect(save).not.toHaveBeenCalled()
    click('确认选择')
    expect(save.mock.calls[0][0].cards[1].wrong).toBe(1)
    expect(image()).toBe('/reader/c/7.webp')
    expect(screen.getByText('要点在此')).toBeTruthy()
    expect(screen.getByText('第7页译文')).toBeTruthy()
    click('题图')
    expect(image()).toBe('/reader/c/1007.webp')
    expect(screen.getByText('第1007页译文')).toBeTruthy()
    expect(screen.getByText('要点在此')).toBeTruthy()
  })
  it('can be skipped without recording anything', () => {
    const { save } = openLesson(zh, [choice(shown)])
    click('不做题，直接看讲解')
    expect(image()).toBe('/reader/c/7.webp')
    expect(save).not.toHaveBeenCalled()
  })
  it('turns pages with the arrow keys once the question is skipped', () => {
    openLesson([{ q: 1 }, read], [cut(shown)])
    click('不做题，直接看讲解')
    key('ArrowRight')
    expect(image()).toBe('/reader/c/31.webp')
    key('ArrowLeft')
    expect(picks().some((b) => b.getAttribute('aria-pressed') === 'true')).toBe(false)
  })
  it('confirms with Enter after picking a tile by mouse, instead of undoing the pick', () => {
    const { save } = openLesson(zh, [cut(shown)])
    const last = picks()[13]
    last.focus()
    fireEvent.click(last, { detail: 1 })
    key('Enter')
    expect(save.mock.calls[0][0].cards[1].step).toBe(1)
  })
  it('moves along the hand with the arrow keys and never past either end', () => {
    openLesson(zh, [cut(shown)])
    const on = () => picks().findIndex((b) => b.getAttribute('aria-pressed') === 'true')
    key('ArrowRight'); expect(on()).toBe(0)
    key('ArrowLeft'); expect(on()).toBe(0)
    key('ArrowRight'); expect(on()).toBe(1)
    key('ArrowLeft'); key('ArrowLeft'); expect(on()).toBe(0)
  })
})

describe('daily practice', () => {
  const book: ProblemBook = { id: 'b', title: '题库', lang: 'zh', problems: [cut(), cut({ no: 2, answer: '1m', explanation: [{ text: '第二题讲解' }] })] }
  const Host = ({ save }: { save: (p: Progress) => void }) => {
    const [p, set] = useState(startSession(book, emptyProgress('b'), today(), 5))
    return <Keyed><Drill book={book} progress={p} metric="pt" onProgress={(x) => { set(x); save(x) }} onLesson={() => {}} onHome={() => {}} /></Keyed>
  }
  it('brings a missed problem back and ends when all are right', () => {
    const save = vi.fn()
    render(<Host save={save} />)
    fireEvent.click(picks()[0]); key('Enter')
    expect(screen.getByText('再想想')).toBeTruthy()
    expect(screen.getByText('书里的讲解')).toBeTruthy()
    key('Enter')
    fireEvent.click(picks()[0]); key('Enter')
    expect(screen.getByText('正确')).toBeTruthy()
    key('Enter')
    fireEvent.click(picks()[13]); key('Enter'); key('Enter')
    expect(screen.getByRole('heading', { name: '今天的练习完成了' })).toBeTruthy()
    expect(save).toHaveBeenCalledTimes(3)
  })
  it('does not grade another problem when a second tab has already moved the queue', () => {
    const save = vi.fn(), p = startSession(book, emptyProgress('b'), today(), 5)
    const ui = (x: Progress) => <Drill book={book} progress={x} metric="pt" onProgress={save} onLesson={() => {}} onHome={() => {}} />
    const { rerender } = render(ui(p))
    rerender(ui({ ...p, session: { ...p.session!, queue: [2] } }))
    fireEvent.click(picks()[13])
    click('确定切 9筒')
    expect(save).not.toHaveBeenCalled()
  })
})

describe('the whole window', () => {
  const start = async () => { render(<Desktop />); await screen.findByRole('heading', { name: '入门与手役' }) }
  it('opens a course at its first unread lesson', async () => {
    saveProgress({ ...emptyProgress('digital'), read: [1, 2] })
    await start()
    click(/^数字化读牌/)
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('组合与统计危险度')
    expect(screen.getByRole('button', { current: 'page' }).textContent).toContain('03')
  })
  it('opens a problem book at today’s practice and shows a listed problem without recording it', async () => {
    await start()
    click(/^何切300/)
    expect(loadProgress('300').session?.queue).toHaveLength(20)
    click('57')
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('第 57 题')
    fireEvent.click(picks()[0]); key('Enter')
    expect(loadProgress('300').cards).toEqual({})
  })
  it('takes over progress saved by another tab', async () => {
    await start()
    click(/^数字化读牌/)
    saveProgress({ ...emptyProgress('digital'), read: [1, 2, 3] })
    act(() => { dispatchEvent(new StorageEvent('storage', { key: 'qiepai:digital' })) })
    expect(screen.getByText('学完 3 / 74 节')).toBeTruthy()
  })
  it('keeps text lessons and settings usable', async () => {
    await start()
    click(/^牌効率/)
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('5块理论（1）')
    click('设置')
    expect(screen.getByText('每天新题')).toBeTruthy()
    click(/全部书/)
    expect(screen.getByRole('heading', { name: '读牌专题' })).toBeTruthy()
  })
})
