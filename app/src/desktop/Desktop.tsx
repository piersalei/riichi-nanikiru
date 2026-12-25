import { useCallback, useEffect, useState } from 'react'
import { loadBooks, type Book } from '../book'
import { startSession } from '../study/session'
import { today } from '../study/srs'
import { loadProgress, loadSettings, saveProgress, saveSettings, type Progress, type Settings as S } from '../study/store'
import { Lesson } from '../ui/Lesson'
import { listed } from '../ui/listed'
import { Settings } from '../ui/Settings'
import { deckOf } from '../ui/shelf'
import { Drill } from './Drill'
import { useKeys } from './keys'
import { Reading } from './Reading'
import { Shelf } from './Shelf'
import { firstTab, Sidebar, type Tab } from './Sidebar'

type View = { at: 'shelf' | 'settings' } | { at: 'practice'; book: string } | { at: 'lesson' | 'single'; book: string; no: number }
type All = Record<string, Progress>

const FOLD = 'qiepai:side-folded'
const readAll = (books: Book[]): All => Object.fromEntries(books.map((b) => [b.id, loadProgress(b.id)]))

export function Desktop() {
  const [books, setBooks] = useState<Book[] | null>(null)
  const [all, setAll] = useState<All>({})
  const [settings, setSettings] = useState<S>(loadSettings)
  const [view, setView] = useState<View>({ at: 'shelf' })
  const [tab, setTab] = useState<Tab>('lessons')
  const [round, setRound] = useState(0)
  const [folded, setFolded] = useState(() => localStorage.getItem(FOLD) === '1')
  useKeys()

  useEffect(() => { void loadBooks().then((b) => { setAll(readAll(b)); setBooks(b) }) }, [])
  useEffect(() => { document.documentElement.dataset.theme = settings.theme }, [settings.theme])
  // Views live in browser history. The phone layout keeps its own states there, so these are wrapped to stay apart.
  useEffect(() => {
    history.replaceState({ desk: { at: 'shelf' } }, '')
    const back = (e: PopStateEvent) => setView(e.state?.desk ?? { at: 'shelf' })
    addEventListener('popstate', back)
    return () => removeEventListener('popstate', back)
  }, [])
  // Each save writes a whole book, so a second tab must pick up what this one saved before it writes again.
  useEffect(() => {
    if (!books) return
    const sync = () => { setAll(readAll(books)); setSettings(loadSettings()) }
    addEventListener('storage', sync)
    return () => removeEventListener('storage', sync)
  }, [books])

  const open = useCallback((v: View) => { history.pushState({ desk: v }, ''); setView(v) }, [])
  const change = (s: S) => { setSettings(s); saveSettings(s) }
  const update = (p: Progress) => { setAll((a) => ({ ...a, [p.book]: p })); saveProgress(p) }
  if (!books) return null

  const shelf = () => open({ at: 'shelf' })
  const lesson = (b: Book, no: number) => open({ at: 'lesson', book: b.id, no })
  const practise = (b: Book, s = settings, p = all[b.id]) => {
    update(startSession(deckOf(b, s.pushType), p, today(), b.kind === 'course' ? 0 : s.newPerDay))
    setRound(round + 1)
    open({ at: 'practice', book: b.id })
  }
  const enter = (b: Book) => {
    change({ ...settings, book: b.id })
    setTab(firstTab(b))
    if (b.kind === 'course') lesson(b, (b.lessons.find((l) => !all[b.id].read?.includes(l.no)) ?? b.lessons[0]).no)
    else practise(b)
  }

  if (view.at === 'settings') return <div className="plain-page"><button type="button" className="back" onClick={shelf}>‹ 全部书</button><Settings books={books} settings={settings} onChange={change} onExit={() => history.back()} onImported={() => setAll(readAll(books))} /></div>
  const book = 'book' in view ? books.find((b) => b.id === view.book) : undefined
  if (view.at === 'shelf' || !book) return <Shelf books={books} all={all} settings={settings} onOpen={enter} onSettings={() => open({ at: 'settings' })} />

  const progress = all[book.id]
  const single = (no: number) => open({ at: 'single', book: book.id, no })
  const fold = (f: boolean) => { setFolded(f); localStorage.setItem(FOLD, f ? '1' : '0') }
  const following = (no: number) => {
    const list = tab === 'lessons' ? book.problems : listed(book, progress, tab)
    single((list[list.findIndex((p) => p.no === no) + 1] ?? list[0] ?? { no }).no)
    setRound(round + 1)
  }

  const main = () => {
    if (view.at === 'lesson' && book.kind === 'course') {
      const at = book.lessons.findIndex((l) => l.no === view.no), l = book.lessons[at], next = book.lessons[at + 1]
      const key = `${book.id}-${l.no}`
      if (l.zh.some((b) => 'scan' in b)) return <Reading key={key} book={book} lesson={l} last={!next} progress={progress} onProgress={update} onFinish={() => (next ? lesson(book, next.no) : shelf())} />
      return <div className="text-lesson"><Lesson key={key} book={book} no={l.no} progress={progress} onProgress={update} onExit={shelf} onOpen={(no) => lesson(book, no)} /></div>
    }
    const no = view.at === 'single' ? view.no : undefined
    return <Drill key={`${book.id}-${view.at}-${no}-${round}`} book={book} progress={progress} onProgress={update} metric={settings.metric} single={no} onNext={following} onLesson={(n) => lesson(book, n)} onHome={shelf} />
  }
  return (
    <div className={`shell ${folded ? 'folded' : ''}`}>
      {folded ? <button type="button" className="unfold" aria-label="展开左栏" title="展开左栏" onClick={() => fold(false)}>»</button>
        : <Sidebar book={book} progress={progress} settings={settings} tab={tab} onTab={setTab}
          lesson={view.at === 'lesson' ? view.no : undefined} problem={view.at === 'single' ? view.no : undefined} practising={view.at === 'practice'}
          onLesson={(no) => lesson(book, no)} onProblem={single} onStart={() => practise(book)}
          onType={(pushType) => { const s = { ...settings, pushType }; change(s); practise(book, s, { ...progress, session: null }) }}
          onShelf={shelf} onSettings={() => open({ at: 'settings' })} onFold={() => fold(true)} />}
      {main()}
    </div>
  )
}
