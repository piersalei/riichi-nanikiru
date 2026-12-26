import type { Option } from './engine/ukeire'
import { parseHand, sameKind } from './engine/tiles'

export type Seg = { text: string } | { tile: string } | { hand: string[] }
export type Accept = { shanten: number; items: { tile: string; count: number; kan?: boolean }[] }
export type Action = 'discard' | 'riichi' | 'kan'
export type Scan = { expanded?: boolean; book: string; page: number; end?: number; caption?: string; translation?: Record<number, Seg[][]> }
export type Diagram = {
  label?: string; hand?: string[]; draw?: string; tag?: string; melds?: string[][]
  river?: string[]; riichiAt?: number; groups?: string[][]; doraTile?: string
  info?: string; round?: string; seat?: string; turn?: number
}
export type Problem = {
  analysis?: Option[]
  state?: string; tag?: string; riichi?: boolean; doraTile?: string
  prompt?: Seg[][]; promptJa?: Seg[][]; say?: Seg[]; sayJa?: Seg[]
  open?: boolean; choices?: string[]; pick?: number; scan?: Scan; answerScan?: Scan
  no: number; round: string; seat: string; turn: number
  dora: string[]; hand: string[]; draw: string; melds: string[][]
  answer: string; action: Action; accepts: Accept[]; explanation: Seg[]; zh?: Seg[]; note?: string
  /** Course examples: name, lesson, a second accepted discard, and "name the tiles" questions with their answer. */
  label?: string; lesson?: number
  /** The discard is chosen for safety, so counting accepting tiles would only mislead. */
  safety?: boolean
  alt?: string[]; ask?: 'wait' | 'accept'; tiles?: string[]
}

export type Block = { h: Seg[] } | { aside: Seg[] } | { show: Diagram } | { scan: Scan } | { p: Seg[] } | { point: Seg[] } | { table: Seg[][][] } | { q: number } | { open: string[]; dora: string[] }
export const isPaged = (block: Block) => 'scan' in block && (block.scan.end ?? block.scan.page) > block.scan.page

export type Lesson = { no: number; chapter: number; title: string; zh: Block[]; ja?: { title: string; blocks: Block[] } }

/** Push or fold: `res` holds [win, deal in, tsumo loss, others' ron, draw tenpai, draw noten %, points, game points, rank points] for push and fold. */
export type Push = {
  no: number; type: number; shape: number; han: number; danger: number; rel: number; extra: number; sit: number; turn: number
  hand: string[]; tile: string; dora: string; oya: number; riichi: [number, number][]; seen: [number, number, string][]; call: string; res: number[][]
}

type Base = { id: string; title: string; lang: 'zh' | 'ja' }
export type ProblemBook = Base & { kind?: undefined; problems: Problem[] }
export type CourseBook = Base & { kind: 'course'; chapters: string[]; lessons: Lesson[]; problems: Problem[] }
export type PushBook = Base & { kind: 'push'; problems: Push[] }
export type Book = ProblemBook | CourseBook | PushBook

type PushRow = [number, number, number, number, number, number, number, number, string, string, string, number, [number, number][], [number, number, string][], string, number[][]]
type RawBook = ProblemBook | CourseBook | (Base & { kind: 'push'; rows: PushRow[] })

export function openBook(b: RawBook): Book {
  if (b.kind !== 'push') return b
  const { rows, ...rest } = b
  return {
    ...rest, problems: rows.map(([type, shape, han, danger, rel, extra, sit, turn, hand, tile, dora, oya, riichi, seen, call, res], i) => (
      { no: i + 1, type, shape, han, danger, rel, extra, sit, turn, hand: parseHand(hand), tile, dora, oya, riichi, seen, call, res })),
  }
}

/** Every JSON file in books/ becomes a book, so adding one needs no code change. */
const files = import.meta.glob<RawBook>('../../books/*.json', { import: 'default' })
const ORDER = ['300', '301', 'oshihiki', '365', 'agari', 'tesuji', 'hitome', 'hajime', 'yaku', 'pk', 'gundo', 'jissen', 'muteki', 'muhai', 'chin', 'two', 'naki', 'majin', 'digital', 'weak', 'menzen', 'call']
const rank = (id: string) => (ORDER.indexOf(id) + 1 || 99)

export async function loadBooks(): Promise<Book[]> {
  const books = await Promise.all(Object.values(files).map((f) => f()))
  return books.map(openBook).sort((a, b) => rank(a.id) - rank(b.id) || a.id.localeCompare(b.id, 'en', { numeric: true }))
}

/** All tiles in hand; course examples have no separate drawn tile. */
export const allTiles = (p: Problem) => (p.draw ? [...p.hand, p.draw] : p.hand)

/** The part of a lesson that explains example `no`: from its last neighbouring example up to the next one. */
export function sectionOf(blocks: Block[], no: number): Block[] {
  let i = blocks.findIndex((b) => 'q' in b && b.q === no)
  if (i < 0) return []
  while (i < blocks.length && 'q' in blocks[i]) i++
  const end = blocks.findIndex((b, j) => j >= i && 'q' in b)
  return blocks.slice(i, end < 0 ? undefined : end)
}

export const canAnalyze = (p: Problem) => !!p.answer && !p.safety && !p.ask && !p.open && !p.choices && p.tag !== '出'

export function kanName(p: Problem, t: string) {
  return p.melds.some(m => m.length === 3 && m.every(x => sameKind(x, t))) ? '加杠' : '暗杠'
}
