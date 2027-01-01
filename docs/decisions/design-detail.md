---
title: DESIGN.md's detail, as of 0.154.0
summary: The edge cases, exact measures and pilot figures DESIGN.md §15, §16, §17 and §28 held until they were cut to their rules on 2026-12-29. Not kept up to date.
audience: 8
---
# DESIGN.md's detail, as of 0.154.0

Moved from `DESIGN.md` as it stood, unchanged, when four sections that were half of it were cut to their rules.
`DESIGN.md` says what spry is now; this says why an edge case is as it is, and what was measured. **It is not updated:** where
the two differ, `DESIGN.md` and the code are right. Section numbers (§n) are `DESIGN.md`'s.

## 15. Test speed

The rule: **a slow check runs only when its answer could have changed**, and the cheapest checks run
first so a slow one never runs only to be thrown away by a lint error.

- The interview captures the stack; each stack profile the project uses writes:
  - parallel test execution on by default;
  - an **affected-only** command used during a slice (`vitest --changed`, turbo filters,
    `pytest-testmon`, …);
  - the full suite on demand (`/spry:test-all`), and in CI on `main` and nightly under `ci.mode:
    full` — never by the agent as a routine step: not on a slice, not at close, not after a merge
    (the merge waits for CI on `main` only when `main` moved under the PR, and under light or off
    says to run `/spry:test-all`).
- **`gate`** runs `spry check` → `checks.fast` (format, lint, types, cheapest first) → affected
  tests. A red check does not stop the other quick ones, and the tests then do not run (`gate.keep_going`:
  `fast`, the default; `all` runs the tests anyway; `off` stops at the first failure); a failing test
  step stops the gate. Under `fast`, the checks usually done within `gate.quick` seconds (20; 0 is off)
  run first, and once one check is red those slower do not run: the fix makes their answer stale. A
  check's usual time is its median in the step log; one never timed runs, after the quick ones. `--force` runs
  them all in the order listed: the way out when a quick check needs what a slow one writes. **What passed does not
  run again on the same question.** Each step has a key: every file outside `checks.docs` (default `spry/**`,
  `**/*.md`) as git would commit it — so a commit changes nothing — the same of the commit where the branch
  began, the command and its folder, and the documents it lists as `inputs`. A green full gate is stamped
  with its steps' keys in `.spry/green` and the main checkout's `.spry/greens.json` (the last 50), so a pass in one
  worktree counts in another; while no key changes the gate runs `check` alone. A red or fast gate's green steps count
  too: a step whose last run in this checkout was green on its key is not run — the last run, here, since a step
  may read what another wrote. Never kept: a run that files changed under, or a checkout or stash of the whole tree (the gate names
  them, stamps nothing, exits 1), a step's own and related tests, `checks.generate`, and a step marked `reuse: false`,
  whose answer can change with no file changing (a scan; a check of the main branch's tip) — that one counts
  only inside a whole green, and its red runs again. `reuse: "commit"` is for one that reads commits: its pass is of one. A red
  forgets the code's stamps and that key's passes in every worktree; `--force` forgets them before it starts. Not in a key: ignored files, the environment,
  services, the main branch's tip, commit messages, edits inside a submodule, an edit undone before the run ends.
  On a branch that changed only documents since its merge base, only the steps that read one run; the green is stamped even when none did. When the
  affected tests fail on a timeout (`tests.retry_when`, on a line that is not a passed test) and `tests.retry`
  is set, the gate runs that once — the same tests with no parallelism — so load on a busy machine is not a
  red gate; a real failure fails both runs. A retry that passes without running every file — and, under a
  task runner, every task — that failed first leaves the gate red, naming them. With `tests.retry_files` (opt-in), a red affected run — or a step's related
  tests, when their command is the test runner itself — that provably finished reruns only the test files it named, through their falsify runners, whatever the
  failure: the summaries' count of failed files equals the files named — per failed task, when a
  task runner's totals account for every task — and every summary adds up to its total (a bail
  leaves it short); no marker says a run stopped early or failed outside a file; each name is one
  test file a falsify runner takes; and spry finds no second pass or bail in the command, the root
  and package scripts it names, the strings of a file it runs, or a failed package's script and
  config. What spry cannot read, the project vouches for by opting in. The rerun counts only if it
  ran every file it was given. Anything else takes the path above. The step's seconds are both attempts;
  its line adds `rerun` and, when green, `rescued`. A stack module supplies the summaries, the
  markers, its task runner's account and where a pass may hide; pytest's summary counts tests, not
  files, so a pytest red always takes the path above.
- **The load share**. A test run's time can go on loading code — a package's root
  imported by every test file, its whole graph loaded again per file — which no test case's time
  holds, so `tests.file_seconds` never sees it. A stack reads its runner's summary into seconds
  loading and seconds testing, by package (`load_split`; the ts stack reads vitest 4's summed
  phases and 5's shares alike, as the run's wall time split by each share, and skips a task turbo
  replayed from its cache). The gate's affected and related steps record their first run's split
  in the step-log line (`load`); each cold falsify run adds to its run's (`load`); `/spry:test-all`
  passes each part's kept output (`tests --record … --log <part>=<file>`). The last whole-suite run
  names each package whose loading is over `tests.load_ratio` × its testing (2; 0 is off) and over
  `tests.load_seconds` (20), with the stack's command for its heaviest imports; `tests --hold` keeps
  those already over in `spry/baseline.json` (`load_share`), each named only once its ratio grows by
  a fifth. The upkeep line and `pace` say the loading beside the testing. Setup and environment count
  as neither, so it errs low.
- **Test growth is the whole suite's to name, never a PR's**. A gate runs while other
  sessions load the machine, so a slice's own times say load as often as growth, and no one slice
  can act on them; a `!` there would also stop `merge.ask: full`. So `merge-check` says nothing of
  test times: `tests --record`, after `/spry:test-all`, prints each test file over
  `tests.file_seconds` and each package over `tests.load_ratio` as a `!` finding and keeps them on
  its step-log row, and `status --daily` lists the last run's since the person's mark. A JUnit
  report older than the run is not its: said, never read. pytest's dotted classes are summed into
  their file. Gates still record their timings and loading, for `pace`; `tests --hold` holds from the
  whole suite only, and belongs right after a quiet run.
- **A gate says where it is**. Before its steps it prints the time they usually take
  together, and before each step its name and its usual time: the median of that step's last five
  green runs in the step log (§17). A step never timed green, or one that runs given files, gets no
  estimate. Output is written line by line even into a pipe, so a gate run in the background shows
  each step as it starts and ends.
- **Heavy runs queue for a slot, in turn** (`checks.lock`, on by default).
  Sessions in separate worktrees that start a gate or a falsify run together fill a laptop's
  memory, and the timeouts that follow are retried. The gate's checks and tests and `falsify run`
  hold a slot for as long as they run — each slot a file in the system's temporary folder named
  after the clone's common git directory (`x.lock`, `x.lock.2`; `checks.lock_path` names another),
  so every worktree shares them. The system holds the lock, so it goes when the process dies. The
  default, `{"slots": "auto", "long": 15}`, gives one slot for every 4 cores and every 8 GiB, the
  fewer, from 1 to 4; `true` is one slot, `false` turns it off. A run whose usual time — the gate's
  step medians, the falsify estimate — is `long` minutes or more, or unknown, takes only the first
  slot, so a short run never waits behind a long one and two long ones never run together.
  - **In turn.** A waiting run writes `waiting_since` and the `lock` it waits for in its run file
    (below); a free slot goes to the run that has waited longest for that lock among those that may take it, so a run arriving now never
    takes a slot from one already in line, and a long run waiting for the first slot never holds
    back a short one that can take another. Each waiter writes how many slots it may take
    (`may_take`); a file without it, an older spry's, counts as the first slot only. A waiter touches
    its file every poll, and one untouched for 15 s — stopped with Ctrl-Z, hung — is passed over, so
    it never holds back a free slot.
  - A run that waits says once its place in line and who holds the slots; the wait is over before
    any command starts, so it never counts against a timeout, and the step log keeps it apart as
    `waited` (0 when the slot was free at the first try). Commands the run starts see
    `SPRY_LOCK_HELD`, and a spry started with it set runs directly. `spry check` and a gate
    skipped on its stamp never wait. spry orders the runs; worker counts stay the project's.
  - **Not between steps.** A long run is never paused for a short one: mid-step it still holds its
    database, ports and processes, and the `long` slot rule already keeps a slot for short runs.
  - **By hand too.** `spry.py heavy [--as <name>] -- <command>` runs a test file, a typecheck or the tests
    after a merge in the same line, shown in `runs`, and logs its name, result and seconds for `pace`. With `"untimed": "short"`, one never timed under its name takes any slot; the default, `"long"`, keeps it to the first.
- **A heavy run says how far it has got.** While a gate (fast or full) or a falsify run lasts, it keeps
  `.spry/runs/<pid>.json` in the main checkout up to date: what it is, its branch, its step and *k of n* (falsify's
  controls), the time left — the usual time of the step and of those after it, or of the controls left over the
  workers — and, while it waits for the lock, who holds it, its place in line and when it starts: each run ahead in
  turn takes the slot that frees first among those it may take, for its usual time, and the start is unknown once
  one time on the way is. A run holding a slot says which, when there is more than one. It is written when something
  changes, never on a timer: a reader works out the time since, and a step past its usual time is said. The file
  goes when the run ends; a reader removes one whose process is gone. `spry.py runs` lists them with the machine's
  load; `spry.py hook statusline` is Claude Code's status line — the session's folder, branch, model and context,
  the build here, the run in the session's folder, how many others, "machine busy" when the load passes the cores —
  and `statusline --install` sets it, per person, in the main checkout's `.claude/settings.local.json` with
  `refreshInterval: 5`, so it moves while the session waits. A status line already set is kept, in place of the
  session's line; `--remove` puts it back. A plugin cannot set the status line, and nothing else shows a background
  run without the agent reading it. The gate logs its estimate as `expected`.
