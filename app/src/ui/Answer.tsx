import { canAnalyze } from '../book'
import { useMemo, useState } from 'react'
import { allTiles, sectionOf, type Block, type CourseBook, type Lesson, type Problem, type ProblemBook } from '../book'
import { sameKind } from '../engine/tiles.ts'
import { analyze } from '../engine/ukeire.ts'
import { shantenName, summarize } from './analysis'
import { Verdict, type Reply } from './Question'
import { Blocks, Original, Text } from './Text'
import { ScanReader } from './ScanReader'
import { Tile, Tiles } from './Tile'

/** Accepting tiles of each discard, computed from the hand. */
export function Accepts({ p, choice }: { p: Problem; choice: string }) {
  const [all, setAll] = useState(false)
  const opts = useMemo(() => p.analysis ?? analyze(allTiles(p), p.melds), [p])
  const max = Math.max(1, ...opts.filter((o) => o.shanten === opts[0].shanten).map((o) => o.total))
  const key = (d: string) => sameKind(d, p.answer) || sameKind(d, choice)
  const shown = all ? opts : opts.filter((o, i) => i < 4 || key(o.discard))
  return (
    <>
      <h2>进张分析</h2>
      {summarize(p, choice, opts).map((s) => <p key={s}>{s}</p>)}
      {p.note && <p className="hint">{p.note}</p>}
      <ul className="opts">
        {shown.map((o) => (
          <li key={o.discard} className={sameKind(o.discard, p.answer) ? 'is-ans' : sameKind(o.discard, choice) ? 'is-me' : ''}>
            <Tile t={o.discard} />
            <div>
              <div className="row"><b>{shantenName(o.shanten)}</b><span>{o.tiles.length} 种 <b>{o.total}</b> 枚</span></div>
              <div className="bar"><i style={{ width: `${o.shanten === opts[0].shanten ? (o.total / max) * 100 : 0}%` }} /></div>
              <Tiles ts={o.tiles.map((t) => t.tile)} className="tiny" />
            </div>
          </li>
        ))}
      </ul>
      {opts.length > shown.length && <button type="button" className="link" onClick={() => setAll(true)}>展开全部 {opts.length} 种切法</button>}
      <p className="fine">进张按手里剩下的牌计算，不扣宝牌指示牌。</p>
    </>
  )
}

export function Answer({ book, p, reply, lesson, zh, onLesson, images = true, children }: { images?: boolean; children?: React.ReactNode; book: ProblemBook | CourseBook; p: Problem; reply: Reply; lesson?: Lesson; zh: Block[]; onLesson?: (no: number) => void }) {
  const ja = lesson?.ja && sectionOf(lesson.ja.blocks, p.no)
  return (
    <section className="answer" aria-live="polite">
      <Verdict p={p} reply={reply} />
      {lesson ? (
        <>
          {zh.length > 0 && <><h2>书中讲解</h2><Blocks blocks={zh} />{ja && ja.length > 0 && <Original><Blocks blocks={ja} lang="ja" /></Original>}</>}
          {onLesson && <button type="button" className="link" onClick={() => onLesson(lesson.no)}>看整节：{lesson.title}</button>}
        </>
      ) : (
        <>
          <h2>{p.answerScan ? '听口与枚数' : '书中讲解'}</h2>
          <Text segs={p.zh ?? p.explanation} lang={p.zh ? 'zh' : book.lang} />
          {p.answerScan
            ? images && <Original><ScanReader scan={p.answerScan} /></Original>
            : p.zh && <Original><Text segs={p.explanation} lang={book.lang} /></Original>}
        </>
      )}
      {children}
      {canAnalyze(p) && <Accepts p={p} choice={reply.choice} />}
    </section>
  )
}
