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
| Milestones | 0 | 1 | 1 | 0% |
| Features | 4 | 0 | 5 | 80% |
| Stories | 5 | 0 | 6 | 83% |
| Acceptance criteria proven | 28 | — | 35 | 80% |
| Slices closed | 12 | 0 | 13 | 92% |
| Tasks | 3 | 0 | 3 | 100% |
| Bugs fixed | 9 | 0 | 10 | 90% |
| All work: stories, tasks and bugs | 17 | 0 | 19 | 89% |

### By milestone

#### [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) — ready

| | Done | In progress | Defined | |
|---|--:|--:|--:|--:|
| Features | 4 | 0 | 5 | 80% |
| Stories | 5 | 0 | 6 | 83% |
| Acceptance criteria proven | 28 | — | 35 | 80% |
| Slices closed | 12 | 0 | 13 | 92% |
| Tasks | 3 | 0 | 3 | 100% |
| Bugs fixed | 9 | 0 | 10 | 90% |
| All work: stories, tasks and bugs | 17 | 0 | 19 | 89% |

### Built, not proven

Every slice is closed and these criteria still have no passing proof — no test names them in its title, and no manual check passed.

_None._

### Cited outside a test's name

Not proven, and cited only in a comment or in code. Moving the ID into the test's title string proves it.

_None._
<!-- /spry:coverage -->
