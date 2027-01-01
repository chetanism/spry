---
title: Setting up
summary: What init and adopt ask, in what order, and every file they write.
audience: 7
---
# Setting up

Run by `init` (new project) and `adopt` (existing code). Interview rules: `interview.md`. Tone:
audience 3 until the stack section, which is for a developer — skip it if none is present and
record it under Open questions.

## 0. Bring spry in

```
python3 <plugin>/tool/spry.py kit vendor --root .
```

Copies `process/` and the tool into `spry/process/` and `spry/tool/`. From then on, every agent
uses `python3 spry/tool/spry.py`. Then write `spry/spry.config.json` from `templates/spry.config.json`
at once — the tool needs it from topic d on — and run `python3 <plugin>/tool/spry.py --root .
kit patch apply`, which records the tool as shipped, so `check` fails an edit to it left unsaved. Set
`main_branch` in the config then, to the repository's default branch —
`gh repo view --json defaultBranchRef -q .defaultBranchRef.name`, else
`git symbolic-ref --short refs/remotes/origin/HEAD` without `origin/` — never assumed to be `main`.
The interview fills in the rest; `<…>` values wait for their topic. Team members on another agent run
`python3 <plugin>/tool/spry.py kit install`, which writes the skills to `spry/skills/` and lists them in
`AGENTS.md`, which any agent reads.

**Resuming.** Setup is finished when `spry/README.md` exists — §3 writes it last. A `spry/` without
it is a run that stopped part-way: skip `vendor` if `spry/process/` exists, read the config and
what was written, and continue from the first topic in §2 with no answer.

## 1. The starting point

Ask for the high-level description: what is being built, for whom, why now. A paragraph or a pasted
document both work. Everything after is drafted from it, so read it twice.

## 2. Interview — in this order

| # | Topic | Writes |
|---|---|---|
| a | Product and the people who use it | roadmap `Where we are going`; glossary rows for each role |
| b | Team — names, GitHub handles, roles (product, developer, qa, …), who reviews what; whether people outside the team ask for work in GitHub issues (then the issue forms and the `spry:` labels go in — `planning.md` → *From a GitHub issue*); whether the main branch takes a direct commit of documents only — then IDs and slice claims are taken there, so two sessions never take one number or one slice (`slicing.md` → *IDs and claims*) | `team`, `mint` (`main` / `local`) in config; one person alone = solo: `members` stays empty |
| c | Plan shape — levels (offer dropping Epic for small projects); ID prefixes (offer the defaults, shown as `S-12 · Book a walk-in`); a numbered series to carry on: give the first item its next number by hand, in the folder, `id` and heading, before making the next, and `plan new` counts on from it | `levels`, `ids` in config |
| d | Roadmap — the milestones in order; the next 1–3 in a sentence each | one `spry.py plan new milestone` with a `--title` for each near one (title + `Why` only, `draft`); the rest as `Later` lines |
| e | Constraints — dates, budget, hosting, regulation, systems that must be used | `knowledge/constraints.md` (`templates/knowledge-topic.md`) |
| f | Security — who may see what, personal data, sign-in, audit | `knowledge/security.md`, rules `SEC-n` (`templates/knowledge-topic.md`) |
| g | Performance — load, response times, devices, data volumes; "no target yet" is an answer | `knowledge/performance.md`, rules `PERF-n` (`templates/knowledge-topic.md`); no target → no file, and no mention in `always_check`, `AGENTS.md` or `spry/README.md` |
| h | External services — each one the product depends on | `knowledge/external/<service>/INDEX.md` each |
| i | Stack and tests (developer) — language, framework, test runner, CI host and plan, the repository's visibility; an app or a library; which upkeep tools to add (`stacks/<stack>.md` → *Upkeep tools*); where each package keeps the code its parts share (helpers, types, test fixtures); whether a test reads documents — then a `tests.always` entry runs those tests, the documents its `inputs`, or a change to one skips them | `checks`, `tests`, `stack`, `falsify.runners` and `ci.mode` in config, from each `stacks/<stack>.md` the project uses, one falsify runner per stack's test files, and any other `falsify` key the stack names; `falsify.enabled` stays as the config has it — the upkeep tools in `checks.fast` with today's counts as ceilings; the add-ons (`spry-qa`, `spry-audit`) offered, never taken unasked: `kit addon <name>` once its plugin is enabled; `knowledge/conventions/shared-code.md`, a line a package (`proc --for record`) |
| j | Words — every term used so far, its meaning, its synonyms | `knowledge/glossary.md` (`templates/glossary.md`) |

## 3. Write the rest

