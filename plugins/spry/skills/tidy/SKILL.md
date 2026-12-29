---
name: tidy
description: Find the mess agents leave — the same code written again, tests that retest or cost more than they prove — since the last tidy or in one area; each chosen finding becomes a task that moves code or tests, never both. Report only. Use when asked to tidy or clean up code or tests.
disable-model-invocation: true
argument-hint: "[package, folder or feature — default: what changed since the last tidy]"
---

# spry — tidy

- **Procedure:** `spry/process/tidying.md` — print it: `python3 spry/tool/spry.py kit proc tidying`.
  Read `chat.md` beside it.
- **Scope:** `$ARGUMENTS`, else the files changed since the last run in `spry/knowledge/tidy.md`.
  Never the whole repository in one run.
- **Never** edit code or tests, or commit anything but `tidy.md` and the tasks a person chose.
- **Each task proves in one session:** a code task sized by `falsify estimate` under `tidy.falsify_cap`;
  a test merge proved by `tidy-merge`.
