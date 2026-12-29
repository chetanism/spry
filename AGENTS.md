# AGENTS.md — the spry repository

This repository **is** spry: a Claude Code plugin (`plugins/spry/`), its add-ons (`plugins/spry-qa/`,
`plugins/spry-audit/`) and their marketplace. `DESIGN.md`
is the source of truth for every decision; read the section you are changing first.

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
  how spry works updates the page that describes it. Plain HTML, CSS and JS — no build step; the
  navigation lives once, in `site/assets/site.js`.
- **Process files and `DESIGN.md` have line budgets** (`Kit.PROCESS_BUDGETS` and `Kit.DESIGN_BUDGET` in
  `tests/test_kit.py`). Over budget, cut or merge a rule before adding one; raise a number only with the
  reason in the commit message. `DESIGN.md` cites no `CH-n` and no version — the changelog says when;
  alternatives rejected, and the pilots' slice and task IDs with the stories told by them, go in
  `docs/decisions/v2.md`.
- Replies follow `plugins/spry/process/chat.md`.

## Before committing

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
