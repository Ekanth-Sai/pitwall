# Development pipeline

```mermaid
flowchart TD
    A["You type code"] --> B["git commit"]
    B --> C{"pre-commit hooks<br/>local, ~seconds"}
    C -->|"ruff format, ruff check, mypy strict,<br/>prettier, eslint, tsc"| D{"All pass?"}
    D -->|"no"| E["Commit blocked:<br/>fix and retry"]
    E --> B
    D -->|"yes"| F["git push feature branch"]
    F --> G{"GitHub Actions CI<br/>clean Ubuntu VM"}
    G -->|"python, audit and frontend jobs"| H{"CI green?"}
    H -->|"no"| I["Fix on the branch"]
    I --> B
    H -->|"yes"| J["Pull Request"]
    J --> K["Merge to main"]
```

**Why both stages:** pre-commit gives fast local feedback but can be skipped
and runs on my machine; CI runs on a clean VM from `uv.lock` and is the actual
gate. `main` only receives CI-green merges, and since P1.8 GitHub enforces it (below).

## Protecting `main` (P1.8)

A repository ruleset named `main` (Settings → Rules) applies to the default branch:

| Rule | Effect |
|---|---|
| Pull request required, 0 approvals, review threads resolved | No direct pushes, the maintainer's included; one maintainer, so no approval count |
| Required checks: `python`, `audit`, `frontend` (from GitHub Actions) | A PR can't merge until all three CI jobs pass |
| Squash merge only | One commit per PR on `main` (also the repository's merge setting) |
| Block force pushes and deletion | `main`'s history can't be rewritten or removed |
| Linear history | No merge commits |
| No bypass actors | The rules bind everyone, admins included |

Left out on purpose: "branch must be up to date before merging", which would make every
Dependabot PR wait for an update and a second CI run while CI on `main` already runs after each
merge; and CodeQL as a required check, as it already reports on every PR. Tags aren't covered, so
releases (below) work as before.

**When `audit` blocks everything.** With no bypass, a newly published CVE that has no fixed release
yet fails `audit` on every PR, including the one that would deal with it. The way out is a PR that
adds `--ignore-vuln <ID>` to the `pip-audit` line in the `Makefile`, with a comment giving the
reason and a date to look again, and an issue to remove it. That PR still has to pass `python` and
`frontend`, so nothing else gets through on the back of it. Editing the ruleset is the last resort.

See what applies to `main` with `gh api repos/Ekanth-Sai/pitwall/rules/branches/main`.

## CI jobs

| Job | Steps |
|---|---|
| `python` | `uv sync --locked`, ruff format and check, mypy strict, pytest with the 100% coverage gate |
| `audit` | `pip-audit` over the locked Python dependencies |
| `frontend` (P1.2) | pnpm from `packageManager`, Node from `.nvmrc`, `pnpm install --frozen-lockfile`, `pnpm check` (Prettier, ESLint, `tsc`, Vitest with the 100% gate), `pnpm build`, `pnpm audit --prod` |
| `deploy` (P1.9) | Only after the three jobs above pass. Vercel CLI 67.0.0 (pinned): `vercel pull`, `vercel build`, `vercel deploy --prebuilt`. A push to `main` goes to production; a pull request from this repo gets a preview, its URL in the job summary and on the PR's environment. Skipped for forks and the Monday run |

**Actions are pinned to a commit SHA,** with the version in a comment. A tag like `v7` can be
moved to different code; a commit can't. Dependabot updates the SHA and the comment together.

```mermaid
flowchart LR
    A["python"] --> D{"all green?"}
    B["audit"] --> D
    C["frontend"] --> D
    D -- "push to main" --> P["deploy: production"]
    D -- "pull request from this repo" --> V["deploy: preview"]
    D -- "fork, or the Monday run" --> S["no deploy"]
```

Vercel never builds on its own: the project isn't connected to Git, so a deploy can only come
from this job, after the checks. The build settings and the security headers are in
[`frontend/vercel.json`](../../frontend/vercel.json); see
[frontend.md](frontend.md#deploying-p19).

The workflow also runs every Monday, so a new CVE in an unchanged dependency still turns CI red.
The frontend's tools and choices: [frontend.md](frontend.md).

## Releases

```mermaid
flowchart TD
    A["Phase write-up merged"] --> B["Branch: bump the minor version,<br/>date the CHANGELOG section"]
    B --> C["PR, CI green, squash-merge"]
    C --> D["git tag vX.Y.Z on main, push the tag"]
    D --> E{"build job<br/>read-only token"}
    E -->|"tag, pyproject.toml and CHANGELOG disagree"| X["Fail, nothing published"]
    E -->|"tag not on main"| X
    E -->|"make check or make audit fails"| X
    E --> F["uv build: wheel + sdist"]
    F --> G{"Both install in clean envs with locked versions<br/>and report the tag's version?"}
    G -->|"no"| X
    G -->|"yes"| H["Upload dist and notes"]
    H --> I["publish job<br/>write token, runs no project code"]
    I --> J["Signed build provenance"]
    J --> K["GitHub release: notes from CHANGELOG,<br/>wheel + sdist attached"]
```

- **Versions** follow SemVer: one minor version per phase (P0 is v0.1.0, P8 is v1.0.0), patches
  between phases. The only place a version is written is `[project] version` in `pyproject.toml`.
  `pitwall.__version__` reads it back from the installed package metadata, and
  `tests/test_package.py` checks the two agree.
- **Bumping:** `uv version --bump minor` (or `patch`) edits `pyproject.toml` and `uv.lock` together.
- **CHANGELOG.md** uses [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Work goes under
  `## [Unreleased]`; the release PR renames that to `## [X.Y.Z] - date` and opens a new empty
  `Unreleased`. Links inside a release section are absolute, because the same text becomes the
  GitHub release notes.
- **The tag is the trigger.** The `build` job refuses to go on unless `scripts/release_notes.py`
  finds the tag's version in both `pyproject.toml` and `CHANGELOG.md` (checked first, with the
  standard library only, so a mistyped tag fails in seconds), the tag is on `main`, and
  `make check` and `make audit` pass. It then builds, and installs both the wheel and the sdist in
  clean environments pinned to the versions in `uv.lock`; each must report the tag's version.
- **Two jobs, so the token that can write never meets third-party code.** `build` installs
  dependencies and runs the tests with a read-only token that isn't kept in `.git/config`
  (`persist-credentials: false`), and with the uv cache off, so nothing restored from another run
  can end up in a signed file. `publish` gets `contents: write` (create the release) and
  `id-token` and `attestations` (sign provenance), but it only downloads what `build` produced,
  signs it and publishes it. CI stays read-only.
- **Provenance:** `gh attestation verify pitwall-X.Y.Z-py3-none-any.whl --repo Ekanth-Sai/pitwall`
  checks that a downloaded file was built by this workflow from this repo.
- No PyPI upload: releases live on GitHub only (GHCR images start at P6.R).

Measured for v0.1.0: wheel 17.6 KB (15 modules), sdist 14.9 KB.
