import { useLayoutEffect, useRef, useState } from 'react'
import type { Scan } from '../book'
import { pageImage } from '../ui/paths'

/** What the left side can show: original pages, or the question itself when `scan` is absent. */
export type Sheet = { label: string; scan?: Scan }
export type At = { sheet: number; page: number }

type Props = { hidden?: boolean; sheets: Sheet[]; at: At; onAt: (at: At) => void; board?: React.ReactNode; children: React.ReactNode; dock: React.ReactNode }

/** Picture on the left; reading and answering on the right. */
export function Desk({ hidden, sheets, at, onAt, board, children, dock }: Props) {
  const { label, scan } = sheets[at.sheet]
  const [width, setWidth] = useState(0) // least width of the enlarged page; 0 fits the whole page
  const paper = useRef<HTMLDivElement>(null), reading = useRef<HTMLDivElement>(null)
  const spot = useRef({ x: 0.5, y: 0 })
  const drag = useRef({ x: 0, y: 0, left: 0, top: 0, moved: false })
  const first = scan?.page ?? 0, last = scan?.end ?? first
  const go = (to: At) => { setWidth(0); onAt(to) }
  const zoom = (x = 0.5, y = 0) => {
    spot.current = { x, y }
    // A tall page grows to the full width, so it only scrolls down. One that already fills the width grows past it.
    const box = paper.current!, fit = box.querySelector('img')!.clientWidth
    setWidth(width ? 0 : fit > box.clientWidth * 0.75 ? Math.round(fit * 1.6) : 1)
  }
  useLayoutEffect(() => { reading.current?.scrollTo?.({ top: 0 }) }, [at])
  useLayoutEffect(() => {
    const box = paper.current
    if (box && width) box.scrollTo?.({ left: spot.current.x * box.scrollWidth - box.clientWidth / 2, top: spot.current.y * box.scrollHeight - box.clientHeight / 2 })
  }, [width])
  return (
    <div className="desk" hidden={hidden}>
      <section className="stage" aria-label={label}>
        <div className="stage-bar">
          {sheets.length > 1
            ? <div className="tabs" role="group" aria-label="左边显示">{sheets.map((s, i) => <button key={s.label} type="button" aria-pressed={i === at.sheet} onClick={() => go({ sheet: i, page: s.scan?.page ?? 0 })}>{s.label}</button>)}</div>
            : <span>{scan && label}{last > first && ` · 第 ${at.page} 页`}</span>}
          {scan && <button type="button" data-key="zoom" onClick={() => zoom()}>{width ? '看整页' : '放大'}<kbd aria-hidden="true">Z</kbd></button>}
        </div>
        {scan ? (
          <div ref={paper} className={`paper ${width ? 'zoomed' : ''}`}
            onPointerDown={(e) => { drag.current = { x: e.clientX, y: e.clientY, left: paper.current!.scrollLeft, top: paper.current!.scrollTop, moved: false } }}
            onPointerMove={(e) => {
              const d = drag.current
              if (e.buttons !== 1 || Math.abs(e.clientX - d.x) + Math.abs(e.clientY - d.y) < 5) return
              d.moved = true
              if (width) { paper.current!.scrollLeft = d.left + d.x - e.clientX; paper.current!.scrollTop = d.top + d.y - e.clientY }
            }}>
            <img draggable={false} alt={label} src={pageImage(scan.book, at.page)} style={width ? { width: `max(100%, ${width}px)` } : undefined} onClick={(e) => {
              if (drag.current.moved) return
              const r = e.currentTarget.getBoundingClientRect()
              zoom((e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height)
            }} />
          </div>
        ) : <div className="board">{board}</div>}
        {last > first && <nav className="pages" aria-label="翻页">
          <button type="button" data-key="prev" disabled={at.page === first} onClick={() => go({ ...at, page: at.page - 1 })}><kbd aria-hidden="true">←</kbd>上一页</button>
          <span>{Array.from({ length: last - first + 1 }, (_, i) => first + i).map((n) => <button key={n} type="button" aria-current={n === at.page ? 'true' : undefined} onClick={() => go({ ...at, page: n })}>{n}</button>)}</span>
          <button type="button" data-key="next" disabled={at.page === last} onClick={() => go({ ...at, page: at.page + 1 })}>下一页<kbd aria-hidden="true">→</kbd></button>
        </nav>}
      </section>
      <article>
        <div className="reading" ref={reading}>{children}</div>
        <footer className="dock">{dock}</footer>
      </article>
    </div>
  )
}

export function Head({ eyebrow, title, star, onStar, children }: { eyebrow: React.ReactNode; title: string; star?: boolean; onStar?: () => void; children?: React.ReactNode }) {
  return (
    <header className="head">
      <div><small>{eyebrow}</small><h1>{title}</h1></div>
      {onStar && <button type="button" className={`icon star ${star ? 'on' : ''}`} aria-label={star ? '取消收藏' : '收藏'} aria-pressed={star} onClick={onStar}><svg viewBox="0 0 24 24"><path d="M12 4l2.5 5.2 5.7.8-4.1 4 1 5.6-5.1-2.7-5.1 2.7 1-5.6-4.1-4 5.7-.8z" /></svg></button>}
      {children}
    </header>
  )
}
