# spry — design

> **Status:** draft for review · **Owner:** Chetan · **Audience:** 8/10 (the people building spry)
> **Relation to writ:** inspired by, not based on. Same aim — agent-first development that a human
> team can follow — rebuilt around what running writ on two real projects taught.

## 1. Principles

spry serves five goals: development that is **easy to use** for new and existing projects,
**reliable**, **fast**, **organised** and **cheap**. A change that serves one and costs another says
why it is worth it. The principles below are the means.

- **One parent per item.** Milestone → Epic → Feature → Story → Slice, each link one-to-many. No
  many-to-many anywhere in the plan.
- **Status is derived, never typed.** Humans write intent; the tool computes done/total.
- **Written for its reader.** Every document type declares an audience level; planning is
  non-technical, slicing is technical — in the files and in the chat.
- **Incremental.** No up-front BRD. Plan one milestone, then one epic, then one feature, as needed.
  The one exception is a new app shaped by `/spry:new`: its whole v1 in one interview.
- **Checked or not written.** A rule that matters is in `spry check`, not in prose.
- **Small files, indexed.** Anything that grows becomes `INDEX.md` + one file per item.
- **Agent-neutral.** Logic lives in templates, process files and the tool; skills are thin. State
  lives in files, never in a session — switching agent mid-slice loses nothing.
- **Same for one person or ten.** Team is a config section, not a separate setup.
- **Tried before adopted, removable at every stage.** A trial commits nothing (§30); leaving is one command (§29).

## 2. This repository

```
.claude-plugin/marketplace.json   # marketplace: lists the plugins below
plugins/spry/                     # the process plugin
  .claude-plugin/plugin.json
  skills/<name>/SKILL.md          # thin entry points
  agents/reviewer.md              # the fresh-eyes reviewer: read-only by its tools
  hooks/hooks.json                # Claude Code hooks, each switched on in a project's config (§18)
  process/                        # rules every agent follows; vendored into each project
    chat.md  writing.md  conflicts.md  interview.md  planning.md  slicing.md  setup.md
    merging.md  reviewing.md  testing.md  recording.md  changing.md  tidying.md  quick.md  whole.md
    compacting.md  updating.md  contributing.md
    templates/                    # every document type, one file each
  tool/spry.py                    # one file shipped, Python stdlib only, 3.10+ — built, never edited
  stacks/                         # per-stack setup profiles, named for their modules (ts, py, generic)
plugins/spry-qa/  plugins/spry-audit/   # add-ons (§3): skills, process/, a config.json of the keys they add
plugins/spry-web/                 # later, an add-on: design-system and other "how to do X" skills
src/build.py  src/spry/*.py       # the tool's source: modules joined in order into tool/spry.py
src/spry/stacks/<name>/           # a stack module: one ecosystem's tools (§19, Core and stack modules)
tests/                            # a test file per module, run in parallel by test_spry.py; site checks
docs/                             # how to use spry; docs/example/ is a worked project
```

## 3. Install

- **Claude Code (default):** `claude plugin marketplace add <repo>` → `claude plugin install spry`.
- **Any other agent:** `python3 spry.py kit install` writes the skills to `spry/skills/` and lists them
  in a generated block of `AGENTS.md`, so any agent that reads `AGENTS.md` (Codex and Cursor
  among them) can run them. Skills that need the plugin itself (`init`, `adopt`, `update`, `contribute`) point at the path
  `install` ran from.
