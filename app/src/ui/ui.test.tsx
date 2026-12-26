import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { loadBooks, type Book, type CourseBook, type Problem, type PushBook } from '../book'
import { doraOf, parseHand } from '../engine/tiles'
import { analyze } from '../engine/ukeire'
import { startSession } from '../study/session'
import { today } from '../study/srs'
import { emptyProgress, loadSettings } from '../study/store'
import { summarize } from './analysis'
import { Home } from './Home'
import { Lesson, lessonName } from './Lesson'
import { Practice } from './Practice'
import { ScanReader } from './ScanReader'
import { Tile } from './Tile'

afterEach(cleanup)
const P = (over: Partial<Problem>): Problem => ({
  no: 1, round: '东1局', seat: '东', turn: 6, dora: ['9m'], hand: parseHand('123456789m12p11s'), draw: '9p', melds: [], answer: '9p', action: 'discard', accepts: [], explanation: [{ text: '示例' }], ...over,
})
const show = (p: Problem) => {
  const book: Book = { id: 'b', title: '测试', lang: 'zh', problems: [p] }
  const onProgress = vi.fn()
  render(<Practice book={book} progress={startSession(book, emptyProgress('b'), today(), 5)} onProgress={onProgress} onExit={() => {}} />)
  return onProgress
}
const picks = () => screen.getByRole('group', { name: '手牌' }).querySelectorAll('button')

describe('bookshelf', () => {
  it('shows introductory books first without changing the selected book', async () => {
    const books = await loadBooks()
    render(<Home books={books} book={books[0]} progress={emptyProgress('300')} settings={loadSettings()}
      onBook={vi.fn()} onStart={vi.fn()} onLesson={vi.fn()} onType={vi.fn()} onList={vi.fn()} onSettings={vi.fn()} />)
    expect(screen.getAllByRole('heading', { level: 3 }).map(h => h.textContent)).toEqual([
      '入门与手役', '何切与押引', '何切专项', '多井隆晴', '清一色与实战判断', '读牌专题', '攻防与鸣牌',
    ])
    const intro = screen.getByRole('group', { name: '入门与手役' })
    expect([...intro.querySelectorAll('b')].map(b => b.textContent)).toEqual(['麻将第一本书', '麻将手役大全', '牌効率'])
    expect(screen.getByRole('button', { pressed: true }).textContent).toContain('300')
  })
})

describe('tile', () => {
  it('has its own picture for every kind and red five, and a blank white dragon', () => {
    const all = parseHand('0123456789m0123456789p0123456789s1234567z')
    const art = all.map((t) => render(<Tile t={t} />).container.querySelector('image')?.getAttribute('href'))
    expect(all.filter((_, i) => !art[i])).toEqual(['5z'])
    expect(new Set(art).size).toBe(37)
  })
})

describe('practice', () => {
  it('enlarges only the tapped copy of two equal tiles, and lets the pick change', () => {
    show(P({}))
    const b = picks()
    fireEvent.click(b[11])
    expect([...b].filter((x) => x.getAttribute('aria-pressed') === 'true')).toEqual([b[11]])
    fireEvent.click(b[12])
    expect([...b].filter((x) => x.getAttribute('aria-pressed') === 'true')).toEqual([b[12]])
  })
  it('grades only after confirming', () => {
    const save = show(P({}))
    fireEvent.click(picks()[13])
    expect(save).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button', { name: '确定切 9筒' }))
    expect(save.mock.calls[0][0].cards[1].step).toBe(1)
    expect(screen.getByText('正确')).toBeTruthy()
    expect(screen.getByText('示例')).toBeTruthy()
  })
  it('shows the Chinese translation and keeps the original folded', () => {
    show(P({ explanation: [{ text: '日本語' }], zh: [{ text: '中文译文' }] }))
    fireEvent.click(picks()[13])
    fireEvent.click(screen.getByRole('button', { name: '确定切 9筒' }))
    expect(screen.getByText('中文译文').closest('details')).toBeNull()
    const original = screen.getByText('日本語').closest('details')!
    expect(original.open).toBe(false)
    expect(original.querySelector('summary')!.textContent).toBe('日文原文')
  })
  it('handles an open hand of 10 + 1 tiles', () => {
    const save = show(P({ hand: parseHand('123m456p1255s'), draw: '9m', melds: [['1z', '1z', '1z']], answer: '9m' }))
    expect(picks()).toHaveLength(11)
    expect(screen.getByText('副露')).toBeTruthy()
    fireEvent.click(picks()[10])
    fireEvent.click(screen.getByRole('button', { name: '确定切 9万' }))
    expect(save.mock.calls[0][0].cards[1].step).toBe(1)
  })
  it('offers a kan only for four of a kind', () => {
    const save = show(P({ hand: parseHand('333m678m678p1122s'), draw: '3m', answer: '3m', action: 'kan' }))
    fireEvent.click(picks()[4])
    expect(screen.queryByRole('button', { name: '暗杠' })).toBeNull()
    fireEvent.click(picks()[0])
    fireEvent.click(screen.getByRole('button', { name: '暗杠' }))
    fireEvent.click(screen.getByRole('button', { name: '确定暗杠 3万' }))
    expect(save.mock.calls[0][0].cards[1].step).toBe(1)
  })
})

