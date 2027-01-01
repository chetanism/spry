---
id: CH-276
title: spry says whether to open a slice or plan it first
state: ready
owner: chetanism
audience: 3
blocked_by: []
related: []
---
# CH-276 · spry says whether to open a slice or plan it first

## Story

- **As** an adopter
- **I want** spry to say, for each planned slice, whether to open it or plan it first
- **So that** I plan in a session of its own only where that is worth it

## Acceptance criteria

| AC | Given | When | Then |
|---|---|---|---|
| AC-1 | a planned slice that is not risky, with no estimate, or one that is three quarters of the project's size limit or less once corrected by how far earlier ones missed | the adopter asks for the status of its story | the slice says to open it |
| AC-2 | a planned slice that is risky, its plan not written yet | the adopter asks for the status of its story | the slice says to plan it first, and what makes it risky |
| AC-3 | a planned slice whose corrected estimate is over three quarters of the limit, its plan not written yet | the adopter asks for the status of its story | the slice says to plan it first, with the estimate and the limit |
| AC-4 | a planned slice whose plan was already written with its story | the adopter asks for the status of its story | the slice says to open it, risky or large as it may be |
| AC-5 | a story has just been split into slices | spry says it is done | each new slice is named with the same advice |
| AC-6 | planned slices in the backlog | the adopter asks what to work on next | each one shows the same advice |

## Not in this story

- Stopping anyone: either way works on any slice (F-2/R-6).
- What spry answers when a slice with no plan yet is built or closed: it still says to plan it first.
- A setting for the three quarters.
- The backlog page saved in the project, and the one in the browser: they stay as they are.

## Notes

- Opening a slice plans and builds it in one session. Planning it first stops before any code, for another session to build.
- Where the advice is to open, planning first is still right when another person or a smaller model will build it. spry cannot know that, so it says so once, under the list.
- Risky means what it means for the review of a slice's plan: a slice that says nothing about its risk counts as risky.
- A slice somebody has taken, that is finished, or whose story is still a draft shows no advice.
- A slice that waits for another one names it beside the advice.
- The status of the whole project shows the advice too, unless the plan is too long to show its slices.
- Three quarters is a judgement, not a measurement: nobody has compared the two ways on the same slice.

## Conflict check

- Checked 2026-12-31 against: M-1, F-2, F-3, F-4, CH-269, CH-271, CH-272, B-1, B-2, B-3, glossary, security, constraints, decisions

## Slices

<!-- spry:children -->
| Slice | State | Covers |
|---|---|---|
| [SL-7 spry says whether to open a slice or plan it first](SL-7-spry-says-whether.md) | done · PR #214 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6 |
<!-- /spry:children -->

## Proof

<!-- spry:proof -->
| AC | Proven by |
|---|---|
| AC-1 | test `tests/test_whole.py` — "CH-276/AC-1" |
| AC-2 | test `tests/test_whole.py` — "CH-276/AC-2" |
| AC-3 | test `tests/test_whole.py` — "CH-276/AC-3" |
| AC-4 | test `tests/test_whole.py` — "CH-276/AC-4" |
| AC-5 | test `tests/test_plan.py` — "CH-276/AC-5" · test `tests/test_plan.py` — "CH-276/AC-5" |
| AC-6 | test `tests/test_check.py` — "CH-276/AC-6" |
<!-- /spry:proof -->
