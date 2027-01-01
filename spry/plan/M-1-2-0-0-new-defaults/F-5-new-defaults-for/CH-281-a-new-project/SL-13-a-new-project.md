---
id: SL-13
title: A new project starts with the lighter way of working
state: closed
owner: Chetan Verma
planned_by: chetanism
audience: 8
covers: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7]
estimate_lines: 15
branch: sl-13-a-new-project
pr: 221
closed: 2027-01-01
blocked_by: []
related: []
risk: an interface others use — the settings every new project starts with
---
# SL-13 · A new project starts with the lighter way of working

## Work order

### Summary

- The settings file a new project is given turns on one slice a story and reviews by risk, and turns falsify off. What an unset key means stays.
- Setup drops its question on steps and ends by saying what the project really has. An update says one line and changes nothing.
- `/spry:build` stops marking a whole app light, so its risky slices keep both extra reviews.
- Ships as 2.0.0, with the site describing what a new project starts with.

### Steps

#### Step 1 · The template starts lighter, and unset keys mean what they did

Covers: AC-1, AC-2, AC-3, AC-5, AC-6

- `plugins/spry/process/templates/spry.config.json` — `slices.story.whole: true`, `slices.design_review: "risk"`, `slices.break_review: "risk"`, and a new
  `falsify.enabled: false`, first in its block. Nothing else moves: `rigor`, `slices.risk`, `slices.steps` and the runners stay.
- `src/spry/config.py` — no default changes. An updated project that never set a key, and a setup begun before this release, whose config was written
  at its start, both read what they did.
- `tests/test_whole.py` — two classes, `NewProject` on `WholeTree` and `NewProjectClone` on `WholeClone`, sharing one helper that reads the `slices` and `falsify`
  blocks from the shipped template:
  - `CH-281/AC-1`: `story_config` is whole, and a story's only slice that covers it all is `whole()`;
  - `CH-281/AC-2`: with `risk: none`, `design_due` is false, `break_due` is empty and `falsify_off` is true; `next` goes from the claim to the first step;
  - `CH-281/AC-3`: with `risk: personal data`, and with an empty `risk:`, `design_due` is true and `break_due` names the risk;
  - `CH-281/AC-5`, `CH-281/AC-6`: a config with none of the four keys, and one with each at the value the last template gave it (`false`, `"always"`,
    `"never"`, no `enabled`): not whole, `design_due` true for a routine slice, `break_due` empty, falsify on.
- `tests/test_kit.py` — `CH-281/AC-5`: on a project whose config is the last template's, its values written in the test, `vendor --update` then
  `kit patch apply` leave every key of `spry/spry.config.json` but `tool` as it was.

#### Step 2 · Setup and the update say it, and the version is 2.0.0

Covers: AC-2, AC-3, AC-4, AC-5, AC-6, AC-7

- `plugins/spry/process/setup.md`, at its budget of 115 lines, so lines are reworded, not added:
  - topic b: the question on how many steps a slice holds goes, with `slices.steps.max` in its *Writes* cell;
  - topic i: the stack fills in `falsify.runners`, and `falsify.enabled` stays as the config has it: a block written over would turn falsify on;
  - §4 step 2: after what was written, what this project starts with, read from its config (`config --explain slices`, `… falsify.enabled`), never
    from this page: stories in one slice or split, which reviews run, falsify on or off; the key that changes each; and, for a pull request
    for every change, `slices.story.whole: false` with `slices.steps.max: 1`. Told, not asked.
- `plugins/spry/process/quick.md`, at its budget too — *Finish* step 7 points to those lines of `setup.md` §4:
  - *Set up first* step 3 writes `falsify.runners`, not the whole `falsify`;
  - *Build* step 3 no longer writes `rigor: 0`: light, a small risky slice would skip both extra reviews. The other four keys stay, written only where
    the config has no such key, since an app shaped with an older release may lack them.
- `plugins/spry/CHANGELOG.md` — `## 2.0.0 · <date>`, `### CH-281`, offered alone. **Touches:** the template, `process/setup.md`, `process/quick.md`. **Adapt:** nothing; say it in a line of
  its own: new projects start differently, this one keeps its way, and the four keys that switch it, each on its own. **Migrate:** nothing, and never write
  those keys unasked.
- `tests/test_kit.py` — `CH-281/AC-4`: `setup.md` no longer asks for steps, and its §4 names the four keys, `slices.steps.max` and `config --explain`; `quick.md` points there.
  `CH-281/AC-2`: topic i and `quick.md` *Set up first* name `falsify.runners`, and neither says to write the whole block.
  `CH-281/AC-3`: `quick.md` *Build* writes no `rigor`.
  `CH-281/AC-7`: the entry names the four keys, and its **Adapt** and **Migrate** start with `nothing`.
- `src/spry/head.py`, the three `plugin.json`, the template's `spry` and `spry_baseline` — 2.0.0 and CH-281, here because `Kit` fails while they and the
  changelog disagree; the tool rebuilt.

