import { tileName } from '../engine/tiles.ts'

const files = import.meta.glob<string>('../tiles/*.svg', { eager: true, query: '?url', import: 'default' })
const ART: Record<string, string> = Object.fromEntries(Object.entries(files).map(([path, url]) => [path.slice(-6, -4), url]))

/** Decoded once at start and kept, so hands do not appear face by face. */
const loaded = Object.values(ART).map((url) => Object.assign(new Image(), { src: url }))
export const artReady = () => Promise.allSettled(loaded.map((i) => i.decode()))

// The faces are drawn right up to the border of their 3:4 box, so they are shrunk to leave a white rim.
const RIM = 0.86
const W = 62 * RIM
const H = (W * 4) / 3

export function Tile({ t, className = '' }: { t: string; className?: string }) {
  return (
    <svg className={`tile ${className}`} viewBox="0 0 64 89" role="img" aria-label={t === 'back' ? '背面' : tileName(t)}>
      <rect x="1" y="4" width="62" height="84" rx="8" className="side" />
      <rect x="1" y="1" width="62" height="83" rx="8" className="face" />
      {t === 'back' && <rect x="7" y="7" width="50" height="71" rx="4" className="back" />}
      {ART[t] && <image href={ART[t]} x={32 - W / 2} y={42.5 - H / 2} width={W} height={H} />}
    </svg>
  )
}

export const Tiles = ({ ts, className = '' }: { ts: string[]; className?: string }) => (
  <span className={`tiles ${className}`}>{ts.map((t, i) => <Tile key={i} t={t} />)}</span>
)
