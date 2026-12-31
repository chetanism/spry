---
id: B-2
title: Closing a slice of documents only never gets past the gate
state: ready
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by:
blocked_by: []
related: []
issues: [209]
---
# B-2 · Closing a slice of documents only never gets past the gate

## What happens

While a slice that changes only documents is closed, spry says the gate comes next. The gate runs and is green, and spry says again that the
gate comes next, every time.

It happens when the slice's last commit is not on GitHub yet, and no check reads the documents that changed.

## What should happen

- After a green gate, spry goes on to the next step: making the pull request ready.

## What must keep working

- K-1 · A green gate on documents only never stands for code: once the slice changes code, the gate runs every check and test again.
- K-2 · Once the slice changes a document that a check reads, the gate runs that check again.

## Steps to reproduce

1. Build a slice that changes only documents, and close it up to the gate, its last commit not pushed.
2. Run `spry.py gate`. It is green.
3. Run `spry.py next`. It says "the gate" again.

## Where

spry 0.154.6, and earlier releases.

## Impact

An agent that follows `next` to the letter goes round in circles, or stops and asks. Nothing is lost: `spry.py slice publish <slice> ready`
gets past it.

## Evidence

On 0.154.6, in a clone of this repository whose `origin` is a folder, not GitHub:

1. On a new branch, add a blank line to `spry/knowledge/codebase.md` and commit it.
2. `python3 spry/tool/spry.py gate` ends green, with exit code 0.
3. `gate_green_on(project, <HEAD>)` in `spry/tool/spry.py`, which `next` asks before it goes past the gate, gives `False`; it should give
   `True`.

## Conflict check

- Checked 2026-12-30 against: F-2, CH-269, B-1, glossary, security, constraints, decisions

## Slices

<!-- spry:children -->
| Slice | State |
|---|---|
| [SL-6 Closing a slice of documents only never gets past the gate](SL-6-closing-a-slice-of.md) | done · PR #212 |
<!-- /spry:children -->
