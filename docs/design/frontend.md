# Frontend

The browser app: React + TypeScript, built with Vite, in `frontend/`. P1.2 set up the tooling and
the gates. P1.3 onwards fill it: the track, the dots, the clock and the controls. It gets the same
standards as the Python code: strict types, a linter that uses those types, a formatter, tests
with a 100% coverage gate, and a CI job.

## Stack

| Tool | Version | Job | Python equivalent |
|---|---|---|---|
| Node.js | 22 (`.nvmrc`), at least 22.22.2 (`engines`) | Runs the tools: the browser runs the built app, not Node | the interpreter |
| pnpm | 12.17.0 (`packageManager` in `package.json`) | Installs packages from `pnpm-lock.yaml` | uv |
| Vite | 8.3 | Dev server with instant reload; bundles the app for production | (none) |
| React | 19.3 | Builds the page from components | (none) |
| TypeScript | 6.0 | Types; `tsc` only checks, Vite strips the types when building | mypy |
| ESLint + typescript-eslint | 10.14 + 8.72 | Lint rules, many of them using the types | ruff check |
| Prettier | 3.9 | Formatting | ruff format |
| Vitest + Testing Library | 5.0 + 16.3 | Tests in a simulated browser (jsdom), with v8 coverage | pytest + coverage |
| user-event | 14.6 | Tests click and type the way a user does (P1.5) | (none) |

## Layout

```text
frontend/
├── index.html            the one page; loads src/main.tsx
├── package.json          dependencies and scripts; pins pnpm
├── pnpm-lock.yaml        exact versions of everything installed (commit it, like uv.lock)
├── pnpm-workspace.yaml   pnpm settings: the supply-chain guards below
├── vite.config.ts        Vite + Vitest config, including the coverage gate
├── eslint.config.js      lint rules
├── tsconfig.json         points at the two configs below
├── tsconfig.app.json     types for src/ (the browser code)
├── tsconfig.node.json    types for vite.config.ts (runs in Node)
├── public/               copied as-is into the build: favicon, races/monza-2024.json (P1.1)
├── scripts/
│   ├── interpolation-figure.js  `pnpm figure`: writes docs/figures/interpolation.svg (P1.6)
│   └── screenshot.js     `pnpm screenshot`: writes docs/figures/phase1_replay.png (P1.10)
├── dist-perf/            `pnpm perf`'s build (ignored by git)
└── src/
    ├── main.tsx          entry point: mounts App into index.html's #root
    ├── App.tsx           the top component: downloads the race, then shows it
    ├── RaceView.tsx      the controls and the track with every car on it, playing
    ├── index.css         page-wide styles
    ├── controls/
    │   ├── Controls.tsx  play/pause, 1×/10×, the space bar, race time
    │   └── raceTime.ts   race time as m:ss or h:mm:ss
    ├── figures/          figures for docs/, drawn as React components (not in the app bundle)
    │   ├── InterpolationFigure.tsx  one car through a corner: linear vs Catmull-Rom
    │   └── interpolation.ts  finds the corner, renders the figure to SVG text
    ├── perf/             only in `pnpm perf` builds (P1.7)
    │   ├── frameStats.ts FrameStats: the last 600 frame times and their percentiles
    │   └── Measured.tsx  the frame-stats panel, around the race view
    ├── race/load.ts      downloads and checks the race file, decodes the deltas
    ├── replay/
    │   ├── clock.ts      PlaybackClock: race time from wall time, speed, play/pause/seek
    │   ├── carTrack.ts   CarTrack: one car's position at any race time
    │   ├── interpolate.ts  Interpolator: linear and Catmull-Rom between two samples
    │   ├── usePlayback.ts  a hook: one clock for the view, and what the controls can do to it
    │   └── useAnimationFrame.ts  a hook that calls back once per screen refresh, while active
    ├── track/
    │   ├── projection.ts world coordinates (decimetres, y up) to SVG coordinates
    │   ├── TrackMap.tsx  the circuit and the dashed pit lane
    │   ├── CarDot.tsx    one car: team colour, number in the ink colour
    │   └── CarKey.tsx    the list of every car beside the map
    └── test/
        ├── setup.ts      runs before every test file
        └── frames.ts     FakeFrames: screen refreshes a test steps by hand
```

Tests sit next to the code they test, as `*.test.ts` or `*.test.tsx`.

## Scripts

Run from `frontend/` as `pnpm <script>`, or from the repo root through the Makefile.

| Script | Make target | Does |
|---|---|---|
| `install --frozen-lockfile` | `make web-install` | Installs exactly what the lockfile says, or fails |
| `dev` | | Dev server on http://localhost:5173, reloads on save |
| `format` | `make web-fmt` | Prettier rewrites files |
| `check` | `make web-check` | The gate, below |
| `build` | `make web-build` | Type check, then bundle into `dist/` |
| `preview` | | Serves `dist/` locally, to try the production build |
| `figure` | | Writes `docs/figures/interpolation.svg` from the Monza race (P1.6) |
| `screenshot` | | Writes `docs/figures/phase1_replay.png`: the live demo (or a URL given) in headless Chrome, 6 s into playing at 10× (P1.10) |
| `perf` | | Builds with the frame-stats panel and React's profiling build, then serves it on http://localhost:4173 (P1.7) |

`pnpm check` runs the same steps as CI, stopping at the first failure:

```mermaid
flowchart LR
    A["prettier --check"] --> B["eslint<br/>no warnings allowed"]
    B --> C["tsc -b<br/>strict types"]
    C --> D["vitest run --coverage<br/>100% gate"]
```

