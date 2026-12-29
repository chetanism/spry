---
title: Planning
summary: The one procedure behind milestone, epic, feature and story — define one level, never the level below.
audience: 7
---
# Planning

Run by `/spry:plan <level>`: milestone, epic, feature or story. Only the level differs; the rest is
here. Interview rules: `interview.md`. Tone: the template's `audience` (2–3) — the person is
usually not technical.

## 1. Find the parent

- `milestone` has none. Every other level needs one: the argument, or ask — list the candidates from
  `python3 spry/tool/spry.py status --level <parent level>` with their titles.
- A parent in `draft` → say so, and ask whether to continue anyway (its scope may still move).
- Levels come from `levels` in `spry/spry.config.json`; a project without epics puts features
  straight under milestones.

## 2. Read before asking

- The parent and its parents, and every sibling at this level (`spry.py plan related` on the parent's
  README lists them).
- `spry/knowledge/glossary.md`, and the knowledge files in `always_check`.
- For a story: the feature's `Rules` — criteria cite them (`F-1/R-2`), never restate them.

## 3. Create the draft

```
python3 spry/tool/spry.py plan new <level> --parent <parent ID> --title "<working title>" --owner "<name>"
```

The command picks the next ID, the folder and the template. With `mint: main` the ID is taken on
the main branch and pushed at once (`slicing.md` → *IDs and claims*), so the parent must be there. Interview into that file (`interview.md`).

**Several at once** — the stories of a feature, or a list of titles the person gave in one go —
take one call, not one per item: each `new` with `mint: main` is a fetch and a push.

```
python3 spry/tool/spry.py plan new story --parent F-3 --title "Renew a loan" --title "Refuse a renewal"
python3 spry/tool/spry.py plan new --batch items.json   # mixed types and parents; `-` reads stdin
```

`items.json` is a list of `{"type", "title", "parent", "owner", "key"}`; `parent` names an item in
the plan or the `key` of an earlier entry — a feature and its first stories in one call. IDs are
numbered in order, one commit holds them all, and if one fails `check` none is written.
**An existing `draft`** named in the arguments — for example a milestone `init` created — is continued
instead: read it, then interview only for its empty sections.

## 4. Define this level only

| Level | Settles | Leaves for later |
|---|---|---|
| milestone | why, done-when a person can check, in/out of scope, constraints | epics |
| epic | why, who it is for, done-when, in/out of scope | features |
| feature | summary, who, how it works step by step, numbered rules, out of scope | stories |
| story | one story per file; criteria as Given / When / Then | slices |

- **Stories:** one run may create several stories under the same feature — agree the titles, then
  one `new story` with a `--title` each (§3).
- **Acceptance criteria** — each one:
  - observable by a person using the product, at audience 3;
  - one behaviour; "and" joining two outcomes means two criteria;
  - specific enough to become a test name and a manual check;
  - numbered `AC-1…`, never renumbered; dropping one strikes it through (`~~AC-2~~`).
- **A story over 6 criteria** → offer to split it before going on.

## 5. Finish

`interview.md` → *Finishing*: conflict check, a review by fresh eyes, summary, `ready`, `spry check`, commit. Then offer the
next step in one line: the level below (`/spry:plan epic`, `feature` or `story`), or for a ready
story, `/spry:slice` — with `slices.story.whole`, its slice is written here, first: `whole.md`. **What comes first** is the owner's call: `spry.py plan order S-3 T-9 B-2`
puts those first in the backlog, in that order, and the rest keep theirs (`order:`, read from the
item or above it); with none, the backlog is in plan order.

## Bugs and tasks

Run by `bug` and `task`. Same interview rules; neither counts toward its parent's progress.

| | Bug | Task |
|---|---|---|
| Parent | the feature or story it breaks (`bugs/`) | the milestone or epic it serves (`tasks/`) |
| Tone | the template's: 4 | the template's: 7 |
| Settles | what happens, what should, steps, where, impact, severity, `breaks` | why, what changes, done-when, risks |
| Before `ready` | reproduced by the reporter or the agent; a conflict check for duplicates among open bugs | a conflict check |

