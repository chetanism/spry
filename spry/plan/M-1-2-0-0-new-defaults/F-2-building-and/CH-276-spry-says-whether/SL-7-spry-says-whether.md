---
id: SL-7
title: spry says whether to open a slice or plan it first
state: closed
owner: Chetan Verma
planned_by: chetanism
audience: 8
covers: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6]
estimate_lines: 65
risk: none
branch: sl-7-spry-says-whether
pr: 214
closed: 2026-12-31
blocked_by: []
related: []
---
# SL-7 · spry says whether to open a slice or plan it first

## Work order

### Summary

- `spry.py status` and `spry.py plan backlog` say, on each planned slice nobody holds, `/spry:slice-open` or `/spry:slice-plan` and why.
- `/spry:slice` ends with that list for the slices it made.
- Advice only: nothing is stored or refused, and there is no new setting. The next release, offered alone: `process/slicing.md` changes.

### Steps

#### Step 1 · One rule picks the skill, and status says it

Covers: AC-1, AC-2, AC-3, AC-4, AC-5

- `src/spry/conduct.py` — `START_PLAN_SHARE = 0.75` and `start_with(project: Project, item: Item, times: float) -> tuple`: (skill, why), first match:
  - `whole()` with nothing in `work_order_missing()` → `slice-open`, "its plan came with the story", with "task" or "bug" for those;
  - `risk_of()` says risky → `slice-plan`, its reason. `risk_of`, not `risk`: the latter is `None` unless `slices.design_review` is `risk`;
  - `estimate_of()` × `times` over `START_PLAN_SHARE` of the lines in `slice_caps()` → `slice-plan`, "about 640 of 800 lines, corrected from 400"; the
    last part only when `times` is not 1. A cap of 0 is no cap;
  - else `slice-open`, "routine", and "no estimate" when there is none.
- `src/spry/conduct.py` — `start_advice(project: Project) -> dict`: `{slice ID: (skill, why)}` for each slice that is `planned`, not `held()` (it reads the
  branches once a project), whose own item is `ready`, with nothing dropped above it: a draft
  milestone or feature does not hide it, though the backlog leaves such a slice out. `times` is the median of `estimate_correction` to one decimal, as `estimate_line`
  prints it, and 1 when there is none; read once, and only when one of those slices has an estimate: it runs `git log`.
- `src/spry/plan.py` — `status_tree(…, start: dict | None = None)`: such a slice's line ends ` · /spry:slice-open — <why>`, and `, after SL-4` when
  `blockers()` on the slice or its item names something. `status` picks the depth from the tree without advice, then prints it with the advice; a tree
  cut above its slices never calls `start_advice`. One last line, when any slice shown says `slice-open`: planning first is still right when another
  person or a smaller model will build it.
- `plugins/spry/process/slicing.md`, *Split* step 5 — after the commit, `spry.py status <ID>`: show each new slice with the skill it names. Within its lines: the file is at its budget.
- `plugins/spry/skills/slice/SKILL.md`, last bullet — the same, in place of the two skills offered side by side.
- `tests/test_whole.py` — in a class beside `Whole`, on `WholeTree`; AC-1 to AC-3 with `conf={}`, where the cap is 800 and no slice is whole:
  - `CH-276/AC-1`: routine with no estimate, and at exactly 600 of 800, opens;
  - `CH-276/AC-2`: a `risk:`, an empty one, and a file under `slices.risk`, with `design_review` `always` as well;
  - `CH-276/AC-3`: 601 of 800; 400 with a correction of 1.6 (`estimate_correction` patched); a cap of 0 never plans for size;
  - `CH-276/AC-4`: whole, risky and over the cap opens; with no work order, 3001 of its 4000 lines plans first;
  - a claimed, a closed and a dropped slice, one with a branch named for it, and one whose story is a draft have no advice; one under a draft milestone has.
- `tests/test_plan.py` — beside `test_status_prints_tree`, `CH-276/AC-5`: `status S-1` names each planned slice with its advice, and the last line once;
  a slice that waits names what it waits for. `test_a_big_plan_is_cut_to_the_levels_that_fit`: cut above the slices, or with `--level story`, neither
  is there and `estimate_correction` is not called.

