import { Capacitor, CapacitorHttp } from '@capacitor/core'
import type { ProgressSnapshot } from './store'

export type SyncMode = 'merge' | 'phone-to-desktop' | 'desktop-to-phone'
export type PairCandidate = { ip: string; code: string; iface: string }
export type PairOpenResult = {
  id: string
  code: string
  ip: string
  port: number
  alternates: PairCandidate[]
  expiresAt: number
}
export type PairStatusResult =
  | { status: 'waiting' | 'expired' | 'closed' }
  | { status: 'done'; mode: SyncMode; snapshot: ProgressSnapshot; changedDesktop: number; changedPhone: number }
export type PhoneSyncResult = {
  ok: true
  mode: SyncMode
  snapshot: ProgressSnapshot
  changedDesktop: number
  changedPhone: number
}

const BASE_PORT = 18787
const ALPHABET = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
const CHAR_MAP: Record<string, number> = Object.fromEntries([...ALPHABET].map((ch, i) => [ch, i]))
const CONNECT_ERROR = '连不上电脑，请确认手机和电脑在同一个 Wi-Fi，且电脑已点击「开始对接」。'

const isByte = (n: number) => Number.isInteger(n) && n >= 0 && n <= 255

function parseIpv4(ip: string): number[] | null {
  const parts = ip.split('.')
  if (parts.length !== 4 || parts.some((p) => !/^\d+$/.test(p))) return null
  const nums = parts.map(Number)
  return nums.every(isByte) ? nums : null
}

function fromBase32(str: string): number {
  let v = 0
  for (const ch of str) {
    const idx = CHAR_MAP[ch]
    if (idx === undefined) return -1
    v = v * 32 + idx
  }
  return v
}

function fold3(payload: number): number {
  let x = payload
  let out = 0
  while (x > 0) {
    out ^= x & 7
    x = Math.floor(x / 8)
  }
  return out
}

export function decodePairCode(raw: string): { ip: string; port: number; pin: number } | null {
  if (typeof raw !== 'string') return null
  const trimmed = raw.trim()
  const fallback = /^(?:http:\/\/)?(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})(?::(\d{1,5}))?#(\d{1,3})$/i.exec(trimmed)
  if (fallback) {
    const o = parseIpv4(fallback[1])
    const port = fallback[2] ? Number(fallback[2]) : BASE_PORT
    const pin = Number(fallback[3])
    if (!o || !Number.isInteger(port) || port < 1 || port > 65535 || !isByte(pin)) return null
    return { ip: o.join('.'), port, pin }
  }
  const clean = trimmed.toUpperCase().replace(/[\s-]+/g, '').replace(/[IL]/g, '1').replace(/O/g, '0')
  if (clean.length !== 6 && clean.length !== 9) return null
  const val = fromBase32(clean)
  if (val < 0) return null
  const check = val % 8
  let payload = Math.floor(val / 8)
  if (clean.length === 6) {
    if (fold3(payload) !== check) return null
    const pin = payload % 256
    payload = Math.floor(payload / 256)
    const offset = payload % 8
    payload = Math.floor(payload / 8)
    const b = payload % 256
    const a = Math.floor(payload / 256)
    return { ip: `192.168.${a}.${b}`, port: BASE_PORT + offset, pin }
  }
  if (fold3(payload) !== check) return null
  const pin = payload % 128
  payload = Math.floor(payload / 128)
  const offset = payload % 8
  payload = Math.floor(payload / 8)
  const o3 = payload % 256
  payload = Math.floor(payload / 256)
  const o2 = payload % 256
  payload = Math.floor(payload / 256)
  const o1 = payload % 256
  const o0 = Math.floor(payload / 256)
  if (![o0, o1, o2, o3].every(isByte)) return null
  return { ip: `${o0}.${o1}.${o2}.${o3}`, port: BASE_PORT + offset, pin }
}

export const isFileProtocol = (): boolean => typeof location !== 'undefined' && location.protocol === 'file:'

async function fetchJson(url: string, init?: RequestInit, timeoutMs = 8000): Promise<{ ok: boolean; status: number; data: any }> {
  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), timeoutMs)
  try {
    const res = await fetch(url, { ...init, signal: ctrl.signal })
    const text = await res.text()
    let data: any = null
    try { data = text ? JSON.parse(text) : null } catch { data = null }
    return { ok: res.ok, status: res.status, data }
  } finally {
    clearTimeout(timer)
  }
}

export async function checkDesktopServer(): Promise<boolean> {
  if (Capacitor.isNativePlatform() || isFileProtocol()) return false
  try {
    const res = await fetchJson('/api/health', undefined, 1500)
    return res.ok && res.data?.app === 'qiepai-desktop'
  } catch {
    return false
  }
}

export function connectDesktopAlive(): () => void {
  let stopped = false
  let es: EventSource | null = null
  const close = () => {
    stopped = true
    if (es) {
      es.close()
      es = null
    }
  }
  const onLeave = () => close()
  void checkDesktopServer().then((ok) => {
    if (!ok || stopped || typeof EventSource === 'undefined') return
    es = new EventSource('/api/alive')
    addEventListener('pagehide', onLeave)
    addEventListener('beforeunload', onLeave)
  })
  return () => {
    removeEventListener('pagehide', onLeave)
    removeEventListener('beforeunload', onLeave)
    close()
  }
}

export async function openDesktopPair(snapshot: ProgressSnapshot): Promise<PairOpenResult> {
  const res = await fetchJson('/api/pair/open', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ snapshot }),
  })
  if (!res.ok) throw new Error(res.data?.error ?? '没能开启对接，请重试。')
  return res.data as PairOpenResult
}

export async function pollDesktopPair(id: string): Promise<PairStatusResult> {
  const res = await fetchJson(`/api/pair/status?id=${encodeURIComponent(id)}`)
  if (!res.ok) throw new Error(res.data?.error ?? '查询对接状态失败。')
  return res.data as PairStatusResult
}

export async function ackDesktopPair(id: string): Promise<void> {
  await fetchJson('/api/pair/ack', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id }),
  }).catch(() => undefined)
}

export async function closeDesktopPair(id: string): Promise<void> {
  await fetchJson('/api/pair/close', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id }),
  }).catch(() => undefined)
}

export async function syncFromPhone(codeInput: string, mode: SyncMode, snapshot: ProgressSnapshot): Promise<PhoneSyncResult> {
  const parsed = decodePairCode(codeInput)
  if (!parsed) throw new Error('对接号格式不对，请核对后重新输入。')
  const url = `http://${parsed.ip}:${parsed.port}/api/pair/sync`
  const payload = { pin: parsed.pin, mode, snapshot }

  let status = 0
  let data: any = null
  try {
    if (Capacitor.isNativePlatform()) {
      const res = await CapacitorHttp.post({
        url,
        headers: { 'Content-Type': 'application/json' },
        data: payload,
        connectTimeout: 5000,
        readTimeout: 10000,
      })
      status = res.status
      data = typeof res.data === 'string' ? JSON.parse(res.data) : res.data
    } else {
      const res = await fetchJson(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }, 8000)
      status = res.status
      data = res.data
    }
  } catch {
    throw new Error(CONNECT_ERROR)
  }

  if (status < 200 || status >= 300) {
    throw new Error(data?.error ?? CONNECT_ERROR)
  }
  return data as PhoneSyncResult
}
