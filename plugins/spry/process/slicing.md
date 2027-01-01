---
title: Slicing
summary: How a ready story, task or bug becomes slices, and how each slice is opened, built and closed.
audience: 8
---
# Slicing

Run by `slice`, `slice-open`, `slice-plan`, `slice-build` and `slice-close`. Tone: audience 8 — the
person is a developer — except a slice's `Summary`, which anyone on the team can read.

## When to stop and ask

A person decides three things, and the agent works through everything else without stopping:

- **The criteria** — a story goes `ready` only on a yes. They are what "done" means.
- **The merge** — `/spry:merge`, with what a person must accept (survivors, skipped controls,
  changed criteria) and the choices the agent took alone (`### Choices taken`) in its one ask —
  unless `merge.ask: "full"` covers the slice (`merging.md`): then `status --daily` lists it after.
- **Anything hard to undo** — a database migration, a public API or event shape, a new
  dependency, deleting data or files, or breaking a `Must not` rule.

**An owner who is not here** is asked on the item's linked issue when it has `issues:` — `gh issue
comment <n> --body "@<author> …"`, the author from `gh issue view <n> --json author`. An issue may be
public: describe the case, copy no name, record or secret. The answer goes in `### Choices taken`,
with who and the date. With no linked issue, ask the person here.

Between them the checks stand in for a person watching: `spry.py gate` at close, every control
the diff adds falsified, a test's name citing each criterion, and `merge-check` blocking what is
missing. So open, build, test and close run as one piece of work.

## What a slice is

- **One reviewable change:** a reviewer reads it in one sitting.
- **One visible change:** its demo shows something that was not there before.
- Covers one or more acceptance criteria of **one** story; a story's criteria are all covered by
  its slices between them. A task's or bug's slices cover its `Done when` / the behaviour it fixes.
