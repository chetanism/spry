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
  a small project may drop Epic, and a new milestone then speaks of features.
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
  it absorbs, and anything but tasks and bugs. A task that is a draft, dropped or under something dropped absorbs nothing.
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
- **Room is made before it is needed**. A file reaches its budget mid-slice,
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
  item, inside one bugs, tasks, then stories, in tree order; slices by ID. An item a task absorbs is listed under the task, or on its own while a draft stands above the task. Every row has a *Part of* column: everything above it, top level
  first, so it works for any `levels`. In-progress and ready rows have *Unblocks* — what waits on
  the slice or on something it is part of; *Blocked by* names each blocker with where it stands on
  this page (in progress, ready to build, blocked, …) and its owner. `backlog --section ready`
  prints *Ready to build*, the ready slices alone. The `backlog` command adds *Start with* (§15), which the saved page and `serve` leave out. `slice-open` with no ID takes the first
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
  tree as it is shown (the same makers `index` uses); a sidebar holds the plan tree with done/total, a dropped item green and struck through (settled);
  boxes over the tree show done items (on) and dropped ones (off), kept by the browser — never hiding the
  path to the page open, nor a done item with unfinished work under it;
  the backlog has a box per top-level item and per type, and an owner list, in a GET form: the rows not picked go, a blocker
  among them still named; a planned slice nobody owns counts under its parent's owner;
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

The rule: **a slow check runs only when its answer could have changed**, and the cheapest checks run first.
Edge cases and the figures behind each rule: `docs/decisions/design-detail.md` §15.

- **The whole suite is a person's to run** (`/spry:test-all`), or CI's under `ci.mode: full`. The agent never runs it as a routine
  step. A slice uses an **affected-only** command, which each stack profile writes at setup.
- **`gate`** runs `spry check` → `checks.fast` (format, lint, types) → affected tests → `tests.always` (checks that read the whole
  tree). Once per slice, at close. It never changes a file: it is the record that the code as committed passes.
  - **A red check** lets the other quick ones finish and keeps the tests from running (`gate.keep_going`: `fast`; `all` runs the
    tests too; `off` stops at once). Checks usually done within `gate.quick` seconds go first; the slower ones wait for green.
  - **`checks.generate`** (`{files, run}`): when the branch changed one of `files`, the full gate runs `run`, and is red if `files` then
    differ from what is committed.
  - **`gate --fast`** runs `check` and `checks.fast` only and stamps nothing: for each change while building. It first runs each `fix` on
    the files changed since `HEAD`.
- **What passed does not run again on the same question.** Each step has a key: every file outside `checks.docs` as git would commit
  it, the same of the commit where the branch began, the command and its folder, and the documents listed as its `inputs`.
  - A green full gate is stamped with its keys, in this checkout and for every worktree; while no key changes, only `check` runs. A
    step green on its key at its last run here is not run again after a red gate either.
  - **Never kept:** a run that files changed under, a step's own and related tests, `checks.generate`. A step marked `reuse: false`
    (a scan) counts only inside a whole green; `reuse: "commit"` is for one that reads commits.
  - **Not in a key:** ignored files, the environment, services, the main branch's tip, commit messages. `--force` forgets the stamps
    and runs every step in the order listed.
  - A branch that changed only documents runs only the steps that read one; its green is stamped too, even when no step ran.
- **A machine's red is not the code's.** When the affected tests time out (`tests.retry_when`) and `tests.retry` is set, the gate runs
  them once more with no parallelism. With `tests.retry_files`, a red run that provably finished reruns only the test files it
  named. Either way the retry must run everything that failed, or the gate stays red and says what did not run.
- **A red gate says why.** The last line names the failing steps, the failing test files and the log (`.spry/gate/last.log`; the
  first red since a pass stays in `first.log`). On unchanged code the next gate shows that failure and does not run again, unless
  its output looks like the machine's fault (`tests.retry_when`, `tests.load_when`). **`gate --failed`** reruns just the files named; it stamps nothing.
- **A branch that changed only test files** runs those files through their falsify runners instead of the affected tests. It takes the
  long way when a changed file is a shared helper, or no runner takes one; `gate --full` always does.
