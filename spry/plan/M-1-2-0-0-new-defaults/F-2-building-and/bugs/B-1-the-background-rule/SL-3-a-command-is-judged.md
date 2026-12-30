---
id: SL-3
title: A command is judged by what it runs, and a commit by the branch it lands on
state: closed
owner: Chetan Verma
planned_by: chetanism
audience: 8
covers: []
estimate_lines: 170
risk: an interface others use — which of the agent's commands are refused in every project
branch: sl-3-a-command-is-judged
pr: 208
closed: 2026-12-30
blocked_by: []
related: []
---
# SL-3 · A command is judged by what it runs, and a commit by the branch it lands on

## Work order

### Summary

- `long_checks` and `step_commit` look at what a command runs. Quoted text it only writes, prints or searches for no longer counts.
- `step_commit` judges a commit by the checkout it lands in, and leaves another repository's alone.
- Ships as 0.154.4 (CH-270), one line under *Taken with the tool*: nothing to adapt or migrate.

### Steps

#### Step 1 · Text a command only mentions is not run

Covers: —

- `tests/test_hooks.py` — first, `B-1/K-1`: a table of commands that run a check, each refused today and after. Plain; after `&&`, `;`, a pipe
  or a closed heredoc; on the line that opens one; in `$(…)`, backticks, `(…)`, `if` and `for`; `$(…)` inside double quotes and in the
  body of an unquoted heredoc; after `timeout 900`; through `bash -c`, `/bin/bash -c`, `env bash -c`, `bash <<'X'`, `… | bash` and `git rebase -x`;
  between two `it\'s`; in `$(…)` between two apostrophes of an unquoted heredoc; after `${x#y}`; in a `case`; an unclosed quote.
- `src/spry/hooks.py` — `command_run(command: str) -> tuple[str, bool]`: the command with what it does not run blanked, and whether it was
  read; the patterns there now read that text. One pass over the characters, following nesting. Blanked, its newlines kept:
  - a comment: `#` at the start of a word, to the end of the line;
  - a heredoc's body. With an unquoted delimiter its substitutions stay, and quotes in it mean nothing. `<<<` opens no heredoc;
  - a quoted string holding white space, which becomes `'…'`. In a double-quoted one the substitutions stay. A quoted word without white
    space stays, as it may be the tool's path, and so does a quoted folder after `cd` or `git -C`.
  - A backslash makes the next character text, outside quotes and inside `"…"` and `$'…'`, not inside `'…'`.
- The same function returns the command **unchanged** and `False`, so it is judged as today, when it cannot be read to its end (a quote,
  `(` or heredoc left open, a `)` never opened), or when what is left holds a program that runs text. That is a whole word whose last path
  part is `sh`, `bash`, `zsh`, `dash`, `ksh`, `fish`, `eval`, `source`, `xargs`, `parallel`, `ssh`, `su`, `watch`, `tmux`, `screen`, `script`,
  `trap` or `foreach`; `.` as a command's first word; `git rebase` with `-x` or `--exec`. So `/bin/bash` counts, `check.sh` does not. It never raises.
- `src/spry/hooks.py` — `hook_long_checks` and `hook_step_commit` call it once, on the command they are given, and pass the result on;
  `long_check` and `next_commits` keep their signatures. `FOLDS` and `COMMIT_TAKES_MORE` read the result too, so a message that says
  `--amend` or `git add` decides nothing.
- `tests/test_hooks.py` — `B-1`: what now passes, through the hook: a quoted heredoc written to a file, one written to `check.sh`, one given to `python3 -`, `<<-` with
  tabs, `git commit -m "$(cat <<'EOF' … EOF)"` with an apostrophe in it, a quoted argument of `grep`, `echo` and
  `git commit -m`, escaped backticks in a message, a comment.
- `tests/test_slice.py` — in the fixture of `test_the_hook_sends_a_code_commit_to_the_tool`: a heredoc and a `grep` that mention a commit pass;
  `git commit -m 'see --amend'` with code staged is refused.

#### Step 2 · A commit in another repository is left alone

Covers: —

- `tests/test_slice.py` — first, `B-1/K-2`, same fixture: with code staged, `git commit`, `cd src && git commit` and `git -C src commit` are
  refused today and after.
- `src/spry/hooks.py` — `commit_folders(ran: str, read: bool, cwd: str) -> list[str | None]`: for each `git commit` in the command, the folder it runs
  in: `cwd`, moved by each `cd` before it that is a command's first word, then by its `-C`s; quotes are taken off and `~` is expanded. A `cd` in
  a `(…)`, `$(…)` or backticks that closed before the commit does not move it. `None`, not known: the command was not read; a folder that does not
  exist, holds `$`, a backtick or `*`, or is `-`; a `cd` with no argument or after `||`; `pushd` or `popd` before it.
