---
id: B-1
title: The background rule reads the text of a command, not only what it runs
state: draft
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by:
blocked_by: []
related: []
---
# B-1 · The background rule reads the text of a command, not only what it runs

## What happens

The agent writes a file from the command line, and the file's text mentions a long spry command. spry refuses to run it, and says to run it
in the background, though nothing in it runs a check.

## What should happen

spry sends only the commands that can take minutes to the background (F-2/R-4). Text that is only written to a file runs at once.

## What must keep working

- K-1 · A command that does run the full gate, or saves a step, is still sent to the background, also when it comes after another command.

## Steps to reproduce

1. Have the agent write a file from the command line with the text `python3 spry/tool/spry.py gate --full` in it.

## Where

spry 0.154.3, and earlier releases with the `long_checks` hook on.

## Impact

The agent loses a turn and writes the file another way. Nothing is lost.

## Evidence

`long_check("cat > notes.md <<'X'\nThen run python3 spry/tool/spry.py gate --full\nX")` in `src/spry/hooks.py` gives `gate --full`; it should
give nothing.

## Slices

<!-- spry:children -->
<!-- /spry:children -->
