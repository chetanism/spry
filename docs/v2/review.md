---
title: spry v2 — review and direction
summary: What spry 0.x costs and returns on two real projects, what to cut, what to add, what v2 should be, how to get there, and how to retire the CH entries.
audience: 8
---
# spry v2 — review and direction

2026-12-07 · spry 0.108.0 · CH-119 · reviewed by a fresh agent the same day (§7)

## Decided

Chetan, 2026-12-07:

- **v2 arrives as a series of releases**, each measured with `pace --compare` against the one
  before, not as a rewrite on a branch.
- **Falsify stays on every slice; coverage picks what it mutates** (§3 *Proof*).
- **With `mint: main`, a claim is the slice's remote branch, created atomically**, and IDs stay on
  the main branch (§3 *Bookkeeping*). `mint: local` stays.
- **`ci.mode`, `light` by default; the local gate posts a `spry/gate` commit status** (§3 *CI*).
- **A task can absorb bugs and tasks** (`absorbs:`), so small work is batched with one parent per
  item kept (§3 *The unit of work*).
- **`order:` on the backlog**, reversing §22 (2026-10-09) (§2).

Chetan, 2026-12-08:

- **spry plans as an architect, not one slice alone** (§3 *Written once*). What crosses slices — a
  shape of code, a shape of test, where shared code lives — is recorded once and cited.
- **A work order holds what the diff cannot show.** `### Steps` shrinks to contracts and takes the
  tests in; the summary and the must-nots are what the person reads when the plan is shown.
- **Patterns live in `knowledge/patterns/` with `P-n` IDs**, so `check` resolves each citation and
  `pace` counts them.
- **Measured first:** two `pace` columns ship alone before release 3; patterns cited comes with
  release 5 (§6).
- **The falsify lexer stays for a stack with no lcov** (§3 *Proof*).
- **pulse-v2 adopts first**; connect follows two weeks later (§6 *Bringing the projects over*).

Nothing is open (§8).

## 0. Evidence

### Sources

- **pace:** `spry pace` over connect (270 slices, 2026-11-04 → 12-07) and pulse-v2 (317 slices,
  11-05 → 12-07).
- **The projects:** both projects' plans, configs, git logs, local process files and Claude Code
  transcripts (11-06 → 12-07 only).
- **Issues:** the 34 spry GitHub issues.
- **spry itself:** an anatomy of `spry.py`, the skills and the process files.
- **pulse-v2-antigravity:** a clone of pulse-v2 made 2026-11-09 to try Antigravity for QA. It is
  frozen at 0.40.0, with one gate run and no commits of its own.

### What spry is now

| | 2026-10-08 | 2026-12-07 |
|---|---|---|
| `spry.py` | 1,225 lines | 13,519 lines · 48 commands · 574 functions · 246 regex calls |
| `DESIGN.md` | 323 lines | 2,308 lines (§23 *Built* alone is 521) |
| Process files | 558 lines | 2,428 of 2,452 budgeted — 24 lines of headroom |
| CHANGELOG | CH-1 | CH-119 · 2,460 lines · 108 versions |
| Skills | 13 | 34 |
| Config | — | 135 keys, defaults in 9 separate dicts |
| Tests | — | 460 tests, 7,028 lines, 213 s |
| Concepts a newcomer meets | — | ~150: 15 item types, 12 ID families, 4 ways to build a slice, 5 locks/claims, 9 hooks, 24 front-matter fields |

The process budgets held, so the growth went into the tool (11×), the config and DESIGN.

### Where a slice's time goes (pace)

Shares of active time. The rows overlap: checks run inside review and fixes, so the shares add up to
more than 100%.

| | connect | pulse-v2 |
|---|---|---|
| Active time, median / p90 | 1h22 / 3h58 | 51m / 1h52 |
| Tokens, median slice / per 100 lines | 4.4M / 481k | 2.2M / 609k |
| Checks + waiting on background checks | 42–44% | 37% |
| Review + its fixes (checks at close included) | 35% | 39% |
| The agent's own fix work | ~3.5% | ~3.5% |
| Waiting on a person (all phases) / at the merge | 18% / 4.6% | 23% / 7.6% |
| spry's own bookkeeping commands | 6% | 11% |
| Full gates a slice / of them with tests | 4.2 / 1.9 | 3.9 / 1.6 |
| Quiet retries, time lost | 170, 17h | 117, 7.6h |
| Top red checks | lint 230, affected tests 142, format 128, types 103 | lint 310, format 145, types 82 |
| Falsify: controls / survived / unreliable | 13,337 / 31% / 14% | 4,604 / 34% / 7% |
| Design review: slices with a Blocker, share of spend | 43 of 133 (32%), 2.6% | 32 of 186 (17%), 3.8% |
| Close review: slices with a Blocker, share of spend | 26%, 12% | 9.5%, 15% |
| Bugs filed later | 19 | 13 |
| Asked the person vs choices taken alone | 72 vs 1,391 | 57 vs 1,051 |

- **Slices got slower, not dearer.** In slices of 300–1,300 lines, time per 100 lines went from 7m28
  to 26m06 in connect and from 7m08 to 10m45 in pulse-v2. Tokens per 100 lines stayed flat or fell.
  The rise is waiting, and it came while steps were added: design review, recorded reviews, step
  commits, falsify `--whole`, several sessions on one laptop.
- **One laptop, three sessions:** swap full and load 26–32 on an 8-core M1
  (`connect/.spry/machine-load-task.md`).
- **Small slices cost about 3× per line.** Under 300 lines: 28m47 and 956k tokens per 100 lines.
  At 2,500 lines or more: 4m15 and 332k (connect).
- **Bugs against slice size are mixed.**
  - **Per slice:** they rise with size (connect 0.02 → 0.15 a slice).
  - **Per 100k changed lines:** connect has 5.7 at ≤ 1,300 lines against 3.7 above it; pulse-v2
    has 4.8 against 7.1.
  - With 32 bugs in all, size is not shown to cause them.

### How the projects use it

