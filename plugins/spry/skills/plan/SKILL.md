---
name: plan
description: Define one milestone, epic, feature or story with the product owner — never the level below it. Use to plan a level.
argument-hint: "<milestone|epic|feature|story> [#issue] [parent ID, or an ID to continue] [title]"
---

# spry — plan

- **Level:** the first word of `$ARGUMENTS`, or the level of an ID given to continue; none → ask
  which, naming the levels in `levels` in `spry/spry.config.json`.
- **Procedure:** `spry/process/planning.md`, at that level. Read it, and `interview.md`,
  `conflicts.md`, `chat.md` and `writing.md` beside it, before the first question.
- **Template:** `spry/process/templates/<level>.md` — its `audience` sets the tone of the document
  and of this conversation.
- **Parent** (`planning.md` §1): a milestone has none — with no title, ask for its outcome in one
  sentence and offer the roadmap's `Later` lines; an epic's is a milestone, a feature's an epic (or a
  milestone when `levels` has no epic), a story's a feature. Not in `$ARGUMENTS` → list them and ask.
- **Several named at once,** or a feature's stories → agree the titles, create the drafts in one
  `spry.py plan new` (`planning.md` §3), then define each in turn.
- **A feature's rules** are numbered `R-1…` so stories can cite them, one rule per line. **A story's
  criteria:** `planning.md` §4; offer QA's view: "how would you check this by hand?"
- **`slices.story.whole` on?** A story ends with its one slice, written before the review:
  `python3 spry/tool/spry.py kit proc whole Plan`.
- **From a GitHub issue** (`#<n>` in `$ARGUMENTS`): read it and its discussion first, and link the
  item to it — `planning.md` → *From a GitHub issue*.
- **No spry here?** If `spry/spry.config.json` is missing, stop and offer `/spry:init` or
  `/spry:adopt`.
