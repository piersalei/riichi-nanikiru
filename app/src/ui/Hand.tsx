import { tileName } from '../engine/tiles.ts'
import { Tile, Tiles } from './Tile'

type Props = { tag?: string; hand: string[]; draw: string; melds: string[][]; selected: number | null; answerAt?: number | null; onSelect?: (i: number) => void }

/** The hand with the drawn tile last. Selection is by position, so equal tiles stay independent. */
export function Hand({ tag, hand, draw, melds, selected, answerAt, onSelect }: Props) {
  const all = draw ? [...hand, draw] : hand
  const open = melds.filter((m) => m.length)
  return (
    <div className="hand-wrap">
      <div className="hand" role="group" aria-label="手牌">
        {all.map((t, i) => (
          <button key={i} type="button" disabled={!onSelect || (tag === '出' && i === hand.length)} aria-pressed={selected === i} aria-label={tileName(t) + (i === hand.length ? '，' + (tag ?? '摸') + '牌' : '')}
            className={['pick', selected === i && 'on', answerAt === i && 'ans', i === hand.length && 'draw', i % 7 === 0 && 'first', i % 7 === 6 && 'last'].filter(Boolean).join(' ')}
            onClick={() => onSelect?.(i)}>
            <Tile t={t} />
            {i === hand.length && <span className="tag">{tag ?? '摸'}</span>}
          </button>
        ))}
      </div>
      {open.length > 0 && <div className="melds"><span>副露</span>{open.map((m, i) => <Tiles key={i} ts={m} />)}</div>}
    </div>
  )
}
