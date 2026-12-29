---
title: spry v2 — review and direction
summary: What spry 0.x costs and returns on two real projects, what to cut, what to add, what v2 should be, how to get there, and how to retire the CH entries.
audience: 8
---
# spry v2 — review and direction

2026-12-07 · spry 0.108.0 · CH-119 · reviewed by a fresh agent the same day (§7) · widened
2026-12-09 against twelve other tools, for a wider audience (§0 *Other tools*, §3 *Trying and
adopting*)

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

Chetan, 2026-12-09, after the comparison with other tools (§0 *Other tools*):

- **v2 is judged by five goals: easy to use for new and existing projects, reliable, fast,
  organised, cheap.** They head DESIGN §1; its principles are the means. spry need not beat every
  tool — it must be the best option for anyone who works its way (§3 *What spry is for*).
- **Closed work is never reshaped.** Release 7's migration of 1,975 closed slices is dropped;
  the tool reads both shapes. Open items and config still migrate, each in the release that changes
  them (§6).
- **Trial mode is release 7**, in the migration's slot: try spry on one change with nothing
  committed, and leave with one command (§3 *Trying and adopting*). A new principle comes with it:
  *tried before adopted, removable at every stage*.
- **`retro` is cut** (never run in either project), reversing §22 (2026-10-31). `pace` and
  `memory-check` stay separate.
- **Full spry stays GitHub-only in v2**, and says so: draft PRs, merge checks, issue sync and the
  gate status all go through `gh`, and no adopter has asked for another host. Trial works with no
  host, by hand or with `gh`.
- **A skill a person starts is user-invoked; one a request, an answer to an ask or a subagent starts
  stays model-started** (§3 *Skills and process files*). Counted 2026-12-10: 19 stay, 9 become
  user-invoked, `retro` is cut.

Chetan, 2026-12-10:

- **A project may carry its own patches to the tool** (release 3b, §3 *The tool*). `/spry:update`
  replaces the tool whole and re-applies them, stopping on any that no longer applies, and `check`
  fails on an edit not saved as a patch. Hooks for each command and overrides by name are not
  taken (§3 *Considered, not taken*); two fresh reviews found no simpler route as safe.

Open items are in §8.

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
- **Other tools** (2026-12-08 → 09): Superpowers, OpenSpec, Spec Kit, BMAD, agent-skills, Kiro,
  Agent OS, Beads, Matt Pocock's skills, Aider's repo map, Taskmaster and Tessl — their repositories,
  issues, docs, and the two outside comparisons, Uvik and LogicStar. The notes are local and not
  committed (`alternatives/`, `proposals/trial-mode.md`); what v2 takes from them is in this
  document.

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
| Concepts a newcomer meets | — | ~150: 15 item types, 12 ID families, 4 ways to build a slice, 5 locks/claims, 9 hooks, 24 front-matter fields (counted by list on 2026-12-17, `docs/v2/concepts.md`: 146 at 0.139.0, with 37 front-matter fields, 13 ID families, 34 skills and 29 config keys) |

The process budgets held, so the growth went into the tool (11×), the config and DESIGN.

### Where a slice's time goes (pace)

Shares of active time. The rows overlap: checks run inside review and fixes, so the shares add up to
more than 100%.

| | connect | pulse-v2 |
|---|---|---|
| Active time, median / p90 | 1h22 / 3h58 | 51m / 1h52 |
| Tokens, median slice / per 100 lines | 4.4M / 481k | 2.2M / 609k |
| Checks + waiting on background checks | 42–44% | 37% |
| — of which checks, by what the background runs held (re-derived 12-09) | about 30–40% | about 30–37% |
| Review + its fixes (checks at close included) | 35% | 39% |
| The agent's own fix work | ~3.5% | ~3.5% |
| Waiting on a person (all phases) / at the merge | 18% / 4.6% | 23% / 7.6% |
| spry's own bookkeeping commands | 6% | 11% |
| Full gates a slice / of them with tests | 4.1 / 1.9 | 3.9 / 1.6 |
| Quiet retries, time lost | 170, 17h | 117, 7.6h |
| Top red checks | lint 230, format 128, types 103 (and 141 failed test steps in full gates) | lint 309, format 145, types 82 |
| Falsify: controls / survived / unreliable | 13,337 / 31% / 14% | 4,604 / 34% / 7% |
| Design review: slices with a Blocker, share of spend | 43 of 133 (32%), 2.6% | 32 of 186 (17%), 3.8% |
| Close review: slices with a Blocker, share of spend | 26%, 12% | 9.5%, 15% |
| Bugs filed later | 19 | 13 |
| Asked the person vs choices taken alone | 72 vs 1,391 | 57 vs 1,051 |

- **Slices got slower, and connect's dearer.** In slices of 300–1,300 lines, time per 100 lines
  went from 7m28 (connect's 36 slices before 11-15) to 26m06 (its last 10; 18m47–20m29 over its
  last 20–30), and from 7m08 to about 11m in pulse-v2. Tokens per 100 lines rose 38% in connect
  (493k → 679k) and stayed flat in pulse-v2 (497k → 481k). Most of the rise is waiting, and it came while steps were added: design review, recorded reviews, step
  commits, falsify `--whole`, several sessions on one laptop.
- **One laptop, three sessions:** swap full and load 26–32 on an 8-core M1
  (`connect/.spry/machine-load-task.md`).
- **Small slices cost about 3× the tokens and 7× the time per line.** Under 300 lines: 28m47 and
  956k tokens per 100 lines.
  At 2,500 lines or more: 4m15 and 332k (connect).
- **Bugs against slice size are mixed.**
  - **Per slice:** they rise with size (connect 0.02 → 0.15 a slice).
  - **Per 100k changed lines:** connect has 5.7 at ≤ 1,300 lines against 3.7 above it; pulse-v2
    has 4.8 against 6.9, and 8.6 by 12-09 as later bugs land on large slices.
  - With 32 bugs in all, size is not shown to cause them. By 2026-12-09 there are 42, and per slice
    they run 6–9× higher above the shipped 800 lines (connect 0.12 against 0.02, pulse-v2 0.18
    against 0.02); per line it is still mixed. Restated at the next measure.

### How the projects use it

| | connect | pulse-v2 |
|---|---|---|
| Slices with a PR under story / task / bug (recounted 12-09) | 256 / 140 / 173 | 399 / 289 / 233 |
| New stories vs new tasks+bugs after the writ import | 27 vs 311 | 189 vs 400 |
| Bookkeeping commits | 1,261 `docs(plan)` (415 new slices), 570 claims, 492 index | ~2.3 per merged PR |
| Criteria proven by test titles | 583 / 714 | 2,201 / 2,592 |
| `checks.md` check-log rows | 0 | 17 |
| `/spry:update` runs | 27 | 25 |
| Vendored process differing from the plugin | 9 files, 98 lines | 11 files, 259 lines |

- **Both projects override the process with a local `catch-up.md`** (98 and 104 lines, since
  2026-10-16). It sets one PR per story and two lanes. The lanes are chosen by *who approves*, and
  the light one merges without asking. It also logs reversible choices instead of asking, and cuts
  claims, conflict checks, close summaries and falsify. It asks spry for feature-sized PRs and one
  PR for several bugs or tasks. Part of it was upstreamed as `rigor: 0`.
- **Skills run,** from transcripts kept since 11-06: `slice-close` typed 191/222, 227/267 with the
  Skill tool's starts. Never run in either project: `explore`, `status`, `retro`, `security-audit`,
  `test-scenarios`, `epic`. Rarely, typed: `pace` 1/2 (3/3 with the Skill tool), `tidy` 1/1,
  `memory-check` 1/2.
