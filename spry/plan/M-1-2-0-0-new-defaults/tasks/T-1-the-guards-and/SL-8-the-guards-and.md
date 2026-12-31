---
id: SL-8
title: The guards and rules hold on Windows, and a forced gate counts
state: closed
owner: Chetan Verma
planned_by: chetanism
audience: 8
covers: []
estimate_lines: 200
risk: permissions: the hooks that guard a merge and a commit, on every system
branch: sl-8-the-guards-and
pr: 215
closed: 2026-12-31
blocked_by: []
related: []
---
# SL-8 · The guards and rules hold on Windows, and a forced gate counts

## Work order

### Summary

- On Windows, spry's guards look at PowerShell as they do at Bash, start with a Python that works, and spry says when they cannot run.
- `/spry:build` gives every session all of its rules, also where `claude` is npm's `.cmd`.
- `spry.py heavy` says what a stop does on Windows; `gh`'s text is read as UTF-8; replacing a file somebody reads is tried again.
- After a green `gate --force` on documents only, `next` goes on. The next release, all of it *Taken with the tool*.

### Steps

#### Step 1 · The hooks start with a Python that works, and see PowerShell

Covers: —

- `plugins/spry/hooks/hooks.json` — every `command` finds Python so: `python3`, unless there is none or its path holds `/WindowsApps/`; then `py`, else
  `python`. No process more than today, and `onFailure: continue` stays on each.
- `plugins/spry/hooks/hooks.json` — a `PreToolUse` group with matcher `PowerShell`: `PowerShell(gh pr merge *)`, `(git commit *)`, `(git -C *)`,
  `(python3 *)`, `(python *)`, `(py *)`, each with the hook and time limit its Bash twin has; and `Bash(py *)` beside `Bash(python *)`. No `sed` or `perl`.
