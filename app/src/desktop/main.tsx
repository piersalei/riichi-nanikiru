import { StrictMode, useSyncExternalStore } from 'react'
import { createRoot } from 'react-dom/client'
import App from '../App'
import { connectDesktopAlive } from '../study/sync'
import { artReady } from '../ui/Tile'
import '../styles.css'
import './desktop.css'
import { Desktop } from './Desktop'

const wide = matchMedia('(min-width: 1000px)')
const watch = (changed: () => void) => { wide.addEventListener('change', changed); return () => wide.removeEventListener('change', changed) }

/** A narrow window gets the phone layout. Both read and write the same progress. */
// oxlint-disable-next-line react/only-export-components
const Root = () => (useSyncExternalStore(watch, () => wide.matches) ? <Desktop /> : <App />)

connectDesktopAlive()
void artReady().then(() => createRoot(document.getElementById('root')!).render(<StrictMode><Root /></StrictMode>))
