---
id: B-12
title: A slice that changes only tests cannot merge when the code they test has no guard
state: draft
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by:
blocked_by: []
related: [CH-281]
---
# B-12 · A slice that changes only tests cannot merge when the code they test has no guard

## What happens

- A slice changes only tests, and one of them now checks something else. Before the merge, spry asks for a proof that the tests notice as much as before.
- When the code they test holds no guard (no check, limit or refusal), the proof is empty, spry refuses an empty one, and the merge stays blocked.
- A project that has set a coverage command can prove it with `spry.py tidy merge`. A new project has none, so nothing spry names gets it through.

## What should happen

- With nothing to prove, the changed check is shown to the person at the merge, and they accept it or not.

## What must keep working

- K-1 · A slice that changes only tests, over code with a guard, is still asked for the proof.
- K-2 · A test that lost a check is still shown at the merge.

## Steps to reproduce

1. In a project with no coverage command, take code with no guard, such as a function that adds two numbers, and its test.
2. On a slice's branch, change only what the test expects.
3. Run `spry.py falsify suggest SL-1 --whole`, then the run it names. Nothing is drafted, and the run is refused or says falsify is off.
4. Run `spry.py slice merge-check SL-1 --base main`: it still blocks.

## Where

spry 2.0.0, and 0.154.12 before it, with falsify on or off, on every system.

## Impact

A slice that corrects a wrong test of simple code. Rare, but there is no way on that spry names.

## Conflict check

- Checked 2027-01-01 against: F-2, CH-281, B-1 to B-11, glossary, security, constraints, decisions

## Slices

<!-- spry:children -->
_No slices yet._
<!-- /spry:children -->
