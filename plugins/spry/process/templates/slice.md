---
id: SL-<n>
title: <the change, in a few words>
state: planned
owner: <name>
planned_by: <name>
audience: 8
covers: [<AC-1>]
estimate_lines: <code lines its steps summed to, before any correction — set once, at /spry:slice>
branch: <sl-n-slug>
pr: <number, once opened>
closed: <YYYY-MM-DD, set at close>
blocked_by: []
related: []
---
# SL-<n> · <title>

<!-- guide: Reader: developers and the reviewer. Audience 8/10 — paths, types, commands are fine. Two parts: the Work order, written by /spry:slice-plan or /spry:slice-open before any code, and the Close summary, written by /spry:slice-close. This file is the source; the PR body is copied from it — the work order at open, both parts at close — and never edited by hand. Keep it to what a reviewer needs. -->

## Work order

### Summary

<!-- guide: 2–4 bullets, written at open. What will be done and what a person will be able to see afterwards. Readable by anyone on the team. -->

### Steps

<!-- guide: one `#### Step <k> · <title>` per visible change, in build order; a slice of one change has one. Under each: `Covers: AC-1` (the slice's criteria it covers, `—` for a step that only prepares), then one bullet per file: `path` — its contract (the signature, type or invariant it adds) and the existing code it builds on — with the `P-<n>` of a pattern it follows — never the implementation in English. A test file is a file of its step: `path` — the criterion its test names (`S-<n>/AC-<n>`), its layer, and the test, table or fixture it joins; a new test file or a new start (app, database, server) says why. A rule only this file could break goes here. The tool commits each step: `spry.py slice step SL-<n> --commit`. -->

### Must not

<!-- guide: decisions, conventions, security or performance rules the whole slice could break — as links, each with one line on how. Delete if none. -->

### Demo

<!-- guide: steps anybody can copy and paste or click through to see the change working. No values to substitute by hand. -->

### Conflict check

<!-- guide: written by the agent — spry/process/conflicts.md, including open slices touching the same files. -->

### Choices taken

<!-- guide: each choice the work order makes without asking, being easy to undo (slicing.md *When to stop and ask*): what was chosen, the option not taken, the one line that decided it. The merge ask lists them, so the person can veto any. "None." when there are none. -->

## Close summary

### What changed

<!-- guide: written at close, from the diff. Only where it differs from the plan, and why; then `- Follow-ups: <IDs>` for the bugs, tasks and decisions created while doing this. Delete if it matches the plan and nothing followed. -->

### Review

<!-- guide: written at close, once the review's findings are verified: `- <n> Blocker, <n> Should — <n> fixed · <n> Nit` (the Blockers and Shoulds fixed; Nits apart, never asked about). One line per review, all its reviewers counted together. `spry pace` reads it. Delete if the slice was not reviewed at close. -->

### Falsify

<!-- guide: filled from `spry.py falsify run --record`: the table goes to `SL-<n>.falsify.md` beside this file, and a line here counts its rows. Every control the draft lists keeps a row. A `survived` row needs a new test or a reason, written in that file; a control that cannot run is `skipped — <reason>`. A person accepts each reason at the merge. -->
