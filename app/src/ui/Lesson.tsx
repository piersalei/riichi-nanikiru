import { allTiles, canAnalyze } from '../book'
import { useEffect, useRef, useState } from 'react'
import type { CourseBook, Lesson as L, Problem } from '../book'
import { learn, markRead } from '../study/session'
import { today } from '../study/srs'
import type { Progress } from '../study/store'
import { Accepts } from './Answer'
import { ConfirmButtons, QuestionBody, useQuestion, Verdict, type Reply } from './Question'
import { Blocks, Original, Text } from './Text'
import { Tiles } from './Tile'

export const lessonName = (l: L) => (!l.title.startsWith('学习笔记：') ? `主题 ${l.no}` : '学习笔记')

function Example({ p, title, onReply, onSkip, star, onStar, skipped }: { title: string; star: boolean; onStar: () => void; skipped: boolean;  p: Problem; onReply: (r: Reply) => void; onSkip?: () => void }) {
  const q = useQuestion(p, onReply)
  const heading = p.label === `第 ${p.no} 题 · ${title}` ? `第 ${p.no} 题` : p.label
  const [more, setMore] = useState(false)
  return (
    <section className="example" aria-label={p.label}>
      <button className="bookmark" type="button" aria-label={star ? '取消收藏' : '收藏'} aria-pressed={star} onClick={onStar}>{star ? '★' : '☆'}</button>
      <h2>{(heading ?? '例题').replace(/^主题 \d+ |^学习笔记 /, '')}</h2>
      <QuestionBody q={q} />
      {skipped && !q.reply && p.say && <Text segs={p.say} lang="zh" />}
      {q.reply ? <div className="reply"><Verdict p={p} reply={q.reply} />{canAnalyze(p) && (more ? <Accepts p={p} choice={q.reply.choice} /> : <button type="button" className="link" onClick={() => setMore(true)}>看进张分析</button>)}</div>
        : <div className="inline-dock"><ConfirmButtons q={q} />{onSkip && <button type="button" className="link" onClick={onSkip}>不做题，直接看讲解</button>}</div>}
    </section>
  )
}

/** A lesson in reading order. Text after an example stays hidden until it is answered or skipped, so it gives nothing away. */
export function Lesson({ book, no, progress, onProgress, onExit, onOpen }: { book: CourseBook; no: number; progress: Progress; onProgress: (p: Progress) => void; onExit: () => void; onOpen: (no: number) => void }) {
  const at = book.lessons.findIndex((l) => l.no === no), l = book.lessons[at], next = book.lessons[at + 1]
  const [known] = useState(() => progress.read?.includes(no) ?? false)
  const [passed, setPassed] = useState<number[]>([])
  const top = useRef<HTMLDivElement>(null)
  useEffect(() => { top.current?.scrollTo?.({ top: 0 }) }, [no])
  const gate = known ? -1 : l.zh.findIndex((b) => 'q' in b && !passed.includes(b.q))
  const illustrated = l.zh.some(b => 'scan' in b)
  const shown = gate < 0 ? l.zh : l.zh.slice(0, gate + 1)
  const pass = (n: number) => setPassed((x) => (x.includes(n) ? x : [...x, n]))
  const question = (n: number) => {
    const p = book.problems[n - 1]
    const star = progress.stars.includes(n)
    return <Example key={n} p={p} title={l.title} skipped={passed.includes(n)}
      star={star} onStar={() => onProgress({ ...progress, stars: star ? progress.stars.filter(x => x !== n) : [...progress.stars, n] })} onReply={(r) => { onProgress(learn(progress, n, r.result !== 'wrong', today())); pass(n) }} onSkip={!known && !passed.includes(n) ? () => pass(n) : undefined} />
  }
  const finish = () => { onProgress(markRead(progress, no)); if (next) onOpen(next.no); else onExit() }
  return (
    <main className="screen practice">
      <header className="bar-top">
        <button type="button" className="icon" aria-label="返回" onClick={onExit}><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" /></svg></button>
        <div className="title"><b>{lessonName(l)}</b><span>第 {l.chapter + 1} 章 {book.chapters[l.chapter]}</span></div><span className="icon" />
      </header>
      <div className="body lesson" ref={top}>
        <h1>{l.title.replace(/^学习笔记：/, '')}</h1>
        <Blocks blocks={shown} question={question}>
          {gate < 0 && l.ja && <Original><p className="explain" lang="ja"><b>{l.ja.title}</b></p><Blocks blocks={l.ja.blocks} lang="ja" question={(n) => <div className="open"><small>{book.problems[n - 1].label}</small><Tiles ts={allTiles(book.problems[n - 1])} />{book.problems[n-1].promptJa?.map((line,i) => <Text key={i} segs={line} lang="ja" />)}{book.problems[n-1].sayJa && <Text segs={book.problems[n-1].sayJa!} lang="ja" />}</div>} /></Original>}
          {illustrated && gate < 0 && <div className="reading-end">
            <button type="button" onClick={finish}>{next ? '学完本节，进入下一节' : '学完本节'}</button>
          </div>}
        </Blocks>
      </div>
      {!illustrated && <footer className="dock"><button type="button" className="primary" disabled={gate >= 0} onClick={finish}>{gate >= 0 ? '先做上面的例题' : next ? '学完了，下一节' : '学完了'}</button></footer>}
    </main>
  )
}
