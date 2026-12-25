import { App as Native } from '@capacitor/app'
import { Capacitor } from '@capacitor/core'
import { useCallback, useEffect, useState } from 'react'
import { loadBooks, type Book } from './book'
import { startSession } from './study/session'
import { today } from './study/srs'
import { loadProgress, loadSettings, saveProgress, saveSettings, type Progress, type Settings as S } from './study/store'
import { Home } from './ui/Home'
import { Lesson } from './ui/Lesson'
import { List } from './ui/List'
import { Practice } from './ui/Practice'
import { Settings } from './ui/Settings'
import { deckOf } from './ui/shelf'

type View = { at: 'home' | 'practice' | 'list' | 'settings' } | { at: 'single' | 'lesson'; no: number }

export default function App() {
  const [books, setBooks] = useState<Book[] | null>(null)
  const [settings, setSettings] = useState<S>(loadSettings)
  const [progress, setProgress] = useState<Progress | null>(null)
  const [view, setView] = useState<View>({ at: 'home' })
  const book = books?.find((b) => b.id === settings.book) ?? books?.[0]

  useEffect(() => { loadBooks().then(setBooks) }, [])
  useEffect(() => { if (book) setProgress(loadProgress(book.id)) }, [book])
  useEffect(() => { document.documentElement.dataset.theme = settings.theme }, [settings.theme])
  // Screens live in browser history so the Android back button returns to the previous one.
  useEffect(() => {
    history.replaceState({ at: 'home' }, '')
    const back = (e: PopStateEvent) => setView(e.state ?? { at: 'home' })
    addEventListener('popstate', back)
    return () => removeEventListener('popstate', back)
  }, [])
  useEffect(() => {
    if (!Capacitor.isNativePlatform()) return
    const sub = Native.addListener('backButton', () => { if ((history.state?.at ?? 'home') === 'home') void Native.minimizeApp(); else history.back() })
    return () => { void sub.then((s) => s.remove()) }
  }, [])
  const open = useCallback((v: View) => { history.pushState(v, ''); setView(v) }, [])
  const back = () => history.back()

  const change = (s: S) => { setSettings(s); saveSettings(s) }
  const update = (p: Progress) => { setProgress(p); saveProgress(p) }

  if (!books) return null
  if (!book) return <main className="screen done-screen"><h1>还没有题库</h1><p>把题库 JSON 放进 books 目录，然后重新构建。</p></main>
  if (!progress || progress.book !== book.id) return null

  const lesson = (no: number) => open({ at: 'lesson', no })
  const replace = (v: View) => { history.replaceState(v, ''); setView(v) }
  if (view.at === 'lesson' && book.kind === 'course') return <Lesson key={view.no} book={book} no={view.no} progress={progress} onProgress={update} onExit={back} onOpen={(no) => replace({ at: 'lesson', no })} />
  if (view.at === 'practice') return <Practice book={book} progress={progress} onProgress={update} onExit={back} metric={settings.metric} onLesson={lesson} />
  if (view.at === 'single') return <Practice book={book} progress={progress} onProgress={update} onExit={back} single={view.no} onSingle={(no) => replace({ at: 'single', no })} metric={settings.metric} onLesson={lesson} />
  if (view.at === 'list') return <List book={book} progress={progress} onExit={back} onOpen={(no) => open({ at: 'single', no })} onLesson={lesson} />
  if (view.at === 'settings') return <Settings books={books} settings={settings} onChange={change} onExit={back} onImported={() => setProgress(loadProgress(book.id))} />
  return <Home books={books} book={book} progress={progress} settings={settings} onBook={(id) => change({ ...settings, book: id })}
    onLesson={lesson} onType={(pushType) => { change({ ...settings, pushType }); update({ ...progress, session: null }) }}
    onStart={() => { update(startSession(deckOf(book, settings.pushType), progress, today(), book.kind === 'course' ? 0 : settings.newPerDay)); open({ at: 'practice' }) }} onList={() => open({ at: 'list' })} onSettings={() => open({ at: 'settings' })} />
}
