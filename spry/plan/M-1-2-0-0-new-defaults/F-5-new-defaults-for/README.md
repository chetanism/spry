---
id: F-5
title: New defaults for new projects
state: ready
owner: chetanism
audience: 3
blocked_by: []
related: []
---
# F-5 · New defaults for new projects

## Summary

- An adopter who starts with spry, in a new project or one with code already, gets the lighter way of working without choosing it. One whose project already runs spry updates and sees no change.

## Who uses it

- Adopter

## How it works

1. The adopter sets spry up, in a new project or one with code already, or starts an app from an idea with `/spry:new`.
2. Before setup ends, spry says in a few plain lines what the project starts with: a story is normally built and merged in one go, the extra
   reviews happen only where something is at risk, and the slow test of the tests themselves is off. It says how to change each.
3. The adopter plans and builds their first story that way, with nothing to turn on.
4. An adopter whose project already runs spry updates. spry says in one line that new projects now start differently, that this
   project keeps its way of working, and how to switch.

## Rules

- **R-1** A project whose setup begins with 2.0.0 or later starts with the lighter way of working, whether or not it has code already. An app
  started with `/spry:new` does too, whoever builds it.
- **R-2** An update never moves a project to the lighter way of working: each part it set stays as set, and each part it never set goes on as
  before.
- **R-3** Setup and the update tell, and do not ask: neither adds a question about this. A question whose answer no longer counts is dropped or
  reworded, and an adopter who wants a pull request for every change is told how to get it.
- **R-4** Each part of the lighter way can be changed on its own, at any time, in a new project or an old one.
- **R-5** Setup that began before 2.0.0 and is finished after it keeps what it began with. What setup says at its end is what that
  project really has.

## Where it appears

- What setup says at its end, what an update says, and spry's site.

## Out of scope

- Moving a project that already runs spry: it can switch, as it can today.
- Taking away the stricter way of working.
- A trial with `/spry:try`: it keeps what it starts with today.

## Conflict check

- Checked 2027-01-01 against: M-1, F-1, F-2, F-3, F-4, CH-268, CH-269, CH-272, CH-276, T-2, B-1, B-4, glossary, security, constraints, decisions

## Stories

<!-- spry:children -->
| Story | State | Progress |
|---|---|---|
| [CH-281 A new project starts with the lighter way of working](CH-281-a-new-project/README.md) | ready | not started · 0 of 1 slices · 0 of 7 criteria proven |
<!-- /spry:children -->
