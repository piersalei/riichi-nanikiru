import { useLayoutEffect, useRef, useState } from 'react'
import { Text } from './Text'
import type { Scan } from '../book'

export function ScanReader({ scan, children, continuation }: {
  scan: Scan
  children?: React.ReactNode
  continuation?: React.ReactNode
}) {
  const root = useRef<HTMLDivElement>(null)
  const following = useRef<HTMLDivElement>(null)
  const turning = useRef(false)
  const [page, setPage] = useState(scan.page)
  const [zoom, setZoom] = useState(false)
  const end = scan.end ?? scan.page
  const paged = end > scan.page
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
        <button type="button" onClick={() => setZoom(!zoom)}>{zoom ? '缩小' : '放大'}</button>
      </div>
      <div key={page} className={'scan-frame' + (zoom ? ' zoom' : '')}>
        <img loading="lazy" alt={scan.caption ?? '原书页面'} src={`/reader/${scan.book}/${page}.webp`} />
      </div>
      {scan.translation?.[page] && <div className="page-text">
        <small>本页正文 · 机器译文</small>
        {scan.translation[page].map((line, i) => <Text key={i} segs={line} lang="zh" />)}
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
