import type { Progress, ProgressSnapshot } from '../app/src/study/store'
import type { SyncMode } from '../app/src/study/sync'

export const BASE_PORT: number
export const MAX_PORT_OFFSET: number

export function encodePairCode(ip: string, port: number, pin: number): string
export function decodePairCode(raw: string): { ip: string; port: number; pin: number } | null
export function pickLanIps(
  ifaces: Record<string, Array<{ address: string; family: string | number; internal: boolean }> | undefined>,
): Array<{ ip: string; iface: string }>
export function mergeProgress(a: Progress, b: Progress): Progress
export function mergeSnapshots(
  desktop: ProgressSnapshot,
  phone: ProgressSnapshot,
  mode: SyncMode,
): { snapshot: ProgressSnapshot; changedDesktop: number; changedPhone: number }
