---
id: B-7
title: Bugs fixed by a done task stay open while the milestone is a draft
state: ready
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by:
blocked_by: []
related: [B-3, B-4]
---
# B-7 · Bugs fixed by a done task stay open while the milestone is a draft

## What happens

A task can take in small bugs and fix them all. When the task sits in a milestone that is still a draft, its work can be built, merged and shown as
done, and the bugs still count as open. A GitHub issue linked to one keeps saying "Ready to be built".

## What should happen

- A bug that is ready and taken in by a done task is done, also while the milestone, or anything else above the task, is a draft.
- Its linked issue says so.

## What must keep working

- K-1 · A task that is itself a draft, or dropped, takes in nothing: its bugs stand alone.

## Steps to reproduce

1. In a milestone in state `draft`, make a bug B-1 and a task, both in state `ready`, the task with
   `absorbs: [B-1]`, and build and merge the task's slice.
2. Run `spry.py status`. The task is done; the bug says "no slices yet" and counts as open.

## Where

spry 0.154.8 and earlier.

## Impact

Whoever builds in a milestone not yet agreed: the count of open bugs is too high, and an issue's reader is told to wait for something released.
Nothing is lost: the bugs show as done once the milestone is ready.

## Evidence

This repository at `cb5f946`: `spry.py status` shows T-1 done, and B-3 and B-4, which it absorbs, as "no slices yet". In a copy with only M-1's
`state` set to `ready`, both are done.

## Conflict check

- Checked 2026-12-31 against: F-2, B-1, B-2, B-3, B-4, B-5, B-6, T-1, glossary, security, constraints, `DESIGN.md`
- Contradiction: `DESIGN.md` says a task under a draft absorbs nothing → this bug wins; T-3 changes `DESIGN.md`

## Slices

<!-- spry:children -->
_No slices yet._
<!-- /spry:children -->
