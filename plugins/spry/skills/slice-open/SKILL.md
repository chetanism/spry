---
name: slice-open
description: Open a slice: write its work order, open the branch and draft PR, build it, and stop. Use when starting work on a slice.
argument-hint: "[slice ID]"
---

# spry — slice-open

1. **Start, in one call:** `python3 spry/tool/spry.py next $ARGUMENTS --claim --as slice-open`. It claims the
   slice — no ID: the first ready one by `order:`, then the plan order, saying why — and prints the brief, the
   procedure and the first action. A first line starting `!` → stop and do what it says.
2. **Do what it printed** — `slicing.md` → *Plan*, then *Build*, every step, in order; the only copy of the
   rules — then run its `then:` line. `next` checks the action, does the bookkeeping that follows (the work
   order published, the build taken, each step committed) and prints the next. A line starting `!` → do what
   it says first. The person said to open only → stop once the work order is published.
3. **Stop where `next` says every step is committed:** `[Run] /clear`, then `/spry:slice-close SL-<n>`.
   Never close in this session.
