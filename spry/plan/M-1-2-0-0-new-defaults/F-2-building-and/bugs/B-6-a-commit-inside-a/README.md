---
id: B-6
title: A commit inside a PowerShell assignment is not judged where it lands
state: ready
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by: SL-8
blocked_by: []
related: [B-4, B-5]
---
# B-6 · A commit inside a PowerShell assignment is not judged where it lands

## What happens

In PowerShell, spry's guard on a commit drops two rare ways to write an assignment before it reads the command:

- `$a[$(git commit -m x)] = 1`: the commit is not seen.
- `$a, $env:GIT_DIR = 1, 'p/.git'; git commit -m x`, after a `cd` to another folder: the commit is judged in that folder.

## What should happen

- The guard sees the first commit, and judges the second as made here, since `GIT_DIR` says where it lands.

## What must keep working

- K-1 · `[string]$o = gh pr merge 5`, `$a, $b = gh pr merge 5` and `$a[$i] = gh pr merge 5` are looked at by the merge guard.

## Steps to reproduce

1. On the branch of a slice built in steps, with a code change staged, have Claude run the first line above with the PowerShell tool.
2. The guard says nothing.
3. Have Claude run the second line, after a `cd` to a folder of another repository, with `GIT_DIR` naming this one's `.git`.
4. The guard says nothing.

## Where

spry 0.154.8, in PowerShell.

## Impact

Small: nobody was seen to write a commit this way.

## Evidence

`hook_command` in `plugins/spry/tool/spry.py`, given `tool_name` `PowerShell` and each command (0.154.9):

- `$a[$(git commit -m x)] = 1` gives `1`: the commit is gone.
- `cd p; $a, $env:GIT_DIR = 1, 'p/.git'; git commit -m x` gives `cd p; 1, 'p/.git'; git commit -m x`: `GIT_DIR` is gone.

Not proved (2026-12-31): that Claude Code starts the hook, by `PowerShell(git commit *)`, for a commit inside an index. No PowerShell was at hand.

## Conflict check

- Checked 2026-12-31 against: F-2, B-1, B-2, B-3, B-4, B-5 (a merge in parentheses, in both shells; this one is a commit), glossary, security, constraints

## Slices

<!-- spry:children -->
_No slices yet._
<!-- /spry:children -->