| | connect | pulse-v2 |
|---|---|---|
| Real slices under story / task / bug | 280 / 140 / 178 | 418 / 311 / 234 |
| New stories vs new tasks+bugs after the writ import | 27 vs 311 | 189 vs 400 |
| Bookkeeping commits | 1,261 `docs(plan)` (415 new slices), 570 claims, ~480–506 index | ~2.9 per merged PR |
| Criteria proven by test titles | 583 / 714 | 2,201 / 2,592 |
| `checks.md` check-log rows | 0 | 17 |
| `/spry:update` runs | 27 | 25 |
| Vendored process differing from the plugin | 9 files, 98 lines | 11 files, 259 lines |

- **Both projects override the process with a local `catch-up.md`** (98 and 104 lines, since
  2026-10-16). It sets one PR per story and two lanes. The lanes are chosen by *who approves*, and
  the light one merges without asking. It also logs reversible choices instead of asking, and cuts
  claims, conflict checks, close summaries and falsify. It asks spry for feature-sized PRs and one
  PR for several bugs or tasks. Part of it was upstreamed as `rigor: 0`.
- **Skills run** (typed or through the Skill tool): `slice-close` 199/222. Never run in either
  project: `explore`, `status`, `retro`, `security-audit`, `test-scenarios`, `epic`. Rarely:
  `pace` 2/4, `tidy` 2/2, `memory-check` 2/4.
- **Config moved away from the shipped defaults:**
  - `rigor` 1→0, design review switched on;
  - `fresh_context` 150k → 300k/200k, `steps.max_lines` 800 → 2,500/1,500;
  - `falsify.timeout` 600→180 and `parallel` → 1 (connect); long `falsify.exclude` lists;
  - `worktrees.max` 4→7 (pulse-v2).
- **CI:**
  - connect has run no tests in CI since 2026-11-01 ("too slow"), and before that spent three
    weeks blocked by billing;
  - pulse-v2's gate workflow has been off on pull requests since 2026-11-01;
  - in both, `spry check` is the only job that still runs on every PR;
  - a private repository on GitHub's Free plan cannot require checks or up-to-date branches.
- **Built locally because spry lacks it:**
  - catch-up mode and its order file (`catch-up-sort.md`);
  - a heavy-check lock, later upstreamed;
  - `keep-first-run.ts`;
  - a migration-number uniqueness check;
  - direct pushes to `dev` for plan-only changes (D-227, D-256);
  - `### Questions` routed to the linked issue;
  - the skills `/product-docs`, `/product-guide`, `/app-review`, `/screen`, `/design-system`;
  - Gherkin tags and approval rules by path.
- **Issues:** 11 of 34 are about falsify, 6 about gate speed and locks, 4 about pace, and 2 each
  about budgets against generated blocks, Windows, and owners.

### What earns its cost

- **Criteria cited in test titles:** 82–87% proven, nearly free.
- **Design review:**
  - finds Blockers on 17–32% of slices for about 3% of spend, and both projects turned it on;
  - the sampled Blockers are real: a published field changing silently, foreign keys that break
    purges, a secret that leaks.
- **The plan as a folder tree, with derived status.**
- **Steps committed by the tool**, so a slice can be resumed.
- **The gate's fingerprint, the red-gate log, and `pace` itself.**

### What costs more than it shows it returns

