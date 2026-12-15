import { useEffect, useState } from 'react'

import { ErrorBoundary } from './ErrorBoundary'
import { errorMessage } from './errorMessage'
import { Measured } from './perf/Measured'
import { loadRace, type Race } from './race/load'
import { RaceView } from './RaceView'

/** The race file. BASE_URL keeps the path right when the app is served from a subfolder. */
export const RACE_URL = `${import.meta.env.BASE_URL}races/monza-2024.json`

/** The licence, on GitHub: the deployed app has no copy of its own. */
export const LICENSE_URL = 'https://github.com/Ekanth-Sai/pitwall/blob/main/LICENSE'

/** Where the download is: exactly one of these at a time. */
type LoadState =
  | { readonly status: 'loading' }
  | { readonly status: 'ready'; readonly race: Race }
  | { readonly status: 'error'; readonly message: string }

interface AppProps {
  /** Fetches the race, and stops if `signal` aborts. Swappable so tests need no network. */
  readonly load?: (signal: AbortSignal) => Promise<Race>
}

function loadMonza(signal: AbortSignal): Promise<Race> {
  return loadRace(RACE_URL, fetch, undefined, signal)
}

export function App({ load = loadMonza }: AppProps) {
  const [state, setState] = useState<LoadState>({ status: 'loading' })

  useEffect(() => {
    // set to false by the cleanup below, when `load` changes or the page goes away:
    // a download that finishes after that must not overwrite newer state
    let current = true
    // aborted by the same cleanup, so a download nobody will use stops instead of finishing
    const controller = new AbortController()
    async function run() {
      let next: LoadState
      try {
        next = { status: 'ready', race: await load(controller.signal) }
      } catch (error) {
        next = { status: 'error', message: errorMessage(error) }
      }
      if (current) {
        setState(next)
      }
    }
    void run()
    return () => {
      current = false
      controller.abort()
    }
  }, [load])

  return (
    <>
      <main>
        <h1>pitwall</h1>
        {state.status === 'loading' && <p role="status">Loading the race...</p>}
        {state.status === 'error' && <p role="alert">Could not load the race: {state.message}</p>}
        {state.status === 'ready' && (
          // inside <main>, so the title and the footer stay if the race can't be drawn
          <ErrorBoundary>
            {/* `pnpm perf` builds in "perf" mode; every other build drops Measured altogether */}
            {import.meta.env.MODE === 'perf' ? (
              <Measured>
                <RaceView race={state.race} />
              </Measured>
            ) : (
              <RaceView race={state.race} />
            )}
          </ErrorBoundary>
        )}
      </main>
      {/* outside <main>, so it's the page's footer landmark ("contentinfo") for screen readers */}
      <footer>
        <p>
          Data from <a href="https://openf1.org">OpenF1</a>. Code under the{' '}
          <a href={LICENSE_URL}>MIT licence</a>.
        </p>
        <p>
          pitwall is unofficial and non-commercial, and is not associated in any way with the
          Formula 1 companies, the FIA or any team. F1, FORMULA ONE, FORMULA 1, FIA FORMULA ONE
          WORLD CHAMPIONSHIP, GRAND PRIX and related marks are trade marks of Formula One Licensing
          B.V. Team names and colours are used only to tell the cars apart.
        </p>
      </footer>
    </>
  )
}
