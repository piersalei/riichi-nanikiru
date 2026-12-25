import { useState } from 'react'
import { allTiles, kanName, type Problem } from '../book'
import { doraOf, kind, sameKind, tileName } from '../engine/tiles'
import { grade, type Grade } from '../study/session'
import { ScanReader } from './ScanReader'
import { Segs, Text } from './Text'
import { Hand } from './Hand'
import { Tile, Tiles } from './Tile'

export type Reply = { result: Grade; choice: string; kan: boolean; picked: string[] }

const sameSet = (a: string[], b: string[]) => a.length === b.length && a.every((t) => b.some((x) => sameKind(x, t)))
const SUITS = ['m', 'p', 's', 'z']

/** State of one question: cut a tile, declare a kan, or name every waiting tile. */
export function useQuestion(p: Problem, onReply: (r: Reply) => void) {
  const [revealed, reveal] = useState(false)
  const [option, select] = useState<number | null>(null)
  const [sel, setSel] = useState<number | null>(null)
  const [kan, setKan] = useState(false)
  const [picked, setPicked] = useState<string[]>([])
  const [reply, setReply] = useState<Reply | null>(null)
  const all = allTiles(p)
  const pick = sel === null ? null : all[sel]
  const canKan = p.tag !== '出' && pick !== null && p.hand.length + p.melds.length * 3 >= 13 && (all.filter((t) => kind(t) === kind(pick)).length === 4 || kanName(p, pick) === '加杠')
  const done = (r: Reply) => { setReply(r); onReply(r) }
  return {
    option, select, revealed, reveal,
    assess: (ok: boolean) => done({ result: ok ? 'right' : 'wrong', choice: '', kan: false, picked: [] }),
    p, all, sel, kan: kan && canKan, canKan, pick, picked, reply,
    choose: (i: number) => { setSel(sel === i ? null : i); setKan(false) },
    toggleKan: () => setKan(!kan),
    toggle: (t: string) => setPicked(picked.includes(t) ? picked.filter((x) => x !== t) : [...picked, t]),
    ready: p.choices ? option !== null : p.ask ? picked.length > 0 : pick !== null,
    confirm: () => {
      if (p.choices && option !== null) return done({ result: option === p.pick ? 'right' : 'wrong', choice: p.choices[option], kan: false, picked: [] })
      if (p.ask) return done({ result: sameSet(picked, p.tiles!) ? 'right' : 'wrong', choice: '', kan: false, picked })
      if (pick !== null) done({ result: grade(p, pick, kan && canKan), choice: pick, kan: kan && canKan, picked })
    },
  }
}
export type Q = ReturnType<typeof useQuestion>

/** `image` is off where the original page is shown beside the question. */
export function QuestionBody({ q, image = true }: { q: Q; image?: boolean }) {
  const { p, reply } = q
  const suits = SUITS.filter((s) => [...p.hand, ...(p.tiles ?? [])].some((t) => t[1] === s))
  return (
    <>
      <div className="info">
        {p.round && <span>{p.round}</span>}{p.seat && <span>{p.seat}家</span>}{p.turn > 0 && <span>{p.turn} 巡目</span>}
        {p.riichi && <span>已立直</span>}
        {p.doraTile && <span className="dora">宝牌 <Tile t={p.doraTile} /></span>}
        {p.dora.length > 0 && <span className="dora">宝牌指示 {p.dora.map((t, i) => <Tile key={i} t={t} />)}{reply && <>宝牌 {p.dora.map((t, i) => <Tile key={i} t={doraOf(t)} />)}</>}</span>}
      </div>
      {p.state && <p className="explain">{p.state.split(/([0-9][mpsz])/).map((s,i) => i % 2 ? <Tile key={i} t={s} /> : s)}</p>}
      {p.prompt?.map((line,i) => <Text key={i} segs={line} lang="zh" />)}
      {image && p.scan && !p.hand.length && <ScanReader scan={p.scan} />}
      {p.ask ? (
        <>
          <p className="ask">{p.ask === 'wait' ? '听哪些牌？全部选出来。' : '摸到哪些牌能听牌？全部选出来。'}</p>
          <div className="static-hand"><Tiles ts={p.hand} /></div>
          <div className="palette" role="group" aria-label="选牌">{suits.map((s) => (
            <div key={s}>{Array.from({ length: s === 'z' ? 7 : 9 }, (_, i) => {
              const t = `${i + 1}${s}`, on = q.picked.includes(t), hit = p.tiles!.includes(t)
              return <button key={t} type="button" disabled={!!reply} aria-pressed={on} aria-label={tileName(t)} className={['choice', on && 'on', reply && hit && 'hit', reply && on && !hit && 'miss'].filter(Boolean).join(' ')} onClick={() => q.toggle(t)}><Tile t={t} /></button>
            })}</div>
          ))}</div>
        </>
      ) : p.hand.length > 0 && <Hand tag={p.tag} hand={p.hand} draw={p.draw} melds={p.melds} selected={q.sel} answerAt={reply ? q.all.lastIndexOf(p.answer) : null} onSelect={reply || p.open || p.choices ? undefined : q.choose} />}
      {image && p.scan && p.hand.length > 0 && <details className="original" open={p.scan.expanded}><summary>原题与局况</summary><ScanReader scan={p.scan} /></details>}
      {p.choices && <div className="decisions">{p.choices.map((v,i) =>
        <button key={i} type="button" disabled={!!reply} aria-pressed={q.option === i} className={'secondary' + ((reply ? i === p.pick : q.option === i) ? ' on' : '')} onClick={() => q.select(i)}>{v}</button>
      )}</div>}
      {p.open && q.revealed && !reply && <p className="point">参考答案　<Segs segs={p.say!} /></p>}
    </>
  )
}

