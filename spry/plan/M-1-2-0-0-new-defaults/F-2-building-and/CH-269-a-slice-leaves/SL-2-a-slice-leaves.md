---
id: SL-2
title: A slice leaves alone what was there before it, and a merge finishes in any worktree
state: closed
owner: Chetan Verma
planned_by: chetanism
audience: 8
covers: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6]
estimate_lines: 110
risk: an interface others use — what a step commits and publishes in every project
branch: sl-2-a-slice-leaves
pr: 207
closed: 2026-12-30
blocked_by: []
related: []
---
# SL-2 · A slice leaves alone what was there before it, and a merge finishes in any worktree

## Work order

### Summary

- The claim writes down the untracked files already in the tree. The step's commit, `publish` and `next` leave those out and name them.
- `merge-finish` finishes when another worktree holds the main branch.
- Ships as 0.154.3, one changelog entry offered alone, with nothing to adapt or migrate.

### Steps

#### Step 1 · What was untracked before the claim is not the slice's

Covers: AC-1, AC-2, AC-3, AC-4, AC-5

- `src/spry/slice.py` — `before_record(project, branch)`: writes this checkout's `.spry/before.json`, `{branch: [paths]}`: every untracked,
  not ignored file outside `spry/`; branches gone from the clone are dropped. `left_out(project)`: the current branch's recorded paths
  still untracked. No file, a broken one, or a branch not in it → `[]`, today's behaviour. Paths are read with `-z`, so a name with a
  space or an accent is matched; `step_paths` and `tree_changes` change to `-z` too.
- `src/spry/slice.py` — `step_paths` and `tree_changes` drop `left_out`. `step_command --commit` stages all but those: `git add -A` with
  the exclusions as literal pathspecs, read from stdin, so a long list never meets the argument limit. After its commit, and in
  `publish` before its first commit, one line:
  `– left out, here before the slice (the checks ran with them there): a, b — git add takes one in`; over ten, the first ten, how many more, and
  `.spry/before.json`. `src/spry/conduct.py`, stage `commit documents`, prints it too.
- `src/spry/plan.py` — `before_record` is called by `claim`'s local path and by `switch_to_claim`, when they switch: so by `claim` on both its
  paths and by `claim --take-stale`. `brief_close` counts `tree_changes`.
- `src/spry/slice.py` — `take` calls it when it takes a slice in a checkout that has no record for the branch: a builder elsewhere.
- `src/spry/hooks.py` — `next_commits` is true only on a slice's own branch, as its docstring says: the first `next --claim` commits
  nothing. It reads `step_paths`, so a file left out no longer counts.
- `tests/test_slice.py` — `CH-269/AC-1` to `AC-4`, against real git in its step and publish fixtures; AC-2 also with a name holding a space
  and an accent, and after `take` in a second clone. `tests/test_next.py` — AC-2 at `commit documents`. `tests/test_plan.py` — the record after
  `claim --take-stale`, and none after `--no-switch`.
- `tests/test_hooks.py` — `CH-269/AC-5`: on the main branch, and on a slice's branch with only a left-out file, `next` goes through; with
  code changed it is still refused. `test_a_long_check_runs_in_the_background` moves to a slice's branch for its `next` case.

#### Step 2 · A merge finishes where another worktree holds the main branch

Covers: AC-6

- `src/spry/merge.py` — `merge_update_main`: a worktree with a home branch goes home, as today. Otherwise, when `git_worktrees` shows the
  main branch checked out at another path, this tree goes to `origin/<main>` on no branch (`checkout --detach`). Otherwise checkout and
  fast-forward, as today. A failed fetch or checkout still stops with `✗`.
- `src/spry/merge.py` — `merge_after` then says `✓ at origin/<main> <sha>, on no branch: <path> holds <main>, and is not updated`. Not a `!`
  line: under `merge.ask: full` that would stop the next merge. The tables' push is `HEAD:<main>` already, and works from there.
- `plugins/spry/process/merging.md` step 8 — the same, by hand. The file is at its line budget: words are cut, no line is added.
- `src/spry/plan.py` — `claim`'s local path cuts from `origin/<main>`, as last fetched, when the local main branch is an ancestor of it: the
  main branch another worktree holds is behind after the merge, and the next slice would start without it. Ahead or apart → local, as today.
