---
title: spry — settled decisions, 0.x
summary: What was decided while building spry 0.x, and why, dated. Moved from DESIGN.md §22 in v2 release 2.
audience: 8
---
# Settled decisions, 0.x

Moved from `DESIGN.md` §22 as it stood at 0.111.0. `DESIGN.md` describes what spry is; this
records why, and what was weighed. Section numbers (§n) are `DESIGN.md`'s.

- 2026-10-08 — a person decides three things: the criteria, the merge, and anything hard to undo.
  Everything between runs without stopping, because the checks — the gate, falsify of every
  control the diff adds, citations only in test names, `merge-check` — stand in for a person
  watching each step. Slices of stories on different files run side by side in worktrees.
- 2026-10-08 — generated blocks: CI on `main` only. Slice size: agent judges against the written
  rule in §20. Story edits: allowed, warned when a cited AC changes. Falsify: serial first.
- 2026-10-08 — `adopt` is built alongside `init`, not after the pilot.
- 2026-10-08 — a slice file's parts are named `Work order` and `Close summary`; the PR body is copied
  from the file by the skills.
- 2026-10-08 — `compact` is its own skill, not part of `process-change`: files grow from slices,
  records and interviews, so the trigger is a budget, not a process change. writ's `manual-test` is
  `explore` here, so it is not confused with the manual checks in `checks.md`. writ's `survey.py`
  (history churn) is not ported; adopt reads the code.
- 2026-10-09 — the backlog is in plan order, derived — no `priority` field and no hand-kept queue,
  which writ's `SLICE-QUEUE.md` needed re-editing for. A slice branch counts as in progress, read
  from git refs (CI fetches them), not from `gh`. Fresh pages on a branch live in `.spry/view/`,
  never in the tracked file: `skip-worktree` makes a pull refuse once CI updates it.
- 2026-10-10 — parallel sessions (CH-20). The minted file reaches the slice branch by **merging the
  main branch in**, not by writing an identical copy: the branch fills the file in next, and git
  sees two different additions of one path — a conflict at every merge — unless the merge base
  holds it. The base moving mid-slice is the smaller cost. **A claim is `branch:` on a `planned`
  slice**, not `state: open`: `check` refuses an open slice without its work order and conflict
  check, which the main branch cannot have yet. `mint` defaults to `local`, so nothing pushes to
  the main branch until a project says it may.
- 2026-10-27 — a work report counts slices by `owner:` and `closed:`, never by git authors (CH-40):
  the files are the record, the same in every clone, and a squash merge's author is whoever pressed
  the button. So a slice's owner became who builds it, set at open and required at merge. Old
  slices are filled **once** from their PR's author, not looked up on every report — a lookup would
  put `gh` and the network in a read-only page for good. The summaries come from close summaries,
  not diffs: what a slice did is already written there, in words anyone can read.
- 2026-10-24 — `new`, `claim` and `release` never load the plan (CH-37). The next number, the parent
  and the slice come from file names (`git ls-tree` on the main branch, a folder walk locally); only
  the template, the glossary and the file changed are read. The pre-push `check` is of the new
  files' text — what a fresh template can get wrong — not the whole plan, which cost Pulse 20 s a
  run. A batch is all or nothing: one commit, renumbered whole on a race.
- 2026-10-29 — pace (§17) has no on/off switch, because it adds nothing at run time: spry's commands log
  their own steps, and the agent's session log is read after the slice. Hooks were rejected because they
  start a process on every tool call. The timings stay on the person's machine, never in the slice
  file: a team sees no one's numbers but its own, and there is no new conflict at merge. A team
  view waits until it is needed. Named
  `pace`, not *metering*, which reads as billing. A prototype ran on two pilots' logs before the
  design was written.
- 2026-10-29 — agent hooks (§18) say early what the checks say late; they never replace them. So a
  hook fails open, `cited_criteria` asks instead of refusing, and the rules stay in `check` and
  `merge-check`, which every agent and CI run. Each is filtered to the calls it is about, answering
  the objection to hooks for pace above; one switch per hook, because a team may want the merge
  guard and not a stop that sends the agent back.
- 2026-10-31 — memory-check (CH-46) is split like `work`: the tool settles what needs no judgement
  — the index against the files, dates, IDs, pull requests, commits, paths — and the skill reads
  what each memory claims. Either half alone fails: the tool cannot tell "queued" from "was queued",
  and an agent reading 86 memories misses a dead index line. Nothing changes before the person
  answers, because the memory is theirs and outside the repository, where no review or history
  catches a wrong delete. Obvious changes go in one ask with the agent applying them recommended;
  a tricky one is asked alone, the person editing it recommended — the person's call (2026-10-31).
  `gh` is asked once per hundred numbers through GraphQL, not once per number: Pulse's memory names
  over 200.
