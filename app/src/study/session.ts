import type { Problem } from '../book'
import { sameKind } from '../engine/tiles.ts'
import { review } from './srs'
import type { Progress } from './store'

type Deck = { problems: { no: number }[] }
export type Grade = 'right' | 'right-red' | 'right-alt' | 'wrong'
const RETRY_AFTER = 4

export function grade(p: Problem, tile: string, kan = false): Grade {
  if ((p.action === 'kan') !== kan) return 'wrong'
  if (tile === p.answer) return 'right'
  if (p.alt?.includes(tile)) return 'right-alt'
  if (!sameKind(tile, p.answer)) return 'wrong'
  return kan ? 'right' : 'right-red'
}

/** A later stored date means the clock was moved back; the new-problem allowance is then already used. */
const newLeft = (p: Progress, day: string, limit: number) => Math.max(0, limit - (p.newDay.date >= day ? p.newDay.count : 0))

export function buildQueue(book: Deck, p: Progress, day: string, newPerDay: number): number[] {
  const due = book.problems.filter((q) => p.cards[q.no] && p.cards[q.no].due <= day)
    .sort((a, b) => p.cards[a.no].due.localeCompare(p.cards[b.no].due) || a.no - b.no)
  const fresh = book.problems.filter((q) => !p.cards[q.no]).slice(0, newLeft(p, day, newPerDay))
  return [...due, ...fresh].map((q) => q.no)
}

export function startSession(book: Deck, p: Progress, day: string, newPerDay: number, now = Date.now()): Progress {
  if (p.session?.date === day && p.session.queue.length) return p
  const queue = buildQueue(book, p, day, newPerDay)
  return { ...p, session: { date: day, queue, done: 0, total: queue.length, at: now } }
}

/** Records the answer to the problem at the head of the queue. */
export function answer(p: Progress, correct: boolean, day: string, now = Date.now()): Progress {
  const s = p.session!
  const [no, ...rest] = s.queue
  if (!correct) rest.splice(Math.min(RETRY_AFTER, rest.length), 0, no)
  const isNew = !p.cards[no]
  const newDay = !isNew ? p.newDay : { date: p.newDay.date > day ? p.newDay.date : day, count: (p.newDay.date >= day ? p.newDay.count : 0) + 1 }
  return { ...p, newDay, cards: { ...p.cards, [no]: review(p.cards[no], correct, day, now) }, session: { ...s, queue: rest, done: s.done + (correct ? 1 : 0), at: now } }
}

/** Records an example answered while reading a lesson. Later re-reading does not change its review plan. */
export function learn(p: Progress, no: number, correct: boolean, day: string, now = Date.now()): Progress {
  return p.cards[no] ? p : { ...p, cards: { ...p.cards, [no]: review(undefined, correct, day, now) } }
}

export const markRead = (p: Progress, lesson: number): Progress => (p.read?.includes(lesson) ? p : { ...p, read: [...(p.read ?? []), lesson] })
