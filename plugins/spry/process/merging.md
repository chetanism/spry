---
title: Merging
summary: How a closed slice's pull request is merged — never red, never stale, never without a yes.
audience: 8
---
# Merging

Run by `merge`; reviewing is `reviewing.md`. Tone: audience 8. The pull request's slice is found
from the argument (`SL-n` or a PR number), or from the current branch's `open` / `closed` slice.

## Merge — `/spry:merge`

**Every step, every time.** Each exists because skipping it once went wrong.

**The tool runs them**, so the agent reads one report instead of running each command:

- `python3 spry/tool/spry.py slice merge-ready <n>` — steps 1–5 on the PR's branch: one `✓`, `!` or `✗` line
  each, a stale PR body refreshed, and — under `ci.mode` light or off, or when CI never ran — the gate on the PR's head. It ends with
  the ask for step 6 and the command for step 7. `✗` → stop and say what it says; never work round it.
  **Checks still pending** → `merge-ready <n> --wait`, run in the background: it waits on this
  machine (up to 30 minutes; `--wait <min>`) and reports once — never `gh pr checks`, `sleep` or a
  wake-up loop, each look of which re-reads the whole session.
  **A `… this session carries` line** → stop before the ask: `[Run] /clear`, then `/spry:merge <n>`.
- Step 6 is the agent's: the ask, with every `!` line as something the person accepts, and the choices taken alone; none when covered (step 6).
- `python3 spry/tool/spry.py slice merge-finish <n>` — on the yes, steps 7–8, with `--ci-local "<reason>"`
  exactly as `merge-ready` printed it. It re-checks the checks and `merge-check` first and refuses
  what `merge-ready` would. Report from its output; a `✗` line there is said at once.
- A PR no slice names (a plan PR), or no `gh`: the steps below by hand.

1. **Checks are green:** `gh pr checks <n>`. Red → stop and say which. Pending → wait (`gh pr checks
   <n> --watch`, one call), or stop and say so. **Never merge a red or pending PR.** Nothing on the platform may stop it, so this step is
   the only guard.
   - **`ci.mode` light or off:** CI runs no tests, so **the gate on the PR's head is the proof** — the
     branch checked out, the tree clean, `git rev-parse HEAD` equal to `headRefOid`: `spry.py check --base
     origin/<main>`, then `spry.py gate --no-pull` (a green stamp for this exact code counts). Red → stop.
   - **Under `full`, a check that never ran is not green, and not red:** its jobs failed with no step run
     (`gh run view <run> --json jobs -q '.jobs[] | [.name, .conclusion, (.steps | length)]'` shows `0`), or
     the PR has no checks though the repository has CI. The gate stands in as above; green → carry `CI did
     not run (<reason>); gate green locally` to step 6, and `--ci-local "<reason>"` to `merge-message`.
   - Never from memory: each merge looks at its own checks. CI that was down yesterday may be up.
2. **The slice is ready:** on the PR's branch,
   `python3 spry/tool/spry.py slice merge-check SL-<n> --base origin/<main>`.
   `✗` → stop and say what to do. `!` → say it, and carry it to step 6. It blocks when:
   - a control the diff adds has no falsify row — the agent never leaves one out;
   - a slice built in steps has a step with no commit, one committed twice or out of order, code
     committed without a `Step:` trailer, or a fixup not folded in (`step SL-<n> --squash`);
   - the branch changes a criterion and code together, and the slice has no
     `criteria_approved_by: <name>` from the story's owner. Show them the old and new text; only
     their yes, in their words, puts that line in — never the agent's judgement.
3. **The PR body is the slice file's:** `spry.py slice pr-body SL-<n> --base origin/<main>` against
   `gh pr view <n> --json body`; refresh it with `gh pr edit <n> --body-file -` when they differ.
4. **Approval:** with a team configured, `gh pr view <n> --json reviewDecision` is `APPROVED`. Solo
   projects skip this. A PR whose author is in `team.approval.exempt` needs none; with
   `team.approval.missing: "warn"`, a missing approval is a `!` carried to step 6. Changes requested blocks either way.
5. **The base has not moved under it:** `git fetch`; if the main branch gained commits since the
   branch was cut and they touch any file this PR touches (`git diff --name-only`), the PR's green
   checks are against an old base — ask to rebase, push, and start again at step 1.
   - **No ID taken twice:** `spry.py check --base origin/<main>` names an ID the branch and the main
     branch each added for something else. With `mint: main` this cannot happen; with `local` it can,
     and CI may not have run, so this step looks every time. Found → the branch renames its item
     (`next <type>` after merging the main branch in) and every place it is cited, then step 1 again.
