import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { BASE_PORT, encodePairCode } from '../../../tools/sync_protocol.mjs'
import { emptyProgress, loadProgress, saveProgress } from '../study/store'
import { SyncPanel } from './SyncPanel'

beforeEach(() => {
  localStorage.clear()
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

describe('SyncPanel', () => {
  it('shows launcher guidance when opened via file://', () => {
    render(<SyncPanel bookIds={['300']} onSynced={vi.fn()} modeOverride="file" />)
    expect(screen.getByText(/何切\.command/)).toBeTruthy()
    expect(screen.getByText(/何切\.bat/)).toBeTruthy()
  })

  it('hosts a pairing session, applies synced progress, and closes cleanly on cancel or unmount', async () => {
    vi.useFakeTimers()
    saveProgress({ ...emptyProgress('300'), read: [1] })
    const code = encodePairCode('192.168.1.42', BASE_PORT, 17)
    const syncedSnap = { app: 'qiepai', version: 1, books: { '300': { ...emptyProgress('300'), read: [1, 2] } } }
    const fetchSpy = vi.fn(async (url: string) => {
      if (url === '/api/pair/open') {
        return new Response(JSON.stringify({
          id: 'sess-1',
          code,
          ip: '192.168.1.42',
          port: BASE_PORT,
          alternates: [{ ip: '192.168.1.42', iface: 'en0', code }],
          expiresAt: Date.now() + 60_000,
        }), { status: 200 })
      }
      if (url.startsWith('/api/pair/status')) {
        return new Response(JSON.stringify({
          status: 'done',
          mode: 'merge',
          snapshot: syncedSnap,
          changedDesktop: 1,
          changedPhone: 1,
        }), { status: 200 })
      }
      return new Response(JSON.stringify({ ok: true }), { status: 200 })
    })
    vi.stubGlobal('fetch', fetchSpy)

    const onSynced = vi.fn()
    const { unmount } = render(<SyncPanel bookIds={['300']} onSynced={onSynced} modeOverride="host" />)
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: '开始对接' })) })
    expect(screen.getByText(code)).toBeTruthy()

    await act(async () => { await vi.advanceTimersByTimeAsync(650) })
    expect(loadProgress('300').read).toEqual([1, 2])
    expect(onSynced).toHaveBeenCalledTimes(1)
    expect(screen.getByRole('status').textContent).toContain('本机更新 1 本书')
    expect(fetchSpy).toHaveBeenCalledWith('/api/pair/ack', expect.anything())

    // Start again and cancel
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: '开始对接' })) })
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: '取消对接' })) })
    expect(fetchSpy).toHaveBeenCalledWith('/api/pair/close', expect.anything())

    // Start again and unmount
    fetchSpy.mockClear()
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: '开始对接' })) })
    unmount()
    expect(fetchSpy).toHaveBeenCalledWith('/api/pair/close', expect.anything())
  })

  it('validates client pair code locally, sends chosen mode, and shows friendly errors', async () => {
    const fetchSpy = vi.fn()
    vi.stubGlobal('fetch', fetchSpy)
    const onSynced = vi.fn()
    render(<SyncPanel bookIds={['300']} onSynced={onSynced} modeOverride="client" />)

    fireEvent.change(screen.getByRole('textbox', { name: '对接号' }), { target: { value: 'BAD' } })
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: '连接并同步' })) })
    expect(screen.getByRole('status').textContent).toContain('对接号格式不对')
    expect(fetchSpy).not.toHaveBeenCalled()

    const code = encodePairCode('192.168.1.42', BASE_PORT, 33)
    const syncedSnap = { app: 'qiepai', version: 1, books: { '300': { ...emptyProgress('300'), read: [7] } } }
    fetchSpy.mockResolvedValueOnce(new Response(JSON.stringify({
      ok: true,
      mode: 'desktop-to-phone',
      snapshot: syncedSnap,
      changedDesktop: 0,
      changedPhone: 1,
    }), { status: 200 }))

    fireEvent.change(screen.getByRole('textbox', { name: '对接号' }), { target: { value: code } })
    fireEvent.click(screen.getByRole('button', { name: '电脑 → 手机' }))
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: '连接并同步' })) })
    expect(loadProgress('300').read).toEqual([7])
    expect(onSynced).toHaveBeenCalledTimes(1)
    expect(screen.getByRole('status').textContent).toContain('更新 1 本书')

    fetchSpy.mockResolvedValueOnce(new Response(JSON.stringify({ error: '对接号不对，请核对电脑上的对接号。' }), { status: 403 }))
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: '连接并同步' })) })
    expect(screen.getByRole('status').textContent).toBe('对接号不对，请核对电脑上的对接号。')
  })
})
