---
title: Checks for S-<n> · <story title>
audience: 4
---
# Checks · S-<n> · <story title>

<!-- guide: Reader: QA. Audience 4/10 — screens, fields, messages; nothing internal. Scenarios are written by /spry-qa:test-scenarios, the QA add-on's; the log is appended to by whoever runs them. A `pass` row proves the criteria its scenario covers when no automated test does. What you should see comes from the story, its feature's rules and the glossary — never from the code. A tester has what a user has — for most products a browser and an account, no terminal and no database (the QA add-on's `qa.md`). A run is logged as `spry/process/testing.md` → *The check log* says. -->

## Scenarios

### Before you start

<!-- guide: optional, first: what has to be true before any scenario below can run, and who makes it true. Then the Not through the screen line: what the product cannot set up, addressed to whoever prepares the environment, never a step for the tester; delete the line when everything can be set up through the product. -->

| What is needed | Who provides it |
|---|---|
| <an account that can do the job, and what it may do> | <who, and from which part of the product> |

**Not through the screen:** <what the product cannot set up, and why>

### TS-<story>-<n> · <short name>

<!-- guide: each scenario has its own ID, TS-<story>-<n>, never reused; `python3 spry/tool/spry.py plan qa-id S-<n>` gives one to each scenario that has none. Covers: the criteria it checks — `AC-1`, `AC-1, AC-3`, or another story's `S-2/AC-2`. Type: happy path, negative, permission, another organisation, repeat, at once or boundary. Where: the part of the product, as a person would say it. Ready: yes, or no and what it waits for. Each step says what to achieve, not what to press, with the data to use; what you should see must be something you could be wrong about. A ```gherkin block (Given / When / Then) may replace the numbered steps. -->

**Covers** <AC-1> · **Type** <happy path> · **Where** <the part of the product> · **Ready** <yes>

1. <what to achieve> → <what you should see>

## Check log

<!-- guide: append only; never edit a past row. One row per scenario run: `Scenario` is its ID, and the run counts for every criterion it covers; `AC-n` there is a run of the whole criterion. `Build` is the version, commit or deploy that was tested. A `fail` says what happened in Notes, with its bug's ID. -->

| Date | Scenario | Build | By | Result | Notes |
|---|---|---|---|---|---|
