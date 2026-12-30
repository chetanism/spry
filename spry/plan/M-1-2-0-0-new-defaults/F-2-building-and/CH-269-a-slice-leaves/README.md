---
id: CH-269
title: A slice leaves alone what was there before it, and a merge finishes in any of the project's folders
state: ready
owner: chetanism
audience: 3
blocked_by: []
related: []
---
# CH-269 · A slice leaves alone what was there before it, and a merge finishes in any of the project's folders

## Story

- **As** an adopter
- **I want** spry to leave my own loose files out of a slice, and to finish a merge wherever I started it
- **So that** nothing of mine is published by accident, and I never have to finish spry's work by hand

## Acceptance criteria

| AC | Given | When | Then |
|---|---|---|---|
| AC-1 | a new file that git does not track, there before the slice was claimed | spry publishes the slice | the pull request does not hold the file, and spry names it as left out (F-2/R-1, F-2/R-2) |
| AC-2 | the same file | spry commits a step | the commit does not hold the file, and spry names it as left out (F-2/R-1, F-2/R-2) |
| AC-3 | the same file, which the adopter then adds with `git add` | spry commits a step | the commit holds the file (F-2/R-1) |
| AC-4 | a new file made after the slice was claimed | spry commits a step | the commit holds the file, as today |
| AC-5 | no code of the slice's own waiting to be committed | the agent asks spry what comes next | it runs at once, and is not sent to the background (F-2/R-4) |
| AC-6 | the main branch checked out in another folder of the project | the adopter says yes to a merge | spry finishes the merge without help: this folder holds the newest main branch's files, and spry says which folder has the main branch (F-2/R-3) |

## Not in this story

- A slice claimed before this release: it keeps today's behaviour until it is merged.
- A change made before the claim to a file git already tracks.
- Checks that run without the files left out: they run with them there, and spry says so.

## Notes

- AC-2 is the serious one: until now a step's commit took every new file in the folder, so a private note left there reached the pull request.

## Conflict check

- Checked 2026-12-30 against: M-1, F-2, F-1, CH-268, glossary, security, constraints, decisions

## Slices

<!-- spry:children -->
<!-- /spry:children -->

## Proof

<!-- spry:proof -->
<!-- /spry:proof -->
