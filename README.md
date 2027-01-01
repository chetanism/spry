# spry

> **spry** /spraɪ/ *adj.* — active and lively, even with age. As your project should be.

**Agent-first development a human team can follow.** A Claude Code plugin — usable from other
agents too — that runs a project the way an agile team already thinks about it:

- **Plan in plain words, one level at a time:** milestone → epic → feature → story. Each step is a
  short interview; each document is written for the person who reads it, not for the agent.
- **Build in slices:** a work order before any code, a conflict check against everything it could
  clash with, a draft pull request, a fresh agent's review and a close summary. A setting also has the slice's
  safeguards *falsified*, to prove its tests notice them.
- **Progress is derived, never typed:** a story is done when its slices are merged and every
  acceptance criterion is proven by a test or a QA check. The folders *are* the hierarchy, so the
  plan is browsable on GitHub by anyone.

> **Status: in use.** Two products are built with it day to day — over 2,100 slices so far.
> Used daily on TypeScript; Python has its own setup profile; Go, Rust and Ruby get the generic
> one and less from their stack — [what each stack gets](https://chetanism.github.io/spry/start/fit.html#your-stack-your-agent).
> Inspired by [writ](https://github.com/chetanism/writ).

**Documentation:** [chetanism.github.io/spry](https://chetanism.github.io/spry/) — guides, the design,
and a reference for every skill. For an assistant, one file answers the common questions:
[chetanism.github.io/spry/llms.txt](https://chetanism.github.io/spry/llms.txt).

## Install

```bash
claude plugin marketplace add chetanism/spry
claude plugin install spry@spry
cd ~/projects/your-project && claude
> /spry:init       # new project — /spry:new "<idea>" to shape a new app in one go, /spry:adopt for existing code, /spry:try to try it there first
```

**Other agents:** clone this repository, then in your project run
`python3 <clone>/plugins/spry/tool/spry.py kit install`. It lists the skills in `AGENTS.md`, which most
agents read.

## See it first

[A worked example](docs/example/README.md) — a small invented product taken from roadmap to slice.
Start at its [`spry/README.md`](docs/example/spry/README.md) and click down.

## The skills

| | |
|---|---|
| `/spry:init`, `/spry:adopt` | Set up: interview → plan, knowledge, `AGENTS.md`, CI |
| `/spry:new` | A new app from an idea: one interview → v1, its features, stories and conventions, every story ready to build |
| `/spry:try` | On an existing project, alone: four checks around each change you ask for, all in a folder git ignores |
| `/spry:build` | Builds that app story after story, feature by feature or unattended, and comes back to you to try it and merge |
| `/spry:plan <level>` | Define one milestone, epic, feature or story, in plain words, checked for conflicts |
| `/spry:slice`, `slice-open`, `slice-plan`, `slice-build`, `slice-close` | Split a story; open a slice with its work order — or plan and build it in separate sessions; close it with a review and, where the setting is on, falsified tests |
| `/spry:review`, `/spry:merge` | A fresh pair of eyes on a slice, a plan or any PR, posted line by line with suggested changes; merge only when green, ready and current — then check the main branch |
| `/spry:bug`, `/spry:task` | Record a bug against what it breaks; plan technical work no story asks for |
| `/spry:record` | A decision, a convention, or how an external service really behaves |
| `/spry:test-all`, `/spry:test-review` | The whole suite on purpose; tests merged into fewer with nothing they notice lost — both report only |
| `/spry:tidy` | The mess agents leave — the same code written again, tests that retest or cost more than they prove — each chosen finding a task; report only |
| `/spry:worktree` | Move this session into a worktree of its own, so several sessions build side by side |
| `/spry:compact` | A file back under its line budget, sections moved to where they belong, no fact lost |
| `/spry:pace` | Where slices' time went, read by a fresh agent that proposes what to change — a rule, a config key, a bug — and starts none until you say |
| `/spry:memory-check` | Claude Code's memory of the project checked for stale facts: keep, update or delete each, applied only on your yes |
| `/spry:process-change` | Change the process in every file it touches, kept through updates |
| `/spry:status`, `/spry:tone` | Where things stand, at your tone — or what one person built between two dates (`status work <person>`); how technical replies are for you |
| `/spry:update`, `/spry:contribute` | Take what spry gained since; offer back what your project built |
| `/spry:remove` | Leave: spry's files out on a branch of its own, your plan, knowledge and changes kept |

**Add-ons** — plugins of their own in the same marketplace, for what only some projects run; install one
and enable it in the project's `.claude/settings.json`, and its first run offers `kit addon <name>`:

| | |
|---|---|
| `/spry-qa:test-scenarios`, `/spry-qa:explore` | `spry-qa`: the steps QA follows by hand for each acceptance criterion; a seeded exploratory walk over a real, isolated instance |
| `/spry-audit:audit security`, `prelaunch` | `spry-audit`: an audit that reports and turns findings into bugs and tasks — never fixes, never deploys — each finding refuted by a new agent first and kept in a ledger |

The design and every decision behind it: [`DESIGN.md`](DESIGN.md).

## Developing spry

```bash
python3 src/build.py                          # the tool, built from its modules in src/spry/
python3 tests/test_spry.py                     # every test, in parallel
python3 plugins/spry/tool/spry.py --root docs/example check
python3 tests/test_site.py                     # the docs site
python3 -m http.server -d site                 # preview it at http://localhost:8000
```

MIT — see [LICENSE](LICENSE).
