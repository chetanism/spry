---
title: spry v2 — review and direction
summary: What spry 1.x costs and returns on two real projects, what to cut, what to add, what v2 should be, how to get there, and how to retire the CH entries.
audience: 8
---
# spry v2 — review and direction

2026-12-07 · spry 0.108.0 · CH-119

**Decided (Chetan, 2026-12-07):** v2 arrives as a series of measured releases (§6), not a branch
built in one go. Open: falsify's scope (§3 *Proof*), and how bookkeeping leaves history (§3
*Bookkeeping*).

## 0. Evidence

Sources: `spry pace` over connect (270 slices, 2026-11-04 → 12-07) and pulse-v2 (317 slices,
11-05 → 12-07); both projects' plans, configs, git logs, local process files and Claude Code
transcripts; the 34 spry GitHub issues; an anatomy of `spry.py`, the skills and the process files.
pulse-v2-antigravity is a clone of pulse-v2 made 2026-11-09 to try Antigravity for QA. It is
frozen at 0.40.0 with one gate run and no commits of its own, so it is evidence only for "spry does
not carry to another agent".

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

| | connect | pulse-v2 |
|---|---|---|
| Active time, median / p90 | 1h22 / 3h58 | 51m / 1h52 |
| Tokens, median slice / per 100 lines | 4.4M / 481k | 2.2M / 609k |
| Checks + waiting on background checks | ~43% | ~37% |
| Review + fixes after review | 35% | 39% |
| Waiting on a person (incl. merge) | 18% | 23% |
| spry's own bookkeeping commands | 6% | 11% |
| Full gates a slice (one expected) | 4.0 (1.85 with tests) | 3.9 (1.56 with tests) |
| Quiet retries, time lost | 170, 17h | 117, 7.6h |
| Top red checks | lint 230, format 128, types 103 | lint 309, format 145, types 82 |
| Falsify: controls / survived / unreliable | 13,337 / 31% / 14% | 4,594 / 34% / 7% |
| Design review: slices with a Blocker, share of spend | 32%, 2.6% | 20%, 3.8% |
| Close review: slices with a Blocker, share of spend | 26%, 12% | 9.5%, 15% |
| Bugs filed later, and in slices > 1,300 lines | 19, 15 of them | 13, 8 of them |
| Asked the person vs choices taken alone | 72 vs 1,391 | 57 vs 1,051 |

- **Slices got slower, not dearer.** Time per 100 lines (300–1,300-line slices) went from 7m28 →
  26m06 in connect and 7m08 → 10m45 in pulse-v2. Tokens per 100 lines stayed flat or fell.
  The rise is waiting, while steps were added: design review, recorded reviews, step commits,
  falsify `--whole`, several sessions on one laptop.
- **Swap full, load 26–32 on an 8-core M1** with three sessions (`connect/.spry/machine-load-task.md`).

### How the projects use it

| | connect | pulse-v2 |
|---|---|---|
| Real slices under story / task / bug | 280 / 140 / 178 | 418 / 311 / 234 |
| New stories vs new tasks+bugs after the writ import | 27 vs 311 | 189 vs 400 |
| Bookkeeping commits per merged PR | ~2.7 (1,261 plan, 570 claim, 506 index) | ~2.9 |
| Criteria proven by test titles | 583 / 714 | 2,201 / 2,592 |
| `checks.md` check-log rows | 0 | 17 |
| `/spry:update` runs | 54 | 50 |
| Vendored process differing from the plugin | 9 files, 98 lines | 11 files, 259 lines |
| `/clear` typed | 1,795 | 2,227 |

- **Both projects override spry's process with a local `catch-up.md`** (98 and 104 lines, since
  2026-10-16): one PR per story, two lanes (light/full, by who approves), reversible choices
  logged not asked, and claims, conflict checks, close summaries and falsify cut. It asks spry for
  feature-sized PRs and one PR for several bugs or tasks. Partly upstreamed as `rigor: 0`.
