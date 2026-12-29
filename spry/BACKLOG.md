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

_None._

### Needs planning

Product's next step: finish a draft, or add what an item is still missing.

| # | Item | Type | Part of | Needs | Owner |
|--:|---|---|---|---|---|
| 1 | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) | milestone | — | finishing — it is a draft | chetanism |
<!-- /spry:backlog -->