- **A bug that breaks an acceptance criterion** names it in `breaks: [S-1/AC-2]`. If QA saw it on a
  build, add a `fail` row to the story's `checks.md` — that is what un-proves the criterion.
- **The slice that introduced it** goes in `introduced_by: SL-n`, when a person says which. Ask
  once; offer a candidate only with its evidence — the `Slice:` trailer of the commit that last
  changed the faulty lines. Never guess: empty is allowed; a wrong slice spoils `spry pace`'s count.
- **Severity:** `blocker` (stops a release), `major` (a criterion or rule fails), `minor` (anything else).
- **Replayable evidence** skips the review at *Finishing*: the bug's `## Evidence` names a run the
  agent made and saw fail, in a form anyone can run again — an explore seed and its step
  (`.spry/explore/<seed>/`), a failing test by path and name, or a command with the output it gave.
  Steps a person wrote down, even ones the agent then followed, are not evidence.
- **Small work batched:** a task may absorb small bugs and tasks — `absorbs: [B-7, T-9]` — and its
  slices fix them all. Each keeps its folder and parent, has no slices of its own, and is done when
  the task is; the backlog lists it under the task.
- **Finish** as `interview.md` → *Finishing*, then offer `/spry:slice <ID>` (`whole.md` instead, as in §5).

## From a GitHub issue

Anyone — people outside the team too — may ask for work in a GitHub issue (`templates/issue-forms/`),
and anyone may discuss it there. Once it is agreed, a planning skill takes it: `/spry:plan feature #42`,
`/spry:plan story #42`, `/spry:bug #42`, `/spry:task #42`, or `/spry:plan` at another level.

1. **Read it all:** `gh issue view <n> --comments`. The issue and its discussion are the starting
   draft: a question they settled is not asked again; one they left open is.
2. **Not agreed yet** — questions unanswered, people still disagreeing → say what is open, offer to
   ask it on the issue (`gh issue comment`, audience 2–3), and stop.
3. **What it becomes:** usually one item. A large request may become an epic and its features, and a
   mixed one a bug and a story — each names the issue. Part of it may wait: then say on the issue,
   in plain words, what was taken and what stays open.
4. **Nothing private comes into the plan.** Read the project's security rules (`always_check`).
   People's names, contact details, health, money or account records, and screenshots of them are
   never copied — the plan describes the case instead ("a patient with two bookings on one day").
   Passwords, codes and tokens never. Git keeps whatever is committed, for good.
5. **Create, then link:** the level's procedure as usual (§1–§5, or *Bugs and tasks*), then
   `spry.py plan link <ID> --issue <n>` on each item the issue asked for — it adds `<n>` to `issues:`.
6. **After the commit:** `spry.py plan issues --sync` — the issue gets `spry:accepted` (or `spry:ready`)
   and a comment naming each item, with a link.
7. **From then on the plan is the record.** A change asked for on the issue is a change to the item,
   agreed with its owner through the planning skill — never copied from the issue on its own.

**Stages.** One `spry:` label at a time, and a plain comment when it changes. All derived (DESIGN.md
§6), never typed:

| Label | When |
|---|---|
| `spry:accepted` | an item names the issue; still `draft` |
| `spry:ready` | every item it names is `ready` |
| `spry:in-progress` | a slice under any of them is claimed, open or closed — or some are done, not all |
| `spry:done` | every item it names is done; dropped ones do not count |
| `spry:declined` | every item it names was dropped |

- **spry never closes an issue.** QA, or whoever asked, closes it after testing. A closed issue is
  left alone; reopening it hands it back to spry.
- **A problem found in testing** → `/spry:bug #42`: a new bug names the same issue, which goes back
  to `spry:in-progress` until the bug is done.
- **When it runs:** `issues --sync` changes only what is out of step: CI on each push to the main
  branch and daily (`templates/ci-light.yml`), `/spry:merge` after each merge (`merging.md` step 8),
  this procedure after linking. `spry.py plan issues` alone shows each stage and what is out of step.
- **Deploys:** spry knows when work is merged, not deployed. A deploy that knows what it shipped may
  tell the issues itself (`spry.py plan issues --json`), as a local process change (`changing.md`).
