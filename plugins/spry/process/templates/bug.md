---
id: B-<n>
title: <what goes wrong, in plain words>
state: draft
owner: <name>
audience: 4
severity: <blocker | major | minor>
breaks: [<S-n/AC-n, if a criterion no longer holds>]
introduced_by:
blocked_by: []
related: []
---
# B-<n> · <title>

<!-- guide: Reader: anyone who found it, QA, developers. Audience 4/10 — screens and messages, nothing internal. One bug per file. -->

## What happens

## What should happen

<!-- guide: cite the acceptance criterion or feature rule it breaks, if there is one. -->

## What must keep working

<!-- guide: one to three lines, `- K-1 · <behaviour that works today and the fix must not change>`, each one a person can check. The fixing slice pins each with a test named `B-<n>/K-<k>` before it changes the code, as a criterion is cited. Delete the section when the fix can change nothing else. -->

## Steps to reproduce

1. <step>

## Where

<!-- guide: build or version, environment, device or browser, account used. -->

## Impact

<!-- guide: who is affected and how often. -->

## Evidence

<!-- guide: optional. Only a run the agent made and saw fail, that anyone can run again: an explore seed and step, a failing test by path and name, or a command and the output it gave. With it, the bug skips the fresh review before ready. Delete the section when there is none. -->

## Slices

<!-- spry:children -->
<!-- /spry:children -->
