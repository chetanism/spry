---
name: slice-plan
description: Plan a slice and stop: work order, design review, branch and draft PR, no code. Use to plan and build in separate sessions.
argument-hint: "[slice ID]"
---

# spry — slice-plan

1. **Start, in one call:** `python3 spry/tool/spry.py next $ARGUMENTS --claim --as slice-plan`. It claims the
   slice — no ID: the first ready one by `order:`, then the plan order, saying why — and prints the brief, the
   procedure and the first action. A first line starting `!` → stop and do what it says.
2. **Do what it printed** — `slicing.md` → *Plan*, every step, in order; the only copy of the rules — then run
   its `then:` line. `next` checks the action, does the bookkeeping that follows (the work order committed and
   pushed, a draft PR) and prints the next. A line starting `!` → do what it says first.
3. **Write no code.** Stop where `next` says: `[Run] /clear`, then `/spry:slice-build SL-<n>`.
