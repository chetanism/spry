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

| # | Slice | Type | Part of | Stage | Who | Where | Unblocks |
|--:|---|---|---|---|---|---|---|
| 1 | [SL-2 Refuse a loan over the limit](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/S-2-loan-limit/SL-2-refuse-over-limit.md) | story | [M-1 Members can borrow books](plan/M-1-members-borrow-books/README.md) › [E-1 Lending](plan/M-1-members-borrow-books/E-1-lending/README.md) › [F-1 Lend at the desk](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/README.md) › [S-2 Loan limit](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/S-2-loan-limit/README.md) | building | Ravi | `sl-2-refuse-over-limit` · PR #14 | — |

### Slices

Planned slices: those ready to build first — the first row is next, and `/spry:slice-open` with no ID offers it — then those *Blocked by* unfinished work, named with where it stands and who owns it. *Unblocks* is what waits on the slice, or on something it is part of — between two ready rows, the one that frees more.

| # | Slice | Type | Part of | Covers | Owner | Blocked by | Unblocks |
|--:|---|---|---|---|---|---|---|
| 1 | [SL-4 Due date in the library's time zone](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/bugs/B-1-due-date-a-day-early/SL-4-due-date-in-library-time-zone.md) | bug | [M-1 Members can borrow books](plan/M-1-members-borrow-books/README.md) › [E-1 Lending](plan/M-1-members-borrow-books/E-1-lending/README.md) › [F-1 Lend at the desk](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/README.md) › [B-1 Due date a day early on evening receipts](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/bugs/B-1-due-date-a-day-early/README.md) | — | Ravi | — | [SL-5 Correct due dates on loans already made](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/bugs/B-1-due-date-a-day-early/SL-5-correct-loans-already-made.md), [T-2 Loans API for members](plan/M-2-members-see-their-loans/tasks/T-2-loans-api/README.md) |
| 2 | [SL-5 Correct due dates on loans already made](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/bugs/B-1-due-date-a-day-early/SL-5-correct-loans-already-made.md) | bug | [M-1 Members can borrow books](plan/M-1-members-borrow-books/README.md) › [E-1 Lending](plan/M-1-members-borrow-books/E-1-lending/README.md) › [F-1 Lend at the desk](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/README.md) › [B-1 Due date a day early on evening receipts](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/bugs/B-1-due-date-a-day-early/README.md) | — | Ravi | [SL-4 Due date in the library's time zone](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/bugs/B-1-due-date-a-day-early/SL-4-due-date-in-library-time-zone.md) · ready to build (Ravi) | — |
| 3 | [SL-6 Member loans endpoint](plan/M-2-members-see-their-loans/tasks/T-2-loans-api/SL-6-member-loans-endpoint.md) | task | [M-2 Members see their loans online](plan/M-2-members-see-their-loans/README.md) › [T-2 Loans API for members](plan/M-2-members-see-their-loans/tasks/T-2-loans-api/README.md) | — | Ravi | [SL-4 Due date in the library's time zone](plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/bugs/B-1-due-date-a-day-early/SL-4-due-date-in-library-time-zone.md) · ready to build (Ravi) | — |

### Needs slicing

Ready, but no slice is planned for all of it yet — `/spry:slice <ID>` splits it. Those *Blocked by* unfinished work come last.

_None._

### Needs planning

Product's next step: finish a draft, or add what an item is still missing.

| # | Item | Type | Part of | Needs | Owner |
|--:|---|---|---|---|---|
| 1 | [F-2 Return a book](plan/M-1-members-borrow-books/E-1-lending/F-2-return-a-book/README.md) | feature | [M-1 Members can borrow books](plan/M-1-members-borrow-books/README.md) › [E-1 Lending](plan/M-1-members-borrow-books/E-1-lending/README.md) | finishing — it is a draft | Asha |
| 2 | [M-2 Members see their loans online](plan/M-2-members-see-their-loans/README.md) | milestone | — | epics | Asha |
<!-- /spry:backlog -->
