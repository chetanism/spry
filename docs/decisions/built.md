---
title: spry — what 0.x built, in order
summary: Each 0.x change as DESIGN.md §23 recorded it, with what was rejected along the way. Moved in v2 release 2.
audience: 8
---
# What 0.x built, in order

Moved from `DESIGN.md` §23 as it stood at 0.111.0. The changelog (`plugins/spry/changelog/0.x.md`)
holds each entry; this keeps the *Rejected* notes written beside them. Section numbers (§n) are
`DESIGN.md`'s.

- 2026-10-08 — tool: `check`, `status`, `index`, `related`, `next`, `new`, `pr-body`, `vendor`.
- 2026-10-08 — `find`, `install --agent`, `codeowners`, `tests --slowest`, `check --base`.
- 2026-10-08 — parallel `falsify` in worktrees (§16), built before a pilot at the owner's call.
- 2026-10-08 — `falsify suggest` / `falsify run`, serial first; worktrees came in the entry above.
- 2026-10-08 — skills: `init`, `adopt`, `milestone`, `epic`, `feature`, `story`, `slice`,
  `slice-open`, `slice-close`, `status`, `tone`, `update`, `contribute`.
- 2026-10-08 — the rest of §20: `bug`, `task`, `test-scenarios`, `record`, `security-audit`,
  `prelaunch`, `process-change`; their procedures `qa.md`, `recording.md`, `audits.md`,
  `changing.md`, and *Bugs and tasks* in `planning.md`. Audit reports live in
  `spry/knowledge/audits/` (index → item); `new` also makes `checks`, `convention`, `external`, `audit`.
- **Update / contribute mechanics:** `plugins/spry/CHANGELOG.md` holds one `CH-n` entry per change a
  project may want (why · touches · adapt · migrate), grouped by release since CH-121: an entry that
  touches only the tool is one line under *Taken with the tool*, taken without an ask; CH-1 to CH-120
  are frozen in `changelog/0.x.md`. A project's config holds `spry_baseline` — the
  last entry it considered — and `spry/knowledge/process-changes.md` logs its local changes and
  every entry taken, adapted or skipped, so an update keeps local changes. The tool is never changed
  locally; it is replaced whole.
- 2026-10-08 — `review` and `merge` (`process/merging.md`), with `merge-check` and `merge-message`.
  The merge rules a writ project kept in its always-loaded file now load only when merging.
- 2026-10-08 — `test-all`, `explore` and `compact` (`process/testing.md`, `process/compacting.md`),
  with `draw` in the tool (CH-2, 0.2.0).
- 2026-10-08 — review before the first pilot (CH-3, 0.3.0): setup writes the config first and can
  resume; adopt handles existing skills and decisions in one ask; `process/from-writ.md`; tool fixes
  for falsify (survivor vs red group, pnpm links, process groups, generics), `check --base` (bad
  ref, subfolder), titles in brackets, skipped tests, line numbers after generated blocks.
- 2026-10-08 — fewer ways to pass by mistake, fewer slow runs (CH-4, 0.4.0): a citation proves only
  in a test's name; `merge-check` requires every control the diff adds and the owner's approval for
  criteria changed with code, and turns reasons into a person's call; the PR body opens with a
  page for the reviewer; `gate` and `changed`, fast checks first, and tests only when code changed;
  the merge waits for CI instead of re-running the suite.
- 2026-10-09 — setup reads the trunk from the repository instead of assuming `main` (CH-5, 0.4.1).
- 2026-10-09 — a coverage page, `spry/COVERAGE.md`, and `spry coverage` (CH-6, 0.5.0).
- 2026-10-09 — adopt keeps writ's slice summaries in `spry/history/writ/slices/`; `check` skips them, `find` lists them last (CH-7, 0.6.0).
- 2026-10-09 — adopt splits writ's requirement details into stories, criteria and `checks.md` scenarios, planned by writ's agent in `to-spry.md` §7, and keeps the originals (CH-8, 0.7.0).
- 2026-10-09 — after a merge, the full suite runs only when the main branch gained code the PR's checks never saw (`changed --base <PR head>`) (CH-9, 0.7.1).
- 2026-10-09 — a backlog page, `spry/BACKLOG.md`, and `spry backlog`; `spry view`, `spry hooks`, `index --restore`, and `check --base` refusing generated blocks a branch changed (CH-10, 0.8.0).
- 2026-10-09 — backlog rows say what each item is part of, from the top level down (CH-11, 0.8.1).
- 2026-10-09 — `review` covers any PR and a solo plan item, by fresh eyes, posting one comment per line with suggested changes; `process/reviewing.md` and `review-check` (CH-12, 0.9.0). From pulse's `requirement-review`.
- 2026-10-09 — backlog rows say what they unblock, and what a blocked row waits on stands where and with whom; `slice` writes `blocked_by` between slices that need each other; `check` refuses a dropped blocker and a circle (CH-13, 0.10.0).
- 2026-10-09 — from the connect pilot (CH-14, 0.11.0): the gate retries a timeout once, quietly;
  falsify runs the tests naming the source first and names wide controls; falsify rows keep a key, so
  renaming one never forces a re-run; a test name in a generated block is not a placeholder; `ASK`
  comes last in a reply.
- 2026-10-09 — from the connect pilot (CH-15, 0.12.0): a merge when CI never ran — the gate on the
  PR's head stands in, the person accepts it at the ask, and the squash commit carries a `CI:`
  trailer; a review's first ask can be *post, fix, then merge*, one answer for the whole way.
- 2026-10-09 — from the connect pilot (CH-16, 0.13.0): `/spry:update` updates the installed plugin
  before it reads the changelog; `falsify suggest` offers value lines when no guard was added, and a
  branch adding no source line needs no falsify.
