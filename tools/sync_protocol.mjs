export const BASE_PORT = 18787
export const MAX_PORT_OFFSET = 7
const ALPHABET = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
const CHAR_MAP = Object.fromEntries([...ALPHABET].map((ch, i) => [ch, i]))
const VIRTUAL_IFACE = /^(utun|tun|tap|awdl|llw|bridge|docker|veth|br-|wg|tailscale|zt|vbox|vmnet|anpi)/i
const PREFERRED_IFACE = /^(en0|wi-?fi|wlan)/i

const isByte = (n) => Number.isInteger(n) && n >= 0 && n <= 255

function parseIpv4(ip) {
  if (typeof ip !== 'string') return null
  const parts = ip.split('.')
  if (parts.length !== 4 || parts.some((p) => !/^\d+$/.test(p))) return null
  const nums = parts.map(Number)
  return nums.every(isByte) ? nums : null
}

function isPrivateIpv4(octets) {
  const [a, b] = octets
  return a === 10 || (a === 192 && b === 168) || (a === 172 && b >= 16 && b <= 31)
}

function toBase32(value, len) {
  let out = ''
  let v = value
  for (let i = 0; i < len; i++) {
    out = ALPHABET[v % 32] + out
    v = Math.floor(v / 32)
  }
  return out
}

function fromBase32(str) {
  let v = 0
  for (const ch of str) {
    const idx = CHAR_MAP[ch]
    if (idx === undefined) return -1
    v = v * 32 + idx
  }
  return v
}

function fold3(payload) {
  let x = payload
  let out = 0
  while (x > 0) {
    out ^= x & 7
    x = Math.floor(x / 8)
  }
  return out
}

export function encodePairCode(ip, port, pin) {
  const o = parseIpv4(ip)
  if (!o) throw new Error(`Invalid IPv4 address: ${ip}`)
  const offset = port - BASE_PORT
  if (!Number.isInteger(offset) || offset < 0 || offset > MAX_PORT_OFFSET) {
    throw new Error(`Port out of range: ${port}`)
  }
  if (o[0] === 192 && o[1] === 168) {
    if (!Number.isInteger(pin) || pin < 0 || pin > 255) throw new Error(`PIN out of range: ${pin}`)
    const payload = ((o[2] * 256 + o[3]) * 8 + offset) * 256 + pin
    const raw = toBase32(payload * 8 + fold3(payload), 6)
    return `${raw.slice(0, 3)}-${raw.slice(3)}`
  }
  if (!Number.isInteger(pin) || pin < 0 || pin > 127) throw new Error(`PIN out of range: ${pin}`)
  const ip32 = ((o[0] * 256 + o[1]) * 256 + o[2]) * 256 + o[3]
  const payload = (ip32 * 8 + offset) * 128 + pin
  const raw = toBase32(payload * 8 + fold3(payload), 9)
  return `${raw.slice(0, 3)}-${raw.slice(3, 6)}-${raw.slice(6)}`
}

