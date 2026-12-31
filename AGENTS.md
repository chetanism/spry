# AGENTS.md — the spry repository

**Admission test.** A line stays here only if it is a **pointer** (where something lives), a **rule an
agent breaks by default**, or a **rule that cannot be checked by a tool**. Everything else goes to
`spry/knowledge/` and is linked from its `INDEX.md`.

This repository **is** spry: a Claude Code plugin (`plugins/spry/`), its add-ons (`plugins/spry-qa/`,
`plugins/spry-audit/`) and their marketplace. `DESIGN.md`
is the source of truth for every decision; read the section you are changing first.

## Three copies of spry

- **`plugins/spry/`, built from `src/spry/`, is the product.** A change to spry goes there.
- **`spry/process/` and `spry/tool/` are the last release,** which this repository's own work runs on. Never edit
  them: `/spry:update` replaces them, straight after each release and before the next story.
- **`spry/plan/`, `spry/knowledge/` and `spry/spry.config.json`** are this project's plan, knowledge and settings.
- A command in `spry/process/` or a skill means `python3 spry/tool/spry.py`. To try the code being changed:
  `python3 plugins/spry/tool/spry.py`.
- A release so broken that spry cannot be used here: put `spry/tool/`, `spry/process/` and the `spry`, `spry_baseline`
  and `tool` keys of `spry/spry.config.json` back from one earlier commit, or make that one fix without spry.

## How work is done

- Work arrives as a slice: `/spry:slice-open` before any code, `/spry:slice-close` before merge. One story is one
  slice is one release, one at a time.
- A story's ID is its changelog entry's, `CH-n`, one series. The first story is CH-268: number it by hand, folder, `id`
  and heading. `plan new` counts on from the highest story, not from the changelog: when a release took more numbers
  than its story, renumber the new story to the changelog's next free one.
- This repository is public: nothing private from another project goes into the plan, a commit or a pull request.
- `python3 spry/tool/spry.py gate --fast` while building, with one class of tests: `python3 tests/test_spry.py Kit`.
  `… gate --full` at close runs every test, several minutes on a busy machine.
- Search before planning or coding: `python3 spry/tool/spry.py plan find "<words>"`.

## Rules

- **No agent attribution** in commits, pull requests or issues — no `Co-Authored-By`, no session
  links, no "Generated with" lines.
- **Any change a project may want gets a `CH-n` entry** in `plugins/spry/CHANGELOG.md`, under its
  release's `## <version> · <date>`: offered alone, or one line under *Taken with the tool* when it
  touches only the tool or the plugin's skills. Each release bumps `plugin.json`, `tool/spry.py`
  (`VERSION`) and the config template (`spry`, `spry_baseline`); `tests/test_kit.py` (`Kit`) fails
  when they disagree. `changelog/0.x.md` (CH-1 to CH-120) is frozen.
- **Tool:** Python standard library only, 3.10+. **One file shipped**, built from its modules in
  `src/spry/`: edit a module, then `python3 src/build.py`. Never edit `plugins/spry/tool/spry.py` by
  hand — `src/build.py --check` fails on it. `tests/snapshots/cli.json` records every command's
  arguments and the example's output; a change meant to show differently runs
  `python3 tests/snapshot.py --update`. What spry knows of one stack's tools lives in its module,
  `src/spry/stacks/<name>/`; core names none, and `tests/test_stack.py` fails when it does.
- **The worked example** (`docs/example/`) must pass `check` and `index --check` — it is what people
  read first.
- **The site** (`site/`, published to GitHub Pages) explains spry to newcomers in full. A change to
  how spry works updates the page that describes it, and `site/llms.txt` when a sentence there is no
  longer true. Plain HTML, CSS and JS — no build step; the navigation lives once, in `site/assets/site.js`.
- **Process files and `DESIGN.md` have line budgets** (`Kit.PROCESS_BUDGETS` and `Kit.DESIGN_BUDGET` in
  `tests/test_kit.py`). Over budget, cut or merge a rule before adding one; raise a number only with the
  reason in the commit message. `DESIGN.md` cites no `CH-n` and no version — the changelog says when;
  alternatives rejected, and the pilots' slice and task IDs with the stories told by them, go in
  `docs/decisions/v2.md`.
- Replies follow `spry/process/chat.md`; words, `spry/knowledge/glossary.md`.

## Before committing

`gate --full` runs all of these, and needs the `claude` command for the last three. Without `--full`, a change to test files
alone may run only those. A change only to the documents `checks.docs` lists runs `spry check` and nothing else.

```bash
python3 src/build.py --check
python3 tests/test_spry.py
python3 tests/test_site.py
python3 plugins/spry/tool/spry.py --root docs/example check
python3 plugins/spry/tool/spry.py --root docs/example plan index --check
claude plugin validate plugins/spry
claude plugin validate plugins/spry-qa
claude plugin validate plugins/spry-audit
```

## Where things are

- What exists, by area: `spry/knowledge/codebase.md` · conventions: `spry/knowledge/conventions/INDEX.md`
- Decisions: `spry/knowledge/decisions/INDEX.md` · security: `spry/knowledge/security.md` · constraints:
  `spry/knowledge/constraints.md`
- What each release up to 0.154.1 built, and what is left for 2.0: `docs/v2/review.md`; from 0.154.2, the slice file of
  its story
