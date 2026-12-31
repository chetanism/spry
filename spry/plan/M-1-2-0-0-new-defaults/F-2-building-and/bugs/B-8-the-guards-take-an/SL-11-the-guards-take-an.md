---
id: SL-11
title: The guards take an array that starts with the word case for a case statement
state: planned
owner: <name>
planned_by: <name>
audience: 8
covers: []
estimate_lines: 45
risk: permissions: the hooks that guard a merge and a commit
branch:
pr:
closed:
blocked_by: []
related: [SL-10]
---
# SL-11 · The guards take an array that starts with the word case for a case statement

<!-- guide: Reader: developers and the reviewer. Audience 8/10 — paths, types, commands are fine. Two parts: the Work order, written by /spry:slice-plan or /spry:slice-open before any code, and the Close summary, written by /spry:slice-close. This file is the source; the PR body is copied from it — the work order at open, both parts at close — and never edited by hand. Keep it to what a reviewer needs. -->

## Work order

### Summary

- spry's guards read the words of a Bash array as words, so an array that starts with `case` no longer hides a merge that follows it, and a long check
  the command only mentions is no longer refused.
- A pattern of a `case` named `cd` or `done` no longer changes the folder a commit is judged in.
- One release, 0.154.11, *Taken with the tool*.

### Steps

#### Step 1 · The words of an array, and the patterns of a case, are no commands

Covers: —

- `src/spry/hooks.py` (~40) — `CommandReader.code` gets `words: bool = False`: the text up to `end` is a list of words, in which no `case` opens and no `)` ends a
  pattern. On only for a `(` glued to an assignment (`x=(`, `x+=(`, `x[1]=(`) or to one of `? * + @ !`, but not to a lone `!` where a command may start. Any other
  glued `(` is read as today, `if(` among them. A `(…)` or `$(…)` inside the list holds commands: it does not inherit `words`.
- `src/spry/hooks.py` — `CaseReader.word(word) -> bool`: also says whether the word is what a `case` looks at, or a pattern. `CommandReader.code` remembers
  where each word of a pattern ends, and writes a `_` there only when the pattern's `)` comes: `a|done|b)` is read as `a_|done_|b_;`, and `(cd | a)` as
  `cd_ | a_;`. A `;`, a `&` or a line end before it forgets those places. What a `case` looks at gets its `_` once `in` follows. So a `case` read wrongly leaves what follows as written.
- `plugins/spry/tool/spry.py` — rebuilt with `python3 src/build.py`: the tests and the demo read it, not `src/`.
- `tests/test_hooks.py` (tests, not counted), in the tables SL-10 wrote. Those marked *pin* pass today and must go on passing:
  - `B-8`, `test_a_merge_is_seen_wherever_a_command_holds_it`: `x=(case do done); (gh pr merge 5)`, the same with `case do done` on a later line of the array,
    and in an arm, `case $x in a) y=(case do done);; esac; (gh pr merge 5)`;
  - *pin*, the same table: `if(case a in a) ls;; esac); then ls; fi; (gh pr merge 5)`, `if\<newline>(case a in a) gh pr merge 5;; esac); then ls; fi`,
    `x=(<(case a in a) gh pr merge 5;; esac))`, `case $x in(a) ls;; esac; gh pr merge 5`, `case $x { a) ls;; }; gh pr merge 5`, `diff <(ls) case; gh pr merge 5`;
  - `B-8`, `test_a_check_a_command_only_mentions_runs_at_once`: `x=(case do done); echo 'GATE'`, and `case $x in sh|a) echo 'x GATE';; esac`;
  - *pin*, `test_a_check_a_command_runs_is_refused_wherever_it_stands`: `x=(GATE); "${x[@]}"`, and `case $x in(a|b) ls;; esac; GATE`;
  - `B-8`, `test_a_commit_beside_a_case_or_a_shift_is_judged_where_it_lands`: the two commands of the bug's evidence, `cd )` with a space, a quoted `"cd"|a)`, a
    `cd|b)` in a second arm, and `case cd in`; *pin*, `case $x in(a) ls;; esac; git commit -m x`;
  - `B-8/K-1`: the merges beside and inside a `case` that the first table already holds; its docstring names it. `B-8/K-2`: the row `case $x in a) cd spry;; esac` stays, and
    one with `a|b)` joins it; the docstring names it.

#### Step 2 · The release

Covers: —

- `plugins/spry/CHANGELOG.md` — 0.154.11, *Taken with the tool*: CH-279 for B-8.
- `src/spry/head.py`, the three `plugin.json`, `plugins/spry/process/templates/spry.config.json` (~5) — version, and baseline CH-279; the tool rebuilt again
  for the version; `tests/snapshots/cli.json` when it differs.
- `DESIGN.md` and the site: no sentence on the guards stops being true, so neither changes.

### Must not

- [SEC-1](../../../../../knowledge/security.md): no pilot is named, in the entry, a test or the pull request.
- `spry/process/` and `spry/tool/` stay as the last release wrote them (`AGENTS.md`).
- A merge, a commit or a long check that a command runs, and that is refused today, is still refused; no assertion in `tests/test_hooks.py` is loosened.

### Demo

- `python3 tests/test_hooks.py -v` — the tests that name B-8 pass.
- `python3 -c "import sys; sys.path.insert(0, 'plugins/spry/tool'); import spry; print(spry.merge_target('x=(case do done); (gh pr merge 5)'))"` — `5`; it prints `False` today.

### Conflict check

- Checked 2026-12-31 against: B-8, B-5, B-6, SL-10 (closed; it wrote the reader this changes), F-2, security, conventions, no open slice, checked with these files in view

### Choices taken

- An array that itself holds a merge, a commit or a check, as in `x=(gh pr merge 5)`, is still looked at, as today: `"${x[@]}"` may run it next. Not taken:
  blanking an array's words, which would let that through.
- What a `case` looks at (`case cd in`) is fixed with its patterns, though B-8 does not name it: it goes wrong in the same way, at the same place.
- A pattern or a looked-at word that names a shell, as in `case $x in sh|a)`, no longer counts as a program that runs text: a check that such a command only mentions goes through.

### Design review

- 0 Blocker, 3 Should — 0 asked

## Close summary

### What changed

<!-- guide: written at close, from the diff. Only where it differs from the plan, and why; then `- Follow-ups: <IDs>` for the bugs, tasks and decisions created while doing this. Delete if it matches the plan and nothing followed. -->

### Review

<!-- guide: written at close, once the review's findings are verified: `- <n> Blocker, <n> Should — <n> fixed · <n> Nit` (the Blockers and Shoulds fixed; Nits apart, never asked about). One line per review, all its reviewers counted together. `spry pace` reads it. Delete if the slice was not reviewed at close. -->

### Falsify

<!-- guide: filled from `spry.py falsify run --record`: the table goes to `SL-<n>.falsify.md` beside this file, and a line here counts its rows. Every control the draft lists keeps a row. A `survived` row needs a new test or a reason, written in that file; a control that cannot run is `skipped — <reason>`. A person accepts each reason at the merge. -->
