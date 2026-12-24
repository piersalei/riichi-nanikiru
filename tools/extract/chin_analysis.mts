/** Dense flush hands can take seconds to enumerate on a phone. Use the app engine at build time. */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { analyze } from '../../app/src/engine/ukeire.ts'
import { parseHand } from '../../app/src/engine/tiles.ts'

const base = new URL('../../books/', import.meta.url)
const rows = readFileSync(new URL('chin.hands.txt',base),'utf8').trim().split('\n')
const data = rows.map(row => {
  const [h,d] = row.split(' ')
  const hand = parseHand(h.slice(1)+d+h[0])
  return {hand, options: analyze(hand, [])}
})
mkdirSync(new URL("../../work/", import.meta.url), { recursive: true })
writeFileSync(new URL('../../work/chin.analysis.json',import.meta.url),JSON.stringify(data))
