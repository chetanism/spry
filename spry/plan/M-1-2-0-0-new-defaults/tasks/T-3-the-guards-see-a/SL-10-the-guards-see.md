---
id: SL-10
title: The guards see merges and commits they missed, and absorbed bugs close with their task
state: closed
owner: Chetan Verma
planned_by: chetanism
audience: 8
covers: []
estimate_lines: 140
risk: permissions: the hooks that guard a merge and a commit, on every system
branch: sl-10-the-guards-see
pr: 217
closed: 2026-12-31
blocked_by: []
related: []
---
# SL-10 · The guards see merges and commits they missed, and absorbed bugs close with their task

## Work order

### Summary

- spry's guard sees a merge in parentheses, in `$(…)` or backticks, in `{ … }`, in an `if`, after `!` and after `NAME=value`, not only one that starts a command.
- In PowerShell, a commit inside an assignment's index is seen, and `GIT_DIR` set beside another name counts.
- A bug that a done task absorbs is done, and its GitHub issue says so, also while the milestone is a draft.
- One release, 0.154.10, all of it *Taken with the tool*.

### Steps

#### Step 1 · The merge guard sees a merge wherever a command holds it

Covers: —

- First, a check by hand: does Claude Code start a hook with `"if": "Bash(gh pr merge *)"` for each form in B-5? Its documentation says so for `$(…)`,
  backticks and a leading `NAME=value`, and is silent on `(…)`, `{ … }`, `if … then` and `!`. In a temporary folder, a hook that only writes a log, with
  `"if": "Bash(echo gh pr merge *)"`, and one short `claude -p` that runs each form with `echo` in front of `gh`. The result goes in B-5's *Evidence*. A form
  that starts no hook: stop and ask, since a wider rule in `hooks.json` starts a process for more commands. The same for the PowerShell tool, with `PowerShell(echo gh pr merge *)`
  and `PowerShell(echo git commit *)`, where a PowerShell can be run. Where none can, B-5's and B-6's *Evidence* say the rule is not proved there, and so does the merge ask.
- `src/spry/hooks.py` — `shell_walk(ran: str, cwd: str) -> tuple[list, list] | None`: the loop of `commit_folders`, taken out of it: the folders of the commits, and
  the words of each simple command in the order they end; None when it does not end. `end_command` gives the words it drops today. `commit_folders` keeps
  its signature and every answer.
- `src/spry/hooks.py` — `merge_target(command)`, same signature and same kinds of answer: walks what `CommandReader(command).code()` gives, so comments, heredocs and quoted text are out
  even when the command names a shell. In each command's words, leading `COMPOUND` words and `NAME=value` are passed over; then `gh pr merge` is read as today. `GH_REPO=` with a
  value before it is another repository's, as `--repo` is; an empty one is not. Either way that merge is passed over and the next one looked at.
  Read as today, by `shlex`: a command that cannot be read or walked, and one `runs_text` names in which the walk found no merge, so `bash <<EOF` with a merge in it is still seen.
- `tests/test_hooks.py`, beside `test_merge_target`, which stays as it is:
  - `B-5`: each form gives `5`: `(…)`, `o=$(…)`, `echo "$(…)"`, backticks, `{ …; }`, `if true; then …; fi`, `! …`, `GH_TOKEN=x …`, `T="$(cat t)" …`; in PowerShell `(…)`, `$o = (…)`
    and `echo "$(…)"` join the table of `test_a_merge_in_powershell_is_looked_at_as_in_bash`;
  - `B-5/K-1`: `echo '(gh pr merge 5)'`, a commit message in a heredoc that holds it, a comment and `grep "(gh pr merge 5)" f` go through, in both shells; the comment and the heredoc
    again with `bash x.sh` in the same command;
  - `B-5`: `GH_REPO=o/r gh pr merge 5` is `False`; `GH_REPO= gh pr merge 5` and `gh pr merge 3 --repo o/r; gh pr merge 5` give `5`; `bash <<EOF` with a merge in it answers as today; a `case` that cannot be followed answers as today; 20,000 open parentheses answer within 3 seconds.

#### Step 2 · A commit in a PowerShell assignment is judged where it lands

Covers: —

- `src/spry/hooks.py` — `assigned(target: str) -> str`: what the left side of an assignment leaves for the readers: `NAME; ` for every `$env:NAME` or
  `${env:NAME}` it assigns, not only the first, and not one an index only reads; and each
  `[…]` that holds a `(` as a command of its own, read by `PowerShellReader`. `PowerShellReader.code` writes it where it writes `m.group(1)` today. An index
  that does not end raises `Unread`, as anywhere else.
- `tests/test_hooks.py`, beside the B-4 tests of PowerShell:
  - `B-6`: `$a[$(git commit -m x)] = 1` and `$a[(git commit -m x)] = 1` are refused on a slice built in steps; `$a, $env:GIT_DIR = 1, 'p/.git'; git commit -m x` after a `cd` to
    another repository is judged as made here, and so is `${env:GIT_DIR} = 'p/.git'`; `$a[$env:GIT_DIR] = 1` changes nothing;
  - `B-6/K-1`: `$a[$i] = gh pr merge 1` joins the table of `test_a_merge_in_powershell_is_looked_at_as_in_bash`, which holds the other two; its docstring names `B-6/K-1`;
  - the odd inputs of `test_what_powershell_text_becomes` still answer within 3 seconds, with `$a[(` among them.

