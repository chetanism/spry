---
id: SL-12
title: Three rare spellings of a case still pass the merge guard
state: closed
owner: Chetan Verma
planned_by: Chetan Verma
audience: 8
covers: []
estimate_lines: 30
risk: permissions: the hooks that guard a merge and a commit
branch: sl-12-three-rare
pr: 220
closed: 2027-01-01
blocked_by: []
related: [SL-10, SL-11]
---
# SL-12 · Three rare spellings of a case still pass the merge guard

## Work order

### Summary

- spry's guards now look at a merge in three spellings they missed: a `case` broken over lines with a backslash, a list of words that holds `case`, and a file named `case`.
- A pattern named `cd` or `done` no longer changes the folder a commit is judged in, on a broken line too.
- The guards on a commit and on a long check read a broken line as Bash does too: `git \<newline>commit` and `spry.py \<newline> gate --full` are now seen, and
  `gate \<newline> --fast` is no longer refused by mistake.
- One release, 0.154.12, *Taken with the tool*.

### Steps

#### Step 1 · A broken line is joined, and a word that only looks like a case opens none

Covers: —

- `src/spry/hooks.py` (~25), in `CommandReader.code` and `CaseReader`; a command that cannot be read to its end still gives `Unread`, and is read by all its words:
  - A backslash and the line end after it are left out of what `code` gives, as Bash joins the two lines: `case\<newline>` is the word `case`, `gh pr mer\<newline>ge` is
    `merge`. The line break does not end a word, nor start one. A `;;` broken the same way still ends an arm: what `CaseReader.ends` gets as `following` passes over every broken line end.
    `word.replace("\\\n", "")`, for `glued`, has nothing left to do and goes.
  - `CaseReader.test: bool` — inside `[[ … ]]`: on at a `[[` where a command may start, off at the word `]]`. While on, no `case` opens, and `&&`, `||`, `(` and a line end do
    not make the next word a command. After `]]` a shell's own word may follow: `if [[ … ]] then`.
  - A `(` is a list of words (`words`, from SL-11) also anywhere inside `[[ … ]]`, and inside another list: `^((case|a)|b)$`. Not the `(` of `<(…)` or `>(…)`, which holds commands.
  - The word after a redirection (`<`, `>`, `>>`, `>&`, `&>`, `>|`) is a file, never a command: it opens no `case` and no `[[`. The `&` or `|` of such a sign does not
    make the next word a command; `CaseReader.ends` also gets the character `before`, to tell them.
  - After a list of words that is not empty, `<(…)` or `>(…)`, the next word is no command: `diff <(ls) case`, `x=(a) case c`, `!(case|a) !(case|c)`. After any other `(…)` it may be one,
    as today: `f() {`, `f!() {`, `if (true) then`, `for ((…)) do`.
- `plugins/spry/tool/spry.py` — rebuilt with `python3 src/build.py`: the tests and the demo read it, not `src/`.
- `tests/test_hooks.py` (tests, not counted), in the tables SL-10 and SL-11 wrote. Those marked *pin* pass today and must go on passing:
  - `B-9`, `test_a_merge_is_seen_wherever_a_command_holds_it`: the five commands of the bug's evidence; `gh pr mer\<newline>ge 5`; `(case $x in a) ls;\<newline>; b) gh pr merge 5;; esac)`;
    `[[ ( case == b ) ]]; (gh pr merge 5)`; `(if [[ a ]] then case $x in a) gh pr merge 5;; esac fi)` (zsh takes it, Bash 3.2 does not);
    and, each followed by `; ls a; (case $x in (a) gh pr merge 5;; esac)`: `> case`, `ls &> case`, `ls >& case`, `ls >| case`;
  - *pin*, the same table: `[[ $x =~ ^((case|a)|b)$ ]]; (gh pr merge 5)`, `[[ -e <(case $x in (a) gh pr merge 5;; esac) ]]`, `(case $x in [[) gh pr merge 5;; esac)`,
    `(if (true) then case $x in a) gh pr merge 5;; esac; fi)`, `(for ((i=0;i<3;i++)) do case $x in a) gh pr merge 5;; esac; done)`, `gh pr \<newline> merge \<newline> 5`,
    `(f!() { case $x in a) gh pr merge 5;; esac; }; f!)`, `ls &> [[; (case $x in (a) gh pr merge 5;; esac)`, `(ls 2>&1 | case $x in (a) gh pr merge 5;; esac)`;
  - `B-9`, `test_a_commit_beside_a_case_or_a_shift_is_judged_where_it_lands`: the two commands of the bug's evidence, and `git \<newline>commit -m x`, where `GIT_COMMIT` must find the commit;
  - `B-9`, `test_a_check_a_command_runs_is_refused_wherever_it_stands`: `python3 spry/tool/spry.py \<newline> gate --full`;
    `test_a_check_a_command_only_mentions_runs_at_once`: `python3 spry/tool/spry.py gate \<newline> --fast`;
  - `B-9/K-1`, `B-9/K-2`, `B-9/K-3`: rows these two tables already hold (beside and in a `case`; `case $x in a) cd spry;; esac`; `x=(case do done)`); the docstrings name them.

