---
name: slice-build
description: Build a slice whose work order is published, to the plan, then commit and stop. Use after /spry:slice-plan.
argument-hint: "[slice ID]"
---

# spry — slice-build

1. **Start, in one call:** `python3 spry/tool/spry.py next $ARGUMENTS --as slice-build` — no ID: the open slice
   on this branch, else the first *In progress* row that *needs a builder*. It prints the work order, the
   criteria in words, the procedure and the first step. A first line starting `!` → stop and do what it says.
2. **Do what it printed** — `slicing.md` → *Build* and *While building*, every step, in order; the only copy of
   the rules — then run its `then:` line. `next` takes the build, commits each step through the fast checks and
   prints the next. A line starting `!` → do what it says first.
3. **Stop where `next` says every step is committed,** nothing pushed: `[Run] /clear`, then
   `/spry:slice-close SL-<n>`. Never close here.
