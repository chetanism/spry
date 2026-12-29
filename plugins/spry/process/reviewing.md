---
title: Reviewing
summary: How a pull request — a slice, a plan document or anything else — or a plan item with no pull request is reviewed by fresh eyes, and how each finding reaches its author on the line it belongs to.
audience: 8
---
# Reviewing

Run by `review`. Tone of this file: 8. Tone of what is posted: §6.

**The reviewer is a mate, not a tool.** Every review is done by fresh eyes: an agent that did not
write what it reads and carries nothing from the session that did. Solo, it stands in for a teammate.

**It reads and comments.** It never checks a branch out, edits one, pushes, approves unless told to, or
merges; its one change is a solo plan item's accepted fixes (§5). Fixing and merging are for the session that
ran it, on the person's answer (§5a) or as `merge.ask: "full"` allows (`merging.md` step 6).

## 1. What is reviewed

The argument is a PR number, `SL-n`, or a plan item ID (`S-3`, `F-2`, `B-1` …); several are reviewed
together. With no argument, the current branch's PR.

| Kind | Known by | Checks |
|---|---|---|
| Slice | branch `sl-<n>-*`, or `SL-n` | §3a |
| Plan | every changed file is under `spry/`, and no slice file is among them | §3b |
| Other | anything else | §3c |

- A plan item with no open PR — solo, the plan is committed straight to the main branch — is read as
  it stands there. A draft still being finished (`interview.md` → *Finishing*) is read from the
  working tree: it is not committed yet.
- **The PR:** `gh pr view <n> --json number,headRefName,headRefOid,author,files,body`, and
  `gh pr diff <n>`.
- **Its files:** `git fetch origin <branch>`, then `git show origin/<branch>:<path>`. **Never check
  the branch out**: the session may be mid-slice, and a review leaves nothing behind.
- Skip what is generated: `INDEX.md` files, `spry/BACKLOG.md`, `spry/COVERAGE.md`, `spry/DONE.md`, and marker
  blocks.

## 2. Fresh eyes

- **A new agent does the review.** It is never the session that wrote the work, and never a fork of
  it. In Claude Code, that is the Agent tool with the plugin's `spry:reviewer` agent — read-only by
  its tools, and it knows how to start — one per target, run in parallel; a general-purpose agent
  where the plugin's is not installed.
- **Its prompt holds only:**
  - the target and its kind;
  - for a general-purpose agent, the command that prints its part of this file: `spry.py kit proc --for
    review-slice`, `review-plan` or `review-other` (§3). The `spry:reviewer` agent runs it unasked;
  - the output shape in §4.
- **Leave out why the work was written as it was.** That reasoning is what the review is testing.
- **A slice's reviewer starts with `spry.py slice brief SL-<n> --diff`:** the work order, the criteria in
  words, the whole diff but `checks.generated` and its checks, in one call. It opens a file only for
  what the diff does not show. Never paste the brief into its prompt — the session would pay to write it.
- **One agent for a slice of up to `slices.steps.one_reviewer` steps (3)**, a light one or one from
  before steps, started with `brief SL-<n> --diff`; above that, one per step and one for the seams,
  in parallel (§3a). `spry.py slice step SL-<n> --ranges` says which: *one reviewer reads the whole diff*. It
  also says the effort to start each at (`slices.review_effort`), and with `slices.break_review` names **one more
  agent, who only tries to break it** (§3a) from `brief SL-<n> --break`, never the work order: a reader who has
  the plan trusts it. Merge the findings, each once; `### Review` gets `- Break review: <n> found by it alone`.
- **An agent with no subagents:** ask the person to run `/spry:review <target>` in a new session.
- **One fix wave.** After the accepted fixes, one re-review by a new agent, given the findings and
  `git diff <the head reviewed> HEAD` alone: which findings still stand, and what the fixes broke.
  There is no second wave — what stands goes in the merge ask, or becomes a follow-up item. A finding
  outside the criteria the slice covers is a follow-up task or bug at once, never more tests here.

## 3. Checks

### a. Slice

