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
| 1 | [CH-268 GitHub's own bot makes the daily commit, and a pull request's check only reads](plan/M-1-2-0-0-new-defaults/F-1-the-workflow-spry/CH-268-daily-commit-and-read-only-check/README.md) | story | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-1 The workflow spry adds to GitHub](plan/M-1-2-0-0-new-defaults/F-1-the-workflow-spry/README.md) | 2026-12-30 |
| 2 | [B-1 spry refuses a command for words it only mentions, and a commit made in another project](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-1-the-background-rule/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-30 |
| 3 | [B-2 Closing a slice of documents only never gets past the gate](plan/M-1-2-0-0-new-defaults/F-2-building-and/bugs/B-2-closing-a-slice-of/README.md) | bug | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-30 |
| 4 | [CH-269 A slice leaves alone what was there before it, and a merge finishes in any of the project's folders](plan/M-1-2-0-0-new-defaults/F-2-building-and/CH-269-a-slice-leaves/README.md) | story | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-2 Building and merging a slice](plan/M-1-2-0-0-new-defaults/F-2-building-and/README.md) | 2026-12-30 |
| 5 | [CH-271 Filter the backlog by owner and type](plan/M-1-2-0-0-new-defaults/F-3-browsing-the-plan/CH-271-filter-the-backlog/README.md) | story | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-3 Browsing the plan](plan/M-1-2-0-0-new-defaults/F-3-browsing-the-plan/README.md) | 2026-12-30 |
| 6 | [CH-272 The status line shows the folder, branch, model and context used](plan/M-1-2-0-0-new-defaults/F-4-seeing-where-a/CH-272-the-status-line/README.md) | story | [M-1 2.0.0, new defaults for new projects](plan/M-1-2-0-0-new-defaults/README.md) › [F-4 Seeing where a session stands](plan/M-1-2-0-0-new-defaults/F-4-seeing-where-a/README.md) | 2026-12-30 |
<!-- /spry:done -->
