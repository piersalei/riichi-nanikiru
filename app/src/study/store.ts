import { mirror, mirrorAsync } from './persist'
import type { Metric } from './push'
import type { Card } from './srs'

export type Session = { date: string; queue: number[]; done: number; total: number; at?: number }
export type Progress = { book: string; cards: Record<number, Card>; stars: number[]; starLog?: Record<number, number>; newDay: { date: string; count: number }; session: Session | null; read?: number[] }
export type ProgressSnapshot = { app: 'qiepai'; version: 1; books: Record<string, Progress> }
export type Settings = { newPerDay: number; theme: 'auto' | 'light' | 'dark'; book: string; metric: Metric; pushType: number }

const APP = 'qiepai'
const DATE = /^\d{4}-\d\d-\d\d$/
const DEFAULTS: Settings = { newPerDay: 20, theme: 'auto', book: '', metric: 'pt', pushType: -1 }

export const emptyProgress = (book: string): Progress => ({ book, cards: {}, stars: [], newDay: { date: '', count: 0 }, session: null })

const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) && v >= 0
const isCard = (c: any): c is Card => !!c && typeof c.due === 'string' && DATE.test(c.due) && isNum(c.step) && isNum(c.seen) && isNum(c.wrong) && (c.at === undefined || isNum(c.at))

function parseProgress(book: string, v: any): Progress | null {
  if (!v || typeof v !== 'object' || !v.cards || typeof v.cards !== 'object' || !Object.values(v.cards).every(isCard)) return null
  const s = v.session
  const session: Session | null = s && typeof s.date === 'string' && Array.isArray(s.queue) && s.queue.every(isNum) && isNum(s.done) && isNum(s.total)
    ? { date: s.date, queue: s.queue, done: s.done, total: s.total, ...(isNum(s.at) ? { at: s.at } : {}) }
    : null
  const newDay = v.newDay && typeof v.newDay.date === 'string' && isNum(v.newDay.count) ? v.newDay : { date: '', count: 0 }
  const read = Array.isArray(v.read) ? { read: v.read.filter(isNum) } : {}
  const starLog: Record<number, number> = {}
  if (v.starLog && typeof v.starLog === 'object') {
    for (const [k, val] of Object.entries(v.starLog)) {
      if (/^\d+$/.test(k) && typeof val === 'number' && Number.isFinite(val) && val !== 0) starLog[Number(k)] = val
    }
  }
  const log = Object.keys(starLog).length ? { starLog } : {}
  return { book, cards: v.cards, stars: Array.isArray(v.stars) ? v.stars.filter(isNum) : [], ...log, newDay, session, ...read }
}

export function toggleStar(p: Progress, no: number, now = Date.now()): Progress {
  const on = !p.stars.includes(no)
  const stars = on ? [...p.stars, no] : p.stars.filter((n) => n !== no)
  const prev = Math.abs(p.starLog?.[no] ?? 0)
  const ts = Math.max(now, prev + 1)
  return { ...p, stars, starLog: { ...p.starLog, [no]: on ? ts : -ts } }
}

function read(key: string): any {
  try { return JSON.parse(localStorage.getItem(`${APP}:${key}`) ?? 'null') } catch { return null }
}

export const loadProgress = (book: string): Progress => parseProgress(book, read(book)) ?? emptyProgress(book)
export const saveProgress = (p: Progress) => mirror(`${APP}:${p.book}`, JSON.stringify(p))
export const loadSettings = (): Settings => ({ ...DEFAULTS, ...read('settings') })
export const saveSettings = (s: Settings) => mirror(`${APP}:settings`, JSON.stringify(s))

export function exportSnapshot(books: string[]): ProgressSnapshot {
  return { app: APP, version: 1, books: Object.fromEntries(books.map((b) => [b, loadProgress(b)])) }
}

export function exportProgress(books: string[]): string {
  return JSON.stringify(exportSnapshot(books))
}

export function parseSnapshot(v: unknown, books: string[], opts?: { ignoreUnknown?: boolean }): Progress[] {
  const obj = v as any
  if (obj?.app !== APP || obj.version !== 1 || !obj.books || typeof obj.books !== 'object') throw new Error('这不是进度文件，没有导入。')
  const parsed: Progress[] = []
  for (const [id, p] of Object.entries(obj.books)) {
    if (!books.includes(id)) {
      if (opts?.ignoreUnknown) continue
      throw new Error(`书架上没有「${id}」这本书，没有导入。`)
    }
    const ok = parseProgress(id, p)
    if (!ok) throw new Error('进度文件已损坏，没有导入。')
    parsed.push(ok)
  }
  return parsed
}

/** Checks the whole file before writing anything, so a bad file never damages current progress. */
export function importProgress(text: string, books: string[]): number {
  let v: unknown
  try { v = JSON.parse(text) } catch { throw new Error('这不是进度文件，没有导入。') }
  const parsed = parseSnapshot(v, books)
  if (!parsed.length) throw new Error('文件里没有进度，没有导入。')
  parsed.forEach(saveProgress)
  return parsed.length
}

/** Writes synced books to localStorage and native storage, ignoring books this device does not have. */
export async function applySyncSnapshot(raw: unknown, books: string[]): Promise<number> {
  const parsed = parseSnapshot(raw, books, { ignoreUnknown: true })
  await Promise.all(parsed.map((p) => mirrorAsync(`${APP}:${p.book}`, JSON.stringify(p))))
  return parsed.length
}
