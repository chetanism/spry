---
title: Trying spry
summary: How /spry:try starts a trial on an existing project, what each change goes through while it lasts, and how it ends — in a private folder git never sees.
audience: 6
---
# Trying spry

One person tries spry on a project that has not adopted it. All spry writes for itself is in `.spry-trial/`, which ignores
itself. Never write a plan, an ID, a hook, a CI file or a line of `AGENTS.md` for a trial. `trial` below is
`python3 <plugin root>/tool/spry.py trial`. Replies: plain words, as this person talks; none of spry's own terms.

## Start

1. **Read, never ask, what can be read:** stack, package manager, the command that runs the tests, the remote. Say it in two lines.
2. **One page,** every answer filled in; "go" takes it, and "no review" or "not sure" is an answer:
   - *Plan first:* a short plan to approve before code. · *Follow the project:* its nearest similar file, and what is learned about its style.
   - *Tests:* one for each change, like theirs; code no test covers gets one for what it does today, first.
   - *Review:* a second agent reads the diff before they do.
   - All four on (recommended). Each uses more of their Claude plan than plain Claude; how much is not measured, so give no figure.
3. **On "go":** `trial init --test "<command>"`, with `--off <plan|follow|tests|review>` for each they turned down.
4. **Learn one area,** with *follow* on: ask where they will work first, with a guess. Read 5–10 files of it. Keep only what is
   unusual, opinionated or repeated, at most eight rules, never what any developer of the language would do. Show them, each with your guess at why; write what
   they keep to `.spry-trial/conventions/<area>.md`: front matter `applies_to: [<glob>]`, then a bullet each, `<rule> — <why>`.
5. Show `trial card`, and end with: ask for any change, in your own words.

## A change

For a change to what the code does. A typo, a comment or a question is done as in any session. Skip each step whose check is off.

1. `trial brief <the files it will touch>`; `--also` when more turn up. It prints the checks on, the test command and the conventions.
2. **Follow:** open the nearest similar file and its test, and write like them. Two are as near → ask which, with your guess.
3. **Plan:** in the chat, at most ten lines: what will be different, the files, how it is tested, and one to three lines
   on what must keep working. Wait for the yes, then save it as `.spry-trial/plans/<date>-<slug>.md`.
4. **Tests:** behaviour about to change that no test covers gets a test of what it does today, right or wrong, which passes before the
   change. Then a test for the change, shaped and named like theirs: no ID, no word of spry. Run those files, not the whole suite.
5. **Build,** no wider than what was asked.
6. **Review:** a new `spry:reviewer` agent, given only this: *a trial's change; run `<trial> review <the files changed>`*, the command
   in full, with `--base <commit>` once something is committed. A `!` line in what it
   reports names a path missing from the diff: settle it first. Open the line of each finding before believing it. Fix what holds, run the tests
   again, and tell the person what was found, in their words. One round.
7. `trial done "<what changed>" --tests <added> --found <held> --fixed <n>`; pass on the card when it prints one.

Commits, branches and pull requests are as the project does them, when the person asks. Nothing in them mentions spry.

## For the reviewer

Read-only. The diff is below, new files included; open a file for what it does not show.

- A `!` line above the diff names what is not in it: report it, and open the file.
- Try to break it first, as *Break it* says. Then: does it do only what it seems meant to; does each behaviour it changed have a test
  that would fail without it; does it read like the files beside it; inputs, permissions, secrets, data deleted or migrated.
- Report each finding as `path:line`, `Blocker`, `Should` or `Nit`, what is wrong and the fix. Drop what you cannot point at. None is a result.

## The end

- **`/spry:try` again:** `trial card`, then what they want changed ("turn on review"): `trial init --on <check>` or `--off <check>`. Another area → *Start* 4.
- **Leave:** `/spry:remove`. Their code and tests stay.
- **Adopt:** `/spry:adopt` takes the conventions, the test command and the checks they kept, then offers to delete the folder.
