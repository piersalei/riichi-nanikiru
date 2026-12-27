import http from 'node:http'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createDesktopServer } from '../../../tools/desktop_server.mjs'
import { emptyProgress, type ProgressSnapshot } from './store'
import { decodePairCode } from './sync'

const rootDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..')
const servers: http.Server[] = []

afterEach(async () => {
  await Promise.all(servers.splice(0).map((s) => new Promise<void>((resolve) => {
    s.closeAllConnections?.()
    s.close(() => resolve())
  })))
})

const snap = (books: ProgressSnapshot['books']): ProgressSnapshot => ({ app: 'qiepai', version: 1, books })

async function start(opts: Parameters<typeof createDesktopServer>[0] = {}) {
  const server = createDesktopServer({
    rootDir,
    idleMs: -1,
    startupGraceMs: 0,
    getInterfaces: () => ({
      en0: [{ address: '192.168.1.42', family: 'IPv4', internal: false }],
    }),
    ...opts,
  })
  servers.push(server)
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve))
  const { port } = server.address() as { port: number }
  return { server, base: `http://127.0.0.1:${port}` }
}

function openSse(url: string) {
  return new Promise<http.ClientRequest>((resolve, reject) => {
    const req = http.get(url, (res) => {
      res.once('data', () => resolve(req))
    })
    req.on('error', reject)
  })
}

describe('desktop_server', () => {
  it('completes open -> status(waiting) -> sync -> status(done) -> ack for all modes', async () => {
    const { base } = await start()
    for (const mode of ['merge', 'phone-to-desktop', 'desktop-to-phone'] as const) {
      const desktop = snap({ '300': { ...emptyProgress('300'), read: [1] } })
      const phone = snap({ '300': { ...emptyProgress('300'), read: [2] } })

      const openRes = await fetch(`${base}/api/pair/open`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ snapshot: desktop }),
      })
      expect(openRes.status).toBe(200)
      const opened = await openRes.json()
      const decoded = decodePairCode(opened.code)!
      expect(decoded.ip).toBe('192.168.1.42')

      const waiting = await (await fetch(`${base}/api/pair/status?id=${opened.id}`)).json()
      expect(waiting.status).toBe('waiting')

      const syncRes = await fetch(`${base}/api/pair/sync`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pin: decoded.pin, mode, snapshot: phone }),
      })
      expect(syncRes.status).toBe(200)
      const synced = await syncRes.json()
      expect(synced.ok).toBe(true)
      expect(synced.snapshot.books['300'].read).toEqual(
        mode === 'merge' ? [1, 2] : mode === 'phone-to-desktop' ? [2] : [1],
      )

      const done = await (await fetch(`${base}/api/pair/status?id=${opened.id}`)).json()
      expect(done.status).toBe('done')
      expect(done.snapshot.books['300'].read).toEqual(synced.snapshot.books['300'].read)

      const ack = await fetch(`${base}/api/pair/ack`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: opened.id }),
      })
      expect(ack.status).toBe(200)
      const afterAck = await (await fetch(`${base}/api/pair/status?id=${opened.id}`)).json()
      expect(afterAck.status).toBe('closed')
    }
  })

  it('closes the session after 5 wrong PIN attempts and returns 404 even for the right PIN afterwards', async () => {
    const { base } = await start()
    const opened = await (await fetch(`${base}/api/pair/open`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ snapshot: snap({}) }),
    })).json()
    const decoded = decodePairCode(opened.code)!
    const wrongPin = (decoded.pin + 1) % 128

    for (let i = 0; i < 5; i++) {
      const res = await fetch(`${base}/api/pair/sync`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pin: wrongPin, mode: 'merge', snapshot: snap({}) }),
      })
      expect(res.status).toBe(403)
    }

    const sixth = await fetch(`${base}/api/pair/sync`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pin: decoded.pin, mode: 'merge', snapshot: snap({}) }),
    })
    expect(sixth.status).toBe(404)
  })

  it('rejects sync after close or expiration', async () => {
    const { base } = await start({ pairTtlMs: 60 })
    const o1 = await (await fetch(`${base}/api/pair/open`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ snapshot: snap({}) }),
    })).json()
    const d1 = decodePairCode(o1.code)!
    await fetch(`${base}/api/pair/close`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: o1.id }),
    })
    const afterClose = await fetch(`${base}/api/pair/sync`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pin: d1.pin, mode: 'merge', snapshot: snap({}) }),
    })
    expect(afterClose.status).toBe(404)

    const o2 = await (await fetch(`${base}/api/pair/open`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ snapshot: snap({}) }),
    })).json()
    const d2 = decodePairCode(o2.code)!
    await new Promise((r) => setTimeout(r, 90))
    const statusAfter = await (await fetch(`${base}/api/pair/status?id=${o2.id}`)).json()
    expect(statusAfter.status).toBe('expired')
    const afterExpire = await fetch(`${base}/api/pair/sync`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pin: d2.pin, mode: 'merge', snapshot: snap({}) }),
    })
    expect(afterExpire.status).toBe(404)
  })

  it('blocks non-loopback requests for static files and control endpoints while allowing /api/pair/sync', async () => {
    const { base } = await start({ isLoopback: () => false })
    expect((await fetch(`${base}/`)).status).toBe(403)
    expect((await fetch(`${base}/desktop/app.js`)).status).toBe(403)
    expect((await fetch(`${base}/api/pair/open`, { method: 'POST' })).status).toBe(403)
    const syncOpts = await fetch(`${base}/api/pair/sync`, { method: 'OPTIONS' })
    expect(syncOpts.status).toBe(204)
    expect(syncOpts.headers.get('access-control-allow-origin')).toBe('*')
    const syncPost = await fetch(`${base}/api/pair/sync`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pin: 1, mode: 'merge', snapshot: snap({}) }),
    })
    expect(syncPost.status).toBe(404)
  })

  it('rejects path traversal attempts', async () => {
    const { base } = await start()
    expect((await fetch(`${base}/../.git/config`)).status).toBe(404)
    expect((await fetch(`${base}/desktop/../README.md`)).status).toBe(404)
    expect((await fetch(`${base}/desktop/%2e%2e/README.md`)).status).toBe(404)
  })

  it('auto-exits only after all /api/alive clients stay disconnected past idleMs', async () => {
    const onAutoExit = vi.fn()
    const { base } = await start({ idleMs: 120, onAutoExit })
    const c1 = await openSse(`${base}/api/alive`)
    c1.destroy()
    await new Promise((r) => setTimeout(r, 40))
    const c2 = await openSse(`${base}/api/alive`)
    await new Promise((r) => setTimeout(r, 150))
    expect(onAutoExit).not.toHaveBeenCalled()
    c2.destroy()
    await new Promise((r) => setTimeout(r, 220))
    expect(onAutoExit).toHaveBeenCalledTimes(1)
  })
})