Two questions, in this order: does it break for the people who use it, and is it what the work order
said, with nothing it said not to do. A work order can be wrong or silent: a fault it planned is still one.

1. **Break it,** as below, from the criteria and the diff, before weighing the plan.
2. **Plan.** Every file it named changed as described; any other is explained in `What changed`. *For the
   reviewer*, atop the PR body, says which criteria changed and what QA checks by hand.
3. **Must not.** Each linked rule still holds in the diff.
4. **Tests.**
   - Each covered criterion cited by name (`<story>/AC-<n>`), in a new test or one extended.
   - No assertion loosened: each one `merge-check` lists as removed or changed is a Blocker unless
     an equal or stronger one replaces it, or the behaviour it asserted is gone with its criterion.
   - Each asserts what the criterion's *Then* says, not something nearby.
   - A new or changed test imports a package's root for what one module of it exports, where that
     module can be imported by itself: a **Should**, naming the narrower path. A root loads it all.
5. **Falsify.** Every row reads `caught`; a `survived` or `skipped` one needs a reason you accept. Reviewed
   at close (`slicing.md` *Close* step 5), there are no rows yet: say so — the merge's ask covers them.
6. **Conventions.** The areas the diff touches (`spry/knowledge/conventions/INDEX.md`). New code
   that re-implements a helper the repository has is a **Should**, naming both paths. A tidy's
   `### Tidy exceptions`: each file's change against its reason.
7. **Demo.** Run it when it can run locally. If you did not run it, say so.

**A slice of more steps than `slices.steps.one_reviewer`** — *For the reviewer* lists them. The
scope stays one step per reviewer, and one more reads the seams between them:

- **One agent per step.** `spry.py slice step SL-<n> --ranges` prints each step's `git diff <a> <b>` — from
  the slice's branch on the remote when it is not checked out, so nothing is switched (`--head <ref>`
  names another). A step's agent gets only that diff, its step's heading, `Covers:` and plan, the
  slice's `Must not`, and the criteria the step covers. It runs checks 1, 2, 3, 4 and 6 above on its
  step alone: the plan is the step's, the tests are for the step's criteria.
- **One agent for the seams.** It gets the whole diff (the `seams` line) and the list of steps. It
  looks only at what one step relies on from another — an interface, the shape of data, an order,
  shared state, a name one step changes and another still uses — and at checks 5 and 7. It does
  not repeat what a step's reviewer would find.
- Their findings are verified and reported together (§4), each naming its step.

#### Break it

Say what you tried.
- Each value from outside — an answer, a file, a token, what a person typed: of the wrong type or
  form, empty, too large, twice, late, never. What happens, and is anyone told?
- What the change ends, blocks or hides: search the code for each other way to it — another kind of
  token, another route, a job, an open connection, a log.
- What a person typed or chose: lost, or saved after they dropped it. That, or a way left open, is
  at least a **Should**, however rare.

### b. Plan

For a milestone, epic, feature, story, bug, task or `checks.md`.

**Read first:**

- the item, its parent and the parent's parents;
- its siblings (`spry.py plan related <file>`); open siblings are read on their branches;
- `spry/knowledge/glossary.md`, the knowledge files in `always_check`, and the decisions whose
  `affects` names it or a parent;
- `planning.md` §4 and `writing.md`.

**The rule everything serves:** the parent is elaborated, never extended.

1. **Fidelity.**
   - Anything the item adds that its parent does not ask for is an extension.
   - Anything it contradicts is a conflict.
2. **What binds it.** Decisions, conventions, external behaviour, and the rules of its feature.
3. **The code, where it is already built.** An adopted project describes behaviour that exists.
   - Find the routes, screens, commands and domain code.
   - Check every sentence a tester will act on against what the product does.
   - A disagreement the item does not name is a finding.
4. **A tester will trip.**
   - A criterion breaks `planning.md` §4: not observable at audience 3, two behaviours in one, or a
     *Then* that cannot fail.
   - A precondition QA cannot set up.
   - A step the story skips.
   - A word that differs from the one on screen.
   - Two lines that contradict each other.
