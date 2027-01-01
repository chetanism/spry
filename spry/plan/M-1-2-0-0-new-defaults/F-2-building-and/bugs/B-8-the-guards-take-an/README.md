---
id: B-8
title: The guards take an array that starts with the word case for a case statement
state: ready
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by: SL-10
blocked_by: []
related: [B-5, B-6]
---
# B-8 · The guards take an array that starts with the word case for a case statement

## What happens

Since 0.154.10, spry's guards follow a Bash command that holds a `case`. In two rare spellings they read it wrongly:

- An array whose first word, or first word on a line, is `case`, such as `x=(case do done)`, is taken for a `case` statement, and the whole command cannot
  be followed. A merge in parentheses or in an `if` after it is not looked at, and a long check that the command only mentions is refused.
- In a real `case`, a pattern named `done` or `cd` that is not the last of its line, as in `a|done|b)`, is taken for the shell's own word. The guard on a
  commit then misjudges the folder the commit lands in.

## What should happen

- The words of an array are never read as a command: a merge after it is looked at, and a check that is only mentioned goes through.
- A pattern's name never changes the folder a commit is judged in.

## What must keep working

- K-1 · A merge beside a real `case`, or in one of its arms, is looked at.
- K-2 · After a `cd` in an arm of a `case`, a commit is judged as made here.

## Steps to reproduce

1. On the branch of a slice that is not closed, have Claude run `x=(case do done); (gh pr merge 5)`, with the slice's own number.
2. The guard says nothing.

## Where

spry 0.154.10, in Bash, on every system.

## Impact

Small: nobody was seen to write either, and `/spry:merge` makes the same checks itself.

## Evidence

In `plugins/spry/tool/spry.py`, 0.154.10:

- `merge_target("x=(case do done); (gh pr merge 5)")` gives `False`; it should give `5`.
- `x=(case do done); echo 'python3 spry/tool/spry.py gate --full'`: `command_run` cannot read it, and `long_check` finds `gate --full` in it.
- `commit_folders`, on what `command_run` gives, with `.` as the folder:
  - `for i in 1 2; do git commit -m x; case $x in a|done|b) ls;; esac; cd spry; done` gives `['.']`; it should give `[None]`, since the second turn commits in `spry`;
  - `case $x in (cd | a) ls;; esac; git commit -m x` gives `[None]`; it should give `['.']`.

## Conflict check

- Checked 2026-12-31 against: F-2, B-1, B-2, B-3, B-4, B-5 (a merge in parentheses; done, this one is what its fix left), B-6, B-7, glossary, security, constraints

## Slices

<!-- spry:children -->
| Slice | State |
|---|---|
| [SL-11 The guards take an array that starts with the word case for a case statement](SL-11-the-guards-take-an.md) | done · PR #218 |
<!-- /spry:children -->
