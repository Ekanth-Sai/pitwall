# Phase 1: a static replay in the browser

**Window:** Nov 5 to Dec 13 2026 (planned Nov 16 to Dec 13) · **Release:** v0.2.0 (P1.R) ·
**Steps:** P1.1 to P1.11 · **Board:** milestone `P1 · v0.2.0` ·
**Demo:** [pitwall-tan.vercel.app](https://pitwall-tan.vercel.app)

Phase 1's goal was the Monza 2024 race playing in a browser: every car moving smoothly round the
circuit in team colours, with play, pause and speed, from one exported file and no server. This is
that page, a minute into the race at 10×:

![Monza 2024 race a minute in: the field strung out after the first chicane, 20 numbered dots in
team colours on the circuit, the car key on the right](../figures/phase1_replay.png)

Everything below is what it took to get there, what it costs, and what was decided on the way.

## What was built

| Step | What | PR |
|---|---|---|
| P1.1 | Export one race to compact JSON: columns, delta-encoded integers, versioned | #149 |
| P1.2 | Frontend scaffold: Vite, React, strict TypeScript, ESLint, Vitest, CI | #150 |
| P1.3 | Load and check the race file, world-to-screen projection, SVG track and car dots | #177 |
| P1.4 | `PlaybackClock`, `CarTrack` (position at any time), moving dots | #182 |
| P1.5 | Controls: play, pause, 1× and 10×, race time | #189 |
| P1.6 | Catmull-Rom smoothing behind an `Interpolator`, interpolation figure | #194 |
| P1.7 | Perf review: frame stats, a 10× faster race-file check, cancelled downloads | #203 |
| P1.8 | Open-source readiness: MIT licence, F1 disclaimer, community files, protected `main` | #208 |
| P1.11 | The car key next to the map | #218 |
| P1.9 | Deploy to Vercel from GitHub Actions, with a strict CSP | #219 |
| P1.10 | This write-up, the screenshot script | this PR |

P1.11 was added in W5, when the first demo showed a map of numbers nobody could name. It went in
before the deploy, so the first shared link had it. P1.9 moved from GitHub Pages to Vercel on
Nov 24, before any work on it.

## How it fits together

```mermaid
flowchart LR
    subgraph "Python (P1.1)"
        O["OpenF1Client<br/>(Phase 0)"] --> E["export:<br/>columns + deltas"]
        T["TrackOutline<br/>(Phase 0)"] --> E
    end
    E --> F["monza-2024.json<br/>4.08 MB, 1.03 MB Brotli"]
    subgraph "browser (P1.2 to P1.11)"
        F --> L["loadRace:<br/>fetch, zod shape,<br/>integer loop, undo deltas"]
        L --> V["RaceView"]
        C["PlaybackClock"] --> P["usePlayback"]
        A["useAnimationFrame"] --> P
        P --> V
        V --> K["CarTrack x 20<br/>positionAt(t)"]
        K --> I["Interpolator:<br/>Catmull-Rom"]
        V --> M["TrackMap + CarDot"]
        V --> CK["CarKey"]
        V --> CT["Controls"]
    end
    subgraph "deploy (P1.9)"
        G["GitHub Actions"] --> VC["Vercel:<br/>static files + headers"]
    end
    VC --> F
```

The clock is the one piece with state worth drawing. Race time comes from one anchor (race time
`a` at wall time `w`), and every change moves the anchor first, so nothing makes the cars jump:

```mermaid
stateDiagram-v2
    [*] --> Paused: created at 0
    Paused --> Playing: play()
    Playing --> Paused: pause()
    Playing --> Paused: time() reaches the end
    Paused --> Paused: seek(t), setSpeed(s)
    Playing --> Playing: seek(t), setSpeed(s)
```

Between two samples (about 240 ms apart) a car follows a Catmull-Rom curve through its samples,
with knots spaced by timestamp, so it rounds corners instead of cutting them:

![Car 16 through a corner: the dashed straight lines cut inside the samples, the Catmull-Rom
curve follows them](../figures/interpolation.svg)

Details are in the design docs: [replay.md](../design/replay.md) (the file format),
[frontend.md](../design/frontend.md) (every step from P1.2, with its own measurements),
[security.md](../design/security.md), [dev-pipeline.md](../design/dev-pipeline.md).

## Figures

| Figure | Shows | Script |
|---|---|---|
| [phase1_replay.png](../figures/phase1_replay.png) | The live demo a minute into the race (above) | `pnpm screenshot` |
| [interpolation.svg](../figures/interpolation.svg) | Straight lines vs Catmull-Rom on one lap (above) | `pnpm figure` |

`pnpm figure` uses the app's own TypeScript and gives the same file every run. `pnpm screenshot`
drives headless Chrome over the DevTools protocol against the live site (or any URL given), plays
6 s at 10× and saves the page. It isn't byte-identical between runs, because the race plays in
real time and the cars are wherever the clock has got to.

## Numbers

| | Value |
|---|---|
| Race file | 20 cars, 353,980 samples (median 240 ms apart, no gap over 5 s), 76.5 min |
| File size | 4.08 MB; served as Brotli 1.03 MB (gzip would be 1.27 to 1.37 MB) |
| Export | 34 s with an empty cache, 9.8 s cached; byte-identical between runs |
| Download in production | 0.16 s from Hyderabad |
| Race-file check | 22 ms (Firefox), 72 ms (Chrome); was 400 ms before P1.7 |
| Frame | p95 16.7 ms in Chrome (60 fps), 17 ms in Firefox |
| React render per frame | p95 0.3 ms; 1.2 ms with the CPU 4× slower (7% of the budget) |
| `positionAt` for all 20 cars | about 10 µs a frame (Catmull-Rom) |
| Bundle | 319.6 kB JS (98.0 kB gzipped), 2.0 kB CSS; React is about 220 kB of it |
| Frontend code | 1,424 lines in `src/` (tests excluded), 1,961 lines of tests |
| Tests | 186, coverage 100% (statements, branches, functions, lines) |
| Mutation testing | new code from P1.5 on: every planted bug caught (one only after a new test) |
| Deploy | about 30 s for the CI `deploy` job, after `python`, `audit` and `frontend` pass |

Bundle growth over the phase, for the next perf review to compare against:

| After | JS (gzipped) | Change |
|---|---|---|
| P1.2, empty app | 68.8 kB | |
| P1.3, zod + track | 95.3 kB | +26.5 kB, nearly all zod |
| P1.4 to P1.6 | 97.2 kB | +1.9 kB |
| P1.7 | 97.5 kB | +0.3 kB |
| P1.11, the car key | 98.0 kB | +0.5 kB |

## Perf review (P1.7)

The budget is 16.7 ms a frame (60 Hz). The plan was to measure first and to change only what the
numbers said.

**Measured:** in real browsers, on this laptop with and without Chrome's 4× CPU slowdown, through
a `pnpm perf` build that keeps React's profiler and shows a small stats panel (p50, p95 and max
over 600 frames). Frames held at 16.7 ms; React took 0.3 ms at p95, so re-rendering every frame
(planned in P1.4 to be swapped for direct DOM writes if needed) stays.

