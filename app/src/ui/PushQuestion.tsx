import type { Push } from '../book'
import { doraOf, tileName } from '../engine/tiles'
import { edge, isNear, METRICS, type Metric, type PushGrade } from '../study/push'
import { choices, reasons, SCORES, SEATS, short, tags, value, wind } from './pushText'
import { Tile } from './Tile'

export function PushBody({ p }: { p: Push }) {
  const at = p.type === 3 ? -1 : p.hand.lastIndexOf(p.tile)
  return (
    <>
      <div className="info">
        <span>{p.sit === 0 ? '东1局' : '南1局'}</span><span>我是{wind(p, 0)}家{p.oya === 0 && '（庄）'}</span><span>{p.turn} 巡目</span>
        <span className="dora">宝牌指示 <Tile t={p.dora} />宝牌 <Tile t={doraOf(p.dora)} /></span>
      </div>
      <ul className="table-info">
        {[2, 3, 1].map((s) => {
          const r = p.riichi.find(([x]) => x === s), seen = p.seen.filter(([x]) => x === s)
          return (
            <li key={s} className={r ? 'riichi' : ''}>
              <b>{SEATS[s]}</b><span>{SCORES[p.sit][s]}{p.oya === s && ' · 庄家'}</span>
              {r && <em>第 {r[1]} 巡立直</em>}
              {seen.length > 0 && <span className="seen-tiles">舍牌里有 {seen.map(([, i, t]) => <Tile key={i} t={t} />)}</span>}
            </li>
          )
        })}
        <li><b>我</b><span>{SCORES[p.sit][0]}</span></li>
      </ul>
      <p className="ask">{p.type === 3 ? <>上家打出 <Tile t={p.call} />，吃了要切 <Tile t={p.tile} />。吃吗？</> : <>{p.type === 2 ? '现在一向听' : '听牌了'}，但要打出 <Tile t={p.tile} />。押还是弃？</>}</p>
      <div className="hand push-hand" role="group" aria-label="手牌">
        {p.hand.map((t, i) => <span key={i} className={`pick ${i === at ? 'on danger' : ''}`} aria-label={tileName(t)}><Tile t={t} /></span>)}
      </div>
    </>
  )
}

export function PushButtons({ p, onChoose }: { p: Push; onChoose: (push: boolean) => void }) {
  const [yes, no] = choices(p)
  return <><button type="button" className="secondary choice-btn" onClick={() => onChoose(true)}>{yes}</button><button type="button" className="secondary choice-btn" onClick={() => onChoose(false)}>{no}</button></>
}

const PARTS = [[0, '和牌', 'win'], [4, '流局听牌', 'ten'], [5, '流局没听', 'noten'], [3, '别家放铳', 'others'], [2, '被自摸', 'tsumo'], [1, '放铳', 'deal']] as const
const HEAD: Record<PushGrade, string> = { right: '正确', near: '两可', wrong: '再想想' }

function Strip({ title, items, me, metric }: { title: string; items: { label: string; p: Push }[]; me: Push; metric: Metric }) {
  if (items.length < 2) return null
  return (
    <div className="strip"><b>{title}</b><div>{items.map(({ label, p }) => {
      const near = isNear(p, metric), push = edge(p, metric) > 0
      return <span key={p.no} className={`${near ? 'even' : push ? 'push' : 'fold'} ${p.no === me.no ? 'me' : ''}`}><small>{label}</small>{near ? '两可' : short(p)[push ? 0 : 1]}</span>
    })}</div></div>
  )
}

export function PushAnswer({ p, push, grade, metric, turns, hans }: { p: Push; push: boolean; grade: PushGrade; metric: Metric; turns: Push[]; hans: Push[] }) {
  const names = short(p), best = edge(p, metric) > 0 ? 0 : 1
  return (
    <section className="answer" aria-live="polite">
      <div className={`verdict ${grade === 'wrong' ? 'bad' : 'good'}`}><strong>{HEAD[grade]}</strong><span className="pair"><small>答案：{grade === 'near' ? '都可以' : names[best]}</small></span><span className="pair"><small>你：{names[push ? 0 : 1]}</small></span></div>
      <h2>为什么</h2>
      {reasons(p, metric).map((s) => <p key={s}>{s}</p>)}
      <h2>两种选择的结果</h2>
      {p.res.map((r, i) => (
        <div className="outcome" key={i}>
          <b>{names[i]}</b>
          <div className="stack" role="img" aria-label={PARTS.map(([c, n]) => `${n} ${r[c]}%`).join('，')}>{PARTS.map(([c, , k]) => r[c] > 0 && <i key={k} className={k} style={{ flexGrow: r[c] }}>{r[c] >= 9 && Math.round(r[c])}</i>)}</div>
        </div>
      ))}
      <p className="legend">{PARTS.map(([, n, k]) => <span key={k}><i className={k} />{n}</span>)}</p>
      <div className="table"><table className="num"><tbody>
        <tr><td /><td>{names[0]}</td><td>{names[1]}</td><td>相差</td></tr>
        {(Object.keys(METRICS) as Metric[]).map((m) => <tr key={m} className={m === metric ? 'key' : ''}><td>{METRICS[m].name}</td><td>{value(p.res[0][METRICS[m].col], m)}</td><td>{value(p.res[1][METRICS[m].col], m)}</td><td>{value(edge(p, m), m)}</td></tr>)}
      </tbody></table></div>
      <h2>条件变一点会怎样</h2>
      <Strip title="换巡目" items={turns.map((x) => ({ label: `${x.turn} 巡`, p: x }))} me={p} metric={metric} />
      <Strip title="换打点" items={hans.map((x) => ({ label: `${x.han} 番`, p: x }))} me={p} metric={metric} />
      {turns.length < 2 && hans.length < 2 && <p>数据里没有只差一个条件的牌局。</p>}
      <h2>这一题的条件</h2>
      <p className="tags">{tags(p).map((t) => <span key={t}>{t}</span>)}</p>
      <p className="fine">数字是牌局模拟的平均结果，弃和时假设手里有 2 张现物。{METRICS[metric].name}：{METRICS[metric].about}。可以在设置里换判断标准。</p>
    </section>
  )
}
