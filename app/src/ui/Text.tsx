import { isPaged, type Block, type Seg, type Diagram } from '../book'
import { ScanReader } from './ScanReader'
import { Tile, Tiles } from './Tile'

export function Segs({ segs }: { segs: Seg[] }) {
  return <>{segs.map((s, i) => 'text' in s ? <span key={i}>{s.text.replace(/\n{2,}/g, '\n')}</span> : 'tile' in s ? <Tile key={i} t={s.tile} /> : <Tiles key={i} ts={s.hand} />)}</>
}

export function Text({ segs, lang }: { segs: Seg[]; lang: string }) {
  const body = [...segs]
  while (body.length && 'text' in body[body.length - 1] && !(body[body.length - 1] as { text: string }).text.trim()) body.pop()
  return <p className="explain" lang={lang === 'ja' ? 'ja' : 'zh-CN'}><Segs segs={body} /></p>
}

type BlockProps = { blocks: Block[]; lang?: string; question?: (no: number) => React.ReactNode }

/** Keep the next exercise below its preceding reading, and the finish action on the last page. */
export function Blocks({ blocks, children, ...props }: BlockProps & { children?: React.ReactNode }) {
  const at = blocks.findIndex(isPaged)
  const reading = blocks[at]
  const more = at >= 0 && at + 1 < blocks.length
  return <>
    <Paragraphs {...props} blocks={at < 0 ? blocks : blocks.slice(0, at)} />
    {reading && 'scan' in reading
      ? <ScanReader scan={reading.scan} continuation={more && <Blocks {...props} blocks={blocks.slice(at + 1)}>{children}</Blocks>}>
          {!more && children}
        </ScanReader>
      : children}
  </>
}

/** Paragraphs, tables and key points of a lesson. `question` draws the examples. */
function Paragraphs({ blocks, lang = 'zh', question }: BlockProps) {
  return <>{blocks.map((b, i) => {
    if ('scan' in b) return <ScanReader key={i} scan={b.scan} />
    if ('show' in b) return <Figure key={i} d={b.show} />
    if ('h' in b) return <h2 className="subhead explain" key={i}><Segs segs={b.h} /></h2>
    if ('aside' in b) return <p className="explain aside" key={i}><Segs segs={b.aside} /></p>
    if ('p' in b) return <Text key={i} segs={b.p} lang={lang} />
    if ('point' in b) return <p key={i} className="point" lang={lang === 'ja' ? 'ja' : 'zh-CN'}><Segs segs={b.point} /></p>
    if ('table' in b) return <div key={i} className="table"><table><tbody>{b.table.map((r, j) => <tr key={j}>{r.map((c, k) => <td key={k}><Segs segs={c} /></td>)}</tr>)}</tbody></table></div>
    if ('open' in b) return <div key={i} className="open"><small>例题（书中没有标准答案）{b.dora.length > 0 && <> 宝牌指示 <Tiles ts={b.dora} /></>}</small><Tiles ts={b.open} /></div>
    return question ? <div key={i}>{question(b.q)}</div> : null
  })}</>
}

export const Original = ({ children }: { children: React.ReactNode }) => (
  <details className="original"><summary>日文原文</summary>{children}</details>
)

function Figure({ d }: { d: Diagram }) {
  return <div className="figure">
    <div className="info">{d.label && <b>{d.label}</b>}{d.round} {d.seat && d.seat + '家'} {d.turn ? d.turn + '巡' : ''}
      {d.doraTile && <span className="dora">宝牌 <Tile t={d.doraTile} /></span>}</div>
    {d.info && <div className="explain">{d.info.split(/([0-9][mpsz])/).map((s,i) => i%2 ? <Tile key={i} t={s} /> : s)}</div>}
    {d.river && <div className="river">{d.river.map((t,i) => <Tile key={i} t={t} className={i === d.riichiAt ? 'sideways' : ''} />)}</div>}
    {d.groups ? d.groups.map((g,i) => <Tiles key={i} ts={g} />) : d.hand && <div className="strip"><Tiles ts={d.hand} />{d.draw && <span>{d.tag}<Tile t={d.draw} /></span>}</div>}
    {d.melds?.map((m,i) => <Tiles key={i} ts={m} />)}
  </div>
}
