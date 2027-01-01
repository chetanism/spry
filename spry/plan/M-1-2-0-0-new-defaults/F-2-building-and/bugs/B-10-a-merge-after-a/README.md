---
id: B-10
title: A merge after a bare then or do, and a broken line beside source, pass the guards
state: ready
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by:
blocked_by: []
related: [B-5, B-9]
---
# B-10 · A merge after a bare then or do, and a broken line beside source, pass the guards

## What happens

spry's guards read a Bash command before it runs. In 0.154.12 they still miss these, as 0.154.11 does:

- **A merge after a `then` or a `do` with no `;` before it,** as in `if (true) then gh pr merge 5; fi`. Bash allows this after `)`. zsh allows it after `]]` too; the Bash 3.2 that comes with macOS does not.
- **A line broken with a backslash, when the command also holds `source`, `bash` or the like.** A commit or a full gate on such a line is not seen.
  A `gate --fast` on one is refused by mistake.
- **A merge beside a few rarer forms:** a `case` in a function written `function f { … }`, and a variable named `case` in `((…))`.

## What should happen

- A merge is looked at in each of them.
- A broken line is read as the one line Bash makes of it, whatever else the command holds.

## What must keep working

- K-1 · A merge after `; then` or `; do` is looked at.
- K-2 · A commit beside `source`, on one line, is seen.
- K-3 · A `gate --fast` beside `source`, on one line, runs at once.

## Steps to reproduce

1. On the branch of a slice that is not closed, have Claude run `if (true) then gh pr merge 5; fi`, with the slice's own number.
2. The guard says nothing.

## Where

spry 0.154.12 and 0.154.11, in Bash, on every system.

## Impact

Small: nobody was seen to write any of them, and `/spry:merge` makes the same checks itself.

## Evidence

In `plugins/spry/tool/spry.py`, 0.154.12; `\n` is a line end:

- `merge_target` gives `False` for each of these; it should give `5`:
  - `if (true) then gh pr merge 5; fi`
  - `if [[ a ]] then gh pr merge 5; fi`
  - `while (true) do gh pr merge 5; done`
  - `for ((i=0;i<1;i++)) do gh pr merge 5; done`
  - `(function f { case $x in a) gh pr merge 5;; esac; }; f)`
  - `((case = 1)); (gh pr merge 5)`
- `commit_folders`, on what `command_run` gives for `source a; git \\ncommit -m x`, gives `[]`; on one line it gives `[None]`.
- `long_check`, on what `command_run` gives:
  - `source a; python3 spry/tool/spry.py \\n gate --full` gives `None`; it should name the gate;
  - `source a; python3 spry/tool/spry.py gate \\n --fast` names the gate; it should give `None`.

## Conflict check

- Checked 2027-01-01 against: F-2, B-1 to B-9 (all done; this is what the fix of B-9 left), SL-12 (closed; its *Choices taken* leaves the second form), glossary, security, constraints, decisions

## Slices

<!-- spry:children -->
_No slices yet._
<!-- /spry:children -->