- **Skills typed:** `slice-close` 398/444, `slice-open` 299/262, `merge` 166/244. Never typed:
  `explore`, `status`, `retro`, `security-audit`, `test-scenarios`, `epic`. `pace` 2/4, `tidy` 2/2,
  `memory-check` 2/4.
- **Config moved away from shipped defaults:** `rigor` 1→0, design review switched on,
  `fresh_context` 150k → 300k/200k, `steps.max_lines` 800 → 2,500/1,500, `falsify.timeout`
  600→180 and `parallel` → 1 (connect), long `falsify.exclude` lists, `worktrees.max` 4→7 (pulse).
- **Built locally because spry lacks it:** catch-up mode and its order file (the backlog has
  no priority), a heavy-check lock (later upstreamed), `keep-first-run.ts`, a migration-number
  uniqueness check, direct pushes to `dev` for plan-only changes (D-227, D-256), `### Questions`
  routed to the issue, `/product-docs`, `/product-guide`, `/app-review`, `/screen`,
  `/design-system`, Gherkin tags, approval rules by path.
- **Issues:** 11 of 34 are about falsify, 6 about gate speed and locks, 4 about pace, 2 each about
  budgets vs generated blocks, Windows and owners.

### What earns its cost

- **Criteria cited in test titles** — 82–87% proven, nearly free.
- **Design review** — Blockers on 20–32% of slices for ~3% of spend; both projects turned it on.
  The sampled Blockers are real: a published field changing silently, foreign keys breaking purges,
  a leaking secret.
- **The plan as a folder tree with derived status**, steps committed by the tool (resumable), the
  gate's fingerprint, the red-gate log, `pace` itself.

### What does not, or cannot show that it does

- **Falsify's method, not its purpose.** It finds real gaps. In connect, 149 of 229 slices
  that ran it had survivors on the first run, and 121 of them had a later, smaller run that
  caught some, about 1,440 controls. In pulse-v2 it was 86 of 143 slices and about 309
  controls. These figures come from the run sequence in the step log, an estimate. Close
  summaries confirm what happened: "one survivor … now has its test".
  - **Cost:** about 7% of time (50h in connect, 17.5h in pulse-v2), and 1,962 lines, the
    largest area of the tool.
  - **Noise:** 1,032 and 835 controls were skipped. Most accepted survivors were test doubles,
    demo data, dev CLI argument checks or unreachable invariants. Of connect's accepted
    survivors, 275 were "survived at origin/dev too".
  - **Lexer patches:** CH-115, 117 and 118 patched its hand-written JS lexer, all in one week.
- **Gate reruns** — 4 full gates a slice where the process expects one; 62/24 reruns on unchanged
  code; format and lint as the top reds, which a tool can mend.
- **Close review** — 3.3/2.7 agents a slice, ~1,800 Nits; with its fixes, the biggest phase.
- **Bookkeeping in git** — 2.7–2.9 commits per product PR on the main branch.
- **Per-slice ceremony on small work** — what catch-up mode cut.

## 1. What to get rid of

Each line carries its evidence. "Remove" means from the plugin; a project that wants something
keeps it as a local process change.

### Whole features

- **writ adoption** — `process/from-writ.md` (450 lines, 18.5% of all process, vendored to every
  project), *Adopted before CH-7/21* fix-ups, `skills/adopt`'s writ branch, `site/design/writ.html`.
  Both writ projects are adopted. Keep only the tool's reading of `spry/history/`.
- **`spry run`** — 154 lines and 6 config keys; no skill or process file calls it; ~3 mentions per
  project.
- **`owners --from-prs`** — a one-time backfill, done.
- **`say` / `watch` / the progress log** — ~380 lines; `say` used 2/0 times. Fold what `watch`
  shows into `worktree list`.
