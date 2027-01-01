---
id: B-9
title: Three rare spellings of a case still pass the merge guard
state: ready
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by:
blocked_by: []
related: [B-5, B-8]
---
# B-9 · Three rare spellings of a case still pass the merge guard

## What happens

spry's guards follow a Bash command that holds a `case`. In 0.154.11, three rare spellings are still read wrongly:

- **A line broken with a backslash.** After `case` itself, a merge in one of its arms is not looked at when the `case` is in parentheses. After a pattern
  named `cd` or `done`, the guard on a commit misjudges the folder the commit lands in.
- **A list of words that holds `case`,** as in `[[ $x =~ ^(case|a|b)$ ]]`, is taken for a `case` statement. A merge in parentheses after it is not looked at.
- **A file named `case`,** as in `diff <(ls) case`, is taken for a `case` statement. A merge inside a real `case` in parentheses after it is not looked at.

## What should happen

- A merge is looked at in each of the three.
- A pattern's name never changes the folder a commit is judged in, on a broken line too.

## What must keep working

- K-1 · A merge beside a real `case`, or in one of its arms, is looked at.
- K-2 · After a `cd` in an arm of a `case`, a commit is judged as made here.
- K-3 · A merge after an array that starts with the word `case` is looked at.

## Steps to reproduce

1. On the branch of a slice that is not closed, have Claude run `[[ $x =~ ^(case|a|b)$ ]]; (gh pr merge 5)`, with the slice's own number.
2. The guard says nothing.

## Where

spry 0.154.11, in Bash, on every system. 0.154.9 misses the same merges.

## Impact

Small: nobody was seen to write any of them, and `/spry:merge` makes the same checks itself.

## Evidence

In `plugins/spry/tool/spry.py`, 0.154.11; `\n` is a line end:

- `merge_target` gives `False` for each of these; it should give `5`:
  - `(case\\n $x in a) gh pr merge 5;; esac)`
  - `[[ $x =~ ^(case|a|b)$ ]]; (gh pr merge 5)`
  - `rm -- !(case|a|b) !(case|c|d); (gh pr merge 5)`
  - `(x=(a) case c d e); (gh pr merge 5)`
  - `diff <(ls) case; ls a; (case $x in (a) gh pr merge 5;; esac)`
- `commit_folders`, on what `command_run` gives, with `.` as the folder:
  - `case $x in cd\\n|b) ls;; esac; git commit -m x` gives `[None]`; it should give `['.']`;
  - `for i in 1 2; do git commit -m x; case $x in a|done\\n|b) ls;; esac; cd spry; done` gives `['.']`; it should give `[None]`.

## Conflict check

- Checked 2027-01-01 against: F-2, B-1, B-2, B-3, B-4, B-5, B-6, B-7, B-8 (done; this is what its fix left), glossary, security, constraints, decisions

## Slices

<!-- spry:children -->
| Slice | State |
|---|---|
| [SL-12 Three rare spellings of a case still pass the merge guard](SL-12-three-rare.md) | done · PR #220 |
<!-- /spry:children -->
