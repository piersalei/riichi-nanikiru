import { Capacitor } from '@capacitor/core'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { applySyncSnapshot, exportSnapshot } from '../study/store'
import {
  ackDesktopPair,
  checkDesktopServer,
  closeDesktopPair,
  isFileProtocol,
  openDesktopPair,
  pollDesktopPair,
  syncFromPhone,
  type PairOpenResult,
  type SyncMode,
} from '../study/sync'

type Props = {
  bookIds: string[]
  onSynced: () => void
  modeOverride?: 'host' | 'client' | 'file'
}

type Msg = { text: string; bad?: boolean } | null

const MODES: [SyncMode, string][] = [
  ['merge', '双向合并'],
  ['phone-to-desktop', '手机 → 电脑'],
  ['desktop-to-phone', '电脑 → 手机'],
]

function hostDoneText(mode: SyncMode, changedDesktop: number, changedPhone: number): string {
  if (mode === 'desktop-to-phone') {
    return changedPhone > 0 ? `已将电脑进度同步到手机（更新 ${changedPhone} 本书）。` : '已同步，手机进度已与电脑一致。'
  }
  if (mode === 'phone-to-desktop') {
    return changedDesktop > 0 ? `已从手机接收进度（更新 ${changedDesktop} 本书）。` : '已同步，两边进度已一致。'
  }
  return changedDesktop > 0 ? `双向同步完成（本机更新 ${changedDesktop} 本书）。` : '双向同步完成，两边进度已一致。'
}

function clientDoneText(mode: SyncMode, changedDesktop: number, changedPhone: number): string {
  if (mode === 'phone-to-desktop') {
    return changedDesktop > 0 ? `已将手机进度同步到电脑（更新 ${changedDesktop} 本书）。` : '已同步，电脑进度已与手机一致。'
  }
  if (mode === 'desktop-to-phone') {
    return changedPhone > 0 ? `已从电脑同步进度（更新 ${changedPhone} 本书）。` : '已同步，两边进度已一致。'
  }
  return changedPhone > 0 ? `双向同步完成（本机更新 ${changedPhone} 本书）。` : '双向同步完成，两边进度已一致。'
}