- 2026-10-09 — `status` fits a big plan in 100 lines, takes an ID for one branch, `--all` for
  everything (CH-17, 0.13.1).
- 2026-10-09 — a GitHub issue per slice, opt-in (`slices.issue`), and `slices.pick: ask` for
  `slice-open` with no ID (CH-18, 0.14.0). From connect and pulse-v2, which both kept writ's issues.
- 2026-10-09 — small fixes from the connect pilot (CH-19, 0.14.1): `link` sets a slice's `branch`,
  `pr`, `issue`; a folder's index line shows its count instead of warning; `covers` under a bug or
  task says what to do; `AGENTS.md` names where the config lives.
- 2026-10-10 — IDs and slice claims taken on the main branch (`mint: main`): `new`, `claim`,
  `release`; `check --base` names an ID taken twice (CH-20, 0.15.0). From connect.
- 2026-10-14 — adopt moves writ's documents into spry; history holds only records of what happened.
  Every case of a detail file lands somewhere, scenario files get their own table, a fresh agent
  compares each original with what it became, and reasoning moves into the decisions it explains
  (CH-21, 0.16.0). From connect, for pulse-v2.
- 2026-10-14 — falsify of a bug's slice expects the bug: a `B-n` in a test's name selects it (CH-22,
  0.16.1). From issue #1.
- 2026-10-14 — falsify works on Windows: `/` paths quoted for cmd, `taskkill /T` on a timeout, a
  junction when a symlink is refused, serial with pnpm; files are written with LF (CH-23, 0.16.2).
  From pulse-v2's Windows users.
- 2026-10-14 — a writ detail file with several jobs becomes a feature: summary, personas, fence and
  open questions go to it, each *May not* and each non-refusal blank-field outcome is a criterion,
  unsettled reconciliation rows become bugs or open questions and stay out of `Built under writ`,
  and stories from an unreviewed file stay `draft` (CH-24, 0.17.0). For pulse-v2.
- 2026-10-14 — a done page, `spry/DONE.md`, and `spry done`, dated by a slice's `closed:`; a *Type*
  column and numbered rows on every backlog table (CH-25, 0.18.0).
- 2026-10-14 — `check --base` warns when a criterion changes under its `checks.md` scenarios or
  check-log rows, not only under a test (CH-26, 0.19.0). From issue #2.
- 2026-10-14 — a scenario opens with *Type*, *Where* and *Ready*; the list is cut before steps;
  *Before you start* says who provides each thing, and what cannot be set up through the screen;
  steps say what to achieve, not what to press (CH-27, 0.20.0). From pulse-v2's writ template,
  without its Given / Expect.
- 2026-10-15 — the gate runs `check` alone when the branch changed only documents since its merge
  base with `origin/<main>`, stamp or no stamp (CH-28, 0.21.0). From issue #3.
- 2026-10-15 — `mint: main` checks out only `spry/` in its temporary worktree, with hooks off and the
  project's git config untouched (CH-29); `falsify run --record` keeps the rows a run did not touch
  (CH-30); close falsifies before the gate, so tests added for survivors need one gate, not two
  (CH-31). 0.22.0. From connect.
- 2026-10-15 — close reviews before it proves: rebase, *What changed*, proof, follow-ups, review on
  the draft PR with its fixes, then falsify and the gate once; `gate --fast` while building
  (CH-32). `/spry:merge` writes the progress tables when CI left them stale (CH-33). 0.23.0. From
  issues #4 and #5.
- 2026-10-16 — `/spry:test-all`'s description no longer says to run it before closing a slice, and
  `chat.md`'s examples match the worked example (CH-34). 0.23.1.
- 2026-10-21 — `spry serve`: the plan, knowledge and generated pages in a browser, read-only, local
  only; `index` and `serve` share one list of generated blocks (CH-35, 0.24.0). From connect and
  pulse, where browsing hundreds of folders on GitHub got slow.
- 2026-10-22 — plans deeper than Windows' 260 characters: every file call takes the `\\?\` prefix on
  Windows, a plan document that still cannot be read is a `check` error instead of a crash, `check` warns at
  a path over 200 characters, and new slugs stop at 20 (CH-36, 0.25.0). From pulse-v2's Windows users.
- 2026-10-24 — `new`, `claim` and `release` read the plan by file name and open only what they write;
  with `mint: main` the commit is made by git plumbing on the fetched tip — no worktree, no checkout
  — and checked by its text alone. `new` takes several items, a feature and its stories included, in
  one commit and one push (CH-37, 0.26.0). From pulse-v2, where a virus scanner made each file open
  cost 11 ms and one `new` a minute.
- 2026-10-26 — the coverage page counts what is in progress beside what is done: not done, and some
  slice under it open or closed. One count, not split by how far along — slices are planned a story
  at a time, so a fraction would overstate (CH-38, 0.27.0).
- 2026-10-27 — the coverage page gives each milestone the same table as the totals, from one level
  down; a done milestone is one line. The old one-row summary left out epics, features, slices,
  tasks and fixed bugs (CH-39, 0.28.0).
- 2026-10-27 — `/spry:work-report` and `spry work`: one person's slices closed in a range, under the
  story, task or bug each builds, with what they are building now. A slice's `owner` is who builds
  it — set at open (`link --owner`, `claim`), blocked at merge without one; `owners --from-prs` fills
  old slices once from their PRs (CH-40, 0.29.0).
