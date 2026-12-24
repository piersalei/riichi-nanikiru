import type { Book } from '../book'
import { buildQueue } from '../study/session'
import { today } from '../study/srs'
import type { Progress, Settings } from '../study/store'
import { lessonName } from './Lesson'
import { TYPES } from './pushText'
import { Tiles } from './Tile'

type Props = { books: Book[]; book: Book; progress: Progress; settings: Settings; onBook: (id: string) => void; onStart: () => void; onLesson: (no: number) => void; onType: (t: number) => void; onList: () => void; onSettings: () => void }

const about = (b: Book) => b.kind === 'push' ? `${(b.problems.length / 10000).toFixed(1)} 万局 · 模拟数据` : b.kind === 'course' ? `${b.lessons.length} 节 · ${b.problems.length} 题` : `${b.problems.length} 题 · ${b.problems[0]?.answerScan ? '中文要点与原图' : b.lang === 'zh' ? '中文讲解' : b.problems[0]?.zh ? '中日对照' : '日文讲解'}`

const general = { name: '何切与押引', ids: [] as string[] }
const shelfGroups = [
  { name: '入门与手役', ids: ['hajime', 'yaku', 'pk'] },
  general,
  { name: '何切专项', ids: ['agari', 'tesuji', 'hitome'] },
  { name: '多井隆晴', ids: ['gundo', 'jissen', 'muteki', 'muhai'] },
  { name: '清一色与实战判断', ids: ['chin', 'two', 'naki'] },
  { name: '读牌专题', ids: ['majin', 'digital'] },
]
const groupByBook = new Map(shelfGroups.flatMap(group => group.ids.map(id => [id, group] as const)))

/** The push book can be narrowed to one kind of decision. */
export const deckOf = (book: Book, type: number): { problems: { no: number }[] } => (book.kind === 'push' && type >= 0 ? { problems: book.problems.filter((p) => p.type === type) } : book)

export function Home({ books, book, progress, settings, onBook, onStart, onLesson, onType, onList, onSettings }: Props) {
  const day = today()
  const course = book.kind === 'course', push = book.kind === 'push'
  const open = progress.session?.date === day && progress.session.queue.length > 0
  const queue = open ? progress.session!.queue : buildQueue(deckOf(book, settings.pushType), progress, day, course ? 0 : settings.newPerDay)
  const due = queue.filter((n) => progress.cards[n]).length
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
          const entries = books.filter(b => (groupByBook.get(b.id) ?? general) === group)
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