By hand, since AC-4 and AC-7 are what an agent says, in scratch projects, reading the four keys after each: `/spry:init`, `/spry:adopt` and `/spry:new` to
their end; a setup stopped part-way with the last release and finished with this one; `/spry:update` on a project set up with the last release.

#### Step 3 · The site and the design documents

Covers: —

- `site/reference/config.html` — the file shown gets the four values, its `slices` block also `story`, `design_review` and `risk`, which it lacks; each of the four rows says the value when unset and that a new project starts with the other;
  the page's opening note says the two can differ. `slices.steps.max`: 1 gives a pull request for every change only with `slices.story.whole: false`;
  `slicing.html` *Built in steps* claims the same.
- `site/start/quick-start.html` — *The path* and steps 2 to 5: the story's plan ends with its slice, `/spry:slice` is for a story that must be split, or one that `/spry:new` left ready; falsify runs only where on.
- `site/index.html` (*A slice, from start to merge*, *Build in slices*), `site/guides/new-project.html` (topic b, *Finishing*), `adopt.html`, `planning.html` (the story row),
  `slicing.html` (*Built in steps*, *A whole story as one slice*), `building.html` (*The design review*), `reviews.html`, `closing.html`, `site/design/falsify.html`,
  `site/design/decisions.html`, `site/start/why.html`, `fit.html`, `compare.html`, `site/reference/skills.html` (`init`, `slice`, `slice-close`), `faq.html` — wherever the page says what happens by default, it says what a new project gets, and that the other way is a setting.
- `site/llms.txt` — steps 3, 4 and 6 of *From an idea to a merge*, *What it costs*, `falsify.enabled` and `slices.story.whole` under *Settings people ask about*.
- `README.md` — *Build in slices* and the `/spry:slice` row say falsified tests come with every slice; so does the description in
  `plugins/spry/.claude-plugin/plugin.json`. All three say they are a setting.
- `DESIGN.md` — §15, §16 and §19 *Config*: the template may start a project at another value than an unset key has, and why. Within its budget; no version, no `CH-n`.
- `docs/decisions/v2.md` — why the defaults live in the template alone, and why the steps question went.

### Must not

- No key an updated project lacks is written for it, and no fallback in `src/spry/config.py` changes (F-5/R-2).
- `/spry:try` stays as it is: `src/spry/trial.py` and `process/trial.md` are not touched.
- `spry/process/` and `spry/tool/` stay as the last release wrote them (`AGENTS.md`).
- [SEC-1](../../../../knowledge/security.md): no pilot is named, in the entry, the site or the pull request.

### Conflict check

- Checked 2027-01-01 against: CH-281, checked with these files in view

### Choices taken

- `rigor` stays 1 in the template: the lighter way is four settings, and a light slice would skip both extra reviews at a risky one.
- `/spry:build` stops writing `rigor: 0`, the owner's choice: builds cost a little more on small, risky slices. An app that already has it keeps it.
- `slices.story.test_all` stays off, as what setup says does not promise it.
- `config --explain` goes on naming the value of an unset key as the default.
- B-10 does not go out with this release: it waits for the next change to the guards.

### Design review

- 0 Blocker, 6 Should — 1 asked

## Close summary

### What changed

- Step 3 also changes `setup.md` §4 step 2: in two of the walks by hand the person was told that risky means only migrations and SQL, so it
  now says what else counts. Those walks were not repeated after that edit.
- Step 3, `site/llms.txt`: older sentences are cut to stay within its 3,000 words.
- Step 3, `site/start/compare.html` no longer says spry refuses a merge until each criterion has a test: one without is put to the person.
- The walks of step 2, each by a new agent in a scratch project: `/spry:init`, `/spry:adopt` and `/spry:new` end with the lighter values and ask nothing
  about them; a setup begun on 0.154.12 keeps the old ones and says so; `/spry:update` leaves the four keys and says its one line.
- Step 1, from the review: `src/spry/falsify.py` lets `suggest --whole`, and a run of its plan, work with falsify off. Without it, a slice that changes
  only tests was blocked at the merge in a project with no coverage command.
- Step 2, from the review: `/spry:build` no longer fills in the keys an older app lacks. Its page says how the app is built and offers the lighter
  values, written only on the person's "go" (the owner's answer, 2027-01-01). `/spry:new` says how the project starts out with its approval.
- Step 3, from the review: `bugs-and-tasks.html`, `quick-build.html`, `tool.html` and `glossary.html` changed too.
- Follow-ups: B-11, B-12

### Review

- 0 Blocker, 4 Should — 3 fixed · 9 Nit
- Break review: 1 found by it alone
- Re-review: the fixes broke 0 Blocker, 0 Should — 0 fixed · 3 Nit, applied. One Should stands in part: a slice that changes only tests still cannot
  merge when the code they test has no guard and the project has no coverage command (B-12)
- Recommended a · choices taken: all easy to undo
