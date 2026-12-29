---
title: Security
summary: What must never reach a public repository, and what the tool may not do unasked.
audience: 6
---
# Security

## Rules

- **SEC-1** The repository is public: no private word of an adopter or a pilot goes into it.
- **SEC-2** The tool never deletes or overwrites a file it did not write.

## Why

- What is committed to a public repository stays readable for good.

## How it is checked

- SEC-1 — review; `spry.py kit scrub <file>` names private words it knows.
- SEC-2 — tests of `kit remove`, `kit vendor` and `trial`.
