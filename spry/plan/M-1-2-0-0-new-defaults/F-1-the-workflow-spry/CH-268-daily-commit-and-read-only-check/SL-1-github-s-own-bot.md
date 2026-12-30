---
id: SL-1
title: GitHub's own bot makes the daily commit, and a pull request's check only reads
state: closed
owner: Chetan Verma
planned_by: chetanism
audience: 8
covers: [AC-1, AC-2, AC-3, AC-4]
estimate_lines: 45
risk: permissions — what GitHub lets the workflow change in a project
branch: sl-1-github-s-own-bot
pr: 206
closed: 2026-12-30
blocked_by: []
related: []
---
# SL-1 · GitHub's own bot makes the daily commit, and a pull request's check only reads

## Work order

### Summary

- Both workflow templates commit as `github-actions[bot]`, and each job asks only for the access it uses.
- Ships as 0.154.2, with one changelog entry telling a running project which lines of its workflow to change.

### Steps

#### Step 1 · The templates commit as GitHub's bot and ask for less

Covers: AC-1, AC-2, AC-3

- `plugins/spry/process/templates/ci-light.yml` — two jobs, exactly one of which runs for each event, so a run still costs about one
  billed minute. `check`: `pull_request` only, `contents: read` alone, `check --base`. `main`: every other event, `contents: write` and
  `issues: write`, with today's push, daily and manual steps and their conditions unchanged. The commit's name is
  `github-actions[bot]`, its address `41898282+github-actions[bot]@users.noreply.github.com`. The header comment says so.
- `plugins/spry/process/templates/ci-github.yml` — top-level `permissions: contents: read`, with a comment: a job whose steps need
  more, such as `packages: read`, names it itself, together with `contents: read`; the same name and address; job `issues`
  gains `contents: read`, since naming one permission sets the rest to none and its checkout then fails in a private project.
- `.github/workflows/spry.yml` — the light template again, with `main` as the branch.
- `tests/test_kit.py` — `CH-268/AC-1`: every `git config user.*` in a workflow template is the bot's, and no other `users.noreply`
  address is there. `CH-268/AC-2`: in the light template `check` runs on pull requests alone and names no `write`, and `main` runs on everything
  else; in the full one the top-level permissions are `contents: read` alone, and no job that runs on pull requests names a `write`. `CH-268/AC-3`: a job of either template that names permissions names `contents`. Reads the text by job; no YAML library (CON-1).

#### Step 2 · Release 0.154.2

Covers: AC-4

- `plugins/spry/CHANGELOG.md` — `CH-268`, offered alone. **Migrate** says what to change in the project's own workflow, whatever its file is
  called: both kinds, the two lines for the author; light, the jobs to split and each one's permissions; full, `contents: read` at the top
  and in job `issues`, and that a job needing more names it.
- `src/spry/head.py`, the three `plugin.json`, `plugins/spry/process/templates/spry.config.json` — the version and the baseline;
  `plugins/spry/tool/spry.py` rebuilt.
- `DESIGN.md` (CI follows `ci.mode`), `site/design/gate.html`, `site/reference/config.html` — "one job" becomes one job a run, with
  what each may change. `DESIGN.md` is at its line budget: no line is added. The page says a push refreshes the progress pages; the
  daily run does, so that is corrected.
- `tests/test_kit.py` — `CH-268/AC-4`: the entry names both templates under Touches and, under Migrate, the bot's address, the light split and
  the full workflow's `contents: read`.

By hand, as the tests read files and not GitHub: AC-2, the token permissions listed in this pull request's own run; AC-1, the author of
the first daily commit after the merge; AC-3 rests on its test, as this repository is public.

### Must not

- `spry/process/` and `spry/tool/` stay as 0.154.1 wrote them; `/spry:update` brings the new templates after the release (`AGENTS.md`).
- [SEC-1](../../../../knowledge/security.md): no pilot is named, in the entry or the pull request.

### Conflict check

- Checked 2026-12-30 against: CH-268, checked with these files in view

### Choices taken

- Two jobs in the light workflow, not one with fewer permissions: the daily commit needs `write`, and GitHub grants access by job.
- `main` keeps `contents: write` on a push too, though only the daily run commits: a third job would make the file longer for a run only
  merged code can start.
- The update tells an adopter what to change, and does not edit their workflow: a project may have merged it into its own.

### Design review

- 0 Blocker, 5 Should — 0 asked

## Close summary

### What changed

- `plugins/spry/process/templates/ci-github.yml` — each job names `contents: read` too, beside the block at the top: added to a workflow
  the project already has, the jobs alone would take the repository's default access.
- `plugins/spry/CHANGELOG.md` — `CH-268` also says where a step the project added goes, and what to do when spry's jobs share a file.
- `docs/decisions/design-detail.md` — the same "one job a run" as `DESIGN.md`; the plan had missed it.
- By hand, AC-2: this pull request's run gave `check` `Contents: read` and `Metadata: read` alone, and skipped `main`.

### Review

- 0 Blocker, 2 Should — 2 fixed · 3 Nit
- Break review: 2 found by it alone
- Re-review of the fixes: 0 Blocker, 0 Should — 0 fixed · 1 Nit
- Recommended a · choices taken: all easy to undo
