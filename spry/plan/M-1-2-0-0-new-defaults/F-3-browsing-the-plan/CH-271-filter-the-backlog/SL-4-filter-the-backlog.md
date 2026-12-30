---
id: SL-4
title: Filter the backlog by owner and type
state: closed
owner: Chetan Verma
planned_by: chetanism
audience: 8
covers: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6]
estimate_lines: 80
risk: none
branch: sl-4-filter-the-backlog
pr: 210
closed: 2026-12-30
blocked_by: []
related: []
---
# SL-4 · Filter the backlog by owner and type

## Work order

### Summary

- `spry serve`'s backlog page gets an owner list and a box per type, in the form that holds the milestone boxes.
- A planned slice with no owner shows the owner of what it builds, on that page, and is found under that name.
- Only `serve` changes: `plan backlog`, `.spry/view/` and the committed page print what they print today.
- Ships as 0.154.5 (CH-271), one line under *Taken with the tool*: nothing to adapt or migrate.

### Steps

#### Step 1 · The backlog's rows can be narrowed by owner and type

Covers: AC-1, AC-2, AC-3, AC-4, AC-5

- `src/spry/check.py` — `backlog_who(project, item, who: str | None = None) -> str`: the name a row counts under. `who` for a row in progress, where `""`
  is nobody and falls back to nothing; on `None`, `owner_of`, and for a slice without one, its parent's. Then the member's `name` when
  `member_named` finds one; `"—"` when empty. Never the ` (planned)` that `held` adds.
- `src/spry/check.py` — `backlog_block(…, hide_types: set | None = None, for_owner: str = "", items: dict | None = None)`. `shown(item, who=None)`
  also drops a row whose `work_type` is in `hide_types`, or whose `backlog_who` is not `for_owner`, ignoring case. `for_owner=""` is everyone, `"—"`
  no owner. The *In progress* table passes its `who`. `items` is a `backlog(project)` already read, so the page builds the backlog once.
  With `local` (`serve` alone), a planned slice with no owner shows its parent's in *Owner*: `Asha (story)`, the parent's type in the brackets.
  `where` and `waiters` are still built from every row, so a blocker's name and where it stands stay. With the defaults, the output is
  the same to the byte: `tests/snapshots/cli.json` does not change.
- `tests/test_check.py` — `CH-271/AC-1` to `AC-5`, beside `test_hide_leaves_out_a_milestone_s_rows_but_never_a_blocker`, on one tree: a story, a
  task and a bug, each with a planned slice, under two milestones and with different owners, one with none; a slice open with an owner; one
  open with `planned_by` alone. AC-1 also with a planned
  slice without an owner, found under its story's and shown so with `local` alone, and with a `team.members` entry, where the name and the login both match, and with other capitals.

#### Step 2 · The page's form offers them, and its link keeps them

Covers: AC-6

- `src/spry/serve.py` — `serve_pick(project, items, hide, hide_types, owner)`: one GET form, on the backlog page always:
  - the milestone boxes with the hidden `pick=1`, only with more than one top-level item, as today;
  - a hidden `types=1` and a box `type=<type>` each for story, task and bug, then for any other `work_type` that `items` holds, in the order
    of the plan's levels;
  - `<select name="owner">`: `Everyone` (empty value), each `backlog_who` in `items` once ignoring case, in alphabetical order, then `No owner`
    (`—`) when a row has none. A name in the link that no row has now is offered too, and selected, so the page never shows an empty
    backlog under `Everyone`.
- `src/spry/serve.py` — `serve_response` reads them, for the backlog page alone. `show` counts only with `pick` and more than one top-level item; `type` only with
  `types`, so an older link shows every type. An unknown type is ignored; of several `owner` values the first is taken, white space
  around it dropped, resolved with `member_named`, then matched to the list ignoring case, and the list's
  spelling is the one selected. Whatever comes from the link is escaped with `html.escape`, quotes too.
- `src/spry/serve.py` — `SERVE_CSS`, `.pick`: the three groups wrap on a narrow screen, and the list takes the button's look.
- `tests/test_serve.py` — `test_the_backlog_picks_which_milestones_show` gains: its old link shows every type. A new test beside it, `CH-271/AC-6`:
  the first page has every box ticked and `Everyone`; a link with all three has the same choices picked and only the matching rows; every type
  unticked leaves no row; an owner nobody has is offered and selected; one in other capitals, and a member's login, select that
  person once; `owner="><script>` comes back escaped; with one milestone the form
  has no milestone boxes, and `pick=1` hides nothing.

#### Step 3 · Release 0.154.5

Covers: —

- `plugins/spry/CHANGELOG.md` — `## 0.154.5 · <date>`, *Taken with the tool*: one line, CH-271.
- `src/spry/head.py`, the three `plugin.json`, `plugins/spry/process/templates/spry.config.json` — version and baseline; the tool rebuilt.
- `DESIGN.md`, the `spry serve` bullet — the sentence on the box per top-level item takes the owner and the type, within its lines: the file is
  at its budget.
- `site/design/pages.html` — *A milestone picker on the backlog* becomes the three filters.

### Must not

- The page writes nothing, and runs no script for the filters: a plain form, as today.
- [SEC-1](../../../../knowledge/security.md): no name from a pilot's backlog in a test, the entry or the pull request.

### Conflict check

- Checked 2026-12-30 against: CH-271, checked with these files in view
- Collision: SL-3 changes `src/spry/head.py`, the changelog and `DESIGN.md` too → CH-271 waits for B-1

### Choices taken

- Only `serve`, not flags on `plan backlog`: the request is about the page, and the agent reads that command.
- One owner in a list, not a box each: the person's answer. The *Apply* button stays, so no script is needed.
- The list holds only names on the backlog, not the whole team: a person with no row would give an empty page.
- A planned slice without an owner counts under the owner of what it builds, not its planner: the person's answer.
- A type that comes to the backlog after a link was kept is hidden under that link, its box shown unticked: the page says so (F-3/R-2).
- Row numbers count the rows shown, as they do today with a milestone hidden.

### Design review

- 1 Blocker, 4 Should — 1 asked
- Blocker: picking a person hid the planned slices, which have no owner yet → they count under the owner of what they build, and show it

## Close summary

### What changed

- Step 2: one test more in `tests/test_serve.py`, `CH-271/AC-1` and `AC-2` — the owner list itself, which the review found unproven.

### Review

- 0 Blocker, 1 Should — 1 fixed · 1 Nit
- Recommended a · choices taken: all easy to undo
