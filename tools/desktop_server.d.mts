import type http from 'node:http'

export type DesktopServerOptions = {
  rootDir?: string
  port?: number
  idleMs?: number
  startupGraceMs?: number
  pairTtlMs?: number
  getInterfaces?: () => Record<string, Array<{ address: string; family: string | number; internal: boolean }> | undefined>
  isLoopback?: (req: http.IncomingMessage) => boolean
  onAutoExit?: () => void
}

export function createDesktopServer(opts?: DesktopServerOptions): http.Server
