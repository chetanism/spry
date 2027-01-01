---
name: slice-close
description: Close a slice: close summary, review, falsify where it is on, gate, PR ready. Use when a slice's code is finished.
argument-hint: "[slice ID]"
---

# spry — slice-close

1. **Start, in one call:** `python3 spry/tool/spry.py next $ARGUMENTS --as slice-close` — no ID: the open slice
   on this branch. It prints the slice, what the branch changed, whether a rebase is due, the procedure and the
   first action. A first line starting `!` → stop and do what it says.
2. **Do what it printed** — `slicing.md` → *Close*, every step, in order; the only copy of the rules — then run
   its `then:` line. `next` checks the action, does the bookkeeping that follows (the close taken, the notes
   published, the fixups folded, the PR made ready) and prints the next. A line starting `!` → do what it says.
3. **Never merge** here — only `/spry:merge` merges; on the review's answer *a* (or *a* taken under
   `merge.ask: "full"`, which *Close* step 5 allows), the close ends by running it.
