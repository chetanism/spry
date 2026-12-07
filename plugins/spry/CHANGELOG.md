---
title: spry changelog
summary: Every change a spry project may want to take, newest last. /spry:update reads it; each project records the last entry it considered as spry_baseline.
audience: 7
---
# spry changelog

Read by `/spry:update`. One entry per change a project may want; newest **last**. IDs are never
reused. A project's `spry_baseline` in `spry/spry.config.json` is the last entry it has considered.

Entry format:

- `## CH-<n> · <title>`
- **Date** · **Version** — the plugin version that carries it.
- **Touches** — plugin paths: `process/…`, `tool/spry.py`, `skills/…`, `stacks/…`.
- **Why** — the failure or gap it answers.
- **Adapt** — what a project chooses when taking it, or `nothing`.
- **Migrate** — what existing documents need, or `nothing`.

## CH-1 · First release

- **Date:** 2026-10-08 · **Version:** 0.1.0
- **Touches:** everything
- **Why:** the baseline every project starts from.
- **Adapt:** nothing
- **Migrate:** nothing

## CH-2 · Full suite, exploratory testing, compaction

- **Date:** 2026-10-08 · **Version:** 0.2.0
- **Touches:** `skills/test-all`, `skills/explore`, `skills/compact`, `process/testing.md`,
  `process/compacting.md`, `process/setup.md`, `process/templates/spry.config.json`,
  `stacks/generic.md`, `tool/spry.py` (`draw`; the over-budget message names `/spry:compact`)
- **Why:** nothing ran the whole suite on purpose with the local services managed; nothing tested
  between slices, where combinations nobody wrote down live; and `spry check` reported a file over
  budget while nothing took lines out without losing facts.
- **Adapt:** the commands — `tests.parts` (optional; `tests.all` alone still works), `stack`, and
  `explore`, which may stay `<…>` until the first `/spry:explore`.
- **Migrate:** nothing

## CH-3 · Review before the first pilot

- **Date:** 2026-10-08 · **Version:** 0.3.0
- **Touches:** `process/setup.md`, `process/from-writ.md` (new), `process/conflicts.md`,
  `process/templates/{ci-github.yml,decision.md,glossary.md}`, `skills/{init,adopt,status}`,
  `stacks/{python,typescript-node}.md`, `tool/spry.py`
- **Why:**
  - Setup ran `spry.py new milestone` before it had written the config, so every init and adopt
    stopped at topic d.
  - A setup that stopped part-way could not be resumed.
  - Adopt said nothing about skills or CI that a spry skill replaces, and asked about decision
    records one at a time.
  - A writ project had no path in.
  - In the tool:
    - falsify reported `survived` when another group of tests was red or timed out;
    - falsify tested the main tree's code in a pnpm workspace;
    - falsify left a runner's children running after a timeout;
    - falsify flipped generics and equality, which is negation;
    - `check --base` said nothing when the ref could not be read, or when `spry/` sat in a
      subfolder of the repository;
    - a title starting with `[` was read as a list;
    - a skipped test proved a criterion;
    - line numbers after a generated block were wrong;
    - the template's `tests.match` placeholder silently matched nothing;
    - `install --agent generic` made `check` fail on its own files.
- **Adapt:**
  - `tests.junit` is the report's path, not the runner flag — fix it if it was copied from the
    stack table.
  - In CI, `spry check` now also runs on pushes to `main`. Take the `check` job from
    `templates/ci-github.yml`.
- **Migrate:**
  - A decision's `affects` lists item IDs only. An area name there never matched anything; move
    it into the decision's text.

## CH-4 · Fewer ways to pass by mistake, fewer slow runs

- **Date:** 2026-10-08 · **Version:** 0.4.0
- **Touches:** `tool/spry.py` (`gate`, `changed`, `merge-check`, `pr-body`, test scan),
  `process/{slicing,merging,testing,from-writ,setup}.md`,
  `process/templates/{spry.config.json,ci-github.yml,agents.md,slice.md}`,
  `skills/{slice-open,slice-close,merge}`, `stacks/{generic,python,typescript-node}.md`
- **Why:**
  - People cannot read everything an agent writes, so each place an agent could mark its own work
    as passing is now a check:
    - a comment citing `S-1/AC-1` proved the criterion;
    - the agent chose which controls to falsify, so it could leave out the ones its tests miss;
    - a survivor with any written reason passed `merge-check`;
    - a branch could weaken a criterion and change the code to fit it, with only a warning.
  - Slow runs repeated for nothing. Nothing ran lint before the tests, so a lint error found
    after them meant running them again. A document fixed after the gate re-ran the tests, CI
    ran every test on pushes that changed only documents, and `/spry:merge` ran the full suite
    locally after CI had already run it on main.
  - The agent stopped to ask at every step of a slice. Only three of those are a person's to
    make: the criteria, the merge, and anything hard to undo.
- **Adapt:**
  - `checks.fast`: the project's format, lint and type-check commands, cheapest first (see the
    stack profile). `checks.docs` if documents live outside `spry/` and `*.md`.
  - CI: take the new `templates/ci-github.yml`, which gives fast checks a job of their own and
    skips them and the tests when no code changed.
  - `AGENTS.md` *Commands*: `spry.py gate` replaces the two test lines (see `templates/agents.md`).
- **Migrate:**
  - Tests citing a criterion only in a comment no longer prove it. `spry check` warns for each
    one; move the ID into the test's title string or docstring.
  - Closed slices are not re-checked. An open slice's Falsify table needs a row for every control
    `falsify suggest` lists before it merges.

## CH-5 · The trunk is read, not assumed

