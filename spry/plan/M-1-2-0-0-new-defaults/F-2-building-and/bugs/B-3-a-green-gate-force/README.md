---
id: B-3
title: A green gate --force on documents only does not get next past the gate
state: ready
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by:
blocked_by: []
related: [B-2]
---
# B-3 · A green gate --force on documents only does not get next past the gate

## What happens

On a slice that changes only documents, a forced gate runs every check and test and is green. spry then says again that the gate comes next.

## What should happen

- After a green forced gate, spry goes on to the next step, as it does after a green gate that was not forced.

## What must keep working

- K-1 · Forcing the gate runs every check and test again, whatever passed before.
- K-2 · A green forced gate on documents only never stands for code: once the slice changes code, the gate runs every check and test again.

## Steps to reproduce

1. Build a slice that changes only documents, and close it up to the gate, its last commit not pushed.
2. Run `spry.py gate --force`. It is green.
3. Run `spry.py next`. It says "the gate" again.

## Where

spry 0.154.7, and earlier releases.

## Impact

Whoever forces the gate on such a slice runs it once more. Nothing is lost: one plain `spry.py gate` gets past it.

## Evidence

In `tests/test_reuse.py`, a test made of three lines, on 0.154.7: `self.documents_green()`, then `self.gate(force=True)`, which is green, then
`self.green_on_head()`. It gives `False`; it should give `True`. That is what `next` asks before it goes past the gate.

## Conflict check

- Checked 2026-12-30 against: F-2, B-1, B-2 Closing a slice of documents only never gets past the gate (the gate not forced; this one is the
  forced gate), glossary, security, constraints, decisions

## Slices

<!-- spry:children -->
_No slices yet._
<!-- /spry:children -->
