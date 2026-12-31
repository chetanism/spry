---
id: CH-268
title: GitHub's own bot makes the daily commit, and a pull request's check only reads
state: ready
owner: chetanism
audience: 3
blocked_by: []
related: []
---
# CH-268 · GitHub's own bot makes the daily commit, and a pull request's check only reads

## Story

- **As** an adopter
- **I want** spry's workflow to commit under GitHub's own bot, with no more access than it needs
- **So that** nobody else is shown as the author of my project's commits, and spry's check on a pull request has no access it does not need

## Acceptance criteria

| AC | Given | When | Then |
|---|---|---|---|
| AC-1 | a project whose workflow comes from this release | the daily refresh commits the progress tables | GitHub shows `github-actions[bot]` as the author (F-1/R-1) |
| AC-2 | the same project, on the light or the full workflow | a pull request is opened | what spry's workflow runs for it runs with access to read the project, and none to change its code or its issues (F-1/R-2) |
| AC-3 | a private project on the full workflow | work is merged | the job that labels issues can read the project (F-1/R-2) |
| AC-4 | a project set up before this release | the adopter updates spry | its offer of this change says which lines of their own workflow to change |

## Not in this story

- Commits already made. They keep the author they have: changing it would rewrite the project's history.

## Notes

- Until now the daily commit used an address of the form GitHub gives the account named `spry`, which belongs to somebody else.
- A pull request from outside the project already gets read-only access from GitHub. AC-2 is about branches of the project itself.

## Conflict check

- Checked 2026-12-30 against: M-1, F-1, glossary, security, constraints, decisions

## Slices

<!-- spry:children -->
| Slice | State | Covers |
|---|---|---|
| [SL-1 GitHub's own bot makes the daily commit, and a pull request's check only reads](SL-1-github-s-own-bot.md) | done · PR #206 | AC-1, AC-2, AC-3, AC-4 |
<!-- /spry:children -->

## Proof

<!-- spry:proof -->
| AC | Proven by |
|---|---|
| AC-1 | test `tests/test_kit.py` — "CH-268/AC-1: any other `users.noreply` address belongs to whoever holds that account." |
| AC-2 | test `tests/test_kit.py` — "CH-268/AC-2" |
| AC-3 | test `tests/test_kit.py` — "CH-268/AC-3: naming one permission sets the rest to none, and a private project's checkout then fails." |
| AC-4 | test `tests/test_kit.py` — "CH-268/AC-4: the update never edits a project's workflow, so its entry is all an adopter has." |
<!-- /spry:proof -->
