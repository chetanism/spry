---
id: CH-281
title: A new project starts with the lighter way of working
state: ready
owner: chetanism
audience: 3
blocked_by: []
related: []
---
# CH-281 · A new project starts with the lighter way of working

## Story

- **As** an adopter
- **I want** a project I set up now to start with the lighter way of working
- **So that** I get its lower cost without knowing there is anything to turn on

## Acceptance criteria

| AC | Given | When | Then |
|---|---|---|---|
| AC-1 | a project just set up, with or without code already, or started from an idea | the adopter plans their first story, or asks for the slices of one the idea already gave them | they get one slice that holds the whole story, ready to build (F-5/R-1) |
| AC-2 | such a project, and a slice that puts nothing at risk | the slice is planned, built and closed | it gets one review at its close, no review of its plan alone, and no test of the tests themselves |
| AC-3 | such a project, and a slice that puts something at risk | the slice is planned, built and closed | its plan is reviewed before any code, and a second reviewer tries to break it at its close |
| AC-4 | a setup about to end | spry sums it up | it says in a few plain lines what this project really starts with, how to change each part, and how to get a pull request for every change, and asks nothing about it (F-5/R-3, F-5/R-5) |
| AC-5 | a project that already runs spry | the adopter updates it | the project works as it did before (F-5/R-2) |
| AC-6 | a setup begun before 2.0.0 | the adopter finishes it with 2.0.0 | the project keeps what it began with (F-5/R-5) |
| AC-7 | a project that already runs spry | the adopter updates it | one line says that new projects start differently, that this one keeps its way, and how to switch (F-5/R-3) |

## Not in this story

- Moving a project that already runs spry, a pilot included.
- A trial with `/spry:try`: it stays as it is.
- Taking away the stricter way of working, or any setting.

## Notes

- This story is the 2.0.0 release. spry's site says what a new project starts with once it is out.
- Setup no longer asks how many steps one slice holds: the answer matters only for a story that must be split.
- An app that `/spry:build` builds is no exception: a slice that puts something at risk keeps both its extra reviews (AC-3).

## Conflict check

- Checked 2027-01-01 against: M-1, F-1, F-2, F-3, F-4, F-5, CH-268, CH-269, CH-271, CH-272, CH-276, B-1, B-10, glossary, security, constraints, decisions

## Slices

<!-- spry:children -->
| Slice | State | Covers |
|---|---|---|
| [SL-13 A new project starts with the lighter way of working](SL-13-a-new-project.md) | planned | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7 |
<!-- /spry:children -->

## Proof

<!-- spry:proof -->
| AC | Proven by |
|---|---|
| AC-1 | not yet |
| AC-2 | not yet |
| AC-3 | not yet |
| AC-4 | not yet |
| AC-5 | not yet |
| AC-6 | not yet |
| AC-7 | not yet |
<!-- /spry:proof -->