- **`install --agent cursor|gemini|claude`** — no project uses them; the Antigravity trial fell
  back to naming process files by hand. Keep `generic` (AGENTS.md) only, or nothing, see §3.
- **The rigor ladder, levels 2–5** — an unbuilt draft in DESIGN §25. Lanes replace it (§3).
- **The falsify lexer** — guard and table-test detection by regex (`skip_code`, `table_tests`,
  `test_around`, ~480 lines). Coverage selects instead (§3).
- **`view` + `hooks` + `done` as their own commands** — fold into `backlog`/`status` sections;
  `serve` stays.

### Skills (34 → about 15)

- **Merge:** `milestone`/`epic`/`feature`/`story` → `plan <level>` (same procedure, same shape);
  `slice-open`/`slice-plan`/`slice-build` → `build` (steps 1–2 are word for word the same);
  `pace`/`memory-check`/`retro` → `retro`; `tidy`/`test-review`/`compact` → `tidy`;
  `security-audit`/`prelaunch` → `audit`; `record`/`process-change` → `record`;
  `status`/`work-report` → `status`; `update`/`contribute` → `update`.
- **Out of the core:** `explore` (never run, though pulse configured it), `test-scenarios` (0
  uses), `tone` → a config line.

### Concepts and switches

- **States** `claimed` and `take`'s separate stage — a draft PR is the claim (§3).
- **Switches:** `slices.design_review`, `planning.review`, `slices.pick`, `mint: local`, the 9
  `hooks.*` booleans (one list instead), `progress.transcripts`.
- **Slice template sections** `### Covers` (said three times), `### Tests` (re-derived at close),
  `### Follow-ups` (items have their own files). The Falsify table leaves the slice file (§3): it is
  11–18% of slice text and pushed connect's slice budget 200 → 700.
- **`## Conflict check` on every plan item as a dated section** — keep the findings, drop the
  ritual line when there are none.
