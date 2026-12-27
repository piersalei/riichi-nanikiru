import crypto from 'node:crypto'
import fs from 'node:fs'
import http from 'node:http'
import os from 'node:os'
import path from 'node:path'
import { spawn } from 'node:child_process'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { BASE_PORT, MAX_PORT_OFFSET, encodePairCode, mergeSnapshots, pickLanIps } from './sync_protocol.mjs'

const PAIR_TTL_MS = 5 * 60 * 1000
const DONE_CLEANUP_MS = 30 * 1000
const DEFAULT_IDLE_MS = 10 * 1000
const DEFAULT_STARTUP_GRACE_MS = 60 * 1000
const MAX_BODY_BYTES = 10 * 1024 * 1024
const MAX_WRONG_ATTEMPTS = 5
const VALID_MODES = new Set(['merge', 'phone-to-desktop', 'desktop-to-phone'])

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.webp': 'image/webp',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.png': 'image/png',
  '.json': 'application/json; charset=utf-8',
}

const CORS_HEADERS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type',
}

function defaultIsLoopback(req) {
  const addr = req.socket?.remoteAddress ?? ''
  return addr === '127.0.0.1' || addr === '::1' || addr === '::ffff:127.0.0.1'
}

function isValidSnapshot(v) {
  return Boolean(v && typeof v === 'object' && v.app === 'qiepai' && v.version === 1 && v.books && typeof v.books === 'object')
}

function sendJson(res, status, data, extraHeaders = {}) {
  const body = JSON.stringify(data)
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
    ...extraHeaders,
  })
  res.end(body)
}

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = []
    let total = 0
    let done = false
    req.on('data', (chunk) => {
      if (done) return
      total += chunk.length
      if (total > MAX_BODY_BYTES) {
        done = true
        reject(Object.assign(new Error('同步数据过大。'), { status: 413 }))
        req.destroy()
        return
      }
      chunks.push(chunk)
    })
    req.on('end', () => {
      if (done) return
      done = true
      const text = Buffer.concat(chunks).toString('utf8')
      try {
        resolve(text ? JSON.parse(text) : {})
      } catch {
        reject(Object.assign(new Error('请求格式不正确。'), { status: 400 }))
      }
    })
    req.on('error', (err) => {
      if (done) return
      done = true
      reject(err)
    })
  })
}

