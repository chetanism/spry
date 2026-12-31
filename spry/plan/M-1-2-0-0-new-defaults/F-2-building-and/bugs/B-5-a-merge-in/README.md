---
id: B-5
title: A merge in parentheses passes the merge guard
state: ready
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by:
blocked_by: []
related: [B-4]
---
# B-5 · A merge in parentheses passes the merge guard

## What happens

spry's guard on a merge looks only at a merge that starts a command. It does not look at one written:

- in Bash and in PowerShell: in parentheses, or in `$(…)`, also inside double quotes;
- in Bash: in backticks, in `{ … }`, in an `if`, after `!`, or after a setting such as `GH_TOKEN=x`.

## What should happen

- In Bash and in PowerShell, the guard looks at a merge in parentheses or in `$(…)`, also inside double quotes, as at any other.
- In Bash, it does so too for a merge in backticks, in `{ … }`, in `if … then`, after `!`, and after a leading `NAME=value`.

## What must keep working

- K-1 · A command that only writes or searches for the words, such as `echo '(gh pr merge 5)'`, goes through.

## Steps to reproduce

1. On the branch of a slice that is not closed, have Claude run `(gh pr merge 5)`, with the slice's own number.
2. The guard says nothing.

## Where

spry 0.154.8 and earlier, on every system.

## Impact

Small: `/spry:merge` never writes a merge this way, and makes the same checks itself.

## Evidence

`merge_target("(gh pr merge 5)")` and `merge_target("o=$(gh pr merge 5)")`, in `plugins/spry/tool/spry.py`, give `False`; each should give `5`.
These give `False` too, on 0.154.9, and should give `5`: `{ gh pr merge 5; }`, `if true; then gh pr merge 5; fi`, `! gh pr merge 5`,
`GH_TOKEN=x gh pr merge 5`, `echo "$(gh pr merge 5)"` and the merge in backticks.

Whether Claude Code starts the hook at all, checked by hand on 2.1.358, 2026-12-31: a hook with `"if": "Bash(echo gh pr merge *)"` started for every
Bash form above, each with `echo` before `gh`, and not for `ls -a`. The rule in `hooks.json` needs no change. The rule for PowerShell is not proved:
no PowerShell was at hand.

## Conflict check

- Checked 2026-12-31 against: F-2, B-1, B-2, B-3, B-4 (PowerShell beside Bash; this one is in both), glossary, security, constraints

## Slices

<!-- spry:children -->
_No slices yet._
<!-- /spry:children -->