- 2026-11-15 — the design review is **a step of `slice-open` behind a switch, recorded in the
  slice, and warned about, not enforced** (CH-60). A step of open, not a skill of its own: it is
  worth something only before the first code, and a skill a person must remember is the
  instruction that sometimes is not followed. Off by default: it costs an agent a slice, and a
  project whose slices are small and whose shapes are settled gets little for it. A warning at
  `merge-check`, not a block: the tool can see that a count line exists, not that anyone read the
  plan, and a block would be satisfied by a line typed in. The section is added at open and is
  not in the template, so the switch off changes nothing. **Not taken:** building each step in
  its own subagent, tried on the same slices — tokens per changed line did not fall (0.28M–0.57M
  against a 0.32M median) and the opening session still reached 168k–281k of context at close.
- 2026-11-15 — the formatter's write command is **a `fix` on its `checks.fast` entry**, not a
  second list and not a guess from the check's name (CH-59). The entry already names the tool,
  so the two modes sit together, and the tool need not know which check is the formatter: a
  check with a `fix` can be mended, one without stops the commit. Only `step --commit` runs it,
  where the tool is about to commit the working tree anyway; a gate that rewrote files would
  surprise whoever ran it. The fast gate runs again afterwards, so the commit rests on checks
  that saw the formatted files: seconds of machine time against an agent's turn.
- 2026-11-15 — a step's commit runs **only the test files the step touched**, behind a switch
  that is off (CH-58). The affected set at every step would undo what steps mode saves: tests
  once per story. The files a step wrote are the ones most likely red, and they are seconds.
  Off by default because it needs `falsify.runners`, and because a project whose tests need the
  stack has to say which (`slices.steps.tests_skip`) before it helps.
- 2026-11-14 — pace counts tokens as **input-token equivalents** (CH-57), not money and not raw
  counts. Raw counts mislead: a cache read is nine-tenths of the tokens and a tenth of the cost.
  Money needs a price list per model that the tool would have to keep current. Ratios between the
  kinds of token have been the same across models, so they are the default and `pace.token_weights`
  replaces them. *Context entering close* is read from the phase `pace` already tracks, not from a
  pattern over commands as the prototype did. *Tests added after falsify* was left out: the step
  log does not say which controls a run held, and guessing from counts would be wrong for a rerun
  of the survivors alone.
