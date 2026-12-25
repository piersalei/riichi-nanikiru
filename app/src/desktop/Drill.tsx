import { useState } from 'react'
import { sectionOf, type Book, type Problem, type Push } from '../book'
import type { Metric } from '../study/push'
import { answer } from '../study/session'
import { today } from '../study/srs'
import type { Progress } from '../study/store'
import { TYPES } from '../ui/pushText'
import { Head } from './Desk'
import { partsOf } from './split'
import { AskPart, PushPart } from './Parts'

type Props = {
  book: Book; progress: Progress; onProgress: (p: Progress) => void; metric: Metric
  /** A problem opened from the list is free practice: it is not graded into the review plan. */
  single?: number; onNext?: (no: number) => void
  onLesson: (no: number) => void; onHome: () => void
}

export function Drill({ book, progress, onProgress, metric, single, onNext, onLesson, onHome }: Props) {
  const [no, setNo] = useState(single ?? progress.session?.queue[0])
  const [turn, setTurn] = useState(0) // a missed problem can come straight back and must start fresh
  const p = (book.problems as (Problem | Push)[]).find((x) => x.no === no)
  const s = progress.session
  if (!p) return (
    <main className="screen done-screen">
      <h1>{book.kind === 'course' ? '复习完成了' : '今天的练习完成了'}</h1>
      <p>{s?.total ? `完成 ${s.total} 题。${book.kind === 'course' ? '可以继续学下一节。' : '明天会安排到期的复习。'}` : '现在没有要复习的题，新题额度也用完了。可以在设置里调高每天的新题数。'}</p>
      <button type="button" className="primary" onClick={onHome}>回到全部书</button>
    </main>
  )
  const star = progress.stars.includes(p.no)
  // Another tab may have moved the queue; its head is then a different problem.
  const done = (ok: boolean) => { if (single === undefined && s?.queue[0] === p.no) onProgress(answer(progress, ok, today())) }
  const next = <button type="button" className="primary" onClick={() => { if (single !== undefined) return onNext?.(p.no); setNo(s?.queue[0]); setTurn(turn + 1) }}>下一题</button>
  const lesson = book.kind === 'course' && 'lesson' in p ? book.lessons.find((l) => l.no === p.lesson) : undefined
  const head = (
    <Head eyebrow={single !== undefined ? '自由练习' : <>{book.kind === 'course' ? '复习' : '今天的练习'}{s && `　${s.done} / ${s.total}`}</>}
      title={'type' in p ? TYPES[p.type] : p.label ?? `第 ${p.no} 题`} star={star}
      onStar={() => onProgress({ ...progress, stars: star ? progress.stars.filter((n) => n !== p.no) : [...progress.stars, p.no] })}>
      {single === undefined && s && <div className="meter" role="progressbar" aria-label="本轮进度" aria-valuenow={s.done} aria-valuemax={s.total}><i className="solid" style={{ width: `${(s.done / Math.max(1, s.total)) * 100}%` }} /></div>}
    </Head>
  )
  const key = `${p.no}-${turn}`
  if (book.kind === 'push') return <PushPart key={key} book={book} p={p as Push} metric={metric} head={head} next={next} onDone={done} />
  const q = p as Problem
  const illustrated = lesson && partsOf(lesson.zh).find((x) => x.q === q.no && x.scan)
  return <AskPart key={key} book={book} p={q} lesson={lesson} part={illustrated ?? { q: q.no, text: lesson ? sectionOf(lesson.zh, q.no).filter((b) => !('scan' in b)) : [] }}
    head={head} next={next} onReply={(r) => done(r.result !== 'wrong')} onLesson={onLesson} />
}