**The bottleneck was the load.** zod checked each of the file's million integers with its own
schema: about 400 ms with the page frozen before the first frame, 1.2 s at 4× slowdown. zod now
checks only the shape, and one plain loop per column checks the integers.

| Race-file check | Before | After |
|---|---|---|
| Firefox | 407 ms | 22 ms |
| Chrome | 399 ms | 72 ms |
| Headless Chrome, CPU 4× slower | 1,162 ms | 314 ms |

Errors got better at the same time (`cars[0].y: [1] is 0.5, not an integer`, cut to 40 characters),
and a download nobody needs any more is cancelled.

**Tried and dropped:** moving dots with a CSS `transform` instead of the SVG attribute. The
stutter it was meant to fix turned out to come from the machine, not the page.

**Checked again at P1.9:** the "download and parse" step was left for the deploy to settle.
Vercel's Brotli serves the file in 0.16 s, so nothing more is needed in Phase 1. Phase 4 replaces
the file with a WebSocket stream anyway.

## Security step

Phase 1 is a static page: no server code, no user input, no cookies. The risks are a hostile or
broken race file, and the page loading something it shouldn't.

- **The race file is checked at the boundary.** zod checks its shape and a loop checks every
  integer before anything draws; a bad file gives one clear error, with a size limit on the message.
  The download has a timeout.
- **Headers (P1.9).** A CSP of `default-src 'none'` with only `'self'` for scripts, styles, images
  and `fetch`, and no `'unsafe-inline'`: team colours are set through `element.style`, which a CSP
  allows. Also `nosniff`, a referrer policy, a permissions policy that turns off camera,
  microphone, location, payment and USB, and `Cross-Origin-Opener-Policy`. Checked on production in
  Chrome and Firefox: no violations.
