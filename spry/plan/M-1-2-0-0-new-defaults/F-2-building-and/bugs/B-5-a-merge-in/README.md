---
id: B-5
title: A merge in parentheses passes the merge guard
state: draft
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

spry's guard on a merge does not look at a merge written in parentheses, or kept in a name with `$(…)`. This is so in Bash and in PowerShell.

## What should happen

- The guard looks at a merge in parentheses as at any other.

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

## Conflict check

- Checked 2026-12-31 against: F-2, B-1, B-2, B-3, B-4 (PowerShell beside Bash; this one is in both), glossary, security, constraints

## Slices

<!-- spry:children -->
<!-- /spry:children -->
