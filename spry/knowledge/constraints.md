---
title: Constraints
summary: What spry must run on and what it may not depend on.
audience: 6
---
# Constraints

## Rules

- **CON-1** The tool uses the Python standard library only, and runs on Python 3.10.
- **CON-2** The tool ships as one file.
- **CON-3** The tool works on Linux, macOS and Windows.

## Why

- An adopter runs the tool with nothing to install, in CI too.

## How it is checked

- CON-1, CON-3 — CI runs the tests on Python 3.10, on Linux and Windows; macOS is checked by hand.
- CON-2 — `python3 src/build.py --check`.
