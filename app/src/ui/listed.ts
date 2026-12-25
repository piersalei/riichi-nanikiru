import type { Book } from '../book'
import type { Progress } from '../study/store'

export const FILTERS = { all: '全部', wrong: '错过的', star: '收藏', fresh: '未学' } as const
export type Filter = keyof typeof FILTERS
export const EMPTY: Record<Filter, string> = { all: '还没有题目。', wrong: '还没有做错的题。', star: '练习时点右上角的星，题目会收在这里。', fresh: '所有题都学过了。' }

export type Listed = { no: number; type?: number; label?: string }
/** The push book is far too long to list whole, so it only shows positions already seen or starred. */
export function listed(book: Book, { cards, stars }: Progress, f: Filter): Listed[] {
  const all: Listed[] = book.kind === 'push' ? book.problems.filter((p) => cards[p.no] || stars.includes(p.no)) : book.problems
  return all.filter(({ no: n }) => f === 'all' || (f === 'wrong' && cards[n]?.wrong > 0) || (f === 'star' && stars.includes(n)) || (f === 'fresh' && !cards[n]))
}

/** Colour class of a problem: missed last time, known well, or seen. */
export const cardClass = ({ cards: c }: Progress, n: number) => (!c[n] ? '' : c[n].step === 0 ? 'bad' : c[n].step >= 4 ? 'solid' : 'seen')
