---
title: Test scenarios
summary: How a story's acceptance criteria become the steps QA follows by hand, and how a manual check is logged.
audience: 6
---
# Test scenarios

Run by `test-scenarios`. Tone: audience 4 — the reader is QA: screens, fields, messages, nothing internal.

**A tester has what a user has.** For most products that is a browser and an account: no terminal,
no database, no server. A precondition the product cannot reach goes under *Before you start*,
addressed to whoever prepares the environment — never into a scenario.

## Write them

1. The story must be `ready`. Read it, its feature's rules, and its `Notes` (test data).
2. `python3 spry/tool/spry.py new checks --parent S-<n> --title x` creates `checks.md` from the
   template; an existing one is extended, never rewritten. Each scenario is `### TS-<story>-<n> ·
   <short name>`, its ID never reused; `python3 spry/tool/spry.py qa-id S-<n>` gives one to each
   scenario that has none, `### AC-n · …` included, keeping its name, so old log rows still read.
3. At least one scenario covers each criterion that is not dropped, in criterion order; one may cover
   several, another story's too (`S-2/AC-2`). `spry check` fails on a criterion that does not exist.
   Add a scenario for a boundary only when the criterion has one ("3 books" → also 2 and 4).
4. **Read the list back first**, one line per scenario — its ID, Covers, Type and Ready — and cut it
   with QA before writing any steps. A session nobody finishes is not coverage.
5. **Before you start**, first, when the scenarios need anything: *What is needed | Who provides it*
   — accounts and what each may do, data that must exist, equipment, a second browser — then the
   **Not through the screen** line, or no line when everything can be set up through the product.
   Scenarios that change data use their own, so they run in any order.
6. Each scenario starts with one line: `**Covers** … · **Type** … · **Where** … · **Ready** …`.
   - **Type** — `happy path`, `negative`, `permission`, `another organisation`, `repeat`, `at
     once` or `boundary`. The ways somebody gets it wrong are most of what a session is for. When a
     story's criteria give only happy paths, ask its owner for the missing criterion; never
     write a case to a guess.
   - **Where** — the part of the product, as a person would say it; never a link or a route.
   - **Ready** — `yes`, or `no` and what it waits for (a story, a slice).
7. Then numbered steps, each `<what to do> → <what you should see>`, with the exact data to use —
   or a ```` ```gherkin ```` block, `Given / When / Then`, where the team reads Gherkin; never both.
   - **Say what to achieve, not what to press.** *Lend the book to Kiran* survives a redesign;
     *press Lend* is wrong the week the button moves. No tags, slice IDs, routes or commands.
   - **What you should see** must be something you could be wrong about — never "it works". For a
     refusal, name what must **not** happen too: a refusal that half-saved the record is a bug.
   - Start from a state the tester can reach; never "assume". Each scenario stands on its own. A
     step with nothing to check stops at what to do.
8. Read them back with QA; adjust; commit `docs(qa): scenarios for S-<n>`.

## Log a check

- One row per scenario run in `## Check log`, appended, never edited:
  `| date | scenario | build | who | pass / fail | notes |`. `scenario` is its ID, and the run counts
  for every criterion it covers; `AC-n` there runs the whole criterion; `check` fails on a name no
  scenario has. A log with an `AC` column, scenarios named by name, still reads. `build` is what was
  tested: a version, a commit, a deploy.
- A `fail` names what happened in its notes; a result nobody can act on is no run.
- **The latest run of each scenario decides.** A criterion fails while the latest run of any
  scenario covering it failed — a whole-criterion row resets them all — and a `fail` un-proves it
  even where a test passes; record a bug (`/spry:bug`) and put its ID in the notes.
- **What to test next** is the QA page of `spry serve` (`/-/qa`): ready to test, failing, run again
  (built since its last pass), needs scenarios, waiting, then each ready story.
- **A criterion reworded under its scenarios:** `check --base` names each scenario and check-log row
  that relied on the old wording, in any story's `checks.md`, and is as it was where the branch
  started. Re-read them in the same PR: a scenario changed to fit is off the list, and a run logged
  since the branch started takes them all off. A warning that stays is accepted at merge.
- `## Runs under writ`, in a project adopted from writ, is a record of runs before spry. It
  proves nothing and is never appended to.
