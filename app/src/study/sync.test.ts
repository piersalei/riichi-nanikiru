const nativeState = vi.hoisted(() => ({ native: false, post: vi.fn() }))

vi.mock('@capacitor/core', async () => {
  const actual = await vi.importActual<typeof import('@capacitor/core')>('@capacitor/core')
  return {
    ...actual,
    Capacitor: {
      ...actual.Capacitor,
      isNativePlatform: () => nativeState.native,
    },
    CapacitorHttp: {
      post: (...args: unknown[]) => nativeState.post(...args),
    },
  }
})

import { afterEach, describe, expect, it, vi } from 'vitest'
import { BASE_PORT, encodePairCode, mergeProgress, mergeSnapshots, pickLanIps } from '../../../tools/sync_protocol.mjs'
import { emptyProgress, type ProgressSnapshot } from './store'
import { decodePairCode, syncFromPhone } from './sync'

afterEach(() => {
  nativeState.native = false
  nativeState.post.mockReset()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

const snap = (books: ProgressSnapshot['books']): ProgressSnapshot => ({ app: 'qiepai', version: 1, books })

describe('pair code codec', () => {
  it('round-trips 192.168.x.x as 6 chars across all port offsets and boundary PINs', () => {
    for (let offset = 0; offset <= 7; offset++) {
      for (const pin of [0, 1, 127, 255]) {
        for (const ip of ['192.168.0.1', '192.168.1.42', '192.168.255.254']) {
          const code = encodePairCode(ip, BASE_PORT + offset, pin)
          expect(code).toMatch(/^[0-9A-HJKMNP-TV-Z]{3}-[0-9A-HJKMNP-TV-Z]{3}$/)
          expect(decodePairCode(code)).toEqual({ ip, port: BASE_PORT + offset, pin })
        }
      }
    }
  })

  it('round-trips 10.x and 172.16.x as 9 chars across port offsets and boundary PINs', () => {
    for (const [ip, offset, pin] of [
      ['10.0.0.5', 0, 0],
      ['10.255.128.42', 3, 63],
      ['172.16.0.1', 7, 127],
      ['172.31.255.254', 5, 19],
    ] as const) {
      const code = encodePairCode(ip, BASE_PORT + offset, pin)
      expect(code).toMatch(/^[0-9A-HJKMNP-TV-Z]{3}-[0-9A-HJKMNP-TV-Z]{3}-[0-9A-HJKMNP-TV-Z]{3}$/)
      expect(decodePairCode(code)).toEqual({ ip, port: BASE_PORT + offset, pin })
    }
  })

  it('normalizes lowercase, spaces, hyphens, and ambiguous I/L/O characters', () => {
    expect(decodePairCode(' o0i-l10 ')).toEqual(decodePairCode('001-110'))
    const code = encodePairCode('192.168.1.8', BASE_PORT + 2, 105)
    expect(decodePairCode(`  ${code.toLowerCase().replace('-', ' ')}  `)).toEqual({
      ip: '192.168.1.8',
      port: BASE_PORT + 2,
      pin: 105,
    })
  })

  it('rejects single-character typos with checksum mismatch', () => {
    const code = encodePairCode('192.168.1.8', BASE_PORT, 42).replace('-', '')
    const flipped = (code[0] === '0' ? '1' : '0') + code.slice(1)
    expect(decodePairCode(flipped)).toBeNull()
    const code9 = encodePairCode('10.0.0.8', BASE_PORT, 42).replaceAll('-', '')
    const flipped9 = (code9[0] === '0' ? '1' : '0') + code9.slice(1)
    expect(decodePairCode(flipped9)).toBeNull()
  })

  it('supports manual ip:port#pin fallback format', () => {
    expect(decodePairCode('192.168.1.50:19000#77')).toEqual({ ip: '192.168.1.50', port: 19000, pin: 77 })
    expect(decodePairCode('http://10.0.0.9#12')).toEqual({ ip: '10.0.0.9', port: BASE_PORT, pin: 12 })
    expect(decodePairCode('999.168.1.1#1')).toBeNull()
    expect(decodePairCode('192.168.1.1:70000#1')).toBeNull()
    expect(decodePairCode('192.168.1.1:18787#300')).toBeNull()
  })
})

describe('pickLanIps', () => {
  it('filters virtual interfaces and ranks en0 and 192.168.* first', () => {
    const res = pickLanIps({
      lo0: [{ address: '127.0.0.1', family: 'IPv4', internal: true }],
      utun3: [{ address: '10.8.0.2', family: 'IPv4', internal: false }],
      awdl0: [{ address: '192.168.99.1', family: 'IPv4', internal: false }],
      bridge100: [{ address: '192.168.64.1', family: 'IPv4', internal: false }],
      docker0: [{ address: '172.17.0.1', family: 'IPv4', internal: false }],
      en1: [{ address: '10.0.0.8', family: 'IPv4', internal: false }],
      en0: [
        { address: 'fe80::1', family: 'IPv6', internal: false },
        { address: '192.168.3.15', family: 4, internal: false },
      ],
    })
    expect(res.map((x) => x.ip)).toEqual(['192.168.3.15', '10.0.0.8'])
  })

  it('falls back to virtual private IPv4 when no physical interface exists, and returns empty if none', () => {
    expect(pickLanIps({ utun1: [{ address: '10.10.0.2', family: 'IPv4', internal: false }] }).map((x) => x.ip)).toEqual(['10.10.0.2'])
    expect(pickLanIps({ lo0: [{ address: '127.0.0.1', family: 'IPv4', internal: true }] })).toEqual([])
  })
})

describe('mergeProgress and mergeSnapshots', () => {
  it('merges cards by timestamp with legacy tie-breakers', () => {
    const a = {
      ...emptyProgress('300'),
      cards: {
        1: { due: '2026-12-28', step: 1, seen: 1, wrong: 0, at: 100 },
        2: { due: '2026-12-29', step: 2, seen: 3, wrong: 1 },
      },
    }
    const b = {
      ...emptyProgress('300'),
      cards: {
        1: { due: '2026-12-27', step: 0, seen: 2, wrong: 1, at: 200 },
        2: { due: '2026-12-28', step: 1, seen: 2, wrong: 0 },
      },
    }
    const merged = mergeProgress(a, b)
    expect(merged.cards[1]).toEqual(b.cards[1])
    expect(merged.cards[2]).toEqual(a.cards[2])
    expect(mergeProgress(b, a)).toEqual(merged)
    expect(mergeProgress(merged, merged)).toEqual(merged)
  })

  it('respects legacy stars, unstar tombstones, and restarring', () => {
    const legacy = { ...emptyProgress('300'), stars: [1, 2] }
    const unstarred = { ...emptyProgress('300'), stars: [2], starLog: { 1: -100, 2: 50 } }
    const m1 = mergeProgress(legacy, unstarred)
    expect(m1.stars).toEqual([2])
    expect(m1.starLog).toEqual({ 1: -100, 2: 50 })

    const restarred = { ...emptyProgress('300'), stars: [1], starLog: { 1: 200 } }
    const m2 = mergeProgress(m1, restarred)
    expect(m2.stars).toEqual([1, 2])
    expect(m2.starLog).toEqual({ 1: 200, 2: 50 })
    expect(mergeProgress(restarred, m1)).toEqual(m2)
  })

  it('unions read lessons, merges newDay, and prunes already-reviewed cards from session queue', () => {
    const a = {
      ...emptyProgress('pk'),
      read: [3, 1],
      newDay: { date: '2026-12-27', count: 5 },
      cards: { 2: { due: '2026-12-28', step: 1, seen: 1, wrong: 0, at: 500 } },
      session: { date: '2026-12-27', queue: [1, 2, 3], done: 0, total: 3, at: 100 },
    }
    const b = {
      ...emptyProgress('pk'),
      read: [2, 3],
      newDay: { date: '2026-12-27', count: 8 },
      cards: { 1: { due: '2026-12-27', step: 0, seen: 1, wrong: 1, at: 400 } },
      session: { date: '2026-12-27', queue: [2, 3], done: 1, total: 3, at: 300 },
    }
    const merged = mergeProgress(a, b)
    expect(merged.read).toEqual([1, 2, 3])
    expect(merged.newDay).toEqual({ date: '2026-12-27', count: 8 })
    expect(merged.session).toEqual({ date: '2026-12-27', queue: [3], done: 2, total: 3, at: 300 })
  })

  it('handles merge, phone-to-desktop (keeping desktop-only books), and desktop-to-phone modes', () => {
    const desktop = snap({
      '300': { ...emptyProgress('300'), read: [1] },
      'newbook': { ...emptyProgress('newbook'), read: [5] },
    })
    const phone = snap({
      '300': { ...emptyProgress('300'), read: [2] },
    })

    const m = mergeSnapshots(desktop, phone, 'merge')
    expect(m.snapshot.books['300'].read).toEqual([1, 2])
    expect(m.snapshot.books['newbook'].read).toEqual([5])
    expect(m.changedDesktop).toBe(1)
    expect(m.changedPhone).toBe(2)

    const p2d = mergeSnapshots(desktop, phone, 'phone-to-desktop')
    expect(p2d.snapshot.books['300'].read).toEqual([2])
    expect(p2d.snapshot.books['newbook'].read).toEqual([5])
    expect(p2d.changedDesktop).toBe(1)

    const d2p = mergeSnapshots(desktop, phone, 'desktop-to-phone')
    expect(d2p.snapshot.books['300'].read).toEqual([1])
    expect(d2p.snapshot.books['newbook'].read).toEqual([5])
    expect(d2p.changedDesktop).toBe(0)
    expect(d2p.changedPhone).toBe(2)
  })
})

describe('syncFromPhone', () => {
  it('rejects invalid pair codes without making network requests', async () => {
    const fetchSpy = vi.fn()
    vi.stubGlobal('fetch', fetchSpy)
    await expect(syncFromPhone('BAD', 'merge', snap({}))).rejects.toThrow('对接号格式不对')
    expect(fetchSpy).not.toHaveBeenCalled()
  })

  it('maps network errors to a friendly Chinese message and surfaces server error text', async () => {
    const code = encodePairCode('192.168.1.20', BASE_PORT, 15)
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    await expect(syncFromPhone(code, 'merge', snap({}))).rejects.toThrow('连不上电脑')

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ error: '对接号不对，请核对电脑上的对接号。' }), { status: 403 })))
    await expect(syncFromPhone(code, 'merge', snap({}))).rejects.toThrow('对接号不对，请核对电脑上的对接号。')
  })

  it('uses CapacitorHttp.post on native Android and parses both string and object responses', async () => {
    const code = encodePairCode('192.168.1.20', BASE_PORT + 1, 88)
    nativeState.native = true
    const body = { ok: true, mode: 'merge', snapshot: snap({ '300': emptyProgress('300') }), changedDesktop: 1, changedPhone: 0 }
    nativeState.post
      .mockResolvedValueOnce({ status: 200, headers: {}, url: '', data: JSON.stringify(body) })
      .mockResolvedValueOnce({ status: 200, headers: {}, url: '', data: body })

    const r1 = await syncFromPhone(code, 'merge', snap({}))
    const r2 = await syncFromPhone(code, 'merge', snap({}))
    expect(nativeState.post).toHaveBeenCalledWith(expect.objectContaining({
      url: `http://192.168.1.20:${BASE_PORT + 1}/api/pair/sync`,
      data: { pin: 88, mode: 'merge', snapshot: snap({}) },
    }))
    expect(r1).toEqual(body)
    expect(r2).toEqual(body)
  })
})