- 2026-10-28 — a branch that changed only test files runs those files at the gate, through the
  falsify runners, not the affected tests, and stamps green marked `tests-only`; a test file another
  file mentions, one not named as a test, or one no runner takes, sends it the long way, and
  `--full` always does. The tool decides, not a flag: it already knows. `tests.always` runs
  whole-tree checks whenever tests run (CH-41, 0.30.0, from issue #11).
- 2026-10-29 — falsify counts `caught` only when a test failed, by the runner's report; a run that
  broke first is `unreliable`. Worktrees are kept between runs and reset, run with pnpm's
  dependency check off, and each slot has its number and an optional `falsify.setup` (CH-42,
  0.31.0, from issues #7, #8, #9).
- 2026-10-29 — falsify of a task's slice expects the task: a `T-n` in a test's name selects it, as
  a `B-n` does for a bug. Any `expect` can also be a test file's path, for a guard an older test
  covers (CH-43, 0.32.0, from issue #6).
- 2026-10-29 — `spry pace` (CH-44, 0.33.0): where a slice's time went. Its sources are a step log
  that `gate`, `check`, `falsify run` and `merge-check` write, and Claude Code's session logs read
  after the fact. The page shows before and after each dated change, and a passing `merge-check`
  keeps the slice's numbers. The `/spry:pace` skill waits until the numbers have been checked on
  real slices.
- 2026-10-29 — agent hooks (CH-45, 0.34.0): `session`, `link_fields`, `cited_criteria`, `check_edit`,
  `merge` and `check_stop`, each switched on under `hooks` in the config, in the plugin's
  `hooks/hooks.json`, answered by `spry agent-hook` (§18). From the pilots' incidents named there.
- 2026-10-31 — `/spry:memory-check` and `spry memory-check` (CH-46, 0.35.0): Claude Code's memory
  for the checkout, audited and pruned only on the person's answer. From Pulse's memory: a
  reminder overdue since 2026-09-11, decisions whose day had passed, an index of 86 lines.
- 2026-10-31 — `/spry:pace` (CH-47, 0.36.0): a fresh agent reads `spry pace` and proposes a process
  change, config change, bug, task or nothing per finding, each with its evidence; report only.
- 2026-10-31 — `/spry:retro` (CH-48, 0.37.0): `spry pace` and `spry memory-check` read together by a
  fresh agent; a memory that bears on a pace finding sharpens its proposal, one that does not is a line.
- 2026-11-02 — a red gate says why (CH-49, 0.38.0): the output kept in `.spry/gate/last.log` with the
  failing files on the last line, no rerun on the same code, every fast check run, `gate --failed`.
  From connect's pace data (§17); model tiers by role, a slice progress log and feature-level builds
  were weighed the same day and parked: the agent's own time is 11-16% of a slice, checks 23-25%.
- 2026-11-05 — recommendations on the merits (CH-50, 0.39.0): `chat.md` names what a recommendation
  may and may not rest on; `/spry:pace` and `/spry:retro` recommend from what was found.
- 2026-11-06 — steps mode (CH-51, 0.40.0): `slices.mode: steps` packs a story's steps into as few
  slices as `slices.steps` allows; `spry step` makes each step's commit after `gate --fast` and
  names the next; review is one agent per step plus the seams; `merge-check` blocks steps missing,
  doubled, out of order, untrailered or not folded in; the `step_commit` hook. From connect's
  catch-up mode.
- 2026-11-14 — issues are requests, not slices (CH-52, 0.41.0): `slices.issue`, `issue-body` and the
  `Closes #n` trailer are gone; plan items name the issues they were asked for in `issues:`, and
  `spry issues --sync` labels and comments each open one with its stage, never closing it; issue
  forms for people outside the team; `--legacy --close` for the per-slice issues left open. From
  pulse-v2 and connect, where 32 per-slice issues outlived their slices and requests went unanswered.
- 2026-11-14 — the tool on Windows, and a budget that leaves the Falsify table out (CH-53, 0.42.0):
  the tool writes UTF-8 whatever the console's code page; test citations are sorted by path and
  line, so `index` writes the same READMEs on every file system; a slice's line budget does not
  count the rows of its tool-written `### Falsify` table. From pulse-v2's Windows users (issue #12)
  and a slice whose 357 recorded controls alone passed its budget (issue #15).
- 2026-11-14 — falsify drafts fewer controls, valid mutations and only the tests that can notice
  (CH-54, 0.43.0): a control is a line that refuses, stops or decides, not any line with an
  operator (`falsify.controls`); a guard the branch only moved is left out; a deletion that would
  not parse is drafted `write one`; each control's `files` are the citing tests that name its
  source file, and `files: []` is `survived` with nothing run. `merge-check` follows the draft.
  From one project's ten days (issue #17): 16.1 hours of falsify over 101 slices, 1,100 of 5,106
  controls `unreliable`.
- 2026-11-14 — one heavy run at a time, and a size without generated files (CH-55, 0.44.0):
  `checks.lock` makes the gate's checks and tests and `falsify run` take one lock shared by every
  worktree of a clone; `checks.generated` names files whose lines `merge-check` and `pace` count
  apart. From the same project (issue #20): 60 gate retries and 4.8 hours in ten days from runs
  that overlapped, and a slice of 7,443 lines of which 4,710 were generated.
- 2026-11-14 — a slot whose baseline is red says why once and hands its controls on (CH-56,
  0.45.0): the baseline runs in every worktree at once; a slot red where another is green is named
  with its command and last line and left out, and the others run its controls. Red in every slot
  is still `unreliable`. From issue #23: 129 of 171 controls `unreliable` in one slice, and a
  61-minute serial rerun.
- 2026-11-14 — pace shows tokens, falsify outcomes and gate reruns beside the time (CH-57,
  0.46.0): spend in input-token equivalents with the subagents apart, peak context and context
  entering close, from the session logs; falsify runs and outcomes, reruns on unchanged code and
  the time quiet retries lost, from the step log; a *By size* table per `pace.buckets`. Items 1–4
  of issue #19, where judging one process change took four one-off scripts.
- 2026-11-15 — a step's commit can run the test files the step touched (CH-58, 0.47.0):
  `slices.steps.tests`, off by default, and `slices.steps.tests_skip` for the tests that need the
  stack. From issue #27: 29% of affected-test runs red, and 54 of 91 repeated full gates after a
  red test run, each about four minutes at close-sized context.
- 2026-11-15 — a step's commit formats the step's files when format is the only red check
  (CH-59, 0.48.0): `fix` on a `checks.fast` entry. From issue #26: 28% of one project's fast
  gates red in ten days, 27 on format alone, each a turn at 200k+ tokens of context.
- 2026-11-15 — a design review of the work order before any code (CH-60, 0.49.0):
  `slices.design_review`, off by default; one new agent reads the work order at `slice-open`, a
  Blocker becomes an ask, and the counts are recorded under `### Design review` for `merge-check`
  and `pace`. From issue #18: 11 Blockers and 44 Shoulds on three slices, at about five minutes
  and one agent each.
- 2026-11-15 — pace shows what failed the gate, subagents by kind, review findings and a change
  within one size (CH-61, 0.50.0): the gate records the rules a red check named; the wait for a
  session's own subagent is no longer *another session*; the close review is recorded under
  `### Review`; `--compare` and *By size* give p25 / median / p75 per size bucket. Items 5–8 of
  issue #19.
- 2026-11-15 — a bug records the slice that introduced it, and pace counts it (CH-62, 0.51.0):
  `introduced_by: SL-n` in a bug's front matter, asked by `/spry:bug` and never guessed; `pace`
  shows the bugs on the slice's row, and `--compare` gives bugs per slice before and after a
  point, in all and per size bucket. Issue #28.
- 2026-11-15 — worktrees made and handed out by spry, and a progress view over them (CH-63,
  0.52.0): `spry.py worktree`, `/spry:worktree`, claims released by the session-end hook, falsify
  slots set up by `worktrees.setup`; a progress log the tool writes and `spry.py watch` draws.
  Issue #21.
- 2026-11-15 — watch names the story, task or bug of each slice, and when its session was cleared
  (CH-64, 0.53.0).
- 2026-11-15 — an index's generated lines do not count toward its budget (CH-66, 0.55.0): `check`
  leaves out the lines between the `spry:index` markers, as it does a slice's Falsify table. From
  a decisions index whose 292 generated entries alone passed its budget of 300.
- 2026-11-15 — progress counts the work beside the scope (CH-67, 0.56.0): `stories n of m · all
  work n of m` where tasks or bugs sit under an item, an *All work* row on the coverage page, and a
  stacked bar in `serve`. *Done* is unchanged — rejected: letting open tasks and bugs keep a parent
  not done, which would make finished milestones unfinish when a bug is filed, and move the done
  page, `blocked_by` and what `merge` reports unblocked with them. Rejected for `serve`: two
  overlapping bars, whose lengths are percentages of different totals.
- 2026-11-15 — a cap on each step, not only the slice (CH-68, 0.57.0): `slices.steps.step_lines`
  (default 0, off), warned at `step --commit` and in `merge-check`; `max_lines: 0` turns the slice
  cap off. A reviewer reads one step at a time, so the step is the size that matters once a slice
  holds several. Rejected: refusing the commit, since the size is for a person to accept, as the
  slice cap is.
- 2026-11-17 — the gate says each step as it starts, and how long it usually takes (CH-69, 0.58.0):
  the median of each step's last five green runs, from the step log; output line by line even into
  a pipe. Rejected: a periodic "still running" line, which adds noise an estimate already answers;
  and the mean, which one slow run on a busy machine pulls.
- 2026-11-17 — the merge's steps run by the tool (CH-70, 0.59.0): `merge-ready` (steps 1–5) and
  `merge-finish` (7–8); the agent keeps the ask. Some twenty commands a merge, each read back into
  the context, become two reports. `merge-finish` checks CI and `merge-check` again, since the
  `gh pr merge` hook never sees a merge the tool makes, and merges at the PR's head only. Rejected:
  one command that asks itself, since the ask is the agent's in the person's tone (`chat.md`); and
  `gh pr merge --delete-branch`, whose local half fails in a worktree.
- 2026-11-17 — a slice's pull request filed by the tool (CH-71, 0.60.0): `publish open|review|ready`
  replaces the commits, pushes and `gh` calls of `slicing.md` *Open* step 6 and *Close* steps 5 and 8.
  It commits only the plan under `spry/` and refuses while code is uncommitted. Rejected: committing
  the whole tree, which would sweep up code steps mode commits one step at a time.
- 2026-11-17 — a skill reads only the sections it needs (CH-72, 0.61.0): `proc <file> <section>…`
  prints a process file's opening and the sections named. Opening a slice read all of `slicing.md`
  (359 lines) to use about 120. Rejected: splitting the process files, which would scatter rules
  that cite each other and break every project's vendored copy.
- 2026-11-17 — a failed full gate in `pace` names its red steps (CH-73, 0.62.0), and the hint follows
  them; `--compare` counts full gates failed in tests. From one project where 77 of 87 red full gates
  failed in the affected tests and the flag sent every one to fast checks.
- 2026-11-17 — `pace` counts a wait for the check lock as its own category (CH-74, 0.63.0), with a
  `lock_share` flag. A gate that waited 20 minutes behind another worktree's counted as 20 minutes of
  checks; in one project the waits were a quarter of the gate's wall-clock time. Rejected: reading
  the wait from the gate's printed output, which a `tail` in the command cuts.
- 2026-11-18 — a team PR may merge without an approval (CH-75, 0.64.0): `team.approval.exempt` names
  the authors whose own PRs need none, and `missing: "warn"` makes a missing approval a `!`. A lead
  who approves everyone's PRs had no one to approve theirs, and `merge-ready` blocked them. Exempting
  the author, not whoever runs the merge: a lead merging a developer's PR can approve it. Changes
  requested still blocks.
- 2026-11-18 — fewer, smaller requests to the model (CH-76, 0.65.0). Read from two projects' logs:
  78% of spend was cache reads — the whole context read again on every request — at a median
  context of 155k; 96% of requests that called a tool called one; 2,400 calls polled CI or slept.
  The cost of a step is its requests times the session's size, so the change cuts both, by doing
  locally what the agent did in turns: `merge-ready --wait` waits for checks on the machine;
  `brief` gives a session or a reviewer the slice in one call; a close whose session is past
  `slices.fresh_context` starts over after `/clear`, with the slice file as the hand-off; and
  `slicing.md` asks for independent reads in one call. `pace` splits the main session's spend by
  phase to show whether it worked. Rejected: pasting the brief into a reviewer's prompt — the main
  session would pay output rates to write it; and a hook that clears the session, which an agent
  cannot do.
- 2026-11-18 — the rest of the same reading (CH-77, 0.66.0). The largest outputs that overflowed
  the agent's tool-result limit were not test runs, as guessed, but spry's own `backlog` — 141KB in
  one project, read whole to pick one row of *Ready to build* — and whole process files read by
  each reviewer. So `backlog` takes `--section`, `--rows` and `--plain`; a reviewer reads its part
  of `reviewing.md` through `proc`; the context check runs at the open and the merge as well as the
  close; and pace splits subagents' spend by phase and counts requests that called one tool.
  Rejected: shortening test output — 12 overflows in two projects, against 42 for `backlog` alone.
- 2026-11-18 — `slice-plan` and `slice-build`, and every close in a fresh session (CH-78, 0.67.0):
  plan and close on a larger model, build and merge on a smaller one, each after `/clear`.
  `brief --as` names the skill a context stop restarts; pace counts the new skills' phases.
- 2026-11-19 — a new plan item is reviewed by fresh eyes before `ready`, not offered a review after
  its commit (CH-79, 0.68.0). `planning.review: "offer"` turns it back into an offer. A bug skips it
  only with replayable evidence in its `## Evidence`, never because an agent filed it: an agent can
  type up a person's vague report just as well, and what makes a review redundant is a reproduction
  already run. Rejected: a `reviewed:` field that `check` requires, because the plan skills are the
  only path to `ready`, and the field would mean a migration for every existing item.
- 2026-11-24 — `serve` has a QA page, and the check log has an optional `Scenario` column (CH-81,
  0.70.0). A criterion fails while the latest run of any of its scenarios failed. Rejected: letting
  the latest row across all scenarios decide, because a pass of one scenario would then hide a
  failure of another. Rejected: a form in `serve` for logging a run, because serve never writes.
  Rejected: a generated `QA.md`, because the page's lists depend on what has closed, which the main
  branch's blocks show only after CI runs.
- 2026-11-25 — a skill starts in one call (CH-82, 0.71.0). Read from ten days of two projects'
  logs (896 sessions, 973 subagents, 1.05B input-token equivalents): 73% of the main sessions'
  spend was still cache reads, at 148k of context a request, and 94–97% of requests that called a
  tool called one, in every skill — the rule CH-76 put in `slicing.md` did not change it. A plan
  session opened the parent, the feature and the indexes in about 15 `sed`, `grep` and `cat` calls,
  and each slice skill named its own `proc` sections and three files to read beside them. So the
  tool does the batching: `brief --as <skill>` ends with the procedure, a plan's parent, feature
  and `related`, and a close's rebase facts; `proc --for <skill>` prints a skill's reading from
  one table. The slice skills and `merge` shrink to the call, the argument rule and the stop rule,
  and say nothing the process file says: a rule kept in two places drifts. Every skill description
  is cut to a line or two (9.3k characters to 3.7k): the listing is in every session and every
  subagent. *Close* step 6 keeps falsify's usual path; what each other case needs is printed by
  `falsify suggest` and `run` when it happens. A rule that prose has failed to carry moves into the
  tool. Rejected: `disable-model-invocation` on more skills — a close runs `/spry:merge` and a
  retro starts `/spry:process-change`, so the model must see them. Rejected: a rebase inside
  `brief` — a conflict needs judgement; it reports, the agent rebases.
- 2026-11-25 — a build stops growing between steps (CH-83, 0.72.0). The same reading: slices of
  2,500 lines or more had a median peak context of 434k and a median spend of 11.8M, and the build
  phase was 58% of one such slice's spend, at 98% one-tool requests — each step's requests re-read
  every step before it. The context check ran only where a skill starts. `step --commit` now runs
  it after the commit, when a step is left: `/clear`, then `/spry:slice-build`, and `spry step`
  names the next step from the commits, as it always could. Both projects had set
  `slices.fresh_context` to 1,000,000, which turns every one of these checks off; the config
  reference says so. Rejected: a subagent per step — step 3's builder would not see what step 2
  learned about the code, and the session would pay to brief it; a commit boundary loses nothing.
  Rejected: refusing the next step — the agent may be mid-thought on a two-step slice; it is said,
  and `pace` shows whether it was heeded (peak context, by size).
- 2026-11-25 — red checks prevented, not repeated (CH-84, 0.73.0). The same reading: format went
  red 49 and 62 times in the two projects, most of them mended by CH-59's `fix` — after a red
  gate, so the fast gate ran twice, and not at all while lint was red beside it. And three lint
  rules made 98 red gates in one project, `unicorn(consistent-function-scoping)` in 31 slices: a
  rule met at the gate, slice after slice. So `step --commit` runs every `fix` before the gate,
  and `brief --as slice-build` lists the rules that failed three or more of the last 400 gates.
  Rejected: an agent hook that formats after each edit — §18's rule, no process per tool call.
  Rejected: the full `pace` reading in `brief` — it parses every session log; the step log is one
  file. Rejected: writing the rules into `conventions/` by tool — a convention is a decision a
  person records (`/spry:record`); the list is a reading, and goes when the rule stops failing.
- 2026-11-25 — a reviewer agent in the plugin (CH-85, 0.74.0). The same reading: subagents were
  25% of all spend (264M of 1.05B) — 603 close reviewers at about 0.2M each, 155 design reviewers
  at about 0.3M — each a general-purpose agent starting at 36k of context with every tool's
  schema, told by its prompt which `proc` call held its rules, and 94% of its requests calling one
  tool. `agents/reviewer.md` is `spry:reviewer`: Bash, Read, Grep and Glob only, so the rule
  "never edits" is its tools and not its obedience; and its first call returns the checks with the
  target — `brief --diff` now ends with `proc --for review-slice`. What it saves is not measured:
  `pace`'s *Subagents* table, before and after, is the test, and the entry goes if it shows
  nothing. Rejected: the checks of §3 written into the agent file — a project adapts
  `reviewing.md`, and a second copy would be the plugin's, not the project's. Rejected: a `model:`
  on the agent — the reviewer is where a mistake is last caught. Rejected: one agent per kind of
  review — one prompt, five ways to start, is less to keep in step.
- 2026-11-25 — `pace` shows what is switched off, and a summary for its reader (CH-86, 0.75.0).
  A review of two projects found both had set `slices.fresh_context` to 1,000,000 and raised
  `slices.steps.max_lines`, and nothing on the page said so: the reader saw large contexts and
  large slices with no line tying them to a setting. *Limits loosened or off* now names each such
  value beside what the slices did. *Flags, counted* marks a flag on more than a third of the
  slices, with the rule that follows from it: **a rule broken that often is fixed in the tool or
  the config, never by wording it again** — four flags were on 40–45% of one project's slices
  after several rewordings. `pace --summary` prints 13k characters of a 39k page; the judging
  agent read the whole page before, mostly rows it never cited. Rejected: a JSON form of the page
  (one more thing to keep in step with it; the 2026-10-31 decision stands) and judging the limits
  in the tool (whether 2,500 lines suits a project is its call — `pace` puts the bugs beside it).
- 2026-11-25 — a light level for small slices (CH-87, 0.76.0): §25's `rigor:` field, built with
  one new rung below today's and none of the draft's upper ones. A slice under 300 lines cost
  three times as much per line as a large one, and its design review and close review each left
  0.05 Blockers a slice; level 0 drops the design review and reads the diff once. It is the first
  change that removes a reading, and the project's stated priority is reliability, so: a person
  asks for it, the tool measures whether a slice fits (`slices.light`), a slice that outgrows it
  is reviewed in full with a warning at the merge, and `pace` sets light slices against level 1
  slices of the same size, bugs filed later included. Rejected: the agent proposing light when
  the work "looks small" (the judgement nobody checks, §15 *Design review*); light by default
  (a project that changes nothing must lose no reading); an estimate of size at plan time (no
  slice has one, and the diff is exact); dropping falsify or the gate at level 0 (they are proof,
  not readings).
- 2026-11-25 — every slice is built in steps (CH-88, 0.77.0). `slices.mode` is gone: a slice
  holds one to `slices.steps.max` steps, its work order always has `### Steps`, and the tool
  commits each one. What `split` gave — one change a pull request — is `slices.steps.max: 1`.
  `slicing.md` lost its *Steps* section and its per-mode asides; the step loop is *Build* step 3
  and the fixups are *Close* steps 5 and 7. Kept working: work orders written with `### Plan`,
  a config that still says `split` (read as `max: 1`, with a warning), and a project whose own
  `slicing.md` still has *Steps* apart (`proc --for` adds it). Rejected: keeping `split` as a
  default and only merging the text (two procedures in one text is what cost the asides);
  refusing a work order without `### Steps` in `check` (hundreds of closed slices have none);
  one reviewer for the seams of a one-step slice (there are none).
- 2026-11-25 — one command runs a slice across fresh sessions (CH-89, 0.78.0, §26):
  `spry.py run SL-n` starts `slice-plan`, `slice-build` and `slice-close` each in a headless
  session of its own and reads the slice file between them. The hand-over between skills was a
  person typing `/clear`, so builds and closes shared long sessions, and re-reading those was
  73% of all spend. It stops when a session asks, and never merges: sessions it starts carry
  `SPRY_RUN=1`, under which the merge hook and `merge-finish` refuse. Headless sessions were
  tested against the hooks first; they run. Rejected: answering asks from the recommended
  option, a default permission mode, a flag that merges.
- 2026-11-25 — a claim always names its owner (CH-90, 0.79.0), from a project's report (#60). A
  bare `claim` with `mint: main` wrote no owner when git's identity matched no member, leaving
  `owner: <name>` on main for the backlog to print. It now resolves the owner as `--owner` does
  and refuses before writing; `<name>` reads as no one wherever an owner is shown. Rejected: a
  warning and a claim without an owner — the backlog is how others see who holds a slice.
- 2026-11-25 — a cost is stated, not avoided (CH-91, 0.80.0), from a project's process change. An
  agent passed over the right option because it added a dependency: the rule said what a
  recommendation may not rest on, and a cost to the project read as a reason. A dependency, a
  migration, more work or an approval is now named as a cost on the option's line, never by
  itself a reason against it. Rejected: a list of costs that may never count — a dependency still
  weighs, beside what it gives.
- 2026-11-26 — `pace` reads subagents and lone calls truer (CH-92, 0.81.0), from a project's
  `pace` (#62). Two slices showed 57 hours of subagent work each — a review resumed days later —
  and held 66 of the 83 hours counted against review agents: a subagent's time now leaves out
  gaps over `pace.away`, as the session's does. The one-call flag was on 78% of slices with
  nothing to aim at; it now names the kinds of call that went alone. Rejected: folding spry's own
  command sequences into one command before the split shows which ones go alone.
- 2026-11-26 — a reviewer's diff leaves generated files out (CH-93, 0.82.0), from a project's
  `pace` (#63). `brief --diff` appended the whole diff, generated client and schema included —
  about 860 lines a slice in one project, read by five or six agents each. `brief --diff` and the
  ranges `step --ranges` prints now exclude `checks.generated`, name what they left on one line,
  and keep every file in the `--stat`. A generated file's own `--check` proves it matches its
  source; a reviewer can still read one. Rejected: leaving lock files in — they are in
  `checks.generated` only when a project put them there.
- 2026-11-26 — a step runs the tests related to its code (CH-94, 0.83.0, §15), from a project's
  `pace` (#62). `step --commit` ran only the test files the step touched; 43 of 53 red full gates
  were existing tests of changed code, and two close-review Blockers were a test outside the diff
  still expecting the old value. `slices.steps.related` names the runner's related-tests command;
  the step runs it on its source files. Rejected: spry finding related tests itself — only the
  runner knows the import graph; a cap on files — the runner's own options set one.
- 2026-11-26 — a long check runs in the background (CH-95, 0.84.0, §18), from a project's `pace`
  (#63). Calls ran to the 10-minute limit in 46 of 214 slices, most of them a foreground
  `spry.py gate | tail`; a rule in the project's `AGENTS.md` did not stop it. The `long_checks`
  hook refuses a foreground gate, falsify run or step commit, on by default. A session `run`
  started is let through: it has no person to come back to. Rejected: a stamp that lets a gate
  skip the tests after a non-test red (#63, 2) — the fix to the red step changes code the tests
  cover nearly every time, so the stamp would almost never hold; and spry cannot know coverage.
- 2026-11-27 — a project names the lines falsify leaves out (CH-96, 0.85.0, §16), from #65:
  53 of a slice's 171 drafted controls were test helpers, demo data, invariant throws and UI null
  guards, and most of its 54 survivors. `falsify.exclude` and an `invariant` comment leave them
  out of the draft, so `merge-check` asks no row. Rejected: a UI null-guard pattern (#65, 3) —
  `if (x === undefined) return;` is often a real guard a render test reaches, and a pattern would
  hide it; narrowing `files` by the import graph (#65, 5) — one standard-library file cannot walk
  every language's modules, and `falsify.parallel` already answers a slow run.
- 2026-11-27 — a line whose spacing alone changed counts as moved (CH-97, 0.86.0, §16), from #65
  (4): the moved check squeezed runs of spaces but kept one, so a formatter's `x=1` → `x = 1` was
  drafted — about 230 rows in one project. It now compares lines with every space taken out.
- 2026-11-29 — a test gains, never loses (CH-98, 0.87.0, §6): test lines were 0.7× and 1.2× the
  source in two projects, and 5–10% of those added were ever deleted. A slice extends an existing
  test before writing a new one, and `check --base` and `merge-check` name every assertion removed
  or changed, every test switched off and every criterion left uncited, for a person to read. No
  approval clears it. Rejected: letting `criteria_approved_by:` clear it — the owner approves
  the words, not the test, and a mistake there reads as approved.
- 2026-11-29 — fewer tests, nothing lost (CH-99, 0.88.0, §16): `/spry:test-review` finds tests to
  merge, per package or feature, and the merge is a task whose close runs `falsify suggest --whole`
  and `run --before`. Rejected: line coverage as the proof — it stays the same when an assertion is
  dropped; an AC cited many times as a finding by itself — in one project the 114 tests citing one
  criterion each checked different behaviour.
- 2026-11-30 — pace shows which test files the affected tests pick (CH-103, 0.92.0, §17). Splitting
  a test file pays only when the runner picks it often, it is slow, and its tests import different
  code; nothing recorded the first two. The gate adds the files a runner-chosen test step ran to
  its step-log line — the 30 slowest, so the line stays short — and `pace` ranks them by time.
  Rejected: splitting as part of `/spry:test-review` — its proof is falsify, a split loses nothing
  for falsify to find, and a new file breaks its before-and-after; spry judging the split itself —
  only the runner knows the import graph, so the agent reads the file's imports.
- 2026-12-02 — the backlog's slices in one table; `serve` hides milestones, done and dropped
  (CH-104, 0.93.0, §13). Ready rows stay first, and `--section ready` keeps the ready rows alone,
  so "the first row is next" holds for `slice-open`. Rejected: ready and blocked mixed in plan
  order — every skill reading the backlog would have to skip blocked rows; a `focus:` field on a
  milestone — a typed priority, which the plan order replaced (2026-10-09); the milestone picker in
  `spry backlog` — no agent asked for it; hiding a blocker with its milestone — the row would lose
  why it waits.
- 2026-12-03 — each in-progress slice shows its stage; planning, building and closing change hands
  (CH-105, 0.94.0, §27). Rejected: a typed `stage:`; counting step commits on CI, which fetches each
  branch's tip only; one `owner` that moves at each stage.
- 2026-12-04 — falsify sized before the work, and `--whole` narrowed to the tests that changed
  (CH-106, 0.95.0, §16, §28). One test merge drafted about 21 hours of falsify, most of it guards
  no changed test reached. Rejected: test names from the runner — each runner lists them its own
  way; indentation places a line in a test in every language spry reads.
- 2026-12-04 — falsify in pieces (CH-107, 0.96.0, §16, §28). A run of hours held one session and,
  through the lock, every other session's gate. `run --for 30m` stops starting controls when the
  time is up and records what ran; the next piece skips the controls with rows. Rejected: stopping
  a control mid-run — its result would be lost and its file left to restore; skipping rows on every
  run — the survivors are run again after a new test, and would be skipped.
- 2026-12-04 — room is made before it is needed (CH-108, 0.97.0, §11). Files cross their budget
  mid-slice, and the slice stops for a compaction. `check` warns at `budget_warn` (0.9) of a
  budget; `/spry:compact` takes those files; a plan compacts a near-budget document it will add to
  before `publish`, in a commit of its own. Rejected: compacting inside `publish` — a compaction
  shows its moves and waits for a yes.
- 2026-12-04 — each criterion proved once, at the lowest layer that can fail for it; tests read on
  their own (CH-109, 0.98.0, §28). Pulse had 884 criteria tested in more than one layer. The rule
  is in `slicing.md`'s *Plan*, where tests are chosen; `test-review` finds *proved below*.
  Rejected: a lint rule — which layer can fail for a criterion needs the code read.
- 2026-12-04 — `/spry:tidy`: code and tests kept clean, a small piece at a time (CH-110, 0.99.0,
  §28). `tidy-signals` gives names defined twice, churn, size, the files the gate picks and the
  files slices in progress hold; the agent judges and ranks; chosen findings become `tidy:` tasks,
  sized by `falsify estimate` under `tidy.falsify_cap`. `check --base` keeps one side still;
  `tidy-split` proves a split by `tests.list`. The review at close names a re-implemented helper as
  a Should. Rejected: a definition pattern read from each stack profile — the tool would parse
  prose; one pattern per extension, in the tool, with `tidy.definitions` beside it.
- 2026-12-04 — the upkeep line (CH-111, 0.100.0, §28): slices merged since the last tidy, tidy
  tasks open, and the whole suite's time and test files against 30 days before, in `serve` and
  `status`; `test-all` records its times with `tests --record`. Rejected: the line in
  `BACKLOG.md` — the step log is this checkout's, so the committed page would differ per machine.
- 2026-12-04 — upkeep tools per stack (CH-112, 0.101.0, §28): each stack profile's *Upkeep tools*
  (knip, jscpd, a lint ban; vulture, jscpd, deptry, ruff `TID251`), each in `checks.fast` with
  today's count as its ceiling — knip `--max-issues`, jscpd `--threshold` — so turning it on never
  turns the gate red. Setup asks which, and whether the project is an app or a library; the first
  tidy adds them where none runs. Rejected: changed files only — a copy is found only beside the
  first, which a changed-files run never reads.
- 2026-12-04 — coverage per runner (CH-113, 0.102.0, §16), from connect: its runners run in each
  package, two of them with different vitest configs, so one coverage command from the root could
  not run its tests. Rejected: flags appended to each runner's command — a runner that cannot take
  them (a Python runner beside vitest ones) would break; guards under a runner without coverage
  drafted whole — a silent fallback to the 21-hour plan.
- 2026-12-04 — a big file is split before its tests are merged (CH-114, 0.103.0, §28), from pulse's
  T-314: 1h28m of falsify, nearly all reruns of one 2m12s file, approved over the cap.
  `falsify estimate` names the file whose runs are most of a proof over `tidy.falsify_cap` and says
  to split it first; `test-review` and `tidy` never write a task over the cap on an approval.
  Rejected: `--for` pieces as the answer — they spread 1h28m out, a split makes it smaller.
- 2026-12-04 — a table test is named (CH-115, 0.104.0, §28), from issue #80. A merge of tests
  into `it.each` tables named none of them — the name follows the table, lines below — so
  `--whole` fell back to the whole 6,000-line file: 433 controls, about 9 hours, against 177 for
  the 8 tests changed. The table is read to its end for the name, and a name's `$kind` or `%s`
  matches any row's value in `{names}`. A table that cannot be read to its end still means the
  whole file: never a wrong name. Rejected: placeholders kept only in names that came from a table —
  a plain name holding `$x` matches a little more, never less, and no name has to carry its origin.
- 2026-12-04 — a test's closing line is placed in that test (CH-117, 0.106.0, §28), from issue #82.
  `  });` sits at its `it(`'s indentation, so the walk up passed the declaration by: every branch
  removing or adding a whole test fell back to the whole file. A line of closing brackets names the
  test only when the nearest line above at its own indentation is that test's declaration — never
  a `describe`'s or a helper's closer.
- 2026-12-04 — a regular expression does not end a table test (CH-118, 0.107.0, §28), from issue
  #82. A quote inside `/'…'/g` was read as a string, so the table closed at the wrong bracket and
  named nothing. A `/` after an operator, an opening bracket or `return` starts a regular
  expression; after a value it divides. A wrong guess reads a table to the wrong end or not at all:
  the second is the whole file, as before.
- 2026-12-05 — a feature planned as tasks alone needs no planning (CH-119, 0.108.0, §13). A feature
  holding only tasks and bugs — a design system — sat under *Needs planning* for good, asking for
  stories no one would write. A live task or bug anywhere under the item whose next level is stories
  now counts as its plan; a dropped one does not. A milestone or epic still needs its next level: a
  set-up task under it is not a plan. Rejected: a field marking an item task-only — the tree
  already says so.

