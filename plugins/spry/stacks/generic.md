---
title: Any other stack
summary: What to find out when no stack profile fits.
audience: 8
---
# Any other stack

Ask the developer for, and record in config:

- `tests.match` — globs that find test files;
- `tests.affected` — a command that runs only tests affected by the change; if the runner has none,
  run the test files beside the changed source files, and say so in `AGENTS.md`;
- `tests.retry` — the affected tests again with no parallelism, run once by `gate` when the first run
  failed on a timeout (`tests.retry_when`, default `timed out|timeout|ETIMEDOUT`); empty to never retry;
- `tests.always` — commands `gate` and CI run after the tests whenever code changed, whatever
  changed: tests that read the whole code tree (banned words, licences); empty when there are none;
- `tests.all` — every test, in parallel where the runner allows;
- `checks.fast` — format, lint and type checks, cheapest first; they run before any test; for the
  formatter also `fix`, its write-mode command, with `{files}` where a step's files go — a step's
  commit runs it when format is the only red check;
- `checks.docs` — globs for files whose change never needs a test run (default `spry/**`, `**/*.md`);
- `tests.junit` — where a JUnit XML report is written, if the runner can;
- `tests.parts` — when the suite has parts that run differently (unit, integration, end to end):
  each part's command, and whether it needs local services; leave it out when `tests.all` is all;
- `stack` — commands that check, start and stop the local services (database, queues), if any;
- `explore` — how to run a second, isolated instance for `/spry:explore`; may be left `<…>`
  until the first exploratory run, which stops and asks;
- falsify runner — runs a list of test files (`{files}`), stopping at the first failure; when
  its output is not pytest's, vitest's, jest's, mocha's, go's, cargo's, unittest's, rspec's or
  `node --test`'s, `failed` — a pattern for the line it prints when a test failed; `named`, the
  same for tests named by a regular expression (`{names}`), or empty;
- each runner's coverage — `coverage` (its command with coverage on), `coverage_named` and the
  `lcov` file it writes, from the runner's folder — so `suggest --whole` drafts only the guards the
  changed tests reached; or empty. One package: `falsify.coverage` serves every runner;
- `falsify.setup` — with `falsify.parallel` and a database or fixed port in the tests: a command
  that readies one slot (`SPRY_FALSIFY_SLOT`) — its own database, migrated — or empty;
- deploy exclusion — how `spry/` is kept out of the build;
- upkeep tools — checks for code nothing uses and for blocks copied between files, each in
  `checks.fast` with today's count as its ceiling, so the gate stays green (`jscpd` reads most
  languages: `jscpd src --min-lines 8 --threshold <today's %>`); and whether the project is an app
  or a library, whose exports are its interface.

A criterion is cited by putting `S-1/AC-1` in the string that names the test — its title, or a
docstring. A citation in a comment or in code proves nothing.
