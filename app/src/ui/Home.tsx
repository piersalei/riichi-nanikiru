import type { Book } from '../book'
import type { Progress, Settings } from '../study/store'
import { lessonName } from './Lesson'
import { TYPES } from './pushText'
import { about, booksIn, queueOf, shelfGroups } from './shelf'
import { Tiles } from './Tile'

type Props = { books: Book[]; book: Book; progress: Progress; settings: Settings; onBook: (id: string) => void; onStart: () => void; onLesson: (no: number) => void; onType: (t: number) => void; onList: () => void; onSettings: () => void }

export function Home({ books, book, progress, settings, onBook, onStart, onLesson, onType, onList, onSettings }: Props) {
  const course = book.kind === 'course', push = book.kind === 'push'
  const { open, queue, due } = queueOf(book, progress, settings)
  const cards = Object.values(progress.cards)
  const solid = cards.filter((c) => c.step >= 4).length
  const total = book.problems.length
  const read = progress.read?.length ?? 0
  const lesson = course ? book.lessons.find((l) => !progress.read?.includes(l.no)) : undefined
  const seen = cards.reduce((a, c) => a + c.seen, 0), wrong = cards.reduce((a, c) => a + c.wrong, 0)
  return (
    <main className="screen home">
      <header className="brand"><h1>何切</h1><Tiles ts={['3m', '4p', '0s']} /></header>
      <div className="current"><div><h2>{book.title}</h2><span>{about(book)}</span></div><button type="button" className="link" onClick={() => document.getElementById('shelf')?.scrollIntoView()}>换书 ↓</button></div>
      {push && <div className="filters home-filters" role="group" aria-label="练哪一类">{['全部', ...TYPES].map((t, i) => <button key={t} type="button" aria-pressed={settings.pushType === i - 1} onClick={() => onType(i - 1)}>{t}</button>)}</div>}
      <section className="today">
        {course ? (
          <>
            <div><b>{read}</b><span>/ {book.lessons.length} 节学完</span></div><div><b>{due}</b><span>待复习</span></div>
            {lesson ? <button type="button" className="primary two-line" onClick={() => onLesson(lesson.no)}><span>{read ? '继续学习' : '开始学习'}</span><small>{lessonName(lesson)}　{lesson.title.replace(/^学习笔记：/, '')}</small></button> : <p>全部学完了。之后按复习安排做例题就好。</p>}
            {due > 0 && <button type="button" className="secondary wide" onClick={onStart}>复习 {due} 道例题</button>}
          </>
        ) : (
          <>
            <div><b>{due}</b><span>待复习</span></div><div><b>{queue.length - due}</b><span>新题</span></div>
            <button type="button" className="primary" onClick={onStart} disabled={!queue.length}>{queue.length ? (open && progress.session!.done > 0 ? '继续练习' : '开始练习') : '今天已完成'}</button>
          </>
        )}
      </section>
      <section className="overall">
        {push ? <p>{seen ? <><span>做过 {cards.length} 题</span><span>答对率 {Math.round(((seen - wrong) / seen) * 100)}%</span></> : <span>别家立直时该押还是弃，按模拟结果判断对错。</span>}</p> : (
          <>
            <div className="meter" aria-hidden="true"><i className="solid" style={{ width: `${(solid / total) * 100}%` }} /><i className="seen" style={{ width: `${((cards.length - solid) / total) * 100}%` }} /></div>
            <p><span><i className="dot solid" />记牢 {solid}</span><span><i className="dot seen" />学习中 {cards.length - solid}</span><span><i className="dot" />未学 {total - cards.length}</span></p>
          </>
        )}
      </section>
      <nav><button type="button" onClick={onList}>{course ? '目录' : push ? '做过的题' : '题目列表'}</button><button type="button" onClick={onSettings}>设置</button></nav>
      <section id="shelf">
        <h2>我的书架</h2>
        {shelfGroups.map(group => {
          const { name } = group
          const entries = booksIn(group, books)
          return entries.length > 0 && <div key={name}>
            <h3>{name}</h3>
            <div className="books" role="group" aria-label={name}>
              {entries.map(b => <button key={b.id} type="button" aria-pressed={b.id === book.id} onClick={e => {
                e.currentTarget.closest('main')?.scrollTo({ top: 0 })
                onBook(b.id)
              }}><b>{b.title}</b><span>{about(b)}</span></button>)}
            </div>
          </div>
        })}
      </section>
    </main>
  )
}
