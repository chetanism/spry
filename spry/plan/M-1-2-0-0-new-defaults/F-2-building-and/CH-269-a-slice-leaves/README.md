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
| Slice | State | Covers |
|---|---|---|
| [SL-2 A slice leaves alone what was there before it, and a merge finishes in any worktree](SL-2-a-slice-leaves.md) | done · PR #207 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6 |
<!-- /spry:children -->

## Proof

<!-- spry:proof -->
| AC | Proven by |
|---|---|
| AC-1 | test `tests/test_slice.py` — "CH-269/AC-1: `publish` goes on past a file untracked before the claim, leaves it out and names it." |
| AC-2 | test `tests/test_next.py` — "CH-269/AC-2: from the claim to the documents committed after the review, `next` leaves it out and names it." · test `tests/test_plan.py` — "CH-269/AC-2: a claim pushed as a branch, and a stale one taken; not with `--no-switch`." · test `tests/test_quick.py` — "CH-269/AC-2: the fix of a red suite, left uncommitted, is committed without a file a slice's claim wrote down." · test `tests/test_slice.py` — "CH-269/AC-2: a file untracked before the claim is not in the step's commit, and is named; so with a" · test `tests/test_slice.py` — "CH-269/AC-2: a file git ignored before the claim is left out and named once `.gitignore` lets it through." · test `tests/test_slice.py` — "CH-269/AC-2: after `--no-switch`, or in another worktree or clone, a file older than this checkout's first" · test `tests/test_slice.py` — "CH-269/AC-2: `take` in a second clone writes down what was untracked there, once." |
| AC-3 | test `tests/test_slice.py` — "CH-269/AC-3: `git add` of a file left out brings it into the step's commit." |
| AC-4 | test `tests/test_slice.py` — "CH-269/AC-4: a new file made after the claim is committed, and nothing is said of it; the same with no" · test `tests/test_slice.py` — "CH-269/AC-4: a new file beside an ignored one there before the claim is committed." |
| AC-5 | test `tests/test_hooks.py` — "CH-269/AC-5: `next` runs at once on the main branch, and on a slice's with nothing of its own to commit." |
| AC-6 | test `tests/test_merge.py` — "CH-269/AC-6: this tree ends on the newest main branch's files, and the next slice starts from them." · test `tests/test_merge.py` — "CH-269/AC-6: with a `worktrees` block too, a worktree with no home branch ends at the main branch's head." · test `tests/test_merge.py` — "CH-269/AC-6: the worktree goes to its home branch, and the merge says where the main branch is." · test `tests/test_merge.py` — "CH-269/AC-6: the main branch another worktree holds has a commit of its own and lacks the merged one: the next" |
<!-- /spry:proof -->
