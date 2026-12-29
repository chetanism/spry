---
name: try
description: Try spry on an existing project, alone and with nothing committed: four checks around each change, in a folder git ignores. Use to start a trial, change it or see its report card.
argument-hint: "[what to change first, optional]"
disable-model-invocation: true
---

# spry — try

- **Plugin root:** two folders above this file's folder (`…/plugins/spry`). Run its `tool/spry.py`: a trial has no copy of its own.
- **Procedure:** `<plugin root>/process/trial.md`, the only copy of the rules. Nothing else needs reading.

1. **Where it is:** `spry/spry.config.json` here → the project has spry: say so, offer `/spry:status`, and `/spry:remove` for a `.spry-trial/`
   left from before. `.spry-trial/` alone → *The end*, first bullet. No code yet → offer `/spry:new "<idea>"`. Otherwise → *Start*.
2. **`$ARGUMENTS`,** if given, is the first change: it names the area to learn, and *A change* follows once the trial is started.
