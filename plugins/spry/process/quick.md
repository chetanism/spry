---
title: Quick
summary: How /spry:new shapes a new app from an idea into a whole spec in one interview, every story ready to build with the slice skills.
audience: 7
---
# Quick

Run by `new`, for a new app that may grow: its whole v1 shaped in one pass, the one exception to
planning one level at a time. Interview rules: `interview.md`; replies: `chat.md`. The result is a
full spry project: after the approval, every story is sliced and built as in any other.

## Shape — `/spry:new "<idea>"`

Note the time when it starts: the commit records how long shaping took.

**Set up first, asking only what cannot be read:**

1. No git repository → offer `git init -b main`, one ask.
2. `setup.md` §0: `vendor`, the config from the template, `patch apply`, `main_branch` (`main` in a
   repository with no commits). `levels` without `epic`; `mint: local`; `ci.mode: off`, so the gate on
   each PR's head is the proof (`merging.md` step 1).
3. **The stack,** offered from the idea with a default ("a small web app: Next.js and SQLite?"). On
   the answer, `stack`, `checks`, `tests` and `falsify` from `stacks/<stack>.md`, as in `setup.md`
   topic i, `checks.fast` with its `fix`.

**Then one interview,** in this order, each answer written into its file at once (`spry.py new …`,
state `draft`):

1. **The idea** in two lines, and who uses it → the roadmap's `Where we are going`; the glossary
   (`templates/glossary.md`), a row a role.
2. **Done when** → one milestone, titled `v1`. No epics.
3. **Features:** the list first, then how each works and its numbered rules.
4. **Conventions:** the folder layout, and a page for each module boundary with the rules that keep
   it, `knowledge/conventions/<area>.md` with its `applies_to` (`templates/convention.md`). No
   patterns yet: one is admitted from its second use.
5. **Stories** under each feature, with criteria a person can check (`planning.md` §4). In each
   story's front-matter:
   - `blocked_by: [S-2]`: the stories whose code, data or screen it builds on. Slicing follows it.
   - `areas: [catalog]`: the convention pages of step 4 it is expected to touch, by file name.
   - `critical: [AC-1]`: the criteria whose break loses data, money or access, or breaks the flow in
     the idea's two lines. The agent proposes them; the approval confirms them.
6. **Out of scope:** what v1 leaves out, in the milestone, so the build does not drift into it.

**Finish:**

1. `setup.md` §3's files, without a CI workflow, `CODEOWNERS`, issue forms or `spry/README.md`
   (step 5 writes it); `knowledge/security.md` and `performance.md` say "none yet" (topics f, g).
2. The conflict check (`conflicts.md`) once, over the whole spec; its lines go in each item.
3. **One review of the whole spec:** one `spry:reviewer` agent given every item, kind plan, the
   roadmap's `Where we are going` as the milestone's parent (`reviewing.md` §3b), never one agent an
   item. Show its findings; apply the accepted ones.
4. **One approval:** the spec as a short page (features, stories by feature, the critical criteria,
   the conventions, out of scope) and "build this?". The yes takes the milestone, every feature and
   every story `ready`.
5. `spry.py check`, then `spry.py index`; fix the errors (a glob matching no file is expected before
   the code exists). Write `spry/README.md`, last; commit `docs(plan): v1 spec`, with the trailer
   `Shaped: <minutes> min, <asks> asks, <findings> review findings, <applied> applied`.
6. **No GitHub remote** → offer `gh repo create --source . --push`, one ask: a slice opens a PR.
7. **What `init` would have asked:** team (solo), ID prefixes, constraints, security, performance,
   external services, CI (off), shared code, and the hooks (`setup.md` §4), each with its default.
8. `NEXT`: `/spry:slice <the first story nothing blocks>`.