describe('analysis', () => {
  it('says so when the answer is not the widest discard', () => {
    const p = P({ answer: '1s' })
    expect(summarize(p, '9p', analyze([...p.hand, p.draw], []))[0]).toContain('这题看的不只是进张')
  })
  it('turns indicators into dora', () => expect(['9m', '0p', '4z', '7z'].map(doraOf)).toEqual(['1m', '6p', '1z', '5z']))
})

describe('waiting tiles', () => {
  const ask = P({ hand: parseHand('123m456m789m1123p'), draw: '', answer: '', ask: 'wait', tiles: ['1p', '4p'] })
  it('is right only when every wait and nothing else is picked', () => {
    const save = show(ask)
    fireEvent.click(screen.getByRole('button', { name: '1筒' }))
    fireEvent.click(screen.getByRole('button', { name: '确定，选了 1 种' }))
    expect(save.mock.calls[0][0].cards[1].wrong).toBe(1)
    expect(screen.getByText(/漏了 4筒/)).toBeTruthy()
  })
})

describe('lesson', () => {
  const course: CourseBook = {
    id: 'c', title: '课', lang: 'ja', kind: 'course', chapters: ['块'],
    lessons: [{ no: 1, chapter: 0, title: '第一课', zh: [{ p: [{ text: '开头' }] }, { q: 1 }, { p: [{ text: '答案的讲解' }] }], ja: { title: '一', blocks: [{ q: 1 }, { p: [{ text: '原文' }] }] } }],
    problems: [P({ label: '主题 1 例题 A', lesson: 1, draw: '', hand: parseHand('123456789m12p11s9p') })],
  }
  const open = () => { const save = vi.fn(); render(<Lesson book={course} no={1} progress={emptyProgress('c')} onProgress={save} onExit={() => {}} onOpen={() => {}} />); return save }
  it('keeps late exercises numbered and hides the solution scan while inspecting the table', () => {
    const lesson = { no: 87, chapter: 0, title: '牌河', zh: [{ q: 1 }, { scan: { book: 'c', page: 1 } }] }
    expect(lessonName(lesson)).toBe('主题 87')
    expect(lessonName({ ...lesson, title: '学习笔记：复合形' })).toBe('学习笔记')
    const question = P({ dora: [], hand: [], draw: '', answer: '', choices: ['进攻','防守'], pick: 1, scan: { book: 'c', page: 1001 } })
    const save = vi.fn()
    render(<Lesson book={{ ...course, problems: [question], lessons: [lesson] }} no={87} progress={emptyProgress('c')} onProgress={save} onOpen={vi.fn()} onExit={vi.fn()} />)
    fireEvent.click(screen.getByText('放大'))
    expect(screen.getByRole('img').getAttribute('src')).toBe('/reader/c/1001.webp')
    expect(save).not.toHaveBeenCalled()
    fireEvent.click(screen.getByText('防守'))
    fireEvent.click(screen.getByText('确认选择'))
    expect(screen.getAllByRole('img').map(i => i.getAttribute('src'))).toEqual(['/reader/c/1001.webp','/reader/c/1.webp'])
    expect(save.mock.calls[0][0].cards[1].step).toBe(1)
  })
  it('hides the explanation until the example is answered', () => {
    const save = open()
    expect(screen.queryByText('答案的讲解')).toBeNull()
    fireEvent.click(picks()[13])
    fireEvent.click(screen.getByRole('button', { name: '确定切 9筒' }))
    expect(screen.getByText('答案的讲解')).toBeTruthy()
    expect(save.mock.calls[0][0].cards[1].step).toBe(1)
    fireEvent.click(screen.getByRole('button', { name: '学完了' }))
    expect(save.mock.calls[1][0].read).toEqual([1])
  })
  it('lets the reader skip an example without recording it', () => {
    const save = open()
    fireEvent.click(screen.getByRole('button', { name: '不做题，直接看讲解' }))
    expect(screen.getByText('答案的讲解')).toBeTruthy()
    expect(save).not.toHaveBeenCalled()
  })
})

