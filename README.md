# pitwall

A live F1 race tracker, built step by step: every car on a circuit map in its team colours, with
timing, replay and, later, calibrated predictions. Unofficial and non-commercial; not associated
with Formula 1 or the FIA.

**Demo:** [pitwall-tan.vercel.app](https://pitwall-tan.vercel.app), the 2024 Italian Grand Prix
replayed in the browser.

![Monza 2024 race: 20 team-coloured cars on the circuit outline](docs/figures/phase0_field.png)

**Status:** Phase 1 of 12 (v0.2.0): a past race replays in the browser, live at
[pitwall-tan.vercel.app](https://pitwall-tan.vercel.app). The next phase builds the event log. Plan and dates: [docs/schedule.md](docs/schedule.md).

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Python 3.12.

```bash
uv sync              # install
make check           # ruff, mypy strict, pytest with coverage
make figures         # regenerate docs/figures/ (fetches from OpenF1 once, then uses the cache)
```

## Docs

- [Phase 0 write-up](docs/phases/phase0.md): what exists, the numbers, the decisions
- [Phase 1 write-up](docs/phases/phase1.md): the browser replay, its numbers and decisions
- [Design docs](docs/design/README.md): architecture, ingest, track outline, OpenF1 data, security
- [CHANGELOG.md](CHANGELOG.md): releases

## Contributing

Issues and pull requests are welcome: [CONTRIBUTING.md](CONTRIBUTING.md) has the setup and the
checks. Everyone follows the [Code of Conduct](CODE_OF_CONDUCT.md), and security problems are
reported privately, as [SECURITY.md](SECURITY.md) describes.

## Data

Race data comes from [OpenF1](https://openf1.org), a free API for Formula 1 data. pitwall is
non-commercial and caches what it fetches so it asks for each request only once.

## Licence and legal

The code is under the [MIT licence](LICENSE): use it, change it and share it, keeping the copyright
notice and the licence text with it.

pitwall is an unofficial project, made for fun and learning. It is not associated in any way with
the Formula 1 companies, the FIA or any team. F1, FORMULA ONE, FORMULA 1, FIA FORMULA ONE WORLD
CHAMPIONSHIP, GRAND PRIX and related marks are trade marks of Formula One Licensing B.V. Team
names and colours are used only to tell the cars apart.

The race data belongs to its owners and reaches pitwall through OpenF1, which is itself unofficial
and has its own terms. The MIT licence covers pitwall's code, not that data, and the exported race
file in `frontend/public/races/` is there only so the demo works without calling OpenF1.