5. **Words.**
   - A term used but missing from the glossary, or listed in its *Don't say* column.
   - A term used differently in a sibling.
6. **Who decided.** An open question the drafter answered, or a criterion changed without its
   owner. Only the owner can make either call.
7. **Conflict check.** It is present and honest: it names the candidates `related` lists.

### c. Other

1. **Claims.** The diff does what the title and body say, and nothing they do not mention.
2. **Tests.** Every behaviour that changed has a test.
3. **Conventions.** The areas the diff touches.
4. **Risk.** Look at inputs, permissions, secrets and data that is deleted or migrated.
5. **Kind of change.** A behaviour people see, changed with no slice behind it, has no criterion to
   prove it. Report it as a `Should`, and name the slice, bug or task it should have been.

## 4. Findings

- **Each finding has:**
  - `path:line`, or a range;
  - a severity: `Blocker`, `Should` or `Nit`;
  - what is wrong, and why;
  - the replacement text, wherever the fix is wording.
- **Verify every finding before the person sees it.**
  - Open the line the finding rests on — code, plan or knowledge — and read it.
  - An agent's claim is a lead, not evidence. Drop any finding you cannot point at.
- **Report in `chat.md`'s shape:** one `[Found]` bullet per Blocker and per Should. **Nits are
  collapsed**: a count, and one list the author may apply or ignore without an ask (§5).
- **Name what the merge will ask about**, from *For the reviewer*: falsify rows not `caught` but
  those `spry/baseline.json` lists, with their reasons, criteria QA checks by hand, and `### Choices taken`. One answer can then cover them. Reviewed at close,
  there are no falsify rows yet: say the merge will ask about any that are not `caught`.
- **Ask 1** is what happens next — one choice, so one answer carries the review through:
  - a. Post, fix every Blocker and Should as found, then merge (§5a) — reviewed at close, the close
    finishes first;
  - b. Post, and fix — stop before the merge (reviewed at close, after the close finishes);
  - c. Post only;
  - d. Neither.

  Offer *a* and *b* only where this session may change the branch: a slice or plan PR that is your
  own. Recommend *a* when every fix is the finding's own suggestion or as local; *c* when a fix is a
  choice for the author or the owner. On a solo plan item with no PR, Ask 1 is whether to apply the
  fixes — all, the ones named, or none.
- **Then one ask per open question the item puts to its owner.** Each one gives the context, the
  options, and a recommendation naming what was read. The answers become comments too (§5).

## 5. Post — only on a yes

**With a PR**, post one review.

- **Event:**
  - `REQUEST_CHANGES` when there is a blocker, otherwise `COMMENT`.
  - `APPROVE` only when the person says to approve.
  - **On your own PR, only `COMMENT`.** It is your own when
    `gh pr view <n> --json author -q .author.login` equals `gh api user -q .login`. GitHub refuses
    the other events there, and solo, every PR is your own.
- **Body:** one line; then any Nits in one `<details><summary><n> Nits</summary>` list, each its
  `path:line` and fix.
- **Comments:** one inline comment per Blocker and Should; `review-check` refuses an inline Nit.
- **Build it, check it, post it:**

  ```bash
  mkdir -p .spry/review && gh pr diff <n> > .spry/review/<n>.diff
  # .spry/review/<n>.json: {commit_id: <headRefOid>, event, body, comments: [
  #   {path, line, side: "RIGHT", start_line?, start_side?: "RIGHT", body}]}
  python3 spry/tool/spry.py slice review-check .spry/review/<n>.json --diff .spry/review/<n>.diff [--own]
  gh api -X POST repos/{owner}/{repo}/pulls/<n>/reviews --input .spry/review/<n>.json
  ```

  Post only after `review-check` prints `ready to post`. It refuses:
  - a line outside the diff;
  - a suggestion that is not closed, or that changes nothing;
  - two suggestions that overlap;
  - an event GitHub refuses on your own PR.

**Rules for comments:**

- **Anchor each comment on exactly the lines its suggestion replaces**, from `start_line` to `line`.
  A posted comment cannot be moved. If the anchor is wrong, delete it
  (`gh api -X DELETE repos/{owner}/{repo}/pulls/comments/<id>`) and post it again.