#### Step 2 · The backlog shows it when asked

Covers: AC-6

- `src/spry/check.py` — `backlog_block(…, start: dict | None = None)`: with it, *Slices* and *Ready to build* gain a last column, *Start with*, `—` for a
  slice it does not hold, and the section's opening line says what the column is, when to plan first anyway, and that both skills take the first
  row when given no ID. `cmd_backlog` alone passes `start_advice`, read after `claim_staleness`, which fetches the branches.
- `plugins/spry/skills/status/SKILL.md` — step 4: give the row's *Start with* when naming a slice to pick up. Step 2, tone 1–4: the advice in words for
  the slices nobody has started, since no tree is shown.
- `tests/test_check.py`, `Backlog` — `CH-276/AC-6`: the command's table, `--section ready` too, has the column on a ready and a blocked slice; the
  committed `spry/BACKLOG.md` after `index` does not.

#### Step 3 · The release

Covers: —

- `plugins/spry/CHANGELOG.md` — the release and `### CH-276`. **Touches:** `process/slicing.md`. **Adapt:** nothing. **Migrate:** nothing; a planned slice
  with no `risk:` reads as risky until it has one.
- `src/spry/head.py`, the three `plugin.json`, `plugins/spry/process/templates/spry.config.json` — version and baseline; the tool rebuilt.
- `docs/example/` — `risk: none` on SL-4, so the example shows both answers; `tests/snapshots/cli.json` updated. Its status output is copied in
  `docs/example/README.md`, `site/start/example.html` and `site/design/status.html`: each printed again.
- `DESIGN.md`, §15 *Steps* — one bullet with the rule, within the file's budget: another line goes. §13 and the `status` and `backlog` rows name it.
- `site/guides/building.html`, *Plan and build in separate sessions* — which to pick, and that spry says it. `site/reference/tool.html`, *status* and
  *backlog*; `site/reference/skills.html`, *slice*.
- `docs/decisions/v2.md` — why three quarters is a constant and not a setting, and why the saved page does not have the column.

### Must not

- The saved backlog and the generated blocks stay as they are: the correction is read from git, so a page holding it would go stale with every merge.
- `spry/process/` and `spry/tool/` stay as the last release wrote them (`AGENTS.md`).
- [SEC-1](../../../../knowledge/security.md): no pilot is named, in the entry or the pull request.

### Conflict check

- Checked 2026-12-31 against: CH-276, checked with these files in view

### Choices taken

- One rule for risk, `risk_of`: a slice with no `risk:` is planned first. A second, softer rule for advice would let the two disagree.
- The limit is the slice's own, `slice_caps`: a whole story's is `slices.story.max_lines`, not `slices.steps.max_lines`.
- `/spry:slice-build` and `/spry:slice-close` on a slice with no plan still name `/spry:slice-plan`: the person's answer. Whoever builds apart, often on
  a smaller model, would otherwise be sent to plan it too.
- `/spry:slice` prints `status <ID>` rather than a command of its own: the advice is there already.
- The browser's backlog does not get the column: nobody asked, and its table is wide.
- SL-8 ships first, as 0.154.8 with CH-274 and CH-275; this is 0.154.9. The person's answer, 2026-12-31. The changelog takes no gap in
  its numbers, so `Kit` fails here until SL-8 is merged and this branch has it: close after that.

## Close summary

### What changed

- Step 1: a status cut above its slices has a test of its own in `tests/test_plan.py`, rather than more lines in
  `test_a_big_plan_is_cut_to_the_levels_that_fit`.
- Step 3: the line `DESIGN.md` §15 gave up for the rule is the one saying `brief` shows the rules that turned most gates red; *Purpose* is shorter too.
- Step 3: the status output in `docs/example/README.md` and `site/design/status.html` was older than the example, so printing it again
  also brings lines this slice did not change.

### Review

- 0 Blocker, 0 Should — 0 fixed · 2 Nit
- Recommended a · choices taken: all easy to undo
