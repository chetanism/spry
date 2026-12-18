---
name: test-scenarios
description: Write the steps QA follows by hand to check each acceptance criterion of a story, into its checks file.
disable-model-invocation: true
argument-hint: "<story ID>"
---

# spry-qa — test-scenarios

- **Taken here?** `qa` not in `addons` in `spry/spry.config.json` → take the add-on first, on a yes:
  `python3 spry/tool/spry.py kit addon qa --from <this plugin>` — two folders above this file's
  folder — then commit. The tool says no `addon`: `/spry:update` first.
- **Procedure:** `spry/process/qa.md`. Read `chat.md` and `writing.md` beside it.
- **Template:** `spry/process/templates/checks.md` — audience 4.
- **Story:** `$ARGUMENTS`; without one, list ready stories with no `checks.md` and ask.
- Extend an existing `checks.md`; never rewrite or reorder its check log.
