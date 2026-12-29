---
name: process-change
description: Change how this project runs spry — a rule, a template, a step — in every file it touches, recorded for a later /spry:update.
argument-hint: "[the change, in a sentence]"
disable-model-invocation: true
---

# spry — process-change

- **Procedure:** `spry/process/changing.md`. Read `chat.md` beside it.
- **The change:** `$ARGUMENTS`, or ask for it in one sentence with the problem it answers.
- **A process file or template spry ships:** never edited in place — an overlay on its section
  (`changing.md` step 5), which `/spry:update` keeps.
- **A tool change:** offer `/spry:contribute`; until it ships, an edit to `spry/tool/spry.py` is saved
  with `spry.py kit patch save` (`changing.md` step 3).
