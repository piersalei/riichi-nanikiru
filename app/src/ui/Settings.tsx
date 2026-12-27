import { useRef, useState } from 'react'
import type { Book } from '../book'
import { METRICS, type Metric } from '../study/push'
import { exportProgress, importProgress, type Settings as S } from '../study/store'
import { today } from '../study/srs'
import { saveFile } from './files'
import { SyncPanel } from './SyncPanel'

type Props = { books: Book[]; settings: S; onChange: (s: S) => void; onImported: () => void; onExit: () => void }

export function Settings({ books, settings, onChange, onImported, onExit }: Props) {
  const [msg, setMsg] = useState('')
  const file = useRef<HTMLInputElement>(null)
  const ids = books.map((b) => b.id)
  const step = (d: number) => onChange({ ...settings, newPerDay: Math.min(100, Math.max(0, settings.newPerDay + d)) })
  const load = async (f?: File) => {
    if (!f) return
    try { const n = importProgress(await f.text(), ids); onImported(); setMsg(`已导入 ${n} 本书的进度。`) } catch (e) { setMsg((e as Error).message) }
    if (file.current) file.current.value = ''
  }
  const save = async () => {
    try { setMsg(await saveFile(`何切进度-${today()}.json`, exportProgress(ids))) } catch { setMsg('没有导出，请重试。') }
  }
  return (
    <main className="screen settings">
      <header className="bar-top"><button type="button" className="icon" aria-label="返回" onClick={onExit}><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" /></svg></button><div className="title"><b>设置</b></div><span className="icon" /></header>
      <div className="body">
        <div className="item"><div><b>每天新题</b><span>每本书分别计算</span></div><div className="stepper"><button type="button" aria-label="减少" onClick={() => step(-5)}>−</button><output>{settings.newPerDay}</output><button type="button" aria-label="增加" onClick={() => step(5)}>+</button></div></div>
        <div className="item"><div><b>押引按什么判断</b><span>{METRICS[settings.metric].about}</span></div><div className="filters">{(Object.keys(METRICS) as Metric[]).map((m) => <button key={m} type="button" aria-pressed={settings.metric === m} onClick={() => onChange({ ...settings, metric: m })}>{METRICS[m].name}</button>)}</div></div>
        <div className="item"><div><b>外观</b></div><div className="filters">{([['auto', '跟随系统'], ['light', '浅色'], ['dark', '深色']] as const).map(([k, v]) => <button key={k} type="button" aria-pressed={settings.theme === k} onClick={() => onChange({ ...settings, theme: k })}>{v}</button>)}</div></div>
        <div className="item"><div><b>局域网同步</b><span>手机和电脑在同一 Wi-Fi 下通过对接号同步</span></div></div>
        <SyncPanel bookIds={ids} onSynced={onImported} />
        <div className="item"><div><b>学习进度</b><span>换设备前先导出，导入会替换同一本书的进度</span></div></div>
        <div className="two"><button type="button" className="secondary" onClick={save}>导出进度</button><button type="button" className="secondary" onClick={() => file.current?.click()}>导入进度</button></div>
        <input ref={file} type="file" accept=".json,application/json" hidden onChange={(e) => load(e.target.files?.[0])} />
        {msg && <p className="hint" role="status">{msg}</p>}
        <p className="fine">题目与讲解整理自各本原书，版权归原作者和出版社所有，仅供学习交流，请勿商用。译文大多是机器翻译，发现错误欢迎到 GitHub 反馈。</p>
      </div>
    </main>
  )
}
