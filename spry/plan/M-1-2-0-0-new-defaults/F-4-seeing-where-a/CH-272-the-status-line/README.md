---
id: CH-272
title: The status line shows the folder, branch, model and context used
state: ready
owner: chetanism
audience: 3
blocked_by: [CH-271]
related: []
---
# CH-272 · The status line shows the folder, branch, model and context used

## Story

- **As** an adopter
- **I want** the status line to show the folder, the branch, the model and the context used
- **So that** I know which session I am in, and when to start a fresh one

## Acceptance criteria

| AC | Given | When | Then |
|---|---|---|---|
| AC-1 | spry's status line is on, and the adopter had none of their own | they work in a session | a line shows the folder, the branch, the model, and the context used out of the project's limit |
| AC-2 | the project's checks or a build are running | the adopter looks at the status line | the run's line is under the session's line |
| AC-3 | a session carrying at least 80% of the limit | the adopter looks at the context figure | it is yellow |
| AC-4 | a session carrying more than the limit | the adopter looks at the context figure | it is red |
| AC-5 | the adopter had a status line of their own when they turned spry's on | they work in a session | theirs shows and spry's session line does not; while something runs, its line is under theirs |
| AC-6 | spry's status line was on before the update, and the adopter had none of their own | the adopter updates spry | the session line shows, with no setting changed |

## Not in this story

- The slice's state and its pull request in the line: the branch already names the slice.
- Turning the line on during setup without asking (F-4/R-1).

## Notes

- Example: `spry1 · sl-4-filter-the-backlog · Opus 5.6 · 84k of 300k`.
- The limit is the one past which spry asks for a fresh session. Where a project turned that off, the figure stands alone, with no colour: `84k`.
- Before the first answer of a session there is no figure yet, and the line leaves it out.
- With no branch checked out, the line shows the short commit instead.

## Conflict check

- Checked 2026-12-30 against: F-4, M-1, F-1, F-2, F-3, CH-271, glossary, security, constraints, decisions
- Dependency: stories are released one at a time, and CH-271 comes first → added to blocked_by

## Slices

<!-- spry:children -->
<!-- /spry:children -->

## Proof

<!-- spry:proof -->
<!-- /spry:proof -->
