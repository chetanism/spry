---
name: adopt
description: Put spry around an existing codebase: survey it, confirm the answers, write the plan, knowledge files, AGENTS.md and CI. Use once.
argument-hint: "[what the next piece of work is, optional]"
disable-model-invocation: true
---

# spry — adopt

Set up spry in a project that already has code. For a new project, use `/spry:init`.

- **Plugin root:** two folders above this file's folder (`…/plugins/spry`).
- **Procedure:** `<plugin root>/process/setup.md` — *Adopt — what changes* says the order. Read
  `interview.md`, `chat.md` and `writing.md` beside it first.
- **Survey first, and say what you are doing** — one `DONE` bullet per area surveyed. Run commands
  that only read; ask before running the test suite (it may be slow or need services).
- **Already set up?** If `spry/README.md` exists, stop and offer `/spry:status`.
- **After a trial** (`.spry-trial/`): its `conventions/` pages, with their `applies_to`, go to `spry/knowledge/conventions/`, and its
  `config.json` gives the test command and the checks the person kept on: offer them as the defaults, never ask again. Once setup is
  committed, say what went where and offer `… --root . trial remove --yes`.
- **Resuming:** `spry/` without `spry/README.md` is a run that stopped part-way — setup.md §0 says how
  to continue. The survey is in `spry/knowledge/codebase.md`; don't repeat what it already holds.
- **Starting point:** `$ARGUMENTS`, if given, is the next piece of work — it seeds the roadmap.
