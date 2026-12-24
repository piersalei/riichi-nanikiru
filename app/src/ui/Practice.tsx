import { useEffect, useRef, useState } from 'react'
import { sectionOf, type Book, type Problem, type Push, type PushBook } from '../book'
import { gradePush, siblings, type Metric } from '../study/push'
import { answer } from '../study/session'
import { today } from '../study/srs'
import type { Progress } from '../study/store'
import { Answer } from './Answer'
import { PushAnswer, PushBody, PushButtons } from './PushQuestion'
import { TYPES } from './pushText'
import { ConfirmButtons, QuestionBody, useQuestion } from './Question'

type Props = { book: Book; progress: Progress; onProgress: (p: Progress) => void; onExit: () => void; single?: number; onSingle?: (no: number) => void; metric?: Metric; onLesson?: (no: number) => void }
/** What one question draws: the scrolling part and the buttons at the bottom. */
type Parts = (body: React.ReactNode, dock: React.ReactNode) => React.ReactNode

function Cut({ book, p, onDone, next, children, onLesson }: { book: Exclude<Book, PushBook>; p: Problem; onDone: (ok: boolean) => void; next: React.ReactNode; children: Parts; onLesson?: (no: number) => void }) {
  const q = useQuestion(p, (r) => onDone(r.result !== 'wrong'))
  const lesson = q.reply && book.kind === 'course' ? book.lessons.find(l => l.no === p.lesson) : undefined
  const zh = lesson ? sectionOf(lesson.zh, p.no) : []
  const illustrated = zh.some(b => 'scan' in b)
  return children(
    <>
      <QuestionBody q={q} />
      {q.reply && <Answer book={book} p={p} reply={q.reply} lesson={lesson} zh={zh} onLesson={onLesson} />}
      {illustrated && <div className="reading-end">{next}</div>}
    </>,
    q.reply ? (illustrated ? null : next) : <ConfirmButtons q={q} />,
  )
}

function PushOrFold({ book, p, metric, onDone, next, children }: { book: PushBook; p: Push; metric: Metric; onDone: (ok: boolean) => void; next: React.ReactNode; children: Parts }) {
  const [push, setPush] = useState<boolean | null>(null)
  const near = siblings(book.problems)
  const choose = (x: boolean) => { setPush(x); onDone(gradePush(p, x, metric) !== 'wrong') }
  return children(
    <><PushBody p={p} />{push !== null && <PushAnswer p={p} push={push} grade={gradePush(p, push, metric)} metric={metric} turns={near.turns(p)} hans={near.hans(p)} />}</>,
    push === null ? <PushButtons p={p} onChoose={choose} /> : next,
  )
}

export function Practice({ book, progress, onProgress, onExit, single, onSingle, metric = 'pt', onLesson }: Props) {
  const [no, setNo] = useState<number | undefined>(single ?? progress.session?.queue[0])
  const [turn, setTurn] = useState(0) // a wrong problem can come back at once, and must start fresh
  const top = useRef<HTMLDivElement>(null)
  const go = (n?: number) => { setNo(n); setTurn((t) => t + 1) }
  useEffect(() => { if (single !== undefined) go(single) }, [single])
  useEffect(() => { top.current?.scrollTo?.({ top: 0 }) }, [no, turn])

  const p = no === undefined ? undefined : book.problems[no - 1]?.no === no ? book.problems[no - 1] : (book.problems as { no: number }[]).find((q) => q.no === no) as Problem | Push | undefined
  const s = progress.session
  if (!p) return (
    <main className="screen done-screen">
      <h1>{book.kind === 'course' ? '复习完成了' : '今天的练习完成了'}</h1>
      <p>{s?.total ? `完成 ${s.total} 题。${book.kind === 'course' ? '可以继续学下一节。' : '明天会安排到期的复习。'}` : '现在没有要复习的题，新题额度也用完了。可以在设置里调高每天的新题数。'}</p>
      <button type="button" className="primary" onClick={onExit}>回到首页</button>
    </main>
  )

  const star = progress.stars.includes(p.no)
  const done = (ok: boolean) => { if (single === undefined) onProgress(answer(progress, ok, today())) }
  const toggleStar = () => onProgress({ ...progress, stars: star ? progress.stars.filter((n) => n !== p.no) : [...progress.stars, p.no] })
  const next = single === undefined ? <button type="button" className="primary" onClick={() => go(progress.session?.queue[0])}>下一题</button>
    : book.kind ? <button type="button" className="primary" onClick={onExit}>返回列表</button>
    : <button type="button" className="primary" onClick={() => onSingle?.(p.no === book.problems.length ? 1 : p.no + 1)}>下一题</button>
  const name = 'type' in p ? TYPES[p.type] : p.label ?? `第 ${p.no} 题`

  const frame: Parts = (body, dock) => (
    <main className="screen practice">
      <header className="bar-top">
        <button type="button" className="icon" aria-label="返回" onClick={onExit}><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" /></svg></button>
        <div className="title"><b>{book.title}</b><span>{name}</span></div>
        <button type="button" className={`icon star ${star ? 'on' : ''}`} aria-label={star ? '取消收藏' : '收藏'} aria-pressed={star} onClick={toggleStar}><svg viewBox="0 0 24 24"><path d="M12 4l2.5 5.2 5.7.8-4.1 4 1 5.6-5.1-2.7-5.1 2.7 1-5.6-4.1-4 5.7-.8z" /></svg></button>
      </header>
      {single === undefined && s && <div className="progress" role="progressbar" aria-label="本轮进度" aria-valuenow={s.done} aria-valuemax={s.total}><i style={{ width: `${(s.done / Math.max(1, s.total)) * 100}%` }} /><span>{s.done}/{s.total}</span></div>}
      <div className="body" ref={top}>{body}</div>
      {dock && <footer className="dock">{dock}</footer>}
    </main>
  )
  const key = `${p.no}-${turn}`
  return book.kind === 'push' ? <PushOrFold key={key} book={book} p={p as Push} metric={metric} onDone={done} next={next}>{frame}</PushOrFold>
    : <Cut key={key} book={book} p={p as Problem} onDone={done} next={next} onLesson={onLesson}>{frame}</Cut>
}