| File | From |
|---|---|
| `spry/spry.config.json` | written at §0; check no `<…>` is left that a topic answered |
| `spry/plan/README.md` | `templates/roadmap.md` |
| `spry/COVERAGE.md` | `templates/coverage.md` |
| `spry/BACKLOG.md` | `templates/backlog.md` |
| `spry/DONE.md` | `templates/done.md` |
| `spry/knowledge/{conventions,decisions}/INDEX.md` | `templates/index.md` |
| `spry/knowledge/process-changes.md` | `templates/process-changes.md` |
| `AGENTS.md` | `templates/agents.md` — within 150 lines; the admission test stays at the top |
| `CLAUDE.md` | the single line `@AGENTS.md` |
| `.gitignore` | add `.spry/` and `.claude/worktrees/` (`worktrees.dir`) |
| deploy exclusion | `spry/` in `.dockerignore`, or each stack's build ignore — `stacks/<stack>.md` |
| `.github/workflows/spry.yml` | by `ci.mode`, from topic i's plan and visibility: `light` (the default) `templates/ci-light.yml`; `full` (a paid plan or a public repository) `templates/ci-github.yml`, commands filled in; `off`, none |
| `.github/CODEOWNERS` | `python3 spry/tool/spry.py kit codeowners`; skip when solo |
| `.github/ISSUE_TEMPLATE/request.yml`, `bug.yml` | `templates/issue-forms/`, when people ask for work in issues (topic b); the `spry:` labels are made by the first `issues --sync` |
| `spry/README.md` | `templates/project-readme.md` — **last**: it marks setup finished |

## 4. Finish

1. `python3 spry/tool/spry.py check` and `… plan index` (this once; from here on CI on `main` runs `index`); fix what they report.
2. Show what was written, at the person's tone, grouped: plan · knowledge · process · CI. Then **say in a few plain lines how this project
   starts out,** and ask nothing about it: read from `python3 spry/tool/spry.py config --explain slices` and `… --explain falsify.enabled`, never from this page.
   Each with the key that changes it: a story in one slice, or split (`slices.story.whole`); which slices have their plan reviewed before any code
   (`slices.design_review`), and which get a second reviewer at the close (`slices.break_review`); whether the tests themselves are tested
   (`falsify.enabled`). Where it says risky, say what that is: personal data, money, permissions, a migration, an interface other programs read, a `critical` criterion, or a slice nobody called routine. Last, for a pull request for every change: `slices.story.whole: false` with `slices.steps.max: 1`.
3. Commit `chore(spry): set up spry`, after asking. Keep `mint: local` in it: `mint: main` takes IDs from the main
   branch, where spry is not yet. When topic b chose `main`, set it once the setup is on the main branch.
4. Offer `python3 spry/tool/spry.py hook git` — per clone, so each person runs it once: after a checkout or a pull that changed the plan or
   a test, it refreshes the pages in `.spry/view/` and says so. The committed pages show the main branch as of CI's last run.
   Offer `statusline --install` too: Claude Code's status line shows the folder, branch, model, context used, and a run's step and time left.
5. The agent hooks are on in the config (`hooks`), for Claude Code with the plugin; other agents ignore them. Name each in a line — `session`, `link_fields`,
   `cited_criteria`, `check_edit`, `merge`, `check_stop`, `step_commit`, `session_end`, `long_checks` — and ask which to turn off; a team often keeps all.
6. `NEXT`: `/spry:plan milestone <its ID>` to define the first milestone.

## Adopt — what changes

`adopt` puts spry around code that already exists **without blocking anyone**: `spry check` only
reads `spry/`, `AGENTS.md` and the criteria tests cite. A test that already names something like `S-1/AC-1` would fail it: pick other `ids`.

Run §0, then the survey below, then §1–§4 with these changes. Before the first `check`: `tests.match` and `ids` from the survey, and change 3.

1. **Survey before asking.** Read and record in `spry/knowledge/codebase.md`
   (front matter of `templates/knowledge-topic.md`, a heading per bullet below; linked from `AGENTS.md`; index → item when over budget):
   - stack, package manager, test runner, the commands that run tests, and how long a full run takes;
   - the main areas of the code, one line each — what exists, by area, and where its shared code lives;
   - existing documents (README, `docs/`, decision records, `CLAUDE.md` / `AGENTS.md`);
   - external services, from the dependency manifests and configuration;
   - domain words that recur in type and table names — glossary candidates.
2. **Interview as in §2,** but every ask offers the surveyed answer for confirmation. Topic d starts
   from the *next* work: what is already built is recorded in `codebase.md`, not planned backwards.
3. **Existing instructions:** merge an existing `CLAUDE.md` / `AGENTS.md` into the new `AGENTS.md`
   under the admission test; what does not pass moves to `knowledge/conventions/`, never deleted.
4. **Existing decision records:** one ask for all — move every one to `knowledge/decisions/` as `D-n` in their present order,
   text kept, or leave them, linked from `AGENTS.md`, their index in `always_check` so conflict checks read them; list any to drop.
5. **Existing CI:** add the spry jobs beside what is there; never replace a workflow. A workflow that
   only checks a process spry replaces is listed as an ask to remove.
6. **Existing skills and commands** (`.claude/skills/`, `.cursor/commands/`, …): one with the name of a
   spry skill, or doing the job of one, is listed as an ask to remove — two versions side by side
   means an agent may run the old one. The rest stay, and get a row in `knowledge/process-changes.md`.
7. **Existing tests:** untouched. Only new tests cite criteria.
