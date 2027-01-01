---
title: spry changelog
summary: Every change a spry project may want to take, grouped by release, newest last. /spry:update reads it; each project records the last entry it considered as spry_baseline.
audience: 7
---
# spry changelog

Read by `/spry:update`. Grouped by release, newest **last**. IDs are never reused. A project's
`spry_baseline` in `spry/spry.config.json` is the last entry it has considered. CH-1 to CH-120 are in
[`changelog/0.x.md`](changelog/0.x.md), frozen; update reads it only for a baseline there.

Format:

- `## <version> · <date>` — one release.
- `### CH-<n> · <title>` — an entry offered alone: it needs a choice or a migration, or it changes
  a vendored process file or template. **Touches** — plugin paths. **Why** — the failure or gap
  it answers, in three lines at most. **Adapt** — what a project chooses, or `nothing`.
  **Migrate** — what existing documents need, or `nothing`.
- `### Taken with the tool` — entries that touch only the tool or the plugin's own skills, with
  nothing to adapt or migrate: one line each, `- CH-<n> · <title> — <why>`. Replacing the tool takes
  them, so update lists them together and asks nothing.

## 0.110.0 · 2026-12-08

### CH-121 · The changelog is grouped by release

- **Touches:** `CHANGELOG.md`, `changelog/0.x.md`, `process/updating.md` (§2, §4), `process/contributing.md`
- **Why:** 120 entries, each offered alone — yet 23 touched only the tool, which an update replaces
  whole anyway. Entries now come by release; those that only the tool carries are listed together
  and taken without an ask. CH-1 to CH-120 are frozen in `changelog/0.x.md`.
- **Adapt:** nothing.
- **Migrate:** nothing — `spry_baseline` still names a `CH-n`.

### Taken with the tool

- CH-122 · Pace shows what each step returned — the design review, the review at close and falsify,
  each with its cost beside what it found, in `pace --summary` and `/spry:pace`; a survivor a later
  run catches is kept as `caught — once survived; a test now notices it`, so falsify's return can be
  counted.

## 0.111.0 · 2026-12-08

### CH-123 · writ adoption leaves the plugin

- **Touches:** `process/from-writ.md` (removed), `process/setup.md`, `skills/adopt/SKILL.md`
- **Why:** the guide was 450 lines, 18% of all process, vendored to every project, and both writ
  projects are adopted. A project still on writ is adopted like any other codebase.
- **Adapt:** nothing.
- **Migrate:** delete `spry/process/from-writ.md`. Keep `spry/history/writ.md` and
  `spry/history/writ/`: `AGENTS.md`, *Built under writ* slices and code comments link them.

### CH-124 · Five rules that contradicted each other agree

- **Touches:** `process/testing.md`, `process/merging.md`, `process/chat.md`, `process/conflicts.md`,
  `process/interview.md`, `templates/slice.md`, `templates/spry.config.json`,
  `skills/pace`, `skills/retro`, `skills/memory-check`
- **Why:** the full suite ran unasked after a dependency change and at a merge without CI, though
  `test-all` runs only when a person asks; the default tone was 5 in one file and 7 in three;
  `task`, `bug` and `slice-plan` ran conflict checks no file listed them for; `gate.keep_going`
  was missing from the config template.
- **Adapt:** nothing.
- **Migrate:** nothing.

### CH-125 · `slices.pick` and `planning.review` leave the config

- **Touches:** `process/slicing.md`, `process/chat.md`, `process/setup.md`, `process/interview.md`,
  `templates/spry.config.json`, `skills/slice-open`, `skills/slice-plan`
- **Why:** two switches fewer. `slice-open` with no ID lists the first four ready slices and
  recommends none, as `ask` did; every new plan item is reviewed before `ready`, as `always` did.
- **Adapt:** a project that set `slices.pick: offer` now gets four rows and no recommendation; keep
  `offer` as a local process change in `slicing.md` if it matters.
- **Migrate:** remove `slices.pick` and `planning` from `spry/spry.config.json`; `check` warns while
  they are there.

### CH-126 · A conflict check that finds nothing is one line

- **Touches:** `process/conflicts.md`
- **Why:** most checks find nothing, yet each wrote a dated line of what it read and a line saying
  so, on every plan item and slice. Now such a section holds `None.`; `check` still sees that the
  check ran.
- **Adapt:** nothing.
- **Migrate:** nothing — the dated form is still accepted.

### CH-127 · `worktree list` shows what each worktree is doing; `watch`, `say` and the progress log go

- **Touches:** `tool/spry.py`, `process/slicing.md`, `templates/spry.config.json`
- **Why:** about 380 lines for a panel and a log; `say` was run twice in two projects. `worktree
  list` now shows what `watch` did — the claim, the slice's step, what the session is doing, the
  heavy-check lock — without a log. The commands that wrote the log still renew the claim.
- **Adapt:** nothing.
- **Migrate:** remove `progress` from `spry/spry.config.json` (`check` warns while it is there) and
  delete `.spry/progress/` in the main checkout.

### CH-128 · `install` writes the skills for `AGENTS.md` only

- **Touches:** `tool/spry.py`, `process/setup.md`
- **Why:** no project used `--agent claude`, `cursor` or `gemini`, and the one trial on another
  agent named process files by hand. `install` writes `spry/skills/` and the `AGENTS.md` list, which
  Codex and Cursor read; `--agent generic` still works.
- **Adapt:** nothing.
- **Migrate:** nothing.

### CH-130 · The tool, the skills and the process cite no CH

- **Touches:** `tool/spry.py`, `process/merging.md`, `process/slicing.md`, `skills/pace`
- **Why:** a warning, a rule or a step said which changelog entry made it, which tells the reader
  nothing they can act on. Each now says what is and what to do; the changelog and git hold when.
- **Adapt:** nothing.
- **Migrate:** nothing.

### Taken with the tool

- CH-129 · `owners --from-prs` goes — a one-time backfill of slice owners from pull request authors,
  run by both projects long ago; `link <slice> --owner <name>` sets a missing one.

## 0.112.0 · 2026-12-10

### CH-136 · Each design-review Blocker says whether it changed the plan

- **Touches:** `process/slicing.md` (*Plan* step 4), `tool/spry.py`
- **Why:** pace counted design-review Blockers but never whether one changed anything, so the step's
  return could not be read. Each Blocker's line now ends `→ <what the plan does now>`, or
  `→ unchanged: <why>`; pace counts the first kind. The review at close is shown as fixed and rejected.
- **Adapt:** nothing. A project that rewrote *Plan* step 4 keeps its wording and adds the arrow.
- **Migrate:** nothing — a Blocker line with an arrow already counts as a change; one without is
  left out of the count.

### CH-138 · The one-call flag counts only reads that could have gone together

- **Touches:** `tool/spry.py`, `templates/spry.config.json` (`pace.flags.lone_share`)
- **Why:** "one tool call a request" was on 94% of slices: nearly every request calls one tool,
  since an edit after a read, or a read of what a run printed, waits on the call before it. Only
  one read right after another could have gone in one call — 3–4% of requests in both projects. The
  flag now reads that share, and a shell line that only reads is named `Bash read`.
- **Adapt:** `pace.flags.lone_share` now compares the narrower share; its default goes from 0.9 to
  0.15. A project that set it sets it again, or drops it for the default.
- **Migrate:** nothing — summaries from before have no count, and get no flag.

### Taken with the tool

- CH-131 · `gate --fast` runs each `fix` first — every `fix` in `checks.fast` runs on the changed
  files before the fast checks, as `step --commit` already does, and the files it changed are
  named. In one project format went red 172 times across 99 slices with a `fix` set. The full
  gate still changes no file.
- CH-132 · `merge-ready` runs in the background — the `long_checks` hook refuses it in the
  foreground, as it does the full gate: when CI did not run it runs the gate itself, and with
  `--wait` it waits on CI. One project saw it hold a call for up to 8m36s, and run into the 10-minute
  limit when chained after a `git checkout`. `/spry:merge` starts it in the background.
- CH-133 · A green stamp counts in every worktree of the clone — the clone keeps its last 50 green
  fingerprints in the main checkout's `.spry/greens.json`, so the merge's gate run from another
  worktree, or on a branch checked out again, no longer reruns the tests on code that passed. Both
  projects reran the affected tests this way on 4 and 7 slices of one batch; pace called it a spry bug.
- CH-134 · `gh` is read and written as UTF-8 — as `git` already is. On Windows with Python 3.14 or
  earlier, a `→` in a PR body sent on stdin stopped the writer and `merge-ready` hung at the body
  refresh. A project that set `PYTHONUTF8=1` for this can drop it.
