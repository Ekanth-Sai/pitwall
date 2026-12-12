# Security policy

## Reporting a vulnerability

Please report security problems **privately**, not in a public issue: open a report from the
repository's [Security tab](https://github.com/Ekanth-Sai/pitwall/security/advisories/new)
("Report a vulnerability"). Only the maintainer can see it, and the fix can be prepared there
before anything is public.

Include what you found, how to reproduce it and what an attacker could do with it. A proof of
concept helps; please don't test against other people's data or degrade the public demo for others.

pitwall is a hobby project with one maintainer, so these are aims rather than promises:

| | |
|---|---|
| First reply | within 7 days |
| Assessment (real or not, how serious) | within 14 days |
| Fix | as soon as practical; critical problems first |

You'll be credited in the advisory and the release notes, unless you'd rather not be.

## Supported versions

Only the latest release, and `main`, get security fixes. Releases are on the
[releases page](https://github.com/Ekanth-Sai/pitwall/releases).

## Scope

In scope:

- the code in this repository: the Python package (`src/pitwall/`), its scripts, the frontend
  (`frontend/`) and the CI workflows (`.github/`);
- the public demo, [pitwall-tan.vercel.app](https://pitwall-tan.vercel.app).

Out of scope, so please report them to their owners:

- [OpenF1](https://openf1.org), the data source;
- the hosting platform and GitHub itself;
- a dependency's own vulnerability. Do tell us if pitwall uses it in a way that makes it
  exploitable.

How the project protects itself (dependency audits, CodeQL, secret scanning, least-privilege CI):
[docs/design/security.md](docs/design/security.md).