- **`process/` and the tool are vendored into the project** (`spry/process/`, `spry/tool/spry.py`)
  so any agent reads the same rules and CI runs without any agent. `/spry:update` keeps them current:
  the tool whole, with the project's own patches to it merged back (§19); the process files and
  templates whole, with the project's own changes kept as overlays:
  - **An overlay** changes one section of a file — a heading's, or one top-level step of a list — by
    replacing it or adding after it, in `spry/process/local/<file>`, with a hash of the plugin's
    section it was written against.
  - **The file every reader opens is built:** the plugin's copy, kept in `spry/process/stock/<file>`,
    with the overlays applied (`overlay apply`). Skills, AGENTS.md and other tools read it as before.
  - **An update** (`vendor --update`, the plugin's tool) takes a file nobody edited whole and builds an
    overlaid one again on the new copy. Only an overlay whose section the plugin changed needs a
    person, shown the change; `overlay rebase` records that it was reread. `.vendored.json` records
    each file as spry wrote it, so an edit made in place is found by `check` and never overwritten.
  - **Moving in:** `overlay capture` turns edits made in place into overlays, one a changed section,
    against the plugin's copy; rewrapped lines are no change. A file with no sections (a CI template)
    stays the project's own.
- **Add-ons** are plugins of their own beside spry's in the marketplace, for what only some projects
  run: `spry-qa` (QA scenarios and the exploratory walk) and `spry-audit` (security and pre-launch
  audits with a ledger of findings). A project enables one in `.claude/settings.json`; `kit addon <name>`
  vendors its process files into `spry/process/` as the core's are, overlays and all, adds the config
  keys it needs and names it in `addons`; `vendor --update` takes each named one again from its plugin.
  A section the core hands to an add-on stays, for a project without it, as that project's own file.

## 4. A project's layout

```
AGENTS.md                         # always loaded; hard budget; pointers + must-not rules
CLAUDE.md                         # one line: @AGENTS.md
spry/
  spry.config.json                # IDs, levels, team, runners, budgets
  README.md                       # entry point for humans: what's here, where to start
  COVERAGE.md  BACKLOG.md  DONE.md   # generated pages: done vs defined; what to pick up next; finished
  plan/
    README.md                     # roadmap: the milestones
    M-1-<slug>/
      README.md                   # the milestone + generated children block
      E-1-<slug>/
        README.md
        F-1-<slug>/
          README.md               # feature spec
          S-1-<slug>/
            README.md             # story + acceptance criteria
            checks.md             # test scenarios + manual check log (QA)
            SL-1-<slug>.md        # slice: work order + close summary (developer)
          bugs/B-1-<slug>/README.md
      tasks/T-1-<slug>/README.md  # technical work with no story; its slices beside it
  knowledge/
    glossary.md                   # one term per concept; banned synonyms
    conventions/INDEX.md + <area>.md
    conventions/test-maps/<package>.md # each layer a package tests at, its fixture
    decisions/INDEX.md + D-<n>-<slug>.md
    patterns/INDEX.md + P-<n>-<slug>.md # a shape one kind of code repeats, and its exemplar
    external/<dependency>/INDEX.md + <behaviour>.md
    security.md  performance.md  … # interview outputs, index→item when over budget
    tidy.md                       # /spry:tidy: what was kept on purpose, and each run (§28)
  history/writ.md                 # adopted from writ only: old ID → new
  history/writ/slices/            # writ's slice summaries, as written; check skips, find lists last
  history/writ/requirements/      # writ's requirement details, as written; their content is in stories
  process/                        # vendored from the plugin: rules + templates, built with the overlays
  process/local/                  # the project's overlays, one a section (§3)
  process/stock/                  # the plugin's copy of each file with overlays
  tool/spry.py                    # vendored; the project's own patches applied (§19)
  tool/patches/                   # <n>-<name>.patch: the project's changes to the tool, kept across updates
.spry/                            # gitignored: search index, personal tone, gate stamp, caches, view/, pace/
```

- **The folder tree is the hierarchy.** GitHub shows a folder's `README.md` when you open it, so a
  non-technical reader navigates milestone → epic → feature → story by clicking, with nothing to
  install. Moving an item to another parent is `git mv`; the path is the single source of truth
  for `parent`.
- **Folders for anything that can have children** (milestone … story, task, bug); a slice is a file.
- **One directory, `spry/`, excluded from deploy builds** (`.dockerignore` / build config written
  at setup). No nested repo: work order and code must land in one PR.

## 5. Items

| Type | ID default | Parent | Written by | Audience | Counts toward parent |
|---|---|---|---|---|---|
| Milestone | `M-1` | — | product | 2 | — |
| Epic | `E-1` | milestone | product | 2 | yes |
| Feature | `F-1` | epic | product | 3 | yes |
| Story | `S-1` | feature | product / QA | 3 | yes |
| Slice | `SL-1` | story, task or bug | developer | 8 | yes (story) |
| Task | `T-1` | any level above story | developer | 7 | no |
| Bug | `B-1` | feature or story | anyone | 4 | no |

- **Prefixes and levels are chosen in the interview** (suggestions above). Levels are configurable:
  a small project may drop Epic.
- **IDs are flat per-type counters**, never hierarchical (`M2.E3` breaks when work moves).
  With `mint: main` the main branch on the remote is the counter and the push is the lock: `new`
  takes the number there and merges it into the current branch, so two sessions never take one
  number. With `mint: local` (no direct commit to the main branch) `check --base` names a number
  the branch and the main branch both took, and the later branch renames.
- **A slice is claimed by its remote branch** under `mint: main` (or `claims.branch`):
  `claim` pushes `sl-<n>-…` with one commit of its own — `branch:`, `planned_by:`, `owner:` and a
  `Claim:` nonce — under `--force-with-lease=refs/heads/sl-<n>-…:`, which lands only while the branch
  does not exist; `= [up to date]` is a refusal, so two clones never both win with one commit.
  Nothing goes on the main branch. `release` deletes a branch holding only its claim, and refuses one
  it cannot read. A claim with no published work order and no commit for `claims.stale_after` hours
  (72) is stale: `claim --take-stale` takes it with a commit on it; past the work order a takeover is
  `take --force`, the person's call. Every reader of "held" — backlog, `related`, tidy, `serve`,
  issue stages, `merge-finish`'s next slice — counts a branch named for the slice. A planned slice whose `branch:` is set on the main branch — a claim from before branch claims — is
  still held until `claim --migrate` gives it its branch or `release` frees it.
- **Acceptance criteria live only in stories**, numbered `AC-1…`, cited as `S-1/AC-1`.

### Front-matter

- Restricted subset so the stdlib can parse it: `key: value` and `key: [a, b]` only.
- Common: `id`, `title`, `state`, `owner`, `audience`, `blocked_by: []`, `related: []`.
  `parent` is implied by the folder. An item waits on what it and everything above it names in
  `blocked_by`. `check` refuses a dropped blocker (it never finishes) and a circle — counting that
  an item is done only when what it counts is (§6), so a slice naming its own story is one.
  Filled by the conflict check (`Dependency`) and by `slice` (a slice that needs an earlier one).
- `order: <n>`, on any plan item, 1 first: the backlog's order, read from the item or the
  nearest above it. `spry plan order S-3 T-9` writes it — one commit on the main branch under `mint: main` —
  renumbering the other ordered items after, in the same order; ties stay ties. `check` refuses anything but a positive
  whole number.
- `absorbs: [B-7, T-9]`, on a task alone: small tasks and bugs its slices fix. An absorbed
  item keeps its folder and parent, has no slices of its own, and is done when the task is (§6).
  `check` refuses one absorbed twice, one with slices, one that absorbs in turn, a task blocked by what
  it absorbs, and anything but tasks and bugs. A task that is a draft, dropped or under one absorbs nothing.
- A story shaped by `/spry:new` also carries `areas: [<page>]`, the convention pages of
  the module boundaries it is expected to touch, by file name, and `critical: [AC-n]`, the criteria
  whose break loses data, money or access, or breaks the core flow the idea names. `check` refuses
  an area that is no convention page or folder while the story is not done, and a critical criterion
  the story lacks or has struck through; a dropped story is not checked. Nothing else
  reads them yet: they are recorded so a build that runs stories side by side can schedule by area,
  and a merge can refuse a critical criterion with no test.
- `state` for plan items: `draft` | `ready` | `dropped`. For slices: `planned` | `open` |
  `closed` | `dropped`. **`done` is never written** — it is derived (§6).
- A slice's `owner` is **who builds it**, not who planned it: set when the build starts (`take`, or
  `publish open --build` under `slice-open`, §27) from the person git says
  is at the clone (their `team.members` name; solo, git's `user.name`), and required by
  `merge-check`. The planner is `planned_by`; who closes another's build, `closed_by` (§27). Work is counted by it (`work`, §19).
- Slices add `covers: [AC-1, AC-2]`, `branch`, `pr`. A slice gets no GitHub issue; an
  `issue:` on an older one is history.
- Plan items may add `issues: [42]` — the GitHub issues they were asked for in (§14), set by
  `link <ID> --issue 42`. `check` refuses a value that is not a number, and `issues` on a slice.
- **A slice file has two parts:** the **Work order** (written at `slice-open`, before any code —
  summary, steps, must-not, demo, conflict check, choices taken) and the **Close summary** (written
  at `slice-close` — what changed with its follow-ups, review, falsify). The file is the source; the
  PR body is copied from it — work order at open, both parts at close — and never edited by hand.
  An older slice also has `### Covers`, `### Tests` and `### Follow-ups`; the tool reads both
  shapes.
- The tool builds the relationship map (hierarchy, blocked-by, related) from these; nobody
  maintains a map by hand.

## 6. Status and proof

- **Slice** done = `closed`. `slice-close` sets it in the PR's last commit, so on `main` it means merged.
- **Acceptance criterion** proven = a test whose name contains `S-1/AC-1` — inside a string on the
  line (a title, a docstring, a parametrize id), never a comment or code, which `check` warns about
  — or a `pass` as the latest row for it in a `checks.md`, read per scenario. Each scenario has an
  ID, `TS-<story>-<n>`, and a `**Covers**` line naming its criteria, another story's too
  (`S-2/AC-2`); a log row names the scenario that ran and counts for every criterion it covers. The
  criterion fails while the latest run of any scenario covering it failed (`AC-n` in the row's
  Scenario cell, or an empty one beside an `AC` column, is a run of the whole criterion, resetting
  them all). Scenarios from before IDs (`### AC-1 · …`, rows naming them by name) still read;
  `qa-id` gives them IDs.
  A line that skips the test or leaves it to do
  (`it.skip`, `test.todo`, `xit`, `@pytest.mark.skip`) proves nothing. A later `fail` row un-proves it, test or not — a person
  saw it broken.
- **Story** done = all its slices done **and** every AC proven.
- **Feature / Epic / Milestone** done = all counted children done (dropped ones excluded).
- `spry status` prints, at every level, total vs completed, grouped by parent:
  milestones · epics by milestone · features by epic · stories by feature · slices by story.
  A plan over 100 lines prints only the levels that fit and says how to go deeper:
  `status <ID>` for one branch, `--level`, or `--all`.
- **Two figures beside the count, where tasks or bugs sit under an item** — `stories 1 of 3` (the
  scope promised; left out where the count is already stories) and `all work 2 of 6` (stories,
  tasks and bugs done, out of all of them: what is left to do). Neither changes what *done* means:
  tasks and bugs never count toward their parent, so a bug filed under a finished milestone does
  not make it unfinished — it only adds to its work. `COVERAGE.md` has the same as its *All work*
  row; `serve` draws it as one bar (§13).
- **Editing a story after slicing has started is allowed** — git history is the record. `spry check`
  warns (`check --base <ref>`, which CI passes on pull requests) when a change edits the text of an
  AC that a test already cites, or that scenarios or check-log rows covering it, in any story's
  `checks.md`, relied on and the branch left as they were. A branch that changes an AC **and** code is blocked by
  `merge-check` until the slice carries `criteria_approved_by:` the story's owner — the quiet way
  to "pass" is to weaken the criterion to fit the code.
- **A test gains, never loses**. A criterion is cited by a new test or an existing one
  extended — its ID added to the name, assertions added — which the slice prefers when the setup is
  the same: in two projects test lines were 0.7× and 1.2× the source, and only 5–10% of test lines
  were ever deleted. Extending is safe only with nothing loosened, so `check --base` warns, and
  `merge-check` gives a `!` per file, for an assertion line removed or changed in a test file, a
  test switched off (`.skip`, `xit`, `@pytest.mark.skip`), and a criterion a removed line cited that
  no test cites now. A line added back elsewhere in the diff, every space aside, only moved. No field
  clears it, `criteria_approved_by:` included: a person reads the lines at the merge. In one
  project it marked 29 of 72 merged slices, nearly all restyles changing an expected class name.
- **A tool's ratchet**: `checks.baselines` names the upkeep tools' own baseline files (a
  clone tool's fingerprints, an unused-export list). The floor guard refuses a branch whose count of
  entries in one rose — the count, since a clone that moved returns under a new hash key; keys
  would have refused 32 of connect's 37 changes to its clone baseline, counts would have refused only
  the three slices that let a clone through. Nothing migrates: the tools keep their files.
- **Pin before change**: a bug's `## What must keep working`, `K-1` to `K-3`, each pinned by
  a test named `B-<n>/K-<k>` before the fix; `merge-check` warns on one no test names. The design
  review's fifth check asks where each new guard lives and which test reaches it.
- **The floor guard** refuses, in `check --base`, what falsify cannot see: a new blanket
  suppression (each stack module names its own — `@ts-ignore`, a file-wide `eslint-disable` with no
  reason, a bare `# noqa` or `//nolint`) and any coverage or mutation ignore (`istanbul ignore`,
  `Stryker disable`, `pragma: no cover`). A narrow one — one line and its rule named, as
  `oxlint-disable-next-line no-await-in-loop -- why`, `# noqa: E501`, `@ts-expect-error` — is the
  linter's own record and passes, as does one the diff removes elsewhere or only quotes: refusing
  every suppression would have stopped 94 of 238 connect slices and 102 of 405 in pulse-v2; this
  rule stopped 1 and 2. Also a test file deleted (not renamed, nor gone with its code) or left with no assertion, a threshold lowered in a checker's own config file (a
  coverage number down, a strict switch false, a rule's severity cut from `error`; the files by
  stack), and a new or changed `spry/tool/patches/` file. It reads only the diff, so it costs seconds
  and needs no baseline. Let through: a line under the step, `allow: <file> <what>`; migrations; a
  `chore(spry): update` branch, except a patch; the tests a tidy or test-review task's slice deletes
  or empties. CI finds the slice from `GITHUB_HEAD_REF`; `merge-ready` runs it too; each run that
  finds something is logged, and `pace` counts them (*Floor guard*).
- **Migration numbers**: `check --base` refuses a migration the branch adds (under
  `migrations/` or `migrate/`) whose number another in its folder has under another name — the
  base's or the branch's. `.up` and `.down` of one name are one; a pair already on the base is never
  refused. Not in every `check`: a git call the gate and the hooks need not pay for.

## 7. Audience and tone

- Every template has `audience: <1-10>` (1 = no technical knowledge, 10 = engineer in this
  codebase). It governs the document **and** the chat while a skill works on it.
- 1–3 plain words, no identifiers without their title, no code or paths; 4–6 names screens and
  data, no internals; 7–10 paths, types, commands.
- `/spry:tone <1-10>` sets a personal override, stored in `.spry/` (never committed).

## 8. Chat rules (`process/chat.md`)

Tone (§7) sets the vocabulary; these set the shape, at every level.

- Bullets, not prose. No preamble, recap, closing summary or restated question.
- Grouped under only the headings a reply needs: `BLOCKED` · `DONE` · `NEXT` · `FYI` · `ASK`.
- Every bullet leads with a tag in brackets:
  - **past tense for what the agent did** — `[Added]` `[Changed]` `[Fixed]` `[Ran]` `[Found]`;
  - **to-do verbs for what the user should do** — `[Review]` `[Decide]` `[Run]` `[Approve]`;
  - `[Note]` for a fact.
- Asks numbered from 1 each reply; options lettered `a`, `b`, `c`; one line per option saying why;
  exactly one `(recommended)`; the stem carries its own context so "2b" is a full answer.
- The recommendation rests on the merits alone — the project's correctness, goal, rules, risk and
  cost — never the agent's convenience: less work, a smaller diff, no rerun, a deferral, sunk work or
  the person's apparent lean. Its line names the merit; a costlier best option is still recommended.
  A new dependency, a migration, more work or an approval is a cost stated on the option's line,
  never by itself a reason against it.

## 9. Writing rules (`process/writing.md`)

- Bullets, one fact per line; the template's section order; no prose paragraphs.
- No `<!-- guide: -->` or `<placeholder>` left in a finished document (`spry check`).
- One term per concept — **glossary rule**: `knowledge/glossary.md` holds each term, its meaning
  and its banned synonyms; `spry check` fails on a banned synonym in `spry/` outside code, the glossary
  and `Conflict check` sections.
- Absolute dates; IDs with their title on first mention when audience ≤ 5.

## 10. Conflict check (`process/conflicts.md`)

Run by `plan` at every level, `task` and `slice-open` before a document goes
`ready` / `open`, and by `new` once, over the whole spec.

1. **Gather** — `spry plan related <file>` lists candidates: the parent, siblings, items sharing glossary
   terms, full-text hits on the draft's key phrases, the knowledge files in `always_check`, and —
   for a slice — every `open` slice and the files its plan touches.
2. **Read and classify** each finding: `Duplicate` · `Overlap` · `Contradiction` · `Dependency` ·
   `Scope` (outside the parent) · `Term` (glossary clash) · `Collision` (slice: same files as an
   open slice).
3. **Resolve** — `Dependency` → `blocked_by`; `Term` → glossary; `Duplicate` / `Contradiction` /
   `Scope` → an ask to the user; `Collision` → order or merge with the other slice.
4. **Record** in the document's `## Conflict check`: date, what was checked, each finding and its
   resolution. `spry check` refuses `ready` / `open` without a dated check or with a finding still
   marked `→ open`.

## 11. Size control

- **Budgets per file type in config, enforced by `spry check`.** Defaults: `AGENTS.md` 150 lines,
  any knowledge item 120, any `INDEX.md` entry one line.
- **Room is made before it is needed** (§28). A file reaches its budget mid-slice,
  when nobody can stop to compact it. `check` warns `near_budget` at `budget_warn` of a file's
  budget (default 0.9), `/spry:compact` takes those files as well as files over budget, and
  `slice-open` compacts any file its work order will add to that is already near — as the
  slice's first commit, documents only, before any code. Over budget is still an error.
- **`AGENTS.md` admission test** (written into the file): a line stays only if it is a pointer, a
  rule an agent breaks by default, or a rule that cannot be mechanised.
- **Index → item:** conventions, decisions, external behaviour, security notes. `INDEX.md` is
  generated from each item's `title` + `summary`; an agent reads the index and opens one item.
- **`spry plan find <query>`:** SQLite FTS5 (stdlib `sqlite3`) over `spry/` + `AGENTS.md`, one row per
  section (document title, heading, body; link targets and generated blocks left out), in
  `.spry/index.db`, refreshed per file when it changes. Falls back to plain search without FTS5.

## 12. Knowledge

- **External dependencies:** `knowledge/external/<dep>/` — one file per behaviour: what was
  observed, when, evidence, source (`documented` | `observed`), confidence, items it affects.
- **Decisions:** one file each — context, decision, rejected options, consequences.
- **Patterns**: a shape one kind of code repeats here — a repository with its audit row, a
  route with its contract test — in at most 15 lines: when it applies, the `exemplar` file, the test
  shape, the guards. It points at the exemplar and never copies it, so it cannot drift from the code
  the way a pasted snippet does. `P-<n>` is an ID like a decision's, taken by `new pattern` (on the
  main branch with `mint: main`), so a step's bullet can cite the one it follows. `check` refuses a
  cited `P-n` with no pattern in a slice not yet closed — read up to the newest pattern's number, and
  in a code span only when the span is the ID alone, so `ECDSA P-256` stays a curve — and an
  exemplar that is gone. A project whose IDs already use `P` keeps it: patterns take `PAT` unless
  `ids.pattern` says otherwise, and `check` refuses two types that share a prefix; `pace` counts the patterns each
  slice cites and names those no slice cites. The merge ask may offer a pattern on its own line;
  nothing is written unasked.