- **The main branch first.** A full `gate` and `falsify run` fetch the main branch and rebase onto it when it changed a file the branch
  changes. Uncommitted changes are never stashed; a rebase that conflicts is undone and stops the run. `--no-pull`, and the gate on
  a PR's head, test the exact commit.
- **Heavy runs queue for a slot, in turn** (`checks.lock`, on by default), so sessions side by side do not fill the machine.
  - A slot is a file lock every worktree of the clone shares; `checks.lock_path` names one for several projects. `slots: "auto"`
    gives one for every 4 cores and 8 GiB, from 1 to 4.
  - A run usually `long` minutes (15) or more, or never timed, takes only the first slot, so a short run never waits behind a long
    one. `untimed: "short"` lets one started by hand and never timed take any.
  - Within a clone, the longest-waiting run that may take a slot gets it; between projects sharing a `lock_path`, whichever asks first. The wait is over before any command starts, and is logged apart. A long
    run is never paused for a short one.
  - `spry.py heavy -- <command>` puts any command in the same line. A stop reaches all it started; on Windows, only one from its console.
- **A run says how far it has got:** its step, *k of n*, the time left from the step log's medians, and its place in line. `spry.py
  runs` lists them; `spry.py hook statusline --install` shows them in Claude Code's status line, per person, under the folder, branch, model and context used.
- **Slow files and heavy loading are the whole suite's to name, never a PR's,** since a gate's times say load as often as growth.
  `/spry:test-all` names each test file over `tests.file_seconds` (off by default), and each package whose loading is over
  `tests.load_ratio` (2) times its testing and over `tests.load_seconds` (20). `tests --hold` keeps those already over in `spry/baseline.json`, named again only when worse.
- **CI** follows `ci.mode`:
  - **`light`**, the template's: one job a run, about a billed minute. `check` on a PR, read-only; issues on a push to the main branch, `index` daily.
    **The local gate on the PR's head is the proof** `merge-ready` asks for.
  - **`off`:** no workflow; `merge-finish` refreshes the tables and the issues.
  - **`full`,** and a config with no `ci` key: the gate's order in CI, tests only when code changed. A run that never started is
    stood in for by the gate, accepted at the ask.
  - An adopted project's workflow is merged into, never replaced.
- **`spry/gate`:** a full gate on a clean, pushed commit posts its result as that commit's status, so a closer on another machine does
  not run it again. It is a record, not a lock.

### Steps — one slice for a story, built in steps

Purpose: pay a slice's fixed costs (work order, PR, review, gate, merge) once per story, with one task at a time for the agent and each reviewer.

- **One kind of slice.** Every work order has `### Steps`, even for one; an older one without still reads as one step, committed by hand. A story is planned as steps, one visible change each, in build
  order; consecutive steps are packed into the fewest slices that fit `slices.steps.max` (5) and `slices.steps.max_lines` (800 lines
  of code; tests, documents and generated files are not counted). `slices.steps.step_lines` caps one step. Steps two people could
  build at once go into different slices.
- **Sized by a recorded, corrected estimate.** Each step names its files, a rough size, and the ripple of anything it removes. The sum is
  `estimate_lines`, set once. `brief <story>` prints how far the last 30 slices missed theirs, and the slicer packs by that. A slice
  built over the cap is a `!` at the merge, never refused.
- **Open it, or plan it first.** `status` and `backlog` say which, and why, on each planned slice nobody holds. Its plan came with its story: open.
  Else plan first a risky one, or one whose corrected estimate is over three quarters of its line cap; open the rest. Advice: nothing is stored or refused.
- **The work order holds what the diff cannot show.** Each `#### Step <k>` has a `Covers:` line and a bullet per file: the names and shapes it
  adds, an invariant, the code it builds on — not its implementation in English. A test file is a file of its step. A rule only one
  file could break is in its step; one the whole slice could, in `### Must not`. `check` refuses steps out of number, too many, or
  whose criteria do not match `covers`.
