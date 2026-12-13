---
title: TypeScript / Node
module: ts
summary: Test commands, parallelism, falsify runners and deploy exclusion for a TypeScript or Node project.
audience: 8
---
# TypeScript / Node

| Config key | Vitest | Jest |
|---|---|---|
| `tests.match` | `["**/*.test.ts", "**/*.test.tsx"]` | same |
| `tests.affected` | `vitest run --changed origin/main` | `jest --changedSince=origin/main` |
| `tests.retry` | `vitest run --changed origin/main --no-file-parallelism` | `jest --changedSince=origin/main --runInBand` |
| `tests.all` | `vitest run` (threads by default) | `jest --maxWorkers=50%` |
| `tests.junit` | `reports/junit.xml` — the runner writes it with `--reporter=junit --outputFile=reports/junit.xml` | the file `jest-junit` writes (`JEST_JUNIT_OUTPUT_FILE`) |
| `tests.list` | `vitest list {files}` | `jest --listTests {files}` lists files only: leave it empty |
| falsify runner | `vitest run --bail 1 {files}`, `named` the same with `-t {names}` | `jest --bail {files}`, `named` with `-t {names}` |
| each runner's coverage | `coverage` the runner's command with `--coverage --coverage.reporter=lcov`, `coverage_named` the same with `-t {names}`, `lcov` `coverage/lcov.info` from the runner's folder (`@vitest/coverage-v8`) | `coverage` with `--coverage --coverageReporters=lcov`, `coverage_named` with `-t {names}`, `coverage/lcov.info` |
| `checks.fast` | format `prettier --check .`, `fix` `prettier --write --ignore-unknown {files}` · lint `eslint . --cache` · types `tsc --noEmit` | same |

- **Fast checks** run before any test, in `spry.py gate` and in CI. Use the project's own tools
  if it has others (Biome, oxlint, oxfmt). In a Turborepo, filter them like the tests:
  `turbo run lint typecheck --filter=...[origin/main]`.
- **Test names** carry the citation in the title string: `test("S-1/AC-2 refuses a fifth book", …)`.
  A citation in a comment proves nothing.

- **Monorepo:** with Turborepo, `turbo run test --filter=...[origin/main]` runs only changed packages
  and their dependents; set `cwd: package` on falsify runners. `tests.retry` is the same command with
  `--concurrency=1`: Turbo's cache skips the packages that passed, so only the timed-out one re-runs.
- **Integration tests** on a shared database: their own runner entry, matched by
  `**/*.integration.test.ts`, run serially (`--pool=forks --poolOptions.forks.singleFork`), with
  `"parallel": false` so falsify never runs two of them at once.
- **Parallel falsify** shares `node_modules` into each worktree, and turns pnpm's
  `verify-deps-before-run` off there. Generated code outside it (a Prisma client in
  `src/generated`, a build output tests import) goes in `falsify.share`. Integration tests can run
  in parallel too: `falsify.setup` creates and migrates slot `$SPRY_FALSIFY_SLOT`'s database, and
  the tests read the slot's database name and port from it.
- **Deploy exclusion:** add `spry/` to `.dockerignore`; with a bundler, nothing reads `spry/` anyway.
- **CI setup steps:** `actions/setup-node` with the `.nvmrc` version; `pnpm install --frozen-lockfile`
  (or the project's manager) with its cache.

## Upkeep tools

Checks that keep mess out cost no tokens until they fail (`tidying.md`). Each goes in
`checks.fast`, and each holds the line where the code is today — a count or a share as a ceiling —
so turning it on never turns the gate red; lower the ceiling as tidy tasks land.

| Tool | Finds | Entry in `checks.fast` |
|---|---|---|
| knip | exports, files and dependencies nothing uses | `knip --max-issues <today's count>`. An **app**: its entry files in `knip.json`. A **library**: its exports are its interface — `knip --include files,dependencies` |
| jscpd | blocks copied between files | `jscpd src --min-lines 8 --threshold <today's %>` (`.jscpd.json` for the paths) |
| ESLint `no-restricted-syntax` | a helper written again: `FunctionDeclaration[id.name='isRecord']` | added by the tidy task that merges the copies, once none is left |

Lint already keeps `console.*`, `process.env` and skipped tests out in most projects; keep them.