- **Test maps**: one page a package, `conventions/test-maps/<package>.md` — each layer it
  tests at, what only that layer proves, its fixture, an example file — so a step names its test's
  layer from what the package does, not from what the session guessed.
- **Found by the files**: a convention page, a pattern and a test map each name the files
  they govern in `applies_to`. `brief --as slice-plan`, `slice-open` and `slice-build` list the
  pages whose globs match the files the slice's steps name — before the steps exist, the files its
  parent's other slices and `related` items name — and every page that names none. The session
  reads those, not the index, and not every page: connect has 144. Once the steps name their files,
  `brief --guides` lists the pages they add. A glob may be quoted and may hold `{ts,tsx}`. `check`
  warns on a page with no `applies_to` and on a glob that matches no tracked file.
- **Interview outputs:** security, performance, constraints, people/roles, each its own file.

## 13. Generated views

- Each item `README.md` has a marker block — `<!-- spry:children -->` … `<!-- /spry:children -->` —
  holding its children with links and done/total. Stories also get `<!-- spry:proof -->`.
- `spry/COVERAGE.md` holds a `<!-- spry:coverage -->` block: done, in progress (not done, some slice
  under it open or closed) and defined at each level, criteria proven, slices, tasks and bugs, and all the work (stories, tasks
  and bugs together, §6); the
  same table for each milestone not done, from one level down, and one line for each done; stories whose slices are all closed with
  criteria still unproven; and unproven criteria cited only in a comment or code. `spry plan coverage`
  prints it on any branch.
- `spry/BACKLOG.md` holds a `<!-- spry:backlog -->` block: slices in progress (open, or a branch
  named `sl-<n>-…` exists), each with its *Stage* and who holds it (§27), those that *need a builder* first; one table of planned *Slices* — ready to build first, then blocked, each
  with a *Blocked by* column — items that need slicing (no slice, or criteria no slice covers; those
  that wait last, with *Blocked by*), and what needs planning (drafts, items with no children, save a feature holding a live task or bug). **Ordered by `order:`, then the plan,** within each table's grouping (stage; what can be sliced now first): the nearest `order:` on an item or above it comes first (reversing
  the earlier "no priority field" on the evidence that both pilots kept an order outside spry); the rest by top-level
  item, inside one bugs, tasks, then stories, in tree order; slices by ID. An item a task absorbs is listed under the task. Every row has a *Part of* column: everything above it, top level
  first, so it works for any `levels`. In-progress and ready rows have *Unblocks* — what waits on
  the slice or on something it is part of; *Blocked by* names each blocker with where it stands on
  this page (in progress, ready to build, blocked, …) and its owner. `backlog --section ready`
  prints *Ready to build*, the ready slices alone. `slice-open` with no ID takes the first
  ready row (`next --claim`, §26) and says why. Every table numbers its rows from 1, and every row has a *Type*: story, task or bug — for a slice, what it builds;
  above those, the level (`feature`, …).
- `spry/DONE.md` holds a `<!-- spry:done -->` block: every finished story, task and bug, newest
  first — `#`, item, type, *Part of*, and *Closed*: the latest `closed:` date of the slices it
  counts. **The date is in the slice file, never read from git**: CI's checkout is shallow, and the
  same tree must give the same page in every clone. `slice-close` sets `closed:` beside
  `state: closed`; `merge-check` blocks without it, and `check` refuses one that is not a date. An
  older slice may have none, so its item shows `—` and sorts last, in plan order.
- **On a branch the committed pages show the main branch** as of CI's last run. `backlog --write` writes
  every page for the working tree to `.spry/view/` (gitignored); `hook git` (opt-in, per clone) runs it
  after a checkout or pull that changed `spry/` or a test. `check --base` refuses a generated block
  a branch changed — unless it matches the base now or where the branch forked — and
  `index --restore <base>` puts the base's copy back.