export function ConfirmButtons({ q }: { q: Q }) {
  if (q.p.open) return q.revealed
    ? <><button type="button" className="secondary" onClick={() => q.assess(false)}>再练一次</button><button type="button" className="primary" onClick={() => q.assess(true)}>答对了</button></>
    : <button type="button" className="primary" onClick={() => q.reveal(true)}>查看答案</button>
  if (q.p.choices) return <button type="button" className="primary" disabled={!q.ready} onClick={q.confirm}>确认选择</button>
  return (
    <>
      {q.canKan && <button type="button" className={`secondary ${q.kan ? 'on' : ''}`} aria-pressed={q.kan} onClick={q.toggleKan}>{kanName(q.p, q.pick!)}</button>}
      <button type="button" className="primary" disabled={!q.ready} onClick={q.confirm}>
        {q.p.ask ? (q.ready ? `确定，选了 ${q.picked.length} 种` : '把牌都选出来') : q.pick ? `确定${q.kan ? kanName(q.p, q.pick) : '切'} ${tileName(q.pick)}` : '选一张要切的牌'}
      </button>
    </>
  )
}

const HEAD = { right: '正确', 'right-red': '正确，但要留意赤五', 'right-alt': '正确，另一种解法', wrong: '再想想' }
const ACT = { discard: '切', riichi: '立直，切', kan: '暗杠' }

export function Verdict({ p, reply }: { p: Problem; reply: Reply }) {
  const { result, choice, kan, picked } = reply
  if (p.open || p.choices) return <>
    <div className={`verdict ${result === 'wrong' ? 'bad' : 'good'}`}><strong>{HEAD[result]}</strong></div>
    <p className="point">参考答案　{p.choices ? p.choices[p.pick!] : <Segs segs={p.say!} />}</p>
    {result === 'wrong' && choice && <p>你的选择　{choice}</p>}
  </>
  if (p.ask) {
    const missed = p.tiles!.filter((t) => !picked.includes(t)), extra = picked.filter((t) => !p.tiles!.includes(t))
    return (
      <>
        <div className={`verdict ${result === 'wrong' ? 'bad' : 'good'}`}><strong>{HEAD[result]}</strong><span className="pair"><small>{p.ask === 'wait' ? '听' : '有效牌'} {p.tiles!.length} 种</small></span></div>
        {missed.length > 0 && <p className="hint">漏了 {missed.map(tileName).join('、')}。{extra.length > 0 && `多选了 ${extra.map(tileName).join('、')}。`}</p>}
        {!missed.length && extra.length > 0 && <p className="hint">多选了 {extra.map(tileName).join('、')}。</p>}
      </>
    )
  }
  return (
    <>
      <div className={`verdict ${result === 'wrong' ? 'bad' : 'good'}`}>
        <strong>{HEAD[result]}</strong>
        <span className="pair"><small>答案：{p.action === 'kan' ? kanName(p, p.answer) : ACT[p.action]}</small><Tile t={p.answer} />{p.alt?.map((t) => <Tile key={t} t={t} className="alt" />)}</span>
        {result !== 'right' && result !== 'right-alt' && <span className="pair"><small>你：{kan ? kanName(p, choice) : '切'}</small><Tile t={choice} /></span>}
      </div>
      {result === 'right-red' && <p className="hint">牌选对了。手里同时有普通 5 和赤 5 时，注意答案切的是{tileName(p.answer)}。</p>}
      {p.alt && <p className="hint">书里的首选是切{tileName(p.answer)}，切{p.alt.map(tileName).join('、')}也可以。</p>}
    </>
  )
}
