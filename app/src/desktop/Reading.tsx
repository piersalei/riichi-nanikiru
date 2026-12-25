import { useMemo, useState } from 'react'
import type { CourseBook, Lesson } from '../book'
import { learn, markRead } from '../study/session'
import { today } from '../study/srs'
import type { Progress } from '../study/store'
import { Head } from './Desk'
import { nameOf, partsOf } from './split'
import { AskPart, ReadPart } from './Parts'

type Props = { book: CourseBook; lesson: Lesson; last: boolean; progress: Progress; onProgress: (p: Progress) => void; onFinish: () => void }

/** A lesson with original pages, one part at a time. Parts already reached stay mounted, so looking back loses nothing. */
export function Reading({ book, lesson, last, progress, onProgress, onFinish }: Props) {
  const parts = useMemo(() => partsOf(lesson.zh), [lesson])
  const [at, setAt] = useState(0)
  const [reached, setReached] = useState(() => (progress.read?.includes(lesson.no) ? parts.length - 1 : 0))
  const asks = parts.filter((x) => x.q)
  const label = (i: number) => (!parts[i].q ? '读原页' : asks.length === 1 ? '做题' : `第 ${asks.indexOf(parts[i]) + 1} 题`)
  const go = (i: number) => { setAt(i); setReached(Math.max(reached, i)) }
  const finish = () => { onProgress(markRead(progress, lesson.no)); onFinish() }
  return parts.slice(0, reached + 1).map((part, i) => {
    const p = part.q ? book.problems[part.q - 1] : undefined
    const star = !!p && progress.stars.includes(p.no)
    const head = (
      <Head eyebrow={`第 ${lesson.chapter + 1} 章　${book.chapters[lesson.chapter]}`} title={nameOf(lesson).name} star={star}
        onStar={p && (() => onProgress({ ...progress, stars: star ? progress.stars.filter((n) => n !== p.no) : [...progress.stars, p.no] }))}>
        {parts.length > 1 && <div className="tabs" role="group" aria-label="本节内容">{parts.map((_, j) => <button key={j} type="button" aria-pressed={j === at} disabled={j > reached} onClick={() => go(j)}>{label(j)}</button>)}</div>}
      </Head>
    )
    const next = i + 1 < parts.length
      ? <button type="button" className="primary" onClick={() => go(i + 1)}>{parts[i + 1].q ? (part.q ? '下一题' : '读完了，做题') : '继续读原页'}</button>
      : <button type="button" className="primary" onClick={finish}>{last ? '学完本节' : '学完本节，进入下一节'}</button>
    if (p) return <AskPart key={i} hidden={i !== at} walk skippable book={book} p={p} part={part} lesson={lesson} carry={parts.slice(0, i).findLast((x) => x.scan)?.scan} head={head} next={next}
      onReply={(r) => onProgress(learn(progress, p.no, r.result !== 'wrong', today()))} />
    return part.scan && <ReadPart key={i} hidden={i !== at} part={part} scan={part.scan} head={head} next={next} />
  })
}
