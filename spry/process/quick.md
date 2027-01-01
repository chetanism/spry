---
title: Quick
summary: How /spry:new shapes a new app from an idea into a whole spec in one interview, and how /spry:build then builds it — feature by feature, or unattended.
audience: 7
---
# Quick

Run by `new` and `build`, for a new app that may grow: its whole v1 shaped in one pass, the one exception to
planning one level at a time. Interview rules: `interview.md`; replies: `chat.md`. The result is a
full spry project; the person says after the approval how it is built.

## Shape — `/spry:new "<idea>"`

Note the time when it starts: the commit records how long shaping took.

**Set up first, asking only what cannot be read:**

1. No git repository → offer `git init -b main`, one ask.
2. `setup.md` §0: `vendor`, the config from the template, `patch apply`, `main_branch` (`main` in a
   repository with no commits). `levels` without `epic`; `mint: local`; `ci.mode: off`, so the gate on
   each PR's head is the proof (`merging.md` step 1).
3. **The stack,** offered from the idea with a default ("a small web app: Next.js and SQLite?"). On the answer,
   `stack`, `checks`, `tests` and `falsify.runners` from `stacks/<stack>.md`, as in `setup.md` topic i, `checks.fast` with
   its `fix`.

**Then one interview,** in this order, each answer written into its file at once (`spry.py plan new …`, state `draft`):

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
   - `critical: [AC-1]`: the criteria whose break loses data, money or access, or breaks the flow in the idea's two lines. The
     agent proposes them; the approval confirms them.
6. **Out of scope:** what v1 leaves out, in the milestone, so the build does not drift into it.

**Finish:**

1. `setup.md` §3's files, without a CI workflow, `CODEOWNERS`, issue forms or `spry/README.md` (step 5 writes it);
   `knowledge/security.md` and `performance.md` say "none yet" (topics f, g).
2. The conflict check (`conflicts.md`) once, over the whole spec; its lines go in each item.
3. **One review of the whole spec:** one `spry:reviewer` agent given every item, kind plan, the roadmap's `Where we are going` as
   the milestone's parent (`reviewing.md` §3b), never one agent an item. Show its findings; apply the accepted ones.
4. **One approval:** the spec as a short page (features, stories by feature, the critical criteria, the conventions, out of
   scope), how the project starts out (as `setup.md` §4 step 2 says) and "build this?". The yes takes the milestone, every feature and every story `ready`.
5. `spry.py check`, then `spry.py plan index`; fix the errors (a glob matching no file is expected before
   the code exists). Write `spry/README.md`, last; commit `docs(plan): v1 spec`, with the trailer
   `Shaped: <minutes> min, <asks> asks, <findings> review findings, <applied> applied`.
6. **No GitHub remote** → offer `gh repo create --source . --push`, one ask: a slice opens a PR.
7. **What `init` would have asked:** team (solo), ID prefixes, constraints, security, performance, external services, CI (off), shared code, and the hooks (`setup.md` §4), each with its default.
8. **How to build it:** *Ask* below, now. *By hand* → `NEXT`: `/spry:slice <the first story nothing blocks>`.

## Build — `/spry:build`

`spry.py build` starts one session after another with nobody there, each running one slice skill, and merges each
story into its own branch, `quick/<n>`. It asks nothing, so everything is asked before.

**Ask** — in a project with no `quick` in its config, and an idea that did not say:

1. "How should I build it?", with the counts: **a.** feature by feature (recommended): it stops after each for the
   person to try and merge · **b.** unattended: all of it, tried at the end · **c.** by hand, as any project.
2. For *a* and *b*, one page with every answer filled in, from the spec or the recommendation; "go" starts it:
   - **Merging,** for *b* only: you, once, at the end (recommended) · the build, each feature whose tests all pass. Where
     a push to the main branch deploys, the second needs *deploying* to be yes: say so.
   - **Packages:** the list, what the scaffold brings and dev tools included (recommended) · any it needs.
   - **Outside services and keys:** those the spec needs. The person puts each key in the env file; name any missing.
   - **Spending money · messaging real people · publishing or deploying:** no, each · **Changing or dropping stored data:** yes, until the app holds real data.
   - **What sessions run without asking:** `auto` (recommended) · `bypassPermissions`: no checks, for an isolated machine.
   - **Telling you:** a message here for each story (recommended, `quick.updates`) · a desktop notification when it waits (`quick.notify`).
   - **How it is built:** as the config has it, read as in `setup.md` §4 step 2. Where it is not so already, offer one slice a story, the extra
     reviews by risk and falsify off (recommended: less time and cost), naming what each replaces. Kept as it is when the person says so.
   A changed criterion or a broken rule is always the person's, so it is not on the page.
3. Write it: `quick` (`spry.py config --explain quick --all` names the keys), and of `slices.story.whole`, `slices.design_review`,
   `slices.break_review` and `falsify.enabled` only what the page offered and the "go" took. Commit, push.

**Start** `spry.py build` in the background, and say the same command in a terminal outlives this chat. A session it
cannot start from here → give the terminal command. While it runs, the folder is its own: change nothing in it. To follow it: the
status line (`statusline --install`), or `build --watch` in a terminal. With `quick.updates` on, also run `spry.py build --watch --next`
in the background: it ends at the next event. Say that line and no more, then run the one it names.

**Checkpoint** — `spry.py build --status`, shown by feature, in this order:

1. **Try it:** how to start the app, then each `try:` criterion, one at a time. Each result is a row in its story's `checks.md`
   *Check log*, the scenario cell `AC-n`: `pass`, or `fail` and a bug (`proc --for bug`). Commit `docs(qa): …`, push.
2. **Decided alone:** each choice with a real alternative, one line. One turned down is a story, `ready` on their yes.
3. **Waiting on you:** each question with its options. `build --answer <item> "<answer>"`, or `--accept <item>` to let one
   marked *yours to accept* merge as it is, only on their word. Then: is the app holding real data yet? Yes → `quick.live: true`.
4. **One ask:** merge and go on · build the answers first · stop here — with the page above, for changes. On the merge,
   `build --merge`; a failed criterion does not block it. Then `build`, with `--until end` for the rest without stopping.

**Graduate** — once every story is built and merged, offered at that checkpoint, or on `/spry:build graduate`. `spry.py build --graduate` refuses
while something is left, saying what, else prints the settings the build ran with. One page, each line with a recommendation: **CI** `light`
where others will push, else `off` · reviews by risk, `rigor`, whole stories, falsify: as they are · **does the app hold real data?** Yes → its
migration paths into `slices.risk` · security and performance pages that still say "none yet": fill them now? On "go": `--graduate --yes`, the
answers, `templates/ci-light.yml` for CI, one commit shown first, `chore(spry): graduate`. From here on, `/spry:plan` and `/spry:slice`.
