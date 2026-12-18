---
title: Tidying
summary: The mess agents leave — the same thing written again, tests that cost more than they prove — found a small piece at a time; each finding a task that moves code or tests, never both.
audience: 8
---
# Tidying

Run by `tidy`. **Report only:** it changes nothing but `spry/knowledge/tidy.md`; the findings a
person chooses become tasks, each built as any slice. A cleanup changes no behaviour. The tests
are the measure of behaviour, so a code tidy keeps them still and a test tidy keeps the code still.

## 1. Scope

- **Since the last run** (no argument): the files changed since the last *Runs* row of
  `spry/knowledge/tidy.md` — new mess, found while it is one copy. No such file → copy
  `spry/process/templates/tidy.md` there, and ask for an area.
- **An area:** a package, folder or feature — `$ARGUMENTS`. Never the whole repository in one run.

## 2. Signals, then judgement

1. `python3 spry/tool/spry.py tidy-signals <scope>`: names defined in more than one file, the most
   changed files, the largest, the test files the gate picks most, and the files slices in
   progress hold. It knows no language past a definition pattern: two copies may be two things.
2. **Read the code** behind each signal worth it. A finding is a change with a name — from Fowler's
   refactoring catalogue or Beck's *Tidy First?*: Extract Function, Move Function, Inline, Remove
   Dead Code, Normalise Symmetries — or a test kind: `test-review`'s (`testing.md`), *proved
   below*, or *split* (a file the gate picks often and slowly, whose tests import different code).
3. **Leave out** what *Settled* keeps, the files slices in progress hold, and anything a test would
   notice: that changes behaviour, and is a slice of its own.

## 3. Size — by what it costs to prove

- `spry.py falsify estimate --tests <file>[::<test>]…` — for the tests of the code a finding
  changes. Over `tidy.falsify_cap` (default 30 minutes), do as the estimate says.
  One file's runs most of it → a `tidy: split` of that file first, its own task, the change
  waiting on it: smaller pieces would rerun it whole just the same. Else smaller — one helper, one
  package. Never written over the cap on an approval. A test merge needs no estimate.
- A mechanical change can be wide: 53 copies of a helper merged into one by a script is one task,
  cheap to review; its guards only move, so falsify drafts none.
- A task the agent cannot finish in one session is too big: the longer a cleanup branch lives, the
  more other slices change its files.

## 4. Report

Chat rules. Ranked by payoff: how often the files change × how many copies × the test seconds
saved. Per finding: its name, the files, the side that moves (`code`, `tests` or `split`), the
estimate, what it saves. `ASK` which become tasks: all · named · none. A finding the person keeps
on purpose → a *Settled* row with their reason, its name in backticks, never offered again.

## 5. Tasks

- On a yes, one task per finding (`proc --for task`), `tidy: code`, `tidy: tests` or `tidy: split` in its
  front-matter — under the item whose code it changes; one that crosses items under the milestone
  in progress. A split is its own task, first; the merges in that file wait on it (`blocked_by`).
- No upkeep tool in `checks.fast` (`stacks/<stack>.md` → *Upkeep tools*) → the first task adds
  them, with today's counts as ceilings. No convention saying where shared code lives (`init`
  asks it) → record one, a line per package (`proc --for record`): copy #2 is cheaper to stop than #53.
- Append a *Runs* row — date, scope, found, the task IDs — and commit `tidy.md` with the tasks.

## 6. Proof — built as any slice, one side moving

| `tidy:` | May change | Proof at close |
|---|---|---|
| `code` | source; a test only by deleting lines, an import, or a name the source renames | the unchanged tests pass; falsify of what the diff adds |
| `tests` | tests only | `spry.py tidy-merge SL-<n>`: the old tests' coverage and assertions kept; no falsify |
| `split` | tests only, every line moved | `spry.py tidy-split SL-<n>`, with `tests.list` set; no falsify |

- `check --base` refuses anything else. A change the cleanup needs that it would refuse goes under
  `### Tidy exceptions` in the work order, `` - `file` — why ``; the reviewer checks each.
- Deleting the tests of deleted code is a deletion. Deleting tests of code that stays is proved
  like a merge — the file runs whole now, `--also` adds files that test that code: anything lost blocks.
- Shared test helpers outside `tests.match` count as tests when listed in `tidy.tests`.

Never: touch a file a slice in progress holds; take documents (`/spry:compact` has them); set a
quota of tidy slices — the upkeep line shows the backlog, and the person picks the time.
