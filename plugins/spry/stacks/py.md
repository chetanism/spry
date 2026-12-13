---
title: Python
module: py
summary: Test commands, parallelism, falsify runners and deploy exclusion for a Python project.
audience: 8
---
# Python

| Config key | pytest |
|---|---|
| `tests.match` | `["**/test_*.py", "**/*_test.py"]` |
| `tests.affected` | `pytest --testmon` (pytest-testmon) |
| `tests.retry` | `pytest --lf -p no:xdist` — only the tests that failed, one at a time |
| `tests.all` | `pytest -n auto` (pytest-xdist) |
| `tests.junit` | `reports/junit.xml` — the runner writes it with `--junitxml=reports/junit.xml` |
| `tests.list` | `pytest --collect-only -q {files}` |
| falsify runner | `pytest -x -q {files}`; no `named`: `-k` takes no regular expression |
| each runner's coverage | `coverage` `pytest -q {files} --cov=. --cov-report=lcov:coverage/lcov.info` (pytest-cov), `lcov` `coverage/lcov.info` from the runner's folder |
| `checks.fast` | format `ruff format --check .`, `fix` `ruff format .` · lint `ruff check .` · types `mypy .` (if typed) |

- Tests cite criteria in a string: the docstring or a `@pytest.mark.parametrize` id containing
  `S-1/AC-1`. A function name (`def test_S_1_AC_1_lends…`) cannot hold it, and a `#` comment proves
  nothing.
- **Integration tests** on a shared database: separate runner, `-p no:xdist`, and
  `"parallel": false` so falsify never runs two of them at once.
- **Parallel falsify** shares `.venv` / `venv` into each worktree; a virtualenv elsewhere goes in
  `falsify.share`. Integration tests can run in parallel too: `falsify.setup` creates and migrates
  slot `$SPRY_FALSIFY_SLOT`'s database, and the tests read its name from it.
- **Deploy exclusion:** `spry/` in `.dockerignore`; exclude it from the package in `pyproject.toml`.
- **CI setup steps:** `actions/setup-python`; install with the project's tool and its cache.

## Upkeep tools

Checks that keep mess out cost no tokens until they fail (`tidying.md`). Each goes in
`checks.fast`, and each holds the line where the code is today, so turning it on never turns the
gate red; tighten it as tidy tasks land.

| Tool | Finds | Entry in `checks.fast` |
|---|---|---|
| vulture | functions, classes and variables nothing uses | `vulture src whitelist.py --min-confidence 80`, today's findings in `whitelist.py` (`--make-whitelist`). A **library**: its public names go in the whitelist too |
| jscpd | blocks copied between files | `jscpd src --min-lines 8 --threshold <today's %>` |
| deptry | dependencies nothing imports, imports nothing declares | `deptry .` |
| ruff `TID251` | a local copy imported where the shared one should be | `banned-api` in `pyproject.toml`, added by the tidy task that merges the copies |
