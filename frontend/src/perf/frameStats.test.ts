import { describe, expect, it } from 'vitest'

import { FrameStats, percentile } from './frameStats'

describe('percentile', () => {
  const sorted = Float64Array.from([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])

  it('picks the nearest rank', () => {
    expect(percentile(sorted, 0.5)).toBe(5)
    expect(percentile(sorted, 0.95)).toBe(10)
    expect(percentile(sorted, 0.91)).toBe(10)
    expect(percentile(sorted, 0.9)).toBe(9)
    expect(percentile(sorted, 1)).toBe(10)
    expect(percentile(sorted, 0.01)).toBe(1)
  })

  it('has no percentile of nothing, or outside (0, 1]', () => {
    expect(() => percentile(new Float64Array(0), 0.5)).toThrow(RangeError)
    for (const p of [0, -0.5, 1.01, Number.NaN]) {
      expect(() => percentile(sorted, p)).toThrow(RangeError)
    }
  })
})

describe('FrameStats', () => {
  it('has no summary before the first value', () => {
    expect(new FrameStats().summary()).toBeNull()
  })

  it('summarises the values so far, whatever order they came in', () => {
    const stats = new FrameStats(10)
    for (const ms of [16, 17, 50, 16, 15]) {
      stats.add(ms)
    }
    expect(stats.summary()).toEqual({ count: 5, p50: 16, p95: 50, max: 50 })
  })

  it('sorts by value, not as text', () => {
    // a plain array's sort() would put 100 before 9
    const stats = new FrameStats(2)
    stats.add(100)
    stats.add(9)
    expect(stats.summary()).toEqual({ count: 2, p50: 9, p95: 100, max: 100 })
  })

  it('keeps only the last values once full', () => {
    const stats = new FrameStats(3)
    for (const ms of [90, 80, 1, 2, 3]) {
      stats.add(ms)
    }
    // 90 and 80 were overwritten
    expect(stats.summary()).toEqual({ count: 3, p50: 2, p95: 3, max: 3 })
    stats.add(4)
    expect(stats.summary()).toEqual({ count: 3, p50: 3, p95: 4, max: 4 })
  })

  it('needs room for at least one whole value', () => {
    for (const size of [0, -1, 1.5, Number.NaN]) {
      expect(() => new FrameStats(size)).toThrow(RangeError)
    }
    new FrameStats(1).add(5)
  })
})