export function createDesktopServer(opts = {}) {
  const defaultRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
  const rootDir = path.resolve(opts.rootDir ?? defaultRoot)
  const requestedPort = opts.port ?? BASE_PORT
  const idleMs = opts.idleMs ?? DEFAULT_IDLE_MS
  const startupGraceMs = opts.startupGraceMs ?? DEFAULT_STARTUP_GRACE_MS
  const pairTtlMs = opts.pairTtlMs ?? PAIR_TTL_MS
  const getInterfaces = opts.getInterfaces ?? (() => os.networkInterfaces())
  const isLoopback = opts.isLoopback ?? defaultIsLoopback
  const onAutoExit = opts.onAutoExit

  const staticPrefixes = [
    ['/desktop/', path.resolve(rootDir, 'desktop')],
    ['/app/public/reader/', path.resolve(rootDir, 'app/public/reader')],
    ['/docs/covers/', path.resolve(rootDir, 'docs/covers')],
    ['/app/src/tiles/', path.resolve(rootDir, 'app/src/tiles')],
  ]
  const indexFile = path.resolve(rootDir, '何切.html')

  let session = null
  let doneTimer = null
  let aliveClients = 0
  let hadClient = false
  let idleTimer = null
  let startupTimer = null
  const pingTimers = new Set()

  const clearDoneTimer = () => {
    if (doneTimer) {
      clearTimeout(doneTimer)
      doneTimer = null
    }
  }

  const clearSession = () => {
    clearDoneTimer()
    session = null
  }

  const clearLifecycleTimers = () => {
    if (idleTimer) {
      clearTimeout(idleTimer)
      idleTimer = null
    }
    if (startupTimer) {
      clearTimeout(startupTimer)
      startupTimer = null
    }
    for (const t of pingTimers) clearInterval(t)
    pingTimers.clear()
  }

  const server = http.createServer()

  const triggerAutoExit = () => {
    clearSession()
    clearLifecycleTimers()
    server.close(() => onAutoExit?.())
    server.closeAllConnections?.()
  }

  const armStartupTimer = () => {
    if (startupGraceMs > 0 && !hadClient && !startupTimer) {
      startupTimer = setTimeout(triggerAutoExit, startupGraceMs)
      startupTimer.unref?.()
    }
  }

  const resolveStatic = (pathname) => {
    if (pathname === '/' || pathname === '/何切.html') return indexFile
    for (const [urlPrefix, dir] of staticPrefixes) {
      if (pathname.startsWith(urlPrefix)) {
        const rel = pathname.slice(urlPrefix.length)
        const target = path.resolve(dir, rel)
        if (target === dir || target.startsWith(dir + path.sep)) return target
        return null
      }
    }
    return null
  }

  const handleRequest = async (req, res) => {
    const reqUrl = new URL(req.url ?? '/', 'http://127.0.0.1')
    let pathname
    try {
      pathname = decodeURIComponent(reqUrl.pathname)
    } catch {
      res.writeHead(400)
      res.end('Bad Request')
      return
    }
    if (pathname.includes('\0')) {
      res.writeHead(400)
      res.end('Bad Request')
      return
    }

    if (pathname === '/api/pair/sync') {
      if (req.method === 'OPTIONS') {
        res.writeHead(204, CORS_HEADERS)
        res.end()
        return
      }
      if (req.method !== 'POST') {
        sendJson(res, 405, { error: '不支持的请求方式。' }, CORS_HEADERS)
        return
      }
      let body
      try {
        body = await readJsonBody(req)
      } catch (err) {
        sendJson(res, err.status ?? 400, { error: err.message ?? '请求失败。' }, CORS_HEADERS)
        return
      }
      if (session && session.status === 'waiting' && Date.now() >= session.expiresAt) {
        clearSession()
      }
      if (!session || session.status !== 'waiting') {
        sendJson(res, 404, { error: '电脑尚未开启对接，或对接号已过期。' }, CORS_HEADERS)
        return
      }
      if (body?.pin !== session.pin) {
        session.wrongAttempts += 1
        if (session.wrongAttempts >= MAX_WRONG_ATTEMPTS) clearSession()
        sendJson(res, 403, { error: '对接号不对，请核对电脑上的对接号。' }, CORS_HEADERS)
        return
      }
      if (!VALID_MODES.has(body?.mode) || !isValidSnapshot(body?.snapshot)) {
        sendJson(res, 400, { error: '同步数据格式不正确。' }, CORS_HEADERS)
        return
      }
      const merged = mergeSnapshots(session.desktopSnapshot, body.snapshot, body.mode)
      const result = {
        mode: body.mode,
        snapshot: merged.snapshot,
        changedDesktop: merged.changedDesktop,
        changedPhone: merged.changedPhone,
      }
      session.status = 'done'
      session.result = result
      clearDoneTimer()
      doneTimer = setTimeout(clearSession, DONE_CLEANUP_MS)
      doneTimer.unref?.()
      sendJson(res, 200, { ok: true, ...result }, CORS_HEADERS)
      return
    }

    if (!isLoopback(req)) {
      sendJson(res, 403, { error: '仅允许本机访问。' })
      return
    }

    if (pathname === '/api/health' && req.method === 'GET') {
      const addr = server.address()
      const listenPort = typeof addr === 'object' && addr ? addr.port : requestedPort
      sendJson(res, 200, { app: 'qiepai-desktop', ok: true, port: listenPort })
      return
    }

    if (pathname === '/api/alive' && req.method === 'GET') {
      res.writeHead(200, {
        'Content-Type': 'text/event-stream; charset=utf-8',
        'Cache-Control': 'no-cache',
        Connection: 'keep-alive',
      })
      res.write(': connected\n\n')
      hadClient = true
      aliveClients += 1
      if (startupTimer) {
        clearTimeout(startupTimer)
        startupTimer = null
      }
      if (idleTimer) {
        clearTimeout(idleTimer)
        idleTimer = null
      }
      const ping = setInterval(() => {
        if (!res.destroyed) res.write(': ping\n\n')
      }, 20_000)
      ping.unref?.()
      pingTimers.add(ping)
      let closed = false
      const cleanup = () => {
        if (closed) return
        closed = true
        clearInterval(ping)
        pingTimers.delete(ping)
        aliveClients = Math.max(0, aliveClients - 1)
        if (aliveClients === 0 && hadClient && idleMs >= 0 && !idleTimer) {
          idleTimer = setTimeout(triggerAutoExit, idleMs)
          idleTimer.unref?.()
        }
      }
      req.on('close', cleanup)
      res.on('close', cleanup)
      return
    }

    if (pathname === '/api/pair/open' && req.method === 'POST') {
      let body
      try {
        body = await readJsonBody(req)
      } catch (err) {
        sendJson(res, err.status ?? 400, { error: err.message ?? '请求失败。' })
        return
      }
      if (!isValidSnapshot(body?.snapshot)) {
        sendJson(res, 400, { error: '本机进度格式不正确。' })
        return
      }
      const candidates = pickLanIps(getInterfaces())
      if (!candidates.length) {
        sendJson(res, 400, { error: '电脑当前没有连接局域网，请先连上 Wi-Fi。' })
        return
      }
      const addr = server.address()
      const listenPort = typeof addr === 'object' && addr ? addr.port : requestedPort
      const all192 = candidates.every((c) => c.ip.startsWith('192.168.'))
      const pin = crypto.randomInt(0, all192 ? 256 : 128)
      const inRange = listenPort >= BASE_PORT && listenPort <= BASE_PORT + MAX_PORT_OFFSET
      const alternates = candidates.map((c) => ({
        ip: c.ip,
        iface: c.iface,
        code: inRange ? encodePairCode(c.ip, listenPort, pin) : `${c.ip}:${listenPort}#${pin}`,
      }))
      const id = crypto.randomBytes(12).toString('hex')
      const expiresAt = Date.now() + pairTtlMs
      clearSession()
      session = {
        id,
        pin,
        expiresAt,
        wrongAttempts: 0,
        status: 'waiting',
        desktopSnapshot: body.snapshot,
        result: null,
      }
      sendJson(res, 200, {
        id,
        code: alternates[0].code,
        ip: alternates[0].ip,
        port: listenPort,
        alternates,
        expiresAt,
      })
      return
    }

    if (pathname === '/api/pair/status' && req.method === 'GET') {
      const id = reqUrl.searchParams.get('id')
      if (!session || !id || session.id !== id) {
        sendJson(res, 200, { status: 'closed' })
        return
      }
      if (session.status === 'waiting' && Date.now() >= session.expiresAt) {
        clearSession()
        sendJson(res, 200, { status: 'expired' })
        return
      }
      if (session.status === 'done') {
        sendJson(res, 200, { status: 'done', ...session.result })
        return
      }
      sendJson(res, 200, { status: 'waiting' })
      return
    }

    if ((pathname === '/api/pair/ack' || pathname === '/api/pair/close') && req.method === 'POST') {
      let body = {}
      try {
        body = await readJsonBody(req)
      } catch {
        // Ignore invalid body when closing/acking.
      }
      if (session && (!body?.id || session.id === body.id)) clearSession()
      sendJson(res, 200, { ok: true })
      return
    }

    if (req.method !== 'GET' && req.method !== 'HEAD') {
      res.writeHead(405)
      res.end('Method Not Allowed')
      return
    }

    const filePath = resolveStatic(pathname)
    if (!filePath) {
      res.writeHead(404)
      res.end('Not Found')
      return
    }

    fs.stat(filePath, (err, stat) => {
      if (err || !stat.isFile()) {
        res.writeHead(404)
        res.end('Not Found')
        return
      }
      const ext = path.extname(filePath).toLowerCase()
      const contentType = MIME[ext] ?? 'application/octet-stream'
      res.writeHead(200, {
        'Content-Type': contentType,
        'Content-Length': stat.size,
        'Cache-Control': ext === '.html' ? 'no-cache' : 'public, max-age=60',
      })
      if (req.method === 'HEAD') {
        res.end()
        return
      }
      fs.createReadStream(filePath).pipe(res)
    })
  }

  server.on('request', (req, res) => {
    void handleRequest(req, res)
  })
  server.on('listening', armStartupTimer)
  server.on('close', () => {
    clearSession()
    clearLifecycleTimers()
  })

  return server
}