- **A branch that changed only test files** (and documents) runs those files through their falsify
  runners instead of the affected tests — a test file cannot break another package's tests — and
  stamps green, marked `tests-only`, so it stands in for CI at a merge like any pass. It takes the
  long way when a changed file is not named as a test (`test_*.py`, `*_test.py`, `*.test.*`,
  `*.spec.*` — a conftest or a Go `_test.go` helper feeds tests that never name it), when any other
  file mentions one (a shared helper's importers), or when no runner takes one; `gate --full`
  always does. The changed tests get no quiet retry.
- **The main branch first**. A full `gate` and `falsify run` fetch the main branch before
  they start and, when it changed a file the branch changes, rebase onto it — merging.md step 5's
  own rule, applied before the run instead of sending the slice back after it. A fetch that
  fails or takes over a minute, a branch that is the main one, or no remote: the run goes on. With
  uncommitted changes it says so and goes on, never stashing them. A rebase that conflicts is undone,
  and the run stops with what to do; one that fails another way (an untracked file in the way,
  signing that would ask — it never gets a terminal, and has two minutes) is undone, said, and the
  run goes on. The gate on a PR's head that stands in for CI tests that exact commit: `merge-ready`'s
  never rebases, and merging.md step 1 runs `gate --no-pull`. After a rebase it says to push with
  `--force-with-lease`.
- **A red gate says why**. The full output of every failed step goes to `.spry/gate/last.log`
  and `last.json` (git-ignored, per checkout), and the **last line** the gate prints names the failing
  steps, the failing test files and the log — so `gate | tail -1` still shows the cause. Files are
  read from vitest, jest and pytest output as the runner printed them; any other runner gets the
  path only. While the red steps' keys, and what is not committed, are the same, the next gate does not run again:
  it shows that failure and says `--force` runs it. An output that looks like the machine
  (`tests.retry_when`, and `tests.load_when` — default `Failed to start forks worker`, a port in use,
  a refused connection, a missing command) is marked `load` and does run again. The record is per
  checkout. A full pass forgets the red; a fast pass forgets only the steps it ran. The first red
  since the last full pass on this branch is kept in `.spry/gate/first.log` too, and the last line
  names it once a later run failed another way: a rerun or a flaky test never loses the output that
  started it. A checkout outlives a slice, so a red on another branch starts its own. **`gate --failed`**
  reruns just the test files the red gate named, found in the project by their printed path and run
  through the falsify runners; it stamps nothing, so the full gate stays the proof. When every file
  passes it marks the test steps `cleared` — the full gate then runs on the same code — but a check
  that is still red stays red, and a named file it could not find (or a failing run) leaves the record
  as the red gate made it. Its passes never count as the step's: it runs other commands, and tests it passed went red again in the next full gate.
- **`tests.always`** — commands that run after the tests on every gate that runs tests, whatever code
  changed, and after the affected tests in CI: checks that read the whole code tree (banned words,
  licences), which the affected run picks up only when their own package changes.
- **`checks.generate`** — `{files, run}`: when the branch changed one of `files`, the full gate runs `run` after
  the checks — documents alone included — and is red if `files` then differ from what is committed.
- **`gate --fast`** runs `check` and `checks.fast` only, and stamps nothing — for each change while
  building, and for review fixes at close. It runs each `fix` in `checks.fast` on the files changed
  since `HEAD` first, as `step --commit` does, and names the files it changed. The full gate never
  changes a file: it is the record that the code as committed passes. The full gate runs once per slice, at close.
- **CI** follows `ci.mode`. **`light`**, the template's: one job a run, no install, about one
  billed minute — `check --base` on a PR, read-only; `issues --sync` on a push to the main branch; `index` once a day.
  The tests run in the local gate, and **the gate on the PR's head is the proof** `merge-ready` asks
  for: no `!`, no reason, no `--ci-local`; the squash's trailer says `CI: ci.mode light; gate green
  locally at <sha>`. The upkeep line says when the whole suite is due (7 days). **`off`**: no
  workflow; `merge-finish` refreshes the tables and syncs issues itself. **`full`** (no `ci` key reads
  as this): the gate's order in CI — `check` (which also prints `changed --base` → `code=true|false`),
  then fast checks, then tests, the last two only when `code` is true — and a run that never started
  is stood in for by the gate, accepted at the ask. An adopted project's workflow is merged
  into, never replaced. Slice close pushes twice: once for the review, once at its end.
- **`spry/gate`**: a full gate on a clean tree whose commit is on GitHub posts its result
  as that commit status through `gh api` — no minutes, shown on the PR. `merge-ready` takes a green
  one on the PR's head as the gate, so a closer on another machine does not run it again; `publish
  ready` posts it after the close's push, and `merge-finish` under light or off refuses without it or
  a local green stamp. It is not a CI check: `ci_state` leaves it out. A status is a record, not a lock.
- `spry tests --slowest` reads JUnit XML and names the slowest tests.
- `test-all` runs the whole suite on demand, part by part (`tests.parts`), starting the local
  services (`stack`) only when they are down and stopping only what it started. Report only.
  It records its total and each part's in the step log, with the number of test files, for the
  upkeep line (§28): `spry tests --record <part>=<seconds> …`.

### Steps — one slice for a story, built in steps

Purpose: pay a slice's fixed costs once per story, not once per slice, while keeping one task in
the agent's hands and in each reviewer's scope at a time. A slice pays the same costs whatever its
size: a work order, a claim, a draft PR, a review agent, falsify, a full gate, two CI runs and a
merge wait. In the pilots, checks took 19–26% of active time, review agents 17–19%, and waiting on
the person took up to half of the merge phase (§17). Falsify costs the same in either mode, since
it grows with the guards a diff adds, not with the number of slices.

- **One kind of slice, and one way to build it**. A slice holds one or more steps, and
  its work order has `### Steps` even for one. The story is planned as steps (a title, the
  criteria each covers, one visible change each, in build order). Then consecutive steps are
  packed into the fewest slices that fit `slices.steps.max` (default 5) and
  `slices.steps.max_lines` (default 800 lines of code; tests, documents and `checks.generated`
  files left out; `0` turns it off). Tests are left out: with 0.76–0.95 test
  lines a source line, a cap on every line halved the code a slice could hold and pushed against
  writing tests. With `slices.steps.step_lines` set (default `0`, off), each step
  is also kept under that many lines — the size one reviewer reads. Steps that could be built at
  the same time by different people go into different slices, so the slices can run side by side.
  - **Sized by a recorded, corrected estimate**. Each step is proposed with its
    files and a rough size each, and a ripple line for anything it removes or renames — its
    references and the tests that name it; pulse-v2's estimates had run 1.2–3.1× low, most where a
    step removed something. The steps' sum is `estimate_lines:` in the slice's front matter, set
    once (`check --base` refuses a branch that changes it on a slice past `planned`, an empty one given a value included), so the record
    compares the guess with what was built. `brief <story|task|bug>` prints the median of code
    built ÷ `estimate_lines` over the last 30 closed slices with an estimate of 100 or more —
    from git and the committed slice files, so every clone reads the same — and the slicer packs
    by the estimate times it; under 10 such slices there is no multiplier. A slice built over the
    cap stays a `!` at the merge: no hard cap, since a story can have a step that cannot be cut.
  - **`slices.steps.max: 1` is what `split` was:** every change its own slice and pull request.
    It is a size, not a second procedure — the step is still committed by the tool after its
    checks, and read by one reviewer (`step --ranges` prints one line for a slice of one step, and a
    *one reviewer* line for one of up to `slices.steps.one_reviewer` steps).
  - **Why the mode went.** Two procedures cost a dozen asides in `slicing.md` (*a steps slice
    instead…*) and a *Steps* section that restated *Close* "with three differences"; an agent in
    either mode read both. The rules that held only in steps mode — the tool commits, the
    formatter runs first, the fast gate cannot be skipped, the session stops between steps when
    it has grown — were the ones a split slice kept breaking by hand (§17: the full gate failed
    in 40% of slices). And the measured cost per line fell with size up to the cap.
  - **A work order from before steps:** one with `### Plan` and no `### Steps` is one step, committed by
    hand and read by one reviewer; `check` and `merge-check` take it as they did.
- **The work order holds what the diff cannot show**. `### Steps` holds the plan. Each
  `#### Step <k> · <title>` has a `Covers:` line (the slice's criteria it covers, or `—` for a
  step that only prepares) and one bullet per file: its contract — the names and shapes it adds, an
  invariant of that file, the existing code it builds on — not its implementation in English. A
  test file is a file of its step: the criterion, its layer, and the test, table or fixture it
  joins; a new test file or a new start (app, database, server) says why. A rule only one file
  could break is in its step; one the whole slice could, in `### Must not`. `check` refuses steps that are not
  numbered from 1, more steps than `slices.steps.max`, a criterion that is in `covers` but in no
  step, and a step that covers a criterion outside `covers`.
- **One commit per step, made by the tool.** `spry.py slice step SL-<n>` prints the next step (its
  title, covers and plan), worked out from the commits already on the branch. So a new session
  or a compacted context continues where the last one stopped, and nothing depends on the agent
  remembering. `spry.py slice step SL-<n> --commit` runs `gate --fast` and commits the working tree as
  `SL-<n> step <k>: <title>` with the trailer `Step: SL-<n>/<k>`. It refuses when the fast gate is
  red, when nothing changed, or when step `k` is already committed. Commits that change only
  documents (the work order, the close summary) carry no trailer.
- **Checked, not written:**
  - `check --base`, run locally on the slice's branch, warns about a code commit with no `Step:`
    trailer that is not a `fixup!` of a step commit, and about steps committed out of order or
    twice. CI checks out a detached merge ref, so it never sees these; `merge-check` does.
  - `check` warns about a `slices.mode` left in the config, and says what replaces it.
  - `merge-check` blocks unless every step has exactly one commit, in order, with no `fixup!` left.
  - A slice over `slices.steps.max_lines` at close is listed in the merge's ask, for the person to
    accept, as survivors are. So is each step whose commit is over `slices.steps.step_lines`
   , and `step --commit` names it the moment it is made, while it can still be split. Files matching `checks.generated` (a client, a schema dump, a lock
    file) are not counted: their lines are printed beside the size, never silently dropped.
  - The `session` hook (§18) names the step the branch is on. A `step_commit` hook, filtered to
    `Bash(git commit *)` on a steps branch, refuses a commit without the trailer and names
    `spry.py slice step --commit`. As with every hook, it fails open, and the rule stays in `check` and
    `merge-check`.
