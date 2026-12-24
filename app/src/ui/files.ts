import { Capacitor } from '@capacitor/core'
import { Directory, Encoding, Filesystem } from '@capacitor/filesystem'
import { Share } from '@capacitor/share'

/** Saves text through the Android share sheet, or as a download in a browser. Returns a status line. */
export async function saveFile(name: string, data: string): Promise<string> {
  if (Capacitor.isNativePlatform()) {
    const { uri } = await Filesystem.writeFile({ path: name, data, directory: Directory.Cache, encoding: Encoding.UTF8 })
    await Share.share({ title: name, files: [uri] }).catch(() => undefined)
    return '请在分享菜单里选择保存位置。'
  }
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([data], { type: 'application/json' }))
  a.download = name
  a.click()
  URL.revokeObjectURL(a.href)
  return '已导出进度文件。'
}
