---
name: slice
description: Split a ready story, task or bug into planned slices, each covering named acceptance criteria. Use when a story is ready to be built.
argument-hint: "<story, task or bug ID>"
---

# spry — slice

- **Procedure:** `spry/process/slicing.md` → *What a slice is* and *Split* — print only those:
  `python3 spry/tool/spry.py kit proc slicing "What a slice" Split`. Read `chat.md` beside it.
- **`slices.story.whole` on?** Read `python3 spry/tool/spry.py kit proc whole "When to split" Plan` first: one
  slice, as its *Plan* says, unless a reason there holds.
- **Parent:** `$ARGUMENTS`; without one, list ready stories, tasks and bugs that have no slices yet
  (`python3 spry/tool/spry.py status`) and ask.
- Every criterion of a story must be covered by its slices between them; say which slice covers each.
- A slice that needs an earlier one names it in `blocked_by`; one that merely comes after it does not.
- Plan the story as steps, each with its files' rough sizes and a ripple line for anything removed or
  renamed; pack them into the fewest slices within `slices.steps` by the estimate times the
  multiplier `spry.py slice brief <ID>` prints. Each slice's file gets `estimate_lines` (the uncorrected
  sum), its `### Steps` headings and `Covers:` lines.
- Creates `planned` slices only, all in one `spry.py plan new slice` with a `--title` each — no branch,
  no code. End with `python3 spry/tool/spry.py status <ID>`: each new slice with the skill it names,
  `/spry:slice-open` or `/spry:slice-plan`, and why.
