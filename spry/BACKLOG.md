---
title: Backlog
summary: What is being built, what to build next, and what is still waiting for slicing, for other work or for planning.
audience: 4
---
# Backlog

What to pick up next, in plan order: milestone by milestone, bugs first, then tasks, then stories.
Nobody keeps this order by hand — it comes from the plan. CI on the main branch writes the block
below with `spry plan index`; on any branch, `python3 spry/tool/spry.py plan backlog` prints it, and
`python3 spry/tool/spry.py plan backlog --write` writes this page for your working tree to `.spry/view/`.
*Type* is story, task or bug — for a slice, what it builds. Built but not yet proven is on
[Coverage](COVERAGE.md); finished is on [Done](DONE.md).

<!-- spry:backlog -->
### In progress

Being worked on now — open, or on a branch named for the slice. *Stage* is read from the slice file at its branch's tip. Pick up those that *need a builder* (`/spry:slice-build SL-n`); leave the rest to whoever holds them.

_None._

### Slices

Planned slices: those ready to build first — the first row is next, and `/spry:slice-open` with no ID offers it — then those *Blocked by* unfinished work, named with where it stands and who owns it. *Unblocks* is what waits on the slice, or on something it is part of — between two ready rows, the one that frees more.

_None._

### Needs slicing

Ready, but no slice is planned for all of it yet — `/spry:slice <ID>` splits it. Those *Blocked by* unfinished work come last.

| # | Item | Type | Part of | Missing | Owner | Blocked by |
|--:|---|---|---|---|---|---|
| 1 | [B-10 A merge after a bare then or do, and a broken line beside source, pass the guards](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-10-a-merge-after-a/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | slices | chetanism | — |

### Needs planning

Product's next step: finish a draft, or add what an item is still missing.

| # | Item | Type | Part of | Needs | Owner |
|--:|---|---|---|---|---|
| 1 | [B-11 Where a project runs nothing on GitHub, spry still says GitHub runs its tests](plan/M-1-2-0-0-new-defaults/F-1-the-workflow-spry/bugs/B-11-where-a-project/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-1 The workflow spry adds to GitHub](plan/M-1-2-0-0-new-defaults/F-1-the-workflow-spry/README.md) | finishing — it is a draft | chetanism |
| 2 | [B-12 A slice that changes only tests cannot merge when the code they test has no guard](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-12-a-slice-that/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | finishing — it is a draft | chetanism |
<!-- /spry:backlog -->
