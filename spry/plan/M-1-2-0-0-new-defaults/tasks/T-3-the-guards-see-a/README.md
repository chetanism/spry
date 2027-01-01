---
id: T-3
title: The guards see merges and commits they missed, and absorbed bugs close with their task
state: ready
owner: chetanism
audience: 7
blocked_by: []
related: []
absorbs: [B-5, B-6, B-7]
---
# T-3 · The guards see merges and commits they missed, and absorbed bugs close with their task

## Why

- The merge guard looks only at a merge that starts a command: one in parentheses, in `$(…)`, in an `if` or after `NAME=value` passes unseen (B-5).
- Two rare PowerShell assignments hide a commit, or the `GIT_DIR` that says where it lands, from the commit guard (B-6).
- A bug that a done task absorbs counts as open while the milestone, or anything else above the task, is a draft, and its GitHub issue says it still waits (B-7).
- Each is small beside a release, so one release fixes all three.

## What changes

- What B-5, B-6 and B-7 say should happen, and nothing else.
- `DESIGN.md`, on `absorbs`: a task that is itself a draft, or that is dropped or under a dropped item, absorbs nothing. A draft above it no longer matters, at any level.
- `test_a_task_under_a_draft_absorbs_nothing`, in `tests/test_check.py`, changes with that rule.

## Done when

- Each line under *What should happen* in B-5, B-6 and B-7 has a test that names the bug.
- Each `K-n` of B-5, B-6 and B-7 has a test that names it.
- In this repository, with M-1 still a draft, `python3 plugins/spry/tool/spry.py status` shows B-3 and B-4 as done.

## Risks

- The merge guard reads every Bash and PowerShell command that may merge: a mistake there refuses commands that only mention a merge, or lets a real one through.
- In every project, bugs absorbed by a task under a draft milestone, epic or feature change place in the backlog and the counts, and their linked issues change.

## Conflict check

- Checked 2026-12-31 against: M-1, F-2, B-1, B-3, B-4, B-5, B-6, B-7, T-1, T-2, CH-276, SL-3, SL-7, SL-8, glossary, security, constraints, decisions
- Contradiction: `DESIGN.md` says a task under a draft absorbs nothing; B-7 asks that it does → B-7 wins, and the slice changes `DESIGN.md`

## Slices

<!-- spry:children -->
| Slice | State |
|---|---|
| [SL-10 The guards see merges and commits they missed, and absorbed bugs close with their task](SL-10-the-guards-see.md) | done · PR #217 |
<!-- /spry:children -->