export function decodePairCode(raw) {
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

export function pickLanIps(ifaces) {
  if (!ifaces || typeof ifaces !== 'object') return []
  const physical = []
  const virtual = []
  for (const [iface, list] of Object.entries(ifaces)) {
    if (!Array.isArray(list)) continue
    for (const info of list) {
      if (!info || info.internal) continue
      if (info.family !== 'IPv4' && info.family !== 4) continue
      const o = parseIpv4(info.address)
      if (!o || !isPrivateIpv4(o)) continue
      const entry = { ip: o.join('.'), iface }
      if (VIRTUAL_IFACE.test(iface)) virtual.push(entry)
      else physical.push(entry)
    }
  }
  const pool = physical.length ? physical : virtual
  const rank = (e) => (PREFERRED_IFACE.test(e.iface) ? 0 : 2) + (e.ip.startsWith('192.168.') ? 0 : 1)
  pool.sort((a, b) => rank(a) - rank(b) || a.iface.localeCompare(b.iface) || a.ip.localeCompare(b.ip))
  const seen = new Set()
  return pool.filter((e) => {
    if (seen.has(e.ip)) return false
    seen.add(e.ip)
    return true
  })
}

function pickCard(a, b) {
  const aa = a.at ?? 0
  const ba = b.at ?? 0
  if (aa !== ba) return aa > ba ? a : b
  if (a.seen !== b.seen) return a.seen > b.seen ? a : b
  if (a.due !== b.due) return a.due > b.due ? a : b
  if (a.step !== b.step) return a.step > b.step ? a : b
  if (a.wrong !== b.wrong) return a.wrong > b.wrong ? a : b
  return a
}

function starEntry(p, no) {
  if (p.starLog && Object.prototype.hasOwnProperty.call(p.starLog, no)) {
    const v = p.starLog[no]
    return { on: v > 0, at: Math.abs(v) }
  }
  if (Array.isArray(p.stars) && p.stars.includes(no)) return { on: true, at: 0 }
  return null
}

function pickSession(a, b) {
  if (!a && !b) return null
  if (!a) return b
  if (!b) return a
  if (a.date !== b.date) return a.date > b.date ? a : b
  const aa = a.at ?? 0
  const ba = b.at ?? 0
  if (aa !== ba) return aa > ba ? a : b
  if (a.done !== b.done) return a.done > b.done ? a : b
  if (a.queue.length !== b.queue.length) return a.queue.length < b.queue.length ? a : b
  return a
}

export function mergeProgress(a, b) {
  const cards = {}
  const cardKeys = new Set([...Object.keys(a.cards ?? {}), ...Object.keys(b.cards ?? {})])
  for (const k of [...cardKeys].sort((x, y) => Number(x) - Number(y))) {
    const ca = a.cards?.[k]
    const cb = b.cards?.[k]
    cards[k] = ca && cb ? { ...pickCard(ca, cb) } : { ...(ca ?? cb) }
  }

  const starIds = new Set([
    ...(a.stars ?? []),
    ...(b.stars ?? []),
    ...Object.keys(a.starLog ?? {}).map(Number),
    ...Object.keys(b.starLog ?? {}).map(Number),
  ])
  const stars = []
  const starLog = {}
  for (const no of [...starIds].sort((x, y) => x - y)) {
    const ea = starEntry(a, no)
    const eb = starEntry(b, no)
    const win = !ea ? eb : !eb ? ea : ea.at !== eb.at ? (ea.at > eb.at ? ea : eb) : { on: ea.on || eb.on, at: ea.at }
    if (!win) continue
    if (win.on) stars.push(no)
    if (win.at > 0) starLog[no] = win.on ? win.at : -win.at
  }

  const read = [...new Set([...(a.read ?? []), ...(b.read ?? [])])].sort((x, y) => x - y)

  const ndA = a.newDay ?? { date: '', count: 0 }
  const ndB = b.newDay ?? { date: '', count: 0 }
  const newDay = ndA.date === ndB.date
    ? { date: ndA.date, count: Math.max(ndA.count, ndB.count) }
    : ndA.date > ndB.date ? { ...ndA } : { ...ndB }

  const rawSession = pickSession(a.session ?? null, b.session ?? null)
  let session = null
  if (rawSession) {
    const queue = rawSession.queue.filter((no) => {
      const card = cards[no]
      return !(card && card.due > rawSession.date)
    })
    const removed = rawSession.queue.length - queue.length
    session = {
      ...rawSession,
      queue,
      done: Math.min(rawSession.total, rawSession.done + removed),
    }
  }

  return {
    book: a.book || b.book,
    cards,
    stars,
    ...(Object.keys(starLog).length ? { starLog } : {}),
    newDay,
    session,
    ...(read.length ? { read } : {}),
  }
}

function hasData(p) {
  if (!p) return false
  return Boolean(
    Object.keys(p.cards ?? {}).length
    || p.stars?.length
    || Object.keys(p.starLog ?? {}).length
    || p.read?.length
    || p.session
    || (p.newDay?.count ?? 0) > 0,
  )
}

function stableJson(value) {
  if (Array.isArray(value)) return `[${value.map(stableJson).join(',')}]`
  if (value && typeof value === 'object') {
    const entries = Object.keys(value)
      .filter((k) => value[k] !== undefined)
      .sort()
      .map((k) => `${JSON.stringify(k)}:${stableJson(value[k])}`)
    return `{${entries.join(',')}}`
  }
  return JSON.stringify(value)
}

function normalizeBook(book, p) {
  const stars = [...new Set(p.stars ?? [])].sort((x, y) => x - y)
  const read = p.read?.length ? [...new Set(p.read)].sort((x, y) => x - y) : undefined
  const starLog = p.starLog && Object.keys(p.starLog).length ? { ...p.starLog } : undefined
  return {
    book,
    cards: p.cards ? { ...p.cards } : {},
    stars,
    ...(starLog ? { starLog } : {}),
    newDay: p.newDay ? { ...p.newDay } : { date: '', count: 0 },
    session: p.session ? { ...p.session, queue: [...p.session.queue] } : null,
    ...(read ? { read } : {}),
  }
}

function countChanged(prevBooks, nextBooks) {
  let n = 0
  for (const [id, next] of Object.entries(nextBooks)) {
    const prev = prevBooks[id]
    if (!prev) {
      if (hasData(next)) n++
    } else if (stableJson(normalizeBook(id, prev)) !== stableJson(normalizeBook(id, next))) {
      n++
    }
  }
  return n
}

export function mergeSnapshots(desktop, phone, mode) {
  const dBooks = desktop?.books ?? {}
  const pBooks = phone?.books ?? {}
  const books = {}

  if (mode === 'desktop-to-phone') {
    for (const [id, p] of Object.entries(dBooks)) books[id] = normalizeBook(id, p)
  } else if (mode === 'phone-to-desktop') {
    for (const [id, p] of Object.entries(dBooks)) books[id] = normalizeBook(id, p)
    for (const [id, p] of Object.entries(pBooks)) books[id] = normalizeBook(id, p)
  } else {
    const ids = new Set([...Object.keys(dBooks), ...Object.keys(pBooks)])
    for (const id of [...ids].sort()) {
      const da = dBooks[id]
      const pb = pBooks[id]
      books[id] = da && pb ? mergeProgress(da, pb) : normalizeBook(id, da ?? pb)
    }
  }

  return {
    snapshot: { app: 'qiepai', version: 1, books },
    changedDesktop: countChanged(dBooks, books),
    changedPhone: countChanged(pBooks, books),
  }
}
