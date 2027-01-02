---
id: B-11
title: Where a project runs nothing on GitHub, spry still says GitHub runs its tests
state: draft
owner: chetanism
audience: 4
severity: minor
breaks: []
introduced_by:
blocked_by: []
related: [CH-281]
---
# B-11 · Where a project runs nothing on GitHub, spry still says GitHub runs its tests

## What happens

- An app begun with `/spry:new` runs nothing on GitHub, and setting spry up can choose that too. The pages its agents read still say GitHub runs every test,
  and that it refreshes the plan's progress tables.
- So nobody runs every test, or refreshes the tables, and nobody is told.

## What should happen

- The pages say what the project really has: with nothing on GitHub, who runs every test and refreshes the tables.

## What must keep working

- K-1 · A project whose tests run on GitHub is still told that GitHub runs them all.

## Steps to reproduce

1. Begin an app with `/spry:new`, and keep what it offers: nothing on GitHub.
2. Open the project's `AGENTS.md`. *Commands* says: "Never run the full suite; CI does".

## Where

spry 0.154.12 and 2.0.0, in `templates/agents.md` and `setup.md` §4, on every system.

## Impact

Every project with `ci.mode: off`. Small: the tests a change affects still run before each merge.

## Conflict check

- Checked 2027-01-01 against: F-1, CH-268, CH-281, B-10, glossary, security, constraints, decisions

## Slices

<!-- spry:children -->
_No slices yet._
<!-- /spry:children -->
