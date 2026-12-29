---
title: Testing beyond the slice
summary: The whole suite on purpose, fewer tests with nothing lost — both report only, never fix — and how a manual check is logged.
audience: 8
---
# Testing beyond the slice

Run by `test-all` and `test-review`. A slice runs only the tests its change affects; these cover
the rest — a seeded walk over a real instance is the QA add-on's, `spry-qa`. **Both report;
neither fixes.** A finding becomes a bug or task the person approves.

## Full suite

Only when a person asks. After a change to dependencies or to build or test configuration — where
the affected-only run cannot tell what is affected — offer it in one line. Never as a routine step
of a slice or a merge: CI runs the full suite on the main branch and nightly.

1. **Say what will run**, in one line: which parts, and whether the stack comes up. If the
   working tree has uncommitted changes, say so — the result is for the tree, not the last commit.
2. **Parts** come from `tests.parts` in config — `[{"name", "run", "stack"}]` — or, when absent,
   one part `all` running `tests.all`. A name given to the skill runs only that part.
3. **Cheapest first, timed each** (`time`), each part's output kept in `.spry/test-all/<part>.log`, then:
   - `python3 spry/tool/spry.py check` first — a broken tree fails CI as surely as a red test;
   - before the first part with `"stack": true`: run `stack.running`. Already up → use it and
     leave it up. Not up → `stack.up`, and note that this run started it;
   - after the last part: `stack.down` — **only if this run started it, and always then**, even
     after a failure. Never remove volumes or data.
4. **Keep going after a failure**, so one run names every broken thing. Exception: a failed
   `stack.up` skips the parts that need it.
5. **Slowest:** `python3 spry/tool/spry.py tests --slowest --limit 5` when `tests.junit` is set;
   otherwise the runner's own summary.
6. **Report:**

   ```
   test-all — 4m 12s
   check        ok        2s
   unit         ok       41s
   integration  FAILED 3m 20s  2 of 164
     - <file> › <test name, with its S-n/AC-n>: <first line of the assertion>
   slowest
     38s  <file>
   ```

   - **A failure:** name it and say whether it looks like this branch or something older. Stop.
   - **Slow:** a part over 60s, or one file over a quarter of its part, is a finding.
   - **Flaky:** fails, then passes when that file alone is re-run once — a finding, never a pass.
   - **Grown:** each `!` from `tests --record` — a slow test file, a package that loads more than it tests.

Never: edit code or tests; skip, retry or quarantine to get green; stop a stack this run did not
start; leave one it did start running.

## Test review

Fewer tests, nothing they notice lost. Each merge it finds becomes a task; this edits nothing.

1. **Scope:** a package, folder, feature or file — `$ARGUMENTS`, else ask, offering the slowest
   (`spry.py tests --slowest` when `tests.junit` is set). Never the whole repository in one run.
2. **Read** the scope's test files and the code they import. A candidate group is one of the
   *Test kinds* in `slicing.md` (`spry.py kit proc slicing "Test kinds"`), which a plan is shaped against.
   Not a candidate: tests citing one criterion that check different behaviour — coverage; say how many.
3. **What a merge keeps:** every criterion ID, in the name; every assertion, or one equal or
   stronger; the same files — within one, or into one that already exists, so the code before can
   be compared. A merge that needs a weaker assertion is not offered.
4. **Report** (chat rules): per group — the file, tests → 1, its kind, lines saved, seconds saved
   when JUnit says. Then totals, and the scope's guards `spry/baseline.json` lists (no test
   noticed them on main): a test each. `ASK` all · named · none.
5. **On a yes:** a task (`proc --for task`) with the groups as its steps, `tidy: tests`, built as any slice. At
   close, `spry.py tidy merge <SL>` (falsify's coverage commands; `--also <files>` for tests whose
   code others now test): the old tests run where the branch began, the new ones now; every line,
   branch and function the old ran, the new must. Each old assertion is found word for word or
   listed to read, as is each table test changed. It writes `### Equivalence`; the reviewer ticks
   each item read as the same or stricter. Anything lost or unticked, `merge-check` blocks.

Never: edit a test here; offer a merge that drops an ID or an assertion; call lines saved coverage
kept — only `tidy-merge` says that.

## The check log

- One row per scenario run in `## Check log`, appended, never edited:
  `| date | scenario | build | who | pass / fail | notes |`. `scenario` is its ID, and the run counts
  for every criterion it covers; `AC-n` there runs the whole criterion; `check` fails on a name no
  scenario has. A log with an `AC` column, scenarios named by name, still reads. `build` is what was
  tested: a version, a commit, a deploy.
- A `fail` names what happened in its notes; a result nobody can act on is no run.
- **The latest run of each scenario decides.** A criterion fails while the latest run of any
  scenario covering it failed — a whole-criterion row resets them all — and a `fail` un-proves it
  even where a test passes; record a bug (`/spry:bug`) and put its ID in the notes.
- **What to test next** is the QA page of `spry serve` (`/-/qa`): ready to test, failing, run again
  (built since its last pass), needs scenarios, a test proves it, waiting, then each ready story.
- **A criterion reworded under its scenarios:** `check --base` names each scenario and check-log row
  that relied on the old wording, in any story's `checks.md`, and is as it was where the branch
  started. Re-read them in the same PR: a scenario changed to fit is off the list, and a run logged
  since the branch started takes them all off. A warning that stays is accepted at merge.
- `## Runs under writ`, in a project adopted from writ, is a record of runs before spry. It
  proves nothing and is never appended to.
