.PHONY: fmt lint typecheck test check audit figures build export web-install web-fmt web-check web-build

fmt:
	uv run ruff format .
	uv run ruff check --fix .

lint:
	uv run ruff format --check .
	uv run ruff check .

typecheck:
	uv run mypy

test:
	uv run pytest

check: lint typecheck test

audit:
	uv export --format requirements-txt --all-groups --no-emit-project -q -o .audit-requirements.txt
	# CVE-2026-137940: Pillow ImageMath crash, no fixed release yet (13.0.0 is the newest).
	# pitwall never calls ImageMath; Pillow only comes in through matplotlib. Remove the ignore
	# once a patched Pillow is out (GHSA-rr9w-vmjp-9cg9)
	uv run pip-audit --strict --disable-pip --ignore-vuln CVE-2026-137940 -r .audit-requirements.txt

figures:
	uv run python scripts/figures/track.py
	uv run python scripts/figures/openf1.py
	uv run python scripts/figures/phase0.py

build:
	rm -rf dist
	uv build

export:
	uv run python scripts/export_race.py --year 2024 --circuit Monza

# frontend (P1.2): pnpm runs inside frontend/
web-install:
	pnpm --dir frontend install --frozen-lockfile

web-fmt:
	pnpm --dir frontend format

web-check:
	pnpm --dir frontend check

web-build:
	pnpm --dir frontend build
