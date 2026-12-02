---
id: T-2
title: Loans API for members
state: ready
owner: Ravi
audience: 7
blocked_by: [SL-4]
related: []
---
# T-2 · Loans API for members

## Why

- Members' pages read their loans from the server; nothing serves them outside the desk yet.

## What changes

- A read-only endpoint returns a signed-in member's open loans with their due dates.

## Done when

- A member gets their own loans and never another member's.
- Due dates are the same as the desk shows — so it waits on SL-4, which fixes them.

## Conflict check

- Checked 2026-12-02 against: M-2, security, open slices (SL-4)
- No conflicts found.

## Slices

<!-- spry:children -->
| Slice | State |
|---|---|
| [SL-6 Member loans endpoint](SL-6-member-loans-endpoint.md) | planned |
<!-- /spry:children -->
