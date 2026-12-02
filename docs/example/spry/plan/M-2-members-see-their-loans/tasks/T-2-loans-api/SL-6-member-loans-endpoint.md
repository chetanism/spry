---
id: SL-6
title: Member loans endpoint
state: planned
owner: Ravi
audience: 8
covers: []
branch: <sl-n-slug>
pr: <number, once opened>
blocked_by: []
related: []
---
# SL-6 · Member loans endpoint

<!-- guide: Planned by /spry:slice: only the summary is written. /spry:slice-open writes the rest of the work order before any code. -->

## Work order

### Summary

- `GET /members/me/loans` returns the signed-in member's open loans: title, lent on, due on.
- Another member's loans are never returned.

### Covers

- [T-2](README.md) — "Done when"
