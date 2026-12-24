import { mirror } from './persist'
import type { Metric } from './push'
import type { Card } from './srs'

export type Session = { date: string; queue: number[]; done: number; total: number }
export type Progress = { book: string; cards: Record<number, Card>; stars: number[]; newDay: { date: string; count: number }; session: Session | null; read?: number[] }
export type Settings = { newPerDay: number; theme: 'auto' | 'light' | 'dark'; book: string; metric: Metric; pushType: number }

const APP = 'qiepai'
const DATE = /^\d{4}-\d\d-\d\d$/
const DEFAULTS: Settings = { newPerDay: 20, theme: 'auto', book: '', metric: 'pt', pushType: -1 }

export const emptyProgress = (book: string): Progress => ({ book, cards: {}, stars: [], newDay: { date: '', count: 0 }, session: null })

const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) && v >= 0
const isCard = (c: any): c is Card => !!c && typeof c.due === 'string' && DATE.test(c.due) && isNum(c.step) && isNum(c.seen) && isNum(c.wrong)

function parseProgress(book: string, v: any): Progress | null {
  if (!v || typeof v !== 'object' || !v.cards || typeof v.cards !== 'object' || !Object.values(v.cards).every(isCard)) return null
  const s = v.session
  const session = s && typeof s.date === 'string' && Array.isArray(s.queue) && s.queue.every(isNum) && isNum(s.done) && isNum(s.total) ? s : null
  const newDay = v.newDay && typeof v.newDay.date === 'string' && isNum(v.newDay.count) ? v.newDay : { date: '', count: 0 }
  const read = Array.isArray(v.read) ? { read: v.read.filter(isNum) } : {}
  return { book, cards: v.cards, stars: Array.isArray(v.stars) ? v.stars.filter(isNum) : [], newDay, session, ...read }
}

function read(key: string): any {
  try { return JSON.parse(localStorage.getItem(`${APP}:${key}`) ?? 'null') } catch { return null }
}

export const loadProgress = (book: string): Progress => parseProgress(book, read(book)) ?? emptyProgress(book)
export const saveProgress = (p: Progress) => mirror(`${APP}:${p.book}`, JSON.stringify(p))
export const loadSettings = (): Settings => ({ ...DEFAULTS, ...read('settings') })
export const saveSettings = (s: Settings) => mirror(`${APP}:settings`, JSON.stringify(s))

export function exportProgress(books: string[]): string {
  return JSON.stringify({ app: APP, version: 1, books: Object.fromEntries(books.map((b) => [b, loadProgress(b)])) })
}

/** Checks the whole file before writing anything, so a bad file never damages current progress. */
export function importProgress(text: string, books: string[]): number {
  let v: any
  try { v = JSON.parse(text) } catch { throw new Error('这不是进度文件，没有导入。') }
  if (v?.app !== APP || v.version !== 1 || !v.books || typeof v.books !== 'object') throw new Error('这不是进度文件，没有导入。')
  const parsed = Object.entries(v.books).map(([id, p]) => {
    if (!books.includes(id)) throw new Error(`手机里没有「${id}」这本书，没有导入。`)
    const ok = parseProgress(id, p)
    if (!ok) throw new Error('进度文件已损坏，没有导入。')
    return ok
  })
  if (!parsed.length) throw new Error('文件里没有进度，没有导入。')
  parsed.forEach(saveProgress)
  return parsed.length
}
