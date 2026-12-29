---
name: explore
description: Exploratory manual testing: a seeded, replayable walk over a real instance. Report only. Use when asked to manually test or smoke-test.
disable-model-invocation: true
argument-hint: "[area] [sanity | regular | deep | adversarial] [seed to replay]"
---

# spry-qa — explore

- **Taken here?** `qa` not in `addons` in `spry/spry.config.json` → take the add-on first, on a yes:
  `python3 spry/tool/spry.py kit addon qa --from <this plugin>` — two folders above this file's
  folder — then commit. The tool says no `addon`: `/spry:update` first.
- **Procedure:** `spry/process/explore.md` — `python3 spry/tool/spry.py kit proc explore`. Read `chat.md`
  beside it.
- **Instance:** `explore` in `spry/spry.config.json`. Any value still `<…>` → stop and fill it with
  the developer first; never fall back to the development instance.
- **Asks:** area, depth and seed — take any already in `$ARGUMENTS`, ask the rest in one message.
- **Report only:** findings go to the reply and `.spry/explore/<seed>/`; a defect becomes a bug
  only when the person says yes.
