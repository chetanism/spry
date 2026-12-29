# AGENTS.md

<!-- guide: Always loaded by every agent, every session. Budget: 150 lines, enforced by `spry check`. Written by /spry:init; changed only through /spry:process-change or /spry:record. -->

**Admission test.** A line stays here only if it is a **pointer** (where something lives), a **rule an
agent breaks by default**, or a **rule that cannot be checked by a tool**. Everything else goes to
`spry/knowledge/` and is linked from its `INDEX.md`.

## Project

- <one line: what the product is, for whom>
- Stack: <languages, frameworks, database>
- Plan and status: `spry/plan/` · `python3 spry/tool/spry.py status`
- Config: `spry/spry.config.json` — inside `spry/`, not at the repository root

## How work is done

- Follow `spry/process/` — chat (`chat.md`), writing (`writing.md`), conflict check (`conflicts.md`).
- Work arrives as a slice: `/spry:slice-open` before any code, `/spry:slice-close` before merge.
- Start from this file and the work order; open a process file only when a step names it, and
  search before planning or coding: `python3 spry/tool/spry.py plan find "<words>"`.
- Use the words in `spry/knowledge/glossary.md`; never their banned synonyms.

## Replies

- Bullets under `BLOCKED` · `DONE` · `NEXT` · `FYI` · `ASK`; no preamble or recap.
- `[Past-tense]` tags for what you did, `[To-do]` tags for what the user should do.
- Asks numbered, options lettered, one `(recommended)` — on the merits, never the agent's convenience.
  A new dependency, a migration, more work or an approval needed is a cost to state, never by
  itself a reason against an option.
- Tone from the audience of the document in hand, or `.spry/tone`.

## Commands

- Each change while building: `python3 spry/tool/spry.py gate --fast` — check and fast checks, no
  tests
- At close, and whenever tests are wanted: `python3 spry/tool/spry.py gate` — check, fast checks,
  affected tests; skipped while only documents changed
- Never run the full suite; CI does, and `/spry:test-all` when asked
- Check the process: `python3 spry/tool/spry.py check`

## Must not

<!-- guide: rules an agent breaks by default, each with a pointer to the why. Start empty; add only after a real miss. -->

## Where things are

- Conventions: `spry/knowledge/conventions/INDEX.md`
- Decisions: `spry/knowledge/decisions/INDEX.md`
- External services: `spry/knowledge/external/`
- Security · performance: `spry/knowledge/security.md` · `spry/knowledge/performance.md`
