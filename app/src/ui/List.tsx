import { useState } from 'react'
import type { Book, CourseBook } from '../book'
import type { Progress } from '../study/store'
import { TYPES } from './pushText'

const FILTERS = { all: '全部', wrong: '错过的', star: '收藏', fresh: '未学' } as const
type Filter = keyof typeof FILTERS
const EMPTY: Record<Filter, string> = { all: '还没有题目。', wrong: '还没有做错的题。', star: '练习时点右上角的星，题目会收在这里。', fresh: '所有题都学过了。' }

function Contents({ book, progress, onLesson }: { book: CourseBook; progress: Progress; onLesson: (no: number) => void }) {
  return <>{book.chapters.map((c, i) => (
    <section key={c} className="chapter"><h2>第 {i + 1} 章　{c}</h2>
      {book.lessons.filter((l) => l.chapter === i).map((l) => {
        const read = progress.read?.includes(l.no)
        return <button key={l.no} type="button" className={read ? 'read' : ''} onClick={() => onLesson(l.no)}><i>{l.title.startsWith('学习笔记：') ? '记' : l.no}</i><span>{l.title.replace(/^学习笔记：/, '')}</span>{read && <small>学完</small>}</button>
      })}
    </section>
  ))}</>
}

type Props = { book: Book; progress: Progress; onOpen: (no: number) => void; onLesson: (no: number) => void; onExit: () => void }
export function List({ book, progress, onOpen, onLesson, onExit }: Props) {
  const push = book.kind === 'push'
  const [f, setF] = useState<Filter | 'lessons'>(book.kind === 'course' ? 'lessons' : push ? 'wrong' : 'all')
  const c = progress.cards
  const tabs: [string, string][] = book.kind === 'course' ? [['lessons', '目录'], ['all', '例题'], ['wrong', '错过的'], ['star', '收藏']] : push ? [['wrong', '错过的'], ['star', '收藏'], ['all', '全部做过的']] : Object.entries(FILTERS)
  const list: { no: number; type?: number; label?: string }[] = push ? book.problems.filter((p) => c[p.no] || progress.stars.includes(p.no)) : book.problems
  const shown = list.filter(({ no: n }) => f === 'all' || (f === 'wrong' && c[n]?.wrong > 0) || (f === 'star' && progress.stars.includes(n)) || (f === 'fresh' && !c[n]))
  const cls = (n: number) => (!c[n] ? '' : c[n].step === 0 ? 'bad' : c[n].step >= 4 ? 'solid' : 'seen')
  return (
    <main className="screen list">
      <header className="bar-top"><button type="button" className="icon" aria-label="返回" onClick={onExit}><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" /></svg></button><div className="title"><b>{book.title}</b><span>{book.kind === 'course' ? '目录' : push ? '做过的题' : '题目列表'}</span></div><span className="icon" /></header>
      <div className="filters">{tabs.map(([k, v]) => <button key={k} type="button" aria-pressed={f === k} onClick={() => setF(k as Filter)}>{v}</button>)}</div>
      <div className="body">
        {f === 'lessons' && book.kind === 'course' ? <Contents book={book} progress={progress} onLesson={onLesson} />
          : !shown.length ? <p className="empty">{push && f === 'all' ? '还没有做过题。' : EMPTY[f as Filter]}</p>
          : book.kind ? <div className="rows">{shown.map((p) => <button key={p.no} type="button" className={cls(p.no)} onClick={() => onOpen(p.no)}><span>{p.label ?? TYPES[p.type!]}</span><small>{p.label ? '' : `第 ${p.no} 局`}</small></button>)}</div>
          : <div className="grid">{shown.map(({ no: n }) => <button key={n} type="button" className={cls(n)} onClick={() => onOpen(n)}>{n}{progress.stars.includes(n) && <i aria-label="已收藏" />}</button>)}</div>}
        {f !== 'lessons' && <p className="fine">从列表打开的题是自由练习，不影响复习安排。</p>}
      </div>
    </main>
  )
}