- **Date:** 2026-10-09 · **Version:** 0.4.1
- **Touches:** `process/setup.md`
- **Why:** setup left `main_branch` at the template's `main`. A project whose trunk is another
  branch (pulse-v2's is `dev`) would branch slices from the wrong place, and falsify, `merge-check`
  and CI would compare against it.
- **Adapt:** nothing
- **Migrate:** check `main_branch` in `spry/spry.config.json` against the repository's default
  branch.

## CH-6 · A coverage page

- **Date:** 2026-10-09 · **Version:** 0.5.0
- **Touches:** `tool/spry.py` (`coverage`, `index` fills `spry/COVERAGE.md`),
  `process/templates/{coverage,project-readme,roadmap}.md`, `process/setup.md`, `skills/status`
- **Why:** progress showed item by item, in each README and in `status`. Nothing said how much of
  the whole plan was defined, built and proven, or listed the stories whose slices were all closed
  while a criterion still had no proof — the view writ's `COVERAGE.md` gave.
- **Adapt:** nothing
- **Migrate:** add `spry/COVERAGE.md` from `templates/coverage.md`; add the Coverage line to
  `spry/README.md` (*Start here*) and below the milestones block in `spry/plan/README.md`.

## CH-7 · writ's slice summaries are kept

- **Date:** 2026-10-09 · **Version:** 0.6.0
- **Touches:** `process/from-writ.md`, `tool/spry.py` (`check` skips `spry/history/<source>/`;
  `find` lists it last, marked `history`)
- **Why:** adopt left writ's slice summaries only in git history, so each `Built under writ` slice
  said where it came from and nothing about what was built, how, which options were rejected, or
  what was deliberately left out.
- **Adapt:** nothing
- **Migrate:** only for a project adopted from writ: follow `process/from-writ.md` → *Adopted
  before CH-7*.

## CH-8 · writ's requirement details become stories

- **Date:** 2026-10-09 · **Version:** 0.7.0
- **Touches:** `process/from-writ.md`
- **Why:** adopt left requirement detail files out. A detail file says what a person would see —
  job stories, personas, boundary cases, scenarios — and runs to hundreds of lines, so turning only
  its requirement into a story or criterion lost most of it.
- **Adapt:** nothing
- **Migrate:** nothing. It applies only to adopting a writ project that kept detail files.

## CH-9 · After a merge, test only what the PR's checks never saw

- **Date:** 2026-10-09 · **Version:** 0.7.1
- **Touches:** `process/merging.md` (*Merge* steps 7–8), `skills/merge`
- **Why:** after every merge the full suite ran again, on CI or by hand, even when the main branch
  had not moved: the merged code was the code the PR's checks had just passed. On a project whose
  CI runs only on pull requests, that meant a full local gate after each merge.
- **Adapt:** a project with its own after-merge rule (in `AGENTS.md`, say) words it the same way:
  run it only when `spry.py changed --base <PR head>` prints `code=true`.
- **Migrate:** nothing

## CH-10 · A backlog page, and fresh pages on any branch

- **Date:** 2026-10-09 · **Version:** 0.8.0
- **Touches:** `tool/spry.py` (`backlog`, `view`, `hooks`, `index --restore`; `index` fills
  `spry/BACKLOG.md`; `check --base` refuses generated blocks a branch changed),
  `process/templates/{backlog,project-readme,roadmap,ci-github.yml}`, `process/setup.md`,
  `process/slicing.md`, `skills/{slice-open,status}`
- **Why:** choosing the next piece of work meant opening every story, task and bug folder. Nothing
  listed what was being built, what was ready, what still needed slicing or planning, or what was
  blocked and on what — the view writ's `SLICE-QUEUE.md` gave, there kept in order by hand. And the
  generated pages showed the main branch as of CI's last run: running `spry index` locally to see
  more was the way to a conflicting pull request.
- **Adapt:** whether to offer `spry hooks` to each person (one run per clone): after a checkout or a
  pull that changed the plan or a test, they refresh `.spry/view/` and say so.
- **Migrate:** add `spry/BACKLOG.md` from `templates/backlog.md`; add the Backlog line to
  `spry/README.md` (*Start here*) and below the milestones block in `spry/plan/README.md`; in
  `.github/workflows/spry.yml`, add the `git fetch` step before `spry index` in the `index` job, and
  pass `--base` to `check` on pull requests if the workflow does not already.

## CH-11 · The backlog says what each row is part of

- **Date:** 2026-10-09 · **Version:** 0.8.1
- **Touches:** `tool/spry.py` (`backlog`)
- **Why:** a backlog row named only the slice and its story, task or bug. A slice's title rarely
  says which milestone, epic or feature it serves, so choosing one meant opening it.
- **Adapt:** nothing
- **Migrate:** nothing — CI's next `spry index` rewrites the page.

## CH-12 · Fresh eyes on any pull request, posted line by line

- **Date:** 2026-10-09 · **Version:** 0.9.0
- **Touches:** `process/reviewing.md` (new; *Review* moves out of `process/merging.md`),
  `process/interview.md` (*Finishing* offers a review), `process/from-writ.md`, `skills/review`,
  `tool/spry.py` (`review-check`)
- **Why:**
  - `review` knew only slice PRs. A plan PR on a team, or a plan item a solo person committed
    straight to the main branch, had no second reader at all.
  - The review could be run by the session that wrote the work, which reads its own reasons back
    instead of the page.
  - Findings were posted as one block of text: the author had to find each line and retype each
    fix. pulse's `requirement-review` showed the better way — one comment per line, a one-click
    suggested change for wording, each finding verified on its line before anyone sees it.
  - GitHub refuses `REQUEST_CHANGES` on your own PR, which is every PR when solo, and a comment
    anchored outside the diff fails only when it is posted.
- **Adapt:** nothing
- **Migrate:** a project with its own requirement-review skill (pulse) may retire it for `review`.

## CH-13 · The backlog says what each row unblocks and what holds it up

- **Date:** 2026-10-09 · **Version:** 0.10.0
- **Touches:** `tool/spry.py` (`backlog`, `check`), `process/slicing.md` (*Split*),
  `process/conflicts.md`, `skills/slice`
- **Why:**
  - Two ready rows looked alike: nothing said that finishing one would free other work.
  - A blocked row named its blocker but not whether anyone was on it — in progress, ready, or not
    even sliced.
  - `slice` ordered slices "each building on the last" without writing it down, so a slice that
    needed the one before it showed as ready beside it, and two people could pick up both.
  - A `blocked_by` naming a dropped item, or one going in a circle, kept items blocked forever with
    no error.
- **Adapt:** nothing
- **Migrate:** run `spry check`: fix each dropped blocker or circle it names, by removing the entry.
  Slices planned earlier keep their order unwritten; add `blocked_by` where one needs another.

## CH-14 · Fewer re-runs, and the question comes last

- **Date:** 2026-10-09 · **Version:** 0.11.0
- **Touches:** `tool/spry.py` (`gate`, `falsify run`, `falsify --record`, `merge-check`, `check`),
  `process/slicing.md` (*While building*, *Close*), `process/chat.md`, `templates/agents.md`,
  `templates/spry.config.json` (`tests.retry`), `stacks/*`
- **Why:** from the connect pilot, SL-158 to SL-162.
  - The gate ran 3–5 times a slice: affected packages at full concurrency timed out tests the
    change never touched, on a loaded laptop.
  - `merge-check` matched falsify rows by the label `suggest` wrote, so a row renamed in plain words
    blocked the merge and falsify ran again in full — about ten minutes, three times.
  - A control whose criterion about 60 files cite ran all 60 when the one test naming its source
    file would have caught it.
  - A test title with `<token>` inside a generated proof block was flagged as a leftover placeholder.
  - Replies put `ASK` first, ahead of the findings the question turns on.
- **Adapt:** set `tests.retry` — the affected tests with no parallelism (`stacks/<stack>.md`); leave
  it empty to never retry. `tests.retry_when` overrides what counts as a timeout.
- **Migrate:** a project that copied the reply order into its `AGENTS.md` moves `ASK` last. Falsify
  rows recorded earlier have no key and still match by label.

## CH-15 · A merge when CI never ran, and review to merge in one answer

- **Date:** 2026-10-09 · **Version:** 0.12.0
- **Touches:** `process/merging.md` (steps 1, 6, 8), `process/reviewing.md` (§4, §5a),
  `skills/merge`, `skills/review`, `tool/spry.py` (`merge-message --ci-local`)
- **Why:** from the connect pilot, SL-157 to SL-162.
  - A GitHub billing lock kept CI from starting for the whole pilot. All six merges went ahead on a
    rule kept only in the agent's memory, and the merge procedure had no word for a check that never
    ran — only red, which says stop.
  - Four of five reviews took three answers — post, fix, merge — where the person wanted one: "fix
    the two Should items, then merge".
- **Adapt:** nothing
- **Migrate:** a project that kept a "CI is down, merge on a local gate" rule in memory or in
  `AGENTS.md` drops it; step 1 of `merging.md` now holds it.

## CH-16 · Update sees the newest spry; falsify for slices with no guard

- **Date:** 2026-10-09 · **Version:** 0.13.0
- **Touches:** `process/updating.md` (§0), `skills/update`, `process/slicing.md` (*Close*),
  `tool/spry.py` (`falsify suggest`, `merge-check`)
- **Why:** from the connect pilot.
  - `/spry:update` said "nothing new" twice while a newer spry was published: it read the
    changelog of the copy installed. The person updated the marketplace and plugin by hand.
  - `falsify suggest` drafted nothing for SL-161 (a test-only change) and SL-162 (a keyed digest,
    no guard), and `merge-check` blocked on the empty table, so the agent wrote both plans by hand.
  - `suggest` read added lines in Markdown outside `spry/` as source.
- **Adapt:** nothing
- **Migrate:** nothing. This update itself still runs from the old copy: update the plugin by hand
  once (`claude plugin marketplace update`, `claude plugin update spry@<marketplace>`,
  `/reload-plugins`); from then on `/spry:update` does it.

## CH-17 · Status fits a big plan

- **Date:** 2026-10-09 · **Version:** 0.13.1
- **Touches:** `tool/spry.py` (`status`), `skills/status`
- **Why:** on connect, `status` printed 778 lines, every level down to slices; twice the agent cut
  it to milestones and epics by hand. Now, with no level, it prints only the levels that fit in 100
  lines and says how to go deeper — `status <ID>` for one branch, `--level`, or `--all`.
- **Adapt:** nothing
- **Migrate:** nothing

## CH-18 · A GitHub issue per slice, and slice-open that only asks

- **Date:** 2026-10-09 · **Version:** 0.14.0
- **Touches:** `tool/spry.py` (`check`, `issue-body`, `pr-body`, `merge-message`),
  `process/slicing.md` (*Open*, *Close*), `process/setup.md` (§2 b), `process/chat.md` (*Asks*),
  `skills/slice-open`, `skills/slice-close`, `templates/spry.config.json` (`slices`)
- **Why:** connect and pulse-v2 both kept writ's issue per slice: people outside the repository
  follow issues, and a frozen copy of the work order as agreed shows how far the slice moved from
  it. connect also made `slice-open` list slices without recommending one — the plan order knows
  dependencies, not an unsettled design or another team's date — and "propose, then confirm" made
  "no, the other one" feel like a correction.
- **Adapt:**
  - `slices.issue: true` — `slice-open` makes the issue before the branch (`spry.py issue-body`),
    the slice gets `issue:`, `slice-close` comments the close summary, the merge closes it.
  - `slices.pick: ask` — `slice-open` with no ID lists four ready slices and recommends none.
- **Migrate:** a project that already makes issues sets `slices.issue: true` and drops its local
  rule; slices already open keep their `issue:` (a number, no `#`).

## CH-19 · Small fixes from the pilot

- **Date:** 2026-10-09 · **Version:** 0.14.1
- **Touches:** `tool/spry.py` (`link`, `index`, `check`), `process/slicing.md` (*Open*),
  `templates/agents.md`
- **Why:** from the connect pilot, each seen once or twice.
  - SL-162's `pr:` was set with `sed`. `spry.py link SL-n --pr N` (also `--branch`, `--issue`) sets
    them in the front-matter, numbers only.
  - The agent looked for `spry.config.json` at the repository root three times; `AGENTS.md` now
    says where it is.
  - `index` warned about 20 folder indexes with no `summary`, ignored since adoption. A folder's
    index line now shows its count when it has no summary, and says nothing.
  - A bug's slice listing a story's criteria under `covers` got "the parent is not a story", which
    did not say what to do. It now does: `covers: []`, and the test still cites the criterion.
- **Adapt:** nothing
- **Migrate:** add the `Config:` line under `## Project` in `AGENTS.md`.

## CH-20 · IDs and slice claims taken on the main branch

- **Date:** 2026-10-10 · **Version:** 0.15.0
- **Touches:** `tool/spry.py` (`new`, `claim`, `release`, `check --base`, `merge-check`, `backlog`,
  `related`), `process/slicing.md` (*Split*, *Open*, *Close*, *Slices side by side*, *IDs and
  claims*), `process/merging.md` (step 5), `process/planning.md`, `process/recording.md`,
  `process/setup.md` (§2 b, §4), `skills/{slice-open,slice-close,record,bug,task}`,
  `templates/spry.config.json` (`mint`), `templates/ci-github.yml` (comment)
- **Why:** from connect, running sessions side by side on one repository.
  - Two branches each ran `new task` and took the same number. `check` saw it only after the
    merge, when the number was already in branch names, PR titles, `blocked_by`, trailers and test
    names. Most came from bugs, tasks and decisions found mid-slice.
  - `slice-open` set `state: open` on the slice branch, so the main branch's backlog still offered
    the slice, and a second session opened it too.
- **Adapt:** `mint` in config.
  - `main` — the main branch is the counter and the push is the lock. `new` (any type with an ID)
    takes the number in a temporary worktree of `origin/<main>`, pushes `docs(plan): new <ID> …`
    there, retrying when someone pushed first, then merges it into the current branch. `claim
    SL-n` sets `branch:` on the slice there and cuts the branch from that commit; a second claim is
    refused, naming the branch. Offline or refused → it stops and writes nothing. Needs a main
    branch that takes a direct commit of documents.
  - `local` (the default when the key is missing) — as 0.14.1. `check --base origin/<main>` and
    `merge-check --base` now name an ID the branch and the main branch both took, before the merge.
- **Migrate:** add `"mint": "main"` or `"mint": "local"` to `spry/spry.config.json`. A slice already
  being built on a branch needs nothing: `claim` refuses it, because its branch exists. To show it
  as claimed on the main branch too, `spry.py link SL-n --branch <branch>` there and commit.

## CH-21 · writ's documents move into spry, not into history

- **Date:** 2026-10-14 · **Version:** 0.16.0
- **Touches:** `process/from-writ.md` (§1.4 with a `kind` column, §1.7, §1.8 new, §2 steps 3, 4,
  7 and 10, *Adopted before CH-21*), `process/qa.md`, `templates/checks.md` (`### Before you
  start`, several scenarios per AC, `## Runs under writ`)
- **Why:** from connect, before pulse-v2's adopt.
  - Requirement details, QA scenarios and specs are written for people who don't build software,
    and they won't dig through writ's history. `history` had no limit, so connect sent 17 of its 46
    documents there, among them 231 amendments holding the reasoning behind decisions still in
    force.
  - Only each `##` heading of a detail file was checked, so a case could be lost inside a section,
    or summarised away to fit a story's line budget.
  - Manual test scenarios had no row of their own.
  - writ's recorded runs, imported as check-log rows, would prove criteria writ never satisfied, or
    un-prove ones a test proves. They now sit in `## Runs under writ`, which proves nothing.
- **Adapt:** nothing
- **Migrate:** a project adopted from writ before 0.16.0 follows `from-writ.md` *Adopted before
  CH-21*.

## CH-22 · Falsify for a bug's slice

- **Date:** 2026-10-14 · **Version:** 0.16.1
- **Touches:** `tool/spry.py` (test scan, `falsify run`, `falsify suggest`), `process/slicing.md`
  (*Close*)
- **Why:** a bug has no criteria, so its tests name the bug (`B-40 …`). `falsify run` looked up
  `expect` only among `S-n/AC-m` citations and refused the plan ("no test cites B-40"), so every
  control of a bug's slice was probed by hand and accepted at the merge — 7 and 5 controls on two
  slices in a row (issue #1).
- **Adapt:** nothing
- **Migrate:** nothing

## CH-23 · falsify on Windows

- **Date:** 2026-10-14 · **Version:** 0.16.2
- **Touches:** `tool/spry.py` (`shell_quote`, `run_tests`, `stop_group`, `borrow`, `unborrow`,
  `parallel_blocker`, parallel falsify cleanup, `write`)
- **Why:** pulse-v2 has people on Windows (its #475), and none of this had run there.
  - Test paths went to the runner with `\`, so `shlex.quote` wrapped each in single quotes, which
    cmd.exe passes on literally: the runner found no files, and every control failed. Paths now go
    with `/`, double-quoted for cmd when needed; a path with `%` or `"` is refused.
  - Windows has no process groups: a timeout stopped the shell and left its test workers running
    against the mutated file. `taskkill /T /F` now stops the whole tree.
  - Parallel falsify links `node_modules` into each worktree. A symlink needs Developer Mode or an
    administrator there; a junction is now made instead, and when that fails too the refusal says
    what to do.
  - Cleanup now removes every borrowed link itself before `git worktree remove`. Git on Windows
    walks into a junction as if it were a folder, so it would have deleted the main tree's
    dependencies through it.
  - pnpm links a package's dependencies with junctions on Windows, which a copy follows, so a
    worktree would test the unmutated packages. With pnpm, Windows runs falsify one control at a
    time.
  - Files were written with CRLF on Windows; now always LF.
- **Adapt:** nothing
- **Migrate:** nothing

## CH-24 · A writ detail file becomes a feature, and nothing in it is lost

- **Date:** 2026-10-14 · **Version:** 0.17.0
- **Touches:** `process/from-writ.md` (§1.7 rewritten, §1.8, §2 steps 3, 5 and 10)
- **Why:** checked against pulse-v2's 26 detail files (188 jobs) before its pre-work.
  - §1.7 could send content only to a story, so a file holding about seven jobs had no place for
    what it says about the whole requirement: summary, personas, fence, open questions.
  - Personas went to the story's *As*, which holds one role: every *May not*, the permission
    cases, had nowhere to go.
  - Fields tables went to `checks.md` whole, so a default for a blank field was a test step, never
    a criterion.
  - Open questions went to §1.6, and adopt waits until every §1.6 question has an answer: 21 files
    carry some, all for the requirement owner.
  - Reconciliation went to history whole, including 22 `fix`, 8 `change-request` and 4 `open`
    rows: known defects and pending changes vanished, and a criterion with an open defect was
    counted as built.
  - Front matter had no row: a story from a draft nobody reviewed went `ready`.
  - A scenario's *Not testable yet* reached only the mapping file.
  - A fresh-eyes read against two real files found more with no place: the title line, the
    summary's definitions, rules and build state, field limits and refused blanks (a case left as
    only a step), story tags (`[MVP]`, `[P1 — …]`) and waits, items about no single act, answered
    questions read as open, two *Before you start* sections in one `checks.md`, scenarios that
    check several criteria, a bug with no severity, *Related* with no rule, scenario headings
    that collide across files, and conflicts settled by a fix slice's later `holds` row read as
    still open. A feature had no budget rule, so a large
    one could only be summarised.
- **Adapt:** nothing
- **Migrate:** nothing — the only project adopted from writ had no detail files.

## CH-25 · A done page, and a type and a number on every backlog row

- **Date:** 2026-10-14 · **Version:** 0.18.0
- **Touches:** `tool/spry.py` (`done`; `index` and `view` write `spry/DONE.md`; the backlog's *Type*
  column and numbered rows; `check` and `merge-check` on `closed:`),
  `process/templates/{done,backlog,slice,project-readme,roadmap}.md`,
  `process/{setup,slicing,reviewing,from-writ}.md`
- **Why:** the backlog said what was left and the coverage page how much was done, but nothing listed
  what was finished, or when. On the backlog, telling a bug's slice from a story's meant reading to
  the end of *Part of*, and only *Ready to build* numbered its rows, so no other row could be named
  by its place.
  - A slice carries no date, and a merge date read from git differs by clone: CI's index job checks
    out one commit. The date is now `closed:` in the slice, set with `state: closed`.
- **Adapt:** nothing
- **Migrate:** add `spry/DONE.md` from `templates/done.md`; add the Done line to `spry/README.md`
  (*Start here*) and after the Backlog link in `spry/plan/README.md`; add the *Type* sentence to the
  intro in `spry/BACKLOG.md`. Closed slices may get `closed:` from their merge commit
  (`git log -1 --format=%cs --grep "^Slice: SL-<n>$"`); one without it dates its item `—`.

## CH-26 · A criterion that changes under its manual checks

- **Date:** 2026-10-14 · **Version:** 0.19.0
- **Touches:** `tool/spry.py` (`check --base`: `changed_criteria`, `manual_reliance`; `criteria_edits`;
  `git` output read as UTF-8),
  `process/{qa,merging}.md`
- **Why:** `check --base` warned when a criterion's text changed only if a test cited it. When only
  the scenarios in the story's `checks.md` relied on it, a reworded criterion went green: the
  scenarios still checked the old wording, and a `pass` logged before the change kept it proven.
  From issue #2. The warning names each scenario and row still as it was where the branch left the
  main branch; changing a scenario takes it off, and a run logged since then takes them all off.
  Scenarios the branch wrote, and a criterion it struck, ask for no re-read.
  - `check --base`, `merge-check --base` and `pr-body --base` compared criteria with the main
    branch as it is now, so a branch that had not merged main in was blamed for main's rewording.
    All three now compare where the branch left it.
  - On Windows, `git` output was read in the local code page, so a criterion with `·` or `é` read
    as changed under `check --base`; it is now read as UTF-8.
- **Adapt:** nothing
- **Migrate:** nothing

## CH-27 · Scenarios a tester can run cold

- **Date:** 2026-10-14 · **Version:** 0.20.0
- **Touches:** `process/templates/checks.md`, `process/qa.md`, `process/from-writ.md` (§1.8),
  `tool/spry.py` (`check` reads every AC a scenario heading names)
- **Why:** a scenario said what to do and what to see, but not what kind of case it was, where in
  the product it ran, or whether it could run yet; so a story of only happy paths looked done, and a
  case written ahead of its screen looked runnable. *Before you start* said what was needed but not
  who provides it, and a tester found out three scenarios in. Steps named buttons, and went stale
  the week a screen moved. Taken from pulse-v2's writ template, without its *Given* / *Expect*:
  `<what to do> → <what you should see>` already does that job.
  - Each scenario opens with `**Type** … · **Where** … · **Ready** …`. Seven types: happy path,
    negative, permission, another organisation, repeat, at once, boundary.
  - *Before you start* is a *What is needed | Who provides it* table, and a **Not through the
    screen** line when the product cannot set something up.
  - Steps say what to achieve, not what to press; what you should see must be something you could
    be wrong about, and a refusal names what must not happen.
  - The scenario list is read back and cut before any steps are written; scenarios that change
    data use their own, so they run in any order; a story with only happy paths sends its owner a
    question, not a guessed case; a `fail` names its scenario.
  - `check` enforces none of it. It did read only the first AC of `### AC-1, AC-3 · …`; it now
    reads every one.
- **Adapt:** in `process/qa.md` and the template's guide: the types — `another organisation` fits
  a product with tenants; drop it or name your own — and what a tester has, which for a product
  with no screens (a CLI, an API) is not a browser.
- **Migrate:** nothing — scenarios already written stay valid; new ones take the new form, and an
  old one takes it when it is next edited.

## CH-28 · The gate skips a branch that changed only documents

- **Date:** 2026-10-15 · **Version:** 0.21.0
- **Touches:** `tool/spry.py` (`gate`, `changed --base`)
- **Why:** the gate skipped its steps only while `.spry/green` matched the code. A fresh worktree
  has no stamp, and a rebase brings in other merges' code, so a branch that touched only
  `checks.docs` ran format, lint, types and affected tests on code it never changed — 58s and more
  on pulse-v2 (#495, #496, #574).
  - After `spry check`, when nothing outside `checks.docs` changed since the branch left
    `origin/<main>` — from the merge base, so what a rebase brought in is not the branch's; working
    tree and untracked files included — the gate says `– … skipped: only documents changed since
    origin/<main>` and stops. Nothing is stamped.
  - Unsure — no `origin/<main>`, git fails — runs every step, as before. `--force` still runs them.
  - A code file renamed to a document path (`tool.py` → `tool.md`, or a script moved under
    `spry/`) counts as code removed. `changed --base` listed only the new name, so CI could
    print `code=false` for it too.
- **Adapt:** nothing
- **Migrate:** nothing — drop any local patch that did the same.

## CH-29 · `mint: main` checks out only `spry/`

- **Date:** 2026-10-15 · **Version:** 0.22.0
- **Touches:** `tool/spry.py` (`on_main` — `new`, `claim`, `release`)
- **Why:** with `mint: main`, each `new`, `claim` and `release` checked out the whole repository into
  a temporary worktree. On connect (3,733 files, macOS with a virus scanner reading every file
  written) that took over 6 minutes, and the project's `post-checkout` hook ran there too.
  - The worktree now checks out only `spry/` — all the step reads or writes. The commit still holds
    every other file unchanged. Measured on connect: 11 s.
  - The sparse setting is passed per command, so the project's git config is never changed; the
    project's hooks (checkout, commit, push) do not run in the temporary worktree. A folder name
    with `[`, `*` or `?` in it is escaped in the sparse pattern.
- **Adapt:** nothing
- **Migrate:** nothing

## CH-30 · `falsify run --record` keeps the rows it did not run

- **Date:** 2026-10-15 · **Version:** 0.22.0
- **Touches:** `tool/spry.py` (`record_falsify`, `falsify run --replace`), `process/slicing.md`
- **Why:** `--record` replaced the whole Falsify table, so running only the survivors after adding
  their tests wiped every other row, and `merge-check` then reported those controls as not run.
  - A row is matched by its `<!-- f:… -->` key and replaced in place; a row written by hand, with
    no key, is matched by its control cell. A new control is added at the end; every other row
    stays, and the run says how many it kept.
  - A control whose line changed has a new key, so its old row stays too: `--replace` with the
    whole plan writes the table afresh, as `--record` did before.
  - Two mutations of one line in one run keep both rows.
- **Adapt:** nothing
- **Migrate:** nothing — a table a subset run already emptied: run the whole plan with `--replace`.

## CH-31 · Close falsifies before the gate

- **Date:** 2026-10-15 · **Version:** 0.22.0
- **Touches:** `process/slicing.md` (*Close*), `process/reviewing.md` (§5a step 3),
  `skills/slice-close`
- **Why:** *Close* ran the gate, then falsify. A survivor needs a new test, which changes code and
  voids the gate's stamp, so the gate ran again — on connect's SL-195, three gates and ~22 minutes,
  the third only for falsify's tests. Falsify runs its own baseline and calls a red one
  `unreliable`, so it does not need the gate first.
  - *Close* is now: falsify (with tests for survivors) → gate → *What changed* → proof → follow-ups.
  - A review fix re-runs falsify when code changed, then the gate.
- **Adapt:** a project that copied *Close* into its own docs or skills changes the order there too.
- **Migrate:** nothing

## CH-32 · Close reviews before it proves

- **Date:** 2026-10-15 · **Version:** 0.23.0
- **Touches:** `process/slicing.md` (*While building*, *Close*), `process/reviewing.md` (§3a check 5,
  §4 Ask 1, §5a), `tool/spry.py` (`gate --fast`), `skills/slice-close`, `templates/agents.md`
- **Why:** the review came after the close, so every fix it asked for changed code that falsify and
  the gate had already passed, and both ran again; a rebase onto a main branch that had moved did
  the same, and *While building* ran the gate, tests included, on every change. One slice ran the
  gate three times and falsify twice (issue #4).
  - *Close* is now: rebase → *What changed* → proof → follow-ups → review on the draft PR, fixes
    applied → falsify → gate → close commit, PR ready. Falsify and the gate run once, on the code
    that merges.
  - `spry.py gate --fast`: `check` and the fast checks, no tests, no stamp — for each change while
    building and for review fixes at close. `spry.py gate` when a test's answer is needed.
  - The review of a draft slice PR has no Falsify rows to read; `merge-check` and the merge's ask
    cover them.
  - The close's last step runs `/spry:merge` on the review's answer *a*; otherwise it says the PR is
    ready for it. A review before the close, mid-build, fixes and stops.
- **Adapt:** a project that copied *Close* or its gate rule into its own docs or skills changes the
  order there too; `AGENTS.md` *Commands* gains the `gate --fast` line.
- **Migrate:** nothing — a slice already past its review closes as before.

## CH-33 · `/spry:merge` writes the progress tables CI did not

- **Date:** 2026-10-15 · **Version:** 0.23.0
- **Touches:** `process/merging.md` (step 8), `process/slicing.md` (*While building*),
  `skills/merge`
- **Why:** only CI's `index` job wrote the generated blocks on the main branch. While CI could not
  run — a billing lock, used-up minutes — or in a project whose CI has no `index` job, the backlog
  and the Done page went stale and nothing said so: one project had two merged slices under *Ready
  to build* and 340 stale files after a week (issue #5).
  - Merge step 8: `index --check` on the main branch after the merge; stale with no CI run left to
    write them → `index`, commit only those files as `chore(spry): refresh progress after #<n>
    [skip ci]`, push. A CI run still going on the main branch → wait for it. A protected branch
    refuses the push → stop, and say so.
- **Adapt:** a main branch that refuses direct pushes allows this one for the person merging, or
  accepts stale tables until CI runs (`mint: main` needs the same).
- **Migrate:** a main branch already stale: `spry.py index` there once, and commit.

## CH-34 · `/spry:test-all` is not a step before closing

- **Date:** 2026-10-16 · **Version:** 0.23.1
- **Touches:** `skills/test-all` (description), `process/chat.md` (examples)
- **Why:**
  - The skill's description said to run it "before closing a slice that touched shared code",
    while `slicing.md` and `testing.md` say a slice never runs the full suite. An agent choosing
    skills by their descriptions ran the whole suite at close.
  - `chat.md`'s examples did not match the worked example: S-2 had three "Done when" lines (it has
    two acceptance criteria), and SL-2 collided with an SL-3 that is the CI task.
- **Adapt:** nothing
- **Migrate:** nothing

## CH-35 · `spry serve` — browse the plan in a browser

- **Date:** 2026-10-21 · **Version:** 0.24.0
- **Touches:** `tool/spry.py` (`serve`; `index` builds its blocks from the same list),
  `process/slicing.md` (*While building*)
- **Why:** on a plan of a thousand items, clicking through folders on GitHub or in an editor to
  follow a story to its slices, blockers and proof got slow, and the committed progress pages show
  the main branch, not the working tree.
  - `python3 spry/tool/spry.py serve` opens the plan in a browser on `127.0.0.1`: the plan tree
    with done/total beside every page, each document rendered with its generated blocks built for
    the working tree, an item's front-matter as badges and links, and search (`find`).
  - Read-only, standard library only, nothing to install; documents stay the only source.
- **Adapt:** nothing — use it or not, per person.
- **Migrate:** nothing

## CH-36 · Plans deeper than Windows' 260 characters

- **Date:** 2026-10-22 · **Version:** 0.25.0
- **Touches:** `tool/spry.py` (every file call; `check`; `new` slugs)
- **Why:** on pulse-v2's Windows machines, with `LongPathsEnabled` off, every command crashed: a bug's
  slice six folders deep had a 280-character path, and Python could not open it.
  - Every call that reads, writes or lists a project's files goes through the `\\?\` prefix on
    Windows, which opens past 260 characters whatever the registry says.
  - A plan document the system still refuses is a `check` error naming it; the other commands go on
    without it.
  - `check` warns at a path over 200 characters from the repository root, which leaves under 60 for
    the clone's own folder.
  - New items get slugs of at most 20 characters, not 40: a bug's slice with three-digit IDs stays
    under 180.
- **Adapt:** nothing
- **Migrate:** nothing required. To keep editors and git working too, either shorten the folders
  `check` warns about (`git mv`, then `spry.py index`), or on each Windows machine run
  `git config --global core.longpaths true` and set `LongPathsEnabled` to 1.

## CH-37 · Fast `mint: main`, and several items in one `new`

- **Date:** 2026-10-24 · **Version:** 0.26.0
- **Touches:** `tool/spry.py` (`new`, `claim`, `release`), `process/planning.md` (§3),
  `process/slicing.md` (*Split*, *IDs and claims*), `process/setup.md`, `process/from-writ.md`,
  `skills/milestone`, `skills/epic`, `skills/feature`, `skills/story`, `skills/slice`
- **Why:** on pulse-v2, where a virus scanner makes every file open cost about 11 ms, one `new`
  took a minute: the whole plan was loaded three times — in this tree, in a temporary worktree, and
  again to check one file — and the push took 8 s of it. Writing the stories of a feature cost that
  once per story.
  - `new`, `claim` and `release` no longer load the plan. The next number, the parent and the slice
    come from file names — `git ls-tree` on the fetched main branch, or the folders here with
    `mint: local` — and only the template, the glossary and the file written are opened.
  - With `mint: main`, nothing is checked out: the commit is made with git plumbing on the fetched
    tip and pushed; `ls-remote` runs only when the push fails, to tell a race from a refusal.
  - `new` checks the new files' text before writing anything — front-matter, budget, links,
    glossary — with `mint: local` too, which used to write without a check.
  - `new story --parent F-3 --title "…" --title "…"` makes several of one type; `new --batch
    file.json` (or `-`) takes a list of `{type, title, parent, owner, key}`, where a parent may be
    the `key` of an earlier entry. One commit and one push hold them all; a race renumbers the whole
    batch; one failing `check` writes none. The planning and slicing skills create in one call.
- **Adapt:** nothing
- **Migrate:** nothing

## CH-38 · Coverage counts what is in progress

- **Date:** 2026-10-26 · **Version:** 0.27.0
- **Touches:** `tool/spry.py` (`coverage`)
- **Why:** the coverage page counted only what was done, so a plan with most of its stories half
  built read the same as one nobody had started.
  - *Totals* gains an *In progress* column: not done, and some slice under it is open or closed. A
    criterion stays proven or not.
  - *By milestone* gains *Stories in progress*.
- **Adapt:** nothing
- **Migrate:** nothing — CI's next `spry index` rewrites `spry/COVERAGE.md`.

## CH-39 · Coverage for each milestone

- **Date:** 2026-10-27 · **Version:** 0.28.0
- **Touches:** `tool/spry.py` (`coverage`)
- **Why:** *By milestone* showed stories, criteria and open bugs only — no epics, features, slices,
  tasks or fixed bugs, and no percentage — so it could not say how far one milestone had got.
  - Each milestone not done gets its own table under *By milestone*, the same as *Totals* from one
    level down: done, in progress, defined and a percentage at each level, criteria proven, slices,
    tasks and bugs.
  - A milestone that is done is one line.
  - *Totals* is unchanged.
- **Adapt:** nothing
- **Migrate:** nothing — CI's next `spry index` rewrites `spry/COVERAGE.md`.

## CH-40 · A work report for one person, and slice owners who built them

- **Date:** 2026-10-27 · **Version:** 0.29.0
- **Touches:** `skills/work-report` (new), `tool/spry.py` (`work`, `owners`; `link --owner`; `claim`
  and `merge-check` take the owner), `process/slicing.md` (*What a slice is*, *Open* steps 0 and 5)
- **Why:** nothing said what one person built in a week or a month. A slice's `owner:` could say it,
  but it was the planner's name, the template's `<name>`, or empty: no skill set it at open, and
  `claim --owner` wrote it only with `mint: main`.
  - A slice's `owner` is who builds it. `slice-open` sets it (`link SL-<n> --owner`, bare: the
    person git says is at this clone — their `team.members` name by git's `user.name` or email, or
    solo, git's `user.name`); `claim` sets it too with `mint: main`. `check` warns on an open slice
    without one; `merge-check` blocks a slice without one.
  - `spry.py work <person> --since <day> [--until <day>]` lists the person's slices closed in the
    range under the story, task or bug each builds, newest first, with what else closed there and
    by whom, their slices being built now, and closed slices it could not count. Files only, never
    git; `--json` for the skill.
  - `/spry:work-report <person> <range>` writes the report from it: 2–3 lines on each item, from
    the slices' close summaries, then the slices by ID and title. Report only.
- **Adapt:** nothing
- **Migrate:** slices opened before this have no owner, or the planner's. Once, on the main branch:
  `gh pr list --state all --limit 5000 --json number,author > .spry/prs.json`, then
  `python3 spry/tool/spry.py owners --from-prs .spry/prs.json --dry-run`. It fills each open or
  closed slice's missing owner from its pull request's author — a member's name by their
  `github` login; solo, the author's GitHub name. Show the person what it would fill, what it keeps
  because the PR's author differs (`--replace` changes those), and what it cannot fill — an author
  not in `team.members`, or no PR — which they fill by hand or leave. Solo, check the names match
  git's `user.name`, which later slices get: two spellings count as two people. Then run it without
  `--dry-run`, `spry.py check`, and commit `docs(plan): slice owners from their pull requests`.

## CH-41 · A gate for a slice that changed only tests

- **Date:** 2026-10-28 · **Version:** 0.30.0
- **Touches:** `tool/spry.py` (`gate`, `--full`; `tests.always`), `process/slicing.md` (*Close* 7),
  `process/merging.md` (step 1), `process/templates/spry.config.json`,
  `process/templates/ci-github.yml` (`affected-tests`), `stacks/generic.md`
- **Why:** a slice that changed only test files still ran the affected tests — a test file under a
  package's `src/` counts as a change to that package, so every dependent's tests ran, about 7
  minutes in one slice, though a test file cannot break another package's tests. `gate --fast`
  saved the time but stamped nothing, so the merge could not count it in place of CI. And a test
  that reads the whole tree ran only when its own package changed, so a banned word in another
  package passed the gate and turned the main branch red. From issue #11.
  - When the branch, working tree included, changed only test files (`tests.match`) and documents
    since it left the main branch, `gate` runs those files through their falsify runners instead
    of the affected tests, says so on its first line, and stamps green marked `tests-only` — a
    stamp `merging.md` step 1 counts like any other.
  - It runs the affected tests after all, and says why, when a changed file is not named as a test
    (`test_*.py`, `*_test.py`, `*.test.*`, `*.spec.*` — a conftest or a Go `_test.go` helper feeds
    tests that never name it), when any other file mentions one (a shared helper its importers
    would need), or when no falsify runner takes one. `gate --full` always does, past a tests-only
    stamp too.
  - `tests.always` — commands, each a string or `{"name", "run"}`, run after the tests on every
    gate that runs tests (not `--fast`, not a documents-only branch), and after the affected tests
    in CI's pull-request job.
  - A changed integration test runs too, so its services must be up.
- **Adapt:** `tests.always` — the checks that read the whole code tree (vocabulary, licences); a
  filter that adds one to `tests.affected` moves here — and any project script that reads
  `tests.affected` for it has to look here too. Empty when there are none. The CI workflow's
  `affected-tests` job gets one step for each.
- **Migrate:** a local process change that ran a tests-only gate by hand, and merged with
  `--ci-local "…; tests-only gate"`, is now the tool's: drop it from `slicing.md`, `merging.md` and
  `knowledge/process-changes.md`.

## CH-42 · Falsify you can trust in parallel

- **Date:** 2026-10-29 · **Version:** 0.31.0
- **Touches:** `tool/spry.py` (`falsify run`), `process/slicing.md` (*Close* 6),
  `process/templates/spry.config.json`, `stacks/{generic,python,typescript-node}.md`
- **Why:** from issues #7, #8 and #9, met in a pilot's parallel falsify runs.
  - A control was `caught` whenever the test command exited non-zero, for any reason. One run in
    ten of a 68-control plan read a mutation no test notices as `caught`, because the run broke
    first (a database not made yet, a port in use). A false `caught` hides a missing test.
  - pnpm 11 judged a worktree's borrowed `node_modules` stale and refused to run, so every baseline
    was red and every control `unreliable`. And each run made new worktrees, which a virus scanner
    reads cold: 16 s against 3 s for the same test file.
  - Every slot shared one database, Redis and port unless the project wrote its own runner to keep
    them apart.
  - Now:
    - `caught` only when the output shows a test failed: a summary line from pytest, vitest, jest,
      mocha, go, cargo, unittest, rspec or `node --test` (behind a turbo or docker compose prefix
      too), or a runner's own `failed` pattern. A run that fails without one — or with a unittest
      module that would not import, or a mocha hook that failed — is `unreliable`, noted
      `failed, but no test did: <last line>`. jest's failed `beforeAll` and a `node --test` file
      that throws as it loads still read as a failed test: `falsify.setup` is what keeps a slot
      that is not ready out of the tests.
    - Commands in a worktree run with `npm_config_verify_deps_before_run` and
      `pnpm_config_verify_deps_before_run` set to `false`.
    - Worktrees are kept between runs (`falsify.keep_worktrees`, default `true`) in the system's
      temporary folder, one set per checkout, and reset at the start of each run: checked out at
      `HEAD`, every untracked and ignored file removed. They show in `git worktree list`.
    - Every command falsify runs sees `SPRY_FALSIFY_SLOT` (1, 2, …) and `SPRY_FALSIFY_SLOTS`; serial is
      slot 1 of 1. `falsify.setup`, if set, runs once in each slot before the baseline; a setup that
      fails stops the run with no control run.
- **Adapt:**
  - A falsify runner whose output is none of those runners' (a script of your own, a wrapper that
    swallows the summary, nx or `pnpm -r` prefixing each line) gets `failed`: a pattern for the line it prints when a test failed. Check
    with one control you know is caught.
  - `falsify.setup` — with `falsify.parallel` and integration tests on a database: a command that
    creates and migrates slot `$SPRY_FALSIFY_SLOT`'s database; the tests read its name and port from
    the same variable. Empty otherwise.
  - `falsify.keep_worktrees: false` only if the temporary folder cannot hold a copy of the code per slot.
- **Migrate:** a project runner that gave each slot its own database, or passed
  `--config.verify-deps-before-run=false`, can hand both to spry: its slot setup moves to
  `falsify.setup`, keyed on `SPRY_FALSIFY_SLOT`. Rows already recorded stay as they are.

## CH-43 · Falsify for a task's slice

- **Date:** 2026-10-29 · **Version:** 0.32.0
- **Touches:** `tool/spry.py` (test scan, `falsify run`, `falsify suggest`), `process/slicing.md`
  (*Close* 6)
- **Why:** `expect` took only a criterion or a bug, and a task has neither, so no control of a
  task's slice could run: a pilot recorded 24 controls `skipped` over three slices of one task,
  several guarding real behaviour — a pool's choice, a refused slot, a database-name guard (issue
  #6). That is where set-up and refactors add safeguards.
  - Now a `T-n` in a test's name selects that test, as a `B-n` does since CH-22; `falsify
    suggest` drafts `["T-n"]` for a task's slice.
  - Any `expect` can also be a test file's path, which `tests.match` must take — for a guard a test
    older than the task already covers, which names no ID.
- **Adapt:** nothing
- **Migrate:** a task slice still open with controls recorded `skipped` because `expect` could not
  name the task can run them now: give each the task or a test file, run them, and `--record` the
  slice. Closed slices stay as they are.

## CH-44 · Pace — where a slice's time goes

- **Date:** 2026-10-29 · **Version:** 0.33.0
- **Touches:** `tool/spry.py` (`pace`; `gate`, `check`, `falsify run` and `merge-check` write the
  step log; `serve` shows the page at `/-/pace`), `process/templates/spry.config.json` (`pace`)
- **Why:** nobody could say where a slice's time went. Reading two pilots' session logs showed it
  was mostly not the agent:
  - the agent thinking and writing was 12–15% of active time;
  - checks were 19–26%;
  - waiting on a background task was 17–19%;
  - waiting on another session was 24% on one pilot;
  - waiting on the person was 12–14%.
  - `spry pace` now reports this per slice, with no switch and nothing added while working:
    - `gate`, `check`, `falsify run` and `merge-check` add one line each to
      `.spry/pace/steps.jsonl`;
    - Claude Code's session logs are read after the fact, once per size and mtime.
  - The page, `.spry/view/pace.md`:
    - each category's share, and a row per slice;
    - the phases (open, build, close, review, fixes, merge);
    - gate steps, and the slowest calls;
    - flags: the full gate failing at close, tests run twice on the same code, quiet retries,
      calls that ran to the 10-minute limit, waiting on another session or on you at merge, many
      review agents, compactions, falsify's share, the agent running the whole suite;
    - **before and after** each dated change: a `process-changes.md` row, a commit to the config
      (a new `spry_baseline` among them), or `--compare <date|CH-n|commit>`.
  - A passing `merge-check` keeps the slice's numbers in `.spry/pace/slices/`, so they outlive the
    logs Claude Code deletes after 30 days.
  - Everything stays in the clone, under `.spry/` (gitignored).
- **Adapt:** `pace.away` (minutes; a longer gap that is not a tool running counts as away, default 30),
  `pace.logs` (extra session-log folders, for a clone outside Claude Code's usual place), and
  `pace.flags` thresholds — all optional.
- **Migrate:** nothing. The first `spry pace` reads every session log Claude Code still holds for the
  clone, which can take a minute on a long project.

## CH-45 · Agent hooks — the checks said at the moment of the mistake

- **Date:** 2026-10-29 · **Version:** 0.34.0
- **Touches:** `hooks/hooks.json` (new), `tool/spry.py` (`agent-hook`), `process/setup.md` (§4),
  `process/templates/spry.config.json` (`hooks`)
- **Why:** on the pilots, rules held only while the agent remembered them:
  - nothing but the agent's memory of `merging.md` ran `merge-check` before `gh pr merge`;
  - SL-162's `pr:` was set with `sed` (CH-19);
  - the agent looked for the config at the repository root three times (CH-19);
  - SL-195 met its document problems only at close — three gates, about 22 minutes (CH-31);
  - a criterion tests cited changed unseen until `check --base` (pulse's #2, CH-26).
  - Six Claude Code hooks now say it at the moment, each switched on by itself:
    - `session` — at start, resume, clear and compaction: where the config and the tool are, the
      slice this branch builds, the person's tone, which hooks are on;
    - `link_fields` — refuses a hand edit (Edit, Write, `sed -i`, `perl -i`) of a slice's `branch`,
      `pr`, `issue` or `owner`, naming the `link` command;
    - `cited_criteria` — asks the person before a criterion a test cites changes or is dropped;
    - `check_edit` — after an edit of a document, `check` of that one file, errors sent back;
    - `merge` — `merge-check` before `gh pr merge` of a slice's pull request, from its branch,
      refused on a block; CI is still step 1's to check;
    - `check_stop` — before the agent stops with documents changed, `check`; back once for each
      state of the documents with errors.
  - Filtered by tool and an `if` rule, so a call they cannot be about starts no process. They fail
    open: `check`, CI and `merge-check` stay the authority, for every agent.
  - When the project's own copy of the tool is another version, that copy answers the hook.
- **Adapt:** `hooks.<name>`, `true` or `false` for each — missing is off. `SPRY_HOOKS=off` turns all
  of them off for one session. Needs Claude Code 2.1.295 or later (the `if` filter and
  `onFailure`), and the plugin: a project on `install --agent claude` copies the entries into its
  own `.claude/settings.json`, with `spry/tool/spry.py` for the tool.
- **Migrate:** nothing. A project that kept a local hook or a rule in `AGENTS.md` for one of these
  (no merge without `merge-check`, `link` for a slice's fields) may drop it once the hook is on.

## CH-46 · Memory check — the agent's memory, audited before it misleads

- **Date:** 2026-10-31 · **Version:** 0.35.0
- **Touches:** `skills/memory-check` (new), `tool/spry.py` (`memory-check`),
  `process/templates/spry.config.json` (`memory`)
- **Why:** Claude Code's auto-memory sits outside the repository, so nothing checks it, and its
  index is loaded into every session. Pulse's had grown to 86 lines, 15.8 KB, and held:
  - a reminder "overdue since week of 2026-09-11";
  - "spry update owed in Connect", with Pulse on 0.25.0 when it was on 0.34.0;
  - decisions whose day had passed ("Chetan decides 10-17") and work "queued as SL-A36" in a
    pull request merged on 2026-10-13;
  - "Branch protection is not set", from 2026-09-05, never checked again.
  - `/spry:memory-check` now finds such memories and proposes keep, update or delete for each, with
    its evidence. It changes nothing until the person approves:
    - obvious changes are offered together, with the agent applying them recommended;
    - each tricky one is asked about on its own, with the person editing it recommended.
  - `spry memory-check` settles what can be settled without judgement:
    - the index against the files, front-matter, and size against a budget and against what Claude
      Code loads (200 lines or 25 KB);
    - dates that have passed in a clause still to do;
    - plan items, pull requests and issues (one `gh` call per hundred numbers), commits and paths a
      memory names;
    - text the repository already holds, and memories that overlap.
  - It finds the folder from the main checkout's path, so every worktree checks the same memory, or
    from `autoMemoryDirectory` in Claude Code's settings.
- **Adapt:** `memory.index_lines`, `memory.index_bytes`, `memory.line_chars` (one index line) and
  `memory.stale_days` (a `project` memory unchanged this long is noted) — all optional; defaults 60,
  8000, 200 and 30.
- **Migrate:** nothing.

## CH-47 · Pace skill — what to change, read from where the time went

- **Date:** 2026-10-31 · **Version:** 0.36.0
- **Touches:** `skills/pace` (new), `process/templates/spry.config.json` (version only)
- **Why:** `spry pace` (CH-44) shows where a slice's time went and flags what stands out, but nothing
  turned a flag into a change: the person read the page, decided what it meant, and started
  `/spry:process-change` by hand. The design (§17) always had a skill for that step and held it
  back until the numbers had been checked on real slices.
  - `/spry:pace` runs `spry pace`; a fresh agent reads the page, the process-changes log and the
    flagged slices, and proposes one thing per finding, with its evidence: a process change, a
    config change, a bug in spry or the project, or nothing.
  - A finding needs the slices it names. With fewer than 10 slices a side, a before-and-after
    shows *too few to tell* and the skill proposes nothing from it.
  - It changes nothing: a proposal starts its skill (`/spry:process-change`, `/spry:contribute`,
    `/spry:bug`, `/spry:task`) only on the person's answer.
- **Adapt:** nothing.
- **Migrate:** nothing.

## CH-48 · Retro — time and memory read together

- **Date:** 2026-10-31 · **Version:** 0.37.0
- **Touches:** `skills/retro` (new), `process/templates/spry.config.json` (version only)
- **Why:** `/spry:pace` (CH-47) reads where time went and `/spry:memory-check` (CH-46) audits the
  agent's memory, but a rule the agent keeps relearning while slices still lose time to it shows in
  both, and nothing put the two together.
  - `/spry:retro` runs both readings; a fresh agent matches them and proposes one thing per finding,
    with its evidence: a process change, a config change, a bug in spry or the project, or nothing.
  - A memory bears on a finding only when a pace finding already stands without it. A memory alone
    is one line pointing at `/spry:memory-check`: it is per person and per checkout.
  - It changes nothing and prunes no memory; a proposal starts its skill only on the person's yes.
  - Built before `/spry:pace` was tried on real slices: read its proposals as drafts until then.
- **Adapt:** nothing.
- **Migrate:** nothing.

## CH-49 · A red gate says why

- **Date:** 2026-11-02 · **Version:** 0.38.0
- **Touches:** `tool/spry.py` (`gate`: the failure file, the unchanged-code message, every fast check
  run, `--failed`; `pace` counts `gate --failed` as a fast gate), `process/slicing.md` (While building),
  `process/templates/spry.config.json` (version only)
- **Why:** on connect 35 of 68 full gates failed, 31 of them in the affected tests, and 46 of the
  47 failed gate outputs in its session logs had been cut with `tail`, so the agent saw `✗ affected tests` and not which test:
  it ran the gate again — 12 reruns on unchanged code cost 55 minutes. The gate also stopped at the
  first failing fast check, so a second one cost another run.
  - A failing step's full output goes to `.spry/gate/last.log` (`last.json` holds what a rerun needs);
    the **last line** of a red gate names the failing steps, the failing test files (read from vitest,
    jest and pytest output) and the log, so `gate | tail -1` still shows where the cause is.
  - On the same code and the same commands the next gate does not run again: it shows the last
    failure (per checkout). `gate --force` runs it. A failure that looks like the machine (a
    timeout, `Failed to start forks worker`, a port in use, a refused connection, a missing command;
    `tests.load_when` replaces that list) does run again.
  - Every fast check runs even when one fails, and the tests wait for them. `gate.keep_going`: `fast`
    (default), `all` (the tests run anyway) or `off` (stop at the first failure, as before).
  - `gate --failed` reruns only the test files the red gate named, through the falsify runners. It
    stamps nothing; when every file passes it marks the test steps cleared, so the full gate still
    runs once before close, and a check that is still red stays red.
  - Slicing says: after a red gate read the log, fix, `gate --failed`, then the full gate once; never
    cut the gate's output.
- **Adapt:** optionally `gate.keep_going` and `tests.load_when`. A project whose tests run through turbo may add `--continue`
  to `tests.affected` so every failing package is reported in one run, and add its runner's
  worker-start error to `tests.retry_when`.
- **Migrate:** nothing.

## CH-50 · A recommendation rests on the merits

- **Date:** 2026-11-05 · **Version:** 0.39.0
- **Touches:** `process/chat.md` (Asks), `process/templates/agents.md` (Replies), `skills/pace`,
  `skills/retro`, `skills/memory-check`, `process/templates/spry.config.json` (version only)
- **Why:** `chat.md` asked for exactly one `(recommended)` with a reason per option but never said
  what a reason may be, so the agent's own convenience — less work, a smaller diff, no rerun, a
  follow-up, keeping work already done, the person's apparent lean — passed as one. `/spry:pace` and
  `/spry:retro` recommended starting every proposal before any was found.
- **Adapt:** nothing
- **Migrate:** a project's `AGENTS.md` takes the new *Replies* line from the template.

## CH-51 · Steps mode — a story's fixed costs paid once

- **Date:** 2026-11-06 · **Version:** 0.40.0
- **Touches:** `tool/spry.py` (`step`; steps in `check`, `check --base`, `merge-check`, `pr-body`,
  `merge-message`, pace's review-agent flag; the `step_commit` hook and the `session` hook's step
  line), `hooks/hooks.json`, `process/slicing.md` (*Steps*), `process/reviewing.md` (§2, §3a, §5a),
  `process/merging.md`, `process/setup.md`, `process/templates/spry.config.json` (`slices.mode`,
  `slices.steps`, `hooks.step_commit`), `skills/{slice,slice-open,slice-close,review}`
- **Why:** each slice pays the same fixed costs whatever its size — a work order, a review agent,
  falsify, a full gate, two CI runs and a merge wait — and the pilots spent 19–26% of active time in
  checks and up to half the merge phase waiting. Connect tried one slice per story built commit by
  commit as an instruction, and the agent did not always follow it. Now the tool makes each step's
  commit after the fast checks, works out the next step from the commits, the review reads one step
  per agent plus the seams, and `merge-check` blocks a step missing, doubled, out of order or not
  folded in.
- **Adapt:** ask which `slices.mode` the project wants — `split` (as before) or `steps` — and write
  it with `slices.steps` (`max` 5, `max_lines` 800) and `hooks.step_commit: true`; a missing
  `slices.mode` is `split`. Stories already sliced keep their slices; `steps` applies from the next
  `/spry:slice`.
- **Migrate:** nothing — a slice without `### Steps` is one step, as before.

## CH-52 · Issues are requests, not slices

- **Date:** 2026-11-14 · **Version:** 0.41.0
- **Touches:** `tool/spry.py` (`issues`; `link <item> --issue`; `issues:` in `check`; `issue-body`,
  the `Closes #n` trailer, `slices.issue` and its `check` rule removed; `link_fields` no longer
  guards a slice's `issue`), `process/planning.md` (*From a GitHub issue*), `process/slicing.md`
  (Open, Close), `process/merging.md` (step 8), `process/setup.md` (topic b, files),
  `process/templates/ci-github.yml` (`index` job), `process/templates/issue-forms/` (new),
  `process/templates/spry.config.json`, `skills/{bug,feature,story,epic,milestone,task,merge,status,slice-open,slice-close}`
- **Why:** a GitHub issue per slice answered nobody: developers read the PR, and the people outside
  the team who follow issues need the request they made, not the slices it became. And it broke —
  the `Closes #n` trailer reached GitHub only through `/spry:merge`, so on pulse-v2 28 issues of
  closed slices stayed open after merges made another way, and 4 on connect. Meanwhile real requests
  sat in issues the plan never answered: pulse-v2's #350 was half taken into B-46 and #340 settled in
  D-173, both still open with no word. Now anyone asks in an issue; once agreed there, a planning
  skill (`/spry:bug #42`, `/spry:story #42` …) writes the item and names the issue in `issues:`;
  `spry issues --sync` gives each open issue one `spry:` label — `accepted`, `ready`, `in-progress`,
  `done`, `declined`, derived from the plan — and a plain comment when it changes. It never closes
  an issue: QA closes it after testing. It is safe to run any time, so CI on the main branch,
  `/spry:merge` and a schedule can all run it, and a merge made outside the skill still arrives.
- **Adapt:**
  - when to sync: the template's `index` job runs `issues --sync` after a push to the main branch
    (with `issues: write` and `GH_TOKEN`). A project without CI on push — connect cut it for minutes
    — adds a nightly scheduled job with that step alone; `/spry:merge` syncs either way;
  - whether people ask for work in issues: if so, put `templates/issue-forms/request.yml` and
    `bug.yml` in `.github/ISSUE_TEMPLATE/`. **Ask about each template already there**, one ask
    each: replace it with spry's form · merge the fields it has and spry's lacks into spry's form
    (a row in `process-changes.md`, so a later update keeps them) · keep it beside spry's. Name
    what makes it unfit for people outside the team, if anything — a copy of a spry template, a
    label the repository lacks. A kept local field is never dropped without a yes;
  - a project whose deploy knows what it shipped may post on those issues itself
    (`issues --json`), recorded as a local process change.
- **Migrate:**
  - remove `slices.issue` from `spry.config.json` (`check` warns while it is there), and the
    issue steps from the project's copies of `slicing.md`, `slice-open` and `slice-close`;
  - `spry issues --legacy` lists the per-slice issues still open; on a yes, `--legacy --close`
    closes each with a comment saying why — `completed` for a closed slice, `not planned` otherwise.
    A slice's old `issue:` stays as history;
  - open issues no slice made are requests: list them for the person to take into the plan
    (`/spry:bug #n` …) or close — never decide one alone.

## CH-53 · The tool on Windows, and a budget that leaves the Falsify table out

- **Date:** 2026-11-14 · **Version:** 0.42.0
- **Touches:** `tool/spry.py` (`main`; `_scan_tests`; the budget in `check_text`),
  `process/writing.md` (*Size*), `process/templates/spry.config.json` (version only)
- **Why:** three things a project could only patch or work around.
  - On a cp1252 console (Windows PowerShell) the gate crashed with `UnicodeEncodeError` printing `✓`
    and `✗` unless `PYTHONIOENCODING` was set by hand. The tool now writes UTF-8 whatever the
    console says.
  - Test citations were listed in the order the file system walks a folder, which differs between
    NTFS and Linux: `index` on Windows rewrote 251 READMEs of a clean main branch on pulse-v2
    (*Proven by*, *Cited at*). They are now sorted by path and line.
  - `check` counted the tool-written `### Falsify` table against a slice's line budget. `falsify run
    --record` writes one row per control and `merge-check` needs every row, so a slice with many
    safeguards went over on the table alone — 357 rows, 620 lines against 350 in one project — and
    nothing a person writes could bring it back: `/spry:compact` has no prose to move. The table's
    lines are now left out of the count, and the message says how many: `310 lines counted (359 of
    the Falsify table not counted), budget 350`. Prose under the heading still counts.
- **Adapt:** nothing
- **Migrate:**
  - a project that patched `spry/tool/spry.py` for the console or the citation order drops the patch;
  - a project that raised `budgets` for `SL-*.md` because of Falsify tables sets it back;
  - the first `index` after updating may reorder *Proven by* and *Cited at* lists once.

## CH-54 · Falsify: fewer controls, valid mutations, only the tests that can notice

- **Date:** 2026-11-14 · **Version:** 0.43.0
- **Touches:** `tool/spry.py` (`falsify suggest`, `falsify run`, `merge-check`), `process/slicing.md`
  (*Close* step 6), `process/templates/spry.config.json` (`falsify.controls`)
- **Why:** falsify was the longest stage of a close and its cost grew with the test suite, not the
  change. In one project over ten days it took 16.1 hours across 101 slices; of 5,106 controls
  1,100 ended `unreliable` and 1,219 `survived`. One 171-control slice needed three hours. Five
  causes, each in the tool:
  - **Any line with an operator was a control** — `||`, `&&`, `===`, `!=` — so defaults,
    pass-through code (`...(x === undefined ? {} : { x })`) and JSX conditions were drafted: about a
    third of one slice's controls guarded nothing. A control is now a line that refuses, stops or
    decides: `if` / `else if` / `unless` / `guard`, `throw`, `raise`, an error return, `assert`,
    `require`, a clause of an `if` or `while` condition written over several lines, and a comparison
    in a `WHERE`.
  - **A moved line counted as added.** A function extracted into a new file brought every old guard
    with it; their tests cite another slice's criteria, so the rows read `survived`. An added guard
    whose text the same diff removed elsewhere is now left out, and `suggest` says how many.
  - **"Delete the line" broke the parse** inside a longer expression, and the row read `unreliable —
    failed, but no test did`. A line is now deleted only when it is a statement by itself; the only
    statement under a Python `if x:` becomes `pass`; an `if (…)` with its statement on the same line
    is made never true. Anything else is drafted `mutation: write one`, and `run` refuses the plan
    until it is filled.
  - **Every control ran every test citing the slice's criteria** once it survived, integration
    files included. `suggest` now drafts each control's `files` — the citing tests that name its
    source file — and a control runs only those. When none does (`files: []`) it is reported
    `survived — no test names <file>` with nothing run, and `merge-check` blocks on that row.
  - **`merge-check` required every over-drafted control.** It follows the new draft.
- **Adapt:**
  - `falsify.controls`: `guards` (default) or `operators`, the old reach — for a project whose
    safeguards live in expressions the new rule does not see, such as predicates
    (`return a.org === b.org`);
  - a project with a local rule to rewrite mutations or narrow each control's tests by hand before
    the run can drop it.
- **Migrate:**
  - nothing for closed slices: rows for controls no longer drafted are extra, not missing;
  - a plan file written by hand with `"files": []` now means "run nothing" — remove the key to run
    every citing test;
  - the project's copy of `slicing.md` *Close* step 6 takes the three new bullets (`write one`,
    `files`, what is not drafted).

## CH-55 · One heavy run at a time, and a size that leaves generated files out

- **Date:** 2026-11-14 · **Version:** 0.44.0
- **Touches:** `tool/spry.py` (`gate`, `falsify run`, `merge-check`, `pace`), `process/slicing.md`,
  `templates/spry.config.json` (`checks.lock`, `checks.generated`)
- **Why:** two reports from one project (issue #20).
  - **Sessions in separate worktrees started a gate or a falsify run at the same moment.** On a
    16 GB machine that filled swap and pushed the load past 26; gates timed out and were retried —
    60 retries in ten days, 4.8 hours. With `checks.lock: true`, the gate's checks and tests and
    `falsify run` take one lock for as long as they run. Every worktree of a clone shares it. A run
    that has to wait says once who holds the lock and for how long, then runs. `spry check` and a
    gate skipped on its stamp never wait.
  - **The size of a slice counted generated output.** One slice read 7,443 lines, 4,710 of them a
    regenerated client, so the `slices.steps.max_lines` warning fired on slices that were not
    large. Files matching `checks.generated` are now counted apart: `merge-check` and `pace` print
    "n generated" beside the size, never inside it.
- **Adapt:**
  - `checks.lock` is off by default; nothing changes until it is turned on;
  - `checks.lock_path` names the lock file. The default is a file in the system's temporary folder
    named after the clone's common git directory. Give two clones the same path to order their
    runs too;
  - the lock is the system's own (`flock`, or a locked byte on Windows), so it goes when the
    process dies — there is no stale lock to clear;
  - a wait is over before any command starts: it does not count against `falsify.timeout`, and
    the step log records it as `waited`, outside the run's `seconds`;
  - every command the run starts sees `SPRY_LOCK_HELD`. A `spry.py gate` or `falsify run` started
    with it set runs directly, so a script that takes the lock itself can set it;
  - spry only orders the runs: a project keeps its own caps on worker counts;
  - `checks.generated` is a list of globs, empty by default — a generated client, a schema dump,
    a package manager's lock file.
- **Migrate:**
  - nothing is required;
  - a project that runs sessions side by side sets `"lock": true` under `checks`;
  - a project with generated files in the repository lists them under `checks.generated`, and
    drops any local rule to subtract them by hand;
  - the project's copy of `slicing.md` takes the line on the lock under *At the same time*, and
    "generated files not counted" beside `slices.steps.max_lines`.

## CH-56 · A slot whose baseline is red says why once and hands its controls on

- **Date:** 2026-11-14 · **Version:** 0.45.0
- **Touches:** `tool/spry.py` (`falsify run`: `baseline`, `slot_baselines`), `process/slicing.md`
- **Why:** with `falsify.parallel`, the baseline ran in the first worktree only (issue #23). A slot
  that was not ready — one sharing a database with its checkout, a set-up that did half its work,
  a dependency it lacked — was found by its controls, one at a time: each read `unreliable`, with
  no word on what broke the slot. One slice had 129 of 171 controls `unreliable` this way; the
  serial rerun took 61 minutes.
  - The baseline now runs in every slot, all at once, before any control.
  - A slot red where another slot is green is named once — `slot 2 left out — baseline broken ·
    12 test files · <the runner's command> — <its last line>` — and not used again. The other
    slots run its controls; no row reads `unreliable` for it.
  - A group red in every slot is the tests' own failure, as before: its controls are `unreliable`,
    and the baseline line now carries the runner's command and its last line — in a serial run too.
  - With every slot green, the run says and records what it did before.
- **Adapt:**
  - nothing to set;
  - the baseline costs one run per slot instead of one, at the same time — about the same wait,
    more load for its length;
  - a runner with `"parallel": false` shares something between slots, so its baseline still runs
    once, in one slot;
  - a slot left out makes the run slower, not wrong: fix what the line names, then the next run
    uses every slot again.
- **Migrate:**
  - nothing is required;
  - the project's copy of `slicing.md` *Close* step 6 takes the line on a slot `left out`.

## CH-57 · Pace shows tokens, falsify outcomes and gate reruns beside the time

- **Date:** 2026-11-14 · **Version:** 0.46.0
- **Touches:** `tool/spry.py` (`pace`, and the `gate`'s step-log line), `skills/pace`,
  `templates/spry.config.json` (`pace.token_weights`, `pace.buckets`)
- **Why:** judging one process change took four one-off scripts over the agent's session logs and
  the step log (issue #19). `pace` reported time and nothing else, so a change that saved minutes
  and cost tokens, or the other way round, could not be read from it.
  - **Tokens per slice**, from the session logs `pace` already reads: the spend in input-token
    equivalents, the main session and its subagents apart, the number of requests, the largest
    context any request carried, and the context when the close started. A request is counted
    once, though the log repeats its usage on every record.
  - **Size:** each slice's spend and active time per 100 changed lines, and a *By size* table that
    sets a slice against slices of its own size.
  - **Falsify per slice**, from the step log: runs, controls, caught, survived and unreliable,
    the time and the seconds a control took, and the last run alone.
  - **Gate reruns:** how many full gates ran tests, how many of those ran on code a full gate had
    already tested, quiet retries with the time their first attempts took, and time spent waiting
    for the lock (`checks.lock`).
  - **Before and after each change** compares all of these as well as the time.
- **Adapt:**
  - nothing to switch on; a project whose agent writes no session log sees no token line or
    column, and the same time report as before;
  - `pace.token_weights` says what one token of each kind costs against one fresh input token.
    The defaults are the usual price ratios, stated as assumptions, not looked-up prices: cache
    read 0.1, cache write 1.25 (kept 5 minutes) or 2 (kept 1 hour), output 5. Set them to your
    model's prices if they differ;
  - `pace.buckets` are the line counts where one size bucket ends and the next starts:
    300, 700, 1300, 2500;
  - *context entering close* is the first request after `/spry:slice-close` starts. A slice
    closed without the skill shows none;
  - the time a quiet retry lost is recorded from this version on. For an older line it is the
    gate's seconds less its steps', which is a few seconds over.
- **Migrate:**
  - nothing is required;
  - the first `spry pace` after the update reads every session log again, once — a minute or two
    on a long project;
  - a closed slice whose session logs Claude Code has already deleted keeps its time and shows
    `–` for tokens.

## CH-58 · A step's commit can run the test files the step touched

- **Date:** 2026-11-15 · **Version:** 0.47.0
- **Touches:** `tool/spry.py` (`step --commit`, `gate`), `process/slicing.md` (*Steps* → *Build*),
  `templates/spry.config.json` (`slices.steps.tests`, `slices.steps.tests_skip`)
- **Why:** in a slice built in steps, `step --commit` runs the fast checks and no tests, so a
  step's tests first run at the full gate, at close (issue #27). In one project's ten days, 29% of
  the affected-test runs were red and 54 of 91 repeated full gates followed a red test run. Each
  repeat is a full gate, about four minutes, and a turn at the context the close has by then.
  - With `slices.steps.tests` on, `step --commit` runs the test files the step **added or
    changed**, after the fast checks, through their `falsify.runners`. A red one refuses the
    commit and names the file, so a failing test is found in the step that wrote it.
  - Only those files. Not the affected tests, which still run once, at close. Not a file matching
    `slices.steps.tests_skip`: list there the tests that need the stack.
  - A test file no runner takes is left to the gate, and the output says so. A step that touched
    no test file runs none.
  - `gate --failed` reruns a red step test alone, as it does after any red gate.
- **Adapt:**
  - `slices.steps.tests` is off by default; turn it on when full gates at close often go red on
    the slice's own tests. `spry pace` shows that as *full gates repeated* and gates that failed;
  - it needs `falsify.runners`: with the switch on and none set, `step --commit` refuses and says so;
  - put the integration tests' glob in `slices.steps.tests_skip`, unless the stack is always up.
- **Migrate:**
  - nothing is required;
  - the project's copy of `slicing.md` *Steps* → *Build* takes the sentence on `slices.steps.tests`.

## CH-59 · A step's commit formats the step's files when format is the only red check

- **Date:** 2026-11-15 · **Version:** 0.48.0
- **Touches:** `tool/spry.py` (`step --commit`), `process/slicing.md` (*Steps* → *Build*),
  `templates/spry.config.json` (`fix` on a `checks.fast` entry), `stacks/{generic,python,typescript-node}.md`
- **Why:** a step whose only fault is formatting was refused, and the agent ran the formatter and
  committed again: a full turn, at the context a slice has by then, for a fix a command makes
  (issue #26). In one project's ten days 28% of the fast gates were red, 27 of them on format.
  - A `checks.fast` entry may carry `fix`: the same tool in write mode. When **every** red check of
    a step's fast gate has one, `step --commit` runs it on the step's files, names the files it
    changed, runs the checks again and commits.
  - A red check without a `fix` — lint, types — refuses the commit as before, and nothing is
    formatted.
  - A `fix` that fails, or changes no file, leaves the commit refused and says which.
  - Only `step --commit` does this. `gate` and `gate --fast` never change a file.
- **Adapt:**
  - add `fix` to the format check, with `{files}` where the step's files go:
    `"fix": "prettier --write --ignore-unknown {files}"`, or `"fix": "ruff format ."` for a
    formatter that should not be handed files it cannot read;
  - leave `fix` out to keep the old behaviour: a format failure refuses the commit;
  - put it on the linter only if its autofix is one you would commit unread.
- **Migrate:**
  - nothing is required;
  - the project's copy of `slicing.md` *Steps* → *Build* takes the sentence on `fix`.

## CH-60 · A design review of the work order before any code, behind a switch

- **Date:** 2026-11-15 · **Version:** 0.49.0
- **Touches:** `process/slicing.md` (*Open* step 4, and its steps renumbered), `skills/slice-open`,
  `tool/spry.py` (`merge-check`, `pace`, `check`), `templates/spry.config.json` (`slices.design_review`)
- **Why:** nothing read a slice's work order critically before it was built (issue #18). The
  review at close asks whether the code is what the work order said, so a wrong data model or API
  shape was found after the code existed, or not at all; and nobody checked that a choice the
  agent took without asking really was easy to undo.
  - With `slices.design_review` on, `/spry:slice-open` has **one new agent read the finished work
    order** before any code. It gets the slice, its parent and feature, `AGENTS.md` and the
    decisions and conventions indexes, and edits nothing.
  - It looks for a hard-to-undo choice taken without asking, an assumption no story, feature or
    decision states, a better option that is harder to build, and, in a steps slice, what one step
    needs from an earlier one. It reports Blocker, Should or Nit.
  - The opening agent verifies each finding. **A Blocker becomes an ask before any code.** An
    accepted Should changes the work order.
  - The work order's last section, `### Design review`, records `<n> Blocker, <n> Should — <n>
    asked` and each Blocker's answer.
  - `merge-check` warns when the section is missing or fewer were asked than there were Blockers.
    It does not block. `spry pace SL-n` shows the counts.
  - In one project, on three slices: 11 Blockers and 44 Shoulds, about five minutes and one agent
    a slice, and no seams Blocker at close.
- **Adapt:**
  - `slices.design_review` is off by default, and off changes nothing: no step, no section, no
    warning;
  - turn it on when reviews at close find shapes that should have been asked about, or when the
    agent's "easy to undo" has been wrong; leave it off for small slices on settled ground;
  - the four checks in *Open* step 4 are the place to name what is hard to undo in your product:
    tenancy, money, an event other teams read.
- **Migrate:**
  - nothing is required;
  - the project's copy of `slicing.md` *Open* takes step 4, and its later steps move down one; a
    local note that cites *Open* step 4, 5 or 6 by number now means 5, 6 or 7;
  - a slice already open when the switch is turned on shows the warning at its merge; accept it
    there.

## CH-61 · Pace shows what failed the gate, subagents by kind, review findings, and a change within one size

- **Date:** 2026-11-15 · **Version:** 0.50.0
- **Touches:** `tool/spry.py` (`pace`, the `gate`'s step-log line, `merge-check`),
  `process/slicing.md` (*Close* step 5), `process/reviewing.md` (§5a), `templates/slice.md`
  (`### Review`), `skills/slice-close`, `skills/pace`
- **Why:** the rest of issue #19. `pace` showed time and tokens; it could not say which lint rule
  kept failing the gate, what the subagents were for, what the reviews found, or whether a change
  helped slices of one size.
  - **Red checks:** the gate records the rules a failed fast check named — oxlint, eslint, `tsc`,
    ruff, flake8, mypy, biome. The page lists red runs per check and the rules behind most of
    them. In one project `lint` failed 144 gates over 73 slices.
  - **Subagents:** the wait for a subagent the session started was filed as *waiting on another
    session*, because Claude Code hands its report back that way. It is now *subagents waited
    on*, a group of its own. Subagents are split by what they were started for — build, design
    review, review, fix, tests, other — each with its count, its own time and its spend.
  - **The review phase** lasts until the last reviewer reports. It ended at the launch notice.
  - **Findings:** the close review's counts are recorded in the slice, under `### Review`:
    `- <n> Blocker, <n> Should, <n> Nit — <n> fixed`. The page sets them beside the design
    review's, the questions asked, and the bullets under `### Choices taken` where a project
    keeps that section. `merge-check` shows the review line.
  - **Size:** each change gets a row per size bucket with p25 / median / p75 before and after;
    *By size* shows the same quartiles; `spry pace SL-n` sets the slice against its bucket.
- **Adapt:**
  - nothing to switch on. A section appears only when a slice has something for it;
  - `### Review` is written by `/spry:slice-close`. A team whose people review by hand can leave
    it out: nothing warns, and the page shows `–`;
  - `### Choices taken` is not a spry section. A project whose own process lists the choices an
    agent took without asking gets them counted; any other sees `–`;
  - a rule is read from the usual output of each linter. A check whose output names its rules
    another way counts as the check alone — say so in an issue, with a line of the output;
  - the *review agents* flag no longer counts a design review or a fix agent.
- **Migrate:**
  - nothing is required;
  - the project's copy of `slicing.md` *Close* step 5 takes the *Record it* bullet,
    `reviewing.md` §5a step 5 its first clause, and `templates/slice.md` the `### Review` section;
  - the first `spry pace` after the update reads every session log again, once;
  - rules are recorded from this version on: an older red gate shows its check and no rule. A
    closed slice whose session logs are gone keeps the waits it had, *another session* included.

## CH-62 · A bug records the slice that introduced it, and pace counts it

- **Date:** 2026-11-15 · **Version:** 0.51.0
- **Touches:** `templates/bug.md`, `process/planning.md` (*Bugs and tasks*), `skills/bug`,
  `skills/pace`, `tool/spry.py` (`check`, `pace`, `serve`)
- **Why:** issue #28. `pace` counted what the reviews found and nothing that got past them. Whether
  bigger slices, or a process change, cost quality had no number.
  - **The field:** a bug's front matter takes `introduced_by: SL-n` — the slice whose change
    brought the bug in. `/spry:bug` asks for it once and writes it only on the person's answer.
    Empty is allowed.
  - **`check`** refuses an `introduced_by` that names anything but a slice.
  - **`spry pace SL-n`** lists the bugs later filed against the slice, with their severity. The
    page's *Findings* table has them in a column, and *By size* counts them per size.
  - **`pace --compare`** shows bugs per slice before and after the point, and under it a row per
    size bucket: slices, bugs and bugs per slice on each side.
  - A dropped bug is not counted. While no bug in the plan names a slice the page shows `–`:
    the count is unknown, not zero.
- **Adapt:**
  - nothing to switch on. A project that never fills the field sees no change;
  - the later side of a comparison reads low until its slices have aged as long as the earlier
    ones: their bugs have had less time to be found. The page says so under the table;
  - a bug that two slices made together may name both: `introduced_by: [SL-3, SL-7]`. It counts
    against each.
- **Migrate:**
  - nothing is required;
  - the project's copy of `templates/bug.md` takes the `introduced_by:` line, and `planning.md`
    *Bugs and tasks* its bullet;
  - open and closed bugs whose slice is known can take the field now: the count reaches back as
    far as the bugs are filled in.

## CH-63 · Worktrees made and handed out by spry, and a progress view over them

- **Date:** 2026-11-15 · **Version:** 0.52.0
- **Touches:** `tool/spry.py` (`worktree`, `say`, `watch`; `gate`, `step`, `falsify run`,
  `review-check` and `merge-check` write the progress log; falsify slots run `worktrees.setup`;
  `agent-hook session`, `agent-hook session_end`), `hooks/hooks.json` (*SessionEnd*),
  `skills/worktree`, `process/slicing.md` (*Slices side by side*, *Worktrees*),
  `process/merging.md` (step 8), `process/setup.md` (step 5), `templates/spry.config.json` (`worktrees`, `progress`,
  `hooks.session_end`)
- **Why:** issue #21. Someone running two to four sessions side by side gives each its own
  worktree. Spry said nothing about them, so each project invented the layout: where they live,
  which one is free, which database and ports each uses, which branch each rests on between
  slices. Falsify's slots needed the same isolation and had none: in one slice, 129 of 171 controls
  came out `unreliable` because the slots shared a database. Interrupted runs left scratch trees
  behind. And while a slice was building, its owner could not tell which session was working,
  which was stuck and which was waiting on them. One step ran for 32 minutes with nothing to show.
  - **`spry.py worktree`:** `list`; `new [name]`, under `worktrees.dir` on a home branch at the
    main branch's head, with the next free index and `worktrees.setup` run there; `claim <name|index>`,
    which refuses a worktree a live session holds and takes a stale one, saying so; `release`;
    `home`, the worktree put back on its home branch at the main branch's head; and `prune`, which
    removes the falsify scratch trees no run owns and the records of worktrees that are gone.
  - **Claims** live in the main checkout, in `.spry/worktrees/<name>.json`: the session id, the
    process and the time, written under a file lock. A claim is stale when its process is gone or
    when its worktree has written nothing for `worktrees.stale_after` hours. The session-end hook
    releases it, and the session-start hook names the worktree and warns when it is unclaimed.
  - **One set-up script:** falsify slots run `worktrees.setup` with `SPRY_WORKTREE` and
    `SPRY_FALSIFY_SLOT` both set, in place of `falsify.setup`, which stays as the older name. So a
    worktree and a slot are isolated the same way.
  - **Progress, written by the tool:** `step --commit`, `gate`, `falsify run`, `review-check`,
    `merge-check` and `worktree home` each add one line to `.spry/progress/events.jsonl` in the main
    checkout. This costs no tokens, and there is nothing for a session to forget. `spry.py say`
    adds a line by hand.
  - **`spry.py watch [-n s] [--once]`:** one panel per worktree, showing its claim, its slice and
    step (`step 2 of 4`), its last milestones and the time since. A panel that has gone quiet is
    marked. The top line says who holds the heavy-check lock. With `progress.transcripts:
    "claude-code"`, each panel also shows what the session is doing (working, running a command,
    waiting on a subagent, waiting on you), its context and its spend.
  - Open points of the issue, settled: `watch` is in `spry.py`, because the tool is one file; a
    claim never guards the main checkout, where plan-only sessions run.
- **Adapt:**
  - nothing to switch on for the progress log and `watch`;
  - add the `worktrees` block to have spry make and hand out worktrees, with `setup` the project's
    own script. Without the block, `worktree` says so and nothing else changes;
  - `progress.transcripts: "claude-code"` reads Claude Code's session logs for each panel. It is
    off by default; other agents get the tool's own lines only;
  - a project whose `falsify.setup` already isolates slots can move it to `worktrees.setup`. While
    both are set, `worktrees.setup` wins.
- **Migrate:**
  - the project's config takes `hooks.session_end: true`, for claims to end with their session;
  - the project's copies of `slicing.md` (*Slices side by side*, the *Worktrees* section) and of
    `merging.md` step 8 take the new text;
  - worktrees made by hand are claimed as they are: `worktree claim <name>` records one, with the
    index its name ends in;
  - scratch trees left by interrupted falsify runs go with one `worktree prune`.

## CH-64 · Watch names the story, task or bug of each slice, and when its session was cleared

- **Date:** 2026-11-15 · **Version:** 0.53.0
- **Touches:** `tool/spry.py` (`watch`)
- **Why:** with three or four sessions side by side, a panel's `SL-12 Due date` did not say which
  story, task or bug the slice served, so its owner opened the plan to find out. Nor did a panel
  say how long its session had run since the last `/clear` — the time a long context builds up in,
  and the sign of a session that should be cleared before its next slice.
  - The slice line starts with the ID of the item the slice sits under: `S-2 › SL-4 Due date ·
    step 2 of 3 · Page`.
  - With `progress.transcripts: "claude-code"`, the context line ends with `cleared 42m ago`, or
    `started 42m ago` for a session never cleared.
- **Adapt:** nothing.
- **Migrate:** nothing.

## CH-65 · A `/clear` keeps the session's worktree claim

- **Date:** 2026-11-15 · **Version:** 0.54.0
- **Touches:** `tool/spry.py` (`hook_session_end`, the session-start hook's worktree lines)
- **Why:** Claude Code ends a session on `/clear` and starts a new one in the same process, so the
  `session_end` hook dropped the claim and the next start said `not claimed` — every `/clear` cost
  a `worktree claim`, and a second session could take the worktree in between.
  - `session_end` with `reason: "clear"` leaves the claim.
  - The session-start hook moves a claim this process holds to the new session id.
- **Adapt:** nothing.
- **Migrate:** nothing.

## CH-66 · An index's generated lines do not count toward its budget

- **Date:** 2026-11-15 · **Version:** 0.55.0
- **Touches:** `tool/spry.py` (`check`), `process/writing.md`, `process/compacting.md`
- **Why:** an `INDEX.md` is mostly the list the tool writes between `<!-- spry:index -->` and
  `<!-- /spry:index -->`, one line per item. One project's decisions index reached 301 lines
  against a budget of 300, 292 of them generated: `check` failed every `step --commit` in every
  worktree, and `/spry:compact` had nothing to move out of a generated list.
  - `check` leaves an index's generated lines out of every budget, as it does a slice's Falsify
    table; the markers and every hand-written line still count.
  - Over budget, the message gives both numbers: `N lines counted (M of the generated index not
    counted)`.
- **Adapt:** a budget raised to fit an index can be lowered again.
- **Migrate:** nothing.

## CH-67 · Progress counts the work beside the scope

- **Date:** 2026-11-15 · **Version:** 0.56.0
- **Touches:** `tool/spry.py` (`status`, the children and coverage blocks, `serve`), `skills/status`
- **Why:** progress counted stories only, while tasks and bugs are to-do items too: a milestone
  could read 15 of 18 stories done with six bugs and two tasks still open, and nothing beside it
  said how much work was left.
  - Where tasks or bugs sit under an item, its progress adds `stories n of m` (left out where the
    count is already stories) and `all work n of m` — stories, tasks and bugs done, out of all of
    them — in `status`, the children tables and the home page.
  - `COVERAGE.md` gets an *All work* row, overall and per milestone.
  - `serve` draws one bar per milestone, epic and feature, and per top-level item on the home page:
    done stories, tasks and bugs in a colour each, out of all the work, with a tick where the
    stories alone stand.
  - *Done* is unchanged: tasks and bugs still never count toward their parent's done.
- **Adapt:** nothing.
- **Migrate:** nothing — `index` rewrites the progress tables.

## CH-68 · A cap on each step, not only the slice

- **Date:** 2026-11-15 · **Version:** 0.57.0
- **Touches:** `tool/spry.py` (`step --commit`, `merge-check`), `process/slicing.md`,
  `process/templates/spry.config.json`
- **Why:** `slices.steps.max_lines` caps the whole slice, but a reviewer reads one step at a time.
  A slice of five small steps went over the cap and was flagged, while one step of 900 lines in a
  small slice was not.
  - `slices.steps.step_lines` (default `0`, off) caps each step's commit, counted as the slice is:
    documents and `checks.generated` files left out.
  - `step --commit` prints `! step k: N lines … over slices.steps.step_lines` after the commit,
    while the step can still be split; it never refuses the commit.
  - `merge-check` warns once for each step over it, for the person to accept at the merge.
  - `max_lines: 0` turns the slice cap off.
- **Adapt:** set `slices.steps.step_lines`, and optionally `max_lines: 0` to drop the slice cap.
- **Migrate:** nothing.

## CH-69 · The gate says each step as it starts, and how long it usually takes

- **Date:** 2026-11-17 · **Version:** 0.58.0
- **Touches:** `tool/spry.py` (`gate`; every command's output), `process/slicing.md`
- **Why:** a full gate runs for minutes and said nothing until each step ended — and into a pipe,
  as an agent runs it, Python held even those lines back until the gate exited. Nobody watching
  could tell which step was running or how long was left.
  - Every command now writes each line as it goes, even into a pipe.
  - Before its steps the gate prints `– about 3m22s by the last green runs`, and before each step
    `→ affected tests · usually 3m20s`: the median of that step's last five green runs in the step
    log (§17). A step never timed green, or one that runs given files (the changed tests, a step's
    tests), is named with no estimate.
  - `process/slicing.md`: run the full gate in the background and read it as it goes.
- **Adapt:** nothing.
- **Migrate:** nothing — the estimates start from the step log the project already has.

## CH-70 · The merge's steps run by the tool: `merge-ready`, then `merge-finish`

- **Date:** 2026-11-17 · **Version:** 0.59.0
- **Touches:** `tool/spry.py` (`merge-ready`, `merge-finish`; `pace` reads both as the merge phase),
  `process/merging.md`, `skills/merge`
- **Why:** every merge had the agent run some twenty commands by hand — `gh pr checks` and each failed
  run's jobs, `pr-body` against the PR's body, `reviewDecision`, the base against the branch's files,
  the squash, the checkout and branch delete, `changed`, `gh run watch`, `index` with its push and
  three retries, `issues --sync` — each read back into the context, each a rule to get right from
  memory. Only the ask needs a judgement.
  - `merge-ready <n>` runs steps 1–5: a line per check, a stale PR body refreshed, the gate on the
    PR's head when CI never ran. It ends with the ask and the exact `merge-finish` command.
  - `merge-finish <n> [--ci-local REASON]`, on the yes, checks the CI and `merge-check` again, squashes
    with `merge-message` (`--match-head-commit`, so a push after the ask merges nothing), brings the
    tree to the main branch (a spry worktree goes home), waits for CI there only when the main
    branch moved under the PR, writes the progress tables when CI left them stale, syncs the request
    issues and names what is unblocked.
- **Adapt:** nothing.
- **Migrate:** nothing — `merge-check`, `merge-message` and the hook on `gh pr merge` stay.

## CH-71 · A slice's pull request filed by the tool: `publish open | review | ready`

- **Date:** 2026-11-17 · **Version:** 0.60.0
- **Touches:** `tool/spry.py` (`publish`; `pace` reads `publish … open` as the build starting),
  `process/slicing.md` (*Open* step 6, *Close* steps 5 and 8), `skills/{slice-open,slice-close}`
- **Why:** opening and closing a slice ended in a dozen commands by hand — set the state, `link`,
  `check`, commit, push, `gh pr create`, `link --pr`, commit, push; then at close the date, the gate,
  the trailer, the push, `pr-body` into `gh pr edit`, `gh pr ready` — each read back into the
  context, each one a step that could be skipped.
  - `publish SL-<n> open` — `state: open`, branch and owner (refused, nothing changed, when `check`
    refuses); the work order committed as the branch's first commit; pushed; a draft PR opened with
    the `pr-body` and its number linked, committed and pushed.
  - `publish SL-<n> review` — close notes committed, pushed with `--force-with-lease`, PR body
    refreshed; the PR stays a draft.
  - `publish SL-<n> ready` — `state: closed`, today's `closed:`, the gate (red → left open, nothing
    committed), the commit with `Slice:`, pushed, PR body refreshed, PR marked ready.
  - It commits only files under `spry/` and refuses while code is uncommitted.
- **Adapt:** nothing.
- **Migrate:** nothing.

## CH-72 · A skill reads only the sections of a process file it needs: `proc`

- **Date:** 2026-11-17 · **Version:** 0.61.0
- **Touches:** `tool/spry.py` (`proc`),
  `skills/{slice,slice-open,slice-close,bug,task,explore,test-all}`
- **Why:** a skill named one section of a process file, and the agent read the whole file — all
  359 lines of `slicing.md` to open a slice that uses about 120, again at close, in every session.
  - `proc <file> <section>…` prints the file's opening and each `##` section named, everything under
    it included, matched by the heading's first words; `--list` the headings and their sizes.
  - The skills above print only their sections, adding *Steps* for a slice built in steps.
- **Adapt:** a project that renamed a heading in its `spry/process/` copy updates the skill that
  names it — `proc` lists the sections when one is not found.
- **Migrate:** nothing.

## CH-73 · A failed full gate in `pace` names the step that went red

- **Date:** 2026-11-17 · **Version:** 0.62.0
- **Touches:** `tool/spry.py` (`pace`)
- **Why:** the flag said "the full gate failed N× — fast checks while building catch most of that
  earlier" whatever failed. In one project 77 of 87 red full gates failed in the affected tests,
  which fast checks never run, so the advice pointed `/spry:pace` at the wrong fix.
  - The flag names the red steps and their counts: `the full gate failed 3×: affected tests 2×,
    lint 1×`. Its hint follows what failed: fast checks for a check, the step's tests
    (`slices.steps.tests`) and `gate --failed` for a test step.
  - `--compare` gains *full gates failed in tests, per slice*, so a change aimed at red tests is
    judged on its own number.
  - A step-log line from before steps were marked red keeps today's wording.
- **Adapt:** nothing.
- **Migrate:** nothing.

## CH-74 · `pace` counts a wait for the check lock as its own category

- **Date:** 2026-11-17 · **Version:** 0.63.0
- **Touches:** `tool/spry.py` (`pace`), `process/templates/spry.config.json` (`pace.flags.lock_share`)
- **Why:** with `checks.lock` on, a gate or falsify run that sat behind another worktree's was
  counted as checks time for as long as it waited. In one project, over three days with three
  worktrees, the waits came to 6.3 h, a quarter of the gate's and falsify's wall-clock time, and
  `pace` reported checks as the largest share. That cost has a different fix: fewer sessions side by
  side, or a lighter gate in the other one.
  - A new category, *waiting for the check lock*, in the *waits* group. Each gate or falsify call
    in the session logs is matched to its step-log line (its slice, and a line written while the
    call ran), and the wait that line records moves from checks to it. A call with no match keeps
    its time, so the lock is under-counted, never over.
  - A flag above `pace.flags.lock_share` (default 0.15 of the slice's active time).
  - The *reruns* line no longer adds "waiting for the lock"; the category carries it.
- **Adapt:** `pace.flags.lock_share`. A project with `checks.lock` off records no wait, and the
  category stays empty.
- **Migrate:** nothing. The session logs are read again on the next run. A closed slice whose logs
  are gone keeps its kept split, so a `--compare` across this change shows checks' share falling.

## CH-75 · A team PR may merge without an approval

- **Date:** 2026-11-18 · **Version:** 0.64.0
- **Touches:** `tool/spry.py` (`merge-ready`, `check`), `process/merging.md`,
  `process/templates/spry.config.json` (`team.approval`)
- **Why:** with a team, `merge-ready` blocked every PR not approved. A lead who approves everyone
  else's PRs had nobody to approve their own, and a team that wants approvals as a nudge, not a
  gate, had no way to say so.
  - `team.approval.exempt`: GitHub logins whose own PRs merge without an approval.
  - `team.approval.missing`: `block` (default) or `warn` — a missing approval becomes a `!` the
    person accepts at the ask.
  - Changes requested blocks under either: it is an objection, not a missing approval.
  - GitHub's branch protection still applies; if it requires a review, `gh pr merge` refuses.
- **Adapt:** `team.approval` — leave it out to keep approvals required for everyone.
- **Migrate:** nothing.

## CH-76 · Fewer, smaller requests to the model

- **Date:** 2026-11-18 · **Version:** 0.65.0
- **Touches:** `tool/spry.py` (`brief`, `merge-ready --wait`, `pace`, `check`), `process/slicing.md`
  (*While building*, *Close* step 0), `process/reviewing.md` §2, `process/merging.md`,
  `skills/slice-close`, `skills/merge`, `skills/review`, `process/templates/spry.config.json`
  (`slices.fresh_context`)
- **Why:** in two projects' session logs, 78% of the spend was cache reads — the whole context read
  again on every request — at a median context of 155k tokens. 96% of the requests that called a
  tool called one; some 2,400 calls polled CI or slept; reviewers rebuilt the slice from thousands of
  `git show`, `sed` and `grep` calls. A step costs its requests times the session's size, so:
  - `spry.py brief SL-n` — the work order, the criteria in words and the files changed, in one
    call; `--diff` adds the whole diff, and a slice's reviewer starts with it.
  - `slice-close` starts with `brief`. When the session's context is past `slices.fresh_context`
    (150k), it stops: `/clear`, then `/spry:slice-close SL-n` — the slice file is the hand-off.
  - `merge-ready --wait [min]` waits for pending checks on the machine, in the background, and
    reports once — never a `gh pr checks` or `sleep` loop.
  - `slicing.md` → *While building*: independent reads and commands in one call; only the part of
    a file or output needed.
  - `spry pace` splits the main session's spend by phase — open, build, close, review, fixes,
    merge — to show where it went, and whether this helped.
- **Adapt:** `slices.fresh_context` — tokens; `0` turns the check off.
- **Migrate:** nothing.

## CH-77 · The rest of the token reading: backlog rows, the reviewer's half, a check at every start

- **Date:** 2026-11-18 · **Version:** 0.66.0
- **Touches:** `tool/spry.py` (`backlog`, `brief`, `merge-ready`, `pace`), `process/slicing.md`
  (*Open*), `process/reviewing.md` §2, `process/merging.md`, `skills/slice-open`, `skills/merge`,
  `skills/review`, `skills/status`, `skills/worktree`, `process/templates/spry.config.json`
  (`pace.flags.lone_share`)
- **Why:** CH-76 left part of the same reading undone. The largest outputs in two projects' logs,
  the ones over the agent's tool-result limit, were spry's own: `backlog` 42 times — 141KB in one
  project, read whole to pick one row — and whole process files read by each reviewer.
  - `backlog --section <name> --rows <n> --plain` — only the sections named, at most n rows each,
    links as their text. `slice-open` with no ID reads four rows of *Ready to build*: 4KB in place
    of 141KB in that project.
  - A reviewer reads its part of `reviewing.md` through `proc` — about half the file.
  - The context check (`slices.fresh_context`) also runs at the start of `slice-open`, through
    `brief`, and in `merge-ready` before the ask. A session that built and merged one slice no
    longer carries it into the next.
  - `brief` works on a planned slice: the slice as written, with its criteria in words.
  - `spry pace` puts a subagent's spend in the phase it started in, and shows the share of requests
    that called a tool and called only one — flagged over `pace.flags.lone_share` (0.9).
- **Adapt:** `pace.flags.lone_share` — a fraction.
- **Migrate:** nothing.

## CH-78 · Plan and build in separate sessions; the close always starts fresh

- **Date:** 2026-11-18 · **Version:** 0.67.0
- **Touches:** `skills/slice-plan` (new), `skills/slice-build` (new), `skills/slice-open`,
  `skills/slice`, `process/slicing.md` (*Open*, *Plan*, *Build*), `tool/spry.py` (`brief --as`,
  `pace`)
- **Why:** `slice-open` planned, built and closed in one session, on one model. Writing the plan and
  closing need the most judgement; building to a concrete plan needs the least, yet it ran on the
  same model. And the close carried the whole build on every request unless the session had passed
  `slices.fresh_context`.
  - `/spry:slice-plan` — the work order, the conflict check, the design review (always, whatever
    `slices.design_review` says), the branch and the draft PR; then it stops, before any code.
  - `/spry:slice-build` — builds a published work order on its branch, stops to ask when the plan
    turns out wrong or short rather than guessing, commits, and stops.
  - `/spry:slice-open` still plans and builds in one session, and now stops after the build too.
    Every close starts after `/clear`, with the slice file and the commits as the hand-off.
  - `spry.py brief SL-n --as <skill>` names the skill a context stop restarts; `spry pace` counts
    `slice-plan` as *open* and `slice-build` as *build*.
  - Which model runs each skill is the person's choice (`/model`); nothing is pinned.
- **Adapt:** nothing.
- **Migrate:** nothing.

## CH-79 · A new plan item is reviewed before it is ready

- **Date:** 2026-11-19 · **Version:** 0.68.0
- **Touches:** `process/interview.md` (*Finishing*), `process/planning.md` (§5, *Bugs and tasks*),
  `process/reviewing.md` (§1, §5), `process/templates/bug.md` (`## Evidence`),
  `process/templates/spry.config.json` (`planning.review`), `tool/spry.py` (`check`)
- **Why:** a milestone, epic, feature, story, task or bug was marked `ready` and committed first;
  `/spry:review` was only offered afterwards, in one line, and was easy to skip. What it found
  meant reopening an item that the backlog already showed as ready.
  - At *Finishing*, a new agent now reviews the draft from the working tree after the conflict
    check and before the `ready` ask. The accepted fixes go into the item's own commit. Several
    items finished in one run are reviewed together, one agent each.
  - `planning.review: "offer"` brings back the one-line offer; `"always"` is the default.
  - A bug whose `## Evidence` names a run the agent made and saw fail, that anyone can run again
    (an explore seed, a failing test, a command and its output), skips the review. A bug from a
    person's steps is reviewed like any other item.
  - `spry check` refuses a `planning.review` other than `always` or `offer`.
- **Adapt:** `planning.review` — `always` (default) or `offer`.
- **Migrate:** nothing. Items already `ready` are not re-reviewed.

## CH-80 · A dropped item reads as settled in `serve`

- **Date:** 2026-11-24 · **Version:** 0.69.0
- **Touches:** `tool/spry.py` (`serve`)
- **Why:** in the `serve` tree a dropped item was a faint empty circle, the same shape as work not
  yet started, so a reader looking for what is left counted it. It is now a green dot with its ID
  and title struck through, and its state badge on its own page is struck the same way. It still
  counts as neither done nor to do.
- **Adapt:** nothing.
- **Migrate:** nothing.

## CH-81 · A QA page in `serve`, and a check log per scenario

- **Date:** 2026-11-24 · **Version:** 0.70.0
- **Touches:** `tool/spry.py` (`serve`, `check`, proof), `process/qa.md` (*Log a check*),
  `process/templates/checks.md` (`## Check log`)
- **Why:** QA had no view of what to test next. Finding a story that had just been built, a
  criterion to run again after a fix, or one nothing checked meant opening every `checks.md`. The
  log also recorded one row per criterion, so it could not say which of several scenarios had run.
  - `spry serve` has a **QA** page (`/-/qa`), built from the stories, their slices and every
    `checks.md`. It lists, for each ready story's criteria:
    - *ready to test*: a closed slice built it, a scenario is ready, and no run is logged yet;
    - *failing*;
    - *run again*: a slice covering it, or a slice of a bug that breaks it, closed after its last pass;
    - *needs scenarios*: it has no scenario and no test cites it;
    - *waiting*: its scenarios are marked `Ready no`, with what each waits for;
    - then each story, criterion by criterion.
  - The page only reads: a run is still logged in `checks.md`.
  - The check log takes an optional `Scenario` column, holding the scenario's name, the words
    after `AC-n ·` in its heading. A criterion fails while the latest run of any of its scenarios
    failed. A row with an empty scenario is a run of the whole criterion and resets them all.
    `spry check` fails on a scenario name that the criterion has no scenario for.
- **Adapt:** nothing.
- **Migrate:** nothing. A log without the column reads exactly as before. To log per scenario,
  add `Scenario` after `AC` in the header; past rows may leave it empty.

## CH-82 · A skill starts in one call

- **Date:** 2026-11-25 · **Version:** 0.71.0
- **Touches:** `tool/spry.py` (`brief --as`, `proc --for`, `falsify`), `process/slicing.md` (*Plan*
  steps 1 and 3, *Close* steps 0, 1 and 6, *While building*), `skills/{slice-open,slice-plan,slice-build,slice-close,merge}`,
  every skill's `description`
- **Why:** ten days of two projects' logs showed 94–97% of requests that called a tool calling
  one, in every skill, with 148k of context read again on each. The rule in `slicing.md` had not
  changed that. A plan session opened the parent, the feature and the indexes in about 15 calls.
  - `brief SL-n --as <skill>` ends with what that skill reads before it starts: its procedure; for
    a plan, the slice's parent and feature and `related`; for a close, whether the tree is
    committed and how far the main branch has moved.
  - `proc --for <skill>` prints a skill's procedure and the files it reads beside it in one call,
    with *Steps* in a steps project. The list is in the tool.
  - The slice skills and `merge` are the call, the argument rule and the stop rule. They no longer
    restate `slicing.md` or `merging.md`.
  - Skill descriptions are a line or two each. They are in every session and every subagent.
  - *Close* step 6 keeps falsify's usual path. `falsify suggest` and `run` print what each other
    case needs when it happens: a control to write by hand, one no test names, `survived`,
    `unreliable`.
- **Adapt:** a project that changed *Close* step 6, or *Plan* step 1, keeps its own wording and
  takes only the new call (`brief SL-<n> --as <skill>`).
- **Migrate:** nothing. `brief` without `--as`, and `proc` with section names, work as before.

## CH-83 · A build stops growing between steps

- **Date:** 2026-11-25 · **Version:** 0.72.0
- **Touches:** `tool/spry.py` (`step --commit`), `process/slicing.md` (*Steps* → *Build*)
- **Why:** the context check (`slices.fresh_context`) ran only where a skill starts, so one build
  session carried every step it had built into every request of the steps left. Across two
  projects, slices of 2,500 lines or more peaked at a median of 434k tokens of context, and the
  build was 58% of one such slice's spend.
  - `step --commit` now says, after the commit and while a step is left, when the session is past
    the limit: `[Run] /clear`, then `/spry:slice-build SL-n`. `spry.py step SL-n` there names the
    next step from the commits, so nothing is lost.
  - It is never said after the last step: the close starts in a fresh session anyway.
- **Adapt:** `slices.fresh_context`. A project that raised it far above the default (1,000,000,
  say) has turned this and the checks at open, close and merge off; 150000 brings them back.
- **Migrate:** nothing.

## CH-84 · Red checks are prevented, not repeated

- **Date:** 2026-11-25 · **Version:** 0.73.0
- **Touches:** `tool/spry.py` (`step --commit`, `brief --as`), `process/slicing.md` (*Build* step 2,
  *Steps* → *Build*)
- **Why:** a step's formatting was mended only after it had turned the fast gate red, and only
  when no other check was red, so the gate ran twice — and across two projects three lint rules
  alone made 98 red gates, one of them in 31 slices.
  - `step --commit` runs every `fix` in `checks.fast` on the step's files before the checks, and
    names the files it changed. A lint or type failure still refuses the commit; the files are
    then already formatted.
  - `brief SL-n --as slice-build` (and `--as slice-open`) lists up to six rules that turned a
    check red in three or more of the project's last 400 gates, from `.spry/pace/steps.jsonl`.
    Nothing is listed until a rule has failed three.
- **Adapt:** a `fix` on each `checks.fast` entry whose tool can write — the formatter's, and a
  linter's `--fix` only if the team accepts its rewrites unseen. A rule the list keeps showing
  is a convention to record (`/spry:record`) or a rule to drop from the linter.
- **Migrate:** nothing.

## CH-85 · A reviewer agent ships with the plugin

- **Date:** 2026-11-25 · **Version:** 0.74.0
- **Touches:** `agents/reviewer.md` (new), `tool/spry.py` (`brief --diff`, `proc --for review-*`),
  `process/reviewing.md` (§2), `process/slicing.md` (*Plan* step 4), `skills/review`
- **Why:** every review was done by a general-purpose agent: it started with every tool's schema
  in its context, could edit files though the rules forbade it, and was told in its prompt which
  call printed its rules. Across two projects, reviewers were most of the subagents' quarter of
  all spend.
  - `spry:reviewer` has four tools — Bash, Read, Grep, Glob. It cannot edit a file.
  - It knows how to start for each kind of target, so the prompt holds only the target and its
    kind.
  - `brief SL-n --diff` ends with the reviewer's part of `reviewing.md`
    (`proc --for review-slice`), so a slice's reviewer reads its checks and the diff in one call.
    `review-plan` and `review-other` print the other two parts.
- **Adapt:** nothing in Claude Code with the plugin installed. A project whose `reviewing.md` §2
  names another agent keeps it. Another agent tool (`install --agent`) has no `spry:reviewer`: a
  general-purpose agent with `proc --for review-<kind>` in its prompt, as §2 says.
- **Migrate:** nothing. The saving is not measured yet — compare *Subagents* in `spry pace`
  before and after.

## CH-86 · `pace` shows what is switched off, and a summary for its reader

- **Date:** 2026-11-25 · **Version:** 0.75.0
- **Touches:** `tool/spry.py` (`pace`, `pace --summary`), `skills/pace`
- **Why:** two projects had set `slices.fresh_context` to 1,000,000 and raised
  `slices.steps.max_lines`, and the pace page showed the large contexts and large slices without
  naming the settings behind them. The agent that judges the page read all 39k characters of it.
  - **Limits loosened or off:** a section naming each config value that turns one of spry's
    limits off or sets it looser than spry ships it (`slices.fresh_context`,
    `slices.steps.max_lines`, `slices.steps.max`, a hook set `false`), beside what the slices did
    — how many peaked above the default context; how many changed more than the default, with
    the bugs filed later against those and against the rest. Absent when nothing is loosened.
  - **Flags, counted:** each kind of flag with the slices it is on. With six slices or more, one
    on more than a third of them is in bold, and `/spry:pace` then proposes a change to the tool
    or the config, never a rule worded again.
  - **`pace --summary`** prints the head, those two sections, *By size* and *Before and after
    each change* — a third of the page. `/spry:pace` gives its fresh agent this, and the page
    only for a section a finding needs.
- **Adapt:** nothing. A project that loosened a limit on purpose keeps it; the page now shows
  what that cost or did not.
- **Migrate:** nothing. Run `spry pace --summary` once and read *Limits loosened or off*.

## CH-87 · A light level for small slices

- **Date:** 2026-11-25 · **Version:** 0.76.0
- **Touches:** `tool/spry.py` (`rigor:`, `slices.light`, `brief`, `step --ranges`, `merge-check`,
  `check`, `pace`), `process/slicing.md` (*Light*, *Plan* step 4, *Close* step 5),
  `process/reviewing.md` (§2), `skills/review`, config template (`rigor`, `slices.light`)
- **Why:** across 195 slices in two projects, a slice under 300 changed lines cost three times as
  much per line as one of 1,300–2,500, because every reading costs the same whatever the size —
  and on those small slices the design review and the review at close each left 0.05 Blockers a
  slice.
  - **`rigor: 0`** on a plan item (it covers everything under it; the nearest value wins) or
    `"rigor": 0` in the config makes a slice *light*: no design review, and one reviewer for the
    whole diff at close, not one for each step and the seams. Everything else holds.
  - **The tool decides whether a slice fits**, never the agent: at most `slices.light.max_lines`
    lines of code changed (300) and no file under `slices.light.never` (migrations and SQL by
    default). A slice that outgrows it is reviewed in full, and `merge-check` warns that its
    design was not read before the code.
  - **`pace` → *By level*** sets light slices against level 1 slices of the same size: spend,
    review agents, the review's findings, bugs filed later.
- **Adapt:** nothing changes until someone writes `rigor: 0`. Start narrow — one epic of small,
  easily undone work — and widen it when *By level* shows no more bugs filed later. Add to
  `slices.light.never` what your project must always have read twice: auth, billing, a public API.
  A project with its own lane for small work (a `catch-up.md`) can replace it with this.
- **Migrate:** nothing. `"rigor": 1` and `slices.light` in the template are the defaults; a
  config without them behaves the same.

## CH-88 · Every slice is built in steps

- **Date:** 2026-11-25 · **Version:** 0.77.0
- **Touches:** `process/slicing.md` (*What a slice is*, *Split*, *Plan*, *Build*, *While
  building*, *Close*; *Steps* removed), `process/reviewing.md` (§2, §3a, §5a),
  `process/setup.md`, `process/merging.md`, `process/templates/slice.md` (`### Steps` in place of
  `### Plan`), `skills/slice`, `skills/review`, `tool/spry.py` (`slices.mode`, `step --ranges`,
  `proc --for`), config template (`slices.mode` removed)
- **Why:** spry had two ways to build a slice, and `slicing.md` described the second as a list
  of differences from the first: a *Steps* section and a dozen asides, all read in either mode.
  The rules that were only the tool's in steps mode — it commits, the formatter runs first, the
  fast checks cannot be skipped, the session stops between steps once it has grown — were rules
  a `split` slice was asked to keep by hand, and the full gate failed at close in 40% of slices.
  - A slice holds one or more steps. Its work order has `### Steps` — one `#### Step <k> ·
    <title>` for a single change — and every step is committed by `spry.py step SL-n --commit`.
  - `/spry:slice` plans a story as steps and packs them into the fewest slices within
    `slices.steps.max` (5) and `slices.steps.max_lines` (800).
  - A slice of one step has one reviewer: `step SL-n --ranges` prints one line.
  - `slicing.md` is one procedure; *Steps* → *Build* is *Build* step 3, and the fixups and the
    squash are *Close* steps 5 and 7.
- **Adapt:** a project that wants one change a pull request sets `slices.steps.max` to 1; it
  keeps that, and gains the tool's commit and checks on every slice. A project whose
  `slicing.md` differs from spry's takes the new text section by section — its own rules in
  *Build* and *Close* stay; drop its *Steps* section once nothing in it is its own. A custom
  skill that printed `proc slicing … Steps` drops `Steps`.
- **Migrate:** in `spry/spry.config.json`, remove `slices.mode`. Where it was `split` (or
  absent) and you want what it did, set `"steps": {"max": 1}` under `slices`; where it was
  `steps`, nothing else. Until then the tool reads `split` as `max: 1` and `check` warns. Slices
  already written with `### Plan` need no change, open or closed. `spry/process/templates/slice.md`
  → take the new `### Steps` section.

## CH-89 · One command runs a slice across fresh sessions

- **Date:** 2026-11-25 · **Version:** 0.78.0
- **Touches:** `tool/spry.py` (`run`, the `merge` hook, `merge-finish`), config template (`run`)
- **Why:** a slice is three skills with a `/clear` typed between them. That hand-over is why
  builds and closes often share one long session — and across two projects 73% of all spend was
  sessions being read again, at 148k tokens a request on average.
  - `python3 spry/tool/spry.py run SL-n` starts `/spry:slice-plan`, `/spry:slice-build` and
    `/spry:slice-close`, each in a headless session of its own (`claude -p`). Between sessions
    it reads the slice file and the branch's commits to choose the next one; a reply is never
    taken as proof.
  - **It stops when a session needs you** — a reply ending in `ASK` or `BLOCKED`, a call the
    session had no permission for, a session that changed nothing — and prints the reply whole.
    `run SL-n --answer "1a"` resumes that session with your answer and goes on.
  - **It never merges.** It ends at a ready pull request and names `/spry:merge`. Sessions it
    starts carry `SPRY_RUN=1`; the `merge` hook and `merge-finish` refuse under it.
  - `run.models` gives a phase its model; `run.review` (`b`, `c` or `d`) answers the close
    review's first question ahead, so a clean slice runs through without a stop.
- **Adapt:** nothing changes until someone runs it. It needs permissions for a session with
  nobody to approve calls: allow what a slice runs — `python3 spry/tool/spry.py`, `git`, `gh`,
  your checks and tests — in `.claude/settings.json`, or pass `--allowedTools` /
  `--permission-mode` in `run.args`. spry sets none. Try it first on a small slice, with
  `run.review` left at `ask`.
- **Migrate:** nothing. Claude Code only; another agent tool needs its own headless command in
  `run.command`, and a JSON result with `result`, `session_id` and `permission_denials`.

## CH-90 · A claim always names its owner

- **Date:** 2026-11-25 · **Version:** 0.79.0
- **Touches:** `tool/spry.py` (`claim`, `backlog`, the holder in a refusal, the session-start
  line, the criteria-approval check)
- **Why:** with `mint: main`, a bare `claim SL-n` — the one `slice-open` and `slice-plan` run —
  wrote only `branch:` when git's `user.name` and `user.email` matched no one in `team.members`.
  The slice kept the template's `owner: <name>` on the main branch, nothing warned, and the backlog
  listed `<name>` as its owner. Reported from a project (#60).
  - A bare `claim` resolves its owner as `--owner` does, and refuses — naming the members, before
    anything is written or pushed — when no one resolves. Its output names the owner.
  - `owner: <name>` reads as no one everywhere it is shown: the backlog's Owner column and blocker
    lines, "taken: open by …", the session-start line, and who approves changed criteria.
- **Adapt:** nothing. A clone whose git identity is not in `team.members` now sees the refusal
  until the member is added or `--owner` is passed; the message names both.
- **Migrate:** a slice already on the main branch with `owner: <name>`: `python3 spry/tool/spry.py
  link SL-n --owner <name>` once. Until then the backlog shows `—`.

## CH-91 · A cost is stated, never by itself a reason against an option

- **Date:** 2026-11-25 · **Version:** 0.80.0
- **Touches:** `process/chat.md` (*Asks*), `process/templates/AGENTS.md` (*Replies*)
- **Why:** an agent passed over the option that was right for the project because it added a new
  dependency. `chat.md` said what a recommendation may not rest on — the agent's convenience — but
  not what to do with a cost the project carries, so a dependency, a migration or an approval read
  as a reason against. Now each is a cost stated on its option's line, never by itself a reason
  against it; the best option is still recommended, with what it costs. Asked for by a project.
- **Adapt:** a project whose `AGENTS.md` *Replies* or `chat.md` *Asks* differs from spry's adds
  the sentence in its own words.
- **Migrate:** `AGENTS.md` → add the second sentence to the `(recommended)` line under *Replies*;
  `spry/process/chat.md` → take the new *Asks* bullet.

## CH-92 · `pace` reads subagents and lone calls truer

- **Date:** 2026-11-26 · **Version:** 0.81.0
- **Touches:** `tool/spry.py` (`pace`)
- **Why:** a project's `pace` over 194 slices (#62) showed two slices with 57 hours of subagent
  work each, one of them 56h55 of review; together they held 66 of the 83 hours the page counted
  against review agents. A subagent's own time ran from its first record to its last, so one
  resumed days later counted the days. And the "one tool call a request" flag was on 78% of
  slices without saying which calls went alone, so there was nothing to aim a fix at.
  - A subagent's own time leaves out each gap over `pace.away` in its log, as the session's
    time always has.
  - The calls that went alone are counted by what they were — a file tool by its name, a shell
    line by its kind (`Read`, `Bash git`, `Bash spry`) — on the flag and on each slice's tokens
    line: `alone: Read 41%, Bash git 22%, Grep 12%, Edit 9%, …`.
- **Adapt:** nothing.
- **Migrate:** nothing. The log cache is read again once (its version changed), so subagent hours
  on the page drop for slices whose subagents were resumed after a pause.

## CH-93 · A reviewer's diff leaves generated files out

- **Date:** 2026-11-26 · **Version:** 0.82.0
- **Touches:** `tool/spry.py` (`brief --diff`, `step --ranges`), `process/reviewing.md` (§2)
- **Why:** `brief --diff` appended the branch's whole diff, though `checks.generated` already
  kept generated files out of a slice's size. In one project (#63) a contract generator added
  about 860 lines to an average slice — an OpenAPI document, SDK clients, reference pages — and
  every review agent read them, five or six a slice.
  - `brief --diff` leaves `checks.generated` out of the diff and says beneath it what it left:
    `generated (checks.generated), left out of the diff: 4 files, 861 lines — git diff
    <span> -- <path> reads one`. The `--stat` above still lists every file.
  - Each `git diff` that `step --ranges` prints carries the same exclusions, so a step's or the
    seams' reviewer reads the same.
  - A generated file's own `--check` command proves it matches its source; a reviewer that needs
    one still reads it.
- **Adapt:** the saving is as good as `checks.generated`: list there every file a command writes.
  A project with none set sees no change.
- **Migrate:** `spry/process/reviewing.md` → take the end of the *A slice's reviewer starts with*
  line.

## CH-94 · A step runs the tests related to its code

- **Date:** 2026-11-26 · **Version:** 0.83.0
- **Touches:** `tool/spry.py` (`step --commit`, `check`), `process/slicing.md` (*Steps*), config
  template (`slices.steps.related`)
- **Why:** `step --commit` runs the test files the step added or changed, never the existing tests
  of the code it changed. Those broke silently and surfaced at the full gate or the close review:
  in one project (#62) 43 of 53 red full gates were such tests, and two close-review Blockers were
  a test file outside the diff still expecting the old value.
  - `slices.steps.related` takes the runner's related-tests command with `{files}`:
    `npx vitest related --run {files}`, `npx jest --findRelatedTests {files}`.
  - `step --commit` runs it on the step's changed source files — test files, documents and
    `checks.generated` left out — after the step's own tests, as the step `related tests`. A red
    one refuses the commit, as a red fast check does.
  - Its time is logged apart, so `pace` can set what it costs against the full gates it saves.
  - `check` refuses a `related` without `{files}`.
- **Adapt:** set `slices.steps.related` for your runner; pytest needs a plugin that selects by
  changed module. When a widely imported module selects most of the suite, cap it with the
  runner's own options. Empty (the default) changes nothing.
- **Migrate:** `spry/spry.config.json` → add `"related": ""` under `slices.steps`, or the command;
  `spry/process/slicing.md` → take the new *Steps* line.

## CH-95 · A long check runs in the background

- **Date:** 2026-11-26 · **Version:** 0.84.0
- **Touches:** `tool/spry.py` (the `long_checks` hook), `hooks/hooks.json`, config template
  (`hooks.long_checks`), `process/setup.md` (step 5)
- **Why:** in one project (#63) calls ran to the agent's 10-minute limit in 46 of 214 slices, and
  still did on the latest. The slowest were a foreground `spry.py gate 2>&1 | tail`: a gate that
  waits on the check lock, or runs the affected tests, passes ten minutes, the call times out, and
  the agent starts it again or polls. A rule written in the project's `AGENTS.md` did not stop it.
  - The `long_checks` hook refuses a Bash call that runs `spry.py gate` (not `--fast`),
    `falsify run` or `step --commit` without `run_in_background`, and says to run the same
    command in the background — the agent is told when it ends.
  - A session `spry.py run` started is let through: it has no one to come back to.
- **Adapt:** a project whose gates always finish in a minute or two can turn it off with
  `hooks.long_checks: false`.
- **Migrate:** `spry/spry.config.json` → add `"long_checks": true` under `hooks`;
  `spry/process/setup.md` → take the new name in step 5's list.

## CH-96 · A project names the lines falsify leaves out

- **Date:** 2026-11-27 · **Version:** 0.85.0
- **Touches:** `tool/spry.py` (`falsify suggest`, and `merge-check`, which follows it), config
  template (`falsify.exclude`), `process/slicing.md` (Close step 6)
- **Why:** in one project (#65) a slice's draft held 171 controls; about 53 proved nothing and were
  most of its 54 survivors, each costing a run and a row: 35 lines of test helpers and demo data,
  about 10 throws guarding what cannot happen ("the row just written is not visible").
  - `falsify.exclude`, a list of globs: `suggest` drafts no control for a line in a matching file,
    so `merge-check` asks no row for it, and says how many lines each glob left out.
  - A guard carrying a `// invariant` or `# invariant` comment is not drafted either. Opt-in per
    line, never inferred from a `throw`; review sees the marker in the diff.
- **Adapt:** the project's own globs — fixtures, seeds, demo data, measurement scripts. A glob too
  wide hides real safeguards. Empty (the default) changes nothing.
- **Migrate:** `spry/spry.config.json` → add `"exclude": []` under `falsify`, or the globs;
  `spry/process/slicing.md` → take the new Close step 6 line. A local stopgap that records such
  lines `skipped — test helper` or `skipped — invariant` can go.

## CH-97 · A line whose spacing alone changed counts as moved

- **Date:** 2026-11-27 · **Version:** 0.86.0
- **Touches:** `tool/spry.py` (`falsify suggest`, and `merge-check`, which follows it)
- **Why:** `suggest` leaves out a guard the branch only moved, but compared lines with runs of
  spaces squeezed to one, not taken out. A formatter's `f(a,b)` → `f(a, b)` or `x=1` → `x = 1` was
  drafted as a new guard: about 230 rows in one project (#65). Lines are now compared with every
  space taken out.
- **Adapt:** nothing
- **Migrate:** nothing

## CH-98 · A test gains, never loses

- **Date:** 2026-11-29 · **Version:** 0.87.0
- **Touches:** `tool/spry.py` (`check --base`, `merge-check`), `process/slicing.md` (*Plan*, `Tests`),
  `process/reviewing.md` (slice review, *Tests*), `process/merging.md` (step 6)
- **Why:** tests only grew. In two projects test lines were 0.7× and 1.2× the source, and 5–10% of
  the test lines ever added were later deleted: each criterion got a new test even where an
  existing one had the same setup, and writing them is a large share of a slice's lines. A slice now
  extends an existing test first. To keep that from opening a way to weaken one:
  - `check --base` warns, and `merge-check` gives a `!` per test file, for an assertion line
    removed or changed, a test switched off (`.skip`, `xit`, `@pytest.mark.skip`, …), and a
    criterion a removed line cited that no test cites now. A line the same diff adds back
    elsewhere, every space aside, only moved.
  - Nothing in the slice clears it, `criteria_approved_by:` included: the merge shows the lines and
    a person reads them. In one project it marked 29 of 72 merged slices, nearly all restyles that
    changed an expected class name.
- **Adapt:** nothing
- **Migrate:** `spry/process/slicing.md`, `reviewing.md` and `merging.md` → take the new lines.

## CH-99 · Fewer tests, nothing lost

- **Date:** 2026-11-29 · **Version:** 0.88.0
- **Touches:** `skills/test-review` (new), `process/testing.md` (*Test review*), `tool/spry.py`
  (`falsify suggest --whole`, `falsify run --before`, `merge-check`)
- **Why:** nothing ever made the suite smaller. Tests that differ only in values, tests that each
  start the app where one start would do, and tests whose assertions another already has stay
  forever, and each costs time to run and context to read. Merging them is safe only if nothing
  they noticed is lost, and line coverage cannot tell: it stays the same when an assertion goes.
  - `/spry:test-review` reports the groups to merge in one package or feature, with lines and
    seconds saved. It edits nothing; the groups chosen become a task.
  - `falsify suggest <SL> --whole` drafts every guard in the code the branch's changed test files
    import, expecting those files. `falsify run <plan> --before <ref>` runs each survivor again on
    the code and tests where the branch left `<ref>`: `survived — caught at <ref>` (the branch lost
    what noticed it) blocks the merge; `survived at <ref> too` is a person's to accept.
  - `merge-check` asks for that run when a branch adds no source line but may loosen a test
    (CH-98's check); before, such a branch had nothing to falsify.
- **Adapt:** nothing
- **Migrate:** `spry/process/testing.md` → take the *Test review* section; `spry/skills/` → add
  `test-review`.

## CH-100 · Every generated block is left out of a line budget

- **Date:** 2026-11-30 · **Version:** 0.89.0
- **Touches:** `tool/spry.py` (`check`), `process/compacting.md`, `process/writing.md`
- **Why:** `check` left out of a budget only the lines between `<!-- spry:index -->` markers
  (CH-66). A milestone README's `<!-- spry:children -->` table grows a row per epic, task and bug,
  so in one project a README went over its budget of 200 — 118 generated lines, 83 hand-written —
  on progress refreshes alone, turning `check` red on the main branch with nothing to compact.
  `check` now leaves out every `<!-- spry:<name> -->` block the tool fills, and says
  `<n> of generated blocks not counted`.
- **Adapt:** a project that raised a README budget to work round this can put it back.
- **Migrate:** `spry/process/compacting.md` and `writing.md` → take the new lines.

## CH-101 · `--whole` drafts only what the changed tests import, and says the cost first

- **Date:** 2026-11-30 · **Version:** 0.90.0
- **Touches:** `tool/spry.py` (`falsify suggest --whole`, `falsify suggest`, `falsify run`)
- **Why:** `suggest --whole` took a source file when its name was any word on a test's import
  line — `describe`, `expect`, `vitest`, every name brought in — and pointed each control at every
  changed test file. In one project's test merge that drafted 660 controls × 25 test files, days
  under the heavy lock while every other session's `gate` waited; checking the real imports by hand
  removed 249 of them.
  - A quoted module path now counts by its last part only (`'../src/orders/index'` → `orders`);
    a line with no quoted path (Python, Rust, Java) by its words before any `{`, keywords aside.
  - Each control expects only the changed tests that import its file, and runs only those.
  - `suggest` and `run` print `estimate · <controls> · <test-file runs> · about <time>` — the time
    from the median seconds a control took over the last five recorded runs — before the lock is
    taken, so a run of days is stopped before it blocks anyone.
- **Adapt:** nothing. Narrowing further by line coverage stays a project's own script: it needs
  the test runner's coverage provider, and a row it drops is `skipped — <reason>`, which
  `merge-check` accepts.
- **Migrate:** nothing.

## CH-102 · A second lock slot, kept for short runs

- **Date:** 2026-11-30 · **Version:** 0.91.0
- **Touches:** `tool/spry.py` (`gate`, `falsify run`, `watch`)
- **Why:** `checks.lock` let one heavy run through at a time, so a gate of two minutes waited
  behind a falsify run of an hour. `checks.lock` now also takes `{"slots": 2, "long": 5}`: two runs
  at once, and a run whose usual time is `long` minutes or more — or not yet known — takes only the
  first slot. One long run and one short one go side by side; two long ones still never do. The
  usual time is the gate's step medians (CH-69) or the falsify estimate (CH-101). Without `long`,
  any run takes any slot. `true` is one slot, as before; a run that waits says when it is long.
- **Adapt:** a project with `checks.lock: true` whose machine has room for one more run chooses
  `{"slots": 2, "long": <minutes>}` — a little over its usual gate.
- **Migrate:** nothing.

## CH-103 · Pace shows which test files the affected tests pick

- **Date:** 2026-11-30 · **Version:** 0.92.0
- **Touches:** `tool/spry.py` (`gate`, `pace`), `skills/pace`
- **Why:** the runner chooses the affected tests a file at a time, so one slow test file that a
  change picks again and again costs every slice that touches any of its imports. Nothing showed
  which files those were: the step log kept each step's seconds, never its files. The gate now
  adds the files the affected tests and a step's related tests ran to its step-log line — how
  many, and the 30 slowest with their seconds, read from vitest, jest and pytest output — and
  prints nothing more. `spry pace` ranks them under *Test files picked*, by their time across the
  slices' gates; `/spry:pace` reads that section, and a file picked often and slowly whose tests
  import different code is a finding: split it so a change picks only its part (`/spry:task`).
- **Adapt:** nothing. A runner that prints no time per file (pytest) is ranked by how often it was
  picked.
- **Migrate:** nothing.

## CH-104 · Backlog: one slices table; serve hides milestones, done and dropped

- **Date:** 2026-12-02 · **Version:** 0.93.0
- **Touches:** `tool/spry.py` (`backlog`, `serve`), `skills/status`
- **Why:** a blocked slice sat in *Blocked* beside blocked stories, tasks and bugs, far from the
  slices ready beside it, so reading what a part of the plan still needs meant two tables. In
  `serve`, a plan's dropped items filled the tree, and a milestone nobody is working on now filled
  the backlog. The backlog now has one *Slices* table: the ready ones first, in plan order, then the
  blocked ones, each with a *Blocked by* column. *Blocked* is gone: an item still to slice that
  waits stays in *Needs slicing*, last, with its own *Blocked by*. `backlog --section ready` still
  prints *Ready to build*, the ready slices alone, so `/spry:slice-open` never offers a blocked
  one. In `serve`, two boxes over the tree show done items (on by default) and dropped ones (off),
  kept by the browser, and the backlog has a box for each top-level item: untick one and its rows
  go, while a blocker under it is still named. Nothing is written; `spry backlog` shows everything.
- **Adapt:** nothing.
- **Migrate:** nothing — `spry index` rewrites `spry/BACKLOG.md` on the main branch.

## CH-105 · Each in-progress slice shows its stage; planning, building and closing change hands

- **Date:** 2026-12-03 · **Version:** 0.94.0
- **Touches:** `tool/spry.py` (`backlog`, `publish`, `claim`, new `take`, `work`, `check`),
  `process/slicing.md`, `skills/slice-plan`, `skills/slice-open`, `skills/slice-build`
- **Why:** a lead may plan slices that developers build, and someone else may close them. But
  planning made the planner the slice's `owner`, and *In progress* said "leave these to their
  owner", so a slice planned for someone else to build looked taken, and nothing showed how far any
  slice had got. Now each *In progress* row has a *Stage*: *needs a builder*, *planning*,
  *building*, *closing* or *ready to merge*. It is read from the slice file at its branch's tip, so
  CI's tip-only fetch gives every clone the same page. *Who* names whoever holds that stage.
  `publish open` records `planned_by` and sets `owner` only with `--build` (which `slice-open`
  passes) or `--owner`. With `mint: main`, `claim` records `planned_by`, not `owner`. The new
  `take SL-n [--for build|close]` holds the next stage: it brings the branch up to the remote,
  commits the slice file and pushes. `slice-build` and `slice-close` run it as their first step,
  and it refuses a stage someone else holds unless the person says yes (`--force`). Rows that
  *need a builder* come first, and `slice-build`, `slice-open` and `slice-plan` with no ID offer
  them before a fresh slice. `work-report` adds slices planned for others and closes of another's
  build. *Built* is still counted by `owner`.
- **Adapt:** nothing. A slice planned with `/spry:slice-plan` now waits for whoever runs
  `/spry:slice-build`, which takes it. Pass `--owner <name>` at open to name the builder up front.
- **Migrate:** nothing. Open slices keep their `owner` and read *building*; `spry index` rewrites
  `spry/BACKLOG.md` on the main branch.

## CH-106 · Falsify sized before the work; `--whole` narrowed to the tests that changed

- **Date:** 2026-12-04 · **Version:** 0.95.0
- **Touches:** `tool/spry.py` (`falsify suggest --whole`, new `falsify estimate`, a runner's
  `named`, `falsify.coverage`), `process/testing.md` (*Test review*), `stacks/*.md`,
  `process/templates/spry.config.json`
- **Why:** one test merge that `/spry:test-review` proposed drafted about 21 hours of falsify: one
  5,779-line test file, and every guard in the code it imports. Only a guard a changed test
  reached can have lost the test that noticed it, and nothing said what the proof would cost
  before the task was written. With `falsify.coverage` set, `suggest --whole` finds the tests the
  branch changed — the declaration each changed line sits under; a line outside any test means
  the whole file — runs them as they were where the branch began, once, with coverage, in a
  worktree of their own, and drafts only the guards they reached. Each control carries those
  tests' `names`, and a runner with `named` runs them first, the whole files only if they miss
  it. `falsify estimate --tests <file>[::<test>]…` says what proving a change to those tests
  would cost, before it is made: the controls, the test-file runs, and the time from each file's
  usual seconds (the step log, else JUnit). `/spry:test-review` reports it per group.
- **Adapt:** `falsify.coverage` — `command` (the runner with coverage, `{files}`), `named` (the
  same with `{names}`, a regular expression of test names), `lcov` (the file they write); and
  `named` on each runner that can run tests by name. All optional; `stacks/<stack>.md` has them.
  Without them `--whole` drafts as before.
- **Migrate:** nothing.

## CH-107 · Falsify in pieces

- **Date:** 2026-12-04 · **Version:** 0.96.0
- **Touches:** `tool/spry.py` (`falsify run --for`, `--again`), `process/slicing.md` (*Close*, step 6)
- **Why:** a falsify run of hours holds one session for as long, and, through `checks.lock`, every
  other session's gate. `falsify run <plan> --record SL-n --for 30m` starts no control once 30
  minutes are up (the time waited for the lock aside), records what ran, lets go of the lock and
  stops, saying how many are left. The same command again skips every control with a row — by its
  `<!-- f:… -->` key — so a long proof becomes pieces across sessions, with other sessions' gates
  between them. `--again` runs those too. A survivor not yet run at `--before`'s ref gets no row,
  so the next piece runs it whole. `merge-check` still wants a row for every control. A run
  without `--for` runs every control, as before.
- **Adapt:** nothing.
- **Migrate:** nothing.

## CH-108 · Room is made before it is needed

- **Date:** 2026-12-04 · **Version:** 0.97.0
- **Touches:** `tool/spry.py` (`check`), `process/compacting.md`, `process/slicing.md` (*Plan*,
  step 6), `skills/compact`, `process/templates/spry.config.json` (`budget_warn`)
- **Why:** `check` named a file only once it was over its budget, and files cross their budget in
  the middle of a slice, which then stopped for a compaction nobody had planned. `check` now warns
  *near budget* at `budget_warn` (default 0.9) of a file's budget; over budget is still an error.
  `/spry:compact` takes near-budget files as well, and a slice's plan compacts any near-budget
  document its work order adds to — in a commit of its own — before `publish`.
- **Adapt:** `budget_warn` — a share of the budget, or 0 to turn the warning off.
- **Migrate:** nothing. The first `spry check` may name files near their budget: `/spry:compact`
  them when convenient.

## CH-109 · Each criterion proved once, at the lowest layer that can fail for it

- **Date:** 2026-12-04 · **Version:** 0.98.0
- **Touches:** `process/slicing.md` (*Plan*, `Tests`), `process/testing.md` (*Test review*),
  `skills/test-review`
- **Why:** nothing said at which layer a criterion is tested, so the same rule was tested in the
  domain, again through the API and again on the screen — one project had 884 criteria tested in
  more than one layer, each a test to run and to change. A slice's plan now proves each criterion
  once, at the lowest layer where a test can fail for it; a route or screen tests its own job
  (mapping, wiring, rendering) once. Setup is shared, assertions are not: a test says what it
  checks without opening another file. `/spry:test-review` finds tests *proved below* — retesting a
  criterion a lower layer proves, asserting nothing of their own layer — and removes them, proved
  by falsify like a merge.
- **Adapt:** nothing.
- **Migrate:** nothing. Existing tests are found by `/spry:test-review` when it is next run.

## CH-110 · `/spry:tidy` — code and tests kept clean, a small piece at a time

- **Date:** 2026-12-04 · **Version:** 0.99.0
- **Touches:** new `skills/tidy`, new `process/tidying.md`, new `process/templates/tidy.md`,
  `tool/spry.py` (new `tidy-signals`, new `tidy-split`, `check` and `check --base`),
  `process/reviewing.md` (*Checks*, slice, 6), `process/testing.md` (*Test review*),
  `process/slicing.md` (*Close*, step 6), `stacks/*.md` (`tests.list`),
  `process/templates/spry.config.json` (`tidy`, `tests.list`)
- **Why:** agents leave the same mess people do, and nothing in the slice loop removes it. In two
  projects the small markers were clean, but one helper was defined 53 times, one test setup was
  pasted into 124 files, and test files picked by every change ran for hours. `/spry:tidy` takes the
  files changed since the last run, or one area: `tidy-signals` lists names defined in more than
  one file, churn, size, the test files the gate picks most and the files slices in progress hold;
  the agent reads the code, names each finding, ranks them by payoff and asks which become tasks.
  Each task has `tidy: code`, `tests` or `split`, sits under the item whose code it changes (or the
  milestone in progress), and is sized by `falsify estimate` under `tidy.falsify_cap` (30 minutes).
  `check --base` keeps one side still: a code tidy changes a test only by deleting lines, an import
  or a name the source renames; a test tidy or a split changes tests only, and a split only moves
  lines. `### Tidy exceptions` names a file the reviewer judges instead. `tidy-split` proves a
  split by `tests.list`. `spry/knowledge/tidy.md` keeps what a person chose to keep and each run.
  The review at close names code that re-implements a helper the repository has, as a Should.
  `/spry:test-review` sizes its tasks the same way and writes them as `tidy: tests`.
- **Adapt:** `tidy.falsify_cap`; `tidy.tests`, globs of shared test code outside `tests.match`;
  `tests.list`, from `stacks/<stack>.md` (empty: a split is proved by its moved lines alone).
- **Migrate:** nothing. The first `/spry:tidy` creates `spry/knowledge/tidy.md`.

## CH-111 · The upkeep line

- **Date:** 2026-12-04 · **Version:** 0.100.0
- **Touches:** `tool/spry.py` (`serve`, `status`, `tests --record`), `skills/status`,
  `skills/test-all`
- **Why:** a cleanup backlog is easy to forget — one project's went two months without a pass — and
  nothing showed the whole suite getting slower. `serve` (on the home page and the backlog) and
  `status` now start with one line: `Upkeep: 18 slices merged since the last tidy · 4 tidy tasks
  open · whole suite 14m20s, 812 test files — +22% time, +5% files in 30 days`. `/spry:test-all`
  records its times with `spry tests --record <part>=<seconds> …`, with the number of test files
  beside them, so a slower suite and a bigger one read differently. The line is shown, never
  written into `BACKLOG.md`: the step log is per checkout.
- **Adapt:** nothing.
- **Migrate:** nothing. The suite's trend starts with the next `/spry:test-all`.

## CH-112 · Upkeep tools per stack

- **Date:** 2026-12-04 · **Version:** 0.101.0
- **Touches:** `stacks/typescript-node.md`, `stacks/python.md`, `stacks/generic.md` (*Upkeep
  tools*), `process/setup.md` (topic *i*), `process/tidying.md` (*Tasks*)
- **Why:** copy #2 of a helper is cheaper to stop than copy #53 is to merge, and a check in the gate
  costs no tokens until it fails. Each stack profile now lists upkeep tools — TypeScript: knip
  (code, files and dependencies nothing uses), jscpd (copied blocks), an ESLint ban on a helper
  once its copies are merged; Python: vulture, jscpd, deptry, ruff `TID251`. Each goes in
  `checks.fast` holding today's count as its ceiling (knip `--max-issues`, jscpd `--threshold`), so
  turning it on never turns the gate red. Setup asks which to add, and whether the project is an
  app or a library — a library's exports are its interface. The first `/spry:tidy` in a project
  with none adds them as its first task, and records where shared code lives.
- **Adapt:** which tools, from `stacks/<stack>.md` → *Upkeep tools*, each with the project's count
  today as its ceiling; app or library. Already here when `checks.fast` runs one.
- **Migrate:** nothing.

## CH-113 · Coverage per runner

- **Date:** 2026-12-04 · **Version:** 0.102.0
- **Touches:** `tool/spry.py` (`falsify suggest --whole`, `falsify estimate`), `stacks/*.md`,
  `process/templates/spry.config.json`
- **Why:** CH-106 ran `falsify.coverage` once, from the root. A monorepo runs each package's tests
  from that package (`cwd: package`), often with a config of its own — an integration runner with
  `--config vitest.integration.config.ts` beside a unit one — so one command from the root could not
  run them. A runner may now carry its own `coverage` (`{files}`), `coverage_named` (`{files}`,
  `{names}`) and `lcov`. The coverage run goes once per runner and folder, in that folder, with
  files relative to it, and reads the lcov it writes there. `falsify.coverage` serves a runner that
  has none. A changed test under a runner with no coverage command is refused, with the runner
  named, rather than narrowed blind.
- **Adapt:** each runner's `coverage`, `coverage_named` and `lcov` — its command with coverage on,
  from `stacks/<stack>.md`. A single package can keep `falsify.coverage` as it is.
- **Migrate:** nothing.

## CH-114 · A big test file is split before its tests are merged

- **Date:** 2026-12-04 · **Version:** 0.103.0
- **Touches:** `tool/spry.py` (`falsify estimate`), `process/testing.md` (*Test review*, step 4),
  `process/tidying.md` (§3)
- **Why:** falsify reruns each test file a control expects, once per control, so in a big file a
  merge's cost is mostly reruns of that file — and cutting the merges into smaller groups leaves
  each group paying the same reruns. One `/spry:test-review` wrote 37 merges in a 7,064-line file
  that runs in 2m12s as one task: 42 controls, about 1h28m, one group alone 33 minutes. It read
  "smaller groups, or a split of the file first" as two equal choices, ruled out the groups, and
  asked to go over the cap instead. `falsify estimate`, over `tidy.falsify_cap`, now says how much
  of the time is one file's runs and, when it is most, to split that file first. `test-review` and
  `tidy` write that split as its own `tidy: split` task, the merges waiting on it and estimated
  again in the file each lands in; a task over the cap is never written on an approval.
- **Adapt:** nothing.
- **Migrate:** a test-review or tidy task written over the cap and not yet built: put a `tidy:
  split` task of its file before it (`blocked_by`), and estimate its merges again once the split
  has landed.

## CH-115 · A table test is named, so `--whole` stays narrow

- **Date:** 2026-12-04 · **Version:** 0.104.0
- **Touches:** `tool/spry.py` (`falsify suggest --whole`, `falsify estimate --tests`, a runner's
  `named` and `coverage_named`)
- **Why:** merging tests usually means a table — `it.each([…])('name', …)` or `` test.each`…`('name', …) ``
  — and its name follows the table, lines below the declaration. `--whole` named no test for a
  changed row and fell back to the whole file: one merge of 15 tests into 8 drafted 433 controls,
  each a 75-second rerun of a 6,000-line file, about 9 hours, against 177 for the 8 tests changed.
  The table is now read to its end for the name, which then holds for its rows and body; a table
  that cannot be read still means the whole file. In `{names}`, a table name's `$kind`, `$0`, `%s`,
  `%i`, `%#` and the like match any row's value (`%%` stays a `%`).
- **Adapt:** nothing.
- **Migrate:** a test merge whose falsify plan fell back to the whole file for `it.each` or
  `test.each` tables: draft it again with `falsify suggest --whole`.

## CH-116 · `take` names its owner

- **Date:** 2026-12-04 · **Version:** 0.105.0
- **Touches:** `tool/spry.py` (`take --owner`), `process/slicing.md` (*Build*, step 1)
- **Why:** `take` finds who is at the clone from git's `user.name` or the start of `user.email`.
  When neither names a member of `team.members` — a member named by first name, a full name in
  git — it refused with "pass --owner <name>", yet took no `--owner`, so `slice-build` and
  `slice-close` stopped at their first step. `take` now takes `--owner`, a member's name or login,
  as `claim` and `publish` do, and the skill asks who before passing it.
- **Adapt:** nothing.
- **Migrate:** nothing.

## CH-117 · A test's closing line is placed in that test

- **Date:** 2026-12-04 · **Version:** 0.106.0
- **Touches:** `tool/spry.py` (`falsify suggest --whole`, `falsify estimate`)
- **Why:** a test's closing line (`  });`) sits at the indentation of its `it(`, so `--whole`
  walked past the declaration and placed the line in no test. Every branch that removes or adds a
  whole test has one in its diff, and fell back to the whole file: in one merge of 15 tests into 8,
  ten such lines kept a 6,000-line file's 433 controls, about 9 hours. A line of closing brackets
  now names the test whose declaration is the nearest line above at its own indentation; the
  closer of a `describe`, a helper or a call inside a test is placed as before.
- **Adapt:** nothing.
- **Migrate:** a test merge whose falsify plan fell back to the whole file: draft it again with
  `falsify suggest --whole`.

## CH-118 · A regular expression does not end a table test

- **Date:** 2026-12-04 · **Version:** 0.107.0
- **Touches:** `tool/spry.py` (`falsify suggest --whole`, `falsify estimate`)
- **Why:** reading a table test to its end for its name, `--whole` took a quote inside a regular
  expression — `matchAll(/'([^']*)'::text/g)` — for the start of a string, closed the table at the
  wrong bracket, and named no test for any of its rows or body: the whole file again. A `/` after an
  operator, an opening bracket, `return`, `typeof` or `case` now starts a regular expression, read
  past its classes (`[/]`) and flags; after a name, `)`, `]` or a number it still divides.
- **Adapt:** nothing.
- **Migrate:** a test merge into tables whose falsify plan fell back to the whole file: draft it
  again with `falsify suggest --whole`.

## CH-119 · A feature planned as tasks alone needs no planning

- **Date:** 2026-12-05 · **Version:** 0.108.0
- **Touches:** `tool/spry.py` (`backlog`)
- **Why:** a ready item with nothing at its next level was listed under *Needs planning* even when
  it held tasks or bugs. Some features are planned as task-only work — a design system, say, with
  tasks and bugs and never a story — and sat there for good, with nothing to plan. An item whose
  next level is stories and that holds a live task or bug anywhere under it is now planned; a
  dropped one does not count, and a milestone or epic still needs its next level. Its tasks still
  pass through *Needs slicing* and *Slices* as before.
- **Adapt:** nothing.
- **Migrate:** nothing.

## CH-120 · An import list defines nothing

- **Date:** 2026-12-07 · **Version:** 0.109.0
- **Touches:** `tool/spry.py` (`tidy-signals`: `DEFINITIONS`, the TypeScript and JavaScript row)
- **Why:** a formatter breaks a long import onto one name a line, and `  type SeededContext,` matched
  the row's `type` alternative, so every file importing a type counted as a copy of it. In one
  monorepo six of the top 15 *Names defined in more than one file* were such names (× 142 for a type
  defined once), hiding the real copies below them (issue #84). A `type` now counts only with its `=`,
  an `interface` with its `{`, `<` or `extends`; a generic's default (`type X<T = string> =`), a
  `declare`, a `default` class and a `const enum` are found as before or newly.
- **Adapt:** nothing — a project that replaced the row through `tidy.definitions` may remove its own.
- **Migrate:** nothing.
