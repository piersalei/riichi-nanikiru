import type { Book } from '../book'
import { buildQueue } from '../study/session'
import { today } from '../study/srs'
import type { Progress, Settings } from '../study/store'

export const about = (b: Book) => b.kind === 'push' ? `${(b.problems.length / 10000).toFixed(1)} 万局 · 模拟数据` : b.kind === 'course' ? `${b.lessons.length} 节 · ${b.problems.length} 题` : `${b.problems.length} 题 · ${b.problems[0]?.answerScan ? '中文要点与原图' : b.lang === 'zh' ? '中文讲解' : b.problems[0]?.zh ? '中日对照' : '日文讲解'}`

const general = { name: '何切与押引', ids: [] as string[] }
export const shelfGroups = [
  { name: '入门与手役', ids: ['hajime', 'yaku', 'pk'] },
  general,
  { name: '何切专项', ids: ['agari', 'tesuji', 'hitome'] },
  { name: '多井隆晴', ids: ['gundo', 'jissen', 'muteki', 'muhai'] },
  { name: '清一色与实战判断', ids: ['chin', 'two', 'naki'] },
  { name: '读牌专题', ids: ['majin', 'digital'] },
  { name: '攻防与鸣牌', ids: ['weak', 'menzen', 'call'] },
]
const groupByBook = new Map(shelfGroups.flatMap(group => group.ids.map(id => [id, group] as const)))
/** Books of one shelf group; a book no group names goes to the general one. */
export const booksIn = (group: typeof general, books: Book[]) => books.filter(b => (groupByBook.get(b.id) ?? general) === group)

/** The push book can be narrowed to one kind of decision. */
export const deckOf = (book: Book, type: number): { problems: { no: number }[] } => (book.kind === 'push' && type >= 0 ? { problems: book.problems.filter((p) => p.type === type) } : book)

/** What is left to do today: the round under way, or the one that would start now. */
export function queueOf(book: Book, progress: Progress, settings: Settings) {
  const day = today(), s = progress.session
  const open = s?.date === day && s.queue.length > 0
  const queue = open ? s.queue : buildQueue(deckOf(book, settings.pushType), progress, day, book.kind === 'course' ? 0 : settings.newPerDay)
  return { open, queue, due: queue.filter((n) => progress.cards[n]).length }
}

/** How far a book has got, in its own unit. The push book is too long for a share to mean anything. */
export function doneOf(book: Book, progress: Progress): { text: string; share?: number } {
  const seen = Object.keys(progress.cards).length
  if (book.kind === 'push') return { text: `做过 ${seen} 题` }
  const [done, total] = book.kind === 'course' ? [progress.read?.length ?? 0, book.lessons.length] : [seen, book.problems.length]
  return { text: book.kind === 'course' ? `学完 ${done} / ${total} 节` : `学过 ${done} / ${total} 题`, share: done / total }
}