function openBrowser(url) {
  const cmd = process.platform === 'darwin' ? 'open' : process.platform === 'win32' ? 'cmd' : 'xdg-open'
  const args = process.platform === 'win32' ? ['/c', 'start', '', url] : [url]
  try {
    const child = spawn(cmd, args, { detached: true, stdio: 'ignore' })
    child.unref()
  } catch {
    // Non-fatal: the URL is printed to the terminal.
  }
}

async function probeExisting(port) {
  try {
    const res = await fetch(`http://127.0.0.1:${port}/api/health`, { signal: AbortSignal.timeout(800) })
    if (!res.ok) return false
    const data = await res.json()
    return data?.app === 'qiepai-desktop' && data?.ok === true
  } catch {
    return false
  }
}

function listenOn(server, port) {
  return new Promise((resolve, reject) => {
    const onError = (err) => {
      server.removeListener('listening', onListening)
      reject(err)
    }
    const onListening = () => {
      server.removeListener('error', onError)
      resolve()
    }
    server.once('error', onError)
    server.once('listening', onListening)
    server.listen(port, '0.0.0.0')
  })
}

async function runCli() {
  const args = process.argv.slice(2)
  const noOpen = args.includes('--no-open')
  const noAutoExit = args.includes('--no-auto-exit')
  const flagValue = (name) => {
    const idx = args.indexOf(name)
    return idx >= 0 ? Number(args[idx + 1]) : undefined
  }
  const explicitPort = flagValue('--port')
  const idleMsArg = flagValue('--idle-ms')

  if (explicitPort === undefined && await probeExisting(BASE_PORT)) {
    const url = `http://127.0.0.1:${BASE_PORT}/`
    console.log(`何切已在运行，正在打开：${url}`)
    if (!noOpen) openBrowser(url)
    return
  }

  const server = createDesktopServer({
    idleMs: noAutoExit ? -1 : (Number.isFinite(idleMsArg) ? idleMsArg : DEFAULT_IDLE_MS),
    startupGraceMs: noAutoExit ? 0 : DEFAULT_STARTUP_GRACE_MS,
    onAutoExit: () => {
      console.log('网页已关闭，本地服务已自动退出。')
      process.exit(0)
    },
  })

  const ports = explicitPort !== undefined
    ? [explicitPort]
    : Array.from({ length: MAX_PORT_OFFSET + 1 }, (_, i) => BASE_PORT + i)

  let chosen = null
  for (const p of ports) {
    try {
      await listenOn(server, p)
      chosen = p
      break
    } catch (err) {
      if (err?.code !== 'EADDRINUSE' || explicitPort !== undefined) throw err
    }
  }
  if (chosen === null) throw new Error('常用端口都被占用了，请关闭多余窗口后重试。')

  const url = `http://127.0.0.1:${chosen}/`
  console.log(`何切电脑版已启动：${url}`)
  if (!noAutoExit) console.log('关闭所有何切网页标签页 10 秒后，这个服务会自动退出。')
  if (!noOpen) openBrowser(url)
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  runCli().catch((err) => {
    console.error(err?.message ?? err)
    process.exit(1)
  })
}