- **Only the main branch gets these**, written by CI once a day (`spry plan index`, `[skip ci]`,
  `ci.index: daily`, the template's), or by `/spry:merge` under `ci.mode: off` or with
  `ci.index` unset or `merge`, so a workflow with no daily job never goes without them (`merging.md` step 8). `backlog`, `status` and `serve` read the plan live, so a day-old table
  costs nobody a decision. Branches never touch them, so they never conflict. `spry check` ignores block contents.
- **`spry serve` browses the plan in a browser** — optional, read-only, on `127.0.0.1` only (any
  other `Host` header gets 403, so a page elsewhere cannot rebind a name to it and read the plan).
  Standard library only: `http.server` and a small Markdown renderer covering what spry's documents
  use, escaping all HTML but the tags GitHub allows. A page is a document under the project root at
  its own path, so relative links work as on GitHub; its generated blocks are built for the working
  tree as it is shown (the same makers `index` uses); a sidebar holds the plan tree with done/total, a dropped item green and struck through (settled,
  not left to do);
  boxes over the tree show done items (on) and dropped ones (off), kept by the browser — never hiding the
  path to the page open, nor a done item with unfinished work under it;
  the backlog has a box per top-level item, a GET form: unticked, its rows go, a blocker under it still named;
  an item gets its breadcrumbs and front-matter as badges (PR, issue, `covers`, `blocked_by`,
  `related` as links); search is `find`. **A time range** for the person picking work up —
  never part of development: a *Time* column on the backlog's slice tables, here and in the local
  `.spry/view/`, and a line on an unfinished slice's, story's, task's or bug's page — "about 1h30, likely
  1h–2h", from this clone's pace history (§17). Never in the committed block, `backlog` or `status`,
  which the agent reads, nor written into any plan file; `slicing.md` sends the agent to `backlog`
  and `coverage` for fresh pages, never `backlog --write`. **When each row was added**: the
  backlog here has an *Added* column on every table — the first commit of the row's file, the
  earliest add per ID so a rename keeps it — and *Stage* reads `building · since <time>` on *In
  progress*: the first commit of the run of revisions on the slice's branch at that stage (author
  dates, which a rebase keeps; the fork's time when it began at or before it; `not committed` when
  this tree's own edit gives another stage). Git history is this clone's, so `serve` alone shows
  them; the dates are kept in `.spry/view/added.json`, and a later read walks only the commits it
  lacks. A slice with no commit on its branch yet dates from the fork, which a rebase moves.
  Dot-folders and `SKIP_DIRS` are never served.
  **The QA page** (`/-/qa`) answers what to test next, per ready story's criterion: *ready to
  test* (a closed slice built it, a scenario is ready, no run yet), *failing*, *run again* (a slice
  covering it, or of a bug that breaks it, closed after its last pass), *needs scenarios* (no
  scenario, no test), *no scenario, a test proves it* (folded, so a tester still sees it), *waiting*
  (`Ready no`), then each story criterion by criterion; a scenario links to its heading
  (`/-/item/TS-1-2`), and one covering another story's criterion shows there too. Built from the
  plan on each request; a run is still a row in `checks.md`.
  **The patches page** (`/-/patches`, linked when the project has patches or its tool has a problem)
  shows the tool's version and patch count, what `check` says of the tool, and each patch: why,
  upstream, the modules it changes (flagged when it changes a check) and its diff (§19).
  **Never a second way to write:** edits go through the skills, which run the conflict check and
  `check`. **The files stay the only source** — no database holds a document; SQLite is the
  `find` cache only, deletable at any time. Reading a big plan takes seconds on a slow disk (5 s for
  1,300 items on one pilot), so pages answer from the last read and a request more than a second
  after it reads again in the background: a change to the tree or a generated block shows once that
  read ends — at once on a small plan, seconds later on a big one; the page's own document is always
  read fresh. Raw files are served only as images, sandboxed; anything else is shown as text.
- **The work bar** — above a milestone, epic or feature with work under it, and for each top-level
  item on the home page: one bar out of all its stories, tasks and bugs, the done ones filled in a
  colour per type, and a tick where the stories alone stand. One total, so lengths compare fairly;
  two bars over each other would set percentages of different totals side by side.

## 14. Team

```json
"team": {
  "members": [{"name": "Asha", "github": "asha", "roles": ["product"]}],
  "review": {"spry/plan/**": ["product"], "src/**": ["developer"]},
  "approval": {"missing": "block", "exempt": ["asha"]}
}
```

- Empty `members` = solo: nothing is routed for review.
- **Approval at merge** (`merge-ready`, step 4): a team PR merges approved. `approval.exempt` lists
  GitHub logins whose own PRs merge without one — a lead who approves everyone else's has nobody to
  approve theirs. `approval.missing: "warn"` turns a missing approval into a `!` the person accepts
  at the ask. Changes requested blocks under either: it is an objection, not a missing approval.
- **`merge.ask`**: `always` by default, every merge asked. `full` lets a light slice
  (§25) whose close review left nothing for a person merge without the ask — catch-up's light lane,
  taken from connect and pulse-v2 as an option, narrowed. Every condition is read by the tool:
  `light()` says it fits; no file deleted or renamed (`--no-renames`); the close review found no
  Blocker and nothing was turned down or left standing; the summary's `- Recommended a · choices
  taken: all easy to undo` (or `none`) line — the reviewer recommended *a* and read each choice
  taken alone with design-review check 1, since a light slice has no design review; no `!` before
  the ask; the approval step 4 asks for; the main branch gained no code since the branch left it;
  and no earlier unasked merge's `!` still unseen. `rigor` resolves per slice, so `rigor: 1` on a
  risky story keeps its slices asked. `merge-ready` prints `✓ covered by merge.ask full — no ask`;
  `merge-finish --unasked` checks it all again on what is about to merge, refuses what lost its
  cover, and adds `Merged-by: merge.ask full` under `Slice:` — the tool decided, so it knows. Any
  `!` or `✗` after such a merge (code new on the main branch, CI red there, a step that failed or
  never finished — recorded before step 8 starts, so nothing loses it) stops the next unasked merge,
  and is shown as a `!` in every ask, until the person marks the daily list read. Coverage is read
  on the PR's head as GitHub has it — this tree at `headRefOid`, clean — and `merge-finish` fetches
  before it checks again; the `Recommended` line must say `a` on every review line and end with
  `all easy to undo` or `none`, and `none` while `### Choices taken` lists any is no cover. It saves the person's attention — the wait
  at the merge was 4.6–7.6% of slice time — more than the slice's time. Light-lane slices of 301
  code lines up to the cap are asked again: a size key of its own can follow once the record holds.
  This reverses the v2 plan's "catch-up's light lane merges without asking, which v2 keeps out", as
  an option; "the person's yes stays, one slice at a time" holds — nothing stores a yes.
- **The daily list**: `status --daily`, since this person's last list (the mark under
  the main checkout's `.spry/pace/daily/`, one a person): slices merged, each asked or unasked;
  every choice taken alone, for a veto (a veto is a bug under the slice's story, or under a task's
  or bug's parent, titled `Veto: …`, `related: [SL-n]`); any `!` after an unasked merge, first; the
  last `/spry:test-all`'s findings on test growth since the mark; and the PRs waiting for a yes, with the `!` lines `merge-ready` printed when it last ran on each. It
  stores no yes: each waiting PR still merges with `/spry:merge <n>`. Reading it moves nothing:
  `status --daily --seen`, on the person's word, moves their mark and marks the `!` lines read — an
  agent told to run the list cannot clear the guard by doing so. The session-start hook offers
  it once a day, as a line to the person (`systemMessage`), skipped under `SPRY_RUN`.
- `CODEOWNERS` is generated from `review`. Skills read roles to decide who an item goes to.

### Requests in GitHub issues

- **Anyone asks, anyone discusses.** People outside the team ask for work in GitHub issues, through
  plain-words forms (`templates/issue-forms/`). Once the discussion has settled it, a planning skill
  takes the issue (`/spry:plan story #42`), reads it with its comments as the starting draft, leaves out
  anything private, writes the item and names the issue in `issues:`. One issue may become several
  items, and part of one may wait — said on the issue.
- **The plan is the record** from then on; a change asked for on the issue goes through the item's
  owner, never copied across.
- **The issue shows the stage** — one label, `spry:accepted` · `ready` · `in-progress` · `done` ·
  `declined`, derived from §6 like everything else, and a plain comment (audience 2–3, IDs with
  titles, links to the items) when it changes. Several items: done when every live one is.
- **spry never closes an issue**; QA closes it after testing, and a closed issue is left alone. A
  problem found then is a new bug naming the same issue.
- **`issues --sync` is idempotent**, so it runs wherever is cheap: CI on the main branch,
  `/spry:merge`, a schedule. A merge made outside the skill still reaches its issue — the per-slice
  issue it replaces depended on `/spry:merge`'s trailer, and 32 issues on the pilots stayed open.
- **Deploys are the project's:** spry knows merged, not deployed; a deploy script may post on the
  issues it shipped (`issues --json`).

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
  On a branch that changed only documents since its merge base, only the steps that read one run. When the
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
  load; `spry.py hook statusline` is Claude Code's status line — the build here, the run in the session's folder, how
  many others, "machine busy" when the load passes the cores — and `statusline --install` sets it, per person, in
  the main checkout's `.claude/settings.local.json` with `refreshInterval: 5`, so it moves while the session waits.
  A status line already set runs first and is kept; `--remove` puts it back. A plugin cannot set the status line,
  and nothing else shows a background run without the agent reading it. The gate logs its estimate as `expected`.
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
- **CI** follows `ci.mode`. **`light`**, the template's: one job, no install, about one
  billed minute — `check --base` on a PR; `issues --sync` on a push to the main branch; `index` once a day.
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

## 18. Agent hooks

> Claude Code only; every other agent keeps `check`, CI and `merge-check`, which stay the
> authority.

Purpose: say at the moment of the mistake what `check`, `merge-check` or a reviewer would say later.
Each hook answers something a pilot did: a slice's `pr:` was set with `sed`, the
agent looked for the config at the root three times, problems in documents surfaced only at
close, and a criterion tests cited was edited unseen until `check --base` (pulse #2). Before `merge`, only the agent's memory of `merging.md` step 2 ran `merge-check` before
`gh pr merge`. `merge` does not check CI; step 1 still does.

| Name in `hooks` | When | Does |
|---|---|---|
| `session` | session start, resume, clear, compaction | tells the agent where the config and tool are, the slice this branch builds, the person's tone, which hooks are on; with `worktrees`, the worktree the session is in and whether it holds its claim (§24) |
| `session_end` | the session ends | releases the worktree claims the session holds — not on `/clear` (§24) |
| `link_fields` | an Edit or Write of a slice file; a `sed -i` or `perl -i` naming one | refuses a change to `branch`, `pr` or `owner`, naming the `link` command that sets it |
| `cited_criteria` | an Edit or Write of a story | asks the person when a criterion that a test cites (`git grep`) changes or is dropped |
| `check_edit` | after an Edit or Write of a document `check` reads | `check` of that one file by its text — front-matter, budget, placeholders, links, glossary — errors sent back to the agent |
| `merge` | `gh pr merge`, from the slice's branch | runs `merge-check` against `origin/<main>` for the slice whose `pr` or branch it names; refuses the merge on a block. From another branch the tree holds another copy of the slice, so it says nothing |
| `step_commit` | `git commit`, on a branch whose slice has `### Steps` | refuses a commit of code that is not a `--fixup` or `--amend`, naming `spry.py slice step --commit`; a commit of what is staged is judged by what is staged, so documents alone go through |
| `long_checks` | a Bash call running `spry.py gate` (not `--fast`), `falsify run`, `step --commit`, `next` with a step's code in the tree (it commits the step) or `merge-ready` (which runs the gate when CI did not run, and waits on CI with `--wait`); and `gate --fast` when it would wait for the check lock — every slot held, or a run already in line (#91) | refuses it in the foreground, naming `run_in_background`: a run behind the check lock or the affected tests passes the 10-minute limit on a call, and the agent starts it again or polls. Asked how it is going, the agent runs `spry.py runs`. A session with nobody at the keyboard (`SPRY_RUN`) is let through |
| `check_stop` | the agent is about to stop | with documents changed (uncommitted, or on the branch), `check`; errors send it back once; each state checked is stamped in `.spry/hooks/` and not checked again, passing or not |

- **One list**, `hooks` in `spry.config.json`: the names that are on; one left out is off.
  The object of booleans before it runs none, and `check` fails with the list to write.
  `SPRY_HOOKS=off` turns all of them off for one session.
- **No process for a call it cannot be about.** A settled decision (2026-10-29) rejected hooks for pace because
  they start a process on every tool call. These are filtered in `hooks/hooks.json` by tool and by
  an `if` rule (`Bash(gh pr merge *)`, `Edit(**/spry/plan/**)`, `Edit(**/*.md)`), so a Bash call
  or an edit of code starts nothing. A filtered hook still reads its switch first and exits.
  `SessionStart` and `Stop` take no `if`: once the plugin is installed they start Python in every
  repository (0.2–0.5 s), which leaves at once outside a spry project.
- **Cheap where the disk is slow.** None loads the plan but `merge` and `check_stop`, which run what
  the person would run anyway: `check_edit` reads one file and the glossary; `link_fields` and
  `cited_criteria` read the file being edited (and `git grep`); `session` walks file names once.
- **The project's rules, not the plugin's.** The plugin's copy of the tool answers the hook. When the
  project's vendored copy is another version, that copy answers instead, and a copy with no
  `agent-hook` answers nothing.
- **Fails open.** A hook's own error, a missing Python, a timeout: the call goes through
  (`onFailure: continue`). A hook only says something sooner; it is not where a rule lives.
- **A person still decides.** `cited_criteria` asks rather than refuses: changing a built criterion
  is the story owner's call (§6), and on a code branch the slice still needs `criteria_approved_by`.
- **More hooks** belong to the project: its own `.claude/settings.json`, recorded with
  `/spry:process-change`. One every project would want goes to spry through `/spry:contribute`.

## 19. Tool — `spry.py`

One file, standard library only, is what a project vendors and every hook runs. Its source is
modules in `src/spry/` — parts of one namespace, none importing another — that `src/build.py` joins
in a fixed order, each after a `# module: <path>.py` line, so a line of the built tool says which
module it is from (what a patch a project carries is matched against). The built
file is checked in; `build.py --check` fails a hand edit. Each command registers itself beside its
code — its arguments, its handler, and whether it needs no project, only the files it touches, or
the plan — and `main` is the table.

**Commands a project configures** (checks, tests, `fix`, falsify runners, setup, the status line
kept from before spry's) run in a POSIX shell: `sh` on macOS and Linux, and on Windows Git for
Windows' `bash` — found beside `git`, never WSL's — since they are written for one (`a; b`, `$VAR`,
`$(…)`). `SPRY_SHELL` names another shell, or `cmd.exe` for commands written for it; a name that is
no file stops the command. Without a bash, Windows falls back to `cmd.exe`. The tool reads
files as UTF-8 with any line ending and writes LF; the whole suite runs on Windows in CI, and a
failure there blocks a merge.

**Core and stack modules.** Core holds what is true for every stack, and what two stacks
share. A stack module, `src/spry/stacks/<name>/stack.py`, holds what is true of one ecosystem's
tools — what its test runners print when a test fails or a file runs, its linters' rules, its
package managers' folders and worktree rules, pace's command words, its warm driver — and adds a
`StackModule` to `STACK_MODULES` once: `ts` (TypeScript and Node), `py`, `go`, `rust`, `ruby`.
`joined.py` joins every module's rows into the tables core reads, under the names core always used:
core's generic rows first, then the modules in that order, each module's rows as it gives them, and
in `GATE_RULES` every module's catch-all rows (`check_rules_last`, biome's) after every precise one,
since the first rule a line matches is its rule. A row two stacks share stays in core's generic rows,
never copied. Behaviour that data cannot say is a hook a module gives (`borrow`, `parallel_blocker`),
each deciding from what is on disk whether it applies. Files a module ships (`ts`'s
`vitest-driver.mjs`) are embedded by the build, and `{driver}` resolves to the one a module marks
`default`. Every module is always on; anything that ever picks a module picks it **per runner**,
never per project — connect has a Python runner beside its vitest ones. A stack module's top-level
names carry its prefix (`ts_`, `TS_`), which `build.py --check` enforces in the one namespace, and a
patch to a module or to `joined.py` counts as changing a check. `tests/test_stack.py` fails when a
core module names a module's tool word outside comments and docstrings, or assigns a joined table;
`tests/fixtures/stack-tables.json` holds every table's rows, compared as sets where order cannot
change an answer and as sequences where it can. Adding a stack is one folder, one profile
(`stacks/<name>.md`, front matter `module: <name>`) and one entry in `build.py`'s `STACKS`.

**Patches a project carries:** a project that needs a tool change contributes it, and until it
ships may edit its copy and save the edit, `patch save <name> --why "…"`, as
`spry/tool/patches/<n>-<name>.patch`: a diff against the release with the patches before it, under
a header saying why, whether it went upstream (`contributed #n`, `declined #n`, `this project only`,
`not yet`) and which source modules it changes. Two hashes in config say what is true —
`tool.stock`, the release as shipped, and `tool.patched`, with every patch — so no second copy is
kept and no history is read; the release is rebuilt by taking the patches back, or found in a
plugin's copy or the copy last committed, each checked by its hash. `check` fails an edit not saved;
setup records the tool as shipped (`patch apply`), and a project from before has its record from
its next update, which first refuses to overwrite a tool that differs from a plugin copy of its version.
`/spry:update` runs `patch apply` with the plugin's tool: the new release in place, each patch merged
back by `git merge-file` (no repository needed, so a shallow clone works) and given a verdict — kept,
partly upstream, upstream has it (dropped), or, for a contributed patch whose issue shipped, upstream
did it differently. A conflict, or a merge that does not compile, stops it with the tool marked, for
`--continue` once redone, `--drop` on a yes, or `--abort`, which puts the tool, its patch files and
the config back as they were; nothing is dropped without a word. The
tool's `PATCHES = <n>` line, the one line no patch carries, makes a patched copy say so —
`--version`, `status`, `check`'s summary, `vendor --diff`, serve's patches page, contribute issues —
and run its own hooks.
A patch with a hunk in `check`, `merge`, `gate` or `falsify` is named in `status`: it changes what a
check proves. spry does not test a project's patches; a patch can merge cleanly and still be wrong.
Hooks for each command and overrides by name were weighed and not taken: a hook makes every
function a contract and breaks without a word when its meaning changes; a patch applies or stops.

**Config:** every key of `spry.config.json` is in one table, `CONFIG` (`src/spry/config.py`): its
kind, its default — the only place a default is written — and what it means; the site's
configuration page lists the same keys. `check` refuses a key that is not in it, naming the keys
of its block, and warns on a value of the wrong kind; a key a release retired keeps its own warning
until it is removed. `spry config --explain [KEY] [--all]` reads the same table: each key
set, its value, its default when it differs, and what it means.

**Grouped names.** `spry --help` lists 21 names: the commands a person runs by name (`check`,
`status`, `config`, `next`, `build`, `trial`, `gate`, `falsify`, `pace`, `runs`, `heavy`, `worktree`, `serve`, `tests`,
`memory-check`, `draw`) and five groups, each with its own `--help` — `plan` (`new`, `link`, `order`,
`backlog`, `coverage`, `issues`, `work`, `related`, `find`, `index`, `qa-id`), `slice` (`claim` to
`merge-finish`), `tidy` (`signals`, `split`, `merge`), `hook` (`agent`, `statusline`, `git`) and `kit`
(`vendor`, `addon`, `patch`, `overlay`, `install`, `proc`, `scrub`, `codeowners`, `changed`, `remove`, `rename`). Every name in the
table below still parses, unlisted, so vendored text and a project's habits keep working; the hooks
read both forms.

| Command | Does |
|---|---|
| `check [--base <ref>]` | front-matter, IDs, placement in the tree, glossary, budgets, links, AC references, QA scenarios, conflict checks, leftover guides, a story's `areas` and `critical`, a cited pattern that does not exist or whose exemplar is gone, two types sharing an ID prefix (warnings: a convention page or pattern with no `applies_to`, a glob matching no file, a pattern past 15 lines); with `--base`, a migration whose number another has, ACs whose text changed under a test, a `checks.md` scenario or a check-log row, generated blocks the branch changed, IDs the branch and the base both took, and the floor guard (§6) |
| `config --explain [KEY] [--all]` | each key the config sets: its value, its default when it differs, what it means; a key spry never had, or one retired, said so |
| `status [--level] [--daily [--seen]]` | roll-up from §6; `--daily`, the daily list (§14), `--seen` marking it read |
| `index` | regenerate marker blocks and `INDEX.md` files (CI on `main`) |
| `coverage` | the coverage page (§13): defined vs done, built but not proven |
| `backlog [--section]… [--rows] [--plain]` · `backlog --write [--since]` | the backlog page (§13): in progress, slices (ready, then blocked), needs slicing, needs planning — `ready` names the ready slices alone, `done` the done page (§13), finished stories, tasks and bugs, newest first, shown only when asked; or only the sections named, at most `--rows` rows of each, and with `--plain` links as their text — what an agent choosing a slice reads. `--write`: the generated pages for the working tree in `.spry/view/` (§13) — `done` and `view` by their old names |
| `work <owner> --since [--until] [--json]` | what one person built: their slices closed in the range under each story, task or bug, newest first; their slices being built now; closed slices with no owner or no date, named |
| `hook git [--remove]` | git hooks that refresh `.spry/view/` after a checkout or a pull (§13) — `hooks` by its old name |
| `serve [--port] [--no-open]` | browse the plan and knowledge in a browser, read-only, local only (§13) |
| `index --restore <base>` | on a branch: put back the base's copy of each generated block it changed |
| `related <file>` | conflict-check candidates (§10) |
| `next [<slice>] [--as <skill>] [--claim] [--owner]` · `next <type>` | a slice's next action and what to read for it, checked and logged when run again, with the bookkeeping that follows done (§26); `<type>`: the next free ID |
| `new <type> --parent --title…` · `new --batch <file>` | create items from their templates, next IDs, right folders — several in one call, all or none; with `mint: main` the IDs are taken on the main branch in one push (§22) |
| `qa-id <story>` | give each scenario of a story's `checks.md` that has none its `TS-<story>-<n>` ID, criteria moved to `**Covers**`; names kept, so old log rows read |
| `claim <slice> [--take-stale]` · `claim --migrate` · `release <slice>` | take a slice before opening it — with `mint: main` or `claims.branch`, its branch pushed with a claim commit (§5), refused when someone holds it, with its `planned_by` (and `owner` only with `--owner`); `--take-stale` takes one idle past `claims.stale_after`; `--migrate` moves claims made on the main branch to branches; give it back, deleting a branch that holds only its claim |
| `take <slice> [--for build\|close] [--force] [--owner <name>]` | hold a slice's next stage (§27), for the person git names or `--owner`: `owner`, or `closed_by` when the closer is not the builder; the branch brought up to the remote, the slice file committed and pushed — the push is the claim; a stage someone else holds is refused unless `--force`, on the person's yes |
| `link <slice> [--branch] [--pr] [--owner [name]]` · `link <item> --issue <n>` | set them in the slice's front-matter; a bare `--owner` is the person at this clone. On a plan item, add an issue to its `issues:` |
| `issues [--sync [--dry-run]] [--offline] [--json]` | each issue plan items name, its stage (§14) and whether its label shows it; `--sync` sets the label and comments when the stage changes, never closing one |
| `brief <slice\|story\|task\|bug> [--diff\|--break] [--as <skill>]` | for a story, task or bug, at /spry:slice's *Split*: the caps, and how far estimates here miss (§15). For a slice, in one call: `pr-body`'s page (a planned slice: the slice as written, with its criteria in words), then the files the branch changed (`--stat`); `--diff` adds the whole diff and `proc --for review-slice`, for a reviewer — less `checks.generated`, named on one line under it, as in the ranges `step --ranges` prints. Without `--diff`, a `!` first when this checkout's session carries more context than `slices.fresh_context` (150k; 0 turns it off) — the open or the close starts in a fresh session; `step --commit` says the same after a step's commit, for the next step, and with `slices.stop_after_plan` so does `publish open --build`, for the build; `merge-ready` says the same before its ask. `--as <skill>` ends the brief with what that skill reads before it starts: `proc --for <skill>`; for `slice-plan` and `slice-open` the parent and its feature, whole but for generated blocks, and `related`; for `slice-plan`, `slice-open` and `slice-build` the convention pages and patterns whose `applies_to` matches the slice's files, and those that name none (`--guides` prints that list alone, once the steps name their files); for `slice-close` whether the tree is committed and how far the main branch moved (after a fetch); for `slice-build` and `slice-open` the rules that failed the checks most. Over `brief.max_chars` (0, off) it leaves parts out, as few as fit and each named with its command: similar items under `brief.related_min`, the build's procedure while planning, the feature's prose, the guides past the first; when those are not enough, the procedure, for a call of its own. A line of the slice or its parent that waits (*until*, *once*) for an item already built is listed under *Already built*; `check` warns on it too. A slice at `rigor: 0` gets a `## Rigor` section: light or not, and what that leaves out (§25). |
| `pr-body <slice> [--base]` | *For the reviewer* (covered ACs in words, ACs changed, falsify gaps, manual checks due), then the work order and close summary; over 60,000 bytes the falsify table folds — *For the reviewer* counts the rows the base branch misses too and names up to 50 others not caught, the table stays in its sidecar or the slice file |
| `merge-check <slice> [--base]` | ready to merge? closed, an owner, PR number, every control the diff adds falsified, survivors resolved, ACs changed with code approved, covered ACs proven (else a QA follow-up), `check` clean; a warning when a slice that is not light has no design review, or a Blocker went unasked A light slice's missing design review is `ok`; one that outgrew light without one is a warning (§25). Test times are not its to say: `/spry:test-all` names them. |
| `gate [--force] [--fast] [--full] [--failed]` | §15 |
| `heavy [--as <name>] [--no-lock] -- <command>` | any command in the gate's line, timed in the step log, ending with its own exit code (§15) |
| `step <slice> [--commit] [--ranges [--head]] [--squash] [--base]` | steps (§15): the next step and its plan, from the branch's commits; `--commit` runs `gate --fast` — and, with `slices.steps.tests`, the test files the step added or changed — and commits it (unless files changed under the checks) with its `Step:` trailer, first running every `fix` in `checks.fast` on the step's files; `--ranges` each step's diff and the whole one, for the review; `--squash` folds `fixup!` commits into their steps `--ranges` prints one `light` line for a light slice (§25), and one *one reviewer reads the whole diff* line, then each step's commit, for a slice of up to `slices.steps.one_reviewer` steps. |
| `changed --base <ref>` | for CI: `code=true` when anything outside `checks.docs` changed |
| `review-check <payload> --diff [--own]` | would GitHub take this review? every anchor on lines the diff shows, suggestions closed, not overlapping and not a no-op, and only `COMMENT` on your own PR |
| `merge-message <slice>` | the squash commit: subject, summary, `Slice:` / `Parent:` / `Covers:` trailers |
| `publish <slice> open\|review\|ready [--owner] [--build]` | a slice's pull request, filed: `open` — `state: open`, branch, `planned_by`, and `owner` only with `--build` or `--owner` (§27), refused when `check` refuses; the work order committed first, pushed, a draft PR opened and linked; `review` — close notes committed, pushed with `--force-with-lease`, body refreshed; `ready` — closed today, the gate, the commit with `Slice:`, pushed, body refreshed, PR marked ready. Commits only `spry/`; refuses uncommitted code |
| `merge-ready [<pr>\|<slice>] [--wait [min]]` | with `--wait`, pending checks are waited for on this machine (default 30 min), not polled by the agent. `merging.md` steps 1–5 in one report: checks (under `ci.mode` light or off the gate on the PR's head is the proof, or a green `spry/gate` status on it; under full, a run that started no step never ran, and the gate stands in), `merge-check`, the PR body refreshed when stale, approval with a team, the base not moved under the PR's files, `check --base`; then the ask and the `merge-finish` command |
| `merge-finish [<pr>\|<slice>] [--ci-local] [--unasked]` | on the yes, steps 7–8: CI and `merge-check` again, the squash with `merge-message` at the PR's head, this tree to the main branch, CI there when the main branch moved under the PR, the progress tables under `ci.mode: off` or `ci.index: merge`, `issues --sync`, what is unblocked; `--unasked`, when `merge-ready` said `merge.ask full` covers it: coverage checked again, refused when lost, `Merged-by: merge.ask full` in the commit, and any `!` after it kept for the daily list (§14) |
| `vendor` | copy `process/` and the tool into a project (plugin's copy only); `--diff` lists what differs, a patched tool as "release + n local patches"; `--update` takes the process files, keeping overlays (§3); one whose section changed only by a command's listed name is carried over |
| `rename [--dry-run]` | a project's documents, workflows and overlays moved to the names `--help` lists; the plan, the knowledge and code are left |
| `overlay [new <file> <section> [--after] \| apply \| rebase <file> <section> \| capture [<file>…] [--section] [--dry-run]]` | the project's overlays on spry's process files (§3): list them and what needs a person; start one; build the files; record a reread; turn edits made in place into overlays |
| `patch list \| save <name> [--why] [--upstream] \| apply [--continue \| --drop \| --abort]` | the project's own patches to the tool (above): list them; save an edit as one, or the last one again; apply them to the plugin's tool, run with the plugin's copy by `/spry:update` |
| `scrub <file>` | private words (product, people, glossary terms, emails, URLs) left in text about to leave the project |
| `proc <file> [<section>…] [--list]` | a process file's opening and only the `##` sections named, matched by their first words — what a skill reads instead of the whole file; `--list` the headings and their sizes. `proc --for <skill>` prints all a skill reads before it starts — its sections, then `chat.md`, `writing.md` and `conflicts.md` where it reads them, and *Steps* in a steps project — from one table in the tool (`PROC_FOR`: `slice-open`, `slice-plan`, `slice-build`, `slice-close`, `merge`, and a reviewer's `review-slice`, `review-plan`, `review-other`) |
| `find <query>` | full-text search, best sections first (§11) |
| `falsify suggest <slice>` · `falsify run <plan>` · `falsify estimate --tests …` | §16 |
| `tidy-signals [scope…] [--since]` · `tidy-split <slice>` · `tidy-merge <slice> [--also …]` | §28 |
| `tests --slowest`, `--hold`, `--record … [--log …]` | §15; `--hold` lists the test files over `tests.file_seconds` and the packages over `tests.load_ratio` in `spry/baseline.json`; `--record` is `/spry:test-all`'s times, `--log` each part's output, read for its loading; it prints the run's findings on test growth as `!` |
| `install` | §3 |
| `codeowners` | §14 |
| `draw` | seeded, replayable choices for `/spry-qa:explore` |
| `pace [<slice>] [--since] [--last] [--compare] [--summary]` | where slices' time went (§17): the page in `.spry/view/pace.md`, or one slice in detail; `--summary` prints the part a reader judges from — limits loosened, flags counted, the size table, light slices against the rest (§25), before and after |
| `agent-hook <name>` | one Claude Code hook call, its payload on stdin (§18); run by `hooks/hooks.json`, not by hand |
| `worktree list \| new [name] \| claim <name\|index> \| release [name] [--force] \| home [name] \| prune [--kept]` | the worktrees sessions build in (§24) |
| `memory-check [--dir] [--offline] [--json]` | Claude Code's memory for this checkout: the index against its files and its budget, front-matter, dates passed on what is still to do, and the items, pull requests and issues (`gh`), commits and paths each memory names; text the repository holds, overlaps |

## 20. Skills (`spry` plugin)

| Skill | Audience | Does |
|---|---|---|
| `init` | 3 | Interview: product context, team, IDs, stack, security, performance → config, roadmap of milestones, knowledge files, CI, `AGENTS.md` |
| `new` | 3 | A new app from an idea in one interview (`process/quick.md`): set up as `init` does, asking only the stack; one milestone `v1`, its features, stories with `blocked_by`, `areas` and `critical`, and a convention page for each module boundary; one conflict check, one review by one agent and one approval over the whole spec, which takes every story `ready`; what `init` would have asked listed after with its defaults; then how to build it |
| `build` | 3 | Asks how a shaped app is built and what the build may do, starts `spry.py build`, and holds the checkpoint: try it, the choices taken, the questions, the merge (`process/quick.md` *Build*) |
| `plan <level>` | 2–3 | Interview to define one milestone, epic, feature (its numbered rules) or story (its acceptance criteria), never the level below; conflict check |
| `slice` | 8 | Split a ready story / task / bug into `planned` slices: one slice is reviewable in one sitting and demos one visible change |
| `slice-open` | 8 | `slice-plan` then `slice-build` in one session — the design review included — then stops for a fresh `slice-close` |
| `slice-plan` | 8 | Work order (opening with a brief summary of what will be done), conflict check, a review of the work order by a new agent and its accepted fixes, branch, draft PR with the work order as its body; then stops before any code — asking first only for something hard to undo |
| `slice-build` | 8 | Builds a published work order on its branch, on whichever model the person chose; stops to ask when the plan is wrong or short; commits, nothing pushed, then stops for a fresh `slice-close` |
| `slice-close` | 8 | Rebase, then the close summary from the diff, AC proof, done list; review and its fixes on the draft PR; then falsify and the gate, once; PR body refreshed with both parts |
| `review` | 8 | Fresh eyes — a new agent, never the author's session — on a slice PR (against its work order), a plan PR or item (against its parent, the code and the glossary), or any other PR; verified findings as blocker / should / nit, posted only on a yes as one inline comment per Blocker or Should with a suggested change for wording, the Nits in one collapsed list in the body; one reviewer for a slice of up to three steps; one fix wave, then one re-review of the fixes; `COMMENT` only on your own PR; on your own PR one answer can be *post, fix, then merge*, done by this session, never the reviewing agent (`process/reviewing.md`) |
| `merge` | 8 | `merge-ready`, the ask — its `!` lines and the choices the work order took alone — then `merge-finish` — checks green and, under `ci.mode` light or off, the gate on the PR's head — or, when CI never started, the gate on the PR's head, accepted at the ask and named in a `CI:` trailer —, `merge-check`, PR body current, approval, base not moved → squash with trailers → waits for CI on main if main moved under the PR → progress tables written when CI left them stale → what is unblocked |
| `bug` / `task` | 4 / 7 | Record one, attached to its parent |
| `status` | reader's | Roll-up explained at the asker's tone; `status work <person>`: what one person built between two dates — each story, task and bug with 2–3 lines on their part from the close summaries, its slices by ID and title, what they build now. Report only |
| `tone` | — | Personal audience override |
| `record` | 6–7 | A decision, convention, pattern, test map or external behaviour, into the right index |
| `pace` | 7 | Where slices' time went (§17): a fresh agent reads the page and proposes a process change, config change, bug or nothing per finding, each with its evidence. Report only |
| `test-all` | 8 | The whole suite on purpose, the local services managed; failures, slow and flaky tests named. Report only |
| `test-review` | 8 | Tests that can be fewer with nothing they notice lost — subsumed, one table, one start, one test for several criteria, proved below (§28) — per package or feature; the chosen groups become a task whose close proves it with `tidy-merge` (§28). Report only |
| `tidy` | 8 | Code and tests that can be cleaner with no behaviour changed, since the last run or in one area: signals from the tool, judged by the agent, ranked by payoff; the chosen ones become `tidy:` tasks, each provable in one session, one side moving at a time (§28). Report only |
| `compact` | 7 | A file back under budget, or under `budget_warn` before a slice needs the room (§11), by moving sections to their owners; a pointer left, no fact lost |
| `memory-check` | 7 | Claude Code's memory checked against the repository, the plan and GitHub: keep, update or delete per memory with its evidence; obvious changes offered together, each tricky one asked alone; changes nothing until approved, commits nothing |
| `worktree` | 8 | Move the session into a worktree of its own: claim one by name or index, or make one set up by the project's script; never one another session claimed (§24) |
| `process-change` | 7 | Change the process in every file it touches |
| `update` | 7 | Offer a project what spry gained since it was set up; port only what is chosen |
| `remove` | 7 | List what spry put in a project, then take it out on a branch of its own; the record and what the project changed stay (§29) |
| `try` | 6 | Spry around one change at a time in a project that has not adopted it: one page, four checks, a report card, all in a folder git ignores (§30) |
| `contribute` | 7 | Offer spry what a project built; files an issue, never a PR |
| `adopt` | 5 | Put spry around an existing codebase: survey, seed knowledge from what exists, plan from the next work — built with `init` |
| `spry-qa:test-scenarios`, `spry-qa:explore`, `spry-audit:audit` | 4 · 8 · 8 | The add-ons' (§3): scenarios in a story's `checks.md` from its ACs; a seeded, replayable walk over an isolated instance, its oracles the area's ACs; a security or pre-launch audit whose findings a new agent tries to refute and a ledger keeps. Report only |

**Who starts a skill.** Nineteen of spry's own carry `disable-model-invocation`, so only a person
starts them and their descriptions stay out of every session: `init`, `new`, `build`, `try`, `adopt`, `update`,
`remove` and `contribute`, which set up, change the whole project or send something out; the reports and settings
a person wants when they want them — `pace`, `tidy`, `test-review`, `memory-check` and `tone`, and
every add-on's skill; and the six a process file once started by name, which a procedure now reads
with `proc --for` (§26). The others the model may start too: a person names them in words, answers
an ask with `1a`, or a subagent runs a slice; `test-all` stays with them because a project's
catch-up mode starts it before merging shared code. Counted 2026-12-10 in both projects'
transcripts, those were about 340 wanted starts of the slice and planning skills, against about 50
not asked for.

Every review — at close, of a work order, of a plan item — is done by the plugin's `spry:reviewer`
agent (`agents/reviewer.md`): its tools are Bash, Read, Grep and Glob, so it cannot edit, and
its prompt holds the one call that gives it its checks and its target.

The slice skills hold only `next --as` (§26), `merge` the call that prints its reading (`proc --for`,
§19); each the argument rule and where to stop. The rules are in the process file alone.

`plan <level>` has one procedure (`process/planning.md`) for a milestone, epic, feature or story; the
level picks the template. Every plan item, with `bug` and `task`, finishes with a
review by a new agent before it goes `ready` (a bug with replayable evidence skips it). Each of them, `bug` and `task` take a GitHub issue, `#42`, to plan
from (§14).

## 21. From writ

What spry kept, changed and dropped of writ: `docs/decisions/v2.md` (§21). Projects adopted from writ keep `spry/history/writ.md` and `spry/history/writ/`, which `check` skips
and `find` lists last. A project still on writ is adopted like any other codebase.

## 22. Settled

Why each settled choice was made, and what was weighed against it: `docs/decisions/settled.md` (before v2)
and `docs/decisions/v2.md` (v2: alternatives rejected and the pilot figures behind a rule).

## 23. Built

What each release changed: `plugins/spry/CHANGELOG.md` and its frozen `changelog/0.x.md`; with the
options rejected along the way, `docs/decisions/built.md`.

## 24. Worktrees


Purpose: several agent sessions side by side, each in a worktree of its own — isolated as the
project needs, never two in one, back on a known branch between slices — and one screen that says
what each is doing, without a token spent on telling it.

- **Config — `worktrees`:** `dir` (`.claude/worktrees`, under the main checkout), `home_branch`
  (`alt{index}`; `{name}` works too), `max` (4), `setup` (a project script; empty runs nothing),
  `share` (files copied in from the main checkout, as `.env.example`), `stale_after` (12 hours).
  Without the block, `worktree` says so and stops; nothing else changes.
- **A worktree** has a name, an index from 1 to `max` and a home branch. `worktree new [name]`
  runs `git worktree add -B <home> <dir>/<name> origin/<main>` (the local branch without a
  remote), copies `share`, and runs `setup` there with `SPRY_WORKTREE` and `SPRY_WORKTREE_NAME`.
  spry knows nothing of what the script isolates — a database, ports, an `.env`. A failed set-up
  is said; the worktree stays for the person to fix. A worktree made by hand is taken as it is: the
  first claim records it, with the index its name ends in when that one is free.
- **Claims** — `.spry/worktrees/<name>.json` in the main checkout, found from every worktree
  through `git rev-parse --git-common-dir` — hold the session id, the process and the time, written
  under a file lock so two sessions cannot both win. The process is `CLAUDE_PID` when Claude Code
  runs the command, else the agent found among the command's ancestors, else its shell;
  `SPRY_SESSION_PID` overrides. The session is `CLAUDE_CODE_SESSION_ID`, else the one the
  session-start hook noted for that process. **Stale** when the process is gone or no command
  renewed it for `stale_after` hours; a stale claim is taken and said. The
  `session_end` hook drops the session's claims, except on `/clear`, which goes on in the same
  process: the session-start hook moves the claim to the new session id. The main
  checkout is never claimed.
- **Home:** `worktree home` checks the worktree's home branch out at the main branch's head, after
  a fetch, refusing uncommitted changes. `/spry:merge` runs it after the squash, because the main
  checkout holds the main branch and a worktree cannot check it out.
- **Falsify slots** run `worktrees.setup` with `SPRY_FALSIFY_SLOT` set as well, in place of
  `falsify.setup` (§16): one script isolates a worktree and a slot the same way. `worktree prune`
  removes slot trees no run holds — those of interrupted runs, and kept ones whose checkout is
  gone; `--kept` also the warm ones — and the records of worktrees deleted by hand.
- **Renewed by work:** `step --commit`, `gate`, `falsify run`, `review-check`, `merge-check`, the PR
  commands and `worktree home` renew the claim of the worktree they run in. Nothing is logged.
- **`worktree list`:** per worktree — name, index, branch, claim; the story, task or bug the slice
  sits under, the slice and its step (`step 2 of 4 · <title>`, from the work order and the branch's
  `Step:` trailers); and, from the newest Claude Code session log of the worktree, what the session
  is doing — working, running a command, waiting on a subagent, waiting on you, asked you a
  question — and its context. Then who holds the heavy-check lock (`checks.lock`). Reads only. A
  permission prompt reads as a long-running command; the log does not say otherwise.


## 25. Rigor — how much reading a slice gets

`rigor` is 1, spry as this document describes it, or 0, *light*; `check` refuses any other value.
Levels 2–5 were drafted and not built (`docs/decisions/rigor-ladder.md`).

- **It belongs to the item, not to a person.** Tone (§7) is personal because it only changes how
  things read; rigor changes what is produced, so it is recorded in the plan. `"rigor"` at the top
  of `spry.config.json` is the project's default (1 without it); `rigor:` in an item's front-matter
  sets it for the item and everything under it, the nearest value winning. A bug takes its level
  from the feature or story it breaks, and can set its own.

### Level 0 — light

Light leaves readings out. The review of two projects (2026-11-25, 195 slices) showed why: a slice
under 300 changed lines cost 1.0–1.1M input-token equivalents per 100 lines, three times what a
slice of 1,300–2,500 lines cost, because the readings cost the same whatever the size. On those
small slices the design review left 0.05 Blockers a slice, and the review at close 0.05.

- **What level 0 leaves out:** the design review, under `slice-plan` too; and the reviewer for
  each step and for the seams — one reviewer reads the whole diff. Nothing else: *When to stop
  and ask*, the criteria and their tests, falsify, the gate and the person's merge all hold.
- **A person asks for it, the tool decides whether a slice fits.** `rigor: 0` on an item, or
  `"rigor": 0` in the config, with the nearest value winning as for every level. A slice at
  level 0 is light only while it changes at most `slices.light.max_lines` lines of code (300 —
  the size the numbers above are for) and no file under `slices.light.never` (migrations and SQL
  by default), named in its plan or changed on its branch — and, whatever the globs, the branch's
  diff adds no dependency to a manifest a stack reads, drops no column, changes no contract file
  (`.proto`, OpenAPI, GraphQL) and removes or changes no public declaration. The agent is never asked to judge
  "small" or "easy to undo": light leaves a reading out, so its limits are measured. Under
  `merge.ask: full`, a light slice whose close review left nothing for a person also merges without
  the ask (§14).
- **Where it shows:** `brief SL-n --as <skill>` has a `## Rigor` section for a level 0 slice and
  none otherwise, so a project that never asks pays nothing; `step SL-n --ranges` prints one
  `light` line in place of the steps and the seams; `merge-check` says `design review: not asked
  — light`.
- **Outgrown:** past either limit the close reviews in full, the reviewer of the whole diff (the
  seams reviewer above `slices.steps.one_reviewer` steps) also runs the design checks, and `merge-check` warns that nobody read the design before the code. The
  reading that was skipped cannot be had back, which is why the limit is small.
- **Not written into the slice.** Level 0 is recomputed from the limits, and `pace` reads a slice
  as light when it is at level 0 and within `max_lines` — every line for a slice before the project took the release whose caps
  count code alone (read from its config's history), code without tests since, so *By level* shows the two sides as two tables.
- **`pace`: *By level*** sets the light slices against the level 1 slices no bigger than the
  largest of them: slices, spend, spend per 100 lines, review agents, the close review's Blockers
  and Shoulds, and bugs filed later. Absent until a slice is light. This table decides whether
  light stays.

## 26. Next — one command conducts

> Every slice skill follows it; any agent that can run a command and read its output can too.

Purpose: a slice's procedure names a dozen commands — `claim`, `brief`, `step`, `publish`, `take`,
`link` — each a request, and each a chance to run one out of turn. `spry.py next [SL-n]` prints the
slice's next action and what to read for it. Run again after the action, it checks the action was
done, logs it, and does the bookkeeping that follows, until the next thing is the agent's.

- **Where the slice is, read from it** — its file, its branch and git, never what a session said:
  not claimed here → the claim; the work order missing a part `check` or the build needs (`Summary`,
  steps, `Demo`, `Choices taken`) → write it; no `### Design review`, unless light → the design
  review; then the summary shown, and the work order published. Open: each step, committed by
  `next` once the tree holds its code (the `step --commit` path). Every step committed: the close
  taken, a rebase when the main branch moved, the close notes published, the review (`### Review`),
  falsify (`merge-check`'s falsify lines), the fixups folded, the gate green on the head, the PR
  made ready. Closed: the merge, which stays `/spry:merge`'s.
- **Two steps nothing records** — the summary shown to the person (*Plan* 5) and the close notes
  written (*Close* 2–4): `.spry/next/SL-n.json` keeps what `next` printed last, and running it again
  is the agent saying it is done. `--as` starts a session and clears it, so nothing is published
  before this session's person has seen the plan.
- **`--as <skill>`** prints the brief and the skill's procedure (`brief --as`), then the first
  action, and the session stops where its phase does: `slice-plan` once the work order is
  published, `slice-build` and `slice-open` once every step is committed. A phase never does
  another's work: a build never plans, a close never builds.
- **`--claim`** claims the slice named, or the first ready one by `order:`, then the plan order, and
  says why in one line ("its story S-4 is 1st in `order:`; nothing blocks it"). One claimed by
  another session between the backlog and the claim is passed over, saying so. The tie-break is the
  tool's, not the agent's; a slice that *needs a builder* is named first.
- **Each action is logged** in pace's step log: `next`, the action, and the seconds from when it was
  printed to when it was found done — what each step costs, not only the commands.
- **The commands it merges stay,** for a person and for the procedure's text.
- **The skills a process file started by name are a person's:** `review`, `record`, `compact`,
  `task`, `process-change` and `worktree`. A procedure that needs one reads it with `proc --for
  <skill>`; the close's review is an action of `next`.
- **Across sessions, only `build`** (below), and only for a project that chose it. `SPRY_RUN=1` marks a session with
  nobody at the keyboard: the merge hook and `merge-finish` refuse under it. The `run` keys warn until removed.

### Build — a shaped app, story after story

`/spry:new` ends with a whole spec approved, and the person says how it is built: feature by feature, unattended, or by
hand. The first two write a `quick` object in the config, and `spry.py build` builds.

- **The driver holds no rule about a slice.** It picks the next item (`order:`, then the plan's, a feature at a time),
  makes its one slice, starts a `claude -p` session for each slice skill, and reads from the plan and git, never from what
  a session said, whether it got further. Twice at the same `next` action → the item is set aside. A usage limit is waited out.
- **What it may do is asked before it starts,** on one page with every answer filled in (`quick.allow`, `quick.merge`,
  `quick.permissions`), and told to every session. Nobody can be asked later, and a rule spry chose for them, "safe" by the
  paths a change touches, would stop a new app at its first package. The driver keeps the page as it was at the start, and reads from the diff,
  before a story merges, the packages added, the columns dropped and any change to the page itself, which would be a session
  allowing itself more. The rest is the session's word, behind its permission mode.
- **A question sets its item aside, never the build:** `### Waiting on you` in the slice, its branch kept, what waits on it
  waiting too. The answers come together at the checkpoint; each is written into the slice once, so it never answers a later one.
- **One branch from one merge into the main branch to the next.** `quick/<n>` is cut from the main branch and each story is
  squashed into it by the driver, never by a session: gate green, `merge-check` clean, no finding open. `main_branch()` answers
  `quick/<n>` on it and on any slice whose `base:` names it, so the steps, the gate and the merge measure from there;
  `trunk()` is the main branch itself. Slices are made on it a feature at a time, so one set aside keeps its ID.
- **The main branch gets only what the person agreed to:** at the checkpoint, on their yes; or, unattended and only where they
  chose it before the start, each feature the driver finds with every test green on that commit, nothing waiting, and nothing
  beyond the page since the last merge. The pull request is rebased, so each story stays one commit. One feature held back
  holds the ones built on it. A push by force first makes sure the remote has no commit this folder lacks.
- **Every test runs at each feature's end,** both ways: red gets one session to fix it, and red again stops the build.
- **A `critical` criterion needs a test** at `merge-check` where `quick` is set, or `merge.critical_tests`. The others may be tried by the person at the
  checkpoint, as `pass` rows in `checks.md`; an item built but not yet proven does not hold up the ones after it.
- **The plan is the state.** `.spry/build.json` keeps only what it cannot say: the process, the sessions and their cost, what was
  set aside, the answers, what it is on and what happened. Losing it loses no work.
- **Watching it reads that file alone,** never the plan, whose branch changes under the reader: the status line, `build --watch`, the
  chat (`quick.updates`) and the desktop (`quick.notify`). Time left is a range from how long this app's own items took, and unsaid
  below three of a kind. The chat waits with `--next`, which ends at one event: a turn is spent when something happened, never on a timer.

- **Graduating ends it.** `build --graduate` refuses while a story is unbuilt, set aside or unmerged. Then one page shows the settings the
  build ran with, and on the person's yes `quick` leaves the config and `merge.critical_tests` keeps the check it carried. The rest
  stays as it was: a build already runs on the settings a project worked by hand does well with.

Rejected alternatives: `docs/decisions/v2.md` (§26).


## 27. Stages — where an in-progress slice is, and who holds it


Purpose: a lead plans slices, developers build them, and someone else may close them. Today the
backlog cannot show that. `publish SL-n open` sets `owner` to whoever planned, so a lead who plans
ten slices owns ten slices, and *In progress* says "leave these to their owner". The handover, a
planned slice that waits for a builder, is the one state nobody can see.

- **Each *In progress* row has a *Stage*,** worked out and never typed in. It comes from the slice
  file **as it stands at the tip of its branch** (`git show <branch>:<path>`). On the main branch, a
  claimed slice still reads `planned`, and CI fetches each branch at `--depth=1`, so the tip is all
  there is. No commit history is read, so every clone gives the same page:
  | Stage | The file at the branch tip |
  |---|---|
  | *planning* | no `## Work order`, or still `planned` |
  | *needs a builder* | a work order, `open`, no `owner` |
  | *building* | `owner` set, no `## Close summary` |
  | *closing* | a `## Close summary`, still `open` |
  | *ready to merge* | `closed` |
- **The *Owner* column names whoever holds the current stage.** That is `planned_by` while
  planning, `owner` while building, and `closed_by` (or else `owner`) while closing. A slice that
  *needs a builder* shows its planner, marked as the planner.
- **`owner` is the builder, and is set by building it, not by planning it.**
  `publish SL-n open` sets `planned_by` (the person git says is at the clone) and sets `owner`
  only with `--owner`, which `slice-open` always passes because it builds in the same session. A
  lead who names the builder at plan time passes `--owner Ravi`, and from then the row reads
  *building · Ravi*. An assignment means hands off.
- **`spry.py slice take SL-n [--for build|close]`** sets `owner` (build) or `closed_by` (close, and only
  when that is not the owner), commits `docs(slice): SL-n taken by <name>` and **pushes**. The push
  is the claim: the page reads the branch on the remote, and two developers must not both pick up
  one slice. `slice-build` runs it once on the branch, and `slice-close` before its rebase; each
  does nothing when the stage is already yours. With `mint: main`, `claim` writes `planned_by`,
  not `owner`, in its claim commit on the slice's branch (§5). **Nobody runs it by hand:** the handover is the next person
  running the next skill. It costs one pushed commit per handover and nothing when the same person
  does every stage. Whose stage it is comes from git's `user.name` or the start of `user.email`;
  when neither names a member, `take` refuses and the skill asks who, then passes `--owner <name>`
  as `claim` and `publish` take it (from issue #76: a member named by first name, a full
  name in git, and `slice-build` stopped at its first step).
- **Taking over a stage someone else holds is the person's call.** `take` refuses when the stage
  already has a holder who is not you: the build's is its `owner`, and the close's is a `closed_by`
  already written. Closing a build someone else finished is the handover, not a takeover. The skill then stops and asks ("SL-4 is being built by Ravi —
  take it over?"), and runs `take --force` only on a yes. The commit says
  `docs(slice): SL-n taken over from <holder> by <name>`.
- **Picking up a slice that's already planned comes before starting a new one.** *In progress* lists
  *needs a builder* rows first, and its text says so: "pick up those that need a builder; leave the
  rest to whoever holds them." `slice-build` with no ID and no slice on the current branch offers
  the first *needs a builder* row. `next --claim` names that row before it claims the first ready
  one, because a slice already planned costs nothing to plan again.
- **`status work`** counts slices planned (`planned_by`) and closed by someone other than the
  builder (`closed_by`) on their own lines. *Built* is still counted by `owner`, so earlier reports
  read the same.
- **Step progress (*building · 2 of 4*) stays off the page.** It needs the branch's commits, so it is
  shown where they exist: `worktree list`, `brief`, `step` and `next`.
- **The page is as fresh as the main branch's last index** — CI's daily run under `ci.index: daily`, or
  `/spry:merge`'s after each merge under `ci.mode: off` or `ci.index: merge` (§13). On any branch, `backlog` and `serve` show it live after a `git fetch`.
- **Older slices:** an `open` slice with an `owner` and no `planned_by` reads *building*, as it
  does today. `check` accepts `planned_by` and `closed_by` only on slices, and only as `team.members`
  names when the project has a team.

Rejected alternatives: `docs/decisions/v2.md` (§27).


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

## 29. Remove — leaving is one command

A project tries spry more easily when it can leave. `/spry:remove` runs the plugin's copy of the tool, since the project's own goes.

- **It lists before it asks,** in five parts: spry's files as spry wrote them, and the config, `README.md` and baseline, which hold the
  project's words, all of which go; the ones the project changed, each with what it is; the record; and the lines anywhere else in the
  repository that run or read a file about to go.
- **Beyond those three, only what is proven unchanged goes.** A process file against `.vendored.json`, the tool against the config's two hashes, CI and the
  issue forms against their templates, `CODEOWNERS` against `team.review`. Everything else is the project's until the person names it.
- **The record stays where it is:** `spry/plan/`, `spry/knowledge/`, `spry/history/`, and the criteria IDs in test names. Products read
  those pages from their own tests, so moving them would break the product.
- **On a branch, staged and not committed.** `remove-spry` is cut from the main branch in a clean repository. A failure puts back
  the files it deleted, never the whole tree. The agent mends what broke and proves it with the project's own checks before one commit; the merge is the person's.
- **What no file holds is said:** a check GitHub requires that spry made would block every later pull request, other clones keep their
  hooks, and the labels and the plugin stay.

Rejected alternatives: `docs/decisions/v2.md` (§29).

## 30. Trial — spry before a project adopts it

`/spry:try` is for one person with a project written the usual way, whose team has agreed to nothing (`process/trial.md`).

- **One folder.** Everything spry writes for itself is in `.spry-trial/`, whose own `.gitignore` is `*`. No tracked file changes but the
  ones the person asked for: no plan, ID, hook, CI, vendored tool or line in `AGENTS.md`. The tool and the rules run from the plugin.
- **Four checks, all on at the start:** a plan first, the project's own style, a test, a review by `spry:reviewer`. With all of them off a
  trial is plain Claude, and the hook says nothing. Each turns off by itself.
- **A worktree shares the main checkout's trial,** and its review reads the worktree's own diff. The review names whatever the diff leaves out.
- **The session hook says one line:** that this is a trial, which checks are on, and where the rules are. Nothing else reaches a session, and a
  session that changes no code reads no more. In a project with neither a trial nor spry the hooks print nothing.
- **The report card counts only what the log holds:** changes, tests, findings, fixes, minutes. It gives no cost against plain Claude
  until one is measured.
- **It ends either way:** `/spry:remove` deletes the folder; `/spry:adopt` moves its conventions and starts from its answers.

Rejected alternatives: `docs/decisions/v2.md` (§30).
