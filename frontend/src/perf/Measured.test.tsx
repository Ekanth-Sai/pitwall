import { act, render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { beforeEach, describe, expect, it } from 'vitest'

import { CHECK_MEASURE, DOWNLOAD_MEASURE } from '../race/load'
import { installFakeFrames } from '../test/frames'
import { Measured, REFRESH_FRAMES } from './Measured'

beforeEach(() => {
  performance.clearMeasures()
})

// renders the panel around `children` (a paragraph unless given); `frames(n, ms)` runs n frames,
// ms apart
function setup(children: ReactNode = <p>the race</p>) {
  const fake = installFakeFrames()
  let wall = 0
  render(<Measured>{children}</Measured>)
  function frames(n: number, ms: number) {
    for (let k = 0; k < n; k++) {
      wall += ms
      act(() => {
        fake.step(wall)
      })
    }
  }
  const panel = () => screen.getByRole('complementary', { name: 'Frame stats' })
  return { frames, panel }
}

describe('Measured', () => {
  it('draws what it measures', () => {
    setup()
    expect(screen.getByText('the race')).toBeInTheDocument()
  })

  it('shows nothing until the first refresh', () => {
    const { frames, panel } = setup()
    frames(REFRESH_FRAMES - 1, 16)
    expect(panel()).toHaveTextContent('frame: none yet')
    expect(panel()).toHaveTextContent('render: none yet')
  })

  it('shows the time between frames, from the second frame on', () => {
    const { frames, panel } = setup()
    frames(REFRESH_FRAMES - 1, 16)
    // one slow frame, then refresh
    frames(1, 40)
    expect(panel()).toHaveTextContent(
      `frame: p50 16.0 · p95 16.0 · max 40.0 ms (${String(REFRESH_FRAMES - 1)})`,
    )
  })

  it('counts each render of what it wraps, and not its own refreshes', () => {
    const { frames, panel } = setup()
    frames(3 * REFRESH_FRAMES, 16)
    // drawn once, when it appeared, though the panel has refreshed three times.
    expect(panel()).toHaveTextContent(/render: p50 \d+\.\d · p95 \d+\.\d · max \d+\.\d ms \(1\)/)
  })

  it('records how long each render took', () => {
    // takes at least 5 ms to draw
    function Slow() {
      const end = performance.now() + 5
      while (performance.now() < end) {
        // wait
      }
      return <p>slow</p>
    }
    const { frames, panel } = setup(<Slow />)
    frames(REFRESH_FRAMES, 16)
    const p50 = /render: p50 (\d+\.\d)/.exec(panel().textContent)?.[1]
    expect(Number(p50)).toBeGreaterThanOrEqual(5)
  })

  it('updates only once a refresh', () => {
    const { frames, panel } = setup()
    frames(REFRESH_FRAMES, 16)
    frames(REFRESH_FRAMES - 1, 30)
    expect(panel()).toHaveTextContent('max 16.0 ms')
    frames(1, 30)
    expect(panel()).toHaveTextContent('max 30.0 ms')
  })

  it("shows how long the race took to load, or a dash for what hasn't happened", () => {
    performance.measure(DOWNLOAD_MEASURE, { start: 0, end: 120 })
    const { panel } = setup()
    expect(panel()).toHaveTextContent('load: 120 ms download and parse · - check')
  })

  it('shows the latest load when there were several', () => {
    performance.measure(CHECK_MEASURE, { start: 0, end: 300 })
    performance.measure(CHECK_MEASURE, { start: 0, end: 350 })
    const { panel } = setup()
    expect(panel()).toHaveTextContent('· 350 ms check')
  })
})
