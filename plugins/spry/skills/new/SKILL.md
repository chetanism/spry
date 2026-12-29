---
name: new
description: Shape a new app from an idea into a whole spec in one interview (v1, features, stories, conventions), every story ready to build. Use once.
argument-hint: "<the idea, in a line or two>"
disable-model-invocation: true
---

# spry — new

Shape a new app from an idea in one interview; then ask how to build it, and start (`/spry:build`).
For spry's full set-up interview use `/spry:init`; for existing code, `/spry:adopt`.

- **Plugin root:** two folders above this file's folder (`…/plugins/spry`).
- **Procedure:** `<plugin root>/process/quick.md`. Read it, and `interview.md`, `setup.md`,
  `planning.md`, `conflicts.md`, `reviewing.md`, `chat.md` and `writing.md` beside it, before the
  first question.
- **Already set up?** If `spry/README.md` exists, stop: say so, and offer `/spry:status`.
- **Resuming:** `spry/` without `spry/README.md` is a run that stopped part-way: read what was
  written and continue from the first step with nothing written.
- **Existing code?** Source files beyond a README or a starter template → stop, and offer `/spry:adopt`, or `/spry:try` to see it on one change first.
- **The idea:** `$ARGUMENTS`; otherwise ask for it.