6. **Ask:** one line — what merges, the trailer it carries — and each `!` item as something the person
   accepts: a survivor or skipped control with its reason, a criterion with no test, a criterion
   changed under its tests or scenarios, CI that did not run, a slice over its size cap, a test that
   may have loosened — its lines shown, never waived by an approval. Then the choices taken alone
   that `merge-ready` lists, one line each, for the person to veto. A shape the next slice in these
   files should repeat, with this PR's code as its exemplar, is offered on its own line as a pattern
   (a pattern: `proc --for record`), never written unasked. Merge only on a yes given in this conversation, for this PR.
   - **`merge.ask: "full"`** covers a light slice whose close review left nothing for a person: `merge-ready`
     prints `✓ covered by merge.ask full — no ask`; `merge-finish <n> --unasked` checks again and adds
     `Merged-by: merge.ask full`. A `!` or `✗` after it stops unasked merges, and shows in every ask, until the person reads `status --daily` and marks it `--seen` — never the agent.
   - **Already answered** when the person chose *fix, then merge* in a review of this PR
   (`reviewing.md` §5a) and every `!` here, and every choice taken alone, was in that review's
   report. Anything new — a `!` the report did not name, CI that did not run — is asked, as above.
7. **Merge** (`merge-finish`): first note the PR's head, `head=$(gh pr view <n> --json headRefOid -q .headRefOid)`,
   for step 8. Squash, with the commit from `spry.py slice merge-message SL-<n>` — its subject as
   `--subject`, the rest as `--body`; the `Slice:` trailer lives in the commit, because a squash
   keeps nothing else. `gh pr merge <n> --squash --subject "…" --body "…" --match-head-commit "$head"`, then
   `git push origin --delete <branch>` — a local `--delete-branch` fails in a worktree, where the
   main checkout holds `<main>`.
8. **After the merge** (`merge-finish`):
   - `git checkout <main> && git pull --ff-only && git fetch --prune`; delete the local branch with
     `git branch -D` (a squash merge makes `-d` refuse). Another worktree holds `<main>` → instead of the
     checkout and each pull, in a worktree spry made `python3 spry/tool/spry.py worktree home`, in any other
     `git fetch origin <main> && git checkout --detach origin/<main>`: this tree is at the main branch's head,
     and the next claim starts there. Name the other worktree, and leave it as it is.
     The steps below run here; a push to `<main>` is `git push origin HEAD:<main>`.
   - **Did the main branch move under it?** `python3 spry/tool/spry.py kit changed --base "$head"`
     compares the PR's head with the main branch as it is now.
     - `code=false`: the main branch's code is exactly what the PR's checks passed — the only
       commits it gained were documents. **Run nothing**, and say so in the report.
     - `code=true`: it gained code the PR's checks never saw, and a PR green against its base can
       be red against the main branch it landed on. **Wait for CI on the main branch** — it runs
       the full suite there; never run it again here.
       `gh run list --branch <main> --commit $(git rev-parse HEAD) --json databaseId`, then
       `gh run watch <id> --exit-status`. No CI on push, `ci.mode` light or off, or CI that cannot run → offer
       the full suite once (`/spry:test-all`), and say why. Red → say so at once, and offer a bug or a revert — never
       leave it.
   - **The progress tables:** with `ci.index: daily`, CI refreshes them once a day — nothing to do;
     `backlog`, `status` and `serve` read the plan live. Under `ci.mode: off`, or with `ci.index` unset
     or `merge` (a workflow with no daily job): `git pull --ff-only`, then `python3
     spry/tool/spry.py plan index --check`. Up to date → nothing to do. Stale while a CI run on `<main>` is
     going → wait for it, pull, look again. Stale → `python3 spry/tool/spry.py plan index`, commit only the files it
     names as `chore(spry): refresh progress after #<n> [skip ci]`, and push to `<main>`. Push
     refused as not a fast-forward — someone merged meanwhile → `git fetch`,
     `git reset --keep origin/<main>`, and start this bullet again, up to three times. Refused for
     any other reason — a protected branch → `git reset --keep origin/<main>`, stop, and say the
     tables stay stale until CI runs.
   - **Request issues:** `python3 spry/tool/spry.py plan issues --sync` — an issue the merged work came
     from shows its new stage (`planning.md` → *From a GitHub issue*). It changes only what is out of
     step, so CI's own run afterwards changes nothing. Nothing names an issue → it says so; go on.
   - Report: what merged; what is unblocked now (items whose `blocked_by` named this slice or its
     parent, and the next `planned` slice); each `!` from step 2 as a `[Test]` for QA.
9. **Never:** force-push the main branch, merge with `--admin` to skip checks, or merge a PR the
   person has not named — but one `merge.ask: "full"` covers; none in a session with nobody at the keyboard (`SPRY_RUN`).
