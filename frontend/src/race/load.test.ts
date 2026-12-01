import { describe, expect, it, vi } from 'vitest'

import monza from '../../public/races/monza-2024.json?raw'
import {
  CHECK_MEASURE,
  DOWNLOAD_MEASURE,
  either,
  firstNonInteger,
  loadRace,
  parseRace,
  ReplayError,
  undelta,
} from './load'

// One car in the export's format, with the three samples. `changes` replaces some of its fields.
function carJson(changes: Record<string, unknown> = {}) {
  return {
    number: 16,
    acronym: 'LEC',
    name: 'Charles LECLERC',
    team: 'Ferrari',
    colour: 'E80020',
    ink: 'white',
    t: [56, 200, 240],
    x: [-1151, 0, 3],
    y: [1892, 2, -1],
    ...changes,
  }
}

// A small race in the export's format with the cars given.
function raceJson(cars = [carJson()]) {
  return {
    format: 1,
    session: { name: 'Race', location: 'Monza', year: 2024 },
    start: '2024-09-01T13:03:34.412+00:00',
    duration_ms: 1000,
    track: {
      format: 1,
      rotation: -64.63,
      bounds: [0, 0, 10, 10],
      circuit: [
        [0, 0],
        [10, 0],
        [10, 10],
      ],
      pit_lane: null,
    },
    cars,
  }
}

function okResponse(body: unknown): Response {
  return new Response(JSON.stringify(body), { status: 200 })
}

describe('undelta', () => {
  it('rebuilds absolute values with a running sum', () => {
    expect(Array.from(undelta([5, 1, 2]))).toEqual([5, 6, 8])
  })

  it('handles an empty column', () => {
    expect(undelta([])).toHaveLength(0)
  })
})

describe('firstNonInteger', () => {
  it('finds the first value that is not a whole number', () => {
    expect(firstNonInteger([1, -2, 0, 3.5, 4.5])).toBe(3)
    expect(firstNonInteger([1, '2'])).toBe(1)
    expect(firstNonInteger([null])).toBe(0)
  })

  it('rejects whole numbers too big to be exact', () => {
    expect(firstNonInteger([2 ** 53 - 1, 2 ** 53])).toBe(1)
  })

  it('finds nothing when every value is a whole number, or there are none', () => {
    expect(firstNonInteger([0, -1, 2 ** 53 - 1])).toBe(-1)
    expect(firstNonInteger([])).toBe(-1)
  })
})

describe('either', () => {
  it('aborts when either signal does, with its reason', () => {
    for (const k of [0, 1]) {
      const pair = [new AbortController(), new AbortController()] as const
      const signal = either(pair[0].signal, pair[1].signal)
      expect(signal.aborted).toBe(false)
      pair[k]?.abort(`reason ${String(k)}`)
      expect(signal.aborted).toBe(true)
      expect(signal.reason).toBe(`reason ${String(k)}`)
    }
  })

  it('starts aborted when a signal already is', () => {
    const live = new AbortController().signal
    expect(either(AbortSignal.abort('gone'), live).reason).toBe('gone')
    expect(either(live, AbortSignal.abort('late')).reason).toBe('late')
  })
})

