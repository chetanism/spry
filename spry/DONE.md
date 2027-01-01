---
title: Done
summary: Every finished story, task and bug, newest first, with the day its last slice closed.
audience: 3
---
# Done

What is finished, newest first: every story, task and bug whose slices are all closed — and, for a
story, whose criteria are all proven. *Closed* is the day its last slice closed; `—` means a slice
has no `closed:` date. CI on the main branch writes the block below with `spry plan index`; on any
branch, `python3 spry/tool/spry.py plan backlog --section done` prints it. What is still to do is on [Backlog](BACKLOG.md).

<!-- spry:done -->
| # | Item | Type | Part of | Closed |
|--:|---|---|---|---|
| 1 | [B-9 Three rare spellings of a case still pass the merge guard](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-9-three-rare/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2027-01-01 |
| 2 | [B-3 A green gate --force on documents only does not get next past the gate](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-3-a-green-gate-force/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-31 |
| 3 | [B-4 On Windows, spry's guards and rules can be missing without a word](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-4-on-windows-spry-s/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-31 |
| 4 | [B-5 A merge in parentheses passes the merge guard](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-5-a-merge-in/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-31 |
| 5 | [B-6 A commit inside a PowerShell assignment is not judged where it lands](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-6-a-commit-inside-a/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-31 |
| 6 | [B-7 Bugs fixed by a done task stay open while the milestone is a draft](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-7-bugs-fixed-by-a/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-31 |
| 7 | [B-8 The guards take an array that starts with the word case for a case statement](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-8-the-guards-take-an/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-31 |
| 8 | [CH-276 spry says whether to open a slice or plan it first](plan/M-1-2-0-0-new-defaults/F-2-building-and/CH-276-spry-says-whether/README.md) | story | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-31 |
| 9 | [T-1 The guards and rules hold on Windows, and a forced gate counts](plan/M-1-2-0-0-new-defaults/tasks/T-1-the-guards-and/README.md) | task | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) | 2026-12-31 |
| 10 | [T-2 An assistant can answer questions about spry from one file](plan/M-1-2-0-0-new-defaults/tasks/T-2-an-assistant-can/README.md) | task | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) | 2026-12-31 |
| 11 | [T-3 The guards see merges and commits they missed, and absorbed bugs close with their task](plan/M-1-2-0-0-new-defaults/tasks/T-3-the-guards-see-a/README.md) | task | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) | 2026-12-31 |
| 12 | [CH-268 GitHub's own bot makes the daily commit, and a pull request's check only reads](plan/M-1-2-0-0-new-defaults/F-1-the-workflow-spry/CH-268-daily-commit-and-read-only-check/README.md) | story | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-1 The workflow spry adds to GitHub](plan/M-1-2-0-0-new-defaults/F-1-the-workflow-spry/README.md) | 2026-12-30 |
| 13 | [B-1 spry refuses a command for words it only mentions, and a commit made in another project](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-1-the-background-rule/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-30 |
| 14 | [B-2 Closing a slice of documents only never gets past the gate](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-2-closing-a-slice-of/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-30 |
| 15 | [CH-269 A slice leaves alone what was there before it, and a merge finishes in any of the project's folders](plan/M-1-2-0-0-new-defaults/F-2-building-and/CH-269-a-slice-leaves/README.md) | story | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-30 |
| 16 | [CH-271 Filter the backlog by owner and type](plan/M-1-2-0-0-new-defaults/F-3-browsing-the-plan/CH-271-filter-the-backlog/README.md) | story | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-3 Browsing the plan](plan/M-1-2-0-0-new-defaults/F-3-browsing-the-plan/README.md) | 2026-12-30 |
| 17 | [CH-272 The status line shows the folder, branch, model and context used](plan/M-1-2-0-0-new-defaults/F-4-seeing-where-a/CH-272-the-status-line/README.md) | story | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-4 Seeing where a session stands](plan/M-1-2-0-0-new-defaults/F-4-seeing-where-a/README.md) | 2026-12-30 |
<!-- /spry:done -->