- **Falsify: its method costs; its value is unmeasured.**
  - **Cost:** about 7% of time (50.5h in connect and 17.5h in pulse-v2, mostly in the background)
    and 1,962 lines of code, the largest area of the tool.
  - **Noise:** 1,032 and 835 controls skipped. Most accepted survivors are test doubles, demo data,
    dev CLI argument checks or unreachable invariants, and 275 in connect also "survived at
    origin/dev too".
  - **Patches:** CH-115, 117 and 118 patched its hand-written JS lexer, all in one week.
  - **Value:** close summaries show survivors turning into tests ("one survivor … now has its
    test"). The step log says how many only as an upper bound: about 1,150 controls in connect
    and 210 in pulse-v2, against 2,565 and 1,395 survivors on the first run. Pieces (`--for`) and
    reruns of unreliable controls make the same pattern. §22 (CH-57) already rejected reading
    value from run counts.
  - **The firmest evidence:** pulse-v2's 39 rows reading "caught at REF", where a branch lost a test.
- **Gate reruns:** four full gates a slice where the process expects one; 62 and 24 reruns on
  unchanged code; lint and format are the top reds, and a tool can mend both.
- **Close review:** 3.3 and 2.7 agents a slice, about 1,800 Nits. It costs tokens (12–15% of spend)
  more than wall time.
- **Bookkeeping in git:** about 2.7–2.9 commits per product PR.
- **The same ceremony on small work:** that is what catch-up mode cut.

### What a slice writes

Measured 2026-12-08. Slice documents — 787 files in connect, 1,229 in pulse-v2 — are 99k of the
146k lines under connect's `spry/plan/` and 115k of pulse-v2's 216k; slices under `spry/history/`
are left out. The
table is the slices closed since 2026-11-01, 329 in connect and 530 in pulse-v2, except its last
two rows.

| | connect | pulse-v2 |
|---|--:|--:|
| Lines a slice document | 179 | 124 |
| of them `### Falsify` (written by the tool) | 38 | 15 |
| of them `### Steps` | 32 | 20 |
| of them `### Tests` | 11 | 8 |
| of them `### Conflict check` | 8 | 7 |
| Test lines per source line, whole repository | 0.75 | 1.24 |
| Falsify seconds a control, pace's *a control* column | 14 | 14 |

- **A work order says the change twice before the diff says it a third time.** connect's SL-777 has
  72 source lines, 235 test lines and 101 document lines; its `### Steps` and `### Tests` describe
  the code and the tests in English.
- **Generated files and fixtures count as source**, so the true test ratios are higher.
- **Seconds a control is timed** in pace's step log: 13.6 s in connect, 13.8 s in pulse-v2.
- **Merging tests afterwards saves counts, not lines, and costs falsify time.** In pulse-v2, T-319
  took 43 tests to 15 and saved 44 lines (118 estimated); T-321 saved 3 lines (32 estimated) for
  an estimated 23 minutes of falsify; T-323 saved 62 for an estimated 27.
- **One file can set the price of every control that reaches it:** connect's
  `workflow-executor.integration.test.ts` is 6,025 lines.
- **`test-review` and `tidy` arrived after both projects were built**, so they find copy #2 only
  once it exists. `tidy` has run twice in each project.
- **`writing.md` already holds what STE, Diátaxis and BLUF would add:** one term per concept, no
  hedging, one fact per line, the summary first. Those make sentences clearer, not fewer.

## 1. What to get rid of

"Remove" means from the plugin. A project that wants something keeps it as a local process change.

### Whole features

- **writ adoption:**
  - `process/from-writ.md`: 450 lines, 18.5% of all process, vendored to every project;
  - the *Adopted before CH-7/21* fix-ups, `skills/adopt`'s writ branch and
    `site/design/writ.html`;
  - both writ projects are adopted. Keep only the tool's reading of `spry/history/`.
- **`owners --from-prs`:** a one-time backfill, already done.
- **`say`, `watch` and the progress log:** about 380 lines; `say` was used 2 and 0 times. Fold what
  `watch` shows into `worktree list`.
- **`install --agent cursor|gemini|claude`:** no project uses them, and the Antigravity trial fell
  back to naming process files by hand. Keep `generic`.
- **The rigor ladder, levels 2–5:** an unbuilt draft in DESIGN §25.
- **The falsify lexer:** guard and table-test detection by regex (`skip_code`, `table_tests`,
  `test_around`, about 480 lines). Coverage picks instead (§3); the lexer stays only for a stack
  with no lcov.
- **`view`, `hooks` and `done` as commands of their own:** fold them into `backlog` and `status`
  sections. `serve` stays.
- **`spry run`:** no skill calls it and it was used about 3 times a project, but it is the
  conductor that exists today (§26). Keep it until `next` (§3) shows which form of conducting
  gets used, then keep one.

### Skills (34 → about 22)

- **Merge:**
  - `milestone`, `epic`, `feature` and `story` → `plan <level>`: one procedure, one shape;
  - `security-audit` and `prelaunch` → `audit`;
  - `status` and `work-report` → `status`.
- **Keep separate, as settled:**
  - `slice-plan` and `slice-build`: a model per session (§22, 2026-11-18). `slice-open` stays as
    the two in one session;
  - `pace`, `memory-check` and `retro` (§22, 2026-10-31);
  - `update` and `contribute`: they go opposite ways;
  - `tone`: per clone, never team-wide.
- **Out of the core:** `explore` (never run), `test-scenarios` (never run), once the QA add-on
  exists to take them (§6, release 2).

### Concepts and switches

- **The `claimed` state, and `take` as its own stage**, under `mint: main`: the remote branch is
  the claim (§3).
- **Switches:** `slices.design_review`, `planning.review` and `slices.pick`. The 9 `hooks.*`
  booleans become one list.
- **Slice template sections:**
  - `### Covers`: said three times;
  - `### Tests`: re-derived at close;
  - `### Follow-ups`: those items have their own files;
  - the Falsify table moves out of the slice file (§3): it is 11–21% of slice text and pushed
    connect's slice budget from 200 to 700.
- **`## Conflict check` as a dated section on every plan item:** keep the findings; drop the
  section when there are none.
- **Compatibility paths** for data from before CH-25, CH-40, CH-52 and CH-88 (`slices.mode`,
  `issues --legacy`, a slice's `issue:`), once the migration release (§6) has converted that data.

### Documents

- **DESIGN §23 *Built*** (521 lines) repeats the changelog. **§22 *Settled*** (171 lines) and the
  *Rejected* lists become decision records.
- **CH citations:** 237 in DESIGN, 122 on the site and 15 in the tool's output. DESIGN describes
  what is; the changelog and git hold when.
- **README's "Status: untried":** about 1,500 slices have run on two projects.

### Contradictions to fix whatever else happens

- **`test-all`:** "only when a person asks" (`skills/test-all/SKILL.md:3`, `slicing.md:230`), yet
  `testing.md:13-14` and `merging.md:95-96` run it unasked.
- **Default tone:** `chat.md:13-14` says 5; `pace`, `retro` and `memory-check` assume 7.
- **Who runs conflict checks:** `conflicts.md:8` and `interview.md:8` leave out `slice-plan`, `bug`
  and `task`, which run them.
- **Who writes the work order:** `templates/slice.md:17` says only `slice-open`.
- **`gate.keep_going`:** the tool reads it, but it is missing from the config template.

## 2. What to add

- **An order on the backlog.**
  - `order:` on items, or one ranked list per milestone.
  - Catch-up keeps `catch-up-sort.md` because the backlog has none.
  - **This reverses §22 (2026-10-09, "no priority field").** The reversal is deliberate, and its
    evidence is that both projects keep a hand-made order outside spry.
- **Fix before check, for lint too.** Today `fix` covers only the formatter, yet lint is the top
  red check (230 and 310 red runs). Run `eslint --fix` or `ruff --fix` on the step's files before
  the fast gate.
- **One heavy-check queue per machine, on by default.** It is sized to the machine, and gates always
  run in the background. 46% and 29% of slices had quiet retries; connect lost 17h to them.
- **Choices taken, shown at the merge.**
  - 1,391 choices were taken alone, against 72 asked.
  - Listing a slice's choices in the merge ask lets the person check the third decision they own.
- **Value beside cost in pace:**
  - for falsify: a survivor ends as test added or accepted;
  - for review: a finding ends as fixed or rejected;
  - for design review: a Blocker ends with the plan changed.
  - Without these, pace can name a step's cost but never its return, so no step is ever removed.
    **This comes first (§6).**
- **What a slice writes, in pace** (§0 *What a slice writes*):
  - document lines per 100 code lines;
  - test lines per source line, in the slice's diff — not §0's whole-repository ratio;
  - patterns cited, from release 5.
  - Falsify seconds a control is pace's already (*a control*).
  - The first two read slice files and `git diff --numstat`, so "before" comes from history, and
    they ship alone, ahead of the split (§6).
- **Knowledge that crosses slices:** patterns, a lean work order and tests shaped at the plan (§3
  *Written once*).
- **The slice-size cap as a measured default, not a hard limit.**
  - Bugs per line do not rise with size (§0), and small slices cost 3× per line.
  - Keep `steps.max_lines`, and set its shipped value from pace's bug and cost columns once the
    value columns exist.
- **Local process changes that survive an update:** overlays (§3). pulse-v2 lost its UTF-8 fix
  twice; 98 and 259 lines differ from the plugin.
- **Batched small work: a task absorbs bugs and tasks.** Small slices cost about 3× per line, and
  53–57% of slices are tasks and bugs (§3 *The unit of work*).
- **Upstream what the projects keep rebuilding:**
  - keep the first failing run's log;
  - migration-number uniqueness, as a stack check;
  - questions routed to the linked issue;
  - `app-review`'s ledger, where a fresh agent refutes findings;
  - `product-docs` and `product-guide` belong in the long-planned `spry-web` add-on, not the core.

## 3. spry v2 — from scratch

### What spry is for

A person decides three things: the criteria, anything hard to undo, and the merge. Everything in
between runs without them, because the tool's checks stand in for watching. The plan is in plain
words in the repository, and progress is derived from it.

That promise held up. 82–87% of criteria are proven by tests, and design review catches the
hard-to-undo choices. What failed is the cost of keeping it:

- about 40% of a slice is waiting on checks;
- the same ceremony applies to a 50-line bug fix as to a feature;
- the teams wrote their own lighter process within a week of adopting.

v2 keeps the promise and rebuilds how it is kept.

### Principles

1. **The tool conducts; the agent works.**
   - Every step the tool can say, it says (`next`, §3), and it verifies what was done.
   - Prose holds only judgment: how to write a work order, what a reviewer looks for, when to ask.
   - Evidence that prose rules do not hold: pace's rule "never propose wording it again", and the
     four gates a slice.
   - `spry run` was barely used, so conducting inside a session (`next`) is tried before more of
     it across sessions.
2. **Every step shows its return.** pace records the outcome of each step, not only its cost. A
   step whose outcome stays silent for N slices goes, as any step does.
3. **A check runs once per answer.** One queue per machine; mend before check; one full gate with
   tests a slice.
4. **The proof is local; CI is a convenience.** Nothing waits on a CI that may never start.
5. **Git history is for the product.** Claims and progress refreshes stay out of the main branch's
   log. IDs stay, because the conflict check needs other sessions' plans (§3 *Bookkeeping*).
6. **Small enough to hold in your head:**
   - about 22 skills;
   - process under 2,000 lines, with writ out;
   - one config schema with every default in one place;
   - DESIGN under a budget.
7. **Kept from 0.x:**
   - status derived, never typed;
   - plain words in plan items;
   - files the only source;
   - one parent per item;
   - the folder tree as the hierarchy;
   - criteria cited in test names;
   - the same for one person or ten;
   - `mint: main` and `mint: local`.

### The plan

- **Levels:** milestone → feature → story by default, with epic opt-in (`/spry:epic` was never run).
  Tasks and bugs sit under any level and are first-class.
- **`order:`** on items, read by the backlog (§2; reverses §22).
- **Templates trimmed:** the conflict check records findings only.
- **One planning skill:** `/spry:plan <milestone|feature|story|task|bug> [#issue]`.

### The unit of work

- **A slice is one PR, under one parent** (as now), with steps committed by the tool (as now).
- **Batching small work: a task absorbs bugs and tasks.**
  - `absorbs: [B-7, T-9]` on a task, whose slices fix them all.
  - An absorbed item is done when the task that absorbs it is done; it keeps its own folder and
    parent.
  - The backlog lists absorbed items under the task, not as work of their own.
  - `check` refuses an item absorbed twice, an absorbed item with slices of its own, and a cycle.
  - A bug's `introduced_by` still counts against the slice that caused it.
  - pulse-v2 built something close (#89).
- **Size:** `steps.max_lines` stays, as a measured default (§2).

### Written once

A slice is written well and alone. What an architect adds is what crosses slices, and it is carried
by steps that already exist: the work order, the design review and the merge ask. No new skill and
no new template section. New asks: `init`'s, once a project, and the one-off harvest (§6 *Bringing
the projects over*).

Part is built, and moves earlier:

- the close review reports a re-implemented helper as a Should (`reviewing.md` → *Conventions*);
- `tidying.md` has the shared-code convention recorded at the first tidy;
- `slicing.md` *Plan* proves a criterion once, at the lowest layer, in its `Tests` guidance;
- the five test kinds are `test-review`'s (`testing.md`).

- **Patterns: `spry/knowledge/patterns/`, one file each, `P-n`.**
  - An entry holds its name, when it applies, an **exemplar path in the code**, the test shape it
    needs and the guards it carries. The code is the pattern; the entry points at it.
  - **Admitted from its second use**, at most 15 lines. The offer is a line in the merge ask,
    beside the choices taken (§2) — never a question of its own.
  - A work order cites it: `` `purge.ts` — P-7 batch loop over `message` ``, one line.
  - `check` resolves every `P-n` and its exemplar path; `pace` counts citations, and one never
    cited is offered for removal.
  - **Told from a convention by two things:** a pattern has an exemplar path and a test shape, and
    is cited by its ID. A convention is a rule with its why, and has neither.
  - `compacting.md`'s routing row "a pattern, its example, its exception" → conventions changes to
    name both homes. Conventions that pass the test move — moved, never restated.
- **The work order holds what the diff cannot show.**
  - `### Steps`: per file, the contract — a signature, an invariant of that file — or a `P-n`, and
    what existing code it is built on. Not the implementation in English.
  - **A contract is still enough to build from in another session** (`slicing.md` *Plan* 2): the
    names and shapes a file adds stay; the how, in English, goes. `slice-build` still asks when a
    step is short (`docs/decisions/settled.md`).
  - **A rule is written in one place:** what holds inside one file is in its step; a decision,
    convention or rule the whole slice could break is in `### Must not`, as a link.
  - **`### Tests` goes, as §1 has it.** A test file is a file of its step: its bullet gives the
    criterion, its **layer**, and the table, file or fixture **it joins**. A new test file or a new
    start (app, database, server) carries its reason.
  - **A re-implemented helper becomes a Should at design review**, from a Should at close: the
    reviewer searches for each name the plan would define, and an accepted Should changes the work
    order before any code (`slicing.md` *Plan* 4).
  - `### Conflict check` stays as release 2 left it: the findings, or `None.`.
  - **New slices take this shape in release 5; closed slices migrate in 7**, as with the falsify
    sidecar.
- **Tests shaped at the plan, by `test-review`'s own kinds** (`testing.md`): subsumed, one table,
  one start, several criteria and proved below.
  - **The design review refuses them**, from each step's test bullets, before the test is written.
    slice-plan does not read `testing.md`, so the five kinds move into `slicing.md` *Plan*, a line
    each, in place of its `Tests` guidance.
  - **A criterion is proven once, at the lowest layer that can see it.** A higher layer adds one
    wiring test a seam.
  - **A test map a package**, in its conventions: each layer, what it proves, its fixture.
- **Code a cheap test can reach.** Guards live in pure code where a unit test reaches them; the
  design review asks where each new guard lives and which test reaches it. That is what a falsify
  control costs.
- **A run-time ceiling a test file:** `tests.file_seconds`, unset by default. `merge-check` warns on
  a test file the slice touches that is over it in the last JUnit report (`tests.junit`). A
  warning, not red: run time moves with machine load (§0). A file over it is split when it is
  small, not at 6,025 lines.
- **`init` and `adopt` ask where shared code lives**, a line a package, rather than the first tidy.
- **`test-review` and `tidy` stay**, for what gets past the plan.
- **No process budget rises.** `testing.md`, `reviewing.md`, `compacting.md` and `tidying.md` are at
  theirs, `slicing.md` is at 395 of 400, `merging.md` 114 of 115 and `setup.md` 112 of 115, so each
  rule added names the lines it replaces in the same entry. A pattern's and a test map's own rules live in their templates.

Expected on new slices — estimates, to be replaced by the pace columns:

| | Today, connect / pulse-v2 | Expected | Sure? |
|---|---|---|---|
| Slice document, lines | 179 / 124 | about 115 / 93 | fairly |
| of that, by the falsify sidecar (*Proof*, decided before) | | −37 / −14 | yes |
| of that, by *Written once* | | about −27 / −17 | fairly |
| `### Steps` and `### Tests` together | 43 / 28 | about 16 / 11, in `### Steps` | fairly |
| Tests in new work | — | 30–50% fewer | a guess |
| Test lines in new work | — | 10–20% fewer | a guess |
| Falsify seconds a control | 14 / 14 | about 6–8 | a guess |
| New source lines, from reuse | — | 5–10% fewer | a weak guess |

- **The document cut saves reading — the person's and the reviewer's — more than slice time.**
  Checks are about 40% of a slice and review about 37%, overlapping (§0).
- **The time comes from the tests:** fewer starts, smaller files and cheaper controls shorten the
  gate and falsify.

### Rigor and lanes

- **No new lanes concept.** What the review drafted as lanes already exists as `rigor: 0` (light),
  `slices.light.max_lines` and `slices.light.never`. Both projects use them.
- **What changes:**
  - **Design review always runs at rigor 1.** The switch goes; both projects turned it on.
  - **Light is checked at close, not guessed at plan.** Today a slice that outgrows light is warned
    at merge-check. v2 adds the paths catch-up's light lane cannot see — a new dependency, a
    deleted column, a changed public contract — to `light.never` patterns the tool tests on the
    diff.
- **Catch-up's light lane merges without asking. v2 does not.** So the projects keep the approval
  part of `catch-up.md` as a local change, or drop it; spry does not take it.

### One command conducts

- **`spry next [SL-n]`** prints the next action and exactly what to read for it.
  - It merges `brief --as`, `proc --for`, `step`, `publish`, `take` and `link`.
  - Run again after the action, it verifies the action and records it.
- **The skills stay** (§1), each looping on `next` within its phase.
- **Any agent** that can run a command and read its output can follow `next`.

### Checks

- **A machine-wide queue, on by default.** Slots are set from CPU and memory; every gate runs in
  the background and reports once.
- **Mend before check:** every `fix`, formatter and linter alike, runs on the step's files before
  the fast gate.
- **One full gate with tests a slice.** A rerun on the same fingerprint is refused unless a failing
  file changed; load is classified as now. The target is gates with tests going from 1.6–1.9 to 1.

### CI — `ci.mode`

- **`light`, the default:**
  - one job, no dependency install;
  - on a PR, `check --base`; on a push to the main branch, `index` and `issues --sync`;
  - about one billed minute a run.
- **`off`:** no workflow. `merge-finish` refreshes the tables and syncs issues locally, as it already
  does when CI left them stale (CH-33).
- **`full`:** today's template, for a paid plan or a public repository.
- **The tool follows the mode:**
  - `merge-ready` never waits for, or asks about, a check the mode does not run;
  - the local gate on the PR's head is the proof, not CH-15's exception with a reason asked at each
    merge.
- **The local gate posts its result as a `spry/gate` commit status** on the head commit, through
  `gh api`.
  - It costs no minutes and shows on the PR.
  - `merge-check` reads it, so a closer on another machine sees it.
  - A status is a record, not a lock: anyone with write access can post one.
- **What `light` gives up, and what replaces each:**
  - **The main branch moving under a PR:** `merge-finish` gates the rebased head locally. Today that
    is a written convention in connect.
  - **The full suite on main and nightly:** `test-all` runs locally, and the upkeep line in `status`
    says when it has not run for N days.
  - **An index refresh when CI does not start:** the refresh is idempotent, so whichever of CI and
    `merge-finish` runs first does it.
- **`/spry:init` asks for the plan and the repository's visibility**, picks the mode, and writes
  that mode's workflow.

### Proof

- **Kept as is:** criteria in test titles, and "a test gains, never loses".
- **Falsify on every slice, with coverage picking what it mutates:**
  - With `falsify.coverage` set, an added guard that no test reaches is reported `survived — no
    test reaches it` with nothing run.
  - Only the guards a test reaches are mutated.
  - Unreached guards are the gaps falsify exists to find, so they are reported for free, never left
    out.
  - Without coverage, drafting is as today. Coverage is the recommended setup, not required,
    because a stack may have no lcov. Both projects have it by 2026-12-08, connect on each runner.
- **The lexer goes where coverage exists, once coverage drafting is proven** on both projects. A
  stack with no lcov keeps it, so falsify still runs on every slice (Chetan, 2026-12-08).
- **Noise is excluded before drafting:** test doubles, demo data, dev CLIs, and guards that already
  survive on the main branch. Today they are accepted one by one afterwards.
- **A stack may name a native mutation tool** in its profile (Stryker incremental, mutmut), as
  CH-112 did for upkeep tools.
- **A survivor ends as `test added` or `accepted: <reason>`, recorded** (§2), so pace can show what
  falsify returns.
- **The Falsify table moves to `SL-n.falsify.md`** beside the slice, with one summary line in the
  slice.
- **QA:** `checks.md` scenarios and the check log stay as the manual proof path, optional; `explore`
  and the QA page move to an add-on.

### Review

- **Design review: always at rigor 1.**
- **The close review posts Blockers and Shoulds.** Nits go in one collapsed list the author may
  apply or ignore, without an ask.
- **One reviewer for a slice of up to N steps**, with step and seams reviewers above that. This saves
  tokens (12–15% of spend), not much wall time.
- **pace records each finding as fixed or rejected.**

### The merge

- **The person's yes stays, one slice at a time.**
  - A batch merge was considered and dropped. A person's wait at the merge is only 4.6–7.6% of
    slice time.
  - Rebasing between merges would need a gate each time, by `merging.md` step 5.
- **The merge ask lists the choices the agent took alone**, next to the `!` lines.

### Bookkeeping, under `mint: main`

**Why `mint: main` exists:** two sessions or people must never take one ID or build one slice, and
the push is the lock. Bookkeeping commits in connect: 1,261 `docs(plan)` (415 of them new slices),
570 claims, and about 480–506 index refreshes.

- **The claim is the slice's remote branch, created atomically.**
  - `claim` makes a commit of its own on the new branch: the slice's `planned_by` and `owner`, and a
    nonce.
  - It pushes that commit with `--force-with-lease=refs/heads/sl-<n>-…:`, which succeeds only if
    the branch does not exist.
  - **The commit must be unique.** Pushed at the main branch's tip, two clones push the same commit,
    and the second gets `[up to date]`, exit 0 (tested with git 2.56). A different commit is
    refused (`stale info`).
  - `claim` treats a porcelain `=` as refused.
  - Changes elsewhere in the tool:
    - `holder`, `claimed` and `refuse` read the remote branch, not `branch:` on main;
    - the backlog fetches with `--prune` before listing what is in progress;
    - `release` deletes the remote branch, refusing if it holds commits beyond the claim;
    - `link --branch` goes through the same lock.
  - **Removes** the 570 claim commits.
- **IDs stay on the main branch** (`new` as now).
  - A new item's file is there for every other session's `related` and `find`, so the conflict
    check sees plans in flight, and the merge base holds the file.
  - A counter ref would take the ID without a commit, but the conflict check would stop seeing
    other sessions' plans. Rejected.
- **Generated tables:** at most one refresh a day under `ci.mode: light`, or at the merge under
  `off`. `serve` and `view` show them live. **Removes** most index commits.
- **`mint: local` stays**, unchanged. It is the default, the only mode for a protected main branch
  and for working offline (§22, 2026-10-10). The branch claim can give it a lock it lacks today, as
  an option.
- **Net:** about 45% of bookkeeping commits go, with the same protection against two sessions
  taking one ID or one slice.
- **The spike** (2026-12-08, `chetanism/spry`, two clones, throwaway `spike/claim-*` branches, since
  deleted):
  - **Five races with distinct commits:** exactly one won each. GitHub refuses the other on the
    server, `[remote rejected] (cannot lock ref …: reference already exists)`.
  - **A claim after the first had landed, fetched:** `[rejected] (stale info)`.
  - **The same commit pushed twice:** `= … [up to date]`. The hole is real on GitHub too, so
    `claim`'s own unique commit, and treating `=` as refused, are required, not optional.

### Learning

- **`pace`, `memory-check` and `retro` stay as they are**, with value columns added (§2).
- **pace keeps reading Claude Code's logs**, isolated in its own module, because that format is not
  a stable API.

### The tool

- **Source in modules, shipped as one file:**
  - modules: `tool/src/spry/{config,plan,slice,gate,falsify,pace,serve,hooks}.py`;
  - built by a stdlib build script into the vendored `tool/spry.py`;
  - stdlib only, 3.10+.
  - AGENTS.md's "One file" rule becomes "one file shipped" first (§6).
- **Commands grouped:** `plan …`, `slice …` and `next`, `gate`, `falsify`, `pace`, `worktree`,
  `serve`, `hook`. The old names stay as aliases until 2.0.
- **One config schema:** defaults, types and descriptions in one table; `spry config --explain`;
  `check` refuses an unknown key.

### Distribution

- **Process files stay vendored and untouched.**
  - A project's changes go in `spry/process/local/<file>.md` as overlays: add after `## X`, or
    replace `## X`.
  - Each overlay records a hash of the section it changes. `update` and `check` warn when the
    plugin's section changed underneath it.
  - Skills read process files only through `proc`, which applies the overlays. `check` refuses a
    skill or process file that names `spry/process/*.md` for reading.
  - A local file that overrides everything, like `catch-up.md`, stays a local file named in
    AGENTS.md.
- **Releases are batched, about weekly**, with one update per release.

### Documents

- **`DESIGN.md`:** the current spec, under a budget of about 800 lines.
- **`docs/decisions/`:** settled and rejected options, each with its evidence.
- **The changelog:** history.
- **The site:** updated in the release that changes what it describes, as AGENTS.md requires.

### What v2 is not

- Not a rewrite. Every part above exists in 0.x or in a project's local process today.
- Not automatic merging, and not merging without a person.
- Not a multi-agent product. It is Claude Code first; other agents can follow `next`.

## 4. Cleaning up the CH entries

### Facts

- 119 entries, 2,460 lines, median 18 lines.
- 45 entries say `Adapt: nothing` and `Migrate: nothing`. 22 of those still touch vendored `process/`
  or `templates/` files, so about 23 are truly tool-only. Replacing the tool takes those, yet
  `/spry:update` offers each one alone.
- A new project starts at the latest baseline and never reads an old entry. Only connect (CH-118)
  and pulse-v2 (CH-116) read them; antigravity (CH-51) is an abandoned clone.
- `/spry:update` reads only the installed plugin's `CHANGELOG.md`, and Claude Code installs only the
  newest plugin, so a project can never update through an old plugin version.
- `CH-n` is cited 237 times in DESIGN, 122 on the site, 68 in tests, 15 in the tool, and 6 in
  process files and skills.

### Proposal

1. **Freeze 0.x, readable.**
   - Move CH-1 … CH-119 to `plugins/spry/changelog/0.x.md`, not vendored.
   - `updating.md` §2 reads it only when a project's `spry_baseline` is in it, then the live file.
   - Bring connect and pulse-v2 up to CH-119 first, so in practice nobody reads it.
2. **No single "spry 2.0" entry.** Each v2 release carries its own entries as now. 2.0 is the version
   number of the release that removes the aliases and the compatibility paths, not one big
   migration.
3. **Entries grouped by release from now on:**
   - a release heading, `## 0.109.0 · 2026-12-14`, holds that release's entries;
   - an entry needing a choice, a migration, or a vendored process or template change keeps today's
     shape and is offered alone;
   - a tool-only fix is one line under *Fixed* and taken without an ask;
   - once overlays ship, a process change with no local overlay on its section is taken without an
     ask too;
   - AGENTS.md's rule becomes "a CH entry per change a project may want, and a version bump per
     release".
4. **History out of the texts that describe current behaviour.** DESIGN, process files, the site and
   the tool's output state what is. A test names a CH only where it pins a regression. Commit
   subjects keep `CH-n`.
5. **Shorter entries:** *Why* in three lines at most; the evidence goes in the commit or the
   decision record.

### Alternatives rejected

- **Squashing related entries into fewer:** it rewrites history that the projects'
  `process-changes.md` files cite, for no reader.
- **Deleting old entries:** it breaks those citations. The frozen file keeps them resolvable.

## 5. Other things worth knowing

- **Nothing gets removed.**
  - 119 entries added steps, switches and exceptions; CH-88 (one way to build) is the only real
    removal.
  - The process budgets ratcheted up to whatever the current size was, so complexity moved into the
    tool and config.
  - Principle 2 is the removal rule.
- **Fixing one incident at a time drives the churn.** CH-115, 117 and 118 each patched the lexer for
  one JS shape. When a heuristic keeps needing cases, change the method.
- **spry is developed by the people who use it daily on two products.** That is why it improves fast,
  and why each release must keep both projects working.
- **About 5% of decisions were asked.** 72 of 1,463 in connect; 57 of 1,108 in pulse-v2. Design
  review's Blockers show that some choices the agent took alone needed a person.
- **94–96% of requests make one tool call, and cache reads are 62–69% of spend.** Fewer, richer
  commands (`next`) cut requests.
- **Windows:** two issues so far. Keep a Windows run of the tool's tests.
- **The test suite takes 213 s**, mostly in git subprocesses. Split it per module and run the modules
  in parallel.
- **Duplicates in the tool:** `indent_of` (lines 4592 and 4886), `DATE` (135 and 1412), `QUOTED`.

## 6. From here to v2

- Each row is one release, measured with `pace --compare` against the one before.
- Both projects update to each release before the next starts.
- The site changes in the release that changes what it describes.

| # | Release | Contents | Measure |
|---|---|---|---|
| 1 | **CH cleanup, outcomes and the spike** | connect and pulse-v2 at CH-119 first; freeze CH-1…119 into `changelog/0.x.md`, entries grouped by release from here (§4); pace value columns (survivor → test or accepted, finding → fixed or rejected, Blocker → plan changed); the claim spike | every later row can be measured; every v2 entry in the new format |
| 2 | **Cut** | §1 removals; the contradictions; README status; DESIGN §22/§23 → decisions and changelog; CH citations out of DESIGN and the site (§4) | process and DESIGN lines; nothing a project uses lost |
| 2a | **What a slice writes** | two pace columns (§2), document lines per 100 code lines and test lines per source line, computed from history; nothing else | a baseline for release 5 on both projects, from before it |
| 3 | **Split the tool** | AGENTS.md "one file shipped" first; modules + build; one config schema; `main` as a dispatch table; behaviour unchanged, every test green | test time; size of later diffs |
| 4 | **Checks and CI** | queue on by default; mend lint; refuse reruns; background gates; `ci.mode`; `spry/gate` status | full gates with tests a slice (→ 1); quiet retries; CI minutes |
| 5 | **Review and proof** | Nits collapsed; one reviewer up to N steps; design review always; falsify by coverage with unreached guards reported; noise excluded; falsify sidecar; *Written once* (§3): `knowledge/patterns/`, the lean work order, tests shaped at the plan, the test-file ceiling, `init`'s shared-code line | review spend; Blockers found; falsify hours; survivors → tests; document lines per 100 code lines; test lines per source line; falsify seconds a control; patterns cited |
| 6 | **Claims and backlog** | the remote branch as the claim (from the spike); daily index; `order:`; `absorbs:` | bookkeeping commits per PR; claim races (none); active time per 100 lines on tasks and bugs |
| 7 | **Migration** | closed slices (about 1,900) to the trimmed template and the falsify sidecar; claimed state; compatibility paths removed | `check` clean on both projects |
| 8 | **Conductor and overlays → 2.0** | `next`; grouped commands, aliases removed; skill merges; process overlays; DESIGN rewritten | process lines; update conflicts; requests a slice |

The riskiest are 7 and 8, which change every project's files. They come last, after the measured
releases have shown what to keep.

### Bringing the projects over

For *Written once* (§3). The standards apply to new work; nothing closed is rewritten, and release 7
migrates closed slices' template by tool.

1. **Baseline:** both projects take the pace columns (release 2a), and each compares itself before
   and after with `pace --compare`. pulse-v2's `test-all` of
   2026-12-08, its first with `tests.junit`, is the "before" for test time.
2. **Harvest the patterns:** one run a package finds shapes used three times or more, to keep the
   first set small; one used twice is offered at its next use. The person admits 10–20 a project,
   expected, each pointing at its best exemplar.
3. **Write the test map and the shared-code line a package**, from what exists.
4. **Ceilings as ratchets:** a test file already over the run-time ceiling goes in a baseline at
   today's value, as `.jscpd-baseline.json` does for clones. Nothing turns red on the first day; a
   new file meets the real ceiling.
5. **Retrofit the costly few only:** ranked as `tidying.md` → *Report* ranks, with a file's falsify
   seconds as the test seconds saved. The top files get a `tidy: split`. No mass merge of tests: §0 shows
   what it returns.
6. **The touch rule:** a slice brings the tests inside its own diff to the standard, and nothing
   past it.

- **pulse-v2 first:** it closes more slices a week (530 against 329 since 2026-11-01), so the
  numbers arrive sooner. Both have `tests.junit` and coverage set. Both take release 5; connect
  starts steps 2–6 two weeks after pulse-v2.
- **Steps 2 and 3 run once release 5 ships the pattern and test-map templates.** They write
  knowledge files only, no code.

### Release 2 — Cut, as built

Chetan, 2026-12-08, on what §1 would have cost the projects:

- **`slices.pick` is fixed to `ask`.** connect sets `ask` and pulse-v2 `offer`. `planning.review`
  goes too: both run its default, `always`.
- **`explore` and `test-scenarios` stay** until the QA add-on (§3 *Proof*) exists to take them.
  pulse-v2 has its `explore` scripts set up.
- **A conflict check that finds nothing is one line**, `None.`, so `check` can still prove that it
  ran.

What §1 removes belongs to a later release when that release changes the same thing:

- design review always → 5;
- the falsify lexer → 5, where coverage exists;
- the claimed state and compatibility paths → 7, with the migration;
- slice template sections → 5 for new slices (§3 *Written once*), 7 for closed ones;
- the 9 `hooks.*` booleans → 3, with the config schema;
- skill merges, `view`, `hooks` and `done` → 8;
- `spry run` waits for `next`.

Version 0.111.0, one commit per entry, in this order:

| CH | Entry | Offered |
|---|---|---|
| 123 | writ adoption leaves the plugin: `from-writ.md`, adopt's writ branch, DESIGN §21 and the writ page; update deletes the project's copy and never `spry/history/` | alone |
| 124 | The contradictions: `test-all` only when asked, tone 5 by default, who runs conflict checks, who writes the work order, `gate.keep_going` in the template | alone |
| 125 | `slices.pick` and `planning.review` leave the config: pick asks, plan review always runs | alone |
| 126 | A conflict check that finds nothing is one line | alone |
| 127 | `watch`, `say` and the progress log go; `worktree list` shows each worktree's step and its session | alone |
| 128 | `install` writes the generic skills only | alone |
| 129 | `owners --from-prs` goes | with the tool |
| 130 | The tool, the skills and the process cite no CH | alone |

Then, without CH entries, since no project takes them:

- README's status;
- DESIGN §22 *Settled* and the *Rejected* lists → `docs/decisions/`;
- §23 *Built* removed, since the changelog holds it;
- the rigor ladder draft out of §25;
- CH citations out of DESIGN and the site.

| Lines | Before | After |
|---|--:|--:|
| process | 2,429 | 1,971 |
| templates | 880 | 878 |
| skills | 765 | 761 |
| DESIGN | 2,319 | 1,510 |
| tool | 13,617 | 13,386 |

The rest of the measure — `pace --compare` and nothing a project uses lost — comes once connect and
pulse-v2 have updated. Along the way the tests stopped git's background maintenance in their
repositories, which had failed one to three tests a run at random.

## 7. What the fresh review changed

A new agent that did not write this document reviewed it on 2026-12-07. It checked the figures
against pace, the slice files and git, and tested the claim lock on a bare repository. Each finding
it made was checked again before being taken.

- **The claim:** a second push of the same commit with an empty lease succeeds. The claim now makes a
  unique commit.
- **`mint: local`** stays: it is the default and the mode for protected or offline main branches.
- **Falsify:** coverage now reports unreached guards instead of dropping them. Value is an upper
  bound until outcomes are recorded, so outcomes come first.
- **Multi-task and cross-story slices** broke "one parent per item". They are now an open question
  (§8).
- **The size cap:** bugs per line do not rise with size. It is a measured default, not a hard cap.
- **Lanes:** not a new concept. They already exist as `rigor: 0` and `light.never`, and catch-up's
  light lane merges without asking, which v2 keeps out.
- **The batch merge was dropped:** the person's wait at the merge is 4.6–7.6% of slice time.
- **Skill merges** that reversed settled decisions (plan and build, pace and retro, update and
  contribute, tone) were withdrawn. `order:` is marked as the reversal it is.
- **Overlays:** each now hashes the section it changes, and skills read process files only through
  `proc`.
- **CH cleanup:**
  - 0.x, not 1.x;
  - the frozen file stays readable by `update`;
  - no single 2.0 entry;
  - "no ask" applies only to the 23 truly tool-only entries.
- **The path:** outcomes first; the spike early; a migration release; the site every release.
- **Corrected figures:**
  - pulse-v2 falsify controls: 4,604;
  - pulse-v2 design-review Blocker rate: 17%;
  - typed skill counts were doubled in the logs, now halved;
  - time shares overlap;
  - affected tests are connect's second red.
- **Not taken:** `merging.md:30-31` was listed as a contradiction; it is the by-hand path for PRs no
  slice names. Dropped.

## 8. Open

Nothing. Batched small work (`absorbs:`) and `order:` were decided on 2026-12-07 (*Decided*).
