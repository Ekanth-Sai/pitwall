# Changelog

All notable changes to pitwall. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html): one minor version per
phase, patches in between. How a release is made: [docs/design/dev-pipeline.md](docs/design/dev-pipeline.md#releases).

## [Unreleased]

### Added
- The design of pitwall's own event log: record format, segments, indexes, durability and crash
  recovery. [docs/design/event-log.md](https://github.com/Ekanth-Sai/pitwall/blob/main/docs/design/event-log.md).
- `pitwall.eventlog`: the record codec. A message (topic, payload, event and ingest time) becomes
  a length-prefixed, CRC32-checked record and back, and a record that isn't all there is reported
  separately from one that fails its checks.
- `pitwall.eventlog` segments: a file header and name for each segment, `SegmentWriter` and
  `SegmentReader` for one file, `RollingWriter` that starts a new file when the next record would
  pass `segment_bytes`, and `read_log` to read a whole log in offset order. A torn record is only
  allowed in the last segment; in an earlier one, or if a segment starts at the wrong offset,
  reading raises `CorruptRecordError`. Nothing is flushed to disk yet (P2.6), so until then a
  power cut can leave an earlier segment torn.

### Changed
- If rendering the race throws, the page now shows a message under the title, with the footer
  intact, instead of going blank (`ErrorBoundary`). Errors thrown inside the animation frame loop
  aren't covered yet.
- Coverage gates, Python and frontend, are 100%, up from 85%, matching what the code holds.
- GitHub Actions are pinned to commit SHAs, with the version in a comment, so a moved tag can't
  change what CI runs.

## [0.2.0] - 2026-12-14

Phase 1: a static replay of the Monza 2024 race in the browser, live at [pitwall-tan.vercel.app](https://pitwall-tan.vercel.app). Write-up: [docs/phases/phase1.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/docs/phases/phase1.md).

### Added
- `pitwall.replay`: one race as compact JSON for the browser replay (`RaceReplay`). Every car's
  on-track positions at the full ~4 Hz as delta-encoded integer columns, plus drivers, team colours
  with readable ink, and the track outline. `make export` writes Monza 2024 to
  `frontend/public/races/monza-2024.json`: 20 cars, 353,980 samples, 4.08 MB (1.27 MB gzipped).
  Format: [docs/design/replay.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/docs/design/replay.md).
- The browser app draws Monza 2024: the circuit, the dashed pit lane, and all 20 cars as
  team-coloured dots with their numbers, at their first sample. The race file is checked when it
  loads (zod), and a missing or broken file shows an error instead of a broken page. See
  [docs/design/frontend.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/docs/design/frontend.md#drawing-the-race-p13).
- The race plays: the cars move around Monza in real time (1×) from the start, drawn every screen
  refresh at their position interpolated in a straight line between samples. A car is hidden
  before its first sample, after its last, and across gaps of more than 5 s. Finding a car's
  position takes O(1) per frame while playing and a binary search after a seek: about 2 µs per
  frame for all 20 cars. See
  [docs/design/frontend.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/docs/design/frontend.md#playing-the-race-p14).
- Playback controls above the track: Play/Pause, 1× and 10×, and the race time out of the race's
  length (`0:42 / 1:16:32`). The space bar plays and pauses. The controls are labelled for screen
  readers, and the frame loop stops while the race is paused or over. See
  [docs/design/frontend.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/docs/design/frontend.md#controlling-the-race-p15).
- The cars take corners on a smooth curve instead of straight lines between samples:
  non-uniform Catmull-Rom with the samples' times as knots, still passing through every sample.
  About 5 µs a frame for all 20 cars. `pnpm figure` draws one car through a corner both ways
  (`docs/figures/interpolation.svg`). See
  [docs/design/frontend.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/docs/design/frontend.md#smoothing-the-corners-p16).
- `pnpm perf`: a production build with a frame-stats panel (time between frames, React render time
  and the load's two halves, as p50/p95/max), using React's profiling build. Other builds leave
  the panel out. Frames hold 60 fps in Chrome and Firefox, with rendering at 0.3 ms per frame. See
  [docs/design/frontend.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/docs/design/frontend.md#checking-the-frame-budget-p17).
- Open-source readiness: the [MIT licence](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/LICENSE); the full "unofficial, not associated with
  Formula 1" disclaimer and trade-mark notice in the README and the app footer (now the page's
  footer landmark, outside `<main>`); [CONTRIBUTING.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/CONTRIBUTING.md),
  [CODE_OF_CONDUCT.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/CODE_OF_CONDUCT.md) (Contributor Covenant 2.1) and
  [SECURITY.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/SECURITY.md) (private vulnerability reporting); issue forms and a pull request
  template.
- `PacedTransport` (requests spaced apart) and `pitwall.files.write_atomic`, shared by the cache
  and the export.
- `frontend/`: the browser app's scaffold (Vite, React 19, TypeScript 6 in strict mode,
  ESLint with typescript-eslint's type-aware strict rules, Prettier, Vitest with an 85% coverage
  gate), a `frontend` CI job, pre-commit hooks, `make web-*` targets and weekly Dependabot updates.
  Installs refuse package versions younger than 7 days. See
  [docs/design/frontend.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/docs/design/frontend.md).
- `docs/design/track.md`: OpenF1's axes, a sample, "no fix" at `(0, 0)` and the distance maths,
  worked through on real data, with a new figure (`track_axes.png`).
- A key beside the map (below it on narrow screens) lists all 20 cars by number: the team-colour
  swatch and the driver's code, with the full name and team on hover and for screen readers. See
  [docs/design/frontend.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/docs/design/frontend.md#the-car-key-p111).
- The demo deploys to Vercel from GitHub Actions, only after every check passes: production from
  `main`, a preview for each pull request from this repo. Security headers come from
  `frontend/vercel.json`. Live at [pitwall-tan.vercel.app](https://pitwall-tan.vercel.app); the
  race file downloads as 1.03 MB (Brotli). See
  [docs/design/frontend.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/docs/design/frontend.md#deploying-p19).
- The Phase 1 write-up, [docs/phases/phase1.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.2.0/docs/phases/phase1.md): what was built, how it
  fits together, the numbers, the perf review, the security step and the decisions. `pnpm
  screenshot` saves the live demo mid-race to `docs/figures/phase1_replay.png`.

### Changed
- The race file loads faster: its integers are checked with one loop per column instead of one zod
  check each, 22 to 72 ms instead of about 400 ms (0.3 s instead of 1.2 s on a slow CPU). A bad
  value is reported with its index, such as `[1] is 0.5, not an integer` at `cars[0].y`.
- A race download that is no longer needed (the page closed, or another race asked for) is
  cancelled instead of finishing in the background.
- Team colours are checked when a driver row is parsed: 6 hex digits, upper case, with a `#` or
  spaces removed. Anything else counts as no colour (grey), instead of reaching the code unchecked.
- Dependabot no longer offers TypeScript minor or major releases (typescript-eslint doesn't support
  them yet) or `@types/node` majors (the types follow Node 22). Both move by hand.

### Security
- `main` is protected by a ruleset: changes only through pull requests with the `python`, `audit`
  and `frontend` checks passing, squash merges only, no force pushes or deletion, and no bypass.
- A strict Content-Security-Policy and other security headers on the demo, and deploys only from
  CI, never from Vercel building on its own.

## [0.1.0] - 2026-11-04

Phase 0: setup, and a first look at the data. Write-up: [docs/phases/phase0.md](https://github.com/Ekanth-Sai/pitwall/blob/v0.1.0/docs/phases/phase0.md).

### Added
- `pitwall.ingest`: a typed OpenF1 client (`OpenF1Client`) over swappable transports, an HTTP
  transport with timeouts and an on-disk cache that keeps successful responses only. Filter names
  are checked before any request, and rows are parsed into frozen dataclasses (`Session`, `Driver`,
  `Lap`, `LocationSample`) or rejected with `SchemaError`.
- Location data fetched in 10-minute chunks, padded and de-duplicated so no sample is lost or
  repeated at a chunk boundary.
- `pitwall.track`: the circuit outline from one representative racing lap (arc-length resampling
  to 500 points, light smoothing), the pit lane from a pit stop's in-lap and out-lap, and the
  rotation that lays the track out landscape. `TrackOutline` serialises to versioned JSON
  (about 10 KB for Monza).
- `LoopIndex`: a grid index for nearest-point queries on the circuit. `TrackOutline.build` is about
  16× faster with byte-identical output.
- `EndpointProfile` and an endpoint survey of seven more OpenF1 endpoints: update rates, nulls,
  units and the measured rate limit (`docs/design/openf1-data.md`).
- Figures generated by `make figures`: the outline, the pit lane, endpoint update rates, the whole
  field at one moment, and every car's gap to the leader.
- Tooling: uv, ruff (with bandit rules), mypy strict, pytest with hypothesis and a coverage gate,
  pre-commit, GitHub Actions CI, and a release workflow that builds, checks and publishes on
  `v*` tags.

### Security
- CI with a read-only token, pip-audit on every PR and weekly, Dependabot, CodeQL, and secret
  scanning with push protection.
- Release artifacts carry signed build provenance (GitHub artifact attestations).

[Unreleased]: https://github.com/Ekanth-Sai/pitwall/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/Ekanth-Sai/pitwall/releases/tag/v0.2.0
[0.1.0]: https://github.com/Ekanth-Sai/pitwall/releases/tag/v0.1.0
