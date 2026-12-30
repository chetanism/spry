---
id: SL-6
title: Closing a slice of documents only never gets past the gate
state: planned
owner:
planned_by: chetanism
audience: 8
covers: []
estimate_lines: 30
risk: none
branch:
pr:
closed:
blocked_by: []
related: []
---
# SL-6 · Closing a slice of documents only never gets past the gate

## Work order

### Summary

- A green gate on a slice of documents only is remembered as any green gate is, so `next` goes on to making the pull request ready.
- It still stands for no code: once code, or a document a check reads, changes, those checks and tests run.
- Ships as 0.154.7 (CH-273), one line under *Taken with the tool*: nothing to adapt or migrate.

### Steps

#### Step 1 · A documents-only green is stamped

Covers: —

- `tests/test_reuse.py` — first, `B-2/K-1` and `B-2/K-2`, in `Clone`, beside `test_a_documents_only_branch_runs_the_steps_that_read_one`: a
  documents-only branch, committed and its gate green. Then `src/a.py` changed and committed → `gate_green_on(HEAD)` is false and
  the gate runs all of `ALL`; or `spry/knowledge/register.txt` changed and committed → false, and it runs `scan` alone. Both hold today.
- `src/spry/gate.py` — `ready()` in `run_gate`: with only documents changed and no step to run, a full gate returns what `gate_green` returns,
  given the state, plan and keys already worked out; `seen["skipped"]` stays `"documents"`. `gate --fast` returns 0 as today and stamps nothing.
  With no step the stamp's `gate` is the key of an empty list, which `green_stamp` matches only for a plan with no step. Outside git
  `gate_green` writes no stamp.
- `tests/test_reuse.py` — `B-2`, in `Clone`: documents only, committed, not pushed: `gate_green_on(HEAD)` is false before the gate and true after
  it, and false after `gate(fast=True)` alone. The existing test's first gate still says `"documents"`.
- `tests/test_next.py` — `B-2`, in the `Conducted` fixture: a slice whose one step changes a document, closed up to the gate, HEAD not pushed.
  The real `gate` runs, and `next` with the real `gate_green_on` goes past "the gate" to "✓ PR #12 ready for review". The fixture's
  `next` stands in for both, so this test runs it with the real ones.

#### Step 2 · Release 0.154.7

Covers: —

- `plugins/spry/CHANGELOG.md` — `## 0.154.7 · <date>`, *Taken with the tool*: one line, CH-273.
- `src/spry/head.py`, the three `plugin.json`, `plugins/spry/process/templates/spry.config.json` — version and baseline; the tool rebuilt.
- `DESIGN.md`, the gate — the line on a branch that changed only documents says its green is stamped too, within the file's budget.

### Must not

- `spry/process/` and `spry/tool/` stay as 0.154.6 wrote them (`AGENTS.md`).
- [SEC-1](../../../../../knowledge/security.md): no pilot is named, in the entry or the pull request.

### Conflict check

- Checked 2026-12-30 against: B-2, F-2, CH-269, B-1, glossary, security, constraints, decisions, checked with these files in view

### Choices taken

- The gate writes its usual stamp, rather than `next` having a rule of its own for documents: every reader of a green gate then agrees.
- The stamp is not tied to the commit, as the issue suggested: its key already holds which steps applied. So a later commit of documents
  no check reads counts as green too, as it does for a slice of code; making the pull request ready runs `spry check` again.
- `risk: none`: `merge-finish` reads the same stamp, but making the pull request ready already posts a green status for such a slice.

## Close summary

### What changed

<!-- guide: written at close, from the diff. Only where it differs from the plan, and why; then `- Follow-ups: <IDs>` for the bugs, tasks and decisions created while doing this. Delete if it matches the plan and nothing followed. -->

### Review

<!-- guide: written at close, once the review's findings are verified: `- <n> Blocker, <n> Should — <n> fixed · <n> Nit` (the Blockers and Shoulds fixed; Nits apart, never asked about). One line per review, all its reviewers counted together. `spry pace` reads it. Delete if the slice was not reviewed at close. -->

### Falsify

<!-- guide: filled from `spry.py falsify run --record`: the table goes to `SL-<n>.falsify.md` beside this file, and a line here counts its rows. Every control the draft lists keeps a row. A `survived` row needs a new test or a reason, written in that file; a control that cannot run is `skipped — <reason>`. A person accepts each reason at the merge. -->
