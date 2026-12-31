---
name: status
description: Show how far the project has got, what to pick up next, or what one person built. Use when someone asks where things stand.
argument-hint: "[ID, or a level such as feature] | work <person> [from YYYY-MM-DD] [to YYYY-MM-DD]"
---

# spry — status

1. With `work` as the first word of `$ARGUMENTS`, go to step 6. Otherwise run
   `python3 spry/tool/spry.py status`, with `$ARGUMENTS` as given: an ID shows only that
   item's branch, a level is `--level <level>`. A big plan is printed only as deep as fits; show it
   as printed, and offer one branch (`status <ID>`) for whatever the person asks about next — never
   `--all` unless they ask for everything.
2. Reply per `spry/process/chat.md`, at the tone in `.spry/tone`, else 5 (`chat.md`). The first
   line it prints, `Upkeep: …`, goes first, as printed: how long since the last `/spry:tidy`.
   - **Tone 1–4:** a few `[Note]` bullets per milestone in plain words — what is done, what is being
     built, what is stuck and why. Titles, not IDs alone. No tree. For each slice nobody has started,
     say in words whether to open it or plan it first, and why, as its line does.
   - **Any tone:** where a line has `stories … · all work …`, give both — the scope promised, and
     all the work left with its tasks and bugs — never one for the other.
   - **Tone 5–10:** the tree as printed, then `[Note]` bullets for what stands out: stories not
     proven, open bugs, slices open longer than the rest.
3. When the person asks how much is done overall, or what is built but not proven, run
   `python3 spry/tool/spry.py plan coverage` and answer from it.
4. When the person asks what to work on next, what is blocked, or what still needs planning, run
   `python3 spry/tool/spry.py plan backlog --plain` and answer from it — *Slices* for developers,
   *Needs planning* for product; `--section <name>` prints only the one asked about. Name a slice to
   pick up with its *Start with*: the skill and why.
5. When the person asks about requests or GitHub issues, run `python3 spry/tool/spry.py plan issues` and
   answer from it — each issue's stage and the items it became; any out of step → offer
   `issues --sync`.
6. **What one person built** (`work <person>` in `$ARGUMENTS`, or asked in words): a person — their
   `team.members` name or GitHub login — and a range, a range in words made two dates and said back;
   no person → ask; no range → the last 7 days, to today. Run `python3 spry/tool/spry.py plan work <person> --since
   <from> --until <to> --json`: their slices closed in the range under the item each builds, counted
   by `owner:` and `closed:`, never git; what they build now; what it could not count.
   - For each item read its `doc` and, for each of their slices, *Summary* and *What changed* under
     *Close summary* — never the diff. A heading per item, `<ID> <title>` · type · its `progress`;
     2–3 lines on what their slices let someone do or see (only their part where `others` is not
     empty); a bullet per slice, `<SL-n> <title>` and the day it closed, nothing more. Then *In
     progress now*.
   - `[Note]` the `unowned` slices (they may be this person's — `spry.py plan link <slice> --owner <name>`)
     and the `undated` ones, left out. Nothing at all → say so, and name the owners the tool lists.
   - Write nothing to the repository; asked for a file → `.spry/reports/work-<person>-<from>-<to>.md`, and say where.
7. Never invent progress or work: everything comes from the tool's output.
