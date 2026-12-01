import { Profiler, useRef, useState, type ReactNode } from 'react'

import { CHECK_MEASURE, DOWNLOAD_MEASURE } from '../race/load'
import { useAnimationFrame } from '../replay/useAnimationFrame'
import { FrameStats, type Summary } from './frameStats'

/** How often the numbers change, in frames: about once a second at 60 Hz. */
export const REFRESH_FRAMES = 60

interface Shown {
  readonly frames: Summary | null
  readonly renders: Summary | null
}

function line(label: string, summary: Summary | null): string {
  if (summary === null) {
    return `${label}: none yet`
  }
  const { p50, p95, max, count } = summary
  return `${label}: p50 ${p50.toFixed(1)} · p95 ${p95.toFixed(1)} · max ${max.toFixed(1)} ms (${String(count)})`
}

/** How long a performance.measure took, or a dash if it hasn't run. */
function took(name: string): string {
  const entry = performance.getEntriesByName(name, 'measure').at(-1)
  return entry === undefined ? '-' : `${entry.duration.toFixed(0)} ms`
}

/**
 * The numbers, refreshed every REFRESH_FRAMES frames. Its own component, so its refreshments don't
 * draw `Measured` again: that would make the Profiler report a render of the race that never
 * happened.
 */
function Panel({ renders }: { readonly renders: FrameStats }) {
  const [frames] = useState(() => new FrameStats())
  const [shown, setShown] = useState<Shown>({ frames: null, renders: null })
  // refs, not state: changing them every frame mustn't draw the panel again
  const last = useRef<number | null>(null)
  const count = useRef(0)

  useAnimationFrame((now) => {
    if (last.current !== null) {
      frames.add(now - last.current)
    }
    last.current = now
    count.current += 1
    if (count.current % REFRESH_FRAMES === 0) {
      setShown({ frames: frames.summary(), renders: renders.summary() })
    }
  })

  return (
    <aside className="frame-stats" aria-label="Frame stats">
      <p>{line('frame', shown.frames)}</p>
      <p>{line('render', shown.renders)}</p>
      <p>{`load: ${took(DOWNLOAD_MEASURE)} download and parse · ${took(CHECK_MEASURE)} check`}</p>
    </aside>
  )
}

/**
 * Shows how the page keeps up: the time between screen refreshes over the last 600 frames (about
 * 10 s), and how long React took to draw `children` over their last 600 renders, which can span
 * much longer when the race is paused. Updated about once a second.
 *
 * Only for `pnpm perf`: React reports render times in a production bundle only inn its profiling
 * build, which the mode switches to.  
 */
export function Measured({ children }: { readonly children: ReactNode }) {
  // never changes, so Measured draws only once, and the Profiler reports only `children's` renders
  const [renders] = useState(() => new FrameStats())

  return (
    <>
      <Profiler
        id="race"
        onRender={(_id, _phase, actualMs) => {
          renders.add(actualMs)
        }}
      >
        {children}
      </Profiler>
      <Panel renders={renders} />
    </>
  )
}
