---
id: F-2
title: Building and merging a slice
state: ready
owner: chetanism
audience: 3
blocked_by: []
related: []
---
# F-2 · Building and merging a slice

## Summary

- An adopter has spry build one slice at a time: spry saves each step, opens the pull request, and after a yes merges it and tidies up.

## Who uses it

- Adopter

## How it works

1. The adopter starts a slice, and spry gives it a branch of its own.
2. The slice is built in steps. spry checks each step and commits it.
3. spry publishes the work as a pull request, and it is reviewed.
4. The adopter says yes. spry merges it, brings the folder to the newest main branch and deletes the slice's branch.

## Rules

- **R-1** A slice holds only its own work: a new file that was in the folder before it began is left alone, unless the adopter adds it.
  The plan, under `spry/`, is always published.
- **R-2** spry never leaves something out in silence: it names it, or says where the full list is.
- **R-3** A merge that went through is finished in the same command, in whichever of the project's folders it was started. The other folders are left as they are.
- **R-4** spry sends a command to the background only when it can run the project's checks.
- **R-5** While a slice is built in steps, spry saves its code. It refuses new code saved by hand on that slice's branch; a correction to
  a step already saved goes through. Code saved elsewhere is left alone, unless spry cannot tell where it would go.
- **R-6** For a slice nobody has started, spry says whether to open it or plan it first, and why. It is advice: either works.

## Out of scope

- What a slice's plan and its reviews hold.

## Conflict check

- Checked 2026-12-31 against: M-1, F-1, F-3, F-4, CH-269, CH-276, B-1, B-2, B-3, glossary, security, constraints, decisions

## Stories

<!-- spry:children -->
| Story | State | Progress |
|---|---|---|
| [CH-269 A slice leaves alone what was there before it, and a merge finishes in any of the project's folders](CH-269-a-slice-leaves/README.md) | ready | done · 1 of 1 slices · 6 of 6 criteria proven |
| [CH-276 spry says whether to open a slice or plan it first](CH-276-spry-says-whether/README.md) | ready | done · 1 of 1 slices · 6 of 6 criteria proven |

| Bug | Severity | State | Progress |
|---|---|---|---|
| [B-1 spry refuses a command for words it only mentions, and a commit made in another project](bugs/B-1-the-background-rule/README.md) | minor | ready | done |
| [B-2 Closing a slice of documents only never gets past the gate](bugs/B-2-closing-a-slice-of/README.md) | minor | ready | done |
| [B-3 A green gate --force on documents only does not get next past the gate](bugs/B-3-a-green-gate-force/README.md) | minor | ready | done · absorbed by T-1 |
| [B-4 On Windows, spry's guards and rules can be missing without a word](bugs/B-4-on-windows-spry-s/README.md) | major | ready | done · absorbed by T-1 |
| [B-5 A merge in parentheses passes the merge guard](bugs/B-5-a-merge-in/README.md) | minor | ready | done · absorbed by T-3 |
| [B-6 A commit inside a PowerShell assignment is not judged where it lands](bugs/B-6-a-commit-inside-a/README.md) | minor | ready | done · absorbed by T-3 |
| [B-7 Bugs fixed by a done task stay open while the milestone is a draft](bugs/B-7-bugs-fixed-by-a/README.md) | minor | ready | done · absorbed by T-3 |
| [B-8 The guards take an array that starts with the word case for a case statement](bugs/B-8-the-guards-take-an/README.md) | minor | ready | done |
| [B-9 Three rare spellings of a case still pass the merge guard](bugs/B-9-three-rare/README.md) | minor | ready | done |
| [B-10 A merge after a bare then or do, and a broken line beside source, pass the guards](bugs/B-10-a-merge-after-a/README.md) | minor | ready | no slices yet |
| [B-12 A slice that changes only tests cannot merge when the code they test has no guard](bugs/B-12-a-slice-that/README.md) | minor | draft | no slices yet |
<!-- /spry:children -->