- CH-135 · pace counts a lost test only by the tool's own row — `caught at <ref>: this branch
  lost`, not any survivor whose reason says "caught at", which was counted as a lost test and not
  as accepted.
- CH-137 · Every spry update is a change point on the pace page — a config commit that changed the
  `spry` version is listed as `spry update`, even when more than five newer changes came after
  it. On a busy day connect's two update rows fell off the page.
- CH-139 · A full gate after a rebase is counted apart — the gate logs the branch's fork point, so
  pace counts a full gate that ran after the main branch came in as *full gates after a rebase*,
  not as the slice's second full gate. The flag "tests ran through the full gate more than once"
  then counts only gates after the slice's own changes.
- CH-140 · pace says what a slice wrote — document lines per 100 lines of code, and test lines per
  source line, from each slice's squash commit, so a slice's paperwork and its tests can be read
  beside its code. One reading of a file's kind — generated, test, document or source — serves
  both, and later counts that split a diff.
- CH-141 · pace counts the knowledge a slice read — the lines of `spry/knowledge/` its sessions
  read, by `Read` or a shell line that only reads, as *knowledge lines read*: what loading
  conventions by path is to be measured against.

## 0.113.0 · 2026-12-10

### CH-142 · A heavy run says how far it has got, in the status line

- **Touches:** `tool/spry.py` (`runs`, `statusline`, the gate and falsify), `process/setup.md` (step 4)
- **Why:** a full gate, falsify or `merge-ready` runs in the background and says nothing until it
  ends — often ten minutes or more — so a person waits blind, or asks and the agent guesses. Each
  now keeps `.spry/runs/<pid>.json` up to date: its step, *k of n*, about how long is left from the
  usual times in the step log, and whose run it waits on for the lock. `spry.py runs` reads them.
- **Adapt:** each person, once per clone: `python3 spry/tool/spry.py statusline --install` puts
  the runs in Claude Code's status line (`.claude/settings.local.json`, refreshed every 5 seconds;
  a status line already set runs first and is kept). `statusline --remove` takes it out. Or nothing:
  asked how a run is going, the agent runs `spry.py runs`.
- **Migrate:** nothing.

## 0.114.0 · 2026-12-10

### Taken with the tool

- CH-143 · `--before` runs the changed tests at the fork before any whole file — a control with
  `names` runs only those tests here, then by the names its changed tests had at the fork (a test
  the branch deleted or renamed among them). Missed there too, nothing was lost: `missed by the
  changed tests at <ref> too`, which `merge-check` passes. Noticed there, the whole files run here,
  and a kept test that still notices makes it `caught`. One slice's 301 controls, whole files for
  most, could not finish in a working day (#101).
- CH-144 · A run in pieces keeps the survivors it could not finish — one the time ran out on
  before `--before` checked it is recorded `pending`, which `merge-check` blocks, and the next
  piece checks only those of the controls with rows. Before, they got no row: each piece ran them
  from the start and was cut the same way (#101: 66 survivors, twice).
- CH-145 · A stopped falsify run records what finished — Ctrl-C or SIGTERM still restores every
  file, and now writes the finished controls' rows (`--record`) before it exits 130; a survivor
  `--before` had not checked is `pending`. Before, the stop returned before any row was written:
  18 finished controls were lost on one stop (#101).
- CH-146 · Falsify's estimate is kept per mode — a `--whole` run is logged as one, and the estimate,
  the lock's long-run slot and the status line's time left use the median of the same mode's runs.
  One median for both printed 9 seconds a control for a `--whole` run that took 70–150 (#101).

## 0.115.0 · 2026-12-10

### Taken with the tool

- CH-147 · A test whose name is on the line after `it(` is found — a formatter wraps `it(` once a
  call grows long or an options object (`{ timeout }`) joins it, and puts the name on a line of its
  own. No line of that test, from `it(` to its `);`, named it, so `--whole` ran its whole file: 3 of
  4 changed test files on one slice, about 5.7 hours against about 2 by name (#105).
- CH-148 · A comment or an imported name alone no longer changes every test — outside any test, a
  line that is only a comment (not a pragma such as `@vitest-environment`), or an ES import line that
  only adds or drops a name from a module the file imports on both sides, does not send `--whole` to
  the whole file. In connect's and pulse-v2's last 600 merges, such lines alone sent 35 and 68
  changed test files whole (#104).
- CH-149 · Coverage says when it ran the changed tests' files whole — with no coverage command by
  name for their runner (`coverage_named`, or `falsify.coverage.named`), `--whole`'s note counted the
  changed tests as run "by name" while their whole files ran, reaching more than they do. The note
  now names those files, and `check` warns about a runner that runs tests by name but not coverage.

## 0.116.0 · 2026-12-10

### CH-151 · `/spry:retro` is cut

- **Touches:** `skills/retro` (removed), `process/chat.md` (*Audience*)
- **Why:** never run in either project in the five weeks since it was built; `/spry:pace` and
  `/spry:memory-check` were each run alone. Its one join, a memory beside a pace finding, is a
  reading the person makes from the two reports.
- **Adapt:** nothing.
- **Migrate:** in `spry/process/chat.md`, *Audience*: "7 in `pace`, `retro` and `memory-check`"
  becomes "7 in `pace` and `memory-check`". With another agent, run `install` again, then delete
  `spry/skills/retro.md` if it is still there.

### Taken with the tool

- CH-150 · Nine reports and settings start only when you type them — `pace`, `tidy`,
  `test-review`, `memory-check`, `work-report`, `explore`, `test-scenarios`, `security-audit` and
  `tone` carry `disable-model-invocation`, so their descriptions leave every session (about 1,030
  tokens of descriptions to about 640). The model started them 8 times in both projects' transcripts.
  The slice and planning skills stay model-started: about 340 of their starts were wanted — a
  request in words, an answer to an ask, a subagent running a slice — against about 50 not asked for.

## 0.117.0 · 2026-12-11

### Taken with the tool

- CH-152 · Falsify keeps lines whose strings hold brackets — since CH-101 the check that a line can
  be deleted whole counted brackets inside a quoted string with spaces (`throw new Error("bad (x)")`),
  because a later pattern of the same name replaced the one meant for it; such lines were dropped
  from the draft as if a deletion would not parse.
- CH-153 · The tool is built from modules — `spry/tool/spry.py` is still one file, standard library
  only, but spry now writes it from its source in modules, and each part starts with a line
  `# module: <name>.py`, so a line of the tool says which part it is from. Nothing runs differently.
- CH-154 · `check` knows every config key — a key of `spry.config.json` spry never had, a typo
  usually, is an error naming the keys of its block; until now it was ignored without a word. A
  value of the wrong kind is a warning. Every key and its default is in one table in the tool.

## 0.118.0 · 2026-12-12

### CH-155 · Scenarios have IDs, cover criteria across stories, and the log names them

- **Touches:** `process/qa.md` (*Write them*, *Log a check*), `templates/checks.md`
- **Why:** a heading tied a scenario to its own story's criteria, so one end-to-end scenario could
  not say it checks a related story's too; every log row repeated the criterion, and a scenario had
  no ID to link to or name in a bug. From pulse-v2's testers (#114).
- **Adapt:** nothing.
- **Migrate:** nothing at once — `### AC-n · …` headings and logs with an `AC` column still read.
  Run `python3 spry/tool/spry.py qa-id S-<n>` on a story's `checks.md` the next time it is touched:
  IDs given, criteria moved to `**Covers**`, names kept, so old log rows still read.

### CH-156 · A scenario may be written in Gherkin

- **Touches:** `process/qa.md` (*Write them*: the steps), `templates/checks.md`
- **Why:** teams whose testers, POs and BAs read `Given / When / Then` could only write numbered
  steps, and `serve` showed a Gherkin block as plain text (#115).
- **Adapt:** nothing — numbered steps stay the default.
- **Migrate:** nothing.

### CH-157 · Scenarios start from testable criteria and look past one per criterion

- **Touches:** `process/qa.md` (the opening, *Write them*), `templates/checks.md`
- **Why:** scenarios written straight from the criteria copied each once as a happy path; a criterion
  with no unit or default got a scenario written to a guess, and expected results were read off the
  code (#116).
- **Adapt:** nothing.
- **Migrate:** nothing.

### Taken with the tool

- CH-158 · The QA page tells "a test proves it" from "nothing proves it" — a criterion with no
  scenario but a test citing it was left off *Needs scenarios* and shown nowhere, so a tester could
  not see it was never checked by hand; it now has its own list, folded, with its tests.
- CH-159 · An empty `checks.md` is no longer "no checks.md" — the QA page's story list decided by
  whether the file had scenarios, not whether it existed.

## 0.119.0 · 2026-12-12

### CH-162 · The agent reads fresh pages from `backlog` and `coverage`, not `view`

- **Touches:** `process/slicing.md` (*While building*: generated blocks)
- **Why:** `view` now writes a time range into `.spry/view/BACKLOG.md` (CH-161), a hint for people
  picking work up. An agent that read it could plan or cut a slice to the estimate.
- **Adapt:** nothing.
- **Migrate:** nothing.

### Taken with the tool

- CH-160 · `falsify --whole`: a changed helper names only the tests that call it — any change outside
  a test sent its whole file; now a function or constant at the left edge names the tests that call
  it, through other helpers, and anything else still falls back to the whole file (#107).
- CH-161 · A time range when picking work up, in `serve` and the local `view` — "about 1h30, likely
  1h–2h" on each slice of the backlog and on an item's page, from this clone's pace history; never in
  `status`, the committed backlog or any plan file, so it is never part of development (#112).

## 0.120.0 · 2026-12-12

### CH-164 · `/spry:update` keeps a project's own patches to the tool

- **Touches:** `process/updating.md` (§0, §5 *Tool*), `process/changing.md` (step 3),
  `process/contributing.md` (§1, §4), `process/setup.md` (§0: the tool recorded as shipped),
  `skills/process-change`
- **Why:** a tool change a project needed had two routes: contribute it and wait, or edit
  `spry/tool/spry.py` and lose the edit to the next update without a word. An edit is now saved as a
  patch and merged back on every update (CH-163).
- **Adapt:** nothing.
- **Migrate:** nothing. Skip: the project's `changing.md` still says never to edit the tool. Updates
  merge patches either way, since `/spry:update` reads the plugin's `updating.md`.

### Taken with the tool

- CH-163 · Patches a project carries to the tool — `patch save <name> --why` keeps an edit to
  `spry/tool/spry.py` in `spry/tool/patches/`; `patch apply`, run by `/spry:update`, puts a new release
  in place and merges each patch back with `git merge-file`, giving each a verdict (kept, partly
  upstream, upstream has it) and stopping on a conflict for `--continue`, `--drop` or `--abort`.
  `check` fails an edit not saved; a patched tool says so in `--version`, `status`, `check`,
  `vendor --diff` and serve's patches page (each patch's reason, upstream and diff), runs its own
  hooks, and names a patch that changes a check. With no record yet,
  `patch apply` refuses to overwrite a tool that differs from a plugin copy of its own version.

## 0.121.0 · 2026-12-12

### CH-165 · A warm runner for falsify, opt-in per runner

- **Touches:** `process/templates/spry.config.json` (`"warm": ""` in each falsify runner)
- **Why:** each control started at least one fresh test process, and a vitest process spends seconds
  before any test runs. A runner with `warm` keeps one process per runner, folder and slot; a group
  goes warm only where the plan runs it 4 times or more, and its self-check only loads a test file.
  It saves start-up, never the tests' own time: connect SL-633 301 s → 212 s and SL-710 42 s → 37 s;
  pulse-v2 SL-1278 155 s → 138 s and SL-1283 96 s → 87 s — the same results every time.
- **Adapt:** for each falsify runner whose `command` runs vitest 4 or later, offer a starting `warm`:
  `node {driver}` with the flags its `command` gives vitest (`--config …`, `--bail 1`), inside the same
  wrapper if it has one. Run `spry falsify warm-check --try '<line>' --runner <n>` first and show its
  line; write the `warm` only on a yes, as shown or edited. Leave cold a runner that warm-check says is
  cold, has its own `failed` pattern, or isn't vitest. Suggest running the next three slice closes'
  falsify with `--compare`: a control that differs turns that runner's `warm` off, and is worth
  contributing with both results.
- **Migrate:** nothing. A config without `warm` runs exactly as before.

### CH-167 · Experimental: on a warm runner, coverage chooses each control's test files

- **Touches:** `process/templates/spry.config.json` (`"experimental": []` in `falsify`)
- **Why:** a control ran every test file its criteria name, though most never run the line it
  changes. With `"map"` in `falsify.experimental`, a warm runner's baseline runs each test file once,
  alone, with v8 coverage; a control then runs only the files that ran its lines, and one that no file
  ran is `survived` without a run, said in the run's output. A line lcov does not list takes the
  nearest one above it and is never inferred unrun; a person's mutation, one that binds a name, a
  group whose tests start a process and `run --before` run every file. On connect's SL-633 and
  SL-710 and pulse-v2's SL-1278 it left nothing out and ran about as many files, with the same
  results under `--compare`: the files `suggest` names already run their lines. A trial, to be judged
  on more slices; pace's falsify line names the trials a run had.
- **Adapt:** where a runner runs warm and `@vitest/coverage-v8` is installed, offer `"map"` in
  `falsify.experimental`, and the next three slice closes' falsify with `--compare`; a control that
  differs takes `"map"` out again, and is worth contributing with both results.
- **Migrate:** nothing. Without `"map"` a run is as before; taking it out puts it back.

### CH-168 · Experimental: a file `globalSetup` loaded stays warm where it never ran the line

- **Touches:** `process/templates/spry.config.json` (`"experimental": []` in `falsify`)
- **Why:** a control on a file vitest's own process loaded — `globalSetup` and all it imports — ran
  cold, since that process keeps the file as committed. connect's integration `globalSetup` loads 588
  files and runs about 30% of their functions, so most integration controls ran cold for nothing. With
  `"fresh-by-run"`, the driver records its own process's coverage from before vitest starts and maps it
  through each module's source map; a control whose lines that process never ran stays warm. A line
  it cannot place counts as run. On connect it finds 34,473 lines across 587 of those files that
  `globalSetup` never ran; the slices measured had few integration controls on such files, so no gain
  is measured yet.
- **Adapt:** where an integration runner runs warm, offer `"fresh-by-run"` in `falsify.experimental`,
  with `--compare` for the next three closes, as for CH-167.
- **Migrate:** nothing. Without it a run is as before.

### Taken with the tool

- CH-166 · Pace's falsify line counts CPU — `cpu`, the seconds its test processes used (POSIX), so a
  change that shortens the wait by running more at once is told apart from one that does less work.

## 0.121.1 · 2026-12-12

### CH-169 · The tool works on Windows: configured commands run in bash

- **Touches:** `tool/spry.py`
- **Why:** on Windows, configured commands ran in cmd.exe, which runs no `a; b`, `$VAR` or `$(…)`,
  though commands are written for a POSIX shell. They now run in Git for Windows' bash; serve builds
  a page's generated blocks and reads a CRLF checkout; the whole suite passes on Windows, in CI.
- **Adapt:** on Windows, a command written for cmd.exe (`\` paths, `%VAR%`, `set X=… &&`, a `.cmd`
  script by bare name) is rewritten for bash — or, if the team keeps cmd.exe, each person sets
  `SPRY_SHELL=cmd.exe`. Nothing changes on macOS or Linux.
- **Migrate:** nothing.

## 0.122.0 · 2026-12-13

### CH-172 · Setup reads every stack profile a project uses

- **Touches:** `process/setup.md` (topic i, and the deploy-exclusion row), `process/templates/ci-github.yml`
- **Why:** a project with two stacks, such as a Python service beside a TypeScript app, got one
  stack's commands from setup; the rest was left to the developer. Setup now reads each profile the
  project uses, with one falsify runner per stack's test files, and each stack's build ignore and CI steps.
- **Adapt:** nothing.
- **Migrate:** nothing. Setup runs once: this matters to a project that runs the interview again, or
  adopts spry later.

### Taken with the tool

- CH-170 · A PR body too long to read gives its falsify table as counts — over 60,000 bytes, the
  *Falsify* section names the slice file and *For the reviewer* counts the rows the base branch
  misses too, then names up to 50 others; a 984-row `--whole` table made a 633 KB body GitHub would
  not store, and merge-ready blocked on it (contributed, #126).
- CH-171 · Stack modules — what spry knows of each stack's test runners, linters and package
  managers lives in one module per stack (`ts`, `py`, `go`, `rust`, `ruby`), and core names none;
  nothing a project sees changes, and the profiles, which aren't vendored, take their modules'
  names (`ts.md`, `py.md`); a saved patch to one of the moved tables stops `patch apply` with a
  conflict, to be redone in `stacks/<name>/stack.py` or `joined.py`.

## 0.123.0 · 2026-12-13

### CH-174 · The affected tests' retry can rerun only the files that failed

- **Touches:** `tool/spry.py`, `process/slicing.md` (the gate's retry rule)
- **Why:** a quiet retry reran every affected test, and only after a timeout: in pulse-v2 a red run
  that turned green cost a median 202 s, and most of those rescued a flaky test, not a timeout.
  With `tests.retry_files`, a red affected run that provably finished reruns only the files it named.
- **Adapt:** opt in with `"retry_files": true` under `tests` (`retry_max`, default 8, caps the
  files). It takes effect only when the run provably finished, so first check `tests.affected` is
  one pass: no `&&`, `||` or `;` in it or in the root scripts it names, and no `&&` or `||` in
  strings of a file it runs (pulse-v2: drop `&& pnpm test:statements` from
  `scripts/keep-first-run.ts` and add `pnpm test:statements` to `tests.always`); no bail; and pass
  `--continue` to turbo. spry cannot read every wrapper, so setting it declares the rest. Otherwise
  the gate keeps today's retry and says why. A rescued step's seconds hold both attempts, so its usual time rises a
  little; `pace` gains *Rescued by a retry*, the flaky files to fix.
- **Migrate:** nothing.

### Taken with the tool

- CH-173 · The step log reads vitest's per-file lines under a task runner — the project badge
  vitest prints with colour on (`✓  unit  src/a.test.ts`) and turbo's `@pulse/ui:test:` prefix,
  whose package folder now goes in front of the path: pace's *Test files picked* was empty in both
  pilots, and `gate --failed` resolved namesakes by their last part; from this release on the names
  in *Test files picked* and in `.spry/gate/last.json` are paths from the root.

## 0.124.0 · 2026-12-14

### CH-175 · Heavy runs queue for a slot by default, sized to the machine

- **Touches:** `tool/spry.py`, `process/templates/spry.config.json` (`checks.lock`),
  `process/slicing.md` (*Several sessions*)
- **Why:** the check lock was off unless a project asked for it, so a new project's sessions in two
  worktrees started their gates together and filled the machine. Both pilots had turned it on by
  hand, as `{"slots": 2, "long": 15}`.
- **Adapt:** a project with no `checks.lock` gets `{"slots": "auto", "long": 15}`: one slot for
  every 4 cores and every 8 GiB, the fewer, from 1 to 4; a run of 15 minutes or more, or of no known
  time, takes only the first slot. `"slots": "auto"` works in a project's own setting too. A project
  whose config says `"lock": false` (the old template's) keeps it off: change it to take the queue.
  A `lock` block with no `slots` now sizes itself instead of taking 2.
- **Migrate:** nothing.

### CH-176 · A full gate and falsify run pull in the main branch first

- **Touches:** `tool/spry.py`, `process/slicing.md` (*Close* step 1), `process/merging.md` (step 1)
- **Why:** main moves during the review, its fixes and falsify, and when it changed a file the slice
  changes, the merge sent the slice back to rebase and gate again: pulse-v2 ran 0.45 full gates a
  slice after a rebase since 0.119.0, connect 0.13.
- **Adapt:** nothing. A full `gate` and `falsify run` fetch the main branch and, when it changed a
  file the branch changes, rebase onto it before they start — then say to push with
  `--force-with-lease`. A conflict is undone and stops the run; a dirty tree or a failed fetch goes on
  without, and so does a rebase that fails for another reason (it is undone). The gate that stands in
  for CI on a PR's head tests that exact commit: `merge-ready`'s never rebases, and merging.md step 1
  now runs `gate --no-pull`. The step log marks a gate that rebased `pulled`.
- **Migrate:** nothing.

### CH-177 · A red gate keeps the first red's output until the next green

- **Touches:** `tool/spry.py`, `process/slicing.md` (*After a red gate*)
- **Why:** `.spry/gate/last.log` holds only the last red, so `gate --failed` or a second gate that
  failed another way — a flaky test, a busy machine — wrote over the output that started it.
- **Adapt:** nothing. `.spry/gate/first.log` keeps the first red since the last full green on the
  branch, and the gate's last line names it once a later run failed differently.
- **Migrate:** nothing.

### Taken with the tool

- CH-178 · The check lock hands out its slots in turn — a waiting run says its place in line, and
  a free slot goes to the run that has waited longest among those that may take it, from the
  `.spry/runs/` files, passing over a waiter that stopped polling; `runs` and the status line show
  each waiting run's place and when it should start, and which slot each running run holds. A wait
  is 0 when the slot was free at the first try.
- CH-179 · `gate --fast` goes to the background when it would wait for the check lock — the
  `long_checks` hook lets it run in the foreground while a slot it may take is free and wanted by no
  run ahead, and refuses it otherwise, as it does a full gate (#91's second half).
- CH-180 · The upkeep line says when the whole suite last ran — `whole suite last run 12 days ago,
  14m20s` — since nothing else runs it locally.

## 0.125.0 · 2026-12-14

### Taken with the tool

- CH-181 · `serve`'s backlog says when each row was added and since when a slice is at its stage — an
  *Added* column on every table, from the first commit of the row's file (kept across a rename), and
  `building · since 2026-12-14 16:37` on *In progress*, from the author dates on the slice's branch, so
  a rebase keeps them once the branch has a commit. Read from this clone's git history, so in `serve`
  alone: the committed backlog, `backlog`, `view` and `status` stay as they are.

## 0.126.0 · 2026-12-15

### CH-182 · `ci.mode`: CI runs `check` alone, and the local gate on the PR's head is the proof

- **Touches:** `tool/spry.py`, `process/templates/ci-light.yml` (new), `process/templates/ci-github.yml`
  (its header), `process/templates/spry.config.json` (`ci.mode`), `process/merging.md` (step 1, step 8),
  `process/setup.md` (topic i, the workflow row)
- **Why:** the template's CI installs every dependency and runs the tests on each push, each PR and
  nightly. Both pilots ran out of free minutes with it, and cut it down by hand (connect's
  `spry.yml` runs only `check --base`). Then each merge asked the person to accept CI that did not
  run (CH-15), though the local gate had already run the tests on the PR's head.
- **Adapt:** set `"ci": {"mode": "light"}` and change the jobs inside your existing `spry.yml`,
  **never replacing it**. Keep its pinned action SHAs, `permissions`, timeouts, branches and comments,
  and leave any workflow spry did not write as it is. Under `light`, a pull request runs
  `check --base` and a push to the main branch runs `index` and `issues --sync` — one job, no install,
  as in `templates/ci-light.yml`. A push job that commits the tables under a ruleset bypass keeps
  doing so. `off` writes no workflow; `full` keeps today's template, for a paid plan or a public
  repository.
- **What the tool does:** `merge-ready` takes the gate on the PR's head as the proof under light or
  off. The `!` line, the person's accepting it, and `--ci-local` are gone. A check light runs
  that is red or pending still blocks. `merge-finish` refuses under light or off unless the PR's head
  has a green gate: its `spry/gate` status (CH-185) or this clone's green stamp for that code. The squash commit's trailer reads
  `CI: ci.mode light; gate green locally at <sha>`. Once the main branch gained code under the PR,
  `merge-finish` says to run `/spry:test-all`. The upkeep line in `status` says when the whole suite
  is due (7 days or more) under light or off. Setup asks for the CI plan and the repository's
  visibility, and picks the mode from them.
- **Migrate:** nothing. A project with no `ci` key reads as `full`, as today.

### CH-183 · The floor guard: `check --base` refuses a floor the branch lowered, unless the work order names it

- **Touches:** `tool/spry.py`, `process/slicing.md` (*Plan* step 2, `Steps`)
- **Why:** falsify proves that a slice's tests notice its guards. It cannot see a floor lowered
  beside them. An `@ts-ignore` or `# noqa` added to quiet a checker, a test file deleted or left with
  no assertion, coverage lowered from 80 to 60, `strict` set to false: until now each passed without
  a word, or as a `!` a person might skim at the merge.
- **Adapt:** nothing in config. A step that must do one of these says so in a line under it,
  `allow: <file> <what>` — for example `allow: src/sdk.ts @ts-ignore — the library ships no types`.
  `check --base` then lets it through as a warning. A project with its own rule for suppressions can
  drop it.
- **What it refuses, from the diff alone:**
  - a new blanket suppression, read from each stack module: `@ts-ignore`, `@ts-nocheck`, a
    file-wide `eslint-disable` with no reason, a bare `# noqa` or `# type: ignore`, a bare `//nolint`,
    a crate-wide `#![allow(` with no reason. Coverage and mutation ignores are always refused:
    `istanbul ignore`, `c8 ignore`, `Stryker disable`, `pragma: no cover`, `:nocov:`. A narrow
    exception is the linter's own record, and passes: one line with its rule named
    (`oxlint-disable-next-line no-await-in-loop -- why`), `# noqa: E501`, `@ts-expect-error`. So
    does a suppression the same diff removes elsewhere, or one only quoted in a comment. Run over
    the pilots' slices merged since 2026-11-15, the guard refused 1 of 238 in connect (a new patch)
    and 2 of 405 in pulse-v2 (a deleted test file, one of them a tidy split, which CI lets through).
    Refusing every suppression would have stopped 94 and 102 of them, nearly all on
    `oxlint-disable-next-line <rule> -- <reason>`. Documents and generated files are not read for
    suppressions (`checks.docs`, `checks.generated`): a document may name one;
  - a test file deleted (a renamed one is not, nor one whose code went with it), or left with no
    assertion;
  - a threshold lowered in a checker's own config file: a coverage number down, a strict switch
    turned false, a rule's severity cut from `error`, or the file deleted with it. The files are
    named by each stack. A setting moved into another of them — `strict` into the
    `tsconfig.base.json` that `tsconfig.json` extends — went nowhere;
  - a new or changed `spry/tool/patches/` file, since a patch can change a check.
- **Let through:**
  - what the work order names;
  - migrations;
  - a `chore(spry): update` branch, except a patch;
  - the tests a tidy or test-review task's slice deletes or empties.
- **Where it runs:** CI's `check --base` finds the slice from the PR's branch (`GITHUB_HEAD_REF`),
  and `merge-ready` runs it too. Each run that finds something is logged, and `pace` shows the count
  under *Floor guard*.
- **Migrate:** nothing.

### CH-184 · `hooks` is one list of the hooks that are on

- **Touches:** `tool/spry.py`, `process/templates/spry.config.json` (`hooks`), `process/setup.md` (*Finish* step 5)
- **Why:** nine booleans, each `true` in both pilots, where one list says the same. A name typed wrong
  under the object was an error about an unknown key, not a hook that stayed off.
- **Adapt:** nothing.
- **Migrate:** in `spry/spry.config.json`, replace the `hooks` object with the list of the names
  that were `true`, in the same order — `check` prints the exact list to write. For all nine:
  `"hooks": ["session", "link_fields", "cited_criteria", "check_edit", "merge", "check_stop",
  "step_commit", "session_end", "long_checks"]`. The object still works until then, with a warning.
  A name no hook has warns too. **First, every plugin on the team at 0.126.0 or later:** an older
  plugin's hooks read `hooks` as an object, and with the list each of its hooks fails and is off.

### Taken with the tool

- CH-185 · A full gate posts its result as the `spry/gate` commit status — through `gh api`, on HEAD,
  when the tree is clean and the commit is on GitHub: `success` or `failure`, and how it went
  (`local gate green in 4m12s`). It costs no CI minutes, shows on the pull request, and
  `merge-ready` reads it: a green one on the PR's head stands for the gate, so a closer on another
  machine does not run it again. `publish ready` posts it once the close's commit is pushed, since its
  gate runs with the slice file still uncommitted. It is not counted as a CI check: under
  `ci.mode: full`, a PR whose CI never started is still *not run*, and a red local gate does not make
  green CI red. A status is a record, not a lock — anyone with write access can
  post one. `SPRY_GATE_STATUS=off` turns it off.
- CH-186 · Light reads what the branch changed, not only where — a new dependency in a manifest a
  stack reads (`package.json`, `pyproject.toml` or `requirements*.txt`, `go.mod`, `Cargo.toml`,
  `Gemfile`), a dropped column (`DROP COLUMN`, `remove_column`, …), a changed contract file
  (`.proto`, OpenAPI, GraphQL, Avro) or a public declaration removed or changed in code (TypeScript's
  `export`, Go's capitalised names, Rust's `pub`) makes a level-0 slice not light, whatever
  `slices.light.never` says. A body, a value or a new export does not.
- CH-187 · `spry config --explain [KEY]` — each key the config sets, its value, its default when it
  differs and what it means, from the one schema; `hooks` lists every hook, on or off; a key spry
  never had is said so (and `check` refuses it), a retired one warns until it is removed. `KEY`
  narrows to one key, set or not, and a key typed wrong names the ones near it; `--all` adds every key
  left at its default.
- CH-188 · `check --base` refuses a migration number taken twice — a migration the branch adds whose
  number another in its folder has under another name, the base's or another the branch adds,
  before the merge shows it.
  Merged, such a pair makes the runner refuse to load, or run one and skip the other. A migration
  is any file or folder under a `migrations` or `migrate` folder named `<number>_<name>`:
  `0042_add_due.sql`, a 14-digit stamp, Laravel's `2024_01_01_000000_x.php`, Diesel's
  `2024-01-01-000000_x/`. An `.up` and a `.down` of one name are one migration. A pair already on
  the base is history (Django keeps both after `makemigrations --merge`), and an applied migration
  is not renamed, so it is never refused. Both pilots built this by hand; connect can drop its
  `migrations:numbers` script.

## 0.127.0 · 2026-12-15

### CH-189 · `### Choices taken` in the slice template, listed in the merge ask

- **Touches:** `tool/spry.py`, `process/templates/slice.md` (`### Choices taken`), `process/slicing.md`
  (*When to stop and ask*, *Plan* step 2), `process/merging.md` (step 6), `process/reviewing.md` (§4,
  what the merge will ask about)
- **Why:** a person decides three things: the criteria, the merge, and anything hard to undo.
  Everything else the agent decides alone, and nothing showed those choices to the person who
  owns the merge. Both pilots added the section by hand, for catch-up mode, and wrote it in every
  slice: 588 slices in connect (median 4 choices, up to 18) and 966 in pulse-v2 (median 2). 1,391
  choices were taken alone, against 72 asked. `pace` already counts the section.
- **Adapt:** the section follows `### Conflict check`; the design review, added at open, still comes
  after it. Each choice made without
  asking, because it is easy to undo: what was chosen, the option not taken, the line that decided
  it, or "None.". A project that already has it keeps its own, with the plugin's guide text and
  without "catch-up mode only".
- **What the tool does:** `merge-ready` lists the choices before its `ready — ask` line, one a line,
  wrapped lines joined, and the ask says it carries them. "None." lists nothing, bulleted or not. A
  review's *fix, then merge* answer covers the choices only when its report named them.
- **Migrate:** nothing. A slice with no section shows no choices.

### CH-190 · The design review always runs; `slices.design_review` is gone

- **Touches:** `tool/spry.py`, `process/slicing.md` (*Open*, *Plan* step 4),
  `process/templates/spry.config.json` (`slices.design_review` removed)
- **Why:** both pilots turned it on, and it pays. In connect, all 57 answered design-review
  Blockers changed the plan, each before any code. It is the one reading of a plan another session
  builds from. Off by default, a new project never got it.
- **Adapt:** nothing. `/spry:slice-open` reads the work order with a new agent, as `/spry:slice-plan`
  always has; a light slice is still not read before the code.
- **What the tool does:** `merge-check` warns when a slice that is not light has no
  `### Design review`, whatever the config says; `check` warns that `slices.design_review` is gone
  until it is removed.
- **Migrate:** remove `design_review` from `slices` in `spry/spry.config.json`. With it off until
  now, a slice planned before the update shows a `!` at its merge, for the person to accept.

### CH-191 · The close review posts Blockers and Shoulds; Nits go in one collapsed list

- **Touches:** `tool/spry.py`, `process/reviewing.md` (§4, §5, §5a step 2), `process/slicing.md`
  (*Close* step 5, the count line), `process/templates/slice.md` (`### Review`'s guide)
- **Why:** the close review found 2,692 Nits in the two pilots' closed slices: 1,180 of connect's
  1,965 findings and 1,512 of pulse-v2's 2,386. Each was an inline comment, a line in the report and part
  of the ask. As a share of the findings it was the largest, and the one that changed least.
- **Adapt:** a review's body is one line, then any Nits in one
  `<details><summary><n> Nits</summary>` list, each with its `path:line` and fix. Inline comments are
  for Blockers and Shoulds. The author applies a Nit when it is certain and local, or leaves it,
  without an ask. The count line keeps the Nits apart:
  `- <n> Blocker, <n> Should — <n> fixed · <n> Nit`, where `fixed` counts Blockers and Shoulds.
- **What the tool does:** `review-check` refuses an inline comment that starts as a Nit (`Nit:`,
  `**Nit**`, `[nit]`, `Nits:`, `Nitpick:`). `merge-check` and `pace` print the counts in the new shape. `pace` and `merge-check` read both count lines. A Nit kept apart is never
  counted as rejected. In the old line, `fixed` counted Nits too, and it reads as before.
- **Migrate:** nothing. Closed slices keep their lines.

### CH-192 · One reviewer for a slice of up to `slices.steps.one_reviewer` steps (3)

- **Touches:** `tool/spry.py`, `process/reviewing.md` (§2, §3a), `process/slicing.md` (*Close* step 5),
  `process/templates/spry.config.json` (`slices.steps.one_reviewer`)
- **Why:** a slice of two steps had three reviewers, and one of three steps had four. The close review
  was 3.3 and 2.7 agents a slice, 12–15% of the spend, and each agent reads the work order again.
  With 3 steps or fewer, one reader sees every seam from both sides. Of the slices built in steps,
  that is 75% in connect and 78% in pulse-v2. Had this rule applied to their closed slices, it would
  have started 328 fewer agents in connect and 482 fewer in pulse-v2.
- **Adapt:** `slices.steps.one_reviewer` in `spry/spry.config.json`, 3 when absent. `1` keeps one
  reviewer a step.
- **What the tool does:** `step SL-<n> --ranges` prints `<k> steps · one reviewer reads the whole diff`
  when the slice has that many steps or fewer. The line gives the whole diff's command, then each
  step's commit for a fix's `--fixup`. Above the number it prints a range a step and the seams, as
  before. A slice that outgrew light tells its one reviewer to run the design review's checks too.
  A step not committed yet is named. `pace`'s review-agent flag allows one agent a step only above
  the number.
- **Migrate:** nothing.

### CH-193 · One fix wave after the close review

- **Touches:** `process/reviewing.md` (§2, §5a step 4), `process/slicing.md` (*Close* step 5),
  `agents/reviewer.md` (the re-review)
- **Why:** a review after fixes read the whole slice again. What it found started another round, with
  no rule for when to stop. A finding outside the slice's criteria grew the slice: one of
  Superpowers' tasks went from 25 tests to 62 that way (#2112).
- **Adapt:** the accepted findings are fixed once, then one re-review by a new agent reads only the
  findings and the fixes' diff (`git diff <the head reviewed> HEAD`). It says which findings still
  stand and what the fixes broke. What stands after it goes in the merge ask or becomes a follow-up
  item, and there is no second round. A finding outside the criteria the slice covers becomes a task
  or bug at once, not more tests in this slice. The re-review's own count line under `### Review`
  counts only what the fixes broke. A finding it says still stands comes off the first line's
  `fixed`, so no finding is counted twice. The `spry:reviewer` agent knows the re-review as a kind of its own.
- **Migrate:** nothing.

### Taken with the tool

- CH-194 · The `pace` skill is 64 lines, from 95 — *Flags, counted* says what each flag reads as: a
  `note` on one slice, a `finding` on several, and **finding: not being read** on more than a third,
  so the skill no longer explains it. Every judgment the skill made, it still makes, more tersely,
  and it names `slices.steps.one_reviewer` among the ways to narrow a review that returns little.

## 0.128.0 · 2026-12-15

### CH-195 · Pin before change: a bug's `What must keep working`, and the design review asks where each guard lives

- **Touches:** `tool/spry.py`, `process/templates/bug.md` (`## What must keep working`),
  `process/slicing.md` (*Plan* step 2 `Tests`, step 4's fifth check, *Close* step 3)
- **Why:** a fix that changes behaviour no test covers is where brownfield code breaks most, and
  nothing asked what the fix must leave alone. Kiro's bug specs ask it; falsify already proves a pin
  can fail. A guard deep in a route or a job costs a slow test to reach. The design review asking
  where each new guard lives is what makes a falsify control cheap, before the code exists.
- **Adapt:** a bug gains `## What must keep working`: one to three lines, `- K-1 · <behaviour>`. Its
  fixing slice pins each with a test named `B-<n>/K-<k>` before changing the code. Any slice that
  changes behaviour no test covers starts with a test of what the code does today. The design
  review's fifth check: where each new guard lives, and which test reaches it.
- **What the tool does:** `merge-check` says `B-<n>/K-<k> pinned` for each line a test names, and
  warns on one no test names, for QA to check by hand.
- **Migrate:** nothing. A bug without the section is read as before.

### CH-196 · `checks.baselines`: the floor guard refuses a tool's ratchet that rose

- **Touches:** `tool/spry.py`, `process/templates/spry.config.json` (`checks.baselines`),
  `process/slicing.md` (*Plan* step 2, the `allow:` rule)
- **Why:** both pilots hold their upkeep tools to today's counts through the tools' own baseline
  files: `.jscpd-baseline.json` in both (`--fail-on-new-clones`), and pulse-v2's
  `scripts/unused-baseline.json`. A branch that regenerates one lets every new clone through, and
  the tool that reads it never says so. Since 2026-11-15 that happened in three merged slices:
  connect's SL-797 and SL-802 each added a clone, and pulse-v2's SL-1160 added a clone and six
  unused exports.
- **Adapt:** list each tool's ratchet file in `checks.baselines`, for example
  `[".jscpd-baseline.json", "scripts/unused-baseline.json"]`. The files keep their format, and the
  tools keep reading them; nothing moves. A step that must raise one names it in
  `allow: <file> <what>`.
- **What the tool does:** `check --base` and `merge-ready` compare the file's entry count at the
  fork and at the head, and refuse a rise. The count covers JSON keys, array elements and numbers,
  or lines in a text file. A clone tool keys its entries by a hash of the code, so a clone that only
  moved returns under a new key; the count, not the keys, is what may not rise. Counting new keys
  would have refused 32 of connect's 37 changes to its clone baseline, most of them slices that
  removed clones. A baseline the branch creates is being set up, and passes, as does a
  `chore(spry): update` branch. A number counts only in an object whose values are all numbers, so a
  date or a line number beside other fields is not a count.
- **Migrate:** nothing. With no `checks.baselines`, nothing is read.

### CH-197 · Falsify by coverage: a guard no test reaches is recorded, never run

- **Touches:** `tool/spry.py`, `process/slicing.md` (*Close* step 6)
- **Why:** until now coverage picked guards only for a branch that changed only tests (`--whole`).
  On every other slice, each drafted guard ran its tests to learn what one coverage run can tell:
  that no test ever executes the line. Those guards are the gaps falsify exists to find. Falsify
  took 14 seconds a control in both pilots, and connect's survivors became tests 15 times in 10,996
  controls.
- **Adapt:** nothing in config. Both pilots set `falsify.coverage`, or coverage on their runners,
  already. A project without it drafts as before.
- **What the tool does:** `falsify suggest` runs the test files that could notice the drafted guards
  once, with coverage, in a scratch tree at HEAD. It marks each guard none of them ran
  `"unreached": true` — only a line lcov records with no hit, since lcov names only the line a
  statement starts on, and a wrapped condition's second line is never named. `falsify run` records
  those rows `survived — no test reaches it` without running anything; the rest run as before. A
  coverage run that exits non-zero, writes no lcov or reports no line reached marks nothing.
  `merge-check` blocks the row until a test reaches the guard (delete `"unreached": true` and run
  again) or a person writes the reason after the note: `survived — no test reaches it; <why>`.
- **Migrate:** nothing.

## 0.129.0 · 2026-12-15

### CH-198 · The Falsify table moves to `SL-<n>.falsify.md`

- **Touches:** `tool/spry.py`, `process/templates/slice.md` (`### Falsify`), `process/slicing.md`
  (*Close* step 6)
- **Why:** the table was the longest part of a slice document: 37 of its 179 lines in connect,
  14 of 124 in pulse-v2. A reader of the slice wants the count; the rows are for whoever fixes a
  survivor. Each re-run also rewrote the slice file, so a merge of two pieces of a falsify run
  touched the work order.
- **Adapt:** the slice template's `### Falsify` keeps its guide line and loses the empty table. A
  project with its own template takes the guide line, or keeps its table: the tool reads both.
- **What the tool does:** `falsify run --record SL-<n>` writes the table to `SL-<n>.falsify.md`
  beside the slice, and the slice's `### Falsify` holds one line: `- 12 controls: 10 caught, 2
  survived — the table: [SL-12.falsify.md](SL-12.falsify.md)`. A slice whose own table already has
  rows keeps it there. `merge-check`, `pace`, the PR body (the table itself) and every reader of
  the table read the sidecar when there is one. `check` reports a sidecar with no slice beside it.
- **Migrate:** nothing. Closed slices, and slices already recorded, keep their tables.

### CH-199 · Guards that survive on the main branch are listed once and not drafted again

- **Touches:** `tool/spry.py`, `process/testing.md` (*Test review* steps 2, 4 and 5), `spry/baseline.json`
  (new, written by the tool)
- **Why:** a survivor that also survives where the branch began (`survived at origin/dev too`) is a
  gap older than the slice: no test noticed it before either. The pilots had 275 such rows in
  connect, each accepted by hand at a merge, and the same guards were drafted and run again whenever
  a later slice touched their lines. 746 rows in connect and 1,017 in pulse-v2 name untested
  guards, and pulse-v2 treats each as a follow-up test's.
- **Adapt:** nothing. The file is written by `falsify run --record`, and committed with the slice.
- **What the tool does:** `falsify run --record SL-<n>` lists each `survived at <ref> too` control in
  `spry/baseline.json` under `survivors`, keyed by file and line, with the slice that found it. It
  drops entries whose line has left its file. One entry a line, sorted by key, so two slices rarely
  touch the same lines. `falsify suggest` leaves listed guards out of the draft and says how many.
  `merge-check` passes the row as a gap older than the slice, when its key is listed, instead of
  asking a person to accept it. A listed guard a later run catches leaves the list. *Test review*
  offers a test for each listed guard in its scope, and its `--whole` draft keeps them, to prove it.
- **Migrate:** nothing. Rows already accepted stay as they are.

## 0.130.0 · 2026-12-15

### CH-200 · The lean work order: steps hold contracts and their tests; `### Covers`, `### Tests` and `### Follow-ups` go

- **Touches:** `process/templates/slice.md`, `process/slicing.md` (*What a slice is*, *Plan* steps 2,
  4 and 6, *Test kinds*, *Build* steps 3–5, *While building*, *Close* steps 2, 4, 6 and 8, *Slices side
  by side*, *Worktrees*, *IDs and claims* — the last ones only reworded, to keep the file in its
  budget), `process/testing.md` (*Test review* step 2), `process/setup.md` (*Adopt* survey),
  `skills/test-review`, `tool/spry.py`
- **Why:** `### Steps` and `### Tests` together were 43 lines of a 179-line slice in connect and 28
  of 124 in pulse-v2, much of it the implementation in English, which the diff shows again. `###
  Covers` restated the front-matter, and the test kinds `test-review` merges after the fact were
  never asked about while the plan was still cheap to change.
- **Adapt:** new slices use the template's sections: each step's bullet is a file's contract (the
  names and shapes it adds, the code it builds on), and a test file is a file of its step, with its
  criterion, layer and what it joins. A rule only one file could break goes in its step; one the
  whole slice could, in `Must not`. The five test kinds move from `testing.md` into slicing.md's
  *Test kinds*; the design review refuses them, and its sixth check searches the code for each name
  the plan would define; a re-implemented helper or a test of one of those kinds is a Should. The
  reviewer is given *Test kinds*. Follow-ups are named under `What changed`. A project with its own
  slice template or *Plan* wording takes these sections, or keeps its own: the tool reads both, and
  `brief` leaves *Test kinds* out of a slicing.md that has none.
- **What the tool does:** `brief --as slice-plan` and `--as slice-open` include *Test kinds* when
  the project's slicing.md has it.
- **Migrate:** nothing. Closed slices keep their sections; a slice already planned keeps its shape
  until it is opened, and is written in the new one from there.

### CH-201 · `init` and `adopt` ask where shared code lives

- **Touches:** `process/setup.md` (§2 topic i, *Adopt* survey), `process/tidying.md` (§5)
- **Why:** where a package keeps the code its parts share was recorded only at the first tidy, after
  the copies it would have stopped were written; copy #2 is cheaper to stop than copy #53 to merge.
  Neither pilot has the line: connect's repository layout names one shared package, pulse-v2 none.
- **Adapt:** nothing. Topic i asks it, and `adopt` offers what its survey found.
- **Migrate:** write `spry/knowledge/conventions/shared-code.md` (`/spry:record`) when no convention
  says it: a line a package — where its helpers, types and test fixtures live — from what exists,
  with `applies_to` naming the package's folders. The design review's search for a re-implemented
  helper reads it.

### CH-202 · The size caps count code, not tests

- **Touches:** `tool/spry.py`, `process/slicing.md` (*Split* step 3, *Light*), `process/templates/spry.config.json`
- **Why:** with 0.76 test lines a source line in connect and 0.95 in pulse-v2, a cap on every line
  halves the code a slice may hold, and pushes against writing tests. Both projects raised
  `slices.steps.max_lines` to get room, connect to 2,500 and pulse-v2 to 1,500.
- **Adapt:** a cap set on every line holds about twice the code once tests are left out. To keep
  the share of slices over it that you have today, connect sets `slices.steps.max_lines` to about
  1,400 in place of 2,500, and pulse-v2 to about 900 in place of 1,500. Measured on the merged
  slices: 69 of 348 in connect were over 2,500 lines with tests, 75 over 1,250 without; in pulse-v2,
  34 of 398 over 1,500 with tests, 27 over 1,000 without. `slices.light.max_lines` stays at 300 and
  now lets through slices whose code, without tests, is under it: 190 of connect's 348 rather than
  131, and 283 of pulse-v2's 398 rather than 214. Lower it if that is too many.
- **What the tool does:** `slices.steps.max_lines`, `slices.steps.step_lines` and
  `slices.light.max_lines` leave out the files `tests.match` names, as they left out documents and
  generated files; each size says so: `3 lines of code changed (tests not counted)`. `pace`'s light
  count reads a slice of tests alone as no code. `pace` dates
  its light-against-full comparison at the commit that took this release: slices before it were
  light by every line, slices after by code alone, and each side gets its own table.
- **Migrate:** nothing.

### CH-203 · A run-time ceiling a test file: `tests.file_seconds`

- **Touches:** `tool/spry.py`, `process/templates/spry.config.json` (`tests.file_seconds`),
  `spry/baseline.json` (`slow_tests`, written by the tool)
- **Why:** connect's slowest integration test file is 6,025 lines, and it is the file every falsify
  run in its area pays for. A file is cheap to split while it is small; nothing said when one
  crossed the line, so each slice added a little more.
- **Adapt:** set `tests.file_seconds` to the time a test file should stay under, for example 60;
  it needs `tests.junit`, and a report that names each case's file — a `file` attribute (jest-junit:
  `addFileAttribute`), a path in `classname`, or pytest's dotted module. Then run `spry.py tests
  --hold` once, after a full run, and commit `spry/baseline.json`: the files already over it are held
  at today's time.
- **What the tool does:** `merge-check` reads the last JUnit report and warns on each test file the
  branch touched that took longer than the ceiling — a warning, never red, since run time moves with
  machine load. A file `tests --hold` listed warns only once it runs a fifth longer than its held
  time; a new file meets the ceiling itself. `tests --hold` writes the list again whole, so a file
  split under the ceiling leaves it. With no report (CI, a fresh checkout) it says it did not check.
  A `spry/baseline.json` it cannot read is never written over.
- **Migrate:** nothing. Unset, or 0, nothing is read.

## 0.131.0 · 2026-12-15

### CH-204 · Patterns: a shape code of one kind repeats, with an ID and the file that shows it

- **Touches:** `process/templates/pattern.md` (new), `process/templates/slice.md` (*Steps* guide),
  `process/slicing.md` (*Plan* step 2), `process/merging.md` (step 6), `process/recording.md`,
  `process/compacting.md` (routing table), `skills/record`, `tool/spry.py`
- **Why:** a work order wrote out the same shape again and again — a repository with its audit row,
  a route with its contract test — because nothing could be named and pointed at. A convention
  holds rules; it has no exemplar, and no step can say it follows one.
- **Adapt:** a pattern is `spry/knowledge/patterns/P-<n>-<slug>.md`, made with `spry.py new
  pattern --title "<the pattern>"` (`/spry:record pattern`): at most 15 lines — when it applies, the
  `exemplar` file, the test shape, the guards. A step's bullet cites the `P-n` it follows. The merge
  ask may offer a shape the next slice should repeat as a pattern, on its own line beside the choices
  taken; nothing is written unasked. A project with its own slice template or merge ask takes these
  lines, or keeps its own.
- **What the tool does:** `ids.pattern` is `P` by default; `new pattern` takes the next number, on
  the main branch with `mint: main`, as `new decision` does. `check` refuses a plan item not yet closed that
  cites a `P-n` with no pattern — a number past the newest pattern's is not read as a citation, nor
  is a code span holding more than the ID, so `ECDSA P-256` stays a curve — and a pattern whose
  `exemplar` is gone; it refuses two types that share an ID prefix; it warns on a pattern with no
  exemplar, and past 15 lines. `pace` counts the patterns each slice cites (*patterns cited*) and
  lists the ones no slice shown cites, to rewrite or remove. A folder index the tool writes no longer
  keeps its template's guide, which `check` refused.
- **Migrate:** nothing. A project whose IDs already use `P` for another type keeps it: patterns take
  `PAT` until `ids.pattern` names a prefix of its own.

### CH-205 · A test map for each package

- **Touches:** `process/templates/test-map.md` (new), `process/recording.md`, `skills/record`, `tool/spry.py`
- **Why:** where a package tests what — which layer, on which fixture — was learned again by each
  session from the test files, and a step named a layer the package does not test at.
- **Adapt:** `spry.py new test-map --title "<package folder>"` writes
  `spry/knowledge/conventions/test-maps/<package>.md`: one row a layer — what it proves, its
  fixture, an example file — with `applies_to` set to the package's folder. Write one for each
  package with tests, from the tests it has.
- **What the tool does:** `new test-map` makes the page, named for the whole package folder, and the
  conventions and test-maps indexes when they are missing. A step names its test file's layer from it.
- **Migrate:** nothing.

### CH-206 · Conventions and patterns found by the files a slice touches

- **Touches:** `process/slicing.md` (*Plan* steps 1 and 3, *Build* step 2), `process/recording.md`, `tool/spry.py`
- **Why:** a session read the conventions index and guessed which pages applied; connect has 144
  convention pages and pulse-v2 43. Every page already names the files it governs, or should:
  `applies_to` was in the template, and nothing read it.
- **Adapt:** *Plan* step 1 reads the pages the brief lists, and *Build* step 2 the same, in place
  of "every knowledge file the change could touch"; once the steps name their files, *Plan* step 3
  runs `brief SL-<n> --guides` for the pages they add. A project with its own slicing.md takes these
  lines, or keeps its own.
- **What the tool does:** `brief --as slice-plan`, `slice-open` and `slice-build` add *Conventions
  and patterns for these files*: each convention page and pattern whose `applies_to` matches a file
  the slice's steps name — before the steps exist, the files its parent's other slices and its
  `related` items name — and every page that names no `applies_to`. `check` warns on a convention
  page or pattern with no `applies_to`, and on a glob that matches no tracked file. A glob may be
  quoted and may hold `{ts,tsx}`. `brief --guides` prints the list alone.
- **Migrate:** give each convention page `applies_to`, as globs of the files it governs: pulse-v2
  has it on 9 of its 43 pages; until then the other 34 are listed for every slice. connect has it on
  all 144.

## 0.132.0 · 2026-12-15

### CH-207 · `/spry:new`: a new app shaped from an idea in one interview

- **Touches:** `skills/new` (new), `process/quick.md` (new), `process/interview.md`, `process/conflicts.md`, `tool/spry.py`
- **Why:** a small new app went through `init`, then `milestone`, `feature` and `story` one at a
  time, each with its own conflict check and review, before a line of it could be built. Nothing
  took a person from an idea to a spec that builds, the gap Spec Kit, Kiro and BMAD fill.
- **Adapt:** nothing in a project already set up: `/spry:new` is for a new one. `/spry:new "<idea>"`
  sets spry up as `init` does, asking only for the stack, then one interview writes the idea, one
  milestone `v1`, its features, their stories and a convention page for each module boundary. The
  whole spec gets one conflict check, one review by one agent and one approval, which takes every
  story `ready`. What `init` would have asked is listed after, with its defaults. From there the
  project is a full spry project, built with the slice skills.
- **What the tool does:** `check` reads two story keys `/spry:new` writes beside `blocked_by`.
  `areas` names, by file name, the convention pages a story is expected to touch, and each must
  exist until the story is done. `critical` names the criteria whose break loses data, money or
  access, or breaks the core flow the idea names, and each must be one of the story's, not struck
  through.
- **Migrate:** nothing.

### CH-208 · `patch apply` as setup and update write it runs

- **Touches:** `process/setup.md` (§0), `process/updating.md`
- **Why:** both told the agent to run `spry.py patch apply --root .`, which the tool refuses:
  `--root` goes before the command. An agent following them hit an error at set-up and at every update.
- **Adapt:** nothing.
- **Migrate:** in a project's own `setup.md` and `updating.md`, write `spry.py --root . patch apply`.

## 0.133.0 · 2026-12-15

### CH-209 · A test merge is proved by `tidy-merge`, not by falsify

- **Touches:** `process/testing.md` (*Test review*), `process/tidying.md` (§3, §6), `skills/test-review`,
  `skills/tidy`, `tool/spry.py`
- **Why:** a test-only merge was proved by `falsify suggest --whole` and `run --before`. pulse-v2's
  SL-1312 merged 18 tests into 8: falsify drafted 436 controls, held the lock about 20 hours and lost
  two runs. Checked by hand, coverage and assertions took 15 minutes, and asked the right question.
- **Adapt:** nothing: `tidy-merge` uses falsify's coverage commands (`falsify.coverage`, or each
  runner's `coverage`, `coverage_named` and `lcov`). A project that wrote its own equivalence check
  into its testing.md, as pulse-v2 did, takes the plugin's text in its place.
- **What the tool does:** `spry.py tidy-merge SL-<n>` runs the old changed and removed tests where
  the branch began and the new changed and added ones now, each by name with coverage. It compares
  every source file's lines, branches and functions: whatever the old tests ran, the new ones must,
  and each one lost is listed. Where the coverage records no branches, it says so and lines and
  functions decide. Each old assertion, its whole statement, is matched to one new one word for
  word, in order, or listed for a person to read, as is each table test changed, each shared test
  helper and each old test that asserts only through a helper. A file whose tests were only deleted
  runs whole now; `--also <test files>` runs more files on both sides, for code others now test. It
  reads against `origin/<main>` by default, as `merge-check` does, and refuses a branch that changes
  source. It writes `### Equivalence` into the slice, fingerprinting the tests and its own lines; the
  reviewer ticks each item read as the same or stricter. `merge-check` accepts a test-only slice whose
  `### Equivalence` lost nothing, has every item ticked and matches both; its hint names
  `tidy-merge`. Falsify stays accepted. The section's lines count against no line budget.
- **Migrate:** nothing: a closed slice keeps its own proof.

## 0.134.0 · 2026-12-17

### CH-210 · The claim is the slice's remote branch

- **Touches:** `process/slicing.md` (*Open* step 0, *IDs and claims*), `templates/spry.config.json`
  (`claims`), `tool/spry.py`
- **Why:** under `mint: main` every claim was a commit pushed to the main branch: 570 in connect,
  about a quarter of its bookkeeping commits. The branch the slice is built on can be the lock
  itself: one push that lands only while the branch does not exist.
- **What the tool does:** `claim SL-<n>` makes one commit of its own on the main branch's tip — the
  slice's `branch:`, `planned_by:` and `owner:`, and a `Claim:` nonce, so two clones never push the
  same commit — and pushes it as `sl-<n>-…` with `--force-with-lease=refs/heads/sl-<n>-…:`. A
  second claim is refused, naming who holds it; `= [up to date]` counts as refused. Nothing is
  written to the main branch. `release` deletes a branch that holds only its claim, and refuses one
  holding work, or one it cannot read. `link --branch` refuses another branch while the slice is
  held on its own. A claim with no published work order and no commit for `claims.stale_after` hours
  (72) is stale: `backlog` and `serve` say so, and `claim --take-stale` takes it with a commit on that
  branch naming whom it was taken from; past the work order, a takeover stays `take --force`.
  `backlog` fetches the slice branches with `--prune` first, and tidy, `serve`, issue stages and
  `merge-finish`'s next slice count a slice with a branch as held. With `mint: local`,
  `claims.branch: true` gives the same lock, cut from `origin/<main>`.
- **Adapt:** under `mint: main`, nothing: it cannot be declined, since claims on the main branch and
  on branches would not see each other. Under `mint: local`, choose `claims.branch` (default false).
- **Migrate:** under `mint: main`, after taking the tool, run `python3 spry/tool/spry.py claim
  --migrate` once from a clone with every worktree's branches: each slice still claimed the old way
  (`planned` with `branch:` on the main branch) gets its branch on the remote — this clone's branch
  when it has one — so nobody loses a slice they hold. `branch:` stays on the main branch; pace
  reads it. Add `"claims": {"stale_after": 72}` to the config to change the hours.

### CH-211 · The progress tables are refreshed once a day

- **Touches:** `process/merging.md` (step 8), `templates/ci-light.yml`, `templates/ci-github.yml`,
  `templates/spry.config.json` (`ci.index`), `tool/spry.py`
- **Why:** each merge wrote a `chore(spry): refresh progress` commit: about 480–506 in connect.
  `backlog`, `status` and `serve` already read the plan live, so the committed tables need only be
  a day fresh.
- **What the tool does:** with `ci.index: daily`, `merge-finish` no longer refreshes the tables; CI
  does, once a day and on a manual run on the main branch, and runs `issues --sync` then too, so an
  issue whose slice was claimed by a branch still moves to in progress. Unset (`merge`), or under
  `ci.mode: off`, the merge refreshes them as before — a project whose workflow has no daily job
  never goes without them. The template writes `daily`.
- **Adapt:** to take the daily refresh, move the workflow's `spry.py index` step from `push` to
  `schedule` and `workflow_dispatch`, limited to the main branch, as the templates now do — keeping
  its pinned versions, permissions and comments; `issues --sync` stays on push and runs daily too.
  Then set `"ci": {"index": "daily"}`. A workflow that commits the index another way keeps its path
  and changes only the trigger: pulse-v2's push under its ruleset bypass (SEC-2026-066) moves to the
  schedule unchanged. A workflow with no index job, as connect's, adds the daily job first, or
  leaves `ci.index` unset and keeps refreshing at the merge.
- **Migrate:** nothing.

## 0.135.0 · 2026-12-17

### CH-212 · `order:` puts plan items first in the backlog

- **Touches:** `process/planning.md` (§5), `process/slicing.md` (*Plan*), `tool/spry.py`
- **Why:** the backlog was in plan order alone, with no priority field (DESIGN.md §22, 2026-10-09),
  so both pilots kept a hand-made order outside spry — connect's `catch-up-sort.md`. This reverses
  §22 on that evidence.
- **What the tool does:** `order: <n>` on any plan item, 1 first. Within each backlog table's own
  grouping (*In progress* by stage; what can be sliced now before what waits), rows go by the
  nearest `order:` on the item or above it, then the rest in plan order. `spry.py order S-3 T-9 B-2`
  gives those 1, 2, 3 and renumbers every other item that has an `order:` after them, in the same
  order — items that shared a number still share one — under `mint: main` one commit on the main
  branch, brought here; under `mint: local` in this tree, to commit. `spry.py order` alone lists the order. `check` refuses an `order:` that is
  not a positive whole number; `serve` shows it.
- **Adapt:** nothing; with no `order:` the backlog is as before. A project with a hand-kept order
  may give its first items theirs with one `spry.py order …`; connect's `catch-up-sort.md` stays,
  since it holds each item's environment, lane and buckets too.
- **Migrate:** nothing.

### CH-213 · A task absorbs small bugs and tasks

- **Touches:** `process/planning.md` (*Bugs and tasks*), `tool/spry.py`
- **Why:** small slices cost about 3× the tokens and 7× the time per line, and 55–57% of slices are
  tasks and bugs. Several small ones fixed by one task's slices keep one parent per item.
- **What the tool does:** `absorbs: [B-7, T-9]` on a task. An absorbed item keeps its folder and
  parent, is done when the task is (so what waits on it is freed then, and the done page dates it by
  the task's last slice), and is listed in the backlog under the task, not as work of its own;
  `serve` shows *Absorbed by*; its issue moves as the task's slices do. `check` refuses `absorbs:` on
  anything but a task, naming anything but a task or bug, an item absorbed twice, one with slices of
  its own, one that absorbs work itself, and a task blocked by what it absorbs. A task that is a
  draft, dropped, or under one absorbs nothing.
- **Adapt:** nothing.
- **Migrate:** nothing.

### CH-214 · Questions for an absent owner go to the linked issue

- **Touches:** `process/slicing.md` (*When to stop and ask*)
- **Why:** an owner who is not at the session was asked nowhere they would see. pulse-v2 routes
  these to the item's GitHub issue, mentioning its author, and keeps the answer in the slice file.
- **What changes:** when the item has `issues:`, the question goes on that issue
  (`gh issue comment`, mentioning the issue's author), describing the case and copying nothing
  private, since an issue may be public. The answer goes in the slice's `### Choices taken`, with
  who and the date. With no linked issue, nothing changes.
- **Adapt:** a project that routes questions its own way (pulse-v2's step 6) keeps its wording or
  takes this one.
- **Migrate:** nothing.

## 0.136.0 · 2026-12-17

### CH-215 · A slice's size is estimated per step, recorded, and corrected by this project's misses

- **Touches:** `process/slicing.md` (*Split* steps 2–4; *Close* steps 5 and 8 and *Light*
  shortened), `templates/slice.md`, `skills/slice`, `tool/spry.py`
- **Why:** slices were packed "by your estimate" — one number, never written down, never compared
  with what was built. pulse-v2's ran 1.2–3.1× low in code lines, most when a step removed or
  renamed something; four of five stories went over the cap.
- **What changes:** *Split* proposes each step's files with a rough size, and a ripple line for
  anything removed or renamed (its references and the tests that name it). `estimate_lines:` in the
  slice's front matter records the steps' sum, uncorrected; `check --base` refuses a branch that
  changes it on a slice past `planned`. `spry.py brief <story|task|bug>` prints the caps and how far
  estimates here miss — the median of code built ÷ `estimate_lines` over the last 30 closed slices,
  read from git — and the slicer packs by the estimate times that.
- **Adapt:** nothing.
- **Migrate:** nothing — slices from before keep no estimate; the correction starts after 10.

### Taken with the tool

- CH-216 · Pace reads the break-even size — `pace --summary`'s *By size* gains the code lines at
  which a slice's fixed cost equals what its lines cost: a robust (Theil–Sen) line of active time,
  your time left out, over the 60 days before the newest slice and at least 80 slices, with its middle half from resampling;
  beside it, bugs filed later a 100 lines below and above it, once 20 aged slices sit on each side.
  Advice only: pace never writes the cap.

## 0.137.0 · 2026-12-17

### CH-217 · `merge.ask: "full"` — a light slice whose review left nothing for a person merges unasked

- **Touches:** `process/slicing.md` (*When to stop and ask*, *Close* steps 5 and 9, *Light*),
  `process/merging.md` (the summary, step 6, step 9), `process/reviewing.md` (one pointer),
  `templates/spry.config.json`, `skills/merge`, `skills/slice-close`, `tool/spry.py`
- **Why:** catch-up's light lane in connect and pulse-v2 merged without asking, by hand. spry takes it
  as an option, narrowed: the tool reads every condition, and the person sees each merge after.
- **What changes:** with `"merge": {"ask": "full"}`, a slice is covered when `light()` says it fits,
  it deletes or renames no file, its close review found no Blocker and nothing was turned down or
  left standing, the close summary's `- Recommended a · choices taken: all easy to undo` (or `none`)
  line is there, `merge-ready` has no `!`, the approval is there on a team, and the main branch gained
  no code since the branch left it. `merge-ready` then prints `✓ covered by merge.ask full — no ask`;
  `merge-finish <n> --unasked` checks it again and adds `Merged-by: merge.ask full`. A `!` or `✗`
  after an unasked merge stops the next, and shows in every ask, until the person marks the daily
  list read. `spry run` never merges.
- **Adapt:** `merge.ask` — `always` (the default: nothing changes) or `full`. `rigor: 1` on a risky
  story keeps its slices asked.
- **Migrate:** nothing. A project leaving catch-up mode: its light lane is this, narrower — slices
  up to `slices.light.max_lines`, not "who approves, not how big".

### CH-218 · The daily list

- **Touches:** `process/slicing.md` (*When to stop and ask*), `process/merging.md`, `tool/spry.py`
- **Why:** connect's catch-up listed each day's merges and choices for one read; with merges that
  nobody was asked about, the person needs one place to see them.
- **What changes:** `spry.py status --daily` lists, since your last list: slices merged, asked or
  unasked; every choice taken alone, for a veto (a bug under the story titled `Veto: …`); any `!`
  after an unasked merge, first; and PRs waiting for a yes with their `!` lines. It stores no yes,
  and reading it moves nothing: `--daily --seen`, on your word, marks it read.
  The session-start hook offers it once a day as a line to you, never under `spry run`.
- **Adapt:** nothing.
- **Migrate:** nothing.

## 0.138.0 · 2026-12-17

### CH-219 · The load share: what a test run spent loading against testing

- **Touches:** `process/testing.md` (*Full suite* step 3), `skills/test-all`, `templates/spry.config.json`,
  `tool/spry.py`
- **Why:** connect and pulse-v2 found, late, that their tests spend most of their time loading code
  through package roots: `tests.file_seconds` sums test-case times, which never hold the loading.
- **What changes:** the gate's affected and related tests, each cold falsify run and each
  `/spry:test-all` part record what their runner's summary says went on loading against testing, by
  package (vitest 4 and 5, through the ts stack; turbo's cache replays left out). `merge-check` warns
  on each package in the branch's last gate past `tests.load_ratio` × its testing and over
  `tests.load_seconds` of loading, naming the command that prints its heaviest imports. `tests --hold`
  holds the packages already over, which then warn only once they grow by a fifth; a package the run
  did not reach keeps what was held. The upkeep line and `pace --summary` say the loading beside the testing. A warning, never red.
- **Adapt:** `tests.load_ratio` (2; 0 is off) and `tests.load_seconds` (20). Run `tests --hold` once
  after a gate to hold what is over today, or fix it: import narrower paths than a package's root.
- **Migrate:** nothing. `/spry:test-all` keeps each part's output in `.spry/test-all/<part>.log` and
  records with `--log <part>=<file>`.

### CH-220 · The warm driver isolates, instead of refusing `isolate: false`

- **Touches:** `tool/spry.py` (the vitest driver, `check`)
- **Why:** a package moved to `isolate: false` — what connect's and pulse-v2's test speed work does —
  ran every falsify control cold.
- **What changes:** the vitest driver sets `isolate: true` at the root, which overrides every
  project's own, so such a package stays warm; the vm pools, always unisolated, stay refused. `check`
  warns on a falsify runner whose package config sets `isolate: false` — in its text, or through an
  object it uses from a file it imports — while a command lacks `--isolate`: a cold control over
  several files would otherwise share their modules.
- **Adapt:** add `--isolate` to `command`, `named`, `coverage` and `coverage_named` of such a runner
  (pulse-v2 did on 2026-12-17); `--isolate` in its `warm` line is no longer needed.
- **Migrate:** nothing.

### CH-221 · The review at close flags a test that imports a package's root

- **Touches:** `process/reviewing.md` (§3a step 1, step 4)
- **Why:** each slice added a few root imports in its tests; each was cheap, and the sum reached
  1,194 files in connect with no one deciding it.
- **What changes:** a new or changed test that imports a package's root for what one module of it
  exports, where that module can be imported by itself, is a **Should** naming the narrower path. App code is the
  project's design, left to its lint rule.
- **Adapt:** nothing.
- **Migrate:** nothing.

## 0.139.0 · 2026-12-17

### CH-222 · Test growth is named by the whole suite, never on a pull request

- **Touches:** `process/testing.md` (*Full suite* step 6), `skills/test-all`, `tool/spry.py`
- **Why:** a gate runs while other sessions load the machine, so `merge-check`'s slow-test and load-share
  warnings fired on load, not growth; each was a `!` no one slice could act on, and it stopped
  `merge.ask: "full"`.
- **What changes:** `merge-check` no longer says anything of test times. `tests --record`, after
  `/spry:test-all`, prints as `!` each test file over `tests.file_seconds` in the JUnit report and each
  package over `tests.load_ratio` in that run, by the same rules — over and not held, or held and grown by
  a fifth — and keeps them on the run's step-log row. `status --daily` lists the last run's since the
  person's mark, and the session-start offer counts them. A JUnit report older than the run is said, not
  read; pytest's classes are summed into their file. Gates still record their timings and loading;
  `tests --hold` holds loading from the whole suite only.
- **Adapt:** nothing. Run `tests --hold` right after a quiet `/spry:test-all`.
- **Migrate:** a project that moved these checks itself drops its local change.

## 0.140.0 · 2026-12-17

### CH-223 · A project's process changes are overlays, kept by section across updates

- **Touches:** `process/updating.md` (§0 to §6), `process/changing.md` (opening, steps 5 to 7),
  `process/contributing.md` (§1, §2), `skills/process-change`, `tool/spry.py` (`overlay`, `vendor --update`,
  `check`)
- **Why:** each update was a merge by hand in every process file the project had edited, and edits were
  lost doing it.
- **What changes:**
  - A change to a process file or template spry ships is an overlay in `spry/process/local/<file>`:
    it replaces one section — a heading's, or one top-level step of a list — or adds after it, and
    records a hash of the plugin's section it was written against.
  - `spry/process/<file>` is built from the plugin's copy, kept in `spry/process/stock/<file>`, and its
    overlays (`overlay apply`), so every reader — skills, `AGENTS.md`, another tool — reads it as before.
  - `vendor --update`, which `/spry:update` runs with the plugin's tool, takes a file nobody edited whole
    and builds an overlaid one again on the new copy. Only an overlay on a section the plugin changed
    needs the person, shown the change; `overlay rebase` records that it was reread.
  - `spry/process/.vendored.json` records each file as spry wrote it: `check` names an edit made in place,
    and an update never overwrites one.
  - `overlay new <file> <section>` starts an overlay; `overlay` lists them and what needs a person;
    `overlay capture` turns edits made in place into overlays.
- **Adapt:** nothing.
- **Migrate:** after every other entry of this update is ported, with the plugin's tool:
  1. `python3 <plugin>/tool/spry.py --root . overlay capture --dry-run` — each overlay it would write, one
     a section that differs from the plugin's copy. Show them to the person; a section that differs only
     because an earlier entry was skipped is kept that way, as the project's.
  2. On a yes, the same without `--dry-run`. Each built file reads as the project's did; rewrapped lines
     take the plugin's wrapping. A file with no sections that differs (a CI or config template) stays
     the project's own copy.
  3. `python3 spry/tool/spry.py overlay` and `check`: nothing stale, nothing edited in place.

## 0.141.0 · 2026-12-18

### CH-224 · One command conducts a slice: `next`

- **Touches:** `skills/slice-plan`, `skills/slice-open`, `skills/slice-build`, `skills/slice-close`, the skills
  `review`, `record`, `compact`, `task`, `process-change` and `worktree`, `process/slicing.md` (*Plan*'s opening,
  *Plan* 6, *Build* 1, *While building*, *Close* 4 and 5), `process/tidying.md` (§5), `process/testing.md`
  (*Test review* 5), `process/compacting.md` (§2, §3), `process/merging.md` (steps 6 and 9), `process/interview.md`
  (3), `process/setup.md` (row i), `tool/spry.py` (`next`, `proc --for`, the `long_checks` hook; `run` removed)
- **Why:** a slice's procedure named a dozen commands — `claim`, `brief`, `step`, `publish`, `take`, `link` —
  each a request and each a chance to run one out of turn; and with no ID the agent weighed the ready rows
  itself. `spry run`, the one conductor there was, ran no session either project's step log shows.
- **What changes:**
  - `spry.py next [SL-n]` prints the slice's next action and what to read for it. Run again after the
    action, it checks the action was done, logs how long it took, and does the bookkeeping that follows —
    the work order committed and pushed with a draft PR, the build taken, each step committed through the
    fast checks, the close notes published, the fixups folded, the PR made ready.
  - `--as <skill>` starts a session with the brief and procedure; the session stops where its phase does.
    `--claim` claims the slice named, or the first ready one by `order:`, then the plan order, saying why.
  - The slice skills follow `next`. `review`, `record`, `compact`, `task`, `process-change` and `worktree`
    are a person's to start: a procedure that needs one reads it with `proc --for <skill>`.
  - `spry run` is gone; the `run` keys warn until removed. `SPRY_RUN=1` still marks a session with nobody
    at the keyboard, and the merge hook and `merge-finish` refuse under it. `next <type>` still gives the
    next free ID.
- **Adapt:** nothing. It cannot be declined: the plugin's skills start through `next` and the six are a
  person's, so the process files that named them change with them.
- **Migrate:** a `run` block in `spry/spry.config.json` is removed. An overlay on a section listed above is
  shown by `overlay`, as any other: reread it against the new text.

## 0.142.0 · 2026-12-18

### CH-226 · One planning skill: `/spry:plan <level>`

- **Touches:** `skills/plan` (new), `skills/milestone`, `skills/epic`, `skills/feature` and `skills/story`
  (removed), `skills/task`, `process/planning.md` (opening, §5, *From a GitHub issue*), `process/conflicts.md`
  (opening), `process/interview.md` (opening), `process/setup.md` (row 6), `templates/milestone.md`,
  `templates/epic.md`, `templates/feature.md`, `templates/roadmap.md`, `templates/issue-forms/request.yml`,
  `tool/spry.py` (`install` removes the file of a skill the plugin no longer has)
- **Why:** four skills ran one procedure, `planning.md`, and differed only in the level and its parent;
  their four copies of *From a GitHub issue*, *Several at once* and *No spry here* said the same, and each
  description was read in every session.
- **What changes:** `/spry:plan milestone|epic|feature|story [#issue] [parent] [title]` does what the four
  did, at the level named; with none it asks which. The process files and templates name it.
- **Adapt:** nothing. It cannot be declined: the plugin no longer has the four skills.
- **Migrate:** a project's own text that names `/spry:milestone`, `/spry:epic`, `/spry:feature` or
  `/spry:story` — `AGENTS.md`, a knowledge page, an overlay — names `/spry:plan <level>`. A project set up
  for another agent runs `install --agent generic` again: it lists `/spry:plan` and removes the four skills'
  files from `spry/skills/`. An overlay on a section listed above is shown by `overlay`:
  reread it against the new text.

### CH-227 · What one person built is `/spry:status work <person>`

- **Touches:** `skills/status`, `skills/work-report` (removed), `process/slicing.md` (*What a slice is*, one line)
- **Why:** `work-report` was a report a person starts, and `status` is where a person asks how things
  stand; two skills held one reading of the plan.
- **What changes:** `/spry:status work <person> [from] [to]`, or the question in words, writes the report
  `work-report` wrote, from `spry.py work`; `status` with an ID or a level is as before.
- **Adapt:** nothing. It cannot be declined: the plugin no longer has `work-report`.
- **Migrate:** a project's own text naming `/spry:work-report` names `/spry:status work`; `install --agent
  generic` again removes `spry/skills/work-report.md`.

### Taken with the tool

- CH-225 · Commands grouped — 52 commands in one list were hard to find a way in by; `spry --help` now
  lists eighteen names: `check`, `status`, `config`,
  `next`, `gate`, `falsify`, `pace`, `runs`, `worktree`, `serve`, `tests`, `memory-check`, `draw`, and the
  groups `plan`, `slice`, `tidy`, `hook` and `kit`, each with its own `--help` (`plan backlog`, `slice step`,
  `hook git`). `done` is `backlog --section done`, `view` is `backlog --write`, `hooks` is `hook git`. Every
  old name still parses, unlisted, so the process files, skills and a project's scripts keep theirs; the
  `long_checks` hook and the status line read both forms.

## 0.143.0 · 2026-12-18

### CH-228 · The QA add-on: `spry-qa`

- **Touches:** `skills/explore` and `skills/test-scenarios` (moved to the `spry-qa` plugin), `process/qa.md`
  (moved; its *Log a check* stays in the core, as `testing.md` → *The check log*), `process/testing.md`
  (*Explore* moved out, to `spry-qa`'s `process/explore.md`; *The check log*; opening), `process/setup.md`
  (row i),
  `process/updating.md` (§0, §5), `templates/checks.md` (guide), `templates/spry.config.json` (`explore`
  removed), `stacks/generic.md`, `tool/spry.py` (`kit addon`; `vendor --update` takes add-ons; `install`
  lists their skills; the `addons` key)
- **Why:** exploratory testing and QA scenarios are a part of spry only some projects run — one pilot of two
  set up its explore instance — yet every project vendored their 160 lines and every session saw the two
  skills. An add-on is a plugin of its own beside spry's in the marketplace, enabled where it is used.
- **What changes:** the skills are `/spry-qa:explore` and `/spry-qa:test-scenarios`. `kit addon qa` takes
  the add-on's process files into `spry/process/` as the core's are taken — overlays, edits made in place
  and the manifest as for any vendored file — adds the `explore` keys if the config has none, and names it
  in `addons`. `vendor --update` takes each add-on in `addons` again from its plugin, found beside spry's
  in the marketplace folder or Claude Code's plugin cache. Each add-on skill checks `addons` first and
  offers `kit addon` when its add-on is not named there. `checks.md`, the check log and how a run is logged,
  `qa-id` and the QA page stay in the core.
- **Adapt:** a project that runs `explore` or writes scenarios — pulse-v2 — takes it: `claude plugin
  install spry-qa@<marketplace>`, enabled in `.claude/settings.json` so the team has it, then
  `python3 <plugin>/tool/spry.py --root . kit addon qa` after `vendor --update`. A project that declines
  keeps *Explore*: `vendor --update` moves it from `testing.md` into `spry/process/explore.md`, the
  project's, and leaves `qa.md` as it is; the `explore` keys stay known to `check`. Without
  `spry/process/.vendored.json` — both pilots — `testing.md` is merged by hand: keep its *Explore* as
  `spry/process/explore.md` in that merge.
- **Migrate:** a project's own text naming `/spry:explore` or `/spry:test-scenarios` — `AGENTS.md`, a
  knowledge page, an overlay, a tester's notes — names `/spry-qa:explore` and `/spry-qa:test-scenarios`;
  one reading `spry/process/testing.md` → *Explore* reads `spry/process/explore.md`. An overlay inside
  `testing.md`'s *Explore* is shown by `overlay` as missing: move it to `explore.md` with
  `overlay new explore "<section>"`.

### CH-229 · The audit add-on: `spry-audit`, one `audit` with a ledger

- **Touches:** `skills/security-audit` and `skills/prelaunch` (removed; `/spry-audit:audit` in the
  `spry-audit` plugin), `process/audits.md` (moved; *Start*, *Ledger* new, *Finish*), `templates/audit.md`
  (moved; an `ID` column), `templates/audit-ledger.md` (new), `tool/spry.py` (`new audit` names the add-on
  when its template is missing)
- **Why:** the two skills ran one procedure, an audit is something only some projects run, and both pilots
  built their own `app-review` around a ledger: one row per finding ever raised, so a second run on unchanged
  code finds nothing new and a refuted finding stays refuted.
- **What changes:** `/spry-audit:audit <security | prelaunch> [scope]` runs either. Before its report, a new
  agent (`spry:reviewer`) tries to refute each finding from its anchor and rule alone; refuted ones become
  `rejected` rows. Every finding left gets an `AU-n` row in `spry/knowledge/audits/ledger.md`, and a later
  audit skips any row not `open` — reading any other `*ledger.md` beside it, such as `app-review-ledger.md`.
- **Adapt:** a project that wants audits takes it: `claude plugin install spry-audit@<marketplace>`, then
  `kit addon audit`. A project's `app-review` skill and its ledger stay its own; the audit reads the ledger.
- **Migrate:** text naming `/spry:security-audit` or `/spry:prelaunch` names `/spry-audit:audit security`
  or `prelaunch`. A project that declines keeps `audits.md` and `templates/audit.md` as they were.

## 0.144.0 · 2026-12-18

### CH-233 · Quick checks run first, and a red one holds back the slow ones

- **Touches:** `process/slicing.md` (*While building*), `tool/spry.py` (`gate`; config `gate.quick`)
- **Why:** every fast check ran after one failed, so in connect a 4-second clone check that failed 22
  times in three days was told of only after a lint of about 2 minutes, which the fix then ran again.
- **What changes:** the fast checks usually done within `gate.quick` seconds (default 20) run first,
  whatever order `checks.fast` lists them in, and all report. Once a check is red, those slower do not
  run; the gate names them, and the step log keeps them as `held_back`. A check's usual time is its median
  in this machine's step log; one never timed runs. `keep_going: all` and `off` are as before.
- **Adapt:** `gate.quick` in seconds; `0` runs every check in the order listed, as before.
- **Migrate:** a check that reads what another writes goes in one command with it, or `gate.quick` is
  `0`: until now the order listed held. Left as it is, it goes red without that output, or passes on the
  last run's; `gate --force` (CH-235) helps only with the first. Otherwise nothing.

### Taken with the tool

- CH-230 · A red gate is reported, not a crash — since 0.138.0 a test step that printed its load split
  (CH-219) and then failed ended in `AttributeError: 'float' object has no attribute 'search'`: no
  `last.json`, so `gate --failed` had nothing to rerun, and no step-log line, so `pace` has counted too few
  red gates since (#166).
- CH-231 · A run queues only behind runs waiting for the same lock — since 0.124.0 (CH-178) the line held
  every waiting run of the clone, so one with a `checks.lock_path` of its own waited behind another
  session's gate with its lock free: connect's tests of its own lock script timed out in full gates while
  another worktree waited. `runs` counts the same line.
- CH-232 · A step's related tests rerun only the files that failed — `tests.retry_files` (CH-174) covered the
  full gate's affected tests alone, so one flaky file made `step --commit` run every check and related
  test again: in pulse-v2, about 10 of 25 red related runs, 2 h in three days. A file that fails again
  keeps the commit refused; one that passes is logged as `rescued`, which `pace` names as flaky.

## 0.144.1 · 2026-12-18

### Taken with the tool

- CH-234 · A step's related tests are rescued only when one run stands behind them — CH-232 trusted the
  summaries of any command, so a script that runs the tests once a package (connect's `related.ts`) could
  lose a run that died, see the one flaky file of the others pass, and commit the step.
  `slices.steps.related` must now be one run of vitest or jest itself (`pnpm exec vitest related --run
  {files}`); with a script, a red stays red, as before 0.144.0.
- CH-235 · `gate --force` runs every fast check in the order listed — with CH-233 a quick check that needs
  what a slow one writes ran first and went red, the slow one was held back, and no run of the gate could
  pass. The gate names `--force` when it holds a check back. Its time left no longer counts what is held back.
- CH-236 · The `long_checks` hook counts only runs under the same lock — CH-231 left it out, so it refused a
  foreground `gate --fast` because of a run under another `checks.lock_path`, with this project's lock free.

## 0.144.2 · 2026-12-20

### CH-237 · A quiet retry clears the gate only when it reran what failed

- **Touches:** tool, `process/slicing.md` (Build)
- **Why:** a passing `tests.retry` made the gate green whatever it ran. In pulse-v2 the affected tests
  run unit and integration tests and the retry only the unit ones, so a failed integration test passed
  the gate on a timeout's words and reached review (M trial, tickets 10 and 6).
- **What changes:** a retry that passes without running every test file that failed the first time —
  and, when both runs go through a task runner, every task that failed — leaves the gate red and names
  them; `gate --failed` reruns those files. The step log keeps them as `retry_missed`.
- **Adapt:** make `tests.retry` run every kind of test `tests.affected` runs, quietly.
- **Migrate:** nothing.

### Taken with the tool

- CH-238 · A timeout's words in a passing test's name are not a timeout — `tests.retry_when` and
  `tests.load_when` matched any line, so a passing `src/guardrails/timeout.test.ts`, or a test named
  "will not send a time outside 1 to 480 minutes", sent an assertion failure to the quiet retry and
  marked the red as load. They now count only on a line that is not a passed test or file.

## 0.145.0 · 2026-12-20

### CH-239 · Falsify can be turned off

- **Touches:** tool, `process/slicing.md` (Close step 6)
- **Why:** measured against plain Claude Code on ten pulse-v2 tickets, falsify took about 14% of the spry
  arm's hours, caught 68 of 71 controls the first time and changed no test. A project that finds the same
  can stop paying for it.
- **What changes:** `falsify.enabled`, default `true`. With `false`, `falsify suggest` and `falsify run`
  print that it is off and exit 0, and `merge-check` passes a slice with no Falsify table and asks for no
  controls, so `next` goes from the review straight to the gate.
- **Adapt:** `"falsify": {"enabled": false}` to turn it off; leave it out to keep falsify.
- **Migrate:** nothing.

### CH-240 · A hand edit to a generated file turns the full gate red

- **Touches:** tool
- **Why:** plain Claude Code hand-edited generated docs on every ticket M's blind read covered; spry kept
  them right only by convention and the close review, which costs a reading on every slice.
- **What changes:** `checks.generate`, a list of `{"files": [globs], "run": "command", "name"}`, empty by
  default. When the branch changed one of `files`, the full gate runs the command after the fast checks
  (even when only documents changed) and is red if those files then differ from what is committed.
- **Adapt:** list each generator: pulse-v2's for `docs/documentation/**` and `docs/reference/ROUTES.md`,
  connect's for `docs/reference/**`.
- **Migrate:** nothing.

## 0.145.1 · 2026-12-21

### Taken with the tool

- CH-241 · Turning falsify off drops its controls only — with `falsify.enabled: false`, `merge-check --base`
  also skipped the checks of a criterion changed without its owner, a loosened test and the steps' commits,
  and said `no --base`. They run again; only the controls falsify would ask for are left out.

## 0.146.0 · 2026-12-22

### CH-242 · An open session past its context stops once the work order is out

- **Touches:** tool, `process/slicing.md` (Plan steps 1, 6 and 7)
- **Why:** on ten pulse-v2 tickets, 45% of what the open sessions cost came after the work order was
  committed: step 1 was built at 150–330k tokens of context, then the step's commit sent the rest to a
  fresh session anyway.
- **What changes:** `slices.stop_after_plan`, default `false`. With `true`, `publish <slice> open --build`
  — and `next`, which runs it — stops after the work order is pushed when the session is past
  `slices.fresh_context`, naming `/spry:slice-build <slice>`. Under the limit it builds on, as now.
- **Adapt:** `"slices": {"stop_after_plan": true}` to turn it on.
- **Migrate:** nothing.

### CH-243 · A brief can be kept short enough to be read in one call

- **Touches:** tool, `process/slicing.md` (Plan step 1)
- **Why:** an agent's shell shows about 30,000 characters of a command; a longer brief is saved to a file
  and read back a page a call. pulse-v2's `slice-open` briefs run to 35,000–64,000.
- **What changes:** `brief.max_chars`, default `0` (off). Over it, `brief --as` and `next --as` leave out,
  only as far as needed: similar items scored under `brief.related_min` (default 0.35), the build's
  procedure while planning, the feature's prose but not its rules, every convention page and pattern past
  the first. When those do not fit it, the procedure becomes a call of its own (`proc --for`). Each part left
  out is named with the command that prints it. A reviewer's `--diff` brief is never cut.
- **Adapt:** `"brief": {"max_chars": 28000}` for Claude Code.
- **Migrate:** nothing.

### CH-244 · A line that waits for something already built is named

- **Touches:** tool
- **Why:** a pulse-v2 story said its button prints the plain receipt "until S-605 builds that sheet".
  S-605 was built; the slice followed the line, and it became a bug.
- **What changes:** `check` warns on a line of an unbuilt story, task, bug or slice that says *until* or
  *once* and then an item whose slices are all closed, and the slice's brief lists it under *Already
  built*. *After* is not read, nor a conflict check's dated *Checked* line: both tell what was.
- **Adapt:** nothing.
- **Migrate:** correct each line `check` names, or drop it.

### Taken with the tool

- CH-245 · A new project's config no longer has `run` — the key went with `spry.py run`, so a project set up
  since then was warned about a key it never chose.

## 0.147.0 · 2026-12-23

### CH-246 · A check can name the documents it reads, or say its pass does not last

- **Touches:** tool, `spry.config.json`
- **Why:** a file under `checks.docs` never makes a check run again. In connect the image scan reads a
  register under `spry/`: mending it after a red scan needed `gate --force`, which repeated every test, and
  breaking it after a green gate was not seen at all.
- **What changes:** a step in `checks.fast` or `tests.always` may carry `inputs`, globs of documents. Changing
  one runs that step again, alone, also on a branch that changed only documents, and `changed --base` then says
  `code=true`. `"reuse": false` marks a step whose answer can change while no file does — a vulnerability scan,
  a check of the main branch's tip: its pass counts only inside a wholly green gate, and its red runs again
  without `--force`. `"reuse": "commit"` marks one that reads commits, such as a commit-message lint: its pass
  is of one commit.
- **Adapt:** list, for each check that reads a file under `checks.docs`, that file in `inputs`. A check that
  reads the whole repository, such as a secret scan, lists all of them: `"inputs": ["spry/**", "**/*.md"]`, or
  your own `checks.docs`. Mark scans of today's advisories `"reuse": false`, and a check of commit messages
  `"reuse": "commit"` — a commit alone no longer makes the gate run again.
- **Migrate:** do the above with the update, not later: from this release a check that passed is not run again
  after a document edit (CH-250), so a secret pasted into a slice file would go unscanned. spry cannot tell what
  a check reads.

### CH-247 · A heavy command run by hand waits its turn and is timed

- **Touches:** tool, `process/slicing.md` (While building)
- **Why:** tests started by hand, and those run after a merge, ran beside the gates and left no record of
  their time. connect wrote its own wrapper for this.
- **What changes:** `spry.py heavy [--as <name>] [--no-lock] -- <command>` runs the command in the queue of
  `checks.lock`, shows it in `runs` and the status line, logs its name, result and seconds, and ends with its
  exit code. `pace` adds them up under *Runs by hand*. The `long_checks` hook sends it to the background.
- **Adapt:** put it in front of the after-merge tests and of any wrapper of your own that takes the lock.
- **Migrate:** nothing.

### CH-248 · A slice's step tests can run once, at the last step

- **Touches:** tool, `process/slicing.md` (Build step 3)
- **Why:** with `slices.steps.related` on, every step's commit runs the tests related to its code: 8.9 hours in
  one week in one pilot, much of it the same files again.
- **What changes:** `slices.steps.tests_at`, default `"each"`. With `"last"`, the step's own and related tests
  wait for the last step and then cover every file the slice changed. The fast checks still run at each step.
  A break in step 1 is then found at the last step.
- **Adapt:** `"slices": {"steps": {"tests_at": "last"}}` to turn it on.
- **Migrate:** nothing.

### Taken with the tool

- CH-249 · A green gate counts only for what it ran — the stamp now holds the commands and where the branch
  began as well as the code; code edited while the gate ran is not stamped, committed or marked ready, and the gate exits 1; any red,
  a forced one too, takes back an earlier green in every worktree; and committing no longer makes the same code
  look new. A report the tests write must be in `.gitignore`. Stamps from before are not read, so the first gate
  after the update runs in full.
- CH-250 · A step that passed is not run again on the same code — after a red step, or in the full gate after a
  fast one. Only its last run in that checkout counts, and `gate --force` forgets it. **A check that reads
  documents needs `inputs` (CH-246) with this update**, or its pass outlives an edit to them. Two pilots repeated 77 and
  15 full gates in the weeks before.

## 0.148.0 · 2026-12-26

### CH-251 · A whole story can be planned, built and closed as one slice

- **Touches:** tool, `spry.config.json`, `process/whole.md` (new), `process/planning.md` (Finish), `process/slicing.md`
  (Split), the `plan` and `slice` skills
- **Why:** on ten stories built both ways, spry cost 3.5 times plain Claude Code for the same criteria met. A quarter
  of its cost was splitting stories and writing a work order for each slice, in sessions that read the same code again.
- **What changes:** `slices.story.whole`, default `false`. On, `/spry:plan story` ends with one slice that covers every
  criterion, its steps written while the code is in view and reviewed with the story. `/spry:slice-open` then claims,
  publishes and builds it in one session, with no second plan; its close has one reviewer and one gate. Its caps are
  `slices.story.max_lines` (4000 lines of code) and `slices.story.max_steps` (10). `/spry:slice` splits a story only when
  a part must ship first, two people build it at once, or it is over a cap. A story already split works as before.
- **Recommended at the update:** take it and leave it **off**. On six stories built this way the cost was less than half,
  but one build left a sign-out that a kind of token survived, which the split way had closed. CH-254 is the first
  answer to that; it is not yet proven on a story.
- **Adapt:** `"slices": {"story": {"whole": true}}` to turn it on. It is meant to go with `"fresh_context": 0`, so a
  build is not stopped halfway, and `"steps": {"tests_at": "last"}` (CH-248). Pull requests get larger: one a story,
  still one commit a step. Turn it off only when no such slice is open: the steps cap is then the slice's again.
- **Migrate:** nothing. For every project: a closed slice over a steps cap is no longer an error, and at `rigor: 0`
  a slice whose design was read is not said to be unread.

### CH-253 · Every test can run once before a whole story merges

- **Touches:** tool, `spry.config.json`, `process/whole.md` (Build and close)
- **Why:** the gate runs the tests a change affects. A story built whole broke an integration test that reads the source
  as text, which nothing imports; the gate was green, and with `ci.mode` light nothing else would have run it.
- **What changes:** `spry.py tests --all` runs each of `tests.parts`, or `tests.all`, once: in line for the machine as a
  gate is, starting and stopping the stack when it was down, the failed files a second time where their runner can. It keeps what still fails for
  that code, and records the times as `/spry:test-all` does. With `slices.story.test_all` on, default `false`, the close of a
  whole story asks for it after the gate. `merge-check` blocks until it ran on the slice's branch, and again when it
  failed and the code changed since; a test that still fails is a `!` line for a person to accept.
- **Recommended at the update:** take it and leave it **off** while `slices.story.whole` is off: it acts on whole stories
  only. `spry.py tests --all` works by hand either way.
- **Adapt:** `"slices": {"story": {"test_all": true}}` where CI does not run every test on a pull request. It costs the
  suite's time once a story. Each part's `run` must work from a plain shell at the repository's root.
- **Migrate:** nothing.

### CH-252 · The design review can run for risky slices only

- **Touches:** tool, `spry.config.json`, `process/slicing.md` (Plan step 4)
- **Why:** a design review of every work order was about 7% of spry's cost on those ten stories. All eight Blockers it
  found were in slices with a migration, or in the one that writes a workflow's values into live calls.
- **What changes:** `slices.design_review`, default `"always"`. With `"risk"`, it runs for a slice that changes a file
  under `slices.risk` (migrations and SQL) or a contract file, covers a `critical` criterion, or whose `risk:` — on the
  slice, or the item it builds — names what is at stake. `risk: none` marks a routine one; with no `risk:` a slice is
  risky. `merge-check` warns when a risky slice's design was not read, one planned as routine too, and its reviewer runs the design checks.
- **Recommended at the update:** take it and leave it at **`"always"`**, for the reason CH-251 gives. Listing the
  project's risky paths in `slices.risk` now is safe: nothing reads them until it is `"risk"`.
- **Adapt:** `"slices": {"design_review": "risk"}`, and in `slices.risk` the paths that must always be read first: sign-in,
  permissions, billing, the public API.
- **Migrate:** nothing. A `slices.design_review` left from before 0.127.0 is read as `"always"`.

### CH-254 · A review looks for what breaks, not only for what the plan said

- **Touches:** `process/reviewing.md` (§3a, §4), `process/slicing.md` (Plan steps 2 and 4), `process/whole.md` (Plan),
  the `reviewer` agent
- **Why:** the review at close asked whether the code is what the work order said, and only that. In trial builds a
  fault the plan had chosen, or never mentioned, passed it: a page of HTML read as an empty answer, a sign-out that one
  kind of token survived. An edit lost on a slow save was seen, and left as a Nit.
- **What changes:** a slice's review begins with *Break it*: each value from outside when it is wrong, empty, late or
  sent twice; what a person typed, lost or saved against their wish; each other way to what the change ends, blocks or
  hides. A lost input or a way left open is at least a Should. The work order says what a bad value from outside does,
  and the design review looks for the same gaps. It still has six checks: its first three became one, to make room.
- **Adapt:** nothing. A project with its own list of what goes wrong there adds it under *Break it*.
- **Migrate:** nothing. A project that edited these sections merges them at the update.

## 0.149.0 · 2026-12-26

### CH-255 · Reviewers can think harder than the session that builds

- **Touches:** tool, `spry.config.json`, `process/reviewing.md` (§2), `process/slicing.md` (Plan step 4, Close step 5), the
  `review` skill
- **Why:** a review was run again on three built stories with 25 known defects, five of them major. At medium effort it
  found 3 and 7 of them, and 1 and 2 of the major ones; at high effort 6 and 6, and 3 and 2, for about an eighth more. Before the
  code, the design review found 5 at medium, none major, and 7 at high, one major, for about a third more. The rules of CH-254 were
  partly written from these defects, so expect less on new code.
- **What changes:** `slices.review_effort`, default `"session"`. Set to `low`, `medium`, `high`, `xhigh` or `max`, `next` and `step
  --ranges` say to start each reviewer at it: the design review's, and those at close. The session that builds keeps its own.
- **Recommended at the update:** `"high"` where sessions run at medium.
- **Adapt:** `"slices": {"review_effort": "high"}`. An agent whose tool takes no effort starts its reviewers as before.
- **Migrate:** nothing.

### CH-256 · A second reviewer can try to break a slice without seeing its plan

- **Touches:** tool, `spry.config.json`, `process/reviewing.md` (§2, §3a), `process/whole.md`, the `reviewer` agent, the `review` skill
- **Why:** on the same three stories, one reviewer who was given only the request and the diff found 8 of the 25 at high effort, more
  than any that also had the work order; the two together found 10. A reader who has the plan does not miss what it left out.
- **What changes:** `slices.break_review`, default `"never"`. With `"risk"`, a risky slice (as CH-252 decides it, whatever
  `slices.design_review` says) gets one more reviewer at close, at the same time as the others; with `"always"`, every slice but a light one.
  It reads `spry.py brief SL-<n> --break`: what was asked, the diff outside `spry/` and the one check, *Break it*. `### Review` records
  `- Break review: <n> found by it alone`; `next` waits for that line, and `merge-check` warns without it.
- **Recommended at the update:** `"risk"`, with the project's sign-in, billing and personal-data paths in `slices.risk`. It adds
  about one review's cost to a slice, and its findings are more to fix. A slice with no `risk:` counts as risky: write `risk: none` on
  a routine one.
- **Adapt:** `"slices": {"break_review": "risk"}`.
- **Migrate:** nothing. *Break it* is now a heading of its own in `reviewing.md`; a project with an overlay on *Slice* merges it.

## 0.149.1 · 2026-12-27

### CH-257 · A run by hand that was never timed can take any slot

- **Touches:** tool, `spry.config.json`
- **Why:** with `checks.lock.long`, a run of no known time takes only the first slot. `spry.py heavy` knows a run by its name, and
  sessions name nearly every run anew. In one project such runs were 14 of a day's 16 waits over a minute, 71 of its 92 minutes; of 170 in five
  days, 5 took ten minutes or more.
- **What changes:** `checks.lock.untimed`, default `"long"`: as before. With `"short"`, a `heavy` run never timed under its name takes any
  free slot. One known to be long still takes only the first, and so do a gate and a falsify run of no known time.
- **Adapt:** `"lock": {"slots": 2, "long": 10, "untimed": "short"}`. Now and then two long runs then overlap. It does nothing
  with one slot. Two projects on one machine share the slots when both set the same `checks.lock_path`.
- **Migrate:** nothing.

## 0.150.0 · 2026-12-28

### CH-258 · A shaped app builds itself, feature by feature or unattended

- **Touches:** skills (`build` new; `new`), `process/quick.md` (*Build*), `tool/spry.py` (`build`, `merge-check`)
- **Why:** `/spry:new` ended with every story ready, and the person then started two or three sessions a story by hand. In four
  trial stories a small driver started those sessions, with nobody at the keyboard, from plan to merge.
- **What changes,** only in a project with a `quick` object in its config:
  - `/spry:build` asks how to work: feature by feature, unattended, or by hand; then shows one page of what the build may do —
    who merges, which packages, services, spending, messages, deploying, stored data, and the permission mode — before it starts.
  - `spry.py build` starts a session for each slice skill, and merges each story into `quick/<n>`. The main branch gets it at a
    checkpoint, on the person's yes, or at each feature's end where they chose that. Every test runs at each feature's end.
  - What the page does not allow, or only the person can answer, sets its story aside and the rest goes on.
  - On `quick/<n>`, and on a slice cut from it, the gate, the steps and the merge measure from that branch.
  - `merge-check` blocks a slice whose `critical` criterion no test names.
- **Adapt:** a project `/spry:new` shaped, with stories left to build: run `/spry:build`. It needs GitHub, `gh`, and the `claude` command.
- **Migrate:** nothing. Without `quick`, nothing changes.

## 0.151.0 · 2026-12-29

### CH-259 · A build says what it is doing

- **Touches:** tool (`build`, `statusline`), `process/quick.md` (*Build*), skill `build`
- **Why:** while `spry.py build` worked, the person saw nothing between its start and the checkpoint, hours later. The status line
  showed only gates and falsify, and `build --status` prints the checkpoint's whole page.
- **What changes:**
  - The status line shows the running build: the story, its phase, the time on it, about how long is left, and how many are built.
    The time left comes from how long this app's own stories took, as a range, once three of a kind are built.
  - `build --watch` follows a build: a live page in a terminal, a line an event anywhere else. `--next` ends at the first event.
  - `quick.updates`, default `false`: the chat says a line for each story finished or set aside.
  - `quick.notify`, default `false`: a desktop notification when the build waits on the person or stops, on macOS and Linux.
- **Adapt:** only a project with `quick` in its config: `"updates": true`, `"notify": true` in it, as `/spry:build` now asks. The
  status line needs `spry.py statusline --install`, once per person.
- **Migrate:** nothing. Change them at a checkpoint, never while a build runs.

## 0.152.0 · 2026-12-29

### CH-260 · A built app goes on without the build, its critical criteria still tested

- **Touches:** tool (`build --graduate`, `merge-check`), `process/quick.md` (*Graduate*), skill `build`, `spry.config.json`
- **Why:** an app `spry.py build` finished kept its `quick` settings for good. Taking them out by hand also took away the check that
  each `critical` criterion has a test.
- **What changes:**
  - `/spry:build graduate`, offered once every story is built and merged: one page of the settings the build ran with, a
    recommendation for each, then one commit. `quick` leaves the config.
  - `merge.critical_tests`, default `false`: `merge-check` blocks a slice whose `critical` criterion no test names. Graduating turns it
    on; while `quick` is set it is always on.
- **Adapt:** any project whose stories name `critical` criteria can set `"merge": {"critical_tests": true}` by itself.
- **Migrate:** nothing.

### Taken with the tool

- CH-261 · `/spry:remove` takes spry out of a project — leaving meant finding every file by hand. `spry.py remove` lists what spry
  put there and what would break without it; on a yes it deletes that on a branch, `remove-spry`: the process, the tool, the config, the
  generated pages. The plan, the knowledge and every process, tool or CI file the project changed stay unless named. `hooks --remove` now
  keeps a git hook that is not as spry writes it.

## 0.153.0 · 2026-12-29

### Taken with the tool

- CH-262 · `/spry:try`: spry on one change before a project adopts it — trying it meant the whole set-up first. One page, four checks around each
  change (a plan, the project's own style, a test, a review by a second agent), and a report card. All of it stays in `.spry-trial/`, which git
  ignores; `/spry:remove` deletes it and `/spry:adopt` keeps what it learned. A project that has spry sees no change.

## 0.154.0 · 2026-12-29

### CH-263 · One name for each command

- **Touches:** tool (`kit rename`, `kit vendor --update`), every process file, template, skill and agent that names a command
- **Why:** since 0.142.0 `--help` lists commands in groups (`spry.py slice step`), while the documents still said `spry.py step`:
  two names for one thing.
- **What changes:**
  - Every shipped text says the listed name. **The old names go on working**, so an open branch, a workflow or a script needs nothing.
  - An overlay on a section where only command names changed is carried over by `kit vendor --update`; nobody rereads it.
  - `kit rename [--dry-run]` moves the project's own documents, workflows and overlays. It leaves the plan and the knowledge, and only
    lists what it finds in code.
- **Adapt:** nothing.
- **Migrate:** after the update, `python3 spry/tool/spry.py kit rename --dry-run`, then without it. Optional. A project whose tool is older
  than 0.142.0 has no groups: run `/spry:update` there before any other skill of this release.

### CH-264 · Four readers of old formats are gone

- **Touches:** tool (`check`, `issues`, `proc`, the agent hooks)
- **Why:** each read a shape spry stopped writing long ago, and every change to the code beside it had to allow for both.
- **What changes:** `issues --legacy` is gone. `hooks` written as an object of booleans turns none on, and `check` fails with the list to
  write. `slices.mode: split` is no longer read; `check` still names its replacement. A `slicing.md` from before 0.130.0 is no longer
  read around.
- **Adapt:** nothing.
- **Migrate:** `hooks` an object in `spry/spry.config.json` → the list `check` prints. `slices.mode` there → remove it, with
  `"steps": {"max": 1}` under `slices` to keep one change a slice.

## 0.154.1 · 2026-12-29

### CH-265 · Setup covers what a first real adoption tripped over

- **Touches:** `process/setup.md`, `templates/project-readme.md`
- **Why:** adopting a codebase that never used spry met cases setup did not name: tests that read documents, a numbered series already
  running, decision records that should stay put, nobody else on the team, no performance target, and spry's worktrees showing in git.
- **Adapt:** nothing.
- **Migrate:** two lines worth checking in a running project. Do your tests read documents (`**/*.md`)? Then a `tests.always` entry
  runs those tests, with the documents as its `inputs`, or a change to one skips them. Do you use spry's worktrees? Then `.gitignore` holds `.claude/worktrees/`.

### Taken with the tool

- CH-266 · A failing Python unittest names its file — unittest prints the module, not the file, so a red gate named no test file and
  `gate --failed` had nothing to rerun.
- CH-267 · A new plan item names the level that comes next in the project — with epics dropped, a milestone was still written with an
  *Epics* heading over its features.

## 0.154.2 · 2026-12-30

### CH-268 · GitHub's own bot makes the daily commit, and a pull request's check only reads

- **Touches:** `templates/ci-light.yml`, `templates/ci-github.yml`
- **Why:** the daily commit used the address GitHub gives the account named `spry`, so a stranger showed as the author of a
  project's commits. The light check on a pull request could also change code and issues, which it never does; and in a private
  project the full workflow's `issues` job could not check the project out.
- **Adapt:** nothing.
- **Migrate:** the update does not edit your workflow. Change it by hand, whatever its file is called (`.github/workflows/spry.yml`
  from setup), under `ci.mode` `light` or `full`; `off` has none.
  - **Both:** the two lines before the daily commit become `git config user.name "github-actions[bot]"` and
    `git config user.email "41898282+github-actions[bot]@users.noreply.github.com"`. Commits already made keep their author.
  - **Light:** split the job `check` in two, as in `templates/ci-light.yml`; both keep `runs-on` and `timeout-minutes`. `check` gets
    `if: github.event_name == 'pull_request'`, `permissions:` `contents: read` alone, the checkout and `check --base`. `main` gets
    `if: github.event_name != 'pull_request'`, `contents: write` and `issues: write`, the checkout and every other step of spry's as
    it stands. A step you added goes in `check` when it runs on pull requests, and in both when it runs on the rest too: left in
    `main` alone, it stops running on them and nothing says so. One that needs more than reading, such as a comment on the pull
    request, goes in a job of its own that names that access beside `contents: read`.
  - **Full:** `permissions:` with `contents: read` above `jobs:`, and `contents: read` beside `issues: write` in the job `issues`.
    A job that needs more, such as `packages: read` for private packages, then names it itself, with `contents: read`. When spry's jobs
    share a file with your own, leave the top as it is and give each of spry's that names no access `contents: read` instead.

## 0.154.3 · 2026-12-30

### CH-269 · A slice leaves alone what was there before it, and a merge finishes in any of the project's folders

- **Touches:** `process/merging.md`
- **Why:** a step's commit took every untracked file in the folder, so a file of yours that was there before the slice could reach its
  pull request. Now it is left out and named, and `git add` takes it in. A merge also stopped halfway when another folder had the main
  branch checked out; it now finishes, and the next slice starts from the merged code.
- **Adapt:** nothing.
- **Migrate:** nothing.

## 0.154.4 · 2026-12-30

### Taken with the tool

- CH-270 · A command is judged by what it runs, and a commit by the branch it lands on — `long_checks` and
  `step_commit` refused a command for text it only wrote, printed or searched for, and `step_commit` refused a
  commit made in another repository. A command spry cannot read is still judged by everything it says.

## 0.154.5 · 2026-12-30

### Taken with the tool

- CH-271 · Filter the backlog by owner and type — `spry serve`'s backlog page showed everyone's rows, so finding your own meant
  reading them all. Pick one owner, or nobody, and the types to show; the link keeps the choice. A planned slice nobody owns
  yet shows there, and counts under, the owner of what it builds.

## 0.154.6 · 2026-12-30

### CH-272 · The status line shows the folder, branch, model and context used

- **Touches:** `process/setup.md`
- **Why:** with several sessions open, nothing on screen said which folder, branch and model one was in, or how near it was to
  `slices.fresh_context`, where spry stops it. The status line now opens with those four, the context yellow from 80% of the limit
  and red above it. A build's line and a run's come under it.
- **Adapt:** nothing where spry's status line is on and you had none of your own. Where it is off: `python3 spry/tool/spry.py hook
  statusline --install`, once per clone. A status line of your own that spry runs first stays, in place of the new line; to have
  spry's instead: `hook statusline --remove`, take yours out of your Claude Code settings, then `--install`.
- **Migrate:** nothing.

## 0.154.7 · 2026-12-30

### Taken with the tool

- CH-273 · A green gate on documents only is remembered — closing a slice that changed only documents, its last commit not
  pushed, `next` said "the gate" again after every green one. The green is now stamped as any other, and still never stands
  for code, or for a document a check reads, that changes after it.

## 0.154.8 · 2026-12-31

### Taken with the tool

- CH-274 · spry's guards and rules hold on Windows — a merge, a commit or a long check run in PowerShell was not looked at; it now is,
  as in Bash. The hooks start with a Python that works, not Microsoft's Store shortcut, and `status` and `next` say when none can run
  for want of Git for Windows. `/spry:build` gives each session all of its rules where npm installed `claude`. GitHub's titles are read
  as written, a file another command reads is tried again, and `heavy` says what a stop does there.
- CH-275 · A green `gate --force` on documents only counts — `next` said "the gate" again after it, since a forced gate runs more
  steps than the one `next` looks for. It now finds that green. Forced, the gate still runs every step.

## 0.154.9 · 2026-12-31

### CH-276 · spry says whether to open a slice or plan it first

- **Touches:** `process/slicing.md`
- **Why:** two skills start a slice, and nothing said which to use. `status` and `plan backlog` now name one on each planned slice
  nobody holds, and why: plan a risky slice first, or one whose corrected estimate is over three quarters of its line limit; open the
  rest, and any whose plan came with its story. `/spry:slice` ends with the same for the slices it made. It is advice: nothing is refused.
- **Adapt:** nothing.
- **Migrate:** nothing. A planned slice with no `risk:` reads as risky until it has one.

## 0.154.10 · 2026-12-31

### Taken with the tool

- CH-277 · The guards see merges and commits they missed — a `gh pr merge` in parentheses, in `$(…)` or backticks, in `{ … }`, in an
  `if`, after `!` or after `NAME=value` was not looked at; it now is, in Bash and, for the forms it has, in PowerShell. There, a commit
  inside an assignment's index is seen too, and `GIT_DIR` set beside another name counts. A merge a heredoc only writes goes through.
  A command with a `case`, or with `<<` inside `((…))` or `$((…))`, is now followed by every guard, but for a few rare forms.
- CH-278 · An absorbed bug is done with its task under a draft — while the milestone or the feature above was a draft, a bug whose
  task was done stayed open, and so did its GitHub issue. Until that task is done, the bug keeps its own place in the backlog.

## 0.154.11 · 2026-12-31

### Taken with the tool

- CH-279 · The guards no longer take an array's words for a `case`, nor a `case`'s patterns for commands — after an array whose first
  word is `case`, as in `x=(case do done)`, a merge in parentheses or in an `if` was not looked at, and a long check the command only
  mentions was refused. The same went for a merge in or after a `case … in(a)`, the `(` glued to `in`, in parentheses.
  A pattern named `cd` or `done`, as in `a|done|b)`, made the guard on a commit misjudge the folder the commit lands in.

## 0.154.12 · 2027-01-01

### Taken with the tool

- CH-280 · The guards read a broken line as Bash does, and a word that only looks like a `case` as a word — a merge in parentheses was not
  looked at after a `case` broken with a backslash, after a list that holds the word, as in `[[ $x =~ ^(case|a|b)$ ]]`, or after a file
  named `case`. On a broken line, a pattern named `cd` or `done` made the guard on a commit misjudge its folder, `git \` with `commit` on
  the next line was not seen, nor was a `gate --full` after `spry.py \`; a `gate \` with `--fast` on the next line was refused by mistake.
  Beside `source`, `bash` or the like, which run text, the guards on a commit and on a long check still judge a command by all its
  words, its broken lines not joined.

## 2.0.0 · 2027-01-01

### CH-281 · A new project starts with the lighter way of working

- **Touches:** the tool, `process/templates/spry.config.json`, `process/setup.md`, `process/quick.md`
- **Why:** every new project started with each story split, every plan reviewed and every test tested, whatever was at risk, and most of that
  found little on routine work. A new one now starts with one slice a story, the extra reviews only where something is at risk, and falsify off.
  Setup no longer asks how many steps a slice holds; it ends by saying how the project starts out. `/spry:build` no longer sets `rigor: 0`, and
  offers an app shaped before this release the lighter way on its page, writing it only on a yes.
  With falsify off, `falsify suggest --whole` and a run of what it drafts now work: a slice that changes only tests could not merge without them.
- **Adapt:** nothing. Say it in a line of its own:
  new projects start differently, this one keeps its way, and these switch it, each on its own: `slices.story.whole: true`,
  `slices.design_review: "risk"`, `slices.break_review: "risk"`, `falsify.enabled: false`.
- **Migrate:** nothing, and never write those keys unasked.
