---
title: One slice for a whole story
summary: How a story, task or bug is planned, built and closed as one slice — read only where `slices.story.whole` is on.
audience: 7
---
# One slice for a whole story

With `slices.story.whole` on, planning an item ends with its one slice, the steps written while the code
is still in view. Then one session builds it and one closes it. Everything not said here is `slicing.md`'s.

## When to split

`/spry:slice` splits it instead only when one of these holds — say which:
- a part must reach people, or other work, before the rest;
- two people will build it at the same time;
- its corrected estimate is over `slices.story.max_lines`, or its steps over `slices.story.max_steps`.

Size alone, under the caps, is no reason: each slice costs a work order, a review, a gate and a merge.

## Plan

After the item's own interview and conflict check, before the review in `interview.md` → *Finishing*:

1. `spry.py slice brief <ID>` — the caps, and how far estimates here miss. Read the code the change touches once,
   now: the build does not read it again to plan.
2. `spry.py plan new slice --parent <ID> --title "<the item's title>"`. Fill `covers` (every criterion; `[]`
   for a task or bug), `estimate_lines`, and `risk:` — `none`, or what is at stake in a few words:
   personal data, a secret, sign-in or permissions, money, stored data, an interface others use, a call
   to an outside service. Unsure → name it; an empty one counts as risky.
3. Under `## Work order`: `Summary`, 2–3 bullets; `Steps` as `slicing.md` *Plan* step 2 shapes them, tests
   included — a title, `Covers:`, and for each file, in a line, the names it adds and what a bad, empty or
   late value from outside does; `Choices taken`, or `None.`; any `Must not`; no `Demo`. `Conflict check`:
   `- Checked <date> against: <ID>, checked with these files in view` — a bug's lists what was checked.
4. **One review reads the item and its slice together** (a bug with replayable evidence has none). Where *Plan* step 4 of `slicing.md` asks for a
   design review, the same reviewer, started at `slices.review_effort`, runs its checks too; record `### Design review` in the slice. A
   Blocker that stands is an ask now.
5. Show both in one summary, and ask once. On the yes: `ready`, `spry.py check`, one commit, pushed to the
   main branch, or merged there through the pull request *Finishing* step 6 asks of a team. The build
   starts from there, and shows again a work order it does not find there.
   Then `[Run] /clear`, and `/spry:slice-open SL-<n>`, which claims it, publishes it and builds it.

## Build and close

- **One session builds every step,** in order. Open a file when its step comes, not all of them first.
  *Build* step 0 does not stop you at `planned`: `next` publishes the work order before the first step.
- **Its caps are `slices.story.max_steps` and `max_lines`,** wherever `slicing.md` names `slices.steps.max` or
  `max_lines`. A step over `step_lines` is split while there is room for one more.
- **A step the code proves wrong** is corrected in the slice file before it is built, and noted for `What
  changed`; this replaces *Build* step 4 and *Never edit the work order* there. A choice hard to undo,
  or one that departs from the item, is still an ask.
- **One reviewer reads the whole diff** at the close, and one more breaks it where `slices.break_review` asks.
  After the fixes, a second look only when a fix changed code: tests or documents alone go straight to the gate.
- **One full gate,** after the last fix. With `slices.story.test_all` on, `next` then asks for `spry.py tests
  --all`: every test once, in the background. A test this change broke is fixed; one that failed before
  it is named under `What changed`, never edited to pass.
