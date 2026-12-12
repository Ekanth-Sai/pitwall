# Security

## Baseline (P0.5)

Four layers, each catching something the others can't.

```mermaid
flowchart LR
    A["You type code"] --> B["ruff S rules<br/>pre-commit + CI"]
    B -->|"insecure code patterns"| C["git push"]
    C --> D["Secret scanning<br/>push protection"]
    D -->|"leaked tokens blocked"| E["CI: pip-audit job"]
    E -->|"known CVEs in locked deps"| F["main"]
    G["Dependabot<br/>weekly"] -->|"update PRs for deps + actions"| E
    H["Weekly scheduled CI"] -->|"new CVEs in old deps"| E
```

| Layer | Catches | Runs |
|---|---|---|
| ruff `S` (bandit) | Insecure patterns in our code | pre-commit + CI |
| CodeQL (default setup) | Deeper flaws, e.g. untrusted input reaching a dangerous call across functions; scans Python, Actions and TypeScript | every PR + push to main |
| pip-audit | Known CVEs in locked deps (incl. dev tools) | every PR + weekly |
| Dependabot malware alerts | Known-malicious packages (e.g. typosquats) | continuously |
| `pnpm audit --prod` | Known CVEs in the npm packages that ship to the browser | every PR |
| Dependabot | Outdated Python deps, npm deps (7-day cooldown) and GitHub Actions. TypeScript's minor/major and `@types/node`'s major are ignored, security updates included: [frontend.md](frontend.md#decisions), decisions 1 and 12 | weekly PRs |
| Secret scanning + push protection | Leaked tokens | every push |
| `permissions: contents: read` | CI token can't write to the repo | always |
| Ruleset on `main` (P1.8) | Unreviewed or failing changes, rewritten history: changes arrive only through PRs with green CI, squash-merged, no force pushes, no bypass ([dev-pipeline.md](dev-pipeline.md#protecting-main-p18)) | every push to `main` |
| Deploy only from CI (P1.9) | A broken or unchecked build going live: the Vercel project isn't connected to Git, and the `deploy` job runs only after every check passes. Forks' and Dependabot's pull requests get no secrets, so they can't deploy. The token is on the two steps that talk to Vercel only, not on the install and build that run the branch's own code. Limit: whoever can push a branch to this repo can edit the job and deploy with the token, and Hobby tokens can't be limited to one project. Today that is only the owner; with a second writer, move the secrets into a `production` environment restricted to `main` | every push to `main`, and pull requests from this repo |
| Security headers (P1.9) | Injected scripts, clickjacking, MIME sniffing: a strict CSP (`default-src 'none'`, scripts, styles, images and data from our own origin only, `frame-ancestors 'none'`), `nosniff`, a referrer policy, and camera, microphone and location turned off ([frontend.md](frontend.md#deploying-p19)) | every response from the demo |
| Private vulnerability reporting (P1.8) | Vulnerabilities disclosed in public issues: [SECURITY.md](../../SECURITY.md) sends reports to a private advisory | always |

`assert` is allowed only in tests (S101): `python -O` strips asserts, so shipped code
validates with exceptions.

The weekly scheduled run matters because a CVE can be published against a dependency
that hasn't changed; without it, nothing would notice until the next PR.

## Deploy secrets (P1.9)

| Secret | What it is | Renew |
|---|---|---|
| `VERCEL_TOKEN` | Vercel access token `pitwall-github-actions`; can deploy to any project in the Hobby account | expires after 1 year (Dec 2027): make a new one and replace the secret |
| `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` | Which account and project to deploy to; identifiers, not credentials | never |

The CLI reads the token from the environment, so it never appears on a command line or in logs.
It is set only on the `vercel pull` and `vercel deploy` steps.
If it leaks, delete it in Vercel's token settings at once: the old deployments stay up, and
nothing else in the account needs it.

## Threat model

Starts in P4.7, when the API adds attack surface.
