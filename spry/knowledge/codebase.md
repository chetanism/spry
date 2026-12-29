---
title: Codebase
summary: What exists in this repository, by area, as surveyed on 2026-12-29 when spry was adopted.
audience: 7
---
# Codebase

## Three copies of spry

- `plugins/spry/` — the product: what adopters install. Changed by slices.
- `src/spry/` — the source of `plugins/spry/tool/spry.py`, joined by `src/build.py`.
- `spry/` — this project's own plan and process, a copy of the last release, taken with `/spry:update`. Never the product.

## Stack and commands

- Python 3.10+, standard library only; no package manager, formatter, linter or type checker.
- `python3 src/build.py` builds the tool; `--check` fails when it is stale.
- `python3 tests/test_spry.py` runs every test in parallel; `python3 tests/test_spry.py Kit` one class.
  A full run takes about 80 seconds on Linux (`.github/workflows/kit.yml`), several minutes on a Mac busy with other work.
- `python3 tests/test_site.py` checks the site; `python3 tests/snapshot.py --update` rewrites the snapshots.
- No services, no database.

## Areas

- `plugins/spry/skills/` — 29 skills, thin entry points; `process/` — the rules and templates they follow.
- `plugins/spry/agents/`, `hooks/`, `stacks/` — the reviewer, the Claude Code hooks, the setup profiles.
- `plugins/spry-qa/`, `plugins/spry-audit/` — the add-ons.
- `src/spry/` — one module a group of commands; `src/spry/stacks/<name>/` — one stack's tools each.
- `tests/` — a test file a module; `common.py` is the shared code, `snapshots/` and `fixtures/` the data.
- `site/` — the documentation site, published to GitHub Pages; no build step.
- `docs/example/` — the worked example.

## Documents that stay where they are

- `DESIGN.md` — what spry is; read the section being changed.
- `docs/decisions/` — why: `settled.md`, `built.md`, `design-detail.md`, `rigor-ladder.md`, `v2.md`.
- `docs/v2/review.md` — the 2.0 plan and what each release built.
- `plugins/spry/CHANGELOG.md` — CH-121 on; `plugins/spry/changelog/0.x.md` — CH-1 to CH-120, frozen.

## Outside services

- GitHub — the `gh` command in the tool, Actions for CI, Pages for the site.
- Claude Code — the plugin format, the hooks, and `claude plugin validate`.
