import { useEffect, useRef } from 'react'
import type { Book } from '../book'
import type { Progress, Settings } from '../study/store'
import { cardClass, EMPTY, listed, type Filter } from '../ui/listed'
import { TYPES } from '../ui/pushText'
import { doneOf, queueOf } from '../ui/shelf'
import { Cover, Meter } from './Shelf'
import { nameOf } from './split'

export type Tab = Filter | 'lessons'
const TABS: Record<'course' | 'push' | 'cards', [Tab, string][]> = {
  course: [['lessons', '目录'], ['all', '例题'], ['wrong', '错题'], ['star', '收藏']],
  push: [['all', '做过'], ['wrong', '错题'], ['star', '收藏']],
  cards: [['all', '全部'], ['fresh', '未学'], ['wrong', '错题'], ['star', '收藏']],
}
export const firstTab = (book: Book): Tab => (book.kind === 'course' ? 'lessons' : 'all')

type Props = {
  book: Book; progress: Progress; settings: Settings; tab: Tab; onTab: (t: Tab) => void
  lesson?: number; problem?: number; practising: boolean
  onLesson: (no: number) => void; onProblem: (no: number) => void; onStart: () => void; onType: (t: number) => void
  onShelf: () => void; onSettings: () => void; onFold: () => void
}

export function Sidebar({ book, progress, settings, tab, onTab, lesson, problem, practising, onLesson, onProblem, onStart, onType, onShelf, onSettings, onFold }: Props) {
  const list = useRef<HTMLDivElement>(null)
  const { text, share } = doneOf(book, progress), { queue } = queueOf(book, progress, settings)
  const shown = tab === 'lessons' ? [] : listed(book, progress, tab)
  useEffect(() => { list.current?.querySelector('[aria-current]')?.scrollIntoView?.({ block: 'nearest' }) }, [book, tab, lesson, problem])
  const current = (on: boolean) => (on ? 'page' as const : undefined)
  return (
    <aside className="side">
      <div className="side-top"><button type="button" onClick={onShelf}>‹ 全部书</button><button type="button" aria-label="收起左栏" title="收起左栏" onClick={onFold}>«</button></div>
      <div className="side-book"><Cover book={book} /><div><b>{book.title}</b><small>{text}</small>{share !== undefined && <Meter share={share} />}</div></div>
      {book.kind === 'push' && <div className="kinds" role="group" aria-label="练哪一类">{['全部', ...TYPES].map((t, i) => <button key={t} type="button" aria-pressed={settings.pushType === i - 1} onClick={() => onType(i - 1)}>{t}</button>)}</div>}
      <div className="tabs" role="group" aria-label="左栏显示">{TABS[book.kind ?? 'cards'].map(([k, v]) => <button key={k} type="button" aria-pressed={tab === k} onClick={() => onTab(k)}>{v}</button>)}</div>
      <div className="side-list" ref={list}>
        {tab === 'lessons' && book.kind === 'course' ? book.chapters.map((c, i) => (
          <section key={c}>
            <h2>第 {i + 1} 章　{c}</h2>
            {book.lessons.filter((l) => l.chapter === i).map((l) => {
              const { mark, name } = nameOf(l), read = progress.read?.includes(l.no)
              return <button key={l.no} type="button" className={read ? 'read' : ''} title={name} aria-current={current(l.no === lesson)} onClick={() => onLesson(l.no)}><i>{mark}</i><span>{name}</span>{read && <small aria-label="学完">✓</small>}</button>
            })}
          </section>
        ))
          : !shown.length ? <p className="fine">{book.kind === 'push' && tab === 'all' ? '还没有做过题。' : EMPTY[tab as Filter]}</p>
          : book.kind ? shown.map((p) => <button key={p.no} type="button" className={cardClass(progress, p.no)} title={p.label} aria-current={current(p.no === problem)} onClick={() => onProblem(p.no)}><i>{p.no}</i><span>{p.label ?? TYPES[p.type!]}</span></button>)
          : <div className="grid">{shown.map(({ no: n }) => <button key={n} type="button" className={cardClass(progress, n)} aria-current={current(n === problem)} onClick={() => onProblem(n)}>{n}{progress.stars.includes(n) && <i aria-label="已收藏" />}</button>)}</div>}
        {tab !== 'lessons' && shown.length > 0 && <p className="fine">从这里打开的题是自由练习，不影响复习安排。</p>}
      </div>
      <footer>
        <button type="button" disabled={!queue.length} aria-current={current(practising)} onClick={onStart}>{book.kind === 'course' ? (queue.length ? `复习 ${queue.length} 题` : '暂无复习') : queue.length ? `今天的练习 ${queue.length} 题` : '今天已完成'}</button>
        <button type="button" onClick={onSettings}>设置</button>
      </footer>
    </aside>
  )
}