- 2026-10-31 — the `/spry:pace` skill (CH-47) judges and `spry pace` measures, as `/spry:memory-check`
  and `spry memory-check` do: one skill for each tool, so the numbers can be read without the
  judging. It reads the page and `spry pace <slice>`, not a JSON form of them: the page is the one
  place the flags and their evidence already sit, and a second form would have to be kept equal to
  it. A finding needs the slices it names; with fewer than 10 a side the skill reports *too few to
  tell* and proposes nothing. Memory is not an input: a memory that repeats a process rule might
  mean the rule is unclear, but it is per person and per checkout, so it cannot carry a finding
  alone. A skill that joined the two waited until `/spry:pace` had been tried on real slices (CH-48 below built it earlier, at the person's call).
- 2026-10-31 — `/spry:retro` (CH-48) joins `/spry:pace` and `/spry:memory-check`, and replaces the
  CH-47 decision to wait. The two skills stay, each alone, because one person wants the time and
  another the memory; retro is the third, so the join is written once and neither skill grows a
  mode. The agent makes the join, not the tool: whether a memory is about the same step as a flag is
  a reading, and a mechanical map would be wrong as often as right. A memory bears on a finding
  only when a pace finding already stands on its own evidence, so memory, which is per person and per
  checkout, cannot start a proposal. A memory with no finding behind it is one line pointing at
  `/spry:memory-check`; retro never prunes. Built before a pilot had run `/spry:pace`, at the
  person's call; its proposals are to be read as drafts until one has.
- 2026-11-05 — a recommendation rests on the merits alone (CH-50). `chat.md` asked for one
  `(recommended)` and a reason per option but never said what a reason may be, so the agent's own
  convenience — less work, a smaller diff, no rerun, a follow-up — passed as one. The project's cost
  still counts; the agent's does not. Recommendations fixed in a skill before anything was found
  (`/spry:pace` and `/spry:retro` recommending every proposal) now depend on what was found, as
  `reviewing.md` already did; memory-check's presets hold because they follow from how a change was
  classed, and now say so.
- 2026-11-06 — steps mode (§15, CH-51). The mode is called `steps`, after what it does. "Fast
  lane" and "catch-up" were rejected because they suggest a lower bar or say nothing to a
  newcomer. It is a project default, with `/spry:slice` packing steps per story under a size cap,
  so one switch cannot make a story into one unreadable PR. A story over the cap gets several
  steps slices: there is one kind of slice, and today's slice is a slice with one step. Review is
  one agent per step in parallel at close plus one for the seams. Reviewing each step while the
  next is built was rejected, because a fix would land on code a later step already builds on.
  The merge stays a squash, so no commit on the main branch skipped the full gate. Being an
  instruction was not enough in connect, so the tool makes the step commits and `merge-check`
  checks them.
- 2026-11-15 — a red check's rules are **recorded by the gate, in the step log** (CH-61), not read
  from `.spry/gate/last.log` afterwards: that file holds one red run and the next one replaces
  it. Only the rule and its count are kept, never the output's text.
- 2026-11-15 — a subagent's kind comes from **its description, not its prompt** (CH-61). A fix
  agent's prompt quotes the review it fixes, so the prompt said *review* for both; the
  description is the few words the session chose for it.
- 2026-11-15 — the close review's counts are **a line in the slice, shown by `merge-check` and
  not asked for** (CH-61). Quality had no number, and the transcript is not a record: it is
  deleted after a month and says what an agent reported, not what stood once verified. No
  warning when the line is missing — the review itself is the rule, and a team whose people
  review by hand has no counts to write.
- 2026-11-15 — **`watch` lives in `spry.py`**, though it is the only command that redraws a screen
  (CH-63): the tool is one file, and a second would need its own copy, version and update. And
  **a claim never guards the main checkout**: plan-only sessions share it, and a session there
  writes plans, not code, so nothing collides that `mint: main` does not already guard.
- 2026-11-15 — **progress is written by the tool, not by the agent** (CH-63). A prototype had the
  agent call a script at each milestone; sessions forgot, and every call cost a turn. The commands
  that end a stage — a step's commit, the gate, falsify, the reviews' checks, `worktree home` —
  write their own line, and `say` is only for a milestone inside a long step.
- 2026-11-15 — the slice that introduced a bug is **a field a person fills, not one the tool
  derives** (CH-62). `git blame` on the fix names the last slice to touch a line, which is often
  not the one that made it wrong; a wrong slice spoils the count more than an empty field does.
  So the count is unknown (`–`) until a bug names a slice, and the page states that recent
  slices have had less time for their bugs to be found, in place of any correction for age.
- 2026-11-15 — a change is judged **within a size bucket, as quartiles** (CH-61). One project's
  slices ran from 200 to 7,000 lines, and spend per 100 lines fell fivefold across that range, so
  a change that moved the sizes moved every median. Ten slices before make the bucket's row;
  after the change even one slice is shown, as a reading against them and named as such.
- 2026-11-18 — **plan and build are skills of their own, and the close always starts fresh**
  (CH-78). The person picks the model per session, so a split that lets the cheaper model build
  has to be a split into sessions. `slice-plan` always runs the design review, unlike
  `slice-open`: a plan another session builds from loses its author's reasons, so its second
  reading is now or never. `slice-build` asks when the plan is short instead of filling the gap —
  the opposite of an open session, which knows why it planned what it did. `slice-open` stays,
  for one model throughout, but stops after the build like `slice-build`: the close re-reads the
  diff anyway, and carrying the build cost every close request its size, below
  `slices.fresh_context` as above it. Rejected: `model:` pinned in each skill — it overrides the
  person's choice in every project, and a pinned model may not be one they have; a config key
  for it, before anyone asked; and `slice-open` keeping its close, which left the saving to a
  threshold.
- 2026-12-04 — **cleanup comes back as `tidy`, run by a person, in tasks of one session each**
  (§28). It was left out of the move from writ to keep that move small, not because it failed.
  A cleanup is proved by keeping one side still — code with the tests unchanged, tests with the
  code unchanged — and the tool checks which side moved. A task is sized by the time its falsify
  run takes, not by its lines: connect's first test merge was a small diff and 21 hours of proof.
  Rejected: running it on a schedule, a quota of slices, an *Upkeep* epic, documents in scope
  (`compact` has them), and one pull request per pass (§28 *Rejected*).

- 2026-12-10 — a skill a person starts is user-invoked; one a request, an answer to an ask or a
  subagent starts stays model-started (CH-150). Nine reports and settings joined the five that set
  up or send something out. v2's plan made all but nine user-invoked; the count of the model's
  Skill-tool starts in both projects' transcripts withdrew it: about 340 starts of the slice and
  planning skills were wanted — a request in words, a `1a` answer, 89 subagents running slices —
  against about 50 not asked for, and the descriptions are cached, under 1% of a slice. `test-all`
  stays model-started: both projects' catch-up mode starts it before merging shared code.
- 2026-12-10 — `/spry:retro` is cut (CH-151), reversing 2026-10-31. It was never run in either
  project in the five weeks since it was built; `/spry:pace` and `/spry:memory-check` were each
  run alone. Its one join, a memory beside a pace finding, is a reading
  the person makes from the two reports.