describe('parseRace', () => {
  it('decodes the session, track and cars', () => {
    const race = parseRace(raceJson())
    expect(race.location).toBe('Monza')
    expect(race.start.toISOString()).toBe('2024-09-01T13:03:34.412Z')
    expect(race.durationMs).toBe(1000)
    expect(race.track.pitLane).toBeNull()
    const car = race.cars[0]
    expect(car?.colour).toBe('#E80020')
    expect(Array.from(car?.t ?? [])).toEqual([56, 256, 496])
    expect(Array.from(car?.x ?? [])).toEqual([-1151, -1151, -1148])
    expect(Array.from(car?.y ?? [])).toEqual([1892, 1894, 1893])
  })

  it('accepts the real Monza export', () => {
    const race = parseRace(JSON.parse(monza))
    expect(race.cars).toHaveLength(20)
    expect(race.track.circuit).toHaveLength(500)
  })

  it.each([
    ['not an object', () => 'race'],
    ['another format', (r: ReturnType<typeof raceJson>) => ({ ...r, format: 2 })],
    ['a bad start time', (r: ReturnType<typeof raceJson>) => ({ ...r, start: 'Sunday' })],
    [
      'a start time without exactly 3 fraction digits',
      (r: ReturnType<typeof raceJson>) => ({ ...r, start: '2024-09-01T13:03:34.412123+00:00' }),
    ],
    ['no cars', (r: ReturnType<typeof raceJson>) => ({ ...r, cars: [] })],
  ])('rejects %s', (_label, change) => {
    expect(() => parseRace(change(raceJson()))).toThrow(ReplayError)
  })

  it('names the field that failed', () => {
    const race = raceJson([carJson({ colour: '#e80020' })])
    expect(() => parseRace(race)).toThrow('at cars[0].colour')
  })

  it('rejects columns of different lengths', () => {
    const race = raceJson([carJson({ x: [1, 2] })])
    expect(() => parseRace(race)).toThrow('t, x and y must have the same length')
  })

  it('rejects times that do not increase', () => {
    const race = raceJson([carJson({ t: [56, 0, 240] })])
    expect(() => parseRace(race)).toThrow('times must start at 0 or later and strictly increase')
  })

  it('rejects a time before the start', () => {
    const race = raceJson([carJson({ t: [-5, 200, 240] })])
    expect(() => parseRace(race)).toThrow('times must start at 0 or later and strictly increase')
  })

  it('rejects a time after the end', () => {
    const race = raceJson([carJson({ t: [56, 200, 745] })])
    expect(() => parseRace(race)).toThrow('every sample must be within duration_ms')
  })

  it('rejects two cars with the same number', () => {
    const race = raceJson([carJson(), carJson()])
    expect(() => parseRace(race)).toThrow('car numbers must be unique')
  })

  it('rejects bounds with min above max', () => {
    const race = raceJson()
    race.track.bounds = [10, 0, 0, 10]
    expect(() => parseRace(race)).toThrow('min below max')
  })

  it('keeps the message short when many values are wrong', () => {
    // 10 cars, each with a bad x and a bad y: 20 problems
    const cars = Array.from({ length: 10 }, (_, k) =>
      carJson({ number: k + 1, x: [1.5, 0, 0], y: [0, 0, 2.5] }),
    )
    let message = ''
    try {
      parseRace(raceJson(cars))
    } catch (e) {
      message = (e as Error).message
    }
    expect(message).toContain('(and 15 more)')
    expect(message.length).toBeLessThan(2000)
  })

  it('says which position is not an integer, and where', () => {
    const race = raceJson([carJson({ y: [0, 0.5, 0] })])
    expect(() => parseRace(race)).toThrow('[1] is 0.5, not an integer')
    expect(() => parseRace(race)).toThrow('at cars[0].y')
  })

  it('rejects a time that is not an integer', () => {
    const race = raceJson([carJson({ t: [56, 200.5, 240] })])
    expect(() => parseRace(race)).toThrow('[1] is 200.5, not an integer')
  })

  it('shows a bad value as JSON, cut short', () => {
    const nested = raceJson([carJson({ x: [0, [1, 2], 0] })])
    expect(() => parseRace(nested)).toThrow('[1] is [1,2], not an integer')
    const huge = raceJson([carJson({ x: [0, 0, 'a'.repeat(100_000)] })])
    expect(() => parseRace(huge)).toThrow(`[2] is "${'a'.repeat(39)}..., not an integer`)
  })

  it('rejects a column that is not an array', () => {
    const race = raceJson([carJson({ x: 'nope' })])
    expect(() => parseRace(race)).toThrow('expected an array')
  })

  it('rejects a car with no samples', () => {
    const race = raceJson([carJson({ t: [], x: [], y: [] })])
    expect(() => parseRace(race)).toThrow('expected at least 1 sample')
  })
})

