/** What a FrameStats has seen lately, in ms. */
export interface Summary {
  /** How many values the summary is over: at most the FrameStats' size. */
  readonly count: number
  readonly p50: number
  readonly p95: number
  readonly max: number
}

/**
 * The value that a fraction `p` of `sorted` is at or below (nearest rank): 0.5 is the median, 1 the
 * largest. `sorted` must be in ascending order.
 */
export function percentile(sorted: Float64Array, p: number): number {
  // an empty array, and any p outside (0, 1], give an index with nothing there
  const value = sorted[Math.ceil(p * sorted.length) - 1]
  if (value === undefined) {
    throw new RangeError(`no ${String(p)} percentile of ${String(sorted.length)} values`)
  }
  return value
}

/**
 * The last `size` values added (frame times, in ms), and their percentiles.
 *
 * A ring buffer: once it's full, each new value overwrites the oldest, so it never holds more than
 * `size` numbers however long the race plays.
 */
export class FrameStats {
  private readonly values: Float64Array
  /** How many slots hold a value: grows to the size, then stays there. */
  private count = 0
  /** Where the next value goes. */
  private next = 0

  constructor(size = 600) {
    if (!Number.isInteger(size) || size < 1) {
      throw new RangeError(`a FrameStats needs room for at least 1 value, not ${String(size)}`)
    }
    this.values = new Float64Array(size)
  }

  add(ms: number): void {
    this.values[this.next] = ms
    this.next = (this.next + 1) % this.values.length
    this.count = Math.min(this.count + 1, this.values.length)
  }

  /** The percentiles of what's held now, or null before the first value. */
  summary(): Summary | null {
    if (this.count === 0) {
      return null
    }
    // until the buffer wraps, the values are the first `count` slots; after, they're all of it
    const sorted = this.values.slice(0, this.count).sort()
    return {
      count: this.count,
      p50: percentile(sorted, 0.5),
      p95: percentile(sorted, 0.95),
      max: percentile(sorted, 1),
    }
  }
}