- **No HTML from data.** Nothing uses `dangerouslySetInnerHTML`; names and teams go into the page
  as text, so React escapes them.
- **Supply chain.** pnpm won't install a version under 7 days old, no dependency may run install
  scripts, CI installs from the lockfile, `pnpm audit` and pip-audit run on every PR, and Dependabot
  waits 7 days too.
- **Deploy secrets.** The Vercel token is a GitHub secret given only to the two steps that need it,
  never to `vercel build`, Dependabot or forks. It expires in Dec 2027. A known limit: anyone who
  can push a branch can change the workflow and use it, which is fine while the author is the only
  writer ([security.md](../design/security.md)).
- **`main` is protected (P1.8):** PRs only, the three checks required, linear history, no bypass.
- **Open alerts at the end of the phase:** one, Dependabot, low severity (`minimatch`, a dev-only
  dependency of the lint tools). Its fix is waiting out the 7-day rule and comes in the next
  grouped PR. Code scanning and secret scanning: none.

## Decisions

1. **One file, no server.** The whole race is one static JSON file, so Phase 1 could be built and
   shared before Phases 2 to 4 exist. The format is versioned, and the loader rejects any other
   version.
2. **Integer columns as deltas.** Per-car arrays of `t`, `x`, `y`, each value stored as the
   difference from the one before: 4.08 MB instead of 6.54 MB, and Brotli takes it to 1 MB
   ([replay.md](../design/replay.md)).
3. **React re-renders every frame.** Simpler than writing to the DOM through refs, and it costs
   0.3 ms. P5.11 checks again with every panel on the page.
4. **The clock is plain TypeScript with wall time passed in.** No React inside it, so the tests move
   time by hand and the state diagram above is the whole of it.
5. **Catmull-Rom with timestamp knots, behind an `Interpolator`.** It passes through every real
   sample (a B-spline would smooth past them), and the straight-line version stays behind the
   same interface.
   Curve and straight line differ by 0.14 m at the median, 7.5 m at most.
6. **zod for the shape, a loop for the numbers.** Kept zod for readable shape errors, dropped it
   from the million-value hot loop (P1.7).
7. **The key is sorted by car number,** so a driver is always in the same place. Live race order is
   the P5.2 leaderboard; it needs the timing data that Phase 3 works out.
8. **Vercel, deployed by GitHub Actions.** The project isn't connected to Git, so nothing reaches
   production without the checks passing; previews get a URL per PR. Chosen over GitHub Pages for
   real headers (Pages only allows a `<meta>` CSP, which can't set `frame-ancestors`), and no
   `/pitwall/` base path.
9. **TypeScript 6, not 7,** until typescript-eslint supports 7; checked at every phase review.
10. **Browser floor:** Firefox 114 and Safari 16.4, so no `toSorted`, no `AbortSignal.any`. Both
    were found by code review, not by a user.

## What the code reviews found

Every step ran `/code-review` before its PR. The bugs it found that tests hadn't:

- A parked car drifted 25 m between two identical samples (P1.6): the curve overshot.
- The stats panel reported a render of the race once a second that never happened (P1.7).
- `AbortSignal.any` would have stopped the race loading at all on Safari before 17.4 (P1.7).
- `toSorted` would have crashed the car key on Firefox 114 (P1.11).
- Dependabot PRs would have run the deploy step with no secrets and failed (P1.9).

Each fix came with a test that fails without it.

## Open questions

| Question | Where it's answered |
|---|---|
| Safari: the build targets it, but nothing has been tested on it | P5.9 |
| The key's full names are a tooltip; touch screens can't hover | P5.9 |
| Overlapping dots at the start and in pit stops | P5.7 |
| Live race order in the key | P5.2 (needs Phase 3) |
| Driver photos: rights and the CSP | P5.1 |
| One 4 MB file per race doesn't scale to a season or to live | Phase 4 (WebSocket stream) |

## Process

Phase 1 was planned for W3 to W6 (Nov 16 to Dec 13). It started early, with P1.1 on Nov 7, and
ends on the planned date with one step added (P1.11). W5 logged 67% of its planned hours; W6
caught up with the car key and the deploy, with Claude writing more of the code that week.
Weekly velocity and retros are in [schedule.md](../schedule.md). The lessons that carry into
Phase 2: short sessions spread over the week rather than one long day, and holding the review on
time.

## Next

P1.R bumps the version to **v0.2.0**, dates the CHANGELOG and tags the release, with notes linking
the demo. Phase 2 then builds the custom event log: the record format, segments, indexes and crash
recovery that the live tracker will stand on.