- **Its `owner` is who builds it**, set by `take` as the build starts: the person at this clone
  (their `team.members` name; solo, git's `user.name`). The planner is `planned_by`, who closes
  another's build `closed_by`. `merge-check` needs an owner; `/spry:status work` counts by it.
- **Built in steps:** each one visible change, its own commit and its own review. As much of a
  story as fits `slices.steps` goes in one slice, so the work order, falsify, the full gate, CI and
  the merge are paid once; the tool keeps the agent to one step at a time (DESIGN.md §15).
- A work order from before steps (`### Plan`, no `### Steps`) is one step, committed by hand, read
  by one reviewer; one may have `### Covers`, `### Tests`, `### Follow-ups`. Each reads as written.
- Lives as `SL-<n>-<slug>.md` in its parent's folder: `planned` → `open` → `closed` (or `dropped`);
  `closed` is set in the pull request's last commit, so on the main branch it means merged.

## Split — `/spry:slice <story, task or bug>`

1. The parent must be `ready`; under `slices.story.whole`, `whole.md` says when to split. Unfinished `blocked_by` → say which, and ask whether to plan anyway.
2. `spry.py slice brief <ID>` (the caps; how far estimates here miss). Read the parent, its feature's
   rules, `spry/knowledge/conventions/INDEX.md`, decisions, and the code the change will touch.
3. Propose the **steps** in one reply — a title, the criteria each covers, one line on the visible
   change, in build order; `—` for a step that only prepares; its files, each with a rough size
   (`new ~120`, `~40`), and for anything it removes or renames a **ripple** line: its references
   counted (`rg -c`) and the tests that name it, at the lines they change. Then the slices that hold
   them: consecutive steps packed into the **fewest slices** within `slices.steps.max` (5 steps) and
   `slices.steps.max_lines` (800 lines of code; tests, documents and `checks.generated` files not
   counted; `0` is no cap; over it at the merge, a `!`) by the **corrected estimate**: the sizes
   summed, times the multiplier `brief` printed. With `slices.steps.step_lines` set, split a step
   you expect to be over it. Steps two people could build at the same time go into different slices;
   say which slices **need** an earlier one — its code, its data, its screen. A story that fits is
   one slice; with `slices.steps.max: 1` every step is a slice.
4. On approval, all at once: `spry.py plan new slice --parent <ID> --title "…" --title "…"` — numbered in
   the order given; with `mint: main` it takes the numbers on the main branch in one push (*IDs and
   claims*), so the parent must be there. In each, fill only `Summary`, `covers`, `risk:` (*Plan* step 4), `estimate_lines`
   (its steps' sizes summed, uncorrected; set once), `blocked_by` with the earlier slices it needs
   (none when it only comes after one; the backlog lists a slice ready once those are closed, so
   nobody picks up a pair that cannot be built side by side), and under `### Steps` each step's
   `#### Step <k> · <title>` with its `Covers:` line. The rest waits for `slice-plan` or `slice-open`.
5. `spry.py check`; commit `docs(plan): slices for <ID>`; `spry.py status <ID>`: show each new slice with the skill it names.

## Open — `/spry:slice-open [SL-n]`

*Plan*, then *Build*, in one session — for a person who builds with the model they plan with,
design review included. Then stop, as *Build* ends: the close starts in a fresh session. The person asked to open only → stop where *Plan* does.

## Plan — `/spry:slice-plan [SL-n]`

The work order, reviewed and published, and nothing else — so the person can build it in a session
of its own, with a smaller model if they like (`/spry:slice-build`), and close in another.

The skills follow `spry.py next`: it prints each step's action, checks it when run again, and does the
bookkeeping a step names (claim, publish, take, a step's commit). No argument → `next --claim` takes
the first ready slice by `order:`, then the plan order, and says why; one that *needs a builder* is
named first (`/spry:slice-build`).

0. **Claim it** first (`next --claim`, by hand `claim SL-<n>`), so nobody spends an hour on a work
   order someone else is writing. It switches to `sl-<n>-<slug>`; under `mint: main` (or `claims.branch`)
   that branch, pushed, is the claim. One someone holds is passed over for the next ready row; one
   called stale is taken only on a yes (`claim --take-stale`). Not opened after all → `release SL-<n>`.
1. **Read** the brief `next --as <skill>` printed (by hand `brief SL-<n> --as <skill>`; `<skill>`
   is the one running, `slice-plan` or `slice-open`) — the slice, the criteria it covers, its parent and feature, what
   the conflict check starts from, and this procedure. Do not open those again; a part it left out to
   fit has its command there. Context past `slices.fresh_context` → stop: `[Run] /clear`, then that skill again.
   Then the pages its *Conventions and patterns* lists, the other knowledge the change could touch
   (decisions, external behaviour, security, performance) and the code — known files in one call.
2. **Write the work order** — every `###` under `## Work order`:
   - `Summary` first: 2–4 bullets, readable by anyone — what will be done and what a person will see.
   - `Steps`: under each `#### Step <k> · <title>`, its `Covers:` line and one bullet per file — its
     contract, never the code in English: the names and shapes it adds (a signature, a type, an
     invariant), what a bad, empty or late value from outside does, and the code it builds on — a
     pattern by its `P-n` — enough for another session on a smaller model. A test file is a file of its step: the criterion,
     its layer, and the test, table or fixture it joins; a new test file or a new start (app, database, server) says why:

     ```markdown
     #### Step 1 · Refuse a fifth book

     Covers: AC-1

     - `src/lend.ts` — `lend(member, book): Loan | AtLimit`; built on `openLoans`
     - `src/lend.test.ts` — S-2/AC-1, domain; a row in the `lend` table
     ```

     `check` refuses steps not numbered from 1, more than `slices.steps.max`, a step without `Covers:`,
     or a criterion one names that `covers` does not, or `covers` has that none does. A step that must add
     a suppression, delete or empty a test, lower a threshold or grow a baseline says so: `allow: <file> <what>`.
   - **Tests are shaped here** (names: *While building*). An existing test is extended before a new
     one; a test gains, never loses. **Pin before change:** behaviour the slice changes that no test
     covers gets a test of what the code does today, first; a bug's `K-<k>` lines are pinned so, named
     `B-<n>/K-<k>`. A criterion is proved once, at the lowest layer that can fail for it; a higher
     layer tests its own job once a seam (mapping, wiring, rendering), not each rule again. Share
     setup, never assertions: a test says what it checks without another file. None of *Test kinds*.
   - `Must not`: a rule the whole slice could break, linked; one only a file could break is in its step.
   - `Choices taken`: each choice made without asking — chosen, not taken, why. The merge ask lists them.
   - `Demo`: copy-pasteable; no value to fill in by hand.
3. **Conflict check** — `conflicts.md`, from the brief's *Related*; once the steps name their files,
   `spry.py plan related <slice file>` for open slices on them, and `brief SL-<n> --guides` for the pages they add.
4. **Design review** — always, under `slice-open` as under `slice-plan`; **never for a light slice**, or a
   routine one under `slices.design_review: "risk"` (the brief's *Rigor* says so): the slice's
   `risk:` is `none`, or what is at stake — personal data, money, permissions; empty reads as risky.
   - **One new agent** — the `spry:reviewer` agent in Claude Code, at `slices.review_effort` — never a fork of this session, given only: the slice file, its parent and
     the parent's feature, `AGENTS.md`, the decisions and conventions indexes, the six checks
     below and *Test kinds*. It may read the code; it edits nothing. Leave out why the plan is as it is.
   - It checks:
     1. each choice the plan makes without asking — is it truly easy to undo (*When to stop and
        ask*), and is one harder to build better for the product? A data model, an API or event
        shape, a module boundary, who owns a record; what it assumes that no story or decision says;
     2. what the plan does not say of a value from outside: wrong, empty, late, sent twice, or failing;
     3. each other way to what it ends, blocks or hides: another token, route, job, open connection;
     4. what each step needs from an earlier one, and whether the plan names it;
     5. where each new guard lives, and which test reaches it — a guard in pure code, reached by a
        unit test, is where a falsify control costs least;
     6. each name the plan would define, searched for in the code, and each step's tests against
        *Test kinds* — a re-implemented helper, or a test of one of those kinds, is a Should.
   - It reports **Blocker** (hard to undo, not asked), **Should** or **Nit**, each with its line.
   - **Verify each finding** against the plan and the code; drop what does not hold. A Blocker that
     stands becomes an ask in step 5, before any code. An accepted Should changes the work order now.
   - Record it as the work order's last section, `### Design review`: `- <n> Blocker, <n> Should —
     <n> asked` — the findings that stood, and how many went to the person — then for each Blocker
     `- Blocker: <it> → <what the plan does now>`, or `→ unchanged: <why>`. `merge-check` warns
     when the section is missing or a Blocker went unasked; `spry pace` shows the counts.
5. **Show the summary and the plan.** Ask to approve only when the plan does something hard to undo
   (*When to stop and ask*), departs from the story, or the design review left a Blocker; otherwise
   go on.
6. A document the work order adds to that `check` warns is *near budget*: compact it first (`proc --for compact`),
   its own commit. Then `spry.py slice publish SL-<n> open` — `--build` under `slice-open`; `--owner
   <name>` when the builder is known; neither → the backlog shows it *needs a builder*. It sets
   `state: open`, `branch:`, `planned_by:`; refuses, changing nothing, when `check` does; commits
   `docs(slice): SL-<n> work order` before any code; pushes; opens a **draft** pull request with the body
   from `pr-body`; links its number. It commits only files under `spry/`, and refuses uncommitted code.
7. **Stop.** Under `slice-plan`: `[Run] /clear`, then `/spry:slice-build SL-<n>` — anyone's, on any
   model; the work order is the hand-off. Under `slice-open`: *Build* from its step 2, in this session,
   unless publishing printed a `!` to stop (`slices.stop_after_plan`).

## Test kinds

Planned as none of these; the design review refuses them, and *Test review* (`testing.md`) merges them:
- **subsumed** — another test already has its setup and its assertions;
- **one table** — bodies that differ only in values: one parametrized test, each case keeping its ID;
- **one start** — tests in one file that each start an app, a database or a server where one
  fixture would do, and none reads what another wrote;
- **several criteria** — the same setup and action, citing different criteria: one test;
- **proved below** — retests what a lower layer proves, asserting nothing of its own layer.

## Build — `/spry:slice-build [SL-n]`

The code for a work order already published — by `/spry:slice-plan`, or by an open stopped early.
Run on whichever model the person chose; the work order holds what this session needs.

0. **Brief:** `spry.py slice brief SL-<n> --as slice-build` (no ID → the `open` slice on this branch, else
   offer the first *In progress* row that *needs a builder*). Past `slices.fresh_context` → stop:
   `[Run] /clear`, then `/spry:slice-build SL-<n>`. Still `planned`, or no `## Work order` → stop:
   `/spry:slice-plan SL-<n>` comes first.
1. **Branch:** `git fetch`, `git switch <branch:>` — in another worktree → build there
   (the person's `/spry:worktree`); never a new branch. Then `spry.py slice take SL-<n>`: the build is yours, pushed.
   Refused, someone else builds it → stop and ask to take it over; `take --force` only on a yes.
   Refused, git names no member → ask who, then `take --owner <name>`.
2. **Read** what the work order names — the files in the steps still to build, the patterns they cite,
   the rules linked under `Must not`, the `### Design review` answers — and the pages the brief's
   *Conventions and patterns* lists, in one call. Its *Rules that failed the checks most* are the lint and type rules this
   project's code keeps breaking: write to them. Not the planning again: the parent, feature and indexes were read for the plan.
3. **Build one step at a time.** `spry.py slice step SL-<n>` names the next step and its plan, from the
   commits already made — so a new session, or one after a compaction, starts there. Build that
   step only, as *While building* says, then `spry.py slice step SL-<n> --commit`:
   - it runs every `fix` in `checks.fast` on the step's files — never format by hand — then `gate --fast`, and with `slices.steps.tests` on, the
     test files the step added or changed (not those in `slices.steps.tests_skip`), and with
     `slices.steps.related` set, the existing tests of the code it changed (`tests_at: "last"`: both
     once, at the last step). Red → fix it in this step;
   - then one commit, `SL-<n> step <k>: <title>`, with the trailer `Step: SL-<n>/<k>`. **Never
     `git commit` code by hand** — the `step_commit` hook refuses it. Documents (the work order,
     the close summary) are committed as usual;
   - a `!` that the session is past `slices.fresh_context` → stop: `[Run] /clear`, then
     `/spry:slice-build SL-<n>`, which starts at the next step;
   - a `!` that the step is over `slices.steps.step_lines` → split it now (`git reset --soft
     HEAD^`, then commit its parts as steps) or leave it for the person to accept at the merge.
4. **The work order turns out wrong or short** — a file it names does not fit, a test cannot be
   written as planned, the change needs a shape or a file the plan does not name → stop and ask,
   with what the plan says and what the code needs: the session that wrote it is gone, so never
   guess. A detail no reviewer would weigh — a local name — is noted for `What changed` and built.
5. **Stop** when `spry.py slice step SL-<n>` says every step is committed — not pushed. Then `[Run]
   /clear`, then `/spry:slice-close SL-<n>` (`/model` first to close on a larger one): a close that
   carried the build would read it again on every request.

## While building

- **Every request reads the whole session again.** The cost of a step is the session's size times
  the requests it takes, so take fewer:
  - Independent reads and commands go in one call (`a; b; c`) or in parallel calls, never one by one.
  - Read only the part of a file or an output you need (`sed -n`, `grep -n`), never a whole log.
  - Let the tool wait (`gate` in the background, `merge-ready --wait`), never a polling loop.
  - `spry.py slice brief SL-<n> --as <skill>` gives the slice, what its skill reads and this procedure in
    one call; `backlog --section … --rows … --plain` only the rows needed.
- **Code is committed by `spry.py slice step SL-<n> --commit`,** one step at a time, never by hand
  (*Build* step 3).
- **Check each change with `spry.py gate --fast`:** `spry check`, then the fast checks
  (`checks.fast`: format, lint, types — cheapest first), no tests. `spry.py gate` adds the affected
  tests — run it when a test's answer is what you need, not on every change: it costs minutes on a
  big project, and it runs once more at close, after the review, on the code that merges. Run the
  full gate in the background and tell the person how long it usually takes; it prints that first.
- **The tool is the proof**, not the test commands by hand; one you do need goes through `spry.py heavy
  -- <command>`: queued, and timed. The quick checks run first; a red one holds back the slow ones and the
  tests. What passed is not run again on the same code, even after a red step; do not edit while a gate
  runs, or its passes do not count. With `tests.retry` set, affected tests that fail on a timeout
  run once more, quietly, red unless that reruns all that failed; with `tests.retry_files`, a red run
  that provably finished reruns only the files that failed. A real failure fails both runs, so never
  re-run the gate to get past either.
- **After a red gate read it, do not run it again.** Never cut the gate's output with `tail`, `head`
  or `grep`: its last line names the failing test files and `.spry/gate/last.log`, which holds the
  rest (`first.log`, the first red, when a rerun failed another way). Fix, rerun just those tests
  with `spry.py gate --failed`, and run the full gate once. On unchanged code the gate shows the
  last failure instead of running again; `--force` is for a flaky test, a changed `.env` or service, or a check held back that another needs.
- **Never run the full suite** (`tests.all`). CI runs it on the main branch and nightly;
  `/spry:test-all` runs it when a person asks.
- **Push only at close:** once for the review, once when it ends. Each push runs CI again.
- **Never run `spry.py plan index` on a branch.** Generated blocks are written only on the main branch —
  by CI once a day, or by `/spry:merge` with `ci.index: merge`; `check --base` refuses a branch that changed one,
  and `index --restore origin/<main>` puts them back. Fresh pages: `spry.py plan backlog`, `coverage`.
  `view` and `serve` are for people: their backlog's time range never steers a slice.
- A test's name — title, docstring or parametrize id — holds `<story>/AC-<n>`; a citation in a
  comment or in code proves nothing.
- A departure from the plan → note it for `What changed`; a new rule learned → `proc --for record` later.
- Never edit the work order to match the code after the fact; the close summary says what differed.

## Close — `/spry:slice-close [SL-n]`

The review comes first and the slow proof last, so falsify and the gate each run once, on the code
that merges.

0. **Brief:** `spry.py slice brief SL-<n> --as slice-close` — the slice, what the branch changed, and
   under *Before the close* whether the tree is committed and the main branch has moved. When it
   says the session's context is past `slices.fresh_context`, stop: `[Run] /clear`, then
   `/spry:slice-close SL-<n>`.
1. **Rebase:** `spry.py slice take SL-<n> --for close` (refused → ask, as in *Build* step 1). Tree
   committed; when the brief says `origin/<main>` has moved, rebase onto it. The full gate and
   `falsify run` pull it in too when it changed the slice's files. `spry.py gate --fast` passes.
2. **What changed:** compare the diff (`git diff <main>...HEAD`) with each step's plan under `###
   Steps`; write only the differences and why. Delete the section if none and step 4 finds none.
3. **Proof:** every criterion in `covers`, and a bug's each `What must keep working` line
   (`B-<n>/K-<k>`), has a citing test, or tell QA which need a manual check (`[Test]` under `NEXT`).
4. **Follow-ups:** bugs, tasks, decisions found — create them (`spry.py plan new …`, `proc --for record`) and
   list their IDs under `What changed`: `- Follow-ups: T-12, B-4`. With `mint: main` each number is
   taken on the main branch and merged into this one, so the ID is final at once: cite it anywhere.
5. **Review:** `spry.py slice publish SL-<n> review` — commits the close notes under `spry/`, pushes
   (`--force-with-lease`, so step 1's rebase goes up), and replaces the PR body with `pr-body --base
   origin/<main>`; the PR stays a draft. Code is committed first, as it was built. The review
   (`proc --for review`), and the fixes accepted applied (`reviewing.md` §5a) — before falsify and the gate, so a
   fix costs neither a second time. One reviewer reads a slice of up to `slices.steps.one_reviewer`
   steps, or a light one; above that, one a step and one for the seams (`reviewing.md` §3a) —
   `spry.py slice step SL-<n> --ranges` says which, each one's diff and effort, and whether one more only breaks it. **Each fix, and
   each test falsify adds, is `git commit --fixup=<its step's commit>`** — the step the code belongs
   to; never `--squash`. The review reads no Falsify rows yet; `merge-check` and the merge's ask
   cover them. The close waits for the review's Ask 1; on *c* or *d* it goes on to *Falsify* with nothing fixed.
   - **Record it** under `### Review` in the close summary: `- <n> Blocker, <n> Should — <n> fixed ·
     <n> Nit` — the findings that stood once verified, every reviewer counted together, how many
     Blockers and Shoulds were fixed, and the Nits apart. The re-review's own line counts only what
     the fixes broke; a finding it says still stands comes off the first line's `fixed`.
     `spry pace` reads the counts; `merge-check` shows them. Then `- Recommended <letter> · choices
     taken: all easy to undo` (or `none`, `not all`): its Ask 1, and design-review check 1 on them.
     Under `merge.ask: "full"`, a light slice recommended *a* with no Blocker takes *a* unasked, saying so.
6. **Falsify** — prove the tests notice each safeguard the slice added; with `falsify.enabled: false`,
   only when `next` asks it of a slice that changes nothing but tests (`suggest --whole`). The tool says what each other case needs as it meets it — a control to write by hand, one
   no test names, a wide one, `survived`, `unreliable`, a slot left out, a kept row: do what it prints.
   - `python3 spry/tool/spry.py falsify suggest SL-<n>` drafts `.spry/falsify/SL-<n>.json`: one control
     per guard the branch added, its mutation and `expect` (`covers`; a bug's or task's slice: its ID).
     With `falsify.coverage`, a guard no test reaches is `unreached`: recorded unrun as `survived —
     no test reaches it`, a gap for a test or a reason.
   - **Keep every control the draft lists** (it leaves out `falsify.exclude` and lines marked
     `// invariant`, which no test can reach). Narrow each `expect` to the criteria that control
     serves, and add any the draft missed (same `find` / `with` form). A guard covered by a test
     no ID names takes that test file's path as its `expect`. A control that cannot run (a clock,
     a network) gets the row `skipped — <reason>`, for a person to accept at the merge.
   - A `control` may be renamed in plain words; keep the `<!-- f:… -->` in its row.
   - `falsify run .spry/falsify/SL-<n>.json --dry-run`, then the same with `--record SL-<n>` — it
     runs each control's tests, restores every file, and writes the table to `SL-<n>.falsify.md` beside the
     slice (one recorded in the slice keeps it there). Commit first. An estimate past 30 minutes runs
     in pieces: `--for 30m`, again until no control is left.
   - `survived` → a new test, then run again until `caught`. Only when no test should catch it, write
     the reason in that row (`survived — logged only; no rule depends on it`). A bare `survived`
     blocks the merge.
   - Falsify comes after the review and before the gate, and needs no gate first: it runs its own
     baseline. A `tidy:` task's slice proves as `tidying.md` §6 says.
7. **Gate:** commit the Falsify table, then `spry.py slice step SL-<n> --squash` folds the fixups into
   their steps — every step one clean commit again, for a person who reads the PR commit by commit.
   (With `mint: main` the main branch may have been merged in at step 4: when `--squash` stops on
   that merge, rebase onto `origin/<main>` and run it again.) Then `spry.py gate` passes. Otherwise
   fix what fails and run it again — it repeats only what the fix could change. A branch that changed
   only test files runs just those, then `tests.always`, and says so on its first line; it stamps
   green like any pass. A changed integration test runs too, so start its services first.
8. `spry.py slice publish SL-<n> ready` — sets `state: closed` and `closed: <today>` (the Done page dates
   the item by it, and `merge-check` blocks without it); runs the gate (only `check` runs — nothing
   but documents changed), and on red puts the slice back to open and commits nothing; commits
   `docs(slice): SL-<n> close summary` with the trailer `Slice: SL-<n>`; pushes; replaces the PR body
   with `pr-body --base origin/<main>`; and marks the PR ready for review.
   A slice gets no GitHub issue; its parent's follows the plan (`spry.py plan issues --sync`).
   `merge-check` blocks a step with no commit, one committed twice or out of order, code committed
   without a trailer, and a fixup not folded in.
9. **Merge only through `/spry:merge`.** The review is done (step 5): on its answer *a* (or *a* taken under `merge.ask`), run
   `/spry:merge` now; otherwise tell the person the PR is ready for it. A teammate may still review
   the ready PR.

## Light — `rigor: 0`

A small slice that is easy to undo does not need three readings. At level 0 a slice has **no
design review** and **one reviewer at close**, for the whole diff. Everything else holds: *When to
stop and ask*, the criteria and their tests, falsify, the gate, the merge as `merge.ask` says.

- **A person sets it**, never the agent: `rigor: 0` in a plan item's front-matter covers that item
  and everything under it (the nearest value wins, so `rigor: 1` on a risky story keeps it out);
  `"rigor": 0` in the config covers the project.
- **The tool decides whether a slice fits:** at most `slices.light.max_lines` lines of code
  changed (300, tests not counted), and no file — named in its plan or changed on its branch — under
  `slices.light.never` (migrations, SQL). The brief's *Rigor* section and `merge-check` say which;
  one that outgrows it is reviewed in full at close, and `merge-check` warns nobody read its design.

## Slices side by side

Slices that touch different files can be built at once, each in its own worktree and session:

- `spry.py plan related` on each work order, and the conflict check, show no shared file.
- With a `worktrees` block, `/spry:worktree` gives the session one (*Worktrees*, below); without,
  `spry.py slice claim SL-<n> --no-switch`, then `git worktree add ../<repo>-sl-<n> sl-<n>-<slug>`, and
  start a session there.
- Gates and falsify runs queue for the lock (`checks.lock`, on by default): a run that waits prints
  its place in line and who holds it, then goes on. Do not stop or retry it.
- They merge one at a time; the second rebases if the first touched anything it touches
  (`merging.md` step 5).

## Worktrees

With a `worktrees` block in the config, spry makes worktrees and hands them out (`spry.py worktree`):

```json
"worktrees": {"dir": ".claude/worktrees", "home_branch": "alt{index}", "max": 4,
              "setup": "tooling/worktree-setup.sh", "share": [".env.example"], "stale_after": 12}
```

- **`setup`** runs once in a new worktree with `SPRY_WORKTREE` (its index) and `SPRY_WORKTREE_NAME`
  set. It creates what the project isolates: a database, ports, its `.env`. Falsify slots run it
  too, with `SPRY_FALSIFY_SLOT` also set and `SPRY_WORKTREE` the index of the tree the run is in
  (0 in the main checkout), in place of `falsify.setup`.
- **A session never enters a worktree another session has claimed.** `worktree claim` refuses one a
  live session holds; a claim whose process is gone, or that wrote nothing for `stale_after` hours,
  is taken and said. The session-end hook releases it.
- **A worktree rests on its home branch at the main branch's head between slices.** `/spry:merge`
  sends it there (`worktree home`) after the squash, in place of checking out the main branch,
  which the main checkout holds.
- The main checkout is never claimed: plan-only sessions share it.
- **`spry.py worktree list`** shows each worktree's claim, the step its slice is at, and what its
  session is doing. `step --commit`, `gate`, `falsify run` and the PR commands renew the claim.
- `worktree prune` removes scratch trees an interrupted falsify left, and the records of worktrees
  deleted by hand.

## IDs and claims

Several sessions, or several people, work on one repository at once. `mint` in config says where
an ID is taken and a slice is claimed:

- **`main`** — the main branch on the remote is the counter, and the push is the lock. `spry.py plan new`
  (with an ID) numbers the item from the file names on `origin/<main>`, commits `docs(plan): new
  <ID> <title>` on that tip and pushes, fetching and retrying up to five times when someone pushed
  first; several items are one commit, renumbered together. It then merges that commit into the
  current branch, so the branch's edits never meet the main branch's copy as a second addition.
  Offline, another refusal, files staged or a merge in progress → it stops and writes nothing,
  never a local number. It costs the fetch and the push.
- **`local`** — the next number in this tree, as before. For a main branch that takes no direct
  commit. Two branches can take the same number; `check --base origin/<main>` names it before the
  merge, and the later branch renames.
- **The claim is the slice's remote branch**, under `mint: main` or `claims.branch`: `claim` pushes
  it with a commit of its own, landing only while the branch does not exist; nothing goes on the
  main branch. A claim with no work order and no commit for `claims.stale_after` hours is stale:
  the backlog says so, and `claim --take-stale` takes it. `release` deletes a branch holding only
  its claim. The backlog fetches the slice branches, so *In progress* lists every claimed slice.
