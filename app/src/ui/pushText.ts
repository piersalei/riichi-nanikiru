import type { Push } from '../book'
import { tileName } from '../engine/tiles'
import { edge, isNear, METRICS, type Metric } from '../study/push'

export const TYPES = ['听牌 · 一家立直', '听牌 · 两家立直', '一向听 · 一家立直', '要不要吃']
const SHAPES = ['三面听', '两面听 25/58', '字牌对碰听', '坎 2/8，筋引挂', '坎 3/7，已见 2 枚', '坎 3/7，无筋', '坎 4/6，两边无筋', '完全一向听', '两面＋两面', '两面＋两坎', '坎张＋两坎']
const DANGER = ['筋 2/3/7/8', '无筋 2/3/7/8', '无筋 4/5/6']
const REL = ['我闲家，立直的是闲家', '我是庄家', '立直的有庄家', '我是闲家', '我是庄家']
const SIT = ['东1局，大家平分', '南1局，大家平分', '南1局，4 万点领先', '南1局，1 万点垫底']
export const SCORES = [[25000, 25000, 25000, 25000], [25000, 25000, 25000, 25000], [40000, 30000, 20000, 10000], [10000, 40000, 30000, 20000]]
export const SEATS = ['我', '下家', '对家', '上家']
export const wind = (p: Push, seat: number) => '东南西北'[(seat - p.oya + 4) % 4]
export const choices = (p: Push): [string, string] => (p.type === 3 ? [`吃，切${tileName(p.tile)}`, '不吃'] : [p.type === 2 ? `押，切${tileName(p.tile)}` : `押，切${tileName(p.tile)}立直`, '弃和'])
export const short = (p: Push): [string, string] => (p.type === 3 ? ['吃', '不吃'] : ['押', '弃'])

export function tags(p: Push): string[] {
  if (p.type === 3) return [`吃前：${SHAPES[p.shape]}`, p.danger ? '吃后听坎张' : '吃后听两面', `鸣牌后 ${p.han} 番`, p.extra ? '门清有平和' : '门清没平和', REL[p.rel], SIT[p.sit]]
  return [SHAPES[p.shape], `${p.han} 番`, `要打的牌：${DANGER[p.danger]}`, REL[p.rel], SIT[p.sit]]
}

const KEEP: Record<number, string> = {
  100: '之后也一直押到底。', 15: '之后继续押，只在终盘摸到无筋 4/5/6 时弃。', 10: '之后中盘起摸到无筋 4/5/6、终盘摸到无筋 2/3/7/8 就弃。',
  5: '之后筋牌可以押，再摸到无筋牌就弃。', 0: '只押这一张，之后除了现物都不押。',
}
const num = (x: number, d: number) => (Math.abs(x) < 0.5 / 10 ** d ? '0' : `${x > 0 ? '+' : '−'}${Math.abs(x).toFixed(d)}`)
export const value = (x: number, m: Metric) => num(x, METRICS[m].digits)

/** Sentences written from the simulated numbers only. */
export function reasons(p: Push, m: Metric): string[] {
  const [a, b] = p.res, [yes, no] = short(p), out: string[] = []
  const d = edge(p, m), M = METRICS[m]
  if (isNear(p, m)) out.push(`按${M.name}，两种选择只差 ${Math.abs(d).toFixed(M.digits)}，选哪个都行。`)
  else out.push(`按${M.name}，${d > 0 ? yes : no}比${d > 0 ? no : yes}多 ${Math.abs(d).toFixed(M.digits)}${m === 'round' ? ' 点' : ''}。`)
  if (p.type === 3) out.push(`吃了和牌率 ${a[0]}%，不吃 ${b[0]}%；放铳率分别是 ${a[1]}% 和 ${b[1]}%。${a[6] < b[6] ? '不吃和得慢，但和到时更大。' : ''}`)
  else out.push(`押的和牌率 ${a[0]}%，放铳率 ${a[1]}%。弃和也不是零风险，仍有 ${b[1]}% 会放铳，另有 ${b[2]}% 被自摸。`)
  const r = edge(p, 'round') > 0, t = edge(p, 'pt') > 0
  if (r !== t && !isNear(p, 'round') && !isNear(p, 'pt')) {
    const why = p.sit === 2 ? '领先时，掉名次的损失比多赢的点数更大' : p.sit === 3 ? '垫底时，输了也很难更差，往上追更划算' : '段位分里垫底扣得多，所以更怕放铳'
    out.push(`只看这一局的点数应该${r ? yes : no}，看段位分则应该${t ? yes : no}：${why}。`)
  }
  if (p.type === 2 && a[9] !== undefined && d > 0) out.push(`押了这张以后：${KEEP[a[9]]}`)
  return out
}
