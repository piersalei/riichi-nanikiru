export const INTERVALS = [1, 3, 7, 14, 30, 60]
/** `step` counts right answers in a row; `due` is a local YYYY-MM-DD date; `at` is the last review time in ms. */
export type Card = { due: string; step: number; seen: number; wrong: number; at?: number }

export function today(d = new Date()): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

export function addDays(day: string, n: number): string {
  return new Date(Date.parse(day + 'T00:00:00Z') + n * 864e5).toISOString().slice(0, 10)
}

export function review(card: Card | undefined, correct: boolean, day: string, now = Date.now()): Card {
  const c = card ?? { due: day, step: 0, seen: 0, wrong: 0 }
  if (!correct) return { due: day, step: 0, seen: c.seen + 1, wrong: c.wrong + 1, at: now }
  return { due: addDays(day, INTERVALS[Math.min(c.step, INTERVALS.length - 1)]), step: c.step + 1, seen: c.seen + 1, wrong: c.wrong, at: now }
}