#### Step 3 · An absorbed bug is done with its task under a draft

Covers: —

- `src/spry/model.py` — `Project.absorbed`: a task absorbs nothing when it is `gone`, or itself a `draft`. A draft above it no longer counts. Its
  docstring says so. `done`, `progress` and `item_stage` follow from it, and `check` no longer reports a circle for a task that a task under a draft absorbs.
- `src/spry/model.py` — `Project.listed_under(item) -> Item | None`: the task an absorbed item is listed and built under, None when a draft stands above that task.
- `src/spry/check.py` — `backlog` leaves an item out by `listed_under`, and the *Blocked by* label, `status`, follows the task by it too. Without this, a bug under a ready feature that a
  task under a draft absorbs would be on no list, and what waits on it would read "built, not yet proven".
- `src/spry/quick.py` — `quick_units` and the *not ready* list pass over an item by `listed_under`, so such a bug is still built, or named.
- `tests/test_quick.py` — `B-7`: a ready bug that a task under a draft feature absorbs is in `quick_units`.
- `tests/test_check.py`:
  - `B-7`: under a draft milestone, and under a draft feature, a `ready` bug whose task is done is `done · absorbed by T-1`, `item_stage` gives `done`, and it counts no more as an open bug;
  - `B-7/K-1`: `test_a_dropped_task_absorbs_nothing` becomes one table: the task a draft, dropped, or under a dropped feature;
  - `test_a_task_under_a_draft_absorbs_nothing` gets a name that says what it now holds: until its task is done, the bug stays listed. Its assertion stays; what waits on the bug says `needs slicing`.

#### Step 4 · The release

Covers: —

- `plugins/spry/CHANGELOG.md` — 0.154.10, *Taken with the tool*: CH-277 for B-5 and B-6, CH-278 for B-7.
- `src/spry/head.py`, the three `plugin.json`, `plugins/spry/process/templates/spry.config.json` — version and baseline; the tool rebuilt; `tests/snapshots/cli.json` when it differs.
- `DESIGN.md` — the line on `absorbs`, the line that an absorbed item is listed under its task (not while a draft stands above the task), and the `merge` row of the hooks' table: a merge anywhere in the command. The file is at its budget of 1,285 lines: all three are changed in place.
- `site/design/hooks.html`, the `merge` row; `site/guides/bugs-and-tasks.html`, *Batching small ones into a task*: which tasks absorb. `site/design/pages.html` and
  `site/reference/tool.html`: where an absorbed item is listed.

### Must not

- [SEC-1](../../../../knowledge/security.md): no pilot is named, in the entry, a test or the pull request.
- `spry/process/` and `spry/tool/` stay as the last release wrote them (`AGENTS.md`).
- A merge or a commit that a command runs, and that is refused today, is still refused; no assertion in `tests/test_hooks.py` is loosened. A merge that a heredoc only writes is no
  longer refused (B-5/K-1).

### Demo

- `python3 plugins/spry/tool/spry.py status M-1` — B-3 and B-4 say `done`, with M-1 still a draft.
- `python3 tests/test_hooks.py -v` — the tests that name B-5 and B-6 pass.

### Conflict check

- Checked 2026-12-31 against: T-3, B-5, B-6, B-7, SL-3 and SL-8 (closed; they wrote the readers this builds on), no open slice, checked with these files in view

### Choices taken

- The guard judges the first merge of this repository in a command, not every one. New: a merge of another repository before it no longer ends the search.
- `bash -c "gh pr merge 5"`, `env … gh`, `sudo gh` and `eval` stay unseen, and so do a merge in a function's body on one line and one in a `case`: B-5 does not name them.
- The short paid `claude -p` session of step 1 is agreed (2026-12-31): the build session runs it, with `echo` commands alone.
- The rule in `hooks.json` stays as it is, unless the check in step 1 says otherwise.
- `${env:NAME}` is taken with B-6, which does not name it: it is lost in the same way, at the same place.

### Design review

- 0 Blocker, 7 Should — 0 asked

## Close summary

### What changed

- Departure, step 1: read by `shlex`, a merge of another repository is passed over too and the next one looked at; before, it ended the search.
- For the merge ask: Claude Code starts the merge hook for every Bash form in B-5, checked by hand on 2.1.358. The rules for PowerShell are not
  proved, for a merge or for a commit in an index: no PowerShell was at hand (B-5 and B-6, *Evidence*).
- Departure, step 1, from the review: `CommandReader` follows a `case` whose patterns have no opening `(`, and `<<` in arithmetic, so a merge beside
  either is seen. The commit guard and `long_checks` read by it too. A merge in an arm of a `case` is now seen: *Choices taken* says it is not.
- Departure, step 3, from the review: while a draft stands above its task, an absorbed bug is also done by its own closed slices, and `src/spry/issues.py`
  reads them for the issue's stage.

### Review

- 0 Blocker, 2 Should — 2 fixed · 5 Nit
- Break review: 4 found by it alone
- Re-review: the 2 fixes hold; they broke 0 Blocker, 1 Should — 0 fixed · 2 Nit, 1 fixed. The Should: an array whose first word is `case`, as in
  `x=(case do done); (gh pr merge 5)`, is read as a `case`, so that merge passes, and a check the command only mentions is refused
- Recommended a · choices taken: all easy to undo

### Falsify

