---
id: CH-271
title: Filter the backlog by owner and type
state: ready
owner: chetanism
audience: 3
blocked_by: [B-1]
related: []
---
# CH-271 · Filter the backlog by owner and type

## Story

- **As** an adopter
- **I want** to narrow the backlog page to one person's work, and to stories, tasks or bugs
- **So that** I find what to pick up without reading everyone's rows

## Acceptance criteria

| AC | Given | When | Then |
|---|---|---|---|
| AC-1 | a backlog with rows of several people | the adopter picks one person as the owner and presses *Apply* | only the rows whose *Owner* or *Who* is that person stay |
| AC-2 | a backlog where some rows have no owner | the adopter picks "No owner" and presses *Apply* | only the rows whose *Owner* or *Who* is empty stay |
| AC-3 | a backlog with stories, tasks, bugs and slices of each | the adopter unticks a type and presses *Apply* | rows of that type go, and so do the slices that build one |
| AC-4 | a backlog with more than one milestone | the adopter picks milestones, an owner and types, and presses *Apply* | only rows that match all three stay |
| AC-5 | a row that waits on work hidden by the owner or the type | the adopter looks at that row | it still names the work it waits on (F-3/R-3) |
| AC-6 | a filtered backlog whose link the adopter kept | they open the link again | the same choices are shown as picked, and applied (F-3/R-2) |

## Not in this story

- Picking two or more people at once.
- The same filters on the Done, Coverage and QA pages.

## Notes

- A planned slice has no owner until someone builds it. The page then shows the owner of the story, task or bug it builds, marked as such: "Asha (story)".
  That name counts for AC-1 and AC-2.
- For a slice in progress, the name that counts is the one in its *Who* column: who is working on it, or who planned it when nobody builds it yet.
- Where the project lists its team, a person's name and their GitHub login count as one person. Without a team list, two spellings are two people, unless only the capitals differ.
- A row shown with a login stays when that person is picked by name.
- A feature, epic or milestone that still needs planning has a type box of its own, shown when the backlog has such a row.
- A link kept before this release goes on showing the rows it showed.
- With one milestone the page had no filter at all. It now has the owner and the type.

## Conflict check

- Checked 2026-12-30 against: F-3, M-1, F-1, F-2, CH-268, CH-269, B-1, glossary, security, constraints, decisions
- Dependency: B-1 is being built, and stories are released one at a time → added to blocked_by

## Slices

<!-- spry:children -->
| Slice | State | Covers |
|---|---|---|
| [SL-4 Filter the backlog by owner and type](SL-4-filter-the-backlog.md) | done · PR #210 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6 |
<!-- /spry:children -->

## Proof

<!-- spry:proof -->
| AC | Proven by |
|---|---|
| AC-1 | test `tests/test_check.py` — "CH-271/AC-1: by name or login, whatever the capitals; a planned slice nobody owns is its parent's." · test `tests/test_serve.py` — "CH-271/AC-1, CH-271/AC-2: someone known by *Who* alone is offered, and "No owner" when a row has nobody." |
| AC-2 | test `tests/test_check.py` — "CH-271/AC-2: a slice of a bug nobody owns, and one in progress whose *Who* is empty — though its task has an owner." · test `tests/test_serve.py` — "CH-271/AC-1, CH-271/AC-2: someone known by *Who* alone is offered, and "No owner" when a row has nobody." |
| AC-3 | test `tests/test_check.py` — "CH-271/AC-3: a slice's type is what it builds." |
| AC-4 | test `tests/test_check.py` — "CH-271/AC-4: a row stays only when it matches all three." |
| AC-5 | test `tests/test_check.py` — "CH-271/AC-5: hidden by the owner or by the type, the blocker keeps its name and where it stands." |
| AC-6 | test `tests/test_serve.py` — "CH-271/AC-6: the choices in a link are shown as picked, and applied." |
<!-- /spry:proof -->
