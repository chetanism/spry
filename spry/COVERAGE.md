---
title: Coverage
summary: How much of the plan is defined, built and proven, and what is built but not yet proven.
audience: 3
---
# Coverage

How much of the plan is defined, built and proven. A criterion is proven when a test names it in
its title, or its latest manual check passed. CI on the main branch writes the block below with `spry plan index`;
on any branch, `python3 spry/tool/spry.py plan coverage` prints it.

<!-- spry:coverage -->
### Totals

In progress: not done, and some slice under it is open or closed. A criterion is proven or not.

| | Done | In progress | Defined | |
|---|--:|--:|--:|--:|
| Milestones | 1 | 0 | 1 | 100% |
| Features | 5 | 0 | 5 | 100% |
| Stories | 6 | 0 | 6 | 100% |
| Acceptance criteria proven | 35 | — | 35 | 100% |
| Slices closed | 13 | 0 | 13 | 100% |
| Tasks | 3 | 0 | 3 | 100% |
| Bugs fixed | 9 | 0 | 12 | 75% |
| All work: stories, tasks and bugs | 18 | 0 | 21 | 86% |

### By milestone

[M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) — done.

### Built, not proven

Every slice is closed and these criteria still have no passing proof — no test names them in its title, and no manual check passed.

_None._

### Cited outside a test's name

Not proven, and cited only in a comment or in code. Moving the ID into the test's title string proves it.

_None._
<!-- /spry:coverage -->
