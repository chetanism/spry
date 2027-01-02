---
id: M-1
title: 2.0.0, new defaults for new projects
state: ready
owner: chetanism
audience: 2
blocked_by: []
related: []
---
# M-1 · 2.0.0, new defaults for new projects

## Why

- A new project starts with a lighter way of working. In the first trials it cost less and let through no more serious faults.
- A project that already runs spry keeps its present way of working when it updates.

## Done when

- A project that starts with spry, with or without code already, starts with the lighter way of working: a story is normally built and merged in one
  go, the extra reviews happen only where something is at risk, and the slow test of the tests themselves is off.
- A project that already runs spry updates to 2.0.0 and works as it did the day before.
- 2.0.0 can be installed, and spry's site describes what a new project now starts with.

## In scope

- The lighter way of working as what a project starts with.
- Faults found while spry is built with spry, each released as it is fixed.
- Small improvements asked for on the way, each released as it is built.

## Out of scope

- Moving a project that already runs spry to the lighter way of working. It can choose to, as it can today.
- Taking away the old way of working: a new project can still choose it.

## Constraints

- 2.0.0 comes only after the owner has read two results and agreed that they support it: the comparison of how long the checks take in the pilots, and
  about 15 real stories built in the lighter way.
- The owner read both and agreed on 2027-01-01: 25 stories built and merged as one slice in the pilots since 2026-12-27, and checks that fail less
  often and take no longer for a slice. Known limits: runs wait longer for their turn, and many new bugs do not say which slice they came from.

## Conflict check

- Checked 2026-12-31 against: F-1, F-2, F-3, F-4, F-5, T-1, T-2, T-3, CH-268, B-1, B-4, B-7, glossary, security, constraints, decisions

## Features

<!-- spry:children -->
| Feature | State | Progress |
|---|---|---|
| [F-1 The workflow spry adds to GitHub](F-1-the-workflow-spry/README.md) | ready | 1 of 1 stories done · all work 1 of 2 · 1 open bug |
| [F-2 Building and merging a slice](F-2-building-and/README.md) | ready | 2 of 2 stories done · all work 11 of 13 · 2 open bugs |
| [F-3 Browsing the plan](F-3-browsing-the-plan/README.md) | ready | 1 of 1 stories done |
| [F-4 Seeing where a session stands](F-4-seeing-where-a/README.md) | ready | 1 of 1 stories done |
| [F-5 New defaults for new projects](F-5-new-defaults-for/README.md) | ready | 1 of 1 stories done |

| Task | State | Progress |
|---|---|---|
| [T-1 The guards and rules hold on Windows, and a forced gate counts](tasks/T-1-the-guards-and/README.md) | ready | done |
| [T-2 An assistant can answer questions about spry from one file](tasks/T-2-an-assistant-can/README.md) | ready | done |
| [T-3 The guards see merges and commits they missed, and absorbed bugs close with their task](tasks/T-3-the-guards-see-a/README.md) | ready | done |
<!-- /spry:children -->