- **Skills the model starts,** counted 2026-12-10 over every transcript in both projects: about
  2,500 Skill-tool starts. Of the 391 for skills the first plan made user-invoked, about 340 were
  wanted: the person named the skill, answered an ask with "1a", or a subagent the session spawned
  ran a slice (89). About 50 were not asked for: `slice-close` straight after `slice-open` (27),
  starts after a background task finished (9), about 15 unclear.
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
  - **Cost:** 5–10% of time (50.5h, 10%, in connect and 17.5h, 5%, in pulse-v2, mostly in the background)
    and 1,962 lines of code, the largest area of the tool.
  - **Noise:** 1,032 and 835 controls skipped. Most accepted survivors are test doubles, demo data,
    dev CLI argument checks or unreachable invariants, and 275 in connect also "survived at
    origin/dev too".
  - **Patches:** CH-115, 117 and 118 patched its hand-written JS lexer, all in one week.
  - **Value:** close summaries show survivors turning into tests ("one survivor … now has its
    test"). The step log gives only a loose upper bound — 1,150–1,550 controls in connect
    and 210–340 in pulse-v2, by method — against 2,565 and 1,395 survivors on the first run. Pieces (`--for`) and
    reruns of unreliable controls make the same pattern. §22 (CH-57) already rejected reading
    value from run counts.
  - **No branch has ever lost a test falsify depended on.** The tool's row for it ("caught at REF:
    this branch lost the test that noticed") is in no slice of either project, in any commit; the
    39 rows once counted were work-order lines quoting it. pace's *tests lost* (4 and 1) counts
    accepted survivors whose reason names where a rule is caught — a tool bug, fixed in 2a.
- **Gate reruns:** four full gates a slice where the process expects one; 62 and 24 reruns on
  unchanged code; lint and format are the top reds, and a tool can mend both.
- **Close review:** 3.3 and 2.7 agents a slice, about 1,800 Nits. It costs tokens (12–15% of spend)
  more than wall time.
- **Bookkeeping in git:** about 2.3–2.5 commits per merged PR (3–4 per slice).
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

### Other tools

Measured 2026-12-09. Their evidence is vendor studies, single tasks and issues; spry's is its own
long use. Weigh each as what it is.

| Arm (Uvik, 50 brownfield tickets, a vendor) | Merged | $ a merged ticket | Median min | Defects a merged ticket |
|---|--:|--:|--:|--:|
| Claude Code alone | 36 | 2.43 | 29 | 0.86 |
| OpenSpec | 42 | 2.71 | 36 | 0.40 |
| Kiro | 41 | 2.35 | 41 | 0.39 |
| Spec Kit | 40 | 3.33 | 44 | 0.57 |
| BMAD | 41 | 4.23 | 55 | 0.49 |

- **Every spec arm cut defects:** by about half for OpenSpec, Kiro and BMAD, by a third for Spec
  Kit. Specs helped on tickets of 3 files or more, not on small ones. Merge rates sit inside the
  study's ±10-point noise, and Kiro ran in its own IDE, so its row measures the product, not the
  method. spry was not in it.
- **LogicStar** (a vendor, one feature, AI-scored): plain plan mode cost $11.08 a ticket against
  $19–26 for the spec tools, and every build kept every constraint. They conclude that a review on
  top is enough; they measured no review arm, and **did not test features that build on each
  other**, which is spry's case. **spry has no number against plan mode plus a review** — the
  comparison a newcomer weighs first.
- **The most documented failure elsewhere is a test that passes whatever the code does:**
  Superpowers #2470 and #2635, BMAD #2003 and #2280, Kiro's own CBMC #8892 — or no test at all
  (BMAD #2208). Heavy Superpowers
  users rebuild falsify by hand (#2452). spry is the only one of the twelve that proves a test can
  fail by default.
- **The others win on adoption:** trying costs minutes, leaving is deleting a folder. spry asks for
  the whole set-up first, and no adoption from scratch has been measured: both projects came from
  writ.
- **Context loaded into every session gets a tool removed:** agent-skills' router (3,563 tokens,
  #569) and a user who dropped the pack over 4.7 KB of descriptions (#433); Taskmaster's 21k-token
  tool server. spry's 29 model-invoked skill descriptions are about 4,100 characters (~1,030
  tokens) in every session. Its SessionStart hook adds nothing outside a spry project, and 4–6
  lines inside one.
- **Ceremony on small work is everyone's complaint:** Superpowers #743, Kiro's "16 criteria for a
  small bug", Spec Kit's 2,100–2,577 lines of documents for a feature of 600–689 code lines — about
  3.7 a code line. spry's SL-777 wrote about 1.4 document lines a source line (101 for 72), before
  its feature and story files are counted.
- **Closed work:** BMAD never reshapes it; Beads summarises it away and loses the why. Neither
  migrates history in bulk.
- **Conventions:** only Agent OS learns them from the code (sample an area, keep what is unusual,
  ask why). spry's `adopt` records stack and areas, not conventions, and `templates/convention.md`'s
  `applies_to` is read by nothing.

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

### Skills (34 → 28 in the core, 3 in add-ons)

The full table is §3 *Skills and process files*. The cuts and merges below take 34 to 25; `new` (5q),
`try` and `remove` (release 7, §3 *Trying and adopting*) make 28.

- **Merge:**
  - `milestone`, `epic`, `feature` and `story` → `plan <level>`: one procedure, one shape. `bug`
    and `task` keep their own names: tasks and bugs are 55–57% of slices, and are the commonest way
    in;
  - `security-audit` and `prelaunch` → `audit`, in an add-on;
  - `status` and `work-report` → `status`.
- **Cut:** `retro` — never run in either project. Its one join, a memory behind a pace finding, does
  not earn a skill (Chetan, 2026-12-09, reversing §22 2026-10-31).
- **Keep separate, as settled:**
  - `slice-plan` and `slice-build`: a model per session (§22, 2026-11-18). `slice-open` stays as
    the two in one session;
  - `pace` and `memory-check`;
  - `update` and `contribute`: they go opposite ways;
  - `tone`: per clone, never team-wide.
- **Out of the core:** `explore` (never run), `test-scenarios` (never run), once the QA add-on
  exists to take them (release 8). **The add-on vendors its process files as the core does** —
  `qa.md` and the *Explore* procedure — carries each project's local changes to them, and owns the
  `explore` keys, so `check` knows them. pulse-v2's tester uses them: 245 `checks.md` files,
  4 explore scripts, and an Antigravity setup that reads the files directly, which still works: since
  0.140.0 the file it reads is built with the project's overlays. **A project that declines the add-on keeps *Explore*:**
  the update moves it from `testing.md` into a local `spry/process/local/explore.md` instead of
  deleting it, and its `explore` keys stay known to `check`, never warned as retired.

### Concepts and switches

- **The `claimed` state, and `take` as its own stage**, under `mint: main`: the remote branch is
  the claim (§3).
- **Switches:** `slices.design_review`, `planning.review` and `slices.pick`. The 9 `hooks.*`
  booleans become one list.
- **Slice template sections:**
  - `### Covers`: said three times. The partial-coverage notes some hold ("AC-9 is not covered",
    about 30 a project) go in *What changed*;
  - `### Tests`: re-derived at close;
  - `### Follow-ups`: in new slices, each follow-up becomes a task or bug at close, or a line in
    *What changed*. Not all are items today: 27 bullets in connect and 55 in pulse-v2 name none
    ("run `parameters.sh` before the next deploy"). Closed slices keep theirs;
  - the Falsify table moves out of the slice file (§3): it is 11–21% of slice text and pushed
    connect's slice budget from 200 to 700, since cut back to 350.
- **`## Conflict check` as a dated section on every plan item:** keep the findings; drop the
  section when there are none.
- **Compatibility paths that write old shapes** for data from before CH-25, CH-40, CH-52 and CH-88
  (`slices.mode`, `issues --legacy`, a slice's `issue:`). Reading them stays, because closed work
  is never reshaped (*Decided*, 2026-12-09).

### Documents

- **DESIGN §23 *Built*** (521 lines) repeats the changelog. **§22 *Settled*** (171 lines) and the
  *Rejected* lists become decision records.
- **CH citations:** 237 in DESIGN, 122 on the site and 15 in the tool's output. DESIGN describes
  what is; the changelog and git hold when.
- **README's "Status: untried":** 1,975 slices have closed on two projects
  (2026-12-09).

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
  - Catch-up keeps `catch-up-sort.md` because the backlog has none. **Release 6 takes `order:`
    from its *Order*, and the file stays:** connect's 352 lines also hold each item's environment,
    lane, buckets and deferred lists, which `order:` does not.
  - **This reverses §22 (2026-10-09, "no priority field").** The reversal is deliberate, and its
    evidence is that both projects keep a hand-made order outside spry.
- **Fix before check, for lint too.** Today `fix` covers only the formatter, yet lint is the top
  red check (230 and 309 red runs). Run `eslint --fix` or `ruff --fix` on the step's files before
  the fast gate.
- **Pull in the main branch before a heavy run.** Close step 1 rebases at the start of close, and
  merge step 5 rebases again if the main branch changed files the PR touches — then the gate runs
  again. Main moves during the review, its fixes and falsify. So `falsify run` and the full `gate`
  first fetch and, by merge step 5's own rule, rebase when the main branch changed a file the slice
  touches, before they start; otherwise they go on, and the merge will not send the slice back for
  those commits. A fetch costs seconds. pace gains *gates after a rebase*, to show what it saves —
  today's figure (4.1 and 3.9 full gates a slice) does not say how many came from a rebase. What it
  cannot fix is main moving after the gate, while the person decides: that is `merge-finish`
  gating the rebased head (§3 *CI*).
- **One heavy-check queue per machine, on by default.** It is sized to the machine, and gates always
  run in the background. 46% and 29% of slices had quiet retries; connect lost 17h to them.
- **Choices taken, shown at the merge.**
  - 1,391 choices were taken alone, against 72 asked.
  - The source is `### Choices taken`, which both projects' local templates already write (582
    slices in connect, 918 in pulse-v2) and `pace` already counts. The plugin's template gains the
    same section; the merge ask reads it.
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
  - patterns cited, from release 5c;
  - knowledge lines a brief reads, the baseline 5c's loading by path is measured against.
  - Falsify seconds a control is pace's already (*a control*).
  - The first two read slice files and `git diff --numstat`, so "before" comes from history, and
    they ship in 2a, ahead of the split (§6).
- **Knowledge that crosses slices:** patterns, a lean work order and tests shaped at the plan (§3
  *Written once*).
- **The slice-size cap as a measured default, not a hard limit.**
  - Bugs per line fall with size in connect and rise in pulse-v2 (§0); small slices cost 3× the
    tokens and 7× the time per line.
  - Keep `steps.max_lines`, and set its shipped value from pace's bug and cost columns once the
    value columns exist.
  - **It counts code, not tests** (2026-12-09). With 0.75–1.24 test lines per source line, a cap
    on all lines halves the code a slice may hold and pushes against writing tests; both projects
    raised it to 2,500 and 1,500. `light.max_lines` counts the same way. From BMAD's story size.
  - **Counting code only roughly doubles each raised cap,** so release 5c's entry says what each
    project sets instead, from its own pace columns.
- **Local process changes that survive an update:** overlays (§3). pulse-v2 lost its UTF-8 fix
  twice; 98 and 259 lines differ from the plugin.
- **Batched small work: a task absorbs bugs and tasks.** Small slices cost about 3× the tokens and 7× the time per line, and
  55–57% of slices are tasks and bugs (§3 *The unit of work*).
- **Upstream what the projects keep rebuilding:**
  - keep the first failing run's log;
  - migration-number uniqueness, as a stack check;
  - questions routed to the linked issue, with the owner's answer still written into the slice
    file, where 899 pulse-v2 slices keep them;
  - `app-review`'s ledger, where a fresh agent refutes findings, read where connect keeps it
    (`knowledge/audits/app-review-ledger.md`);
  - `product-docs` and `product-guide` belong in the long-planned `spry-web` add-on, not the core.

Added 2026-12-09, from the other tools (§0 *Other tools*):

- **A measure against plain Claude Code.** About 10 pulse-v2 tickets, each built twice — plan mode
  plus one review, and spry — with the gotchas written before either run, as LogicStar did. Cost,
  time, gotchas missed, and defects a judge finds without knowing the arm — only one arm's code
  merges, so "found later" cannot be counted.
  - **Run once, after 8b and before 7,** pinned to 8b, the spry 7's opening describes; 7's opening
    needs its figures (§3 *What spry is for*). Moved from "after 5c" by the course check of
    2026-12-17 (§6 *Order*).
  - **The protocol** (agreed with the product owner 2026-12-15, written here 2026-12-17):
    - **spry arm:** a copy of pulse-v2 through its worktree script, for its own database; `origin` a
      local bare repository; the agent's `gh` replaced on `PATH` by a stub that records each call
      and answers as GitHub would, so `publish`, the draft PR and the review's posting run and cost
      what they cost, and nothing leaves the machine. Driven by `claude -p` through `/spry:slice`
      → `/spry:slice-open` → `/spry:slice-close`; `/spry:merge` is not run.
    - **Plain arm:** a fresh repository holding the code without `spry/`, `AGENTS.md`, `CLAUDE.md`
      or history, at its own path, the spry plugin off, so it reads nothing of spry's; plan mode, build, one review agent, fix.
    - **Both:** take the recommended option and log it; a stop is recorded and the run moves on;
      every ticket stops at ready-to-merge.
    - **Judge:** a fresh agent per diff, blind to the arm (`S-n/AC-n` names and `spry/` files
      stripped), given the ticket and its gotchas; the product owner spot-checks verdicts.
    - **Recorded, per arm:** cost, time, gotchas missed, defects found, choices taken alone.
  - **The tickets are closed pulse-v2 ones** (the product owner, 2026-12-17): about 10 closed in
    the three weeks before the run, each with a bug or fix found after its merge — which brings what
    "found later" could not count above. The agent proposes them with their gotchas, the product
    owner confirms. Each needs:
    - **a pin,** the commit before its first slice, so neither arm sees the answer;
    - **the spry M is pinned to (8b)** laid over the pin, as pulse-v2 carries it — `spry/tool`,
      process files and config; the tool reads old plan shapes;
    - **the same input:** the story or task with its criteria, ready, as it stood at the pin; the
      spry arm starts at `/spry:slice`, the plain arm gets the same text; writing the story is left
      out of both arms;
    - **gotchas only from evidence outside spry's own review** — later bugs, fix commits, QA and
      production findings — never the original close review's findings.
  - **A cost estimate** from pace's pulse-v2 figures comes before the run.
  - **It measures full spry, not trial.** The trial preset is measured on its own, on a cold
    repository, in release 7; trial's bar shows that figure, and says "estimate" until it exists.
- **Trial mode** and `/spry:remove` (§3 *Trying and adopting*).
- **A floor guard:** from the diff, `check --base` refuses a new suppression (`@ts-ignore`,
  `eslint-disable`, `# noqa`, `istanbul ignore`, `Stryker disable`), a deleted test, a test that
  lost its assertions and a lowered threshold in a checker's config — unless the work order names
  it. What is caught today: falsify blocks a branch that lost a test a guard depended on ("caught
  at REF: this branch lost the test that noticed" — never yet recorded in either project), and `NOT_RUN` keeps a
  skipped test from counting as proof. New are the suppressions, the emptied assertions, the
  lowered thresholds, and a deleted test no guard or criterion depended on.
  - **What it lets through:** an exception the work order names in one fixed form — a line
    `allow: <file> <what>` under the step, written into `slicing.md`'s step rules in 4b in place of
    one line, and kept by 5c's lean work order; `chore(spry): update` PRs and migrations, which move thresholds by
    design; `tidy` and `test-review` tasks, whose work orders name the tests they delete.
  - **Each refusal is logged** where `pace` reads it, so "suppressions caught" can be counted.
- **Pin before change:** `## What must keep working` in `templates/bug.md` — one to three lines,
  each cited by a test in the fixing slice as a criterion is. From Kiro's bug specs.
- **Conventions loaded by path:** `brief` lists only the conventions and patterns whose
  `applies_to` matches the slice's files. Before the steps exist, those are the files `related` and
  the parent's slices name; once the steps are written, `brief` runs again on theirs. Decisions,
  security, performance and external behaviour are read as today.
- **Conventions learned from the code,** at `adopt` and in trial: one area at a time, 5–10 files
  read, only what is unusual, opinionated or repeated kept, the person asked *why* with a guess as
  the default (Agent OS's `discover-standards`).
- **Interviews never ask what can be read:** a fact the code or the plan holds is looked up and
  offered, never asked. One line in `interview.md`.
- **One fix wave after the close review.** The accepted findings go to one fix, then one scoped
  re-review, and no second wave. A finding outside the criteria the slice covers becomes a follow-up
  item, not more tests in this slice — Superpowers #2112 grew one task from 25 tests to 62 that way.
- **A stale claim:** a claim branch with no new commit for `claims.stale_after` hours (as
  `worktrees.stale_after` is in hours) shows as stale
  in the backlog; `claim --take-stale` takes it and says so in its commit (Beads' lease, with git's
  commit time as the heartbeat).
- **A pace share** (release 7): an adopter sends spry a page of numbers from its `pace`, reviewed
  before it goes. Every measure in §0 comes from two projects, both the author's; v2 is for a wider
  audience, and this is the only way spry learns how it runs anywhere else. Content anonymous,
  sender not (§3 *Trying and adopting*).
- **Patches a project carries to the tool** (release 3b). A project that needs a tool change now
  has two routes: contribute it and wait for a release, or edit `spry/tool/spry.py` and have the
  next update overwrite the edit without a word. Both projects' copies match their release
  exactly today, and every one of the 24 `contribute:` issues so far was a general fix (22 to the
  tool, #4 and #5 to process files); 17 of 23 shipped within 3 hours. But pulse-v2 once carried two
  tool patches by hand through every update for 9 days (#12, at 0.39.0). The turnaround is one
  maintainer and two projects; v2's adopters will not get it, and some requests will be deferred
  or declined, as #101's lock per control was deferred to 4a. A patch lets them change anything
  and keep it across updates, and it is the contribution already written.

## 3. spry v2 — from scratch

### What spry is for

A person decides three things: the criteria, anything hard to undo, and the merge — or the rule for
which merges need no ask (`merge.ask: "full"`). Everything in
between runs without them, because the tool's checks stand in for watching. The plan is in plain
words in the repository, and progress is derived from it.

That promise held up. 82–87% of criteria are proven by tests, and design review catches the
hard-to-undo choices. What failed is the cost of keeping it:

- 30–40% of a slice is checks and waiting on them;
- the same ceremony applies to a 50-line bug fix as to a feature;
- the teams wrote their own lighter process within a week of adopting.

v2 keeps the promise and rebuilds how it is kept.

**Five goals judge every change** (Chetan, 2026-12-09): easy to use for new and existing projects,
reliable, fast, organised, cheap. A change that serves one and costs another says why it is worth
it. spry need not beat every tool; it must be the best option for anyone who works its way, and
where another tool suits another way of working, the site says so.

**What a newcomer reads** — the site's and README's opening, from release 7:

> spry is for building a product with an AI agent over months, when you want proof rather than
> trust. You decide three things: what "done" means, anything hard to undo, and every merge — or
> the rule for which merges need no ask. The
> agent does the rest, and the tool checks it: each requirement has a test that names it, and,
> once you adopt it, spry proves that test fails when the code it guards breaks. The plan lives in
> plain words in your repository, and progress is computed from it, never ticked.
>
> What you get is tests shown to catch what they claim, and a project you can resume, hand over
> or audit. Try it on one change without committing any of spry's files; leave with one command.
>
> It is not for code you will throw away, a one-off script, or people who would rather review
> code than requirements.

- **No cost or saving is claimed until it is measured.** What spry costs against plain Claude
  Code, and what it saves in escaped bugs, is the measure in §2; its result is added to this
  opening before release 7 ships, and until then the opening says nothing about either.
- **Its level, in the words newcomers bring:** spec-anchored, with proof — not spec-first, where
  the spec is dropped after the build, and not spec-as-source, which Tessl tried and dropped.
- **For:** solo developers and small teams on GitHub, on new or existing code.
- **A small new app that may grow** starts quick (releases 5q and 8q, `proposals/quick-start.md`):
  its whole v1 shaped in one interview, the one named exception to "no up-front BRD", then built
  feature by feature or unattended, as the person says before it starts.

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
   - 28 skills in the core (27 until 2026-12-18, set before `/spry:new`), of which at most 10 load
     their description into a session, about 300 tokens in all (at most 3 was the aim until 8b kept
     those a person starts in plain words); a trial asks for three steps, and an adopted project's
     loop is six skills (*Trying and adopting*);
   - process under 1,900 lines, with writ out, and a budget lowered when its content leaves;
   - one config schema with every default in one place;
   - DESIGN under a budget;
   - **concepts a newcomer meets in a trial: 10 or fewer**, counted each release;
   - **concepts a full adopter meets, against §0's ~150**, counted each release. Releases 4–7 add
     about a dozen (`P-n`, `absorbs:`, `order:`, `ci.mode`, the `spry/gate` status,
     `claims.stale_after`, `tests.file_seconds`, the baseline file, the test map, the falsify
     sidecar, the floor guard, `What must keep working`, `hosting`); each names the ones it removes
     beside them, and the count may not rise across v2. Every release's measure includes it.
   - **Counted by `tests/counts.py`** (from 2026-12-17): every as-built record carries a *Counts*
     line — skills and model-invoked skills, their descriptions' characters and estimated tokens,
     process and DESIGN lines against budget, config keys, commands, `spry.py` lines, and concepts
     from `docs/v2/concepts.md` — each with its change since the release before (`--against`). A
     release whose counts rise says why there.
7. **Tried before adopted, removable at every stage** (new, release 7). A trial commits nothing:
   it commits none of spry's files — it writes only its own folder, which ignores itself, and an `AGENTS.md` block only on a yes,
   left for the person to commit or not. Leaving is one command at any stage, after adoption too.
8. **Kept from 0.x:**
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
- **One planning skill for the levels:** `/spry:plan <milestone|epic|feature|story> [#issue]`.
  `/spry:bug` and `/spry:task` keep their names (2026-12-09): they are the commonest way in, and a
  bug's `What must keep working` (§2) is its own.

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
- **Size:** `steps.max_lines` stays, as a measured default that counts code, not tests (§2).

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
    name both homes. Conventions that pass the test move — moved, never restated — and **only when
    the rule fits the pattern's 15 lines**; otherwise the pattern links to the convention, which
    stays whole (median 56–65 lines). A moved file leaves a one-line stub naming its `P-n`, since
    closed slices link 79 and 40 convention files by path and `check` does not test links.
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
  - **New slices take this shape in release 5c; closed slices keep theirs** (2026-12-09). A slice
    already planned when release 5c lands (33 in connect, 21 in pulse-v2) keeps its shape until it
    is opened, and is written in the new one from there. The tool
    reads both, as it reads a falsify table in the slice or in its sidecar.
- **Conventions and patterns are loaded by path.** `brief` lists those whose `applies_to` matches
  the slice's files — before the steps exist, the files `related` and the parent's slices name;
  again once the steps name theirs. `record` writes the globs. **A convention with no `applies_to` is listed
  for every change**, as today, and `check` warns until it has globs — pulse-v2 has globs on 9 of
  its 43 conventions, connect on all 144, and nothing has ever read them, so neither set is checked.
  Only a convention whose globs match no file is offered for removal. Conventions are followed
  more than cited — 65 of connect's 144, its former `CLAUDE.md` among them, are linked from no
  slice — so one nothing cites is listed in `pace`, never offered.
- **Tests shaped at the plan, by `test-review`'s own kinds** (`testing.md`): subsumed, one table,
  one start, several criteria and proved below.
  - **The design review refuses them**, from each step's test bullets, before the test is written.
    slice-plan does not read `testing.md`, so the five kinds move into `slicing.md` *Plan*, a line
    each, in place of its `Tests` guidance, and *Test review* in `testing.md` links to them there:
    moved, not copied.
  - **A criterion is proven once, at the lowest layer that can see it.** A higher layer adds one
    wiring test a seam.
  - **A test map a package**, in its conventions: each layer, what it proves, its fixture.
- **Code a cheap test can reach.** Guards live in pure code where a unit test reaches them; the
  design review asks where each new guard lives and which test reaches it. That is what a falsify
  control costs.
- **A run-time ceiling a test file:** `tests.file_seconds`, unset by default. `tests --record`, after
  `/spry:test-all`, names each test file over it in the JUnit report (`tests.junit`), and
  `status --daily` lists them. A warning, not red: run time moves with machine load (§0). A
  file over it is split when it is small, not at 6,025 lines.
- **One baseline file for every ratchet** — "measure and hold", from agent-skills: upkeep tools'
  counts (today set as ceilings in `checks.fast` at setup), clones, and the test files already over
  `tests.file_seconds`. Each starts at today's value and may not rise — `merge-check` refuses a raised
  value, which the floor guard, reading only code, would miss; nothing is red on the first
  day, and a file listed there warns only when it grows. The floor guard needs no baseline: it
  reads only the diff.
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
  Checks are 30–40% of a slice and review about 37%, overlapping (§0).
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
  part of `catch-up.md` as a local change, or drop it; spry does not take it. **Reversed 2026-12-16,
  as an option:** `merge.ask: "full"`, narrowed (0.137.0, CH-217; *Sized slices, part two* below).

### One command conducts

- **`spry next [SL-n]`** prints the next action and exactly what to read for it.
  - It merges `brief --as`, `proc --for`, `step`, `publish`, `take` and `link`.
  - Run again after the action, it verifies the action and records it.
- **The skills stay** (§1), each looping on `next` within its phase.
- **Any agent** that can run a command and read its output can follow `next`.
- **`spry next --claim`** takes the first ready slice by `order:` and claims it in one call,
  refused cleanly on a lost race, and says in one line why it chose it ("its parent is first in
  `order:`; nothing blocks it"). The tie-break is the tool's rule, not the agent's judgment.
- **Chains go through `next`, not the Skill tool.** Once a skill's next step is printed by `next`,
  no skill needs another to be model-invoked (*Skills and process files*).

### Checks

- **A machine-wide queue, on by default.** Slots are set from CPU and memory; every gate runs in
  the background and reports once.
- **A long check yields to a short one, between steps — not built (0.124.0 as built).** The `long`
  slot rule already keeps a slot for short runs, and lock waits were under 1% of the pilots' time.
  The rule as planned: a run is never paused mid-step: it still
  holds its database, ports and processes. Between two steps (falsify's controls, the gate's parts)
  nothing is held, so the holder looks at the queue. If a waiting run is expected to take under about
  10 minutes (its usual time from `pace`, or the gate's `expected`), the holder steps aside, lets it
  run, then takes the lock back ahead of everyone else.
  - Only a short run is let in; a long one never yields to another long one.
  - A run yields at most once every 15–30 minutes, and after a yield it is next, so short runs
    cannot starve it. Each yield costs it a warm runner's restart (1–2 minutes on pulse-v2).
  - `runs` and the status line show it: "yielded to SL-n's `gate --fast` (~4m), resumes after".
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
- **An adopted project's workflows are merged into, never replaced.** The `ci.mode` entry is
  offered alone with *Adapt*: it changes the jobs inside the existing `spry.yml` and keeps its
  pinned SHAs, `permissions`, timeouts, branches and comments, and leaves workflows spry did not
  write (connect's `spry-issues.yml`). pulse-v2's push job commits the index under a ruleset bypass
  (SEC-2026-066); the daily index of release 6 keeps that path working or says what replaces it.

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
- **The lexer goes where coverage exists (8c), once coverage drafting is proven** on both projects. A
  stack with no lcov keeps it, so falsify still runs on every slice (Chetan, 2026-12-08).
- **Noise is excluded before drafting:** test doubles, demo data, dev CLIs, and guards that already
  survive on the main branch. Today they are accepted one by one afterwards. **A guard that
  survives on main is not rerun, but it is listed once in the baseline file**, where `tidy` and
  `test-review` find it: 746 rows in connect and 1,017 in pulse-v2 name untested guards, and
  pulse-v2 treats each as a follow-up test's.
- **A stack may name a native mutation tool** in its profile (Stryker incremental, mutmut), as
  CH-112 did for upkeep tools — closed with 6f on 2026-12-17, not built (§6 *6f closed*).
- **A survivor ends as `test added` or `accepted: <reason>`, recorded** (§2), so pace can show what
  falsify returns.
- **The Falsify table moves to `SL-n.falsify.md`** beside the slice, with one summary line in the
  slice.
- **The floor guard** (§2) closes what falsify cannot see: a suppression, an emptied test, a
  lowered threshold, a deleted test nothing cited. It runs in `check --base`, from the diff alone, so it costs seconds.
- **Pin before change.** A slice that changes behaviour no test covers starts with a test of what
  the code does today; a bug's `What must keep working` lines are cited like criteria. This is
  where brownfield code is most at risk, and where falsify already proves the pin can fail.
- **QA:** `checks.md` scenarios and the check log stay as the manual proof path, optional; `explore`
  and the QA page move to an add-on, vendored and carrying local changes (§1).

### Review

- **Design review: always at rigor 1.**
- **The close review posts Blockers and Shoulds.** Nits go in one collapsed list the author may
  apply or ignore, without an ask.
- **One reviewer for a slice of up to N steps**, with step and seams reviewers above that. This saves
  tokens (12–15% of spend), not much wall time.
- **pace records each finding as fixed or rejected.**
- **One fix wave** (§2): one fix of the accepted findings, one scoped re-review, no second wave. A
  finding outside the slice's criteria becomes a follow-up item.

### The merge

- **The person's yes stays, one slice at a time.**
  - A batch merge was considered and dropped. A person's wait at the merge is only 4.6–7.6% of
    slice time.
  - Rebasing between merges would need a gate each time, by `merging.md` step 5.
- **The merge ask lists the choices the agent took alone**, from `### Choices taken`, next to the
  `!` lines.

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
  - **A claim can go stale** (§2): no new commit on the branch for `claims.stale_after` hours, and
    `claim --take-stale` takes it, said in its commit. No heartbeat command: the branch's last
    commit is the heartbeat.
- **IDs stay on the main branch** (`new` as now).
  - A new item's file is there for every other session's `related` and `find`, so the conflict
    check sees plans in flight, and the merge base holds the file.
  - A counter ref would take the ID without a commit, but the conflict check would stop seeing
    other sessions' plans. Rejected.
- **Generated tables:** at most one refresh a day under `ci.mode: light`, or at the merge under
  `off`. `serve`, `backlog` and `status` show them live. **Removes** most index commits.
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

- **`pace` and `memory-check` stay as they are**, with value columns added (§2); `retro` goes
  (*Decided*, 2026-12-09).
- **pace keeps reading Claude Code's logs**, isolated in its own module, because that format is not
  a stable API.
- **Nothing pace reads today stops being read:**
  - **Its stored summaries stay valid.** `.spry/pace/slices/*.json` (303 in connect, 344 in
    pulse-v2) are not in git, and for slices whose session logs are gone they are the only record of
    their time. No release invalidates one; a column an old summary lacks shows as unknown.
  - **`branch:` stays written and read.** pace ties logs to slices through it, and 274 slices name
    a branch not shaped `sl-<n>-…`; release 6's branch claims add to it, never replace it.
  - **Old count lines stay readable** once Nits collapse and findings are counted fixed or rejected.
  - **The light/full split is dated** at release 5c, when `light.max_lines` starts counting code
    only, so slices before and after are not compared as one.

### The tool

- **Source in modules, shipped as one file:**
  - modules in `src/spry/` at the repository's root, not shipped, so no agent in a project reads them
    for the tool (as built: 19, from `head` and `config` to `hooks` and `main`);
  - built by a stdlib build script, `src/build.py`, into the vendored `tool/spry.py`;
  - stdlib only, 3.10+.
  - AGENTS.md's "One file" rule becomes "one file shipped" first (§6).
- **Commands grouped:** `plan …`, `slice …` and `next`, `gate`, `falsify`, `pace`, `worktree`,
  `serve`, `hook`. They ship in release 8b with `next`, every old name kept as an alias; 2.0
  (release 8c) moves the vendored text and removes the aliases. Moved from release 3 (2026-12-11):
  today's `next <type>` (the next free ID) holds the name 8b's `next` needs, so the grouping is
  decided there, and no vendored text would use the new names before 8c — in release 3 they
  would only have given every command two names for five releases.
- **One config schema:** defaults, types and descriptions in one table, in release 3;
  `spry config --explain` comes in release 4b. `check` refuses only a key spry never had; a key a
  release retires warns until it is removed, as CH-125's did, so a project that skips the removal
  stays green.
- **Patches a project carries** (release 3b), a queue as Debian's and Electron's are:
  - **What is true:** the files in `spry/tool/patches/`, plus two hashes the tool writes in config:
    `tool.stock`, the release as shipped, and `tool.patched`, the tool with every patch applied.
    No second copy of the tool is kept, and nothing is read from git history.
  - **Saving one:** the project edits `spry/tool/spry.py`, then `spry.py patch save <name>` writes
    the diff to `spry/tool/patches/<n>-<name>.patch`. The diff is taken against the installed
    plugin's tool when its hash is `tool.stock`, and otherwise against the stock copy rebuilt by
    reversing the saved patches, checked against `tool.stock`. Its header says why and, as
    Debian's `Forwarded:` does, `contributed: #n`, `declined: #n` or `this project only`.
  - **An edit never goes unsaved:** `check` fails when the tool's hash is not `tool.patched` —
    "the tool was edited and not saved: `patch save`". CI runs `check`, so the edit is caught in
    its own pull request, not at the next update.
  - **On update:** `/spry:update` rebuilds the old stock copy (reversing the patches, checked
    against `tool.stock`), puts the new release in place, and `spry.py patch apply` merges each
    patch in order with `git merge-file`, which needs no history and works in a shallow clone. A
    conflict stops the update: the agent redoes the patch with the person, or drops it on a yes.
    Then each patch is saved again against the new release and given a verdict, shown in the
    update's summary:
    - **upstream has it:** nothing is left, so it is dropped, and the summary says so;
    - **partly upstream:** what is left is shown;
    - **kept**, unchanged; one marked `contributed: #n` whose issue has shipped is shown as
      "upstream did it differently: review".

    Last, the tool is compiled and `check` and `index --check` run. A patch is never dropped
    without a word.
  - **Hooks run the patched tool:** today a hook goes to the vendored copy only when its `VERSION`
    differs from the plugin's (`agent_hook`), so a patched copy at the same version would be
    skipped without a word. The tool carries a `PATCHES = <n>` line beside `VERSION`, and the
    hand-off compares both.
  - **A patched tool says so:** `spry.py --version` prints `0.120.0 +2 local patches`, as do
    `status`, `check`'s summary line, `/spry:contribute`'s issues and pace shares, so a report
    against a patched tool is never read as one against spry. `vendor --diff` says "release + 2
    patches", not "changed".
  - **A patch that changes a check is named:** through release 3's module markers, a patch with
    hunks in `check`, `merge-check`, `gate` or `falsify` is listed in `status` and in the update's
    ask as "changes a check"; 4b's floor guard counts a new or changed patch as a lowered floor.
    The same markers say which source module each hunk belongs to, for `/spry:contribute`.
  - **Patches lead upstream:** `status` lists the patches marked neither `contributed` nor
    `declined`.
  - **Where it does not reach:**
    - a trial runs the plugin's tool, so it has no patches; a trial user contributes;
    - spry does not test a project's patches: a patch can merge cleanly and still be wrong
      (*Open*, §8);
    - an organisation with many repositories forks spry's marketplace (`updating.md` takes any
      marketplace) and gives its versions a suffix.
  - **Text that says the tool is never edited** changes in 3b: `updating.md`'s line (80 of 80, so
    it is replaced, not added to), `changing.md` (24 of 25), the `process-change` skill, and the
    site's *Maintaining* callout, *Principles* page and FAQ; DESIGN §3 and §19 gain the patches.

### Distribution

- **Process files are the plugin's, never edited in place** (as built in 0.140.0):
  - A project's changes go in `spry/process/local/<file>` as overlays: replace a section, or add
    after it. A section is a heading's, or one top-level step of a list.
  - Each overlay records a hash of the plugin's section it changes. `update` and `check` say when
    the plugin's section changed underneath it, with the change.
  - **The file is built, not read through a command:** `spry/process/<file>` is the plugin's copy
    (kept in `spry/process/stock/`) with the overlays applied, so every reader — skills,
    `AGENTS.md`'s pointers at `conflicts.md`, pulse-v2's Antigravity tester — opens it as before.
    `check` names an edit made in place; an update never overwrites one.
  - **No local edit is lost on the way in.** Both projects edit inside sections: connect 6 process
    files and 3 templates, pulse-v2 7 and 3 (`slicing.md` alone by 22 and 101 lines). Before
    release 8a replaces any vendored file, its entry turns each local change into an overlay —
    `vendor --diff` a file, one overlay a changed section — shown to the person. A file whose copy
    still differs from the plugin is never taken without an ask.
  - **Templates get overlays too, by `###` section:** both projects' slice templates add `### Lane`,
    pulse-v2's `### Questions` (`### Choices taken` is the plugin's own from 5a), and pulse-v2's bug and agents templates
    differ.
  - A local file that overrides everything, like `catch-up.md`, stays a local file named in
    AGENTS.md.
- **Releases are batched, about weekly**, with one update per release.

### Trying and adopting

For someone with a project written the usual way who wants to try agentic development, and knows
they are only trying. Today `adopt` asks for everything first: survey, interview, plan tree,
knowledge files, AGENTS.md and CI. Release 7 adds a trial, from `proposals/trial-mode.md`.

- **A preset, not a second process.** Trial is a config profile with every toggle off and a limit
  on where spry writes. The process files are not forked; a new `trial.md` (60 lines or fewer)
  holds the interview, the footprint, leaving and graduating.
- **`/spry:try`.** Everything goes in `.spry-trial/`, which ignores itself with its own
  `.gitignore` (`*`), so the project's `.gitignore` is untouched and one person can try spry
  without the team agreeing. Nothing else changes, except a marked block in `AGENTS.md` on a yes —
  an edit to a tracked file, which the person commits or leaves. No plan tree, criteria IDs in tests, CI, hooks or gate. `check` enforces the write limit.
- **The interview: four toggles, about two minutes.** Plan before code · follow conventions · tests
  · fresh-eyes review. What can be read is detected and stated in two lines (stack, test runner,
  `gh`, the remote), never asked. Each question has a guess and a default; "I don't know" is an
  answer; each option says what it costs.
- **The bar shows cost and return together:** cost a change against plain Claude Code on one side,
  "what spry checks for you" as a list on the other, so lowering the cost visibly removes a check.
  Its figures come from the trial preset's own measure (release 7) and then the trial's own log;
  where neither exists yet, the bar says "estimate". No badges or points.
- **Writing like the codebase, cheaply:** conventions learned one area at a time (§2), loaded by
  `applies_to`; on each change, the nearest similar file and its test, with "which existing file is
  this most like?" asked when unsure.
- **Changing existing code:** read first, pin behaviour before changing it, and say what must keep
  working (§3 *Proof*).
- **How each part runs in a trial**, with no slice, PR or `spry/` folder:
  - **The tool and the process** run from the plugin's own copy (`<plugin root>/tool/spry.py`,
    `<plugin root>/process/`); nothing is vendored. The tool finds a trial by
    `.spry-trial/config.json`, as it finds a project by `spry/spry.config.json`.
  - **The write limit:** spry's own files go only in `.spry-trial/`; product files change only as
    the person asks, as in any session. `check --trial` refuses a spry file anywhere else.
  - **A change is bracketed:** `trial.md` opens it with `spry.py trial start` and ends it with
    `spry.py trial done`, which runs `check --trial` and appends the change's start, end, files and
    tokens to `.spry-trial/log`. The session hook, on in a trial, says in one line that this is a
    trial, what is on, and to bracket each change; a change left open shows in the next `trial
    start`. The report card and graduation read the log; `pace` learns to read it.
  - **Conventions:** `brief --files <paths>` lists those whose `applies_to` matches, with no slice.
  - **Plan before code:** the plan is shown in the chat, as a work order's `Summary` and steps
    would be, and saved to `.spry-trial/plans/` on approval.
  - **Fresh-eyes review:** a fourth kind in `reviewing.md` §1, *a local diff* — the same reviewer
    and checks as *Other*, given `git diff` and no PR; its findings are shown, never posted.
  - **Falsify:** `falsify suggest --diff` drafts controls from the working diff, with the test
    command the interview detected as its runner, and writes its draft and results inside
    `.spry-trial/`.
- **Hosting:** detected. Branches and commits by default; a PR through `gh`, or its title and body
  printed to paste by hand (`hosting: none | manual | gh`). Full spry stays GitHub-only in v2, and
  the site says so.
- **Falsify:** off, and offered as one `FYI` line the first time the trial writes a test for a
  condition, and again on bigger work — twice at most. Local and one-off: it breaks the guard,
  shows the test going red, and restores the code.
- **A report card:** at the end of the interview (what is on, what it costs, what to try next and
  why, how to leave), and after a few changes with the trial's own numbers. Try next, in order:
  review, tests, plan before code.
- **`/spry:remove`** lists every file spry wrote and every block it added, removes them on a yes,
  and exists after graduation too, with a longer list: `spry/process/`, `spry/tool/` (its
  patches listed first, with their headers, so one not yet contributed is seen), the config,
  the CI workflow, the git hooks `spry.py hooks` installed in this clone (each clone runs `remove` or
  its hooks call a missing tool; `remove` says so), `CLAUDE.md`'s `@AGENTS.md` line, the deploy
  exclusion, `.github/CODEOWNERS`, the issue forms and the `spry:` labels, and the marked blocks.
  Blocks in `AGENTS.md` carry versioned markers, as Beads' do. From release 7, where `adopt`
  merges an existing `CLAUDE.md` or `AGENTS.md`, it also keeps the original in
  `spry/knowledge/former-agents.md`, and `remove` offers to restore it. A project adopted before
  has none: `remove` then names the convention files `adopt` moved its old rules into (connect's
  former `CLAUDE.md` is one) and leaves them in place.
  **It deletes only a file that still matches what spry wrote.** A file the project changed or
  wrote itself is listed apart, with its diff, and kept unless named: connect's hand-written
  `CODEOWNERS` (the X-101 rule), both projects' hardened `spry.yml`, pulse-v2's own `bug.yml`, a
  local `catch-up.md`. It never deletes **criteria IDs in test titles**, which are the project's own
  test names by then; **`spry/plan/`, `spry/knowledge/` and `spry/history/`**, the project's record,
  which it offers to keep as plain documents; or **`.spry/`**, whose pace summaries are the only
  record of some slices — and while `.spry/` stays, so does its line in `.gitignore`.
- **Graduating:** `/spry:adopt` reads `.spry-trial/` — the conventions move to
  `knowledge/conventions/`, the trial's pace data gives real costs, the toggles kept on become the
  starting config. The trial folder stays as an archive; spry offers to delete it once everything
  has moved, saying what went where.
- **`adopt` learns conventions too:** one pass an area with the same filter, written to
  `knowledge/conventions/`, beside the stack and areas it records today.
- **Two paths, on the site and in each skill's `NEXT`:**
  - **in a trial:** `/spry:try`, then ask for a change as usual, then the report card. No plan tree,
    slice or PR is needed;
  - **once adopted:** `/spry:story` (from release 8, `/spry:plan story`), `/spry:bug` or
    `/spry:task` → `/spry:slice` → `/spry:slice-open` → `/spry:slice-close` → `/spry:merge`, with
    `/spry:status` at any time. The rest is there when
    a situation calls for it.
- **A pace share, sent by choice:** `spry pace --share` writes `.spry/view/pace-share.md`, made of
  numbers only — the spry version, the before-and-after table for the project's last spry update,
  medians per slice by size bucket, the share of slices each flag fired on, and the value columns
  (findings fixed or rejected, Blockers that changed the plan, survivors turned into tests). In a
  trial, the report card's numbers instead.
  - **What goes in is listed, not what is taken out:** no slice IDs, branches, file paths,
    commands, rule names, dates or free text; counts rounded; a section of fewer than 10 slices
    left out.
  - **`/spry:contribute` gains a *pace* kind**, not a new skill: it shows the file exactly as it
    will be sent and posts it as an issue only on a yes — or the person copies it and sends it as
    they like.
  - **The content is anonymous; the sender is not:** an issue posts from the person's own GitHub
    account, and the preview says so.
  - **What it can and cannot carry:** shares come from different spry versions and configs, so one
    is a lead, never a finding; a finding needs several that agree, and spry still decides.
    connect and pulse-v2 gain nothing from it — their `pace` is read directly.
- **A code map is an experiment** (Aider's repo map): an outline of what the code defines, ranked by
  how often it is used, to about 1,000 tokens, built by the tool with no model call (`ast` for
  Python, a pattern a language for the rest, `git grep` counts). It ships behind a flag, and only
  on a measured gain — helpers written again, files read, tokens — because nobody, Aider included,
  has measured one with and without.
- **Measured:** time from install to the first change and to graduation, on a repository with no
  writ history, run by someone who has not used spry.

### Skills and process files

Reviewed 2026-12-09 for their job, their context cost and their length. "Model" means the model may
start the skill; the rest carry `disable-model-invocation: true`, which keeps their description out
of every session. Line counts after release 8 are estimates.

| Skill | Use in the projects | Verdict | Started by | Lines → v2 | What changes |
|---|---|---|---|---|---|
| `try`, `remove` | — | add | user | 0 → 14, 10 | read `trial.md` (7) |
| `adopt` | — | rewrite | user | 20 → 18 | reads a trial archive; surveys conventions (7) |
| `init` | — | keep | user | 19 → 15 | asks the repository's visibility (`ci.mode`) and where shared code lives (4, 5) |
| `milestone`, `epic`, `feature`, `story` | `epic` never run; `feature` and `story` 26 model starts, 18 an answer to an ask | merge → `plan <level>` | model | 78 → 18 | the four copies of "from a GitHub issue", "no spry here" and "several at once" become one (8) |
| `bug` | — | keep | model | 21 → 16 | `What must keep working` (5) |
| `task` | — | keep | model until 8 | 19 → 14 | started by name on a yes in `tidying.md`, `testing.md` and `pace` |
| `slice`, `slice-open`, `slice-plan`, `slice-build` | model starts 127, 81, 4, 0; 65 in subagents | keep | model | 76 → 42 | each runs `next` and does what it prints (8) |
| `slice-close` | 191 / 222 typed; 132 model starts, 24 in subagents | keep | model | 16 → 10 | reaches the review through `proc`, not the skill (8) |
| `review` | — | keep | model until 8 | 21 → 18 | one reviewer up to N steps; one fix wave (5) |
| `merge` | — | keep | model | 19 → 16 | the choices taken alone, in the ask (5) |
| `status` | never run | keep; takes in `work-report` | model | 29 + 33 → 40 | the newcomer's way in (7, 8) |
| `record`, `compact` | — | keep | model until 8 | 13, 12 | `record` writes `applies_to` (5) |
| `process-change` | — | keep | model until 8 | 11 | `pace` starts it with a finding as its sentence |
| `contribute`, `update`, `tone` | — | keep | user | 13, 16, 13 | — |
| `pace` | 1 / 2 typed | keep, trim | user | 94 → 60 | the tool prints which flags are findings; the skill keeps the judgment (5) |
| `memory-check` | 1 / 2 typed | keep, trim | user | 60 → 45 | (8) |
| `retro` | never run | cut | — | 48 → 0 | 2b |
| `tidy`, `test-review`, `test-all` | 1 / 1, —, —; `test-all` 12 model starts, 3 after a background task | keep | user, user, model | 14, 14, 16 | `test-all` stays model-started: both projects' catch-up mode starts it before merging shared code |
| `worktree` | used in pulse-v2 | keep, trim | model until 8 | 33 → 25 | `slicing.md` *Build* and *Slices side by side* start it by name (8) |
| `explore`, `test-scenarios` | never run | QA add-on | user | 15, 12 | as planned |
| `security-audit`, `prelaunch` | never run, — | merge → `audit`, an add-on | user | 26 → 16 | 8 |

- **Descriptions in every session:** about 1,030 tokens now; about 640 after release 2b, with 19
  model-started:
  - `status`, `bug` and `merge`, which a request names;
  - `review`, `record`, `compact`, `task`, `process-change` and `worktree`, which a process file
    starts by name;
  - `slice`, `slice-open`, `slice-plan`, `slice-build`, `slice-close`, `milestone`, `epic`,
    `feature` and `story`, which an ask offers, a person names and a subagent runs;
  - `test-all`, which both projects' catch-up mode starts before merging shared code.

  The nine user-invoked are `pace`, `tidy`, `test-review`, `memory-check`, `work-report`,
  `explore`, `test-scenarios`, `security-audit` and `tone`: reports and settings a person starts,
  8 model starts between them. Release 8b counts again once `next` carries the
  chains.
- **The first plan, nine model-started, is withdrawn** (2026-12-10). Its count before 2b found
  that the slice and planning skills are started by the model about 340 times, wanted: a "1a"
  answer to an ask, a request in words, or a subagent running a slice. User-invoked, each of those
  becomes a typed command, and subagents cannot start them at all. The gain was about 500 cached
  tokens a session, under 1% of a slice, and misfires are about 2% of the model's starts.
- **Not fixed in 2b:** `slice-close` started by the model straight after `slice-open`, which
  `slicing.md` says stops first (27 times). Taking the model's start away would also stop the 84
  wanted ones; 8b's `next` is where it is decided.
- **Terser by one rule:** a skill names its procedure and the asks only it makes; the tool prints
  the rest (`brief --as`, `proc --for`, `next`). `pace`, `memory-check`, `status` and `worktree`
  hold procedures in the skill and are trimmed toward it.

| Process file | Lines / budget when planned (today's in §6 *Order*) | Out | In | After 8 |
|---|---|---|---|---|
| `slicing.md` | 395 / 400 | 5b: the falsify drafting detail coverage moves into the tool; 5c: `Tests` guidance (about −14 in all); 8c: the command recitals `next` replaces (about −45) | 4b: the floor guard's exception form (+1, paid by 4b's −1 in the same file); 5b: pin before change, where each guard lives; 5c: the five test kinds, `P-n`, design review's helper search — design review lives in *Plan* 4 (about +14 in all) | about 395 after 5c, about 350 after 8c |
| `reviewing.md` | 295 / 295 | per-step reviewers up to N; Nit posting (about −12) | one fix wave (+2); *a local diff*, the trial's review kind (+3) | about 288 |
| `testing.md` | 192 / 192 | *Explore*, to the QA add-on (about −110); the five kinds, to `slicing.md` (−5) | a link to them (+1) | about 80 |
| `setup.md` | 112 / 115 | the nine hooks asked one by one; `spry.py hooks` (−6) | conventions survey, from a trial, shared code (+6) | 112 |
| `trial.md` | new | — | interview, footprint, remove, graduate | 60 or fewer |
| `merging.md` | 114 / 115 | CH-15's exception, which `ci.mode` ends (−4) | the choices taken (+2) | 112 |
| `planning.md` | 145 / 145 | §1–§3 asks merged (−6) | the per-level lines from the merged skills (+6) | 145 |
| `interview.md` | 61 / 65 | — | never ask what can be read (+1) | 62 |
| `compacting.md` | 75 / 75 | — | the routing row names patterns and conventions (0 net) | 75 |

- **5b and 5c each pay for their own `slicing.md` lines in the same release;** nothing waits for 8's relief.
- **A budget falls when its content leaves:** `testing.md` to 100 when *Explore* goes. §5's
  "nothing gets removed" was budgets ratcheting only up.
- Process lines: 1,971 now, about 1,860 after release 8.

### Considered from other tools, not taken

- **Properties as a second kind of proof** (Kiro): another concept; Kiro's own #7921 shows the cost
  of making them a default.
- **A harness of behaviour evals for spry's skills** (Superpowers, BMAD, agent-skills, Tessl): most
  of their evals chase skills that fail to fire, which user-invoked skills avoid; `pace --compare`
  on real slices is spry's eval, and the measure against plain Claude Code (§2) is the one missing.
- **Reverse-engineering rules from existing code** (OpenSpec #724): `setup.md` forbids planning
  backwards; pinning before each change covers what is at risk.
- **A current-behaviour view and explicit rule deltas** (OpenSpec): deferred. `COVERAGE.md` and
  `status <F>` hold most of it; revisit when an adopter asks.
- **A cross-rule check of a feature** (Kiro): deferred — no spry data on contradicting rules, and
  `reviewing.md` is at its budget.
- **A reviewer model in config** (Superpowers, Aider): deferred until review's value column shows
  what reviews return. `slice-plan` and `slice-build` already allow a model each.
- **Seams that say what they miss** (Pocock) and **Superpowers' test guidance:** the work order is
  shrinking, and the five kinds at the plan carry the same rules.
- **A constitution page** (Spec Kit): `AGENTS.md`, with its admission test, is that page.
- **Hash IDs** (Beads): `mint: main` already solves what they solve, and `S-12` reads better in a
  test title; Beads' own #594 shows their repairs.
- **`discovered_in` on bugs and tasks** (Beads): `introduced_by` gives pace what it needs.
- **Goal-blind codebase research** (BMAD): the survey and the conventions pass cover it.
- **Cross-repo planning and tracker sync** (BMAD, OpenSpec): no project needs them.
- **Idea assessment before planning** (Spec Kit), **library usage notes** (Tessl), **saving an
  attempt as a patch** (BMAD): out of scope, `record` covers them, or the committed steps already
  keep the work.
- **A size hint at slicing** (Taskmaster): deferred until `steps.max_lines` is set from pace.
- **The process as a declarative schema** (OpenSpec): how `next` may be built inside, not a change
  anyone using spry sees.
- **Hooks for each tool command, or a local module that overrides the tool's functions by name**
  (the pluggy style): of the 24 `contribute:` issues, #96 (the formatter before `gate --fast`),
  and arguably #5 (`index` after a merge) and #90 (UTF-8 for `gh`), fit around a command; the
  other tool changes were logic inside one, which a hook can only replace whole, and #4 and #5
  changed process files, not the tool. A hook also
  makes every function it reaches a contract: release 3's split, the dispatch table and the merged
  duplicates would break every project's overrides, or never happen. And a hook whose function
  keeps its shape but changes its meaning breaks without the update seeing it; a patch either
  applies or it does not. Shell commands around a command are deferred: `checks` already runs a
  project's own commands inside the gate; revisit when a request comes that a patch serves badly.
- **A vendor branch or a subtree, merged with git:** both projects squash-merge, which cuts the
  ancestry a merge needs, and a shallow clone has none.
- **A second tool the project owns, for its own commands:** it can only add, not change, and it
  needs an import API, which freezes the tool as hooks do.
- **The tool run from the plugin, with no vendored copy:** CI runs without an agent or plugin
  (DESIGN §3).
- **A guard now, before 3b:** neither project has edited its copy; 3b's `check` is the guard.
- **A server of spry's own to receive pace shares anonymously:** infrastructure, a privacy policy
  and upkeep, against the one-file standard-library tool. A share goes as an issue from the
  person's account, or by hand.

### Documents

- **`DESIGN.md`:** the current spec, under its budget in `tests/test_kit.py`, lowered as content
  leaves; 8c's rewrite aims at about 800 lines.
- **`docs/decisions/`:** settled and rejected options, each with its evidence.
- **The changelog:** history.
- **The site:** updated in the release that changes what it describes, as AGENTS.md requires.

### What v2 is not

- Not a rewrite. Every part above exists in 0.x or in a project's local process today.
- Not automatic merging by default, and not merging without a person's rule: `merge.ask: "full"` is opt-in and
  covers only a light slice its review left nothing on.
- Not a multi-agent product. It is Claude Code first; other agents can follow `next`.
- Not for every host. Full spry runs on GitHub; trial runs with none.
- Not the cheapest way to make one change. It keeps proof over months, and the measure against
  plain Claude Code (§2) says what that costs.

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
   - Move CH-1 … CH-120 to `plugins/spry/changelog/0.x.md`, not vendored (as built: CH-120 was
     the last entry before the freeze).
   - `updating.md` §2 reads it only when a project's `spry_baseline` is in it, then the live file.
   - Bring connect and pulse-v2 up to CH-119 first, so in practice nobody reads it.
2. **No single "spry 2.0" entry.** Each v2 release carries its own entries as now. 2.0 is the version
   number of the release that removes the aliases and the compatibility paths, not one big
   migration.
3. **Entries grouped by release from now on:**
   - a release heading, `## 0.110.0 · 2026-12-08`, holds that release's entries;
   - an entry needing a choice, a migration, or a vendored process or template change keeps today's
     shape and is offered alone;
   - a tool-only fix is one line under *Taken with the tool* and taken without an ask;
   - once overlays ship, a process change with no local overlay on its section is taken without an
     ask too — but only in a file whose vendored copy matches the plugin, so an edit not yet in an
     overlay is never overwritten;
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
- **Duplicates in the tool:** `indent_of` (lines 4571 and 4865), `DATE` (132 and 1417), `QUOTED`.

## 6. From here to v2

- Each numbered row is one release, measured with `pace --compare` against the one before. Five
  rows are not: M is a measure, 3 a control that expects no change, 3b changes no slice, 7 is
  measured on a cold repository, and 7x with the code map and without. `pace` cannot separate entries inside one release, so a release holds only entries
  that move different columns; 4, 5 and 8 are split for that.
- **Contents are in commit order**, and each item is one CH entry; "with" joins what only works
  together.
- **Every offered entry that changes the tool says what *skip* means.** `/spry:update` replaces the
  tool whole (from 3b, then merges the project's patches back), so skipping skips only the vendored text: the entry says whether the tool's own
  message tells the person what to do, a config switch turns it off, or it is *Adapt only*.
- Text elsewhere that says "release 4", "5" or "8" means the part of it this table names.
- Both projects update to each release before the next starts.
- The site changes in the release that changes what it describes.

| # | Release | Contents | Measure |
|---|---|---|---|
| 1 | **CH cleanup, outcomes and the spike** | connect and pulse-v2 at CH-119 first; freeze CH-1 to CH-120 into `changelog/0.x.md`, entries grouped by release from here (§4); pace value columns (survivor → test or accepted, finding → fixed or rejected, Blocker → plan changed — only the first shipped; the rest move to 2a); the claim spike | every later row can be measured; every v2 entry in the new format |
| 2 | **Cut** | §1 removals; the contradictions; README status; DESIGN §22/§23 → decisions and changelog; CH citations out of DESIGN and the site (§4) | process and DESIGN lines; nothing a project uses lost |
| 2a | **What a slice writes** | release 1's missing value columns, finding fixed or rejected and Blocker changed the plan; every spry update always a change point on the page; the one-call flag counting only lone reads and searches that could have been batched; the full-gate flag leaving out gates after the code changed, which go to *gates after a rebase*; pace columns computed from history: document lines per 100 code lines (the falsify sidecar counted as its slice's), test lines per source line, by one test/source classifier that 5c's size cap and pace's dated split reuse; gates after a rebase and knowledge lines a brief reads, where the logs allow; pace's *tests lost* counting only the tool's own row | baselines for 4a, 5a, 5b and 5c on both projects, from before them; every flag one a project can act on |
| 2b | **Context** | nine skills a person starts made user-invoked, 19 left model-started (§3 *Skills and process files*, from the count of 2026-12-10); `retro` cut, offered alone since `chat.md` names it | description tokens a session (~1,030 → ~640); the model's starts of the 19 unchanged |
| 3 | **Split the tool** | AGENTS.md "one file shipped" first; modules + build; one config schema; `main` as a dispatch table; a snapshot of every command's arguments and the example's output, unchanged by the split; the test suite split per module and run in parallel; a Windows run of the tool's tests; the duplicate functions merged; the built file marking where each module starts (`# module: gate.py`), which 3b reads; nothing else changes, every test green | not by `pace`: a control expecting no change; test time; size of later diffs |
| 3b | **Patches a project carries** | `patch save` and `patch apply`, `tool.stock` and `tool.patched` in config, `check` failing on an unsaved edit, `/spry:update` merging each patch with `git merge-file` and giving each a verdict, the `PATCHES` line so hooks run the patched tool, the tool saying it is patched (`--version`, `status`, `check`, `vendor --diff`, contribute issues, pace shares), a patch that changes a check named; the never-edit text replaced in its six places and DESIGN §3 and §19, `updating.md` with no line added — offered alone, *skip*: the project's copy of `updating.md` keeps the old line, and an edit to the tool is still overwritten | not by `pace`, since no slice changes: tests across two real release files (applies, held, partly held, conflict, shallow clone, unsaved edit); a patch made at 3b merges at 4a or stops on its conflict, none lost without a word |
| 4a | **Gates** | queue on by default with background gates, reading and writing 0.113.0's `.spry/runs/` files, so `runs` and the status line show a run's place in the queue, when it starts and who holds each slot, and `gate --fast` waiting for a slot shows (#91); (a long check yielding between steps to a short run was planned here, then not built: see 0.124.0 as built); mend lint; refuse reruns; `falsify run` and the full gate pull in the main branch first when it changed the slice's files; the first failing run's log kept; `status`'s upkeep line saying when `test-all` last ran | full gates with tests a slice (→ 1); gates after a rebase; quiet retries; how far the gate's `expected` time was off; how long short runs waited behind long ones, and what yields cost |
| 4b | **CI and config** | `spry/gate` status; `ci.mode`, merged into an adopted project's own workflow; the floor guard, a new or changed `spry/tool/patches/` file counted as a lowered floor, update PRs included; `light.never` tested on the diff's content (a new dependency, a deleted column, a changed contract); the `hooks.*` booleans as one list, migrated in both projects' config; `spry config --explain`, refusing only keys spry never had; migration-number uniqueness as a stack check | CI minutes; suppressions and deleted tests caught |
| 5a | **Review** | the `### Choices taken` section in the plugin's slice template, merged into both projects' copies, which already have it; design review always, `slices.design_review` removed from both projects' config by migration; Nits collapsed; one reviewer up to N steps; one fix wave; the choices taken alone, listed in the merge ask; the `pace` skill trimmed | review spend; Blockers found |
| 5b | **Proof** | one baseline file for every ratchet, its migration moving today's `checks.fast` ceilings and `.jscpd-baseline.json` in; falsify by coverage with unreached guards reported; noise excluded; falsify sidecar; `What must keep working` in bugs with pin before change in slices, and design review asking where each new guard lives | falsify hours; survivors → tests; falsify seconds a control; tests lost |
| 5c | **Written once** | `knowledge/patterns/`, its offer a line of its own in the merge ask; the lean work order with tests shaped at the plan, `### Covers` and `### Follow-ups` gone from new slices; the test-file ceiling; `init`'s shared-code line, its migration writing one a package; conventions and patterns loaded by `applies_to`, after a migration that checks each glob matches the files it means; the size cap counting code only, with an *Adapt* line telling each project what to set in place of its raised cap (connect 2,500, pulse-v2 1,500), and pace's light/full split dated | document lines per 100 code lines; test lines per source line; patterns cited; knowledge lines a brief reads |
| 5q | **Quick: shape** | `/spry:new "<idea>"`: one interview (`interview.md`'s protocol) that compresses `init`, `milestone`, `feature` and `story` for a new app — the idea, `v1` as done-when, features with rules, stories with criteria and `needs:`, `areas:` and `critical:` front-matter, conventions with `applies_to`, out of scope; one conflict check and one `/spry:review` of the whole spec; one approval taking every story `ready`; the tool vendored and the stack's checks set up as `init` does, with `init`'s skipped questions listed after. No `preset` key: the result is a full spry project, built with the normal slice skills. `check` validates the three new keys. One entry, offered | time from idea to an approved spec; asks in the interview; spec-review findings; stories reshaped when sliced |
| 6 | **Claims and backlog** — shipped as 0.134.0 and 0.135.0 | the remote branch as the claim (from the spike), with its going stale and open items off the claimed state, migrated — not declinable under `mint: main`; daily index, saying what happens under `ci.mode: full` or with `ci.mode` declined, and keeping pulse-v2's index push path or naming its replacement; `order:`, taken from connect's `catch-up-sort.md`, which stays; `absorbs:`; questions routed to the linked issue; the branch claim as an option under `mint: local` | bookkeeping commits per PR; claim races (none); stale claims taken; active time per 100 lines on tasks and bugs |
| 6f | **Falsify by the stack** — closed 2026-12-17, not built (*6f closed* below): the hours it was to cut are gone; removing the falsify lexer where coverage exists moves to 8c | — | — |
| 8a | **Overlays** | process and template overlays (Spec Kit's presets read first) with each project's local edits turned into overlays, the files built with them so every reader sees them — one entry; a project that skips it keeps today's merging by hand for every later vendored change | update conflicts, at the update after |
| 8b | **Conductor** | `next`, with `--claim` falling back to plan order where no `order:` is set, with chains through `next` and the six skills that become user-invoked — one entry, not declinable, since the plugin flips the skills; `spry run` decided against `next`; `view`, `hooks` and `done` folded; `plan <level>`; `status` with `work-report`; the QA add-on (*Adapt*: install it — pulse-v2 uses it); the audit add-on with `app-review`'s ledger; `product-docs` and `product-guide` to `spry-web` ; commands grouped, every old name an alias (§3 *The tool*) | requests a slice; description tokens (from ~640) |
| M | **Against plain Claude Code** — a measure, not a release | about 10 closed pulse-v2 tickets built twice, each at its own pin with today's spry laid over it, plan mode plus one review and spry, gotchas from evidence found after the merge (§2); once, pinned to 8b, before 7 | cost, time, gotchas missed, defects a blind judge finds, per arm |
| 7a | **Leave, and go on after a build** — **built, 0.152.0** (the product owner split 7 on 2026-12-29) | `/spry:remove` and `/spry:build graduate`, as §6 *Leaving and graduating (0.152.0), as built* says. 0.151.0, a build that says what it is doing, came before it | nothing measured: a list and a deletion |
| 7b | **Try it** — **built, 0.153.0**, cut down from the plan | `/spry:try`, as §6 *Trying spry (0.153.0), as built* says. Not built, taken up only if someone asks: `pace --share` and the *pace* kind of `/spry:contribute`, conventions learned at `adopt`, the site's new opening | owed: cost against plain Claude Code on small changes in an unfamiliar project; time to the first change for someone new to spry |
| 7x | **The code map** — an experiment after 7 | the code map behind a flag, measured with and without | helpers written again, files read, tokens; shipped on a gain |
| 8q | **Quick: build** — **built, 0.150.0**, before 7 (the product owner, 2026-12-28) | `/spry:build` and `spry.py build`, as §6 *Quick: build (0.150.0), as built* says; graduating and `/spry:remove` came in 7a. Parallel building is a later stage | cost, time and defects against plain Claude Code on one idea, built from the same spec: owed |
| 8c | **One name for each command** — **built, 0.154.0**, cut down from the plan | §6 *One name for each command (0.154.0), as built*. Dropped: removing the old names, the falsify lexer and the process budgets' cut. DESIGN's rewrite is a pull request of its own | — |
| 9 | **2.0** — the new defaults | whole stories, design and break reviews by risk, falsify off, for new projects; an update writes a project's present values down first, so no project changes by updating. Falsify's steps then leave the main procedure | the gate comparison of 30–31 December and about 15 real whole stories |

The riskiest was to be 8c, which would have changed every project's files; as built it changes none that a project
must act on. 2.0 comes last, after the measured releases have shown what to keep. Release 7 adds a way in. For projects already on spry it changes the vendored `interview.md` and
`setup.md`, and marks spry's lines in their `AGENTS.md`, each a CH entry of its own. Neither
project has a separate spry block — spry's lines and the project's rules are interleaved — so only
lines that match `templates/agents.md` are marked, and the person sees the result before it is
committed; `remove` never takes an unmarked line.

- **Closed work is never reshaped** (2026-12-09). The migration release planned here is dropped:
  1,975 closed slices keep their template and their falsify table, and the tool reads both
  shapes. It removes the riskiest release, keeps `pace`'s history as it was written, and follows
  BMAD, which never reshapes a closed ticket.

### Order: the course check of 2026-12-17

The table's order after 6 changed on 2026-12-17, from an outside audit checked against `main` at
0.139.0: **8a, 8b, M, 7**,
then 7x, then 8q or 8c by their own rule. On 2026-12-28 the product owner took 8q before 7.

- **8a first:** both pilots merge every vendored change by hand at each update; 8a stops that and
  needs nothing else.
- **8b before 7,** on 7's per-file process budgets (`tests/test_kit.py`):

  | File | 7 adds | Room today | Without 8b | With 8b first |
  |---|---|---|---|---|
  | `setup.md` | +6 | 0 (115/115) | step 5's hooks to one line saves 2: 4 short | 8b folds `hooks`, and step 4's offer goes: about 1 short |
  | `reviewing.md` | +3 | 2 (293/295) | 1 short | 1 short |
  | `interview.md` | +1 | 4 | fits | fits |
  | `trial.md` | new, ≤ 60 | — | budgets total 2,060 → about 2,120 | the QA add-on takes *Explore* out of `testing.md` (about −110): budgets total about 2,010 |

  Either way 7 cuts a line in `setup.md` and one in `reviewing.md`, or raises each with the reason
  in the commit. 7's `trial.md`, the site's opening and README then name `next` and the grouped
  commands once, and M measures the spry 7 describes. The cost: 7, the newcomer's way in, waits a
  release.
- **A release for gate failures** goes ahead of the next row only if *6f closed*'s trigger fires.

### 6f closed

6f waited on one read: `pace --compare` on both pilots once connect had about 15 slices on 0.133.0
(CH-209 took the test-only proofs out of falsify). Read 2026-12-17, just before both took 0.138.0 —
connect 14 slices from 47cd51e25, pulse-v2 27 from f6628bc93; the hours from this clone's step
logs, five days either side:

| | connect | pulse-v2 |
|---|---|---|
| falsify controls a slice | 24.6 → 12.5 | 50.3 → 15.3 |
| falsify a branch, median | 8.2 → 0.9 min | 3.0 → 2.8 min |
| falsify hours (step logs) | 21.1 → 0.5 | 7.9 → 2.2 |

- **Closed, not built:** a stack's native mutation tool would cut hours that are gone. Removing the
  lexer where coverage exists moves to 8c, decided on maintenance: its patches (CH-115, 117, 118)
  all came from `suggest --whole` on test merges, the path CH-209 retired.
- **Worth watching, not yet a regression** — checks run more than once an answer (Principle 3):

  | | connect | pulse-v2 |
  |---|---|---|
  | full gates failed a slice | 0.18 → 0.76 (in tests 0.06 → 0.47) | — |
  | gates repeated on unchanged code a slice | 0.06 → 0.41 | — |
  | fast checks failed a slice | — | 1.55 → 2.70 |

  The step logs behind it: pulse-v2's share of red fast gates barely moved (24% → 29%) — more fast
  checks a slice came with bigger slices; connect's reds bunched in two slices (SL-873 and SL-875's
  affected tests and lint, SL-895's typecheck), with `copies` the most frequent red. 0.138.0 and
  0.139.0 address the load side.
- **Trigger, counted per gate:** sized slices (0.136.0, 0.137.0) change a slice's size, so a count
  a slice does not compare across the update. `pace --compare` again once each pilot has 15 slices
  on 0.144.1 (first set at 0.139.0; #166 left red gates out of the log until then); if connect's share of red full gates is above 25%, pulse-v2's share of red fast
  gates above 35%, or either's gates repeated on unchanged code above 15% of its gates, a release
  for them goes ahead of the next row. The figures are guesses the product owner may reset.
- **Not a regression:** test lines a source line fell (connect 1.14 → 0.83, pulse-v2 1.93 → 0.68),
  a *Written once* measure 5c meant to fall.

### Bringing the projects over

For *Written once* (§3). The standards apply to new work; nothing closed is rewritten, by hand or by
the tool.

1. **Baseline:** both projects take the pace columns (release 2a), and each compares itself before
   and after with `pace --compare`. pulse-v2's `test-all` of
   2026-12-08, its first with `tests.junit`, is the "before" for test time.
2. **Harvest the patterns:** one run a package finds shapes used three times or more, to keep the
   first set small; one used twice is offered at its next use. The person admits 10–20 a project,
   expected, each pointing at its best exemplar.
3. **Write the test map and the shared-code line a package**, from what exists, and **give every
   convention its `applies_to`**: pulse-v2's 34 without globs first, then a check that connect's
   144 match the files they mean. Until then a convention without globs is read on every change.
4. **Ceilings as ratchets:** a test file already over the run-time ceiling goes in the baseline file
   (§3 *Written once*) at today's value, as `.jscpd-baseline.json` does for clones, so `merge-check`
   warns only when it grows; a new file meets the real ceiling.
5. **Retrofit the costly few only:** ranked as `tidying.md` → *Report* ranks, with a file's falsify
   seconds as the test seconds saved. The top files get a `tidy: split`. No mass merge of tests: §0 shows
   what it returns.
6. **The touch rule:** a slice brings the tests inside its own diff to the standard, and nothing
   past it.

- **pulse-v2 first:** it closes more slices a week (530 against 329 since 2026-11-01), so the
  numbers arrive sooner. Both have `tests.junit` and coverage set. Both take release 5c; connect
  starts steps 2–6 two weeks after pulse-v2.
- **Steps 2 and 3 run once release 5c ships the pattern and test-map templates.** They write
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

- design review always → 5a;
- the falsify lexer → 6, once 5b's coverage drafting is proven on both projects;
- the claimed state → 6, with the claim; compatibility paths that write old shapes → 8 (closed work
  is never reshaped, 2026-12-09);
- slice template sections → 5b (the falsify table, to its sidecar) and 5c (the rest) for new slices (§3 *Written once*); closed ones keep theirs;
- the 9 `hooks.*` booleans → 4b, as one list with its own CH entry and a migration of both
  projects' config (release 3 changes nothing a project sees but `check` refusing a config key spry never had);
- `retro` → 2b; skill merges, `view`, `hooks` and `done` → 8b;
- `spry run` waits for `next` (8b).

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

**Measured 2026-12-09** (`pace` on both projects, about 20 slices a side, the after side one to two
days old):

- **Nothing a project uses was lost.** Reviews, design reviews and gates still run on the same
  share of slices; failed full gates and quiet retries went down. The one clean signal of the cut
  is context entering close, about 2k lower in every size in both projects from 0.111.0 on.
- **"No step slower" is not shown either way.** pulse-v2 got slower per line (10m14 → 15m22 per 100
  lines), carried by two tiny test fixes and two tidy slices built by subagents; connect read
  faster (31m → 9m31), its after side mostly a tidy batch. Each project made four or five other
  changes on those two days (connect: integration runs on a fresh database, UTC migration names,
  per-package unit tests, `tidy.falsify_cap` 30 → 180; pulse-v2: `test-all`'s JUnit report, Windows
  encoding, more checks before a merge, the same cap), and at least 8 of pulse-v2's slices were
  built on another machine, so its page misses them.
- **Full gates repeated on code that had passed rose** (pulse-v2 0.05 → 0.40 a slice, connect 0.10
  → 0.20), in the 12-09 tidy slices subagents built. No commit of 0.110.0 or 0.111.0 touches the
  gate stamp; both projects contribute it as a bug.
- **Release 1's value columns shipped for falsify only.** Survivors caught by a test since 12-08:
  about 2% of survivors in connect (10 against 597 accepted) and 14% in pulse-v2 (44 against 274),
  none lost — the first figure on falsify's value. "Finding fixed or rejected" and "Blocker changed
  the plan" exist nowhere in the tool, so they move to 2a, before 5a needs them.
- **pace's page shows only the five newest change points** (`spry.py:10915`), so connect's two update
  rows fell off a busy day. 2a lists every spry update.

Along the way the tests stopped git's background maintenance in their repositories, which had failed
one to three tests a run at random.

### Releases 2a and 2b, and the fixes between them, as built

All shipped 2026-12-09 to 12-10. Each updated DESIGN.md and the site in the same pull request.

| Version | PR | Release | Entries |
|---|---|---|---|
| 0.112.0 | #97 | **2a, what a slice writes**, with three contributions | CH-131 `gate --fast` runs each `fix` first (pulse-v2); CH-132 `merge-ready` in the `long_checks` hook (connect, #91 — its lock-waiting `gate --fast` half waits for 4a's queue); CH-133 a green stamp counts in every worktree, the full gates repeated on code that had passed (both); CH-134 `gh` read and written as UTF-8; CH-135 to CH-141 the 2a row |
| 0.113.0 | #100 | between releases | CH-142 a heavy run's progress in `.spry/runs/`, `spry.py runs` and the status line (`statusline --install`); 4a's queue reads and writes the same files |
| 0.114.0 | #102 | between releases | CH-143 to CH-146 falsify `--whole` runs the changed tests at the fork before any whole file, keeps unfinished survivors `pending`, records what finished on a stop, keeps its estimate per mode (#101) |
| 0.115.0 | #106 | between releases | CH-147 to CH-149 falsify names a test whose name is on the line after `it(`, ignores comment and imported-name lines outside a test, says when coverage ran files whole (#104, #105) |
| 0.116.0 | #108, #109 | **2b, context** | CH-150 nine skills user-invoked; CH-151 `retro` cut (offered) |

**2a, measured 2026-12-10** (`pace --compare` at 0.112.0; 15 slices a side in connect, 19 in
pulse-v2):

| A slice | connect before → after | pulse-v2 before → after |
|---|---|---|
| full gates repeated on code that had passed | 0.20 → 0.13 | 0.42 → 0.00 |
| fast checks failed | 1.33 → 0.47 | 4.58 → 2.11 |
| full gates failed | 0.33 → 0.13 | 0.53 → 0.21 |
| quiet retries | 0.07 → 0.00 | 0.58 → 0.21 (with pulse-v2's own sign-in fix) |

- **Every flag is one a project can act on:** the one-call flag fell from about 95% of slices to
  one slice; no flag is on more than a third of the slices since 0.112.0.
- **Readings for later releases:** connect's review at close found 893 fixed against 989 rejected,
  and all 57 answered design-review Blockers changed the plan (5a); falsify spent 59 hours in
  connect for 15 survivors made tests, of 10,996 controls (5b); knowledge lines read, median
  160–217 in connect and 0 in pulse-v2, whose slices rarely read a knowledge file (5a's baseline).
- **Not a gain:** median active time halved, because the after side is mostly small slices; per
  100 lines it rose.

**2b, as built:** the count of the model's Skill-tool starts (§3 *Skills and process files*)
changed the row. Nine skills went user-invoked, not all but nine; `test-all` stayed model-started,
since both projects' catch-up mode starts it before merging shared code.

**2b, measured 2026-12-11** (16 slices a side in each project; the model's Skill-tool starts from
this machine's session logs, 5 days before against the time since):

| The model's starts, a slice | connect before → after | pulse-v2 before → after |
|---|---|---|
| the 19 model-started | 2.09 → 1.56 | 2.14 → 1.57 |
| the nine made user-invoked | 0.01 → 0 | 0 → 0 |

- **The measure holds:** the whole fall is one subagent batch of tidy tasks on 12-08, which
  started `slice`, `slice-open`, `slice-close` and `review` 19 times each in connect and about 7 in
  pulse-v2. Main sessions start `merge`, `review`, `bug`, `record` and `task` as often as before,
  and no Skill call failed on a skill made user-invoked.
- **`slice-close` straight after `slice-open`:** none since, too few slices to call it fixed.

**Waiting, outside the rows:** the falsify helper rule (#107), a changed helper naming only the
tests that call it, after 0.115.0's `--whole` times show in pace; #91's second half, with 4a.

**Where the projects were:** both took 0.116.0 on 2026-12-10, evening, and ran 16 slices each on
it before release 3 merged.

### Release 3, as built

0.117.0, #111, shipped 2026-12-11, with DESIGN.md (§3, §19) and the site's tool and config pages.
Decided while building: the grouped command names move to 8b, where `next` and the merges are, so
release 3 changes no command a person types; the source lives at `src/spry/`, outside the plugin,
so a project never vendors it.

| Entry | What |
|---|---|
| CH-152 | falsify keeps a line whose quoted string holds a bracket; a second `QUOTED` pattern had replaced the first since CH-101. Found while splitting. |
| CH-153 | the tool's source in 19 modules under `src/spry/`, built into the one shipped file by `src/build.py`; `--check` fails on a hand edit; each part starts `# module: <name>.py`, which 3b reads; `main` a dispatch table, each command beside its code; the four names defined twice, once each |
| CH-154 | one `CONFIG` schema, 111 keys with kind, default and meaning; `check` errors on an unknown key, naming its block's keys, and warns on a wrong kind |
| not offered | `tests/snapshots/cli.json`, every command's arguments and the example's output, unchanged by the split; the tests split per module and run in parallel, about 213 s → 37 s; a Windows CI job, not blocking, failing 56 tests |

- **Measured as the row says:** the snapshot is the control and did not change; test time fell to a
  sixth; the size of later diffs is read from the next releases built in modules.
- **Readings for later:** connect, since 0.116.0, repeats a full gate on code that had passed 0.56
  times a slice (0.12 before) and runs one after a rebase 0.29 times (0 before); pulse-v2 shows
  neither. connect's slices since are mostly test rework (3.75 test lines a source line, 0.39
  before), so it is read again before anything changes.

### 0.118.0, QA scenarios, as built

#117, shipped 2026-12-12, standalone between releases 3 and 4a. It takes the generic parts of
pulse-v2's #2455, a 949-line local edit to the tool that the next update would have wiped. The three
contributions were filed as #114–#116 from its drafts and linked on it. Built in the modules from
release 3, so the change was written once.

| Entry | What |
|---|---|
| CH-155 | scenario IDs `TS-<story>-<n>`; `**Covers**`, another story's criteria too (`S-2/AC-2`); a log row names the scenario by ID and counts for every criterion it covers, the AC column optional, `AC-n` in the Scenario cell a whole-criterion run; `qa-id <story>` converts a file, names kept; `/-/item/TS-…`; `check --base` follows Covers into every story's file (#114) |
| CH-156 | Gherkin in place of numbered steps, never required, highlighted in serve (#115) |
| CH-157 | `qa.md`: a testability pass, the cases to look for beyond one per criterion, and the oracle rule — what you should see never comes from the code (#116); `qa.md` at its 70 lines |
| CH-158 | the QA page lists *no scenario, a test proves it*, folded — decided here, not in #2455, which wanted every such criterion under *needs scenarios* |
| CH-159 | an empty `checks.md` is no longer "no checks.md" on the QA page |

- **Old files read as before:** old headings, logs with an `AC` column, with no header, and
  whole-criterion rows, run through 0.117.0's tool and this one, give the same decisions. A
  fresh-eye review found nine issues before merge, each fixed with a test; the worst, a failed run
  hidden by another story's pass of a scenario with the same name.
- **Not taken from #2455:** the log form and the migration panel (serve stays read-only); the
  coverage drilldown, bar and urgency order go to release 8's QA add-on, with pulse's own page as
  evidence; the test-design skill, whose techniques went into `qa.md` instead.
- **Pulse's part:** retire its antigravity note now; convert each `checks.md` with `qa-id` when it is
  next touched, S-145 first; build its own QA page outside `spry.py`.

### 0.119.0, the helper rule and a time range, as built

#118, shipped 2026-12-12, standalone before release 4a.

| Entry | What |
|---|---|
| CH-160 | `falsify --whole`: a line in a function or constant at a test file's left edge names the tests that call it, through other such helpers, when every use is a call inside a named test or such a helper; any other shape — a hook, the top level, `export`, `let`, a value passed on, two names on one line, a decorated `def`, a helper no line calls (`setup_module`, `init`), a built test name, `TestMain` — sends the whole file (#107) |
| CH-161 | a time range, "about 1h30, likely 1h–2h", on the backlog's slice rows in `serve` and `.spry/view/BACKLOG.md` and on an unfinished item's page, from the clone's kept pace summaries; never in `status`, `backlog`, the committed block or a plan file; `publish open` keeps the estimate made then, and pace says how often it held (#112) |
| CH-162 | offered: `slicing.md` sends the building agent to `backlog` and `coverage` for fresh pages, no longer `view`, which now carries the range |

- **The helper rule's real gain** is below the issue's simulation. Changed test files run by name over
  the last 600 commits:

  | | before | after | simulated |
  |---|---:|---:|---:|
  | connect | 24% | 29% | 38% |
  | pulse-v2 | 31% | 34% | 55% |

  The rules stay strict because a missed test turns into "nothing lost". A fresh-eye review found
  three such holes in the first version (helpers the framework calls by name, two names on one line,
  tests named by a template), each fixed with a test. Helpers inside a `describe` and Python class
  methods still send the whole file: widening to them is where more gain lies, if pace shows
  `--whole` time still matters.
- **The estimate's fit**, measured with rigor in place of `### Lane`: the middle half of
  leave-one-out actual ÷ estimate is 0.73–1.42 in connect (332 slices) and 0.68–1.39 in pulse-v2
  (377). Connect has one rigor throughout, so rigor adds nothing there yet.
- **Windows:** `serve` builds no generated block on Windows (56 tests fail on main, non-blocking);
  the new test checks the column through `backlog_times` so it adds no failure.

**Next:** 3b, patches a project carries, which changes no slice and so needs no measuring, while
both projects run slices on 0.119.0. 4a, with #91's second half, follows once each has about 15
slices there to compare against.

### Release 3b (0.120.0), patches a project carries, as built

#120, shipped 2026-12-12.

| Entry | What |
|---|---|
| CH-163 | `patch save <name> --why` keeps an edit to `spry/tool/spry.py` in `spry/tool/patches/<n>-<name>.patch` (header: `Why`, `Upstream`, `Modules`); `patch apply`, run with the plugin's copy, puts a release in place and merges each patch back with `git merge-file`, a verdict for each (kept, partly upstream, upstream has it, upstream did it differently), stopping on a conflict or a merge that does not compile for `--continue`, `--drop` or `--abort`; `tool.stock` and `tool.patched` in config; `check` fails an unsaved edit, a release copied over the patched tool, or a missing patch file; `PATCHES = <n>` in the tool, shown in `--version`, `status`, `check`, `vendor --diff` and serve's `/-/patches` page; a patched copy runs its own hooks; a patch in `check`, `merge`, `gate` or `falsify` named |
| CH-164 | offered: `updating.md` runs `patch apply`; `changing.md`, `contributing.md` and the `process-change` skill no longer say the tool is never edited; `setup.md` records the tool as shipped |

- **Beyond the design, from building it and a fresh-eye review:**
  - The release is found by taking the patches back, in a plugin's copy (the one running, the
    plugin cache's of that version), or in the copy last committed — a blob, so a shallow clone has
    it — each checked by its hash. Taking patches back from an edited tool alone cannot work.
  - A release copied over a patched tool (an update done the old way, `vendor --force`) gets its
    patches back from the commit; `patch save` on it is refused, since it would save a "patch" that
    undoes the others.
  - With no record yet — every project adopted before, until its next update — `patch apply`
    refuses to overwrite a tool that differs from a plugin copy of its own version, and setup
    records the tool as shipped.
  - `--abort` puts back the tool, every patch file and the config; new patch files are written
    before old ones go, and the tool is written whole or not at all.
  - `git merge-file` runs with the default conflict style, whatever the user's git config says.
  - Serve's patches page (asked for 2026-12-12): each patch's reason, upstream, modules and diff,
    and what `check` says of the tool.
- **Decided while building** (Chetan, 2026-12-12): a patch marked `this project only` is not listed
  as "not contributed yet" in `status`; it is already decided.
- **Not built, for want of anything to change:** pace shares (release 7) carry no patch count yet;
  4b's floor guard is not built. Whether the tool ships a self-test for after an update (§8) stays
  open: `patch apply` compiles the result, and the update runs `check` and `index --check`.
- **Line budgets:** `setup.md` (115), `updating.md` (80), `changing.md` (25) and `contributing.md`
  (55) are each at their budget; none was raised.
- **Tests:** 17 in `test_patch.py` on synthetic releases, two across 0.118.0 and 0.119.0 as shipped
  (applies, held, partly upstream, conflict), the hook hand-off and the page. No project carries a
  patch yet, so a patch's first real update is still to come.

**Next:** both projects take 0.120.0 — the first update records the tool's hashes, and neither
carries an edit, so nothing stops — then 4a, with #91's second half, once each has about 15 slices
on 0.119.0 or later to compare against.

### 0.121.0, a warm runner for falsify, as built

#122, shipped 2026-12-12, from `proposals/falsify-warm.md`.

| Entry | What |
|---|---|
| CH-165 | offered: `warm` on a falsify runner keeps one test process per runner, folder and slot, speaking a JSON-lines protocol; spry ships a vitest 4+ driver (`{driver}`). Its baseline stands in for the cold one, which runs only if the group goes cold; a self-check that only loads a test file proves the driver sees a changed file; a group goes warm only where the plan runs it 4 times or more; the tests citing a control's criteria run first. `warm-check`, `run --compare`, `--no-warm`. Off by default and ignored on Windows |
| CH-166 | taken with the tool: pace's falsify line counts `cpu`; it also gains `mode` and `trials` |
| CH-167 | offered, experimental (`"map"` in `falsify.experimental`): coverage chooses each control's test files, and one no file ran is `survived` without a run |
| CH-168 | offered, experimental (`"fresh-by-run"`): a file `globalSetup` loaded stays warm where vitest's own process never ran the control's lines |

- **Measured on the projects, in scratch worktrees, same results every time** (`--compare` agreed on
  every control of SL-633, SL-710, SL-1278 and SL-1283):
  - connect SL-633 301 s → 212 s, SL-710 42 s → 37 s; pulse-v2 SL-1278 155 s → 138 s, SL-1283
    96 s → 87 s. A warm runner saves start-up, never the tests' own time.
  - The map left nothing out and ran about as many files; fresh-by-run met few integration
    controls on `globalSetup`'s files. Neither shows a gain yet; pace's `trials` lets real closes
    judge them.
- **Different from the proposal, from building and measuring it:**
  - The proposal's gains (258 s → 99 s, 4.6×) were measured before connect's per-package module
    cache (SL-753) made cold unit runs fast, and with the map; warm alone gains far less.
  - Running the cold baseline and then the warm one cost more than warm saved; the cold one now
    runs only for a group that goes cold, before its next control, and a cold run with none is
    `broken`.
  - The self-check ran its test file twice (pulse-v2's apps/api: 26 s); it now only loads it.
  - Warm made pulse-v2 slower (146 s → 183 s) until the rule that a group goes warm only where it
    pays: half of pulse-v2's 497 falsify runs have 6 controls or fewer.
  - The map and fresh-by-run were built as removable trials, off unless named (Chetan, 2026-12-12).
- **A fresh-eye review's blocker, fixed:** a `"parallel": false` group could run cold with no cold
  baseline when the first slot was left out; every slot now knows those groups.
- **Not built:** the cutoff learning each group's real setup from past runs — the real setup came in
  under the fixed guess everywhere; warm on Windows; the map kept between `--for` pieces.
- **Tests:** 41 in `test_warm.py` with a fake driver speaking the protocol, a fixture recorded from
  0.120.0 that a config without `warm` reproduces, and a node test of the driver's source-map
  decoder. The vitest driver itself is proven only on the projects: CI has no Node.

**Next:** each project turns `warm` on after `warm-check`, with `--compare` on its next three closes —
connect including its integration runner; pulse-v2's small plans stay cold by the rule. Then the
stack modules (0.122.0), then 4a.

### 0.121.1, the tool on Windows, as built

#124, shipped 2026-12-12, asked for 2026-12-12 (Chetan): Windows CI failed 56 tests on `main`.

| Entry | What |
|---|---|
| CH-169 | offered: on Windows, configured commands run in Git for Windows' bash (beside `git`, never WSL's), `SPRY_SHELL` naming another or `cmd.exe`; serve builds a page's generated blocks whatever the separators and reads a CRLF checkout; the agent runner gets a plain working folder; the status line and pace take `\` paths. Adapt: commands written for cmd.exe are rewritten, or `SPRY_SHELL=cmd.exe` |

- **What the 56 were:** mostly the tests — files written in the locale's encoding, Windows paths put
  into shell commands, names Windows forbids (`*`, `x:y`); the tool's own were the shell, serve's
  path lookup and CRLF, and a `\\?\` working folder.
- **CI:** the Windows job no longer continues on error. `main` has no branch protection, so it blocks
  a merge by convention, not by GitHub.
- **Not verified:** Git Bash rewriting a test name that starts with `/` into a Windows path when
  falsify runs tests by name; warm on Windows stays off.

### 0.122.0, stack modules, as built

#127, shipped 2026-12-13, from `proposals/stack-modules.md` revision 3, with connect's
contribution #126.

| Entry | What |
|---|---|
| CH-170 | taken with the tool: a PR body over 60,000 bytes folds its falsify table — *For the reviewer* counts the rows the base branch misses too and names up to 50 others; from #126, as contributed, plus a heading with a trailing space |
| CH-171 | taken with the tool: core (`stack.py`, `joined.py`) and `stacks/{ts,py,go,rust,ruby}/stack.py`; `joined.py` joins the rows under today's names in module order, biome in `check_rules_last`; pnpm's worktree rules are the `ts` hooks `borrow` and `parallel_blocker`; the vitest driver is `stacks/ts/vitest-driver.mjs`, embedded as `TS_FILES`; profiles `ts.md`, `py.md` |
| CH-172 | offered: setup topic i reads each profile a project uses, one falsify runner per stack's test files; the deploy-exclusion row and the CI template's setup steps per stack |

- **Numbers moved:** the proposal's CH-167 and CH-168 went to 0.121.0's warm trials.
- **Proof that nothing changes:** `tests/fixtures/stack-tables.json`, tied to 0.121.1's compiled
  patterns in the first commit, then compared row by row (sets where order can't change an answer,
  sequences for `RAN_FILE`, `FAILING_FILE`, `GATE_RULES`, `NAME_FORMAT` and warm's extensions);
  `gate-rules.txt` with lines two rules both match; pace's sorting of 21 commands; the CLI snapshot
  unchanged. The review compared both builds side by side and found no difference.
- **Count:** code lines in core naming a tool, 66 before (39 in the driver), 0 after; `test_stack.py`
  fails when one comes back. The tool grew 196 lines.
- **Different from the proposal:** steps 2–6 landed as one commit; warm's `WARM_SPAWNS` and lcov
  reading stay core (language syntax and a generic format); a patch hunk in the embedded driver is
  still attributed to `stacks/ts/stack.py`.
- **Next:** affected tests (`proposals/affected-tests.md`, revision 3) as 0.123.0, reviewed first
  against this module layout; then 4a.

### 0.123.0, the affected tests' retry, as built

#128, shipped 2026-12-13, from `proposals/affected-tests.md` revision 4. A plan-item review against
0.122.0's modules came first (4 Blockers, 5 Shoulds); its Blockers on C deferred C.

| Entry | What |
|---|---|
| CH-173 | taken with the tool: `RAN_FILE` reads vitest's colour-stripped project badge; a line under a task runner's `@pkg:task: ` prefix gets the package's folder in front of its path (`TASK_LINE` in core, the `ts` hook `package_dirs`), in `picked`, `last.json` and the gate's last line |
| CH-174 | offered, opt-in `tests.retry_files` (`tests.retry_max`, 8): `rerun_plan` decides a red affected run provably finished; `run_test_files` reruns only the named files through their falsify runners; anything else takes `tests.retry`, and the gate says why; pace gains *Rescued by a retry* and two measures, reruns and their seconds |

- **What "provably finished" is:** no `incomplete` marker (each module's rows); every summary adds up
  to its total (the `ts` hook `summary_short`: vitest's `(T)`, jest's `X of Y total`), which catches
  a bail wherever it was set; with a task runner (`ts` hook `task_runs`), its totals account for
  every task and each failed task's summary counts the files it names; without one, the summaries'
  counts equal the files named; each name is one test file a falsify runner takes; and the `ts` hook
  `retry_blocker` finds no second pass or bail in the command, the root and package scripts it
  names, the strings of a file it runs, a failed package's script, its `-c` file, its configs and
  what they import, or `package.json`'s `jest.bail`. The py module declares no summary: pytest
  counts tests, not files. A rerun passes only if it ran every file it was given.
- **Review at close:** 1 Blocker (a bail left a summary short, read as finished — the `summary_short`
  check), 8 Shoulds, 5 Nits, all fixed with tests; `run_test_files` now judges `gate --failed` the same
  way, so a runner that matched nothing passes nothing there too.
- **Different from the proposal:** C, the choice by file, is not built. connect's CI runs no tests,
  so `merge-ready` never runs the gate and "the rest at every merge" would never run; connect's turbo
  `globalDependencies` reach every test without an import; turbo's cache on later gates was not
  counted. Before C: rerun the replay with those counted, and add merge enforcement while the trial
  is on. CH-173 and CH-174 share their commits, not one commit each.
- **For the pilots:** pulse-v2 turns A on only after dropping `&& pnpm test:statements` from
  `scripts/keep-first-run.ts` (to `tests.always`); until then the gate says why and keeps today's retry.
- **Next:** 4a, with #91's second half; C after its re-measure.

### Release 4a (0.124.0), gates, as built

#130, shipped 2026-12-14, once both pilots had run about 15 slices on 0.119.0 or later (connect 15,
pulse-v2 23). The baseline, `pace --compare` at each project's 0.119.0 commit, 15 and 20 slices a
side: full gates after a rebase 0.13 (connect) and 0.45 (pulse-v2) a slice, repeated on unchanged
code 0.13 and 0.15, quiet retries 0.13 and 0.30; lock waits 2h26 and 1h56 over all slices since
November, flagged on one slice each.

| Entry | What |
|---|---|
| CH-175 | offered: `checks.lock` defaults to `{"slots": "auto", "long": 15}`; `machine_slots` gives one slot for every 4 cores and every 8 GiB, the fewer, 1 to 4 (`GlobalMemoryStatusEx` on Windows, `sysconf` elsewhere); a `lock` block without `slots` sizes itself instead of taking 2; the template's `"lock": false` became the default |
| CH-176 | offered: `pull_main` before a full `gate` and `falsify run` — fetch (60 s), rebase onto `origin/<main>` when it changed a file the branch changes (no terminal, 120 s); a conflict (`--diff-filter=U`) is undone and stops the run, any other failure is undone and goes on, a dirty tree goes on unrebased; `gate --no-pull`, which merging.md step 1 now runs; the step log's `pulled` |
| CH-177 | offered: `.spry/gate/first.log`, the first red since the last full green on the branch; the gate's last line names it once a later run failed differently |
| CH-178 | taken with the tool: slots go in turn — `lock_slot` skips a slot an earlier waiter may take (`queue_ahead`, `may_take`; a file without it, an older spry's, counts as the first slot only; a waiter touches its file every poll and is passed over after 15 s untouched); `queue_place` gives a waiting run's place and start; a holder records its `slot`; `waited` is 0 at a first-try slot |
| CH-179 | taken with the tool: `lock_busy` in the `long_checks` hook — a `gate --fast` goes to the background when no slot it may take is free and unwanted by a run ahead; a fast gate never timed green may take only the first slot (#91, closed) |
| CH-180 | taken with the tool: the upkeep line says when the whole suite last ran, in calendar days |

- **Not built:** the yield between steps (#129). A run cannot be paused mid-step — it still holds its
  database, ports and processes — and between steps the pilots' `long: 15` already keeps the second
  slot for short runs; lock waits were under 1% of both projects' time. #101's lock per control,
  deferred to 4a, falls with it. Built if *how long short runs waited behind long ones* rises.
- **Already there, so not built:** mend lint (CH-131, 0.112.0); refusing a rerun on the same
  fingerprint and the same red (0.x). Where the 0.13–0.15 repeated gates on unchanged code come
  from was not traced in this release; nothing in 4a changes them.
- **Review at close:** 6 Shoulds and 2 Nits, all fixed with tests — the gate standing in for CI rebasing the PR's head (now `--no-pull`); a stopped waiter
  stalling the queue (the heartbeat); a waiter of another version or config leaving a slot idle
  (`may_take`); the hook wrong both ways; `first.log` outliving its branch; every failed rebase read
  as a conflict; an estimate lost to a run file with no slot; "today" meaning 24 hours.
- **CI found two more:** the rebase needs a git identity (CI has none, so the test gives one; a
  machine without one gets "not rebased" and goes on), and `machine_slots(8, None)` read the
  runner's memory instead of none.
- **Different from the plan:** the CHs share two commits (CH-180 alone, CH-175 to CH-179 together),
  not one each. A second timed lock test runs alone after the pool.
- **To measure on the pilots:** gates after a rebase (0.13, 0.45), `pulled` gates, lock waits and
  place in line, now that waiting runs say it.
- **Next:** 4b, CI and config; affected tests' C after its re-measure.

### 0.125.0, when a backlog row was added, as built

#132, shipped 2026-12-14, standalone after 4a. It was §11 of `proposals/pick-up-estimate.md`,
missed when #112 shipped as CH-161: the time range went in, the dates did not.

| Entry | What |
|---|---|
| CH-181 | taken with the tool: an *Added* column on every table of `serve`'s backlog — the first commit adding the row's file, the earliest add per ID so a renamed folder keeps its date, author dates since a rebase rewrites commit times; "not committed" for an item not yet in git, "—" with no readable history or in a shallow clone. *Stage* on *In progress* rows says "· since <time>": the first commit of the run at that stage on the slice's branch, or the fork's time if earlier. Kept in `.spry/view/added.json`, so a later read walks only `<kept>..HEAD`, and read ahead in the background when `serve` starts. Only `serve` shows them: `backlog`, `view`, `status` and the committed block are unchanged |

- **Cost:** the first walk took 10–15 s on pulse-v2 (5,900 commits) under heavy load; from the kept
  file, 0.03 s.
- **On the real plans:** every live item in connect and pulse-v2 got a date; pulse-v2's two slices
  in progress showed stage times matching their branches.
- **Review at close:** all fixed with tests — the CH line wrapped so the version check missed it;
  the fork's time overwriting an earlier one after a rebase; a branch switch or rebase forcing the
  full walk again; items from the root commit read as "not committed" under `log.showRoot=false`;
  a shallow clone giving wrong dates.
- **What it changed in how releases are checked:** every section of a proposal is checked off
  against what was built before the release is called shipped.
- **Next:** unchanged — 4b, CI and config.

### Release 4b (0.126.0), CI and config, as built

#135, shipped 2026-12-15. No slice wait: its measures (CI minutes, floors caught) are read from GitHub
Actions history and from the guard run over slices already merged.

| Entry | What |
|---|---|
| CH-182 | offered: `ci.mode` light, off or full (absent reads as full); `templates/ci-light.yml` runs `check --base` on a pull request and `index` and `issues --sync` on a push, one job, no install. Under light or off `merge-ready` takes the gate on the PR's head as the proof — no `!`, no `--ci-local` — and `merge-finish` refuses unless the head has a green gate (its `spry/gate` status or this clone's stamp); the trailer reads `CI: ci.mode <mode>; gate green locally at <sha>`; the upkeep line says the whole suite is due after 7 days |
| CH-183 | offered: the floor guard in `check --base` and `merge-ready` — a blanket suppression, a coverage or mutation ignore, a test file deleted (unless its code went too) or left with no assertion, a threshold lowered in a checker's config (matched across config files), a new or changed patch. Let through: an `allow: <file> <what>` line under the step, migrations, `chore(spry): update` branches except a patch, tidy slices; documents and generated files unread. *Floor guard* in `pace` |
| CH-184 | offered: `hooks` as one list of the hooks that are on; the object still reads, and `check` warns with the list to write |
| CH-185 | taken with the tool: the `spry/gate` commit status, posted by a full gate on a clean, pushed commit and by `publish ready`; `merge-ready` reads it; never counted as a CI check; `SPRY_GATE_STATUS=off` |
| CH-186 | taken with the tool: light reads the diff — a new dependency, a dropped column, a contract file, a public declaration removed or changed |
| CH-187 | taken with the tool: `spry config --explain [KEY] [--all]` |
| CH-188 | taken with the tool: a migration number taken twice is refused by `check --base`, only for pairs the branch brings; Laravel dates and `.up`/`.down` pairs handled |

- **Different from the plan — the floor guard is narrower.** The plan refused every suppression. Run
  over the pilots' slices merged since 2026-11-15, that would have stopped 94 of 238 in connect and
  102 of 405 in pulse-v2, nearly all `oxlint-disable-next-line <rule> -- <reason>`. A line-scoped
  exception that names its rule is the linter's own record, so it passes; the narrow rule stopped 1
  (a new patch) and 2 (deleted test files, one a tidy split CI lets through).
- **Not built:** `merge-finish` gating the rebased main branch under light — it says to run
  `/spry:test-all`; `merge-check` reading the status — `merge-ready` does. The migration check runs
  only with `--base`, so a pair already on main is never refused.
- **Review at close:** 9 findings and 2 Nits, all fixed with tests. The worst would have refused a
  renamed file's suppression. Others: `spry/gate` counted as a CI check, `merge-finish` under light
  merging with no gate, a subfolder project's paths, Laravel dates misread, an old plugin crashing on
  the hooks list (now in CH-184's Migrate: every teammate's plugin at 0.126.0 first).
- **To measure on the pilots:** CI minutes after `ci.mode: light`, from GitHub Actions; floors the
  guard catches, from *Floor guard*.

### Release 5a (0.127.0), review, as built

#136, shipped 2026-12-15, the same day as 4b; the pilots can take 4a, 4b and 5a in one update. No
slice wait: review spend and Blockers found have been in `pace` since 2a, so slices before the update
are the baseline. Judge it after about 15 slices a project.

| Entry | What |
|---|---|
| CH-189 | offered: `### Choices taken` in the plugin's slice template, after `### Conflict check`; `merge-ready` lists each choice before its ask, wrapped lines joined, a bare or bulleted "None." listing nothing; a review's *fix, then merge* answer covers them only when its report named them |
| CH-190 | offered: the design review always runs, under `slice-open` as under `slice-plan`, never for a light slice; `slices.design_review` retired (`check` warns until removed); `merge-check` warns on a slice that is not light with none |
| CH-191 | offered: inline comments only for Blockers and Shoulds; Nits in one `<details>` list in the review's body, never asked about; `review-check` refuses an inline Nit (`Nit:`, `**Nit**`, `[nit]`, `Nits:`, `Nitpick:`); the count line `<n> Blocker, <n> Should — <n> fixed · <n> Nit`, where a Nit left is never a rejection; old lines and stored summaries read as before |
| CH-192 | offered: one reviewer for a slice of up to `slices.steps.one_reviewer` steps (3); `step --ranges` prints a *one reviewer reads the whole diff* line, each step's commit for a fix's `--fixup`, and any step not committed yet; `pace`'s review-agent flag allows one agent a step only above the number |
| CH-193 | offered: one fix wave — the accepted findings fixed once, one re-review of the fixes' diff by a new agent, no second round; what stands goes to the merge ask or a follow-up; a finding outside the slice's criteria is a follow-up at once; the re-review's count line counts only what the fixes broke; the `spry:reviewer` agent knows the re-review as a kind |
| CH-194 | taken with the tool: the `pace` skill at 64 lines from 95; *Flags, counted* says what each flag reads as — note, finding, or **finding: not being read** |

- **Choices made while building:** N = 3, from the pilots' closed slices — 3 steps or fewer is 75% of
  connect's slices built in steps and 78% of pulse-v2's; the rule would have started 328 and 482
  fewer agents over them. Nits counted apart, because 2,692 of the two projects' 4,351 close-review
  findings were Nits and counting them in `fixed` made every unfixed one a rejection.
- **The skill table's other 5a lines** (`review` 21 → 18, `merge` 19 → 16) were not cut: the review
  skill changed one bullet, and the merge skill reaches the choices through `merging.md`.
- **Review at close:** 6 Shoulds and 8 Nits, all fixed, with tests where code changed — the choices
  skipped on answer *fix, then merge*; the re-review's count line counting findings twice; the
  review-agent flag still allowing one agent a step for 2–3 steps; the re-review missing from the
  reviewer agent; stale wording on design review and reviewers in DESIGN.md and the site; four
  judgment rules the trimmed `pace` skill had dropped.
- **Next:** 5b, proof, and 5c, written once; affected tests' C after its
  re-measure.

### Release 5b (0.128.0 and 0.129.0), proof, as built

Two releases on 2026-12-15: #138 (0.128.0) and #139 (0.129.0), split so each could be reviewed
whole. No slice wait. Its measures (falsify hours, survivors turned into tests, falsify seconds a
control, tests lost) are in `pace` today; judge it after about 15 slices a project. The pilots take
nothing in config for 0.129.0. For 0.128.0 they list their ratchets: connect
`"checks": {"baselines": [".jscpd-baseline.json"]}`, pulse-v2 `[".jscpd-baseline.json",
"scripts/unused-baseline.json"]`.

| Entry | What |
|---|---|
| CH-195 | offered: pin before change — the bug template's `## What must keep working`, `K-1` to `K-3`, each pinned by a test named `B-<n>/K-<k>` before the fix; `merge-check` warns on a line no test names; *Close* step 3 counts them as it counts criteria; the design review's fifth check asks where each new guard lives and which test reaches it |
| CH-196 | offered: `checks.baselines` — the floor guard refuses a branch whose count of entries in a tool's own ratchet file rose (JSON keys, list elements — a record whole — and numbers in an all-number object; a text file by line); a renamed baseline read at its old path; a new one passes; `allow: <file> <what>` lets one through |
| CH-197 | offered: falsify by coverage on every slice — with `falsify.coverage`, `suggest` runs the tests that could notice once, with coverage, at HEAD; a guard on a line lcov records with no hit is `unreached`, recorded `survived — no test reaches it` unrun, and `merge-check` blocks it until a test or a reason; a coverage run that fails marks nothing |
| CH-198 | offered: the Falsify table in `SL-<n>.falsify.md` beside the slice, which keeps one line counting it; a slice whose own table has rows keeps it; every reader goes through `falsify_text`; the PR body shows the table; `check` asks no front matter of a sidecar, counts no budget on its rows, and reports one with no slice beside it |
| CH-199 | offered: `survived at <ref> too` controls listed in `spry/baseline.json` (`survivors`, keyed as a control, one a line), never drafted again except by test-review's `--whole`; `merge-check` passes a listed row; a listed guard caught later, or whose line is gone, leaves the list; *Test review* offers each a test |

- **Changed from the plan:**
  - **No single baseline file for ratchets** (the user's choice, 2026-12-15). Both pilots already
    hold their ceilings in their tools' own files (jscpd's fingerprints, pulse-v2's unused list),
    each failing on anything new. What was missing was a guard on the file itself, and
    `checks.baselines` adds it; nothing migrates. `spry/baseline.json` holds only what spry
    measures: survivors on main.
  - **Counts, not keys:** jscpd keys a clone by a hash of its code, so a moved clone gets a new key.
    Keys would have refused 32 of connect's 37 changes to its clone baseline since 2026-11-15.
    Counts refuse three: connect SL-797 and SL-802, pulse-v2 SL-1160.
  - **Noise by glob was already built** (`falsify.exclude`, set in both pilots). 5b added only the
    survivors on main.
  - **Numbers:** the table move became CH-198 and the survivors list CH-199, so the commits could
    follow the changelog; the survivors test reads the sidecar.
- **Review at close:**
  - 0.128.0: 6 Shoulds and 7 Nits, all fixed with tests. The worst: lcov names only the line a
    statement starts on, so a wrapped condition's second line read as unreached however well
    tested; now only a line recorded with no hit is. Also: a failed coverage run still marked
    guards; a tool-written `no test reaches it` passed the merge as a warning; the fifth design
    check and the ratchet were missing from the site.
  - 0.129.0: 2 Blockers, 4 Shoulds and 4 Nits, all fixed with tests. The Blockers: `check` failed on
    every sidecar (no front matter), which would have stopped every slice at `publish ready`; and
    the sidecar's rows counted against the slice budget. Also: a hand-typed `survived at … too`
    passed the merge; a listed guard could never leave the list.
- **Next:** 5c, written once (the rest of the slice template's sections for new slices); affected
  tests' C after its re-measure.

### Release 5c (0.130.0 and 0.131.0), written once, as built

Two releases on 2026-12-15: #141 (0.130.0) and #142 (0.131.0), split so each could be reviewed
whole. No slice wait. Its measures — document lines per 100 code lines, test lines per source line,
knowledge lines read, and now patterns cited — are in `pace`; judge it after about 15 slices a
project. What the pilots set when they take it:
- **0.130.0:** `slices.steps.max_lines` to about 1,400 (connect, now 2,500) and 900 (pulse-v2, now
  1,500), so the same share of slices is over the cap once tests are left out; and
  `spry/knowledge/conventions/shared-code.md`, a line a package.
- **0.131.0:** nothing in config. pulse-v2 gives `applies_to` to the 34 of its 43 convention pages
  that lack it; until then `brief` lists them on every slice. connect has it on all 144.

| Entry | What |
|---|---|
| CH-200 | offered: the lean work order — the template drops `### Covers`, `### Tests` and `### Follow-ups`; a step's bullet is a file's contract (names and shapes it adds, the code it builds on), a test file a file of its step with its criterion, layer and what it joins; the five test kinds move into slicing.md's *Test kinds*, which `brief` includes for a plan when present; the design review's sixth check searches each name the plan would define and the test kinds, a Should; follow-ups go under *What changed*; closed and planned slices keep their shape |
| CH-201 | offered: `init` and `adopt` ask where each package keeps its shared code, written to `conventions/shared-code.md` |
| CH-202 | offered: the size caps (`slices.steps.max_lines`, `step_lines`, `light.max_lines`) leave out `tests.match` files, and each size says so; `pace` dates its light/full split at the update, a table each side, and reads a test-only slice as no code |
| CH-203 | offered: `tests.file_seconds` — `merge-check` warns on a test file the branch touched that ran past it (JUnit `file`, a path in `classname`, or pytest's dotted module); `tests --hold` holds the files already over it in `spry/baseline.json` (`slow_tests`), each warning again only a fifth past its held time |
| CH-204 | offered: patterns — `spry/knowledge/patterns/P-<n>-<slug>.md`, minted like a decision (`ids.pattern`, `P`; `PAT` when a project already uses `P`), at most 15 lines with an `exemplar`; a step cites the `P-n` it follows; `check` refuses a cited pattern that does not exist in a slice not yet closed (a number past the newest pattern's, or a code span holding more than the ID, is not a citation), an exemplar that is gone, and two types sharing a prefix; `pace` counts patterns cited and names the ones none cites; the merge ask may offer one on its own line |
| CH-205 | offered: `new test-map --title <package folder>` — `conventions/test-maps/<package>.md`, a row a layer: what it proves, its fixture, an example file; `applies_to` set to the package |
| CH-206 | offered: `brief --as slice-plan / slice-open / slice-build` lists the convention pages, patterns and test maps whose `applies_to` matches the slice's files (before its steps: its parent's other slices' and `related` items' files) and every page naming none; `brief --guides` prints that list alone; *Plan* step 3 runs it once the steps name files; `check` warns on a page with no `applies_to` and a glob matching no tracked file (quoted globs and `{a,b}` read) |

- **Changed from the plan:**
  - **The light limit stays 300 lines** although code-only counting lets more slices be light
    (connect 190 of 348 merged slices instead of 131; pulse-v2 283 of 398 instead of 214). CH-202's
    *Adapt* says to lower it if that is too many; the user has not decided a new default.
  - **No migration checks each glob:** `check` warns on a glob that matches no tracked file, every
    run, in place of a one-off migration. Run over the pilots it found pulse-v2's quoted globs,
    which matched nothing until quotes were read.
  - **No migration writes the shared-code line:** CH-201's *Migrate* asks each project to write it
    with `/spry:record`, from what exists.
  - **Pace lists uncited patterns, not uncited conventions.** A convention is read by its files,
    not cited, so "never cited" means nothing for one.
  - **`brief --guides`** was added at review: the first slice of a story has no sibling files, so
    its first brief lists only pages with no `applies_to`.
- **Found by running the new checks over the pilots before shipping:** connect's "ECDSA P-256" read
  as a citation of a missing pattern (6 errors), and pulse-v2's quoted globs. Both fixed; after the
  fixes connect has no new errors or warnings, pulse-v2 34 warnings (pages with no `applies_to`).
- **Review at close:**
  - 0.130.0: 1 Blocker, 8 Shoulds and 11 Nits, all fixed. The Blocker: `brief` failed for a project
    whose slicing.md has no *Test kinds*. Four Shoulds were rules lost while shortening slicing.md
    to its 400 lines, all put back.
  - 0.131.0: 1 Blocker, 8 Shoulds and 9 Nits; the Blocker, every Should and the Nits that held are
    fixed with tests. The Blocker: the new default `P` would have dropped the plan folders of a
    project already using `P` for another type. Also: a removed pattern would have failed `check` on
    closed slices for good; two packages could share a test map file; `{ts,tsx}` globs never
    matched; the glob check now looks only under each glob's literal prefix (under a second on
    connect).
- **Next:** 5q, the quick shape (proposals/quick-start.md); affected tests' C after its re-measure.

### Release 5q (0.132.0), quick: shape, as built

One release on 2026-12-15, #144. No slice wait, and nothing for the pilots to set: `/spry:new` is
for a new project. Its measures (time from idea to an approved spec, asks in the interview, findings
in the one spec review) are in each shaped project's spec commit, as the trailer `Shaped: <minutes>
min, <asks> asks, <findings> review findings, <applied> applied`; stories reshaped when sliced are
read later from the story files' history. Judge it on the first apps shaped with it.

| Entry | What |
|---|---|
| CH-207 | offered: `/spry:new "<idea>"`, the skill `new` and `process/quick.md` (61 lines) — set up as `init` §0 does, asking only for the stack (`ci.mode: off`, `mint: local`, no epics); one interview: the idea, one milestone `v1`, features with rules, a convention page a module boundary, stories with `blocked_by`, `areas` and `critical`, out of scope; one conflict check, one review by one agent and one approval over the whole spec, which takes every item `ready`; `spry/README.md` written last, before the commit, so a stopped run resumes; then a GitHub remote offered and what `init` would have asked listed with its defaults. `check` refuses an `areas` name that is no convention page or folder while the story is not done, and a `critical` criterion the story lacks or has struck through; a dropped story is not checked |
| CH-208 | offered: `setup.md` and `updating.md` write `spry.py --root . patch apply`; they wrote `patch apply --root .`, which the tool refuses |

- **Changed from the plan:**
  - **No `needs:` key.** A story's dependencies are its `blocked_by`, which already means "needs
    another item first", is checked for circles and dropped targets, and is read by slicing, merge
    and serve. 8q's build order and the parallel stage read `blocked_by`.
  - **`areas` names convention pages by file name** (or a convention folder, once a page is split),
    so convention pages take no new key. The template was already one page an area.
  - **Conventions come before stories** in the interview: a story's `areas` names pages that must
    exist, and the stop hook runs `check` at the end of every turn.
  - **Security and performance are written as "none yet"** and the glossary from its template, since
    `always_check` and the project README name them.
- **Counts:** skills 33 → 34, process lines 1,984 → about 2,045. Principle 6's targets (27 skills,
  under 1,900 lines) are met by 8b's add-ons and 8q, which names what it removes.
- **Checked before shipping:** a shaping run by hand in an empty repository (vendor, no epics, a
  feature, stories, a convention page, `check`, `index`); both pilots' `check` gives the same counts
  as main's tool (connect 182, pulse-v2 561); neither uses the new keys.
- **Review at close:** 0 Blockers, 7 Shoulds and 12 Nits; every Should and most Nits fixed, with
  tests where code changed. The worst: `spry/README.md` was written before the approval, so a run
  stopped at the ask could not resume; stories named convention pages before they were written; the
  definition of `critical` differed between quick.md and DESIGN.md. It also found CH-208.
- **Next:** the measure against plain Claude Code (row M, due once 5c is in); 6, claims and backlog;
  8q, the quick build, after 8b; affected tests' C after its re-measure.

## 7. What the fresh review changed

A new agent that did not write this document reviewed it on 2026-12-07. It checked the figures
against pace, the slice files and git, and tested the claim lock on a bare repository. Each finding
it made was checked again before being taken.

- **The claim:** a second push of the same commit with an empty lease succeeds. The claim now makes a
  unique commit.
- **`mint: local`** stays: it is the default and the mode for protected or offline main branches.
- **Falsify:** coverage now reports unreached guards instead of dropping them. Value is an upper
  bound until outcomes are recorded, so outcomes come first.
- **Multi-task and cross-story slices** broke "one parent per item". They were an open question,
  settled 2026-12-07 as `absorbs:`.
- **The size cap:** bugs per line fall with size in connect and rise in pulse-v2; with 32 bugs, size
  is not shown to cause them. It is a measured default, not a hard cap.
- **Lanes:** not a new concept. They already exist as `rigor: 0` and `light.never`, and catch-up's
  light lane merges without asking, which v2 keeps out (reversed as an option by 0.137.0's
  `merge.ask: "full"`, narrowed).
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
- **The path:** outcomes first; the spike early; a migration release (dropped 2026-12-09: closed
  work is never reshaped); the site every release.
- **Corrected figures:**
  - pulse-v2 falsify controls: 4,604;
  - pulse-v2 design-review Blocker rate: 17%;
  - typed skill counts were doubled in the logs, now halved;
  - time shares overlap;
  - affected tests are connect's second red.
- **Not taken:** `merging.md:30-31` was listed as a contradiction; it is the by-hand path for PRs no
  slice names. Dropped.

### 0.133.0, a test merge proved by `tidy-merge`, as built

Contribution #146 from pulse-v2, between releases, on 2026-12-15, #147. Not a release of the plan; it
lands in 5b's ground (proof) and lightens test review (§28). pulse-v2's SL-1312 merged 18 tests into 8:
falsify drafted 436 controls, held the lock about 20 hours and lost two runs, where the equivalence
check by hand took 15 minutes (1,937 lines, 832 branches, 439 functions on both sides; 34 of 43
assertions word for word).

| Entry | What |
|---|---|
| CH-209 | offered: `spry.py tidy-merge SL-<n>` — the old changed and removed tests run where the branch began, the new ones now, each by name with falsify's coverage commands; every source file's lines, branches and functions the old ran, the new must; each old assertion, its whole statement, matched to one new one word for word in order or listed to read, with each table test changed, each shared helper changed and each old test asserting only through a helper; a file whose tests were only deleted runs whole now, `--also` adds files on both sides; against `origin/<main>` by default; refuses a branch that changes source. Writes `### Equivalence` with fingerprints of the tests and of its own lines; `merge-check` accepts it once nothing is lost and every item ticked; falsify stays accepted. testing.md's *Test review* drops falsify's estimate and cap for merges; tidying.md's `tests` row names it |

- **Changed from the issue:**
  - **No `tidy.coverage` key:** falsify's coverage commands already run named tests with coverage.
  - **Lines, branches and functions all compared,** read from lcov (`DA`, `BRDA`, `FNDA` or lcov 2's
    `FNA`). Coverage with no branch or function records says so, and the rest decide.
  - **Assertions by each stack's `assertions` rows,** not a Vitest-only parser: Python's `assert`
    and Go's `t.Error` work too.
- **Review at close:** 2 Blockers, 6 Shoulds, 11 Nits; both Blockers, every Should and most Nits fixed,
  with tests. The Blockers: an assertion's values on its later lines were never compared, and one
  kept assertion could stand for several dropped ones — either let a merge that dropped a check pass
  with nothing to read. Left: functions keyed by name, rough table row counts, pnpm junctions on
  Windows in the scratch tree.
- **Not yet run on a real merge:** SL-1312 again with the tool needs a pulse-v2 worktree and its
  database; until then the figures above are the issue's, by hand.
- **For the pilots:** nothing to set. pulse-v2 replaces its own equivalence check in its testing.md
  with the plugin's *Test review*.

### 6, part one (0.134.0): claims and the daily index, as built

Merged on 2026-12-17, #149. Release 6 shipped in two parts: this one, then the backlog (`order:`,
`absorbs:`, questions to the linked issue) as 0.135.0. Its falsify part is now a release of its own,
6f.

| Entry | What |
|---|---|
| CH-210 | offered: under `mint: main`, or `claims.branch` with `mint: local`, `claim` pushes the slice's branch with one commit of its own (`branch:`, `planned_by:`, `owner:`, a `Claim:` trailer) under `--force-with-lease=refs/heads/<b>:`, so it lands only while the branch does not exist, and nothing is written to main. `release` deletes a branch that holds only claim commits and refuses one with work, or one it cannot read. A claim with no work order, idle past `claims.stale_after` (72 h), is marked stale in `backlog` and `serve`, never in BACKLOG.md; `claim --take-stale` takes it. `claim --migrate` moves old claims off main. Every reader of "held" counts a branch named for the slice |
| CH-211 | offered: the templates run `spry index` and `issues --sync` once a day and on a manual run, on the main branch alone; `issues --sync` stays on push too. With `ci.index: daily` merge-finish leaves the tables to CI; unset (`merge`) or under `ci.mode: off` it refreshes them as before |

- **Settled before building:** `claims.stale_after` 72 hours, so a slice outlasts a weekend; the
  daily index under `ci.mode: full` as under light; `order:` a number an item, with `spry order` to
  renumber (built in 0.135.0).
- **Changed from the plan:**
  - **Stale only before the work order.** Once a work order is published the builder pushes at
    close, so an idle branch is not a dropped one; taking a build stays `take --force`.
  - **`ci.index` defaults to `merge`,** and only the template writes `daily`: a project with no
    daily job (connect today) keeps fresh tables after updating.
  - **What counts as a claim commit:** the `Claim:` trailer and a change to the slice file alone.
- **Checked:**
  - the claim race between two clones on a bare remote;
  - `check` over both pilots, read-only, against main's tool: the same result. In progress: connect 2,
    pulse-v2 5, none stale; neither has an old claim on main, so `claim --migrate` does nothing today;
  - the suite (697 tests), CI on Linux and Windows.
- **Review at close:** 2 Blockers, 4 Shoulds, several Nits, all fixed with tests. The Blockers, both in
  `release`: a failed fetch could let it delete a branch with work on it, and `release` right after
  `claim` (slicing's "not opened after all") read the claim from the tree, deleted the branch and
  failed.
- **For the pilots:** pulse-v2 moves its index job from push to a daily schedule, keeping its bypass
  push, then sets `ci.index: daily`. connect needs nothing until it adds a daily job.

### 6, part two (0.135.0): the backlog, as built

Merged on 2026-12-17, #151. This completes release 6. Its falsify part is release 6f in the table,
built once connect has about 15 slices on 0.133.0 and `pace --compare` has been read on both pilots;
other proposals may ship before it.

| Entry | What |
|---|---|
| CH-212 | offered: `order: <n>` on any plan item, 1 first. Within each backlog table's grouping (*In progress* by stage; what can be sliced now before what waits), rows go by the nearest `order:` on the item or above it, then plan order. `spry order S-3 T-9 B-2` gives those 1, 2, 3 and renumbers the other ordered items after them, ties kept — one commit on the main branch under `mint: main`, in the tree under `mint: local`; alone, it lists the order. `check` refuses a non-positive-integer order; `serve` shows it |
| CH-213 | offered: `absorbs: [B-7, T-9]` on a task. An absorbed item keeps its folder and parent, is done when the task is, is listed under the task in the backlog, and its blockers' labels, *Unblocks*, issue stage and merge-finish's freed items follow the task. `check` refuses absorbs on a non-task, naming anything but tasks and bugs, an item absorbed twice, one with slices, one that absorbs in turn, and a task blocked by what it absorbs. A task that is a draft, dropped or under one absorbs nothing |
| CH-214 | offered: slicing.md's *When to stop and ask* — a question for an owner not at the session goes on the item's linked issue, mentioning its author and copying nothing private; the answer goes in `### Choices taken`. With no linked issue, nothing changes |

- **Settled before building:** `order:` a number an item, with `spry order` to renumber (not one
  ranked list a milestone).
- **Changed from the plan:**
  - **`order:` ranks within each table's grouping,** not across it: finishing what is in progress, and
    slicing what can be sliced now, still come first.
  - **Chains of `absorbs:` are refused:** one task holds everything it absorbs, so the done date, the
    backlog note and the issue stage read one task.
  - **The question's answer goes in `### Choices taken`:** the lean work order (5c) has no
    `### Questions` section.
- **Checked:**
  - `check` and `backlog` over both pilots, read-only, against their own tools: the same output.
    Neither uses `order:` or `absorbs:` yet;
  - the suite (709 tests), CI on Linux and Windows.
- **Review at close:** 1 Blocker, 5 Shoulds, 3 Nits, all fixed with tests. The Blocker: a chain of
  absorbs (T-2 absorbs T-1, which absorbs B-1) crashed the done page, which `index` and `serve` render.
- **For the pilots:** nothing to set. connect keeps `catch-up-sort.md` (environment, lane, buckets)
  and may give its first items an `order:` with one `spry order …`. pulse-v2 keeps or replaces its own
  question routing (its slicing.md step 6) with CH-214's.

### Sized slices, part one (0.136.0): estimates and the break-even, as built

Merged on 2026-12-17, #153. Entries A and B of `proposals/sized-slices.md` (approved 2026-12-17),
which retires connect's and pulse-v2's `catch-up.md` into spry once C and D follow as 0.137.0. Not a
row of the release table: a proposal shipped between 6 and 6f.

| Entry | What |
|---|---|
| CH-215 | offered: *Split* proposes each step's files with a rough size, and a ripple line for anything removed or renamed (its references and the tests that name it). `estimate_lines:` in the slice's front matter records the steps' sum, uncorrected; `check` refuses a non-whole number and the key on anything but a slice; `check --base` refuses a branch that changes it on a slice past `planned`, an empty one given a value included. `brief <story\|task\|bug>` prints the caps and the median of code built ÷ `estimate_lines` (middle half beside it) over the last 30 closed slices with an estimate of 100 or more — from the squash commits on `origin/<main>` and the committed slice files; under 10, no multiplier. The slicer packs by the estimate times it |
| CH-216 | taken with the tool: `pace --summary`'s *By size* gains the break-even — a Theil–Sen line of active time, the person's left out, against source lines, over the 60 days before the newest slice (the newest 200); its middle half from 200 seeded resamples; under 80 slices, a flat slope, one size or no fixed cost, it says so. Bugs filed later a 100 lines below and above it, once 20 slices merged 14 days ago or more sit on each side |

- **Changed from the proposal:**
  - **`slicing.md` stays at 400 lines:** A's +4 were paid by reflowing *Split* step 4 and the squash
    paragraph and by the proposal's cuts; the rise to 402 is left for C.
  - **The correction reads `origin/<main>`**, and only this project's folder, so every clone and a
    second project in the same repository read the same commits.
  - **Setting an empty estimate on the build branch is refused too,** not only changing one: a value
    written once the code is visible would teach the correction nothing.
- **Checked:**
  - the break-even on both pilots' kept pace records, read-only: pulse-v2 about 500 code lines
    (middle half 480–560) under a cap of 900; connect about 1,360 (1,240–1,580) under 1,400. The
    proposal's 1,190 for connect was over every slice with code since 25 November; the newest 200
    move it up;
  - `check` over both pilots, against their own tools: the same output;
  - the suite (715 tests; three falsify lock-timing tests fail locally under a load average near
    150, as on `main`), CI on Linux and Windows.
- **Review at close:** no Blocker, 2 Shoulds, 9 Nits. The Shoulds, both fixed with tests: the new
  test classes sat after `unittest.main()` and never ran when their file ran alone; an estimate first
  written on a build branch passed the set-once check. Seven Nits taken.
- **Measures** (read a month after both pilots take it, §8 of the proposal): the estimate's miss,
  once 10 slices record one; slices over the cap, before and after; time a 100 code lines, the
  person's left out; bugs a 100 lines either side of the break-even.
- **For the pilots:** nothing to set. Slices sliced from now record `estimate_lines`; the
  multiplier appears after 10 of them close. pulse-v2's interim "fewest PRs within the cap" line
  (b31216221) can go once it takes this.
- **Next:** 0.137.0, C (`merge.ask: "full"`, which reverses §3's "catch-up's light lane merges
  without asking, which v2 keeps out" as an option) and D (the daily list); then each pilot deletes
  its `catch-up.md`.

### Sized slices, part two (0.137.0): `merge.ask` and the daily list, as built

Merged on 2026-12-17, #155. Entries C and D of `proposals/sized-slices.md`; with part one (0.136.0)
the proposal is shipped, and connect and pulse-v2 can delete `catch-up.md` (§7 of the proposal).

| Entry | What |
|---|---|
| CH-217 | offered: `merge.ask` — `always` (the default) or `full`. Under `full` a slice is covered when `light()` fits, it deletes or renames no file, its close review found no Blocker and nothing turned down or left standing, every `- Recommended a · choices taken: all easy to undo` (or `none`, with none listed) line says `a`, `merge-ready` has no `!`, the approval is there on a team, this tree is at the PR's head and clean, the main branch gained no code since the fork, and no earlier unasked merge's `!` is unread. `merge-ready` prints `✓ covered by merge.ask full — no ask`; `merge-finish --unasked` fetches, checks again, refuses what lost its cover, and adds `Merged-by: merge.ask full`. Anything it prints after the merge is recorded before step 8 runs; it stops the next unasked merge and shows in every ask until read. `spry run` never merges |
| CH-218 | offered: `status --daily` — since the person's mark, merges asked or not, choices taken alone (a veto is a bug titled `Veto: …`), unread `!` lines first, PRs waiting with their `!` lines. Stores no yes. Reading marks nothing: `--seen`, on the person's word, moves the mark. The session-start hook offers one line a day, never under `SPRY_RUN` |

- **Changed from the proposal:**
  - **`slicing.md`'s budget is 403, not 402:** the close review's `Recommended` line and the rule
    that takes *a* unasked needed two lines, the ask's exception one; no line could be folded.
  - **Reading the list marks nothing; `--seen` does.** The proposal moved the mark when the list
    printed; the review showed an agent told to run it would clear the guard the person owns.
  - **Coverage is read on the PR's head as GitHub has it,** and the close summary carries the
    reviewer's recommendation as a line the tool reads — the proposal left where it lives open.
  - **Pace does not yet count `Merged-by`:** the daily list and `git log --grep` do; §8's count
    of unasked merges and their bugs comes with the measures' read.
- **Checked:** the suite (726 tests; one falsify lock-timing test fails locally under load), CI on
  Linux and Windows; a merge in the mark's own second, caught by CI on Linux, fixed.
- **Review at close:** 2 Blockers, 4 Shoulds, 5 Nits, all fixed with tests. The Blockers, both
  reproduced: coverage read this tree while GitHub merged the PR's head, so a push from elsewhere
  merged unasked; a failure after an unasked merge was never recorded, so the next went ahead.
- **For the pilots,** in one `chore(process)` change each when they take 0.137.0:
  - set `"merge": {"ask": "full"}` to keep a light lane; it is narrower than catch-up's — slices
    up to `slices.light.max_lines`, not "who approves, not how big";
  - give risky work `rigor: 1` at *Split* (security, sessions, money, a `Must not`, a live
    third-party run), one line in their `slicing.md` *Light*;
  - delete `catch-up.md`, its pointers, the slice template's `### Lane`, and pulse-v2's interim lines
    from b31216221; keep locally what §7 of the proposal lists (full-suite schedule, spot-checks,
    session split, connect's Meta sittings and `code=true` rule, pulse-v2's §9).
- **Measures** (a month after both take it, the proposal's §8): unasked merges and the bugs filed
  against them beside asked light slices; vetoes (bugs titled `Veto:`).
- **Next:** release 6f, once connect has about 15 slices on 0.133.0 and `pace --compare` is read.

### Test load (0.138.0): the load share, the driver isolates, root imports in tests, as built

Merged on 2026-12-17, #157. `proposals/test-load.md` (revision 2.1), all three entries, from
pulse-v2's T-391 and connect's T-302: their tests spend most of their time loading code through
package roots, which `tests.file_seconds` (CH-203) never sees.

| Entry | What |
|---|---|
| CH-219 | offered: the load share. A stack field `load_split` reads a runner's summary into seconds loading and testing by package; the ts stack reads vitest 3 (`collect`), 4 (summed seconds) and 5 (shares) alike as the run's wall time split by share, skips a task turbo replayed, reads turbo's and pnpm `-r`'s prefixes. The gate's affected and related steps (first run), every cold falsify run and `tests --record … --log part=file` record it. `merge-check` warns on a package in the slice's last gate over `tests.load_ratio` (2; 0 off) × its testing and over `tests.load_seconds` (20), naming the import-durations command; `tests --hold` holds those over in `spry/baseline.json` `load_share`, a package the run did not reach keeping its value. Upkeep line and `pace --summary` (*Loading*) |
| CH-220 | offered: the vitest driver sets `isolate: true` at the root, overriding every project's own, so an `isolate: false` package stays warm; the vm pools stay refused. `check` warns on a falsify runner whose reachable package config sets `isolate: false` — in its text, or through an object from a file it imports, one deep — while a command lacks `--isolate` |
| CH-221 | offered: the review at close flags a new or changed test importing a package's root for what one module exports, where that module can be imported by itself — a Should naming the narrower path. `reviewing.md` stays at 293 of 295, step 1 folded |

- **Changed from the proposal:**
  - **The floor is 20 s, not 30.** Read from both pilots' logs: the healthy packages sit at 0.3–1.3×
    (web, platform, ui, api), the barrel-heavy at 2.3× and up; pulse-v2's runner package loads about
    21 s a run for 0.3 s of tests, which 30 would miss. The ratio stays 2.
  - **One measure for every vitest:** vitest 5 prints shares, not seconds, so seconds are the run's
    wall time split by each share — the share of a run spent loading, not workers' summed time.
  - **§8's questions, settled:** Q1 above; Q2 built (the warning follows an imported object, as
    pulse-v2's `shareModules`, and only the packages a runner's `match` reaches); Q3, turbo 2.10 and
    2.11 both print `<pkg>:<task>: cache hit, replaying logs`; with `--log-prefix=none` a replay is
    not recognised.
  - **B checked without a spike:** a root `isolate: true` turns a project's `false` to `true` under
    vitest 4.1.11 and 5.1.2, and on pulse-v2's `apps/api`. `warm-check` on pulse-v2 waited out the
    check lock and was not run.
- **Checked:** the suite (734 tests; lock-timing tests fail locally under load, as on main), CI on
  Linux and Windows (a config path printed with `\` on Windows, fixed); `check` on both pilots
  matches their own tool's.
- **Review at close:** 0 Blockers, 3 Shoulds, 8 Nits; fixed with tests: vitest 3's `collect` read as
  no loading; `pace --summary` dropped the line; `--hold` rewrote what was held from a run that missed
  packages; pnpm `-r` prefixes; a task run again after a replay; merge-check read the checkout's
  branch, not the slice's; `--isolate=false` taken as isolated; a runner's `match` ignored.
- **For the pilots,** with 0.137.0's change: nothing to set. pulse-v2's unit runner already has
  `--isolate`; its `warm` line no longer needs it. After the first gate on 0.138.0, `tests --hold`
  holds what is over today, or a task fixes it (T-391, T-302).
- **Measures** (a month on): the gate's and falsify's median loading over testing in `pace`, before
  and after T-391 and T-302; whether `merge-check`'s warning is acted on or held.
- **Next:** release 6f, once connect has about 15 slices on 0.133.0 and `pace --compare` is read.

### Test growth in the whole suite (0.139.0), as built

Merged on 2026-12-17, #159. Not in the plan: found the day connect and pulse-v2 took 0.138.0. Gates
run while other sessions load the machine, so `merge-check`'s slow-test (CH-203) and load-share
(CH-219) lines fired on load, not growth; each was a `!` no one slice could act on, and it stopped
`merge.ask: "full"` (CH-217). Both pilots had begun the same change locally.

| Entry | What |
|---|---|
| CH-222 | offered: `merge-check` says nothing of test times; gates still record timings and loading. `tests --record`, after `/spry:test-all`, prints as `!` each test file over `tests.file_seconds` in the JUnit report and each package over `tests.load_ratio` in that run — over and not held, or held and grown by a fifth — and keeps them on the run's step-log row (`findings`). `status --daily` lists the last run's since the mark (*Tests that grew*); the session line counts them. `tests --hold` holds loading from the whole suite only. testing.md *Full suite* step 6 (*Grown*), in budget; the test-all skill records before it reports |

- **Changed from the pilots' local change:** a JUnit report older than the run is said ("not
  checked"), never read — a part that crashed before writing its own would leave a gate's; pytest's
  dotted classes are summed into their file, as `file_seconds` already did for merge-check; a run
  from before 0.139.0, with no `findings` kept, is said so in the daily list, not read as "nothing
  over".
- **Checked:** the suite (739 tests), CI on Linux and Windows (one Windows timeout in the warm
  driver's source-map test, on a slow runner, passed on rerun); `check` on both pilots matches their
  own tool's.
- **Review at close:** 0 Blockers, 5 Shoulds, 3 Nits; fixed with tests: pytest classes measured one
  by one; a stale report read as the run's; `--hold` taking a gate's loading; `config --explain` and
  `pace` text still naming merge-check; the skill reporting before it recorded; a missing report
  said nothing; the merge-check test only grepped names; the daily line untested.
- **For the pilots:** drop the local change; run `/spry:test-all` on a quiet machine, then
  `tests --hold`, so only growth is named.
- **Measures** (a month on): how often `merge.ask: "full"` merges unasked, against 0.138.0; whether
  the daily list's test findings become tasks.
- **Next:** 8a (overlays), so updates stop being hand-merges; 6f behind it or dropped, after the
  `pace --compare` read.

### Overlays (0.140.0), as built

Merged on 2026-12-18, #163. Release 8a.

| Entry | What |
|---|---|
| CH-223 | offered: a change to a process file or template spry ships is an overlay in `spry/process/local/<file>`, replacing one section (a heading's, or one top-level step of a list) or adding after it, with a hash of the plugin's section. `spry/process/<file>` is built from the plugin's copy (`spry/process/stock/`) and the overlays; `spry/process/.vendored.json` records each file as spry wrote it, so `check` names an edit in place. `vendor --update` (the plugin's tool) takes untouched files whole, builds overlaid ones again, shows the plugin's change under each stale overlay, and keeps a file edited in place. `overlay [list \| new \| apply \| rebase \| capture]`; `capture` moves edits into overlays, and with `--section` keeps a section over a change the update skips. A template with no sections is kept as the project's own copy. updating.md, changing.md, contributing.md and the process-change skill; updating.md's budget 80 → 83 |

- **Changed from the plan:**
  - **Built files, not overlays applied when read** (the person's choice). 35 of spry's skill,
    process and template files name `spry/process/<file>.md`, agents open those paths when they
    follow a reference, and pulse-v2's tester reads its files directly: a reader that skipped `proc`
    would miss an overlay without a word. `proc --file` and rewriting `AGENTS.md` pointers were
    not needed. Reasoning in `docs/decisions/v2.md` §3.
  - **A list step is a section.** By headings alone, pulse-v2's `slicing.md` became 9 overlays
    holding about 420 of its 450 lines; by steps, 17.
  - **Templates by any heading**, not `###` only; a CI or config template with no sections is kept
    whole as the project's own, and an update says when the plugin's copy changes.
- **Checked:**
  - migration on scratch copies of both pilots at 0.138.0, with the plugin's tool: connect 29
    overlays, pulse-v2 40; each built file reads as the original, word for word; none stale.
  - a pretend update to 0.139.0 on the pulse-v2 copy: only reviewing.md's `### a. Slice` and
    testing.md's `## Full suite` needed a person — the two sections 0.139.0 changed under its
    overlays.
  - `check` on both pilots matches their own tool's.
  - the suite (773 tests; `test_overlay.py` 31, one rebuilding every plugin process file and
    template from edits to it); CI on Linux and Windows, which caught CRLF line ends in a checkout
    read as a change, and git's read-only objects in a test's cleanup.
- **Review at close:** 2 Blockers, 7 Shoulds, 3 Nits; all fixed with tests. Blockers: a capture
  that failed still recorded the file, so the next update overwrote the edit; the plugin's tool
  captured against the plugin's new copy, undoing the update without a word. Shoulds: git history
  in a monorepo, a symlinked root taken for the plugin's tool, a removed last step joining the
  paragraph after, two additions at one point landing by their order, `capture --section` with
  nested overlays, a stock copy left with no overlays, a non-Markdown template's warning.
- **For the pilots:** `/spry:update` ports the other entries, then runs the plugin's
  `overlay capture --dry-run`, shows each overlay, and captures on a yes. After that,
  `/spry:process-change` writes overlays, not edits.
- **Counts:** process lines 2,052 (+3), budget 2,063 (+3); DESIGN 2,043 (+15) of 2,050; commands
  53 (+1, `overlay`); spry.py 22,703 lines (+925); skills, config keys and concepts unchanged
  (146) — overlays sit outside the counted categories.
- **Measures:** update conflicts at the update after — how many sections need a person, against
  each pilot's hand-merges of 0.134.0 to 0.139.0 (every changed process file).
- **Next:** 8b (the conductor: `next`), then M, then 7.

### The conductor (0.141.0), 8b part one, as built

Merged on 2026-12-18, #165. Release 8b ships in three parts (the person's choice): this one, the
conductor; then the grouped commands, the folds, `plan <level>` and `status` with `work-report`;
then the add-ons. M runs after all three.

| Entry | What |
|---|---|
| CH-224 | offered, not declinable: `spry.py next [SL-n]` prints a slice's next action and what to read for it; run again, it checks the action, logs it in pace's step log with the seconds it took, and does the bookkeeping that follows — the work order committed and pushed with a draft PR, the build taken, each step committed through the fast checks, the close notes published, the review and falsify rows committed, the fixups folded, the PR made ready. `--as <skill>` starts a session (the brief and procedure) and stops at its phase's end; `--claim` takes the slice named, or the first ready by `order:`, then plan order, saying why. The slice skills follow it; `review`, `record`, `compact`, `task`, `process-change` and `worktree` are user-invoked, read mid-procedure with `proc --for <skill>`. `spry run` cut; its keys warn; `SPRY_RUN=1` still refuses merges. `next <type>` keeps the next free ID |

- **Changed from the plan:**
  - **`spry run` cut, not kept as a loop on `next`** (the person's choice): neither pilot's step log
    has a session it ran.
  - **`next` does the bookkeeping itself** — `publish`, `take`, `step --commit`, `step --squash` —
    and the commands stay for a person and the procedure's text until 2.0. Two steps nothing
    records (the summary shown, the close notes written) are kept in `.spry/next/SL-n.json`;
    `--as` clears what a session was told, so nothing is published before its person saw the plan.
  - **No ask among the ready rows:** `--claim` takes the first and says why; `slicing.md` *Plan*'s
    pick-of-four paragraph became the `next` paragraph, paying for itself (402 of 403).
  - **A `next` that would commit a step is a long check** for the `long_checks` hook.
- **Checked:** the suite (784 tests; `test_next.py` 14, a slice walked from its claim to its merge
  through `next` alone); CI on Linux and Windows; `check` on both pilots matches main's tool, and
  neither sets a `run` key.
- **Review at close:** 0 Blockers, 11 Shoulds, 11 Nits; every Should and most Nits fixed, with tests
  where code changed. The worst: a commit without its trailer made the record forget the session's
  skill, so a build went on into the close; close notes committed by hand published again on every
  `next`; `--claim` with no ID on a slice's own branch claimed a second slice and carried the first
  one's uncommitted work order with it; any claim error read as a lost race.
- **For the pilots:** `/spry:update` takes CH-224 with the rest; an overlay on a section it changed
  is shown by `overlay`. The skills are the plugin's, so the six flip whatever a project chooses.
- **Counts:** model-invoked skills 13 (−6); their descriptions about 365 tokens (−190, from ~640
  before 2b); process lines 2,051 (−1), budget 2,063; DESIGN 2,033 (−10) of 2,050; config keys 94
  (−6, `run.*`); commands 52 (−1, `run`); spry.py 22,994 lines (+291); concepts unchanged (146).
- **Measures:** requests a slice, before and after the pilots take 0.141.0; how often a session
  follows `next` to the end of its phase; `next` lines in the step log, each action's seconds.
- **Next:** 8b part two (grouped commands with aliases; `view`, `hooks` and `done` folded;
  `plan <level>`; `status` with `work-report`), then part three (the QA, audit and `spry-web`
  add-ons), then M, then 7.

### Commands grouped, one planning skill (0.142.0), 8b part two, as built

Merged on 2026-12-18, #168. Part three, the add-ons, comes next; M runs after it.

| Entry | What |
|---|---|
| CH-225 | taken with the tool: `spry --help` lists 18 names — `check`, `status`, `config`, `next`, `gate`, `falsify`, `pace`, `runs`, `worktree`, `serve`, `tests`, `memory-check`, `draw`, and the groups `plan`, `slice`, `tidy`, `hook` and `kit`, each with its own `--help`. `done` is `backlog --section done`, `view` is `backlog --write [--since]`, `hooks` is `hook git`. Every old name parses, unlisted; the `long_checks` hook and the status line read both forms |
| CH-226 | offered, not declinable: `/spry:plan <level> [#issue] [parent] [title]` replaces `milestone`, `epic`, `feature` and `story`; the process files and templates name it; `install --agent generic` removes the file of a skill its last run listed and the plugin no longer has |
| CH-227 | offered, not declinable: `/spry:status work <person> [from] [to]` replaces `work-report`; `slicing.md` one line |

- **Changed from the plan:**
  - **Five groups where §3 named `plan`, `slice` and `hook`:** `tidy` and `kit` too, so the
    kit and tidy commands leave the top level; `gate`, `falsify`, `pace`, `tests` and `next` stay commands, since a
    group's subcommands would take their arguments' place.
  - **`hooks` went to `hook git`, not into `backlog` or `status`:** the `hook` group holds every
    hook; `done` and `view` fold into `backlog` as §1 says.
  - **No vendored text or skill names a grouped command:** a project's vendored tool can be older
    than the plugin, so a skill naming `plan backlog` would fail on it. 2.0 (8c) moves the text and
    removes the old names, as §3 planned.
- **Checked:** the suite (790 tests; `test_kit.Grouped` 5, `Install` +1); each of the four commits
  builds and passes `test_kit` alone; CI on Linux and Windows; `check` on both pilots matches main's
  tool. Two lock-timing tests fail locally at a load average of 50–78, as on main.
- **Review at close:** 0 Blockers, 3 Shoulds, 8 Nits; the Shoulds and seven Nits fixed. The Shoulds:
  the CH commits did not build alone; `/spry:status work Ravi` first ran `status work Ravi`, which
  fails; `install` left the removed skills' files behind. Left: argparse's error for an unknown
  command lists the unlisted names, its default.
- **For the pilots:** `/spry:update` takes the three with the rest. A local overlay or knowledge
  page naming `/spry:story` or `/spry:work-report` names the new skill; pulse-v2's Antigravity
  tester reads the built files, which name it.
- **Counts:** skills 30 (−4); model-invoked 10 (−3); their descriptions about 291 tokens (−74);
  process lines 2,051 (+0), budget 2,063; DESIGN 2,037 (+4) of 2,050; config keys 94 (+0); commands
  listed 18 (−34; 52 still parse); spry.py 23,072 lines (+78); concepts, full adopter 142 (−4).
- **Measures:** model starts of `/spry:plan` against the four before; whether any session types a
  grouped name, and a `next` slice's requests, once the pilots take 0.142.0.
- **Next:** 8b part three (the QA add-on: `explore`, `test-scenarios`, `qa.md` and *Explore* out of
  `testing.md`; the audit add-on with `app-review`'s ledger; `product-docs` and `product-guide` to
  `spry-web`), then M, then 7.

### The add-ons (0.143.0), 8b part three, as built

Merged on 2026-12-18, #170. 8b is done; M runs next, then 7.

| Entry | What |
|---|---|
| CH-228 | offered: `spry-qa`, a plugin beside spry's in the marketplace, holds `/spry-qa:explore` and `/spry-qa:test-scenarios` with `qa.md` and `explore.md` (*Explore* out of `testing.md`); `kit addon <name>` vendors an add-on's process files as the core's are vendored, adds its config keys once and names it in `addons`; `vendor --update` takes each named add-on again; a project without it keeps *Explore* as `spry/process/explore.md`; *The check log* stays in the core's `testing.md` |
| CH-229 | offered: `spry-audit` holds one `/spry-audit:audit <security \| prelaunch>` in place of `security-audit` and `prelaunch`; a new agent tries to refute each finding before the report, and every finding gets an `AU-n` row in `spry/knowledge/audits/ledger.md`, so a later audit skips what was settled, reading any other `*ledger.md` beside it |

- **Changed from the plan:**
  - **Add-ons are plugins of their own**, enabled per project in `.claude/settings.json`, not folders
    inside spry's plugin (Chetan, 2026-12-18): a project lists only what it runs. The skills are
    renamed `/spry-qa:…` and `/spry-audit:…`.
  - **How a manual check is logged stays in the core**, as `testing.md` → *The check log*: the check
    log is the core's manual proof, read without the add-on. `qa.md` keeps *Write them*. So the cut
    from `testing.md` is −91 lines net, not −110, and `testing.md`'s budget is 95.
  - **The `explore` keys stay in the tool's schema**, since an add-on ships no code; the config
    template drops them and `kit addon qa` adds them.
  - **Serve's QA page stays in the core**, with `checks.md`, `qa-id` and the check log.
  - **`product-docs` and `product-guide` were never built**: DESIGN places them in the `spry-web`
    add-on, still later. Nothing moved.
- **Checked:** the suite (799 tests; `test_kit.AddOn` 9); each CH commit builds and passes `test_kit`
  alone; CI on Linux and Windows, where two new tests first failed (a checkout's CRLF in
  `vendor --diff`; the tests read output in the code page); `check` on both pilots matches main's tool;
  `kit addon qa --dry-run` on pulse-v2 writes nothing and names `qa.md` for a hand merge. One
  lock-timing test fails locally under load, as on main.
- **Review at close:** 0 Blockers, 5 Shoulds, 9 Nits; the Shoulds and seven Nits fixed, each with a
  test where it is code. The Shoulds: the add-on skills judged "taken" by files every older project
  has; a kept *Explore* with the project's overlays recorded as the plugin's, so taking the add-on
  would overwrite it; the core's `checks.md` template sent testers to `qa.md`; `setup.md` named
  `/spry:explore`; `install` deleted an add-on's skills on a machine without its plugin. Left: a kept
  `explore.md` names `/spry:test-scenarios`, the project's own text; the install hint names the
  `spry` marketplace.
- **For the pilots:** pulse-v2 takes `spry-qa` (`claude plugin install spry-qa@spry`, enabled in
  `.claude/settings.json`, then `kit addon qa`); without `.vendored.json`, `testing.md` and `qa.md`
  are merged by hand, keeping *Explore* as `explore.md`. connect has no explore instance and may
  decline. Either may take `spry-audit`; its audit reads their `app-review-ledger.md`.
- **Counts:** skills 26 (−4); model-invoked 10 (+0); their descriptions about 291 tokens (+0);
  process lines 1,832 (−219), budget 1,842; DESIGN 2,042 (+5) of 2,050; config keys 95 (+1,
  `addons`); commands listed 18 (+0); spry.py 23,266 lines (+194); concepts, full adopter 137 (−5).
- **Measures:** whether a pilot that declines either add-on misses it; how many audit findings the
  refuting agent rejects, against connect's `app-review` runs.
- **Next:** M, spry against plain Claude Code on pulse-v2, then 7.

### Gates that fail for no fault of the slice (0.144.0, 0.144.1), as built

Merged on 2026-12-18, #172. Not in the plan, and ahead of *6f closed*'s trigger, which had not been
read: both pilots are still on 0.138.0. The product owner asked why falsify takes long; the step logs
said gates do. #166, filed the same day, joined it. 0.144.1, #174, merged the same day with the fixes of
a review run only after the merge; neither pilot took 0.144.0.

| Entry | What |
|---|---|
| CH-230 | with the tool: a red test step that printed its load split (CH-219) crashed the gate, so `last.json` and the step-log line were never written (#166) |
| CH-231 | with the tool: a run queues only behind runs waiting for the same lock; the run file names its `lock`, and `runs` counts the same line |
| CH-232 | with the tool: `tests.retry_files` covers a step's related tests too; a file that passes the second time is logged as `rescued` |
| CH-233 | offered: the fast checks usually done within `gate.quick` seconds (20) run first and all report; a red one holds back the slower ones, named in the output and kept as `held_back`; `0` is off |
| CH-234 | 0.144.1, with the tool: related tests are rescued only when `slices.steps.related` is one run of the test runner itself |
| CH-235 | 0.144.1, with the tool: `gate --force` runs every fast check in the order listed; the gate names it when it holds one back |
| CH-236 | 0.144.1, with the tool: the `long_checks` hook counts only runs under the same lock, which CH-231 had left out |

- **What the logs said** (2026-12-15 to 18, both pilots from 0.133.0):

  | | connect | pulse-v2 |
  |---|---|---|
  | a gate running, share of a slice's active time, median | 36% | 25% |
  | falsify, share of all active time | 2% | 5% |
  | fast gates red | 39 of 142 | 74 of 246 |
  | full gates red | 17 of 42 | 3 of 35 |
  | time in red gates | 7.1 h | 5.6 h |

  `pace` files a gate run in the background under *waits*, so its *checks* share (5 to 14%) reads far
  lower than the first row.
- **Where the reds came from:**
  - connect's full gates: a test of its own lock script (`heavy.script.test.ts`) was in all nine that
    failed in the affected tests, and alone in about five — CH-231; five failed in the image scan, on new
    upstream CVEs or a stale scanner database; three on fast checks.
  - connect's fast gates: `copies`, a 4-second check, red 22 times, each told of after lint — CH-233.
  - pulse-v2's related tests: of 25 red runs about 10 were load or timing, mostly one test (T-376, the
    browser's Forward), 9 were real and 6 could not be told — CH-232.
- **Considered, not built:** a risk level from 1 to 5 on falsify, with a setting for the lowest level it
  tries. Falsify's share is too small to repay it, and no story in either pilot has `critical:` yet to
  rate from. 10 of connect's 224 controls and 39 of pulse-v2's 344 survived first and were then caught by
  a test, many on ordinary guards a risk cut would skip. Looked at again if falsify passes about 25% of
  check time.
- **Checked:** the suite (803 tests) before the rebase onto 0.143.0, its gate, falsify and kit parts again
  after; CI on Linux and Windows. #166's test reproduced the reported traceback first; CH-231 was shown
  with three processes, before and after. The two timed lock tests fail locally under load, as on main,
  and pass with a longer hold. `Snapshot` fails on Python 3.15, on main too: argparse reports `nargs="*"`
  differently there.
- **Review:** none before #172 merged; the author read the diff. A fresh reviewer then found:
  - a Blocker in CH-232: a script that runs the tests once a package, as connect's `related.ts` does, could
    lose a run that died, see the others' one flaky file pass, and the step was committed — CH-234;
  - in CH-233, a quick check that needs what a slow one writes went red first, the slow one was held back,
    and no gate could pass — CH-235; the hook of CH-236; three pages with the old rule.

  A second one read 0.144.1 before its PR: no Blocker, 4 Should, 5 Nit. Fixed: a root script named `vitest`
  passed for the runner itself, and `step --commit` gave the wrong reason on unchanged code. That last commit
  had no review of its own; the suite (808 tests) found one mistake in it, fixed before the commit.
- **Left open:**
  - `tests.affected` through nx, lerna or a script that loops can hide a run that died: only turbo's totals
    are checked. Older than 0.144.0; both pilots use turbo.
  - vitest skips its coverage thresholds on a red run, so a rescued run never checked them.
  - The timed lock tests hold a lock for 0.3 s, which a loaded machine misses.
- **Not proved:** another gate was waiting in 7 of the 12 runs where connect's lock test failed; the other
  5 may be waits the log does not hold, or load.
- **For the pilots:** both go from 0.138.0 straight to 0.144.1; #166 breaks their red gates until then.
  connect's related tests are never rescued, its command being a script; pulse-v2's are. Neither has a
  quick check seen to read what a slow one writes, which could also pass on the last run's output. `gate.quick` at 20 holds back
  `secrets` and `lint` in connect, `lint` and `unused` in pulse-v2. Their own to do: a bug for pulse-v2's
  T-376 test, which fails though it waits 10 s, so the product may be at fault; new CVEs recorded by a
  daily job in connect, not met by a slice's gate.
- **Counts** at 0.144.1, against 0.143.0: skills 26 (+0); process lines 1,832 (+0); DESIGN 2,045 (+3) of
  2,050; config keys 96 (+1, `gate.quick`); commands listed 18 (+0); spry.py 23,329 lines (+63); concepts,
  full adopter 137 (+0).
- **Measures:** *6f closed*'s trigger, read once each pilot has 15 slices on **0.144.1**, not 0.139.0: from
  0.138.0 until then #166 left red gates out of the step log, so no before and after crosses that line —
  the count of red gates rises at the update, and is no regression. With it, how often `held_back` and
  `rescued` appear, and which files are rescued twice.
- **Next:** M, spry against plain Claude Code on pulse-v2, then 7, as before.

### M, spry against plain Claude Code on pulse-v2, as measured

Run from 2026-12-18 to 2026-12-20, on spry 0.144.1. Ten closed pulse-v2 tickets, each built twice
from the commit just before its slice merged: the **spry arm** by `/spry:slice-open` and the skills
it led to, and the **plain arm** by plan mode and then a build. Both arms ran Opus 5.5 at medium
effort, as pulse-v2 is built. A blind judge at high effort read each change against the ticket and
the pitfalls: bugs filed after the merge, rewritten without their fix. Where a bug had a check, it was
run again on each change. Every arm brought its pull request to ready.

| | spry | plain |
|---|---|---|
| hours (the sessions' own time) | 9.4 | 6.0 |
| cost (API list price) | $139 | $79 |
| pitfalls handled / missed (of 11) | 7 / 4 | 8 / 3 |
| defects the judge found, major / minor | 4 / 19 | 5 / 11 |
| bugs' checks passed | 5 of 6 | 6 of 6 |
| model calls | 1,360 | 564 |

- **Spry was never cheaper.** It tied on hours on two tickets and took 1.3 to 2.7 times as long on
  the others. On cost, it was 1.0 to 1.6 times plain's on the half-hour tickets and 1.6 to 2.3 times
  on the larger ones. Its overhead grows with the slice, so it isn't a fixed cost per slice.
- **Where the cost goes:** spry's opening (work order, design review, branch) took 3.4 h and $57, its
  build 2.4 h and $23, and its close (review, falsify, gate) 3.6 h and $59. Each call read less
  context than plain's (about 119k tokens against 165k), so cost tracks the number of calls:
  - 212 `next` calls and about 300 other spry commands;
  - 46 reviewer runs, a quarter of the arm's model calls;
  - falsify, which on the three tickets kept in full caught 68 of 71 controls first time; the 3
    survivors were each written off as "no behaviour differs", so falsify changed no test.
- **Pitfalls went the same way for both arms on 10 of 11.** Both arms missed the same three, on
  tickets 5, 6 and 8: a receipt that opens the wrong form, a future date of birth the server
  accepts, and a menu count that goes stale after a queue action. Each needed knowledge that wasn't
  in the ticket, and spry checks the change against its own work order.
- **The one difference is a gate that said less than it seemed to.** On ticket 10 the spry arm
  updated one statement-count test and left a second one stale. pulse-v2's `tests.affected` runs
  unit and statement tests only, so the gate printed `✓ affected tests` without running the
  integration test that failed. Following the process, the spry arm took the green gate as the
  proof. The plain arm ran the integration tests itself (3.6 h of test runs against spry's 2.0 h)
  and fixed the test. On ticket 3 too, the gate passed without reporting three criteria tests that
  fail at the pin.
- **The review found real faults, but not reliably.** On ticket 7 the close review found a Blocker
  (the department's version not read again after a save), which was fixed. On ticket 4 it listed,
  as a Nit, a refused save after a tab switch that nobody is told about, and the judge then counted
  it as a defect. Spry's ticket 4 change also added more draft states than plain's, and had 6 minor
  defects to plain's 2.
- **Limits:**
  - 11 pitfalls show a direction, not a rate. One judge pass read each change, and on ticket 10 it
    read some files only in part.
  - The spry arm started from an already sliced plan, so slicing isn't counted.
  - The pin and the starting point differ from §2's protocol.
  - Ticket 8's pitfall was reworded to what could happen at its pin.
  - B-253 was dropped from ticket 4, because only the spry arm could read it.
  - Seven tickets were rebuilt from their session transcripts after their folders were deleted by
    mistake, with each arm's cost taken as run.log's whole-dollar figure.
  - Ticket 4's spry arm was rerun, second, after a harness bug: the clone took the slice's `<name>`
    placeholder as its git name, so the claim read as another person's.
  - The arm that went first alternated by ticket.
- **What it says:** on these tickets spry bought no robustness for 1.6 times the hours and 1.75 times
  the cost. The only pitfall it lost, it lost to a gate whose green covered less than a careful
  developer runs by hand. Two things follow: a gate must name what it didn't run, and the overhead
  must come down until it is paid for. The opening's line on cost (§2) can't claim a saving.
- **Next:** decided with the product owner before 7.
- **A lean trial** (tickets 10 and 6, spry arm only, with falsify off and the light lane open) took
  2.9 h and $32, against M's 2.3 h and $34 for the same tickets: the cuts mostly didn't apply.
  Ticket 10 touches `packages/db`, which is on the never-list; ticket 6 changes a published contract,
  which forces the full lane and six reviewers; and merge-check's safeguards list still asked for
  falsify's controls. Ticket 10's gate went green again on the stale integration test, this time
  after a quiet retry — the hole 0.144.2 closes.
- **The code itself, read blind** on tickets 2, 4, 7 and 10 by a reviewer told neither arm: spry's was
  better on 3 (by a small, a clear and a small gap), plain's on ticket 10 (small). Spry's reused what was
  there, kept to the repo's conventions (tests named for criteria, generated docs never edited by hand)
  and stayed in scope. Plain hand-edited generated docs on all four, added to the duplicate and
  unused-export ignore lists instead of fixing, and added features nobody asked for. The defects were
  even across all ten. Spry's close review fixed 9 Shoulds on ticket 2, 4 on ticket 4, and a Blocker and
  3 Shoulds on ticket 7. So spry buys code that is easier to keep, not fewer bugs; what it costs must
  come down to match.

### A quiet retry that reran too little (0.144.2), as built

Merged on 2026-12-20, #177. Not in the plan: the lean trial above found it. Ticket 10's integration
test failed on an assertion, but a passing `src/guardrails/timeout.test.ts`, and a passing test named
"will not send a time outside 1 to 480 minutes", matched `tests.retry_when`. So the gate ran
`tests.retry`, which in pulse-v2 runs unit tests only, it passed, and the gate was green.

| Entry | What |
|---|---|
| CH-237 | offered: a quiet retry that passes without running every test file, and under a task runner every task, that failed first leaves the gate red and names them for `gate --failed`; kept as `retry_missed` |
| CH-238 | with the tool: a timeout's or load's words count only on a line no stack marks as passed (`passed_line`, a new stack row for ts, py, go and rust) |

- **Checked:** on the trial's own first-run log, no retry runs now; a unit-only retry would have named
  `packages/domain/src/appointments/outcomes.integration.test.ts` and `@pulse/domain#test:integration`;
  one that ran the file finds nothing missing. The suite (810 tests, two new) locally; CI on Linux and
  Windows, where the new tests' scripts first failed on printing `✓` through cp1252 and now write UTF-8.
- **Review:** none; the author read the diff.
- **Left open:**
  - A retry that names its files only by a path relative to its package can match a same-named file in
    another package; under turbo the task check catches it.
  - A first run that names no failed file and no task, a run that died, is cleared by any passing retry,
    as before.
  - ruby has no `passed_line`: its runners print dots.
- **For the pilots:** pulse-v2's `tests.retry` must run the integration tests too, or a timeout in one now
  leaves the gate red. connect's `tests.retry` is its `tests.affected` run again, so nothing changes there.
- **Counts** at 0.144.2, against 0.144.1: skills 26 (+0); process lines 1,833 (+1); DESIGN 2,046 (+1) of
  2,050; config keys 96 (+0); commands listed 18 (+0); spry.py 23,372 lines (+43); concepts, full
  adopter 136 (−1).
- **Next:** the cost proposal, every cut behind a setting; then the pilots turn the cuts on and M is run
  again: pulse-v2's spry arm on the same ten tickets, and connect, both arms, on about five.

### The first cost cuts after M (0.145.0), as built

Merged on 2026-12-20, #179. Not in the plan: the product owner's test after M was that spry either costs
less or pays for its cost in sturdier work, and where it is only as sturdy the cost comes down. Every cut is
a setting with the default unchanged; a later release turns them on for every project if the next measure
supports it. Four were proposed; two were dropped on M's own figures before building.

| Entry | What |
|---|---|
| CH-239 | offered: `falsify.enabled: false` — `falsify suggest` and `run` do nothing, and `merge-check` asks for no Falsify table and no controls, so `next` goes from the review to the gate |
| CH-240 | offered: `checks.generate` — when the branch changed a generated file, the full gate runs its command after the checks, documents alone included, and is red if the files then differ |

- **Where the time went,** from the step logs of tickets 2, 4 and 7 (209 minutes): building the steps 34%,
  gates 20%, the close review 20%, falsify 14%, the work order and design review 9%. Money follows model
  calls: 2.4 times plain's.
- **Dropped:**
  - the design review only above a break-even size: M's eight design reviews found 3 Blockers, each a
    decision for a person (one, ticket 6's consent at registration, would have been built and redone), and
    50 Shoulds, some of them faults before any code, for about 3 minutes a ticket;
  - `next` handing out several steps at once: of M's 222 `next` calls, about 84 handed out a stage and the
    rest committed a step or were refused (12 on the harness's git name); merging neighbours saves about 3
    calls a ticket, about 2% of the cost.
- **Kept, not cut:** the close review, the gates and the conventions, which the blind read credited.
  `slices.steps.one_reviewer` already gives one reviewer at close on every slice when set to 5.
- **`checks.generate` sits in the gate, not merge-check:** `next` runs merge-check on every call of the
  close, so the generator would run again each time.
- **Checked:** the suite (812 tests, two new); CI on Linux and Windows.
- **Review:** none; the author read the diff.
- **Left open:** pace does not count slices merged with falsify off; the measure counts them in its harness.
- **For the pilots:** pulse-v2 turns falsify off, widens `tests.retry` to its integration tests (0.144.2) and
  lists its generators; both set `slices.steps.one_reviewer: 5`.
- **Counts** at 0.145.0, against 0.144.2: skills 26 (+0); process lines 1,833 (+0); DESIGN 2,049 (+3) of
  2,050; config keys 98 (+2); commands listed 18 (+0); spry.py 23,418 lines (+46); concepts, full adopter
  136 (+0).
- **Next:** the pilots take 0.145.0 and turn the cuts on; then M again: pulse-v2's spry arm on the same ten
  tickets, plain's results reused, and connect, both arms, on about five closed tickets.

### Falsify off kept the other checks off too (0.145.1), as built

Merged on 2026-12-21, #180. Not in the plan: a fresh read of M2's runs found that with
`falsify.enabled: false`, `merge-check --base` skipped every check that needs the base, not just falsify's.

| Entry | What |
|---|---|
| CH-241 | with the tool: turning falsify off drops its controls only; a criterion changed without its owner, a loosened test and the steps' commits are checked again, and `no --base` is no longer said |

- **Checked:** a new test changes a criterion without its owner and loosens a test with falsify off; it
  fails on 0.145.0 and passes now. The suite locally; CI on Linux and Windows.
- **Review:** none; the author read the diff.
- **For the pilots:** take 0.145.1 if falsify is off.
- **M2,** pulse-v2's spry arm again on M's ten tickets with the cuts on: 8.6 hours and $126 against plain's
  6.0 and $79 (1.43 and 1.60 times), pitfalls 8 handled and 3 missed, as plain; 3 major defects against
  plain's 5. The cuts saved about 9%, short of the 1.25 times bar.
- **Counts** at 0.145.1, against 0.145.0: skills 26 (+0); process lines 1,833 (+0); DESIGN 2,049 (+0) of
  2,050; config keys 98 (+0); commands listed 18 (+0); spry.py 23,420 lines (+2); concepts, full adopter
  136 (+0).
- **Next:** connect's run, both arms, on five closed tickets; a proposal on the open session, which builds
  its first step past `slices.fresh_context` before handing off, and on a brief over the inline limit.

### Stop after the plan, a brief that fits, waits on something built (0.146.0), as built

Merged on 2026-12-22, #182. Not in the plan: what a read of M2's transcripts left of a proposal on where the
spry arm's cost goes. Both cost settings are off until a measure says otherwise.

| Entry | What |
|---|---|
| CH-242 | offered: `slices.stop_after_plan` — `publish open --build`, and `next`, stop once the work order is pushed when the session is past `slices.fresh_context` |
| CH-243 | offered: `brief.max_chars`, `brief.related_min` — a brief over the limit leaves out as little as fits, each part named with its command |
| CH-244 | `check` warns on, and the brief lists, a line that waits (*until*, *once*) for an item whose slices are all closed |
| CH-245 | with the tool: the config template drops the retired `run` key |

- **Not as proposed:**
  - CH-243 has a fifth cut, the procedure as a call of its own: with the four proposed, a pulse-v2
    `slice-open` brief stayed at about 33,500 characters against a limit of 28,000.
  - CH-244 does not read *after*: both matches on the pilots told what had happened.
- **Dropped before building:** a short work order, knowledge pages inside the brief, a close drafted by the
  tool, and three of four risk questions. The transcripts showed little to save, and fresh build sessions
  read the work order that the first would have cut.
- **Checked:** the 28,000 limit on ten slices, five a pilot, at open, build and close: every brief fits, from
  up to 64,000. CH-244 on both pilots: one line on pulse-v2, three on connect. CI on Linux and Windows.
- **Review:** none; the author read the diff.
- **For the pilots:** nothing yet. The settings wait for the next measure, a chain of five dependent tickets
  on each pilot, both arms; CH-244 comes with their next update.
- **Counts** at 0.146.0, against 0.145.1: skills 26 (+0); process lines 1,833 (+0); DESIGN 2,049 (+0) of
  2,050; config keys 101 (+3); commands listed 18 (+0); spry.py 23,562 lines (+142); concepts, full adopter
  136 (+0).
- **Connect's run,** both arms on Opus 5.5, was stopped with three of five tickets clean: 2.2 hours and $28
  against plain's 1.6 and $19 (1.38 and 1.47 times), pitfalls handled 2 against 1, major defects 3 against 2.
  The same answer as on pulse-v2: about as sturdy, at about 1.5 times the cost.

### What passed is not run again (0.147.0), as built

Merged on 2026-12-23, #184. Not in the plan: both pilots' step logs showed hours of gates repeating steps
that had passed. connect repeated 77 of 232 full gates in two weeks (10.4 h), pulse-v2 15 in one. Reading the
stamp for this found five ways it could stand for code or commands it had not seen.

| Entry | What |
|---|---|
| CH-246 | offered: `inputs` and `reuse` on a step of `checks.fast` or `tests.always` — the documents it reads, or that its pass does not last (`false`) or is of one commit (`"commit"`) |
| CH-247 | offered: `spry.py heavy -- <command>` — a command run by hand waits in the gate's line and is timed |
| CH-248 | offered, off: `slices.steps.tests_at: "last"` — a step's own and related tests run once, at the last step |
| CH-249 | with the tool: a green gate counts only for the code, commands and branch point it ran on; a run that files changed under is not stamped; a red takes back earlier greens in every worktree |
| CH-250 | with the tool: a step that passed is not run again on the same code, after a red step or a fast gate |

- **Not as proposed:** of eight items asked for, two are not in. `gate --failed` does not count towards the full
  gate: 2 of connect's 8 full gates after a green one, on the same code, went red again. One queue order across
  clones waits: `checks.lock_path` already shares the slots.
- **Expected:** at most about 8 h of connect's 10.4 in two weeks, and 1 h a week on pulse-v2; `tests_at` up to about
  4 h more each. Estimates from the logs, not measured.
- **Review:** an independent one tried to get a false green, twice. The first round found a Blocker — a project in a
  subfolder of its repository hashed another file of the same name — and eight Shoulds; the second, four
  Shoulds in the fixes. The fixes to the second were tested, not reviewed again. connect then read the pull request and
  found that a secret scan's pass would outlive a document edit, so CH-246 is to be taken with the update.
- **Checked:** 862 tests, CI on Linux and Windows. No pilot has run it yet.
- **Left open:** `merge-ready` ignores untracked files, so a green that needed one counts for the commit without it, as
  before; `heavy` logs time only, not a command's own figures.
- **For the pilots:** with the update, `inputs` covering `checks.docs` for a check that reads the whole repository,
  `reuse: false` for scans, `reuse: "commit"` for a check of commit messages, and test reports in `.gitignore`. The first
  gate runs in full. connect re-bases its `gate-says` patch. Compare the step logs two weeks before and after.
- **Counts** at 0.147.0, against 0.146.0: skills 26 (+0); process lines 1,833 (+0); DESIGN 2,050 (+1) of
  2,050; config keys 102 (+1); commands listed 19 (+1); spry.py 24,108 lines (+546); concepts, full adopter
  136 (+0).
- **The chain measure (M5)** was stopped on 2026-12-23 on 0.146.0, too early to say anything: one ticket was merged by
  both arms. It is replaced by a new comparison on 0.147.0.

### A whole story as one slice, and a review that tries to break it (0.148.0), as built

Merged on 2026-12-26, #186. Not in the plan: ten stories built from the same words by spry 0.147.0 and by plain Claude
Code, both on Opus 5.6 at medium effort, cost 3.5 times as much with spry for the same criteria met. A quarter of
that went on splitting stories and on a work order for each slice.

| Entry | What |
|---|---|
| CH-251 | offered, off: `slices.story.whole` — planning a story ends with one slice that covers it, built in one session, with one reviewer and one gate; caps of its own |
| CH-252 | offered, `"always"`: `slices.design_review: "risk"` — only a risky slice's work order is read before the code; `slices.risk`, `risk:` |
| CH-253 | offered, off: `spry.py tests --all`, and `slices.story.test_all` — every test runs once before a whole story merges |
| CH-254 | offered: a review begins with *Break it*, before it weighs the plan; a work order says what a bad value from outside does |

- **Measured,** six of the ten stories built again with the three settings on, and one judge a story reading all
  three builds without knowing whose they were:

  | six stories | plain | 0.147.0 | 0.148.0 |
  |---|---|---|---|
  | Cost | $63 | $235 | $101 |
  | Major defects | 7 | 6 | 5 |
  | Minor defects | 31 | 19 | 29 |

- **Why the settings are off:** on the three sign-in stories it left one major defect and 0.147.0 none. A person signed
  out everywhere kept a scoped token that worked for up to an hour; the plan never named that kind of token.
- **Why CH-254:** `reviewing.md` told the reviewer to ask whether the code was what the work order said, and *not*
  whether it was good. A fault the plan chose, or never mentioned, passed. CH-254 was written after both
  measures, so no build has had it.
- **Not as proposed:** CH-253 and CH-254 were not in the proposal; the trials asked for both.
- **Limits:** one build of each story, one judge, and no defect reproduced by hand but the major one, which was read in
  the code. A judge's first reading missed defects the other builds had too, so builds are compared side by side only.
- **Checked:** 885 tests, CI on Linux and Windows. `tests --all` ran in three real closes, 14 to 16 minutes each, and
  on pulse-v2 found the integration test that a green gate had missed.
- **For the pilots:** take all four, and leave whole stories and risk-only design reviews off until 0.149.0 is measured.
- **Counts** at 0.148.0, against 0.147.0: skills 26 (+0); process lines 1,890 (+57); DESIGN 2,049 (−1) of
  2,050; config keys 108 (+6); commands listed 19 (+0); spry.py 24,394 lines (+286); concepts, full adopter
  136 (+0).

### Reviewers that think harder, and one that has not seen the plan (0.149.0), as built

Merged on 2026-12-27, #188. Not in the plan: the second answer to the major defects 0.148.0 left, after CH-254.

| Entry | What |
|---|---|
| CH-255 | offered, `"session"`: `slices.review_effort` — each reviewer starts at this effort; the session that builds keeps its own |
| CH-256 | offered, `"never"`: `slices.break_review` — one more reviewer at close reads only the request and the diff, and tries to break it |

- **Measured,** five of the ten stories built again, one slice a story, and one judge a story reading all three
  builds without knowing whose they were:

  | five stories | plain | 0.147.0 | 0.149.0 |
  |---|---|---|---|
  | Hours | 4.1 | 10.1 | 8.6 |
  | Cost | $56 | $186 | $113 |
  | Major defects | 6 | 4 | 2 |
  | Minor defects | 17 | 10 | 14 |

- **The two major defects** are in one story, and every build of it has them. The other four have none; plain has two there,
  both read in its code: an operator's view that outlives the clear, and a bill confirmed on its total alone.
- **How it was set:** reviewers at high effort, the break review on every slice, design review for risky slices, every
  test before each merge, falsify off, no fresh start partway. A project set otherwise should expect other figures.
- **Every test before the merge** took about 1.6 of the last four stories' 7.1 hours. It found one real fault there.
- **Not counted:** three minor defects against each spry build. The judge wanted generated guides edited by hand,
  which that project forbids and the judge was not told.
- **Checked:** 900 tests, CI on Linux and Windows.
- **Limits:** one build of each story, and one judge. On a small story spry still cost three times plain and found
  nothing major to prevent.
- **For the pilots:** `review_effort: "high"`, `break_review: "risk"`, and now whole stories, with
  `slices.story.test_all`: both gates leave out most integration tests.
- **Counts** at 0.149.0, against 0.148.0: skills 26 (+0); process lines 1,890 (+0); DESIGN 2,050 (+1) of
  2,050; config keys 110 (+2); commands listed 19 (+0); spry.py 24,535 lines (+141); concepts, full adopter
  136 (+0).

### A second slot that short runs can reach (0.149.1), as built

Merged on 2026-12-27, #190. Not in the plan: both pilots shared one slot from that day, and its sessions waited.

| Entry | What |
|---|---|
| CH-257 | offered, `"long"`: `checks.lock.untimed` — with `"short"`, a `heavy` run never timed under its name takes any free slot |

- **Measured** over the first three and a half hours of one slot for both pilots: waits over a minute came to 92 minutes in
  connect and 36 in pulse-v2. Part of that was the bench's set-up, which ran outside the line and loaded the machine.
- **Why two slots were not enough:** connect's sessions name nearly every run anew, so spry had no time for it and kept it to
  the first slot: 14 of its 16 long waits. Of 170 such runs in five days, 5 took ten minutes or more.
- **Not built:** a slot for each project. Three runs at once is more than the 8 cores and 16 GB that `auto` gives two.
- **Checked:** 901 tests, CI on Linux and Windows.
- **For the pilots:** `{"slots": 2, "long": 10}` with one `lock_path`, and `"untimed": "short"` once on 0.149.1. Compare the
  waits, and how long the runs themselves take, after a few days.
- **Counts** at 0.149.1, against 0.149.0: skills 26 (+0); process lines 1,890 (+0); DESIGN 2,050 (+0) of
  2,050; config keys 111 (+1); commands listed 19 (+0); spry.py 24,542 lines (+7); concepts, full adopter
  136 (+0).

### Quick: build (0.150.0), as built

Merged on 2026-12-28, #192. The build half of 8q, taken before 7 at the product owner's word: what it needs of trial mode,
graduating and `/spry:remove`, can come after. `proposals/quick-start.md` revision 4 replaced that of 2026-12-14.

| Entry | What |
|---|---|
| CH-258 | offered, off without a `quick` object in the config: `/spry:build` asks how to work and what the build may do; `spry.py build` starts a session for each slice skill, merges each story into `quick/<n>`, and hands the person a checkpoint; `merge-check` blocks a `critical` criterion no test names |

- **Changed from the plan:** no `preset` key, the settings are written out; whole stories, not a slice of any size; `quick/<n>`
  from one merge into the main branch to the next, not one branch a feature; *safe* read from paths gave way to one page the
  person answers before the start (a new app's first story adds packages, so it would have stopped there); a question sets its
  story aside and the rest goes on, where the build was to stop. Why: `docs/decisions/v2.md` (§26).
- **A driver again,** after `spry run` was cut: `next` works inside one session, and a build with nobody there needs something
  to start the next. It holds no rule about a slice.
- **The review before the pull request** found 12 defects, most of them reproduced: a session could widen what the person
  allowed, up to a merge into the main branch; an unpushed commit, or a merge between two builds, could drop or strand a
  story; an old answer could answer a new question. All fixed. No test written before it had shown one.
- **Tried with real sessions,** Sonnet 5.6, $0.16: a session starts another from a chat; `auto` mode, with nobody there,
  installs a package, passes the gate, commits and pushes, and refuses nothing.
- **Checked:** 915 tests, 14 of them of the build, against a real git remote with GitHub and Claude played by stand-ins; CI
  on Linux and Windows. The Windows job went from about 7 minutes to 12.
- **Owed:** one idea built three ways from one spec (plain, feature by feature, unattended). It ships as the recommended way
  for a small app when it costs at most 1.5 times plain, has no Blocker and no more Majors.
- **For the pilots:** nothing. Neither has `quick`.
- **Counts** at 0.150.0, against 0.149.1: skills 27 (+1); process lines 1,924 (+34); DESIGN 2,079 (+29) of
  2,079; config keys 122 (+11); commands listed 20 (+1); spry.py 25,526 lines (+984); concepts, full adopter
  137 (+1; the `quick` key is counted apart, met only by an app built this way, and nothing was removed for it).

### A build says what it is doing (0.151.0), as built

Merged on 2026-12-29, #194. Not in the plan: the product owner's app was building, and nothing on the screen said how far it was.

| Entry | What |
|---|---|
| CH-259 | the status line shows a build's current story, its phase, the time in and a range for the time left; `build --watch`, a live page; offered, off: `quick.updates`, a chat message as each story ends, and `quick.notify`, a desktop notification when the person is needed |

- **A message an event, not one every few minutes:** a story takes long enough that a timer would mostly repeat itself.
- **Time left is a range from this app's own stories,** once three of a kind are built. None for the whole app: too wide to help.
- **The review before the pull request** found 9 defects worth fixing, among them the last message lost as a build ended, and
  `build --next` starting a paid build. All fixed.
- **Checked:** 929 tests, CI on Linux and Windows; drawn, read only, from the state of a real build.
- **Limits:** no chat has followed a whole build through its messages yet. The start time in `.spry/build.json` is written another
  way than in 0.150.0, so a project updated while its build runs is told that nothing is running: stop the build first.
- **For the pilots:** nothing. Neither has `quick`.
- **Counts** at 0.151.0, against 0.150.0: skills 27 (+0); process lines 1,924 (+0); DESIGN 2,079 (+0) of
  2,079; config keys 124 (+2); commands listed 20 (+0); spry.py 25,806 lines (+280); concepts, full adopter
  137 (+0).

### Leaving and graduating (0.152.0), as built

Merged on 2026-12-29, #195. The first part of 7.

| Entry | What |
|---|---|
| CH-260 | `/spry:build graduate` ends a finished build: one page of its settings, then `quick` leaves the config; offered, off: `merge.critical_tests`, the check on `critical` criteria that `quick` carried |
| CH-261 | under *Taken with the tool*: `/spry:remove` lists what spry put in a project and what would break, then deletes it on `remove-spry`; `hooks --remove` keeps a git hook that is not as spry writes it |

- **Changed from the plan:** no markers around spry's lines in `AGENTS.md` and no `former-agents.md`; graduating belongs to the
  build, not to `adopt`. Why: `docs/decisions/v2.md` (§29).
- **Goes though it holds the project's words:** the config, `spry/README.md` and the baseline. The list says so before it asks.
- **Tried on scratch copies** of both pilots and one app built by quick: 68, 72 and 54 files deleted, the plan and knowledge the same
  after, and two of connect's test files that read them still passing. That was before the review's fixes; after them only the list
  was run on the three.
- **The review before the pull request** found 3 Blockers, 12 Shoulds and 5 Nits, nearly all reproduced: unsaved work lost outside a
  project's folder, a project's own files in `spry/skills/` deleted, a build called finished with stories under a draft feature.
  All fixed. The tests written before it had shown none of them.
- **Checked:** 943 tests, CI on Linux and Windows.
- **Limits:** neither skill has been run from start to finish by an agent.
- **For the pilots:** `merge.critical_tests`, only where stories name `critical` criteria.
- **Counts** at 0.152.0, against 0.151.0: skills 28 (+1); process lines 1,930 (+6); DESIGN 2,102 (+23) of
  2,102; config keys 125 (+1); commands listed 20 (+0); spry.py 26,187 lines (+381); concepts, full adopter
  138 (+1; nothing was removed for it).

### Trying spry (0.153.0), as built

Merged on 2026-12-29, #198. The second part of 7. One entry, CH-262, under *Taken with the tool*.

- **What it is:** `/spry:try` asks one page, then puts up to four checks around each change: a plan, the project's own style, a test, a
  review by a second agent. Everything of spry's is in `.spry-trial/`; the tool and the rules run from the plugin.
- **Changed from the plan** (§3 *Trying and adopting*; why: `docs/decisions/v2.md` §30): all four checks start on, not off. No block in
  `AGENTS.md`, no offer to falsify, no `hosting` setting, no cost figure, no code map. `trial brief` starts a change's clock, so there
  is no `trial start`. `check --trial` became a line `trial done` prints. The review's diff names what it leaves out.
- **The review before the pull request** found 1 Blocker, 10 Shoulds and 4 Nits, nearly all reproduced: in a worktree inside the project
  the reviewer was given the main checkout's diff; a git setting could empty a diff; a start could overwrite a `.spry-trial/` that was
  not spry's. All fixed. The seven tests written before it had shown none of them.
- **Checked:** 958 tests, CI on Linux and Windows. Every hook prints nothing in a project with neither spry nor a trial.
- **Limits:** the skill has not been run from start to finish by an agent, and its cost against plain Claude Code is not known.
- **With it, #197:** the Windows tests run on four machines, under 7 minutes against 17, and a pull request's checks run once, not twice.
- **For the pilots:** nothing. Both have adopted spry.
- **Counts** at 0.153.0, against 0.152.0: skills 29 (+1); process lines 1,988 (+58); DESIGN 2,115 (+13) of
  2,115; config keys 125 (+0); commands listed 21 (+1); spry.py 26,522 lines (+335); concepts, trial 7 of 10 (new); full adopter
  139 (+1, the skill; nothing was removed for it).

### One name for each command (0.154.0), as built

Merged on 2026-12-29, #200. What 8c became, approved that day. CH-263 and CH-264.

- **What it is:** every shipped text says the name `--help` lists. `kit vendor --update` carries over an overlay whose section changed
  only by those names, and `kit rename` moves a project's own documents and workflows.
- **Changed from the plan,** each checked against the code and both pilots first:
  - **The old names stay, for good.** They cost a few lines; removing them would break open branches, CI and projects not yet updated.
    So the warning 8b was to add, never built, is not needed.
  - **The falsify lexer stays.** The test was its patches since 0.133.0: none, in 473 lines. `tidy` and the warm runner use parts of it.
  - **No writer of an old shape was left to remove.** Four readers went. A Falsify table inside its slice is still read: about 2,000
    of the pilots' slices have the heading.
  - **`worktree` and the budgets are as they were:** the skill is 34 lines, read only when run, and the budgets had 9 lines to spare. The next
    real cut is falsify's steps, once it is off by default.
- **Why overlays are carried over:** a plain rename handed 26 of the pilots' 65 back to a person. As built, none, on scratch copies of both.
- **`kit rename` leaves code alone:** on connect it had changed a test's expected command and not the code that builds it from parts.
- **The review before the pull request** found 2 Blockers, 3 Shoulds and 5 Nits, all addressed: an overlay could move to another section with
  the same words, and the new plugin turned off the hooks of a project not updated yet that still wrote them as an object.
- **Checked:** 965 tests, CI on Linux and Windows.
- **For the pilots:** one ordinary update, `kit rename` after it if they like. No hurry.
- **Counts** at 0.154.0, against 0.153.0: skills 29 (+0); process lines 1,988 (+0); DESIGN 2,114 (−1) of 2,115; config keys 125 (+0);
  commands listed 21 (+0); spry.py 26,617 lines (+95); concepts, trial 7 of 10 (+0); full adopter 139 (+0).

### What a first real adoption tripped over (0.154.1), as built

#203, 2026-12-29. CH-265 to CH-267. Not a release of the plan: it came from rehearsing `/spry:adopt` on this repository, in a scratch
copy, before spry is used on itself.

- **Why a rehearsal:** both pilots came from writ, so adopting a codebase that never used it had not been tried. A fresh agent followed the
  procedure with the answers given and nobody to ask. It finished, and listed 13 points; six became this release.
- **What it is:** setup names the cases it left out; a red gate names the file of a failing Python unittest; a new plan item names the
  next level the project has.
- **The review before the pull request** found no Blocker, 4 Shoulds and 3 Nits, all addressed but one that needed nothing. Two mattered:
  - The first version named the files it could and left out the rest, so `gate --failed` passed with a test module still broken. All are named
    or none.
  - It told projects whose tests read documents to narrow `checks.docs`. Runners pick tests by imports, so the test would still not run.
    A `tests.always` entry with the documents as its `inputs` does.
- **Left for 2.0:** setup never offers whole stories, reviews by risk or falsify off.
- **Left alone:** empty index files written at setup, and `kit remove` naming every line that mentions spry, which only this repository has.
- **Checked:** 969 tests, CI on Linux and Windows; a red gate, a partly mended rerun and a new milestone in the scratch adoption.
- **For the pilots:** two lines to check, whether tests read documents and whether git ignores the worktree folder. No hurry.
- **Counts** at 0.154.1, against 0.154.0: skills 29 (+0); process lines 1,988 (+0); DESIGN 1,285 (−829, its own pull request, #202) of 1,285;
  config keys 125 (+0); commands listed 21 (+0); spry.py 26,671 lines (+54); concepts, trial 7 of 10 (+0); full adopter 139 (+0).

## 8. Open

Batched small work (`absorbs:`) and `order:`, decided on 2026-12-07, shipped in 0.135.0. Open since
2026-12-09, each settled by the release that needs it:

- **The new defaults (2.0):** decided from the gate comparison and about 15 real whole stories.
- **The measure against plain Claude Code (M):** run on 2026-12-20, *M … as measured* in §6; what
  follows from it is open.
- **Trial's four checks:** tried on someone who has never seen spry before the site says more than its reference pages.
- **The code map's worth:** shipped only on a gain in helpers written again, files read or tokens.
- **A conventions budget an area,** so the page costs less than it saves.
- **What a trial costs against plain Claude Code:** measured on small changes in a project none of us has worked on; until then the page gives no figure.
- **A patch that merges cleanly and is wrong** (3b): upstream changes what the patch relied on and
  `git merge-file` reports success. 3b runs `check` and `index --check` and shows each verdict;
  whether the tool should ship a small self-test a project can run after an update is settled by
  3b's design review.