describe('push or fold', () => {
  it('shows the simulated outcome after a choice and records it', () => {
    const book: PushBook = { id: 'x', title: '押引', lang: 'zh', kind: 'push', problems: [{ no: 1, type: 0, shape: 1, han: 2, danger: 1, rel: 0, extra: 0, sit: 0, turn: 8, hand: parseHand('123m456m789m1123p7s'), tile: '7s', dora: '1z', oya: 3, riichi: [[2, 6]], seen: [], call: '', res: [[40, 20, 20, 10, 10, 0, 1000, 3, 5], [0, 5, 40, 23, 0, 32, -1400, -3.6, -6]] }] }
    const save = vi.fn()
    render(<Practice book={book} progress={startSession(book, emptyProgress('x'), today(), 5)} onProgress={save} onExit={() => {}} />)
    fireEvent.click(screen.getByRole('button', { name: '弃和' }))
    expect(save.mock.calls[0][0].cards[1].wrong).toBe(1)
    expect(screen.getByText('答案：押')).toBeTruthy()
    expect(screen.getByText(/押的和牌率 40%，放铳率 20%/)).toBeTruthy()
  })
})

describe('new exercise formats', () => {
  it('keeps choice zero and grades the selected action', () => {
    const save = show(P({ choices: ['吃','不吃'], pick: 0, answer: '', tag: '出' }))
    fireEvent.click(screen.getByRole('button',{name:'吃'}))
    fireEvent.click(screen.getByRole('button',{name:'确认选择'}))
    expect(save.mock.calls[0][0].cards[1].step).toBe(1)
    expect(screen.queryByText('进张分析')).toBeNull()
  })
  it('waits for self assessment before updating review', () => {
    const save = show(P({ open:true, say:[{text:'7700点'}], answer:'' }))
    expect(screen.queryByText(/7700点/)).toBeNull()
    fireEvent.click(screen.getByRole('button',{name:'查看答案'}))
    expect(screen.getByText(/7700点/)).toBeTruthy()
    expect(save).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button',{name:'再练一次'}))
    expect(save.mock.calls[0][0].cards[1].wrong).toBe(1)
  })
  it('allows the fourth tile to upgrade an open triplet', () => {
    const save = show(P({ hand:parseHand('223579m7p7s33z'),melds:[parseHand('777z')],draw:'7z',answer:'7z',action:'kan' }))
    fireEvent.click(picks()[10])
    fireEvent.click(screen.getByRole('button',{name:'加杠'}))
    fireEvent.click(screen.getByRole('button',{name:'确定加杠 中'}))
    expect(save.mock.calls[0][0].cards[1].step).toBe(1)
  })
})

it('offers a jump to the translation only on pages that have one', () => {
  const jump = vi.fn()
  const old = Element.prototype.scrollIntoView
  Element.prototype.scrollIntoView = jump
  render(<ScanReader scan={{book:'two', page:4, end:5, translation:{4:[[{text:'先切筋牌。'}]]}}} />)
  fireEvent.click(screen.getByRole('button', { name: '译文 ↓' }))
  expect(jump.mock.contexts[0]).toBe(screen.getByText('先切筋牌。').closest('.page-text'))
  fireEvent.click(screen.getByRole('button', { name: '下一页' }))
  expect(screen.queryByRole('button', { name: '译文 ↓' })).toBeNull()
  Element.prototype.scrollIntoView = old
})
it('changes the original page and its translation together and resets zoom', () => {
  render(<ScanReader scan={{book:'muteki', page:12, end:13, translation:{13:[[{text:'下一页的译文'}]]}}} />)
  expect(screen.queryByText('下一页的译文')).toBeNull()
  fireEvent.click(screen.getByText('放大'))
  expect(screen.getByText('缩小')).toBeTruthy()
  fireEvent.click(screen.getByText('下一页'))
  expect(screen.getByRole('img').getAttribute('src')).toBe('/reader/muteki/13.webp')
  expect(screen.getByText('放大')).toBeTruthy()
  expect(screen.getByText('下一页的译文')).toBeTruthy()
})

