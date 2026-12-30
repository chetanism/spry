---
id: SL-5
title: The status line shows the folder, branch, model and context used
state: closed
owner: Chetan Verma
planned_by: chetanism
audience: 8
covers: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6]
estimate_lines: 45
risk: none
branch: sl-5-the-status-line
pr: 211
closed: 2026-12-30
blocked_by: []
related: []
---
# SL-5 · The status line shows the folder, branch, model and context used

## Work order

### Summary

- `spry.py statusline` prints a session line before the build's and the runs' lines: folder, branch, model, context used.
- The command in `.claude/settings.local.json` stays the same, so a project that has it on gets the line with the new tool.
- With `--after`, the person's own line takes the session line's place.
- Ships as 0.154.6 (CH-272), offered alone: `process/setup.md` changes.

### Steps

#### Step 1 · The status line opens with the session

Covers: AC-1, AC-2, AC-3, AC-4, AC-5, AC-6

- `src/spry/falsify.py` — `session_line(payload: dict, here: str, project: Project | None) -> str`: the parts that are known, joined by ` · `:
  - the base name of `tree_top(here)`, so a session in a subfolder names its worktree;
  - `git branch --show-current`, else the short commit; outside a repository, left out;
  - `model.display_name`;
  - the context: `input_tokens`, `cache_creation_input_tokens` and `cache_read_input_tokens` of `context_window.current_usage`, added up
    and written with `pace_tokens`. `84k of 300k` with `fresh_context(project)`; the figure alone when that is 0 or there is no project.
    From 80% of the limit it is wrapped in ANSI yellow, above the limit in red, as `context_stop` counts it.
  - A part that is missing, null or of another type is left out, and the others stay. Control characters in a name are dropped.
- `src/spry/falsify.py` — `statusline`: without `after`, `session_line` goes first, inside its own `suppress(Exception)`, so a fault never hides
  the run's line. With `after`, never, even when that command prints nothing. Its docstring no longer says "nothing when idle". A payload that is
  valid JSON but not an object counts as empty; a `workspace` that is not an object, or a folder that is not text, counts as missing, and the
  next source is used, `os.getcwd()` last.
- `src/spry/falsify.py` — `statusline` reads the project once, before `session_line`, under `suppress(Exception, SystemExit)`: `Project` raises
  `SystemExit` on a config that is not JSON, and today that takes the whole status line away. Then the project is `None`: the figure stands
  alone, and the run's line is left out.
- `src/spry/falsify.py` — the help of `statusline` and `--after` say the same.
- `tests/test_slice.py` — beside `test_runs_drop_a_file_whose_process_is_gone_and_the_status_line_shows_the_rest`, whose idle and first-line asserts change
  to the new lines:
  - `CH-272/AC-1`: the whole line, from a subfolder too; no usage yet; a detached commit; `fresh_context` 0;
  - `CH-272/AC-2`: a run's line is the second;
  - `CH-272/AC-3`, `CH-272/AC-4`: just under 80%, at 80%, at the limit (yellow), one above it (red);
  - `CH-272/AC-5`: with `--after`, theirs, then the run's, and no session line;
  - `CH-272/AC-6`: the command an earlier `--install` wrote, run as it stands with a payload on stdin, prints the session line;
  - fields of the wrong type, `{"workspace": "x"}` and `[]` as the payload leave a line and never raise;
  - a `spry.config.json` that is not JSON leaves the session line, and theirs with `--after`.
- `tests/test_watch.py` — the asserts on `statusline` that expect the build's line first, or nothing, take the session line into account. The build's line
  cites `CH-272/AC-2`, and the test's name no longer says that nothing shows once it ends.

#### Step 2 · Release 0.154.6

Covers: —

- `plugins/spry/process/setup.md`, *Finish* step 4 — the offer of `statusline --install` names the session line, within the same line: the file is
  at its budget.
- `plugins/spry/CHANGELOG.md` — `## 0.154.6 · <date>`, `### CH-272`. **Adapt:** who has the line on, nothing; who has not, `statusline --install`,
  once per clone; who gave it a line of their own and wants spry's, `--remove`, take theirs out, `--install`. **Migrate:** nothing.
- `src/spry/head.py`, the three `plugin.json`, `plugins/spry/process/templates/spry.config.json` — version and baseline; the tool rebuilt, and
  `tests/snapshots/cli.json` updated for the help.
- `DESIGN.md`, the bullet on `spry.py runs` — says the status line opens with the session, within its lines: the file is at its budget.
- `site/design/gate.html`, the passage on the status line — the example gains the first line, and "runs first and stays" says it replaces spry's.
- `site/reference/tool.html`, *statusline* — opens with the session line; "nothing when none runs" goes; a line the person had takes its place.
- `docs/decisions/design-detail.md`, the passage on the status line — the same, in half a line.

### Must not

- The line writes nothing and calls no network: it runs every 5 seconds in each open session.
- [CON-3](../../../../knowledge/constraints.md): paths and git calls work on Windows.
- [SEC-1](../../../../knowledge/security.md): no pilot's folder or branch name in a test, the entry or the pull request.

### Conflict check

- Checked 2026-12-30 against: CH-272, checked with these files in view
- Collision: SL-4 changes `src/spry/head.py`, the changelog and `DESIGN.md` too → CH-272 waits for CH-271

### Choices taken

- A line of the person's own replaces the session line: the person's answer, since both would name the folder, branch and model.
- Setup keeps offering the line, and does not install it: the person's answer.
- The context comes from what Claude Code hands the status line, not from the session's log: it is there already, and reading a log every 5
  seconds costs more.
- Yellow from 80%, a fixed figure and no setting: one more setting is not worth it until someone asks.

### Design review

- 0 Blocker, 4 Should — 0 asked

## Close summary

### What changed

- `session_line`: a `slices` setting of the wrong type counts as no limit, so the figure stands alone instead of going missing. The plan named only
  a config that is not JSON.
- `statusline --install` says that a line of your own stays in place of spry's four parts: the plan left its message as it was, found in review.

### Review

- 0 Blocker, 1 Should — 1 fixed · 3 Nit
- 0 Blocker, 0 Should — 0 fixed · 0 Nit (re-review of the fixes)
- Recommended a · choices taken: all easy to undo
