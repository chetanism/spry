---
title: Updating from spry
summary: How a project takes what spry gained since it was set up — offered entry by entry, adapted, never transplanted.
audience: 7
---
# Updating from spry

Run by `/spry:update`. **Read this file from the plugin, not the project's copy** — the project's
copy is the old one. Replies: `chat.md`.

## 0. The newest spry first

An installed plugin cannot see a newer spry on GitHub, so "nothing new" means nothing until this is done.

1. **The copy running:** `version` in `<plugin root>/.claude-plugin/plugin.json`.
2. **Installed by Claude Code** — the plugin root is `…/plugins/cache/<marketplace>/spry/<version>`:
   - `claude plugin marketplace update <marketplace>`, then `claude plugin update spry@<marketplace>`,
     and `spry-<name>@<marketplace>` for each add-on the config's `addons` names.
   - A newer version installed → **from here on the plugin root is `…/spry/<new version>`**: read this
     file again from there, and every plugin file after it (no reload needed).
   - Tell the person to run `/reload-plugins` when done, so the other skills run the new copy.
3. **A git checkout** (`claude --plugin-dir`, or `spry.py kit install` run from a clone):
   `git -C <checkout> fetch`; behind its upstream → ask to `git pull --ff-only` first.
4. **Cannot tell** (no network, another agent) → say which version runs, and go on. Either way, the
   reply says which version this update reads.

## 1. Where the project stands

- `spry_baseline` and `spry` in `spry/spry.config.json`: the last changelog entry considered, and
  the version vendored.
- `spry/process/local/`: the project's overlays on spry's process files and templates, one a section;
  `spry/knowledge/process-changes.md` says why each was made — **these are kept**.
- `python3 <plugin>/tool/spry.py kit vendor --diff --root .`: which files differ from the plugin's.

## 2. What spry gained

Every entry after `spry_baseline`, from the plugin root §0 settled: `<plugin>/changelog/0.x.md` first
when the baseline is one of its entries (CH-1 to CH-120), then `<plugin>/CHANGELOG.md`, by release.
None → say so, offer `vendor --diff`'s output if anything differs anyway, and stop.

## 3. Check each entry before asking

For each entry, read the files it touches in the plugin and in the project, and decide:

| Finding | Means |
|---|---|
| `clean` | it changes no section the project has an overlay on — `vendor --update` takes it (§5) |
| `local change` | an overlay sits on a section it changes — the person rereads that overlay (§5) |
| `already here` | the project already does this (it may have contributed it) |
| `conflicts` | it contradicts a local change — the person decides which wins |

## 4. Offer, then ask

- One `[Note]` per entry: what it changes here, in the project's names and paths, not the changelog's.
- A release's *Taken with the tool* entries, and each `clean` one with no choice and no `Migrate`:
  one `[Note]` for them all and no ask — §5 takes them; §6 records them as `taken` rows.
- One numbered ask per entry not `already here`: `a` take as is · `b` take adapted (say how) ·
  `c` skip (say what is lost). One `(recommended)`.
- The person may answer for a group: "skip everything about CI".

## 5. Port what was chosen

- **Process files and templates**, with the plugin's tool (`python3 <plugin>/tool/spry.py --root .`):
  first, for each change the person skips, `overlay capture <file> --section "<section>"` keeps the
  project's section. Then `vendor --update`, which takes each add-on in `addons` too: a file nobody
  edited is taken whole, one with overlays built again on the plugin's copy. An overlay on a section
  the plugin changed is shown with the change: edit it with the person, then `spry.py kit overlay rebase
  <file> "<section>"`. A file edited in place is kept: `python3 spry/tool/spry.py kit overlay capture
  <file>`, then `vendor --update` again. No `spry/process/.vendored.json` (before overlays): merge by hand.
- **Tool:** `python3 <plugin>/tool/spry.py --root . kit patch apply` puts the new tool in place and merges
  the project's patches (`spry/tool/patches/`) back. Show each verdict. On a conflict: redo the patch
  with the person, then `--continue`; or `--drop` it on a yes.
- **Documents written from a template** change only if the entry's `Migrate` says so — then migrate
  each, and show the list.
- **Adapt, never transplant:** the project's paths, commands, IDs and words.
- Never renumber the project's IDs, rename its folders, or drop a local change without a yes.

## 6. Verify and record

1. `python3 spry/tool/spry.py check` and `index`; fix what they report.
2. Set `spry_baseline` to the last entry considered, and `spry` to the plugin's version.
3. One row per entry in `process-changes.md`: `taken CH-n`, `adapted CH-n` (how), `skipped CH-n` (why).
4. Commit `chore(spry): update to <version>` after asking — through a pull request with a team.