#### Step 2 · The release

Covers: —

- `plugins/spry/CHANGELOG.md` — 0.154.12, *Taken with the tool*: CH-280 for B-9; it names the commit and long-check guards too, as the *Summary* does.
- `src/spry/head.py`, the three `plugin.json`, `plugins/spry/process/templates/spry.config.json` (~5) — version, and baseline CH-280; the tool rebuilt again
  for the version; `tests/snapshots/cli.json` when it differs.
- `DESIGN.md` and the site: no sentence on the guards stops being true, so neither changes.

### Must not

- [SEC-1](../../../../../knowledge/security.md): no pilot is named, in the entry, a test or the pull request.
- `spry/process/` and `spry/tool/` stay as the last release wrote them (`AGENTS.md`).
- A merge, a commit or a long check that Bash would run, and that is refused today, is still refused (`gate \<newline> --fast` was refused by mistake); no assertion in `tests/test_hooks.py` is loosened.

### Demo

- `python3 tests/test_hooks.py -v` — the tests that name B-9 pass.
- `python3 -c "import sys; sys.path.insert(0, 'plugins/spry/tool'); import spry; print(spry.merge_target('diff <(ls) case; ls a; (case \$x in (a) gh pr merge 5;; esac)'))"` — `5`; it prints `False` today.

### Conflict check

- Checked 2027-01-01 against: B-9, B-8, B-5, SL-10 and SL-11 (closed; they wrote the reader this changes), F-2, security, conventions, no open slice, checked with these files in view

### Choices taken

- A broken line is joined for every guard and every word outside quotes, in a command that is followed, not only beside a `case`: it is what Bash does, and it is less code than marking the places. Not taken: removing
  the break only where the word `case` or a pattern is compared.
- A command Bash itself refuses, such as `<(ls) case $x in a) gh pr merge 5;; esac`, may now go unseen: it runs nothing.
- A `;;` broken with a backslash and a `case` inside `[[ ( … ) ]]` are fixed with the three, though B-9 does not name them: same cause, same lines.
- Left as today: a line broken inside double quotes, as in `"mer\<newline>ge"`, and one in a command that gives text to a program that runs it. B-9 names neither.

### Design review

- 0 Blocker, 4 Should — 0 asked

## Close summary

### What changed

- Step 1, from the review: the word after an empty array, `x=() case …`, is no command either; the plan said only a list that is not empty. Without it,
  `x=() [[ a; (case $x in (a) gh pr merge 5;; esac)`, seen in 0.154.11, was missed.
- Step 2, from the review: CH-280 says that beside `source` or `bash` the guards on a commit and on a long check still judge a command by all its words.
- Left, and new since 0.154.11: a merge after `[[<(ls)`, the `[[` glued to `<(`, in a `case` in parentheses, is missed. It is a typing mistake.
- Follow-ups: B-10

### Review

- 0 Blocker, 2 Should — 2 fixed · 4 Nit
- Re-review of the fixes: 0 Blocker, 0 Should — 0 fixed · 1 Nit, applied
- Break review: 4 found by it alone
- Recommended a · choices taken: all easy to undo
