---
id: T-1
title: The guards and rules hold on Windows, and a forced gate counts
state: ready
owner: chetanism
audience: 7
blocked_by: []
related: []
absorbs: [B-3, B-4]
---
# T-1 · The guards and rules hold on Windows, and a forced gate counts

## Why

- On Windows, a guard a person counts on can be missing without a word, and `/spry:build` can start a session without its rules (B-4).
- After a green `gate --force` on documents only, `next` asks for the gate again (B-3).
- Each is small beside a release, so one release fixes both.

## What changes

- What B-3 and B-4 say should happen, and nothing else.

## Done when

- Each line under *What should happen* in B-3 and B-4 has a test that names the bug, and the Windows ones run on Windows in CI.
- Each `K-n` of B-3 and B-4 has a test that names it.
- The tests that hold the lock run on Windows too, and so do the two checks of the browser's backlog skipped there.

## Risks

- The hooks' start line changes on every system: a mistake there turns every guard off, also on macOS and Linux. A test runs the line itself.

## Conflict check

- Checked 2026-12-31 against: M-1, F-2, B-1, B-2, B-3, B-4, CH-269, CH-276, glossary, security, constraints, decisions
- Overlap: CH-276 spry says whether to open a slice or plan it first was CH-274 → renumbered, since this release comes first and takes CH-274 and CH-275

## Slices

<!-- spry:children -->
| Slice | State |
|---|---|
| [SL-8 The guards and rules hold on Windows, and a forced gate counts](SL-8-the-guards-and.md) | done · PR #215 |
<!-- /spry:children -->
