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
| Milestones | 0 | 1 | 2 | 0% |
| Epics | 0 | 1 | 1 | 0% |
| Features | 0 | 1 | 2 | 0% |
| Stories | 0 | 2 | 2 | 0% |
| Acceptance criteria proven | 2 | — | 5 | 40% |
| Slices closed | 2 | 1 | 6 | 33% |
| Tasks | 1 | 0 | 2 | 50% |
| Bugs fixed | 0 | 0 | 1 | 0% |
| All work: stories, tasks and bugs | 1 | 2 | 5 | 20% |

### By milestone

#### [M-1 Members can borrow books](plan/M-1-members-borrow-books/README.md) — ready

| | Done | In progress | Defined | |
|---|--:|--:|--:|--:|
| Epics | 0 | 1 | 1 | 0% |
| Features | 0 | 1 | 2 | 0% |
| Stories | 0 | 2 | 2 | 0% |
| Acceptance criteria proven | 2 | — | 5 | 40% |
| Slices closed | 2 | 1 | 5 | 40% |
| Tasks | 1 | 0 | 1 | 100% |
| Bugs fixed | 0 | 0 | 1 | 0% |
| All work: stories, tasks and bugs | 1 | 2 | 4 | 25% |

#### [M-2 Members see their loans online](plan/M-2-members-see-their-loans/README.md) — ready

| | Done | In progress | Defined | |
|---|--:|--:|--:|--:|
| Epics | 0 | 0 | 0 | — |
| Features | 0 | 0 | 0 | — |
| Stories | 0 | 0 | 0 | — |
| Acceptance criteria proven | 0 | — | 0 | — |
| Slices closed | 0 | 0 | 1 | 0% |
| Tasks | 0 | 0 | 1 | 0% |
| Bugs fixed | 0 | 0 | 0 | — |
| All work: stories, tasks and bugs | 0 | 0 | 1 | 0% |

### Built, not proven

Every slice is closed and these criteria still have no passing proof — no test names them in its title, and no manual check passed.

| Story | Not proven |
|---|---|
| [S-1 Lend a book](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/S-1-lend-a-book/README.md) | AC-2 |

### Cited outside a test's name

Not proven, and cited only in a comment or in code. Moving the ID into the test's title string proves it.

_None._
<!-- /spry:coverage -->