export function SyncPanel({ bookIds, onSynced, modeOverride }: Props) {
  const autoCheck = !modeOverride && !Capacitor.isNativePlatform() && !isFileProtocol()
  const [detected, setDetected] = useState<'checking' | 'host' | 'client'>('checking')
  const [pair, setPair] = useState<PairOpenResult | null>(null)
  const [altIdx, setAltIdx] = useState(0)
  const [code, setCode] = useState('')
  const [syncMode, setSyncMode] = useState<SyncMode>('merge')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState<Msg>(null)
  const pairIdRef = useRef<string | null>(null)
  const bookIdsRef = useRef(bookIds)
  const onSyncedRef = useRef(onSynced)

  useEffect(() => {
    bookIdsRef.current = bookIds
    onSyncedRef.current = onSynced
  }, [bookIds, onSynced])

  useEffect(() => {
    if (!autoCheck) return
    let cancelled = false
    void checkDesktopServer().then((ok) => {
      if (!cancelled) setDetected(ok ? 'host' : 'client')
    })
    return () => { cancelled = true }
  }, [autoCheck])

  useEffect(() => {
    return () => {
      if (pairIdRef.current) {
        const id = pairIdRef.current
        pairIdRef.current = null
        void closeDesktopPair(id)
      }
    }
  }, [])

  const pairId = pair?.id
  useEffect(() => {
    if (!pairId) return
    let cancelled = false
    let inFlight = false
    const timer = setInterval(() => {
      if (cancelled || inFlight) return
      inFlight = true
      void pollDesktopPair(pairId)
        .then(async (res) => {
          if (cancelled) return
          if (res.status === 'done') {
            clearInterval(timer)
            pairIdRef.current = null
            if (res.mode !== 'desktop-to-phone') {
              await applySyncSnapshot(res.snapshot, bookIdsRef.current)
              onSyncedRef.current()
            }
            await ackDesktopPair(pairId)
            if (cancelled) return
            setPair(null)
            setMsg({ text: hostDoneText(res.mode, res.changedDesktop, res.changedPhone) })
          } else if (res.status === 'expired' || res.status === 'closed') {
            clearInterval(timer)
            pairIdRef.current = null
            setPair(null)
            setMsg({ text: '对接已过期，如需同步请重新开启。', bad: true })
          }
        })
        .catch(() => undefined)
        .finally(() => { inFlight = false })
    }, 600)
    return () => {
      cancelled = true
      clearInterval(timer)
    }
  }, [pairId])

  const role: 'checking' | 'host' | 'client' | 'file' = modeOverride
    ?? (Capacitor.isNativePlatform() ? 'client' : isFileProtocol() ? 'file' : detected)

  const startPair = async () => {
    setBusy(true)
    setMsg(null)
    try {
      const opened = await openDesktopPair(exportSnapshot(bookIds))
      pairIdRef.current = opened.id
      setAltIdx(0)
      setPair(opened)
    } catch (e) {
      setMsg({ text: (e as Error).message, bad: true })
    } finally {
      setBusy(false)
    }
  }

  const cancelPair = () => {
    const id = pairIdRef.current
    pairIdRef.current = null
    setPair(null)
    if (id) void closeDesktopPair(id)
    setMsg(null)
  }

  const submitClient = async (e?: FormEvent) => {
    e?.preventDefault()
    if (busy) return
    setBusy(true)
    setMsg(null)
    try {
      const res = await syncFromPhone(code, syncMode, exportSnapshot(bookIds))
      if (syncMode !== 'phone-to-desktop') {
        await applySyncSnapshot(res.snapshot, bookIds)
        onSynced()
      }
      setMsg({ text: clientDoneText(syncMode, res.changedDesktop, res.changedPhone) })
    } catch (err) {
      setMsg({ text: (err as Error).message, bad: true })
    } finally {
      setBusy(false)
    }
  }

  if (role === 'checking') return null

  if (role === 'file') {
    return <p className="sync-note">从「何切.command」（Windows 用「何切.bat」）打开电脑版，即可与手机局域网同步。</p>
  }

  if (role === 'host') {
    const active = pair?.alternates[altIdx] ?? (pair ? { ip: pair.ip, code: pair.code, iface: '' } : null)
    return (
      <div className="sync-box">
        {pair && active ? (
          <>
            <div className="sync-code" aria-label="对接号">{active.code}</div>
            <p className="sync-meta">{active.ip}:{pair.port} · 等待手机连接…（5 分钟内有效）</p>
            {pair.alternates.length > 1 && (
              <div className="filters sync-alts" role="group" aria-label="选择网卡">
                {pair.alternates.map((alt, i) => (
                  <button key={alt.ip} type="button" aria-pressed={i === altIdx} onClick={() => setAltIdx(i)}>
                    {alt.iface} · {alt.ip}
                  </button>
                ))}
              </div>
            )}
            <button type="button" className="secondary" onClick={cancelPair}>取消对接</button>
          </>
        ) : (
          <button type="button" className="primary" onClick={startPair} disabled={busy}>{busy ? '正在开启…' : '开始对接'}</button>
        )}
        {msg && <p className={`hint${msg.bad ? ' bad' : ''}`} role="status">{msg.text}</p>}
      </div>
    )
  }

  return (
    <form className="sync-box" onSubmit={submitClient}>
      <input
        className="sync-input"
        type="text"
        aria-label="对接号"
        placeholder="输入电脑上的对接号，如 K7M-3P9"
        value={code}
        onChange={(e) => setCode(e.target.value)}
        autoComplete="off"
        autoCorrect="off"
        autoCapitalize="characters"
        spellCheck={false}
      />
      <div className="filters" role="group" aria-label="同步方向">
        {MODES.map(([k, label]) => (
          <button key={k} type="button" aria-pressed={syncMode === k} onClick={() => setSyncMode(k)}>{label}</button>
        ))}
      </div>
      <button type="submit" className="primary" disabled={busy}>{busy ? '正在同步…' : '连接并同步'}</button>
      {msg && <p className={`hint${msg.bad ? ' bad' : ''}`} role="status">{msg.text}</p>}
    </form>
  )
}