- `src/spry/hooks.py` — `GIT_COMMIT` takes a quoted value after `-C` and `-c`; the `git add` in `COMMIT_TAKES_MORE` takes the same options.
- `src/spry/hooks.py` — `hook_step_commit` judges each folder's checkout, and refuses when one of them would be refused. Not known, or
  the same `--show-toplevel` as `project.root` → this checkout, as today. Another checkout of the same repository (the same
  `--path-format=absolute --git-common-dir`) → that one's branch and files, by a `Project` at the same path inside it; no `spry/spry.config.json` there → let through.
  Another repository, or no repository → let through. Git is asked only when a folder differs from `cwd`.
- `plugins/spry/hooks/hooks.json` — `step_commit` also starts on `Bash(git -C *)`: Claude Code does not match `git -C x commit` with
  `Bash(git commit *)`, so today such a commit is judged only when something else in the command starts the hook.
- `tests/test_slice.py` — `B-1`: with code staged here, a commit in a second repository passes by `cd … &&`, `git -C` and `(cd …; …)`, its path
  plain, quoted, and quoted with a space; one there followed by one here is refused. Refused as today: `cd "$X" && git commit`, `(cd ../other); git
  commit`, and a script holding `cd ../other` run by `bash` before a `git commit`. From a checkout on the main branch, with new code in the slice's
  worktree, `git -C <it> add -A && git -C <it> commit` is refused.

#### Step 3 · Release 0.154.4

Covers: —

- `plugins/spry/CHANGELOG.md` — `## 0.154.4 · <date>`, *Taken with the tool*: one line, CH-270.
- `src/spry/head.py`, the three `plugin.json`, `plugins/spry/process/templates/spry.config.json` — version and baseline; the tool rebuilt.
- `DESIGN.md`, the hooks table — the `step_commit` and `long_checks` rows, within their lines: the file is at its budget.
- `site/design/hooks.html`, `site/reference/config.html` — the same two rows, in a newcomer's words.

### Must not

- A command spry cannot read is never let through for that reason: it is judged as today.
- `spry/process/` and `spry/tool/` stay as 0.154.3 wrote them (`AGENTS.md`).
- [CON-1](../../../../../knowledge/constraints.md): the standard library only, on Python 3.10.
- [SEC-1](../../../../../knowledge/security.md): no pilot is named, in the entry or the pull request.

### Conflict check

- Checked 2026-12-30 against: B-1, F-2, CH-269, SL-2, CH-268, glossary, security, constraints, decisions, checked with these files in view

### Choices taken

- What does not run is blanked and today's patterns stay, rather than reading the command into words: a command that cannot be read is
  then judged as today. Quoted text given to a program not on the list is let through.
- Neither reader the tool has is reused: `pace_segments` misreads nesting, and the `shlex` in `merge_target` loses where things stand.
- A commit whose folder spry cannot tell is refused, as today, rather than let through.
- A script written and run in one command, by its own path or as Python, is no longer refused for a check inside it: only a program on
  the list brings the whole text back. The cost is a call that may reach its 10-minute limit; `merge-check` still sees the commits.
- A commit from one folder of the project to another is judged by the branch it lands on. Today it is judged by the branch of the folder it
  was typed in, so code could go by hand onto a slice built elsewhere.
- `link_fields` and `merge` keep reading the text. The first needs the quoted script of a `sed`; the second guards the merge, and nobody has
  met this fault there.
- No setting: each hook can already be turned off by its name.

### Design review

- 0 Blocker, 9 Should — 0 asked

## Close summary

### What changed

- `src/spry/hooks.py` grew by about 360 lines; the plan estimated 170 for the slice. Following a shell's nesting took two readers:
  `CommandReader` for what runs, and `ShellFrame` with `end_command` for the folder each commit runs in.
- `commit_folders` gives `None` in more cases than planned: a `cd` in a pipe, in the background, inside an `if`, a loop or another compound
  command, or after an `&&` whose first part may have failed; `chdir`; and a `cd` that is not a command's first word.
- `command_run` writes backticks back as `$(…)`, so that both readers follow one form of substitution.
- A heredoc whose delimiter holds a `$` or a backtick is not read: the command is judged as today.
- `GIT_OPTIONS` matches each `-C` or `-c` value once, so a long run of them cannot make the pattern slow.
- After the review: git is asked also when the commit runs in the folder the command was typed in, which can be a repository inside the
  project; the plan had left that out.
- After the review: `None` also for `cd -P`, `env -C`, a loop that holds a `cd`, and a command that sets `GIT_DIR` or `GIT_WORK_TREE`; a
  list ended by `&` moves nothing after it, and is not known after a compound command; `-C` follows links,
  except on Windows, where git does not.
- After the review: the list of programs that run text gains `csh`, `tcsh`, `ash`, `pwsh`, `flock` and `alias` (Chetan Verma, 2026-12-30), and
  a shell is known also as `$SHELL`, `\bash`, `bash.exe` or a quoted path with a space.

### Review

- 1 Blocker, 5 Should — 6 fixed · 6 Nit
- Break review: 2 found by it alone
- Re-review of the fixes: 0 Blocker, 1 Should — 1 fixed · 2 Nit; it also found other forms of two fixed findings, `env -iC` and a list with
  a compound command before `&`, fixed and tested with it. Nobody reviewed these last fixes.
- Recommended a · choices taken: all easy to undo
