import { Capacitor } from '@capacitor/core'
import { Preferences } from '@capacitor/preferences'

/**
 * WebView localStorage reaches disk a few seconds late, so killing the app could lose the last answer.
 * On Android every write also goes to native storage, which wins at the next start.
 */
export function mirror(key: string, value: string): void {
  localStorage.setItem(key, value)
  if (Capacitor.isNativePlatform()) void Preferences.set({ key, value })
}

export async function mirrorAsync(key: string, value: string): Promise<void> {
  localStorage.setItem(key, value)
  if (Capacitor.isNativePlatform()) await Preferences.set({ key, value })
}

export async function hydrate(): Promise<void> {
  if (!Capacitor.isNativePlatform()) return
  const { keys } = await Preferences.keys()
  for (const key of keys) {
    const { value } = await Preferences.get({ key })
    if (value !== null) localStorage.setItem(key, value)
  }
}
