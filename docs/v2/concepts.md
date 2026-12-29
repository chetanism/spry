---
title: spry — the concepts a person meets
summary: One concept a line, counted by tests/counts.py at every release against Principle 6's targets — 10 or fewer in a trial, the full adopter's not rising across v2.
audience: 8
---
# The concepts a person meets

Principle 6 (`review.md` §3) counts them at every release. `tests/counts.py` counts the lines that
start with `- ` under each `##` heading here. A release that adds a concept adds its line, and
names the one it removes in its as-built record.

**What is counted** (built 2026-12-17, from §0's categories of 2026-12-07): item types, ID
families, ways to build a slice, locks and claims, hooks and front-matter fields — §0's 69 named —
plus the skills a person starts and the config's top-level keys. A key's nested keys are that
concept's detail, not concepts of their own. Commands are counted apart, by `counts.py`, since the
skills run them.

## Trial

All a person meets in `/spry:try`, against a ceiling of 10.

- the trial, in its folder `.spry-trial/`
- plan first
- follow the project
- tests
- review
- a convention
- the report card

## Full adopter

### Item types

- milestone
- epic
- feature
- story
- slice
- task
- bug
- acceptance criterion
- decision
- convention
- pattern
- test map
- external service
- glossary term
- audit

### ID families

- `M-n`
- `E-n`
- `F-n`
- `S-n`
- `SL-n`
- `T-n`
- `B-n`
- `AC-n`, cited `S-n/AC-n`
- `K-n`, cited `B-n/K-n` — what must keep working
- `D-n`
- `P-n`
- `TS-<story>-n`, a QA scenario
- `CH-n`, a change offered at `/spry:update`

### Ways to build a slice

- open and build in one session (`/spry:slice-open`)
- plan, then build in another session (`/spry:slice-plan`, `/spry:slice-build`)
- light (`rigor: 0`): no design review, one reader at close

### Locks and claims

- the check lock (`checks.lock`), with its queue
- the ID mint (`mint`)
- a slice claimed by its branch (`claims.branch`)
- a worktree held by a session (`spry worktree claim`)
- a stage's holder (`spry take`)

### Hooks

- `session`
- `session_end`
- `link_fields`
- `cited_criteria`
- `check_edit`
- `merge`
- `step_commit`
- `long_checks`
- `check_stop`

### Front-matter fields

- `id`
- `title`
- `summary`
- `audience`
- `state`
- `owner`
- `related`
- `blocked_by`
- `covers`
- `branch`
- `pr`
- `closed`
- `planned_by`
- `closed_by`
- `estimate_lines`
- `rigor`
- `order`
- `absorbs`
- `areas`
- `critical`
- `tidy`
- `issues`
- `criteria_approved_by`
- `applies_to`
- `exemplar`
- `kind`
- `severity`
- `affects`
- `breaks`
- `introduced_by`
- `observed`
- `date`
- `decided_by`
- `target`
- `source`
- `confidence`
- `dependency`

### Skills a person starts

- `/spry:init`
- `/spry:adopt`
- `/spry:new`
- `/spry:build`
- `/spry:plan`
- `/spry:slice`
- `/spry:slice-open`
- `/spry:slice-plan`
- `/spry:slice-build`
- `/spry:slice-close`
- `/spry:review`
- `/spry:merge`
- `/spry:bug`
- `/spry:task`
- `/spry:record`
- `/spry:test-all`
- `/spry:test-review`
- `/spry:tidy`
- `/spry:compact`
- `/spry:pace`
- `/spry:memory-check`
- `/spry:process-change`
- `/spry:status`
- `/spry:tone`
- `/spry:update`
- `/spry:remove`
- `/spry:contribute`
- `/spry:worktree`
- `/spry:try`

### Config keys a person sets

- `spry`
- `spry_baseline`
- `product`
- `levels`
- `ids`
- `team`
- `budgets`
- `budget_warn`
- `tidy`
- `glossary`
- `always_check`
- `brief`
- `checks`
- `tests`
- `ci`
- `merge`
- `gate`
- `stack`
- `falsify`
- `pace`
- `hooks`
- `memory`
- `rigor`
- `slices`
- `worktrees`
- `main_branch`
- `mint`
- `claims`

## An app built by `/spry:build`

Met only where the person chose that way of building, and written by the skill.

### The config key it writes

- `quick`

## Add-ons

Met only where a project takes one: each is a plugin beside spry's, taken with `kit addon <name>`,
and named in the config's `addons`.

### The config key that names them

- `addons`

### spry-qa

- `/spry-qa:test-scenarios`
- `/spry-qa:explore`
- `explore`

### spry-audit

- `/spry-audit:audit`
- the audit ledger