- `tests/test_merge.py` — `CH-269/AC-6`: the finish fixture with a second worktree on the main branch: exit 0, HEAD is `origin/main`, the
  slice's branch is gone, the other worktree's HEAD and files are unchanged, the tables are pushed. The same with a `worktrees` block and a
  worktree spry did not make, which stops today too. Then a claim from there: its branch holds the merged commit.

#### Step 3 · Release 0.154.3

Covers: —

- `plugins/spry/CHANGELOG.md` — `### CH-269`, offered alone, since `process/merging.md` changes: Why says a step's commit took such files
  until now; Adapt and Migrate, nothing.
- `spry/knowledge/glossary.md` — `Slice`, `Step` and `Claim`.
- `src/spry/head.py`, the three `plugin.json`, `plugins/spry/process/templates/spry.config.json` — version and baseline; the tool rebuilt.
- `DESIGN.md` (steps; worktrees), at its line budget, and the site's page on building a slice — what a slice leaves out, and where a merge ends.

### Must not

- A new file made after the claim is never left out in silence: only names written down at the claim are.
- `spry/process/` and `spry/tool/` stay as 0.154.2 wrote them (`AGENTS.md`).
- [SEC-1](../../../../knowledge/security.md): no pilot is named, in the entry or the pull request.

### Conflict check

- Checked 2026-12-30 against: CH-269, CH-268, SL-1, F-1, checked with these files in view

### Choices taken

- No setting for it: leaving a file out is a repair, and a project that wants one in runs `git add`. A setting would keep the leak as a choice.
- Files are told apart by name at the claim, not by age or by asking: a new file made later is the slice's, as today. Where no claim switched
  the checkout, another clone or worktree or `--no-switch`, there are no names: a file last touched before the checkout first came to the
  branch is taken as older, and one touched in that second or since as the slice's. So is a file in a folder that was ignored at the claim.
- A new file under `spry/` is still taken, as the plan has to be published whole.
- After the merge the tree is on no branch, not on a new resting branch: nothing to clean up, and the next claim starts from `origin/<main>`.
- The other worktree is named and not updated: someone may be working in it.
- The checks still see the files left out, so a step that needs one passes here and could fail elsewhere. The line says so at each commit;
  hiding a person's files while checks run was the other way.
- A plain `git commit` of documents that also runs `git add` is still refused while a left-out file is there: that command could take it.

### Design review

- 0 Blocker, 9 Should — 0 asked

## Close summary

### What changed

- `src/spry/slice.py` — `slice_paths` reads with `-z` too, or a file with an accent in its name was listed twice.
- `src/spry/plan.py` — `switch_to_claim` writes nothing down when the tree is already on the branch: files made since the claim would have
  been taken for older ones.
- After the review: a claim also writes down the ignored files, since a slice may stop ignoring one; `next` and `take` write down what is older
  where no claim switched the checkout; the build's own commit (`src/spry/quick.py`) leaves such files out; a step with nothing else to commit names them.
- After the review: `claim` starts from `origin/<main>` and says so when another worktree holds a main branch that has moved apart; the
  plan had left that one local.
- `src/spry/merge.py` — a failed fetch stops the merge's last part with `✗` in every folder; before, it went on with what was last fetched.
- `src/spry/worktree.py` — `own_branch`, which `worktree home` and the merge share.
- `site/guides/team.html`, `site/guides/closing.html` — where a merge ends in a worktree made by hand; the plan named one page.
- This slice's own branch was cut from a main branch that was behind, and held no plan: the fault step 2 mends. Brought up to date by hand.
- Follow-ups: B-1

### Review

- 0 Blocker, 9 Should — 9 fixed · 4 Nit
- Break review: 3 found by it alone
- Re-review of the fixes: 1 Blocker, 2 Should — 3 fixed · 2 Nit; the Blocker, a folder holding only an ignored file kept whole out of the
  slice, is pinned by a test of its own
- Recommended a · choices taken: all easy to undo