- `src/spry/hooks.py` — `hook_command(payload: dict) -> str`: the call's command as the readers here take it, "" for a missing one or one that is
  not text. For `tool_name` `PowerShell`: `\` becomes `/`, a backtick before a line's end joins the lines, any other backtick escapes, and
  `@'…'@` and `@"…"@` become quoted text. Outside quotes, `{` and `}` end a command, a leading `$name =` is dropped, and `Set-Location`, `sl` and
  `Push-Location` at a command's start, in any case, become `cd` and `pushd`: `git push; if ($?) { gh pr merge 5 }` is how PowerShell 5.1 chains. `hook_merge`, `hook_long_checks` and `hook_step_commit` read through it; Bash text passes unchanged.
- `src/spry/text.py` — `git_bash() -> str`: Git for Windows' bash, taken out of `windows_bash`, which keeps `SPRY_SHELL` and its answers. It looks beside `git` from
  `Git\cmd` and from `Git\mingw64\bin`, where Git Bash itself finds it, then in the default install folder, then takes `which("bash")` unless it is WSL's.
- `src/spry/hooks.py` — `hooks_silent(project: Project) -> str`: one line on Windows when neither `CLAUDE_CODE_GIT_BASH_PATH` names a file nor `git_bash()`
  finds one, saying the hooks do not run and to install Git for Windows; "" elsewhere, with no hook on, or with `SPRY_HOOKS=off`. `status` and `next` print it
  on stderr, since `next`'s output is read by the agent as its orders.
- `tests/test_hooks.py`:
  - `B-4`: the start line of every hook, run by `sh` with a folder `WindowsApps` first on the PATH whose `python3` fails: `py` answers, and `python` without
    `py`; with a good `python3` that one answers. `B-4/K-2`: with none that works, the hook ends without exit code 2, and each has `onFailure: continue`;
  - `B-4`: the same merge, commit and gate are refused from a `PowerShell` payload, with `git -C C:\work\app commit`, a line joined by a backtick
    and a message in `@'…'@` that only mentions a merge; so are `git push; if ($?) { gh pr merge 5 }` and `$o = gh pr merge 5`, and a commit after
    `Set-Location` is judged by the folder it leads to; a payload with no command, or a number, is let through;
  - `B-4/K-3`: `test_hooks_file_names_only_hooks_the_tool_has` holds every Bash rule there is today; the Bash tests stay as they are;
  - `B-4`: `hooks_silent` with `spry.WINDOWS` set, as `tests/test_kit.py` does, for each case above; with git at `Git\mingw64\bin\git.exe` it is "".

#### Step 2 · A build's session gets all of its rules

Covers: —

- `src/spry/quick.py` — `quick_session`: when the program's name ends in `.cmd` or `.bat`, whatever its case, the note goes in
  `.spry/build-rules.md`, given by `--append-system-prompt-file`. A prompt of one line with no quote or `%`, as every `/spry:…` one is, stays an
  argument; any other goes in on stdin. `cmd.exe` then sees no line break, quote or `%`. The file is written before each
  session. One that cannot be written stops the build. Elsewhere the command is as today.
- `tests/test_quick.py` — `B-4`: a stand-in named `claude.cmd`. Everywhere, with `Popen` patched: no argument holds a line break, and the file and stdin
  hold all of the note and the prompt. On Windows alone, a real `.cmd` that runs Python: the session gets the note's last line, and the same
  note given as an argument, as before, does not: this shows B-4's third fault. If the note arrives whole that way, say so in B-4 and stop.

#### Step 3 · Heavy, GitHub's text, and files somebody reads

Covers: —

- `src/spry/gate.py` — `heavy_run`: the docstring says that on Windows the console sends a Ctrl+C to the command and all it started, and that a stop from
  outside the console does not reach the command, which then runs on without the lock. There `forward` does nothing once the command runs, and
  a stop kept from while it started ends it through `stop_group`. macOS and Linux keep `os.killpg`.
- `src/spry/text.py` — `replace_file(source: str, target: str) -> None` (`replace` is `dataclasses`', used by `item_at`): `os.replace` on native paths, tried again on `PermissionError` for a second, then
  raised; on Windows alone, since elsewhere that error is about the folder. Taken out of `quick_save`, and used by `quick_save`, `keep_passes`,
  `shared_open`, `write_json` and the two in `src/spry/patch.py`. `run_note` stays: it is written again at the next poll.
- `src/spry/memory.py`, `src/spry/merge.py` `watch_run` — `gh` read with `encoding="utf-8", errors="replace"`, as `gh_run` does.
- `tests/test_reuse.py` — `B-4/K-1`: the test that a stop reaches every process names it. `B-4`: with `os.name` as it is, a stop during `Popen` ends a
  sleeping command at once, on Windows too; two of them do not say it "did not start".
- `tests/test_kit.py`, with `WINDOWS` set — `B-4`: `replace_file` tries again while refused, then raises; off Windows it raises at once.
- `tests/test_memory.py` or where `memory-check` is tested — `B-4`: a title with `é` and `—` in UTF-8 bytes from a patched `subprocess.run` that decodes as asked.
- `tests/test_falsify.py` — `hold` takes the lock with `spry.lock_try`, then `seek(0)` before it writes the holder, as `heavy_lock` does; and the five `skipIf(os.name == "nt", "holds the lock with flock")` go.
- `tests/test_serve.py` — the two `if os.name != "nt"` about generated blocks go.

#### Step 4 · A green forced gate counts on documents too

Covers: —

- `src/spry/gate.py` — `gate_green`: a forced full gate is stamped with the key an unforced one would have, from `gate_plan` without `force`, since that
  is what `green_stamp` looks for. `run_gate`'s `ready()` works it out, from the same state and changes, and passes it in. The forced run ran all of those steps and more. A branch with code gets the key it gets today.
- `tests/test_reuse.py`, beside the B-2 tests — `B-3`: after `gate(force=True)` on documents only, `green_on_head()`; also where one step reads a document.
  `B-3/K-1`: a forced gate runs every step after a green one. `B-3/K-2`: after it, code changes: not green, and every step runs.

#### Step 5 · The release

Covers: —

- `plugins/spry/CHANGELOG.md` — 0.154.8, *Taken with the tool*: CH-274 for B-4 and CH-275 for B-3.
- `src/spry/head.py`, the three `plugin.json`, `plugins/spry/process/templates/spry.config.json` — version and baseline; the tool rebuilt;
  `tests/snapshots/cli.json` when it differs.
- `DESIGN.md` §18 — PowerShell beside Bash, how Python is found, and what is said without Git Bash, within the file's budget: the
  sentence on the decision of 2026-10-29 goes, its reason stays. §15's `heavy` line.
- `site/design/hooks.html` — the same; `site/reference/faq.html`, *Does it work on Windows?* — Git for Windows is needed for the hooks.

### Must not

- [SEC-1](../../../../knowledge/security.md): no pilot is named, in the entry, a test or the pull request.
- `spry/process/` and `spry/tool/` stay as the last release wrote them (`AGENTS.md`).
- A hook never blocks a call because it failed: no `onFailure: block`.

### Design review

- 1 Blocker, 4 Should — 1 asked

### Conflict check

- Checked 2026-12-31 against: T-1, B-3, B-4, SL-7 (its files: `conduct.py`, `plan.py`, `check.py`; both change the release files, so SL-7 comes after), checked with these files in view

### Choices taken

- A stop from outside the console is told, not passed on, on Windows: that needs job objects through `ctypes`, for a case nobody reported.
- Without Git Bash the hooks are not rewritten for PowerShell: configured commands need Git Bash as well, so spry asks for it once.
- The rules go through a file only for a `.cmd`: elsewhere the command works, and an older `claude` may not know the flag.
- `sed` and `perl` get no PowerShell rule: `check` still catches a field edited by hand.

## Close summary

### What changed

- Step 1: PowerShell text is read by a class of its own, `PowerShellReader` in `src/spry/hooks.py`, since the rules planned as replacements need to know
  what is quoted. It also reads what the plan did not name: comments, typographic quotes, `$(…)` inside double quotes, `${…}`, and `$env:NAME =`,
  kept so that a `GIT_DIR` set there is still seen. Text that does not end is judged as written, with `\` as `/`.
- Step 1 is larger than `estimate_lines` allowed for, for that reason.
- Step 1, after the review: `{` reaches the reader as `;{;`, so a `cd` in a block that may not run does not move the guard on a commit; and a merge is
  seen after `[type]$x =`, `$a, $b =`, `$x.y =` and `$x[0] =`.
- Step 3, after the review: `run_note` uses `replace_file` too, since nothing writes the note again once a run holds the lock. `tests/test_watch.py`,
  not named in the plan, sets `WINDOWS` for the retry it tests.
- Step 5, after the review: `DESIGN.md` also names Git's default install folder.
- Follow-ups: B-5, B-6

### Review

- 1 Blocker, 3 Should — 4 fixed · 4 Nit
- Break review: 1 found by it alone
- Re-review of the fixes: 0 Blocker, 1 Should — 1 fixed · 1 Nit
- Recommended a · choices taken: all easy to undo
