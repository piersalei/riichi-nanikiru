import { useLayoutEffect, useRef, useState } from 'react'
import { pageImage } from './paths'
import { Text } from './Text'
import type { Scan } from '../book'

/** The Chinese text of one original page, or nothing when the page has none. */
export function PageText({ scan, page }: { scan: Scan; page: number }) {
  const lines = scan.translation?.[page]
  return lines ? <>
    <small>{scan.book === 'chin' ? '本页译文' : '本页正文 · 机器译文'}</small>
    {lines.map((line, i) => <Text key={i} segs={line} lang="zh" />)}
  </> : null
}

export function ScanReader({ scan, children, continuation }: {
  scan: Scan
  children?: React.ReactNode
  continuation?: React.ReactNode
}) {
  const root = useRef<HTMLDivElement>(null)
  const following = useRef<HTMLDivElement>(null)
  const turning = useRef(false)
  const text = useRef<HTMLDivElement>(null)
  const [page, setPage] = useState(scan.page)
  const [zoom, setZoom] = useState(false)
  const end = scan.end ?? scan.page
  const paged = end > scan.page
  const lines = scan.translation?.[page]
  const turn = (n: number) => {
    turning.current = true
    setZoom(false)
    setPage(n)
  }
  useLayoutEffect(() => {
    if (turning.current) root.current?.scrollIntoView?.({ block: 'start' })
    turning.current = false
  }, [page])
  return <>
    <div ref={root} className={paged ? 'scan paged' : 'scan'}>
      <div className="scan-tools">
        <span>{scan.caption ?? '原书'}{paged && ` · 第 ${page} 页`}</span>
        <span className="scan-actions">
          {lines && <button type="button" onClick={() => text.current?.scrollIntoView?.({ block: 'start' })}>译文 ↓</button>}
          <button type="button" onClick={() => setZoom(!zoom)}>{zoom ? '缩小' : '放大'}</button>
        </span>
      </div>
      <div key={page} className={'scan-frame' + (zoom ? ' zoom' : '')}>
        <img loading="lazy" alt={scan.caption ?? '原书页面'} src={pageImage(scan.book, page)} />
      </div>
      {lines && <div className="page-text" ref={text}>
        <PageText scan={scan} page={page} />
      </div>}
      {page === end && children}
      {page === end && continuation && <div className="reading-end">
        <button type="button" onClick={() => following.current?.scrollIntoView?.({ block: 'start' })}>继续往下读 ↓</button>
      </div>}
      {paged && <nav className="pager" aria-label="讲解翻页">
        <button type="button" disabled={page === scan.page} onClick={() => turn(page - 1)}>
          <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" /></svg>上一页
        </button>
        <span aria-live="polite" aria-atomic="true">{page - scan.page + 1} / {end - scan.page + 1}</span>
        <button type="button" disabled={page === end} onClick={() => turn(page + 1)}>
          下一页<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M9 5l7 7-7 7" /></svg>
        </button>
      </nav>}
    </div>
    {/* Keep subsequent answers mounted while the reader looks back. */}
    {continuation && <div ref={following} hidden={page !== end}>{continuation}</div>}
  </>
}
