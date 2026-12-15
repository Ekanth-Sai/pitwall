import { act, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { App, LICENSE_URL, RACE_URL } from './App.tsx'
import type { Car, Race } from './race/load'
import { Projection } from './track/projection'

function makeCar(number: number, x: number[], y: number[]): Car {
  return {
    number,
    acronym: 'TST',
    name: 'Test DRIVER',
    team: 'Test Team',
    colour: '#3671C6',
    ink: 'white',
    t: new Float64Array(x.map((_, i) => i * 250)),
    x: new Float64Array(x),
    y: new Float64Array(y),
  }
}

function makeRace(location: string, cars: readonly Car[]): Race {
  return {
    name: 'Race',
    location,
    year: 2024,
    start: new Date('2024-09-01T13:03:34Z'),
    durationMs: 1000,
    track: {
      rotation: 90,
      bounds: [0, 0, 100, 50],
      circuit: [
        [0, 0],
        [100, 0],
        [100, 50],
      ],
      pitLane: null,
    },
    cars,
  }
}

const race = makeRace('Monza', [makeCar(1, [10, 20], [5, 6]), makeCar(16, [30], [40])])

/** A promise and the function that settles it, for tests that decide when a download ends. */
function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((res) => {
    resolve = res
  })
  return { promise, resolve }
}

const never = () => new Promise<Race>(() => undefined)

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

describe('App', () => {
  it('shows the project name as the page heading', () => {
    render(<App load={never} />)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('pitwall')
  })

  it('credits OpenF1 with a link', () => {
    render(<App load={never} />)
    expect(screen.getByRole('link', { name: 'OpenF1' })).toHaveAttribute(
      'href',
      'https://openf1.org',
    )
  })

  it('says in the footer that it is unofficial, and whose the trade marks are', () => {
    render(<App load={never} />)
    const footer = screen.getByRole('contentinfo')
    expect(footer).toHaveTextContent(
      'pitwall is unofficial and non-commercial, and is not associated in any way with the Formula 1 companies, the FIA or any team.',
    )
    expect(footer).toHaveTextContent('are trade marks of Formula One Licensing B.V.')
    expect(footer).toHaveTextContent('Team names and colours are used only to tell the cars apart.')
  })

  it('links to the licence', () => {
    render(<App load={never} />)
    expect(screen.getByRole('link', { name: 'MIT licence' })).toHaveAttribute('href', LICENSE_URL)
  })

  it('says it is loading until the race arrives', () => {
    render(<App load={never} />)
    expect(screen.getByRole('status')).toHaveTextContent('Loading the race')
    expect(screen.queryByRole('img', { name: 'Track map' })).not.toBeInTheDocument()
  })

  it('draws the track and one dot per car once the race arrives', async () => {
    const { container } = render(<App load={() => Promise.resolve(race)} />)
    expect(await screen.findByRole('img', { name: 'Track map' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 2 })).toHaveTextContent('Monza 2024 · Race')
    expect(container.querySelectorAll('g.car')).toHaveLength(2)
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  it('measures the race only in a perf build', async () => {
    const { unmount } = render(<App load={() => Promise.resolve(race)} />)
    await screen.findByRole('img', { name: 'Track map' })
    expect(screen.queryByRole('complementary', { name: 'Frame stats' })).not.toBeInTheDocument()
    unmount()

    vi.stubEnv('MODE', 'perf')
    render(<App load={() => Promise.resolve(race)} />)
    await screen.findByRole('img', { name: 'Track map' })
    expect(screen.getByRole('complementary', { name: 'Frame stats' })).toBeInTheDocument()
  })

  it('puts each car at its first sample', async () => {
    const { container } = render(<App load={() => Promise.resolve(race)} />)
    await screen.findByRole('img', { name: 'Track map' })
    const [x, y] = new Projection(90, [0, 0, 100, 50]).project(10, 5)
    expect(container.querySelector('g.car')).toHaveAttribute(
      'transform',
      `translate(${x.toFixed(1)} ${y.toFixed(1)})`,
    )
  })

  it('leaves out a car with no samples', async () => {
    const empty = makeRace('Monza', [makeCar(1, [10], [5]), makeCar(2, [], [])])
    const { container } = render(<App load={() => Promise.resolve(empty)} />)
    await screen.findByRole('img', { name: 'Track map' })
    expect(container.querySelectorAll('g.car')).toHaveLength(1)
  })

  it('shows why the race could not be loaded', async () => {
    render(<App load={() => Promise.reject(new Error('HTTP 404'))} />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not load the race: HTTP 404')
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  it('shows a failure that is not an Error too', async () => {
    // a swapped-in loader could reject with anything, which is the case tested here
    // eslint-disable-next-line @typescript-eslint/prefer-promise-reject-errors
    render(<App load={() => Promise.reject('timed out')} />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not load the race: timed out')
  })

  it('ignores a download that finishes after a newer one', async () => {
    const old = deferred<Race>()
    const { rerender } = render(<App load={() => old.promise} />)
    rerender(<App load={() => Promise.resolve(makeRace('Spa', []))} />)
    expect(await screen.findByRole('heading', { level: 2 })).toHaveTextContent('Spa')
    // act() waits for React to finish whatever the late download triggers
    await act(async () => {
      old.resolve(race)
      await old.promise
    })
    expect(screen.getByRole('heading', { level: 2 })).toHaveTextContent('Spa')
  })

  it('stops the download when the page goes away', () => {
    const load = vi.fn<(signal: AbortSignal) => Promise<Race>>(never)
    const { unmount } = render(<App load={load} />)
    const signal = load.mock.calls[0]?.[0]
    expect(signal?.aborted).toBe(false)
    unmount()
    expect(signal?.aborted).toBe(true)
  })

  it('stops the old download when a newer one starts', () => {
    const first = vi.fn<(signal: AbortSignal) => Promise<Race>>(never)
    const second = vi.fn<(signal: AbortSignal) => Promise<Race>>(never)
    const { rerender } = render(<App load={first} />)
    rerender(<App load={second} />)
    expect(first.mock.calls[0]?.[0].aborted).toBe(true)
    expect(second.mock.calls[0]?.[0].aborted).toBe(false)
  })

  it('downloads the Monza file by default', async () => {
    const fetchMock = vi.fn(() => Promise.resolve(new Response(null, { status: 404 })))
    vi.stubGlobal('fetch', fetchMock)
    render(<App />)
    expect(await screen.findByRole('alert')).toHaveTextContent('HTTP 404')
    expect(fetchMock).toHaveBeenCalledWith(RACE_URL, expect.anything())
  })

  it('keeps the title and footer when the race cannot be drawn', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined)
    const broken = makeRace('Monza', [])
    const load = () =>
      Promise.resolve({ ...broken, track: { ...broken.track, bounds: [0, 0, 0, 0] as const } })

    render(<App load={load} />)

    expect(await screen.findByRole('alert')).toHaveTextContent('empty bounds')
    expect(screen.getByRole('heading', { name: 'pitwall' })).toBeInTheDocument()
    expect(screen.getByRole('contentinfo')).toHaveTextContent('unofficial')
  })
})