- **Every comment that proposes wording carries one suggestion**, so the author can apply it in one
  click:

  ````
  ```suggestion
  the replacement lines, whole, exactly as they should read
  ```
  ````

  An empty block deletes the lines.
- **Two suggestions never overlap.** Fold one into the other, and say so in the second comment.
- **A fix that applies in several places** is posted once, on its first line, naming the others. A
  place whose wording differs gets its own comment and its own suggestion.
- **To add a line or a row**, suggest it on the line next to it: that line, plus the new one.
- **An owner's answer to an open question** goes on the question's lines. Its suggestion marks the
  question settled, with the owner's name and the date.
- **To edit a posted comment:** `PATCH .../pulls/comments/<id>`. A submitted review cannot be deleted;
  if it has to go, replace its body with a pointer.

**With no PR** (a solo plan item):

- Show each finding with its replacement text.
- On a yes — to all of them, or to the ones the person names — apply exactly those, on the main
  branch.
- Run `spry.py check`, then commit `docs(plan): <ID> review fixes`. Change nothing else.
- A draft reviewed at *Finishing*: the fixes stay in the working tree, and go out in the item's own
  commit.

## 5a. Fix, then merge — on answer *a* or *b*

The session that ran the review does this, not the reviewing agent.

1. **Get onto the branch.** Already on it → go on. Otherwise `git switch <branch>`, only with a clean
   working tree; uncommitted work here → stop and ask.
2. **Fix exactly what was accepted:** each Blocker and Should, as its finding and suggestion say;
   a Nit only when certain and local. A fix that turns out to need more than the finding said —
   another file, a design choice — is not made: stop and ask about that one.
3. **Re-run only what the fixes could change.**
   - Reviewed at close: `spry.py gate --fast`, and the slice's *What changed* when the diff moved
     from the plan. Falsify and the gate come next in the close, once, on the fixed code.
   - A PR already closed: falsify again when code changed (`merge-check` blocks a control with no
     row), then `spry.py gate`; the slice's *What changed* and the PR body when the diff did.
4. **Commit** each fix as `git commit --fixup=<its step's commit>` (`step SL-<n> --ranges`),
   folded in before the gate (`slicing.md` *Close* step 7); in a slice with no steps, or another
   PR, `fix(<SL-n>): review findings`. Then the one re-review (§2), its findings verified as in §4.
   Reviewed at close: the close pushes, at its end. Otherwise push once.
5. **Reviewed at close,** record the counts under the slice's `### Review` (`slicing.md` *Close*
   step 5) and finish the close (from *Falsify*). A draft PR reviewed before its close: stop
   there; the close runs from step 1 when the build is done. **On *a*,** then
   run `/spry:merge` — every step. The answer was its step 6 yes, for the `!` items the
   report named; anything else it finds, it asks.

## 6. How comments read

To the author, under the reviewer's name, **in the tone of the reviewed document's `audience`** (`chat.md`):
a story PR reads in plain words; a slice PR names paths.

- **Say what is wrong:** where the product differs from the document, say so, and what it does.
- **Say why** it is that way, in one line.
- **Recommend one way, in one line:** the product or the document — which is right, and why.
- **At audience 6 or below:** no paths, function names or internals. An ID may stay, with its title.
- **Keep it short, but complete,** for a reader who does not know the code: short sentences, bullets, no hedging.

| Instead of | Write |
|---|---|
| "AC-2 is not in the feature." | "The feature never asks for this. The product does it, though: a member with an overdue book is stopped at the desk. Recommendation: keep it, and add it to the feature first." |
| "Wrong — `required` on the input." | "The page doesn't stop a blank email. The field isn't marked required, so the form sends it and the server rejects it. The sentence just needs to say so." + a suggestion |

## 7. Close

- **With a PR:** report the review's link, the number of comments, and how many carry a suggestion.
- **With a team:** name in `NEXT` who else must read it — the roles `team.review` gives for its
  paths.
- **Solo plan item:** report the commit.
