# Contributing to pitwall

Thanks for looking. pitwall is a hobby project built step by step in public, so issues, ideas and
fixes are all welcome. For anything bigger than a typo, open an issue first, so we can agree on the
approach before you spend time on it. The plan for every phase is in
[docs/schedule.md](docs/schedule.md).

## Set up

You need [uv](https://docs.astral.sh/uv/), Python 3.12, Node 22 (see `.nvmrc`) and pnpm 12. If
your system's corepack is old, install pnpm with npm instead:
`npm install -g pnpm@12.17.0 --prefix ~/.local`.

```bash
uv sync                 # Python: install everything, from uv.lock
make web-install        # frontend: install exactly what pnpm-lock.yaml says
uv run pre-commit install
```

The pre-commit hooks format and check what you commit, in a few seconds.

## Check your change

```bash
make check              # Python: ruff, mypy strict, pytest with coverage
make web-check          # frontend: Prettier, ESLint, tsc, Vitest with coverage
```

CI runs the same steps, plus a dependency audit, on every pull request. A pull request can only be
merged when they pass.

## What a change needs

- **Tests**, for what should happen and for what should fail: bad input, timeouts, empty data.
  Coverage stays where it is (100% in `frontend/` today); CI fails below 85%.
- **Strict types**: mypy strict and TypeScript strict pass, with no `any`. A `# type: ignore` is
  only for a test that passes a wrong type on purpose, and names its error code
  (`# type: ignore[arg-type]`).
- **Docs**: if the change alters how something works, update its design doc in
  [docs/design/](docs/design/README.md), with a diagram where one helps, and add a line to
  [CHANGELOG.md](CHANGELOG.md) under "Unreleased".
- **Figures** come from scripts (`make figures`, `pnpm figure`), never drawn by hand.
- **Style**: lines up to 100 characters, comments included; British spelling in docs and comments.
- **Data**: never commit OpenF1 responses or the local cache (`data/`). The one race file in
  `frontend/public/races/` comes from `make export`.

## Propose it

1. Branch from `main`, one branch per change.
2. Commit in [Conventional Commits](https://www.conventionalcommits.org/) style, for example
   `fix(frontend): keep the panel's refreshes out of the render count`.
3. Open a pull request against `main`. Say what changed and why, and link the issue
   (`Closes #123`). The template has a short checklist.
4. Pull requests are squash-merged, so the branch's commits become one commit on `main`.

## Reporting

- **Bugs and ideas**: open an issue; the forms ask for what's needed.
- **Security problems**: don't open an issue. See [SECURITY.md](SECURITY.md).
- **Behaviour**: everyone taking part follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## Licence

pitwall is under the [MIT licence](LICENSE). By contributing, you agree that your contribution is
licensed under it too.
