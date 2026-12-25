import { useState } from 'react'
import type { CourseBook, Lesson, Problem, ProblemBook, Push, PushBook, Scan } from '../book'
import { gradePush, siblings, type Metric } from '../study/push'
import { Answer } from '../ui/Answer'
import { PushAnswer, PushBody, PushButtons } from '../ui/PushQuestion'
import { ConfirmButtons, QuestionBody, useQuestion, type Reply } from '../ui/Question'
import { PageText } from '../ui/ScanReader'
import { Blocks, Text } from '../ui/Text'
import { Desk, type At, type Sheet } from './Desk'
import type { Part } from './split'

const endOf = (s: Scan) => s.end ?? s.page

function Translation({ scan, page, note = true }: { scan: Scan; page: number; note?: boolean }) {
  if (scan.translation?.[page]) return <section className="page-text"><PageText scan={scan} page={page} /></section>
  return note ? <p className="fine">这一页没有译文。</p> : null
}

/** Original pages with their guide and translation. */
export function ReadPart({ hidden, part, scan, head, next }: { hidden?: boolean; part: Part; scan: Scan; head: React.ReactNode; next: React.ReactNode }) {
  const [at, setAt] = useState<At>({ sheet: 0, page: scan.page })
  return (
    <Desk hidden={hidden} sheets={[{ label: scan.caption ?? '原书', scan }]} at={at} onAt={setAt}
      dock={at.page < endOf(scan) ? <button type="button" className="primary" onClick={() => setAt({ ...at, page: at.page + 1 })}>下一页</button> : next}>
      {head}
      {at.page === scan.page && part.text.length > 0 && <div className="lead"><Blocks blocks={part.text} /></div>}
      <Translation scan={scan} page={at.page} />
    </Desk>
  )
}

type AskProps = {
  hidden?: boolean; book: ProblemBook | CourseBook; p: Problem; part: Part; lesson?: Lesson
  /** Pages just read, kept at hand when the question has no picture of its own. */
  carry?: Scan
  /** In a lesson the main button leads through the solution pages first. */
  walk?: boolean
  head: React.ReactNode; next: React.ReactNode; onReply: (r: Reply) => void; skippable?: boolean; onLesson?: (no: number) => void
}

/** One question. Its solution, text and pages, stays hidden until it is answered or skipped. */
export function AskPart({ hidden, book, p, part, lesson, carry, walk, head, next, onReply, skippable, onLesson }: AskProps) {
  const solution = part.scan ?? p.answerScan, picture = p.scan ?? carry
  const [at, setAt] = useState<At>({ sheet: 0, page: picture?.page ?? 0 })
  const [skipped, setSkipped] = useState(false)
  const show = () => { if (solution) setAt({ sheet: 1, page: solution.page }) }
  const q = useQuestion(p, (r) => { onReply(r); show() })
  const open = !!q.reply || skipped
  const sheets: Sheet[] = [{ label: p.scan ? '题图' : carry ? '原书' : '题目', scan: picture }]
  if (open && solution) sheets.push({ label: '原书解答', scan: solution })
  const { scan } = sheets[at.sheet], solving = at.sheet === 1
  const translation = scan && <Translation scan={scan} page={at.page} note={solving} />
  return (
    <Desk hidden={hidden} sheets={sheets} at={at} onAt={setAt} board={<div className="board-body" inert={skipped}><QuestionBody q={q} image={false} /></div>}
      dock={!open ? <><ConfirmButtons q={q} />{skippable && <button type="button" className="link" onClick={() => { setSkipped(true); show() }}>不做题，直接看讲解</button>}</>
        : walk && solving && at.page < endOf(solution!) ? <button type="button" className="primary" onClick={() => setAt({ ...at, page: at.page + 1 })}>下一页</button> : next}>
      {head}
      {solving && at.page > solution!.page ? translation : !open ? (
        <>{picture ? <QuestionBody q={q} image={false} /> : <p className="guide">{p.open ? '先自己算一遍，再看答案。' : p.choices ? '想好再选，答完看书里怎么说。' : p.ask ? '把所有符合的牌都选出来。' : '想好切哪一张，答完看书里怎么说。也可以用 ← → 选牌，Enter 确认。'}</p>}{translation}</>
      ) : (
        <>
          {picture && p.hand.length > 0 && <div className="recap" inert={skipped}><QuestionBody q={q} image={false} /></div>}
          {q.reply ? <Answer book={book} p={p} reply={q.reply} lesson={lesson} zh={part.text} images={false} onLesson={onLesson}>{translation}</Answer>
            : <>{p.say && <Text segs={p.say} lang="zh" />}<Blocks blocks={part.text} />{translation}</>}
        </>
      )}
    </Desk>
  )
}

export function PushPart({ book, p, metric, head, next, onDone }: { book: PushBook; p: Push; metric: Metric; head: React.ReactNode; next: React.ReactNode; onDone: (ok: boolean) => void }) {
  const [push, setPush] = useState<boolean | null>(null)
  const near = siblings(book.problems)
  const choose = (x: boolean) => { setPush(x); onDone(gradePush(p, x, metric) !== 'wrong') }
  return (
    <Desk sheets={[{ label: '牌局' }]} at={{ sheet: 0, page: 0 }} onAt={() => {}} board={<PushBody p={p} />} dock={push === null ? <PushButtons p={p} onChoose={choose} /> : next}>
      {head}
      {push === null ? <p className="guide">看左边的牌局再选，答完按模拟结果判断对错。</p>
        : <PushAnswer p={p} push={push} grade={gradePush(p, push, metric)} metric={metric} turns={near.turns(p)} hans={near.hans(p)} />}
    </Desk>
  )
}
