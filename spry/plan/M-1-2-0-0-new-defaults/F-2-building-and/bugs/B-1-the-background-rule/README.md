---
id: B-1
title: spry refuses a command for words it only mentions, and a commit made in another project
state: ready
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by:
blocked_by: []
related: []
---
# B-1 · spry refuses a command for words it only mentions, and a commit made in another project

## What happens

While a slice is built, spry stops some of the agent's commands before they run. It stops two kinds it should let through:

- The agent writes a file or a commit message whose text mentions a long spry command, or a commit. spry refuses it, though it runs no check
  and makes no commit.
- The agent commits in another project's folder. spry refuses it, as if it were code of the slice being built.

## What should happen

- spry judges a command by what it runs (F-2/R-4). Quoted text that is only written, searched for or printed runs at once.
- spry refuses a commit only when it puts new code on the branch of a slice built in steps, or when spry cannot tell where it would go
  (F-2/R-5). A commit in another project is left alone.

## What must keep working

- K-1 · A command that does run the full gate, or saves a step, is still sent to the background, also when it comes after another command or
  inside one.
- K-2 · A commit of new code made by hand on the slice's own branch is still refused, also when the command first moves to a folder inside the
  project.

## Steps to reproduce

1. Have the agent write a file from the command line with the text `python3 spry/tool/spry.py gate --full` in it.
2. On the branch of a slice built in steps, with new code in the folder, have the agent run `cd <another project> && git commit -m x`.

## Where

spry 0.154.3, and earlier releases, with the `long_checks` and `step_commit` hooks on.

## Impact

The agent loses a turn and finds another way. Nothing is lost. It happened while the last release was built, and again while this was planned.

## Evidence

On 0.154.3, in `src/spry/hooks.py`:

- `long_check("cat > notes.md <<'X'\nThen run python3 spry/tool/spry.py gate --full\nX")` gives `gate --full`; it should give nothing.
- `agent-hook step_commit`, on the branch and with the staged code of `test_the_hook_sends_a_code_commit_to_the_tool` (`tests/test_slice.py`),
  denies `git -C <another repository> commit -m x`; it should say nothing.

## Slices

<!-- spry:children -->
| Slice | State |
|---|---|
| [SL-3 A command is judged by what it runs, and a commit by the branch it lands on](SL-3-a-command-is-judged.md) | done · PR #208 |
<!-- /spry:children -->