- **One commit per step, made by the tool.** `spry.py slice step SL-<n>` prints the next step, worked out from the commits on the branch,
  so a new session carries on where the last stopped. `--commit` runs every `fix`, then `gate --fast`, and commits with the trailer
  `Step: SL-<n>/<k>`. It refuses on a red gate, on no change, or when the step is committed.
  - Untracked files outside `spry/` that were there at the claim (`.spry/before.json`) are not the slice's: its commits and `publish` leave
    them out and name them, and `git add` takes one in. The checks still see them. A file made later is the slice's. In a checkout the
    claim did not switch, those last touched before it first came to the branch count as there.
  - `slices.steps.tests` runs the step's own test files first; `slices.steps.related` runs the runner's related tests on the code
    changed. `tests_at: "last"` does both once, at the last step. `tests_skip` lists tests left to the gate.
  - `merge-check` blocks unless every step has exactly one commit, in order, with no `fixup!` left. The `session` and `step_commit` hooks
    (§18) say so earlier.
- **Pushes happen only at close:** for the review, and at its end. The full gate and falsify run once, on the whole slice.
- **Review.** Up to `slices.steps.one_reviewer` steps (3), one fresh reviewer reads the whole diff. Above it, one per step and one for the
  **seams**, in parallel; `step --ranges` gives each its diff. Findings are verified and merged into one ask; Nits are listed apart. One
  fix wave, as `--fixup` of the step's commit, then one re-review of the fixes alone. `step --squash` folds them in before the gate.
  - **A reader who only breaks it** (`slices.break_review`: `never`, `risk` as a new project starts, `always`): given what was asked and the diff, never the work
    order, since one who holds the plan trusts it.
  - `slices.review_effort` starts every reviewer higher than the session that builds.
- **The merge stays a squash:** every commit on the main branch passed the full gate.
- **When not to:** parts that should ship separately, or files another open slice touches. The PR is larger and the branch lives longer.
- **A whole story as one slice, by a switch** (`slices.story.whole`, `whole.md`; on in a new project, §19 *Config*). Planning a story ends with its one slice, its steps written
  while the code is in view and read by the plan's reviewer. One session builds it; one closes it, with one reviewer whatever the number of steps, and one gate. It is split only when a part ships
  first, two build at once, or a cap is passed (`slices.story.max_lines`, `max_steps`). `test_all` runs the whole suite once before
  the merge, for a test the affected run cannot see.

### Design review — the work order read before any code

> On for every slice but a light one (§25), or with `slices.design_review: "risk"`, as a new project starts, for risky ones only: a file under
> `slices.risk`, a contract file or a `critical` criterion always counts; the rest is the planner's `risk:`. Silence is risky.

Purpose: find a wrong shape while changing it costs a line of the work order.

- **Who and when:** one new agent, never the session that wrote the work order, after the conflict check and before the summary is shown.
  It gets the slice, its parent, the feature, `AGENTS.md` and the indexes, and edits nothing.
- **What it checks:** each choice taken without asking, against *When to stop and ask*; values from outside; what each step needs from an
  earlier one; which test reaches each new guard; names that already exist in the code; tests against *Test kinds*.
- **What comes of it:** Blocker / Should / Nit, each resting on a line. A Blocker that stands is an ask before any code.
- **The record:** `### Design review`, a count line and a line per Blocker. `merge-check` warns when it is missing, and never blocks.
- **`### Choices taken`:** each choice made without asking because it is easy to undo. `merge-ready` lists them, so the person who owns
  the merge can veto any.

## 16. Falsify (kept, optimised)

Purpose: prove a slice's tests notice its safeguards — remove each, expect a failure. `falsify.enabled: false`, as a new project starts, turns it off: `suggest` and
`run` do nothing and `merge-check` asks for no controls; `--whole`, the proof of a branch that changes only tests, still works. Edge cases and figures: `docs/decisions/design-detail.md` §16.

- **The diff decides what is falsified, not the agent.** `/spry:slice-close` drafts the plan from it (`falsify suggest`); `merge-check` runs
  `suggest` again and blocks when a control has no row. The agent can add controls, never drop one.
- **A control is a line that refuses, stops or decides:** a guard, a `throw` or error return, an `assert`, a condition's clause, a comparison
  in a `WHERE`. An operator that only builds a value is not one (`falsify.controls: operators` takes those too).
- **Not drafted:** a guard the branch only moved; files under `falsify.exclude`; a line marked `// invariant`; a survivor already listed in
  `spry/baseline.json`. `suggest` counts what it left out.
