---
id: F-4
title: Seeing where a session stands
state: ready
owner: chetanism
audience: 3
blocked_by: []
related: []
---
# F-4 · Seeing where a session stands

## Summary

- An adopter glances at the bottom of Claude Code and sees where they are, how full the session is, and how far a long run has got.

## Who uses it

- Adopter

## How it works

1. The adopter turns the status line on, once for each copy of the project on their computer. Setting spry up offers it.
2. The first line says which folder and branch the session is in, which model answers, and how much context the session carries.
3. While a build or the project's checks run, a line under it says what runs, how far it has got and about how long is left.
4. When the session carries too much, the adopter sees it in colour, and starts a fresh one.

## Rules

- **R-1** The status line is each person's own choice: spry offers it, and never turns it on unasked.
- **R-2** A status line the adopter already had is kept, and takes the place of spry's first line. What runs is still shown under it.
- **R-3** The status line only shows. It changes nothing, and a fault in it never stops the session.

## Out of scope

- How far the plan has got: the status page and the pages in the browser show that.

## Conflict check

- Checked 2026-12-30 against: M-1, F-1, F-2, F-3, glossary, security, constraints, decisions

## Stories

<!-- spry:children -->
| Story | State | Progress |
|---|---|---|
| [CH-272 The status line shows the folder, branch, model and context used](CH-272-the-status-line/README.md) | ready | done · 1 of 1 slices · 6 of 6 criteria proven |
<!-- /spry:children -->
