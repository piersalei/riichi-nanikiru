import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'
import { hydrate } from './study/persist'
import { artReady } from './ui/Tile'
import './styles.css'

Promise.allSettled([hydrate(), artReady()]).then(() => createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>))