Every gate was checked to fail on purpose with a planted file:
- `xs[0]` returned as a `number` fails `tsc`, because of `noUncheckedIndexedAccess`;
- a `fetch` nobody awaits fails ESLint (`no-floating-promises`);
- an untested function fails the coverage gate.

## Decisions

1. **TypeScript 6.0, not 7.** TypeScript 7 (the compiler rewritten in Go) is out, and the Vite
   template now defaults to it. typescript-eslint 8.72 only supports TypeScript below 6.1, though,
   and type-aware lint rules are worth more here than a faster compiler: the project is small, and
   a cold `tsc` run takes about 3 s. Dependabot ignores TypeScript's minor and major releases
   (its first grouped PR, #151, bumped to 7 and failed CI), so the move is made by hand. Patch
   releases still come through.
   - **When to move:** every phase review runs `pnpm view typescript-eslint peerDependencies`. Once
     the `typescript` range includes a newer version, bump it on a branch of its own.
   - **Cost:** the ignore rule also blocks Dependabot *security* updates for those versions. The risk
     is low because TypeScript is a build tool and never ships to the browser. If an advisory ever
     names it, the phase-review check comes early.
   - **Not chosen:** a separate Dependabot group for the TypeScript toolchain. It would open a red PR
     every week until typescript-eslint caught up, and hold back typescript-eslint's own fixes in
     the meantime.
2. **ESLint, not oxlint.** The template now ships oxlint, a fast linter written in Rust. ESLint
   with typescript-eslint's `strictTypeChecked` preset has the rules that catch real bugs, such as a
   promise nobody awaits or a value typed `any` leaking through. Prettier owns formatting, and
   `eslint-config-prettier` turns off the lint rules that would fight it.
3. **Strictness.** `strict` plus three flags it leaves out:
   - `noUncheckedIndexedAccess`: `xs[i]` has the type `T | undefined`, because the index may be out
     of range. This is the TypeScript version of Python's `IndexError`, caught before running.
   - `exactOptionalPropertyTypes`: an optional property may be missing, but can't be set to
     `undefined` on purpose.
   - `noImplicitOverride`: a method that replaces a parent's must say `override`.
4. **Supply chain.** npm packages have been hijacked to publish malicious versions, and most were
   caught within days. So:
   - `minimumReleaseAge: 10080` (7 days): pnpm won't install a version younger than a week.
     The first install already picked vite 8.3.5 and vitest 5.0.5 over newer releases for this
     reason. The rule covers pnpm itself too: pnpm installs the version named in
     `packageManager`, so that pin is 12.17.0, not the 3-day-old 12.18.0.
   - `strictDepBuilds`: no dependency may run an install script unless it's listed. None needs one.
   - `--frozen-lockfile` in CI, and `pnpm audit --prod` for the packages that ship to the browser.
   - Dependabot opens weekly grouped updates for `frontend/`, like it does for Python, with a
     7-day `cooldown`. CI installs from the lockfile, so pnpm's age check never sees what
     Dependabot writes there; the cooldown applies the same rule on Dependabot's side.
5. **Style.** Prettier with no semicolons and single quotes (the Vite template's style), and 100
   columns to match ruff.
6. **Tests import `describe`, `it` and `expect` from `vitest`** instead of using globals, so every
   name in a test file comes from an import a reader can follow.
7. **Coverage leaves out `main.tsx`.** It only mounts `App` into the page. The tests render `App`
   directly.
8. **pnpm is installed with npm into `~/.local`** (`npm install -g pnpm@12.17.0 --prefix
   ~/.local`). Ubuntu's corepack (0.24) is too old for pnpm 12's layout and fails with
   `Cannot find module …/pnpm.cjs`.
9. **Node floor.** `engines` asks for Node 22.22.2 or later (or 24.15+), because jsdom's
   dependencies do. CI gets the newest 22.x from `.nvmrc`. Ubuntu's own package is 22.22.1, one
   patch behind: the tests pass on it, and pnpm only warns.
10. **Pre-commit.** Prettier formats only the staged files, so a file still being written is left
    alone. ESLint and `tsc` check all of `frontend/` whenever anything in it changes, because a
    change to a config file can break every other file. `make check` stays Python-only: the
    frontend gate is `make web-check`, and both run in CI.
11. **ESLint also checks `.js` files** (`js.configs.recommended`, Node globals), so the config file
    itself and any later script get linted too.
12. **`@types/node` stays on Node 22's types.** `engines` allows Node 22 and 24+, so the types
    follow the oldest of them: code that type-checks then runs on every supported Node, and an API
    that only Node 24 has is a type error. Dependabot ignores their major releases. The major moves
    by hand, in the same PR that raises `.nvmrc` and the `engines` floor.

## Drawing the race (P1.3)

The page downloads `races/monza-2024.json` (the file `make export` writes,
[replay.md](replay.md)), checks it, and draws every car at its first sample. P1.4 makes them
move.

```mermaid
flowchart LR
    A["monza-2024.json<br/>4.08 MB"] --> B["loadRace<br/>fetch, 30 s timeout"]
    B --> C["parseRace<br/>zod check, undo the deltas"]
    C --> D["Race<br/>typed, Float64Array per car"]
    D --> E["RaceView"]
    E --> F["TrackMap<br/>circuit, pit lane"]
    E --> G["CarDot x 20"]
```

`App` is in exactly one of three states and shows only that one:

```mermaid
flowchart LR
    L["loading<br/>Loading the race…"] -->|"race checked"| R["ready<br/>RaceView"]
    L -->|"download or check failed"| E["error<br/>the reason, as an alert"]
```

1. **The race file is checked when it arrives.** It's input from outside the code, like
   `TrackOutline.from_json` on the Python side. zod checks every field: the format version, a
   start time with exactly 3 fraction digits, bounds with min below max, hex colours, unique car
   numbers, integer columns of equal length, and times that start at 0 or later, strictly
   increase and end within `duration_ms`. Anything wrong becomes a `ReplayError` with zod's
   description of the first 5 problems and a count of the rest (a bad export could have a
   million), and the page shows it instead of drawing something broken. A timeout says "timed
   out", even when it hits while the body is still arriving. Past that point the rest of the app
   trusts the types.
2. **One projection for everything.** `Projection` rotates world points counter-clockwise by the
   export's `rotation`, then flips y, because SVG's y axis points down. The viewBox comes from the
   export's bounds plus a 400 dm margin, so dots at the edges fit. Only positions are projected,
   never the dot itself, so the numbers stay upright.
3. **Sizes are in world units.** The SVG scales the whole track to the window, and a dot (radius
   220 dm, about 44 m across) scales with it. Lines are the exception: they use
   `vector-effect: non-scaling-stroke`, so the circuit is the same 6 px wide at any size.
4. **The loader is passed in.** `App` takes an optional `load` function, which defaults to
   downloading Monza; `loadRace` takes `fetch` the same way. Tests swap in their own and need no
   network, like the swappable transports on the Python side.
5. **A late download is ignored.** The effect that downloads the race clears a flag in its
   cleanup. If `load` changes, or the page goes away, before the download finishes, the old result
   is dropped instead of replacing newer state. A test proves it: it fails when the flag is
   removed.
6. **A car with no samples is left out.** The export never writes one and `parseRace` rejects it,
   but the `Car` type allows empty columns, so `RaceView` checks instead of assuming.
7. **Dots overlap.** At the start, 20 cars sit within about 200 m on the grid, so their numbers
   cover each other. Spreading labels apart is P5.7 (label collisions).
8. **Left for later** (from the P1.3 code review):
   - *P1.7, done:* the cleanup ignored a late download but didn't cancel it, so it still finished
     and ran the check. The cleanup now aborts it ([below](#checking-the-frame-budget-p17)).
   - *P1.7, done:* the check itself (below) is 5 to 18 times faster.
   - *P4.8 (scrubber and race choice):* when `load` changes, the old race stays on screen until
     the new one arrives. It should go back to "loading" once there's a way to pick another race.

### Measured (Monza)

| | |
|---|---|
| `JSON.parse` of the race file | about 40 ms |
| zod check and undoing the deltas | 310 to 400 ms (Node 22 on this laptop; Chrome runs the same V8 engine) |
| Bundle | 312.5 kB JS (95.3 kB gzipped); zod adds 92.6 kB (26.5 kB gzipped) |
| `pnpm check` | 49 tests, 100% coverage |

The check is the slow part, because zod looks at each of about a million integers one at a time.
It's a one-off cost at load, not per frame. P1.7 found it was the biggest cost in the app and
replaced it with one plain loop per column: 22 to 72 ms in the browser
([below](#checking-the-frame-budget-p17)).

## Playing the race (P1.4)

The cars now move. Three pieces, each tested on its own:

- **`PlaybackClock`** turns wall time into race time.
- **`CarTrack`** gives one car's position at any race time.
- **`useAnimationFrame`** runs a callback once per screen refresh.

Every frame goes through the same steps:

```mermaid
sequenceDiagram
    participant B as Browser
    participant H as useAnimationFrame
    participant V as RaceView
    participant C as PlaybackClock
    participant T as CarTrack (one per car)
    B->>H: requestAnimationFrame callback
    H->>V: onFrame()
    V->>C: time()
    C-->>V: race time in ms
    V->>V: setTime, which re-renders
    V->>T: positionAt(time)
    T-->>V: [x, y] or null
    V->>V: project, then draw a CarDot
    H->>B: requestAnimationFrame(next)
```

The clock has two states. Every change moves its anchor to now first, so race time never
jumps:

```mermaid
stateDiagram-v2
    [*] --> Paused: created at 0
    Paused --> Playing: play()
    Playing --> Paused: pause()
    Playing --> Paused: time() reaches the end
    Paused --> Paused: seek(t), setSpeed(s)
    Playing --> Playing: seek(t), setSpeed(s)
```

1. **Race time comes from one anchor.** The clock keeps "race time `anchorRace` at wall time
   `anchorWall`", and works out race time = anchorRace + (now − anchorWall) × speed. Pausing,
   seeking and changing speed first move the anchor to the current moment, so none of them makes
   the cars jump. It stops at the end and pauses there; `play()` at the end starts again from 0.
   Wall time is `performance.now()`, which, unlike `Date.now()`, never jumps when the system clock
   is set. It's passed in, so tests move time by hand.
2. **Finding a car's two samples.** `positionAt` binary-searches the car's times, O(log n), but
   first tries the pair of samples it used last time and the next pair. While playing, the next
   frame is almost always in one of those, so it's O(1) per frame; after a seek it falls back to
   the search. Between the two samples, it interpolates in a straight line (a curve since P1.6,
   [below](#smoothing-the-corners-p16)). A test checks it
   against a brute-force scan over the whole Monza race, playing forwards and seeking around.
3. **When a car isn't drawn.** Before its first sample, after its last, and between two samples
   more than 5 s apart (`MAX_GAP_MS`): a gap that long means the car wasn't seen (garage, retired,
   signal lost), and sliding it across in a straight line would be wrong. Exactly on a sample, the
   car is always drawn, even next to a gap.
4. **What survives between frames.** `RaceView` runs again on every frame, so anything built in
   it would be rebuilt 60 times a second:
   - `Projection` and the `CarTrack`s are kept with `useMemo`. Losing one would only cost a
     cursor, so a cache is enough.
   - The clock is kept with a lazy `useState`, built once for the view's whole life. Rebuilding it
     would restart the race. An effect starts it when the view appears and pauses it when the view
     goes away.
   - The race time is state. `setTime` each frame is what re-renders, and React skips the render
     when the value hasn't changed, as after the clock stops at the end.
5. **The frame loop.** `useAnimationFrame` asks for a frame, and each frame asks for the next.
   Each request gets a new id, so the loop keeps the latest one for its cleanup to cancel when the
   view goes away. `useEffectEvent` (React 19.2) lets the loop always call the latest callback
   without restarting. The browser pauses `requestAnimationFrame` in a hidden tab, so a
   background tab costs nothing; the clock still runs on wall time, so the race has moved on when
   the tab comes back.
6. **Tests step frames by hand.** `setup.ts` replaces `requestAnimationFrame` with `FakeFrames`
   before every test, so no frame runs unless a test calls `step`. Real frames would arrive at
   random moments and make the `App` tests flaky.
7. **It plays on its own, at 1×.** Playback starts when the view appears. Play/pause and 10× are
   P1.5. No Monza car has a sample at exactly 0 (the first ones are 0 to 56 ms in), so the very
   first frame is empty for under a frame's time.
8. **Re-rendering every frame is a choice to check later.** 20 dots re-rendered by React 60 times
   a second is the simple way. `TrackMap` re-renders with them, because the cars are its children,
   so it keeps its circuit and pit-lane path strings with `useMemo`: the track never changes, and
   projecting its 500 points every frame would be wasted. P1.7 measured the rest: React's render
   takes 0.3 ms at the 95th percentile, so re-rendering stays
   ([below](#checking-the-frame-budget-p17)).
9. **Left for later** (from the P1.4 code review):
   - *P1.5 (controls), done:* the frame loop kept running after the clock stopped at the end.
     `useAnimationFrame` now has an `active` flag, and the loop runs only while the race plays
     ([below](#controlling-the-race-p15)).
   - *P4.8 (scrubber and race choice):* the clock is built once from the first race's
     `durationMs`. A different race passed to the same `RaceView` would keep the old clock. With
     only one race that can't happen; once a race can be picked, `App` gives `RaceView` a `key`
     per race, so each race gets a new view and a new clock.
   - *Not changed:* reading samples through `sampleAt` (a checked read) instead of `t[i]!`. The
     lint rules forbid `!`, and all 20 cars still take about 2 µs a frame.

### Measured (Monza)

| | |
|---|---|
| `positionAt` for all 20 cars, one frame at 1× | about 2 µs (275,000 frames over the 76.5 min window) |
| The same at 10× (167 ms of race per frame) | about 4 µs |
| A random seek, all 20 cars | about 11 µs (binary search) |
| Bundle | 315.5 kB JS (96.3 kB gzipped), 3 kB more than P1.3 |
| `pnpm check` | 86 tests, 100% coverage |

The lookups are a tiny part of the 16.7 ms frame budget. Rendering is what P1.7 has to measure,
in a real browser.

## Controlling the race (P1.5)

A row above the track: Play/Pause, 1× and 10×, and the race time out of the race's length
(`0:42 / 1:16:32`). The space bar plays and pauses too.

The clock moved out of `RaceView` into a hook, `usePlayback`, which hands the controls what they
can do. `Controls` itself holds no state: it shows what it's given and reports clicks.

```mermaid
flowchart LR
    R["RaceView"] --> P["usePlayback<br/>the clock, time, playing, speed"]
    P --> C["PlaybackClock"]
    P --> F["useAnimationFrame<br/>active while playing"]
    R --> K["Controls<br/>buttons, space bar, race time"]
    K -->|"onPlayPause, onSpeed"| P
    R --> T["TrackMap and CarDots<br/>at playback.time"]
```

A click goes through the clock first, then into React state:

```mermaid
sequenceDiagram
    participant U as User
    participant K as Controls
    participant P as usePlayback
    participant C as PlaybackClock
    participant H as useAnimationFrame
    U->>K: click Pause, or space
    K->>P: onPlayPause()
    P->>C: pause()
    P->>P: setTime(clock.time()), setPlaying(false)
    P->>H: active = false
    H->>H: cleanup cancels the next frame
    U->>K: click Play
    K->>P: onPlayPause()
    P->>C: play()
    P->>P: setPlaying(true)
    P->>H: active = true
    H->>H: the loop starts again
```

1. **The clock holds the truth; React state copies it.** `PlaybackClock` is plain TypeScript, and
   React can't see it change. So `usePlayback` copies `time`, `playing` and `speed` into state,
   because a state change is what makes React draw again. Every action changes the clock first
   and then copies from it, so the two never disagree. The functions it returns are typed as
   arrow-function properties, not methods: they're passed around on their own as click handlers,
   and the `unbound-method` lint rule only trusts that for functions that don't use `this`.
2. **The frame loop runs only while playing.** `useAnimationFrame(onFrame, active)` has `active`
   in its effect's dependencies. When it turns false, React runs the cleanup, which cancels the
   pending frame, and the new run starts nothing. A paused race asks for no frames at all. The
   clock pauses itself at the end of the race, so each frame also copies `clock.playing`, and the
   loop stops there too. Play at the end starts again from 0 (the P1.4 rule), and the time is
   copied at once, so the display goes back to 0:00 without waiting for a frame. A speed change
   copies `time` and `playing` too: `setSpeed` reads the clock first, so if the race ran out
   while no frame was drawn (a background tab), it's the speed change that stops the clock, and
   the display has to show that at once.
3. **The space bar.** One `keydown` listener on `window`, so space works wherever the focus is.
   It's added once: `useEffectEvent` gives it the latest `onPlayPause` without adding it again
   every render. It skips:
   - other keys, and a held-down space (`event.repeat`), which would toggle many times a second;
   - space with Shift, Ctrl, Alt or Meta held: Shift+Space scrolls the page up, and the others
     belong to the browser or the system;
   - space on a focused button, because the browser already clicks that button on space, and
     toggling as well would undo the click.

   Otherwise it calls `preventDefault()`, because space also scrolls the page down.

   That last rule has a catch: a mouse click focuses the button it clicks. After clicking 10×,
   space would click 10× again instead of pausing. So the speed buttons call `preventDefault()`
   on `mousedown`, which stops the click from moving focus; keyboard users still reach them with
   Tab. Play/Pause doesn't need it: space on a focused Play/Pause clicks it, which toggles anyway.
4. **Accessibility.**
   - The row is `role="group"` named "Playback", so a screen reader announces the buttons as a set.
   - The speed buttons carry `aria-pressed`, so "1×, pressed" is read out. The style for the speed
     that's on comes from the same attribute (`button[aria-pressed='true']`), so what's seen and
     what's heard can't drift apart.
   - The race time is a plain `<span>`, not an `<output>`. `<output>` is a live region, and a
     screen reader would read the time out every second.
   - The Play/Pause label says what a click will do, the usual pattern for a toggle.
5. **Race time.** `formatRaceTime` rounds down to the second, as timing screens do: `m:ss` under
   an hour, `h:mm:ss` from one. A negative, `NaN` or infinite time is a bug upstream, so it throws
   a `RangeError` instead of showing nonsense. The digits use `tabular-nums`, so the time doesn't
   wobble as it counts, and the buttons have a minimum width, so the row doesn't shift when Play
   becomes Pause.
6. **Testing like a user.** The `Controls` tests use user-event, which clicks and presses keys the
   way a browser does: focus moves, and space on a focused button clicks it. Two checks need
   `fireEvent` instead, because it returns whether the event was cancelled: that space doesn't
   scroll the page, and that space on a focused button is left alone. Mutation testing found both
   were untested before those two were written. One `RaceView` test goes through the real
   buttons: pause holds the cars still, and 10× moves them 200 ms of race in 20 ms. The
   `usePlayback` tests move wall time with no frame (`wait`) to act out a background tab, and spy
   on `PlaybackClock.prototype.pause` to check that unmounting stops the clock;
   `vi.restoreAllMocks()` after each test puts the real method back.
7. **Left for later:**
   - *P4.8 (scrubber):* a seek bar will be an `<input type="range">`, which uses the arrow keys,
     not space. The space check then also skips text inputs (`<input>`, `<textarea>`), which
     need space for themselves; today the page has none.
   - *P5.9 (mobile and accessibility):* keyboard shortcuts for the speeds, checking the row with
     a real screen reader, and an error boundary for the whole app, so a bug that throws while
     drawing (such as `formatRaceTime`'s `RangeError`) shows a message instead of a blank page.

### Measured (Monza)

| | |
|---|---|
| Bundle | 317.15 kB JS (96.95 kB gzipped), 1.6 kB more than P1.4; CSS 1.0 kB |
| `pnpm check` | 115 tests, 100% coverage; mutation testing caught all 13 mutants in the new code, and all 11 in the review fixes |

## Smoothing the corners (P1.6)

Between two samples a car used to move in a straight line, so through a corner it cut across the
inside and turned sharply at each sample. Now it follows a Catmull-Rom curve: smooth, and still
through every sample.

![Car 16 through a corner: the dashed straight lines cut inside the samples, the Catmull-Rom curve follows them](../figures/interpolation.svg)

How the curve is worked out is a strategy that `CarTrack` is given, so the two can be swapped and
compared:

```mermaid
flowchart LR
    R["RaceView"] -->|"new CarTrack(car, catmullRom)"| C["CarTrack<br/>finds the pair around the time,<br/>and the samples either side"]
    C -->|"samples, ms, from, to, before, after"| I{"Interpolator"}
    I --> L["linear<br/>uses the pair only"]
    I --> K["catmullRom<br/>uses all four"]
    F["InterpolationFigure"] -->|"both, side by side"| C
```

1. **An `Interpolator` is a function type.** It takes the samples, the time and four sample
   numbers: the pair around the time (`from`, `to`) and one either side (`before`, `after`).
   `CarTrack` decides which samples those are, since it knows about the data: a neighbour is used
   only if the car plausibly drove between it and the pair. Not at a car's first or last sample,
   not across a gap over 5 s, and not if getting there would take more than 400 km/h
   (`MAX_SPEED_DM_PER_MS`). Where there's none, it passes the pair's own end again. A pair that
   doesn't move at all, or moves faster than 400 km/h itself (the data catching up after it
   froze), gets no neighbours, so it's drawn straight. The interpolators only do maths, on sample
   numbers rather than points. `CarTrack` defaults to `linear`; `RaceView` passes `catmullRom`.

   The code review found why the plausibility checks are needed. Car 44's position froze for five
   samples and then jumped 315 m in 300 ms; between two identical frozen samples, the curve bent
   towards the jump and drew the parked car wandering 25 m away and back.
2. **Catmull-Rom, Barry–Goldman form.** The curve between p1 and p2 also looks at p0 before and
   p3 after, which tell it which way the car was heading. Barry and Goldman's form builds it from
   straight-line blends only, each over the times of the points it mixes:

   ```mermaid
   flowchart BT
       P0["p0 at t0"] --> A1
       P1["p1 at t1"] --> A1
       P1 --> A2
       P2["p2 at t2"] --> A2
       P2 --> A3
       P3["p3 at t3"] --> A3
       A1["a1: blend over t0..t1"] --> B1
       A2["a2: blend over t1..t2"] --> B1
       A2 --> B2
       A3["a3: blend over t2..t3"] --> B2
       B1["b1: blend over t0..t2"] --> C
       B2["b2: blend over t1..t3"] --> C
       C["the point: blend over t1..t2"]
   ```

   Each `blend` is the value at time `ms` on the straight line through two values at two times,
   the same sum as the old straight line.
3. **The knots are the samples' times.** The textbook curve spaces its points evenly (0, 1, 2, 3).
   OpenF1's samples aren't evenly spaced (about 200 to 300 ms apart), and a car covers more ground
   in a longer interval, so the times themselves are the knots. That keeps a straight line driven
   at constant speed exactly straight, at the right speed. With evenly spaced samples it gives the
   textbook value, which a test checks against the textbook formula.
4. **At the ends, a mirror image.** Where `before` or `after` is the pair's own end, the missing
   point is made by mirroring the pair's far end through it, in position and in time
   (`2 × here − there`). Mirrored points line up with the pair, so the curve is the straight line
   there. Times strictly increase (the loader checks), so no two knots are equal and nothing is
   divided by zero.
5. **How much it changes.** At the midpoint between two samples, over the whole race (354,000
   pairs), the curve and the straight line are 0.14 m apart at the median, 0.71 m at p90 and
   1.6 m at p99, and 7.5 m at most. At 4 Hz the straight line was already close; the curve takes
   away the kink at each sample, which is what the eye notices in a corner.
6. **The figure is drawn by the app's own code.** `InterpolationFigure` is a React component
   rendered to an SVG string with `renderToStaticMarkup`, and its two lines come from two
   `CarTrack`s, one per interpolator. `pnpm figure` loads it through Vite (`runnerImport`, as Node
   can't load the TypeScript itself) and writes `docs/figures/interpolation.svg`, with colours for
   light and dark mode. It picks the corner itself: `sharpestTurn` finds the biggest change of
   direction over 3 samples either side, 20 minutes in. Its first pick was Leclerc standing in
   his pit box: at zero speed the position jitters, and that looked like a 90° turn. Both
   stretches now have to cover at least 10 m, and none may span a gap. The drawing is scaled to
   fit the curve as well as the samples, since the curve can bulge past them, and both lines run
   all the way to the last sample.
7. **Testing.** The interpolators are tested on known curves: through every sample, a straight
   line exact with or without samples beside it, about 10× closer to a circle than straight lines
   (10 dm against 97 dm at worst), and the textbook value. `CarTrack` is tested with a fake
   interpolator (`vi.fn`) that records which sample numbers it was handed, including next to a
   gap and exactly at the limit, at 400 km/h and at 401, standing still, and a jump between the
   pair. A `RaceView` test takes a car round a corner and checks it's on the curve, not the
   straight line. Test cars have to stay under 400 km/h now: the first figure tests drove at
   720 km/h, so the speed check dropped their neighbours and the curve came out straight.
8. **Left for later:**
   - *P7.3 (implausible jumps):* stutters. In 50 of the 354,000 segments one sample lags (the
     pair implies 14 to 53 km/h, the samples either side 270 to 630 km/h), and the curve briefly
     moves the car backwards, by 2.2 m at worst. Each sample is plausible on its own, so the
     neighbour checks don't catch it; P7's jump detector, which sees the whole stretch, can.
   - *P1.7 (perf review), not changed:* `positionAt` for 20 cars now takes about 10 µs a frame,
     up from about 3 µs in P1.4: the curve, and the distance checks done again on every frame.
     They only change when the pair does, so they could be kept with the cursor. `catmullRom` also
     makes a few small arrays per call (about 100 a frame). The frame profile showed the whole
     render at 0.3 ms, so 10 µs isn't worth the extra state.

### Measured (Monza)

| | |
|---|---|
| `positionAt` for all 20 cars, one frame at 1× | about 10 µs (linear, with the same checks: about 7 µs) |
| The same at 10× | about 11 µs (linear: about 8 µs) |
| Curve vs straight line, at the midpoint between samples | median 0.14 m, p90 0.71 m, p99 1.6 m, max 7.5 m |
| A parked car's drift between two identical samples | 0 (was 25 m before the code review) |
| Bundle | 317.78 kB JS (97.19 kB gzipped), 0.6 kB more than P1.5; the figure code isn't in it |
| `pnpm check` | 146 tests, 100% coverage; mutation testing caught all 36 mutants in the new code, and all 14 in the review fixes |

## Checking the frame budget (P1.7)

The budget is 16.7 ms a frame: one screen refresh at 60 Hz. P1.7 measured the frame path and the
load in real browsers, fixed the one cost that mattered, and wrote down what it left alone.

```mermaid
flowchart LR
    A["page opens"] --> B["fetch + JSON.parse<br/>race: download and parse"]
    B --> C["zod shape check<br/>+ integer loop<br/>race: check"]
    C --> D["first frame"]
    D --> E["every frame:<br/>positionAt x 20, React render,<br/>browser style, layout, paint"]
    E --> E
```

1. **`pnpm perf` measures a production build.** `vite build --mode perf` swaps `react-dom/client`
   for React's profiling build, so `<Profiler>` still reports render times in a minified bundle,
   and `App` wraps the race view in `Measured`. Every other build drops `Measured` entirely:
   `import.meta.env.MODE === 'perf'` becomes `'production' === 'perf'` at build time, and the
   bundler removes the dead branch. Checked by searching the normal bundle for the panel's text.
2. **The panel shows three lines, updated every 60 frames.**
   - *frame:* the time between two screen refreshes, from a `requestAnimationFrame` loop of its
     own that runs even while the race is paused. 16.7 ms is 60 fps; 33 ms is a dropped frame.
   - *render:* React's `actualDuration` for the race view, per commit. The numbers live in a
     `Panel` component of their own, so refreshing them doesn't draw `Measured` again; when it
     did, the `Profiler` reported a render of the race once a second that never happened (found
     in code review).
   - *load:* two `performance.measure` timings that `loadRace` always records, so they also show
     in the browser's Performance panel.

   Frames and renders are p50, p95 and max over the last 600 of each, held in `FrameStats`, a ring
   buffer: memory stays the same however long the race plays. 600 frames is about 10 s; 600
   renders can span much longer, as nothing renders while the race is paused. Percentiles, not
   averages: one dropped frame in twenty is a visible stutter, and an average hides it.
3. **Where the numbers come from.** The author's laptop in Firefox and Chrome, with and without
   Chrome's 4× CPU slowdown (roughly a mid-range phone), and headless Chrome 138 driven over the
   DevTools protocol by a script, which also recorded a 5 s trace. Firefox rounds its clock to
   whole milliseconds, so its render times read 0.0 or 1.0. A max of several seconds is the window
   losing focus (browsers pause frames then), not the app.
4. **React re-rendering every frame stays.** P1.4 planned to switch to direct DOM updates through
   refs if rendering didn't fit. It takes 0.3 ms at the 95th percentile, 2.2 ms with the CPU 4×
   slower: 2 to 13% of the budget.
5. **The bottleneck was the load, not the frames.** zod checked each of the file's million
   integers with its own schema: 322 to 407 ms with the page frozen, 1.2 s at 4× slowdown, before
   the first frame. Now zod checks the shape (names, types, which fields are arrays) and
   `firstNonInteger` checks each column with one plain loop, using `Number.isSafeInteger` as
   `z.int()` did. Errors got better too: `[1] is 0.5, not an integer` at `cars[0].y`, instead of
   one "expected int" per bad value. The value is shown as JSON and cut to 40 characters, so a
   broken file can't put a megabyte into the message.
6. **A download nobody will use is cancelled.** `App`'s cleanup aborts an `AbortController`, and
   `loadRace` combines its signal with the timeout, so the download stops at whichever comes
   first. In development `StrictMode` mounts every effect twice, so the race file was downloaded
   and checked twice on every page open; now the first is stopped. Two details from code review:
   - The signals are combined by `either`, not `AbortSignal.any`: that needs Safari 17.4 or
     Firefox 124, and the build still supports Safari 16.4 and Firefox 114, where the race would
     not have loaded at all.
   - A cancel while the body is still arriving reports "cancelled", not "not valid JSON".
7. **Dropped frames that aren't the app's.** Chrome at real speed showed a p95 of 33 ms in one
   run at 1× and 16.8 ms at 10×, with React at 0.3 ms in both; headless Chrome never dropped a
   frame. Firefox's first run had a p95 of 33 ms; three later runs, with the same code, had 17 to
   25 ms. With the app's own work under 3 ms, these come from the machine (other tabs, power
   saving, the browser warming up), and nothing in the page fixes them.
8. **Tried and dropped: moving dots with a CSS `transform`.** It sometimes lets a browser move an
   element on the GPU without repainting. A build with `style="transform: translate(…px, …px)"`
   instead of the SVG `transform` attribute was ready to compare, with the dots checked to land on
   the same pixels, but Firefox's stutter was already gone with the current code, so there was
   nothing for it to improve.
9. **Left for later:**
   - *P1.9 (deploy):* "download and parse" is now the largest load cost, 0.5 to 0.8 s locally,
     mostly reading 4 MB. Vercel serves it compressed (1.27 MB gzip); measure again there before
     changing anything.
   - *P5.11 (perf review with every panel):* `positionAt`'s per-frame neighbour checks and
     `catmullRom`'s small arrays (about 10 µs a frame, P1.6) stay until a profile says otherwise.

### Measured

Frames, p50 / p95 / max in ms over 600 frames, current code:

| Browser | CPU | Speed | Frame | Render |
|---|---|---|---|---|
| Chrome | normal | 1× | 16.6 / 16.7 / 49.8 | 0.2 / 0.3 / 0.5 |
| Chrome | normal | 10× | 16.6 / 16.7 / 33.3 | 0.1 / 0.3 / 1.1 |
| Chrome | 4× slower | 1× | 16.6 / 16.7 / 66.5 | 0.6 / 1.2 / 7.2 |
| Firefox | normal | 1× | 17 / 17 / 18 | 0 / 1 / 1 |
| Firefox | normal | 10× | 17 / 17 / 1957 (focus lost) | 0 / 1 / 1 |
| Headless Chrome | 4× slower | 10× | 16.7 / 16.7 / 16.8 | 0.7 / 1.3 / 7.5 |

The race-file check, before and after:

| Where | Before | After |
|---|---|---|
| Firefox | 407 ms | 22 ms |
| Chrome | 399 ms | 72 ms |
| Headless Chrome | 322 ms | 40 ms |
| Headless Chrome, CPU 4× slower | 1162 ms | 314 ms |
| Node 22, `parseRace` on Monza | about 285 ms | about 40 ms |

| | |
|---|---|
| Headless trace, 5 s at 4× slowdown and 10× | main thread idle 61% (35% before; most of the gap is run-to-run variation, as the check only runs at load) |
| Bundle | 318.72 kB JS (97.53 kB gzipped), 0.9 kB more than P1.6; the `pnpm perf` build is 337.91 kB with the profiler and the panel |
| `pnpm check` | 177 tests, 100% coverage; mutation testing caught all 22 planted bugs in the new code, one after a test that checks the recorded render time was added |

## The car key (P1.11)

The map shows numbers only, so without hovering it doesn't say who is who. `CarKey` lists every
car: its swatch (number in the ink colour on the team colour, the same as its dot) and the
driver's three-letter code.

```mermaid
flowchart LR
    R["RaceView"] --> M["TrackMap and CarDots<br/>move every frame"]
    R --> K["CarKey<br/>race.cars"]
```

- **Every car, always.** The key takes `race.cars`, not the cars currently drawn, so it doesn't
  jump about when a car retires or hasn't sent its first sample.
- **By car number**, sorting a copy: the array belongs to the race. Not `toSorted`, which
  Firefox 114 (still in the build target) doesn't have.
- **Drawn once.** `CarKey` is memoised, so the per-frame redraw of the map skips it.
- **Accessibility.** The list is named "Cars" (with `role="list"`, which Safari needs once the
  bullets are gone). Screen readers get one hidden sentence per car; the visible text and its
  tooltip are hidden from them, so nothing is read twice.
- **Known gap.** The full name and team are only in the tooltip and the screen-reader text, so on
  a touch screen the team shows by colour alone. P5.9 (mobile and accessibility) picks this up.
- **Layout.** A grid puts the key beside the map from 900 px and below it on narrower screens. The
  map's column is `minmax(0, 1fr)`, so the SVG shrinks instead of widening the page.

## Deploying (P1.9)

The demo is a static site on Vercel. GitHub Actions builds and deploys it, after the checks pass
([dev-pipeline.md](dev-pipeline.md#ci-jobs)); the Vercel project isn't connected to Git.

```mermaid
sequenceDiagram
    participant G as GitHub Actions
    participant V as Vercel
    participant B as Browser
    G->>G: python, audit, frontend pass
    G->>V: vercel pull (project settings)
    G->>G: vercel build (pnpm install, pnpm build)
    G->>V: vercel deploy --prebuilt
    B->>V: GET /
    V-->>B: index.html, with the CSP and other headers
    B->>V: GET /assets/*.js, /races/monza-2024.json (Brotli)
```

`frontend/vercel.json` holds the build settings (install, build, `dist/`) and the headers:

| Header | Value | Why |
|---|---|---|
| `Content-Security-Policy` | `default-src 'none'`; scripts, styles, images and `fetch` from `'self'`; `base-uri`, `form-action` and `frame-ancestors` `'none'` | The page loads nothing from other sites, so anything else is an attack. Checked against the real build in Chrome and Firefox: no violations (the car key's swatches draw in both). Safari not tested yet |
| `X-Content-Type-Options` | `nosniff` | A file is only ever run as the type it's served as |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Other sites see at most our origin |
| `Permissions-Policy` | camera, microphone, location, payment and USB off | Nothing on the page needs them |
| `Cross-Origin-Opener-Policy` | `same-origin` | Another site's window can't reach this one |
| `Cache-Control` on `/assets/` | a year, `immutable` | Vite puts a hash in every asset's name, so a new build means new names |
| `Cache-Control` on `/races/` | check on every load (`max-age=0`, `must-revalidate`) | The race file keeps its name when it's re-exported, so a returning visitor must not pair a new build with an old file. The server answers 304 if it hasn't changed, so the 1 MB isn't downloaded again |

Production is [pitwall-tan.vercel.app](https://pitwall-tan.vercel.app) (`pitwall.vercel.app`
belongs to someone else, so Vercel added a suffix).

Things worth knowing:

- **A project's first deploy always goes to production**, whatever the command says. The very
  first run (from PR #219) became production; every later preview stays a preview.
- **Team colours aren't inline styles.** React sets `style={{ ... }}` through the DOM
  (`element.style`), which a CSP doesn't block, so `style-src 'self'` with no `'unsafe-inline'` is
  enough.
- **Previews are behind Vercel's login** (its default Deployment Protection); production is public.

### Measured (production, Dec 12)

| | |
|---|---|
| Race file, 4.08 MB raw | served as Brotli: 1.03 MB, 0.16 s from Hyderabad (gzip would be 1.37 MB, 0.28 s) |
| Build and deploy in CI | about 4 s to build, about 30 s for the whole `deploy` job |
| Headless Chrome on production | 20 cars and 20 key rows drawn, no console errors, no CSP violations |
| Firefox on production | the same page, the swatches coloured, playing at 10× |

## Measured (P1.2, empty app)

| | |
|---|---|
| `pnpm check` | 15.2 s |
| `pnpm build` | 4.5 s |
| Bundle | 219.9 kB JS (68.8 kB gzipped), almost all React itself |
| `node_modules` | 167 MB, 238 packages; none ships to the browser except React |
