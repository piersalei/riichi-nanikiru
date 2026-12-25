import type { Block, Lesson, Scan } from '../book'

/** One stop in an illustrated lesson: a question, the text that belongs to it, and the original pages. */
export type Part = { q?: number; text: Block[]; scan?: Scan }

/** A question, or anything after a run of pages, starts a new part. */
export function partsOf(blocks: Block[]): Part[] {
  const out: Part[] = []
  for (const b of blocks) {
    let part = out.at(-1)
    if (!part || part.scan || ('q' in b && (part.q !== undefined || part.text.length))) out.push(part = { text: [] })
    if ('q' in b) part.q = b.q
    else if ('scan' in b) part.scan = b.scan
    else part.text.push(b)
  }
  return out
}

/** Some titles carry their own number, which differs from the position in the book. */
export function nameOf(l: Lesson): { mark: string; name: string } {
  const [, mark, name] = l.title.match(/^(\d+)　(.+)$/) ?? []
  if (mark) return { mark, name }
  for (const [head, short] of [['章末练习 ', '练'], ['学习笔记：', '记']]) if (l.title.startsWith(head)) return { mark: short, name: l.title.slice(head.length) }
  return { mark: String(l.no), name: l.title }
}
