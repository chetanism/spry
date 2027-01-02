---
id: F-1
title: The workflow spry adds to GitHub
state: ready
owner: chetanism
audience: 3
blocked_by: []
related: []
---
# F-1 · The workflow spry adds to GitHub

## Summary

- An adopter whose project is on GitHub gets a small automatic job from spry. It checks each pull request, and refreshes the plan's
  progress tables once a day.

## Who uses it

- Adopter

## How it works

1. The adopter sets spry up, and one workflow file is added to their project.
   There are two kinds: light, which checks the plan alone, and full, which runs the project's tests too.
2. Someone opens a pull request, and GitHub shows whether the plan still holds together.
3. Once a day GitHub refreshes the progress tables, and commits them when they changed.
4. Where plan items name GitHub issues, each issue is labelled with how far its work has got.

## Rules

- **R-1** What the workflow commits is shown as made by GitHub's own bot, never by a person.
- **R-2** Each part of the workflow gets only the GitHub access it uses.

## Out of scope

- Changing a workflow the project already has: an update says what to change, and the adopter changes it.

## Conflict check

- Checked 2026-12-30 against: M-1, glossary, security, constraints, decisions
- Scope: M-1 is about new defaults; this is a fault found on the way → M-1's scope now takes such faults

## Stories

<!-- spry:children -->
| Story | State | Progress |
|---|---|---|
| [CH-268 GitHub's own bot makes the daily commit, and a pull request's check only reads](CH-268-daily-commit-and-read-only-check/README.md) | ready | done · 1 of 1 slices · 4 of 4 criteria proven |

| Bug | Severity | State | Progress |
|---|---|---|---|
| [B-11 Where a project runs nothing on GitHub, spry still says GitHub runs its tests](bugs/B-11-where-a-project/README.md) | minor | draft | no slices yet |
<!-- /spry:children -->