describe('reading a multi-page explanation', () => {
  const makeCourse = (extra = false): CourseBook => ({
    kind: 'course', id: 'reader', title: '书', lang: 'zh', chapters: ['第一章'],
    lessons: [
      { no: 1, chapter: 0, title: '课文', zh: [
        { q: 1 }, { scan: { book: 'reader', page: 12, end: 14 } },
        ...(extra ? [{ q: 2 }, { scan: { book: 'reader', page: 16, caption: '练习解答' } }] : []),
      ] },
      { no: 2, chapter: 0, title: '下节课', zh: [] },
    ],
    problems: [1, 2].map(no => P({ no, label: '练习' + no, choices: ['吃', '不吃'], pick: 0, lesson: 1, answer: '' })),
  })
  const openLesson = (extra = false) => {
    const save = vi.fn(), advance = vi.fn()
    render(<Lesson book={makeCourse(extra)} no={1} progress={emptyProgress('reader')} onProgress={save} onOpen={advance} onExit={vi.fn()} />)
    return { save, advance }
  }
  const button = (name: string) => screen.getByRole('button', { name })
  const click = (name: string) => fireEvent.click(button(name))
  const finish = '学完本节，进入下一节'

  it('keeps page turns separate from marking the lesson read, even on repeated taps', () => {
    const { save, advance } = openLesson()
    expect(screen.queryByRole('navigation')).toBeNull()
    expect(document.querySelector('.dock')).toBeNull()
    click('不做题，直接看讲解')
    expect(button('上一页').hasAttribute('disabled')).toBe(true)
    expect(screen.queryByText(finish)).toBeNull()
    click('下一页')
    expect(screen.getByText('2 / 3')).toBeTruthy()
    click('下一页')
    expect(button('下一页').hasAttribute('disabled')).toBe(true)
    click('下一页')
    expect(button(finish)).toBeTruthy()
    click('上一页')
    expect(screen.getByRole('img', { name: '原书页面' }).getAttribute('src')).toBe('/reader/reader/13.webp')
    expect(screen.queryByText(finish)).toBeNull()
    expect(save).not.toHaveBeenCalled()
    expect(advance).not.toHaveBeenCalled()
    click('下一页')
    click(finish)
    expect(save.mock.calls[0][0].read).toEqual([1])
    expect(advance).toHaveBeenCalledWith(2)
  })

  it('keeps the follow-up question and its answer intact across a look back', () => {
    const { save } = openLesson(true)
    click('不做题，直接看讲解')
    expect(screen.queryByRole('region', { name: '练习2' })).toBeNull()
    click('下一页')
    click('下一页')
    expect(screen.queryByText(finish)).toBeNull()
    fireEvent.click(screen.getAllByRole('button', { name: '吃' })[1])
    fireEvent.click(screen.getAllByRole('button', { name: '确认选择' })[1])
    expect(screen.getByText('正确')).toBeTruthy()
    expect(screen.getAllByRole('navigation')).toHaveLength(1)
    click('上一页')
    expect(screen.queryByRole('button', { name: finish })).toBeNull()
    click('下一页')
    expect(screen.getByRole('img', { name: '练习解答' })).toBeTruthy()
    expect(screen.getByText('正确')).toBeTruthy()
    expect(button(finish)).toBeTruthy()
    expect(save).toHaveBeenCalledTimes(1)
  })

  it('leaves confirmation in the practice dock, then moves the exit out of the pager', () => {
    const exit = vi.fn()
    render(<Practice book={makeCourse()} progress={emptyProgress('reader')} single={1} onProgress={vi.fn()} onExit={exit} />)
    expect(button('确认选择').closest('.dock')).toBeTruthy()
    click('吃')
    click('确认选择')
    expect(button('返回列表').closest('.dock')).toBeNull()
    click('下一页')
    click('上一页')
    expect(exit).not.toHaveBeenCalled()
    click('返回列表')
    expect(exit).toHaveBeenCalledTimes(1)
  })
})
