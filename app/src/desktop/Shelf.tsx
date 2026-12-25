import type { Book } from '../book'
import type { Progress, Settings } from '../study/store'
import { coverImage } from '../ui/paths'
import { about, booksIn, doneOf, queueOf, shelfGroups } from '../ui/shelf'
import { Tiles } from '../ui/Tile'

export const Meter = ({ share }: { share: number }) => <span className="meter" aria-hidden="true"><i className="solid" style={{ width: `${share * 100}%` }} /></span>

/** The simulated push data has no printed cover, so it gets a plain one. */
export const Cover = ({ book }: { book: Book }) => book.kind === 'push'
  ? <span className="cover plain" aria-hidden="true"><Tiles ts={['5m', '0p', '5s']} /></span>
  : <img className="cover" src={coverImage(book.id)} alt="" loading="lazy" />

type Props = { books: Book[]; all: Record<string, Progress>; settings: Settings; onOpen: (book: Book) => void; onSettings: () => void }

export function Shelf({ books, all, settings, onOpen, onSettings }: Props) {
  const last = books.find((b) => b.id === settings.book)
  return (
    <main className="shelf-page">
      <header>
        <h1>何切</h1><Tiles ts={['3m', '4p', '0s']} />
        <span className="gap" />
        {last && <button type="button" className="primary" onClick={() => onOpen(last)}>接着学：{last.title}</button>}
        <button type="button" className="secondary" onClick={onSettings}>设置</button>
      </header>
      <div className="shelves">
        {shelfGroups.map((group) => {
          const entries = booksIn(group, books)
          return entries.length > 0 && (
            <section key={group.name}>
              <h2>{group.name}</h2>
              <div className="row" role="group" aria-label={group.name}>
                {entries.map((b) => {
                  const { text, share } = doneOf(b, all[b.id]), { due } = queueOf(b, all[b.id], settings)
                  const started = all[b.id].read?.length || Object.keys(all[b.id].cards).length
                  return (
                    <button key={b.id} type="button" onClick={() => onOpen(b)}>
                      <Cover book={b} />
                      <b>{b.title}</b>
                      <small>{started ? text : about(b)}</small>
                      {started && share !== undefined ? <Meter share={share} /> : null}
                      {due > 0 && <em>待复习 {due}</em>}
                    </button>
                  )
                })}
              </div>
            </section>
          )
        })}
      </div>
    </main>
  )
}