- **A red the tool can mend, it mends**. A `checks.fast` entry may carry `fix`, the same
  tool in write mode: the formatter's. `step --commit` runs every `fix` on the step's files
  (`{files}`) **before** the fast gate, and names the files that changed: a fault the tool
  can mend never turns a check red, and the gate runs once. A red check without one (lint,
  types) refuses the commit as before — with the step's files already formatted; a `fix` that
  fails is said and left to its check. No `fix`, no change: that is the switch. `gate` never does.
- **The rules that fail most are shown before the code is written**. `brief --as
  slice-build` and `--as slice-open` list up to six rules that turned a check red in three or
  more of the step log's newest 400 gates — `lint unicorn(consistent-function-scoping) — 44 red
  gates`.
- **A step's own tests, by a switch**. With `slices.steps.tests` on, `step --commit` runs
  the test files the step added or changed, after the fast checks and through their
  `falsify.runners`, as the step `step tests`. A red one refuses the commit and names the file,
  and `gate --failed` reruns it. Not a file matching `slices.steps.tests_skip`, where a project lists
  the tests that need the stack. A file no runner takes is left to the gate and named; no runners at
  all refuses the commit. Off by default.
- **The tests related to a step's code, by a command**. The step's own tests miss the
  existing ones of the code it changed: in one project 43 of 53 red full gates were such tests.
  `slices.steps.related` is the runner's related-tests command with `{files}` (`vitest related
  --run`, `jest --findRelatedTests`). `step --commit` runs it on the step's changed source files —
  not test files, documents or `checks.generated` — as the step `related tests`, after the step's
  tests, timed apart so `pace` can weigh it. A red one refuses the commit. Empty by default: the
  runner decides what is related, and a widely imported module can select most of the suite. With
  `slices.steps.tests_at: "last"` both kinds run once, at the last step, over all the slice changed.
- **Tests once per story.** Each step runs `gate --fast` (lint, types, no tests). The affected
  tests run while building only when their answer is needed, as today. The full gate and falsify
  run once, at close, on the whole slice. Pushes happen only at close — for the review, and at its
  end with `--force-with-lease` after the fixups are folded in — so CI runs twice per slice rather
  than twice per step.
- **Review, step by step — above three steps.** A slice of up to `slices.steps.one_reviewer` steps
  (3) has one reviewer for the whole diff: with that few, one reader sees each seam from both sides,
  and a two-step slice cost three agents for it. `step --ranges` then prints one
  *one reviewer* line and each step's commit, for a fix's `--fixup`. Above the number, `/spry:review` starts one fresh agent per
  step, all in parallel. Each gets only its step's diff, plan and criteria, and the slice's `Must not`. One more reads the
  whole diff for the **seams** only: what one step relies on from another. `spry.py slice step SL-<n> --ranges` gives each agent its diff, from `origin/<branch>` when the
  branch is not checked out, since a reviewer never switches branch. Findings are verified and merged
  into the usual single ask (`reviewing.md`). Nits are not posted inline: one collapsed list in the
  review's body, applied or left by the author without an ask, and kept apart in the count line —
  `<n> Blocker, <n> Should — <n> fixed · <n> Nit` — so a Nit left is never a rejection
  (`review-check` refuses an inline one). There is one fix wave: the accepted findings fixed once,
  then one re-review of the fixes' diff alone; what still stands goes to the merge ask or a
  follow-up item, and a finding outside the slice's criteria is a follow-up at once.
  Accepted fixes are `git commit --fixup=<step commit>`, and so are tests added for falsify survivors. Never `--squash`: it buries the
  `Step:` trailer. `step --squash` folds the fixups in (an autosquash rebase, undone if it stops) before the gate, so every step is one
  clean commit for a person who reads the PR by commits; falsify's keys, by file and line at `HEAD`, are left alone.
- **A reader who only breaks it,** by a switch (`slices.break_review`: `risk` or `always`), beside the others: `brief --break` gives it what was
  asked and the diff, never the work order. One who holds the plan trusts it, and misses what the plan left out. `slices.review_effort`
  starts every reviewer higher than the session that builds: two readings find different faults, and a harder one more of the serious.
- **The PR and the merge.** `pr-body` lists the steps under *For the reviewer*, each linked to its
  commit. The merge stays a squash: every commit on the main branch passed the full gate, so
  bisect never stops on a commit that only passed `gate --fast`. `merge-message` adds the step
  titles to the body.
- **Pace** (§17) reads a slice of many steps like any other. The config commit that turns the mode on is a
  dated change, so the page compares slices before and after it. The review-agent flag allows
  one agent a step only above `slices.steps.one_reviewer` steps.
- **What it costs, and when not to use it:**
  - A larger PR for a person to read. The cap and the step commits limit this.
  - A branch that lives longer, with more rebases. Use the mode for stories whose files no open
    slice touches (`spry.py plan related`).
  - Nothing reaches the main branch until the last step, so it is wrong for a story whose parts
    should ship separately.
  - The agent holds one story in context for longer; pace's flag for compactions shows a cap too high.
- **A whole story as one slice, by a switch** (`slices.story.whole`, `whole.md`). Planning a story ends
  with its one slice, the steps written while the code is in view and read by the plan's reviewer. One
  session claims, publishes and builds it, one closes it with one reviewer and one gate: each slice costs
  all four whatever its size, and reads again what the last one read. `whole()` is read from the plan,
  never recorded: the item's only slice, covering every criterion. A work order that differs from the main
  branch's is shown before it is published. Split only when a part ships first, two build at once, or a cap
  is passed (`slices.story.max_lines`, `max_steps`). `test_all`: `tests --all` once before the merge, for a test the gate's affected run cannot see.

### Design review — the work order read before any code

> On for every slice but a light one (§25), or with `slices.design_review: "risk"` for risky ones only.
> `risk()` decides: a file under `slices.risk`, a contract file or a `critical` criterion always counts;
> the rest is the planner's `risk:`, since no path shows personal data or money. Silence is risky.

Purpose: find a wrong shape while changing it costs a line of the work order. The review at close asks
"does it break", then "is this what the work order said": it finds a wrong data model or API shape only
after the code exists. And the agent decides alone what counts as hard to undo (§22, the
three decisions): nothing checked that a choice it took without asking really was easy to undo.

- **Where:** `slice-plan` and `slice-open`, never for a light slice, after the work order and the
  conflict check, before the summary is shown and before any code (`slicing.md` *Plan* step 4).
- **Who:** one new agent, as in every review (`reviewing.md` §2): never the session that wrote the
  work order, and told nothing of why it reads as it does. It gets the slice file, its parent and
  the parent's feature, `AGENTS.md`, and the decisions and conventions indexes. It edits nothing.
- **What it checks:** each choice the plan takes without asking, against *When to stop and ask*, and what
  it assumes; what it does not say of a value from outside; each other way to what it ends, blocks or
  hides; what each step needs from an earlier one; where each new guard lives and which test reaches it;
  each name it would define, searched for in the code, and each step's tests against slicing.md's *Test
  kinds*, which it is given — a re-implemented helper or a test of one of those kinds is a Should.
- **What comes of it:** Blocker / Should / Nit, each resting on a line. The opening agent verifies
  each. A Blocker that stands is an ask before any code — the third decision, found by a second
  reader. An accepted Should changes the work order then.
- **The record:** the work order's last section, `### Design review`, with one count line —
  `<n> Blocker, <n> Should — <n> asked` — and a line per Blocker, `- Blocker: <it> → <what the plan
  does now>`, or `→ unchanged: <why>`; `pace` counts the first kind as Blockers that changed the plan. The section is
  added at open, like `### Steps`; the slice template does not carry it.
- **Choices taken, shown at the merge.** The work order closes with `### Choices taken`: each choice
  made without asking because it is easy to undo — what, the option not taken, why. `merge-ready`
  lists them before its ask, one a line, so the person who owns the merge can veto any.
  Both pilots wrote it by hand in every slice: 1,391 choices taken alone against 72 asked.
- **The tool only reads the line.** `merge-check` warns, for a slice that needed one, when there is none
  and when fewer were asked than there were Blockers. It never blocks: the review is a reading,
  and its proof is the answers in the slice. `pace <slice>` prints the counts.
- **Cost:** one agent and about five minutes a slice; each Blocker it finds is a hard-to-undo shape
  taken as an easy one.

## 16. Falsify (kept, optimised)

Purpose: prove a slice's tests notice its safeguards — remove each, expect a failure. A project can turn
it off (`falsify.enabled: false`): `suggest` and `run` do nothing and `merge-check` asks for no controls.
`--whole`, the proof of a branch that changes only tests, still works.

- **Plan drafted by `/spry:slice-close` from the diff**, not by hand: guards, validation,
  authorisation and error branches the slice added. A person can edit it before it runs.
- **A control is a line that refuses, stops or decides:** `if` / `else if` / `unless` / `guard`,
  `throw`, `raise`, an error return, `assert`, `require`; a clause of an `if` or `while` condition
  written over several lines; a comparison in a `WHERE` (SQL's, its `AND` / `OR` lines, a builder's
  `.where(`). An operator in an expression that only builds a value — a default, a pass-through, a
  JSX condition — is not one: about a third of one slice's controls guarded nothing.
  `falsify.controls: operators` restores the old reach, any line holding `||`, `&&` or a comparison.
