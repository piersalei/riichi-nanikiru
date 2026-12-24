import { describe, expect, it } from 'vitest'
import { kind, parseHand, sameKind, toCounts } from './tiles'
import { shanten } from './shanten'
import { analyze } from './ukeire'

const sh = (s: string, melds = 0) => shanten(toCounts(parseHand(s)), melds)

describe('tiles', () => {
  it('parses compact notation and red fives', () => {
    expect(parseHand('123m0p7z')).toEqual(['1m', '2m', '3m', '0p', '7z'])
    expect(kind('0p')).toBe(kind('5p'))
    expect(kind('1m')).toBe(0)
    expect(kind('7z')).toBe(33)
    expect(sameKind('0s', '5s')).toBe(true)
    expect(sameKind('5s', '5p')).toBe(false)
  })
})

describe('shanten', () => {
  it('handles standard hands', () => {
    expect(sh('123456789m123p11s')).toBe(-1)
    expect(sh('123456789m123p1s')).toBe(0)
    expect(sh('123456789m12p11s')).toBe(0)
    expect(sh('147m258p369s1234z')).toBe(6)
  })
  it('handles seven pairs and needs seven different kinds', () => {
    expect(sh('1133m5577p2288s1z')).toBe(0)
    expect(sh('1111m5577p2288s1z')).toBeGreaterThan(0)
  })
  it('handles thirteen orphans', () => {
    expect(sh('19m19p19s1234567z')).toBe(0)
    expect(sh('19m19p19s12345677z')).toBe(-1)
  })
  it('handles open hands', () => {
    expect(sh('123m456p7899s', 1)).toBe(0)
    expect(sh('123m456p78955s', 1)).toBe(-1)
  })
})

describe('analyze', () => {
  it('counts only tiles left in hand, not the discarded one', () => {
    const r = analyze(parseHand('123456789m12p11s9p'), [])
    expect(r[0]).toEqual({ discard: '9p', shanten: 0, tiles: [{ tile: '3p', count: 4 }], total: 4 })
  })
  it('subtracts tiles used in melds', () => {
    const r = analyze(parseHand('123m456p12s55s9m'), [['3s', '3s', '3s']])
    expect(r.find((x) => x.discard === '9m')).toMatchObject({ shanten: 0, total: 1 })
  })
  it('merges red and normal fives into one discard and sorts best first', () => {
    const r = analyze(parseHand('0m5m123456p78s1122z'), [])
    expect(r.filter((x) => x.discard === '5m')).toHaveLength(1)
    for (let i = 1; i < r.length; i++) {
      const a = r[i - 1], b = r[i]
      expect(a.shanten < b.shanten || (a.shanten === b.shanten && a.total >= b.total)).toBe(true)
    }
  })
})
