// Generate quantitative explanations using the app's own hand evaluator.
import { readFileSync, writeFileSync } from 'node:fs'
import { strict as assert } from 'node:assert'
import { parseHand, sameKind, tileName } from '../app/src/engine/tiles.ts'
import { analyze } from '../app/src/engine/ukeire.ts'

const rows = (kind: string) => readFileSync(new URL('../books/agari.'+kind+'.txt', import.meta.url), 'utf8').trim().split('\n')
const ties = new Map(rows('study').map(line => line.split('|') as [string,string]))
const problems = rows('hands').map((line,i) => {
  const [id,source,h,draw,keys] = line.split(' ')
  const no = i+1, hand = parseHand(h), [answer,...alt] = keys.split('/')
  assert.equal(no,+id)
  assert.equal(+source,10+2*Math.floor(i/2))
  const options = analyze([...hand,draw],[]).filter(o => o.shanten===0)
  const best = options.filter(o => o.total===options[0].total)
  const selected = best.find(o => sameKind(o.discard,answer))
  assert(selected && alt.every(t=>best.some(o=>sameKind(o.discard,t))),line)
  assert.equal(ties.has(id),best.length>1,line)
  const zh = [
    {text:'打'}, {tile:answer}, {text:'，听'}, {hand:selected.tiles.map(t=>t.tile)},
    {text:'，共 '+selected.tiles.length+' 种 '+selected.total+' 枚。\n'+selected.tiles.map(t=>tileName(t.tile)+'剩 '+t.count+' 枚').join('，')+'。'},
  ]
  const other = options.find(o=>o.total<selected.total)
  if (ties.has(id)) zh.push({text:'\n'+ties.get(id)})
  else if(other) zh.push({text:'\n若打'+tileName(other.discard)+'，听'+other.tiles.map(t=>tileName(t.tile)).join('、')+'，共 '+other.total+' 枚，少 '+(selected.total-other.total)+' 枚。'})
  return { no, round:'',seat:'',turn:0,dora:[],hand,draw,melds:[],answer,...(alt.length ? {alt} : {}),
    action:'discard',accepts:[],explanation:[],zh,answerScan:{book:'agari',page:no,caption:'原书解答 '+id},
    prompt:[[{text:'切哪张能听最多枚？枚数相同时，再比较打点。'}]] }
})
assert.equal(problems.length,117)
writeFileSync(new URL('../books/agari.json', import.meta.url), JSON.stringify({ id:'agari',title:'和牌率提升 5% 何切',lang:'ja',problems }))
console.log(problems.length,'answers verified,',ties.size,'ties')