- **Mutations:** a guard made never true, a boundary flipped, a `throw` or error return deleted. Never a negation, which breaks the normal
  path and so is always caught. Never one that cannot parse: it is drafted for a person to write.
- **`expect` names criteria** (`S-1/AC-2`), a bug, a task, or a test file. Only the test files that cite it and name the source file run, through `falsify.runners`; a
  control none names is `survived` with nothing run. One written by hand without `files` runs the other citing tests too.
- **Coverage** (`falsify.coverage`): the tests run once with it, and a guard none of them reached is `survived — no test reaches it`, with
  nothing run.
- **Results:** `caught` only when the runner's own report says a test failed. A run that broke first (no database, an import error) is
  `unreliable`. `survived` only when every group ran. A survivor needs a new test or a written reason, which a person accepts at
  the merge. Rows live in `SL-n.falsify.md`, matched by a hash of file and `find`.
- **It always restores** — on error, Ctrl-C and SIGTERM — and records what finished. It refuses files with uncommitted changes. Every
  write gets a new mtime, so no build cache runs the last mutation.
- **The baseline runs first,** once for the union of files; a red one marks its group `unreliable`.
- **Serial in this tree by default; in parallel, in worktrees of its own, with `falsify.parallel`** — back to serial when tracked files have
  uncommitted changes or a cited test is not committed. The worktrees are kept between runs (`falsify.keep_worktrees`) and reset at
  each, and this tree is then never written to.
  Dependencies and `falsify.share` are linked in; `worktrees.setup` readies each slot, which sees `SPRY_FALSIFY_SLOT`. The baseline runs in every slot, and one
  red where another is green is left out. A runner marked `"parallel": false` runs one at a time.