- **Compatibility paths** for pre-CH-25, pre-CH-40, pre-CH-52, pre-CH-88 data (`slices.mode`,
  `issues --legacy`, a slice's `issue:`). v2's migration converts them once.

### Documents

- **DESIGN §23 *Built*** (521 lines) repeats the changelog. **§22 *Settled*** (171 lines) and the
  *Rejected* lists become decision records.
- **237 `CH-n` citations in DESIGN, 122 on the site, 15 in the tool's output** — DESIGN describes
  what is; the changelog and git hold when.
- **README's "Status: untried"** — 1,500+ slices have run on two projects.

### Contradictions to fix whatever else happens

- `process/merging.md:20-22` says never `gh pr checks`; `process/merging.md:30-31` uses it.
- `test-all` is "only when a person asks" (`skills/test-all/SKILL.md:3`, `slicing.md:230`) but
  `testing.md:13-14` and `merging.md:95-96` run it unasked.
- Default tone: `chat.md:13-14` says 5; `pace`, `retro` and `memory-check` assume 7.
- `conflicts.md:8` and `interview.md:8` leave out `slice-plan`, `bug` and `task`, which run them.
- `templates/slice.md:17` says the work order is written by `slice-open` only.
- `gate.keep_going` is read by the tool and missing from the config template.

## 2. What to add

- **Work units that fit the work** — one slice for several tasks or bugs, and a slice covering
  criteria across one feature's stories. 53–57% of real slices are tasks and bugs; both projects
  asked for this in catch-up mode and `check` refuses it today.
- **Lanes the tool decides** — light and full from measured triggers (lines, paths such as
  migrations, auth, money, tenancy, a public API). Absorbs catch-up's lanes, `rigor: 0` and the
  design-review switch; the projects can then delete `catch-up.md`.
- **An order on the backlog** — `order:` or a ranked list, so "what next" is the team's call, not
  plan order. Catch-up keeps `catch-up-sort.md` because the backlog has no priority.
- **Fix before check, for lint too** — `fix` exists for the formatter only; lint is the top red
  check (230/309 red runs). `eslint --fix`, `ruff --fix` on the step's files before the fast gate.
- **One heavy-check queue per machine, on by default** — sized to the machine, gates in the
  background always. 46%/29% of slices had quiet retries, 17h lost in connect, swap full.
- **Choices taken, shown at the merge** — 1,391 choices taken alone vs 72 asked; design review
  found 65 that were hard to undo taken as easy. Listing a slice's choices in the merge ask lets
  the person check the third decision they own.
- **A batch merge** — one ask for every ready slice, merged in order by the tool. The person still
  says yes; waiting on them is 14–20% of time, mostly in the merge phase.
- **Value, beside cost, in pace** — survivor → test added / accepted; finding → fixed / rejected;
  design-review Blocker → plan changed. Today pace can say what a step costs but not what it
  returned, so no step is ever removed.
- **A slice-size cap the config cannot loosen past a hard limit** — 23 of 32 later bugs came from
  slices over 1,300 lines; both projects loosened `max_lines`.
- **Local process changes that survive an update** — an overlay (§3) instead of edited vendored
  files. pulse lost its UTF-8 fix twice; 98/259 lines differ.
- **Upstream what the projects built and keep rebuilding:** keep the first failing run's log,
  migration-number uniqueness (as a stack check), questions routed to the linked issue, `app-review`'s
  refute-by-a-fresh-agent ledger. `product-docs`/`product-guide` belong in the long-planned
  `spry-web` add-on, not the core.

## 3. spry v2 — from scratch

### What spry is for

A person decides three things — the criteria, anything hard to undo, the merge. Everything
between runs without them, because the tool's checks stand in for watching. The plan is in
plain words in the repository, and progress is derived from it.

That promise held up. 82–87% of criteria are proven by tests, and design review catches the
hard-to-undo choices. What failed is the cost of keeping the promise: ~40% of a slice is waiting on
checks, ~37% is review and its fixes, and the teams wrote their own lighter process within a week of
adopting. v2 keeps the promise and rebuilds how it is kept.

### Principles

1. **The tool conducts; the agent works.** v1 writes the procedure in prose (2,428 lines) and checks
   afterwards. v2 has one command that says the next action and its reading, verifies it, and
   records it. Prose holds only judgment: how to write a work order, what a reviewer looks for,
   when to ask. pace's bold-flag rule — "never propose wording it again" — already says prose does
   not hold.
2. **One loop, two lanes.** Every unit of work goes plan → build → close → merge. The lane — light
   or full — is computed from size and paths, never chosen by the agent and never a switch.
3. **A unit is one pull request a person can read.** It covers a story, a feature's criteria or a
   batch of tasks and bugs, under a hard size cap.
4. **A check runs once per answer.** One queue per machine, mend before check, one full gate per
   unit.
5. **Every step shows its return.** A step pace cannot show the value of within N units goes,
   as any step does.
6. **Git history is for the product.** IDs, claims and progress tables stay out of the main
   branch's log.
7. **Small enough to hold in your head.** About 15 skills, about 1,200 lines of process, one config
   schema with every default in one place, DESIGN under a budget.
8. **Kept from v1:** status derived, never typed; plain words for plan items; files the only source;
   the folder tree as the hierarchy; criteria cited in test names; same for one person or ten.

### The plan

- **Levels:** milestone → feature → story by default; epic opt-in (`/spry:epic` was never run).
  Tasks and bugs under any level, first-class.
- **`order:`** on items (or one ranked list per milestone), read by the backlog.
- **Templates trimmed:** milestone and epic merged into one shape; conflict check records findings
  only.
- **One planning skill:** `/spry:plan <milestone|feature|story|task|bug> [#issue]`.

### The unit of work

- **Still called a slice; it is one PR.** `covers:` takes a story's criteria (as now), several
  tasks and bugs (`for: [T-3, B-7]`), or criteria across one feature.
- **Steps inside, committed by the tool** — kept; it is what makes a unit resumable.
- **Hard cap:** ~1,000 changed lines of code (generated files aside), lowerable, not raisable.
- **States:** `planned → building → closing → closed`, read from the branch and draft PR. No claim
  commit.

### The lanes

| | Light | Full |
|---|---|---|
| When | ≤ 300 lines and no `lanes.full_paths` hit | otherwise |
| Plan | work order | work order + design review (always) |
| Build | steps, fast gate + related tests per step | same |
| Close | one reviewer | one reviewer; step reviewers + seams only above N steps |
| Proof | criteria cited, tests never loosened, falsify on the guards the changed tests reach | same |
| Merge | person's yes, may be batched | person's yes, choices taken listed |

### One command conducts

- **`spry next [SL-n]`** prints the next action with exactly what to read for it. It merges
  `brief --as`, `proc --for`, `step`, `publish`, `take`, `claim` and `link`. Running it again after
  the action verifies the action and records it.
- **Skills:** `/spry:build SL-n` loops on `next` until a person's decision or a fresh-context
  point. `/spry:close` and `/spry:merge` stay separate because a fresh session is cheaper there.
- **Agent-neutral for free:** any agent that can run a command and read its output can follow
  `next`. Drop the per-agent `install` targets.

### Checks

- **A machine-wide queue, on by default**, with slots from CPU and memory; every gate runs in the
  background and reports once.
- **Mend before check:** every `fix` (formatter and linter) runs on the step's files before the fast
  gate.
- **One full gate per unit.** A rerun on the same fingerprint is refused unless a failing file
  changed; load is classified as now.
- **`gate.full: local | ci`** — run the full gate in CI when the project can afford minutes, which
  takes the laptop out of the contention.

### Proof

- **Criteria in test titles; a test gains, never loses** — kept as is.
- **Falsify on every slice, with a new method.** It finds real gaps (§0), so the purpose stays;
  the method changes:
  - **Coverage picks the guards.** `falsify.coverage` is required: lcov picks the guards the
    changed tests reach, and the regex lexer goes.
  - **Noise is excluded by default.** Test doubles, demo data, dev CLIs and guards the main
    branch already leaves unproven ("survived at origin/dev too") are left out before drafting,
    not accepted one by one afterwards.
  - **Native tools are allowed.** A stack may name a native mutation tool (Stryker incremental,
    mutmut) in its profile, as CH-112 did for upkeep tools.
- **A survivor ends as `test added` or `accepted: <reason>`,** recorded, so pace can show what
  falsify returned.
- **The Falsify table moves to `SL-n.falsify.md`** beside the slice, with one summary line in the
  slice.
- **QA:** `checks.md` scenarios and the check log stay as the manual proof path, optional. `explore`
  and the QA page move to an add-on.

### Review

- **One reviewer by default.** Posts Blockers and Shoulds; Nits go in one collapsed list the author
  may apply or ignore, without an ask.
- **Design review always in the full lane.**
- **pace records finding → fixed / rejected.**

### The merge

- **The person's yes stays.**
- **`/spry:merge` with no argument** lists every ready unit with its `!` lines and its choices taken.
  One answer can merge several; the tool merges in order, rebasing between them.

### Bookkeeping out of history

Why `mint: main` exists: two sessions or people must never take one ID or build one slice. The push
is the lock. connect's bookkeeping commits: 1,261 `docs(plan)` (415 of them new slices), 570 claims,
506 index refreshes.

- **The claim is the slice's branch on the remote, created atomically.** The tool pushes `sl-<n>-…`
  with `--force-with-lease=refs/heads/sl-<n>-…:` ("must not exist"), so the second session's
  push is refused.
  - This is the same lock as today, without the commit on main.
  - `claim` already refuses when that branch exists on the remote, and the backlog already counts
    a slice whose branch exists as in progress. The branch's first commit sets `owner`.
  - **Removes** the 570 claim commits and `release`'s commits.
- **IDs stay on the main branch** (`new` as now).
  - A new item's file is there for every other session's `related` and `find`. The conflict
    check sees in-flight plans, and the merge base holds the file.
  - A counter ref (`refs/spry/ids`) would take the ID with no commit, but the file would then
    reach others only when its branch merges. Conflicts would not rise, but the conflict check
    would go blind to plans in flight.
  - Rejected for that reason.
- **Generated tables:** CI refreshes them in one commit at most daily; `serve` and `view` show
  them live. **Removes** most of the 506 index commits.
- **Net:** about 46% of bookkeeping commits go, with the same protection against two sessions
  taking one ID or one slice.
- **Before building, a spike:** GitHub honours an empty `--force-with-lease` on a new branch from
  several clones at once.

### Learning

- **`/spry:retro`** — pace and memory-check together, with value columns (§2).
- **pace stays always on** and keeps reading Claude Code's logs, isolated in its own module because
  that format is not a stable API.

### The tool

- **Source in modules, shipped as one file:** `tool/src/spry/{config,plan,slice,gate,falsify,pace,serve,hooks}.py`,
  built by a stdlib build script into `tool/spry.py` (or a zipapp). Stdlib only, 3.10+.
- **Commands grouped:** `plan …`, `slice …`/`next`, `gate`, `falsify`, `pace`, `worktree`, `serve`,
  `hook`. Old names become aliases for one minor version.
- **One config schema:** defaults, types and descriptions in one table; `spry config --explain`;
  `check` refuses an unknown key.

### Distribution

- **Process files stay vendored but untouched.** A project's changes live in
  `spry/process/local/<file>.md` as section overlays (add after / replace `## X`), applied by
  `proc`. An update replaces vendored files whole and never loses a local change.
- **Releases batched, about weekly,** each with one release entry (§4). One update per release,
  not ~50 in seven weeks.

### Documents

- **`DESIGN.md`:** the current spec, budgeted (~800 lines).
- **`docs/decisions/`:** settled and rejected options, each with its evidence.
- **The changelog** holds history. The site follows the spec.

### What v2 is not

- Not a rewrite. Every part above exists in 1.x or in a project's local process today.
- Not automatic merging.
- Not a multi-agent product. It is Claude Code first; others can follow `next`.

## 4. Cleaning up the CH entries

### Facts

- 119 entries, 2,460 lines, median 18 lines each.
- 45 entries say `Adapt: nothing` and `Migrate: nothing`, and 65 `Adapt: nothing`. A tool-only
  change is taken by replacing the tool whole anyway, yet `/spry:update` offers each one alone.
- A new project starts at the latest baseline and never reads an old entry. The only readers of old
  entries are connect (CH-118) and pulse-v2 (CH-116). antigravity (CH-51) is an abandoned clone.
- `CH-n` is cited 237× in DESIGN, 122× on the site, 68× in tests, 15× in the tool, 6× in process
  and skills.

### Proposal

1. **Close 1.x.** Bring connect and pulse-v2 to the last 1.x entry. Leave antigravity frozen, or
   delete the clone.
2. **Freeze the old entries.** Move CH-1 … CH-last to `plugins/spry/changelog/1.x.md`; it is not
   vendored and not read by update. The live `CHANGELOG.md` starts with **one entry, `CH-<next> ·
   spry 2.0`**, whose *Migrate* is the v2 migration that `/spry:update` walks through once. IDs keep
   counting (never reused). A project below the last 1.x entry updates through 1.x first.
3. **From then on, entries are grouped by release:**
   - `## 2.1.0 · 2026-12-21` holds that release's entries.
   - An entry needing a choice or a migration keeps today's shape and is offered alone.
   - Tool-only fixes (`Adapt`/`Migrate`: nothing) are one line each under *Fixed*. Replacing the tool
     takes them, so there is no ask.
   - "One CH per change a project benefits from" holds; only the asking changes.
4. **Take history out of the current-behaviour texts.** DESIGN, process, site and tool output state
   what is. A test names a CH only where it pins a regression. Commit subjects keep `CH-n`.
5. **Shorter entries:** *Why* in three lines at most. The evidence lives in the commit or the
   decision record.

### Alternatives considered

- **Squashing related entries into fewer** (all falsify entries as one) — rewrites history that two
  projects' `process-changes.md` cite, for no reader. Freezing is cheaper and loses nothing.
- **Deleting old entries and leaving it to git** — breaks the citations in those projects'
  `process-changes.md` files; the frozen file keeps them resolvable.

## 5. Other things worth knowing

- **Nothing gets removed.** 119 entries added steps, switches and exceptions; CH-88 (one way to
  build) is the only real removal. The process budgets ratcheted to the current size (24 lines of
  headroom) and complexity moved into the tool and config instead. v2 needs a removal rule: every
  step gets a value measure, and a review date at which it goes if the measure stays silent.
- **Fix-per-incident drives the churn.** CH-115/117/118 each patched a lexer for one JS shape found
  on one slice. When a heuristic keeps needing patches, replace the method (coverage) rather than
  adding a case.
- **spry is developed by the people who use it daily on two products.** That is why it improves
  fast, and why a big-bang v2 is risky. Ship v2 as releases, each measured by pace before and after.
- **The agent rarely asks.** About 5% of decisions were asked (72 of 1,463 in connect, 57 of 1,108 in pulse-v2). Either it is well
  calibrated, or the hard-to-undo check is weak; design review's 65 Blockers in connect say the
  latter at least sometimes. That is why choices taken belong in the merge ask.
- **94–96% of requests make one tool call, and cache reads are 62–69% of spend.** spry cannot
  change the model, but fewer, richer commands (`next`) cut requests directly.
- **Windows:** two issues so far (cp1252, file order). Keep a Windows CI job for the tool if any
  team member is on Windows.
- **The test suite takes 213 s,** mostly git subprocesses. Split per module and run modules in
  parallel when the tool is split.
- **Duplicates in the tool:** `indent_of` (4592, 4886), `DATE` (135, 1412), `QUOTED`.

## 6. From here to v2

Each step is one release, measured with `pace --compare` against the one before. The order puts
cost cuts first, because they pay at once on both projects, and the riskiest change (bookkeeping
and command names) last.

| # | Release | Contents | Measure |
|---|---|---|---|
| 1 | **Cut** | §1 removals; fix the contradictions; README status; DESIGN §22/§23 to decisions and changelog; freeze the CHANGELOG (§4) | process and DESIGN lines; nothing a project uses lost |
| 2 | **Split the tool** | modules + build into one file; one config schema; `main` as a dispatch table; behaviour unchanged, 460 tests green | test time; tool diff per later CH |
| 3 | **Checks** | queue on by default; mend lint before check; refuse reruns on the same fingerprint; background gates | full gates a slice (4 → ~1.5); quiet retries; checks share of time |
| 4 | **Review and proof** | one reviewer and Nits collapsed; design review on; falsify selected by coverage, noise excluded by default, the lexer removed; survivor and finding outcomes recorded; falsify sidecar | review+fixes share; Blockers found; falsify hours and survivors turned into tests; bugs filed later |
| 5 | **Lanes and units** | computed lanes; multi-task/bug slices; feature slices; `order:`; hard size cap; choices taken at merge; batch merge | per-slice time on small work; projects delete `catch-up.md` |
| 6 | **Bookkeeping** | spike, then the remote branch as the claim (atomic create); daily index commit; IDs stay on main | bookkeeping commits per product PR (2.7 → ~1.5) |
| 7 | **Conductor, skills, overlay → 2.0** | `spry next`; ~15 skills; grouped commands with aliases; process overlays; DESIGN rewritten; site | concepts; process lines; update conflicts |