- **A guard the branch only moved is not drafted:** an added line whose text the same diff removed
  elsewhere, every space aside (so a formatter's `f(a,b)` → `f(a, b)` is moved too), once
  per removed copy. Its tests cite another slice's criteria, so it
  could only read `survived`. `suggest` says how many it left out.
- **Lines a project says are not safeguards are not drafted**: files matching
  `falsify.exclude` (fixtures, seeds, demo data — code the product never ships), and a guard
  carrying a `// invariant` or `# invariant` comment, one its author says no test can reach. Both
  are opt-in and seen in the diff; `suggest` counts what each left out. In one slice 53 of 171
  drafted controls were such lines, and most of its 54 survivors.
- **Never a mutation that cannot parse.** A line is deleted only when it is a statement by itself:
  its brackets closed, nothing carried over from the line before or on to the line after, not the
  one statement of an `if` without braces. The only statement under a Python `if x:` becomes
  `pass`. Anything else is drafted `mutation: write one` with no `with`, and `run` refuses the plan
  until a person fills it — before, such a row read `unreliable — failed, but no test did`.
- **Mutations offered automatically** for each control (`falsify suggest`): a guard made *never true*,
  a comparison's boundary flipped (`>=` ↔ `>`; never `==` ↔ `!=`, and never a generic's `<…>`), a
  `throw` / `raise` / error return deleted. **Not negation:**
  negating a guard also breaks the normal path, so any test "catches" it — a false catch.
  Plan entries use writ's exact `find` / `with` form. With no such line in the diff, up to five
  lines that compute or store something are offered for deletion instead; `merge-check` never
  requires those. A branch that adds no source line at all (tests, documents) has nothing to falsify
  — unless it may loosen a test (§6): then `merge-check` asks for `tidy-merge` (§28), or
  a run over what those tests test. `suggest --whole` drafts every guard in the source files its changed test files
  import, by name, expecting those test files; `run --before <ref>` runs each bare survivor again in
  a worktree where the branch left `<ref>`, with the tests as they were there. Caught there →
  `survived — caught at <ref>: this branch lost the test that noticed`, which blocks; survived →
  `survived at <ref> too`, a gap older than the slice: listed in `spry/baseline.json`, never
  drafted again, and passed by `merge-check`. A test file new since `<ref>` cannot be compared, so
  a survivor whose tests are all new stays a bare `survived`: a merge goes into a file that existed.
- **`--before` runs the changed tests at the fork before any whole file**. A control with
  `names` runs only those tests here; a survivor runs at the fork by the names its changed tests had
  there — a test the branch renamed or deleted among them. Missed there too, the branch lost
  nothing that noticed it, whatever the untouched tests do (they are the same on both sides):
  `survived — missed by the changed tests at <ref> too: nothing they noticed was lost`, which
  `merge-check` passes. Noticed there, its whole files run here: a kept test that still notices
  makes it `caught` — a removed test another covers never blocks — and only when none does is it
  `caught at <ref>: this branch lost…`. A control without names, or none at the fork, runs as
  before. From #101: 301 controls, whole files for most, could not finish in a working day.
- **Coverage on every slice**. With `falsify.coverage` set, `suggest` runs the test files
  that could notice the drafted guards once, with coverage, in a scratch tree at HEAD; a guard none
  of them ran is drafted `unreached` and recorded `survived — no test reaches it` with nothing run —
  the gaps falsify exists to find, for the price of one run. A coverage run that fails marks nothing.
- **`--whole` narrowed to the tests that changed** (§28). A guard can lose the test
  that noticed it only if a test the branch removed or changed reached it. With
  `falsify.coverage` set — a command that runs test files with coverage, `named` the same for
  tests named by a regular expression (`{names}`), and the path of the `lcov` file they write —
  `suggest --whole` finds those tests (the declaration each changed line sits under by
  indentation — its name may be on the line after a bare `it(`, where a formatter wraps it —
  or the table test — `it.each([…])('name', …)` — whose rows or body hold it;
  a test's closing `});` → the declaration at its own indentation;
  a line in a function or constant at the file's left edge → the tests that call it, through any such
  helper that calls it in turn, when every use of it in the file is a call (any use, for a constant
  whose value runs no code) inside a named test or such a helper — a use anywhere else, a set-up hook,
  the top level, an `export`, a value passed on, two declarations of one name, `let`, a decorated `def`,
  a line that binds two names, a helper with no use (the framework may call it by name: `setup_module`,
  `init`), a test whose name is built or `TestMain` → the whole file;
  any other line outside a test → the whole file, unless no test can notice it: a comment alone, not a
  pragma, or an ES import line that only adds or drops a name from a module imported on both sides), runs their versions at the fork once
  with coverage, in a worktree of their own, and drafts only the guards on lines they reached.
  Each control carries the changed tests' `names`; a runner with `named` runs them first, and
  the whole files only if they miss it. A runner may carry its own `coverage`, `coverage_named`
  and `lcov`: the coverage run goes once per runner and folder, in that folder, as the
  runner's tests do — a monorepo's packages each with their own config — and a changed test under
  a runner with no coverage command is refused, never narrowed blind. A runner with `named` but no
  coverage command by name runs the changed tests' files whole, reaching more than they do: the
  note names those files and `check` warns. Coverage chooses what
  falsify tries; falsify still proves each one, since coverage stays the same when an assertion is dropped. Without the setting,
  `--whole` drafts as now.
- **`falsify estimate` before the work exists** (§28): `--tests <file>[::<name>]…`
  prints `estimate · <controls> · <test-file runs> · about <time>` for a change to those tests,
  from the guards they reach (with `falsify.coverage`) or the code they import, and each file's
  usual seconds (the step log, §17, else JUnit). `tidy` sizes its code tasks by it.