- **A warm runner, opt-in per runner** (`warm`): one test process kept per runner, folder and slot, instead of a fresh one a control.
  - spry speaks a protocol, not a runner's language: JSON lines on the driver's stdin, each answered by one `@@spry@@ {…}` line. `start` →
    a hello (`ops`, `instruments`, `breaker`) or a refusal; `run` → test states, never text (`failed`, `passed`, `ran`, `reported`, module,
    suite and unhandled errors, `matched` per changed file); `fresh` → the files a run never reloads; `quit`. Projects write drivers to
    it, so a change that breaks one raises `WARM_PROTOCOL`. It ships a driver for vitest 4 and later; any other is a project's own program.
  - A driver starts between controls, on files as committed. It must pass a baseline and a **self-check**: a broken file must break its
    test, and its return must mend it.
  - Every fall-back is a cold run, and none stops the run: a driver that refuses, dies or disagrees, a file only a fresh process
    reads, a group too small to pay.
  - `falsify warm-check` proves a runner; `run --compare` runs each control both ways and keeps the cold answer.
  - `falsify.experimental` turns on trials by name: `map` (run only the tests that ran a control's lines) and `fresh-by-run`.
- **A long run in pieces:** `falsify run --for 30m` stops at the time, records what it ran and lets go of the lock; the next skips what has a
  row. `falsify estimate --tests …` says what a change will cost before it exists.
- **A changed test may have lost what noticed a guard:** `suggest --whole` drafts the guards the changed tests reached, and `run --before <ref>`
  runs each survivor against the tests as they were. Caught there is a test the branch lost, and blocks; survived there too is an older
  gap. A test-only merge uses `tidy merge` instead (§28).

## 17. Pace — where a slice's time goes

Purpose: show where each slice's time and tokens went, so a person can judge what to change: the process, the config, the tests or spry.
Report only. Exact measures, fits and thresholds: `docs/decisions/design-detail.md` §17.

- **Two sources, no switch.** Nothing runs while working that would not run anyway.
  - **The step log,** `.spry/pace/steps.jsonl` in the main checkout: a line for each `gate`, `falsify run`, `check`, `merge-check`, `heavy`
    and `next` action, with its seconds, outcome, steps, wait for the lock, red rules, test files picked and loading. Writing one never
    fails the command.
  - **The agent's session log,** read after the slice where it is, never copied. The format is not a stable API: a record the tool cannot
    read is skipped, never guessed. An agent that writes none gets gate figures only.
  - No hook on every call: a process each time costs more than it tells.
- **Which slice, which phase:** a record's branch gives the slice. Skills and spry commands already in the log mark open, build, close,
  review, fixes and merge.
- **Every second of active time gets one category:** the agent; a tool by its kind; waiting on you, on you while busy elsewhere, on a
  background task, a subagent, another session or the check lock. A gap over `pace.away` (30 min) with no tool running and no subagent's report ending it is left out.
- **Tokens:** each request counted once, as **spend** in input-token equivalents (`pace.token_weights`) — not money. By phase, by subagent
  kind, with a slice's peak context and what its close began with. Calls that went alone and could have gone together are flagged.
- **Size:** time and spend are also given per 100 lines, and a slice is compared within its size bucket (`pace.buckets`). The
  **break-even** is the code lines where a slice's fixed cost equals what its lines cost.
- **What the reviews returned,** from the slice's own count lines: design review, review at close, falsify, and choices taken, each beside its
  cost. **Bugs filed later** are counted against the slice a bug's `introduced_by` names; unknown is `–`, never zero.
- **When it runs:** `merge-check` writes the slice's summary once it passes, `.spry/pace/slices/<SL-n>.json`, kept after the logs are gone. A
  failure is swallowed: pace never stands between a slice and its merge. `spry pace` runs it by hand.
- **Time estimates** are a hint for people only: a range from this project's own closed slices, shown in `serve` and `.spry/view/`. No
  process file, check or gate reads one. Under 30 measured slices: none.
- **The page,** `.spry/view/pace.md`: the headline, a row per slice, by phase, by size, red checks, tokens, gate steps, files a retry
  rescued, and flags.
  - **Before and after each change** it can date — a process change, a config commit, an update — as medians, and within one size. Fewer
    than 10 slices on a side is *too few slices to tell*. `--compare <point>` does it for any point.
  - **Flags** (`pace.flags`) describe and never judge: a gate red at close, tests run twice on the same code, a compaction, a wait above its
    share. One on more than a third of the slices is a rule not being read: the fix is in the tool, not its wording.
  - **Limits loosened or off** are listed beside what the slices did with them.
- **`/spry:pace` does the judging:** a fresh agent reads `spry pace --summary` and proposes one thing a finding, with its evidence. It changes
  nothing.
- **It stays on this machine.** `.spry/pace/` holds numbers, kinds and short command heads, never log text, and is never committed.
- **Not measured:** how long a background command ran (only the wait on it), and a person's time outside the sessions.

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
| `merge` | `gh pr merge` as a command of its own, also in `(…)`, `$(…)`, `{ … }`, an `if` or a `case`, after `!` or `NAME=value`, from the slice's branch; not behind another program (`env`, `bash -c`) or in a function's body on one line | runs `merge-check` against `origin/<main>` for the slice whose `pr` or branch it names; refuses the merge on a block. From another branch the tree holds another copy of the slice, so it says nothing |
| `step_commit` | `git commit`, landing on a branch whose slice has `### Steps` | refuses a commit of code that is not a `--fixup` or `--amend`, naming `spry.py slice step --commit`; a commit of what is staged is judged by what is staged, so documents alone go through. The branch is that of the checkout the commit lands in, after any `cd` or `git -C`; another repository's commit goes through, and one whose folder cannot be told is judged as made here |
| `long_checks` | a Bash or PowerShell call that runs — not one that only writes, prints or searches for the words — `spry.py gate` (not `--fast`), `falsify run`, `step --commit`, `next` with a step's code in the tree (it commits the step) or `merge-ready` (which runs the gate when CI did not run, and waits on CI with `--wait`); and `gate --fast` when it would wait for the check lock — every slot held, or a run already in line (#91) | refuses it in the foreground, naming `run_in_background`: a run behind the check lock or the affected tests passes the 10-minute limit on a call, and the agent starts it again or polls. Asked how it is going, the agent runs `spry.py runs`. A session with nobody at the keyboard (`SPRY_RUN`) is let through |
| `check_stop` | the agent is about to stop | with documents changed (uncommitted, or on the branch), `check`; errors send it back once; each state checked is stamped in `.spry/hooks/` and not checked again, passing or not |

- **One list**, `hooks` in `spry.config.json`: the names that are on; one left out is off.
  The object of booleans before it runs none, and `check` fails with the list to write.
  `SPRY_HOOKS=off` turns all of them off for one session.
- **No process for a call it cannot be about,** since a process on every tool call adds up. These are filtered in `hooks/hooks.json` by
  tool and by an `if` rule (`Bash(gh pr merge *)`, `Edit(**/spry/plan/**)`, `Edit(**/*.md)`), so another command or an edit of code
  starts nothing. A filtered hook still reads its switch first and exits. `SessionStart` and `Stop` take no `if`: once the plugin is
  installed they start Python in every repository (0.2–0.5 s), which leaves at once outside a spry project.
- **On Windows, PowerShell as Bash:** `merge`, `step_commit` and `long_checks` read its commands too. Every hook starts in Git Bash with
  `python3`, or, where that is missing or the Store's shortcut, `py`, else `python`. Without Git Bash none runs: `status` and `next` say so.
- **Cheap where the disk is slow.** None loads the plan but `merge` and `check_stop`, which run what the person would run anyway:
  `check_edit` reads one file and the glossary; `link_fields` and `cited_criteria` read the file being edited (and `git grep`);
  `session` walks file names once.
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
Windows' `bash` — found beside `git` or in its default install folder, never WSL's — since they are written for one (`a; b`, `$VAR`,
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

**Config:** every key of `spry.config.json` is in one table, `CONFIG` (`src/spry/config.py`): its kind, its default (what an unset key means)
and what it does; the site's configuration page lists the same keys. The template may start a new project at another value, written into its
file: one slice a story, the two extra reviews by risk, falsify off. The default stays, so an update never changes how a project works.
`check` refuses a key that is not in the table, naming the keys of its block, and warns on a value of the wrong kind; a key a release retired
keeps its own warning until it is removed. `spry config --explain [KEY] [--all]` reads the same table: each key set, its value, its
default when it differs, and what it means.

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
| `status [--level] [--daily [--seen]]` | roll-up from §6, with how to start each planned slice (§15); `--daily`, the daily list (§14), `--seen` marking it read |
| `index` | regenerate marker blocks and `INDEX.md` files (CI on `main`) |
| `coverage` | the coverage page (§13): defined vs done, built but not proven |
| `backlog [--section]… [--rows] [--plain]` · `backlog --write [--since]` | the backlog page (§13): in progress, slices (ready, then blocked, each with *Start with*, §15), needs slicing, needs planning — `ready` names the ready slices alone, `done` the done page (§13), finished stories, tasks and bugs, newest first, shown only when asked; or only the sections named, at most `--rows` rows of each, and with `--plain` links as their text — what an agent choosing a slice reads. `--write`: the generated pages for the working tree in `.spry/view/` (§13) — `done` and `view` by their old names |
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
- **Claims** — `.spry/worktrees/<name>.json` in the main checkout, found from every worktree through `git rev-parse --git-common-dir` —
  hold the session id, the process and the time, written under a file lock so two sessions cannot both win. The process is `CLAUDE_PID`
  when Claude Code runs the command, else the agent found among the command's ancestors, else its shell; `SPRY_SESSION_PID` overrides. The
  session is `CLAUDE_CODE_SESSION_ID`, else the one the session-start hook noted for that process. **Stale** when the process is gone or
  no command renewed it for `stale_after` hours; a stale claim is taken and said. The `session_end` hook drops the session's claims,
  except on `/clear`, which goes on in the same process: the session-start hook moves the claim to the new session id. The main checkout
  is never claimed.
- **Home:** `worktree home` checks the worktree's home branch out at the main branch's head, after a fetch, refusing uncommitted
  changes. `/spry:merge` runs it after the squash, as another checkout holds the main branch. A tree with no home branch goes to that
  head on no branch instead; the checkout that holds the main branch is named, not updated, so a claim starts from the remote's,
  also when that checkout has commits not pushed.
- **Falsify slots** run `worktrees.setup` with `SPRY_FALSIFY_SLOT` set as well, in place of `falsify.setup` (§16): one script isolates
  a worktree and a slot the same way. `worktree prune` removes slot trees no run holds — those of interrupted runs, and kept ones whose
  checkout is gone; `--kept` also the warm ones — and the records of worktrees deleted by hand.
- **Renewed by work:** `step --commit`, `gate`, `falsify run`, `review-check`, `merge-check`, the PR commands and `worktree home` renew
  the claim of the worktree they run in. Nothing is logged.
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

Purpose: agents leave the same mess people do — mostly the same thing written again — and nothing in the slice loop removes it. Each
cleanup here is small enough for one session, provable without a person reading every line, and cheap enough to run often. What
two projects held, and the figures: `docs/decisions/design-detail.md` §28.

### Finding — `/spry:tidy`, run by a person, report only

- **Two scopes:** the files changed since the last run, or one named area. Never the whole repository.
- **The tool gives the signals; the agent judges.** `spry.py tidy signals <scope>` prints how often each file changed, names defined in more
  than one file (`tidy.definitions` adds a pattern), sizes, the slowest tests picked, and files open slices touch.
- **A finding is a change with a name** from Fowler's catalogue or Beck's tidyings, or one of the *Test kinds*. Ranked by how often the files
  change × copies × test seconds saved. The person says which become tasks.
- **`spry/knowledge/tidy.md` remembers:** *Settled* rows are duplication a person kept, never offered again; *Runs* rows say when it last ran.

### Tasks — where they go and how big they are

- **Each is a task with `tidy:`** in its front matter — `code`, `tests` or `split` — under the item whose code it changes, or the milestone in
  progress.
- **Sized by what it costs to prove, not by lines.** A `code` task whose falsify run would pass `tidy.falsify_cap` (30 minutes) is split until
  it fits; when one big test file is most of the cost, that file is split first, as its own task. A mechanical change can be wide.
- **One session.** The longer a cleanup branch lives, the more other slices change its files.

### Proof — one side moves at a time

A cleanup changes no behaviour, and the tests are its measure: a code tidy keeps them, a test tidy keeps the code. `check --base` enforces
it. *Test code* is whatever `tests.match` takes, and the shared test helpers listed in `tidy.tests`.

| `tidy:` | May change | Proof |
|---|---|---|
| `code` | source; in tests, only lines deleted, imports, and names the same diff renames | the unchanged tests pass; falsify of what the diff adds |
| `tests` | tests only | `tidy merge`: the old tests' coverage and assertions kept by the new ones |
| `split` | tests only, every line moved | each added line is one the diff removed, or an import; with `tests.list`, the same tests are listed |

- **A test merge is proved by equivalence, not falsify.** `tidy merge SL-<n>` runs the old tests where the branch began and the new ones now,
  with coverage. A line, branch or function the old ran and the new do not blocks. Each old assertion must stand word for word in one new
  test, or a person ticks it as the same or stricter. `### Equivalence` holds the result with fingerprints, which `merge-check` reads.
- **Deleted tests are proved the same way,** `--also <files>` adding the tests of that code that remain.
- **An exception is named, not slipped in:** `### Tidy exceptions` lists each file and why, and the reviewer checks each.
- **A split comes before a merge, in its own task,** so the merge's before-and-after comparison works.

### Tests — each rule proved once, at the lowest layer that can notice

- **A criterion is proved at the lowest layer where a test can fail for it;** a higher layer adds one wiring test a seam. The rule is in
  `slicing.md`, where tests are chosen, with the *Test kinds* a plan must not add and `test-review` later merges.
- **A test imports narrowly,** not a package's root for one module of it: a Should at review.
- **Readable on its own.** Sharing setup is a good tidy; pulling assertions into helpers is not.

### Reminders and prevention

- **One upkeep line,** at the top of `serve`'s backlog and in `/spry:status`: slices since the last tidy, open tidy tasks, when the whole suite
  last ran and how long it took. No quota. Never committed, since the step log is per checkout.
- **The cheapest prevention is a check in `checks.fast`.** Each stack profile lists its upkeep tools (knip, jscpd, a lint rule against a
  known copy), offered at setup and on update. One that reports existing mess runs on changed files or against a baseline.
- **The second copy is cheaper to stop than the fiftieth is to merge:** the review at close reports code that writes again a helper the
  repository has. A rule that matters becomes a lint rule, not a line that says "follow the guide".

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
