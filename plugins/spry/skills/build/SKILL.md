---
name: build
description: Build a shaped app story after story in sessions of its own, feature by feature or unattended, and hold the checkpoint where the person tries it and merges.
argument-hint: "[status | stop | end | graduate]"
disable-model-invocation: true
---

# spry — build

Builds what `/spry:new` shaped, and comes back to the person at each checkpoint.

1. **Read, then look, in one call:** `python3 spry/tool/spry.py kit proc --for build; python3 spry/tool/spry.py build --status`. The
   first is `quick.md` → *Build*, the only copy of the rules.
2. **By where it is:**
   - No `quick` in the config → *Ask*; with `graduate`, say it is done already. Nothing starts before the person says "go".
   - Building now → say what is done and what it is on, follow it again (`build --watch --next`, where `quick.updates` is on), and stop. `stop` → `spry.py build --stop`.
   - Built something the main branch does not have, or a story waits on the person → *Checkpoint*.
   - Every story built and merged, or `graduate` → *Graduate*.
   - Otherwise → *Start*. `end` → `--until end`.
3. **When it ends,** you are told: hold the *Checkpoint*. It ended with a `✗` → say why first.
4. **Never** merge into the main branch, accept a story set aside or answer its question without the person's word for it.
