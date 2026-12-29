---
title: Recording knowledge
summary: Where a decision, a convention, a pattern, a test map or an external service's behaviour goes, and how it is written so the next session finds it.
audience: 7
---
# Recording knowledge

Run by `record`. Tone: audience 7. One thing per run; ask which kind if it is not obvious.

| Kind | When | Create |
|---|---|---|
| decision | a choice was made between options, and someone will later ask why | `spry.py plan new decision --title "<the decision, as a statement>"` |
| convention | a rule about how code is written here that the code does not make obvious | `spry.py plan new convention --title "<area>"`, or a new bullet in the area's existing file |
| pattern | a shape one kind of code repeats here, shown best by one file | `spry.py plan new pattern --title "<the pattern>"` |
| test map | how one package tests: each layer, what it proves, its fixture | `spry.py plan new test-map --title "<package folder>"` |
| external | a fact about how a service we depend on behaves | `spry.py plan new external --dependency "<service>" --title "<behaviour, as a statement>"` |
| knowledge rule | a security, performance or constraint rule | a numbered rule in `security.md` / `performance.md` / `constraints.md` |

A decision's `D-n` and a pattern's `P-n` are IDs: with `mint: main`, `new` takes them on the main
branch and merges them into this one (`slicing.md` → *IDs and claims*). The rest have no number.

## Write it

- Fill every section of its template; `summary` is the one line the index shows — make it say the fact.
- **Decision:** the options not taken and why. Superseding one → a new decision; the old one's
  `state` becomes `superseded by D-<n>`.
- **Convention:** one rule per bullet, each with its why after a dash. Over the budget → split the area.
- **Convention, pattern, test map:** `applies_to` names the files it governs, as globs — `brief` lists
  it for a slice that touches them, and for every slice when it names none.
- **Pattern:** at most 15 lines — when, the `exemplar` file, the test shape, the guards; point, never copy.
- **External:** `source` is `observed` or `documented`; observed wins when they disagree — say so.
  Link the evidence.
- **Search first** (`spry.py plan related` on a draft, or `grep -ri` in `spry/knowledge/`): extend an
  existing entry rather than adding a second one about the same thing.

## AGENTS.md

Offer a line in `AGENTS.md` → `Must not` only when an agent will break the rule by default and no
tool can check it — the admission test at the top of that file. Never past its line budget: offer
what to move out instead.

## Finish

`spry.py check`; commit `docs(knowledge): <title>`. The `INDEX.md` line appears when CI regenerates
the indexes on the main branch.
