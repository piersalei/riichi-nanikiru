import type { Push } from '../book'

export type Metric = 'pt' | 'half' | 'round'
/** `near`: differences below this are too small to call either choice wrong. */
export const METRICS: Record<Metric, { name: string; col: number; near: number; digits: number; about: string }> = {
  pt: { name: '段位分', col: 8, near: 0.5, digits: 1, about: '天凤七段：一位 +90，二位 +45，四位 −135' },
  half: { name: '半庄收支', col: 7, near: 0.3, digits: 1, about: '打完半庄的平均得分' },
  round: { name: '局收支', col: 6, near: 100, digits: 0, about: '只看这一局的点数' },
}
export type PushGrade = 'right' | 'near' | 'wrong'

export const edge = (p: Push, m: Metric) => p.res[0][METRICS[m].col] - p.res[1][METRICS[m].col]
export const isNear = (p: Push, m: Metric) => Math.abs(edge(p, m)) < METRICS[m].near
export function gradePush(p: Push, push: boolean, m: Metric): PushGrade {
  return isNear(p, m) ? 'near' : edge(p, m) > 0 === push ? 'right' : 'wrong'
}

const key = (p: Push, turn: number, han: number) => [p.type, p.shape, han, p.danger, p.rel, p.extra, p.sit, turn].join()
/** Finds the simulated result for the same conditions with another turn or hand value. */
const indexes = new WeakMap<Push[], Map<string, Push>>()
export function siblings(all: Push[]) {
  const map = indexes.get(all) ?? new Map(all.map((p) => [key(p, p.turn, p.han), p]))
  indexes.set(all, map)
  return {
    turns: (p: Push) => Array.from({ length: 14 }, (_, i) => map.get(key(p, i + 2, p.han))).filter((x) => !!x),
    hans: (p: Push) => [1, 2, 3, 4].map((h) => map.get(key(p, p.turn, h))).filter((x) => !!x),
  }
}