- **The time a control takes is kept per mode**. A `--whole` run logs `whole: true`, and a
  run in which a runner ran warm logs its `mode`; the estimate before the lock, the lock's
  long-run slot and the status line's time left take the median of the last five runs of the same
  mode. A run with no `mode` ran cold, so a project's history still counts; a first warm run takes
  the cold median, an upper bound. One median for both printed 9 seconds a control for a
  `--whole` run that took 70–150 (#101).
- **A run in pieces** (§28). `falsify run --for 30m` stops starting controls when the
  time is up — the time waited for the lock aside — records what it ran (`--record`, which it
  needs; never `--replace`, which would drop the earlier pieces' rows), lets go of the lock and
  stops. The next run with `--for` skips every control that already has a row, matched by its
  `<!-- f:… -->` key, unless `--again`. A survivor the time ran out on before `--before` checked it
  is recorded `survived — pending: not yet checked at <ref>…`: `merge-check` blocks it, and
  the next piece runs it again, the only row it does not skip. Before, it got no row, so each piece
  ran it from the start and was cut the same way (#101: 66 survivors, twice). A run of hours becomes pieces across sessions, and other
  sessions' gates take the lock between them. Each piece pays its own baseline. `merge-check`
  still wants a row for every control, so nothing is skipped, only spread out. A run without
  `--for` runs every control, as before: after a new test, the survivors are run again.
- **`expect` names acceptance criteria** (`S-1/AC-2`), or the bug or task for a bug's or a task's
  slice (`B-4`, `T-7`) — neither has criteria; tests are found by those IDs in their names. Or it
  names a test file by its path (one `tests.match` takes): a task's guard is often covered by a
  test that was there before the task, and names nothing.
- **Runs only those test files**, through per-runner commands with `{files}`, using the runner's
  fail-fast flag — one failure is enough.
- **A warm runner, opt-in per runner**. Each control used to start at least one fresh test
  process, and about 5 s of a vitest process goes before any test runs (pnpm, booting, transforming
  TypeScript): pace measured 13.6 s a control in connect, 59 hours over 10,996 controls. A runner
  with `warm` — a command that starts a driver in the runner's folder and slot, as `command` runs —
  keeps one process per runner, folder and slot, told which files changed before each run. Without `warm` a runner runs exactly as
  before warm runners; a fixture recorded then (`tests/test_warm.py`) holds that.
  - **spry depends on a protocol, not on vitest:** JSON requests a line on the driver's stdin, each
    answered by one stdout line `@@spry@@ {…}`; every other line is the tests' own output, and
    stderr is drained. `start` → a hello (its `ops`, the extensions it `instruments`, a `breaker`
    line) or a refusal; `run` → test states, never text: `failed`, `passed`, `ran`, `reported`,
    module errors, suites that failed with no test failing, unhandled errors, and per changed file
    how many modules it `matched`; `fresh` → the files a run never reloads; `quit`. spry ships a
    driver for vitest 4 and later: `{driver}` in `warm` is its path, written into
    `.spry/falsify/driver.mjs` from the tool, and the arguments after it are the runner's own flags.
    It sets `isolate: true` at the root, which overrides every project's own, so a package
    on `isolate: false` stays warm; it refuses what is unisolated still (the vm pools), browser mode
    and unknown pools. A cold run of such a package shares modules across its files: `check` warns
    on a runner whose package config sets `isolate: false`, in its text or through an object it uses
    from a file it imports, while a command lacks `--isolate`. Any other runner's driver is a
    project's own program, and every check below applies to it.
  - **Drivers start only between controls,** every file as committed: after the slot's set-up, each
    driver runs a warm baseline that must be green, then the **self-check** — break a file a test loads with a line no language parses, and that test
    must break with the driver knowing the file; restore it, and it must pass. vite does not cache a
    failed transform, so a check on a file the driver never loaded would pass with invalidation doing
    nothing: a pair whose `matched` is 0 proves nothing, and up to three are tried, the cheapest test
    first. Each run only loads the test file — a test name nobody has, so no test runs: broken, it fails
    as it loads; restored, it loads clean. pulse-v2's apps/api spent 26 s running its tests twice for
    this; loading takes about a second. A file loaded only inside a test shows nothing that way, and
    then the tests run.
  - **A group goes warm only where it pays,** counted from the plan before any driver starts: each
    control that runs the group saves a start-up (about 2 s), and its setup beyond the baseline it
    stands in for is the self-check (about 4 s), so a group runs warm from 4 controls — under that it
    runs cold, and the run says why. Half of pulse-v2's falsify runs have 6 controls or fewer, many of
    them a survivor's second run. `--compare` and `warm-check` start every driver. A warm runner saves start-up, never the tests' own time.
  - **On a warm runner, the tests citing the control's criteria run first** — once they are known to
    pass unmutated, or a test that passes only after the ones before it would read `caught` for every
    control citing it. A failure there is `caught`; a miss runs the whole files. A run by name in which no test ran is a miss, never a pass.
  - **A warm group's cold baseline runs only when the group goes cold** — before the next control,
    every file as committed; with `--compare` it runs first, as today, and the warm one must agree.
    Running both on every run paid for the tests twice before the first control; agreement is
    `warm-check`'s job, once. A driver that stops partway through a control leaves the rest of that
    control's runs of its group `broken`: a cold run with no cold baseline proves nothing. In a
    parallel run, a group red cold in one slot where another is green at warm setup leaves that slot
    out, as today; one that goes cold later runs its cold baseline in its own slot only, and red there,
    that slot's controls on it are `unreliable`. Every slot knows the `"parallel": false` groups, so
    if the first slot is left out, the next runs their cold baseline before running them.
  - **Every fall-back is today's path, read against the cold baseline,** and none stops a run: a
    driver that will not start or refuses, a warm baseline that disagrees, a failed self-check, a
    driver that dies or times out twice, a runner with its own `failed` pattern (its output decides
    `caught`), Windows (not tried yet). A control whose file only a fresh driver sees — `globalSetup`
    and what it imports, the config — runs cold. A driver that dies or times out makes that control
    `unreliable` and is started again; each restarts after 50 controls and after any `unreliable`, and
    at most 4 are alive in a slot. Tests run by name (`names`) run warm only where the runner has a
    `named` command, as they run cold; a test file in several vitest projects counts in each. A `"parallel": false` runner's driver lives in the first slot, and
    its controls run there. A stopped run restores every file, then sends `quit`, then kills what is
    left after 10 s.
  - **Proving it:** `falsify warm-check [--plan F] [--try 'COMMAND' --runner N]` starts each driver,
    runs both baselines on one test file and the self-check, restores everything and writes no
    config. `run --compare` runs each control warm, then cold, keeps the cold result, and logs every
    difference in `.spry/falsify/compare.jsonl`; its pace `mode` is `compare`, so its doubled time
    counts for neither median. `--no-warm` runs everything cold.
  - **Trials, each off unless named in `falsify.experimental`,** and each taken out again by removing
    its name — the run is then as before:
    - **`map`:** a warm runner's baseline runs each test file once, alone, with v8 coverage
      of the plan's sources (named in `start`, since vitest ignores `include` set later), then
      `nocover`. A control runs only the files that ran its lines; one no file ran is a bare
      `survived`, not run, said in the output. A line lcov does not list takes the nearest
      instrumented line above it: reached when that ran, else unknown, and unknown with a function
      starting between them — never inferred unrun. Every file runs for a person's mutation (not
      what `suggest` writes for its `find`), one that binds a name (deleting it can change a name
      where the line never runs), a group whose tests, the files they import by a relative path or
      the plan's sources start a process or a thread (coverage cannot see it; a helper imported by a
      package name is not followed), a file only a fresh driver sees, and `run --before`. After the
      pass, all the group's files run together once without coverage: that is the warm baseline, since
      files green alone may not be together. A file red with coverage has no map. Each slot builds its
      own.
    - **`fresh-by-run`:** the driver turns on precise coverage of its own process before
      vitest starts; `fresh` then also returns, for each fresh file, the lines that process never ran,
      mapped through the module's inline source map, measured once, after the warm baseline — so code
      that process ran serving the tests (a server `globalSetup` started) counts as run. A control
      whose lines are all among them stays warm: the stale copy that process holds never ran them. A
      line the map does not place counts as run. Not covered: a test whose mutated line changes what
      it sends a server in that process, which then runs the same line on a path the baseline never
      took — stale warm, mutated cold. `--compare` is how a project finds out. connect's integration `globalSetup` loads 588 files and runs about 30% of their
      functions.
- **Only the tests that can notice.** `suggest` drafts each control's `files`: the tests citing its
  `expect` that also name its source file. A control with `files` runs only those — a survivor
  used to run every file citing the slice's criteria, integration tests included. `files: []` —
  no citing test names the file — is reported `survived — no test names <file>` with nothing run,
  and `merge-check` blocks on that row. Without `files`, the naming tests run first and the rest
  only if those miss it; more than 20 is named `wide:` at the run.
- **Baseline once** for the union of files; a red baseline marks the group `unreliable`, and is
  said with the runner's command and its last line.
- **`caught` only when a test failed**, by the runner's own report — a summary line such as
  `1 failed` (pytest, vitest, jest, mocha, go, cargo, unittest, rspec, `node --test`), or the
  runner's `failed` pattern; a turbo or docker compose prefix on the line is fine. A run that exits
  non-zero with no failed test in its output (no database, a port in use, an import error, pnpm
  refusing to run) broke before any test could notice: `unreliable`, never `caught`. So is a
  unittest module that would not import and a mocha hook that failed. The limit: jest marks a
  test failed when its `beforeAll` throws, and `node --test` a file that throws as it loads — a
  slot not ready reads as a failed test there. `falsify.setup` readies the slot before any test.
- **Parallel in git worktrees** (`falsify.parallel`: `false`, `true` or a number; `--jobs N`):
  each worker has a detached worktree of `HEAD` outside the repository, so this tree is never
  written to. Installed dependencies (`node_modules`, `.venv`, `venv`, plus `falsify.share`) are
  symlinked in — except a pnpm package's own `node_modules`, whose links are copied so a workspace
  sibling resolves to the worktree's mutated copy, not the main tree's. **The baseline runs in every worktree**, all at once, so anything the worktrees lack shows as
  `unreliable`, never as every control `caught`. **A slot red where another is green is left out**:
  it is broken itself, so it is named once — its command and last line — and the other slots run
  its controls; marking each of them `unreliable` said nothing about why (129 of 171 in one slice).
  A group red in every slot is the tests' own. A `"parallel": false` runner's baseline runs once,
  in one slot. Falls back to serial when tracked files have
  uncommitted changes or a cited test file is not committed. A runner with `"parallel": false`
  (integration tests on a shared database, fixed ports) runs its controls one at a time.
  Commands in a worktree run with pnpm's `verify-deps-before-run` off: pnpm 11 judges borrowed
  dependencies stale and would reinstall before every run.
- **Worktrees are kept between runs** (`falsify.keep_worktrees`, default `true`), one set per
  checkout in the system's temporary folder, and reset at the start of each: checked out at `HEAD`,
  every untracked and ignored file removed — no build output from an older commit survives. A
  fresh worktree is cold: a virus scanner reads every file on its first run (16 s against 3 s on a
  Mac). A second run of the same checkout at once gets fresh ones.
- **Slots** — each worktree, or this tree when serial — see `SPRY_FALSIFY_SLOT` (1, 2, …) and
  `SPRY_FALSIFY_SLOTS` in every command, so a test can pick the slot's own database or port.
  `worktrees.setup` — or `falsify.setup`, its older name — runs once in each slot before the
  baseline (create the database, migrate), with `SPRY_WORKTREE` the index of the tree the run is
  in (§24); a setup that fails stops the run — a slot that is not ready would turn every control
  after it into a result. A run made for one go, not kept, holds a lock in its folder, so
  `worktree prune` leaves it alone while it lasts.
- **Refuses** no-op mutations, files with uncommitted changes, and `expect`s with no test.
- **Always restores**, including on error, Ctrl-C and SIGTERM; checks the files are as committed after.
  A stopped run records the controls that finished (`--record`) and exits 130; a survivor
  `--before` had not checked is `pending`. Before, the stop returned before any row was written
  (#101: 18 finished controls lost).
- **Every write gets a fresh, increasing mtime.** Two same-size mutations written in one second
  otherwise let size-and-mtime build caches (Python's `.pyc`) run the previous mutation's code — a
  false `caught`, found while building this.
- **`--record SL-n`** writes the results into the slice's Falsify table, kept in `SL-n.falsify.md`
  beside the slice; the slice's `### Falsify` holds one line counting it. A slice whose own
  table already has rows keeps it there.
- **The diff decides what is falsified, not the agent.** `merge-check --base` runs `suggest` again
  and blocks when a control it lists has no row. A row is matched by the `<!-- f:… -->` key the
  run writes (a hash of file and `find`), so a row renamed in plain words still counts. The agent can add controls, never drop one; a
  control that cannot run is recorded `skipped — <reason>`.
- Result per control — `caught` · `survived` · `unreliable` · `skipped` — goes into the slice
  file. `survived` only when every group of its tests ran: one red or timed out makes it
  `unreliable`. A runner that times out is stopped with its whole process group. A survivor needs a
  new test or a written reason before the slice closes; a reason (on a survivor or a skipped
  control) is a `!` in `merge-check`, which a person accepts in the merge's one ask.

## 17. Pace — where a slice's time goes

> Prototype: `docs/spikes/pace.py`.

Purpose: show where each slice's time and tokens went — the agent, the checks, waiting on a person —
so that person can judge what to change: the process, the config, the tests, or spry. Report only;
it never changes anything.

- **Always on, no switch.** Nothing runs while working that would not run anyway. There are two
  sources:
  - **Steps spry runs.** `gate`, `falsify run`, `check` and `merge-check` each add one JSON line to
    `.spry/pace/steps.jsonl` of the main checkout, shared by its worktrees. A line holds when it
    ran, the branch, the command and its seconds. A gate's line also holds each step's seconds,
    the code's fingerprint, a full gate's fork point (so a gate after a rebase is counted apart, not
    as the slice's second; `pulled` when the gate did that rebase itself), whether it ran tests, and the outcome: passed, failed, skipped on the
    stamp, the steps not run as already passed (`reused`), files changed under it (`moved`), docs only, tests only, or a quiet retry with the seconds its first attempt took
    (`retry_lost`). For a fast check that failed it holds the rules the check's output named and
    how often (`red`), the twelve most frequent: `.spry/gate/last.log` has the whole output, but
    only until the next red gate; `held_back` names the slow checks that red kept from running. For the affected tests and a step's related tests — the steps whose
    files the runner chooses — it holds how many test files ran and the 30 slowest with their seconds
    (`picked`), read from vitest, jest and pytest output, each path with its package's folder in front
    when a task runner's prefix names the package; the gate prints none of them. A falsify line holds its controls and how many were caught,
    survived and unreliable, and `cpu`: the seconds of CPU its test processes used, on POSIX. When a
    runner has `warm`, `mode` says how each ran: `{"1": "warm", "4": "cold"}`. A gate line's `load` is
    its test steps' loading and testing by package, a falsify line's its cold runs'. A wait for the lock (`checks.lock`) is `waited`. `next` adds a line per action found done: the action, and the seconds since it printed it (§26). Writing a line costs microseconds and never
    fails the command. The gate figures on the page come from this log, for every agent. A slice
    with no step lines falls back to the gate output in the session log.
  - **The agent's session log**, read after the slice and never copied. Claude Code writes one:
    `~/.claude/projects/<dir>/*.jsonl`, with subagents' logs under `<session>/subagents/`. Each
    record has a timestamp, its `gitBranch`, its `stop_reason`, and who sent a prompt
    (`origin.kind`: human, peer, task-notification). Only these records are parsed; the rest are
    skipped by their first key. The time split needs this log: an agent that writes none gets
    gate figures but no page rows. The log format is not a stable API, so a record the tool
    cannot read is skipped, never guessed, and a log it cannot read at all is named.
  - Hooks were rejected: a hook on every tool call starts a process each time, hundreds per slice,
    and that cost is worst on a slow disk.
- **Which slice:** a log record's branch, matched to a slice's `branch:` or an `sl-<n>-` name. A
  session that changes branch is split at the change, so worktrees and parallel sessions need
  nothing more.
- **Which phase:** the skills and spry commands already in the logs mark the start of each phase.
  Skills make no extra calls to mark one. A phase set in an earlier turn does not follow the
  session to another branch, so the next slice starts in *other* until its own skill runs. The
  prototype gave all time to the last skill run, which was too coarse: the review that
  `slice-close` starts filed its gate and falsify under *review*. The gate and falsify are kinds
  of time inside each phase, not phases of their own.

  | Phase | Starts at |
  |---|---|
  | open | `slice-open` or `slice-plan` starting |
  | build | `link --pr`: the draft PR exists, or `slice-build` starting |
  | close | `slice-close` starting |
  | review | a review agent starting (an `Agent` call whose description or prompt says review) |
  | fixes | that agent's report — the last one's, when several review at once |
  | merge | `merge` starting, or `merge-check` |

- **Every second of active time gets one category:**
  - The agent, thinking and writing.
  - A tool, by kind: gate, falsify, tests outside the gate, fast checks outside the gate, spry,
    git, gh, stack, polling (`until`/`sleep` loops), or other. A chained command takes the costliest
    kind in it.
  - Waiting on you: from the end of a turn to the next prompt, or a question asked.
  - **You, busy in another session:** a wait on you while you typed a prompt in another session.
    It is still a cost, the cost of running sessions side by side, but not a slow reply.
  - Waiting on a background task: any wait while a background task or agent it started is still
    running, whoever ends the wait. Nothing waited on you then, even if you typed first.
  - **Waiting on a subagent** the session started. Claude Code starts a subagent in the
    background and hands its report back as a message from another session, which is not a wait on
    another session. A session's own subagents are known by the ID in
    the launch notice and by the hand-back's first words. The wait counts however long it was —
    the slice was not idle — and a subagent that never reported stops counting where its own log
    ends.
  - Waiting on another session, or on a scheduled wake-up.
  - **Waiting for the check lock:** the part of a gate or falsify call spent behind another
    worktree's run (`checks.lock`). The call is matched to its step-log line — its slice, and a
    line written while it ran — and the `waited` there moves from checks to this category. A call
    with no match keeps its time, so the lock is under-counted, never over.
  - **Away:** a gap longer than `pace.away` (default 30 min) that is not a tool running. Away time is
    left out of every total.
  - Session start and `/clear` count as the end of a turn. Parallel sessions are summed, and the page
    also shows real time: the union of the active spans.
- **Tokens**, from the same session logs:
  - Each request to the model carries its usage: fresh input, cache read, cache written (kept 5
    minutes or 1 hour) and output. The log repeats it on every record of the request, so it is
    counted once per `requestId`.
  - **Spend** is in input-token equivalents: each kind times its weight in `pace.token_weights`.
    The defaults are the usual price ratios, stated as assumptions: cache read 0.1, cache write
    1.25 or 2, output 5. One number then compares slices whatever the mix; it is not money.
  - The main session and its subagents are kept apart. A subagent's requests are in its own log.
  - **Subagents by what they were started for:** build, design review, review, fix, tests or
    other — the first such word in the description Claude Code keeps beside each subagent's log
    (`subagents/*.meta.json`). Each kind has its count, its own working time and its spend. That
    time is beside the session's, not part of it: the session's part is the wait above. A gap over
    `pace.away` in a subagent's own log is left out of its time, as in the session's — a subagent
    resumed hours later did not work in between.
  - **Context** is everything one request sent, cached or not. A slice keeps its peak, and the
    context of the first request after `slice-close` started — what every turn of the close then
    carries.
  - **By phase:** spend is also split by the phase each request fell in (open, build, close,
    review, fixes, merge, other), so a change aimed at one phase shows there. A subagent's
    spend goes to the phase the session was in when it started.
  - **One call a request:** of the requests that called a tool, the share that called one, and the
    share that was one read right after another — the only ones that could have gone together: an
    edit after a read, or a read of what a run printed, waits on the call before it. Each request
    reads the whole session again, so a share of reads in a row over `pace.flags.lone_share` (0.15,
    from 20 such requests) is flagged. The calls that went alone are counted by what they were — a
    file tool by its name, a shell line by its kind, or `Bash read` when it only reads — and the
    flag names the largest, so a fix can aim at it.
  - **Knowledge read:** the lines of `spry/knowledge/` the slice's sessions read, by `Read` or a
    shell line that only reads — what loading conventions by path is measured against.
  - **Patterns cited**: the patterns each slice's work order cites, and a *Patterns* table
    of how many slices cite each — a pattern no slice cites is a pointer nobody follows.
  - **What a slice wrote:** each squash commit's lines split by one reading of a file's kind —
    generated (`checks.generated`), test (`tests.match`), document (`checks.docs`) or source — as
    document lines per 100 lines of code and test lines per source line.
  - **Size:** spend and active time are also shown per 100 changed lines, and each slice falls in
    a size bucket (`pace.buckets`: 300, 700, 1300, 2500 lines) so that it is set against slices
    of its own size.
- **What failed the gate:** each fast check that went red, in a fast or a full gate, and the rule
  it named — oxlint's and eslint's rule, a `TS` number, a ruff or flake8 code, a mypy code, a biome
  rule. A formatter names files, not rules, and counts as the check alone. A few rules explain
  most red gates, and each is a convention to teach or a rule to fix automatically.
- **Findings**, from the slice file and never from a log: the design review's count line (§15),
  the close review's — `### Review`, `<n> Blocker, <n> Should — <n> fixed · <n> Nit`, a line per
  review, written at `slice-close` step 5, the Blockers and Shoulds not fixed counted as rejected (an
  older line, `<n> Blocker, <n> Should, <n> Nit — <n> fixed`, counted Nits too, and still reads) —
  and the bullets under `### Choices taken`. Questions put to the
  person come from the session log. `merge-check` shows the review line and never asks for it.
  Falsify's own return comes from its table: `record` marks a row that a later run caught
  where an earlier one said `survived` — `caught — once survived; a test now notices it`, the key
  (file and line) unchanged, so only a test changed — and only falsify's own row, `survived — caught
  at <ref>: this branch lost`, is a test the branch lost.
- **Bugs filed later** — what got past the reviews. A bug's front matter may name the slice whose
  change brought it in: `introduced_by: SL-n`, or a list when two slices made it together.
  `/spry:bug` asks once and writes it only on the person's answer; empty is allowed, and `check`
  refuses anything that is not a slice. Pace counts each bug against the slice it names, on every
  run, from the plan. A dropped bug is not counted. While no bug names a slice the count is
  unknown and shown as `–`, never as zero.
- **When it runs:** `merge-check`, once it passes, writes the slice's summary with no extra call. It
  reads only logs changed since a day before the slice's file was made, and any failure is
  swallowed, because pace never stands between a slice and its merge.
  `spry pace [<slice>] [--since <date>] [--last <n>] [--compare <point>] [--summary]` runs it on demand. Each slice gets a summary,
  `.spry/pace/slices/<SL-n>.json`, written once and kept: Claude Code deletes its logs after
  `cleanupPeriodDays` (30 by default), but the numbers outlive them. Only logs that are new or
  changed (by size and mtime) are read. The prototype took 1.5–2.5 min to read 750 logs; one
  slice's logs take under a second.
- **Time estimates**, a hint for people only: from the kept summaries, a log-linear fit of a
  closed slice's active time on its work order's words, its steps, its rigor and its item's kind;
  the range is the middle half of actual ÷ estimate, each slice estimated from the others only
  (connect and pulse-v2: 0.73–1.42 and 0.68–1.39, about half inside by construction). A slice
  without a work order gets the typical slice of its rigor; a story, task or bug the sum of its
  unfinished slices once each has a work order, else its kind's typical range, once, in the
  backlog's legend. Below 30 measured slices: "no estimate yet". `publish open` keeps the estimate
  made then in `.spry/pace/estimates.json`, silently and once; the page's headline says how often
  the real time fell inside the range and within 2× — read by `/spry:pace`, never by a skill that
  plans or builds. No process file, check or gate reads it.
- **The page**, `.spry/view/pace.md` (also in `serve`):
  - **Headline:** slices in the range, the median and slowest quarter of active time, real time
    against summed time, and each category's share.
  - **A row per slice:** active time; the agent; tools; full gates (failed) and fast gates;
    falsify; tests outside the gate; review agents (count, time); you; other sessions; sessions;
    prompts; questions asked; compactions; lines changed, with generated lines
    (`checks.generated`) beside them and not in them.
  - **By phase:** each category's share.
  - **By size:** per size bucket, the medians of active time, spend, each per 100 lines, and peak
    context; each *per 100 lines* as p25 / median / p75 once a bucket has four slices; the bugs
    filed later, in all and per slice. Under the table, the **break-even**: the code lines
    at which a slice's fixed cost equals what its lines cost — a Theil–Sen line (the median of every
    pair's slope; one 11,000-line slice moved a least-squares fit by 2,000 lines) of active time
    without the person's (`you`, `question`, `elsewhere`) against source lines, slices with code
    in the 60 days before the newest, the newest 200; its middle half from 200 seeded resamples. Under 80
    slices it says so; a slope at or below zero, or a middle half reaching it, is *no break-even*, and
    so are slices all of one size and a line with no fixed cost (an intercept at or below zero).
    Beside it, bugs filed later a 100 code lines below and above it, from slices merged 14 days ago
    or more, once 20 sit on each side. The cap should sit above it and below where bugs a line
    climb; pace advises and never writes the config.
  - **Subagents:** per kind, how many, in how many slices, their time, the median, the spend.
  - **What each step returned** (in `--summary`): per reading step — design review, review
    at close, falsify — the slices with a record, its cost (agents, their time and spend; falsify's
    run time) and what it returned (Blockers and the slices holding them, Shoulds, Nits, fixed;
    survivors now caught by a test, accepted, tests lost); then the bugs filed later. Measures,
    never judges: a step whose return stays small beside its cost is the skill's finding to make.
  - **Findings, a row per slice:** the design review's Blockers, Shoulds and asks; the close
    review's Blockers, Shoulds, Nits and fixes; what falsify returned; questions asked; choices
    taken; the bugs filed later against the slice, by ID and severity.
  - **Red checks:** red runs and slices per check, then the twenty rules behind the most red runs.
  - **Tokens, falsify and reruns, a row per slice:** spend, per 100 lines, the subagents' share,
    peak context and context entering close; falsify runs, controls, caught, survived, unreliable
    and seconds a control; full gates that ran tests and how many ran on code a full gate had
    already tested; quiet retries and the time their first attempts took. Shown only when a log
    gave one of them, so an agent that writes no session log keeps the time report it had.
  - **Gate steps:** runs, total, median and max for each step; quiet retries.
  - **Rescued by a retry:** the test files a rerun of only the failed files rescued at least twice —
    the flaky files to fix.
  - The slowest single calls, and the calls that ran to the agent's time limit.
  - **Before and after each change.** The page marks every change it can date:
    - an entry in `spry/knowledge/process-changes.md` (written by `/spry:process-change` and
      `/spry:update`)
    - a commit that changed `spry.config.json`
    - a new `spry_baseline`

    The page shows the five newest, and every spry update — a config commit that changed the `spry`
    version — however many came after it.

    For each change, it sets the slices closed after it against the same number closed before. It
    compares medians of active time, each category's share, gate failures, retries and waits, raw
    and per 100 changed lines, because slices differ in size — and spend, spend per 100 lines,
    peak context, context entering close, falsify controls and survivors, and reruns on unchanged
    code, fast checks failed, questions asked, the reviews' Blockers and bugs filed later per
    slice. With fewer than 10
    slices on a side it says *too few slices to tell* instead of a difference. `spry pace --compare
    <date|CH-n|commit>` does the same for any point.
  - **Within one size.** Under each change, a row per size bucket and measure — spend per 100
    lines, active time per 100 lines, context entering close — with p25 / median / p75 of the 20
    slices before and of those after. A bucket needs 10 before; one slice after is already a
    reading against them, and the table says it is not yet a difference. `spry pace <slice>` sets
    one slice against the others of its bucket the same way, from four others up. A second
    table gives each bucket's slices, bugs filed later and bugs per slice on each side, and says
    that the later side reads low until its slices have aged as long.
  - **Flags:** each is a rule with its threshold in `pace.flags`, shown with its evidence (slice,
    number) and what it usually means. Flags describe and never judge. The first set comes from
    the prototype:

  | Flag | Usually means |
  |---|---|
  | the full gate failed at close, naming the red steps | a check: fast checks were not run while building; a test step: the step's tests were not |
  | tests ran through the full gate more than once in a slice | §15 expects one full gate |
  | tests ran with no code change between them | a stamp missed: a spry bug |
  | quiet retries | the machine is overloaded by parallel sessions, or a test is flaky |
  | a call ran to the agent's time limit | a wait that belonged in the background, or a hung test |
  | waiting on another session above a share | sessions queueing behind each other |
  | waiting for the check lock above a share | other sessions' gates held it: fewer side by side, or a lighter gate |
  | waiting on you during merge above a share | the merge ask waits; merges could be batched |
  | more than three review agents | the slice is too big, or its work order unclear |
  | a compaction | the slice is too big for one context |
  | falsify above a share of the slice | `falsify.parallel` or `falsify.setup` |
  | the agent ran the whole suite | breaks §15 |

  **Counted**: *Flags, counted* gives each kind of flag the slices it is on, and what it reads as:
  a `note` on one slice, a `finding` on several. With six slices or more, one on more than
  a third of them is in bold, *finding: not being read* — a rule broken that often is not being
  read, and the fix is in the tool or the config, not in its wording. The skill judges from there.
  - **Limits loosened or off**: each config value that turns one of spry's limits off or
    sets it looser than spry ships it — `slices.fresh_context`, `slices.steps.max_lines`,
    `slices.steps.max`, a hook set `false` — beside what the slices in range did: how many peaked
    above the default context, how many changed more lines than the default and the bugs filed
    later against those and against the rest. It describes; the value is the project's choice.
    Absent when every limit is as shipped.
- **`spry pace --summary`** prints what a reader judges from — the head, the limits
  loosened, the flags counted, *By size* and *Before and after each change* — and no row for each
  slice: a third of the page. The page is still written.
- **`/spry:pace`** (audience 7) does the judging. It runs `spry pace`; a fresh agent reads the
  summary, a section of the page where a finding needs it and the flagged slices, and proposes one thing per finding, with its evidence: a process change
  (`/spry:process-change`), a config change, a bug against spry (`/spry:contribute`) or against
  the project (`/spry:bug`, `/spry:task`), or nothing. Report only.
- **Stays on this machine.** `.spry/pace/` holds numbers, kinds and short command heads, never log
  text, and is never committed. Each clone sees its own sessions; a team view is left until one is
  needed. When it is, the numbers (never log text) would go into the slice file at close, behind a
  switch, on a page grouped by phase, not by person. Session logs hold everything the
  agent saw, so they are read where they are and never copied.
- **Not measured:** how long a background command ran (only the wait on it shows), a person's time
  outside the sessions, and the tests a slice added after falsify left survivors — the step log
  holds each run's counts, not which controls they were.
- **What the prototype found** (2026-10-29, spry-era slices of two pilots; 324 and 243 slices,
  median 38 and 49 min of active time):
  - The agent thinking and writing: 15% and 12%.
  - Waiting on the person: 14% and 12%, and a further 8% and 5% while they were busy in another
    session. On one pilot, waiting on them took half of the merge phase. Before background tasks
    and other sessions were split out, these read 31% and 26%.
  - Waiting on a background task (mostly review agents): 17% and 19%.
  - Checks (gate, tests, falsify): 26% and 19%.
  - Waiting on another session: 24% on one pilot, mostly at merge.
  - The full gate failed 59 and 91 times.
  - Quiet retries cost 2 h on one pilot.
  - 49 and 76 calls ran to the 10-minute limit.
  - Falsify took about 1 min a slice, and a review agent about 3 min.

## 28. Tidy — code and tests kept clean, a small piece at a time

> Touches §11, §15, §16, §20 and `test-review`: falsify sized, narrowed and run in pieces; compact
> before the budget; the testing-layer rule; `/spry:tidy` and its one-side rule; reminders; and
> tools that keep mess out, by stack.

Purpose: agents leave the same mess people do, and nothing in the slice loop removes it. A slice
adds what its story needs. No slice merges the second copy of a helper into the first. In two
projects, sampled on 2026-12-03:

- **The small markers are clean, and lint keeps them so:** no TODO, FIXME or skipped test, no
  stray `console.*`, and 2 and 7 exports that nothing uses at all. A dead-code pass finds little.
- **The mess is the same thing written again.** In connect: `isRecord` defined 53 times in 16
  packages, with two different bodies; `buildServer({…35 stores})` pasted into 124 api tests;
  about 1,000 exports that nothing outside their own file uses. In pulse: test helpers copied
  instead of shared (`sources()` ×30, `counting()` ×24, `cookieFor` ×13), 17 api routes each with
  their own error mapper, and a web client caught half-way between two styles. The most-changed
  files in both are barrels and hand-kept lists, where merge conflicts come from.
- **Tests cost more than code.** Pulse has 1.25 lines of test per line of source and 49 test files
  over 1,000 lines; 884 criteria are tested in more than one layer. Its gate's affected tests took
  about 19 hours in all. Connect has 55 test files over 1,000 lines, and CI runs no tests because
  the suite is too slow.
- **Both projects ran writ's `/cleanup`,** scoped to the files changed since the last pass, with a
  backlog of *Deferred* and *Settled* rows. connect ran four passes of 25–48 files each, the last
  +1,851 / −2,329, each one pull request mixing documents, code and tests and ending in the full
  suite. It was not carried over to spry (§21), and no pass has run since.
- **A test merge that test-review proposed would have taken 21 hours of falsify** (one 5,779-line
  integration file). The code was small. The proof was the cost.

The rules below keep each cleanup small enough to finish in one session, provable without a
person reading every line, and cheap enough to run often.

### Finding — `/spry:tidy`, run by a person, report only

- **Two scopes.** *Since the last run:* the files changed since the last tidy, so new mess is
  found while it is one copy, not 53. *An area:* one package, folder or feature from the backlog,
  for mess that is already there. Never the whole repository in one run, as with `test-review`.
- **The tool gives the signals; the agent judges.** `spry.py tidy signals <scope>` prints, without
  knowing the language:
  - how often each file changed in the last 1,000 commits (`git log`);
  - names defined in more than one file — a function, constant or type of the same name, found by
    a definition pattern for each file extension, in the tool (`tidy.definitions` adds one);
  - file sizes, and the test files the gate picks most often and their seconds (§17);
  - files that in-progress slices touch, from their work orders, so the run leaves them alone.
  Real duplication, and whether a copy is deliberate, needs code read by the agent.
- **A finding is a change with a name.** The agent names each kind from Fowler's refactoring
  catalogue or Beck's tidyings (*Tidy First?*): Extract Function, Move Function, Inline,
  Remove Dead Code, Normalise Symmetries. Test kinds are `test-review`'s, plus *split* and
  *proved below* (below).
- **Ranked by payoff:** how often the files change × how many copies × the test seconds the
  change saves. Then `ASK` which become tasks: all · named · none.
- **`spry/knowledge/tidy.md` remembers what not to do again.** *Settled* rows are deliberate
  duplication a person kept: the admin's own copy of a console helper, a test body written out
  in full so it reads on its own. A run never offers a settled finding again. *Runs* rows (date,
  scope, found, tasks) are how the next run and the reminders know when the last one was. A
  finding judged worth doing and not chosen becomes nothing: the open tidy tasks are the backlog.

### Tasks — where they go and how big they are

- **Each chosen finding is a task with `tidy:` in its front-matter**, saying which side moves:
  `code`, `tests` or `split`. That is how `status`, `serve` and the next run find them.
- **Under the item whose code it changes; cross-cutting ones under the milestone in progress.**
  A task never counts toward its parent (§5), so neither holds a milestone open.
- **Sized by what it costs to prove, not by lines.** Before a `code` task is written, `falsify
  estimate` (§16) gives the time its falsify run will take. A task over `tidy.falsify_cap` (default
  30 minutes) is split — one helper, one package — until each part fits. A part that cannot fit is
  reported, not written: "split `routes.test.tsx` first". A `tests` task needs no estimate:
  `tidy-merge` proves it in two coverage runs of the changed tests.
- **When one file's runs are most of the cost, the file is split first**. Each control
  reruns every test file it expects, so in a big file smaller pieces each pay the same reruns.
  `falsify estimate` says so when it is over the cap — how much of the time is that file's runs,
  and "split it first". The split is its own `tidy: split` task; the change waits on it and is
  estimated again. Over the
  cap is never written on a person's approval.
- **A mechanical change can be wide:** merging 53 copies of `isRecord` into one is one task done
  by a script, cheap to review and cheap to prove (its guards only moved, so falsify drafts
  nothing).
- **One session.** A task the agent cannot finish in one session is too big. The longer a
  cleanup branch lives, the more other slices change its files.

### Proof — one side moves at a time

A cleanup changes no behaviour. The tests are the measure of behaviour, so a code tidy keeps them
and a test tidy keeps the code. `check --base` enforces it on a branch whose slice's task has
`tidy:`. *Test code* is whatever `tests.match` takes; a project adds its shared test helpers
(`packages/db/src/testing/**`).

| `tidy:` | May change | Proof |
|---|---|---|
| `code` | source; tests only by the shapes below | the unchanged tests pass; falsify of what the diff adds (moved guards are not drafted) |
| `tests` | tests only | `tidy-merge`: the old tests' coverage and assertions kept by the new ones (below) |
| `split` | tests only, every line moved | each added line is a line the diff removed, whitespace aside, or an import; with `tests.list` set, the runner lists the same tests before and after. No falsify: a split loses nothing for it to find |

- **What a `code` tidy may do to a test:**
  - delete lines — the tests of code it removed;
  - change an import line — a helper that moved;
  - change a line only by a name the same diff renames in source, read from the source diff's
    paired lines.
  Anything else — an assertion changed, a test added — is refused: that is a behaviour change or a
  test tidy, and goes in a slice of its own.
- **A test merge is proved by equivalence, not falsify**. `tidy-merge SL-<n>` runs the
  old changed and removed tests where the branch began, and the new changed and added ones now,
  each by name with falsify's coverage commands. On a test-only branch the source is the same on
  both sides, so each line, branch (lcov `BRDA`) and function (`FNDA`) has one id in both runs:
  whatever the old ran, the new must, and each one lost blocks. Coverage with no branch records
  says so, and lines and functions decide. Each old test's assertion lines (each stack's
  `assertions` rows) are found word for word in one new test, in order (their longest common run),
  or listed for a person to read as the same or stricter — as is each table test changed, whose
  rows a nudged value hides from coverage, and each shared helper changed. It writes `### Equivalence`
  with fingerprints of the changed test files and of its own lines, ticks aside; `merge-check`
  (against `origin/<main>`, as `tidy-merge` reads by default) passes it when nothing was lost, every
  item is ticked and both match. One new assertion stands for one old one, and an assertion is its
  whole statement, to its closing bracket. Why: falsify asks whether each guard has some
  test that notices it, not whether the new tests keep what the old ones did.
- **Deleted tests are proved like a test merge.** A file whose tests were only deleted runs whole
  on the new side: its other tests must run what the deleted ones ran. `tidy-merge SL-<n> --also
  <files>` adds files that test that code now, run on both sides; anything only a deleted test ran
  is lost and blocks.
  Tests of code the slice deleted have nothing left to notice.
- **An exception is named, not slipped in.** The work order's `### Tidy exceptions` lists each
  file and why. The reviewer checks each one against its reason. A change outside the shapes in a
  file the section does not name fails `check --base`.
- **A split comes before a merge, in its own task.** The merge tasks in that file wait on it
  (`blocked_by`). By the time a merge runs, the split files are on the main branch, so its
  before-and-after comparison works. This changes an earlier rejection of splitting in
  `test-review`: both its reasons — a split leaves falsify nothing to find, and a new file breaks
  the comparison — hold within one slice and not across two. Which files to split still comes
  from `pace`: picked often, slow, and its tests import different code.

### Tests — each rule proved once, at the lowest layer that can notice

- **The rule, in `process/slicing.md`** (*Plan*, *Tests are shaped here*, where a slice's tests are
  chosen): a criterion is proved at the lowest layer where a test can fail for it — a domain rule in
  a domain test. A higher layer adds one wiring test a seam, not each rule again. Pulse's 884
  criteria tested in more than one layer built up because nothing said otherwise. Not in
  `testing.md`, which the slice skills do not read.
- **Tests shaped at the plan**. The five kinds `test-review` merges — subsumed, one table,
  one start, several criteria, proved below — are slicing.md's *Test kinds*, which `brief --as
  slice-plan` includes. The design review refuses them from each step's test bullets, before the
  test exists, and searches the code for each name the plan would define (a re-implemented helper is
  a Should there, not at close). `test-review` reads them from there: moved, not copied.
- **A run-time ceiling a test file**: `tests.file_seconds`, off by default. `/spry:test-all`
  names each test file that took longer in the last JUnit report, never a branch's gate. `tests --hold` lists the files already over in
  `spry/baseline.json` (`slow_tests`), each named only once it runs a fifth longer.
- **A test imports narrowly**. The review at close flags a new or changed test that imports
  a package's root for what one module of it exports, where that module can be imported by itself — a Should
  naming the narrower path. App code's imports are the project's design, held by its lint rule.
- **Readable on its own (DAMP, from *Software Engineering at Google*).** Sharing setup is a good
  tidy (`buildServer`, `cookieFor`). Pulling assertions into helpers is not: a test should say what
  it checks without opening another file.
- **`test-review` gains *proved below*:** a test of a criterion a lower layer already proves, with
  no assertion of its own layer's job. Its removal is a `tests` tidy, proved by falsify like any
  merge.

### Reminders — in `serve` and `status`

- **One line, at the top of the backlog**, in `serve` (and its home page) and in `/spry:status`:
  `Upkeep: 18 slices merged since the last tidy · 4 tidy tasks open · whole suite last run 12 days ago, 14m 20s, +22% in 30 days`
  — when it last ran: nothing else runs the whole suite locally.
  It is read from `tidy.md`'s last run, the plan and the step log. No quota: the person decides
  when; the line keeps a backlog from being forgotten, as connect's was for two months. Shown,
  never written into `BACKLOG.md`: the step log is per checkout, so the committed page would
  differ from one machine to the next.
- **`test-all` records its total** (and each part's) as a `test-all` row in the step log, with the
  number of test files beside it, so a slower suite and a bigger suite read differently. The
  step log is per checkout, so the comparison is on one machine.

### Keeping it out — tools in the gate, a few lines of rules

The cheapest prevention costs no tokens until it fails: a check in `checks.fast`. Rules an agent
must read come last, and are short.

- **Each stack profile lists its upkeep tools** (`stacks/<stack>.md`, *Upkeep tools*): for
  TypeScript, knip (exports, files and dependencies nothing uses), jscpd (copied blocks) and lint
  rules that ban a known copy (`no-restricted-syntax` for a local `isRecord`). Lint already keeps
  `console.*` and `process.env` out of both projects.
- **The kind of app changes what they can check.** In an app an unused export is dead code; in a
  library the exports are its interface, so knip needs its entry points. Setup asks which kind.
- **A tool that reports existing mess runs on the changed files only, or against a baseline,** so
  turning it on never turns every gate red.
- **Offered at setup and on update.** The stack section of the `init` and `adopt` interview asks
  which to add. `/spry:update` offers them with the CH entry; its *already here* check reads the
  project's `checks`. A project that has none gets *add knip to `checks.fast`* as the first task
  of its first tidy.
- **Copy #2 is cheaper to stop than copy #53 is to merge.** The review at close reports code that
  re-implements a helper the repository has, with both paths, as a Should.
- **What the agent reads is short.** The project's conventions say where shared code lives — one
  line per package, asked by `init` and `adopt`, not at the first tidy — and
  `tidy.md` says what is settled. The rest is named, not copied: *Tidy
  First?*, Fowler's catalogue, *Software Engineering at Google*'s testing chapters, Google's code
  review guide. A rule that matters becomes a lint rule, not a line that says "follow the guide".

Rejected alternatives: `docs/decisions/v2.md` (§28).