// a fetch that never answers, and fails the way fetch does once its signal aborts
function hangingFetch() {
  return vi.fn<typeof fetch>((_url, init) => {
    return new Promise((_resolve, reject) => {
      init?.signal?.addEventListener('abort', () => {
        reject(init.signal?.reason as Error)
      })
    })
  })
}

describe('loadRace', () => {
  it('fetches and parses the file', async () => {
    const fetchFn = vi.fn<typeof fetch>().mockResolvedValue(okResponse(raceJson()))
    const race = await loadRace('/races/test.json', fetchFn)
    expect(race.cars).toHaveLength(1)
    expect(fetchFn).toHaveBeenCalledWith('/races/test.json', expect.anything())
  })

  it('times the download and the check', async () => {
    performance.clearMeasures()
    const fetchFn = vi.fn<typeof fetch>().mockResolvedValue(okResponse(raceJson()))
    await loadRace('/races/test.json', fetchFn)
    expect(performance.getEntriesByName(DOWNLOAD_MEASURE)).toHaveLength(1)
    expect(performance.getEntriesByName(CHECK_MEASURE)).toHaveLength(1)
  })

  it('times nothing that failed', async () => {
    performance.clearMeasures()
    const fetchFn = vi.fn<typeof fetch>().mockResolvedValue(new Response('<html>'))
    await expect(loadRace('/races/test.json', fetchFn)).rejects.toThrow(ReplayError)
    expect(performance.getEntriesByType('measure')).toHaveLength(0)
  })

  it('reports a network failure', async () => {
    const fetchFn = vi.fn<typeof fetch>().mockRejectedValue(new TypeError('offline'))
    await expect(loadRace('/races/test.json', fetchFn)).rejects.toThrow(
      'could not download /races/test.json: TypeError: offline',
    )
  })

  it('says it was cancelled, not that the JSON is bad, when cancelled while reading the body', async () => {
    const cancel = new AbortController()
    const halfway = {
      ok: true,
      json: () => Promise.reject(new DOMException('aborted', 'AbortError')),
    } as unknown as Response
    const fetchFn = vi.fn<typeof fetch>(() => {
      cancel.abort()
      return Promise.resolve(halfway)
    })
    await expect(loadRace('/races/test.json', fetchFn, 30_000, cancel.signal)).rejects.toThrow(
      'could not download /races/test.json: cancelled',
    )
  })

  it('says it timed out, not that the JSON is bad, when reading the body takes too long', async () => {
    const slow = {
      ok: true,
      json: () => Promise.reject(new DOMException('signal timed out', 'TimeoutError')),
    } as unknown as Response
    const fetchFn = vi.fn<typeof fetch>().mockResolvedValue(slow)
    await expect(loadRace('/races/test.json', fetchFn, 10)).rejects.toThrow('timed out after 10 ms')
  })

  it('reports an HTTP error', async () => {
    const fetchFn = vi.fn<typeof fetch>().mockResolvedValue(new Response('', { status: 404 }))
    await expect(loadRace('/races/test.json', fetchFn)).rejects.toThrow('HTTP 404')
  })

  it('reports a body that is not JSON', async () => {
    const fetchFn = vi.fn<typeof fetch>().mockResolvedValue(new Response('<html>'))
    await expect(loadRace('/races/test.json', fetchFn)).rejects.toThrow('is not valid JSON')
  })

  it('gives up after the timeout', async () => {
    const fetchFn = hangingFetch()
    await expect(loadRace('/races/test.json', fetchFn, 10)).rejects.toThrow('timed out after 10 ms')
  })

  it('stops the download when cancelled', async () => {
    const fetchFn = hangingFetch()
    const cancel = new AbortController()
    const loading = loadRace('/races/test.json', fetchFn, 30_000, cancel.signal)
    expect(fetchFn.mock.calls[0]?.[1]?.signal?.aborted).toBe(false)
    cancel.abort()
    await expect(loading).rejects.toThrow('could not download /races/test.json: cancelled')
    expect(fetchFn.mock.calls[0]?.[1]?.signal?.aborted).toBe(true)
  })
})
