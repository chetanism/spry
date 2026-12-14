#!/usr/bin/env python3
"""spry — the project tool. Standard library only, Python 3.10+.

    python3 spry/tool/spry.py check              # is the tree consistent? exit 1 if not
    python3 spry/tool/spry.py status [ID] [--level story | --all]
    python3 spry/tool/spry.py index [--check]    # regenerate marker blocks and INDEX.md files (CI on main)
    python3 spry/tool/spry.py index --restore origin/main   # on a branch: undo generated blocks it changed
    python3 spry/tool/spry.py coverage           # defined vs done, and what is built but not proven
    python3 spry/tool/spry.py backlog            # in progress, slices (ready, then blocked), needs slicing, needs planning
    python3 spry/tool/spry.py done               # finished stories, tasks and bugs, newest first
    python3 spry/tool/spry.py work <owner> --since <day> [--until <day>] [--json]   # what one person built
    python3 spry/tool/spry.py view [--since <commit>]   # the generated pages for this working tree → .spry/view/
    python3 spry/tool/spry.py serve [--port N] [--no-open]   # browse the plan in a browser, read-only, local only
    python3 spry/tool/spry.py hooks [--remove]   # refresh .spry/view/ after each checkout and pull
    python3 spry/tool/spry.py related <file>     # candidates for a conflict check
    python3 spry/tool/spry.py next <type>        # next free ID: milestone, story, slice, decision …
    python3 spry/tool/spry.py new <type> --parent <ID> --title "…" [--owner …]   # mint: main → ID taken on the main branch
    python3 spry/tool/spry.py qa-id <story>      # give each scenario of its checks.md that has none its TS-<story>-<n> ID
    python3 spry/tool/spry.py claim <slice> [--owner …] [--no-switch]   # take a slice, then cut its branch
    python3 spry/tool/spry.py release <slice>    # give back a claimed slice nobody is building
    python3 spry/tool/spry.py pr-body <slice ID> [--base origin/main]   # for the PR: reviewer page + work order
    python3 <plugin>/tool/spry.py vendor --root <project>   # copy process/ and the tool into a project
    python3 <plugin>/tool/spry.py vendor --diff --root <project>   # what differs from the plugin
    python3 spry/tool/spry.py scrub <file>       # private words left in text about to leave the project
    python3 spry/tool/spry.py falsify suggest <slice> [--base main]   # draft a plan from the diff
    python3 spry/tool/spry.py falsify run <plan.json> [--dry-run] [--record <slice>] [--jobs N]
    python3 spry/tool/spry.py proc <file> ["<section>" …] [--list]   # a process file, or only the sections a skill needs
    python3 spry/tool/spry.py proc --for <skill>   # everything that skill reads before it starts, in one call
    python3 spry/tool/spry.py find "<words>"     # search spry/ and AGENTS.md, best sections first
    python3 spry/tool/spry.py check --base origin/main   # also warn on criteria changed under tests or manual checks
    python3 spry/tool/spry.py codeowners [--check]       # .github/CODEOWNERS from team.review
    python3 spry/tool/spry.py tests --slowest    # from the JUnit report in tests.junit
    python3 spry/tool/spry.py draw --seed        # a fresh seed for an exploratory walk
    python3 spry/tool/spry.py draw <seed> <n> --pick < choices   # the same choice for ever, per (seed, n)
    python3 spry/tool/spry.py merge-check <slice> [--base origin/main]   # ready to merge? exit 1 if not
    python3 spry/tool/spry.py publish <slice> open|review|ready   # a slice's PR: draft opened, body refreshed, marked ready — with the commits and pushes
    python3 spry/tool/spry.py take <slice> [--for build|close] [--force]   # hold a slice's next stage: commits and pushes the claim
    python3 spry/tool/spry.py run <slice> [--answer TEXT] [--dry-run]   # plan, build and close, each in a fresh headless session; stops when one needs you, and before the merge
    python3 spry/tool/spry.py brief <slice> [--diff]   # one call: work order, criteria in words, files changed (--diff: the diff and the reviewer's checks, for a reviewer); --as <skill> adds what that skill reads first — its procedure, a plan's parent, feature and `related`, a close's rebase facts; warns when this session's context is past slices.fresh_context
    python3 spry/tool/spry.py backlog [--section NAME]… [--rows N] [--plain]   # the backlog, or only the rows asked for, links as text
    python3 spry/tool/spry.py merge-ready [<pr>|<slice>] [--wait [MIN]]   # merging.md steps 1–5 in one report, then the ask; --wait waits for pending checks here
    python3 spry/tool/spry.py merge-finish [<pr>|<slice>] [--ci-local REASON]   # on the yes: squash, main, CI there, tables, issues, unblocked
    python3 spry/tool/spry.py link <slice> [--branch B] [--pr N] [--owner [NAME]]   # set them in the slice's front-matter
    python3 spry/tool/spry.py link <item> --issue N   # the GitHub issue a plan item came from, added to its `issues:`
    python3 spry/tool/spry.py issues [--sync [--dry-run]] [--offline] [--json]   # each linked issue's stage; --sync sets labels and comments
    python3 spry/tool/spry.py issues --legacy [--close]   # issues spry once made one per slice, still open; --close closes them
    python3 spry/tool/spry.py merge-message <slice> [--ci-local REASON]   # the squash commit: subject, summary, trailers
    python3 spry/tool/spry.py gate [--force] [--fast] [--full] [--failed]   # check, fast checks, affected tests — or only the changed ones when the branch adds only tests (--full: affected anyway) — then tests.always (--fast: no tests, no stamp; --failed: only the tests the last red gate named, no stamp); skipped while no code changed
    python3 spry/tool/spry.py changed --base <ref>   # for CI: code=true when anything but docs changed
    python3 spry/tool/spry.py agent-hook <name> < payload.json   # one Claude Code hook call (hooks/hooks.json); `hooks` in the config turns each on
    python3 spry/tool/spry.py review-check <payload.json> --diff <file|-> [--own]   # would GitHub take this review?
    python3 <plugin>/tool/spry.py install [--agent generic] [--root <project>]   # the skills, for an agent that reads AGENTS.md
    python3 spry/tool/spry.py worktree list | new [name] | claim <name|index> | release [name] | home [name] | prune [--kept]

Run from anywhere inside the project, or pass --root. The project root is the nearest directory
above the current one holding `spry/spry.config.json`.

**The plan is the folder tree** under `spry/plan/`: an item is a folder named `<PREFIX>-<n>-<slug>`
holding a `README.md`; a slice is a file `SL-<n>-<slug>.md` inside its story, task or bug; tasks
sit in a `tasks/` folder and bugs in a `bugs/` folder under their parent. The path is the parent.

**Status is derived, never typed** (DESIGN.md §6). A slice is done when `closed`. A story is done
when every slice is done and every acceptance criterion is proven — by a test whose source line
contains `S-1/AC-1`, or by a `checks.md` check log reading `pass` for a scenario covering it — no
such scenario's latest run failed; a later `fail` row un-proves it, test or not. Anything above a story is done when every
counted child is.
"""

from __future__ import annotations

import argparse
import collections
import contextlib
import copy
import difflib
import filecmp
import glob
import hashlib
import io
import json
import math
import ntpath
import os
import posixpath
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from datetime import date
from dataclasses import dataclass, field, replace

VERSION = "0.125.0"
PATCHES = 0  # the local patches this copy carries (spry/tool/patches/, `patch`); 0 as spry ships it

CONTAINERS = {"tasks": "task", "bugs": "bug"}
# A repository path longer than this leaves under 60 characters for the clone's own folder on Windows.
LONG_PATH = 200

PLAN_STATES = {"draft", "ready", "dropped"}
SLICE_STATES = {"planned", "open", "closed", "dropped"}
PLURAL = {"milestone": "milestones", "epic": "epics", "feature": "features", "story": "stories",
          "slice": "slices", "task": "tasks", "bug": "bugs"}
HTML_TAGS = {"br", "details", "summary", "sub", "sup", "kbd", "img", "a", "b", "i", "em", "strong",
             "p", "div", "span", "code", "pre", "table", "tr", "td", "th", "ul", "li", "ol", "hr"}
STOPWORDS = set("""about above after again against also because been before being below between
both cannot could does doing down during each from further have having here hers herself himself
into itself just more most must never only other ought ours same should some such than that their
theirs them then there these they this those through under until very were what when where which
while whom will with would your yours that this from with have will been each them when then than
into only also what shows show""".split())

CHECKED_LINE = re.compile(r"^\s*-\s*Checked \d{4}-\d{2}-\d{2} against: \S")
OPEN_FINDING = re.compile(r"(→|->)\s*open\b")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
SCENARIO_ACS = re.compile(r"(AC-\d+(?:\s*,\s*AC-\d+)*)\b")   # `### AC-1, AC-3 · …` checks both
PLACEHOLDER = re.compile(r"<([a-zA-Z][a-zA-Z0-9 ,/|.'_-]*)>")
FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SCALAR_KEYS = {"id", "title", "summary", "state", "owner", "planned_by", "closed_by", "audience", "branch", "pr", "issue", "closed", "rigor", "tidy"}
# A citation on a comment line proves nothing: only a test's name says what the test checks.
COMMENT_LINE = re.compile(r"^\s*(#|//|/\*|\*|--|;|<!--)")




# ---------------------------------------------------------------- commands

@dataclass
class Command:
    help: str
    args: object  # adds the command's arguments to its parser, or None
    run: object  # (project, args) -> exit code; project is None when it needs none
    needs: object  # "none", "light" (the files it touches, not the plan), "plan" — or a function of the args


# Every command, by name: each registers itself beside its code; `main` lists them in `COMMAND_ORDER`.
COMMANDS: dict = {}


def command(name: str, help: str, args, run, needs="plan") -> None:
    COMMANDS[name] = Command(help, args, run, needs)
# module: config.py
# ---------------------------------------------------------------- config

# Every key of `spry/spry.config.json`: its kind, its default, and what it means — the one place a
# default is written. `check` refuses a key that is not here (a typo is otherwise silent) and warns on
# a value of the wrong kind. Kinds: text, whole (a whole number), number, bool, list, map (any keys:
# globs, names), object (only the keys listed under it); `a|b` is either. A default of None means the
# key is off, or the code has none.
CONFIG = [
    ("spry", "text", None, "the spry version vendored into this project"),
    ("spry_baseline", "text", None, "the last changelog entry (CH-n) this project considered"),
    ("tool", "object", None, "the tool's hashes, written by `patch`: never edited by hand"),
    ("tool.stock", "text", None, "the release as spry shipped it"),
    ("tool.patched", "text", None, "the tool with the project's patches (spry/tool/patches/); check fails on any other"),
    ("product", "text", None, "the product's name; scrub treats it as a private word"),
    ("levels", "list", ["milestone", "epic", "feature", "story"], "the planning levels, biggest first"),
    ("ids", "map", {"milestone": "M", "epic": "E", "feature": "F", "story": "S", "slice": "SL", "task": "T",
                    "bug": "B", "decision": "D"}, "the prefix of each type's IDs"),
    ("team", "object", None, "who works on the project"),
    ("team.members", "list", [], "name, GitHub handle and roles of each person; empty means solo"),
    ("team.review", "map", {}, "which roles review which paths, for `codeowners`"),
    ("team.approval", "object", None, "what a team PR with no approval does at merge"),
    ("team.approval.missing", "text", "block", "block or warn"),
    ("team.approval.exempt", "list", [], "GitHub logins whose PRs need no approval"),
    ("budgets", "map", {}, "the most lines a file matching each glob may have"),
    ("budget_warn", "number", 0.9, "the share of a budget at which check warns a file is near it"),
    ("glossary", "text", "spry/knowledge/glossary.md", "where the glossary is"),
    ("always_check", "list", [], "knowledge files every conflict check reads"),
    ("tidy", "object", None, "/spry:tidy and /spry:test-review"),
    ("tidy.falsify_cap", "number", 30, "minutes of falsify a tidy or test-review task may need"),
    ("tidy.tests", "list", [], "globs of shared test code outside tests.match"),
    ("checks", "object", None, "the fast checks and what never needs a test run"),
    ("checks.fast", "list", [], "format, lint and type checks, as {name, run, fix}, cheapest first"),
    ("checks.docs", "list", ["spry/**", "**/*.md"], "globs of files whose change never needs a test run"),
    ("checks.generated", "list", [], "globs of files a command writes"),
    ("checks.lock", "bool|object", {"slots": "auto", "long": 15},
     "heavy runs queue for a slot across the clone's worktrees; false is off, true one slot"),
    ("checks.lock.slots", "whole|text", "auto", "how many run at once; auto: one per 4 cores and 8 GiB, 1 to 4"),
    ("checks.lock.long", "number", None, "minutes from which a run takes only the first slot"),
    ("checks.lock_path", "text", "", "the lock file; default: one per clone, in the temporary folder"),
    ("tests", "object", None, "how the project's tests run"),
    ("tests.match", "list", ["**/*.test.*", "**/*.spec.*", "**/*_test.*", "**/test_*.py", "**/tests/**"],
     "globs that find test files"),
    ("tests.affected", "text", "", "runs only the tests the working tree affects"),
    ("tests.retry", "text", "", "the affected tests again, once, with no parallelism, after a timeout"),
    ("tests.retry_when", "text", r"timed? ?out|timeout|ETIMEDOUT", "a pattern in the output that marks a timeout"),
    ("tests.retry_files", "bool", False, "after a red affected run that provably finished, rerun only its failed files"),
    ("tests.retry_max", "whole", 8, "the most failed files tests.retry_files reruns"),
    ("tests.load_when", "text", r"Failed to start forks worker|EADDRINUSE|EMFILE|ENOMEM|ECONNREFUSED|ECONNRESET"
                                r"|ENOTFOUND|EAI_AGAIN|command not found",
     "a pattern in the output that marks the machine's failure, not the code's"),
    ("tests.always", "list", [], "commands run after the tests whenever code changed"),
    ("tests.all", "text", "", "every test, in parallel where the runner allows"),
    ("tests.junit", "text", "", "where the runner writes JUnit XML"),
    ("tests.list", "text", "", "lists the tests in {files}, one per line"),
    ("tests.parts", "list", [], "parts of the suite that run differently: {name, run, stack}"),
    ("ci", "object", None, "what CI runs"),
    ("ci.mode", "text", "full", "light: check alone, the tests in the local gate · off: no workflow · full: the tests in CI too"),
    ("gate", "object", None, "the gate"),
    ("gate.keep_going", "text", "fast", "after a failed check: fast, all or off"),
    ("stack", "object", None, "the local services the tests need"),
    ("stack.running", "text", None, "exits 0 when they are up"),
    ("stack.up", "text", None, "starts them and waits until they are healthy"),
    ("stack.down", "text", None, "stops them, keeping their data"),
    ("explore", "object", None, "an isolated instance for /spry:explore"),
    ("explore.env", "text", None, "a file sourced in every shell"),
    ("explore.up", "text", None, "starts the instance"),
    ("explore.down", "text", None, "stops it"),
    ("explore.fixture", "text", None, "creates the starting data"),
    ("falsify", "object", None, "proving a slice's tests notice its safeguards"),
    ("falsify.parallel", "bool|whole", False, "false, true, or how many worktrees run controls at once"),
    ("falsify.timeout", "number", 600, "seconds before a test run is stopped"),
    ("falsify.share", "list", [], "extra folders linked into each worktree"),
    ("falsify.keep_worktrees", "bool", True, "keep the worktrees between runs"),
    ("falsify.setup", "text", "", "a command run once in each slot"),
    ("falsify.controls", "text", "guards", "which added lines are drafted: guards or operators"),
    ("falsify.exclude", "list", [], "globs of files whose lines are never falsified"),
    ("falsify.runners", "list", [], "how to run a list of test files: {match, command, named, cwd, coverage, …}"),
    ("falsify.experimental", "list", [], "warm-runner trials, each removable: fresh-by-run, map"),
    ("falsify.coverage", "object", None, "coverage for suggest --whole and estimate"),
    ("falsify.coverage.command", "text", "", "runs test files with coverage: {files}"),
    ("falsify.coverage.named", "text", "", "runs tests by name with coverage: {names}"),
    ("falsify.coverage.lcov", "text", "", "where the lcov report is written"),
    ("pace", "object", None, "/spry:pace"),
    ("pace.away", "number", 30, "minutes of quiet that count as away"),
    ("pace.logs", "list", [], "extra folders of session logs to read"),
    ("pace.flags", "map", {"falsify_share": 0.2, "session_share": 0.2, "lock_share": 0.15, "merge_wait_share": 0.5,
                           "review_agents": 3, "lone_share": 0.15}, "when a slice is flagged"),
    ("pace.token_weights", "map", {"input": 1.0, "cache_read": 0.1, "cache_write_5m": 1.25, "cache_write_1h": 2.0,
                                   "output": 5.0}, "what a token of each kind costs against one fresh input token"),
    ("pace.buckets", "list", [300, 700, 1300, 2500], "changed lines where one size bucket ends and the next starts"),
    ("hooks", "object", None, "Claude Code hooks, each on with true"),
    ("hooks.session", "bool", False, "where things stand, at session start"),
    ("hooks.link_fields", "bool", False, "refuses a hand edit of a slice's branch, pr or owner"),
    ("hooks.cited_criteria", "bool", False, "asks before a criterion a test cites changes"),
    ("hooks.check_edit", "bool", False, "checks a document after an edit"),
    ("hooks.merge", "bool", False, "merge-check before gh pr merge"),
    ("hooks.check_stop", "bool", False, "check before the agent stops with documents changed"),
    ("hooks.step_commit", "bool", False, "refuses a plain commit of code in a slice built in steps"),
    ("hooks.session_end", "bool", False, "gives back the session's worktree when it ends"),
    ("hooks.long_checks", "bool", False, "runs long checks in the background"),
    ("worktrees", "object", None, "the worktrees sessions build in"),
    ("worktrees.dir", "text", ".claude/worktrees", "where worktree new makes them"),
    ("worktrees.home_branch", "text", "alt{index}", "the branch a worktree rests on between slices"),
    ("worktrees.max", "whole", 4, "how many worktree new makes"),
    ("worktrees.setup", "text", "", "your script, run once in a new worktree"),
    ("worktrees.share", "list", [], "files copied from the main checkout into a new worktree"),
    ("worktrees.stale_after", "number", 12, "hours after which a claim nobody renewed can be taken"),
    ("memory", "object", None, "/spry:memory-check"),
    ("memory.index_lines", "whole", 60, "lines in MEMORY.md"),
    ("memory.index_bytes", "whole", 8000, "bytes in MEMORY.md"),
    ("memory.line_chars", "whole", 200, "characters in one index line"),
    ("memory.stale_days", "whole", 30, "days after which a project memory is noted"),
    ("slices", "object", None, "how slices are built"),
    ("slices.design_review", "bool", False, "a new agent reads each work order before the build"),
    ("slices.fresh_context", "whole", 150_000, "tokens of context above which a skill starts fresh; 0 is off"),
    ("slices.light", "object", None, "slices at rigor 0"),
    ("slices.light.max_lines", "whole", 300, "lines of code a light slice may change"),
    ("slices.light.never", "list", ["**/migrations/**", "**/*.sql"], "globs no light slice may touch"),
    ("slices.steps", "object", None, "slices built in steps"),
    ("slices.steps.max", "whole", 5, "the most steps one slice may hold"),
    ("slices.steps.max_lines", "whole", 800, "lines of code one slice may change"),
    ("slices.steps.step_lines", "whole", 0, "lines of code one step's commit should change; 0 is off"),
    ("slices.steps.tests", "bool", False, "step --commit runs the test files the step changed"),
    ("slices.steps.tests_skip", "list", [], "globs of test files step --commit does not run"),
    ("slices.steps.related", "text", "", "the runner's related-tests command, with {files}"),
    ("rigor", "whole", 1, "the level every slice works at: 0 or 1"),
    ("main_branch", "text", "main", "the repository's default branch"),
    ("mint", "text", "local", "where IDs are taken and slices claimed: local or main"),
    ("run", "object", None, "spry.py run: a slice across fresh sessions"),
    ("run.command", "list", ["claude"], "the command that starts one headless session"),
    ("run.args", "list", [], "more arguments for every session"),
    ("run.models", "map", {}, "a model for a phase"),
    ("run.review", "text", "ask", "the close review's first answer, given ahead"),
    ("run.timeout", "number", 90, "minutes one session may take"),
    ("run.max_sessions", "whole", 12, "sessions one run may start"),
]
CONFIG_KEYS = {key: (kind, value, means) for key, kind, value, means in CONFIG}
# Keys that take one of a few words: `check` warns on any other.
CONFIG_WORDS = {"ci.mode": ("light", "off", "full")}
# Keys a release retired: `check` says what replaced each (its own warning), never that it is unknown.
CONFIG_RETIRED = {"slices.issue", "slices.mode", "slices.pick", "planning", "planning.review", "progress"}


def default(key: str):
    """The default of a config key, a copy of its own."""
    return copy.deepcopy(CONFIG_KEYS[key][1])


def defaults(block: str, *names: str) -> dict:
    """Defaults of the keys `names` under `block`, as one dict."""
    return {n: default(f"{block}.{n}") for n in names}


DEFAULT_LEVELS = default("levels")
DEFAULT_IDS = default("ids")
DEFAULT_TEST_MATCH = default("tests.match")
# A change to these alone never needs a test run: the gate skips, and CI skips its test jobs.
DEFAULT_DOCS = default("checks.docs")


def config_problems(config, path: str = "") -> list:
    """(key, message, level) for every key spry never had, and every value of the wrong kind."""
    out = []
    if not isinstance(config, dict):
        return out
    for name, value in config.items():
        key = f"{path}.{name}" if path else str(name)
        if key in CONFIG_RETIRED or any(key.startswith(r + ".") for r in CONFIG_RETIRED):
            continue
        if key not in CONFIG_KEYS:
            near = [k for k in CONFIG_KEYS if k.rsplit(".", 1)[0] == path and k != path] if path else []
            out.append((key, f"`{key}` is not a spry setting" + (f" — under `{path}`: "
                        + ", ".join(f"`{k.rsplit('.', 1)[1]}`" for k in near) if near else ""), "error"))
            continue
        kind = CONFIG_KEYS[key][0]
        if value is not None and not any(config_kind(value, k) for k in kind.split("|")):
            out.append((key, f"`{key}` is {json.dumps(value)[:60]} — it takes {kind.replace('|', ' or ')}", "warning"))
        elif key in CONFIG_WORDS and value not in CONFIG_WORDS[key]:
            out.append((key, f"`{key}` is {json.dumps(value)[:60]} — it takes " + ", ".join(CONFIG_WORDS[key])
                        + f"; read as {default(key)}", "warning"))
        elif isinstance(value, dict) and "object" in kind.split("|"):
            out += config_problems(value, key)
    return out


def config_kind(value, kind: str) -> bool:
    if kind in ("whole", "number", "bool") and isinstance(value, bool):
        return kind == "bool"
    return {"text": isinstance(value, str), "whole": isinstance(value, int),
            "number": isinstance(value, (int, float)), "bool": False, "list": isinstance(value, list),
            "map": isinstance(value, dict), "object": isinstance(value, dict)}[kind]
# module: text.py
# ---------------------------------------------------------------- text helpers

def scenario_key(name: str) -> str:
    """A scenario's name as a check-log row matches it: case and spacing do not matter."""
    return " ".join(name.lower().split())


def natural_key(name: str):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", name)]


WINDOWS = os.name == "nt"  # a name, so tests can take the Windows paths on any machine


BASH = []  # Windows: the POSIX shell configured commands run in, once found ("" when there is none)


def windows_bash() -> str:
    r"""Windows: Git for Windows' bash — configured commands are written for a POSIX shell (`a; b`,
    `$VAR`, `$(…)`). `SPRY_SHELL` names another, or `cmd.exe` for commands written for it. Never
    `System32\bash.exe`, WSL's, which runs in another file system. "" without one: cmd.exe."""
    if not BASH:
        found = os.environ.get("SPRY_SHELL", "").strip().strip('"')
        if found and os.path.basename(found).lower() in ("cmd", "cmd.exe"):
            BASH.append("")
            return ""
        if found and not os.path.isfile(found):
            raise SystemExit(f"SPRY_SHELL names {found}, which is not a file — name a bash, or cmd.exe")
        if not found:
            git_exe = shutil.which("git") or ""
            top = os.path.dirname(os.path.dirname(git_exe))  # …\Git\cmd\git.exe → …\Git
            for candidate in (os.path.join(top, "bin", "bash.exe"), os.path.join(top, "usr", "bin", "bash.exe")):
                if git_exe and os.path.isfile(candidate):
                    found = candidate
                    break
        if not found:
            which = shutil.which("bash") or ""
            if which and "system32" not in which.lower() and "windowsapps" not in which.lower():
                found = which
        BASH.append(found)
    return BASH[0]


def shell(command: str) -> dict:
    """How subprocess runs a configured command: `subprocess.run(**shell(command), …)`. sh on POSIX;
    on Windows bash when there is one (`windows_bash`), else cmd.exe as `shell=True` does."""
    if os.name == "nt" and windows_bash():
        return {"args": [windows_bash(), "-c", command], "shell": False}
    return {"args": command, "shell": True}


def shell_quote(arg: str) -> str:
    """One argument for a configured command's shell: POSIX quoting for sh and bash, double quotes
    for cmd.exe, which takes single quotes literally."""
    if not WINDOWS or (os.name == "nt" and windows_bash()):
        return shlex.quote(arg)
    if "%" in arg or '"' in arg:  # cmd expands %…% even inside quotes
        raise PlanError(f"cmd.exe cannot be given {arg} safely — rename it without % or \"")
    return f'"{arg}"' if any(c in arg for c in " \t&|<>^()") else arg


def long_path(path: str) -> str:
    r"""`path` absolute behind `\\?\`, which Windows opens past 260 characters whatever
    LongPathsEnabled says. A plan six folders deep passes 260 easily."""
    full = ntpath.abspath(path)
    return "\\\\?\\UNC\\" + full[2:] if full.startswith("\\\\") else "\\\\?\\" + full


def native(path: str) -> str:
    r"""What every file call takes. The real system, not `WINDOWS`: no other one reads `\\?\`."""
    return long_path(path) if os.name == "nt" and not path.startswith("\\\\?\\") else path


def walk_dir(top: str):
    """`os.walk`, past 260 characters on Windows, its folders named from `top` as given."""
    long = native(top)
    for dirpath, dirnames, filenames in os.walk(long):
        yield top + dirpath[len(long):], dirnames, filenames


def read(path: str) -> str:
    with open(native(path), encoding="utf-8") as handle:
        return handle.read()


def write(path: str, text: str) -> None:
    with open(native(path), "w", encoding="utf-8", newline="\n") as handle:  # LF on Windows too
        handle.write(text)


def parse_front_matter(text: str):
    """(fields, first body line index, [(line, error)]). Only `key: value` and `key: [a, b]`."""
    lines = text.split("\n")
    if not lines or lines[0].lstrip("\ufeff").strip() != "---":
        return None, 0, [(1, "no front-matter — the file must start with `---`")]
    fields, errors = {}, []
    for i in range(1, len(lines)):
        line = lines[i]
        if line.strip() == "---":
            return fields, i + 1, errors
        if not line.strip():
            continue
        m = re.match(r"^([a-z_][a-z0-9_]*):(?:\s+(.*))?$", line)
        if not m:
            errors.append((i + 1, "front-matter line is not `key: value`: " + line.strip()))
            continue
        key, value = m.group(1), (m.group(2) or "").strip()
        if value.startswith("[") and key not in SCALAR_KEYS:
            if not value.endswith("]"):
                errors.append((i + 1, "front-matter list must close on its line: " + line.strip()))
                continue
            inner = value[1:-1].strip()
            fields[key] = [v.strip() for v in inner.split(",") if v.strip()] if inner else []
        else:
            fields[key] = value
    return None, 0, [(1, "front-matter is never closed with `---`")]


def prose(text: str, start: int = 0):
    """(1-based line number, line) outside code fences and HTML comments, inline code removed."""
    in_fence = in_comment = False
    for i, line in enumerate(text.split("\n")):
        if i < start:
            continue
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        out, rest = "", line
        while rest:
            if in_comment:
                end = rest.find("-->")
                if end < 0:
                    rest = ""
                else:
                    in_comment, rest = False, rest[end + 3:]
            else:
                begin = rest.find("<!--")
                if begin < 0:
                    out, rest = out + rest, ""
                else:
                    out, rest, in_comment = out + rest[:begin], rest[begin + 4:], True
        yield i + 1, re.sub(r"`[^`]*`", "", out)


def sections(text: str):
    """[(level, title, first line index, end line index exclusive)], ignoring code fences."""
    heads, in_fence = [], False
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        m = None if in_fence else HEADING.match(line)
        if m:
            heads.append((len(m.group(1)), m.group(2).strip(), i))
    out = []
    for n, (level, title, at) in enumerate(heads):
        end = len(lines)
        for later in heads[n + 1:]:
            if later[0] <= level:
                end = later[2]
                break
        out.append((level, title, at, end))
    return out


def section_lines(text: str, title: str):
    """Lines (index, line) of the first section with this title, or None."""
    lines = text.split("\n")
    for _level, name, at, end in sections(text):
        if name.lower() == title.lower():
            return [(i, lines[i]) for i in range(at + 1, end)]
    return None


def falsify_record_lines(text: str) -> int:
    """How many lines of a slice's `### Falsify` section are its table — the lines a line budget leaves out.
    Only table lines: prose written under the heading still counts."""
    found = section_lines(text, "Falsify")
    return sum(1 for _i, line in found if line.lstrip().startswith("|")) if found else 0


def generated_block_lines(text: str) -> int:
    """How many lines the tool wrote between `<!-- spry:<name> -->` and `<!-- /spry:<name> -->` — an index,
    a README's children table, any block `index` fills — the lines a line budget leaves out. The markers
    themselves still count, as does everything outside them."""
    return sum(m.group(2).count("\n") for m in re.finditer(r"<!-- spry:(\w+) -->\n(.*?)<!-- /spry:\1 -->", text, re.S))


def table_rows(lines):
    """Cells of each markdown table row, skipping separator rows."""
    for i, line in lines:
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", s.strip("|"))]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        yield i, cells


def glob_regex(pattern: str):
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile("^" + out + "$")


def replace_block(text: str, name: str, content: str):
    """Replace the body of `<!-- spry:name -->` … `<!-- /spry:name -->`. None if absent."""
    pattern = re.compile(r"(<!-- spry:" + re.escape(name) + r" -->\n)(.*?)(<!-- /spry:"
                         + re.escape(name) + r" -->)", re.S)
    if not pattern.search(text):
        return None
    return pattern.sub(lambda m: m.group(1) + content.rstrip("\n") + "\n" + m.group(3), text, count=1)


def string_spans(line: str, triple: str | None):
    """([(start, end)] of the string contents on one source line, the triple quote still open after it).

    `triple` is the `\"\"\"` or `'''` left open by an earlier line, as in a Python docstring. A trailing
    `#` or `//` comment ends the scan, so a quoted citation inside one is not a string."""
    spans, i = [], 0
    if triple:
        close = line.find(triple)
        if close < 0:
            return [(0, len(line))], triple
        spans.append((0, close))
        i = close + 3
    while i < len(line):
        c = line[i]
        if line.startswith('"""', i) or line.startswith("'''", i):
            delim = line[i:i + 3]
            close = line.find(delim, i + 3)
            if close < 0:
                spans.append((i + 3, len(line)))
                return spans, delim
            spans.append((i + 3, close))
            i = close + 3
            continue
        if c in "\"'`":
            j = i + 1
            while j < len(line) and line[j] != c:
                j += 2 if line[j] == "\\" else 1
            spans.append((i + 1, min(j, len(line))))
            i = j + 1
            continue
        if (c == "#" or line.startswith("//", i)) and (i == 0 or line[i - 1].isspace()):
            break
        i += 1
    return spans, None


def strip_blocks(text: str) -> str:
    """The text without generated blocks; each block's lines stay as blank lines, so line numbers hold."""
    return re.sub(r"<!-- spry:(\w+) -->\n.*?<!-- /spry:\1 -->", lambda m: "\n" * m.group(0).count("\n"),
                  text, flags=re.S)


def tokens(text: str):
    return [w for w in re.findall(r"[a-z][a-z'-]{3,}", text.lower()) if w not in STOPWORDS]


# module: stack.py
# ---------------------------------------------------------------- stack modules

# Core holds what is true for every stack, and what two stacks share. A stack module
# (`src/spry/stacks/<name>/stack.py`) holds what is true of one ecosystem's tools — its test runners,
# linters, package managers and drivers — and adds itself here once. `joined.py` joins every
# module's rows into the tables core reads, in module order: core's generic rows, then `ts`, `py`,
# `go`, `rust`, `ruby`, then (in GATE_RULES alone) every module's `check_rules_last`. Every module is
# always on; anything that ever picks a module picks it per runner, never per project (DESIGN §19).
STACK_FIELDS = {
    "markers": (), "skip_dirs": (), "test_files": (), "expect_files": (), "failed": (), "broken": (),
    "failing_file": (), "ran_file": (), "check_rules": (), "check_rules_last": (), "skip_lines": (),
    "not_run": (), "assertions": (), "name_format": (), "share": (), "worktree_env": {}, "pace": {},
    "files": {}, "drivers": {}, "warm": {}, "hints": {}, "summaries": (), "incomplete": (), "no_tests": (),
    "borrow": None, "parallel_blocker": None, "package_dirs": None, "task_runs": None, "retry_blocker": None,
    "summary_short": None,
}
STACK_PACE = ("runners", "package_heads", "strip_heads", "test_heads", "package_test", "fast_tools", "package_fast")


class StackModule:
    """One stack's rows and hooks. `name`, `title` and `words` (the words that name its tools, which
    core never uses) are required; every field of STACK_FIELDS is optional."""

    def __init__(self, name: str, title: str, words: tuple, **fields):
        stray = sorted(set(fields) - set(STACK_FIELDS))
        if stray:
            raise TypeError(f"stack module {name}: no field {', '.join(stray)}")
        self.name, self.title, self.words = name, title, tuple(words)
        for field, empty in STACK_FIELDS.items():
            setattr(self, field, fields.get(field, empty))


STACK_MODULES: list = []
# module: stacks/ts/stack.py
TS_FILES = {
    'vitest-driver.mjs': r"""// spry's vitest driver (CH-165), written by spry from the tool itself: edit the tool, not this file.
// One long-lived vitest in this folder, driven by spry: one JSON request a line on stdin, each answered
// by one line on stdout, `@@spry@@ ` and a JSON object; every other line is the tests' own output. The
// arguments after the driver are the runner's own flags (`--config vitest.integration.config.ts`),
// read as `vitest run` reads them.
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const PREFIX = '@@spry@@ ';
const POOLS = ['forks', 'threads', 'vmThreads', 'vmForks'];
const INSTRUMENTS = ['.ts', '.tsx', '.js', '.jsx', '.mts', '.cts', '.mjs', '.cjs'];
const cwd = process.cwd();
// a newline first, so test output with none of its own cannot run into a reply
const say = (reply) => process.stdout.write('\n' + PREFIX + JSON.stringify(reply) + '\n');
const real = (f) => { try { return fs.realpathSync(f); } catch { return path.resolve(f); } };
const text = (e) => String((e && (e.message || e.stack)) || e);
process.on('unhandledRejection', (e) => process.stderr.write(`spry driver: ${(e && e.stack) || e}\n`));
let vitest = null;
let profiler = null;          // with `fresh_by_run`: precise coverage of this process, from before vitest starts
const unranSeen = new Map();  // file → lines never run here, as of the last `fresh`
let coverDir = null;          // with `include` (the map): where each `cover` writes its lcov

// The inspector's callback API, as a promise: `node:inspector/promises` is newer than some Node 18s.
async function inspect() {
  const inspector = await import('node:inspector');
  const session = new inspector.Session();
  session.connect();
  const post = (method, params) => new Promise((resolve, reject) =>
    session.post(method, params || {}, (err, result) => (err ? reject(err) : resolve(result))));
  await post('Profiler.enable');
  await post('Profiler.startPreciseCoverage', { callCount: true, detailed: true });
  return post;
}

async function start(msg) {
  if (msg.protocol !== 1) return { refused: `protocol ${msg.protocol}; this driver speaks 1` };
  if (msg.fresh_by_run) {
    try { profiler = await inspect(); } catch { profiler = null; }  // no profiler: every fresh file counts as run
  }
  const req = createRequire(path.join(cwd, 'package.json'));
  let pkgPath;
  try { pkgPath = req.resolve('vitest/package.json'); } catch { return { refused: `vitest is not installed in ${cwd}` }; }
  const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
  const major = Number(String(pkg.version).split('.')[0]);
  if (!(major >= 4)) return { refused: `vitest ${pkg.version}: a warm runner needs 4 or later` };
  let entry;
  try { entry = req.resolve('vitest/node'); } catch { entry = path.join(path.dirname(pkgPath), 'dist', 'node.js'); }
  const api = await import(pathToFileURL(entry).href);
  if (typeof api.createVitest !== 'function' || typeof api.parseCLI !== 'function') {
    return { refused: `vitest ${pkg.version} has no createVitest or parseCLI` };
  }
  const parsed = api.parseCLI(['vitest', 'run', ...process.argv.slice(2)]).options;
  delete parsed['--'];
  delete parsed.color;
  // the map: v8 coverage of the plan's sources, fixed for this driver's life — `include` set later is ignored
  const include = (msg.include || []).filter((f) => INSTRUMENTS.includes(path.extname(f).toLowerCase()));
  let covers = false;
  if (include.length && msg.cover_dir) {
    try { req.resolve('@vitest/coverage-v8/package.json'); covers = true; } catch { /* no map: not installed */ }
  }
  coverDir = covers ? msg.cover_dir : null;
  const options = {
    ...parsed, run: true, watch: false, reporters: [], root: cwd, passWithNoTests: true,
    coverage: covers
      ? { enabled: true, provider: 'v8', reporter: ['lcov'], reportsDirectory: coverDir, reportOnFailure: true,
          allowExternal: true, clean: true, thresholds: {}, include: include.map((f) => path.relative(cwd, f)) }
      : { ...(parsed.coverage || {}), enabled: false },
  };
  // vitest 4 takes the mode first; 5 deprecates that form
  vitest = major >= 5 ? await api.createVitest(options, {}, {}) : await api.createVitest('test', options, {}, {});
  for (const name of ['invalidateFile', 'runTestFiles', 'setGlobalTestNamePattern', 'resetGlobalTestNamePattern']) {
    if (typeof vitest[name] !== 'function') return { refused: `vitest ${pkg.version} has no ${name}` };
  }
  for (const p of projects()) {
    const c = p.config || {};
    const where = p.name ? ` in project ${p.name}` : '';
    if (c.isolate === false) return { refused: `isolate: false${where} — a test file would see the last one's modules` };
    if (c.browser && c.browser.enabled) return { refused: `browser mode${where}` };
    if (c.pool && !POOLS.includes(c.pool)) return { refused: `the ${c.pool} pool${where}` };
  }
  if (typeof vitest.standalone === 'function') await vitest.standalone();
  if (covers && typeof vitest.disableCoverage !== 'function') {
    return { refused: `vitest ${pkg.version} has no disableCoverage` };
  }
  return { hello: 1, runner: `vitest ${pkg.version}`, ops: covers ? ['run', 'fresh', 'cover', 'nocover'] : ['run', 'fresh'],
           instruments: INSTRUMENTS, breaker: null,
           fresh_by_run: Boolean(profiler) };
}

function projects() {
  return vitest.projects && vitest.projects.length ? vitest.projects : [vitest];
}

function servers() {
  const out = new Set();
  for (const p of [vitest, ...projects()]) {
    try { if (p.vite) out.add(p.vite); } catch { /* not created */ }
  }
  return out;
}

// How many modules the driver holds for this file: 0 means invalidating it did nothing.
function matched(file) {
  let n = 0;
  for (const server of servers()) {
    const envs = server.environments ? Object.values(server.environments) : [{ moduleGraph: server.moduleGraph }];
    for (const env of envs) {
      const found = env && env.moduleGraph && env.moduleGraph.getModulesByFile ? env.moduleGraph.getModulesByFile(file) : null;
      n += found ? found.size : 0;
    }
  }
  return n;
}

function summarise(result, files) {
  const wanted = new Set(files);
  const seen = new Set();
  let failed = 0, passed = 0, skipped = 0, moduleErrors = 0, suiteFailures = 0;
  let firstFailure = null, firstError = null;
  // a run's result holds every module the session ran before: only the files sent count
  // a file in two vitest projects has a module for each: every one counts
  const counted = new Set();
  for (const mod of result.testModules || []) {
    const id = real(mod.moduleId);
    const project = mod.project && mod.project.name !== undefined ? mod.project.name : '';
    if (!wanted.has(id) || counted.has(`${project}\0${id}`)) continue;
    counted.add(`${project}\0${id}`);
    seen.add(id);
    if (typeof mod.errors !== 'function') throw new Error('this vitest has no TestModule.errors()');
    let failedHere = 0;
    for (const test of mod.children.allTests()) {
      const state = test.result() ? test.result().state : 'pending';
      if (state === 'failed') {
        failed++;
        failedHere++;
        if (!firstFailure) firstFailure = test.fullName;
      } else if (state === 'passed') passed++;
      else skipped++;
    }
    const errors = mod.errors();
    if (errors.length) {
      moduleErrors++;
      if (!firstError) firstError = text(errors[0]);
    } else if (failedHere === 0 && (mod.state() === 'failed' || [...mod.children.allSuites()].some((s) => s.state() === 'failed'))) {
      suiteFailures++;  // a `beforeAll` that threw: no test failed, yet nothing was proven
      if (!firstError) firstError = `${path.basename(id)}: a suite failed`;
    }
  }
  const unhandled = (result.unhandledErrors || []).length;
  if (unhandled && !firstError) firstError = text(result.unhandledErrors[0]);
  return {
    failed, passed, skipped, ran: failed + passed, reported: seen.size, module_errors: moduleErrors,
    suite_failures: suiteFailures, unhandled, first_failure: firstFailure, first_error: firstError,
  };
}

async function run(msg) {
  const files = (msg.files || []).map(real);
  const counts = {};
  for (const f of msg.invalidate || []) {
    counts[f] = matched(f);
    vitest.invalidateFile(f);
  }
  if (msg.pattern) vitest.setGlobalTestNamePattern(new RegExp(msg.pattern));
  else vitest.resetGlobalTestNamePattern();
  const t0 = Date.now();
  let result;
  try {
    result = await vitest.runTestFiles(files);
  } finally {
    vitest.resetGlobalTestNamePattern();
  }
  return { ...summarise(result, files), matched: counts, ms: Date.now() - t0 };
}

// One test file with coverage, every included file listed — one never loaded with no hits.
async function cover(msg) {
  const file = real(msg.file);
  const t0 = Date.now();
  // `true`: vitest then reports every included file, so a file the test never loads shows 0, not nothing
  const result = await vitest.runTestFiles([file], true);
  const lcov = path.join(coverDir, 'lcov.info');
  return { ...summarise(result, [file]), lcov: fs.existsSync(lcov) ? lcov : null, ms: Date.now() - t0 };
}

// The files a run never loads again: what `globalSetup` loaded in this process, and the config.
function fresh() {
  const out = new Set();
  const add = (f) => {
    if (typeof f === 'string' && path.isAbsolute(f) && !f.includes(`${path.sep}node_modules${path.sep}`)) out.add(real(f.split('?')[0]));
  };
  for (const p of [vitest, ...projects()]) {
    let mods = null;
    try { mods = p.runner && p.runner.evaluatedModules; } catch { /* none */ }
    if (mods && mods.fileToModulesMap) for (const f of mods.fileToModulesMap.keys()) add(f);
    else if (mods && mods.idToModuleMap) for (const m of mods.idToModuleMap.values()) add(m && m.file);
    let config = null;
    try { config = p.vite && p.vite.config; } catch { /* none */ }
    if (config) {
      add(config.configFile);
      for (const f of config.configFileDependencies || []) add(path.resolve(config.root || cwd, f));
    }
  }
  return out;
}

const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
// A source map's mappings, decoded: [generated line, generated column, source, original line], all from 0.
function segments(mappings) {
  const out = [];
  let src = 0, line = 0, col = 0;
  const lines = mappings.split(';');
  for (let g = 0; g < lines.length; g++) {
    let gcol = 0;
    for (const seg of lines[g].split(',')) {
      if (!seg) continue;
      const v = [];
      let value = 0, shift = 0;
      for (const ch of seg) {
        const d = B64.indexOf(ch);
        if (d < 0) return null;
        value += (d & 31) << shift;
        if (d & 32) shift += 5;
        else { v.push(value & 1 ? -(value >>> 1) : value >>> 1); value = 0; shift = 0; }
      }
      gcol += v[0];
      if (v.length >= 4) { src += v[1]; line += v[2]; col += v[3]; out.push([g, gcol, src, line]); }
    }
  }
  return out;
}

// The module's transformed code, as this process's runner evaluated it.
function evaluatedCode(file) {
  for (const p of [vitest, ...projects()]) {
    let nodes = null;
    try { nodes = p.runner && p.runner.evaluatedModules && p.runner.evaluatedModules.fileToModulesMap.get(file); } catch { /* none */ }
    for (const node of nodes || []) if (node && node.meta && typeof node.meta.code === 'string') return node.meta.code;
  }
  return null;
}

// {file: [lines never run in this process]} for each fresh file whose run can be read: a line counts only
// when the source map gives it a place in the evaluated code and every such place has a count of 0.
// Any file left out counts as run, whole.
async function unran(files) {
  const { result } = await profiler('Profiler.takePreciseCoverage');
  await profiler('Profiler.stopPreciseCoverage').catch(() => {});  // once is enough: the rest of the run unmeasured
  const scripts = new Map();
  for (const s of result) {
    if (!s.url.startsWith('file://')) continue;
    let file;
    try { file = real(fileURLToPath(s.url)); } catch { continue; }
    if (files.has(file)) (scripts.get(file) || scripts.set(file, []).get(file)).push(s);
  }
  await profiler('Debugger.enable');
  const out = {};
  try {
    for (const [file, list] of scripts) {
      const code = evaluatedCode(file);
      const inline = code ? [...code.matchAll(/sourceMappingURL=data:application\/json;(?:charset=[^;,]+;)?base64,([A-Za-z0-9+\/=]+)/g)].pop() : null;
      if (!inline) continue;
      let map;
      try {
        map = JSON.parse(Buffer.from(inline[1], 'base64').toString('utf8'));
      } catch { continue; }
      // one source only: a map that merges several cannot say which of them a line is
      const segs = map && typeof map.mappings === 'string' && (map.sources || []).length === 1 ? segments(map.mappings) : null;
      if (!segs) continue;
      const ran = new Set(), placed = new Set();
      for (const script of list) {
        const { scriptSource } = await profiler('Debugger.getScriptSource', { scriptId: script.scriptId });
        const base = scriptSource.indexOf(code.slice(0, Math.min(code.length, 400)));
        if (base < 0) { placed.clear(); ran.clear(); break; }
        const counts = new Int32Array(scriptSource.length).fill(-1);
        const ranges = script.functions.flatMap((f) => f.ranges).sort((a, b) => (b.endOffset - b.startOffset) - (a.endOffset - a.startOffset));
        for (const r of ranges) counts.fill(r.count, r.startOffset, Math.min(r.endOffset, counts.length));
        const starts = [0];
        for (let i = 0; i < code.length; i++) if (code.charCodeAt(i) === 10) starts.push(i + 1);
        for (const [g, gcol, , line] of segs) {
          if (g >= starts.length) continue;
          const offset = base + starts[g] + gcol;
          placed.add(line + 1);
          if (offset >= counts.length || counts[offset] !== 0) ran.add(line + 1);
        }
      }
      const prior = unranSeen.get(file);
      const lines = [...placed].filter((n) => !ran.has(n) && (!prior || prior.has(n)));
      unranSeen.set(file, new Set(lines));
      out[file] = lines.sort((a, b) => a - b);
    }
  } finally {
    await profiler('Debugger.disable').catch(() => {});
  }
  return out;
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
for await (const line of rl) {
  if (!line.trim()) continue;
  let msg;
  try { msg = JSON.parse(line); } catch { say({ error: 'a request that is not JSON' }); continue; }
  if (msg.op === 'quit') break;
  try {
    if (msg.op === 'start') {
      const hello = await start(msg);
      if (hello.refused && vitest) {
        await vitest.close().catch(() => {});
        vitest = null;
      }
      say(hello);
    } else if (!vitest) say({ error: 'not started' });
    else if (msg.op === 'run') say(await run(msg));
    else if (msg.op === 'cover' && coverDir) say(await cover(msg));
    else if (msg.op === 'nocover' && coverDir) {
      await vitest.disableCoverage();
      coverDir = null;
      say({ ok: true });
    }
    else if (msg.op === 'fresh') {
      const files = fresh();
      const reply = profiler ? { fresh: [...files], unran: await unran(files) } : { fresh: [...files] };
      profiler = null;  // measured once, after the warm baseline; a later `fresh` says only the files
      say(reply);
    }
    else say({ error: `unknown op ${msg.op}` });
  } catch (e) {
    say({ error: String((e && e.stack) || e) });
  }
}
if (vitest) await vitest.close().catch(() => {});
say({ bye: true });
process.exit(0);
""",
}


# ---------------------------------------------------------------- stack: TypeScript / Node

def ts_borrow(project, source: str, link: str, rel: str) -> bool:
    """A pnpm package's own `node_modules` holds relative links to its workspace siblings
    (`../../packages/domain`). Linking the whole folder would resolve those in the main tree, so a
    test would run the unmutated sibling — a false `survived`. Copy its links instead: relative ones
    then resolve inside the worktree. The root `node_modules` (the store) is linked as usual."""
    nested = os.path.basename(source) == "node_modules" and os.path.dirname(rel.replace(os.sep, "/")) != ""
    if nested and os.path.isdir(native(os.path.join(project.root, "node_modules", ".pnpm"))):
        shutil.copytree(source, link, symlinks=True)
        return True
    return False


def ts_parallel_blocker(project, plan: list) -> str:
    if WINDOWS and os.path.isdir(native(os.path.join(project.root, "node_modules", ".pnpm"))) and any(
            os.path.basename(rel) == "node_modules" and os.path.dirname(rel.replace(os.sep, "/"))
            for rel in shared_paths(project)):
        # pnpm links packages with junctions there, which a copy follows: a worktree would test the
        # main tree's unmutated packages — a false `survived`
        return "Windows: pnpm's package links cannot be copied into a worktree safely"
    return ""


def ts_package_dirs(project) -> dict:
    """{package name: its folder from the root} for every `package.json` git knows of — what a task
    runner's `@pulse/ui:test: ` prefix names."""
    found = {}
    listed = git(project.root, "ls-files", "--", "package.json", "*/package.json").stdout.split("\n")
    for rel in filter(None, listed):
        if "node_modules/" in rel:
            continue
        try:
            name = json.loads(read(os.path.join(project.root, rel))).get("name")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(name, str) and name:
            found.setdefault(name, os.path.dirname(rel))
    return found


TS_TURBO_HEAD = re.compile(r"^\s*• (?:Packages in scope:|Running \S+ in \d+ packages)")
TS_TURBO_TOTALS = re.compile(r"^\s*Tasks:\s+(\d+) successful, (\d+) total")
TS_TURBO_FAILED = re.compile(r"^\s*Failed:\s+(.+?)\s*$")


def ts_task_runs(lines: list, task_line) -> dict | None:
    """turbo's account of the run: None when it never ran; else whether every task is accounted for
    (successful plus failed equals the total) and the failed tasks as (package, task)."""
    if not any(TS_TURBO_HEAD.search(line) or task_line(line) for line in lines):
        return None
    totals, failed = None, []
    for line in lines:
        if task_line(line):
            continue
        m = TS_TURBO_TOTALS.search(line)
        totals = (int(m.group(1)), int(m.group(2))) if m else totals
        m = TS_TURBO_FAILED.search(line)
        if m:
            failed += [tuple(t.strip().rsplit("#", 1)) for t in m.group(1).split(",") if "#" in t]
    return {"complete": bool(totals) and totals[0] + len(failed) == totals[1], "failed": failed}


TS_SCRIPT_NAMED = re.compile(r"\b(?:pnpm|yarn|npm\s+run|npm)\s+(?:-s\s+|--silent\s+)?(?:run\s+)?([\w:.-]+)")
# a script run in one package: `pnpm -C apps/web test`, `pnpm --filter web test`, `yarn workspace web test`
TS_PACKAGE_SCRIPT = re.compile(r"\b(?:pnpm\s+(?:-C|--dir|--filter|-F)[\s=]+|yarn\s+workspace\s+|npm\s+(?:run\s+)?(?:-w|--workspace)[\s=]+)"
                               r"(\S+)\s+(?:run\s+)?([\w:.-]+)")
TS_FILE_RUN = re.compile(r"\b(?:node|tsx|bash|sh)\s+(?:-{1,2}[\w-]+(?:=\S+)?\s+)*((?:\./)?[\w./-]+\.(?:[mc]?[jt]s|sh))\b")
TS_STRING = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"|`[^`]*`")
# a second pass, or a run that stops at its first failure
TS_MORE_THAN_ONE = re.compile(r"&&|\|\||\n|(?:^|\s)(?:-r|--recursive|--workspaces|--bail|-b)(?:\s|=|$)"
                              r"|\b(?:run-s|run-p|npm-run-all|concurrently)\b")
TS_COMMANDISH = re.compile(r"^\s*(?:pnpm|npm|npx|yarn|node|turbo|vitest|jest|tsx)\b")
TS_CODE = (".ts", ".js", ".mjs", ".cjs", ".mts", ".cts")
TS_CONFIG = re.compile(r"^(?:vitest|vite|jest)\.(?:config|workspace)\.[mc]?[jt]s$")
TS_CONFIG_FLAG = re.compile(r"(?:^|\s)(?:-c|--config)[\s=]+(\S+)")
TS_BAIL = re.compile(r"\bbail\s*:(?!\s*(?:0|false)\b)")
TS_IMPORT = re.compile(r"""\bfrom\s+['"](\.\.?/[^'"]+)['"]""")
TS_BADGE = re.compile(r"\bFAIL\s+(?:\|[^|\s]+\||[\w.-]+)\s+[^\s:>|]+\.[A-Za-z]{1,5}(?=[\s>:]|$)")
TS_VITEST_FILES = re.compile(r"\bTest Files\s+(.+?)\s+\((\d+)\)\s*$")
TS_JEST_SUITES = re.compile(r"\bTest Suites:\s+(.+?)\s*$")


def ts_scripts(folder: str) -> dict:
    try:
        scripts = json.loads(read(os.path.join(folder, "package.json"))).get("scripts")
    except (OSError, ValueError, AttributeError):
        return {}
    return scripts if isinstance(scripts, dict) else {}


def ts_summary_short(line: str) -> str:
    """Why a summary line shows a run that stopped before its end — a bail, wherever it was set:
    vitest's `Test Files  1 failed | 1 passed (6)` counts fewer files than its total, jest's
    `Test Suites: 1 failed, 1 of 6 total` says so. Empty when it adds up, or is no summary."""
    m = TS_VITEST_FILES.search(line)
    if m:
        counted = sum(int(n) for n in re.findall(r"(\d+)\s+(?:failed|passed|skipped|todo)\b", m.group(1)))
        return "" if counted == int(m.group(2)) else f"vitest counted {counted} of {m.group(2)} test files: the run stopped early"
    m = TS_JEST_SUITES.search(line)
    if m and re.search(r"\d+ of \d+ total", m.group(1)):
        return "jest ran only some of its test files: the run stopped early"
    return ""


def ts_read_imports(project, path: str, budget: set) -> str:
    """The first `bail` in a config or the repository files it imports, `vitest.shared.ts` say."""
    todo = [path]
    while todo:
        path = todo.pop()
        if path in budget or len(budget) >= 30:
            continue
        budget.add(path)
        try:
            text = read(path)
        except OSError:
            return f"{os.path.relpath(path, project.root)} could not be read"
        if TS_BAIL.search(text):
            return f"{os.path.relpath(path, project.root)} sets bail: a run stops at its first failure"
        for rel in TS_IMPORT.findall(text):
            base = os.path.normpath(os.path.join(os.path.dirname(path), rel))
            for candidate in (base, base + ".ts", base + ".mts", base + ".js", base + ".mjs"):
                if candidate.startswith(project.root + os.sep) and os.path.isfile(native(candidate)):
                    todo.append(candidate)
                    break
    return ""


def ts_folder_blocker(project, folder: str, script: str, where: str) -> str:
    """A package's script and the configs it runs with: its `-c` file, its vitest or jest config,
    and a `jest.bail` in its package.json."""
    here = os.path.join(project.root, folder)
    if re.search(r"(?<!\\);", script) or TS_MORE_THAN_ONE.search(script):
        return f"{where} runs more than one pass, or stops at the first failure: {script.strip()[:80]}"
    try:
        manifest = json.loads(read(os.path.join(here, "package.json")))
    except (OSError, ValueError):
        manifest = {}
    jest = manifest.get("jest") if isinstance(manifest, dict) else None
    if isinstance(jest, dict) and jest.get("bail"):
        return f"{where}: package.json sets jest's bail"
    named = [os.path.normpath(os.path.join(here, c)) for c in TS_CONFIG_FLAG.findall(script)]
    try:
        found = [os.path.join(here, f) for f in sorted(os.listdir(native(here))) if TS_CONFIG.match(f)]
    except OSError:
        found = []
    budget = set()
    for path in named + found:
        why = ts_read_imports(project, path, budget)
        if why:
            return why
    return ""


def ts_retry_blocker(project, command: str, failed: list, dirs: dict, lines: list, commands: list) -> str:
    """Why a red run may hold a pass that never ran, or a rerun may not run what failed: a second pass
    after `&&`, a run that stops at its first failure (`-r`, `--bail`, a config's `bail`), a file that
    failed in one vitest project rerun by a runner pinned to `--project`. Reads the command, the root
    and package scripts and repository files it runs, each failed task's package script and config,
    and the root config when no task runner ran. It cannot read every wrapper: setting
    `tests.retry_files` vouches for the rest. Empty when none is found."""
    root, seen, todo = ts_scripts(project.root), set(), [("tests.affected", command, 0)]
    while todo:
        where, text, depth = todo.pop()
        if where.endswith(".sh"):
            return f"{where} is a shell script: spry cannot tell whether it runs one pass"
        code = where.endswith(TS_CODE)
        for part in ([t[1:-1] for t in TS_STRING.findall(text)] if code else [text]):   # in code, only its strings run
            commandish = not code or TS_COMMANDISH.search(part)
            if TS_MORE_THAN_ONE.search(part) or (commandish and re.search(r"(?<!\\);", part)):
                return f"{where} runs more than one pass, or stops at the first failure: {part.strip()[:80]}"
            if depth >= 4:
                continue
            for package, name in TS_PACKAGE_SCRIPT.findall(part):
                folder = dirs.get(package) or (package if os.path.isfile(native(os.path.join(project.root, package, "package.json"))) else
                                               next((d for n, d in ts_package_dirs(project).items() if n == package or n.endswith("/" + package)), None))
                if folder is None:
                    return f"{where} runs `{name}` in {package}, which spry cannot find"
                script = ts_scripts(os.path.join(project.root, folder)).get(name)
                why = ts_folder_blocker(project, folder, str(script or ""), f"{package}'s `{name}` script")
                if why:
                    return why
            for name in TS_SCRIPT_NAMED.findall(part):
                if name in root and "script " + name not in seen:
                    seen.add("script " + name)
                    todo.append(("script " + name, str(root[name]), depth + 1))
            for rel in TS_FILE_RUN.findall(part):
                path = os.path.normpath(os.path.join(project.root, rel))
                if rel not in seen and path.startswith(project.root + os.sep) and os.path.isfile(native(path)):
                    seen.add(rel)
                    todo.append((os.path.relpath(path, project.root).replace(os.sep, "/"), read(path), depth + 1))
    for package, task in failed:
        folder = dirs.get(package)
        if folder is None:
            return f"{package}: no package.json names it"
        script = ts_scripts(os.path.join(project.root, folder)).get(task)
        if not isinstance(script, str):
            return f"{package} has no `{task}` script spry can read"
        why = ts_folder_blocker(project, folder, script, f"{package}'s `{task}` script")
        if why:
            return why
    if not failed:   # one run from the root: the root config, and a `-c` the command names
        why = ts_folder_blocker(project, "", command, "tests.affected")
        if why:
            return why
    if any(TS_BADGE.search(line) for line in lines) and any("--project" in c for c in commands):
        return "a file failed in one vitest project, and its falsify runner picks a project with --project"
    return ""


STACK_MODULES.append(StackModule(
    "ts", "TypeScript / Node",
    words=("vitest", "jest", "mocha", "ava", "playwright", "pnpm", "npm", "npx", "yarn", "bunx", "turbo", "tsc",
           "eslint", "oxlint", "prettier", "biome", "node_modules"),
    markers=("package.json",),
    skip_dirs=("node_modules", ".turbo", ".next"),
    test_files=(r".+\.(test|spec)\.[^./]+",),
    expect_files=(r".+\.(test|spec)\.[^./]+",),
    failed=(
        r"\s*Tests\s+\d+ failed",               # vitest
        r"Tests:\s+\d+ failed",                 # jest
        r"\s*\d+ failing\b",                    # mocha
        r"(# |ℹ )fail [1-9]",                   # node --test
    ),
    broken=(r'"before (all|each)" hook',),       # a mocha hook that failed before its tests
    # vitest (`✓ path (3 tests) 120ms`, `❯ path (3 tests | 1 failed) 1.2s`, a project's badge `|unit|`, or
    # `unit` once colour is stripped), jest (`PASS path (5.1 s)`,
    # the time only when slow). A line that names a test, not a file (`FAIL path > test`), is not a file run.
    ran_file=(r"[✓✔❯×✗↓]\s+(?:\|[^|\s]+\|\s+|[\w.-]+\s+)?([^\s:>|]+\.[A-Za-z]{1,5})\s+\(\d+ tests?[^)]*\)"
              r"(?:\s+(\d+(?:\.\d+)?)\s*(ms|s)\b)?",
              r"\b(?:PASS|FAIL)\s+(?:[\w@./-]+\s+)??([^\s:>|]+\.[A-Za-z]{1,5})"
              r"(?:\s+\((\d+(?:\.\d+)?)\s*(ms|s)\))?\s*$"),
    # oxlint (`error unicorn(no-array-sort):`, `× eslint(no-var):`), tsc (`error TS2741`), eslint's own
    # report (`3:7  error  …  no-var`); biome (`lint/style/noVar`) matches inside a path too, so it
    # goes after every module's precise rows
    check_rules=(r"(?:\berror|[×✖])\s+([a-z][\w-]*\([\w@/.-]+\))\s*:",
                 r"\berror\s+(TS\d+)\b",
                 r"^\s*\d+:\d+\s+error\s+.*?\s{2,}(@?[a-z][\w@/.-]*)\s*$"),
    check_rules_last=(r"\b(lint/[a-z0-9]+/\w+)\b",),
    skip_lines=(r"\b(?:it|test|describe)\.(?:skip|todo)\s*\(", r"\bx(?:it|describe|test)\s*\("),
    not_run=(r"\b(?:it|test|describe|context)\.(?:skip|todo)\b", r"\bx(?:it|test|describe)\s*\("),
    # a matcher on a line of its own (`.toBe(1)` under `expect(x)`) counts too
    assertions=(r"\bexpect\s*\(", r"^\s*\.(?:not\.|resolves\.|rejects\.)*to[A-Z]\w*\s*\("),
    name_format=(r"%%", r"%[sdifjoOcp#]", r"\$#", r"\$\w+(?:\.\w+)*"),   # a table test's filled-in name
    share=("node_modules",),
    # A worktree borrows the main tree's installed dependencies, which pnpm 11 judges stale and tries to
    # reinstall before any script — a red baseline for every control. The main tree installed them.
    worktree_env={"npm_config_verify_deps_before_run": "false", "pnpm_config_verify_deps_before_run": "false"},
    pace={"runners": ("vitest", "jest", "playwright", "mocha", "ava"),
          "package_heads": ("npx", "pnpm", "npm", "yarn", "bunx"),
          "strip_heads": ("npx",),
          "package_test": ("vitest", "jest", "playwright"),
          "fast_tools": ("tsc", "eslint", "prettier", "biome"),
          "package_fast": ("tsc", "eslint", "prettier")},
    files=TS_FILES,
    drivers={"vitest": {"file": "vitest-driver.mjs", "default": True}},
    warm={"extensions": ("", ".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs", "/index.ts", "/index.tsx", "/index.js"),
          "no_breaker": (".vue", ".svelte", ".mdx", ".astro"),   # a stray line in their outer text may still parse
          "strip": (r"\.[mc]?js$", 3)},                          # `./a.js` names `a.ts` in TS
    hints={"related": ("npx vitest related --run {files}",), "list": ("vitest list {files}",)},
    # what a red run prints once per run, with the failed test files it counts: vitest, jest
    summaries=(r"\bTest Files\s+(\d+) failed", r"\bTest Suites:\s+(\d+) failed"),
    # what a run that ran no test file prints, though it may exit 0
    no_tests=(r"\bNo test files found\b", r"\bNo tests found\b"),
    # what says a run did not finish, or failed outside any file: vitest's unhandled errors, a coverage
    # threshold, a config that would not load; pnpm `-r` and npm workspaces stopping at the first failure
    incomplete=(r"\bUnhandled Errors?\b", r"^\s*Errors\s+\d+ errors?\b", r"\bERROR: Coverage\b",
                r"failed to load config", r"\bStartup Error\b", r"ERR_PNPM_RECURSIVE_RUN_FIRST_FAIL",
                r"\bnpm (?:ERR!|error) workspace\b"),
    borrow=ts_borrow,
    parallel_blocker=ts_parallel_blocker,
    package_dirs=ts_package_dirs,
    task_runs=ts_task_runs,
    retry_blocker=ts_retry_blocker,
    summary_short=ts_summary_short,
))
# module: stacks/py/stack.py
PY_FILES = {
}


# ---------------------------------------------------------------- stack: Python

STACK_MODULES.append(StackModule(
    "py", "Python",
    words=("pytest", "unittest", "ruff", "mypy", "flake8", "xdist", "testmon", "venv"),
    markers=("pyproject.toml", "setup.py"),
    skip_dirs=("__pycache__", ".venv", "venv"),
    test_files=(r"test_.+\.py", r".+_test\.py"),
    expect_files=(r"test_.+\.py",),
    failed=(
        r"(=+ )?\d+ failed\b",                  # pytest
        r"FAILED \((failures|errors)=",         # unittest: an exception other than an assert is an error
    ),
    # a test module that would not import, which unittest counts as an error
    broken=(r"unittest\.loader\._FailedTest", r"Failed to import test module"),
    failing_file=(r"\b(?:FAILED|ERROR)\s+([^\s:]+\.py)(?=::|\s|$)",),
    # a collection error stops pytest's whole session; it ran no test of any file
    incomplete=(r"^Interrupted: .* during collection", r"^_* ERROR collecting\b"),
    no_tests=(r"\bno tests ran\b",),   # `ERROR path` for one that would not load
    # `path ....  [ 50%]`, `path::test PASSED`, xdist's `PASSED path::test`
    ran_file=(r"^([^\s:]+\.py)(?:\s+[.sSFExX]+(?:\s+\[\s*\d+%\])?\s*$|::\S+\s+(?:PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b)",
              r"\b(?:PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\s+([^\s:]+\.py)::"),
    # ruff and flake8 (`a.py:1:1: F401`, `F401 [*] …`), mypy (`error: … [arg-type]`)
    check_rules=(r":\d+:\d+:\s+([A-Z]{1,4}\d{2,4})\b",
                 r"^([A-Z]{1,4}\d{2,4})\s+(?:\[\*\]\s+)?\S",
                 r"\berror:.*\[([a-z][a-z0-9-]+)\]\s*$"),
    skip_lines=(r"@pytest\.mark\.(?:skip|xfail)", r"@unittest\.skip", r"\bpytest\.skip\("),
    not_run=(r"@pytest\.mark\.(?:skip|xfail)\b", r"@unittest\.skip"),
    share=(".venv", "venv"),
    pace={"runners": ("pytest",), "fast_tools": ("ruff", "mypy")},
    hints={"list": ("pytest --collect-only -q {files}",)},
))
# module: stacks/go/stack.py
GO_FILES = {
}


# ---------------------------------------------------------------- stack: Go

STACK_MODULES.append(StackModule(
    "go", "Go",
    words=("go test", "go.mod"),
    markers=("go.mod",),
    failed=(r"\s*--- FAIL: ",),
    skip_lines=(r"\bt\.Skip\w*\(",),
    not_run=(r"\bt\.Skip\(",),
    assertions=(r"\bt\.(?:Error|Errorf|Fatal|Fatalf|Fail)\b", r"\brequire\.\w+\("),   # testing, testify's require
    pace={"test_heads": ("go",)},
))
# module: stacks/rust/stack.py
RUST_FILES = {
}


# ---------------------------------------------------------------- stack: Rust

STACK_MODULES.append(StackModule(
    "rust", "Rust",
    words=("cargo", "Cargo.toml"),
    markers=("Cargo.toml",),
    failed=(r"test result: FAILED\.",),
    pace={"test_heads": ("cargo",)},
))
# module: stacks/ruby/stack.py
RUBY_FILES = {
}


# ---------------------------------------------------------------- stack: Ruby

STACK_MODULES.append(StackModule(
    "ruby", "Ruby",
    words=("rspec", "Gemfile"),
    markers=("Gemfile",),
    failed=(r"\d+ examples?, [1-9]\d* failures?",),
))
# module: joined.py
# ---------------------------------------------------------------- joined: the tables core reads

# Every table below is core's generic rows, then each stack module's in module order (stack.py).
# STACK_ROWS keeps the rows each table was joined from, for tests/test_stack.py.
STACK_ROWS: dict = {}


def stack_rows(table: str, field: str, generic=()) -> list:
    rows = list(generic) + [row for m in STACK_MODULES for row in getattr(m, field)]
    STACK_ROWS[table] = rows
    return rows


def stack_regex(table: str, field: str, generic=(), whole=False):
    """One regex: each row in a group of its own, its anchors kept inside it."""
    joined = "|".join("(?:" + row + ")" for row in stack_rows(table, field, generic))
    return re.compile("^(?:" + joined + ")$" if whole else joined)


def stack_pace(field: str) -> tuple:
    words = tuple(word for m in STACK_MODULES for word in m.pace.get(field, ()))
    STACK_ROWS["PACE_" + field.upper()] = list(words)
    return words


# A test file by its name alone. Anything else `tests.match` takes — a conftest, a Go `_test.go`
# helper its package shares unnamed — may feed tests that never mention it.
TEST_FILE_NAME = stack_regex("TEST_FILE_NAME", "test_files", whole=True)
EXPECT_FILE_NAME = stack_regex("EXPECT_FILE_NAME", "expect_files", (r".+_test\.[^./]+",), whole=True)  # a helper or fixture runs no test
SKIP_DIRS = set(stack_rows("SKIP_DIRS", "skip_dirs", (".git", ".spry", "dist", "build", "coverage", ".idea", "target")))
PACKAGE_MARKERS = tuple(stack_rows("PACKAGE_MARKERS", "markers", ("pom.xml", "build.gradle")))
# A citation on one of these lines proves nothing: the test is skipped or not written yet.
NOT_RUN = stack_regex("NOT_RUN", "not_run")
# What a test asserts with — a line holding one, removed or changed, may have loosened the test.
ASSERTION_LINE = stack_regex("ASSERTION_LINE", "assertions", (r"\bassert\w*\b", r"\.should\b"))
# A test switched off: a line added with one of these runs nothing.
SKIP_LINE = stack_regex("SKIP_LINE", "skip_lines")
NAME_FORMAT = stack_regex("NAME_FORMAT", "name_format")

# What a runner prints when a test failed — not when it broke before any test could (no database,
# a port in use, an import error, a package manager refusing to run). A runner's `failed` replaces
# these. A line may carry a task runner's `api:test: ` or docker compose's `api-1  | ` in front.
LINE_PREFIX = r"^(?:[\w@./-]+:[\w:-]+: |[\w.-]+\s+\| )?"
FAILED_PATTERNS = tuple(LINE_PREFIX + p for p in stack_rows("FAILED_PATTERNS", "failed"))
# Output that says the run broke, whatever else it reports.
BROKEN_PATTERNS = tuple(stack_rows("BROKEN_PATTERNS", "broken"))
# A failed test's file, as the runner prints it (`FAIL [project|\|project\|] path`, `FAILED path::test`).
# A path that names no test file is dropped when `gate --failed` looks for it in the project.
FAILING_FILE = tuple(re.compile(p) for p in stack_rows(
    "FAILING_FILE", "failing_file", (r"\bFAIL(?:ED)?\s+(?:\|[^|\s]+\|\s+|[\w.-]+\s+)?([^\s:>|]+\.[A-Za-z]{1,5})(?=[\s>:]|$)",)))
# A test file the runner ran, passed or failed, as it printed it, with its seconds when it printed them.
RAN_FILE = tuple(re.compile(p) for p in stack_rows("RAN_FILE", "ran_file"))
# A task runner's `@pulse/ui:test: ` in front of a line: the package, then the task.
TASK_LINE = re.compile(r"^([\w@./-]+):([\w:-]+): ")
# What a red run prints once, counting the test files that failed (group 1) — what proves the run
# finished, so rerunning only the files it names reruns all that failed (`tests.retry_files`).
SUMMARIES = tuple(re.compile(p) for p in stack_rows("SUMMARIES", "summaries"))
# What says a run did not finish, or failed outside any test file.
INCOMPLETE = stack_regex("INCOMPLETE", "incomplete")
# What a run that ran no test prints, though it may pass.
NO_TESTS = stack_regex("NO_TESTS", "no_tests")
# The rule a failed check names on a line of its output — what `pace` counts red gates by (§17). The
# first pattern a line matches is its rule: every module's precise rows, then its catch-all ones.
GATE_RULES = tuple(re.compile(p) for p in stack_rows("GATE_RULES", "check_rules") + stack_rows("GATE_RULES_LAST", "check_rules_last"))
STACK_ROWS["GATE_RULES"] = [p.pattern for p in GATE_RULES]
DEFAULT_SHARE = tuple(stack_rows("DEFAULT_SHARE", "share"))
WORKTREE_ENV = {k: v for m in STACK_MODULES for k, v in m.worktree_env.items()}

PACE_RUNNERS = set(stack_pace("runners"))
PACE_PACKAGE_HEADS = stack_pace("package_heads")
PACE_STRIP_HEADS = stack_pace("strip_heads")
PACE_TEST_HEADS = stack_pace("test_heads")
PACE_PACKAGE_TEST = stack_pace("package_test")
PACE_FAST_TOOLS = stack_pace("fast_tools")
PACE_PACKAGE_FAST = stack_pace("package_fast")

WARM_IMPORT_EXTENSIONS = tuple(ext for m in STACK_MODULES for ext in m.warm.get("extensions", ()))
WARM_NO_BREAKER = tuple(ext for m in STACK_MODULES for ext in m.warm.get("no_breaker", ()))
WARM_IMPORT_STRIP = tuple(tuple(m.warm["strip"]) for m in STACK_MODULES if m.warm.get("strip"))
STACK_ROWS["WARM_IMPORT_EXTENSIONS"], STACK_ROWS["WARM_NO_BREAKER"] = list(WARM_IMPORT_EXTENSIONS), list(WARM_NO_BREAKER)

# Example commands a message gives, by kind: `related`, `list`.
STACK_HINTS = {kind: [h for m in STACK_MODULES for h in m.hints.get(kind, ())] for kind in ("related", "list")}
# The warm driver `{driver}` names: the one any module marks `default`.
STACK_DRIVER = next((m.files[d["file"]] for m in STACK_MODULES for d in m.drivers.values() if d.get("default")), "")
# module: model.py
# ---------------------------------------------------------------- model

@dataclass
class Problem:
    path: str
    line: int
    message: str
    level: str = "error"

    def __str__(self):
        return f"{self.path}:{self.line}: {self.level}: {self.message}"


@dataclass(eq=False)
class Item:
    type: str
    id: str
    num: int
    doc: str                     # absolute path of README.md, or of the slice file
    folder: str | None           # absolute folder, None for a slice
    fm: dict
    text: str
    body_start: int
    parent: "Item | None" = None
    container: str | None = None
    children: list = field(default_factory=list)
    acs: dict = field(default_factory=dict)       # story: "AC-1" → {"dropped": bool, "line": int}

    @property
    def title(self) -> str:
        return self.fm.get("title", "")

    @property
    def state(self) -> str:
        return self.fm.get("state", "")

    @property
    def label(self) -> str:
        return f"{self.id} {self.title}".strip()

    def kids(self, kind: str):
        return [c for c in self.children if c.type == kind]

    def ancestors(self):
        node, out = self.parent, []
        while node:
            out.append(node)
            node = node.parent
        return out


TS_ID = re.compile(r"^TS-(\d+)-(\d+)\b")                      # `### TS-1-2 · …`: scenario 2 of S-1
COVERS_REF = re.compile(r"(?:\b([A-Z]+-\d+)/)?\b(AC-\d+)\b")       # `AC-1`, or another story's `S-2/AC-2`
SCENARIO_META = re.compile(r"\*\*(Covers|Type|Where|Ready)\*\*\s*([^·]*)")


def checks_scenarios(text: str, story_id: str) -> list:
    """Each scenario of a story's checks.md, in order. A scenario is a heading that starts with its ID
    (`### TS-1-2 · …`) or, before IDs, with its criteria (`### AC-1, AC-3 · …`), or one with a
    `**Covers**` line — anywhere but under `## Check log` and `## Runs under writ`. Covers names its
    criteria, another story's as `S-2/AC-2`; `covers` holds (story, AC), the story `""` for this one.
    `key` is what a check-log row runs: the ID, else the name. `text` is what a reader checks: the name
    and the body, without the heading's form or Covers, so giving IDs changes no scenario's text."""
    lines, heads, out = text.split("\n"), sections(text), []
    skip = [(at, end) for _l, title, at, end in heads if title.lower() in ("check log", "runs under writ")]
    fixed = [at for _l, title, at, _e in heads if TS_ID.match(title) or SCENARIO_ACS.match(title)]
    for _level, title, at, end in heads:
        if any(s <= at < e for s, e in skip):
            continue
        ts, legacy = TS_ID.match(title), SCENARIO_ACS.match(title)
        # a scenario runs to the next scenario heading; a heading that is one only by its Covers line,
        # to the next heading of any kind — so `## Scenarios` never takes a Covers line below it
        end = min([end] + [h[2] for h in heads if h[2] > at and (h[2] in fixed or not (ts or legacy))])
        meta, meta_line, fence = {}, None, False
        for i in range(at + 1, end):
            if FENCE.match(lines[i]):
                fence = not fence
            if fence or FENCE.match(lines[i]):
                continue
            for key, value in SCENARIO_META.findall(lines[i]):
                meta.setdefault(key, (value.strip(), i))
                meta_line = i if meta_line is None else meta_line
        if not (ts or legacy or "Covers" in meta):
            continue
        name = (title[(ts or legacy).end():] if ts or legacy else title).strip(" ·-—")
        covers = [("", ac) for ac in re.findall(r"AC-\d+", legacy.group(1))] if legacy and not ts else []
        for story, ac in COVERS_REF.findall(meta.get("Covers", ("", 0))[0]):
            ref = ("" if story in ("", story_id) else story, ac)
            if ref not in covers:
                covers.append(ref)
        ready = meta.get("Ready", ("yes", 0))[0]
        out.append({"id": ts.group(0) if ts else "", "name": name, "title": title, "covers": covers,
                    "key": ts.group(0) if ts else "name:" + scenario_key(name),
                    "type": meta.get("Type", ("", 0))[0], "where": meta.get("Where", ("", 0))[0],
                    "ready": ready.lower().startswith("yes"),
                    "waits": ready[2:].strip(" —-–:,") if ready.lower().startswith("no") else "",
                    "line": at + 1, "start": at, "end": end, "meta_line": meta_line,
                    "covers_line": meta["Covers"][1] if "Covers" in meta else None})
    for n, sc in enumerate(out):
        sc["stop"] = min(out[n + 1]["start"] if n + 1 < len(out) else len(lines), sc.pop("end"))
        body = [re.sub(r"\*\*Covers\*\*\s*[^·]*·?\s*", "", line).rstrip() for line in lines[sc["start"] + 1:sc["stop"]]]
        sc["text"] = "\n".join([sc["name"]] + body).strip()
    return out


def check_log_rows(text: str):
    """(line index, {column: cell}) for each dated row of `## Check log`, its columns read from the
    header row: `Date | AC | Scenario | Build | By | Result | Notes`, the AC and Scenario columns
    each optional. A log with no header reads as `Date | AC | Build | By | Result | Notes`."""
    cols = ["date", "ac", "build", "by", "result", "notes"]
    for i, cells in table_rows(section_lines(text, "Check log") or []):
        if cells and cells[0].lower() == "date":
            cols = [c.lower() for c in cells]
            continue
        if "result" in cols and cells and DATE.match(cells[0]) and len(cells) > cols.index("result"):
            yield i, {c: (cells[n] if n < len(cells) else "") for n, c in enumerate(cols)}


def find_scenario(scenarios: list, named: str, ac: str = "") -> list:
    """The scenarios a check-log row names, by ID or by name (case and spacing do not matter) —
    only those covering `ac` of their own story when the row names one."""
    want = named.strip().upper() if TS_ID.match(named.strip().upper()) else None
    found = [sc for sc in scenarios if (sc["id"] == want if want else scenario_key(sc["name"]) == scenario_key(named))]
    return [sc for sc in found if ("", ac) in sc["covers"]] if ac else found


class Project:
    def __init__(self, root: str, load: bool = True, config: dict | None = None):
        """`load=False` reads the config alone — or takes `config`, read from another commit — for
        `new`, `claim` and `release`, which open only the files they write (`Names`)."""
        self.root = os.path.abspath(root)
        self.spry = os.path.join(self.root, "spry")
        self.plan_dir = os.path.join(self.spry, "plan")
        self.problems: list[Problem] = []
        config_path = os.path.join(self.spry, "spry.config.json")
        try:
            self.config = config if config is not None else json.loads(read(config_path))
        except FileNotFoundError:
            raise SystemExit(f"no spry/spry.config.json under {self.root}")
        except json.JSONDecodeError as e:
            raise SystemExit(f"spry/spry.config.json is not valid JSON: {e}")
        self.ids = {**DEFAULT_IDS, **self.config.get("ids", {})}
        self.levels = self.config.get("levels") or DEFAULT_LEVELS
        self.type_of_prefix = {v: k for k, v in self.ids.items()}
        self.item_dir = re.compile(r"^([A-Z]+)-(\d+)(?:-[a-z0-9][a-z0-9-]*)?$")
        self.slice_file = re.compile(r"^" + re.escape(self.ids["slice"]) + r"-(\d+)(?:-[a-z0-9][a-z0-9-]*)?\.md$")
        self.items: dict[str, Item] = {}
        self.top: list[Item] = []
        self.decisions: dict[str, str] = {}
        self._memo: dict = {}
        self.scenarios: dict = {}   # story ID → [scenario in its checks.md], for the QA page
        self.runs: dict = {}        # story ID → [check-log row]
        if not load:
            self.tests, self.manual = {}, {}
            return
        self._load_plan()
        self._load_decisions()
        self.tests = self._scan_tests()
        self.manual = self._load_checks()

    # -- paths

    def rel(self, path: str) -> str:
        return os.path.relpath(path, self.root).replace(os.sep, "/")

    def problem(self, path: str, line: int, message: str, level: str = "error"):
        self.problems.append(Problem(self.rel(path), line, message, level))

    def readable(self, path: str) -> str | None:
        """The file's text, or None and a problem named once: one file the system refuses must not
        stop every command."""
        try:
            return read(path)
        except OSError as e:
            message = f"cannot be read: {e.strerror or e}"
            if Problem(self.rel(path), 0, message) not in self.problems:
                self.problem(path, 0, message)
            return None

    def of_type(self, kind: str):
        return [i for i in self.items.values() if i.type == kind]

    # -- loading

    def _load_plan(self):
        if not os.path.isdir(native(self.plan_dir)):
            self.problem(self.spry, 0, "no spry/plan/ folder")
            return
        self._walk(self.plan_dir, None)

    def _walk(self, folder: str, parent: Item | None):
        for name in sorted(os.listdir(native(folder)), key=natural_key):
            path = os.path.join(folder, name)
            if name.startswith(".") or name in ("__pycache__",):
                continue
            if os.path.isdir(native(path)):
                if name in CONTAINERS and parent is not None:
                    for sub in sorted(os.listdir(native(path)), key=natural_key):
                        sub_path = os.path.join(path, sub)
                        if sub.startswith("."):
                            continue
                        if os.path.isdir(native(sub_path)):
                            self._add_folder(sub_path, parent, name)
                        else:
                            self.problem(sub_path, 0, f"only {CONTAINERS[name]} folders belong in {name}/")
                    continue
                self._add_folder(path, parent, None)
            elif name == "README.md":
                continue
            elif name == "checks.md" and parent is not None and parent.type == "story":
                continue
            elif self.slice_file.match(name):
                self._add_slice(path, parent)
            else:
                self.problem(path, 0, "not part of the plan — expected an item folder, a slice, README.md or checks.md")

    def _make(self, kind: str, ident: str, num: int, doc: str, folder: str | None,
              parent: Item | None, container: str | None):
        text = self.readable(doc)
        if text is None:
            return None
        fm, body_start, errors = parse_front_matter(text)
        for line, message in errors:
            self.problem(doc, line, message)
        item = Item(kind, ident, num, doc, folder, fm or {}, text, body_start, parent, container)
        if ident in self.items:
            self.problem(doc, 1, f"{ident} is also {self.rel(self.items[ident].doc)} — rename the newer one (`next {kind}`)")
        else:
            self.items[ident] = item
        if fm is not None:
            if fm.get("id") != ident:
                self.problem(doc, 2, f"front-matter id `{fm.get('id', '')}` does not match the name `{ident}`")
            for key in ("title", "state"):
                if not fm.get(key):
                    self.problem(doc, 1, f"front-matter has no `{key}`")
            states = SLICE_STATES if kind == "slice" else PLAN_STATES
            if fm.get("state") and fm["state"] not in states:
                self.problem(doc, 1, f"state `{fm['state']}` is not one of {', '.join(sorted(states))}")
        if parent is None:
            self.top.append(item)
        else:
            parent.children.append(item)
        return item

    def _add_folder(self, path: str, parent: Item | None, container: str | None):
        m = self.item_dir.match(os.path.basename(path))
        kind = self.type_of_prefix.get(m.group(1)) if m else None
        if not m or kind in (None, "slice", "decision"):
            self.problem(path, 0, "folder name is not `<PREFIX>-<n>-<slug>` for a plan item")
            return
        readme = os.path.join(path, "README.md")
        if not os.path.isfile(native(readme)):
            self.problem(path, 0, f"{m.group(1)}-{m.group(2)} has no README.md")
            return
        if not self._placed_well(kind, parent, container):
            where = f"{parent.type} {parent.id}" if parent else "the top of the plan"
            self.problem(readme, 1, f"a {kind} cannot sit under {where}" + (f"/{container}" if container else ""))
        item = self._make(kind, f"{m.group(1)}-{m.group(2)}", int(m.group(2)), readme, path, parent, container)
        if item is None:
            return
        if kind == "story":
            item.acs = self._acceptance_criteria(item)
        self._walk(path, item)

    def _add_slice(self, path: str, parent: Item | None):
        m = self.slice_file.match(os.path.basename(path))
        if parent is None or parent.type not in ("story", "task", "bug"):
            self.problem(path, 1, "a slice must sit in a story, task or bug folder")
        item = self._make("slice", f"{self.ids['slice']}-{m.group(1)}", int(m.group(1)), path, None, parent, None)
        if item and "covers" in item.fm and not isinstance(item.fm["covers"], list):
            self.problem(path, 1, "`covers` must be a list: `covers: [AC-1]`")

    def _placed_well(self, kind: str, parent: Item | None, container: str | None) -> bool:
        if container:
            if CONTAINERS[container] != kind or parent is None:
                return False
            if kind == "task":
                return parent.type in self.levels[:-1]
            return parent.type in self.levels[-2:]
        if kind in ("task", "bug"):
            return False
        if parent is None:
            return kind == self.levels[0]
        if parent.type not in self.levels:
            return False
        at = self.levels.index(parent.type)
        return at + 1 < len(self.levels) and self.levels[at + 1] == kind

    def _acceptance_criteria(self, story: Item):
        found = {}
        lines = section_lines(story.text, "Acceptance criteria") or []
        for i, cells in table_rows(lines):
            m = re.fullmatch(r"(~~)?(AC-\d+)(~~)?", cells[0]) if cells else None
            if m:
                if m.group(2) in found:
                    self.problem(story.doc, i + 1, f"{m.group(2)} appears twice")
                found[m.group(2)] = {"dropped": bool(m.group(1)), "line": i + 1}
        return found

    def _load_decisions(self):
        folder = os.path.join(self.spry, "knowledge", "decisions")
        if not os.path.isdir(native(folder)):
            return
        prefix = self.ids["decision"]
        for name in sorted(os.listdir(native(folder)), key=natural_key):
            m = re.match(r"^(" + re.escape(prefix) + r"-\d+)\b", name)
            if m and name.endswith(".md"):
                if m.group(1) in self.decisions:
                    self.problem(os.path.join(folder, name), 1, f"{m.group(1)} is used twice")
                self.decisions[m.group(1)] = os.path.join(folder, name)

    def _test_globs(self):
        patterns = self.config.get("tests", {}).get("match") or DEFAULT_TEST_MATCH
        real = [g for g in patterns if not re.search(r"<[^>]*>", g)]
        if len(real) < len(patterns) and not getattr(self, "_warned_match", False):
            self._warned_match = True
            self.problem(os.path.join(self.spry, "spry.config.json"), 0,
                         "tests.match is still the template's placeholder — using the defaults until it is set")
        return [glob_regex(g) for g in (real or DEFAULT_TEST_MATCH)]

    def _scan_tests(self):
        """{"S-1/AC-1": [(rel path, line, test name)]} from every test file outside spry/.

        Only a citation inside a string — a test's title, a docstring, a parametrize id — counts.
        One in a comment or in code is listed in `self.unproving`, so `check` can say why.
        A bug's or a task's ID in a test's name (`B-4 …`, `T-7 …`) goes to `self.item_tests`, the same
        way: neither has criteria, so falsify of its slice expects the bug or the task itself."""
        story = re.escape(self.ids["story"])
        ref = re.compile(r"(?<![A-Za-z0-9])(" + story + r"-\d+)/(AC-\d+)(?!\d)")
        marks = tuple(self.ids[k] + "-" for k in ("bug", "task"))
        # not inside another word, a path or a file name: `SUB-2`, `fixtures/B-4.json`, `B-7.json`
        bug = re.compile(r"(?<![A-Za-z0-9_/-])((?:" + "|".join(re.escape(self.ids[k]) for k in ("bug", "task"))
                         + r")-\d+)(?!\d|\.\w|/\w+\.)")
        globs, found = self._test_globs(), {}
        self.unproving, self.item_tests, self.item_unproving = [], {}, []
        for dirpath, dirnames, filenames in walk_dir(self.root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
            if os.path.abspath(dirpath) == self.root and "spry" in dirnames:
                dirnames.remove("spry")
            for name in filenames:
                path = os.path.join(dirpath, name)
                rel = self.rel(path)
                if not any(g.match(rel) for g in globs):
                    continue
                try:
                    if os.path.getsize(native(path)) > 2_000_000:
                        continue
                    text = read(path)
                except (UnicodeDecodeError, OSError):
                    continue
                triple = None
                for n, line in enumerate(text.split("\n"), 1):
                    hits = list(ref.finditer(line)) if "/AC-" in line else []
                    bugs = list(bug.finditer(line)) if any(m in line for m in marks) else []
                    if not hits and not bugs and '""' not in line and "''" not in line:
                        continue  # no citation, and no triple quote to open or close: nothing to track
                    spans, triple_after = string_spans(line, triple)
                    if bugs and not NOT_RUN.search(line):
                        comment = COMMENT_LINE.match(line) and triple is None
                        for m in bugs:
                            span = None if comment else next((s for s in spans if s[0] <= m.start() < s[1]), None)
                            if span is None:
                                self.item_unproving.append((rel, n, m.group(1)))
                            else:
                                self.item_tests.setdefault(m.group(1), []).append(
                                    (rel, n, line[span[0]:span[1]].strip()))
                    if hits and not NOT_RUN.search(line):
                        comment = COMMENT_LINE.match(line) and triple is None
                        for m in hits:
                            span = None if comment else next(
                                (s for s in spans if s[0] <= m.start() < s[1]), None)
                            key = f"{m.group(1)}/{m.group(2)}"
                            if span is None:
                                self.unproving.append((rel, n, key))
                            else:
                                found.setdefault(key, []).append((rel, n, line[span[0]:span[1]].strip()))
                    triple = triple_after
        # a folder is walked in the file system's order, which differs between machines; `index` writes
        # these lists into READMEs, so they are sorted here or a clean tree is rewritten on another machine
        for tests in (*found.values(), *self.item_tests.values()):
            tests.sort(key=lambda t: (t[0], t[1]))
        self.unproving.sort(key=lambda t: (t[0], t[1]))
        self.item_unproving.sort(key=lambda t: (t[0], t[1]))
        return found

    def _load_checks(self) -> dict:
        """{story ID: {"AC-1": (date, build, by, result, line, checks.md path)}} — the row that decides
        each criterion. Every story's checks.md is read first, since a scenario may cover another
        story's criterion (`S-2/AC-2`) and its runs count there too. A run is kept per scenario, a row
        naming none being a run of the whole criterion: `fail` while the latest run of any scenario
        failed, and that row; else the latest row. Fills `self.scenarios` and `self.runs`, filed under
        each story they cover, for the QA page."""
        stories = self.of_type("story")
        for story in stories:
            self.scenarios[story.id], self.runs[story.id] = [], []
        for story in stories:
            self._read_checks(story)
        manual = {}
        for story in stories:
            decided = manual[story.id] = {}
            for ac in dict.fromkeys(r["ac"] for r in self.runs[story.id]):
                rows = sorted((r for r in self.runs[story.id] if r["ac"] == ac), key=lambda r: (r["date"], r["path"], r["line"]))
                latest = {}
                for r in rows:
                    if not r["key"]:
                        latest = {}
                    latest[r["key"]] = r
                failed = [r for r in latest.values() if r["result"] == "fail"]
                r = max(failed, key=lambda r: (r["date"], r["path"], r["line"])) if failed else rows[-1]
                decided[ac] = (r["date"], r["build"], r["by"], "fail" if failed else r["result"], r["line"], r["path"])
        return manual

    def _read_checks(self, story: Item) -> None:
        """One story's checks.md: its scenarios, checked — an ID of this story and unique, criteria
        that exist — and its check-log rows, each filed under every criterion it runs."""
        path = os.path.join(story.folder, "checks.md")
        if not os.path.isfile(native(path)):
            return
        text = read(path)
        scenarios, number, seen = checks_scenarios(text, story.id), story.id.split("-", 1)[-1], {}
        for sc in scenarios:
            if sc["id"]:
                if sc["id"].split("-")[1] != number:
                    self.problem(path, sc["line"], f"{sc['id']} is not an ID of {story.id}'s scenarios — they are TS-{number}-<n>")
                if sc["id"] in seen:
                    self.problem(path, sc["line"], f"{sc['id']} is already the scenario at line {seen[sc['id']]}")
                seen.setdefault(sc["id"], sc["line"])
            if not sc["covers"]:
                self.problem(path, sc["line"], f"scenario `{sc['title']}` covers no criterion — add `**Covers** AC-n`")
            filed = {story.id: []}   # a scenario is listed in its own story even when it covers only another's
            for other, ac in sc["covers"]:
                target = self.items.get(other) if other else story
                if target is None or target.type != "story":
                    self.problem(path, sc["line"], f"scenario covers {other}/{ac}, and {other} is not a story")
                elif ac not in target.acs:
                    self.problem(path, sc["line"], f"scenario for {ac}, which {target.id} does not have"
                                 if target is story else f"scenario covers {other}/{ac}, which {other} does not have")
                else:
                    filed.setdefault(target.id, []).append(ac)
            for target_id, acs in filed.items():
                self.scenarios[target_id].append({**sc, "acs": acs, "home": story})
        for i, row in check_log_rows(text):
            ac, named = row.get("ac", ""), row.get("scenario", "")
            if "ac" in row and ac and not re.fullmatch(r"AC-\d+", ac):
                self.problem(path, i + 1, f"check log row names `{ac}`, not an AC")
                continue
            if not ac and re.fullmatch(r"AC-\d+", named):
                ac, named = named, ""   # a log with no AC column runs a whole criterion by naming it
            if ac and ac not in story.acs:
                self.problem(path, i + 1, f"{story.id} has no {ac}")
            if row["result"].lower() not in ("pass", "fail"):
                self.problem(path, i + 1, f"result `{row['result']}` is not pass or fail")
            found = find_scenario(scenarios, named, ac) if named else []
            if named and not found:
                self.problem(path, i + 1, f"check log row names scenario `{named}`, and no scenario for {ac} has that name"
                             if ac else f"check log row names scenario `{named}`, and no scenario has that ID or name")
            elif named and not ac and len(found) > 1:
                self.problem(path, i + 1, f"check log row names `{named}`, the name of {len(found)} scenarios — name it by ID")
            if not ac and not found:
                if not named:
                    self.problem(path, i + 1, "check log row names neither a scenario nor an AC")
                continue
            # named by ID, a run counts for every criterion its scenario covers, an AC column or not;
            # by name, as before IDs: for the row's criterion
            by_id = bool(found) and found[0]["id"] == named.strip().upper()
            runs = [(story, ac)] if ac and not by_id else [
                (t, a) for o, a in found[0]["covers"] if (t := self.items.get(o) if o else story) and t.type == "story" and a in t.acs]
            key = found[0]["key"] if found else ("name:" + scenario_key(named) if named else "")
            if key.startswith("name:"):
                key = f"{story.id}:{key}"   # names are a story's own: another checks.md may use the same one
            for target, run_ac in runs:
                self.runs[target.id].append({"date": row["date"], "ac": run_ac, "scenario": named, "key": key,
                                             "build": row.get("build", ""), "by": row.get("by", ""),
                                             "result": row["result"].lower(), "notes": row.get("notes", ""),
                                             "line": i + 1, "path": path, "home": story})

    # -- derived status

    def proof(self, story: Item, ac: str):
        """(proven, description)."""
        ref = f"{story.id}/{ac}"
        tests = self.tests.get(ref, [])
        manual = self.manual.get(story.id, {}).get(ac)
        parts = [f"test `{path}`" + (f' — "{name}"' if name else "") for path, _, name in tests]
        if manual:
            date, _build, by, result, _line, path = manual
            link = os.path.relpath(path, story.folder).replace(os.sep, "/")
            parts.append(f"manual check {date} · {by} · {result} ([checks]({link}))")
        if manual and manual[3] == "fail":
            return False, " · ".join(parts)
        return bool(tests or manual), " · ".join(parts) or "not yet"

    def done(self, item: Item) -> bool:
        if item.id in self._memo:
            return self._memo[item.id]
        self._memo[item.id] = False
        if item.state in ("dropped", "draft"):
            result = False
        elif item.type == "slice":
            result = item.state == "closed"
        elif item.type == "story":
            slices = self.counted(item, "slice")
            acs = [a for a, v in item.acs.items() if not v["dropped"]]
            result = bool(slices) and all(self.done(s) for s in slices) and bool(acs) \
                and all(self.proof(item, a)[0] for a in acs)
        elif item.type in ("task", "bug"):
            slices = self.counted(item, "slice")
            result = bool(slices) and all(self.done(s) for s in slices)
        else:
            kind = self.child_level(item.type)
            kids = self.counted(item, kind) if kind else []
            result = bool(kids) and all(self.done(k) for k in kids)
        self._memo[item.id] = result
        return result

    def child_level(self, kind: str):
        if kind in self.levels and self.levels.index(kind) + 1 < len(self.levels):
            return self.levels[self.levels.index(kind) + 1]
        return "slice" if kind in ("story", "task", "bug") else None

    def counted(self, item: Item, kind: str):
        return [c for c in item.kids(kind) if c.state != "dropped"]

    def descendants(self, item: Item, kind: str):
        out = []
        for c in item.children:
            if c.type == kind and c.state != "dropped":
                out.append(c)
            out += self.descendants(c, kind)
        return out

    def open_bugs(self, item: Item):
        return [b for b in self.descendants(item, "bug") if not self.done(b)]

    def work(self, item: Item) -> dict:
        """{kind: (done, total)} of the stories, tasks and bugs under an item, none under something
        dropped: the two figures beside its own count — stories alone, and all the work (§6)."""
        found = {"story": [], "task": [], "bug": []}

        def walk(node: Item):
            for c in node.children:
                if c.state == "dropped":
                    continue
                if c.type in found:
                    found[c.type].append(c)
                walk(c)

        walk(item)
        return {kind: (sum(map(self.done, items)), len(items)) for kind, items in found.items()}

    def work_note(self, item: Item) -> str:
        """` · stories 1 of 3 · all work 2 of 6` — only where tasks or bugs sit under the item, so
        all the work differs from the stories; the stories figure only where it is not the count."""
        if item.type in ("story", "task", "bug", "slice"):
            return ""
        work = self.work(item)
        if not (work["task"][1] or work["bug"][1]):
            return ""
        done, total = (sum(d for d, _ in work.values()), sum(t for _, t in work.values()))
        stories = f" · stories {work['story'][0]} of {work['story'][1]}" if self.child_level(item.type) != "story" else ""
        return f"{stories} · all work {done} of {total}"

    def slice_state(self, s: Item) -> str:
        pr = s.fm.get("pr", "")
        pr = f" · PR #{pr}" if isinstance(pr, str) and pr.isdigit() else ""
        return ("done" if self.done(s) else s.state) + (pr if s.state in ("open", "closed") else "")

    def progress(self, item: Item) -> str:
        if item.type == "slice":
            return self.slice_state(item)
        if item.state == "dropped":
            return "dropped"
        bugs = self.open_bugs(item)
        bug_note = f" · {len(bugs)} open bug{'s' if len(bugs) != 1 else ''}" if bugs else ""
        if item.type == "story":
            slices = self.counted(item, "slice")
            acs = [a for a, v in item.acs.items() if not v["dropped"]]
            proven = sum(1 for a in acs if self.proof(item, a)[0])
            if self.done(item):
                word = "done"
            elif item.state == "draft":
                word = "draft"
            elif slices and all(self.done(s) for s in slices):
                word = "not proven"
            elif any(s.state in ("open", "closed") for s in slices):
                word = "in progress"
            else:
                word = "not started"
            return (f"{word} · {sum(map(self.done, slices))} of {len(slices)} slices · "
                    f"{proven} of {len(acs)} criteria proven{bug_note}")
        kind = self.child_level(item.type)
        kids = self.counted(item, kind) if kind else []
        if not kids:
            return f"no {PLURAL[kind]} yet{self.work_note(item)}{bug_note}"
        if item.type in ("task", "bug") and self.done(item):
            return "done"
        return f"{sum(map(self.done, kids))} of {len(kids)} {PLURAL[kind]} done{self.work_note(item)}{bug_note}"


# module: check.py
# ---------------------------------------------------------------- check

def history_files(project: Project) -> list:
    """Documents kept from an earlier process, as they were: `spry/history/<source>/**/*.md`."""
    out, top = [], os.path.join(project.spry, "history")
    for dirpath, dirnames, filenames in walk_dir(top):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        if os.path.abspath(dirpath) != os.path.abspath(top):
            out += [os.path.join(dirpath, f) for f in filenames if f.endswith(".md")]
    return sorted(out)


def markdown_files(project: Project):
    """Every .md under spry/ except the copied process/, tool/ and skills/, and history kept as it
    was (`history_files`), plus AGENTS.md."""
    out = []
    agents = os.path.join(project.root, "AGENTS.md")
    if os.path.isfile(native(agents)):
        out.append(agents)
    for dirpath, dirnames, filenames in walk_dir(project.spry):
        rel = project.rel(dirpath)
        if rel in ("spry/process", "spry/tool", "spry/skills") or rel.startswith(("spry/process/", "spry/tool/", "spry/skills/", "spry/history/")):
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        out += [os.path.join(dirpath, f) for f in filenames if f.endswith(".md")]
    return sorted(out)


def glossary(project: Project):
    """[(banned phrase, preferred term)]."""
    path = os.path.join(project.root, project.config.get("glossary", default("glossary")))
    if not os.path.isfile(native(path)):
        return path, []
    return path, glossary_terms(read(path))


def glossary_terms(text: str) -> list:
    out = []
    for _i, cells in table_rows(enumerate(text.split("\n"))):
        if len(cells) >= 3 and cells[0].lower() != "term":
            out += [(b.strip(), cells[0]) for b in cells[2].split(",") if b.strip() and not b.strip().startswith("<")]
    return out


def banned_patterns(banned: list) -> list:
    return [(re.compile(r"(?<![\w-])" + re.escape(b) + r"(?![\w-])", re.I), b, t) for b, t in banned]


def budget_patterns(project: Project) -> list:
    return [(glob_regex(g), n, g) for g, n in project.config.get("budgets", {}).items()]


BUDGET_WARN = default("budget_warn")


def budget_warn(project: Project) -> float:
    """`budget_warn`: the share of a file's budget at which `check` warns it is near — so it is
    compacted before a slice needs the room. 0 turns the warning off."""
    value = project.config.get("budget_warn", BUDGET_WARN)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise SystemExit(f"spry.config.json: budget_warn is a share of the budget, from 0 (off) to 1, not {value!r}")
    return float(value)


def check_text(project: Project, path: str, text: str, fm: dict, banned_res: list, budgets: list, gloss_path: str,
               exists=lambda path: os.path.exists(native(path))):
    """`check` of one document's text: budget, guides and placeholders, links, glossary words.
    `exists` says whether a link's target is there — on disk, or at a commit for `new` on the main branch."""
    rel = project.rel(path)
    lines = text.split("\n")

    # a slice's Falsify table and every generated block are written by the tool: no prose to move out of them
    record = falsify_record_lines(text) if project.slice_file.match(os.path.basename(path)) else 0
    generated = generated_block_lines(text)
    counted = len(lines) - record - generated
    left_out = ([f"{record} of the Falsify table"] if record else []) + ([f"{generated} of generated blocks"] if generated else [])
    near = budget_warn(project)
    for regex, limit, pattern in budgets:
        size = f"{counted} lines counted ({', '.join(left_out)} not counted)" if left_out else f"{len(lines)} lines"
        if regex.match(rel) and counted > limit:
            project.problem(path, len(lines), f"{size}, budget {limit} ({pattern}) — /spry:compact moves sections to the files that own them")
        elif regex.match(rel) and near and counted >= math.ceil(limit * near):
            # a file reaches its budget mid-slice, when nobody can stop to compact it: room is made first
            project.problem(path, len(lines), f"near budget: {size} of {limit} ({pattern}) — /spry:compact it before a "
                            "slice adds to it", level="warning")

    unfinished_ok = fm.get("state") in ("draft", "planned")
    if not unfinished_ok:
        in_fence = False
        for n, line in enumerate(lines, 1):
            if FENCE.match(line):
                in_fence = not in_fence
            if not in_fence and "<!-- guide:" in line:
                project.problem(path, n, "template guide left in a finished document")
        for n, line in prose(strip_blocks(text)):
            for m in PLACEHOLDER.finditer(line):
                word = m.group(1).split()[0].lower()
                if word not in HTML_TAGS and not m.group(1).startswith(("http", "/")):
                    project.problem(path, n, f"placeholder `<{m.group(1)}>` left in a finished document")

    visible = strip_blocks(text)
    skip = set()
    for _level, title, at, end in sections(visible):
        if title.lower() == "conflict check":
            skip.update(range(at + 1, end + 1))
    check_words = os.path.abspath(path) != os.path.abspath(gloss_path) and rel != "AGENTS.md"
    for n, line in prose(visible):
        for target in LINK.findall(line):
            if target.startswith(("http:", "https:", "mailto:", "#")):
                continue
            base = project.root if target.startswith("/") else os.path.dirname(path)
            resolved = os.path.normpath(os.path.join(base, target.split("#")[0].lstrip("/")))
            if not exists(resolved):
                project.problem(path, n, f"link to `{target}` does not resolve")
        if check_words and n not in skip:
            for regex, phrase, term in banned_res:
                if regex.search(line):
                    project.problem(path, n, f"`{phrase}` — the glossary says `{term}`")


def check(project: Project):
    gloss_path, banned = glossary(project)
    banned_res, budgets = banned_patterns(banned), budget_patterns(project)
    by_doc = {i.doc: i for i in project.items.values()}

    for path in markdown_files(project):
        rel = project.rel(path)
        if len(rel) > LONG_PATH:
            project.problem(path, 0, f"{len(rel)} characters from the repository root — Windows without long paths "
                                     f"stops at 260 in all: shorten a folder's slug (`git mv`)", "warning")
        text = project.readable(path)
        if text is None:
            continue
        item = by_doc.get(path)
        fm = item.fm if item else None
        start = item.body_start if item else 0
        if item is None and rel != "AGENTS.md":
            fm, start, errors = parse_front_matter(text)
            for line, message in errors:
                project.problem(path, line, message)
        check_text(project, path, text, fm or {}, banned_res, budgets, gloss_path)

    edited = unsaved_edit(project)
    if edited:
        project.problem(tool_path(project), 1, edited)
    for _key, message, level in config_problems(project.config):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1, message, level)
    if "issue" in (project.config.get("slices") or {}):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`slices.issue` is gone: a slice no longer gets a GitHub issue — remove the key; "
                        "issues now link to the plan items they asked for (`link <item> --issue N`)", "warning")
    mode = (project.config.get("slices") or {}).get("mode")
    if mode is not None:
        steps_max = ((project.config.get("slices") or {}).get("steps") or {}).get("max")
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`slices.mode` is gone: every slice is built in steps — remove the key"
                        + ("; to keep one change a slice, as `split` did, set `slices.steps.max` to 1 "
                           "(until then the tool reads it as 1)" if mode != "steps" and steps_max is None else ""), "warning")
    related = ((project.config.get("slices") or {}).get("steps") or {}).get("related")
    if related and not (isinstance(related, str) and "{files}" in related):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`slices.steps.related` is a command with `{files}` where the step's changed source files go, "
                        "e.g. " + ", ".join(f"`{h}`" for h in STACK_HINTS["related"]), "error")
    falsify_conf = project.config.get("falsify") if isinstance(project.config.get("falsify"), dict) else {}
    cover_conf = falsify_conf.get("coverage") if isinstance(falsify_conf.get("coverage"), dict) else {}
    for n, runner in enumerate(falsify_conf.get("runners") or [], 1):
        if isinstance(runner, dict) and runner.get("named") and (runner.get("coverage") or cover_conf.get("command")) \
                and not named_coverage(runner, cover_conf):
            project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                            f"falsify runner {n} runs tests by name but its coverage runs whole files, so `suggest --whole` "
                            "makes controls for what every test in a changed file reaches, not only the changed tests — add "
                            + ("its `coverage_named`: its `coverage` command" if runner.get("coverage") else
                               "`falsify.coverage.named`: `falsify.coverage.command`") + " with `{names}`, as in its `named`",
                            "warning")
    conf = (project.config.get("team") or {}).get("approval")
    if conf is not None and (not isinstance(conf, dict) or conf.get("missing", "block") not in ("block", "warn")
                             or not isinstance(conf.get("exempt", []), list)):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`team.approval` is `{\"missing\": \"block\" or \"warn\", \"exempt\": [GitHub logins]}`")
    fresh = (project.config.get("slices") or {}).get("fresh_context")
    if fresh is not None and (isinstance(fresh, bool) or not isinstance(fresh, int) or fresh < 0):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        f"`slices.fresh_context` is `{fresh}` — tokens of context, a whole number; 0 turns the check off")
    run_conf = project.config.get("run")
    if run_conf is not None and (not isinstance(run_conf, dict) or run_conf.get("review", "ask") not in ("ask", *RUN_REVIEW)
                                 or not isinstance(run_conf.get("command", ["x"]), list) or not run_conf.get("command", ["x"])
                                 or not isinstance(run_conf.get("args", []), list)):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`run` is `{\"command\": [the agent's command], \"args\": [more arguments], \"models\": {phase: model}, "
                        "\"review\": \"ask\", \"b\", \"c\" or \"d\"}` — never `a`: the merge is the person's")
    rigor = project.config.get("rigor")
    if rigor is not None and (isinstance(rigor, bool) or rigor not in RIGOR_LEVELS):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        f"`rigor` is `{rigor}` — 0 (light where a slice fits `slices.light`) or 1; levels 2–5 are not built (§25)")
    light_conf = (project.config.get("slices") or {}).get("light")
    if light_conf is not None and (not isinstance(light_conf, dict)
                                   or not isinstance(light_conf.get("max_lines", 1), int) or isinstance(light_conf.get("max_lines", 1), bool)
                                   or light_conf.get("max_lines", 1) < 1 or not isinstance(light_conf.get("never", []), list)):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`slices.light` is `{\"max_lines\": <lines of code, 1 or more>, \"never\": [globs]}`")
    for item in project.items.values():
        kind = str(item.fm.get("tidy", "")).strip()
        if kind and (item.type != "task" or kind not in TIDY_KINDS):
            project.problem(item.doc, 1, f"`tidy: {kind}` — on a task, one of {', '.join(TIDY_KINDS)}: which side a "
                            "cleanup moves (§28)" if item.type == "task" else "`tidy:` is a task's field (§28)")
    for item in project.items.values():
        level = str(item.fm.get("rigor", "")).strip()
        if level and level not in {str(n) for n in RIGOR_LEVELS}:
            project.problem(item.doc, 1, f"`rigor: {level}` — 0 (light where a slice fits `slices.light`) or 1; levels 2–5 are not built (§25)")
    review = (project.config.get("slices") or {}).get("design_review")
    if review not in (None, True, False):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        f"`slices.design_review` is `{review}` — `true` or `false`")
    if "review" in (project.config.get("planning") or {}):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`planning.review` is gone: every new plan item is reviewed before it goes `ready` — remove the key",
                        "warning")
    if "progress" in project.config:
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`progress` is gone: `worktree list` shows each worktree's step and what its session is doing, "
                        "with no log — remove the key", "warning")
    if "pick" in (project.config.get("slices") or {}):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`slices.pick` is gone: `slice-open` with no ID lists the first four ready slices and recommends "
                        "none — remove the key", "warning")
    known = set(project.items) | set(project.decisions)
    for item in project.items.values():
        for key in ("blocked_by", "related"):
            value = item.fm.get(key, [])
            if not isinstance(value, list):
                project.problem(item.doc, 1, f"`{key}` must be a list")
                continue
            for ref in value:
                if ref not in known:
                    project.problem(item.doc, 1, f"`{key}` names {ref}, which does not exist")
        if item.type == "slice" and item.fm.get("closed") and not closed_on(item):
            project.problem(item.doc, 1, f"`closed: {item.fm['closed']}` is not a date — YYYY-MM-DD, the day the slice closed")
        if item.type == "slice" and item.state == "open" and not owner_of(item) \
                and not unset_if_template(item.fm.get("planned_by")):
            project.problem(item.doc, 1, f"open without an `owner:` — who is building it: `link {item.id} --owner`", "warning")
        for key in ("planned_by", "closed_by"):
            who = unset_if_template(item.fm.get(key))
            if key in item.fm and item.type != "slice":
                project.problem(item.doc, 1, f"`{key}` is for slices only (§27)")
            elif who and members(project) and member_named(project, who) is None:
                project.problem(item.doc, 1, f"`{key}: {who}` is not in team.members", "warning")
        if "issues" in item.fm:
            for line, message in issues_problems(item):
                project.problem(item.doc, line, message)
        needs_check = (item.type == "slice" and item.state in ("open", "closed")) or \
                      (item.type not in ("slice", "bug") and item.state == "ready")
        if needs_check:
            body = section_lines(item.text, "Conflict check")
            if body is None:
                project.problem(item.doc, 1, f"{item.state} without a `Conflict check` section — spry/process/conflicts.md")
            elif [line.strip() for _, line in body if line.strip() and not line.lstrip().startswith("<!--")] != ["None."]:
                if not any(CHECKED_LINE.match(line) for _, line in body):
                    project.problem(item.doc, (body[0][0] if body else 0) + 1,
                                    "conflict check has no `- Checked <date> against: …` line")
                for i, line in body:
                    if OPEN_FINDING.search(line):
                        project.problem(item.doc, i + 1, "conflict finding still open: " + line.strip(" -"))
        if item.type == "slice" and item.parent is not None and isinstance(item.fm.get("covers"), list):
            if item.parent.type == "story":
                for ac in item.fm["covers"]:
                    if ac not in item.parent.acs:
                        project.problem(item.doc, 1, f"covers {ac}, which {item.parent.id} does not have")
            elif item.fm["covers"]:
                project.problem(item.doc, 1, f"`covers` lists acceptance criteria, but {item.parent.id} is a "
                                             f"{item.parent.type}, not a story — leave `covers: []`: the slice "
                                             f"fixes what its {item.parent.type} says, and a test that re-proves a "
                                             f"story's criterion still cites it in its name")
        if item.type == "slice":
            for line, message in step_plan_problems(project, item, slice_steps(item.text)):
                project.problem(item.doc, line, message)
        if item.type == "bug":
            for ref in item.fm.get("breaks", []) if isinstance(item.fm.get("breaks"), list) else []:
                story_id, _, ac = ref.partition("/")
                story = project.items.get(story_id)
                if story is None or story.type != "story" or ac not in story.acs:
                    project.problem(item.doc, 1, f"`breaks` names {ref}, which does not exist")
            for ref in introduced_by(item):
                if getattr(project.items.get(ref), "type", None) != "slice":
                    project.problem(item.doc, 1, f"`introduced_by` names {ref}, which is not a slice — name the slice "
                                                 f"whose change brought the bug in, or leave it empty")
        if not gone(item):
            for ref in item.fm.get("blocked_by") if isinstance(item.fm.get("blocked_by"), list) else []:
                if ref in project.items and gone(project.items[ref]):
                    project.problem(item.doc, 1, f"`blocked_by` names {ref}, which is dropped — it never finishes; remove it")
    for source, chain in blocked_cycles(project):
        project.problem(source.doc, 1, f"`blocked_by` goes in a circle, so none of it can start: {chain}")

    for ref, hits in sorted(project.tests.items()):
        story_id, ac = ref.split("/")
        story = project.items.get(story_id)
        for path, line, _ in hits:
            if story is None or story.type != "story":
                project.problem(os.path.join(project.root, path), line, f"test cites {ref}, but there is no story {story_id}")
            elif ac not in story.acs:
                project.problem(os.path.join(project.root, path), line, f"test cites {ref}, but {story_id} has no {ac}")
            elif story.acs[ac]["dropped"]:
                project.problem(os.path.join(project.root, path), line, f"test cites {ref}, which is dropped", "warning")
    for path, line, ref in project.unproving:
        if ref not in project.tests:
            project.problem(os.path.join(project.root, path), line,
                            f"{ref} is cited outside a test's name (a comment or code), which proves nothing — "
                            f"put it in the test's title string", "warning")
    return project.problems


# ---------------------------------------------------------------- index

def link(from_doc: str, item: Item) -> str:
    target = os.path.relpath(item.doc, os.path.dirname(from_doc)).replace(os.sep, "/")
    return f"[{item.label}]({target})"


def children_block(project: Project, item: Item) -> str:
    parts = []
    kind = project.child_level(item.type)
    if kind == "slice":
        rows = item.kids("slice")
        if not rows:
            parts.append("_No slices yet._")
        elif item.type == "story":
            parts.append("| Slice | State | Covers |\n|---|---|---|")
            parts[-1] += "".join(f"\n| {link(item.doc, s)} | {project.slice_state(s)} | {', '.join(s.fm.get('covers', []) or []) or '—'} |" for s in rows)
        else:
            parts.append("| Slice | State |\n|---|---|")
            parts[-1] += "".join(f"\n| {link(item.doc, s)} | {project.slice_state(s)} |" for s in rows)
    elif kind:
        rows = item.kids(kind)
        if rows:
            table = f"| {kind.capitalize()} | State | Progress |\n|---|---|---|"
            table += "".join(f"\n| {link(item.doc, c)} | {c.state} | {project.progress(c)} |" for c in rows)
            parts.append(table)
        else:
            parts.append(f"_No {PLURAL[kind]} yet._")
    tasks, bugs = item.kids("task"), item.kids("bug")
    if tasks:
        table = "| Task | State | Progress |\n|---|---|---|"
        table += "".join(f"\n| {link(item.doc, t)} | {t.state} | {project.progress(t)} |" for t in tasks)
        parts.append(table)
    if bugs:
        table = "| Bug | Severity | State | Progress |\n|---|---|---|---|"
        table += "".join(f"\n| {link(item.doc, b)} | {b.fm.get('severity', '—')} | {b.state} | {project.progress(b)} |" for b in bugs)
        parts.append(table)
    return "\n\n".join(parts)


def proof_block(project: Project, story: Item) -> str:
    rows = [(ac, project.proof(story, ac)[1]) for ac, v in story.acs.items() if not v["dropped"]]
    out = "| AC | Proven by |\n|---|---|" + "".join(f"\n| {ac} | {how} |" for ac, how in rows) if rows else "_No acceptance criteria yet._"
    bugs = [b for b in project.of_type("bug") if not project.done(b) and b.state != "dropped"
            and any(r.startswith(story.id + "/") for r in (b.fm.get("breaks") or []))]
    for b in bugs:
        acs = ", ".join(r.split("/")[1] for r in b.fm["breaks"] if r.startswith(story.id + "/"))
        out += f"\n\nOpen bug: {link(story.doc, b)} breaks {acs}."
    return out


def top_block(project: Project, doc: str, deep: bool) -> str:
    first = project.levels[0]
    rows = [i for i in project.top if i.type == first]
    if not rows:
        return f"_No {PLURAL[first]} yet._"
    if deep:
        out = f"| {first.capitalize()} | Progress |\n|---|---|"
        for m in rows:
            stories = project.descendants(m, "story")
            plain = m.type == "story" or project.work_note(m)  # the stories are in it already
            progress, _, bugs = project.progress(m).partition(" · ") if project.open_bugs(m) and not plain else (project.progress(m), "", "")
            extra = f" · {sum(map(project.done, stories))} of {len(stories)} stories done" if not plain else ""
            out += f"\n| {link(doc, m)} | {progress}{extra}{' · ' + bugs if bugs else ''} |"
        return out
    out = f"| {first.capitalize()} | State | Progress |\n|---|---|---|"
    return out + "".join(f"\n| {link(doc, m)} | {m.state} | {project.progress(m)} |" for m in rows)


def coverage_block(project: Project, doc: str) -> str:
    """Defined vs done for the whole plan, and the gaps a total would hide."""
    def pct(done, total):
        return f"{round(100 * done / total)}%" if total else "—"

    def live(kind):
        return [i for i in project.of_type(kind) if i.state != "dropped"
                and not any(a.state == "dropped" for a in i.ancestors())]

    def criteria(story):
        return [a for a, v in story.acs.items() if not v["dropped"]]

    def started(item):
        """Some slice under it — or it, if a slice — is open or closed."""
        slices = [item] if item.type == "slice" else project.descendants(item, "slice")
        return any(s.state in ("open", "closed") for s in slices)

    def tally(items):
        done = sum(map(project.done, items))
        return done, sum(1 for i in items if not project.done(i) and started(i)), len(items)

    def table(levels, under=None):
        """The totals table, for the whole plan or for what sits under one top-level item."""
        def of(kind):
            return [i for i in live(kind) if under is None or under in i.ancestors()]
        rows = [(PLURAL.get(kind, kind).capitalize(), *tally(of(kind))) for kind in levels]
        acs = [(s, a) for s in ([under] if under and under.type == "story" else of("story"))
               for a in criteria(s)]
        rows.append(("Acceptance criteria proven", sum(1 for s, a in acs if project.proof(s, a)[0]), None, len(acs)))
        for kind in ("slice", "task", "bug"):
            label = {"slice": "Slices closed", "task": "Tasks", "bug": "Bugs fixed"}[kind]
            rows.append((label, *tally(of(kind))))
        rows.append(("All work: stories, tasks and bugs", *tally(of("story") + of("task") + of("bug"))))
        return ["| | Done | In progress | Defined | |", "|---|--:|--:|--:|--:|"] + [
            f"| {name} | {done} | {'—' if busy is None else busy} | {total} | {pct(done, total)} |"
            for name, done, busy, total in rows]

    stories = live("story")
    out = ["### Totals", "",
           "In progress: not done, and some slice under it is open or closed. A criterion is proven or not.", ""]
    out += table(project.levels)

    first = project.levels[0]
    tops = [i for i in project.top if i.type == first and i.state != "dropped"]
    out += ["", f"### By {first}", ""]
    if not tops:
        out.append(f"_No {PLURAL.get(first, first)} yet._")
    for m in tops:
        if project.done(m):
            out += [f"{link(doc, m)} — done.", ""]
        else:
            out += [f"#### {link(doc, m)} — {m.state}", ""] + table(project.levels[1:], m) + [""]
    if tops:
        out.pop()

    out += ["", "### Built, not proven", "",
            "Every slice is closed and these criteria still have no passing proof — no test names them "
            "in its title, and no manual check passed.", ""]
    gaps = []
    for s in stories:
        slices = project.counted(s, "slice")
        if s.state == "draft" or not slices or not all(map(project.done, slices)):
            continue
        missing = [a for a in criteria(s) if not project.proof(s, a)[0]]
        if missing:
            gaps.append(f"| {link(doc, s)} | {', '.join(missing)} |")
    out += ["| Story | Not proven |", "|---|---|"] + gaps if gaps else ["_None._"]

    out += ["", "### Cited outside a test's name", "",
            "Not proven, and cited only in a comment or in code. Moving the ID into the test's title "
            "string proves it.", ""]
    cited = {}
    for rel, line, key in project.unproving:
        cited.setdefault(key, []).append(f"{rel}:{line}")
    rows = []
    for key in sorted(cited, key=natural_key):
        sid, ac = key.split("/")
        s = project.items.get(sid)
        if not s or s.type != "story" or s not in stories or ac not in criteria(s) or project.proof(s, ac)[0]:
            continue
        where = cited[key]
        more = f" · {len(where) - 1} more" if len(where) > 1 else ""
        target = os.path.relpath(s.doc, os.path.dirname(doc)).replace(os.sep, "/")
        rows.append(f"| [{key}]({target}) {s.title} | `{where[0]}`{more} |")
    out += ["| Criterion | Cited at |", "|---|---|"] + rows if rows else ["_None._"]
    return "\n".join(out)


def slice_branches(project: Project) -> dict:
    """{"SL-2": "origin/sl-2-refuse-over-limit"} — local or remote-tracking branches named for a slice
    as `slice-open` names them: the slice's file name without `.md`, lower case."""
    done = git(project.root, "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes")
    if done.returncode != 0:
        return {}
    refs = sorted(done.stdout.split())
    out = {}
    for s in project.of_type("slice"):
        stem = os.path.basename(s.doc)[:-3].lower()
        found = next((r for r in refs if r.lower() == stem or r.lower().endswith("/" + stem)), None)
        if found:
            out[s.id] = found
    return out


def introduced_by(item: Item) -> list:
    """The slices a bug says brought it in (`introduced_by: SL-n`, or a list); empty when it does not say."""
    named = item.fm.get("introduced_by") or []
    return [named] if isinstance(named, str) else [n for n in named if n]


def gone(item: Item) -> bool:
    """Dropped, or under something dropped: it will never be done."""
    return item.state == "dropped" or any(a.state == "dropped" for a in item.ancestors())


def blocked_cycles(project: Project) -> list:
    """Waits that never end: [(the item whose `blocked_by` starts it, "SL-5 waits on SL-6, …")].
    An item is done only when what it counts is (`Project.done`), and waits on what it and anything
    above it names — so a slice that names its own story waits on itself."""
    live = {i.id: i for i in project.items.values() if not gone(i) and not project.done(i)}

    def edges(item):
        kind = project.child_level(item.type)
        out = [(c.id, None) for c in (project.counted(item, kind) if kind else []) if c.id in live]
        for node in [item] + item.ancestors():
            refs = node.fm.get("blocked_by") if isinstance(node.fm.get("blocked_by"), list) else []
            out += [(r, node) for r in refs if r in live]
        return out

    state, found, seen = {}, [], set()
    for start in sorted(live, key=natural_key):
        if start in state:
            continue
        state[start] = 1
        path, via, stack = [start], [], [iter(edges(live[start]))]
        while stack:
            step = next(stack[-1], None)
            if step is None:
                state[path.pop()] = 2
                stack.pop()
                if via:
                    via.pop()
            elif state.get(step[0]) == 1:
                at = path.index(step[0])
                ring, sources = path[at:] + [step[0]], via[at:] + [step[1]]
                named = frozenset((s.id, b) for b, s in zip(ring[1:], sources) if s is not None)
                if named not in seen:
                    seen.add(named)
                    chain = ", ".join(f"{a} needs {b}" if s is None else f"{a} waits on {b}" if s.id == a
                                      else f"{a} waits on {b}, as {s.id} does"
                                      for a, b, s in zip(ring, ring[1:], sources))
                    found.append((next(s for s in sources if s is not None), chain))
            elif step[0] not in state:
                state[step[0]] = 1
                path.append(step[0])
                via.append(step[1])
                stack.append(iter(edges(live[step[0]])))
    return found


def blockers(project: Project, item: Item) -> list:
    """Unfinished plan items named in `blocked_by` by the item or anything above it."""
    out = []
    for node in [item] + item.ancestors():
        refs = node.fm.get("blocked_by") if isinstance(node.fm.get("blocked_by"), list) else []
        out += [project.items[r] for r in refs if r in project.items and not project.done(project.items[r])
                and project.items[r] not in out]
    return out


def part_of(doc: str, item: Item) -> str:
    """Everything the item sits under, from the top: what it is part of, at a glance."""
    return " › ".join(link(doc, a) for a in reversed(item.ancestors())) or "—"


def work_type(item: Item) -> str:
    """What kind of work a row is: a slice's is what it builds — story, task or bug."""
    return item.parent.type if item.type == "slice" and item.parent is not None else item.type


def closed_on(item: Item) -> str:
    """A slice's `closed:` date, or "" when it has none yet."""
    value = str(item.fm.get("closed") or "")
    return value if DATE.match(value) else ""


def backlog(project: Project) -> dict:
    """What to pick up, in plan order: by top-level item; inside one, bugs, then tasks, then stories,
    each in tree order; slices by ID. Nothing here is typed — no priority field, no hand-kept queue.
    `blocked` holds slices alone; an item to slice carries what it waits on: (item, need, waits)."""
    branches = slice_branches(project)
    rank = {"bug": 0, "task": 1, "story": 2}
    out = {"progress": [], "ready": [], "blocked": [], "slicing": [], "planning": []}

    def live(item):
        return not gone(item)

    def walk(item):
        yield item
        for child in item.children:
            yield from walk(child)

    for top in project.top:
        nodes = [n for n in walk(top) if live(n)]
        for n in nodes:
            if n.type == "slice" or any(a.state == "draft" for a in n.ancestors()):
                continue
            kind = project.child_level(n.type) if n.type in project.levels else None
            if n.state == "draft":
                out["planning"].append((n, "finishing — it is a draft"))
            elif (kind and kind != "slice" and n.state == "ready" and not project.counted(n, kind)
                  and not (kind == "story" and (project.descendants(n, "task") or project.descendants(n, "bug")))):
                out["planning"].append((n, PLURAL[kind]))   # a feature planned as tasks and bugs alone is planned
        units = sorted((n for n in nodes if n.type in rank), key=lambda n: rank[n.type])
        for unit in units:
            if unit.state != "ready" or any(a.state == "draft" for a in unit.ancestors()) or project.done(unit):
                continue
            waiting = blockers(project, unit)
            slices = sorted(project.counted(unit, "slice"), key=lambda s: s.num)
            for s in slices:
                if claimed(s) or (s.state == "planned" and s.id in branches):
                    where = branch_of(s) or branches.get(s.id, "")
                    pr = s.fm.get("pr", "")
                    stage, who = stage_of(project, s, branches.get(s.id) or where)
                    out["progress"].append((s, f"`{where}`" + (f" · PR #{pr}" if str(pr).isdigit() else ""), stage, who))
                elif s.state == "planned":
                    late = waiting + [b for b in blockers(project, s) if b not in waiting]
                    out["blocked" if late else "ready"].append((s, late))
            if unit.type == "story":
                covered = {ac for s in slices for ac in (s.fm.get("covers") or [])}
                missing = [a for a, v in unit.acs.items() if not v["dropped"] and a not in covered]
                need = "slices" if not slices else ", ".join(missing) if missing else None
            else:
                need = None if slices else "slices"
            if need:
                out["slicing"].append((unit, need, waiting))
    out["slicing"].sort(key=lambda row: bool(row[2]))  # stable: what can be sliced now, then what waits
    out["progress"].sort(key=lambda row: STAGES.index(row[2]))  # stable: finish what is planned before starting more
    return out


def page_trim(text: str, sections: list | None = None, rows: int | None = None, plain: bool = False) -> str:
    """A generated page cut to what a reader asked for: only the `###` sections named (by their first
    words, ignoring case), at most `rows` rows of each table, and with `plain` each link as its text
    alone — most of a row is its links' paths, which an agent does not need to choose a slice."""
    parts = re.split(r"(?m)^(?=### )", text)
    if sections:
        wanted = [w.lower() for w in sections]
        parts = [part for part in parts if part.startswith("### ")
                 and any(part[4:].lower().startswith(w) for w in wanted)]
    if rows is not None:
        kept = []
        for part in parts:
            lines, out, n, cut = part.split("\n"), [], 0, 0
            for line in lines:
                if re.match(r"^\|\s*\d+\s*\|", line):
                    n += 1
                    if n > rows:
                        cut += 1
                        continue
                out.append(line)
            if cut:
                out.insert(len(out) - (1 if out and not out[-1] else 0), f"… and {cut} more")
            kept.append("\n".join(out))
        parts = kept
    out = "".join(parts)
    if plain:
        out = re.sub(r"\[([^\]]+)\]\([^)\s]+\)", r"\1", out)
    return out


def backlog_block(project: Project, doc: str, ready_only: bool = False, hide: set | None = None,
                  local: dict | None = None) -> str:
    """The backlog page: what is being built, what to build next, and what stands in the way. With
    `ready_only` the slices table is *Ready to build*, its blocked rows left out — what an agent
    choosing a slice reads. `hide` leaves out the rows under those top-level items (`serve`'s
    milestone picker); a blocker under one is still named, so a row never loses why it waits. `local`
    (`serve` alone, `backlog_local`) adds what this clone's git history says: an *Added* column on every
    table, and on *In progress* since when the slice is at its stage."""
    items = backlog(project)
    where = {}
    for key, label in (("planning", "needs planning"), ("slicing", "needs slicing"), ("blocked", "blocked"),
                       ("ready", "ready to build"), ("progress", "in progress")):
        where.update({row[0].id: label for row in items[key]})
    rank = ["in progress", "ready to build", "blocked", "needs slicing", "needs planning"]
    waiters = {}
    for i in project.items.values():
        if not gone(i) and not project.done(i):
            for ref in i.fm.get("blocked_by") if isinstance(i.fm.get("blocked_by"), list) else []:
                waiters.setdefault(ref, []).append(i)

    def shown(item):
        return not hide or ([item] + item.ancestors())[-1].id not in hide

    def owner(item):
        return owner_of(item) or "—"

    def under(item):
        yield item
        for child in item.children:
            yield from under(child)

    def status(item):
        """Where a blocker stands, in this page's words, and who owns it."""
        if gone(item):
            label = "dropped"
        elif any(a.state == "draft" for a in [item] + item.ancestors()):
            label = "needs planning"
        else:
            labels = [where[n.id] for n in under(item) if n.id in where]
            label = min(labels, key=rank.index) if labels else "built, not yet proven"
        who = owner_of(item)
        return f"{link(doc, item)} · {label}" + (f" ({who})" if who else "")

    def blocked_by(waits):
        return "; ".join(status(b) for b in waits) or "—"

    def unblocks(item):
        """What waits on this slice, or on something it is part of."""
        out = []
        for node in [item] + [a for a in item.ancestors() if not project.done(a)]:
            out += [w for w in waiters.get(node.id, []) if w not in out]
        return ", ".join(link(doc, w) for w in sorted(out, key=lambda w: natural_key(w.id))) or "—"

    def trail(item):
        return part_of(doc, item)

    def section(title, intro, head, rows):
        """A table whose rows are numbered from 1, so "SL-4, row 2 of Slices" is easy to say."""
        out = ["", f"### {title}", "", intro, ""]
        if not rows:
            return out + ["_None._"]
        if local:
            head += " Added |"
        rows = [f"{row} {local['added'](item)} |" if local else row for item, row in rows]
        cols = head.count("|") - 1
        return out + ["| # " + head, "|--:|" + "---|" * cols] + [f"| {n} {row}" for n, row in enumerate(rows, 1)]

    def slice_row(s, waits, blocked=True):
        covers = ", ".join(s.fm.get("covers") or []) or "—"
        return (f"| {link(doc, s)} | {work_type(s)} | {trail(s)} | {covers} | {owner(s)} | "
                + (f"{blocked_by(waits)} | " if blocked else "") + f"{unblocks(s)} |")

    def since(item, stage):
        said = local["since"](item, stage) if local else ""
        return f" · since {said}" if said else ""

    out = []
    def held(stage, who):
        return f"{who} (planned)" if stage == "needs a builder" and who else who or "—"

    out += section("In progress", "Being worked on now — open, or on a branch named for the slice. *Stage* is read from "
                   "the slice file at its branch's tip. Pick up those that *need a builder* (`/spry:slice-build SL-n`); "
                   "leave the rest to whoever holds them.",
                   "| Slice | Type | Part of | Stage | Who | Where | Unblocks |",
                   [(s, f"| {link(doc, s)} | {work_type(s)} | {trail(s)} | {stage}{since(s, stage)} | {held(stage, who)} | {branch} | {unblocks(s)} |")
                    for s, branch, stage, who in items["progress"] if shown(s)])
    if ready_only:
        out += section("Ready to build", "Planned, and nothing they wait for is unfinished. The first row is next.",
                       "| Slice | Type | Part of | Covers | Owner | Unblocks |",
                       [(s, slice_row(s, [], False)) for s, _ in items["ready"] if shown(s)])
    else:
        out += section("Slices", "Planned slices: those ready to build first — the first row is next, and "
                       "`/spry:slice-open` with no ID offers it — then those *Blocked by* unfinished work, named "
                       "with where it stands and who owns it. *Unblocks* is what waits on the slice, or on "
                       "something it is part of — between two ready rows, the one that frees more.",
                       "| Slice | Type | Part of | Covers | Owner | Blocked by | Unblocks |",
                       [(s, slice_row(s, waits)) for s, waits in items["ready"] + items["blocked"] if shown(s)])
    out += section("Needs slicing", "Ready, but no slice is planned for all of it yet — `/spry:slice <ID>` splits it. "
                   "Those *Blocked by* unfinished work come last.",
                   "| Item | Type | Part of | Missing | Owner | Blocked by |",
                   [(i, f"| {link(doc, i)} | {work_type(i)} | {trail(i)} | {'slices' if need == 'slices' else 'a slice for ' + need} "
                    f"| {owner(i)} | {blocked_by(waits)} |") for i, need, waits in items["slicing"] if shown(i)])
    out += section("Needs planning", "Product's next step: finish a draft, or add what an item is still missing.",
                   "| Item | Type | Part of | Needs | Owner |",
                   [(i, f"| {link(doc, i)} | {work_type(i)} | {trail(i)} | {need} | {owner(i)} |")
                    for i, need in items["planning"] if shown(i)])
    return "\n".join(out[1:])


def finished(project: Project) -> list:
    """[(item, date)] — every finished story, task and bug, newest first; undated ones last, in plan
    order. The date is the day its last slice closed, or "" when a slice it counts has no `closed:`."""
    def walk(item):
        yield item
        for child in item.children:
            yield from walk(child)

    out = []
    for top in project.top:
        for n in walk(top):
            if n.type in ("story", "task", "bug") and not gone(n) and project.done(n):
                dates = [closed_on(s) for s in project.counted(n, "slice")]
                out.append((n, max(dates) if all(dates) else ""))
    return sorted(out, key=lambda row: row[1], reverse=True)


def done_block(project: Project, doc: str) -> str:
    """The done page: what is finished, newest first."""
    rows = finished(project)
    if not rows:
        return "_Nothing done yet._"
    out = ["| # | Item | Type | Part of | Closed |", "|--:|---|---|---|---|"]
    out += [f"| {n} | {link(doc, i)} | {i.type} | {part_of(doc, i)} | {date or '—'} |"
            for n, (i, date) in enumerate(rows, 1)]
    return "\n".join(out)


# ---------------------------------------------------------------- generated blocks on a branch

BLOCK = re.compile(r"<!-- spry:(\w+) -->\n(.*?)<!-- /spry:\1 -->", re.S)


def block_drift(project: Project, base: str) -> list:
    """[(path, block name, line, the base's content)] for generated blocks this branch changed.

    Only CI on the main branch writes them, so a branch that commits its own copy conflicts with the
    next one CI writes. A block may match `base` as it is now or as it was where the branch forked —
    merging the main branch in brings CI's newer copy, and that is not drift."""
    if git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        return []
    fork = git(project.root, "merge-base", base, "HEAD").stdout.strip()
    refs = [base] + ([fork] if fork else [])
    touched = git(project.root, "diff", "--relative", "--name-only", fork or base, "--", "spry")
    out = []
    for rel in sorted(line for line in touched.stdout.split("\n") if line.endswith(".md")):
        path = os.path.join(project.root, rel)
        if not os.path.isfile(native(path)) or rel.startswith(("spry/process/", "spry/history/")):
            continue
        olds = [dict(BLOCK.findall(shown.stdout)) for shown in
                (git(project.root, "show", f"{ref}:./{rel}") for ref in refs) if shown.returncode == 0]
        if not olds:
            continue  # new on this branch: nothing on the main branch to conflict with
        text = read(path)
        for m in BLOCK.finditer(text):
            name, content = m.group(1), m.group(2)
            known = [old[name] for old in olds if name in old]
            if known and content not in known:
                out.append((path, name, text[:m.start()].count("\n") + 1, known[0]))
    return out


def changed_blocks(project: Project, base: str):
    for path, name, line, _ in block_drift(project, base):
        project.problem(path, line, f"`spry:{name}` block differs from {base} — it is written only on the main "
                                    f"branch; `spry index --restore {base}` puts it back, "
                                    f"`spry view` shows a fresh copy")


def ids_at(project: Project, ref: str) -> dict:
    """{"T-5": "spry/plan/…/T-5-x/README.md"} — every plan item and decision as committed at `ref`."""
    plan, decisions = project.rel(project.plan_dir), project.rel(os.path.join(project.spry, "knowledge", "decisions"))
    done = git(project.root, "ls-tree", "-r", "--name-only", ref, "--", plan, decisions)
    out = {}
    for path in done.stdout.splitlines() if done.returncode == 0 else []:
        name, folder = os.path.basename(path), os.path.basename(os.path.dirname(path))
        if path.startswith(decisions + "/"):
            m = re.match(r"^(" + re.escape(project.ids["decision"]) + r"-\d+)\b.*\.md$", name)
            ident = m.group(1) if m else None
        elif name == "README.md" and (m := project.item_dir.match(folder)) \
                and project.type_of_prefix.get(m.group(1)) not in (None, "slice", "decision"):
            ident = f"{m.group(1)}-{m.group(2)}"
        else:
            m = project.slice_file.match(name)
            ident = f"{project.ids['slice']}-{m.group(1)}" if m else None
        if ident:
            out.setdefault(ident, path)
    return out


def id_collisions(project: Project, base: str):
    """An ID this branch added that `base` also added since they forked, for something else — the
    duplicate `check` would only see after the merge, when the number is in branch names and trailers."""
    if git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        return
    fork = git(project.root, "merge-base", base, "HEAD").stdout.strip()
    if not fork:
        return  # a shallow clone or unrelated histories: every moved item would look new
    theirs, before = ids_at(project, base), ids_at(project, fork)
    here = {i.id: i.doc for i in project.items.values()} | dict(project.decisions)
    for ident, doc in sorted(here.items(), key=lambda kv: natural_key(kv[0])):
        there = theirs.get(ident)
        if there is None or ident in before:
            continue
        mine = project.rel(doc)
        if there == mine and git(project.root, "rev-parse", f"{base}:./{there}").stdout.strip() == \
                git(project.root, "hash-object", doc).stdout.strip():
            continue
        kind = project.type_of_prefix.get(ident.rsplit("-", 1)[0], "item")
        project.problem(doc, 1, f"{ident} is also {there} on {base} — both took the number. Merge {base} in, "
                                f"rename this one to `next {kind}`, and every place it is cited "
                                f"(`mint: main` takes numbers on the main branch, so this cannot happen)")


def restore_blocks(project: Project, base: str) -> list:
    """Put back the base's content in every generated block this branch changed. Returns the files."""
    changed = {}
    for path, name, _, content in block_drift(project, base):
        changed[path] = replace_block(changed.get(path) or read(path), name, content)
    for path, text in changed.items():
        write(path, text)
    return sorted(project.rel(p) for p in changed)


# ---------------------------------------------------------------- changed criteria

def ac_texts(text: str, struck: bool = False) -> dict:
    """{"AC-1": "given | when | then"}; with `struck`, a dropped (~~struck~~) criterion is marked."""
    out = {}
    for _i, cells in table_rows(section_lines(text, "Acceptance criteria") or []):
        m = re.fullmatch(r"(~~)?(AC-\d+)(~~)?", cells[0]) if cells else None
        if m:
            out[m.group(2)] = ("dropped: " if struck and m.group(1) else "") + " ".join(" | ".join(cells[1:]).split())
    return out


def fork_point(project: Project, base: str) -> str:
    """Where this branch left `base`: what the main branch did since is not the branch's."""
    return git(project.root, "merge-base", base, "HEAD").stdout.strip() or base


def criteria_edits(project: Project, base: str) -> list:
    """[(story, AC, text at the fork, text now or None)] for criteria that existed where the branch
    left `base` and changed."""
    out, fork = [], fork_point(project, base)
    for story in project.of_type("story"):
        before = git(project.root, "show", f"{fork}:./{project.rel(story.doc)}")
        if before.returncode != 0:
            continue
        old, new = ac_texts(before.stdout, struck=True), ac_texts(story.text, struck=True)
        out += [(story, ac, text, new.get(ac)) for ac, text in sorted(old.items()) if new.get(ac) != text]
    return out


def code_changed(project: Project, base: str) -> list:
    """Files outside spry/ that this branch changed since `base` — code, tests and configuration."""
    done = git(project.root, "diff", "--relative", "--name-only", f"{base}...HEAD", "--", ".", ":(exclude)spry")
    return [line for line in done.stdout.split("\n") if line.strip()] if done.returncode == 0 else []


def manual_reliance(text: str, home: str, story: str, ac: str) -> list:
    """[(line, what)] in `home`'s checks.md that rely on `story`'s `ac`: each scenario under
    covering it (`### AC-1 · …`, or `**Covers**`, another story's as `S-2/AC-2`), as its name and body
    up to the next scenario — so giving it an ID is no re-read — and each dated check-log row that runs it."""
    lines, want = text.split("\n"), ("" if story == home else story, ac)
    scenarios = checks_scenarios(text, home)
    mine = [sc for sc in scenarios if want in sc["covers"]]
    out = [(sc["line"], sc["text"]) for sc in mine]
    for i, row in check_log_rows(text):
        named, row_ac = row.get("scenario", ""), row.get("ac", "")
        if not row_ac and re.fullmatch(r"AC-\d+", named):
            row_ac, named = named, ""
        by_id = bool(TS_ID.match(named.strip().upper()))
        runs = (row_ac == ac and story == home) if row_ac and not by_id else any(sc in mine for sc in find_scenario(scenarios, named))
        if runs:
            out.append((i + 1, "log:" + lines[i].strip()))
    return out


def changed_criteria(project: Project, base: str):
    """Warn for each acceptance criterion whose text changed since `base` while a test cites it, or
    while its story's checks.md has scenarios or check-log rows for it that this branch left as they were.
    Both are read where the branch left `base`, so what the main branch did since is not the branch's."""
    if git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        project.problem(project.spry, 0, f"--base {base} is not a commit here — fetch it (a shallow CI "
                                         f"clone needs `fetch-depth: 0`), or nothing was compared")
        return
    fork = fork_point(project, base)
    forked_on = git(project.root, "log", "-1", "--format=%cs", fork).stdout.strip()
    for story in project.of_type("story"):
        rel = project.rel(story.doc)
        before = git(project.root, "show", f"{fork}:./{rel}")
        if before.returncode != 0:
            continue
        old, new = ac_texts(before.stdout), ac_texts(story.text)
        homes = [story] + [h for h in dict.fromkeys(sc["home"] for sc in project.scenarios.get(story.id, [])) if h is not story]
        then_texts = {}
        for ac, text in new.items():
            ref = f"{story.id}/{ac}"
            if ac not in old or old[ac] == text:
                continue
            if project.tests.get(ref):
                tests = ", ".join(sorted({p for p, _, _ in project.tests[ref]}))
                project.problem(story.doc, story.acs[ac]["line"],
                                f"{ref} changed since {base}, and {tests} cite it — check they still prove it",
                                "warning")
            if story.acs[ac]["dropped"]:
                continue
            for home in homes:
                checks = os.path.join(home.folder, "checks.md")
                if not os.path.isfile(native(checks)):
                    continue
                if checks not in then_texts:
                    then_texts[checks] = git(project.root, "show", f"{fork}:./{project.rel(checks)}").stdout
                then = {w for _, w in manual_reliance(then_texts[checks], home.id, story.id, ac)}
                now = manual_reliance(read(checks), home.id, story.id, ac)
                rerun = any(w.startswith("log:") and w not in then and w[4:].strip("| ")[:10] >= forked_on
                            for _, w in now)
                stale = [(n, w) for n, w in now if w in then]
                if stale and not rerun:
                    at = ", ".join(str(n) for n, _ in stale)
                    where = "checks.md" if home is story else project.rel(checks)
                    todo = "log a new run" if all(w.startswith("log:") for _, w in stale) else \
                        "re-read those scenarios and change them, or log a new run"
                    project.problem(story.doc, story.acs[ac]["line"],
                                    f"{ref} changed since {base}, and {where}:{at} still check the old wording — "
                                    f"{todo}", "warning")


def loosened_tests(project: Project, base: str) -> list:
    """[(test file, line where the branch left it, text, what)] — every assertion the branch removed or
    changed in a test file, every test it switched off, and every criterion a test cited that no test
    cites now. A test may gain, never lose: no field clears these, a person reads each at the merge.
    A line the same diff adds back elsewhere, every space aside, only moved."""
    diff = git(project.root, "diff", "--relative", "-U0", f"{base}...HEAD", "--", ".", ":(exclude)spry")
    if diff.returncode != 0:
        return []
    tests = project._test_globs()
    ref = re.compile(r"(?<![A-Za-z0-9])" + re.escape(project.ids["story"]) + r"-\d+/AC-\d+(?!\d)")
    removed, added, current, old_at, body = [], collections.Counter(), None, 0, False
    gone = []
    for line in diff.stdout.split("\n"):
        if line.startswith("diff --git "):
            body, current = False, None
        elif not body and line.startswith("--- "):
            current = line[6:] if line.startswith("--- a/") else None
        elif not body and line.startswith("+++ ") and current is None and line.startswith("+++ b/"):
            current = line[6:]
        elif line.startswith("@@"):
            body = True
            found = re.match(r"@@ -(\d+)", line)
            old_at = int(found.group(1)) if found else 0
        elif not body or current is None or not any(g.match(current) for g in tests):
            continue
        elif line.startswith("-"):
            text = line[1:]
            if not COMMENT_ONLY.match(text):
                if ASSERTION_LINE.search(text):
                    removed.append((current, old_at, text, "assertion removed or changed"))
                gone += [(current, old_at, r) for r in ref.findall(text)]
            old_at += 1
        elif line.startswith("+"):
            text = line[1:]
            added[unspaced(text)] += 1
            if SKIP_LINE.search(text) and not COMMENT_ONLY.match(text):
                removed.append((current, old_at, text, "test switched off"))
    out = []
    for path, at, text, what in removed:
        key = unspaced(text)
        if what == "assertion removed or changed" and added[key] > 0:
            added[key] -= 1  # moved: the same assertion is back elsewhere in the diff
            continue
        out.append((path, at, " ".join(text.split()), what))
    seen = set()
    for path, at, cited in gone:
        if cited not in seen and not project.tests.get(cited):
            seen.add(cited)
            out.append((path, at, cited, "no test cites this criterion now"))
    return out


def loosened_lines(project: Project, base: str) -> list:
    """merge-check: one `warn` for each test file the branch may have loosened. No field in the slice
    clears it — not `criteria_approved_by:` either: a person reads the lines at the merge."""
    by_file: dict = {}
    for path, at, text, what in loosened_tests(project, base):
        by_file.setdefault(path, []).append((at, text, what))
    out = []
    for path, found in sorted(by_file.items()):
        said = "; ".join(f"{at}: {what} — `{text[:60]}`" for at, text, what in found[:3])
        more = f" (and {len(found) - 3} more: `git diff {base}... -- {path}`)" if len(found) > 3 else ""
        out.append(("warn", f"{path} — {len(found)} change{'s' if len(found) != 1 else ''} that may loosen a test: "
                            f"{said}{more}. A person reads each at the merge"))
    return out


def loosened_warnings(project: Project, base: str):
    """`check --base`: one warning for each test file whose assertions the branch removed or changed."""
    by_file: dict = {}
    for path, at, text, what in loosened_tests(project, base):
        by_file.setdefault(path, []).append((at, text, what))
    for path, found in sorted(by_file.items()):
        first = "; ".join(f"line {at}: {what} — `{text[:60]}`" for at, text, what in found[:3])
        more = f" (and {len(found) - 3} more)" if len(found) > 3 else ""
        project.problem(os.path.join(project.root, path), found[0][0],
                        f"{len(found)} change{'s' if len(found) != 1 else ''} that may loosen a test since {base} — "
                        f"{first}{more}. A test may gain assertions, never lose one; a person reads each at the merge",
                        "warning")


# ---------------------------------------------------------------- commands

def args_check(p):
    p.add_argument("--base", help="git ref the branch merges into: warns on cited criteria that changed, "
                                  "refuses generated blocks the branch changed")


def cmd_check(project, args) -> int:
    started = time.time()
    if args.base:
        changed_criteria(project, args.base)
        changed_blocks(project, args.base)
        id_collisions(project, args.base)
        step_warnings(project, args.base)
        loosened_warnings(project, args.base)
        tidy_warnings(project, args.base)
    problems = check(project)
    for p in problems:
        print(p)
    errors = sum(1 for p in problems if p.level == "error")
    patched = len(read_patches(project))
    own = tool_line(tool_text(tool_path(project)), "VERSION") if patched and os.path.isfile(native(tool_path(project))) else ""
    print(f"{errors} error{'s' if errors != 1 else ''}, {len(problems) - errors} warning{'s' if len(problems) - errors != 1 else ''}"
          + (f" · tool {version_said(own or '?', patched)}" if patched else ""))
    pace_log(project, "check", time.time() - started, errors=errors)
    return 1 if errors else 0


command("check", "consistency of the plan, knowledge and links", args_check, cmd_check)


def cmd_coverage(project, args) -> int:
    print(coverage_block(project, os.path.join(project.spry, "COVERAGE.md")))
    return 0


command("coverage", "defined vs done for the whole plan, and what is built but not proven", None, cmd_coverage)


def args_backlog(p):
    p.add_argument("--section", action="append", metavar="NAME", help="only this section, by its first words (`in progress`, `slices`, `needs slicing`…; `ready` is the slices ready to build alone); repeatable")
    p.add_argument("--rows", type=int, metavar="N", help="at most N rows of each table")
    p.add_argument("--plain", action="store_true", help="links as their text alone, without the paths — for an agent choosing a slice")


def cmd_backlog(project, args) -> int:
    ready = any("ready to build".startswith(w.lower()) for w in args.section or [])
    page = backlog_block(project, os.path.join(project.spry, "BACKLOG.md"), ready_only=ready)
    if args.section or args.rows is not None or args.plain:
        page = page_trim(page, args.section, args.rows, args.plain)
        if not page.strip():
            raise SystemExit("no such section — the backlog's: In progress, Slices (or Ready to build: the ready ones "
                             "alone), Needs slicing, Needs planning")
    print(page)
    return 0


command("backlog", "what is being built, what to build next, and what stands in the way", args_backlog, cmd_backlog)


def cmd_done(project, args) -> int:
    print(done_block(project, os.path.join(project.spry, "DONE.md")))
    return 0


command("done", "finished stories, tasks and bugs, newest first, with the day each closed", None, cmd_done)


def args_index(p):
    g = p.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="change nothing; exit 1 if anything is stale")
    g.add_argument("--restore", metavar="BASE", help="on a branch: put back BASE's copy of every generated block it changed")


def cmd_index(project, args) -> int:
    if args.restore:
        for path in restore_blocks(project, args.restore):
            print("restored: " + path)
        return 0
    changed = index(project, dry=args.check)
    for p in project.problems:
        if p.level == "warning":
            print(p)
    for path in changed:
        print(("stale: " if args.check else "updated: ") + path)
    if args.check and changed:
        return 1
    if not changed:
        print("up to date")
    return 0


command("index", "regenerate marker blocks and INDEX.md files", args_index, cmd_index)
# module: plan.py
# ---------------------------------------------------------------- owners and work

def unset_if_template(owner) -> str:
    """An `owner:` value — empty while it is still the template's `<name>`."""
    owner = str(owner or "").strip()
    return "" if owner.startswith("<") else owner


def owner_of(item: Item) -> str:
    """An item's `owner:` — empty while it is still the template's `<name>`. A slice's is who built it."""
    return unset_if_template(item.fm.get("owner"))


def members(project: Project) -> list:
    return [m for m in project.config.get("team", {}).get("members", []) if isinstance(m, dict) and m.get("name")]


def member_named(project: Project, who: str) -> dict | None:
    """The team member a name or a GitHub login stands for, ignoring case."""
    who = who.strip().lower()
    return next((m for m in members(project) if who in (m["name"].lower(), str(m.get("github") or "").lower())), None)


def whoami(project: Project) -> str | None:
    """The person at this clone, as `owner:` names them: their `team.members` name, found by git's
    user.name or the start of user.email; solo, git's user.name. None when neither says."""
    said = [git(project.root, "config", key).stdout.strip() for key in ("user.name", "user.email")]
    if not members(project):
        return said[0] or None
    for word in (said[0], said[1].split("@")[0]):
        found = member_named(project, word) if word else None
        if found:
            return found["name"]
    return None


def resolve_owner(project: Project, given: str) -> str:
    """`--owner NAME` as `owner:` writes it — a member's name, given by name or login — or, bare, `whoami`."""
    names = ", ".join(m["name"] for m in members(project))
    if not given:
        me = whoami(project)
        if me is None:
            raise SystemExit("who is building this? git's user.name and user.email match no one in team.members "
                             f"— pass --owner <name>, one of: {names}" if names else
                             "who is building this? git has no user.name — pass --owner <name>")
        return me
    if not members(project):
        return given.strip()
    found = member_named(project, given)
    if found is None:
        raise SystemExit(f"{given} is not in team.members — one of: {names}")
    return found["name"]


def work(project: Project, who: str, since: str, until: str) -> dict:
    """What one person built between two days: their slices closed in the range, under the story, task
    or bug each builds — newest first, by the last of their slices to close — and their slices being
    built now. Read from the slice files alone (`owner:`, `closed:`), never from git."""
    for day in (since, until):
        try:
            date.fromisoformat(day if DATE.match(day) else "")
        except ValueError:
            raise SystemExit(f"{day!r} is not a date — YYYY-MM-DD")
    if since > until:
        raise SystemExit(f"--since {since} is after --until {until}")
    found = member_named(project, who)
    name = found["name"] if found else who.strip()
    aliases = {name.lower()} | ({str(found.get("github") or "").lower()} - {""} if found else set())

    def theirs(s):
        return owner_of(s).lower() in aliases

    def rel(item):
        return project.rel(item.doc)

    # A slice under something dropped later was still built, so only a dropped slice is left out.
    slices = sorted((s for s in project.of_type("slice") if s.state != "dropped"), key=lambda s: natural_key(s.id))
    closed = [s for s in slices if s.state == "closed"]
    in_range = [s for s in closed if since <= closed_on(s) <= until]
    groups = {}
    for s in in_range:
        if theirs(s) and s.parent is not None:
            groups.setdefault(s.parent.id, (s.parent, []))[1].append(s)
    items = []
    for parent, mine in groups.values():
        others = {}
        for s in project.counted(parent, "slice"):
            if s.state == "closed" and not theirs(s):
                found = member_named(project, owner_of(s)) if owner_of(s) else None
                key = found["name"] if found else owner_of(s)
                others[key] = others.get(key, 0) + 1
        items.append({"id": parent.id, "title": parent.title, "type": parent.type, "doc": rel(parent),
                      "part_of": [a.label for a in reversed(parent.ancestors())],
                      "progress": project.progress(parent),
                      "slices": [{"id": s.id, "title": s.title, "closed": closed_on(s), "doc": rel(s)} for s in mine],
                      "others": dict(sorted(others.items()))})
    items.sort(key=lambda i: max(s["closed"] for s in i["slices"]), reverse=True)
    return {
        "owner": name, "since": since, "until": until, "items": items,
        "in_progress": [{"id": s.id, "title": s.title, "state": s.state if s.state == "open" else "claimed",
                         "parent": s.parent.label if s.parent else "", "doc": rel(s)}
                        for s in slices if theirs(s) and claimed(s)],
        # §27: planning and closing someone else's build, apart — *built* is still counted by `owner:`
        "planned": [{"id": s.id, "title": s.title, "closed": closed_on(s), "doc": rel(s)} for s in in_range
                    if unset_if_template(s.fm.get("planned_by")).lower() in aliases and not theirs(s)],
        "closed_for": [{"id": s.id, "title": s.title, "closed": closed_on(s), "doc": rel(s), "builder": owner_of(s)}
                       for s in in_range if unset_if_template(s.fm.get("closed_by")).lower() in aliases],
        "unowned": [s.id for s in in_range if not owner_of(s)],
        "undated": [s.id for s in closed if theirs(s) and not closed_on(s)],
        "owners": sorted({owner_of(s) for s in slices if owner_of(s)}, key=str.lower),
    }


def work_text(report: dict) -> str:
    """`work` for a person to read: one heading per story, task or bug, its slices under it."""
    who = report["owner"]
    count = sum(len(i["slices"]) for i in report["items"])
    out = [f"# Work by {who} · {report['since']} to {report['until']}", ""]
    if not report["items"] and not report["in_progress"] and not report.get("planned") and not report.get("closed_for") \
            and who.lower() not in (o.lower() for o in report["owners"]):
        out.append(f"No slice names {who} as its owner. Owners: {', '.join(report['owners']) or 'none yet'}.")
    else:
        out.append(f"{count} slice{'s' if count != 1 else ''} closed, under {len(report['items'])} "
                   f"item{'s' if len(report['items']) != 1 else ''}." if count else "Nothing closed in this range.")
    for i in report["items"]:
        out += ["", f"## {i['id']} {i['title']}", "", f"{i['type']} · {i['progress']} · {' › '.join(i['part_of']) or '—'}", ""]
        out += [f"- {s['id']} {s['title']} — closed {s['closed']}" for s in i["slices"]]
        if i["others"]:
            out.append("- also closed here: " + ", ".join(f"{n} by {o}" if o else f"{n} with no owner"
                                                          for o, n in i["others"].items()))
    if report.get("planned"):
        out += ["", "## Planned for others to build", ""]
        out += [f"- {s['id']} {s['title']} — closed {s['closed']}" for s in report["planned"]]
    if report.get("closed_for"):
        out += ["", "## Closed for others", ""]
        out += [f"- {s['id']} {s['title']} — built by {s['builder'] or 'no one named'}, closed {s['closed']}"
                for s in report["closed_for"]]
    if report["in_progress"]:
        out += ["", "## In progress now", ""]
        out += [f"- {s['id']} {s['title']} — {s['state']} · {s['parent']}" for s in report["in_progress"]]
    notes = []
    if report["unowned"]:
        notes.append(f"{len(report['unowned'])} slice{'s' if len(report['unowned']) != 1 else ''} closed in this range "
                     f"name{'s' if len(report['unowned']) == 1 else ''} no owner, so may be missing here: "
                     f"{', '.join(report['unowned'])} — `link <slice> --owner <name>` sets one")
    if report["undated"]:
        one = len(report["undated"]) == 1
        notes.append(f"{len(report['undated'])} of {who}'s closed slices {'has' if one else 'have'} no `closed:` date "
                     f"and {'is' if one else 'are'} left out: "
                     + ", ".join(report["undated"]))
    if notes:
        out += ["", "## Not counted", ""] + [f"- {n}" for n in notes]
    return "\n".join(out)


def index_block(project: Project, index_path: str) -> str:
    folder = os.path.dirname(index_path)
    lines = []
    for name in sorted(os.listdir(native(folder)), key=natural_key):
        path = os.path.join(folder, name)
        target = None
        if name.endswith(".md") and name != "INDEX.md":
            target = path
        elif os.path.isdir(native(path)) and os.path.isfile(native(os.path.join(path, "INDEX.md"))):
            target = os.path.join(path, "INDEX.md")
        if not target:
            continue
        fm, _, _ = parse_front_matter(read(target))
        fm = fm or {}
        title = fm.get("title") or name
        if fm.get("id") and not title.startswith(fm["id"]):
            title = f"{fm['id']} {title}"
        summary = fm.get("summary", "")
        if not summary and target != path:
            # A folder's own index: its count says enough, and setup writes these by the dozen.
            count = sum(1 for n in os.listdir(native(path)) if n != "INDEX.md" and (n.endswith(".md") or os.path.isdir(native(os.path.join(path, n)))))
            summary = f"{count} entr{'y' if count == 1 else 'ies'}"
        if not summary:
            project.problem(target, 1, "no `summary` in front-matter — the index line needs one", "warning")
        rel = os.path.relpath(target, folder).replace(os.sep, "/")
        lines.append(f"- [{title}]({rel})" + (f" — {summary}" if summary else ""))
    return "\n".join(lines) or "_Nothing here yet._"


def block_makers(project: Project) -> dict:
    """{absolute path: [(block, make, required)]} — every generated block and what fills it.
    `make()` builds the content, so `serve` builds only the blocks of the page it shows."""
    out = {}

    def add(path: str, name: str, make, required: bool):
        out.setdefault(path, []).append((name, make, required))

    for item in project.items.values():
        if item.folder:
            add(item.doc, "children", lambda i=item: children_block(project, i), True)
        if item.type == "story":
            add(item.doc, "proof", lambda i=item: proof_block(project, i), True)
    roadmap = os.path.join(project.plan_dir, "README.md")
    add(roadmap, "children", lambda: top_block(project, roadmap, False), True)
    front = os.path.join(project.spry, "README.md")
    add(front, "children", lambda: top_block(project, front, True), False)
    cover = os.path.join(project.spry, "COVERAGE.md")
    add(cover, "coverage", lambda: coverage_block(project, cover), True)
    queue = os.path.join(project.spry, "BACKLOG.md")
    add(queue, "backlog", lambda: backlog_block(project, queue), True)
    finish = os.path.join(project.spry, "DONE.md")
    add(finish, "done", lambda: done_block(project, finish), True)
    for dirpath, dirnames, filenames in walk_dir(os.path.join(project.spry, "knowledge")):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        if "INDEX.md" in filenames:
            path = os.path.join(dirpath, "INDEX.md")
            add(path, "index", lambda p=path: index_block(project, p), True)
    return out


def index(project: Project, dry: bool):
    """Regenerate every marker block. Returns the files that changed (or would)."""
    changed = []
    for path, blocks in block_makers(project).items():
        for name, make, required in blocks:
            if not os.path.isfile(native(path)):
                continue
            text = read(path)
            new = replace_block(text, name, make())
            if new is None:
                if required:
                    project.problem(path, 1, f"no `<!-- spry:{name} -->` block to fill", "warning")
                continue
            if new != text:
                changed.append(project.rel(path))
                if not dry:
                    write(path, new)
    return sorted(changed)


# ---------------------------------------------------------------- status

STATUS_LINES = 100


def status(project: Project, level: str | None, item_id: str | None = None, everything: bool = False):
    """The tree with done/total. With no level, as deep as fits in STATUS_LINES — a big plan is read
    top down, one branch at a time — unless `everything`."""
    if level and level not in project.levels:
        raise SystemExit(f"unknown level `{level}` — one of {', '.join(project.levels)}")
    if item_id and item_id not in project.items:
        raise SystemExit(f"no item {item_id}")
    roots = [project.items[item_id]] if item_id else project.top
    if level or everything:
        return status_tree(project, roots, project.levels.index(level) if level else None)
    full = status_tree(project, roots, None)
    if full.count("\n") < STATUS_LINES:
        return full
    for stop in range(len(project.levels) - 1, -1, -1):
        cut = status_tree(project, roots, stop)
        if cut.count("\n") < STATUS_LINES or stop == 0:
            deeper = project.levels[stop + 1] if stop + 1 < len(project.levels) else "slices"
            return (cut + f"\n\n(down to {project.levels[stop]}s, to fit {STATUS_LINES} lines; deeper: "
                    f"`status <ID>` for one branch, `--level {deeper}`, or `--all` for all "
                    f"{full.count(chr(10)) + 1} lines)")
    return full


def status_tree(project: Project, roots: list, stop: int | None) -> str:
    out = []

    def show(item: Item, depth: int):
        if stop is not None and item.type in project.levels and project.levels.index(item.type) > stop:
            return
        if stop is not None and item.type == "slice":
            return
        name = item.label if item.type in project.levels else f"{item.type} {item.label}"
        out.append(f"{'  ' * depth}{name[:60]:<{max(8, 62 - 2 * depth)}}{project.progress(item)}")
        order = {"task": 1, "bug": 2}
        for child in sorted(item.children, key=lambda c: order.get(c.type, 0)):
            show(child, depth + 1)

    for item in roots:
        show(item, 0)
    return "\n".join(out) or "No plan yet — spry/plan/ is empty."


# ---------------------------------------------------------------- related

def plan_paths(text: str):
    body = (section_lines(text, "Plan") or []) + (section_lines(text, "Steps") or [])
    return {p for _, line in body for p in re.findall(r"`([^`\s]+[/.][^`\s]*)`", line.split(" — ")[0])}


def related(project: Project, target_path: str, limit: int = 8):
    target_path = os.path.abspath(target_path)
    if not os.path.isfile(native(target_path)):
        raise SystemExit(f"no such file: {target_path}")
    item = next((i for i in project.items.values() if i.doc == target_path), None)
    text = read(target_path)
    out, listed = [], set()

    def section(title, rows):
        out.append(f"## {title}")
        out.extend(rows or ["- none"])
        out.append("")

    if item:
        chain = item.ancestors()
        section("Parents", [f"- {p.label} — {project.rel(p.doc)}" for p in chain])
        listed.update(p.id for p in chain)
        siblings = [c for c in (item.parent.children if item.parent else project.top)
                    if c is not item and c.type == item.type]
        section("Siblings", [f"- {s.label} ({s.state}) — {project.rel(s.doc)}" for s in siblings])
        listed.update(s.id for s in siblings)
        listed.add(item.id)

    docs = [i for i in project.items.values() if i.id not in listed]
    corpus = {i.id: tokens(strip_blocks(i.text)) for i in project.items.values()}
    df: dict[str, int] = {}
    for words in corpus.values():
        for w in set(words):
            df[w] = df.get(w, 0) + 1
    n = max(1, len(corpus))

    def vector(words):
        v: dict[str, float] = {}
        for w in words:
            v[w] = v.get(w, 0) + 1
        return {w: c * math.log(1 + n / df.get(w, 1)) for w, c in v.items()}

    mine = vector(tokens(strip_blocks(text)))
    norm = math.sqrt(sum(x * x for x in mine.values())) or 1
    scored = []
    for d in docs:
        theirs = vector(corpus[d.id])
        dot = sum(mine.get(w, 0) * x for w, x in theirs.items())
        score = dot / (norm * (math.sqrt(sum(x * x for x in theirs.values())) or 1))
        if score > 0.05:
            scored.append((score, d))
    scored.sort(key=lambda p: -p[0])
    section("Similar text", [f"- {d.label} ({d.state}) — {project.rel(d.doc)} · {s:.2f}" for s, d in scored[:limit]])

    _, banned = glossary(project)
    terms = sorted({t for _, t in banned})
    used = [t for t in terms if re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", text, re.I)]
    section("Glossary terms used", [f"- {t}" for t in used])

    always = project.config.get("always_check", [])
    section("Always check", [f"- {p}" + ("" if os.path.exists(native(os.path.join(project.root, p))) else " (missing)") for p in always])

    ids = {item.id, *(p.id for p in item.ancestors())} if item else set()
    hits = []
    for d_id, path in project.decisions.items():
        fm, _, _ = parse_front_matter(read(path))
        affects = (fm or {}).get("affects") or []
        if ids & set(affects if isinstance(affects, list) else []):
            hits.append(f"- {d_id} {(fm or {}).get('title', '')} — {project.rel(path)}")
    section("Decisions affecting this", hits)

    if item and item.type == "slice":
        mine_paths = plan_paths(text)
        rows = []
        for s in project.of_type("slice"):
            if s is item or not claimed(s):
                continue
            shared = sorted(mine_paths & plan_paths(s.text))
            rows.append(f"- {s.label}" + ("" if s.state == "open" else " (claimed, no work order yet)")
                        + f" — {project.rel(s.doc)}" + (f" · same files: {', '.join(shared)}" if shared else ""))
        section("Open slices", rows)
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------- next

def next_id(project: Project, kind: str) -> str:
    if kind not in project.ids:
        raise SystemExit(f"unknown type `{kind}` — one of {', '.join(project.ids)}")
    prefix = project.ids[kind]
    if kind == "decision":
        nums = [int(d.split("-")[1]) for d in project.decisions]
    else:
        nums = [i.num for i in project.items.values() if i.type == kind]
        # Folders and files that failed to load still hold their number.
        taken = re.compile(r"^" + re.escape(prefix) + r"-(\d+)(?:-|\.md$|$)")
        for _dir, dirnames, filenames in walk_dir(project.plan_dir):
            nums += [int(m.group(1)) for n in dirnames + filenames if (m := taken.match(n))]
    return f"{prefix}-{max(nums, default=0) + 1}"


# ---------------------------------------------------------------- new

def link_slice(project: Project, slice_id: str, fields: dict) -> str:
    """Set front-matter fields on a slice — `branch`, `pr`, `owner` — in place. Returns the file."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    if "issue" in fields:
        raise SystemExit("a slice gets no GitHub issue — link the issue to the story, bug or task it asked "
                         f"for: `link {item.parent.id if item.parent else '<item>'} --issue N`")
    if not fields:
        raise SystemExit("nothing to set — give --branch, --pr or --owner")
    if "pr" in fields:
        fields["pr"] = str(fields["pr"]).lstrip("#")
        if not fields["pr"].isdigit():
            raise SystemExit(f"`pr` is a number, not {fields['pr']!r}")
    write(item.doc, set_fields(item.text, fields))
    return item.doc


def link_issue(project: Project, item_id: str, issue: str) -> str:
    """Add a GitHub issue to a plan item's `issues:` — the request it came from. Returns the file."""
    item = project.items.get(item_id)
    if item is None:
        raise SystemExit(f"no item {item_id}")
    if item.type == "slice":
        return link_slice(project, item_id, {"issue": issue})
    number = str(issue).lstrip("#")
    if not number.isdigit():
        raise SystemExit(f"an issue is a number, not {issue!r}")
    value = item.fm.get("issues")
    have = [str(v).lstrip("#") for v in value] if isinstance(value, list) else []
    if number not in have:
        have.append(number)
    write(item.doc, set_fields(item.text, {"issues": "[" + ", ".join(have) + "]"}))
    return item.doc


def set_fields(text: str, fields: dict) -> str:
    """The document with these front-matter fields set — replaced where present, added at the end."""
    lines = text.split("\n")
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    for key, value in fields.items():
        at = next((i for i in range(1, end) if lines[i].split(":", 1)[0] == key), None)
        if at is None:
            lines.insert(end, f"{key}: {value}".rstrip())
            end += 1
        else:
            lines[at] = f"{key}: {value}".rstrip()
    return "\n".join(lines)


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(slug) > 20:  # a bug's slice six slugs deep, three-digit IDs, stays under `LONG_PATH`
        slug = slug[:20].rsplit("-", 1)[0]
    return slug or "untitled"


def fill_template(template: str, kind: str, ident: str, title: str, owner: str | None, today: str) -> str:
    lines = template.split("\n")
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                break
            key = lines[i].split(":", 1)[0]
            value = {"id": ident, "title": title, "state": "planned" if kind == "slice" else "draft",
                     "covers": "[]", "breaks": "[]", "introduced_by": "", "branch": "", "pr": "", "closed": "", "date": today}.get(key)
            if key == "owner" and owner:
                value = owner
            if value is not None:
                lines[i] = f"{key}: {value}".rstrip()
    for i, line in enumerate(lines):
        if line.startswith("# "):
            lines[i] = f"# {ident} · {title}"
            break
    return "\n".join(lines)


DOCUMENT_KINDS = ("checks", "convention", "external", "audit")


def ensure_index(project: Project, folder: str, name: str):
    """An INDEX.md for a knowledge folder, from the template, when there is none yet."""
    path = os.path.join(folder, "INDEX.md")
    if not os.path.exists(native(path)):
        template = read(os.path.join(project.spry, "process", "templates", "index.md"))
        write(path, template.replace("<folder> index", f"{name} index").replace("# <folder>", f"# {name}"))


def new_document(project: Project, kind: str, parent_id: str | None, title: str,
                 dependency: str | None, today: str) -> str:
    """Create a knowledge or QA document — no ID of its own — from its template."""
    template = read(os.path.join(project.spry, "process", "templates", f"{kind}.md"))
    knowledge = os.path.join(project.spry, "knowledge")
    if kind == "checks":
        story = project.items.get(parent_id or "")
        if story is None or story.type != "story":
            raise SystemExit("checks need --parent: a story")
        path = os.path.join(story.folder, "checks.md")
        text = template.replace("S-<n>", story.id).replace("<story title>", story.title)
        text = re.sub(r"(?m)^(#+ )TS-<story>-<n>", lambda m: f"{m.group(1)}TS-{story.id.split('-', 1)[-1]}-1", text)
    elif kind == "convention":
        folder = os.path.join(knowledge, "conventions")
        os.makedirs(native(folder), exist_ok=True)
        ensure_index(project, folder, "Conventions")
        path = os.path.join(folder, f"{slugify(title)}.md")
        text = template.replace("<area>", title)
    elif kind == "external":
        if not dependency:
            raise SystemExit("an external behaviour needs --dependency: the service it is about")
        folder = os.path.join(knowledge, "external", slugify(dependency))
        os.makedirs(native(folder), exist_ok=True)
        ensure_index(project, folder, dependency)
        path = os.path.join(folder, f"{slugify(title)}.md")
        text = (template.replace("<dependency>", dependency).replace("<behaviour, as a statement>", title)
                .replace("<behaviour>", title).replace("observed: <YYYY-MM-DD>", f"observed: {today}")
                .replace("dependency: <name>", f"dependency: {dependency}").replace("affects: [<item IDs>]", "affects: []"))
    else:
        folder = os.path.join(knowledge, "audits")
        os.makedirs(native(folder), exist_ok=True)
        ensure_index(project, folder, "Audits")
        path = os.path.join(folder, f"{today}-{slugify(title)}.md")
        text = re.sub(r"(?m)^title: .*$", f"title: {title}", template, count=1)
        text = text.replace("date: <YYYY-MM-DD>", f"date: {today}").replace("# <title>", f"# {title}")
    if os.path.exists(native(path)):
        raise SystemExit(f"{project.rel(path)} already exists — edit it instead")
    write(path, text)
    return path


def new_item(project: Project, kind: str, parent_id: str | None, title: str,
             owner: str | None = None, today: str | None = None, dependency: str | None = None) -> str:
    """Create an item from its template at the right place with the next ID. Returns the path."""
    if kind in DOCUMENT_KINDS:
        return new_document(project, kind, parent_id, title, dependency, today or date.today().isoformat())
    if kind not in project.ids:
        raise SystemExit(f"unknown type `{kind}` — one of {', '.join([*project.ids, *DOCUMENT_KINDS])}")
    template = os.path.join(project.spry, "process", "templates", f"{kind}.md")
    if not os.path.isfile(native(template)):
        raise SystemExit(f"no template {project.rel(template)} — bring the process in with `vendor`")
    ident, slug = next_id(project, kind), slugify(title)
    parent = None
    if parent_id:
        parent = project.items.get(parent_id)
        if parent is None:
            raise SystemExit(f"no item {parent_id} in the plan")
    if kind == "decision":
        folder = os.path.join(project.spry, "knowledge", "decisions")
        os.makedirs(native(folder), exist_ok=True)
        path = os.path.join(folder, f"{ident}-{slug}.md")
    elif kind == "slice":
        if parent is None or parent.type not in ("story", "task", "bug"):
            raise SystemExit("a slice needs --parent: a story, task or bug")
        path = os.path.join(parent.folder, f"{ident}-{slug}.md")
    else:
        container = {"task": "tasks", "bug": "bugs"}.get(kind)
        if not project._placed_well(kind, parent, container):
            where = f"{parent.type} {parent.id}" if parent else "the top of the plan (pass --parent)"
            raise SystemExit(f"a {kind} cannot sit under {where}")
        base = parent.folder if parent else project.plan_dir
        folder = os.path.join(base, container, f"{ident}-{slug}") if container else os.path.join(base, f"{ident}-{slug}")
        os.makedirs(native(folder))
        path = os.path.join(folder, "README.md")
    if os.path.exists(native(path)):
        raise SystemExit(f"{project.rel(path)} already exists")
    write(path, fill_template(read(template), kind, ident, title, owner, today or date.today().isoformat()))
    return path


# ---------------------------------------------------------------- mint and claim on the main branch

# With `"mint": "main"` the main branch on the remote is the counter and the push is the lock: an ID
# is taken, and a slice claimed, by a commit pushed straight to it. Two sessions racing both build on
# the same tip; one push is refused as behind, and that one fetches, recomputes and tries again.
# `"mint": "local"` (the default) takes the next number in this tree.
#
# Neither way loads the plan: the next number, the parent and the slice come from the plan's file
# names (`Names`), and only the files written are opened. On the main branch the commit is made with
# git's plumbing from the fetched tip — nothing is checked out — so where a virus scanner reads every
# file opened, `new` costs the network and little else (Pulse: a minute before, mostly file opens).

REMOTE = "origin"
MAIN_TRIES = 5


def mint_mode(project: Project) -> str:
    mode = project.config.get("mint", default("mint"))
    if mode not in ("main", "local"):
        raise SystemExit(f"`mint` is `{mode}` in spry/spry.config.json — one of main, local")
    return mode


def main_branch(project: Project) -> str:
    return project.config.get("main_branch", default("main_branch"))


def ci_mode(project: Project) -> str:
    """`ci.mode`: `full` (the tests run in CI), `light` (CI runs `check` alone; the local gate on a PR's
    head is the proof) or `off` (no workflow). Any other word reads as the default, and `check` warns."""
    mode = (project.config.get("ci") or {}).get("mode") if isinstance(project.config.get("ci"), dict) else None
    return mode if mode in CONFIG_WORDS["ci.mode"] else default("ci.mode")


def remote_tip(project: Project, main: str) -> str | None:
    """The main branch's commit on the remote now, or None when the remote cannot be read."""
    done = git(project.root, "ls-remote", REMOTE, f"refs/heads/{main}")
    return done.stdout.split()[0] if done.returncode == 0 and done.stdout.strip() else None


def last_line(done: subprocess.CompletedProcess) -> str:
    lines = [l.strip() for l in (done.stderr or done.stdout).splitlines() if l.strip()]
    return lines[-1] if lines else f"exit {done.returncode}"


class Names:
    """The plan and the decisions by file name alone — from `git ls-tree` at a commit, or from the
    folders of this tree — plus `read` for the few files `new`, `claim` and `release` open."""

    def __init__(self, project: Project, commit: str | None = None):
        self.project, self.commit = project, commit
        self.cache: dict = {}
        if commit:
            self.top = git(project.root, "rev-parse", "--show-toplevel").stdout.strip()
            self.prefix = git_prefix(project.root)
            done = git(self.top, "ls-tree", "-r", "-z", "--name-only", f"{commit}:{self.prefix}spry")
            self.files = {"spry/" + n for n in done.stdout.split("\0") if n}
            self.dirs = {d for f in self.files for d in parents(f)}
        else:
            self.files, self.dirs = set(), set()
            for top in (project.plan_dir, os.path.join(project.spry, "knowledge", "decisions")):
                for dirpath, dirnames, filenames in walk_dir(top):
                    self.files |= {project.rel(os.path.join(dirpath, f)) for f in filenames}
                    self.dirs |= {project.rel(os.path.join(dirpath, d)) for d in dirnames}
            self.dirs |= {d for f in self.files for d in parents(f)}

    def read(self, rel: str) -> str | None:
        if rel not in self.cache:
            if self.commit:
                done = git(self.top, "cat-file", "blob", f"{self.commit}:{self.prefix}{rel}")
                self.cache[rel] = done.stdout if done.returncode == 0 else None
            else:
                path = os.path.join(self.project.root, rel)
                self.cache[rel] = read(path) if os.path.isfile(native(path)) else None
        return self.cache[rel]

    def exists(self, rel: str) -> bool:
        if rel in self.files or rel in self.dirs:
            return True
        if rel.startswith(("spry/",) if self.commit else ("spry/plan/", "spry/knowledge/decisions/")):
            return False  # listed in full above
        if self.commit:
            return git(self.top, "cat-file", "-e", f"{self.commit}:{self.prefix}{rel}").returncode == 0
        return os.path.exists(native(os.path.join(self.project.root, rel)))

    def located(self) -> dict:
        """{ID: [(type, document, folder or None)]}, paths from the project root."""
        p, out = self.project, {}
        for rel in sorted(self.files):
            if not rel.startswith("spry/plan/") or any(n.startswith(".") for n in rel.split("/")):
                continue  # as the plan loads: hidden folders are not part of it
            head, name = rel.rsplit("/", 1)
            if name == "README.md":
                m = p.item_dir.match(head.rsplit("/", 1)[-1])
                kind = p.type_of_prefix.get(m.group(1)) if m else None
                if kind not in (None, "slice", "decision"):
                    out.setdefault(f"{m.group(1)}-{m.group(2)}", []).append((kind, rel, head))
            elif m := p.slice_file.match(name):
                out.setdefault(f"{p.ids['slice']}-{m.group(1)}", []).append(("slice", rel, None))
        return out

    def numbers(self, kind: str) -> set:
        """Every number of this type a name holds — an item that fails to load still holds its own."""
        prefix = re.escape(self.project.ids[kind])
        if kind == "decision":
            taken = re.compile(r"^" + prefix + r"-(\d+)\b.*\.md$")
            names = [f.rsplit("/", 1)[1] for f in self.files if f.startswith("spry/knowledge/decisions/")]
        else:
            taken = re.compile(r"^" + prefix + r"-(\d+)(?:-|\.md$|$)")
            names = {n for f in self.files | self.dirs if f.startswith("spry/plan/") for n in f.split("/")[2:]}
        return {int(m.group(1)) for n in names if (m := taken.match(n))}


def parents(rel: str):
    while "/" in rel:
        rel = rel.rsplit("/", 1)[0]
        yield rel


def batch_entries(raw) -> list:
    """`new --batch`: a JSON list of {type, title, parent?, owner?, key?}. `parent` names an item in
    the plan or the `key` of an earlier entry."""
    if not isinstance(raw, list) or not raw:
        raise SystemExit("--batch takes a JSON list of {type, title, parent, owner, key}")
    keys, out = set(), []
    for n, entry in enumerate(raw, 1):
        if not isinstance(entry, dict) or set(entry) - {"type", "title", "parent", "owner", "key"}:
            raise SystemExit(f"--batch entry {n}: an object with type, title and optionally parent, owner, key")
        if not all(isinstance(entry.get(k), str) and entry[k].strip() for k in ("type", "title")) \
                or not all(isinstance(entry.get(k), (str, type(None))) for k in ("parent", "owner")):
            raise SystemExit(f"--batch entry {n}: `type` and `title` are needed, and every value is a string")
        key = entry.get("key")
        if key is not None:
            if not isinstance(key, str) or re.fullmatch(r"[A-Z]+-\d+", key) or key in keys:
                raise SystemExit(f"--batch entry {n}: `key` {key!r} must be unique and not look like an ID")
            keys.add(key)
        out.append({k: entry.get(k) for k in ("type", "title", "parent", "owner", "key")})
    for n, entry in enumerate(out, 1):
        later = {e["key"] for e in out[n:]}
        if entry["parent"] and entry["parent"] in later and entry["parent"] not in {e["key"] for e in out[:n - 1]}:
            raise SystemExit(f"--batch entry {n}: its parent `{entry['parent']}` comes later — put parents first")
    return out


def plan_new(project: Project, names: Names, entries: list, missing) -> list:
    """[(ID, title, path from the root, text)] for each entry, numbered on from `names` in order —
    nothing written. `missing(parent)` is the refusal for a parent the plan does not have."""
    today, made, keyed, numbers, templates = date.today().isoformat(), [], {}, {}, {}
    located = names.located()
    for entry in entries:
        kind, title, parent_id, owner = entry["type"], entry["title"].strip(), entry["parent"], entry["owner"]
        if kind in DOCUMENT_KINDS:
            raise SystemExit(f"a {kind} has no ID of its own — `new {kind}` makes one at a time")
        if kind not in project.ids:
            raise SystemExit(f"unknown type `{kind}` — one of {', '.join([*project.ids, *DOCUMENT_KINDS])}")
        if kind not in templates:
            templates[kind] = names.read(f"spry/process/templates/{kind}.md")
            if templates[kind] is None:
                raise SystemExit(f"no template spry/process/templates/{kind}.md — bring the process in with `vendor`")
            numbers[kind] = names.numbers(kind)
        parent = None
        if parent_id:
            if parent_id in keyed:
                parent = keyed[parent_id]
            else:
                found = [Item(t, parent_id, 0, doc, folder, {}, "", 0) for t, doc, folder in located.get(parent_id, [])]
                if not found:
                    raise SystemExit(missing(parent_id))
                if len(found) > 1:
                    raise SystemExit(f"{parent_id} is {' and '.join(i.doc for i in found)} — `check` names the "
                                     f"one to rename; fix that first")
                parent = found[0]
        num = max(numbers[kind], default=0) + 1
        numbers[kind].add(num)
        ident, slug = f"{project.ids[kind]}-{num}", slugify(title)
        if kind == "decision":
            path = f"spry/knowledge/decisions/{ident}-{slug}.md"
        elif kind == "slice":
            if parent is None or parent.type not in ("story", "task", "bug"):
                raise SystemExit("a slice needs --parent: a story, task or bug")
            path = f"{parent.folder}/{ident}-{slug}.md"
        else:
            container = {"task": "tasks", "bug": "bugs"}.get(kind)
            if not project._placed_well(kind, parent, container):
                where = f"{parent.type} {parent.id}" if parent else "the top of the plan (pass --parent)"
                raise SystemExit(f"a {kind} cannot sit under {where}")
            folder = "/".join(filter(None, (parent.folder if parent else "spry/plan", container, f"{ident}-{slug}")))
            path = f"{folder}/README.md"
        folder = os.path.dirname(path) if path.endswith("/README.md") else None
        if names.exists(folder or path):
            raise SystemExit(f"{folder or path} already exists")
        if entry["key"]:
            keyed[entry["key"]] = Item(kind, ident, num, path, folder, {}, "", 0)
        made.append((ident, title, path, fill_template(templates[kind], kind, ident, title, owner, today)))
    return made


def check_new(project: Project, names: Names, files: dict):
    """`check` of the files about to be written, by their text, before anything is written: the rest
    of the plan is not loaded, and a template, title or glossary that fails stops here."""
    gloss = project.config.get("glossary", default("glossary"))
    text = names.read(gloss)
    banned_res = banned_patterns(glossary_terms(text) if text else [])
    budgets = budget_patterns(project)

    def exists(path: str) -> bool:
        rel = project.rel(path)
        return rel in files or any(f.startswith(rel + "/") for f in files) or names.exists(rel)

    project.problems = []
    for rel, text in files.items():
        path = os.path.join(project.root, rel)
        fm, _start, errors = parse_front_matter(text)
        for line, message in errors:
            project.problem(path, line, message)
        for key in ("id", "title", "state"):
            if not (fm or {}).get(key):
                project.problem(path, 1, f"front-matter has no `{key}`")
        check_text(project, path, text, fm or {}, banned_res, budgets, os.path.join(project.root, gloss), exists)
    mine = [p for p in project.problems if p.level == "error"]
    if mine:
        raise SystemExit("the new item fails `check` — nothing written:\n" + "\n".join(map(str, mine)))


def mid_operation(project: Project) -> str | None:
    """Why a merge into this tree would fail now — checked before anything is pushed."""
    for name, what in (("MERGE_HEAD", "a merge"), ("rebase-merge", "a rebase"), ("rebase-apply", "a rebase"),
                       ("CHERRY_PICK_HEAD", "a cherry-pick")):
        path = git(project.root, "rev-parse", "--git-path", name).stdout.strip()
        if path and os.path.exists(native(os.path.join(project.root, path))):
            return f"{what} is in progress — finish it first"
    if git(project.root, "diff", "--cached", "--quiet").returncode != 0:
        return "files are staged — commit or unstage them first"
    return None


NO_HOOKS = ("-c", f"core.hooksPath={os.devnull}")


def commit_on(names: Names, files: dict, message: str) -> subprocess.CompletedProcess:
    """A commit on `names.commit` with `files` (paths from the project root) written — by plumbing,
    in an index of its own: no worktree, no checkout, no hook, and nothing here changes."""
    folder = tempfile.mkdtemp(prefix="spry-index-")
    try:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(folder, "index")}
        done = git(names.top, "read-tree", names.commit, env=env)
        entries = []
        for rel, text in files.items():
            if done.returncode != 0:
                return done
            done = git(names.top, "hash-object", "-w", "--stdin", input=text)
            entries.append(f"100644 {done.stdout.strip()}\t{names.prefix}{rel}")
        for args, given in ((("update-index", "--add", "--index-info"), "\n".join(entries) + "\n"),
                            (("write-tree",), None)):
            if done.returncode != 0:
                return done
            done = git(names.top, *args, input=given, env=env)
        if done.returncode != 0:
            return done
        subject, _, body = message.partition("\n\n")
        return git(names.top, "commit-tree", done.stdout.strip(), "-p", names.commit, "-m", subject,
                   *(("-m", body) if body else ()))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def pushed(done: subprocess.CompletedProcess, main: str) -> bool:
    """Did `push --porcelain` update the main branch? Its line starts with a flag: ` ` fast-forward,
    `*` new, `=` up to date; `!` is refused."""
    lines = [l.split("\t") for l in done.stdout.splitlines()]
    return done.returncode == 0 and any(len(l) >= 2 and l[0] in (" ", "*", "+", "=")
                                        and l[1].endswith(f":refs/heads/{main}") for l in lines)


def push_said(done: subprocess.CompletedProcess) -> str:
    refused = [l.split("\t")[2] for l in done.stdout.splitlines() if l.startswith("!\t") and l.count("\t") >= 2]
    return refused[0] if refused else last_line(done)


def on_main(project: Project, step, ready=None) -> tuple:
    """Run `step(names of the remote main branch)`, which returns (result, commit message, {path:
    text}), commit those files on that tip and push it to the main branch — again from a fresh fetch
    when the remote moved under the push. `ready(tip)` runs after each fetch and may refuse before
    anything is written. `names.project` carries the main branch's config. Returns (step's result,
    the pushed commit, tries). Nothing is written to this tree, and no shared ref is written: two
    worktrees of one clone can mint at once."""
    main = main_branch(project)
    if git(project.root, "rev-parse", "--show-toplevel").returncode != 0:
        raise SystemExit("`mint: main` needs a git repository — set `mint` to local in spry/spry.config.json")
    url = git(project.root, "remote", "get-url", REMOTE).stdout.strip()
    if not url:
        raise SystemExit(f"no remote `{REMOTE}` — nothing written. `mint: main` takes IDs from {REMOTE}/{main}")
    for attempt in range(1, MAIN_TRIES + 1):
        # By URL, into FETCH_HEAD alone: FETCH_HEAD is per worktree, while a fetch from the named remote
        # also updates refs/remotes/…, shared by every worktree, which fails to lock when two fetch at once.
        done = git(project.root, "fetch", "-q", url, f"refs/heads/{main}")
        tip = git(project.root, "rev-parse", "-q", "--verify", "FETCH_HEAD^{commit}").stdout.strip()
        if done.returncode != 0 or not tip:
            raise SystemExit(f"cannot fetch `{main}` from {REMOTE} ({last_line(done)}) — nothing written. "
                             f"The ID comes from {REMOTE}/{main}; never from this tree alone while `mint` is main")
        if ready:
            ready(tip)
        names = Names(project, tip)
        config = names.read("spry/spry.config.json")
        if config is None:
            raise SystemExit(f"spry is not on {REMOTE}/{main} yet — nothing written. Keep `mint` local "
                             f"until the setup is merged; IDs are taken on {main} after that")
        try:
            config = json.loads(config)
        except json.JSONDecodeError as e:
            raise SystemExit(f"spry/spry.config.json on {REMOTE}/{main} is not valid JSON: {e} — nothing written")
        if not isinstance(config, dict):
            raise SystemExit(f"spry/spry.config.json on {REMOTE}/{main} is not a JSON object — nothing written")
        names.project = Project(project.root, load=False, config=config)
        result, message, files = step(names)
        done = commit_on(names, files, message)
        if done.returncode != 0:
            raise SystemExit(f"cannot commit on {main}: {last_line(done)} — nothing written")
        commit = done.stdout.strip()
        done = git(project.root, *NO_HOOKS, "push", "--porcelain", "--no-verify", url, f"{commit}:refs/heads/{main}")
        if pushed(done, main):
            return result, commit, attempt
        # Judge a failure by where the remote stands, not by the message: a race reads "fetch first",
        # "non-fast-forward" or "cannot lock ref" depending on timing and host.
        now = remote_tip(project, main)
        if now == commit:
            return result, commit, attempt
        if now is None:
            raise SystemExit(f"cannot reach {REMOTE} to push `{main}` ({push_said(done)}) — nothing written")
        if now == tip:
            raise SystemExit(f"{REMOTE} refused the push to `{main}` ({push_said(done)}) — nothing written. "
                             f"A project that never commits to {main} directly sets `mint` to local")
        print(f"{main} moved while writing — fetching and trying again ({attempt}/{MAIN_TRIES})", file=sys.stderr)
    raise SystemExit(f"`{main}` moved under every one of {MAIN_TRIES} pushes — nothing written; try again")


def can_bring_in(project: Project):
    """A check for `on_main(ready=…)`: refuse before pushing when the pushed commit could not be merged here."""
    main = main_branch(project)

    def ready(tip: str):
        why = mid_operation(project)
        here = git(project.root, "symbolic-ref", "-q", "--short", "HEAD").stdout.strip()
        if not why and here == main and git(project.root, "merge-base", "--is-ancestor", "HEAD", tip).returncode != 0:
            why = f"your `{main}` has commits {REMOTE}/{main} does not — push them, or `git pull --rebase`, first"
        if why:
            raise SystemExit(f"nothing written: {why}. The new item is merged in here after it is pushed")
    return ready


def bring_in(project: Project, commit: str, what: str):
    """Merge the pushed commit into this branch, so the file is here to edit and a later edit of it
    never meets the main branch's copy as a second, different addition."""
    main = main_branch(project)
    here = git(project.root, "symbolic-ref", "-q", "--short", "HEAD").stdout.strip()
    args = ["merge", "-q", "--ff-only", commit] if here == main else ["merge", "-q", "--no-edit", "--no-verify", commit]
    done = git(project.root, *args)
    if done.returncode != 0:
        if git(project.root, "rev-parse", "-q", "--verify", "MERGE_HEAD").returncode == 0:
            git(project.root, "merge", "--abort")
        raise SystemExit(f"{what} is on {REMOTE}/{main} ({commit[:7]}) — do not create it again — but bringing it "
                         f"into `{here or 'HEAD'}` failed: {last_line(done)}. Commit or stash, then `git merge {commit[:12]}`")


def mint(project: Project, kind: str, parent_id: str | None, title: str, owner: str | None = None,
         dependency: str | None = None) -> str:
    """`new` of one item or document. Returns its path."""
    if kind in DOCUMENT_KINDS:
        return new_item(project, kind, parent_id, title, owner, dependency=dependency)
    return mint_batch(project, [{"type": kind, "title": title, "parent": parent_id, "owner": owner, "key": None}])[0]


def mint_batch(project: Project, entries: list) -> list:
    """`new`: items numbered on in order, checked, and written all together or not at all — with
    `mint: main` as one commit pushed to the remote main branch, then brought here. Returns the paths."""
    if mint_mode(project) == "local":
        names = Names(project)
        made = plan_new(project, names, entries, lambda parent: f"no item {parent} in the plan")
        check_new(project, names, {path: text for _, _, path, text in made})
        for _, _, path, text in made:
            os.makedirs(native(os.path.dirname(os.path.join(project.root, path))), exist_ok=True)
            write(os.path.join(project.root, path), text)
        return [os.path.join(project.root, path) for _, _, path, _ in made]
    main = main_branch(project)

    def step(names: Names):
        made = plan_new(names.project, names, entries,
                        lambda parent: f"{parent} is not on {REMOTE}/{main} yet — nothing written. Merge it first: "
                                       f"a new item takes its ID on {main}, so its parent must be there")
        files = {path: text for _, _, path, text in made}
        check_new(names.project, names, files)
        if len(made) == 1:
            message = f"docs(plan): new {made[0][0]} {made[0][1]}"
        else:
            message = (f"docs(plan): new {', '.join(i for i, _, _, _ in made)}\n\n"
                       + "\n".join(f"- {i} {t}" for i, t, _, _ in made))
        return made, message, files

    made, commit, _ = on_main(project, step, can_bring_in(project))
    bring_in(project, commit, ", ".join(i for i, _, _, _ in made))
    return [os.path.join(project.root, path) for _, _, path, _ in made]


def branch_of(item: Item) -> str:
    """A slice's `branch:` — empty while it is still the template's `<sl-n-slug>`."""
    branch = str(item.fm.get("branch") or "")
    return "" if branch.startswith("<") else branch


def holder(item: Item) -> str | None:
    """Who holds a slice, in words — None when it is free to open."""
    branch = branch_of(item)
    who = owner_of(item) or unset_if_template(item.fm.get("planned_by"))
    owner = f" by {who}" if who else ""
    if item.state == "open":
        return f"open on `{branch}`{owner}" if branch else "open"
    if item.state in ("closed", "dropped"):
        return item.state
    if branch:
        return f"claimed on `{branch}`{owner} — `release {item.id}` frees it"
    return None


def claimed(item: Item) -> bool:
    return item.type == "slice" and (item.state == "open" or (item.state == "planned" and bool(branch_of(item))))


def slice_branch(item: Item) -> str:
    return os.path.basename(item.doc)[:-3].lower()


STAGES = ("needs a builder", "planning", "building", "closing", "ready to merge")   # the backlog's order (§27)


def close_written(text: str) -> bool:
    """Whether the close summary says anything yet: past its guides, headings and the empty falsify table."""
    at = text.find("\n## Close summary")
    if at < 0:
        return False
    body = re.sub(r"<!--.*?-->", "", text[at + 1:], flags=re.S)
    return any(line.strip() and not line.startswith("#") and not re.match(r"^\|\s*(Control\s*\||-)", line)
               for line in body.split("\n"))


def slice_stage(fm: dict, text: str) -> tuple:
    """(stage, who holds it) for a slice being worked on, from its file alone — never from commits,
    which a CI checkout of the branch's tip does not have (§27)."""
    owner, planner = unset_if_template(fm.get("owner")), unset_if_template(fm.get("planned_by"))
    closer = unset_if_template(fm.get("closed_by"))
    if fm.get("state") == "closed":
        return "ready to merge", closer or owner
    if fm.get("state") != "open" or "## Work order" not in text:
        return "planning", planner or owner
    if not owner:
        return "needs a builder", planner
    if closer or close_written(text):
        return "closing", closer or owner
    return "building", owner


def stage_text(project: Project, item: Item, ref: str) -> str:
    """A slice file as its branch has it: this tree's when the tree is on that branch, else the tip of
    `ref` — the remote's copy when there is one — else the file on this branch."""
    name = ref.split("/", 1)[1] if ref.startswith(REMOTE + "/") else ref
    if not ref or current_branch(project) == name:
        return item.text
    for candidate in (f"{REMOTE}/{name}", name):
        done = git(project.root, "show", f"{candidate}:./{project.rel(item.doc)}")
        if done.returncode == 0:
            return done.stdout
    return item.text


def stage_of(project: Project, item: Item, ref: str = "") -> tuple:
    text = stage_text(project, item, ref or branch_of(item))
    fm, _, _ = parse_front_matter(text)
    return slice_stage(fm or item.fm, text)


def slice_named(names: Names, slice_id: str) -> Item | None:
    """The slice, read from its one file — None when the plan has no slice by that ID."""
    found = [doc for kind, doc, _ in names.located().get(slice_id, []) if kind == "slice"]
    if len(found) > 1:
        raise SystemExit(f"{slice_id} is {' and '.join(found)} — `check` names the one to rename; fix that first")
    text = names.read(found[0]) if found else None
    if text is None:
        return None
    fm, start, _ = parse_front_matter(text)
    return Item("slice", slice_id, int(slice_id.rsplit("-", 1)[1]), os.path.join(names.project.root, found[0]),
                None, fm or {}, text, start)


def claim(project: Project, slice_id: str, owner: str | None = None, switch: bool = True, planner: str | None = None) -> str:
    """`slice-open`'s first step: with `mint: main`, set `branch:` on the slice on the remote main branch —
    refused when someone holds it — then cut the branch from that commit. Returns the branch."""
    main = main_branch(project)
    shared = mint_mode(project) == "main"

    def refuse(s: Item | None, where: str):
        if s is None:
            raise SystemExit(f"no slice {slice_id}{where}")
        taken = holder(s)
        if taken:
            raise SystemExit(f"{slice_id} is taken: {taken}")
        branch = slice_branch(s)
        if git(project.root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}").returncode == 0:
            raise SystemExit(f"{slice_id} is taken: a branch `{branch}` exists here — someone opened it before "
                             f"claims, or a release left it. Delete it, or `link {slice_id} --branch {branch}`")
        if shared and git(project.root, "ls-remote", "--exit-code", "--heads", REMOTE, branch).returncode == 0:
            raise SystemExit(f"{slice_id} is taken: `{REMOTE}/{branch}` exists — someone is building it")
        return branch

    if shared and switch and git(project.root, "diff", "--quiet", "HEAD").returncode != 0:
        raise SystemExit("nothing written: this tree has uncommitted changes, and claim switches to a branch "
                         f"cut from {REMOTE}/{main} — commit or stash them, or pass --no-switch")
    if shared:
        def step(names: Names):
            s = slice_named(names, slice_id)
            branch = refuse(s, f" on {REMOTE}/{main} — merge the slices first")
            text = set_fields(s.text, {"branch": branch, **({"planned_by": planner} if planner else {}),
                                       **({"owner": owner} if owner else {})})
            return branch, f"docs(slice): claim {slice_id} for {branch}", {names.project.rel(s.doc): text}

        branch, start, _ = on_main(project, step)
    else:
        branch = refuse(slice_named(Names(project), slice_id), "")
        start = main if git(project.root, "rev-parse", "-q", "--verify", main).returncode == 0 else f"{REMOTE}/{main}"
    make = ["switch", "-q", "--no-track", "-c", branch, start] if switch else ["branch", "--no-track", branch, start]
    done = git(project.root, *make)
    if done.returncode != 0:
        raise SystemExit((f"{slice_id} is yours on {main} — do not claim it again — but " if shared else "")
                         + f"making `{branch}` failed: {last_line(done)}. Then: `git {' '.join(make[:1] + make[2:])}`")
    return branch


def release(project: Project, slice_id: str) -> str:
    """Give back a slice nobody is building: `planned` again, `branch:` empty — on the remote main
    branch with `mint: main`, in this tree otherwise. The branch itself is left for its owner."""
    main = main_branch(project)

    def free(names: Names):
        s = slice_named(names, slice_id)
        if s is None:
            raise SystemExit(f"no slice {slice_id}" + (f" on {REMOTE}/{main}" if names.commit else ""))
        if not claimed(s):
            raise SystemExit(f"{slice_id} is not held — " + (holder(s) or "planned, with no branch"))
        was = branch_of(s) or "no branch"
        text = set_fields(s.text, {"state": "planned", "branch": "", **({"planned_by": ""} if "planned_by" in s.fm else {})})
        return was, f"docs(slice): release {slice_id} from {was}", {names.project.rel(s.doc): text}

    if mint_mode(project) == "main":
        return on_main(project, free)[0]
    was, _, files = free(Names(project))
    for rel, text in files.items():
        write(os.path.join(project.root, rel), text)
    return was


# ---------------------------------------------------------------- pr-body

PR_BODY_MAX = 60_000    # bytes; past this nobody reads the rows, and GitHub refused a body of 633 KB (it kept one of 119 KB)
FOLDED_ROWS_MAX = 50    # rows a folded body still names one by one


def pr_body(project: Project, slice_id: str, base: str | None = None) -> str:
    """The slice file as the PR's body. One too long to read — a `--whole` falsify table runs to
    hundreds of rows — gives the table as counts and the rows a person must judge."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    lines = item.text.split("\n")
    start = next((i for i in range(item.body_start, len(lines)) if lines[i].strip() == "## Work order"), None)
    if start is None:
        raise SystemExit(f"{project.rel(item.doc)} has no `## Work order` section")
    body = re.sub(r"<!-- guide:.*?-->\n?", "", "\n".join(lines[start:]), flags=re.S)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    parent = f" · {item.parent.label}" if item.parent else ""
    head = f"**{item.label}**{parent} — `{project.rel(item.doc)}`\n\n"
    whole = f"{head}{reviewer_page(project, item, base)}{body}\n"
    rows = falsify_table(item)
    if len(whole.encode("utf-8")) <= PR_BODY_MAX or not rows:
        return whole
    note = (f"### Falsify\n\n- {len(rows)} rows, left out of a body too long to hold them: the counts are under "
            f"*For the reviewer*, the table in `{project.rel(item.doc)}`\n\n")
    body = re.sub(r"^### Falsify[ \t]*\n.*?(?=^#{2,3} |\Z)", lambda _m: note, body, flags=re.S | re.M).strip()
    return f"{head}{reviewer_page(project, item, base, fold=True)}{body}\n"


FRESH_CONTEXT = default("slices.fresh_context")   # `slices.fresh_context`: tokens of context above which a skill, or a slice's next step, starts in a fresh session


def fresh_context(project: Project) -> int:
    value = (project.config.get("slices") or {}).get("fresh_context", FRESH_CONTEXT)
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0 else 0


def session_context(project: Project) -> int | None:
    """Tokens of context this checkout's agent session carries, from its newest log — the session that
    made this call spoke last. None when no log is found."""
    try:
        transcript = session_log({"path": tree_top(project.root)}, project, time.time())
    except (OSError, ValueError):
        return None
    return transcript.context if transcript and transcript.context else None


def context_stop(project: Project, then: str) -> str | None:
    """The line that stops a session too big to go on in (`slices.fresh_context`), naming what to run
    after `/clear`; None when it is small enough, unmeasured, or the check is off."""
    limit = fresh_context(project)
    context = session_context(project) if limit else None
    if not context or context <= limit:
        return None
    return (f"this session carries {pace_tokens(context)} tokens of context, over `slices.fresh_context` "
            f"({pace_tokens(limit)}), and every request reads all of it again — stop here: [Run] `/clear`, "
            f"then `{then}`; the slice file holds everything it needs")


# ---------------------------------------------------------------- rigor (§25): level 0, light

RIGOR_LEVELS = (0, 1)   # 1 is spry as it was; 0 is light; 2–5 are a draft
LIGHT_DEFAULTS = defaults("slices.light", "max_lines", "never")


def rigor_of(project: Project, item: Item) -> int:
    """The level an item works at: its own `rigor:`, else the nearest one above it, else `rigor` in the
    config, else 1."""
    for node in [item] + item.ancestors():
        level = str(node.fm.get("rigor", "")).strip()
        if level in ("0", "1"):
            return int(level)
    level = project.config.get("rigor")
    return 0 if level == 0 and not isinstance(level, bool) else 1


def light_config(project: Project) -> dict:
    given = (project.config.get("slices") or {}).get("light")
    conf = {**LIGHT_DEFAULTS, "never": list(LIGHT_DEFAULTS["never"])}
    if isinstance(given, dict):
        lines = given.get("max_lines")
        if isinstance(lines, int) and not isinstance(lines, bool) and lines > 0:
            conf["max_lines"] = lines
        if isinstance(given.get("never"), list):
            conf["never"] = [str(g) for g in given["never"]]
    return conf


def light(project: Project, item: Item, base: str | None = None, head: str | None = None) -> tuple | None:
    """None for a slice at level 1. At level 0, (True, why) while it fits the light limits and
    (False, why) once it does not: a file its plan names or its branch changed is under
    `slices.light.never`, or the branch changed more code than `slices.light.max_lines`. The tool
    decides this, never the agent — light skips a reading, so its limits are not a judgement call."""
    if item.type != "slice" or rigor_of(project, item) != 0:
        return None
    conf = light_config(project)
    never = [glob_regex(g) for g in conf["never"]]
    paths, lines = set(plan_paths(item.text)), None
    if base and head and item.state != "planned":
        fork = git(project.root, "merge-base", base, head).stdout.strip()
        if fork:
            done = git(project.root, "diff", "--name-only", "--no-renames", "--relative", f"{fork}..{head}")
            paths |= {p for p in done.stdout.split("\n") if p.strip()}
            lines = span_lines(project, f"{fork}..{head}")[0]
    kept = sorted(p for p in paths if any(g.match(p) for g in never))
    if kept:
        return False, f"`{kept[0]}`" + (f" and {len(kept) - 1} more" if len(kept) > 1 else "") + " is under `slices.light.never`"
    if lines is not None and lines > conf["max_lines"]:
        return False, f"{lines} lines of code changed, over `slices.light.max_lines` ({conf['max_lines']})"
    return True, (f"{lines} lines of code changed, " if lines is not None else "") + f"`slices.light.max_lines` is {conf['max_lines']}"


def brief_rigor(project: Project, item: Item, skill: str, base: str | None, head: str | None) -> str:
    """What level 0 changes for the skill about to start — printed only for a slice at level 0."""
    state = light(project, item, base, head)
    if state is None:
        return ""
    fits, why = state
    conf = light_config(project)
    limits = (f"at most {conf['max_lines']} lines of code changed (`slices.light.max_lines`)"
              + (", and no file under `slices.light.never` (" + ", ".join(f"`{g}`" for g in conf["never"]) + ")" if conf["never"] else ""))
    if skill in ("slice-plan", "slice-open", "slice-build"):
        rows = ([f"- **Light (level 0):** no design review — skip *Plan* step 4 and write no `### Design review`. "
                 f"Everything else in the procedure holds, *When to stop and ask* first.",
                 f"- It stays light with {limits}. The tool measures both; past either, the close reviews it in full. "
                 f"A plan that needs more is not light: say so in the summary, and run step 4."]
                if fits else
                [f"- **Level 0 asked, not light:** {why}. The design review runs (*Plan* step 4), and the close reviews it in full."])
    else:
        rows = ([f"- **Light (level 0):** {why}. One reviewer reads the whole diff at step 5 — `spry.py step {item.id} "
                 f"--ranges` prints the one diff — not one for each step and one for the seams."]
                if fits else
                [f"- **No longer light:** {why}. Step 5 reviews it in full, one reviewer for each step and one for the seams. "
                 f"No design review was done: tell the seams reviewer, who also runs the four checks of *Plan* step 4."])
    return "## Rigor\n\n" + "\n".join(rows) + "\n"


BRIEF_SKILLS = ("slice-open", "slice-plan", "slice-build", "slice-close")


def brief(project: Project, slice_id: str, diff: bool = False, skill: str | None = None) -> str:
    """What a session or a reviewer needs of a slice, in one call: its work order with the criteria in
    words, and what the branch changed — the whole diff with `diff`. Without it, a session about to start
    `skill` is told when its context is better left behind (`slices.fresh_context`); with no skill named,
    the one the slice's state calls for."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    base = f"{REMOTE}/{main_branch(project)}"
    branch = str(item.fm.get("branch") or "")
    head = "HEAD" if not branch or current_branch(project) == branch else f"{REMOTE}/{branch}"
    known = git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode == 0
    out, named, stop = [], None if diff else skill, None
    if not diff:
        skill = skill or ("slice-close" if item.state in ("open", "closed") else "slice-open")
        stop = context_stop(project, f"/spry:{skill} {item.id}")
        if stop:
            out.append(f"! {stop}\n")
    if "## Work order" in item.text:
        out.append(pr_body(project, item.id, base if known else None))
    else:   # planned, its work order not written yet: the slice as /spry:slice left it, and what it covers
        page = reviewer_page(project, item, None)
        out.append(f"**{item.label}** — `{project.rel(item.doc)}`\n\n{page}" + "\n".join(item.text.split("\n")[item.body_start:]).strip() + "\n")
    if known:
        stat = git(project.root, "diff", "--stat", f"{base}...{head}").stdout.rstrip()
        out.append(f"## Changed since {base}\n\n" + (f"```\n{stat}\n```" if stat else "nothing yet") + "\n")
        if diff and stat:
            text = git(project.root, "diff", f"{base}...{head}", *generated_pathspec(project)).stdout.rstrip()
            left = generated_left_out(project, f"{base}...{head}")
            out.append(f"## Diff\n\n```diff\n{text}\n```\n" + (f"\n{left}\n" if left else ""))
    else:
        out.append(f"## Changed\n\n{base} is not known here — `git fetch`\n")
    if diff:   # a reviewer: the checks it runs, in the call that gave it the diff
        out.append("## Procedure\n\n" + proc_for(project, "review-slice", item))
    if named and not stop:
        rigor = brief_rigor(project, item, named, base if known else None, head)
        if rigor:
            out.append(rigor)
        if named in ("slice-plan", "slice-open"):
            out.append(brief_plan(project, item))
        if named == "slice-close" and known:
            out.append(brief_close(project, base))
        if named in ("slice-build", "slice-open"):
            out.append(brief_red_rules(project))
        out.append("## Procedure\n\n" + proc_for(project, named, item))
    return "\n".join(out)


def brief_plan(project: Project, item: Item) -> str:
    """What a session about to write a work order reads next, so it asks for none of it one file at a
    time: the slice's parent and that parent's feature, whole but for their generated blocks, and
    what the conflict check starts from (`related`)."""
    out, seen = [], set()
    feature = next((p for p in item.ancestors() if p.type == "feature"), None)
    for doc in (item.parent, feature):
        if doc is None or doc.id in seen:
            continue
        seen.add(doc.id)
        body = "\n".join(doc.text.split("\n")[doc.body_start:])
        body = re.sub(r"\n{3,}", "\n\n", strip_blocks(body)).strip()
        out.append(f"## {doc.type.capitalize()} — `{project.rel(doc.doc)}`\n\n````markdown\n{body}\n````\n")
    found = related(project, item.doc)
    out.append("## Related — the conflict check starts here\n\n" + re.sub(r"^## ", "### ", found, flags=re.M))
    return "\n".join(out)


RED_RULE_GATES, RED_RULE_RUNS, RED_RULE_ROWS = 400, 3, 6


def brief_red_rules(project: Project) -> str:
    """The rules that turned this project's checks red most often, from the newest gates in the step
    log — shown before any code is written, so the step's checks pass the first time. Empty until a
    rule has failed `RED_RULE_RUNS` gates: one failure teaches nothing."""
    try:
        lines = read(os.path.join(pace_home(project), "steps.jsonl")).split("\n")
    except OSError:
        return ""
    gates = []
    for line in reversed(lines):
        if '"gate"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("command") == "gate":
            gates.append(row)
            if len(gates) == RED_RULE_GATES:
                break
    runs: dict = {}
    for row in gates:
        for check, rules in (row.get("red") or {}).items():
            for rule in rules if isinstance(rules, dict) else {}:
                runs[(check, rule)] = runs.get((check, rule), 0) + 1
    top = sorted(((n, check, rule) for (check, rule), n in runs.items() if n >= RED_RULE_RUNS), reverse=True)[:RED_RULE_ROWS]
    if not top:
        return ""
    rows = [f"- {check} `{rule}` — {n} red gates" for n, check, rule in top]
    return (f"## Rules that failed the checks most\n\nIn this project's last {len(gates)} gates. Write to them, so the "
            "checks pass the first time:\n\n" + "\n".join(rows) + "\n")


def brief_close(project: Project, base: str) -> str:
    """The first facts of a close, so step 1 costs no call of its own: whether the tree is committed,
    and how far the main branch has moved since the branch left it (after a fetch; quiet offline)."""
    main = base.split("/", 1)[1]
    git(project.root, "fetch", "-q", REMOTE, main)
    dirty = [line for line in git(project.root, "status", "--porcelain").stdout.split("\n") if line.strip()]
    behind = git(project.root, "rev-list", "--count", f"HEAD..{base}").stdout.strip()
    rows = [f"- working tree: {len(dirty)} uncommitted file{'s' if len(dirty) != 1 else ''} — commit first" if dirty
            else "- working tree: committed",
            f"- `{base}` has {behind} commit{'s' if behind != '1' else ''} this branch lacks — `git rebase {base}`"
            if behind.isdigit() and int(behind) else f"- `{base}` has not moved: no rebase"]
    return "## Before the close\n\n" + "\n".join(rows) + "\n"


# ---------------------------------------------------------------- commands

def args_status(p):
    p.add_argument("id", nargs="?", help="only this item's branch")
    p.add_argument("--level", help="stop at this level, e.g. feature")
    p.add_argument("--all", action="store_true", help="every level, however long")


def cmd_status(project, args) -> int:
    if not args.id:
        print(upkeep_line(project) + "\n")
        patched = patch_status(project)
        if patched:
            print(patched + "\n")
    print(status(project, args.level, args.id, args.all))
    return 0


command("status", "done vs total at every level", args_status, cmd_status)


def args_work(p):
    p.add_argument("owner", help="a slice owner: a team.members name or GitHub login")
    p.add_argument("--since", required=True, help="first day, YYYY-MM-DD")
    p.add_argument("--until", help="last day, YYYY-MM-DD (default: today)")
    p.add_argument("--json", action="store_true", help="for /spry:work-report: with each file's path")


def cmd_work(project, args) -> int:
    report = work(project, args.owner, args.since, args.until or date.today().isoformat())
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else work_text(report))
    return 0


command("work", "what one person built in a date range: their closed slices under each story, task or bug",
        args_work, cmd_work)


def args_related(p):
    p.add_argument("file")


def cmd_related(project, args) -> int:
    print(related(project, args.file), end="")
    return 0


command("related", "conflict-check candidates for a document", args_related, cmd_related)


def args_link(p):
    p.add_argument("slice", metavar="item")
    p.add_argument("--branch")
    p.add_argument("--pr")
    p.add_argument("--issue", help="a plan item only: the GitHub issue it came from, added to `issues:`")
    p.add_argument("--owner", nargs="?", const="", help="who is building it: a team.members name or login; "
                                                        "bare, the person git says is at this clone")


def cmd_link(project, args) -> int:
    target = project.items.get(args.slice)
    if target is not None and target.type != "slice":
        if args.branch is not None or args.pr is not None or args.owner is not None or args.issue is None:
            print(f"{args.slice} is a {target.type}: only --issue N links one", file=sys.stderr)
            return 2
        print(project.rel(link_issue(project, args.slice, args.issue)))
        return 0
    fields = {k: getattr(args, k) for k in ("branch", "pr", "issue") if getattr(args, k) is not None}
    if args.owner is not None:
        fields["owner"] = resolve_owner(project, args.owner)
    print(project.rel(link_slice(project, args.slice, fields)))
    return 0


command("link", "set a slice's branch, pr or owner, or add a GitHub issue to a plan item's `issues:`",
        args_link, cmd_link)


def args_claim(p):
    p.add_argument("slice")
    p.add_argument("--owner", help="who will build it, when known: a team.members name or login (the claim names you as its planner)")
    p.add_argument("--no-switch", action="store_true", help="make the branch without switching to it (for a worktree)")


def cmd_claim(project, args) -> int:
    # Only `mint: main` writes the claim. It names who plans (§27) — resolve_owner refuses, before
    # anything is written, when no one resolves — and the builder only when `--owner` names one.
    shared = mint_mode(project) == "main"
    planner = resolve_owner(project, "") if shared else None
    owner = resolve_owner(project, args.owner) if shared and args.owner else None
    branch = claim(project, args.slice, owner, switch=not args.no_switch, planner=planner)
    print(f"{args.slice} claimed" + (f" by {planner}" if planner else "") + (f" for {owner} to build" if owner else "")
          + (f" on {main_branch(project)}" if mint_mode(project) == "main" else "")
          + f"; branch `{branch}`" + ("" if args.no_switch else ", checked out"))
    return 0


command("claim", "take a slice before opening it: on the main branch with `mint: main`, then cut its branch",
        args_claim, cmd_claim, needs="light")


def args_release(p):
    p.add_argument("slice")


def cmd_release(project, args) -> int:
    was = release(project, args.slice)
    print(f"{args.slice} released from `{was}` — planned again" + (
        f" on {main_branch(project)}; the branch is left for its owner to delete" if mint_mode(project) == "main"
        else "; commit it"))
    return 0


command("release", "give back a claimed slice nobody is building: planned again, branch cleared",
        args_release, cmd_release, needs="light")


def args_next(p):
    p.add_argument("type")


def cmd_next(project, args) -> int:
    print(next_id(project, args.type))
    return 0


command("next", "next free ID for a type", args_next, cmd_next)


def qa_ids(project: Project, story: Item) -> list:
    """Give each scenario of a story's checks.md that has no ID the next one: `### AC-1 · name`
    becomes `### TS-<story>-<n> · name`, its criteria moved to a `**Covers**` line. Names stay, so
    the check log's rows still read. Returns a line per scenario changed."""
    path = os.path.join(story.folder, "checks.md")
    if not os.path.isfile(native(path)):
        raise SystemExit(f"{story.id} has no checks.md — python3 spry/tool/spry.py new checks --parent {story.id} --title x")
    text = read(path)
    lines, number, said, inserts = text.split("\n"), story.id.split("-", 1)[-1], [], []
    scenarios = checks_scenarios(text, story.id)
    n = max((int(sc["id"].split("-")[2]) for sc in scenarios if sc["id"].split("-")[1:2] == [number]), default=0)
    for sc in scenarios:
        if sc["id"]:
            continue
        n += 1
        ident, was = f"TS-{number}-{n}", lines[sc["start"]].strip()
        lines[sc["start"]] = f"{HEADING.match(was).group(1)} {ident}" + (f" · {sc['name']}" if sc["name"] else "")
        covers = "**Covers** " + ", ".join(f"{o}/{a}" if o else a for o, a in sc["covers"])
        if sc["covers_line"] is not None:   # the heading's criteria join its Covers line; the rest of it stays
            at = sc["covers_line"]
            listed = re.search(r"\*\*Covers\*\*\s*([^·]*)", lines[at]).group(1)
            missing = [a for o, a in sc["covers"] if not o and not re.search(r"(?<![/\w])" + a + r"\b", listed)]
            if missing:
                lines[at] = re.sub(r"\*\*Covers\*\*\s*", lambda _m: "**Covers** " + ", ".join(missing) + ", ", lines[at], count=1)
        elif sc["meta_line"] is not None:
            lines[sc["meta_line"]] = covers + " · " + lines[sc["meta_line"]]
        else:
            inserts.append((sc["start"], covers))
        said.append(f"{ident} · {sc['name'] or '(no name)'} — was `{was}`")
    for at, covers in reversed(inserts):
        lines[at + 1:at + 1] = ["", covers]
    if said:
        write(path, "\n".join(lines))
    return said


def args_qa_id(p):
    p.add_argument("story", help="the story whose checks.md gets scenario IDs, e.g. S-12")


def cmd_qa_id(project, args) -> int:
    story = project.items.get(args.story)
    if story is None or story.type != "story":
        raise SystemExit(f"{args.story} is not a story")
    said = qa_ids(project, story)
    for line in said:
        print(line)
    print(f"{len(said)} scenario{'s' if len(said) != 1 else ''} given an ID" if said else "every scenario has an ID")
    return 0


command("qa-id", "give each scenario of a story's checks.md that has none its TS-<story>-<n> ID", args_qa_id, cmd_qa_id)


def args_new(p):
    p.add_argument("type", nargs="?")
    p.add_argument("--parent")
    p.add_argument("--title", action="append", help="repeat for several items of one type under one parent")
    p.add_argument("--batch", metavar="FILE", help="a JSON list of {type, title, parent, owner, key}, or - for stdin; "
                                                   "a parent may be the key of an earlier entry")
    p.add_argument("--owner")
    p.add_argument("--dependency", help="external: the service the behaviour belongs to")


def cmd_new(project, args) -> int:
    if args.batch:
        if args.type or args.title or args.parent or args.owner:
            print("--batch carries the type, title, parent and owner of each item — give nothing else", file=sys.stderr)
            return 2
        try:
            raw = json.loads(sys.stdin.read() if args.batch == "-" else read(args.batch))
        except (OSError, ValueError) as e:
            print(f"cannot read {args.batch}: {e}", file=sys.stderr)
            return 2
        paths = mint_batch(project, batch_entries(raw))
    elif not args.type or not args.title:
        print("new needs a type and --title, or --batch", file=sys.stderr)
        return 2
    elif args.type in DOCUMENT_KINDS:
        if len(args.title) > 1:
            print(f"a {args.type} is made one at a time — one --title", file=sys.stderr)
            return 2
        paths = [mint(project, args.type, args.parent, args.title[0], args.owner, dependency=args.dependency)]
    else:
        paths = mint_batch(project, [{"type": args.type, "title": t, "parent": args.parent, "owner": args.owner,
                                      "key": None} for t in args.title])
    print("\n".join(project.rel(p) for p in paths))
    return 0


command("new", "create items from their templates, with the next IDs, in the right folders",
        args_new, cmd_new, needs=lambda args: "plan" if args.type in DOCUMENT_KINDS else "light")


def args_brief(p):
    p.add_argument("slice")
    p.add_argument("--diff", action="store_true", help="for a reviewer: add the branch's whole diff and its part of reviewing.md, and leave out the context check (a reviewer is a fresh agent)")
    p.add_argument("--as", dest="skill", choices=BRIEF_SKILLS, help="the skill this session runs: the context check names it, and the brief ends with what it reads "
                   "before it starts — its procedure, and for a plan the parent, the feature and `related`; default: by the slice's state, and no procedure")


def cmd_brief(project, args) -> int:
    print(brief(project, args.slice, args.diff, args.skill), end="")
    return 0


command("brief", "a slice in one call: work order, criteria in words, files changed — and the diff, for a reviewer",
        args_brief, cmd_brief)


def args_pr_body(p):
    p.add_argument("slice")
    p.add_argument("--base", help="git ref the PR merges into, to show criteria the branch changed")


def cmd_pr_body(project, args) -> int:
    print(pr_body(project, args.slice, args.base), end="")
    return 0


command("pr-body", "a slice's work order and close summary, for its pull request", args_pr_body, cmd_pr_body)
# module: issues.py
# ---------------------------------------------------------------- GitHub issues: requests from outside the repository

# Anyone may ask for work in a GitHub issue; once it is agreed there, a plan item is written from it and
# names it in `issues:`. The issue then shows the stage the plan says — one `spry:` label, and a plain
# comment when the stage changes. spry never closes one: a person does, once it is tested.
ISSUE_STAGES = {
    "accepted": ("c5def5", "Taken into the plan; the details are being agreed"),
    "ready": ("1d76db", "Planned and ready to be built"),
    "in-progress": ("fbca04", "Being built"),
    "done": ("0e8a16", "Built and merged; tested before the issue is closed"),
    "declined": ("cfd3d7", "Not going ahead; the plan dropped it"),
}
ISSUE_LEAD = {
    "accepted": "**Taken into the plan.** The details are agreed next, before anything is built.",
    "ready": "**Ready to be built.** The details are agreed; it waits its turn.",
    "in-progress": "**Being built.**",
    "done": "**Built.** It is merged and reaches the test environment with the next deploy. "
            "Close this issue once it has been tested there.",
    "declined": "**Not going ahead.** The plan dropped it; the item says why. "
                "Close this issue once everyone has seen this.",
}
ISSUE_ROW = {"accepted": "being planned", "ready": "ready to be built", "in-progress": "being built",
             "done": "built", "declined": "dropped"}


def item_issues(item: Item) -> list:
    """The issue numbers a plan item names in `issues:`; anything that is not a number is left to `check`."""
    value = item.fm.get("issues")
    if item.type == "slice" or not isinstance(value, list):
        return []
    return [int(v.lstrip("#")) for v in value if v.lstrip("#").isdigit()]


def issues_problems(item: Item) -> list:
    value = item.fm["issues"]
    if item.type == "slice":
        return [(1, "a slice names no issue: put `issues:` on the story, bug or task it builds")]
    if not isinstance(value, list):
        return [(1, "`issues` must be a list of issue numbers: `issues: [42]`")]
    return [(1, f"`issues` names {v!r}, which is not an issue number") for v in value if not v.lstrip("#").isdigit()]


def item_stage(project: Project, item: Item) -> str:
    """Where one plan item stands, in the words an issue uses — derived, like everything else (§6)."""
    if gone(item):
        return "declined"
    if project.done(item):
        return "done"
    slices = project.descendants(item, "slice")
    if any((s.state in ("open", "closed") or claimed(s)) and not gone(s) for s in slices):
        return "in-progress"
    return "ready" if item.state == "ready" else "accepted"


def issue_stages(project: Project) -> dict:
    """{42: {"stage": "in-progress", "items": [(item, stage), …]}} for every issue a plan item names.
    Several items may name one issue: it is done when all of them are, and dropped ones do not count."""
    named = {}
    for item in project.items.values():
        for n in item_issues(item):
            named.setdefault(n, []).append(item)
    out = {}
    for n, items in sorted(named.items()):
        rows = [(i, item_stage(project, i)) for i in sorted(items, key=lambda i: natural_key(i.id))]
        live = [s for _, s in rows if s != "declined"]
        if not live:
            stage = "declined"
        elif all(s == "done" for s in live):
            stage = "done"
        elif any(s in ("in-progress", "done") for s in live):
            stage = "in-progress"
        elif all(s == "ready" for s in live):
            stage = "ready"
        else:
            stage = "accepted"
        out[n] = {"stage": stage, "items": rows}
    return out


def issue_comment(project: Project, entry: dict, repo: str | None) -> str:
    """The comment posted when an issue's stage changes: plain words, every item with its title and a link."""
    prefix, main = git_prefix(project.root), main_branch(project)
    lines = [ISSUE_LEAD[entry["stage"]], ""]
    for item, stage in entry["items"]:
        name = f"{item.id} {item.title}".strip()
        path = urllib.parse.quote(prefix + project.rel(item.doc))
        lines.append(f"- [{name}]({repo}/blob/{main}/{path}) — {ISSUE_ROW[stage]}" if repo
                     else f"- {name} — {ISSUE_ROW[stage]}")
    lines += ["", f"<sub>From spry: the label `spry:{entry['stage']}` shows where this stands. "
                  f"The plan is the record; a change asked for here is agreed with the team first.</sub>"]
    return "\n".join(lines) + "\n"


def gh_run(project: Project, *args: str, input: str | None = None) -> subprocess.CompletedProcess:
    try:
        # UTF-8 both ways, as `git` has: in a Windows code page a `→` in a body sent on stdin stops the
        # writer, and `gh … --body-file -` waits forever.
        return subprocess.run(["gh", *args], cwd=project.root, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", input=input, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(["gh", *args], 1, "", str(error))


def issue_states(project: Project, numbers: list) -> dict | None:
    """{n: {"state": "open", "title": …, "labels": [...]}} from one `gh api graphql` call per hundred numbers;
    a number the repository does not have maps to None, and None for the whole when gh cannot answer."""
    if not numbers:
        return {}
    if not shutil.which("gh"):
        return None
    found = {}
    for i in range(0, len(numbers), 100):
        fields = " ".join(f"n{n}: issue(number: {n}) {{ state title labels(first: 50) {{ nodes {{ name }} }} }}"
                          for n in numbers[i:i + 100])
        query = f"query($owner: String!, $name: String!) {{ repository(owner: $owner, name: $name) {{ {fields} }} }}"
        done = gh_run(project, "api", "graphql", "-F", "owner={owner}", "-F", "name={repo}", "-f", f"query={query}")
        try:  # a number it cannot find fails the call, with the rest of the answer still on stdout
            repo = (json.loads(done.stdout or "null") or {}).get("data", {}).get("repository")
        except (ValueError, AttributeError):
            repo = None
        if repo is None:
            return None
        for n in numbers[i:i + 100]:
            said = repo.get(f"n{n}")
            found[n] = said and {"state": str(said.get("state", "")).lower(), "title": said.get("title", ""),
                                 "labels": [x["name"] for x in (said.get("labels") or {}).get("nodes") or []]}
    return found


def issue_actions(stages: dict, current: dict) -> list:
    """What `--sync` does, worked out without touching GitHub: per open issue whose `spry:` label is not
    its stage, the label to add, the old ones to remove, and whether to comment (the stage changed).
    A closed issue is left alone — a person closed it; reopening it hands it back to spry."""
    out = []
    for n, entry in stages.items():
        said = current.get(n)
        want = f"spry:{entry['stage']}"
        if said is None:
            out.append({"n": n, "stage": entry["stage"], "skip": "no such issue in this repository"})
            continue
        if said["state"] != "open":
            continue
        have = [x for x in said["labels"] if x.startswith("spry:") and x[5:] in ISSUE_STAGES]
        if have == [want]:
            continue
        out.append({"n": n, "stage": entry["stage"], "add": want, "remove": [x for x in have if x != want],
                    "comment": want not in have, "was": ", ".join(have) or "no spry label"})
    return out


def ensure_issue_labels(project: Project) -> str | None:
    """Create the `spry:` stage labels the repository lacks. An error message, or None."""
    done = gh_run(project, "label", "list", "--limit", "500", "--json", "name")
    if done.returncode != 0:
        return done.stderr.strip() or "gh label list failed"
    have = {x["name"] for x in json.loads(done.stdout or "[]")}
    for stage, (color, description) in ISSUE_STAGES.items():
        if f"spry:{stage}" not in have:
            made = gh_run(project, "label", "create", f"spry:{stage}", "--color", color, "--description", description)
            if made.returncode != 0:
                return made.stderr.strip() or f"gh label create spry:{stage} failed"
    return None


def legacy_issues(project: Project, open_titles: dict | None = None) -> list:
    """[(slice, n)] — the issues made per slice before CH-52: each slice's own `issue:`, and an open issue
    titled `SL-<n> …` for a slice in the plan (`open_titles`, {n: title}) — a slice still on its branch
    has its `issue:` there, not here."""
    found = {int(str(s.fm["issue"]).lstrip("#")): s for s in project.of_type("slice")
             if str(s.fm.get("issue", "")).lstrip("#").isdigit()}
    for n, title in (open_titles or {}).items():
        m = re.match(re.escape(project.ids["slice"]) + r"-(\d+)\b", title)
        target = project.items.get(f"{project.ids['slice']}-{m.group(1)}") if m else None
        if target is not None and target.type == "slice":
            found.setdefault(n, target)
    return sorted(((s, n) for n, s in found.items()), key=lambda r: r[1])


def legacy_comment(item: Item) -> str:
    pr = f" Its pull request, #{item.fm['pr']}, has the details." if str(item.fm.get("pr", "")).isdigit() else ""
    state = {"closed": "is built and merged", "dropped": "was dropped"}.get(item.state, f"is {item.state or 'planned'}")
    return (f"spry no longer keeps an issue per slice; issues are now for requests, linked to the plan items they "
            f"asked for. {item.id} {item.title} {state}.{pr}\n")


def issues_command(project: Project, args) -> int:
    repo = github_url(project.root)
    if args.legacy:
        listed = gh_run(project, "issue", "list", "--state", "open", "--limit", "5000", "--json", "number,title")
        titles = {x["number"]: x["title"] for x in json.loads(listed.stdout or "[]")} if listed.returncode == 0 else {}
        rows = legacy_issues(project, titles)
        states = issue_states(project, [n for _, n in rows])
        if states is None:
            print("gh could not answer — run `gh auth status`", file=sys.stderr)
            return 1
        still = [(s, n) for s, n in rows if (states.get(n) or {}).get("state") == "open"]
        for s, n in still:
            if args.close:
                reason = "completed" if s.state == "closed" else "not planned"
                done = gh_run(project, "issue", "close", str(n), "--reason", reason, "--comment", legacy_comment(s))
                if done.returncode != 0:
                    print(f"#{n}: {done.stderr.strip() or 'gh issue close failed'}", file=sys.stderr)
                    return 1
                print(f"closed #{n} ({reason}) — {s.label} is {s.state}")
            else:
                print(f"#{n} open — {s.label} is {s.state}")
        print(f"{len(still)} of {len(rows)} slice issue{'s' if len(rows) != 1 else ''} "
              f"{'closed now' if args.close else 'still open'}")
        return 0

    stages = issue_stages(project)
    current = {} if args.offline else issue_states(project, list(stages))
    if current is None:
        print("gh could not answer — run `gh auth status`, or pass --offline", file=sys.stderr)
        return 1
    actions = [] if args.offline else issue_actions(stages, current)
    if args.sync and not args.dry_run and any("add" in a for a in actions):
        error = ensure_issue_labels(project)
        if error:
            print(error, file=sys.stderr)
            return 1
        for a in [a for a in actions if "add" in a]:
            edit = ["issue", "edit", str(a["n"]), "--add-label", a["add"]]
            edit += ["--remove-label", ",".join(a["remove"])] if a["remove"] else []
            done = gh_run(project, *edit)
            if done.returncode == 0 and a["comment"]:
                done = gh_run(project, "issue", "comment", str(a["n"]), "--body-file", "-",
                              input=issue_comment(project, stages[a["n"]], repo))
            if done.returncode != 0:
                print(f"#{a['n']}: {done.stderr.strip() or 'gh failed'}", file=sys.stderr)
                return 1
    if args.json:
        by_n = {a["n"]: a for a in actions}
        print(json.dumps([{"issue": n, "stage": e["stage"], "state": (current.get(n) or {}).get("state"),
                           "items": [{"id": i.id, "title": i.title, "stage": st, "path": project.rel(i.doc)}
                                     for i, st in e["items"]],
                           "change": by_n.get(n)} for n, e in stages.items()], indent=2))
        return 0
    by_n = {a["n"]: a for a in actions}
    for n, entry in stages.items():
        items = ", ".join(f"{i.label} ({st})" if len(entry["items"]) > 1 else i.label for i, st in entry["items"])
        said = current.get(n) if current else None
        a = by_n.get(n)
        if args.offline:
            note = ""
        elif a and "skip" in a:
            note = f" — {a['skip']}"
        elif said and said["state"] != "open":
            note = f" — {said['state']}, left alone"
        elif a:
            verb = "would set" if args.dry_run or not args.sync else "set"
            note = f" — {verb} spry:{a['stage']} (was {a['was']}){'; comment' if a['comment'] else ''}"
        else:
            note = ""
        print(f"#{n} {entry['stage']}: {items}{note}")
    if not stages:
        print("no plan item names an issue — `link <item> --issue N` names one")
    elif not args.offline and not args.sync:
        late = sum(1 for a in actions if "add" in a)
        print(f"{late} issue{'s' if late != 1 else ''} out of step" + (" — `issues --sync` brings them up to date" if late else ""))
    return 0


def folded_falsify(rows: list) -> list:
    """The rows not caught, for a body too long to name each: those the base branch misses too as one
    count, then the others, up to FOLDED_ROWS_MAX."""
    same = re.compile(r"survived — (?:survived at \S+ too|" + NOTHING_LOST_ROW.pattern + r")")
    results = [(r[0], r[-1].strip()) for r in rows if r[-1].strip().lower() != "caught"]
    judge = [(control, result) for control, result in results if not same.fullmatch(result)]
    out = []
    if len(results) > len(judge):
        out.append(f"  - {len(results) - len(judge)} survived on the base branch too: this branch lost nothing there")
    out += [f"  - `{control}` — {result}" for control, result in judge[:FOLDED_ROWS_MAX]]
    if len(judge) > FOLDED_ROWS_MAX:
        out.append(f"  - and {len(judge) - FOLDED_ROWS_MAX} more not caught, in the slice file")
    return out


def reviewer_page(project: Project, item: Item, base: str | None, fold: bool = False) -> str:
    """What a person must judge, on one screen: the criteria in words, what changed in them, what
    falsify could not show, and what QA checks by hand. Everything else is the work order below."""
    story = item.parent if item.parent and item.parent.type == "story" else None
    out = []
    if story:
        texts = ac_texts(story.text)
        for ac in item.fm.get("covers") or []:
            ref = f"{story.id}/{ac}"
            proven = len(project.tests.get(ref, []))
            state = f"{proven} test{'s' if proven != 1 else ''}" if proven else "**no test yet**"
            out.append(f"- `{ref}` — {texts.get(ac, '?').replace(' | ', ' · ')} — {state}")
    if base and git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode == 0:
        for st, ac, old, new in criteria_edits(project, base):
            out.append(f"- **Changed:** `{st.id}/{ac}` \"{old}\" → " + (f"\"{new}\"" if new is not None else "removed"))
    steps = [st for st in slice_steps(item.text) if st["n"]]
    if len(steps) > 1:
        shas = {}
        if base and git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode == 0:
            try:
                shas = {n: sha for n, sha, *_ in step_ranges(project, item, base)}
            except PlanError:
                shas = {}
        out.append(f"- **Built in {len(steps)} steps**, one commit each — review them commit by commit:")
        out += [f"  {st['n']}. " + (f"`{shas[st['n']][:7]}` " if st["n"] in shas else "") + st["title"] +
                " — " + (", ".join(st["covers"] or []) or "prepares") for st in steps]
    rows = falsify_table(item)
    if rows:
        caught = sum(1 for r in rows if r[-1].strip().lower() == "caught")
        out.append(f"- **Falsify:** {caught} of {len(rows)} caught")
        out += folded_falsify(rows) if fold else [
            f"  - `{r[0]}` — {r[-1].strip()}" for r in rows if r[-1].strip().lower() != "caught"]
    if story:
        manual = [f"`{story.id}/{ac}`" for ac in item.fm.get("covers") or []
                  if not project.tests.get(f"{story.id}/{ac}")]
        if manual and rows:
            out.append("- **QA checks by hand:** " + ", ".join(manual))
    return "## For the reviewer\n\n" + "\n".join(out) + "\n\n" if out else ""


# ---------------------------------------------------------------- commands

def args_issues(p):
    p.add_argument("--sync", action="store_true", help="set each open issue's spry: label, and comment when its stage changes")
    p.add_argument("--dry-run", action="store_true", help="with --sync: say what would change, change nothing")
    p.add_argument("--offline", action="store_true", help="do not ask gh: the stages from the plan alone")
    p.add_argument("--json", action="store_true")
    p.add_argument("--legacy", action="store_true", help="issues spry once made one per slice that are still open")
    p.add_argument("--close", action="store_true", help="with --legacy: close them, each with a comment")


def cmd_issues(project, args) -> int:
    return issues_command(project, args)


command("issues", "the GitHub issues plan items came from, and the stage each is at", args_issues, cmd_issues)
# module: falsify.py
# ---------------------------------------------------------------- falsify

class PlanError(Exception):
    pass


class Interrupted(KeyboardInterrupt):
    """Ctrl-C or SIGTERM in the middle of a falsify run: `results` holds what finished — None for a
    control that did not — so they are recorded before the run exits."""

    def __init__(self, results: list):
        super().__init__()
        self.results = results


@contextlib.contextmanager
def term_as_interrupt():
    """SIGTERM, as Ctrl-C: every file is restored on the way out, and what finished is kept."""
    previous = signal.getsignal(signal.SIGTERM)

    def interrupt(*_):
        raise KeyboardInterrupt()

    signal.signal(signal.SIGTERM, interrupt)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)


def git(root: str, *args: str, input: str | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    if input is not None:  # as bytes: a text pipe turns "\n" into "\r\n" on Windows, and the blob with it
        done = subprocess.run(["git", "-C", root, *args], capture_output=True, input=input.encode("utf-8"), env=env)
        return subprocess.CompletedProcess(done.args, done.returncode, done.stdout.decode("utf-8", "replace"),
                                           done.stderr.decode("utf-8", "replace"))
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env)


def git_prefix(root: str) -> str:
    """Where `root` sits inside its git repository, as `a/b/` — empty at the top."""
    done = git(root, "rev-parse", "--show-prefix")
    return done.stdout.strip() if done.returncode == 0 else ""


def git_clean(root: str, rel: str) -> bool:
    done = git(root, "status", "--porcelain", "--", rel)
    return done.returncode == 0 and not done.stdout.strip()


def in_line_endings(data: bytes, snippet: str) -> str:
    return snippet.replace("\r\n", "\n").replace("\n", "\r\n") if b"\r\n" in data else snippet


WARM_TRIALS = ("fresh-by-run", "map")


def warm_trials(project: Project) -> set:
    """`falsify.experimental`: the warm runner's trials this project turned on (CH-167, CH-168). Each is
    off unless named, and taking its name out puts the run back as it was."""
    given = project.config.get("falsify", {}).get("experimental") or []
    if not isinstance(given, list) or any(t not in WARM_TRIALS for t in given):
        raise PlanError(f"falsify.experimental lists warm-runner trials, of {', '.join(WARM_TRIALS)}: {json.dumps(given)}")
    return set(given)


def runners(project: Project) -> list:
    warm_trials(project)
    table = project.config.get("falsify", {}).get("runners") or []
    if not table:
        raise PlanError("spry.config.json has no falsify.runners — say how to run a list of test files")
    for runner in table:
        command = str(runner.get("command") or "")
        if "{files}" not in command:
            raise PlanError("a falsify runner's command needs `{files}`: " + json.dumps(runner))
        for key in ("coverage", "coverage_named"):
            if runner.get(key) and re.search(r"<[a-z][a-z ,/-]*>", str(runner[key])):
                raise PlanError(f"a falsify runner's `{key}` is still the template's placeholder: " + str(runner[key]))
        named = runner.get("named")
        if named and not ("{files}" in str(named) and "{names}" in str(named)):
            raise PlanError("a falsify runner's `named` runs named tests: it needs `{files}` and `{names}`: " + json.dumps(runner))
        if re.search(r"<[a-z][a-z ,/-]*>", command):
            raise PlanError("a falsify runner is still the template's placeholder: " + command)
        warm = runner.get("warm")
        if warm is not None and not isinstance(warm, str):
            raise PlanError("a falsify runner's `warm` is a command that starts a warm runner, or \"\" for none: " + json.dumps(runner))
        if warm and ("{files}" in warm or "{names}" in warm):
            raise PlanError("a falsify runner's `warm` starts a driver, which is sent the files itself — no `{files}` or "
                            "`{names}`: " + json.dumps(runner))
        try:
            re.compile(str(runner.get("failed") or ""))
        except re.error as e:
            raise PlanError(f"a falsify runner's `failed` is not a pattern ({e}): " + json.dumps(runner))
    return table


def runner_cwd(project: Project, runner: dict, rel: str) -> str:
    """The folder a runner runs in for this test file: the project root, or its nearest package."""
    if runner.get("cwd") != "package":
        return project.root
    folder = os.path.dirname(os.path.join(project.root, rel))
    while os.path.abspath(folder).startswith(project.root):
        if any(os.path.isfile(native(os.path.join(folder, m))) for m in PACKAGE_MARKERS):
            return folder
        if os.path.abspath(folder) == project.root:
            break
        folder = os.path.dirname(folder)
    return project.root


def group_files(project: Project, files) -> dict:
    """{(runner index, cwd): [rel paths]} — the first runner whose `match` takes each file."""
    table = runners(project)
    groups: dict = {}
    for rel in sorted(set(files)):
        index = next((i for i, r in enumerate(table) if any(glob_regex(g).match(rel) for g in r.get("match", ["**"]))), None)
        if index is None:
            raise PlanError(f"no falsify runner matches {rel}")
        groups.setdefault((index, runner_cwd(project, table[index], rel)), []).append(rel)
    return groups


def load_plan(project: Project, path: str) -> list:
    try:
        plan = json.loads(read(path))
    except (OSError, json.JSONDecodeError) as e:
        raise PlanError(f"cannot read the plan {path}: {e}")
    if not isinstance(plan, list) or not plan:
        raise PlanError("a plan is a non-empty JSON list of controls")
    for n, entry in enumerate(plan, 1):
        where = f"control {n} ({entry.get('control', '?')})" if isinstance(entry, dict) else f"control {n}"
        if not isinstance(entry, dict):
            raise PlanError(f"{where} is not an object")
        for key in ("control", "file", "find", "expect"):
            if not entry.get(key):
                raise PlanError(f"{where} has no `{key}`")
        if entry.get("mutation") == WRITE_ONE or ("with" in entry and entry["with"] is None):
            raise PlanError(f"{where}: no mutation yet — deleting the line would not parse. Set `with` to what the "
                            "line becomes with the control gone, and `mutation` to a few words saying so")
        entry.setdefault("with", "")
        if entry["find"] == entry["with"]:
            raise PlanError(f"{where}: `find` equals `with` — nothing would change")
        target = os.path.join(project.root, entry["file"])
        if not os.path.isfile(native(target)):
            raise PlanError(f"{where}: no file {entry['file']}")
        if not git_clean(project.root, entry["file"]):
            raise PlanError(f"{where}: {entry['file']} has uncommitted changes — commit first; restoring would lose them")
        with open(native(target), "rb") as handle:
            data = handle.read()
        count = data.decode("utf-8").count(in_line_endings(data, entry["find"]))
        if count != 1:
            raise PlanError(f"{where}: `find` occurs {count} times in {entry['file']} — it must occur exactly once")
        if not isinstance(entry["expect"], list):
            raise PlanError(f"{where}: `expect` must be a list such as [\"S-1/AC-2\"], [\"B-4\"] or [\"T-7\"]")
        cited = set()
        for ref in entry["expect"]:
            cited |= {path for path, _, _ in expected_tests(project, ref, where)}
        if entry.get("files"):
            entry["files"] = [posixpath.normpath(f.replace("\\", "/")) for f in entry["files"]]
        if "names" in entry and not (isinstance(entry["names"], list) and all(isinstance(n, str) and n for n in entry["names"])):
            raise PlanError(f"{where}: `names` is a list of test names, run first by a runner's `named` command")
        cited = sorted(cited)
        if not cited:
            loose = sorted({f"{path}:{line}" for path, line, ref in project.item_unproving if ref in entry["expect"]})
            hint = f" (cited only outside a test's name: {', '.join(loose[:3])})" if loose else ""
            raise PlanError(f"{where}: no test cites {', '.join(entry['expect'])} — nothing could notice{hint}; "
                            "put the ID in a test's name, or name the test file that guards it")
        # `files: []` is the draft's word that no test citing `expect` names the source file: nothing is run
        entry["_unnamed"] = entry.get("files") == []
        chosen = [] if entry["_unnamed"] else entry.get("files") or cited
        stray = sorted(set(chosen) - set(cited))
        if stray:
            raise PlanError(f"{where}: {', '.join(stray)} cites none of {', '.join(entry['expect'])}")
        entry["_tests"] = chosen
    return plan


def expected_tests(project: Project, ref: str, where: str) -> list:
    """The tests one `expect` names: a criterion's (`S-1/AC-2`), a bug's or a task's (`B-4`, `T-7`) —
    by the ID in a test's name — or one test file by its path, for a guard a test already covers."""
    if re.fullmatch(re.escape(project.ids["story"]) + r"-\d+/AC-\d+", ref):
        return project.tests.get(ref, [])
    item = project.items.get(ref)
    if item is not None and item.type in ("bug", "task"):
        return project.item_tests.get(ref, [])
    rel = posixpath.normpath(ref.replace("\\", "/"))
    if os.path.isfile(native(os.path.join(project.root, rel))):
        parts = rel.split("/")
        # Only where the test scan looks: a path outside the project, or in `spry/`, a dot-folder or
        # installed dependencies, would run code a worktree never mutated — a false `survived`.
        if (posixpath.isabs(rel) or ntpath.splitdrive(rel)[0] or parts[0] in ("..", "spry")
                or any(p.startswith(".") or p in SKIP_DIRS for p in parts[:-1])):
            raise PlanError(f"{where}: `expect` names {ref}, which is not a test file inside the project")
        if not (any(g.match(rel) for g in project._test_globs()) and EXPECT_FILE_NAME.match(parts[-1])):
            raise PlanError(f"{where}: `expect` names {ref}, which is not named as a test file "
                            "(tests.match, and test_*.py, *_test.*, *.test.* or *.spec.*)")
        return [(rel, 0, "")]
    raise PlanError(f"{where}: `expect` names {ref}, which is not a criterion, a bug, a task or a test file")


def runner_command(project: Project, runner: dict, cwd: str, files: list, root: str | None = None,
                   names=None) -> str:
    """The runner's command for these test files, each relative to `cwd`; with `names`, its `named`
    command, which runs only the tests so named."""
    base = root or project.root
    # `/` on every platform: test runners take it on Windows, and a `\` would need quoting
    rels = [os.path.relpath(os.path.join(base, f), cwd).replace(os.sep, "/") for f in files]
    return fill_command(runner["named"] if names else runner["command"], rels, names or None)


ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_failed(runner: dict, output: str) -> bool:
    """Did a test fail, by the runner's own report? A non-zero exit alone says only that something did."""
    text = ANSI.sub("", output)
    if runner.get("failed"):
        return bool(re.search(runner["failed"], text, re.MULTILINE))
    if any(re.search(p, text, re.MULTILINE) for p in BROKEN_PATTERNS):
        return False
    return any(re.search(p, text, re.MULTILINE) for p in FAILED_PATTERNS)


LOCK_ENV = "SPRY_LOCK_HELD"
LOCK_POLL = 1.0
LOCK_BYTE = 1 << 30  # Windows locks a byte, and a locked byte cannot be read: far past what the holder writes
LOCK_WAITED = [0.0]  # seconds this process spent waiting, for the step log


def lock_config(project: Project) -> dict | None:
    """`checks.lock` as {"slots": n, "long": minutes or None}, or None when off. `true` is one slot;
    `{"slots": 2, "long": 5}` is two, and a run of five minutes or more — or of no known time — takes
    only the first, so one long run never holds up a short one and two long ones never run together.
    On by default (CH-175): `"slots": "auto"` sizes it to the machine (`machine_slots`)."""
    on = (project.config.get("checks") or {}).get("lock", default("checks.lock"))
    if on is False:
        return None
    if on is True:
        return {"slots": 1, "long": None}
    if isinstance(on, dict) and set(on) <= {"slots", "long"}:
        slots, long = on.get("slots", default("checks.lock.slots")), on.get("long")
        if slots == "auto":
            slots = machine_slots()
        if (isinstance(slots, int) and not isinstance(slots, bool) and slots >= 1
                and (long is None or isinstance(long, (int, float)) and not isinstance(long, bool) and long > 0)):
            return {"slots": slots, "long": float(long) if long is not None else None}
    raise SystemExit(f"spry.config.json: checks.lock is `{json.dumps(on)}` — use true, false, or "
                     "{\"slots\": 2 or \"auto\", \"long\": <minutes>}")


def machine_memory() -> float | None:
    """The machine's memory in GiB, or None where the system cannot say."""
    try:
        if os.name == "nt":
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                            ("free", ctypes.c_ulonglong), ("page_total", ctypes.c_ulonglong),
                            ("page_free", ctypes.c_ulonglong), ("virtual_total", ctypes.c_ulonglong),
                            ("virtual_free", ctypes.c_ulonglong), ("extended", ctypes.c_ulonglong)]
            status = Status(length=ctypes.sizeof(Status))
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return None
            return status.total / 2 ** 30
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
    except (OSError, ValueError, AttributeError):
        return None


def machine_slots(cpus: int | None = None, memory: float | None = None) -> int:
    """Heavy runs this machine takes at once: one for every 4 cores and every 8 GiB, the fewer of the
    two, from 1 to 4. A test run wants both: cores for its workers, memory for its databases."""
    cpus = cpus if cpus is not None else os.cpu_count() or 1
    memory = memory if memory is not None else machine_memory()
    fit = cpus // 4 if memory is None else min(cpus // 4, int(memory // 8))
    return max(1, min(4, fit))


def lock_path(project: Project) -> str | None:
    """The file `gate` and `falsify run` lock while they run — the first slot's — or None with
    `checks.lock` off. By default one file per clone, named after its common git directory, so every
    worktree shares it."""
    if lock_config(project) is None:
        return None
    given = str((project.config.get("checks") or {}).get("lock_path") or "")
    if given:
        return os.path.abspath(os.path.join(project.root, os.path.expanduser(given)))
    done = git(project.root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    common = done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else project.root
    key = hashlib.sha1(os.path.realpath(common).encode("utf-8")).hexdigest()[:12]
    return os.path.join(tempfile.gettempdir(), f"spry-{key}.lock")


def lock_paths(project: Project) -> list:
    """Every slot's file, the first slot's first: `x.lock`, then `x.lock.2`, `x.lock.3` …"""
    conf, first = lock_config(project), lock_path(project)
    return [] if first is None else [first] + [f"{first}.{n}" for n in range(2, conf["slots"] + 1)]


def lock_try(handle) -> bool:
    """Take the lock without waiting. The system holds it, so it goes when the process dies."""
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(LOCK_BYTE)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def lock_holder(path: str) -> str:
    """Who holds the lock and for how long, as the holder wrote it."""
    try:
        with open(native(path), encoding="utf-8") as handle:
            held = json.loads(handle.read(4096))
        return (f"{held['what']} in {held['root']} (pid {held['pid']}) has held it for "
                f"{pace_time(max(0.0, time.time() - float(held['at'])))}")
    except (OSError, ValueError, KeyError, TypeError):
        return f"another run holds {path}"


@contextlib.contextmanager
def heavy_lock(project: Project, what: str, say=print, seconds: float | None = None):
    """A heavy run: shown in `.spry/runs/` while it lasts (`run_shown`), and one at a time on this
    machine (`lock_slot`). Yields the seconds waited."""
    with run_shown(project, what, seconds):
        with lock_slot(project, what, say, seconds) as waited:
            yield waited


@contextlib.contextmanager
def lock_slot(project: Project, what: str, say=print, seconds: float | None = None):
    """One heavy run at a time on this machine (`checks.lock`): wait for a slot, hold it for the
    body, yield the seconds waited. `seconds` is the run's usual time, None when unknown; with
    `long` set, a run that long or of unknown time takes only the first slot, a shorter one any.
    `SPRY_LOCK_HELD` in the environment means a caller holds it — a gate a test command starts, a
    wrapper script — so the body runs directly."""
    paths = [] if os.environ.get(LOCK_ENV) else lock_paths(project)
    if not paths:
        yield 0.0
        return
    limit, slots = lock_config(project)["long"], len(paths)
    if limit is not None and len(paths) > 1 and (seconds is None or seconds >= limit * 60):
        why = f"about {duration(seconds)}" if seconds is not None else "no usual time yet"
        paths, kind = paths[:1], f"a long run ({why}) takes only the first slot — "
    else:
        kind = ""
    os.makedirs(native(os.path.dirname(paths[0])), exist_ok=True)
    handles = [os.fdopen(os.open(native(p), os.O_RDWR | os.O_CREAT, 0o666), "r+", encoding="utf-8") for p in paths]
    started, told, handle, path = time.time(), False, None, None
    me = {"pid": os.getpid(), "waiting_since": round(started, 1)}
    run_note(slots=slots, may_take=len(paths))
    try:
        while handle is None:
            ahead = queue_ahead(project, me)
            for n, (h, p) in enumerate(zip(handles, paths)):
                # In turn (CH-178): a slot goes to the run waiting longest that may take it.
                if any(n < may_take(w) for w in ahead):
                    continue
                if lock_try(h):
                    handle, path = h, p
                    run_note(slot=n + 1)
                    break
            else:
                if not told:
                    holders = '; '.join(lock_holder(p) for p in paths)
                    place = len(ahead) + 1
                    say(f"– waiting for the lock: {kind}" + (f"{ordinal(place)} in line; " if place > 1 else "") + holders)
                    run_note(waiting=holders, waiting_since=me["waiting_since"])
                    told = True
                else:
                    run_note()   # still polling: a waiter whose file stops moving loses its place (`queue_ahead`)
                time.sleep(LOCK_POLL)
        for h in handles:
            if h is not handle:
                h.close()
        waited = time.time() - started if told else 0.0   # taken at the first try: no wait, whatever the set-up took
        LOCK_WAITED[0] += waited
        if told:
            say(f"– the lock is free after {pace_time(waited)}")
            run_note(waiting=None, waiting_since=None, left=seconds)
        handle.seek(0)
        handle.truncate()
        handle.write(json.dumps({"pid": os.getpid(), "what": what, "root": project.root, "at": round(time.time(), 1)}))
        handle.flush()
        os.environ[LOCK_ENV] = path
        try:
            yield waited
        finally:
            os.environ.pop(LOCK_ENV, None)
            try:
                handle.seek(0)
                handle.truncate()
                handle.flush()
            except OSError:
                pass
    finally:
        for h in handles:
            if not h.closed:
                h.close()  # closing the file gives the lock back


QUEUE_STALE = 15  # seconds: a waiter that has not touched its file for this long is not polling (stopped, hung)


def may_take(row: dict) -> int:
    """How many slots, from the first, a waiting run may take. A file without it — an older spry's —
    counts as the first slot only: it then holds back no slot it might never take."""
    n = row.get("may_take")
    return n if isinstance(n, int) and not isinstance(n, bool) and n >= 1 else 1


def queue_ahead(project: Project, me: dict, now: float | None = None) -> list:
    """The runs waiting for the lock in this clone that came before `me` ({"pid", "waiting_since"}),
    from their files in `.spry/runs/` — the order the lock hands out its slots in. A waiter that has
    stopped polling (Ctrl-Z, a hang: its file older than `QUEUE_STALE`) is passed over, so it never
    holds back a free slot."""
    key, now = (me["waiting_since"], me["pid"]), time.time() if now is None else now
    return [r for r in live_runs(project) if r.get("waiting") and r.get("pid") != me["pid"]
            and now - float(r.get("at") or 0) <= QUEUE_STALE
            and (float(r.get("waiting_since") or 0), r.get("pid") or 0) < key]


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


# ---------------------------------------------------------------- runs

RUN = [None]          # this process's heavy run: {"path": its file, "row": what the file says}
RUN_STALE = 24 * 3600  # a file this old is a run that died without cleaning up, whatever its pid says
STATUSLINE_REFRESH = 5  # seconds between Claude Code's reruns of the status line, so it moves during a wait


def runs_dir(project: Project) -> str:
    return os.path.join(pace_root(project), ".spry", "runs")


@contextlib.contextmanager
def run_shown(project: Project, what: str, seconds: float | None = None):
    """While a heavy run lasts, `.spry/runs/<pid>.json` at the clone's main checkout says what it is,
    where, its step and about how long is left — for `spry.py runs` and the status line. Written when
    something changes, never on a timer: a reader works out the time since. Nested runs (`merge-ready`'s
    gate, a falsify estimate inside a run) keep the outer file. Never fails the run."""
    if RUN[0] is not None:
        yield
        return
    now = round(time.time(), 1)
    try:
        branch = git(project.root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        path = os.path.join(runs_dir(project), f"{os.getpid()}.json")
    except (OSError, subprocess.SubprocessError):
        yield
        return
    RUN[0] = {"path": path, "row": {"pid": os.getpid(), "what": what, "root": project.root, "branch": branch,
                                    "started": now, "at": now, "left": seconds, "after": None}}
    run_note()
    try:
        yield
    finally:
        RUN[0] = None
        with contextlib.suppress(OSError):
            os.remove(native(path))


def run_note(**fields) -> None:
    """Change what this process's run file says: `step`, `k` of `n`, `left` (seconds, from now, or
    None), `after` (seconds the steps after this one need), `waiting` (who holds the lock)."""
    run = RUN[0]
    if run is None:
        return
    run["row"].update(fields, at=round(time.time(), 1))
    try:
        os.makedirs(native(os.path.dirname(run["path"])), exist_ok=True)
        part = run["path"] + ".part"
        write(part, json.dumps(run["row"]) + "\n")
        os.replace(native(part), native(run["path"]))
    except OSError:
        pass


def run_control_done() -> None:
    """One more falsify control finished: count it, and what is left from the usual time of one."""
    run = RUN[0]
    if run is None:
        return
    row = run["row"]
    k, n, each, jobs = row.get("k", 0) + 1, row.get("n") or 0, row.get("each"), row.get("jobs") or 1
    run_note(k=k, left=each * max(0, n - k) / jobs if each else None)


def live_runs(project: Project) -> list:
    """The clone's heavy runs, oldest first. A file whose process is gone is removed."""
    folder, out, now = runs_dir(project), [], time.time()
    try:
        names = sorted(os.listdir(native(folder)))
    except OSError:
        return []
    for name in names:
        if not name.endswith(".json"):
            continue
        path = os.path.join(folder, name)
        try:
            row = json.loads(read(path))
        except (OSError, ValueError):
            continue
        if not isinstance(row, dict) or not pid_alive(row.get("pid")) or now - float(row.get("at") or 0) > RUN_STALE:
            with contextlib.suppress(OSError):
                os.remove(native(path))
            continue
        out.append(row)
    return sorted(out, key=lambda r: r.get("started") or 0)


def run_who(row: dict) -> str:
    """`SL-821` for a slice's branch, else the branch."""
    branch = str(row.get("branch") or "")
    found = re.match(r"(?i)sl-(\d+)", branch)
    return f"SL-{found.group(1)}" if found else branch[:30] or "?"


def run_left(row: dict, now: float) -> float | None:
    """Seconds a running run still needs, by its file; None when it has no estimate."""
    left = row.get("left")
    return max(0.0, left - (now - float(row.get("at") or now))) if isinstance(left, (int, float)) else None


def queue_place(row: dict, rows: list, now: float) -> tuple:
    """A waiting run's (place in line, seconds until it starts or None). The start is worked out as the
    lock would hand out its slots: each run ahead, in turn, takes the slot that frees first among those
    it may take, and holds it for its usual time. Unknown as soon as one time on the way is."""
    slots = int(row.get("slots") or 1)
    me = (float(row.get("waiting_since") or 0), row.get("pid") or 0)
    ahead = sorted((r for r in rows if r.get("waiting") and r is not row and r.get("pid") != row.get("pid")
                    and now - float(r.get("at") or 0) <= QUEUE_STALE
                    and (float(r.get("waiting_since") or 0), r.get("pid") or 0) < me),
                   key=lambda r: (float(r.get("waiting_since") or 0), r.get("pid") or 0))
    free = [0.0] * slots
    for r in rows:   # a run holding no slot (the lock off, a nested run) frees none
        n = int(r.get("slot") or 0) - 1 if not r.get("waiting") else -1
        if 0 <= n < slots:
            free[n] = run_left(r, now)
            if free[n] is None:
                return len(ahead) + 1, None
    for r in ahead + [row]:
        open_to = range(min(may_take(r), slots))
        n = min(open_to, key=lambda i: free[i])
        if r is row:
            return len(ahead) + 1, free[n]
        if not isinstance(r.get("left"), (int, float)):
            return len(ahead) + 1, None
        free[n] += r["left"]
    return len(ahead) + 1, None


def run_line(row: dict, now: float | None = None, rows: list | None = None) -> str:
    """`gate SL-821 · affected tests (5 of 6) · 6m10 in · about 4m left`; with the clone's `rows`, a
    waiting run says its place in line and when it starts, and with more than one slot, a running run
    says which it holds."""
    now = time.time() if now is None else now
    out = [f"{row.get('what', '?')} {run_who(row)}"]
    if row.get("waiting"):
        since = float(row.get("waiting_since") or row.get("started") or now)
        out.append(f"waiting for the lock {pace_time(now - since)}")
        if rows is not None:
            place, start = queue_place(row, rows, now)
            out.append(f"{ordinal(place)} in line" + (f", starts in about {duration(start)}" if start is not None else ""))
        return " · ".join(out) + f": {row['waiting']}"
    if row.get("slot") and int(row.get("slots") or 1) > 1:
        out.append(f"slot {row['slot']} of {row['slots']}")
    if row.get("step"):
        out.append(row["step"] + (f" ({row['k']} of {row['n']})" if row.get("n") else ""))
    elif row.get("n"):
        out.append(f"{row.get('k', 0)} of {row['n']}")
    out.append(f"{pace_time(now - float(row.get('started') or now))} in")
    left, after = row.get("left"), row.get("after") or 0
    if not isinstance(left, (int, float)):
        out.append("no estimate yet")
    else:
        this = left - after - (now - float(row.get("at") or now))  # what the current step still needs
        out.append(f"about {duration(max(this, 0) + after)} left" + (", this step past its usual time" if this < -30 else ""))
    return " · ".join(out)


def machine_load() -> str:
    """`load 9.1 on 8 cores`, or "" where the system cannot say."""
    try:
        return f"load {os.getloadavg()[0]:.1f} on {os.cpu_count() or '?'} cores"
    except (OSError, AttributeError):
        return ""


def machine_busy() -> bool:
    try:
        return os.getloadavg()[0] > (os.cpu_count() or 1)
    except (OSError, AttributeError):
        return False


def runs_report(project: Project) -> list:
    """`spry.py runs`: every heavy run in this clone, then the machine."""
    rows, load = live_runs(project), machine_load()
    lines = [run_line(r, rows=rows) + ("" if r.get("root") == project.root else f" · in {r.get('root')}") for r in rows]
    return (lines or ["no heavy run in this clone"]) + ([f"– machine: {load}"] if load else [])


def statusline(given: str, after: str | None, root: str | None) -> str:
    """The status line: the line `after` printed (a status line the person had), then this clone's heavy
    runs — the one in this session's folder first, the rest counted. Never fails; nothing when idle."""
    try:
        payload = json.loads(given) if given.strip() else {}
    except ValueError:
        payload = {}
    out = []
    if after:
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            done = subprocess.run(**shell(after), input=given, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=4)
            out += [line for line in done.stdout.rstrip("\n").split("\n") if line]
    here = (payload.get("workspace") or {}).get("current_dir") or payload.get("cwd") or os.getcwd()
    with contextlib.suppress(Exception):
        found = root or find_root(here)
        if found:
            rows = live_runs(Project(found, load=False))
            if rows:
                mine = [r for r in rows if os.path.realpath(r.get("root") or "") == os.path.realpath(found)] or rows
                line = run_line(mine[0], rows=rows) + (f" · +{len(rows) - 1} more" if len(rows) > 1 else "")
                out.append(line + (" · machine busy" if machine_busy() else ""))
    return "\n".join(out)


def statusline_ours(command) -> bool:
    return bool(re.search(r"spry\.py'?\s+statusline\b", str(command or "")))


def statusline_install(project: Project, remove: bool = False) -> list:
    """Point Claude Code's status line at `spry.py statusline`, in `.claude/settings.local.json` of the
    main checkout — this person's, not committed. A status line already set is kept: spry's runs it first.
    `remove` puts back what was there."""
    common = git(project.root, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip()
    top = os.path.dirname(common) if os.path.basename(common) == ".git" else project.root
    path = os.path.normpath(os.path.join(top, ".claude", "settings.local.json")).replace(os.sep, "/")
    kept = os.path.join(pace_root(project), ".spry", "statusline.json")
    try:
        settings = json.loads(read(path)) if os.path.isfile(native(path)) else {}
    except ValueError:
        raise SystemExit(f"{path} is not valid JSON — fix it first")
    current = settings.get("statusLine")
    ours = isinstance(current, dict) and statusline_ours(current.get("command"))
    if remove:
        if not ours:
            return ["no spry status line here"]
        try:
            before = json.loads(read(kept))
        except (OSError, ValueError):
            before = None
        if before:
            settings["statusLine"] = before
        else:
            settings.pop("statusLine", None)
        write(path, json.dumps(settings, indent=2) + "\n")
        with contextlib.suppress(OSError):
            os.remove(native(kept))
        return [f"removed from {path}" + (" — your own status line is back" if before else "")]
    if ours:
        return [f"already on, in {path}"]
    previous = current if isinstance(current, dict) else None
    if previous is None:  # a status line from the project's or the person's own settings
        for other in (os.path.join(top, ".claude", "settings.json"), os.path.expanduser("~/.claude/settings.json")):
            with contextlib.suppress(OSError, ValueError, AttributeError):
                found = json.loads(read(other)).get("statusLine")
                if isinstance(found, dict) and found.get("command"):
                    previous = found
                    break
    tool = os.path.abspath(__file__)
    command = f"python3 {shlex.quote(tool)} statusline"
    if previous and previous.get("command"):
        command += f" --after {shlex.quote(str(previous['command']))}"
    if isinstance(current, dict):
        os.makedirs(native(os.path.dirname(kept)), exist_ok=True)
        write(kept, json.dumps(current) + "\n")
    settings["statusLine"] = {"type": "command", "command": command, "refreshInterval": STATUSLINE_REFRESH}
    os.makedirs(native(os.path.dirname(path)), exist_ok=True)
    write(path, json.dumps(settings, indent=2) + "\n")
    out = [f"wrote: the status line in {path}" + (" — after the one you had, which it runs first" if previous else "")]
    if git(top, "check-ignore", "-q", path).returncode != 0:
        out.append(f"– git does not ignore {path}: add it to .gitignore, or it is committed for everyone")
    return out + ["Claude Code shows it from the next session; `statusline --remove` takes it out"]


def run_command(command: str, cwd: str, timeout: int, env: dict | None = None):
    """(exit code, or None on a timeout; output). Its own process group, so a timeout or Ctrl-C
    stops the command's children too (pnpm → vitest workers) — none may keep running against a
    mutated file."""
    proc = subprocess.Popen(**shell(command), cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", start_new_session=True,
                            env={**os.environ, **env} if env else None)
    try:
        output, _ = proc.communicate(timeout=timeout)
    except BaseException as e:
        stop_group(proc)
        if isinstance(e, subprocess.TimeoutExpired):
            return None, ""
        raise
    return proc.returncode, output or ""


def run_tests(project: Project, runner: dict, cwd: str, files: list, timeout: int, root: str | None = None,
              env: dict | None = None, names=None):
    """('pass' | 'fail' | 'broken' | 'timeout', last lines of output). `root` is the tree the files
    live in. `broken` is a non-zero exit with no failed test in the output."""
    code, output = run_command(runner_command(project, runner, cwd, files, root, names), cwd, timeout, env)
    if code is None:
        return "timeout", ""
    tail = "\n".join(ANSI.sub("", output).strip().split("\n")[-5:])
    if code == 0:
        return "pass", tail
    return ("fail" if test_failed(runner, output) else "broken"), tail


def stop_group(proc: subprocess.Popen):
    try:
        if WINDOWS:  # no process groups: stop the shell and everything under it
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    finally:
        try:
            proc.kill()
        except OSError:
            pass
    proc.wait()


def describe(entry: dict) -> str:
    if entry.get("mutation"):
        return entry["mutation"]
    find = " ".join(entry["find"].split())
    return f"delete `{find}`" if not entry["with"] else f"`{find}` → `{' '.join(entry['with'].split())}`"


class Writer:
    """Writes files so no build cache can mistake one version for another.

    Every write gets its own whole-second mtime, later than the last. Build caches that judge
    "unchanged" by size and mtime (Python's .pyc among them) would otherwise run the previous
    mutation's compiled code when two mutations have the same size — a false `caught`."""

    def __init__(self):
        self.clock = int(time.time())
        self.lock = threading.Lock()

    def put(self, path: str, data: bytes):
        with open(native(path), "wb") as handle:
            handle.write(data)
        with self.lock:
            self.clock = max(self.clock + 1, int(time.time()))
            stamp = self.clock
        os.utime(native(path), (stamp, stamp))


def mutate(entry: dict, original: bytes) -> bytes:
    text = original.decode("utf-8")
    return text.replace(in_line_endings(original, entry["find"]), in_line_endings(original, entry["with"]), 1).encode("utf-8")


def in_tree(project: Project, root: str, cwd: str) -> str:
    """The same folder as `cwd` (under the project root), inside another tree."""
    return os.path.join(root, os.path.relpath(cwd, project.root))


GENERIC_STEMS = ("index", "__init__", "mod", "main", "lib")


def source_name(path: str) -> str:
    """What a test would call this source file: its name without the extension, or its folder's
    when the name says nothing (`index.ts`, `__init__.py`)."""
    stem = os.path.splitext(os.path.basename(path))[0]
    return os.path.basename(os.path.dirname(path)) if stem in GENERIC_STEMS else stem


def naming_tests(project: Project, path: str, tests: list) -> list:
    """The test files among `tests` that name this source file."""
    stem = source_name(path)
    if not stem:
        return []
    word = re.compile(r"(?<![\w-])" + re.escape(stem) + r"(?![\w-])")
    out = []
    for rel in tests:
        try:
            if word.search(read(os.path.join(project.root, rel))):
                out.append(rel)
        except (OSError, UnicodeDecodeError):
            pass
    return out


# A survivor of its changed tests run by name, whose whole files have not run yet: never a row (`falsify_before`).
NAMES_ONLY = "by name only, the whole files not yet run"


# The changed tests missed a control at the fork as they do now: the branch lost nothing that noticed it,
# whatever the untouched tests do. `merge-check` passes it.
NOTHING_LOST = "missed by the changed tests at {ref} too: nothing they noticed was lost"
NOTHING_LOST_ROW = re.compile(r"missed by the changed tests at \S+ too: nothing they noticed was lost")
# A survivor the time ran out on before `--before` checked it: a row, so the piece's work is kept, that
# `merge-check` blocks and the next piece runs again (`falsify_pending_keys`).
PENDING = "pending: not yet checked at {ref} — the same command again checks it"
PENDING_ROW = re.compile(r"^survived\s*(?:—|–|--|-|:)\s*pending:")


def likely_first(project: Project, entry: dict) -> list:
    """The control's tests in tiers: those that name its source file first, then the rest.
    One failure is enough, so a cheap tier that catches it saves running a criterion's every test."""
    tests = entry.get("_tests") or []
    first = naming_tests(project, entry.get("file") or "", tests)
    rest = [rel for rel in tests if rel not in first]
    return [tier for tier in (first, rest) if tier] or [tests]


def run_control(project: Project, entry: dict, table: list, timeout: int, red: dict, root: str,
                env: dict | None = None, warm=None) -> tuple:
    """Run the tests one mutated control should fail, in the tree at `root`. Returns (result, note).
    `caught` only when a test failed: a run that broke before any test did proves nothing. `warm`: the
    slot's warm runners (CH-165), which run the groups they are ready for."""
    outcomes, notes = [], []
    if warm is not None and warm.left_out(entry):  # map: no test file ran its lines, so none can notice it
        warm.say(f"map · `{entry['control']}` — no test ran its lines: survived, not run")
        return "survived", ""
    if entry.get("names"):  # the tests a change touched, by name: a catch there spares the whole files
        named = []
        for key, files in group_files(project, entry.get("_tests") or []).items():
            if key not in red and table[key[0]].get("named"):  # warm or cold, only where the runner names tests
                hot = warm is not None and warm.ready(key)
                outcome, tail = run_group(project, table, key, files, timeout, root, env, warm, names=entry["names"])
                if outcome == "fail":
                    return "caught", ""
                if hot and (outcome == "timeout" or tail.startswith("the warm runner died")):  # never a second wait
                    return "unreliable", "timed out" if outcome == "timeout" else f"failed, but no test did: {tail}"
                named.append(outcome)  # a warm run by name in which no test ran is a miss, never a pass
            else:
                named.append(None)
        # `run --before`: the whole files wait until the same tests, as they were at the fork, are known to notice
        if entry.get("_names_only") and named and all(o == "pass" for o in named):
            return "survived", NAMES_ONLY
    elif warm is not None:  # on a warm runner, the tests citing its criteria first — when they pass unmutated
        ids = warm_ids(project, entry["expect"])
        for key, files in group_files(project, entry.get("_tests") or []).items() if ids else ():
            files = warm.narrow(key, files)
            if files and key not in red and warm.ready(key) and warm.cites_green(key, files, ids):
                outcome, tail = run_group(project, table, key, files, timeout, root, env, warm, cite=ids)
                if outcome == "fail":
                    return "caught", ""
                if outcome == "timeout" or tail.startswith("the warm runner died"):  # never a second wait, cold
                    return "unreliable", "timed out" if outcome == "timeout" else f"failed, but no test did: {tail}"
    for tier in likely_first(project, entry):
        for key, files in group_files(project, tier).items():
            if key in red:
                outcomes.append("unreliable")
                notes.append(red[key])
                continue
            if warm is not None:
                files = warm.narrow(key, files)
                if not files:  # map: no file of this group ran the control's lines in this tier
                    continue
            outcome, tail = run_group(project, table, key, files, timeout, root, env, warm)
            outcomes.append({"fail": "caught", "pass": "survived"}.get(outcome, "unreliable"))
            if outcome == "timeout":
                notes.append("timed out")
            if outcome == "broken":
                notes.append("failed, but no test did" + (f": {tail.splitlines()[-1]}" if tail else ""))
            if outcome == "fail":
                break
        if "caught" in outcomes:
            break
    if "caught" in outcomes:
        return "caught", "; ".join(notes)
    if "survived" in outcomes and "unreliable" not in outcomes:
        return "survived", "; ".join(notes)
    return "unreliable", "; ".join(notes)


def baseline(project: Project, groups: dict, table: list, timeout: int, root: str, say, env: dict | None = None) -> dict:
    """{group key: why it is red} for every group whose tests fail before anything is changed.
    A red group is said with the runner's command and the last line it printed."""
    red = {}
    for key, files in groups.items():
        outcome, tail = run_tests(project, table[key[0]], in_tree(project, root, key[1]), files, timeout, root, env)
        last = tail.splitlines()[-1] if tail else ""
        why = ""
        if outcome != "pass":
            red[key] = f"baseline {outcome}" + (f": {last}" if last else "")
            why = f" · `{table[key[0]]['command']}`" + (f" — {last}" if last else "")
        say(f"baseline {'green' if outcome == 'pass' else outcome} · {len(files)} test files{why}")
    return red


def cold_first(groups: dict, commands: dict) -> dict:
    """The groups whose cold baseline runs before any control: all of them with `--compare`, else those
    no warm runner serves. A warm group's baseline is its warm one; its cold one runs only if it goes cold."""
    if WARM_COMPARE[0] is not None:
        return groups
    return {key: files for key, files in groups.items() if key[0] not in commands}


def warm_live(live: list, reds: dict, warms: dict, envs: dict, table: list, say) -> list:
    """The slots still in use once each slot's warm runners are set up. A warm group that went cold ran its
    cold baseline then; red in one slot where another is green, that slot is broken itself, as
    `slot_baselines` decides, and is left out — its drivers stopped. A `"parallel": false` group runs in
    the first slot only, so it decides nothing here."""
    apart = {tree: {k for k in reds[tree] if table[k[0]].get("parallel") is not False} for tree in live}
    everywhere = set.intersection(*apart.values())
    keep = [tree for tree in live if apart[tree] == everywhere] or list(live)
    for tree in live:
        if tree not in keep:
            key = next(k for k in apart[tree] if k not in everywhere)
            say(f"slot {envs[tree]['SPRY_FALSIFY_SLOT']} left out — {reds[tree][key]} — its controls run in the other slots")
            warm_close([warms.pop(tree, None)])
    return keep


def slot_baselines(project: Project, groups: dict, table: list, timeout: int, trees: list, envs: dict, say) -> tuple:
    """(the slots to use, {slot: {group key: why it is red}}). The baseline runs in every slot, all
    at once, so a slot that is not ready is found before a control is given to it.

    A group red in every slot is the tests' own failure: its controls are `unreliable`, as in a
    serial run. A slot red where another is green is broken itself (its set-up, a dependency it
    lacks): it is named once and left out, and the other slots run its controls. A runner with
    `"parallel": false` shares something between slots, so its baseline runs once, in one slot."""
    from concurrent.futures import ThreadPoolExecutor

    apart = {key: files for key, files in groups.items() if table[key[0]].get("parallel") is not False}
    said = {tree: [] for tree in trees}
    with ThreadPoolExecutor(max_workers=len(trees)) as pool:
        futures = [pool.submit(baseline, project, apart, table, timeout, tree, said[tree].append, envs[tree])
                   for tree in trees]
        try:
            reds = {tree: future.result() for tree, future in zip(trees, futures)}
        except BaseException:
            pool.shutdown(wait=True, cancel_futures=True)
            raise
    everywhere = set.intersection(*(set(red) for red in reds.values()))
    live = [tree for tree in trees if set(reds[tree]) == everywhere]
    if not live:  # each slot red on something of its own: none is a reference for the others
        live = list(trees)
    for line in said[live[0]]:
        say(line)
    for tree in trees:
        if tree not in live:
            line = next(l for key, l in zip(apart, said[tree]) if key in reds[tree] and key not in everywhere)
            say(f"slot {envs[tree]['SPRY_FALSIFY_SLOT']} left out — {line} — its controls run in the other slots")
    together = {key: files for key, files in groups.items() if key not in apart}
    if together:
        red = baseline(project, together, table, timeout, live[0], say, envs[live[0]])
        for tree in live:
            reds[tree] = {**reds[tree], **red}
    return live, reds


def shared_paths(project: Project) -> list:
    """Untracked folders each worktree borrows from the main tree: installed dependencies."""
    names = set(DEFAULT_SHARE)
    found = list(project.config.get("falsify", {}).get("share", []))
    for dirpath, dirnames, _files in walk_dir(project.root):
        depth = os.path.relpath(dirpath, project.root).count(os.sep)
        keep = []
        for d in dirnames:
            if d in names:
                found.append(os.path.relpath(os.path.join(dirpath, d), project.root))
            elif not d.startswith(".") and d not in SKIP_DIRS and depth < 3:
                keep.append(d)
        dirnames[:] = keep
    return sorted(set(found))


def borrow(project: Project, source: str, link: str, rel: str):
    """Give a worktree the main tree's installed dependencies: linked, unless a stack module's
    `borrow` hook handles the folder itself."""
    if any(m.borrow and m.borrow(project, source, link, rel) for m in STACK_MODULES):
        return
    try:
        os.symlink(source, link, target_is_directory=os.path.isdir(native(source)))
    except OSError:
        if not WINDOWS:
            raise
        # A symlink needs Developer Mode or an administrator on Windows; a junction needs neither.
        done = subprocess.run(["cmd", "/c", "mklink", "/J", os.path.normpath(link),
                               os.path.normpath(os.path.abspath(source))], capture_output=True, text=True)
        if done.returncode != 0:
            raise PlanError(f"cannot link {rel} into a worktree ({done.stdout.strip() or done.stderr.strip()}) — "
                            "turn on Developer Mode, or set falsify.parallel to false")


def is_link(path: str) -> bool:
    """A symlink or a Windows junction — anything whose removal must not reach what it points at."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return os.path.islink(path) or getattr(st, "st_reparse_tag", 0) == 0xA0000003  # a mount point


def unborrow(link: str) -> bool:
    """Remove a borrowed link itself, never its target. False when it could not be removed."""
    if not is_link(link):
        return not os.path.lexists(link) or not WINDOWS  # a copy a hook made holds only links on POSIX
    try:
        os.unlink(link)
    except OSError:
        try:
            os.rmdir(link)  # a junction or a directory symlink on Windows
        except OSError:
            return False
    return True


def parallel_blocker(project: Project, plan: list):
    """Why a worktree would not see what the main tree has — or None when parallel is safe."""
    status = git(project.root, "status", "--porcelain", "--untracked-files=no")
    if status.returncode != 0:
        return "not a git repository"
    if status.stdout.strip():
        return "tracked files have uncommitted changes, which a worktree would not see"
    for path in sorted({f for e in plan for f in e["_tests"]}):
        if git(project.root, "ls-files", "--error-unmatch", "--", path).returncode != 0:
            return f"{path} is not committed, so a worktree would not have it"
    return next((why for m in STACK_MODULES if m.parallel_blocker and (why := m.parallel_blocker(project, plan))), None)


def jobs_for(project: Project, wanted, controls: int) -> int:
    setting = wanted if wanted is not None else project.config.get("falsify", {}).get("parallel", default("falsify.parallel"))
    if setting is True:
        setting = max(2, (os.cpu_count() or 2) // 2)
    try:
        jobs = int(setting or 1)
    except (TypeError, ValueError):
        raise PlanError(f"falsify.parallel must be true, false or a number, not {setting!r}")
    return max(1, min(jobs, controls))


WIDE_CONTROL = 20


def plan_whole(plan: list) -> bool:
    """A plan from `suggest --whole`: its controls run whole test files, so they take far longer each."""
    return any(e.get("whole") or e.get("names") for e in plan)


def falsify_per_control(project: Project, whole: bool = False, warm: bool = False):
    """The median seconds a control took over the last five recorded runs of the same kind — `--whole`
    or not, warm or cold — or None. One median for both printed 9s a control for a `--whole` run that
    took 70–150s. A run with no `mode` ran cold. A warm run with no warm run recorded yet takes the
    cold median, an upper bound. A `--compare` run, which ran each control both ways, counts for neither."""
    per = []
    for row in reversed(pace_steps(project)):
        modes = row.get("mode").values() if isinstance(row.get("mode"), dict) else ()
        ran_warm = "warm" in modes
        if "compare" in modes:
            continue
        if row.get("command") == "falsify" and isinstance(row.get("seconds"), (int, float)) \
                and isinstance(row.get("controls"), int) and row["controls"] > 0 and bool(row.get("whole")) == whole \
                and ran_warm == warm:
            per.append(row["seconds"] / row["controls"])
            if len(per) == 5:
                break
    if not per and warm:
        return falsify_per_control(project, whole, False)
    return sorted(per)[len(per) // 2] if per else None


def plan_warm(project: Project, plan: list) -> bool:
    """Will this plan try a warm runner? A runner its tests run under has `warm`, `--no-warm` was not
    given, not Windows."""
    if WARM_OFF[0] or WINDOWS or not plan:
        return False
    table = runners(project)
    used = {index for index, _cwd in group_files(project, [f for e in plan for f in e.get("_tests") or []])}
    return any(str(table[i].get("warm") or "").strip() and not warm_why_not(table[i]) for i in used)


def falsify_estimate(project: Project, plan: list) -> str:
    """What a plan will cost, said before the heavy lock is taken: its controls, the test-file runs
    they ask for, and — from the median seconds a control took over the last five recorded runs —
    about how long. A plan of days is stopped before it holds every other session's `gate`."""
    runs = sum(len(e["_tests"] if "_tests" in e else e.get("files") or []) for e in plan)
    out = f"{len(plan)} control{'s' if len(plan) != 1 else ''} · {runs} test-file run{'s' if runs != 1 else ''}"
    each = falsify_per_control(project, plan_whole(plan), plan_warm(project, plan))
    if each is not None and plan:
        out += f" · about {duration(each * len(plan))} at {duration(each)} a control, as the last runs took"
    return out


def falsify_seconds(project: Project, plan: list):
    """About how long a plan takes, for the lock's slots; None when no run was recorded."""
    each = falsify_per_control(project, plan_whole(plan), plan_warm(project, plan))
    return None if each is None else each * len(plan)


def falsify_run(project: Project, plan_path: str, dry: bool = False, say=print, jobs=None, stop=None,
                done: set | frozenset = frozenset(), before: str | None = None) -> list:
    """Run a plan. Returns [(entry, result, note)], result caught | survived | unreliable.
    `stop()` true: no control starts after it — a run in pieces (`--for`); the controls it left are
    not in the result. `done`: row keys already recorded — those controls are left out.
    `before`: `falsify_before` runs next — a control with `names` whose changed tests are named at the
    fork too runs only those here; its whole files run after, only if those tests noticed it there."""
    whole = load_plan(project, plan_path)
    if done:
        left = [e for e in whole if control_key(e["file"], e["find"]) not in done]
        if len(left) < len(whole):
            said = len(whole) - len(left)
            say(f"skipped {said} control{'s' if said != 1 else ''} with a row already — `--again` runs them")
        if not left:
            say("every control has a row — nothing left to run")
            return []
        whole = left
    plan = [e for e in whole if not e["_unnamed"]]
    table = runners(project)
    timeout = int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout")))
    groups = group_files(project, [f for e in plan for f in e["_tests"]])
    unnamed = {id(e): (e, "survived", f"no test names {source_name(e['file'])}") for e in whole if e["_unnamed"]}
    for entry, _result, note in unnamed.values():
        say(f"not run: `{entry['control']}` — {note} among those citing {', '.join(entry['expect'])}; "
            "write one that does, or remove `files` from the control to run them all")
    for entry in plan:
        if len(entry["_tests"]) > WIDE_CONTROL and not entry.get("files"):
            say(f"wide: `{entry['control']}` may run {len(entry['_tests'])} test files — the ones naming "
                f"{os.path.basename(entry['file'])} run first; list the ones that matter under `files` to cap it")
    jobs = jobs_for(project, jobs, len(plan))
    if jobs > 1:
        blocker = parallel_blocker(project, plan)
        if blocker:
            say(f"serial: {blocker}")
            jobs = 1
    if before and not dry:
        names_first(project, plan, fork_of(project, before))
    say("estimate · " + falsify_estimate(project, plan))
    if dry:
        say(f"{jobs} worktrees in parallel" if jobs > 1 else "serial, in this tree")
        for (index, cwd), files in groups.items():
            say(f"baseline · runner {index + 1} · {project.rel(cwd) if cwd != project.root else '.'} · {len(files)} test files")
        if plan_warm(project, plan):
            for index in sorted({key[0] for key in groups}):
                if str(table[index].get("warm") or "").strip() and not warm_why_not(table[index]):
                    say(f"warm · runner {index + 1} · `{table[index]['warm']}`, if it passes its checks")
        for entry in plan:
            say(f"would remove: {entry['control']} — {describe(entry)} — then run {', '.join(entry['_tests'])}")
        return []
    if not plan:
        return [unnamed[id(e)] for e in whole]
    stopped = False
    with term_as_interrupt():
        try:
            # The wait is before the first command starts, so it never counts against `falsify.timeout`.
            with heavy_lock(project, "falsify run", say, falsify_seconds(project, plan)):
                run_note(step="controls", k=0, n=len(plan), jobs=jobs,
                         each=falsify_per_control(project, plan_whole(plan), plan_warm(project, plan)))
                if jobs > 1:
                    results = falsify_parallel(project, plan, table, timeout, groups, jobs, say, stop=stop)
                else:
                    results = falsify_serial(project, plan, table, timeout, groups, say, stop=stop)
        except Interrupted as e:
            results, stopped = e.results, True
    dirty = [e["file"] for e in plan if not git_clean(project.root, e["file"])]
    if dirty:
        raise PlanError("after the run these files are not as committed — check them now: " + ", ".join(dirty))
    ran = iter(results)
    out = [unnamed[id(e)] if e["_unnamed"] else next(ran) for e in whole]
    if stopped:
        raise Interrupted([r for r in out if r is not None])
    left = sum(1 for r in out if r is None)
    if left:
        say(f"time is up: {len(out) - left} of {len(out)} controls ran, {left} left — the same command again runs "
            "the rest; it skips every control with a row")
    return [r for r in out if r is not None]


def fork_of(project: Project, ref: str) -> str:
    """Where this branch left `ref`."""
    commit = git(project.root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").stdout.strip()
    if not commit:
        raise PlanError(f"--before {ref} is not a commit here")
    return git(project.root, "merge-base", commit, "HEAD").stdout.strip() or commit


def at_fork(project: Project, entry: dict, fork: str) -> list | None:
    """The control's test files that are there at `fork`, when its line is there once too; else None."""
    prefix = git_prefix(project.root)
    there = [f for f in entry["_tests"] if git(project.root, "cat-file", "-e", f"{fork}:{prefix}{f}").returncode == 0]
    shown = git(project.root, "show", f"{fork}:{prefix}{entry['file']}")
    return there if there and shown.returncode == 0 and shown.stdout.count(entry["find"]) == 1 else None


def names_first(project: Project, plan: list, fork: str) -> None:
    """Mark each control with `names` that `falsify_before` can check by name: its changed tests, as
    they were at `fork` — so a test the branch renamed or deleted is among them. A file whose change
    sat outside any test (both None) has no names, so its control keeps the whole files."""
    touched = None
    for entry in plan:
        if not entry.get("names") or at_fork(project, entry, fork) is None:
            continue
        if touched is None:
            touched = touched_tests(project, fork)
        were = [touched.get(t) for t in entry["_tests"] if t in touched]
        if not were or any(w[0] is None for w in were):
            continue
        base = set().union(*(w[0] for w in were))
        if base:
            entry["_names_only"], entry["_base_names"] = True, sorted(base)


def falsify_before(project: Project, results: list, ref: str, say=print, jobs=None, stop=None) -> list:
    """`run --before <ref>`: each bare survivor runs again on the code at `ref` — where the branch left the
    main branch — with the tests as they were there. Caught there, the branch lost the test that noticed:
    `survived — caught at <ref>`, which `merge-check` blocks. Survived there too, nothing was lost:
    `survived — survived at <ref> too`, a person's to accept. Anything else stays a bare `survived`.

    A survivor run by name only (`NAMES_ONLY`) runs by its names at the fork. Missed there too, nothing
    was lost (`NOTHING_LOST`): the tests the branch did not touch are the same on both sides. Caught or
    unsure there, its whole files run here: a test the branch kept may still notice — `caught` — and only
    when none does was the test lost. Most controls stop before any whole file."""
    fork = fork_of(project, ref)
    again = []
    for n, (entry, result, note) in enumerate(results):
        if result != "survived" or entry.get("_unnamed"):
            continue
        there = at_fork(project, entry, fork)
        if there is None:
            continue
        if note == NAMES_ONLY:
            again.append((n, dict(entry, _tests=there, names=entry["_base_names"], _names_only=True)))
        else:  # names are this branch's: the whole files there
            again.append((n, dict(entry, _tests=there, names=None, _names_only=False)))
    out = list(results)
    if not again:
        return out
    say(f"before · {len(again)} survivor{'s' if len(again) != 1 else ''} again at {ref} ({fork[:9]})")
    table = runners(project)
    timeout = int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout")))
    plan = [e for _n, e in again]
    groups = group_files(project, [f for e in plan for f in e["_tests"]])
    whole, resolved, stopped = [], set(), False
    lost = f"caught at {ref}: this branch lost the test that noticed"

    def at_base(ran):
        for (n, _e), got in zip(again, ran):
            entry, by_name = results[n][0], results[n][2] == NAMES_ONLY
            if got is None:  # not run: the time was up, or the run was stopped
                continue
            if got[1] == "survived" and got[2] == NAMES_ONLY:  # what the changed tests missed there, no test lost
                out[n] = (entry, "survived", NOTHING_LOST.format(ref=ref))
            elif got[1] == "survived":
                out[n] = (entry, "survived", f"survived at {ref} too")
            elif by_name:  # noticed (or unsure) at the fork: the whole files here decide
                whole.append((n, got[1]))
                continue
            elif got[1] == "caught":
                out[n] = (entry, "survived", lost)
            resolved.add(n)

    def here(ran):
        for (n, there), got in zip(whole, ran):
            if got is not None:
                entry = results[n][0]
                out[n] = (entry, "survived", lost if there == "caught" else "") if got[1] == "survived" \
                    else (entry, got[1], got[2])
                resolved.add(n)

    WARM_MAP_OFF[0] = True  # a test the branch removed may be what reached a line: every file runs at the fork
    try:
        with term_as_interrupt(), heavy_lock(project, "falsify run", say, falsify_seconds(project, plan)):
            jobs = jobs_for(project, jobs, len(plan))
            run_note(step="survivors again", k=0, n=len(plan), jobs=jobs,
                         each=falsify_per_control(project, plan_whole(plan), plan_warm(project, plan)))
            try:
                ran = falsify_parallel(project, plan, table, timeout, groups, jobs, say, commit=fork, stop=stop)
            except Interrupted as e:
                at_base(e.results)
                raise
            at_base(ran)
            if whole:
                heads = [dict(results[n][0], names=None, _names_only=False) for n, _r in whole]
                say(f"whole · {len(heads)} noticed at {ref}: their whole files here")
                jobs = jobs_for(project, jobs, len(heads))
                run_note(step="whole files", k=0, n=len(heads), each=falsify_per_control(project, True), jobs=jobs)
                try:
                    ran = falsify_parallel(project, heads, table, timeout,
                                           group_files(project, [f for e in heads for f in e["_tests"]]), jobs, say, stop=stop)
                except Interrupted as e:
                    here(e.results)
                    raise
                here(ran)
    except KeyboardInterrupt:
        stopped = True
    finally:
        WARM_MAP_OFF[0] = False
    for n, _e in again:  # the time was up, or the run stopped: a row that blocks, which the next run checks again
        if n not in resolved:
            out[n] = (results[n][0], "survived", PENDING.format(ref=ref))
    cut = sum(1 for _e, r, n in out if r == "survived" and n.startswith("pending:"))
    if cut:
        say(f"{'stopped' if stopped else 'time is up'}: {cut} survivor{'s' if cut != 1 else ''} not yet checked at {ref} "
            "— recorded as pending, which blocks the merge; the same command again checks only those")
    if stopped:
        raise Interrupted(out)
    return out


def falsify_pending(project: Project, results: list, ref: str) -> list:
    """A run stopped before `--before` began: each survivor it would have checked is pending."""
    fork = fork_of(project, ref)
    return [(e, "survived", PENDING.format(ref=ref))
            if r == "survived" and not e.get("_unnamed") and at_fork(project, e, fork) is not None else (e, r, n)
            for e, r, n in results]


def slot_env(slot: int, slots: int) -> dict:
    """What every command in a slot sees, so a project can give each slot its own database and port."""
    return {"SPRY_FALSIFY_SLOT": str(slot), "SPRY_FALSIFY_SLOTS": str(slots)}


def slot_setup(project: Project) -> tuple:
    """(key, command) that readies a slot: `worktrees.setup`, which isolates a worktree and a slot the
    same way, else `falsify.setup`, its older name."""
    for key, block in (("worktrees.setup", project.config.get("worktrees")), ("falsify.setup", project.config.get("falsify"))):
        command = str((block or {}).get("setup") or "") if isinstance(block, dict) else ""
        if command:
            return key, command
    return "", ""


def prepare_slot(project: Project, cwd: str, env: dict, timeout: int, say):
    """Run the slot set-up once in a slot, before its first test. A failure stops the run: a slot
    that is not ready would turn every control after it into a result."""
    key, command = slot_setup(project)
    if not command:
        return
    code, output = run_command(command, cwd, timeout, env)
    slot = env["SPRY_FALSIFY_SLOT"]
    if code != 0:
        last = ANSI.sub("", output).strip().split("\n")[-1]
        why = "timed out" if code is None else f"exit {code}" + (f": {last}" if last else "")
        raise PlanError(f"{key} failed in slot {slot} ({why}) — no control was run")
    say(f"setup · slot {slot}")


def falsify_serial(project: Project, plan: list, table: list, timeout: int, groups: dict, say, stop=None) -> list:
    """One control at a time, in this tree; every file restored, whatever happens. A control not
    started before `stop()` is None in the result."""
    env = {**slot_env(1, 1), **worktree_env(project)}
    prepare_slot(project, project.root, env, timeout, say)
    commands = warm_indexes(project, table, say, {key[0] for key in groups})
    red = baseline(project, cold_first(groups, commands), table, timeout, project.root, say, env)
    writer, results, touched, warm = Writer(), [], {}, None

    def restore():
        for path, data in touched.items():
            writer.put(path, data)
            if warm is not None:
                warm.wrote(path)
        touched.clear()

    try:
        if commands:
            warm = warm_slot(project, table, commands, project.root, env, timeout, writer, say, groups, red, plan)
        for entry in plan:
            if stop and stop():
                results.append(None)
                continue
            if warm is not None:  # drivers start only here, between controls, every file as committed
                warm.prepare(entry, red)
            target = os.path.join(project.root, entry["file"])
            with open(native(target), "rb") as handle:
                original = handle.read()
            touched[target] = original
            writer.put(target, mutate(entry, original))
            if warm is not None:
                warm.wrote(target)
            try:
                result, note = control_once(project, entry, table, timeout, red, project.root, env, warm)
            finally:
                restore()
            if warm is not None:
                warm.after(result)
            results.append((entry, result, note))
            run_control_done()
            say(f"{result}: {entry['control']}")
    except KeyboardInterrupt:  # the control it was running is not finished; those before it are
        raise Interrupted(results + [None] * (len(plan) - len(results))) from None
    finally:
        restore()  # every file first, then the drivers
        cut = warm_close([warm])
    if cut:  # stopped while the drivers closed: every control finished, so every row is kept
        raise Interrupted(results)
    return results


def falsify_home(project: Project) -> str:
    """Where this checkout's worktrees are kept between runs: outside the repository, one per checkout."""
    key = hashlib.sha1(os.path.realpath(project.root).encode("utf-8")).hexdigest()[:8]
    return os.path.join(tempfile.gettempdir(), f"spry-falsify-{key}")


def take_home(home: str):
    """Claim the kept worktrees for this run: an open, locked file, or None while another run of this
    checkout holds them. The system lets go of the lock when the process ends, however it ends."""
    os.makedirs(native(home), exist_ok=True)
    handle = open(native(os.path.join(home, "lock")), "a+")
    try:
        if WINDOWS:
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def drop_links(tree: str):
    """Remove every link and junction in a tree without following one. Windows only needs it: git
    there walks into a junction as if it were a folder, and would clean the main tree through it."""
    for dirpath, dirnames, filenames in os.walk(tree):
        keep = []
        for name in dirnames:
            path = os.path.join(dirpath, name)
            if is_link(path):
                unborrow(path)
            elif name != ".git":
                keep.append(name)
        dirnames[:] = keep
        for name in filenames:
            if is_link(os.path.join(dirpath, name)):
                unborrow(os.path.join(dirpath, name))


def reset_tree(tree: str, commit: str) -> bool:
    """A kept worktree made exactly like a fresh one at `commit`: tracked files checked out, every
    untracked and ignored file gone — no build output from an older commit survives into this run.
    Files that did not change keep their identity, so a virus scanner does not read them again."""
    # Only a tree that is still its own worktree: without its `.git` file, git would look upward and
    # reset whatever repository holds the temporary folder.
    top = git(tree, "rev-parse", "--show-toplevel").stdout.strip()
    if not os.path.isfile(native(os.path.join(tree, ".git"))) or os.path.realpath(top) != os.path.realpath(tree):
        return False
    if WINDOWS:
        drop_links(tree)
    return (git(tree, "checkout", "-q", "-f", "--detach", commit).returncode == 0
            and git(tree, "clean", "-q", "-ffdx").returncode == 0)


def registered_worktrees(project: Project) -> set:
    done = git(project.root, "worktree", "list", "--porcelain")
    return {os.path.realpath(line[len("worktree "):]) for line in done.stdout.splitlines()
            if line.startswith("worktree ")}


def falsify_parallel(project: Project, plan: list, table: list, timeout: int, groups: dict, jobs: int, say,
                     commit: str | None = None, stop=None) -> list:
    """Controls spread over `jobs` git worktrees of HEAD. This tree is never written to.

    The baseline runs inside the worktrees, not here: something every worktree lacks that the tests
    need (a dependency not shared, a generated file) must show as a red baseline — `unreliable` —
    never as every control `caught`. A worktree red by itself is left out (`slot_baselines`).

    The worktrees are kept between runs (`falsify.keep_worktrees`) and reset at the start of each:
    a fresh one is cold — a virus scanner reads every file it holds on the first run."""
    from concurrent.futures import ThreadPoolExecutor
    import queue

    commit = commit or git(project.root, "rev-parse", "HEAD").stdout.strip()
    home = falsify_home(project) if project.config.get("falsify", {}).get("keep_worktrees", default("falsify.keep_worktrees")) is not False else None
    held = take_home(home) if home else None
    if home and not held:
        say("another run holds the kept worktrees — fresh ones for this run")
        home = None
    if home:  # forget kept worktrees a temporary-folder cleaner deleted, or `worktree add` refuses them
        git(project.root, "worktree", "prune")
    parent = home or tempfile.mkdtemp(prefix=SLOT_PREFIX + "run-")
    if not home:  # held for the run, so `worktree prune` leaves these trees alone while it lasts
        held = take_home(parent)
    trees, made, writer, lock, envs, results, warms, cut = [], [], Writer(), threading.Lock(), {}, {}, {}, False
    where = worktree_env(project)
    share = shared_paths(project)
    prefix = git_prefix(project.root)
    try:
        listed, reused = registered_worktrees(project) if home else set(), 0
        for n in range(jobs):
            tree = os.path.join(parent, f"w{n + 1}")
            if home and os.path.realpath(tree) in listed and reset_tree(tree, commit):
                reused += 1
            else:
                if os.path.lexists(native(tree)):  # not a worktree of this checkout, or would not reset
                    if WINDOWS:
                        drop_links(tree)
                    git(project.root, "worktree", "remove", "--force", tree)
                    shutil.rmtree(native(tree), ignore_errors=True)
                    git(project.root, "worktree", "prune")
                done = git(project.root, "worktree", "add", "--detach", "-q", tree, commit)
                if done.returncode != 0:
                    raise PlanError(f"git worktree add failed: {done.stderr.strip()}")
            made.append(tree)
            tree = os.path.join(tree, prefix)
            trees.append(tree)
            envs[tree] = {**slot_env(n + 1, jobs), **WORKTREE_ENV, **where}
            for rel in share:
                link = os.path.join(tree, rel)
                if not os.path.exists(native(link)):
                    os.makedirs(native(os.path.dirname(link)), exist_ok=True)
                    borrow(project, os.path.join(project.root, rel), link, rel)
        kept = f" · {reused} kept from the last run" if reused else ""
        say(f"{jobs} worktrees{kept} · sharing {', '.join(share) or 'nothing'}")
        for tree in trees:
            prepare_slot(project, tree, envs[tree], timeout, say)
        commands = warm_indexes(project, table, say, {key[0] for key in groups})
        live, reds = slot_baselines(project, cold_first(groups, commands), table, timeout, trees, envs, say)
        if commands:  # a runner with `"parallel": false` gets its one driver in the first live slot
            apart = {key: files for key, files in groups.items() if table[key[0]].get("parallel") is not False}

            def set_up(tree):
                slot = envs[tree]["SPRY_FALSIFY_SLOT"]

                def told(line):
                    if tree == live[0] or "cold" in line or line.startswith("map ·"):
                        with lock:
                            say(line if tree == live[0] else f"slot {slot} · {line}")
                # every slot knows the `"parallel": false` groups: if the first slot is left out, the next
                # runs their cold baseline before running them
                return warm_slot(project, table, commands, tree, envs[tree], timeout, writer, told,
                                 groups, reds[tree], plan, groups if tree == live[0] else apart, len(live))

            with ThreadPoolExecutor(max_workers=len(live)) as pool:
                futures = {tree: pool.submit(set_up, tree) for tree in live}
                try:
                    for tree, future in futures.items():
                        warms[tree] = future.result()
                except BaseException:  # the slots set up so far are closed with the rest, below
                    pool.shutdown(wait=True, cancel_futures=True)
                    for tree, future in futures.items():
                        if tree not in warms and future.done() and not future.cancelled() and future.exception() is None:
                            warms[tree] = future.result()
                    raise
            live = warm_live(live, reds, warms, envs, table, say)

        def serial_only(entry):
            keys = group_files(project, entry["_tests"])
            return any(table[index].get("parallel") is False for index, _cwd in keys)

        free = queue.Queue()
        for tree in live:
            free.put(tree)

        def one(entry, pinned=None):
            tree = pinned or free.get()
            if stop and stop():  # no control starts once the time is up
                if not pinned:
                    free.put(tree)
                return None
            target = os.path.join(tree, entry["file"])
            warm = warms.get(tree)
            try:
                if warm is not None:  # drivers start only here, between controls, every file as committed
                    warm.prepare(entry, reds[tree])
                with open(native(target), "rb") as handle:
                    original = handle.read()
                writer.put(target, mutate(entry, original))
                if warm is not None:
                    warm.wrote(target)
                try:
                    got = control_once(project, entry, table, timeout, reds[tree], tree, envs[tree], warm)
                finally:
                    writer.put(target, original)
                    if warm is not None:
                        warm.wrote(target)
                if warm is not None:
                    warm.after(got[0])
                return got
            finally:
                if not pinned:
                    free.put(tree)

        pool_entries = [(i, e) for i, e in enumerate(plan) if not serial_only(e)]
        with ThreadPoolExecutor(max_workers=len(live)) as pool:
            futures = {pool.submit(one, e): (i, e) for i, e in pool_entries}
            try:
                for future in futures:
                    i, entry = futures[future]
                    got = future.result()
                    results[i] = None if got is None else (entry, *got)
                    if got is not None:
                        run_control_done()
                        with lock:
                            say(f"{results[i][1]}: {entry['control']}")
            except BaseException:
                pool.shutdown(wait=True, cancel_futures=True)
                raise
        for i, entry in enumerate(plan):
            if i not in results:  # with warm runners, pinned to the first live slot, where their driver is
                got = one(entry, live[0] if warms else None)
                results[i] = None if got is None else (entry, *got)
                if got is not None:
                    run_control_done()
                    say(f"{results[i][1]}: {entry['control']} (serial runner)")
        out = [results[i] for i in range(len(plan))]
    except KeyboardInterrupt:  # the controls running are not finished; those that said so are
        raise Interrupted([results.get(i) for i in range(len(plan))]) from None
    finally:
        cut = warm_close(warms.values())  # every control restored its file; then the drivers stop
        # Take the borrowed links out first: git on Windows walks into a junction as if it were a
        # folder, and would delete the main tree's dependencies through it. A kept tree loses them
        # too, so nothing that deletes the temporary folder can reach the main tree's.
        for made_tree, tree in zip(made, trees):
            if all(unborrow(os.path.join(tree, rel)) for rel in share) and not home:
                git(project.root, "worktree", "remove", "--force", made_tree)
        if held:
            held.close()
        if not home:
            for made_tree in made[len(trees):]:
                git(project.root, "worktree", "remove", "--force", made_tree)
            shutil.rmtree(parent, ignore_errors=True)
        git(project.root, "worktree", "prune")
    if cut:  # stopped while the drivers closed: every control finished, so every row is kept
        raise Interrupted(out)
    return out


ROW_KEY = re.compile(r"\s*<!--\s*(f:[0-9a-f]{8})\s*-->")


def control_key(path: str, find: str) -> str:
    """Names a control by where it is, not by its label: a row renamed in plain words still matches."""
    return "f:" + hashlib.sha1(f"{path}\n{' '.join(find.split())}".encode()).hexdigest()[:8]


def falsify_rows(results) -> list:
    rows = []
    for entry, result, note in results:
        expect = ", ".join(entry["expect"])
        control = entry["control"]
        if entry.get("file") and entry.get("find"):
            control += f" <!-- {control_key(entry['file'], entry['find'])} -->"
        cells = [control, describe(entry), expect, result + (" — " + note if note else "")]
        rows.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
    return rows


TURNED = "once survived; a test now notices it"   # a survivor caught on a later run: a test was added or sharpened


def turned(old: str, new: str) -> str:
    """`new`, marked when it catches a control `old` let survive (CH-122). The control's key — its file and
    line — is the same, so only the tests changed: the one return of falsify a slice file can show."""
    cell = lambda row: re.split(r"(?<!\\)\|", row.strip().strip("|"))[-1].strip()
    before, after = cell(old), cell(new)
    if not after.startswith("caught") or TURNED in after or PENDING_ROW.match(before) \
            or not (before.startswith("survived") or TURNED in before):
        return new
    note = after[len("caught"):].lstrip(" —-–")
    return new[:new.rstrip().rstrip("|").rstrip().rindex(after)] + f"caught — {TURNED}" + (f"; {note}" if note else "") + " |"


def record_falsify(project: Project, slice_id: str, rows: list, replace: bool = False) -> tuple:
    """Write rows into the slice's Falsify table: a row for a control already there replaces it in place —
    matched by its `<!-- f:… -->` key, or by its control cell when the old row has none (written by hand) —
    and a new control is added at the end. Rows this run did not touch stay, so a run of only the survivors
    keeps the rest; `replace` drops them. A survivor now caught says so (`TURNED`). Returns (the slice's
    file, how many rows were kept untouched)."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise PlanError(f"no slice {slice_id}")
    lines = item.text.split("\n")
    head = next((i for i, l in enumerate(lines) if re.match(r"^\|\s*Control\s*\|", l)), None)
    if head is None:
        at = next((i for i, l in enumerate(lines) if l.strip() == "### Falsify"), None)
        if at is None:
            raise PlanError(f"{project.rel(item.doc)} has no `### Falsify` section")
        lines[at + 1:at + 1] = ["", "| Control | Mutation | Expect | Result |", "|---|---|---|---|"]
        head = at + 2
    end = head + 2
    while end < len(lines) and lines[end].startswith("|"):
        end += 1

    def control(row: str) -> str:
        return ROW_KEY.sub("", re.split(r"(?<!\\)\|", row.strip().strip("|"))[0]).strip()

    kept = [] if replace else lines[head + 2:end]
    by_key, by_control = {}, {}
    for i, row in enumerate(kept):
        found = ROW_KEY.search(row)
        if found:
            by_key.setdefault(found.group(1), i)
        else:
            by_control.setdefault(control(row), i)
    touched = set()
    for row in rows:
        found = ROW_KEY.search(row)
        at = by_key.get(found.group(1)) if found else None
        if at is None:
            at = by_control.pop(control(row), None)
        if at is None or at in touched:  # two mutations of one line in one run: both rows stay
            kept.append(row)
            at = len(kept) - 1
        kept[at] = turned(kept[at], row)
        touched.add(at)
        if found:
            by_key.setdefault(found.group(1), at)
    lines[head + 2:end] = kept
    write(item.doc, "\n".join(lines))
    return item.doc, len(kept) - len(touched)


# A control is a line that refuses, stops or decides. An operator in an expression that only builds
# a value — a default (`a || b`), a pass-through (`x === undefined ? {} : { x }`), a JSX condition — is
# not one: about a third of one slice's drafted controls guarded nothing.
GUARD_LINE = re.compile(r"^\s*(?:\}\s*)?(if\b|elif\b|else if\b|unless\b|guard\b|throw\b|raise\b"
                        r"|return\s+(err|Err|error|None|null|false|False)\b|assert\b|require\b)")
OPERATOR = re.compile(r"\|\||&&|>=|<=|===|!==|==|!=")
# a comparison that decides which rows a query reads: SQL's WHERE and its AND / OR lines, a builder's `.where(`
WHERE_LINE = re.compile(r"\bWHERE\b.*(?:[=<>]|\b(?:IN|IS|LIKE|BETWEEN)\b)|^\s*[\"'`]?\s*(?:AND|OR)\b.*(?:[=<>]|\b(?:IN|IS|LIKE|BETWEEN)\b)"
                        r"|\.where\(")
COMMENT_ONLY = re.compile(r"^\s*(#|//|/\*|\*|--\s)")
CONDITION_HEAD = re.compile(r"(?:\b(?:if|elif|while|unless|guard)|\belse\s+if)\s*$")
CONTROL_RULES = ("guards", "operators")
# what `falsify.controls: operators` restores: any line holding one of these operators, wherever it stands
CONTROL_LINE = re.compile(GUARD_LINE.pattern + "|(" + OPERATOR.pattern + ")")
# Boundaries only: `==` ↔ `!=` is negation (§16). A bare `>` / `<` needs spaces round it, so a
# generic (`Array<Item>`) is never taken for a comparison.
COMPARISON_FLIPS = [(">=", ">"), ("<=", "<"), (" > ", " >= "), (" < ", " <= ")]
WRITE_ONE = "write one"
IMPORT_WORDS = {"import", "from", "use", "using", "require", "mod", "as", "type", "pub", "crate", "super", "self"}
# A whole string literal, spaces and brackets inside it included — blanked before brackets are counted.
STRING_LITERAL = re.compile(r"""(["'`])(?:\\.|(?!\1).)*\1""")
ENDS_OPEN = re.compile(r"(?:[,(\[+\-*/%&|=?<>\\.]|\b(?:and|or|not)\b)\s*$")
STARTS_OPEN = re.compile(r"^\s*(?:[)\]}.?:&|,]|(?:and|or)\b)")
BARE_BLOCK = re.compile(r"^\s*(?:\}\s*)?(?:(?:if|else if|for|while)\b.*\)|else)\s*$")


def inside_condition(text: str, at: int) -> bool:
    """Whether the line starting at offset `at` stands inside the brackets of an `if` or a `while`
    opened on an earlier line — a clause of a condition written over several lines."""
    depth, i, floor = 0, at - 1, max(0, at - 4000)
    while i >= floor:
        c = text[i]
        if c == ")":
            depth += 1
        elif c == "(":
            if depth:
                depth -= 1
            elif CONDITION_HEAD.search(text[max(0, i - 12):i]):
                return True
        elif c in ";{}" and depth == 0:
            return False  # a statement ended, or a block opened, between here and any condition
        i -= 1
    return False


def is_control(line: str, text: str = "", rule: str = "guards") -> bool:
    """Whether an added source line is a safeguard falsify should remove. `text` is its file, in
    which it occurs once."""
    if rule == "operators":
        return bool(CONTROL_LINE.search(line))
    if COMMENT_ONLY.match(line):
        return False
    if GUARD_LINE.match(line) or WHERE_LINE.search(line):
        return True
    at = text.find(line) if text else -1
    return bool(OPERATOR.search(line)) and at >= 0 and inside_condition(text, at)


def neighbours(text: str, line: str) -> tuple:
    """(the line of code before, the line after) the one line of `text` equal to `line`; blank
    lines and comments skipped, '' at either end of the file."""
    lines = text.split("\n")
    at = next((i for i, l in enumerate(lines) if l == line), None)
    if at is None:
        return "", ""
    code = lambda l: l.strip() and not COMMENT_ONLY.match(l)
    before = next((l for l in reversed(lines[:at]) if code(l)), "")
    after = next((l for l in lines[at + 1:] if code(l)), "")
    return before, after


def whole_statement(line: str, before: str, after: str) -> bool:
    """Whether deleting `line` leaves a file that still parses: it is a statement by itself — its
    brackets closed, nothing carried over from the line before or on to the line after."""
    bare = STRING_LITERAL.sub('""', line)
    if any(bare.count(o) != bare.count(c) for o, c in ("()", "[]", "{}")):
        return False
    if ENDS_OPEN.search(bare):
        return False
    if STARTS_OPEN.match(bare):
        return False
    before = STRING_LITERAL.sub('""', before)
    if ENDS_OPEN.search(before) or BARE_BLOCK.match(before):
        return False  # the tail of an expression, or the only statement of an `if` without braces
    return not re.match(r"^\s*(?:[.?&|]|(?:and|or|AND|OR)\b)", after)


def never_true(line: str):
    """The line with its `if (…)` or `while (…)` made never true, or None when the condition does not
    close on this line."""
    m = re.match(r"^(\s*(?:\}\s*)?(?:else\s+)?(?:if|while)\s*)\(", line)
    if not m:
        return None
    depth, quote, i = 0, None, m.end() - 1
    while i < len(line):
        c = line[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = None
        elif c in "\"'`":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return f"{line[:m.end()]}false && ({line[m.end():i]}){line[i:]}"
        i += 1
    return None


def mutations_for(line: str, before: str | None = None, after: str = "") -> list:
    """Candidate (with, label) mutations for one added source line, most telling first. Given the
    lines of code round it (`before`, `after`), never one that cannot parse: a line that is not a
    statement by itself gets (None, "write one"), for a person to fill."""
    stripped = line.strip()
    out = []
    # A guard is removed by making it never true. Negating it would also break the normal path,
    # so any test at all would "catch" it — a false catch, the one result falsify must not give.
    never = never_true(line)
    if never:
        out.append((never, "never true"))
    m = re.match(r"^(\s*(?:if|elif|while)\s+)(.*?)(:\s*)$", line)
    if m and not out:
        out.append((f"{m.group(1)}False and ({m.group(2)}){m.group(3)}", "never true"))
    # Go, Rust, Swift: `if cond {` with no brackets — but not one that also declares (`if x := f(); …`, `if let`)
    m = re.match(r"^(\s*(?:\}\s*else\s+)?if\s+)([^(\s].*?)(\s*\{\s*)$", line)
    if m and not out and not re.search(r";|:=|\b(?:let|var|case)\b", m.group(2)):
        out.append((f"{m.group(1)}false && ({m.group(2)}){m.group(3)}", "never true"))
    for old, new in COMPARISON_FLIPS:
        at = re.search(r"(?<![=!<>])" + re.escape(old) + r"(?![=>])", line)
        if at and old.strip() in "<>" and re.search(r"\w<\w|<\w[\w.]*>", line):
            at = None
        if at:
            out.append((line[:at.start()] + new + line[at.end():], f"`{old}` → `{new}`"))
            break

    def delete():
        # one `AND …` line of a query's WHERE goes whatever follows it; the WHERE line itself only
        # when no `AND` hangs from it — a query that no longer parses fails every test, a false catch
        more = "" if re.match(r"^\s*(?:AND|OR)\b", line) else after
        if before is None or whole_statement(line, before, more):
            # the only statement under a Python `if x:` — deleting it leaves a block with no body
            if before and before.rstrip().endswith(":") and indent_of(before) < indent_of(line) and indent_of(after) < indent_of(line):
                return (line[:indent_of(line)] + "pass", "replace with `pass`")
            return ("", "delete the line")
        return (None, WRITE_ONE)

    if re.match(r"^\s*(throw|raise|return\s+(err|Err|error|None|null|false|False)\b|assert\b|require\b)", line):
        out.append(delete())
    if not out and stripped:
        out.append(delete())
    return out


def falsify_exclude(project: Project) -> list:
    """`falsify.exclude`: globs of files whose lines are never falsified — fixtures, seeds, demo data."""
    given = project.config.get("falsify", {}).get("exclude") or []
    if not isinstance(given, list) or not all(isinstance(g, str) and g for g in given):
        raise PlanError("falsify.exclude must be a list of globs, such as [\"src/testing/**\"]")
    return given


def unspaced(line: str) -> str:
    """A line with every space taken out: a formatter's change to spacing alone leaves it the same."""
    return "".join(line.split())


def diff_source(project: Project, base: str, dropped: collections.Counter | None = None) -> tuple:
    """([(path, line)] added outside tests, `spry/`, `checks.docs` and `falsify.exclude`; Counter of
    the lines the branch removed, every space taken out) — from the diff against `base`. `dropped`
    counts the added lines each `falsify.exclude` glob left out."""
    diff = git(project.root, "diff", "--relative", "-U0", f"{base}...HEAD", "--", ".", ":(exclude)spry")
    if diff.returncode != 0:
        raise PlanError(f"git diff against {base} failed: {diff.stderr.strip()}")
    skip = project._test_globs() + [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    exclude = [(g, glob_regex(g)) for g in falsify_exclude(project)]
    out, removed, current, body, excluded = [], collections.Counter(), None, False, None
    for line in diff.stdout.split("\n"):
        if line.startswith("diff --git "):
            body = False
        elif line.startswith("@@"):
            body = True
        elif not body and line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
            current = path if path and not any(g.match(path) for g in skip) else None
            excluded = next((g for g, rx in exclude if current and rx.match(current)), None)
            if excluded:
                current = None
        elif body and line.startswith("-"):
            removed[unspaced(line[1:])] += 1
        elif body and current and line.startswith("+"):
            out.append((current, line[1:]))
        elif body and excluded and line.startswith("+") and line[1:].strip() and dropped is not None:
            dropped[excluded] += 1
    return out, removed


def added_source(project: Project, base: str) -> list:
    """[(path, line)] — every line this branch added outside tests, `spry/` and `checks.docs`."""
    return diff_source(project, base)[0]


# A line worth deleting when a slice adds no guard: it computes or stores something. Not an import,
# a declaration's head, a brace, a comment or a bare return.
STATEMENT_LINE = re.compile(r"^\s*(?!(import|from|export|def|class|function|interface|type|#|//|/\*|\*|return\s*;?$))"
                            r".*(\w\s*=[^=>]|\w\(|\.\w+\()")
FALLBACK_CONTROLS = 5


def control_rule(project: Project) -> str:
    rule = project.config.get("falsify", {}).get("controls", default("falsify.controls"))
    if rule not in CONTROL_RULES:
        raise PlanError(f"falsify.controls must be one of {', '.join(CONTROL_RULES)}, not {rule!r}")
    return rule


# A guard its author says no test can reach — "the row just written is not visible": `// invariant`
# or `# invariant` on the line. Opt-in, never inferred; review sees the marker in the diff.
INVARIANT_MARK = re.compile(r"(?:#|//|/\*)\s*invariant\b", re.I)


# A test's line that brings code in: what `suggest --whole` reads to find the code it tests.
IMPORT_LINE = re.compile(r"^\s*(?:import|from|use|using|require)\b|\brequire\s*\(|\bimport\s*\(|\bmod\s+\w+\s*;"
                         r"|\bfrom\s*['\"`]")
QUOTED = re.compile(r"""['"`]([^'"`\s]+)['"`]""")


def imported_names(text: str) -> set:
    """What a test file imports, as `source_name` would call each: a quoted module path gives its last
    part (`'../src/orders/index'` → `orders`, `'@acme/domain'` → `domain`), never the names brought in
    from it or the folders on the way; a line with no quoted path (Python, Rust, Java) gives its words
    up to any `{`, keywords aside."""
    names = set()
    for line in text.split("\n"):
        if not IMPORT_LINE.search(line):
            continue
        quoted = QUOTED.findall(line)
        if not quoted:  # the words before any `{`: a JavaScript import's names wait for its quoted path
            names |= set(re.findall(r"[\w-]+", line.split("{")[0])) - IMPORT_WORDS
        for spec in quoted:
            parts = [s for s in re.split(r"[/\\]", spec) if s not in ("", ".", "..")]
            if not parts:
                continue
            parts[-1] = os.path.splitext(parts[-1])[0] if "." in parts[-1][1:] else parts[-1]
            names.add(parts[-2] if parts[-1] in GENERIC_STEMS and len(parts) > 1 else parts[-1])
    return names


def whole_sources(project: Project, base: str) -> tuple:
    """(changed test files, [(source file, line)], {test file: names it imports}) for `suggest --whole`:
    the test files this branch changed that are still there, and every line of each source file one of
    them imports, by its name."""
    done = git(project.root, "diff", "--relative", "--name-only", f"{base}...HEAD", "--", ".", ":(exclude)spry")
    if done.returncode != 0:
        raise PlanError(f"git diff against {base} failed: {done.stderr.strip()}")
    globs = project._test_globs()
    tests = sorted(rel for rel in done.stdout.split("\n") if rel and any(g.match(rel) for g in globs)
                   and EXPECT_FILE_NAME.match(rel.rsplit("/", 1)[-1]) and os.path.isfile(native(os.path.join(project.root, rel))))
    imports = {rel: imported_names(read(os.path.join(project.root, rel))) for rel in tests}
    return tests, imported_lines(project, imports), imports


def imported_lines(project: Project, imports: dict) -> list:
    """[(source file, line)] — every line of each source file a test imports ({test: names}), by its
    name; tests, `checks.docs` and `falsify.exclude` aside."""
    words = set().union(*imports.values()) if imports else set()
    skip = project._test_globs() + [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    exclude = [glob_regex(g) for g in falsify_exclude(project)]
    listed = git(project.root, "ls-files", "--", ".", ":(exclude)spry").stdout.split("\n")
    lines = []
    for rel in sorted(r for r in listed if r and source_name(r) in words):
        if any(g.match(rel) for g in skip + exclude):
            continue
        try:
            lines += [(rel, line) for line in read(os.path.join(project.root, rel)).split("\n")]
        except (OSError, UnicodeDecodeError):
            continue
    return lines


# A test's declaration, and its name: `it(` / `test(` with a quoted name (JavaScript, Ruby), `def test…`
# (Python), `func Test…` (Go), `fn test_…` (Rust). What `--whole` reads to name the tests a change touched.
TEST_DECL = re.compile(r"""^\s*(?:(?:it|test)(?:\.\w+)*\s*\(?\s*(['"`])((?:\\.|(?!\1).)+)\1"""
                       r"|(?:async\s+)?def\s+(test\w*)\s*\(|func\s+(Test\w*)\s*\(|(?:pub\s+)?(?:async\s+)?fn\s+(test_\w*)\s*\()")


# A table test, `it.each([…])('name', …)` or `` test.each`a | b`('name', …) ``: its name follows the
# table, often lines below. A format: vitest and jest put each row's values where `$kind`, `%s` stand.
TEST_EACH = re.compile(r"^\s*(?:it|test)(?:\.\w+)*\.each\s*([(`])")


def test_decl(line: str):
    if TEST_EACH.match(line):
        return None
    found = TEST_DECL.match(line)
    return next((g for g in found.groups()[1:] if g), None) if found else None


# `it(` alone on its line, the name on a line of its own after it: how a formatter wraps a long call,
# as soon as an options object (`{ timeout }`) joins it.
TEST_OPEN = re.compile(r"^\s*(?:it|test)(?:\.\w+)*\s*\(\s*$")
TEST_NAME_LINE = re.compile(r"""^\s*(['"`])((?:\\.|(?!\1).)+)\1\s*,""")


def decl_at(lines: list, n: int):
    """The name of the test declared on line `n` (from 0): on the line itself, or — `it(` alone — the
    quoted name on the next line that is not blank or a comment. None for a name built from code."""
    name = test_decl(lines[n])
    if name or not TEST_OPEN.match(lines[n]) or TEST_EACH.match(lines[n]):
        return name
    for line in lines[n + 1:n + 20]:
        if line.strip() and not COMMENT_LINE.match(line):
            found = TEST_NAME_LINE.match(line)
            return found.group(2) if found else None
    return None


# A `/` starts a regular expression, not a division, after an operator, an opening bracket, a
# keyword, or nothing; after a value — a name, `)`, `]`, a number — it divides.
REGEX_BEFORE = re.compile(r"(?:^|[(,=:\[!&|?{};+\-*%<>~^]|\b(?:return|typeof|case))\s*$")
REGEX_BODY = re.compile(r"/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\[\n])+/[a-z]*")


def skip_code(text: str, i: int, close: str):
    """The index just past the `close` (`)`, `}` or a backtick) that ends what starts at `i`, skipping
    strings, templates, regular expressions, comments and brackets nested inside; None when the text
    ends first."""
    depth = 0
    while i < len(text):
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if close == "`" and c == "`":
            return i + 1
        if close == "`" and text.startswith("${", i):
            i = skip_code(text, i + 2, "}")
        elif close != "`" and c in "'\"":
            end = re.compile(r"(?:\\.|[^\\\n])*?" + c).match(text, i + 1)
            if end is None:
                return None
            i = end.end()
        elif close != "`" and c == "`":
            i = skip_code(text, i + 1, "`")
        elif close != "`" and text.startswith("//", i):
            i = text.find("\n", i)
        elif close != "`" and text.startswith("/*", i):
            i = text.find("*/", i) + 2 if "*/" in text[i:] else -1
        elif close != "`" and c == "/" and REGEX_BEFORE.search(text, max(0, i - 40), i):
            end = REGEX_BODY.match(text, i)
            if end is None:
                return None
            i = end.end()
        elif close != "`" and c in "([{":
            depth += 1
            i += 1
        elif close != "`" and c in ")]}":
            if depth == 0:
                return i + 1 if c == close else None
            depth -= 1
            i += 1
        else:
            i += 1
        if i is None or i < 0:
            return None
    return None


def table_tests(lines: list) -> list:
    """[(first line, last line, name)] of each table test (`TEST_EACH`), from 0: the declaration, its
    rows and its body. The name is None when the table cannot be read to its end — never a wrong name."""
    out = []
    for n, line in enumerate(lines):
        found = TEST_EACH.match(line)
        if not found:
            continue
        text = "\n".join(lines[n:n + 2000])
        end = skip_code(text, found.end(), ")" if found.group(1) == "(" else "`")
        name = re.compile(r"""\s*\(\s*(['"`])((?:\\.|(?!\1).)+)\1""").match(text, end) if end else None
        stop = skip_code(text, name.end(), ")") if name else None
        out.append((n, n + text.count("\n", 0, stop), name.group(2)) if stop else (n, n, None))
    return out


def test_names(lines: list) -> set:
    """Every test a file declares, by name — table tests' among them."""
    return ({decl_at(lines, n) for n in range(len(lines))} | {name for _, _, name in table_tests(lines)}) - {None}


# A line of closing brackets only — `});`, `);`, `}` — at the indentation of what it closes.
CLOSER = re.compile(r"^\s*[)\]}]+[);,]*\s*$")


def indent_of(line: str) -> int:
    wide = line.expandtabs(4)
    return len(wide) - len(wide.lstrip())


def test_around(lines: list, n: int, tables=None):
    """The name of the test whose body holds line `n` (from 0): the table test it lies in (`tables`,
    from `table_tests`), else the declaration it sits under by indentation (`decl_at`: its name on a
    line of its own counts), or the one it closes at its own indentation (`  });` under `  it(`).
    None for a line outside any test — an import, a helper, a shared set-up, which may change every
    test in the file — or one the indentation cannot place."""
    inside = [t for t in (table_tests(lines) if tables is None else tables) if t[0] <= n <= t[1]]
    if inside:
        return inside[-1][2]
    name = decl_at(lines, n)
    if name:
        return name
    floor = indent_of(lines[n])
    if CLOSER.match(lines[n]):
        above = next((k for k in range(n - 1, -1, -1) if lines[k].strip() and indent_of(lines[k]) <= floor), None)
        if above is not None and indent_of(lines[above]) == floor and decl_at(lines, above):
            return decl_at(lines, above)
    for k in range(n - 1, -1, -1):
        if not lines[k].strip() or indent_of(lines[k]) >= floor:
            continue
        name = decl_at(lines, k)
        if name:
            return name
        floor = indent_of(lines[k])
    return None


# A comment that changes how a file runs: `@vitest-environment jsdom`, `@jest-environment`, `@ts-…`.
PRAGMA = re.compile(r"@[A-Za-z][\w-]*")
HASH_COMMENTS = (".py", ".rb", ".sh", ".bash")


def comment_lines(lines: list, path: str) -> set:
    """The lines (from 0) that are a comment and nothing else: `#` in Python, Ruby and shell; elsewhere
    `//`, or inside a `/* … */` that opens its line. Never a line a backtick or triple-quoted string
    may span, nor one holding a pragma (`PRAGMA`), which can change how the file runs."""
    hashed = path.endswith(HASH_COMMENTS)
    out, block, open_string = set(), False, False
    for n, line in enumerate(lines):
        bare = line.strip()
        if hashed:
            comment = not open_string and bare.startswith("#")
            if not comment:
                open_string ^= (line.count('"""') + line.count("'''")) % 2 == 1
        elif block:
            comment, block = True, "*/" not in bare
            comment = comment and (block or bare.endswith("*/"))
        elif not open_string and bare.startswith("/*"):
            block = "*/" not in bare[2:]
            comment = block or bare.endswith("*/") and bare.count("*/") == 1
        else:
            comment = not open_string and bare.startswith("//")
            if not comment:
                open_string ^= len(re.findall(r"(?<!\\)`", line)) % 2 == 1
        if comment and not PRAGMA.search(bare):
            out.add(n)
    return out


ES_IMPORT = re.compile(r"^import\b(?!\s*[(.])")
ES_MODULE = re.compile(r"""(?:\bfrom|^import)\s*(['"])([^'"\n]+)\1""")


def es_imports(lines: list) -> tuple:
    """({line from 0: module} for every line of an ES `import` statement at the left edge,
    {local name: (module, name there)} for what they bind). A statement whose module cannot be read
    is in neither."""
    lines_of, binds = {}, {}
    n = 0
    while n < len(lines):
        if not ES_IMPORT.match(lines[n]):
            n += 1
            continue
        end = n
        while end < min(len(lines), n + 200) - 1 and not ES_MODULE.search(lines[end]) and not lines[end].rstrip().endswith(";"):
            end += 1
        text = " ".join(lines[n:end + 1])
        found = ES_MODULE.search(text)
        if found:
            module = found.group(2)
            for k in range(n, end + 1):
                lines_of[k] = module
            head = re.sub(r"\btype\s+", "", text[len("import"):found.start()].replace("from", " "))
            brace = re.search(r"\{([^}]*)\}", head)
            for part in (brace.group(1).split(",") if brace else []):
                words = part.split()
                if words:
                    binds[words[-1]] = (module, words[0])
            rest = re.sub(r"\{[^}]*\}", " ", head)
            star = re.search(r"\*\s*as\s+(\w+)", rest)
            if star:
                binds[star.group(1)] = (module, "*")
            default = re.match(r"\s*([A-Za-z_$][\w$]*)", rest.replace(star.group(0), " ") if star else rest)
            if default:
                binds[default.group(1)] = (module, "default")
        n = end + 1
    return lines_of, binds


def inert_lines(before: list, after: list, path: str) -> tuple:
    """({lines of `before`}, {lines of `after`}), from 0, that no test can notice changing: a comment
    alone (`comment_lines`), or a line of an ES import that only adds or drops names from a module the
    file imports on both sides — what loads is the same, and a name no test used before is used only
    by the tests that changed. A name bound to something else on the other side keeps them all."""
    quiet = (comment_lines(before, path), comment_lines(after, path))
    if path.endswith(HASH_COMMENTS):
        return quiet
    (was, bound), (now, binds) = es_imports(before), es_imports(after)
    if any(bound[name] != binds[name] for name in bound.keys() & binds.keys()):
        return quiet
    both = set(was.values()) & set(now.values())
    return (quiet[0] | {n for n, m in was.items() if m in both}, quiet[1] | {n for n, m in now.items() if m in both})


# A helper at the file's left edge, outside any test: a function (JS, TypeScript, Python, Go) or a
# `const` — what `helper_tests` follows to the tests that call it. `export`, `let`, `var`, a method and a
# decorated `def` are not among them: something outside the tests may reach those.
HELPER_FUNCTION = re.compile(r"^(?:async\s+)?(?:function\s*\*?\s*([A-Za-z_$][\w$]*)\s*[<(]|def\s+([A-Za-z_]\w*)\s*\("
                             r"|func\s+([A-Za-z_]\w*)\s*[\[(])")
HELPER_CONST = re.compile(r"^const\s+([A-Za-z_$][\w$]*)\s*(?::[^=]*)?=(?![=>])")
PY_CONST = re.compile(r"^(?!(?:else|try|finally|if|elif|while|for|with|except|match|case|lambda|class|def)\b)"
                      r"([A-Za-z_]\w*)\s*(?::[^=]*)?=(?!=)")
ARROW = re.compile(r"\s*(?:async\s+)?(?:function\b|[A-Za-z_$][\w$]*\s*=>|(?:<[^>()]*>\s*)?\()")
# What a constant's value may hold to be computed when the file loads with no code of its own run:
# strings, numbers, names and brackets — never a call, a template, a getter's `.`, `await` or `new`.
RUNS_CODE = re.compile(r"[(`.@\\]|=>|\b(?:await|new|yield|function|class|import|require|lambda|async|for)\b")
STRING = re.compile(r"""([A-Za-z_]*)(?:'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*")""")


def helper_end(lines: list, start: int, python: bool) -> int:
    """The last line (from 0) of what starts at the left edge on line `start`: the lines indented under
    it, and in a language with braces the closing line back at the edge (`}`, `});`). A line of its own
    back at the edge ends it early — never late."""
    end = start
    for k in range(start + 1, len(lines)):
        if not lines[k].strip():
            continue
        if indent_of(lines[k]) > 0:
            end = k
            continue
        return k if not python and CLOSER.match(lines[k]) else end
    return end


def literal_value(text: str, python: bool = False) -> bool:
    """Whether a constant's value runs no code when the file loads (`RUNS_CODE`)."""
    if any("f" in found.group(1).lower() for found in STRING.finditer(text)):  # an f-string runs code
        return False
    bare = re.sub(r"\b\d[\d_]*(?:\.\d+)?(?:e[+-]?\d+)?\b", "0", STRING.sub("''", text))
    return not RUNS_CODE.search(re.sub(r"#.*" if python else r"//.*", "", bare))


def binds_more(value: str) -> bool:
    """Whether a declaration's value binds another name too — `A = B = 3`, `const A = 1, B = 2` — which
    `file_helpers` would file under the first name only: an `=` that compares or points (`==`, `=>`) aside,
    or a comma outside every bracket."""
    bare = STRING.sub("''", value)
    if re.search(r"(?<![=!<>])=(?![=>])", bare):
        return True
    depth = 0
    for c in bare:
        depth += c in "([{"
        depth -= c in ")]}"
        if c == "," and depth == 0:
            return True
    return False


def decorated(lines: list, n: int) -> bool:
    """Whether the Python `def` on line `n` has a decorator above it, over comments and a decorator's
    own lines (`@pytest.fixture(\n    autouse=True\n)`)."""
    k = n - 1
    while k >= 0 and (not lines[k].strip() or lines[k].lstrip().startswith("#") or indent_of(lines[k]) > 0
                      or lines[k].lstrip().startswith(")")):
        k -= 1
    return k >= 0 and lines[k].startswith("@")


def file_helpers(lines: list, path: str) -> dict:
    """{name: (first line, last line, "function" or "const")} for each helper at the left edge
    (`HELPER_FUNCTION`, `HELPER_CONST`): a `const` that holds a function counts as one; one whose value
    runs code when the file loads (`literal_value`) is no helper. A name declared twice maps to None."""
    python = path.endswith(".py")
    out: dict = {}
    for n, line in enumerate(lines):
        if not line[:1].strip() or test_decl(line) or (python and decorated(lines, n)):
            continue
        found = HELPER_FUNCTION.match(line)
        kind, name = "function", next((g for g in found.groups() if g), None) if found else None
        if name is None:
            const = (PY_CONST if python else HELPER_CONST).match(line)
            if const is None:
                continue
            name, end = const.group(1), helper_end(lines, n, python)
            value = "\n".join([line[const.end():]] + lines[n + 1:end + 1])
            arrow = None if python else ARROW.match(value)
            if arrow and arrow.group(0).rstrip().endswith("("):
                close = skip_code(value, arrow.end(), ")")
                arrow = arrow if close and re.match(r"\s*(?::[^=]*?)?=>", value[close:]) else None
            kind = None if binds_more(value) else "function" if arrow else "const" if literal_value(value, python) else None
            if kind is None:
                out[name] = None if name in out else (n, end, None)
                continue
        out[name] = None if name in out else (n, helper_end(lines, n, python), kind)
    return out


def helper_tests(lines: list, n: int, path: str, tables=None, helpers=None, memo=None):
    """The names of the tests a change to line `n` (from 0) can reach when it sits in a helper at the
    left edge (`file_helpers`): the tests that call it, through any helper that calls it in turn.
    None — the whole file — unless every use of each such helper in the file is a call (any use of a
    constant) inside a named test or another such helper: a use anywhere else — a set-up hook, the
    file's top level, a value passed on — may reach any test."""
    tables = table_tests(lines) if tables is None else tables
    helpers = file_helpers(lines, path) if helpers is None else helpers
    spans = {name: h for name, h in helpers.items() if h}
    start = next((name for name, h in spans.items() if h[0] <= n <= h[1]), None)
    if start is None or spans[start][2] is None:
        return None
    memo = {} if memo is None else memo
    if start not in memo:
        memo[start] = callers(lines, path, tables, spans, start)
    return memo[start]


def callers(lines: list, path: str, tables: list, spans: dict, start: str):
    """`helper_tests` for the helper `start`: the tests that reach it, or None. A helper with no use in
    the file may be called by the framework by its name — `setup_module`, `init`, `FuzzX` — so it
    reaches every test; so does a test whose name is built (`${…}`) or `TestMain`, which no name runs."""
    quiet, jsx = comment_lines(lines, path), path.endswith((".jsx", ".tsx"))
    names, seen, todo = set(), {start}, [start]
    while todo:
        name = todo.pop()
        first, last, kind = spans[name]
        used = False
        for k, line in enumerate(lines):
            if first <= k <= last or k in quiet:
                continue
            for found in re.finditer(r"(?<![\w$])" + re.escape(name) + r"(?![\w$])", line):
                call = re.match(r"\s*(?:<[^()<>]*>\s*)?\(", line[found.end():]) or \
                    (jsx and re.search(r"</?$", line[:found.start()]))
                if kind == "function" and not call:
                    return None
                used = True
                if path.endswith(".py") and test_decl(line):
                    return None  # a default value on a test's `def` line runs when the file loads
                test = test_around(lines, k, tables)
                if test is not None and ("${" in test or test == "TestMain"):
                    return None
                if test is not None:
                    names.add(test)
                    continue
                around = next((g for g, h in spans.items() if h[0] <= k <= h[1]), None)
                if around is None or spans[around][2] is None:
                    return None
                if around not in seen:
                    seen.add(around)
                    todo.append(around)
        if not used:
            return None
    return names


def touched_tests(project: Project, fork: str) -> dict:
    """{test file: (names at `fork`, names now)} — the tests a branch changed since `fork`, by the
    declaration above each line it removed or added; a line in a helper names the tests that call it
    (`helper_tests`). Both None — the whole file — when a change sits outside any test and any such
    helper, or the file is new or gone; a line no test can notice (`inert_lines`) is not such a change. A test added since `fork` is not among the names
    there; a test the branch removed is not among the names now."""
    done = git(project.root, "diff", "--relative", "--no-renames", "-U0", f"{fork}..HEAD", "--", ".", ":(exclude)spry")
    if done.returncode != 0:
        raise PlanError(f"git diff against {fork} failed: {done.stderr.strip()}")
    globs, prefix = project._test_globs(), git_prefix(project.root)
    files: dict = {}
    old = new = None
    at = [0, 0]
    for line in done.stdout.split("\n"):
        if line.startswith("diff --git "):
            old = new = None
        elif line.startswith("--- ") and old is None and new is None:
            old = line[6:] if line.startswith("--- a/") else ""
        elif line.startswith("+++ ") and new is None:
            new = line[6:] if line.startswith("+++ b/") else ""
            rel = new or old
            if rel and any(g.match(rel) for g in globs):
                files[rel] = {"old": old, "new": new, "removed": [], "added": []}
        elif line.startswith("@@"):
            found = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", line)
            at = [int(found.group(1)), int(found.group(2))] if found else [0, 0]
        elif (new or old) in files and line[:1] in "-+" and line:
            side = 0 if line[0] == "-" else 1
            files[new or old]["removed" if side == 0 else "added"].append(at[side])
            at[side] += 1
    out = {}
    for rel, f in files.items():
        if not f["old"] or not f["new"]:
            out[rel] = (None, None)
            continue
        before = git(project.root, "show", f"{fork}:{prefix}{f['old']}").stdout.split("\n")
        after = git(project.root, "show", f"HEAD:{prefix}{f['new']}").stdout.split("\n")
        quiet = inert_lines(before, after, f["new"])

        def owners(lines, numbers, side):
            tables, helpers, memo, out = table_tests(lines), None, {}, []
            for n in numbers:
                if 0 < n <= len(lines) and lines[n - 1].strip():
                    name = test_around(lines, n - 1, tables)
                    if name is not None:
                        out.append(name)
                    elif n - 1 not in quiet[side]:  # in a helper: the tests that call it, else the whole file
                        helpers = file_helpers(lines, f["new"]) if helpers is None else helpers
                        reached = helper_tests(lines, n - 1, f["new"], tables, helpers, memo)
                        out.extend([None] if reached is None else reached)
            return out
        gone, came = owners(before, f["removed"], 0), owners(after, f["added"], 1)
        if None in gone or None in came:
            out[rel] = (None, None)
            continue
        there, here = test_names(before), test_names(after)
        out[rel] = (set(gone) | (set(came) & there), set(came) | (set(gone) & here))
    return out


def names_pattern(names) -> str:
    """Test names as one regular expression, `a|b`, each name's characters taken literally but for a
    table test's placeholders (`$kind`, `%s`), which match any row's value. A plain name that holds
    one matches a little more than itself, never less."""
    def one(name):
        parts = NAME_FORMAT.split(name)
        holes = ["%" if hole == "%%" else None for hole in NAME_FORMAT.findall(name)] + [""]
        return "".join(re.sub(r"([\\^$.|?*+()\[\]{}])", r"\\\1", part + (hole or "")) + ("" if hole is not None else ".*")
                       for part, hole in zip(parts, holes))
    return "|".join(one(n) for n in sorted(names))


def fill_command(command: str, files: list, names=None) -> str:
    """A command with `{files}` (and `{names}`) filled in, each quoted for the shell."""
    out = command.replace("{files}", " ".join(shell_quote(f) for f in files))
    return out if names is None else out.replace("{names}", shell_quote(names_pattern(names)))


def coverage_config(project: Project) -> dict | None:
    """`falsify.coverage`, or None when nothing runs tests with coverage. Each runner may carry its own
    `coverage` (`{files}`) and `coverage_named` (`{files}` and `{names}`) — run in the runner's folder,
    as its tests are — and its own `lcov`; `falsify.coverage`'s `command`, `named` and `lcov` serve a
    runner that has none."""
    given = project.config.get("falsify", {}).get("coverage") or {}
    table = project.config.get("falsify", {}).get("runners") or []
    if not isinstance(given, dict):
        raise PlanError("falsify.coverage is {\"command\": \"… {files} …\", \"named\": \"… {files} … {names} …\", "
                        "\"lcov\": \"coverage/lcov.info\"}, or each runner's `coverage`, `coverage_named` and `lcov`")
    if not given.get("command") and not any(isinstance(r, dict) and r.get("coverage") for r in table):
        return None
    for where, command, named, lcov in [("falsify.coverage", given.get("command"), given.get("named"), given.get("lcov"))] + \
            [(f"runner {n}", r.get("coverage"), r.get("coverage_named"), r.get("lcov") or given.get("lcov"))
             for n, r in enumerate(table, 1) if isinstance(r, dict) and r.get("coverage")]:
        if not command:
            continue
        if "{files}" not in str(command) or (named and not ("{files}" in str(named) and "{names}" in str(named))):
            raise PlanError(f"{where}: a coverage command needs `{{files}}`, and its named one `{{files}}` and `{{names}}`")
        if not lcov:
            raise PlanError(f"{where}: say where the coverage run writes its lcov file (`lcov`, from the runner's folder)")
    return given


def lcov_files(tree: str, pattern: str) -> list:
    return sorted(glob.glob(os.path.join(tree, pattern), recursive=True))


def read_lcov(tree: str, path: str, cwd: str | None = None) -> dict:
    """{file relative to `tree`: {line numbers run}} from one lcov file. A file's path may be absolute,
    or relative to the folder the run ran in, the tree, the lcov file's folder or the one above it."""
    out: dict = {}
    real = os.path.realpath(tree)
    current = None
    bases = [b for b in (cwd, tree, os.path.dirname(path), os.path.dirname(os.path.dirname(path))) if b]
    for line in read(path).split("\n"):
        if line.startswith("SF:"):
            name, current = line[3:].strip(), None
            for at in ([""] if os.path.isabs(name) else bases):
                full = os.path.realpath(os.path.join(at, name))
                if os.path.isfile(native(full)) and full.startswith(real + os.sep):
                    current = out.setdefault(os.path.relpath(full, real).replace(os.sep, "/"), set())
                    break
        elif line.startswith("DA:") and current is not None:
            parts = line[3:].split(",")
            if len(parts) >= 2 and parts[0].isdigit() and parts[1].strip().lstrip("-").isdigit() and int(parts[1]) > 0:
                current.add(int(parts[0]))
        elif line.startswith("end_of_record"):
            current = None
    return out


def named_coverage(runner: dict, cover: dict):
    """The command that runs a runner's tests by name with coverage: its `coverage_named`, or
    `falsify.coverage.named` for a runner with no `coverage` of its own. None: named tests run whole."""
    return runner.get("coverage_named") or (cover.get("named") if not runner.get("coverage") else None)


def covered_lines(project: Project, tree: str, tests: dict, env: dict | None = None) -> tuple:
    """({source file: {lines run, spaces taken out}}, [notes]) — what `tests` ({test file: names, or
    None for the whole file}) reached, run with coverage in `tree`: once for each runner and folder
    the falsify runners put them in, in that folder — the named tests by the named command, the rest
    whole — reading the lcov file each run writes there."""
    cover = coverage_config(project) or {}
    table = runners(project)
    timeout = int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout")))
    reached: dict = {}
    notes = []
    for (index, cwd), files in group_files(project, list(tests)).items():
        runner = table[index]
        command = runner.get("coverage") or cover.get("command")
        named_command = named_coverage(runner, cover)
        lcov = runner.get("lcov") or cover.get("lcov")
        if not command:
            raise PlanError(f"falsify runner {index + 1} (`{runner['command'][:60]}`) has no `coverage` command, and "
                            f"{', '.join(files[:2])} runs under it — give it one, or unset the coverage settings")
        here = in_tree(project, tree, cwd)
        rel = lambda fs: [os.path.relpath(os.path.join(tree, f), here).replace(os.sep, "/") for f in fs]  # noqa: E731
        named = {f: tests[f] for f in files if tests[f] and named_command}
        whole = sorted(f for f in files if tests[f] is None or (tests[f] and not named_command))
        runs = ([fill_command(command, rel(whole))] if whole else []) + \
            ([fill_command(named_command, rel(sorted(named)), set().union(*named.values()))] if named else [])
        for line in runs:
            for stale in lcov_files(here, lcov):
                os.remove(native(stale))
            code, output = run_command(line, here, timeout, env)
            found = lcov_files(here, lcov)
            last = (ANSI.sub("", output).strip().split("\n") or [""])[-1]
            where = project.rel(cwd) if cwd != project.root else "."
            if not found:
                why = "timed out" if code is None else f"exited {code}" + (f": {last}" if last else "")
                raise PlanError(f"the coverage run in {where} wrote no {lcov} — `{line}` {why}")
            if code != 0:
                notes.append(f"the coverage run in {where} exited {code}" + (f" ({last})" if last else "")
                             + " — its lcov is used as written")
            for path in found:
                for source, numbers in read_lcov(tree, path, here).items():
                    reached.setdefault(source, set()).update(numbers)
    out = {}
    for source, numbers in reached.items():
        try:
            lines = read(os.path.join(tree, source)).split("\n")
        except (OSError, UnicodeDecodeError):
            continue
        out[source] = {unspaced(lines[n - 1]) for n in numbers if 0 < n <= len(lines)}
    return out, notes


@contextlib.contextmanager
def scratch_tree(project: Project, commit: str, say=print):
    """A worktree of `commit` for one run — sharing this tree's installed dependencies, set up as a
    falsify slot is — removed after. Yields (the project's folder in it, its environment)."""
    parent = tempfile.mkdtemp(prefix=SLOT_PREFIX + "cover-")
    held = take_home(parent)  # `worktree prune` leaves a tree alone while its run holds it
    tree = os.path.join(parent, "w")
    done = git(project.root, "worktree", "add", "--detach", "-q", tree, commit)
    if done.returncode != 0:
        held.close()
        shutil.rmtree(parent, ignore_errors=True)
        raise PlanError(f"git worktree add failed: {done.stderr.strip()}")
    inner = os.path.join(tree, git_prefix(project.root))
    share = shared_paths(project)
    env = {**slot_env(1, 1), **WORKTREE_ENV, **worktree_env(project)}
    try:
        for rel in share:
            link = os.path.join(inner, rel)
            if not os.path.exists(native(link)):
                os.makedirs(native(os.path.dirname(link)), exist_ok=True)
                borrow(project, os.path.join(project.root, rel), link, rel)
        prepare_slot(project, inner, env, int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout"))), say)
        yield inner, env
    finally:
        if all(unborrow(os.path.join(inner, rel)) for rel in share):
            git(project.root, "worktree", "remove", "--force", tree)
        held.close()
        shutil.rmtree(parent, ignore_errors=True)
        git(project.root, "worktree", "prune")


def usual_file_seconds(project: Project) -> dict:
    """{test file, as a runner or report named it: seconds} — the latest the step log has for each
    (§17), else its total in the JUnit report (`tests.junit`)."""
    out: dict = {}
    try:
        for seconds, where, _name in junit_cases(project):
            out[where] = out.get(where, 0) + seconds
    except SystemExit:
        pass
    for row in pace_steps(project):
        for record in (row.get("picked") or {}).values():
            for name, seconds in record.get("top") or []:
                if isinstance(seconds, (int, float)):
                    out[name] = seconds
    return out


def file_seconds(usual: dict, rel: str):
    """A test file's usual seconds from `usual_file_seconds`, matched by its path's end: a runner in a
    package prints the path from there."""
    if rel in usual:
        return usual[rel]
    hits = [k for k in usual if rel.endswith("/" + k.lstrip("./")) or k.replace("\\", "/").endswith("/" + rel)]
    return usual[max(hits, key=len)] if hits else None


def falsify_estimate_tests(project: Project, wanted: list, say=print) -> list:
    """`falsify estimate --tests <file>[::<name>]…` — what proving a change to these tests would cost,
    before the change exists: the guards they reach (with `falsify.coverage`, run once here) or every
    guard in the code they import, the test-file runs those ask for, and the time from each file's
    usual seconds. Lines, the first `estimate · …`."""
    tests: dict = {}
    for spec in wanted:
        rel, _, name = spec.partition("::")
        rel = posixpath.normpath(rel.replace("\\", "/"))
        if not os.path.isfile(native(os.path.join(project.root, rel))):
            raise PlanError(f"no test file {rel}")
        if not name:
            tests[rel] = None
        elif tests.get(rel, set()) is not None:
            tests.setdefault(rel, set()).add(name)
    imports = {rel: imported_names(read(os.path.join(project.root, rel))) for rel in tests}
    usual = usual_file_seconds(project)
    seconds = {rel: file_seconds(usual, rel) for rel in tests}
    known = None if None in seconds.values() else sum(seconds.values())
    reached, notes = None, []
    if coverage_config(project) is not None:
        with heavy_lock(project, "falsify estimate", say, known):
            reached, notes = covered_lines(project, project.root, tests, worktree_env(project))
    rule, rows, by_file = control_rule(project), [], {}
    for path, source in imported_lines(project, imports):
        by_file.setdefault(path, []).append(source)
    for path, sources in by_file.items():
        text, counts = "\n".join(sources), collections.Counter(sources)
        for source in sources:
            if counts[source] != 1 or INVARIANT_MARK.search(source):
                continue
            if reached is not None and unspaced(source) not in reached.get(path, ()):
                continue
            if is_control(source, text, rule):
                rows.append([t for t in tests if source_name(path) in imports[t]])
    runs = sum(len(r) for r in rows)
    out = f"{len(rows)} control{'s' if len(rows) != 1 else ''} · {runs} test-file run{'s' if runs != 1 else ''}"
    total = None
    if known is not None:
        total = sum(seconds[t] for r in rows for t in r) + (known if rows else 0)
        out += f" · about {duration(total)}, from each file's usual time and a baseline run of each"
    else:
        each = falsify_per_control(project, True)
        if each is not None and rows:
            total = each * len(rows)
            out += f" · about {duration(total)} at {duration(each)} a control, as the last runs took"
        elif rows:
            out += " · no usual time yet"
    said = ["estimate · " + out]
    cap = float(tidy_config(project)["falsify_cap"])
    if total is not None and total > cap * 60:
        said.append(over_cap(total, cap, rows, seconds if known is not None else {}))
    said.append(("reached by the tests named, run once with coverage" if reached is not None else
                 "every guard in the code they import — set falsify.coverage to count only the ones they reach"))
    missing = sorted(t for t, s in seconds.items() if s is None)
    if missing:
        said.append("no usual time for " + ", ".join(missing[:3]) + (" …" if len(missing) > 3 else "")
                    + " — the gate or test-all records one")
    return said + notes


def over_cap(total: float, cap: float, rows: list, seconds: dict) -> str:
    """What to do with a proof over `tidy.falsify_cap`. When one test file's runs are most of it —
    each control reruns the whole file — smaller groups rerun it just the same: the file is split
    first, its own task, and the merges are estimated again in the part they land in (§28)."""
    share = {t: s * (1 + sum(1 for r in rows if t in r)) / total for t, s in seconds.items() if s}
    big = max(share, key=share.get) if share else None
    if big and share[big] > 0.5:
        return (f"over tidy.falsify_cap ({duration(cap * 60)}): {round(100 * share[big])}% of it is {big}'s runs, "
                f"{duration(seconds[big])} each, once per control — smaller groups rerun it whole just the same. "
                f"Split {big} first (`tidy: split`, its own task; the merges wait on it), then estimate the merges "
                "again in the file each lands in")
    return (f"over tidy.falsify_cap ({duration(cap * 60)}): smaller — one merge group, one helper, one package — "
            "until each part fits")


def whole_reached(project: Project, fork: str, touched: dict, notes: list | None = None) -> dict:
    """{source file: {lines run, spaces taken out}} — what the tests a branch changed reached as they
    were at `fork`, run once there with `falsify.coverage`. A guard none of them reached cannot have
    lost the test that noticed it. A test added since `fork` lost nothing, so is not run."""
    prefix = git_prefix(project.root)
    there = {rel: before for rel, (before, _after) in touched.items()
             if (before is None or before) and git(project.root, "cat-file", "-e", f"{fork}:{prefix}{rel}").returncode == 0}
    if not there:
        if notes is not None:
            notes.append(f"coverage: no test that was there at {fork[:9]} changed — nothing it noticed can be lost")
        return {}
    say = (lambda line: notes.append(line)) if notes is not None else (lambda *_: None)
    with heavy_lock(project, "falsify coverage", print):
        with scratch_tree(project, fork, say) as (tree, env):
            reached, said = covered_lines(project, tree, there, env)
    if notes is not None:
        cover, table = coverage_config(project) or {}, runners(project)
        unnamed = sorted(f for (index, _cwd), files in group_files(project, sorted(there)).items()
                         if not named_coverage(table[index], cover) for f in files if there[f])
        named = sum(len(n) for rel, n in there.items() if n and rel not in unnamed)
        outside = sorted(rel for rel, n in there.items() if n is None)
        whole = [f"{len(fs)} whole file{'s' if len(fs) != 1 else ''} ({why}: {', '.join(fs[:3])})"
                 for fs, why in ((outside, "a change outside any test"), (unnamed, "no `coverage_named` for their runner"))
                 if fs]
        notes.append(f"coverage: ran {named} changed test{'s' if named != 1 else ''} by name"
                     + "".join(f" and {w}" for w in whole) + f" at {fork[:9]}")
        notes.extend(said)
    return reached


def falsify_suggest(project: Project, slice_id: str, base: str, fallback: bool = True, notes: list | None = None,
                    whole: bool = False) -> list:
    """A draft plan from the source lines this branch added: the lines that refuse, stop or decide.
    A line the branch only moved — its text was removed elsewhere in the same diff — is left out: its
    tests were another slice's. With no guard among them, the lines that compute or store something
    are offered instead (`fallback`), so a slice that changes a value — a key, a digest — still has
    candidates. `notes` collects what a person should know about the draft.
    `whole`: for a branch that changed only tests — the guards of the code its changed tests import,
    expected of those test files, so a merge of tests shows what they still notice (`run --before`)."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise PlanError(f"no slice {slice_id}")
    story = item.parent.id if item.parent and item.parent.type == "story" else None
    expect = [f"{story}/{ac}" for ac in item.fm.get("covers") or []] if story else []
    if item.parent and item.parent.type in ("bug", "task"):
        expect = [item.parent.id]  # no criteria: its tests cite the bug or the task
    rule = control_rule(project)
    dropped: collections.Counter = collections.Counter()
    reached = None
    if whole:
        changed, added, imports = whole_sources(project, base)
        removed, expect, fallback = collections.Counter(), changed, False
        if notes is not None:
            notes.append(f"whole: {len({p for p, _ in added})} source files imported by {len(changed)} changed test "
                         f"files — {', '.join(changed[:3])}{' …' if len(changed) > 3 else ''}")
        fork = fork_point(project, base)
        touched = touched_tests(project, fork)
        names_now = {rel: after for rel, (_before, after) in touched.items()}
        if coverage_config(project) is not None and changed:
            reached = whole_reached(project, fork, touched, notes)
    else:
        added, removed = diff_source(project, base, dropped)
    texts: dict = {}

    def text_of(path):
        if path not in texts:
            try:
                texts[path] = read(os.path.join(project.root, path))
            except (OSError, UnicodeDecodeError):
                texts[path] = ""
        return texts[path]

    def once(path, source):
        return text_of(path).count(source) == 1

    cited = list(expect) if whole else \
        sorted({path for ref in expect for path, _, _ in project.tests.get(ref, []) + project.item_tests.get(ref, [])})

    def entry(path, source, with_, label):
        out = {"control": " ".join(source.split())[:70], "file": path, "find": source,
               "with": with_, "mutation": label, "expect": list(expect)}
        if whole:
            out["whole"] = True  # only the changed tests that import this file can notice it, so only they are expected
            out["expect"] = out["files"] = [t for t in changed if source_name(path) in imports[t]]
            names = set().union(*(names_now.get(t) or set() for t in out["files"])) if out["files"] else set()
            if names:  # the changed tests by name first, where a runner has `named`; the whole files after
                out["names"] = sorted(names)
        elif cited:  # only the tests that can notice: those naming the source file; none → nothing to run
            out["files"] = naming_tests(project, path, cited)
        return out

    plan, moved, marked, unreached = [], 0, 0, 0
    for path, source in added:
        if once(path, source) and is_control(source, text_of(path), rule):
            if reached is not None and unspaced(source) not in reached.get(path, ()):
                unreached += 1
                continue
            squeezed = unspaced(source)
            if removed[squeezed] > 0:
                removed[squeezed] -= 1
                moved += 1
                continue
            if INVARIANT_MARK.search(source):
                marked += 1
                continue
            for with_, label in mutations_for(source, *neighbours(text_of(path), source))[:1]:
                plan.append(entry(path, source, with_, label))
    if notes is not None:
        if reached is not None:
            notes.append(f"coverage: {len(plan)} of {len(plan) + unreached} guards reached by the changed tests at "
                         f"{fork[:9]} are drafted; {unreached} no changed test reached {'are' if unreached != 1 else 'is'} "
                         "left out — only a test that reached a guard can lose it")
        if moved:
            notes.append(f"{moved} guard{'s' if moved != 1 else ''} the branch only moved "
                         f"{'are' if moved != 1 else 'is'} left out: the text was removed elsewhere in the same diff, "
                         "spaces aside")
        if marked:
            notes.append(f"{marked} guard{'s' if marked != 1 else ''} marked `invariant` "
                         f"{'are' if marked != 1 else 'is'} left out: no test can reach {'them' if marked != 1 else 'it'}")
        if dropped:
            notes.append(f"{sum(dropped.values())} added line{'s' if sum(dropped.values()) != 1 else ''} in "
                         "`falsify.exclude` left out — " + ", ".join(f"{n} by {g}" for g, n in dropped.most_common()))
        unwritten = sum(1 for e in plan if e["mutation"] == WRITE_ONE)
        if unwritten:
            notes.append(f"{unwritten} control{'s' if unwritten != 1 else ''} with `mutation: {WRITE_ONE}`: deleting the "
                         "line would not parse — set `with` and `mutation` before the run")
        unnamed = sum(1 for e in plan if e.get("files") == [])
        if unnamed:
            notes.append(f"{unnamed} control{'s' if unnamed != 1 else ''} with `files: []`: no test citing `expect` names the "
                         "source file, so the run reports `survived` without running — write a test that does, or remove "
                         "`files` to run them all")
    if plan or not fallback:
        return plan
    for path, source in added:
        if len(plan) == FALLBACK_CONTROLS:
            break
        if STATEMENT_LINE.match(source) and once(path, source) and whole_statement(source, *neighbours(text_of(path), source)):
            plan.append(entry(path, source, "", "delete the line — no guard was added; keep the lines a test must notice"))
    return plan


# ---------------------------------------------------------------- commands

def cmd_runs(project, args) -> int:
    print("\n".join(runs_report(project)))
    return 0


command("runs", "the heavy runs in this clone — gates, falsify — each with its step and about how long is left",
        None, cmd_runs, needs="light")


def args_statusline(p):
    p.add_argument("--after", metavar="COMMAND", help="a status line to run first, whose line is kept")
    p.add_argument("--install", action="store_true", help="set Claude Code's status line to this, in .claude/settings.local.json")
    p.add_argument("--remove", action="store_true", help="take it out again, putting back the status line you had")


def cmd_statusline(project, args) -> int:
    if not (args.install or args.remove):
        print(statusline(sys.stdin.read() if not sys.stdin.isatty() else "", args.after, args.root))
        return 0
    print("\n".join(statusline_install(project, args.remove)))
    return 0


command("statusline", "Claude Code's status line: this clone's heavy runs (reads the session's JSON on stdin)",
        args_statusline, cmd_statusline, needs=lambda args: "light" if args.install or args.remove else "none")


def args_falsify(p):
    fsub = p.add_subparsers(dest="action", required=True)
    q = fsub.add_parser("suggest", help="draft a plan from the source lines this branch added")
    q.add_argument("slice")
    q.add_argument("--base", help="branch to diff against (default: main_branch in config)")
    q.add_argument("--out", help="where to write the plan (default: .spry/falsify/<slice>.json)")
    q.add_argument("--whole", action="store_true", help="for a branch that changed only tests: the guards of the "
                   "code its changed tests import, expected of those tests (/spry:test-review)")
    q = fsub.add_parser("estimate", help="what proving a change to these tests would cost, before it is made "
                        "(/spry:test-review, /spry:tidy)")
    q.add_argument("--tests", nargs="+", required=True, metavar="FILE[::NAME]",
                   help="test files, or tests in them by name")
    q = fsub.add_parser("run", help="remove each control, run the tests that should notice, restore")
    q.add_argument("plan")
    q.add_argument("--dry-run", action="store_true", help="validate and list what would run")
    q.add_argument("--record", metavar="SLICE", help="write the results into this slice's Falsify table; "
                   "rows of controls not run stay")
    q.add_argument("--replace", action="store_true", help="with --record: drop the rows this run did not write")
    q.add_argument("--before", metavar="REF", help="run each survivor again where the branch left REF: caught there "
                   "means the branch lost the test that noticed")
    q.add_argument("--jobs", type=int, help="worktrees to run in parallel (default: falsify.parallel; 1 = serial)")
    q.add_argument("--for", dest="span", metavar="TIME", help="a run in pieces: start no control after TIME (30m, 1h, "
                   "1h30m) and record what ran; the next run skips every control with a row (needs --record)")
    q.add_argument("--again", action="store_true", help="with --for: run the controls that have a row too")
    q.add_argument("--no-warm", action="store_true", help="every runner cold, as with no `warm` in the config")
    q.add_argument("--compare", action="store_true", help="each control warm, then cold: the cold result is kept, and "
                   "every difference is said and logged in .spry/falsify/compare.jsonl")
    q = fsub.add_parser("warm-check", help="prove each runner's `warm` on this project: start it, compare its baseline "
                        "with the cold one, run the self-check (writes no config)")
    q.add_argument("--plan", help="check on this plan's first test file and control for each runner")
    q.add_argument("--try", dest="candidate", metavar="COMMAND", help="a candidate `warm` line, tested in memory "
                   "(needs --runner)")
    q.add_argument("--runner", type=int, metavar="N", help="the runner --try is for, counted from 1")
    q.add_argument("--slot", type=int, default=1, help="the slot number its environment gets (default 1)")


def cmd_falsify(project, args) -> int:
    try:
        if args.action == "estimate":
            print("\n".join(falsify_estimate_tests(project, args.tests)))
            return 0
        if args.action == "warm-check":
            return warm_check(project, plan_path=args.plan, candidate=args.candidate, runner_n=args.runner, slot=args.slot)
        if args.action == "suggest":
            base = args.base or project.config.get("main_branch", default("main_branch"))
            notes: list = []
            plan = falsify_suggest(project, args.slice, base, notes=notes, whole=args.whole)
            out = args.out or os.path.join(project.root, ".spry", "falsify", f"{args.slice}.json")
            os.makedirs(native(os.path.dirname(out)), exist_ok=True)
            write(out, json.dumps(plan, indent=2, ensure_ascii=False) + "\n")
            if not plan and not args.whole and not added_or_none(project, base):
                print("the branch adds no source lines — nothing to falsify; merge-check accepts an empty table")
                return 0
            print(f"{len(plan)} candidate control{'s' if len(plan) != 1 else ''} → {project.rel(out)}")
            if plan:
                print("estimate · " + falsify_estimate(project, plan))
            if plan and not plan[0]["expect"]:
                print("fill in `expect` — the slice covers no story criteria and is not under a bug or a task; "
                      "name a test file if one guards it")
            for note in notes:
                print(note)
            if plan:
                print("keep every control — `merge-check` blocks one with no row; narrow each `expect` to the criteria "
                      "it serves; one that cannot run (a clock, a network) gets the row `skipped — <reason>`; fixtures and demo "
                      "data go in `falsify.exclude`, a guard no test can reach takes a `// invariant` comment")
            print(f"then: falsify run {project.rel(out)} --dry-run, and with --record {args.slice}")
            return 0
        if not args.dry_run and pull_main(project, print) == "conflict":
            return 1
        started, cpu = time.time(), children_cpu()
        WARM_MODES.clear()
        WARM_OFF[0] = bool(args.no_warm)
        WARM_COMPARE[0] = [] if args.compare else None
        if args.compare and args.no_warm:
            raise PlanError("--compare runs each control warm and cold: not with --no-warm")
        stop, done = None, frozenset()
        if args.span:
            span = parse_span(args.span)
            if not args.record:
                raise PlanError("a run in pieces keeps what each piece ran: add --record SL-n")
            if args.replace:
                raise PlanError("--replace would drop the rows the earlier pieces wrote — not with --for")
            # the time waited for the lock is not the run's: other sessions ran in it
            stop = lambda: time.time() - started - LOCK_WAITED[0] >= span  # noqa: E731
            item = project.items.get(args.record)
            if item is not None and not args.again:  # a pending row is checked again, never skipped
                done = falsify_keys(item) - falsify_pending_keys(item)
        stopped = False
        try:
            results = falsify_run(project, args.plan, dry=args.dry_run, jobs=args.jobs, stop=stop, done=done,
                                  before=args.before)
        except Interrupted as e:  # what finished is recorded; a survivor `--before` did not reach is pending
            results, stopped = e.results, True
            if args.before:
                results = falsify_pending(project, results, args.before)
        if args.before and not args.dry_run and not stopped:
            try:
                results = falsify_before(project, results, args.before, jobs=args.jobs, stop=stop)
            except Interrupted as e:
                results, stopped = e.results, True
        if not args.dry_run and not stopped:
            waited = round(LOCK_WAITED[0], 1)
            counts = {r: sum(1 for _, x, _ in results if x == r) for r in ("caught", "survived", "unreliable")}
            spent = children_cpu()
            pace_log(project, "falsify", time.time() - started - waited, controls=len(results),
                     **({"waited": waited} if waited >= 0.1 else {}),
                     **({"cpu": round(spent - cpu, 1)} if cpu is not None and spent is not None else {}),
                     **({"mode": dict(sorted(WARM_MODES.items()))} if WARM_MODES else {}),
                     **({"trials": sorted(warm_trials(project))} if WARM_MODES and warm_trials(project) else {}),
                     **({"whole": True} if plan_whole([e for e, _, _ in results]) else {}), **counts)
            claim_touch(project)
    except PlanError as e:
        print("plan refused: " + str(e), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted — every file was restored", file=sys.stderr)
        return 130
    if results:
        rows = falsify_rows(results)
        print("\n| Control | Mutation | Expect | Result |\n|---|---|---|---|\n" + "\n".join(rows))
        if args.record:
            try:
                doc, kept = record_falsify(Project(project.root), args.record, rows, replace=args.replace)
                print("recorded in " + project.rel(doc))
                if kept:
                    print(f"kept {kept} row{'s' if kept != 1 else ''} this run did not touch — "
                          "a control whose line has changed since keeps its old row: `--replace` with the whole plan drops it")
            except PlanError as e:
                print(str(e), file=sys.stderr)
                return 1
        if stopped:
            print(f"interrupted — every file was restored; the {len(results)} control{'s' if len(results) != 1 else ''} "
                  f"that finished {'are recorded' if args.record else 'are above'}", file=sys.stderr)
            return 130
        survivors = sum(1 for _, r, _ in results if r == "survived")
        if survivors:
            print(f"{survivors} survived — each needs a new test or a written reason before the slice closes: "
                  "write the test and run a plan of only the survivors (`--record` keeps the other rows), or, when "
                  "no test should catch it, write the reason after `survived` in its row for a person to accept")
        if WARM_COMPARE[0] is not None:
            differ = len(WARM_COMPARE[0])
            print("compare · " + (f"{differ} control{'s' if differ != 1 else ''} differed warm and cold — the cold results are "
                                  "kept; each is in .spry/falsify/compare.jsonl" if differ else
                                  "warm and cold agreed on every control" if "compare" in WARM_MODES.values() else
                                  "no runner ran warm, so nothing was compared"))
        unreliable = sum(1 for _, r, _ in results if r == "unreliable")
        if unreliable:
            print(f"{unreliable} unreliable — the tests were red, timed out or broke before the control was tried "
                  "(each row's note says which): fix that first, then run those controls again")
    if stopped:
        print("interrupted — every file was restored; no control had finished", file=sys.stderr)
        return 130
    return 0


command("falsify", "prove a slice's tests notice its safeguards", args_falsify, cmd_falsify)
# module: warm.py
# A warm runner (CH-165): one long-lived test process per runner, folder and slot, which runs each
# control's tests in place of a fresh process per control. Opt in per runner with `warm`; a runner
# without it runs exactly as before. spry depends on the protocol below, not on vitest: its vitest
# driver is one program that speaks it, and a project may name its own (DESIGN.md §16).

WARM_PREFIX = "@@spry@@ "  # a reply line; every other line a driver prints is the tests' own output
WARM_PROTOCOL = 1
WARM_CAP = 4               # drivers alive at once in one slot
WARM_EVERY = 50            # controls a driver runs before it is started again
WARM_QUIT = 10             # seconds a driver has to stop after `quit`
WARM_BREAKER = "@@ spry self-check ("  # a line JavaScript, TypeScript and Python cannot parse
WARM_START = 2.0     # seconds a fresh test process spends before its first test, when nothing better is known
WARM_MARGIN = 2.0    # warm only where the start-ups it saves come to twice its setup: 4 controls and up
WARM_NO_TEST = "^@@spry: no test has this name@@$"  # the self-check's: the file loads, no test runs
WARM_MAP_OFF = [False]   # `run --before`: every survivor runs on all its files at the fork (the map's rule)
# A test file that starts a child process: v8 coverage in the test's process cannot see a line run there.
WARM_SPAWNS = re.compile(r"child_process|worker_threads|\bnew Worker\(|\bspawn(?:Sync)?\(|\bexec(?:Sync|File(?:Sync)?)\(|"
                         r"(?<![.\w])exec\(|\bfork\(|\bexeca\b|\bsubprocess\b")
# Words on a mutated line that bind a name: deleting one can change what a name means where the line never runs.
WARM_BINDS = re.compile(r"(?:^|[^=!<>])=(?:$|[^=])|:=|\b(?:import|from|def|class|for|with|except|del|global|nonlocal|"
                        r"var|let|const|function|export|as)\b")
WARM_MODES: dict = {}      # runner number → "warm" | "cold", for pace's falsify line (§17)
WARM_OFF = [False]         # `--no-warm`
WARM_COMPARE: list = [None]  # `--compare`: the controls whose warm and cold results differ


def children_cpu():
    """User and system seconds this process's finished children used, or None where `resource` is missing."""
    try:
        import resource
    except ImportError:
        return None
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    return used.ru_utime + used.ru_stime


class DriverGone(Exception):
    """A driver that exited, timed out or could not be written to."""

    def __init__(self, why: str, timed_out: bool = False):
        super().__init__(why)
        self.timed_out = timed_out


class Driver:
    """One warm runner's process: JSON requests on its stdin, `@@spry@@ {…}` replies on its stdout.
    Its own process group, as a runner's command has, so stopping it stops its workers too."""

    def __init__(self, command: str, cwd: str, env: dict | None):
        import queue
        self.proc = subprocess.Popen(**shell(command), cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", bufsize=1,
                                     start_new_session=True, env={**os.environ, **env} if env else None)
        self.replies = queue.Queue()
        self.stderr = collections.deque(maxlen=50)  # drained, so a chatty test cannot fill the pipe and hang it
        self.threads = [threading.Thread(target=self._read, daemon=True), threading.Thread(target=self._drain, daemon=True)]
        for thread in self.threads:
            thread.start()

    def _read(self):
        for line in self.proc.stdout:
            if line.startswith(WARM_PREFIX):
                try:
                    reply = json.loads(line[len(WARM_PREFIX):])
                except ValueError:
                    reply = None
                self.replies.put(reply if isinstance(reply, dict) else {"error": "a reply that is not a JSON object"})
        self.replies.put(None)

    def _drain(self):
        for line in self.proc.stderr:
            self.stderr.append(line.rstrip("\n"))

    def last(self) -> str:
        return next((ANSI.sub("", line).strip() for line in reversed(self.stderr) if line.strip()), "")

    def gone(self) -> str:
        try:
            code = self.proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            code = None
        last = self.last()
        return ("it stopped answering" if code is None else f"it exited {code}") + (f": {last}" if last else "")

    def ask(self, request: dict, timeout: float) -> dict:
        import queue
        try:
            self.proc.stdin.write(json.dumps(request) + "\n")
            self.proc.stdin.flush()
        except (OSError, ValueError):
            raise DriverGone(self.gone()) from None
        try:
            reply = self.replies.get(timeout=timeout)
        except queue.Empty:
            raise DriverGone("timed out", timed_out=True) from None
        if reply is None:
            raise DriverGone(self.gone())
        return reply

    def close(self):
        """`quit`, so the runner's teardown runs; whatever is still alive after WARM_QUIT seconds is killed."""
        if self.proc.poll() is None:
            deadline = time.time() + WARM_QUIT
            try:
                self.ask({"op": "quit"}, WARM_QUIT)
                self.proc.wait(timeout=max(0.1, deadline - time.time()))
            except (DriverGone, subprocess.TimeoutExpired):
                pass
        self.kill()

    def kill(self):
        """Stop it and everything it started, now, and let go of its pipes."""
        stop_group(self.proc)
        for thread in self.threads:
            thread.join(timeout=2)
        # A pipe a reader still reads is left open: closing it would wait for whatever still holds its
        # other end — a server `globalSetup` started outside the process group — for as long as it lives.
        for stream, reader in ((self.proc.stdin, None), (self.proc.stdout, self.threads[0]), (self.proc.stderr, self.threads[1])):
            if reader is None or not reader.is_alive():
                try:
                    stream.close()
                except (OSError, ValueError):
                    pass


def warm_driver_path(project: Project) -> str:
    return os.path.join(project.root, ".spry", "falsify", "driver.mjs")


def warm_command(project: Project, runner: dict, given: str | None = None) -> str:
    """A runner's `warm`, with `{driver}` the shell-quoted path of spry's warm driver (the one a stack module marks `default`) — written from
    this tool, so the driver is always the tool's own version."""
    command = str(given if given is not None else runner.get("warm") or "")
    if "{driver}" in command:
        path = warm_driver_path(project)
        os.makedirs(native(os.path.dirname(path)), exist_ok=True)
        try:
            current = read(path)
        except (OSError, UnicodeDecodeError):
            current = None
        if current != STACK_DRIVER:
            write(path, STACK_DRIVER)
        command = command.replace("{driver}", shell_quote(path))
    return command


def warm_why_not(runner: dict) -> str:
    """Why a runner with `warm` still runs cold, or "" when it may run warm."""
    if runner.get("failed"):
        return "its own `failed` pattern decides `caught` from output, which a warm runner does not read"
    return ""


def warm_indexes(project: Project, table: list, say=None, used=None) -> dict:
    """{runner index: its warm command} for every runner that may run warm in this run — of those in
    `used`, the runners its plan's tests run under."""
    asked = {i: r for i, r in enumerate(table) if str(r.get("warm") or "").strip() and (used is None or i in used)}
    if not asked or WARM_OFF[0]:
        return {}
    if WINDOWS:
        if say:
            say("warm · not tried on Windows yet — every runner runs cold")
        return {}
    out = {}
    for i, runner in asked.items():
        why = warm_why_not(runner)
        if why:
            WARM_MODES[str(i + 1)] = "cold"
            if say:
                say(f"warm · runner {i + 1} · cold — {why}")
        else:
            out[i] = warm_command(project, runner)
    return out


def warm_ids(project: Project, expect: list) -> list:
    """The IDs among a control's `expect` that a test's name cites: criteria, bugs, tasks — not test files."""
    story = re.escape(project.ids["story"])
    items = "|".join(re.escape(project.ids[k]) for k in ("bug", "task"))
    return [ref for ref in expect if re.fullmatch(story + r"-\d+/AC-\d+", ref) or re.fullmatch(f"(?:{items})-\\d+", ref)]


def cite_pattern(ids: list) -> str:
    """A regular expression for test names citing any of these IDs, `AC-1` never matching `AC-10`.
    Only syntax JavaScript and Python share."""
    return "|".join(r"(?<![A-Za-z0-9])" + re.sub(r"([\\^$.|?*+()\[\]{}-])", r"\\\1", ref) + r"(?![0-9])"
                    for ref in sorted(set(ids)))


def warm_outcome(reply: dict, sent: int, filtered: bool) -> tuple:
    """(outcome, note) in `run_tests`' words, from a driver's reply (§5.3 of the proposal): `fail` when
    a test failed — that wins over a broken module — `broken` when the run broke, `miss` when a run
    filtered by name ran no test, `pass` only when every file reported and a test ran."""
    if "error" in reply:
        return "broken", "the warm runner: " + str(reply["error"]).strip().split("\n")[0][:200]
    if int(reply.get("failed") or 0) > 0:
        return "fail", str(reply.get("first_failure") or "")
    first = str(reply.get("first_error") or "").strip().split("\n")[0][:200]
    for key, words in (("module_errors", "a test file failed to load"), ("suite_failures", "a suite failed with no test failing"),
                       ("unhandled", "an error no test caught")):
        if int(reply.get(key) or 0) > 0:
            return "broken", words + (f": {first}" if first else "")
    reported = int(reply.get("reported") or 0)
    if reported < sent:
        return "broken", f"{sent - reported} of {sent} test files did not report"
    if int(reply.get("ran") or 0) == 0:
        return ("miss", "") if filtered else ("broken", "no test ran")
    return "pass", ""


class Warm:
    """The warm runners of one slot — one tree, its environment. Drivers start only between controls,
    with every file at its committed state; a runner that fails any check runs cold for the rest of
    the run, read against its cold baseline: run before any driver started with `--compare`, else the
    first time the group runs cold."""

    def __init__(self, project: Project, table: list, commands: dict, tree: str, env: dict | None, timeout: int,
                 writer, say):
        self.project, self.table, self.commands, self.tree, self.env = project, table, commands, tree, env
        self.timeout, self.writer, self.say = timeout, writer, say
        self.alive = collections.OrderedDict()   # key → Driver, the least recently used first
        self.hello: dict = {}
        self.proven: set = set()                 # keys whose self-check passed: they may run warm
        self.cold: dict = {}                     # key → why it runs cold for the rest of the run
        self.deaths = collections.Counter()
        self.uses = collections.Counter()
        self.dirty: dict = {}                    # key → files written since its last run
        self.fresh: dict = {}                    # key → files only a fresh driver sees (`globalSetup`, the config)
        self.unran: dict = {}                    # key → {fresh file: lines its main process never ran} (fresh-by-run)
        self.trials = warm_trials(project)
        self.force = False                       # warm-check: start every driver, paying or not
        self.slots = 1                           # live slots sharing the plan's controls (`pays`)
        self.covering: set = set()               # map: keys whose first driver gathers coverage
        self.passed: set = set()                 # map: keys whose pass ran — a restarted driver gathers none
        self.include: list = []                  # map: the plan's sources, the only files coverage names
        self.maps: dict = {}                     # map: key → {test file: {source: (hit lines, lines, functions)}}
        self.choice: dict = {}                   # map: key → the files this control runs, chosen in `prepare`
        self.cites: dict = {}                    # (key, files, pattern) → were the citing tests green unmutated
        self.used: set = set()
        self.blocked: set = set()                # keys this control runs cold: its file is in their `fresh`
        self.hot = None                          # with `--compare`, this control's warm result
        self.groups: dict = {}                   # key → its test files, as the baseline runs them
        self.unbased: set = set()                # keys whose cold baseline has not run: it runs if they go cold

    def label(self, key) -> str:
        where = self.project.rel(key[1]) if key[1] != self.project.root else "."
        return f"runner {key[0] + 1} · {where}"

    def wants(self, key) -> bool:
        return key[0] in self.commands and key not in self.cold

    def ready(self, key) -> bool:
        """May this control run this group warm?"""
        return self.wants(key) and key in self.proven and key in self.alive and key not in self.blocked

    def go_cold(self, key, why: str):
        if key not in self.cold:
            self.cold[key] = why
            WARM_MODES.setdefault(str(key[0] + 1), "cold")  # a runner warm in any folder ran warm
            self.say(f"warm · {self.label(key)} · cold for the rest of the run — {why}")
        self.stop(key)

    def stop(self, key):
        driver = self.alive.pop(key, None)
        self.dirty.pop(key, None)
        if driver is not None:
            driver.close()

    def close(self) -> bool:
        """Stop every driver. An interrupt while one stops kills the rest at once; True when that happened."""
        cut = False
        for key in list(self.alive):
            driver = self.alive.pop(key)
            self.dirty.pop(key, None)
            try:
                if cut:
                    driver.kill()
                else:
                    driver.close()
            except KeyboardInterrupt:
                cut = True
                driver.kill()
        return cut

    def start(self, key) -> bool:
        """Start a driver and read its hello; False, with the runner cold, when it will not run warm."""
        if key in self.alive:
            self.alive.move_to_end(key)
            return True
        while len(self.alive) >= WARM_CAP:
            self.stop(next(iter(self.alive)))
        cwd = in_tree(self.project, self.tree, key[1])
        driver = Driver(self.commands[key[0]], cwd, self.env)
        covers = key in self.covering and key not in self.passed
        try:
            hello = driver.ask({"op": "start", "protocol": WARM_PROTOCOL, "include": self.include if covers else [],
                                "cover_dir": self.cover_dir(key) if covers else None,
                                "fresh_by_run": "fresh-by-run" in self.trials}, self.timeout)
        except DriverGone as e:
            driver.kill()
            self.go_cold(key, f"no hello: {e}")
            return False
        if "refused" in hello or "error" in hello or hello.get("hello") != WARM_PROTOCOL:
            driver.close()
            why = hello.get("refused") or hello.get("error") or f"protocol {hello.get('hello')!r}, not {WARM_PROTOCOL}"
            self.go_cold(key, f"the driver refused: {str(why).strip().splitlines()[0][:200]}" if "refused" in hello
                         else f"no hello: {str(why).strip().splitlines()[0][:200]}")
            return False
        self.alive[key] = driver
        self.hello[key] = hello
        self.dirty[key] = set()
        self.uses[key] = 0
        return True

    def ask(self, key, request: dict) -> dict:
        """One request; a driver that dies or times out is stopped, and a second time sends it cold."""
        driver = self.alive[key]
        self.alive.move_to_end(key)
        try:
            return driver.ask(request, self.timeout)
        except DriverGone as e:
            self.alive.pop(key, None)
            self.dirty.pop(key, None)
            driver.kill()  # dead or hung: no `quit` to wait for
            self.deaths[key] += 1
            if self.deaths[key] >= 2:
                self.go_cold(key, f"its driver died twice ({e})")
            raise

    def run_raw(self, key, files: list, pattern: str | None = None, names=None, cite=None) -> dict:
        sent = [os.path.realpath(os.path.join(self.tree, f)) for f in files]
        invalidate = sorted(self.dirty.get(key, ()))
        reply = self.ask(key, {"op": "run", "files": sent, "invalidate": invalidate, "pattern": pattern,
                               "names": list(names or []), "cite": list(cite or [])})
        if key in self.dirty:
            self.dirty[key].difference_update(invalidate)
        return reply

    def run(self, key, files: list, names=None, cite=None) -> tuple:
        """(outcome, note) for one group's files, in `run_tests`' words, plus `miss`."""
        pattern = names_pattern(names) if names else cite_pattern(cite) if cite else None
        self.used.add(key)
        try:
            reply = self.run_raw(key, files, pattern, names, cite)
        except DriverGone as e:
            return ("timeout", "") if e.timed_out else ("broken", f"the warm runner died: {e}")
        return warm_outcome(reply, len(files), bool(pattern))

    def wrote(self, path: str):
        """A file in this slot changed: every driver alive drops it before its next run."""
        real = os.path.realpath(path)
        for key in self.alive:
            self.dirty.setdefault(key, set()).add(real)

    def put(self, path: str, data: bytes):
        self.writer.put(path, data)
        self.wrote(path)

    # -- before the controls ------------------------------------------------------------------------

    def cold_baseline(self, key, red: dict):
        """A group's cold baseline, the first time it runs cold, with every file as committed: red, its
        controls are `unreliable`, as when the baseline runs before any control."""
        if key not in self.unbased:
            return
        self.unbased.discard(key)
        label = self.label(key)
        red.update(baseline(self.project, {key: self.groups[key]}, self.table, self.timeout, self.tree,
                            lambda line: self.say(f"warm · {label} · cold {line}"), self.env))

    def setup(self, groups: dict, red: dict, plan: list, unbased=(), serve: dict | None = None):
        """For each group a warm runner serves: its driver, a warm baseline that must pass — and agree
        with the cold one where that ran — the files only a fresh driver sees, and the self-check. One
        driver at a time, every file at its committed state. A group in `unbased` skipped its cold
        baseline: it runs here if the group goes cold."""
        self.groups, self.unbased = dict(groups), set(unbased)
        serve = groups if serve is None else serve
        self.setup_each(serve, red, plan)
        for key in serve:
            if key not in self.proven:
                self.cold_baseline(key, red)

    def cover_dir(self, key) -> str:
        slot = str((self.env or {}).get("SPRY_FALSIFY_SLOT") or 1)
        folder = hashlib.sha1(key[1].encode("utf-8")).hexdigest()[:8]
        return os.path.join(self.project.root, ".spry", "falsify", "cover", slot, f"{key[0] + 1}-{folder}")

    def pass_(self, key, files: list) -> tuple:
        """map: each test file once, alone, with coverage, for the map; then all of them together without,
        the warm baseline. A file red with coverage has no map, so it always runs."""
        cwd = in_tree(self.project, self.tree, key[1])
        maps = {}
        for f in files:
            reply = self.ask(key, {"op": "cover", "file": os.path.realpath(os.path.join(self.tree, f)),
                                   "dir": self.cover_dir(key)})
            if warm_outcome(reply, 1, False)[0] == "pass" and reply.get("lcov"):
                maps[f] = read_lcov_map(reply["lcov"], cwd)  # red with coverage: no map for that file
        self.ask(key, {"op": "nocover"})
        shutil.rmtree(native(self.cover_dir(key)), ignore_errors=True)
        self.passed.add(key)
        self.maps[key] = maps
        # files that pass alone may not pass together (a shared table, a port): the baseline is all of them at once
        return warm_outcome(self.run_raw(key, files), len(files), False)

    def spawns(self, files: list, plan: list) -> bool:
        """map: might a line run in another process or thread, where coverage cannot see it? The group's
        test files, the project files they import by a relative path (up to 300), and the plan's sources."""
        seen, todo = set(), list(files) + [e["file"] for e in plan]
        while todo and len(seen) < 300:
            rel = todo.pop()
            if rel in seen:
                continue
            seen.add(rel)
            if WARM_SPAWNS.search(read_or_empty(os.path.join(self.tree, rel))):
                return True
            todo.extend(imported_sources(self.project, rel))
        return False

    def pays(self, key, files: list, plan: list) -> str:
        """Does this group's warm runner pay for itself in this plan? "" when it does, else why not — counted
        from the plan, running nothing. Each run of the group saves a start-up; its setup beyond the
        baseline it stands in for is the self-check, two runs that only load a test file, and with the map
        each file once more, with coverage. The tests citing criteria, run once unmutated, are left out:
        they are paid back by the controls they catch early (pulse-v2's SL-1205, 86 s → 58 s)."""
        runs = sum(1 for entry in plan if group_files(self.project, entry.get("_tests") or []).get(key))
        if self.table[key[0]].get("parallel") is not False:  # the slots share these controls; a pinned group's are all here
            runs = -(-runs // max(self.slots, 1))
        setup = 2 * WARM_START
        if key in self.covering:
            usual = usual_file_seconds(self.project)
            setup += sum((file_seconds(usual, f) or 0) + WARM_START for f in files)
        saved = runs * WARM_START
        if saved < WARM_MARGIN * setup:
            return (f"it would not pay: {runs} control{'s save' if runs != 1 else ' saves'} about {duration(saved)} of start-up, "
                    f"its setup costs about {duration(setup)}")
        return ""

    def setup_each(self, groups: dict, red: dict, plan: list):
        if "map" in self.trials and not WARM_MAP_OFF[0]:
            self.include = sorted({os.path.realpath(os.path.join(self.tree, e["file"])) for e in plan})
        for key, files in groups.items():
            if key[0] not in self.commands or key in red:
                continue
            started = time.time()
            if self.include and not self.spawns(files, plan):
                self.covering.add(key)
            why = "" if self.force or WARM_COMPARE[0] is not None else self.pays(key, files, plan)
            if why:
                self.go_cold(key, why)
                continue
            if not self.start(key):
                continue
            try:
                if key in self.covering and "cover" in (self.hello[key].get("ops") or []):
                    outcome, note = self.pass_(key, files)
                else:
                    self.passed.add(key)
                    outcome, note = warm_outcome(self.run_raw(key, files), len(files), False)
            except DriverGone as e:
                self.go_cold(key, f"the warm baseline: {e}")
                continue
            if outcome != "pass":
                where = "" if key in self.unbased else " where the cold one was green"
                self.go_cold(key, f"its warm baseline was {outcome}{where}" + (f": {note}" if note else ""))
                continue
            if "fresh" in (self.hello[key].get("ops") or []):
                try:
                    got = self.ask(key, {"op": "fresh"})
                except DriverGone as e:
                    self.go_cold(key, f"asked for its fresh files: {e}")
                    continue
                self.fresh[key] = {os.path.realpath(p) for p in got.get("fresh") or [] if isinstance(p, str)}
                if "fresh-by-run" in self.trials and self.hello[key].get("fresh_by_run") and isinstance(got.get("unran"), dict):
                    self.unran[key] = {os.path.realpath(p): {n for n in lines if isinstance(n, int)}
                                       for p, lines in got["unran"].items() if isinstance(lines, list)}
            why = self.self_check(key, plan)
            if why:
                self.go_cold(key, f"the self-check: {why}")
                continue
            self.proven.add(key)
            WARM_MODES[str(key[0] + 1)] = "compare" if WARM_COMPARE[0] is not None else "warm"
            self.say(f"warm · {self.label(key)} · {(self.hello[key].get('runner') or 'driver')} · "
                     f"ready in {duration(time.time() - started)}")

    @staticmethod
    def broken(reply: dict) -> bool:
        return any(int(reply.get(k) or 0) for k in ("failed", "module_errors", "suite_failures"))

    def pairs(self, key, plan: list) -> list:
        """Up to three (source file, test file) for the self-check, the cheapest first: a control's file and
        one of its tests in this group that names the source, by the test's usual seconds, else its size.
        The self-check runs its test twice before any control — pulse-v2's apps/api spent 26 s on one."""
        instruments = self.hello[key].get("instruments")
        usual = usual_file_seconds(self.project)

        def cost(test):
            try:
                size = os.path.getsize(native(os.path.join(self.tree, test)))
            except OSError:
                size = 0
            seconds = file_seconds(usual, test)
            return (seconds is None, seconds or 0, size)  # an untimed test after every timed one

        found = []
        for entry in plan:
            ext = os.path.splitext(entry["file"])[1].lower()
            if ext in WARM_NO_BREAKER or (instruments and ext not in instruments):
                continue
            mine = set(group_files(self.project, entry["_tests"]).get(key, []))
            tier = next(([t for t in tier if t in mine] for tier in likely_first(self.project, entry)
                         if any(t in mine for t in tier)), [])
            found += [(cost(test), entry["file"], test) for test in tier]
        out = []
        for _cost, source, test in sorted(found, key=lambda f: f[0]):
            if (source, test) not in out:
                out.append((source, test))
            if len(out) == 3:
                break
        return out

    def self_check(self, key, plan: list) -> str:
        """The one property the warm runner rests on: a file spry changes is seen by the driver's next run.
        Break a file a test loads, and the test must break, with the driver knowing the file; restore it,
        and the test must pass. "" when proven, else why not.

        Each run first only loads the test file — a name no test has, so none runs: the breaker fails it
        as it loads, and restored it loads clean. pulse-v2's apps/api spent 26 s running its tests twice
        for this. A file the test loads only inside a test shows nothing that way; then the tests run."""
        breaker = self.hello[key].get("breaker") or WARM_BREAKER
        pairs = self.pairs(key, plan)
        if not pairs:
            return "no control's file to check it on"
        for source, test in pairs:
            path = os.path.join(self.tree, source)
            real = os.path.realpath(path)
            with open(native(path), "rb") as handle:
                original = handle.read()
            newline = b"\r\n" if b"\r\n" in original else b"\n"
            try:
                loaded = True
                try:  # restored whatever stops it, even partway through writing the breaker
                    self.put(path, breaker.encode("utf-8") + newline + original)
                    broke = self.run_raw(key, [test], WARM_NO_TEST)
                    knew = int((broke.get("matched") or {}).get(real) or 0)  # the run that invalidated it says
                    if knew >= 1 and not self.broken(broke):
                        loaded, broke = False, self.run_raw(key, [test])  # loaded only inside a test: run them
                finally:
                    self.put(path, original)
                if knew < 1:
                    continue  # the driver never loaded it, or the path did not match: proves nothing
                if "error" in broke or not self.broken(broke):
                    return f"{test} still passed with {source} broken"
                again = self.run_raw(key, [test], WARM_NO_TEST if loaded else None)
            except DriverGone as e:
                return str(e)
            clean = int(again.get("reported") or 0) >= 1 and not self.broken(again) and not int(again.get("unhandled") or 0) \
                and "error" not in again
            if not clean if loaded else warm_outcome(again, 1, False)[0] != "pass":
                return f"{test} did not pass again after {source} was restored"
            return ""
        return "no test it ran loaded the file it was checked on"

    # -- around each control ------------------------------------------------------------------------

    def prepare(self, entry: dict, red: dict):
        """Before a control's mutation is written: start the drivers it needs, decide which groups run cold
        because its file is in their `fresh`, and run the tests citing its criteria once unmutated."""
        self.used, self.blocked, self.choice = set(), set(), {}
        real = os.path.realpath(os.path.join(self.tree, entry["file"]))
        groups = group_files(self.project, entry["_tests"])
        lines = self.map_lines(entry) if self.maps and not WARM_MAP_OFF[0] else None
        for key, files in groups.items():
            if key in red or not self.wants(key) or key not in self.proven:
                continue
            if key in self.alive and self.uses[key] >= WARM_EVERY:
                self.stop(key)
            if not self.start(key):
                continue
            if real in self.fresh.get(key, ()) and not self.never_ran(key, real, entry):
                self.blocked.add(key)
                continue
            if lines and key in self.maps:
                files = self.choice[key] = [f for f in files if self.reaches(key, f, real, lines) != "not"]
                if not files:
                    continue
            ids = warm_ids(self.project, entry["expect"])
            if ids and not entry.get("names"):
                memo = (key, tuple(files), tuple(sorted(ids)))
                if memo not in self.cites:
                    try:
                        reply = self.run_raw(key, files, cite_pattern(ids), cite=ids)
                        self.cites[memo] = warm_outcome(reply, len(files), True)[0] == "pass"
                    except DriverGone:
                        self.cites[memo] = False
                        if self.wants(key):
                            self.start(key)
        for key in groups:  # a group running cold for this control needs its cold baseline, files as committed
            if key not in red and not self.ready(key):
                self.cold_baseline(key, red)

    def map_lines(self, entry: dict):
        """The lines the map may decide this control by, or None when it must run all its files: a mutation
        `suggest` did not write (a person's), or one that binds a name, or a `find` not there once."""
        path = os.path.join(self.tree, entry["file"])
        text = read_or_empty(path)
        find, with_ = entry.get("find") or "", entry.get("with")
        if "\n" in find.strip("\r\n") or not isinstance(with_, str):
            return None
        if mutations_for(find, *neighbours(text, find))[:1] != [(with_, entry.get("mutation"))]:
            return None
        if WARM_BINDS.search(find) or WARM_BINDS.search(with_):
            return None
        return find_lines(path, find)

    def reaches(self, key, test: str, real: str, lines: set) -> str:
        """reached, not, or unknown: did this test file run the control's lines, by the map? A line with no
        lcov entry takes the nearest instrumented line above it — reached when that ran, else unknown, and
        unknown when a function starts between them. It never infers that a line did not run."""
        found = (self.maps.get(key) or {}).get(test)
        record = found.get(real) if found is not None else None
        if record is None:
            return "unknown"
        hits, instrumented, functions = record
        seen = []
        for n in lines:
            if n in instrumented:
                seen.append("reached" if n in hits else "not")
                continue
            above = max((m for m in instrumented if m < n), default=None)
            if above is None or any(above < f <= n for f in functions):
                seen.append("unknown")
            else:
                seen.append("reached" if above in hits else "unknown")
        return "reached" if "reached" in seen else "unknown" if "unknown" in seen else "not"

    def narrow(self, key, files: list) -> list:
        """The files of this group the map chose for this control: all of them when it chose none."""
        return [f for f in files if f in self.choice[key]] if key in self.choice else files

    def left_out(self, entry: dict) -> bool:
        """Did every test file of every group the control's tests run under say *not reached*?"""
        groups = group_files(self.project, entry.get("_tests") or [])
        return bool(groups) and all(key in self.choice and not self.choice[key] for key in groups)

    def never_ran(self, key, real: str, entry: dict) -> bool:
        """fresh-by-run: did this driver's own process — `globalSetup`, the config — never run the control's
        lines? Then the stale copy it holds cannot reach a result, and the control may run warm. Unknown
        lines, or a file the driver could not read, count as run."""
        lines = find_lines(os.path.join(self.tree, entry["file"]), entry["find"])
        unran = self.unran.get(key, {}).get(real)
        return bool(lines) and unran is not None and lines <= unran

    def cites_green(self, key, files: list, ids: list) -> bool:
        return self.cites.get((key, tuple(files), tuple(sorted(ids))), False)

    def after(self, result: str):
        """After a control, its files restored: count each driver's controls; an `unreliable` result
        restarts the drivers it used, so what it left behind cannot reach the next control."""
        hot, self.hot = self.hot, None
        for key in self.used:
            self.uses[key] += 1
            if "unreliable" in (result, hot):
                self.stop(key)
        self.used, self.blocked = set(), set()


def read_or_empty(path: str) -> str:
    try:
        return read(path)
    except (OSError, UnicodeDecodeError):
        return ""


def read_lcov_map(path: str, base: str) -> dict:
    """{source file: (lines hit, lines instrumented, lines a function starts on)} from one lcov report;
    a relative `SF` is read from the runner's folder."""
    out, current = {}, None
    try:
        with open(native(path), encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if line.startswith("SF:"):
                    source = os.path.realpath(os.path.join(base, line[3:].strip()))
                    current = out.setdefault(source, (set(), set(), set()))
                elif current is None:
                    continue
                elif line.startswith("DA:"):
                    parts = line[3:].split(",")
                    if len(parts) >= 2 and parts[0].strip().isdigit():
                        n = int(parts[0])
                        current[1].add(n)
                        if parts[1].strip().lstrip("-").isdigit() and int(parts[1]) > 0:
                            current[0].add(n)
                elif line.startswith("FN:"):
                    first = line[3:].split(",")[0].strip()
                    if first.isdigit():
                        current[2].add(int(first))
                elif line.startswith("end_of_record"):
                    current = None
    except OSError:
        return {}
    return out


def find_lines(path: str, find: str):
    """The 1-based lines a control's `find` spans in the file as it stands, or None when it is not there
    exactly once."""
    try:
        with open(native(path), "rb") as handle:
            data = handle.read()
        text = data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    snippet = in_line_endings(data, find)
    if text.count(snippet) != 1:
        return None
    first = text[:text.index(snippet)].count("\n") + 1
    return set(range(first, first + snippet.rstrip("\r\n").count("\n") + 1))


def warm_slot(project: Project, table: list, commands: dict, tree: str, env: dict | None, timeout: int, writer, say,
              groups: dict, red: dict, plan: list, serve: dict | None = None, slots: int = 1):
    """A slot's warm runners, set up — or None when no runner in this plan runs warm. `serve`: the groups
    whose drivers start here (the rest of a parallel run's first slot holds the `"parallel": false` ones);
    every warm group, served or not, runs its cold baseline here before this slot runs it cold."""
    if not any(key[0] in commands for key in groups):
        return None
    warm = Warm(project, table, commands, tree, env, timeout, writer, say)
    warm.slots = slots
    try:
        warm.setup(groups, red, plan, set(groups) - set(cold_first(groups, commands)), serve)
    except BaseException:
        warm.close()
        raise
    return warm


def run_group(project: Project, table: list, key, files: list, timeout: int, root: str, env, warm=None,
              names=None, cite=None) -> tuple:
    """One group's files for a control: on its warm runner when that is ready, else as today. A warm group
    whose driver stopped partway through this control has no cold baseline to read a cold run against —
    it runs before the next control — so that run would prove nothing: broken."""
    if warm is not None and warm.ready(key):
        return warm.run(key, files, names=names, cite=cite)
    if warm is not None and key in warm.unbased:
        return "broken", "the warm runner stopped and its cold baseline has not run yet"
    return run_tests(project, table[key[0]], in_tree(project, root, key[1]), files, timeout, root, env, names)


def control_once(project: Project, entry: dict, table: list, timeout: int, red: dict, root: str, env, warm=None) -> tuple:
    """`run_control`, and with `--compare` the same control cold too: the cold result is the one kept,
    and a difference is said and logged in `.spry/falsify/compare.jsonl`."""
    if warm is None or WARM_COMPARE[0] is None or not any(warm.ready(k) for k in group_files(project, entry["_tests"])):
        return run_control(project, entry, table, timeout, red, root, env, warm)
    hot = run_control(project, entry, table, timeout, red, root, env, warm)
    warm.hot = hot[0]
    cold = run_control(project, entry, table, timeout, red, root, env)
    if hot[0] != cold[0]:
        row = {"at": round(time.time(), 1), "control": entry["control"], "file": entry["file"],
               "warm": list(hot), "cold": list(cold)}
        WARM_COMPARE[0].append(row)
        try:
            path = os.path.join(project.root, ".spry", "falsify", "compare.jsonl")
            os.makedirs(native(os.path.dirname(path)), exist_ok=True)
            with open(native(path), "a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(row) + "\n")
        except OSError:
            pass
        warm.say(f"compare · `{entry['control']}` — warm {hot[0]}, cold {cold[0]}; the cold result is kept")
    return cold


def warm_close(warms) -> bool:
    """Stop every slot's drivers, whatever happens; True when an interrupt came while they stopped —
    the caller keeps its results and says it was stopped."""
    cut = False
    for warm in warms:
        if warm is None:
            continue
        try:
            cut = warm.close() or cut
        except KeyboardInterrupt:
            cut = True
            warm.close()
        except Exception:  # noqa: BLE001 — the files are restored; a driver that will not stop was killed
            pass
    return cut


def imported_sources(project: Project, test: str) -> list:
    """The project's own source files a JS or TS test file imports by a relative path, in order."""
    try:
        lines = read(os.path.join(project.root, test)).split("\n")
    except (OSError, UnicodeDecodeError):
        return []
    out = []
    for module in dict.fromkeys(es_imports(lines)[0].values()):
        if not module.startswith("."):
            continue
        base = posixpath.normpath(posixpath.join(posixpath.dirname(test), module))
        stems = [base] + [base[:-cut] for strip, cut in WARM_IMPORT_STRIP if re.search(strip, base)]
        for stem in stems:
            found = next((stem + ext for ext in WARM_IMPORT_EXTENSIONS if os.path.isfile(native(os.path.join(project.root, stem + ext)))
                          and not EXPECT_FILE_NAME.match(posixpath.basename(stem + ext))), None)
            if found:
                out.append(found)
                break
    return out


def warm_check_target(project: Project, index: int, plan: list | None) -> tuple:
    """(a test file of this runner, the controls the self-check may use) — from the plan, else the
    runner's most recently changed test file and the source files it imports."""
    mine = lambda files: [f for (i, _cwd), fs in group_files(project, files).items() if i == index for f in fs]  # noqa: E731
    if plan:
        for entry in plan:
            tests = mine(entry["_tests"])
            if tests:
                return tests[0], [e for e in plan if mine(e["_tests"])]
        return None, []
    listed = git(project.root, "ls-files").stdout.split("\n")
    tests = [f for f in listed if f and any(g.match(f) for g in project._test_globs())
             and EXPECT_FILE_NAME.match(posixpath.basename(f))]
    try:
        tests = mine(tests)
    except PlanError:
        tests = [f for f in tests if next((i for i, r in enumerate(runners(project))
                                           if any(glob_regex(g).match(f) for g in r.get("match", ["**"]))), None) == index]
    if not tests:
        return None, []
    test = max(tests, key=lambda f: os.path.getmtime(native(os.path.join(project.root, f))))
    return test, [{"file": src, "_tests": [test], "expect": []} for src in imported_sources(project, test)[:3]]


def warm_check(project: Project, plan_path: str | None = None, candidate: str | None = None, runner_n: int | None = None,
               slot: int = 1, say=print) -> int:
    """`falsify warm-check`: for each runner with `warm` (or the one `--try` names), start its driver in
    this tree with slot `slot`'s environment, run the cold and warm baselines on one test file, the
    self-check, and ask for the files only a fresh driver sees. One line a runner. It restores every
    file it wrote, stops its drivers and writes no config. 0 when every runner checked runs warm."""
    table = runners(project)
    if candidate is not None and runner_n is None:
        raise PlanError("--try tests a `warm` line for one runner: add --runner N")
    if runner_n is not None and not 1 <= runner_n <= len(table):
        raise PlanError(f"--runner {runner_n}: there are {len(table)} falsify runners")
    if candidate is not None and ("{files}" in candidate or "{names}" in candidate):
        raise PlanError("a `warm` line starts a driver, which is sent the files itself — no `{files}` or `{names}`")
    if WINDOWS:
        say("warm-check · a warm runner is not tried on Windows yet")
        return 1
    picked = {runner_n - 1: candidate} if candidate is not None else {
        i: str(r.get("warm") or "") for i, r in enumerate(table)
        if str(r.get("warm") or "").strip() and (runner_n is None or i == runner_n - 1)}
    if not picked:
        say("no runner has `warm` — try one with --try 'COMMAND' --runner N")
        return 1
    plan = load_plan(project, plan_path) if plan_path else None
    timeout = int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout")))
    env = {**slot_env(slot, max(slot, 1)), **worktree_env(project)}
    ok = True
    with term_as_interrupt(), heavy_lock(project, "falsify warm-check", say):
        prepare_slot(project, project.root, env, timeout, say)
        for index, command in picked.items():
            runner, name = table[index], f"runner {index + 1}"
            why = warm_why_not(runner)
            if why:
                say(f"{name} · cold ({why})")
                ok = False
                continue
            test, entries = warm_check_target(project, index, plan)
            if test is None:
                say(f"{name} · not checked — no test file of its own" + ("" if plan else " is tracked"))
                ok = False
                continue
            if not entries:
                say(f"{name} · {test} · not checked — no source file it imports by a relative path; give --plan")
                ok = False
                continue
            dirty = sorted({e["file"] for e in entries if not git_clean(project.root, e["file"])})
            if dirty:
                raise PlanError(f"{', '.join(dirty)} has uncommitted changes — commit first; the self-check writes to it")
            cwd = runner_cwd(project, runner, test)
            key = (index, cwd)
            name = f"{name} · {project.rel(cwd) if cwd != project.root else '.'} · {test}"
            began = time.time()
            outcome, tail = run_tests(project, runner, cwd, [test], timeout, None, env)
            cold = time.time() - began
            if outcome != "pass":
                last = tail.splitlines()[-1] if tail else ""
                say(f"{name} · not checked — its cold baseline was {outcome}" + (f": {last}" if last else ""))
                ok = False
                continue
            lines: list = []
            warm = Warm(project, table, {index: warm_command(project, runner, command)}, project.root, env, timeout,
                        Writer(), lines.append)
            warm.force = True
            began = time.time()
            try:
                warm.setup({key: [test]}, {}, entries)
            finally:
                warm.close()
            took = time.time() - began
            if key in warm.proven:
                fresh = len(warm.fresh.get(key, ()))
                say(f"{name} · warm · {warm.hello[key].get('runner') or 'driver'} · cold baseline {duration(cold)}, "
                    f"warm start, baseline and self-check {duration(took)}"
                    + (f" · {fresh} file{'s' if fresh != 1 else ''} only a fresh driver sees" if fresh else ""))
            else:
                say(f"{name} · cold ({warm.cold.get(key) or 'it did not start'})")
                ok = False
    return 0 if ok else 1
# module: kit.py
# ---------------------------------------------------------------- proc

def proc_heading(line: str):
    """(level, name) of a markdown heading — the name without its `— /spry:…` tail — else None."""
    found = re.match(r"^(#{2,6})\s+(.*\S)\s*$", line)
    if not found:
        return None
    return len(found.group(1)), re.split(r"\s+[—–]\s+", found.group(2), maxsplit=1)[0].strip()


def proc(project: Project, name: str, sections: list, listing: bool = False) -> str:
    """A process file, or only the sections a skill needs: the file's opening, then each `##`
    section named, with everything under it. A name matches a heading it starts, ignoring case."""
    base = name if name.endswith(".md") else name + ".md"
    here = os.path.join(project.spry, "process", base)
    plugin = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "process", base)
    path = here if os.path.isfile(native(here)) else plugin
    if "/" in base or "\\" in base or not os.path.isfile(native(path)):
        raise SystemExit(f"no process file {base} in spry/process/")
    lines = read(path).split("\n")
    _fm, start, _errors = parse_front_matter("\n".join(lines))
    lines = lines[start:]
    heads = [(i, *proc_heading(line)) for i, line in enumerate(lines) if proc_heading(line)]
    if listing:
        out = []
        for k, (i, level, title) in enumerate(heads):
            end = next((j for j, lv, _ in heads[k + 1:] if lv <= level), len(lines))
            out.append(f"{'  ' * (level - 2)}{title} · {end - i} lines")
        return "\n".join(out) + "\n"
    if not sections:
        return "\n".join(lines).strip("\n") + "\n"
    opening = lines[:heads[0][0]] if heads else lines
    chunks = ["\n".join(opening).strip("\n")]
    for want in sections:
        hit = next(((k, h) for k, h in enumerate(heads) if h[2].lower() == want.lower()), None) or \
            next(((k, h) for k, h in enumerate(heads) if h[2].lower().startswith(want.lower())), None)
        if hit is None:
            raise SystemExit(f"no section `{want}` in {base} — its sections: "
                             + ", ".join(t for _, lv, t in heads if lv == 2))
        k, (i, level, _title) = hit
        end = next((j for j, lv, _ in heads[k + 1:] if lv <= level), len(lines))
        chunks.append("\n".join(lines[i:end]).strip("\n"))
    return "\n\n".join(c for c in chunks if c) + "\n"


# What each skill reads before it starts — `proc --for <skill>` prints it in one call, and
# `brief <slice> --as <skill>` ends with it.
PROC_FOR = {
    "slice-open": [("slicing", ["When to stop", "What a slice", "Open", "Plan", "Build", "While building"]),
                   ("conflicts", []), ("writing", []), ("chat", [])],
    "slice-plan": [("slicing", ["When to stop", "What a slice", "Plan"]), ("conflicts", []), ("writing", []), ("chat", [])],
    "slice-build": [("slicing", ["When to stop", "Build", "While building"]), ("chat", [])],
    "slice-close": [("slicing", ["Close", "When to stop", "While building"]), ("writing", []), ("chat", [])],
    "merge": [("merging", ["Merge"]), ("chat", [])],
    # A reviewer is a new agent: its part of reviewing.md, and nothing the reviewing session needs.
    "review-slice": [("reviewing", ["1. What", "a. Slice", "4. Findings", "6. How"])],
    "review-plan": [("reviewing", ["1. What", "b. Plan", "4. Findings", "6. How"])],
    "review-other": [("reviewing", ["1. What", "c. Other", "4. Findings", "6. How"])],
}


def proc_for(project: Project, skill: str, item: Item | None = None) -> str:
    """Everything `skill` reads before it starts, in one call: the sections of its process file, then
    the files it reads beside it, whole. A project whose `slicing.md` is from before CH-88 still has
    a *Steps* section apart: it is added, as it was."""
    if skill not in PROC_FOR:
        raise SystemExit(f"no skill `{skill}` — proc --for takes: " + ", ".join(PROC_FOR))
    steps = any(line.startswith("Steps · ") for line in proc(project, "slicing", [], listing=True).split("\n"))
    out = []
    for name, wanted in PROC_FOR[skill]:
        wanted = wanted + ["Steps"] if name == "slicing" and steps else wanted
        out.append(proc(project, name, wanted).rstrip("\n"))
    return "\n\n".join(out) + "\n"


# ---------------------------------------------------------------- find

def searchable_files(project: Project) -> list:
    out = markdown_files(project) + history_files(project)
    process = os.path.join(project.spry, "process")
    if os.path.isdir(native(process)):
        for dirpath, _dirs, filenames in walk_dir(process):
            out += [os.path.join(dirpath, f) for f in filenames if f.endswith(".md")]
    return sorted(set(out))


def split_sections(path: str, text: str):
    """(document title, [(heading, first line, body)]) — one entry per heading, so a hit points at
    the part that matters. Link targets are dropped: a file name is not what a section is about."""
    fm, start, _ = parse_front_matter(text)
    title = (fm or {}).get("title") or os.path.basename(path)
    if (fm or {}).get("id") and not title.startswith(fm["id"]):
        title = f"{fm['id']} {title}"
    text = re.sub(r"\]\([^)]*\)", "]", strip_blocks(text))
    chunks, heading, first, body, in_fence = [], title, start + 1, [], False
    for n, line in enumerate(text.split("\n")[start:], start + 1):
        if FENCE.match(line):
            in_fence = not in_fence
        m = None if in_fence else HEADING.match(line)
        if m:
            if any(b.strip() for b in body):
                chunks.append((heading, first, "\n".join(body)))
            heading, first, body = m.group(2).strip(), n, []
        else:
            body.append(line)
    if any(b.strip() for b in body):
        chunks.append((heading, first, "\n".join(body)))
    return title, chunks


def search_terms(query: str) -> list:
    return [w for w in re.findall(r"[\w-]+", query.lower()) if w]


def find(project: Project, query: str, limit: int = 10, rebuild: bool = False, marks=("[", "]")) -> list:
    """[(rel path, line, heading, snippet)] best first, matches in the snippet between `marks`.
    SQLite FTS5 when the stdlib has it."""
    import sqlite3
    terms = search_terms(query)
    if not terms:
        return []
    files = searchable_files(project)
    db_path = os.path.join(project.root, ".spry", "index.db")
    os.makedirs(native(os.path.dirname(db_path)), exist_ok=True)
    if rebuild and os.path.exists(native(db_path)):
        os.remove(native(db_path))
    con = sqlite3.connect(db_path)
    columns = [r[1] for r in con.execute("PRAGMA table_info(sections)")]
    if columns and "title" not in columns:
        con.close()
        os.remove(native(db_path))
        con = sqlite3.connect(db_path)
    try:
        con.execute("CREATE VIRTUAL TABLE IF NOT EXISTS sections USING "
                    "fts5(path UNINDEXED, line UNINDEXED, title, heading, body, tokenize='porter unicode61')")
    except sqlite3.OperationalError:
        con.close()
        return find_plain(project, files, terms, limit)
    con.execute("CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, stamp TEXT)")
    known = dict(con.execute("SELECT path, stamp FROM files"))
    current = {}
    for path in files:
        st = os.stat(native(path))
        current[project.rel(path)] = (path, f"{st.st_mtime_ns}:{st.st_size}")
    for rel in set(known) - set(current):
        con.execute("DELETE FROM sections WHERE path = ?", (rel,))
        con.execute("DELETE FROM files WHERE path = ?", (rel,))
    for rel, (path, stamp) in current.items():
        if known.get(rel) == stamp:
            continue
        con.execute("DELETE FROM sections WHERE path = ?", (rel,))
        title, chunks = split_sections(path, read(path))
        con.executemany("INSERT INTO sections(path, line, title, heading, body) VALUES (?, ?, ?, ?, ?)",
                        [(rel, line, title, heading, body) for heading, line, body in chunks])
        con.execute("INSERT OR REPLACE INTO files(path, stamp) VALUES (?, ?)", (rel, stamp))
    con.commit()
    rows = []
    for joiner in (" ", " OR "):
        match = joiner.join('"' + t.replace('"', "") + '"*' for t in terms)
        rows = con.execute("SELECT path, line, title || ' › ' || heading, snippet(sections, 4, ?, ?, '…', 12) "
                           "FROM sections WHERE sections MATCH ? ORDER BY bm25(sections, 0, 0, 1.5, 2.0, 1.0) LIMIT ?",
                           (*marks, match, limit * 3)).fetchall()
        if rows:
            break
    con.close()
    return history_last([(path, int(line), heading, " ".join(snippet.split())) for path, line, heading, snippet in rows], limit)


def history_last(rows: list, limit: int) -> list:
    """Current documents first; what an earlier process left in spry/history/<source>/ after them, marked."""
    def old(row):
        return row[0].startswith("spry/history/") and row[0].count("/") > 2
    rows = [r for r in rows if not old(r)] + [(r[0], r[1], "history · " + r[2], r[3]) for r in rows if old(r)]
    return rows[:limit]


def find_plain(project: Project, files: list, terms: list, limit: int) -> list:
    scored = []
    for path in files:
        title, chunks = split_sections(path, read(path))
        for heading, line, body in chunks:
            text = (title + " " + heading + " " + body).lower()
            hits = sum(text.count(t) for t in terms)
            if hits and all(t in text for t in terms):
                at = text.find(terms[0])
                snippet = " ".join((heading + " " + body)[max(0, at - 40):at + 80].split())
                scored.append((hits, project.rel(path), line, f"{title} › {heading}", snippet))
    scored.sort(key=lambda s: -s[0])
    return history_last([s[1:] for s in scored], limit)


# ---------------------------------------------------------------- install

AGENTS = ("generic",)


def install(root: str, agent: str = "generic") -> list:
    """Copy the plugin's skills to `spry/skills/` and list them in `AGENTS.md`, which any agent reads.
    Returns the paths written."""
    here = os.path.dirname(os.path.abspath(__file__))
    plugin = os.path.dirname(here)
    skills = os.path.join(plugin, "skills")
    if not os.path.isdir(native(skills)):
        raise SystemExit("run `install` with the plugin's spry.py, not a project's copy")
    if agent not in AGENTS:
        raise SystemExit(f"unknown agent `{agent}` — one of {', '.join(AGENTS)}")
    root = os.path.abspath(root)
    written, listing = [], []
    for name in sorted(os.listdir(native(skills)), key=natural_key):
        source = os.path.join(skills, name, "SKILL.md")
        if not os.path.isfile(native(source)):
            continue
        text = read(source).replace("two folders above this file's folder (`…/plugins/spry`)",
                                    f"`{plugin}` — a copy of spry's `plugins/spry`")
        description = (parse_front_matter(text)[0] or {}).get("description", "")
        path = os.path.join(root, "spry", "skills", f"{name}.md")
        short = re.split(r" — |\. |, ", description)[0].rstrip(".")
        if len(short) > 90:
            short = short[:90].rsplit(" ", 1)[0] + "…"
        listing.append(f"- `/spry:{name}` — {short} → `spry/skills/{name}.md`")
        os.makedirs(native(os.path.dirname(path)), exist_ok=True)
        write(path, text)
        written.append(os.path.relpath(path, root).replace(os.sep, "/"))
    agents_md = os.path.join(root, "AGENTS.md")
    block = ("When the person types `/spry:<name>`, or asks for what a skill below does, read its file "
             "and follow it. `$ARGUMENTS` in a skill means what they wrote after the command.\n\n"
             + "\n".join(listing))
    text = read(agents_md) if os.path.isfile(native(agents_md)) else "# AGENTS.md\n"
    new = replace_block(text, "skills", block)
    if new is None:
        new = text.rstrip("\n") + "\n\n## spry skills\n\n<!-- spry:skills -->\n" + block + "\n<!-- /spry:skills -->\n"
    write(agents_md, new)
    written.append("AGENTS.md")
    return written


# ---------------------------------------------------------------- codeowners

def codeowners(project: Project) -> str:
    team = project.config.get("team", {})
    members, review = team.get("members", []), team.get("review", {})
    lines = ["# Generated by `spry.py codeowners` from team.review in spry/spry.config.json.",
             "# Change that, not this file. Later lines win, as GitHub reads them."]
    for pattern, roles in review.items():
        owners = sorted({"@" + m["github"] for m in members
                         if m.get("github") and set(m.get("roles", [])) & set(roles)})
        if not owners:
            project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                            f"team.review `{pattern}` names roles nobody has: {', '.join(roles)}", "warning")
            continue
        anchored = pattern if pattern.startswith(("/", "*")) else "/" + pattern
        lines.append(f"{anchored} {' '.join(owners)}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- draw

def _draw_hash(seed: str, counter: str, salt) -> int:
    import hashlib
    return int.from_bytes(hashlib.sha256(f"{seed}:{counter}:{salt}".encode()).digest()[:4], "big")


def draw(seed: str, counter: str, choices: list, mode: str, k: int = 1) -> list:
    """A choice that depends only on (seed, counter), so an exploratory walk can be replayed.

    A hash, not a random stream: no state to carry between shells, and the same pair gives the
    same answer on any machine, in any order."""
    if mode == "int":
        return [str(_draw_hash(seed, counter, "int") % k)]
    if not choices:
        raise SystemExit("nothing to draw from — pass one choice per line on stdin")
    order = list(choices)
    for i in range(len(order) - 1, 0, -1):
        j = _draw_hash(seed, counter, i) % (i + 1)
        order[i], order[j] = order[j], order[i]
    return {"pick": order[:1], "sample": order[:k], "shuffle": order}[mode]


def new_seed() -> str:
    import hashlib
    import random
    return hashlib.sha256(f"{time.time_ns()}:{random.random()}".encode()).hexdigest()[:12]


# ---------------------------------------------------------------- tests --slowest

def junit_cases(project: Project, junit: str | None = None) -> list:
    """[(seconds, file or class, test name)] from the JUnit report (`tests.junit`, or `junit`)."""
    import glob as globber
    import xml.etree.ElementTree as ElementTree
    pattern = junit or project.config.get("tests", {}).get("junit", "")
    if not pattern or pattern.startswith("<"):
        raise SystemExit("no JUnit report — set tests.junit in spry.config.json, or pass --junit <path>")
    base = os.path.join(project.root, pattern)
    paths = sorted(globber.glob(os.path.join(base, "**", "*.xml"), recursive=True)) if os.path.isdir(native(base)) \
        else sorted(globber.glob(base, recursive=True))
    if not paths:
        raise SystemExit(f"no report at {pattern} — run the full test suite first")
    cases = []
    for path in paths:
        try:
            tree = ElementTree.parse(path)
        except ElementTree.ParseError as e:
            raise SystemExit(f"{project.rel(path)} is not JUnit XML: {e}")
        for case in tree.iter("testcase"):
            try:
                seconds = float(case.get("time") or 0)
            except ValueError:
                seconds = 0.0
            where = case.get("file") or case.get("classname") or "?"
            cases.append((seconds, where, case.get("name") or "?"))
    return cases


def slowest(project: Project, junit: str | None = None, limit: int = 10) -> str:
    cases = junit_cases(project, junit)
    if not cases:
        return "no test cases in the report"
    total = sum(c[0] for c in cases)
    by_file: dict = {}
    for seconds, where, _ in cases:
        by_file[where] = by_file.get(where, 0) + seconds
    out = [f"{len(cases)} tests, {total:.1f}s in total", "", "Slowest tests:"]
    out += [f"  {s:7.2f}s  {w} — {n}" for s, w, n in sorted(cases, reverse=True)[:limit]]
    out += ["", "Slowest files:"]
    out += [f"  {s:7.2f}s  {w}" for w, s in sorted(by_file.items(), key=lambda p: -p[1])[:limit]]
    return "\n".join(out)


# ---------------------------------------------------------------- vendor

def vendor(root: str, force: bool = False) -> list:
    """Copy this plugin's process/ and this file into <root>/spry/. Returns what was written."""
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(os.path.dirname(here), "process")
    target = os.path.join(os.path.abspath(root), "spry")
    if not os.path.isdir(native(source)) or os.path.abspath(os.path.dirname(here)) == target:
        raise SystemExit("run `vendor` with the plugin's spry.py, not a project's copy")
    process_target = os.path.join(target, "process")
    if os.path.exists(native(process_target)) and not force:
        raise SystemExit("spry/process/ already exists — it may hold local process changes; "
                         "use /spry:update to merge, or --force to overwrite")
    if os.path.exists(native(process_target)):
        shutil.rmtree(process_target)
    shutil.copytree(source, process_target, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    os.makedirs(native(os.path.join(target, "tool")), exist_ok=True)
    shutil.copy2(os.path.abspath(__file__), os.path.join(target, "tool", "spry.py"))
    return ["spry/process/", "spry/tool/spry.py"]


def vendor_tool_said(plugin: str, target: str) -> str:
    """` (release + 2 local patches)` when the project's tool is this release with its saved patches."""
    try:
        config = json.loads(read(os.path.join(target, "spry.config.json")))
        record = config.get("tool") or {}
        mine, theirs = tool_text(os.path.join(target, "tool", "spry.py")), tool_text(os.path.join(plugin, "tool", "spry.py"))
    except (OSError, ValueError, AttributeError):
        return ""
    n = int(tool_line(mine, "PATCHES") or 0)
    if not n:
        return ""
    if tool_hash(mine) == record.get("patched") and tool_hash(without_count(theirs)) == record.get("stock"):
        return f" (release {patches_said(n)})"
    return f" ({tool_line(mine, 'VERSION')} {patches_said(n)}; the plugin is {tool_line(theirs, 'VERSION')})"


def vendor_diff(root: str) -> list:
    """['changed: process/chat.md', 'new in spry: …', 'only in project: …'] — plugin vs project."""
    here = os.path.dirname(os.path.abspath(__file__))
    plugin = os.path.dirname(here)
    target = os.path.join(os.path.abspath(root), "spry")
    if not os.path.isdir(native(os.path.join(plugin, "process"))) or os.path.abspath(plugin) == target:
        raise SystemExit("run `vendor --diff` with the plugin's spry.py, not a project's copy")

    def files(base):
        out = set()
        for dirpath, dirnames, filenames in walk_dir(os.path.join(base, "process")):
            dirnames[:] = [d for d in dirnames if d != "__pycache__" and not d.startswith(".")]
            out |= {os.path.relpath(os.path.join(dirpath, f), base).replace(os.sep, "/")
                    for f in filenames if not f.startswith(".")}
        if os.path.isfile(native(os.path.join(base, "tool", "spry.py"))):
            out.add("tool/spry.py")
        return out

    ours, theirs = files(plugin), files(target)
    lines = [f"changed: {f}" + (vendor_tool_said(plugin, target) if f == "tool/spry.py" else "")
             for f in sorted(ours & theirs)
             if not filecmp.cmp(os.path.join(plugin, f), os.path.join(target, f), shallow=False)]
    lines += [f"new in spry: {f}" for f in sorted(ours - theirs)]
    lines += [f"only in project: {f}" for f in sorted(theirs - ours)]
    return lines


# ---------------------------------------------------------------- scrub

def scrub(project: Project, path: str) -> list:
    """[(line, word)] — words private to this project still in a text meant to leave it."""
    words = set()
    if project.config.get("product"):
        words.add(project.config["product"])
    for member in project.config.get("team", {}).get("members", []):
        words |= {member.get("name", ""), member.get("github", "")}
    gloss_path, banned = glossary(project)
    words |= {b for b, _ in banned} | {t for _, t in banned}
    if os.path.isfile(native(gloss_path)):
        for _i, cells in table_rows(enumerate(read(gloss_path).split("\n"))):
            if cells and cells[0].lower() != "term" and not cells[0].startswith("<"):
                words.add(cells[0])
    words = sorted((w for w in words if w and len(w) > 1), key=len, reverse=True)
    patterns = [(re.compile(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", re.I), w) for w in words]
    patterns += [(re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "an email address"),
                 (re.compile(r"https?://\S+"), "a URL")]
    hits = []
    for n, line in enumerate(read(path).split("\n"), 1):
        for regex, word in patterns:
            for m in regex.finditer(line):
                hits.append((n, f"{m.group(0)} ({word})" if word.startswith("a") and " " in word else m.group(0)))
    return hits


# ---------------------------------------------------------------- commands

def args_vendor(p):
    p.add_argument("--force", action="store_true", help="overwrite an existing spry/process/")
    p.add_argument("--root", dest="vendor_root", help="the project to copy into (default: current folder)")
    p.add_argument("--diff", action="store_true", help="change nothing; list what differs from the plugin")


def cmd_vendor(project, args) -> int:
    if args.diff:
        lines = vendor_diff(args.vendor_root or args.root or os.getcwd())
        print("\n".join(lines) or "same as the plugin")
        return 0
    for path in vendor(args.vendor_root or args.root or os.getcwd(), args.force):
        print("wrote: " + path)
    return 0


command("vendor", "copy process/ and the tool into a project (run the plugin's copy)",
        args_vendor, cmd_vendor, needs="none")


def args_scrub(p):
    p.add_argument("file")


def cmd_scrub(project, args) -> int:
    hits = scrub(project, args.file)
    for n, word in hits:
        print(f"{args.file}:{n}: {word}")
    print(f"{len(hits)} private word{'s' if len(hits) != 1 else ''}")
    return 1 if hits else 0


command("scrub", "private words still in a file meant to leave the project", args_scrub, cmd_scrub)


def args_proc(p):
    p.add_argument("file", help="e.g. slicing (spry/process/slicing.md)")
    p.add_argument("section", nargs="*", help="`##` headings to print, by their first words; none prints the whole file")
    p.add_argument("--list", action="store_true", help="the headings and their sizes")
    p.add_argument("--for", dest="skill", action="store_true",
                   help="`file` is a skill: everything it reads before it starts, in one call (" + ", ".join(PROC_FOR) + ")")


def cmd_proc(project, args) -> int:
    print(proc_for(project, args.file) if args.skill else proc(project, args.file, args.section, args.list), end="")
    return 0


command("proc", "a process file, or only the sections a skill needs", args_proc, cmd_proc, needs="light")


def args_find(p):
    p.add_argument("query", nargs="+")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--rebuild", action="store_true", help="rebuild the local index from scratch")


def cmd_find(project, args) -> int:
    hits = find(project, " ".join(args.query), args.limit, args.rebuild)
    for path, line, heading, snippet in hits:
        print(f"{path}:{line} · {heading}\n    {snippet}")
    if not hits:
        print("nothing found")
    return 0


command("find", "search spry/ and AGENTS.md", args_find, cmd_find)


def args_install(p):
    p.add_argument("--agent", default="generic", choices=AGENTS)
    p.add_argument("--root", dest="install_root", help="the project (default: current folder)")


def cmd_install(project, args) -> int:
    for path in install(args.install_root or args.root or os.getcwd(), args.agent):
        print("wrote: " + path)
    return 0


command("install", "put the skills in spry/skills/ and list them in AGENTS.md, for another agent (run the plugin's copy)",
        args_install, cmd_install, needs="none")


def args_codeowners(p):
    p.add_argument("--check", action="store_true", help="change nothing; exit 1 if it is stale")


def cmd_codeowners(project, args) -> int:
    text = codeowners(project)
    for p in project.problems:
        print(p)
    path = os.path.join(project.root, ".github", "CODEOWNERS")
    current = read(path) if os.path.isfile(native(path)) else None
    if args.check:
        print("up to date" if current == text else "stale: .github/CODEOWNERS")
        return 0 if current == text else 1
    if current != text:
        os.makedirs(native(os.path.dirname(path)), exist_ok=True)
        write(path, text)
        print("wrote: .github/CODEOWNERS")
    else:
        print("up to date")
    return 0


command("codeowners", "write .github/CODEOWNERS from team.review", args_codeowners, cmd_codeowners)


def args_tests(p):
    p.add_argument("--slowest", action="store_true", help="the slowest tests and files")
    p.add_argument("--record", nargs="+", metavar="PART=SECONDS", help="/spry:test-all: the whole suite's time, "
                   "each part's (and total= when the parts overlap), into the step log for the upkeep line")
    p.add_argument("--junit", help="report file, folder or glob (default: tests.junit)")
    p.add_argument("--limit", type=int, default=10)


def cmd_tests(project, args) -> int:
    if args.record:
        print(test_all_record(project, args.record))
        return 0
    if not args.slowest:
        raise SystemExit("tests --slowest, or tests --record part=seconds …")
    print(slowest(project, args.junit, args.limit))
    return 0


command("tests", "test-suite reports", args_tests, cmd_tests)


def args_draw(p):
    p.add_argument("seed", nargs="?")
    p.add_argument("counter", nargs="?", help="the step number; add 1 on every draw")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--seed", dest="new_seed", action="store_true", help="print a fresh seed")
    g.add_argument("--pick", action="store_true", help="one line from stdin")
    g.add_argument("--sample", type=int, metavar="K", help="K distinct lines from stdin")
    g.add_argument("--shuffle", action="store_true", help="every line from stdin, reordered")
    g.add_argument("--int", type=int, metavar="N", help="a number from 0 to N-1")


def cmd_draw(project, args) -> int:
    if args.new_seed:
        print(new_seed())
        return 0
    if args.seed is None or args.counter is None:
        print("draw needs <seed> <counter>", file=sys.stderr)
        return 2
    if args.int is not None:
        print("\n".join(draw(args.seed, args.counter, [], "int", args.int)))
        return 0
    choices = [line.strip() for line in sys.stdin.read().split("\n")
               if line.strip() and not line.strip().startswith("#")]
    mode = "pick" if args.pick else "shuffle" if args.shuffle else "sample"
    print("\n".join(draw(args.seed, args.counter, choices, mode, args.sample or 1)))
    return 0


command("draw", "a replayable choice for an exploratory walk", args_draw, cmd_draw, needs="none")
# module: patch.py
# ---------------------------------------------------------------- patch

# A project's own changes to its copy of the tool, kept across updates (v2 release 3b): each is a diff in
# `spry/tool/patches/<n>-<name>.patch`, against the release with the patches before it. Two hashes in
# config say what is true — `tool.stock`, the release as shipped, and `tool.patched`, the tool with every
# patch applied — so no second copy of the tool is kept and nothing is read from git history. The tool's
# `PATCHES = <n>` line counts them; it is the one line a patch never carries.

PATCH_COUNT = re.compile(r"^PATCHES = \d+", re.M)
PATCH_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
PATCH_FILE = re.compile(r"^(\d+)-([a-z0-9][a-z0-9-]*)\.patch$")
PATCH_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
PATCH_MODULE = re.compile(r"^# module: (\S+\.py)$")
PATCH_KEYS = ("Why", "Upstream", "Modules")
# A patch with a hunk in one of these changes what a check proves: `status` and the update's ask name it.
# Every stack module (`stacks/<name>/stack.py`) counts too: its rows decide `caught`, failed files, skips.
CHECK_MODULES = ("check.py", "merge.py", "gate.py", "falsify.py", "joined.py")
PATCH_STATE = "patch-apply"   # under .spry/: an update stopped on a patch, until --continue, --drop or --abort


@dataclass
class ToolPatch:
    number: int
    name: str
    path: str
    header: dict
    body: list   # the diff's lines, from its `--- a/` line on


def tool_path(project) -> str:
    return os.path.join(project.spry, "tool", "spry.py")


def patches_dir(project) -> str:
    return os.path.join(project.spry, "tool", "patches")


def tool_text(path: str) -> str:
    """The tool as text, LF line ends: a CRLF checkout is the same tool."""
    with open(native(path), encoding="utf-8", newline="") as handle:
        return handle.read().replace("\r\n", "\n")


def tool_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def without_count(text: str) -> str:
    return PATCH_COUNT.sub("PATCHES = 0", text, count=1)


def with_count(text: str, n: int) -> str:
    return PATCH_COUNT.sub(f"PATCHES = {n}", text, count=1)


def tool_line(text: str, name: str) -> str:
    """`VERSION` or `PATCHES` of a copy of the tool, from its text — empty when it has none."""
    m = re.search(rf'^{name} = "?([^"\s]+)"?', text[:32768], re.M)
    return m.group(1) if m else ""


def patches_said(n: int) -> str:
    return f"+{n} local patch{'es' if n != 1 else ''}" if n else ""


def version_said(version: str = VERSION, n: int = PATCHES) -> str:
    """`0.120.0`, or `0.120.0 +2 local patches`: a report against a patched tool is never read as one against spry."""
    return f"{version} {patches_said(n)}".strip()


def patch_diff(old: str, new: str) -> list:
    """The unified diff from `old` to `new`, three lines of context, as lines without their ends."""
    return list(difflib.unified_diff(old.split("\n"), new.split("\n"), "a/spry/tool/spry.py", "b/spry/tool/spry.py",
                                     n=3, lineterm=""))


def patch_hunks(body: list) -> list:
    """[(old start, [old lines], [new lines], new start)] of a diff's hunks, each as long as its `@@` line says; an
    empty line in a hunk is an empty context line, which an editor that strips trailing spaces leaves."""
    hunks, i = [], 0
    while i < len(body):
        m = PATCH_HUNK.match(body[i])
        i += 1
        if not m:
            continue
        old_left = 1 if m.group(2) is None else int(m.group(2))
        new_left = 1 if m.group(4) is None else int(m.group(4))
        start = int(m.group(1)) - (0 if old_left == 0 else 1)
        new_start = int(m.group(3)) - (0 if new_left == 0 else 1)
        old, new = [], []
        while i < len(body) and (old_left > 0 or new_left > 0):
            line = body[i]
            i += 1
            if line.startswith("\\"):
                continue
            kind, text = (line[:1], line[1:]) if line else (" ", "")
            if kind == "-":
                old.append(text)
                old_left -= 1
            elif kind == "+":
                new.append(text)
                new_left -= 1
            else:
                old.append(text)
                new.append(text)
                old_left -= 1
                new_left -= 1
        hunks.append((start, old, new, new_start))
    return hunks


def patch_changes(body: list) -> list:
    """What a diff changes, without its places or context: sorted `-line` and `+line`."""
    return sorted(line for line in body if line[:1] in ("-", "+") and not line.startswith(("--- ", "+++ ")))


def apply_hunks(text: str, body: list, reverse: bool = False) -> str | None:
    """`text` with the diff applied — or taken back, with `reverse` — each hunk where its lines stand,
    nearest the place the diff names; None when one is nowhere."""
    lines, out, at, shift = text.split("\n"), [], 0, 0
    for start, old, new, new_start in patch_hunks(body):
        if reverse:
            old, new, start = new, old, new_start
        want = max(at, start + shift)
        found = None
        for distance in range(len(lines) + 1):
            for place in ((want - distance, want + distance) if distance else (want,)):
                if at <= place <= len(lines) - len(old) and lines[place:place + len(old)] == old:
                    found = place
                    break
            if found is not None:
                break
        if found is None:
            return None
        out += lines[at:found] + new
        at = found + len(old)
        shift = found - start
    return "\n".join(out + lines[at:])


def changed_places(body: list) -> list:
    """Where in the old file a diff changes something: each removed line, and where each insertion goes."""
    places = []
    for start, old, new, _new_start in patch_hunks(body):
        matcher = difflib.SequenceMatcher(None, old, new, autojunk=False)
        for tag, i1, i2, _j1, _j2 in matcher.get_opcodes():
            if tag != "equal":
                places += list(range(start + i1, start + max(i2, i1 + 1)))
    return places


def hunk_modules(base: str, body: list) -> list:
    """The source modules a diff changes, from the `# module:` lines of the tool it is against."""
    marks = [(i, m.group(1)) for i, line in enumerate(base.split("\n")) if (m := PATCH_MODULE.match(line))]
    found = set()
    for place in changed_places(body):
        before = [name for i, name in marks if i < place]
        found.add(before[-1] if before else "head.py")
    return sorted(found)


def read_patches(project) -> list:
    folder = patches_dir(project)
    out = []
    if not os.path.isdir(native(folder)):
        return out
    for name in os.listdir(native(folder)):
        m = PATCH_FILE.match(name)
        if not m:
            continue
        lines = tool_text(os.path.join(folder, name)).split("\n")
        start = next((i for i, line in enumerate(lines) if line.startswith("--- ")), len(lines))
        header = {}
        for line in lines[:start]:
            key, sep, value = line.partition(":")
            if sep and key.strip() in PATCH_KEYS:
                header[key.strip()] = value.strip()
        out.append(ToolPatch(int(m.group(1)), m.group(2), os.path.join(folder, name), header, lines[start:]))
    return sorted(out, key=lambda p: (p.number, p.name))


def patch_file_text(patch: ToolPatch) -> str:
    head = [f"{key}: {patch.header[key]}" for key in PATCH_KEYS if patch.header.get(key)]
    body = list(patch.body)
    while body and body[-1] == "":
        body.pop()
    return "\n".join(head + [""] + body) + "\n"


def upstream_open(patch: ToolPatch) -> bool:
    """Neither contributed, declined nor kept for this project only: `status` lists it, so patches lead upstream."""
    said = patch.header.get("Upstream", "").lower()
    return not said.startswith(("contributed", "declined", "this project only"))


def changes_a_check(patch: ToolPatch) -> bool:
    return any(m.strip() in CHECK_MODULES or re.fullmatch(r"stacks/[^/]+/stack\.py", m.strip())
               for m in patch.header.get("Modules", "").split(","))


def tool_record(project) -> dict:
    record = project.config.get("tool")
    return record if isinstance(record, dict) else {}


def apply_all(stock: str, patches: list) -> str:
    text = stock
    for p in patches:
        applied = apply_hunks(text, p.body)
        if applied is None:
            raise SystemExit(f"{project_rel(p.path)} no longer applies to the tool it was saved against")
        text = applied
    return text


def project_rel(path: str) -> str:
    parts = path.replace(os.sep, "/").split("/")
    return "/".join(parts[parts.index("spry"):]) if "spry" in parts else path


def stock_candidates(project, current: str, patches: list):
    """(how, text) of copies that may be the release this tool came from, each checked by its hash before
    use: the plugin running, the installed plugin's copy of the same version, and the tool with its
    patches taken back — as it stands, and as last committed (a blob, so a shallow clone has it too)."""
    here = os.path.abspath(__file__)
    own = os.path.realpath(tool_path(project))
    version = tool_line(current, "VERSION")
    plugins = [here] if os.path.realpath(here) != own else []
    if version:
        plugins.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(here))), version, "tool", "spry.py"))
        plugins += sorted(glob.glob(os.path.join(os.path.expanduser("~"), ".claude", "plugins", "cache", "*", "spry",
                                                 version, "tool", "spry.py")))
    seen = set()
    for path in plugins:
        real = os.path.realpath(path)
        if real != own and real not in seen and os.path.isfile(native(path)):
            seen.add(real)
            yield "plugin", tool_text(path)
    copies = [current]
    committed = committed_tool(project)
    if committed and committed != current:
        copies.append(committed)
    for text in copies:
        text = without_count(text)
        for p in reversed(patches):
            text = apply_hunks(text, p.body, reverse=True)
            if text is None:
                break
        if text is not None:
            yield "reversed", text


def committed_tool(project) -> str:
    """The project's tool as last committed — a blob, which a shallow clone has too — or empty."""
    done = git(project.root, "show", "HEAD:" + project.rel(tool_path(project)))
    return done.stdout.replace("\r\n", "\n") if done.returncode == 0 else ""


def stock_of(project, current: str, patches: list) -> str:
    """The release the project's tool came from, checked against `tool.stock`. With none recorded yet and
    no patches, a plugin's copy of the same version stands in."""
    recorded = tool_record(project).get("stock")
    version = tool_line(current, "VERSION")
    for how, text in stock_candidates(project, current, patches):
        text = without_count(text)
        if recorded and tool_hash(text) == recorded:
            return text
        if not recorded and not patches and how == "plugin" and tool_line(text, "VERSION") == version:
            return text
    if recorded:
        raise SystemExit(f"cannot rebuild spry {version} as shipped: its patches do not come off cleanly — run "
                         f"this with the plugin's spry.py at {version}")
    raise SystemExit(f"no copy of spry {version} as shipped to compare with — run this with the plugin's spry.py "
                     f"at {version}")


def set_tool_record(project, stock: str, patched: str) -> None:
    """`tool.stock` and `tool.patched` in config, the rest of the file as it was written."""
    path = os.path.join(project.spry, "spry.config.json")
    text = read(path)
    value = {"stock": tool_hash(stock), "patched": tool_hash(patched)}
    block = '"tool": ' + json.dumps(value, indent=2).replace("\n", "\n  ")
    m = re.search(r'"tool"\s*:\s*\{[^{}]*\}', text)
    if m:
        text = text[:m.start()] + block + text[m.end():]
    else:
        end = text.rstrip().rfind("}")
        head = text[:end].rstrip()
        text = head + ("," if not head.endswith("{") else "") + "\n  " + block + "\n" + text[end:]
    if json.loads(text).get("tool") != value:
        raise SystemExit("spry.config.json: could not write `tool`")
    write(path, text)
    project.config["tool"] = value


def write_tool(project, text: str) -> None:
    """Whole or not at all: an interrupted write never leaves half a tool."""
    path = tool_path(project)
    write(path + ".new", text)
    os.replace(native(path + ".new"), native(path))


def compiles(text: str) -> str:
    """Empty when the tool compiles, else where it does not."""
    try:
        compile(text, "spry.py", "exec")
    except SyntaxError as e:
        return f"line {e.lineno}: {e.msg}"
    return ""


COPIED_OVER = ("a release was copied over the patched tool, its patches out of it — "
               "`python3 <plugin>/tool/spry.py patch apply` merges them back")


def unsaved_edit(project) -> str:
    """Why `check` fails on the project's tool — an edit not saved as a patch, a patch file without its
    change, or an update stopped on a patch — or empty."""
    if os.path.isfile(native(os.path.join(project.root, ".spry", PATCH_STATE, "state.json"))):
        return ("`patch apply` stopped on a patch and is unfinished — `patch apply --continue`, `--drop` or "
                "`--abort`")
    record, path = tool_record(project), tool_path(project)
    if not record.get("patched") or not os.path.isfile(native(path)):
        return ""
    text = tool_text(path)
    carried, files = int(tool_line(text, "PATCHES") or 0), len(read_patches(project))
    if tool_hash(text) != record["patched"]:
        if carried != files:
            return COPIED_OVER
        return ("edited and not saved as a patch: an update would overwrite it — `spry.py patch save <name> "
                "--why \"…\"`, or put it back")
    if carried != files:
        return (f"carries {carried} local patch{'es' if carried != 1 else ''} but spry/tool/patches/ holds {files} — "
                "put the missing file back, or take its change out and `patch save` again")
    return ""


def patch_status(project) -> str:
    """`Tool: 0.120.0 +2 local patches — …` for `status`, or empty for a tool as shipped."""
    patches = read_patches(project)
    if not patches:
        return ""
    path = tool_path(project)
    version = tool_line(tool_text(path), "VERSION") if os.path.isfile(native(path)) else "?"
    parts = []
    checks = [p.name for p in patches if changes_a_check(p)]
    if checks:
        parts.append(f"changes a check: {', '.join(checks)}")
    unoffered = [p.name for p in patches if upstream_open(p)]
    if unoffered:
        parts.append(f"not contributed yet: {', '.join(unoffered)} (/spry:contribute)")
    return f"Tool: {version_said(version, len(patches))}" + (" — " + "; ".join(parts) if parts else "")


# ---------------------------------------------------------------- patch save

def patch_save(project, name: str, why: str = "", upstream: str = "") -> list:
    """Save the edit to the project's tool as a patch: a new one, or the last one again under its name."""
    if not PATCH_NAME.match(name):
        raise SystemExit(f"`{name}`: a patch's name is lowercase letters, digits and hyphens")
    if os.path.isfile(native(os.path.join(project.root, ".spry", PATCH_STATE, "state.json"))):
        raise SystemExit("`patch apply` is unfinished — `patch apply --continue`, `--drop` or `--abort` first")
    path = tool_path(project)
    if not os.path.isfile(native(path)):
        raise SystemExit("no spry/tool/spry.py in this project")
    current = tool_text(path)
    problem = compiles(current)
    if problem:
        raise SystemExit(f"spry/tool/spry.py does not compile ({problem}) — fix it before saving")
    patches = read_patches(project)
    if int(tool_line(current, "PATCHES") or 0) != len(patches):
        raise SystemExit(COPIED_OVER if patches else unsaved_edit(project) or "the tool's PATCHES line is wrong")
    stock = stock_of(project, current, patches)
    if tool_line(stock, "VERSION") != tool_line(current, "VERSION"):
        raise SystemExit(f"the tool says {tool_line(current, 'VERSION')} but came from spry "
                         f"{tool_line(stock, 'VERSION')}: a release was copied over it — `python3 <plugin>/tool/spry.py "
                         "patch apply`")
    same = [p for p in patches if p.name == name]
    if same and same[0] is not patches[-1]:
        raise SystemExit(f"`{name}` is not the last patch: save this change under a new name")
    kept = patches[:-1] if same else patches
    base = apply_all(stock, kept)
    body = patch_diff(base, without_count(current))
    if not body:
        raise SystemExit("the tool has no change to save since its last patch")
    if not same and not why:
        raise SystemExit("say why the project needs it: --why \"…\"")
    header = dict(same[0].header) if same else {}
    header.update({k: " ".join(v.split()) for k, v in (("Why", why), ("Upstream", upstream)) if v})
    header.setdefault("Upstream", "not yet")
    header["Modules"] = ", ".join(hunk_modules(base, body))
    number = same[0].number if same else (patches[-1].number + 1 if patches else 1)
    patch = ToolPatch(number, name, os.path.join(patches_dir(project), f"{number:02d}-{name}.patch"), header, body)
    os.makedirs(native(patches_dir(project)), exist_ok=True)
    write(patch.path, patch_file_text(patch))
    final = with_count(without_count(current), len(kept) + 1)
    write_tool(project, final)
    set_tool_record(project, stock, final)
    out = [f"saved: {project_rel(patch.path)} ({header['Modules']})",
           f"tool: {version_said(tool_line(final, 'VERSION'), len(kept) + 1)}"]
    if changes_a_check(patch):
        out.append("it changes a check: a reviewer reads it as a lowered floor")
    if upstream_open(patch):
        out.append("offer it to spry when other projects would want it: /spry:contribute")
    return out


# ---------------------------------------------------------------- patch apply

def merge_texts(current: str, base: str, other: str, labels: tuple) -> tuple:
    """(merged text, conflicts): `other`'s change from `base` merged into `current` by `git merge-file`,
    which needs no repository and no history."""
    folder = tempfile.mkdtemp(prefix="spry-patch-")
    try:
        paths = []
        for name, text in (("current", current), ("base", base), ("other", other)):
            paths.append(os.path.join(folder, name))
            with open(paths[-1], "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
        done = subprocess.run(["git", "-c", "merge.conflictStyle=merge", "merge-file", "-p", "-L", labels[0], "-L", labels[1], "-L", labels[2], *paths],
                              capture_output=True)
    except FileNotFoundError:
        raise SystemExit("`patch apply` needs git on the PATH (`git merge-file`)")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    if done.returncode < 0 or done.returncode > 127:
        raise SystemExit("git merge-file failed: " + done.stderr.decode("utf-8", "replace").strip())
    return done.stdout.decode("utf-8", "replace"), done.returncode


def changelog_mentions(plugin_tool: str, issue: str, after: str) -> bool:
    """True when the plugin's changelog names issue `#n` in a release after version `after`."""
    path = os.path.join(os.path.dirname(os.path.dirname(plugin_tool)), "CHANGELOG.md")
    if not os.path.isfile(native(path)) or not issue:
        return False
    newer, older = False, version_tuple(after) if after else None
    for line in read(path).split("\n"):
        m = re.match(r"^## (\d+\.\d+\.\d+)", line)
        if m:
            newer = older is None or version_tuple(m.group(1)) > older
        elif newer and re.search(rf"#{issue}\b", line):
            return True
    return False


def patch_verdict(patch: ToolPatch, body: list, plugin_tool: str, old_version: str) -> str:
    old, new = patch_changes(patch.body), patch_changes(body)
    if not new:
        return "upstream has it: dropped"
    if new == old:
        issue = re.match(r"contributed:?\s*#?(\d+)", patch.header.get("Upstream", ""), re.I)
        if issue and changelog_mentions(plugin_tool, issue.group(1), old_version):
            return f"kept, but #{issue.group(1)} shipped: upstream did it differently — review"
        return "kept"
    left = list(old)
    for line in new:
        if line not in left:
            return "kept, changed by the merge — review it"
        left.remove(line)
    return "partly upstream: what is left is kept — review it"


def state_dir(project) -> str:
    return os.path.join(project.root, ".spry", PATCH_STATE)


def state_save(project, state: dict, texts: dict) -> None:
    folder = state_dir(project)
    os.makedirs(native(folder), exist_ok=True)
    for name, text in texts.items():
        write(os.path.join(folder, name), text)
    write(os.path.join(folder, "state.json"), json.dumps(state, indent=1, ensure_ascii=False) + "\n")


def state_text(project, name: str) -> str:
    return tool_text(os.path.join(state_dir(project), name))


def patch_abort(project) -> list:
    """Everything `patch apply` touched, as it was before: the tool, its patch files and the config."""
    folder = state_dir(project)
    state = json.loads(read(os.path.join(folder, "state.json")))
    keep = set()
    os.makedirs(native(patches_dir(project)), exist_ok=True)
    for p in state["patches"]:
        patch = ToolPatch(p["number"], p["name"], os.path.join(patches_dir(project), os.path.basename(p["path"])),
                          p["header"], p["body"])
        write(patch.path, patch_file_text(patch))
        keep.add(os.path.basename(patch.path))
    for name in os.listdir(native(patches_dir(project))):
        if PATCH_FILE.match(name) and name not in keep:
            os.remove(native(os.path.join(patches_dir(project), name)))
    write(os.path.join(project.spry, "spry.config.json"), state_text(project, "config.json"))
    write_tool(project, state_text(project, "before.py"))
    shutil.rmtree(folder)
    return ["put the tool, its patches and the config back as they were before `patch apply`"]


def no_record_check(project, current: str, here: str) -> str:
    """With no record of the tool as shipped and no patches, an edit is found against a plugin's copy of
    the tool's own version: refused, never overwritten. Empty when there is none to lose, else a note."""
    version = tool_line(current, "VERSION")
    for how, text in stock_candidates(project, current, []):
        if how == "plugin" and tool_line(text, "VERSION") == version:
            if without_count(text) != without_count(current):
                raise SystemExit(f"spry/tool/spry.py differs from spry {version} as shipped — save the edit first "
                                 "(`spry.py patch save <name> --why \"…\"`), or put it back")
            return ""
    return f" (no copy of {version} to compare with: the old tool was replaced whole)"


def patch_apply(project, how: str = "") -> tuple:
    """(exit code, lines) — put the running plugin's tool in place with the project's patches merged
    back, each given a verdict; a patch that conflicts stops it, for `--continue`, `--drop` or `--abort`."""
    here = os.path.abspath(__file__)
    if os.path.realpath(here) == os.path.realpath(tool_path(project)):
        raise SystemExit("run `patch apply` with the plugin's spry.py, not the project's copy")
    folder = state_dir(project)
    stopped = os.path.isfile(native(os.path.join(folder, "state.json")))
    if how and not stopped:
        raise SystemExit("no `patch apply` stopped on a patch")
    if how == "abort":
        return 0, patch_abort(project)
    new_stock = without_count(tool_text(here))
    new_version = tool_line(new_stock, "VERSION")
    if stopped and not how:
        raise SystemExit("`patch apply` stopped on a patch — `--continue` once it is redone, `--drop` it, or `--abort`")
    if stopped:
        state = json.loads(read(os.path.join(folder, "state.json")))
        if not state.get("stopped"):
            raise SystemExit("`patch apply` was cut off before it stopped on a patch — `patch apply --abort`, then "
                             "run it again")
        if state["to"] != tool_hash(new_stock):
            raise SystemExit(f"this `patch apply` was started with spry {state['to_version']}: finish it with that "
                             "plugin, or `--abort`")
        old_stock = state_text(project, "old-stock.py")
        theirs = state_text(project, "theirs.py")
        olds = [ToolPatch(p["number"], p["name"], p["path"], p["header"], p["body"]) for p in state["patches"]]
        k = state["next"]
        if how == "drop":
            state["results"].append([olds[k].name, "dropped on a yes", None])
        else:
            current = without_count(tool_text(tool_path(project)))
            if re.search(r"^(<<<<<<<|\|\|\|\|\|\|\||>>>>>>>)( |$)", current, re.M):
                raise SystemExit("spry/tool/spry.py still holds conflict markers")
            problem = compiles(current)
            if problem:
                raise SystemExit(f"spry/tool/spry.py does not compile ({problem})")
            body = patch_diff(theirs, current)
            state["results"].append([olds[k].name, "redone by hand" if body else "nothing left: dropped", body or None])
            theirs = current
        start = k + 1
    else:
        current = tool_text(tool_path(project))
        record = tool_record(project)
        olds = read_patches(project)
        if record.get("patched") and tool_hash(current) != record["patched"]:
            committed = committed_tool(project) if olds else ""
            if without_count(current) == new_stock and committed and tool_hash(committed) == record["patched"]:
                current = committed   # this release was copied over the patched tool: the patches come from the commit
            elif without_count(current) != new_stock or olds:
                raise SystemExit("spry/tool/spry.py was edited and not saved as a patch — `patch save <name>` "
                                 "first, or put it back")
        carried = int(tool_line(current, "PATCHES") or 0)
        if carried != len(olds) and not (without_count(current) == new_stock and not olds):
            raise SystemExit(f"spry/tool/spry.py carries {carried} local patch{'es' if carried != 1 else ''} but "
                             f"spry/tool/patches/ holds {len(olds)} — put the missing file back first")
        if not olds:
            note = "" if record.get("patched") else no_record_check(project, current, here)
            shutil.copyfile(here, tool_path(project) + ".new")
            os.replace(native(tool_path(project) + ".new"), native(tool_path(project)))
            set_tool_record(project, new_stock, new_stock)
            return 0, [f"tool: {new_version}, no local patches{note}"]
        old_stock = stock_of(project, current, olds)
        state = {"to": tool_hash(new_stock), "to_version": new_version, "stopped": False,
                 "from_version": tool_line(old_stock, "VERSION"), "next": 0, "results": [],
                 "patches": [{"number": p.number, "name": p.name, "path": p.path, "header": p.header, "body": p.body}
                             for p in olds]}
        state_save(project, state, {"old-stock.py": old_stock, "before.py": tool_text(tool_path(project)),
                                    "config.json": read(os.path.join(project.spry, "spry.config.json"))})
        theirs, start = new_stock, 0
    old_version = state["from_version"]
    for k in range(start, len(olds)):
        patch = olds[k]
        base = apply_all(old_stock, olds[:k])
        ours = apply_hunks(base, patch.body)
        if ours is None:
            raise SystemExit(f"{project_rel(patch.path)} no longer applies to spry {old_version}")
        merged, conflicts = merge_texts(theirs, base, ours,
                                        (f"spry {new_version}", f"spry {old_version}", f"patch {patch.name}"))
        problem = "" if conflicts else compiles(merged)
        if conflicts or problem:
            state.update(next=k, stopped=True)
            state_save(project, state, {"theirs.py": theirs})
            write_tool(project, merged)
            said = (f"{conflicts} conflict{'s' if conflicts != 1 else ''}, marked in spry/tool/spry.py" if conflicts
                    else f"merged, but the tool does not compile ({problem})")
            return 1, [f"stopped on {project_rel(patch.path)}: {said}.",
                       "Redo it with the person in spry/tool/spry.py, then `patch apply --continue`; or drop it on a "
                       "yes: `patch apply --drop`; or `patch apply --abort` to put everything back."]
        body = patch_diff(theirs, merged)
        state["results"].append([patch.name, patch_verdict(patch, body, here, old_version), body or None])
        theirs = merged
    return 0, patch_finish(project, state, olds, new_stock, theirs)


def patch_finish(project, state: dict, olds: list, new_stock: str, merged: str) -> list:
    """The patches saved again against the new release, then the tool and the record; the state goes
    last, so an interruption anywhere before leaves `--abort` all it needs."""
    by_name = {p.name: p for p in olds}
    out, written, base = [], [], new_stock
    os.makedirs(native(patches_dir(project)), exist_ok=True)
    for name, verdict, body in state["results"]:
        if not body:
            out.append(f"- {name}: {verdict}")
            continue
        number = len(written) + 1
        header = dict(by_name[name].header, Modules=", ".join(hunk_modules(base, body)))
        patch = ToolPatch(number, name, os.path.join(patches_dir(project), f"{number:02d}-{name}.patch"), header, body)
        write(patch.path, patch_file_text(patch))
        written.append(os.path.basename(patch.path))
        out.append(f"- {name}: {verdict}" + (" — changes a check" if changes_a_check(patch) else ""))
        if verdict.startswith(("partly", "kept, changed", "redone")):
            out += ["    " + line for line in body if line[:1] in ("-", "+") and not line.startswith(("--- ", "+++ "))]
        base = apply_hunks(base, body) or base
    for name in os.listdir(native(patches_dir(project))):
        if PATCH_FILE.match(name) and name not in written:
            os.remove(native(os.path.join(patches_dir(project), name)))
    final = with_count(merged, len(written))
    write_tool(project, final)
    set_tool_record(project, new_stock, final)
    if not os.listdir(native(patches_dir(project))):
        os.rmdir(native(patches_dir(project)))
    shutil.rmtree(state_dir(project))
    return [f"tool: {version_said(state['to_version'], len(written))} (from {state['from_version']})"] + out


# ---------------------------------------------------------------- patch list

def patch_list(project) -> list:
    patches = read_patches(project)
    if not patches:
        return ["no local patches: the tool is as spry shipped it"]
    out = []
    for p in patches:
        flags = [f for f, on in (("changes a check", changes_a_check(p)), ("not contributed yet", upstream_open(p))) if on]
        out.append(f"{project_rel(p.path)} — {p.header.get('Why', 'no reason given')}"
                   + (f" ({'; '.join(flags)})" if flags else ""))
        out.append(f"    upstream: {p.header.get('Upstream', 'not yet')} · modules: {p.header.get('Modules', '?')}")
    return out


# ---------------------------------------------------------------- commands

def args_patch(p):
    p.add_argument("action", choices=["list", "save", "apply"],
                   help="list the project's patches; save an edit to spry/tool/spry.py as one; apply them to the "
                        "plugin's tool (run the plugin's copy, as /spry:update does)")
    p.add_argument("name", nargs="?", help="save: the patch's name, e.g. utf8-gh; the last patch's name saves it again")
    p.add_argument("--why", default="", help="save: why the project needs it")
    p.add_argument("--upstream", default="",
                   help="save: `contributed #n`, `declined #n` or `this project only` (default: not yet)")
    how = p.add_mutually_exclusive_group()
    how.add_argument("--continue", dest="resume", action="store_true", help="apply: go on once the stopped patch is redone")
    how.add_argument("--drop", action="store_true", help="apply: drop the stopped patch (on the person's yes) and go on")
    how.add_argument("--abort", action="store_true", help="apply: put the tool back as it was before")


def cmd_patch(project, args) -> int:
    if args.action == "list":
        print("\n".join(patch_list(project)))
        return 0
    if args.action == "save":
        if not args.name:
            raise SystemExit("patch save <name>")
        print("\n".join(patch_save(project, args.name, args.why, args.upstream)))
        return 0
    how = "continue" if args.resume else "drop" if args.drop else "abort" if args.abort else ""
    code, lines = patch_apply(project, how)
    print("\n".join(lines))
    return code


command("patch", "the project's own patches to the tool, kept across updates", args_patch, cmd_patch, needs="light")
# module: tidy.py
# ---------------------------------------------------------------- tidy (§28)

TIDY_KINDS = ("code", "tests", "split")
TIDY_DEFAULTS = defaults("tidy", "falsify_cap", "tests")
# Where a name is defined, by file extension — what `tidy-signals` counts copies of. `tidy.definitions`
# ({".ext": pattern with one group per name}) adds to it or replaces a row.
DEFINITIONS = {
    ".py": r"^\s*(?:async\s+)?def\s+(\w+)|^\s*class\s+(\w+)",
    ".ts": r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\*?\s+(\w+)"
           r"|^\s*(?:export\s+)?(?:const|let)\s+(\w+)\s*(?::[^=]+)?=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*(?::[^=]+)?=>"
           r"|^\s*(?:export\s+)?(?:const|let)\s+(\w+)\s*=\s*(?:async\s+)?function\b"
           # A type's own shape, so `  type X,` in a formatter's one-name-a-line import list is no copy (CH-120).
           r"|^\s*(?:export\s+)?(?:declare\s+)?(?:default\s+)?(?:abstract\s+)?class\s+(\w+)"
           r"|^\s*(?:export\s+)?(?:declare\s+)?interface\s+(\w+)\s*(?:<|\{|extends\b)"
           r"|^\s*(?:export\s+)?(?:declare\s+)?type\s+(\w+)\s*(?:<.*?>)?\s*="
           r"|^\s*(?:export\s+)?(?:declare\s+)?(?:const\s+)?enum\s+(\w+)",
    ".go": r"^func\s+(?:\([^)]*\)\s*)?(\w+)|^type\s+(\w+)",
    ".rs": r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+(\w+)|^\s*(?:pub\s+)?(?:struct|enum|trait)\s+(\w+)",
    ".rb": r"^\s*def\s+(?:self\.)?(\w+[?!]?)|^\s*class\s+(\w+)",
}
for _ext in (".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts"):
    DEFINITIONS[_ext] = DEFINITIONS[".ts"]
# Names every file of a kind may define: a copy of one says nothing.
COMMON_NAMES = {"main", "constructor", "default", "render", "handler", "setUp", "tearDown", "__init__", "__repr__",
                "__str__", "__eq__", "__hash__", "toString", "init", "run", "Props", "State", "GET", "POST", "PUT",
                "PATCH", "DELETE", "loader", "action", "meta", "config", "setup", "Error", "Meta", "Config"}


def tidy_config(project: Project) -> dict:
    given = project.config.get("tidy") or {}
    if not isinstance(given, dict):
        raise SystemExit("spry.config.json: tidy is {\"falsify_cap\": minutes, \"tests\": [globs of shared test code]}")
    return {**TIDY_DEFAULTS, **given}


def tidy_kind(project: Project, item: Item | None):
    """`tidy:` of the task a slice builds, else None."""
    parent = item.parent if item is not None else None
    kind = str(parent.fm.get("tidy", "")).strip() if parent is not None and parent.type == "task" else ""
    return kind if kind in TIDY_KINDS else None


def slice_here(project: Project) -> Item | None:
    """The slice this branch builds, when one names it."""
    branch = current_branch(project)
    if not branch or branch in ("HEAD", main_branch(project)):
        return None
    found = [s for s in project.of_type("slice") if branch in (branch_of(s), slice_branch(s))]
    return found[0] if len(found) == 1 else None


def tidy_exceptions(item: Item) -> dict:
    """{file: reason} from the work order's `### Tidy exceptions`: `- `path` — why`."""
    out = {}
    for _i, line in section_lines(item.text, "Tidy exceptions") or []:
        found = re.match(r"^\s*[-*]\s+`([^`]+)`\s*(?:[—–:-]\s*(.*))?$", line)
        if found:
            out[posixpath.normpath(found.group(1))] = (found.group(2) or "").strip()
    return out


def diff_files(project: Project, base: str) -> dict:
    """{path: {"removed": [lines], "added": [lines], "hunks": [(removed, added)]}} for the branch against
    `base`, `spry/` aside."""
    diff = git(project.root, "diff", "--relative", "--no-renames", "-U0", f"{base}...HEAD", "--", ".", ":(exclude)spry")
    if diff.returncode != 0:
        raise PlanError(f"git diff against {base} failed: {diff.stderr.strip()}")
    files: dict = {}
    current, body = None, False
    for line in diff.stdout.split("\n"):
        if line.startswith("diff --git "):
            current, body = None, False
        elif not body and line.startswith("--- "):
            current = line[6:] if line.startswith("--- a/") else None
        elif not body and line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else current
            files.setdefault(current, {"removed": [], "added": [], "hunks": []})
        elif line.startswith("@@"):
            body = True
            if current:
                files[current]["hunks"].append(([], []))
        elif body and current and line[:1] in ("-", "+") and line:
            side = "removed" if line[0] == "-" else "added"
            files[current][side].append(line[1:])
            files[current]["hunks"][-1][0 if side == "removed" else 1].append(line[1:])
    return files


def renamed_names(files: dict, is_test) -> dict:
    """{old name: new name} — names the source diff renames: a removed line and the added line paired
    with it in the same hunk, whose words differ only by names."""
    out = {}
    for path, f in files.items():
        if is_test(path):
            continue
        for removed, added in f["hunks"]:
            if len(removed) != len(added):
                continue
            for old, new in zip(removed, added):
                a, b = re.findall(r"\w+|[^\w\s]", old), re.findall(r"\w+|[^\w\s]", new)
                if len(a) == len(b):
                    pairs = [(x, y) for x, y in zip(a, b) if x != y]
                    if pairs and all(re.fullmatch(r"\w+", x) and re.fullmatch(r"\w+", y) for x, y in pairs):
                        out.update(pairs)
    return out


def tidy_breaches(project: Project, item: Item, base: str) -> list:
    """[(file, what)] — what a branch whose task has `tidy:` changed on the side that must stay still
    (§28): a `code` tidy changes a test only by deleting lines, an import, or a name the source diff
    renames; `tests` and `split` change only test code; a `split` adds only lines it removed, or
    imports. A file named under `### Tidy exceptions` is the reviewer's to judge, not this check's."""
    kind = tidy_kind(project, item)
    if kind is None:
        return []
    shared = [glob_regex(g) for g in tidy_config(project)["tests"]]
    tests = project._test_globs() + shared
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    is_test = lambda path: any(g.match(path) for g in tests)  # noqa: E731
    files = diff_files(project, base)
    allowed = tidy_exceptions(item)
    out = []
    if kind in ("tests", "split"):
        for path in sorted(files):
            if not is_test(path) and not any(g.match(path) for g in docs) and path not in allowed:
                out.append((path, f"`tidy: {kind}` changes tests only — this is source"))
    if kind == "split":
        moved = collections.Counter(unspaced(x) for p, f in files.items() if is_test(p) for x in f["removed"])
        for path in sorted(p for p in files if is_test(p) and p not in allowed):
            new = [x for x in files[path]["added"] if x.strip() and not IMPORT_LINE.search(x)]
            stray = []
            for x in new:
                if moved[unspaced(x)] > 0:
                    moved[unspaced(x)] -= 1
                else:
                    stray.append(x)
            if stray:
                out.append((path, f"`tidy: split` only moves lines — {len(stray)} added here the branch did not remove: "
                                  f"`{' '.join(stray[0].split())[:60]}`"))
    if kind == "code":
        names = renamed_names(files, is_test)
        for path in sorted(p for p in files if is_test(p) and p not in allowed):
            removed = collections.Counter(unspaced(x) for x in files[path]["removed"])
            renamed = collections.Counter(unspaced(renamed_line(x, names)) for x in files[path]["removed"])
            stray = []
            for x in files[path]["added"]:
                key = unspaced(x)
                if not x.strip() or IMPORT_LINE.search(x):
                    continue
                for pool in (removed, renamed):
                    if pool[key] > 0:
                        pool[key] -= 1
                        break
                else:
                    stray.append(x)
            if stray:
                out.append((path, f"`tidy: code` changes a test only by deleting lines, an import, or a name the source "
                                  f"renames — `{' '.join(stray[0].split())[:60]}`; anything else is a slice of its own, "
                                  "or a file under `### Tidy exceptions`"))
    return out


def renamed_line(line: str, names: dict) -> str:
    return re.sub(r"\w+", lambda m: names.get(m.group(0), m.group(0)), line) if names else line


def tidy_warnings(project: Project, base: str):
    """`check --base`: an error for each file a tidy branch changed on the side that must stay still."""
    item = slice_here(project)
    if item is None:
        return
    try:
        found = tidy_breaches(project, item, base)
    except PlanError:
        return
    for path, what in found:
        project.problem(os.path.join(project.root, path), 1, what + " (§28)")


def tidy_runs(project: Project) -> list:
    """[(date, scope, found, tasks)] from `spry/knowledge/tidy.md`'s *Runs* table, oldest first."""
    try:
        text = read(os.path.join(project.spry, "knowledge", "tidy.md"))
    except OSError:
        return []
    rows = [cells for _i, cells in table_rows(section_lines(text, "Runs") or [])]
    return sorted((r + ["", "", ""])[:4] for r in rows if r and DATE.match(r[0].strip()))


def tidy_settled(project: Project) -> set:
    """The names *Settled* rows of `tidy.md` keep, in backticks: never offered again."""
    try:
        text = read(os.path.join(project.spry, "knowledge", "tidy.md"))
    except OSError:
        return set()
    return {name for _i, line in section_lines(text, "Settled") or [] for name in re.findall(r"`([^`]+)`", line)}


def in_progress_files(project: Project) -> dict:
    """{file: [slice IDs]} — the files the work orders of slices in progress name: a tidy leaves them be."""
    out: dict = {}
    for item in project.of_type("slice"):
        if not (claimed(item) or item.state == "closed") or project.done(item):
            continue
        # the work order is on the slice's branch: the main branch may still say `planned`
        for _i, line in section_lines(stage_text(project, item, branch_of(item)), "Work order") or []:
            for path in re.findall(r"^\s*[-*]\s+`([^`\s]+\.\w+)`", line):
                if item.id not in out.setdefault(path, []):
                    out[path].append(item.id)
    return out


def tidy_signals(project: Project, scope: list, since: str | None = None, top: int = 15) -> str:
    """`tidy-signals`: what a person or agent needs to find mess in one area, or in what changed since
    the last tidy — knowing no language beyond each extension's definition pattern. The agent judges."""
    listed = [r for r in git(project.root, "ls-files", "--", ".", ":(exclude)spry").stdout.split("\n") if r]
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    tests = project._test_globs() + [glob_regex(g) for g in tidy_config(project)["tests"]]
    patterns = dict(DEFINITIONS)
    patterns.update((tidy_config(project).get("definitions") or {}))
    wanted = [posixpath.normpath(s.replace("\\", "/")).rstrip("/") for s in scope if s]
    if since is None and not wanted:
        runs = tidy_runs(project)
        since = runs[-1][0].strip() if runs else None
    if since:
        changed = git(project.root, "log", f"--since={since}", "--name-only", "--format=", "--", ".", ":(exclude)spry")
        touched = {r for r in changed.stdout.split("\n") if r}
        files = [r for r in listed if r in touched]
        head = f"since the last tidy ({since}): {len(files)} files changed"
    else:
        files = [r for r in listed if not wanted or any(r == w or r.startswith(w + "/") for w in wanted)]
        head = f"{', '.join(wanted) or 'the repository'}: {len(files)} files"
    files = [r for r in files if not any(g.match(r) for g in docs) and os.path.splitext(r)[1] in patterns]
    out = [f"tidy-signals · {head}, {len(files)} of them code or tests", ""]
    log = git(project.root, "log", "-n", "1000", "--name-only", "--format=", "--", ".", ":(exclude)spry")
    churn = collections.Counter(r for r in log.stdout.split("\n") if r)
    sizes, defined = {}, collections.defaultdict(set)
    for rel in files:
        try:
            text = read(os.path.join(project.root, rel))
        except (OSError, UnicodeDecodeError):
            continue
        sizes[rel] = text.count("\n") + 1
        rx = re.compile(patterns[os.path.splitext(rel)[1]], re.M)
        for m in rx.finditer(text):
            name = next((g for g in m.groups() if g), None)
            if name and name not in COMMON_NAMES and not name.startswith("test") and len(name) > 2:
                defined[name].add(rel)
    # A copy outside the scope counts too: the first copy is often elsewhere.
    if defined:
        everywhere = [r for r in listed if os.path.splitext(r)[1] in patterns and not any(g.match(r) for g in docs)]
        names = set(defined)
        for rel in everywhere:
            if rel in sizes:
                continue
            try:
                text = read(os.path.join(project.root, rel))
            except (OSError, UnicodeDecodeError):
                continue
            for m in re.compile(patterns[os.path.splitext(rel)[1]], re.M).finditer(text):
                name = next((g for g in m.groups() if g), None)
                if name in names:
                    defined[name].add(rel)
    settled = tidy_settled(project)
    copies = sorted(((n, sorted(p)) for n, p in defined.items() if len(p) > 1),
                    key=lambda np: (-len(np[1]), -sum(churn[p] for p in np[1]), np[0]))
    out.append("## Names defined in more than one file — copies, or one name for two things")
    for name, paths in copies[:top]:
        where = ", ".join(paths[:4]) + (f" … +{len(paths) - 4}" if len(paths) > 4 else "")
        tag = " (settled)" if name in settled else (" (tests)" if all(any(g.match(p) for g in tests) for p in paths) else "")
        out.append(f"- `{name}` × {len(paths)}{tag} — {where}")
    if not copies:
        out.append("- none")
    out += ["", f"## Most changed, of the last {min(1000, len(log.stdout.split(chr(10))))} commits' files"]
    out += [f"- {rel} — {churn[rel]} commits, {sizes[rel]} lines" for rel in sorted(sizes, key=lambda r: (-churn[r], r))[:top]
            if churn[rel]] or ["- none"]
    out += ["", "## Largest"]
    out += [f"- {rel} — {n} lines" for rel, n in sorted(sizes.items(), key=lambda kv: (-kv[1], kv[0]))[:top]] or ["- none"]
    picked: dict = {}
    for row in pace_steps(project):
        for record in (row.get("picked") or {}).values():
            for name, seconds in record.get("top") or []:
                cell = picked.setdefault(name, [0, 0.0])
                cell[0] += 1
                cell[1] += seconds or 0
    mine = {rel: picked[k] for rel in sizes for k in picked if rel == k or rel.endswith("/" + k.lstrip("./"))}
    out += ["", "## Test files the gate picks most (step log)"]
    out += [f"- {rel} — picked {n}×, {duration(t)} in all" for rel, (n, t) in
            sorted(mine.items(), key=lambda kv: (-kv[1][1], -kv[1][0], kv[0]))[:top]] or ["- none recorded"]
    busy = in_progress_files(project)
    near = {p: ids for p, ids in busy.items() if p in sizes}
    out += ["", "## Leave alone — slices in progress name these"]
    out += [f"- {p} — {', '.join(ids)}" for p, ids in sorted(near.items())] or ["- none"]
    return "\n".join(out) + "\n"


def split_check(project: Project, slice_id: str, base: str | None = None, say=print) -> list:
    """`tidy-split`: the tests a split's files hold, listed by `tests.list` where the branch began and
    now — the same names, file paths aside, or the lines did not all move. Lines, the first the verdict."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise PlanError(f"no slice {slice_id}")
    command = str(project.config.get("tests", {}).get("list") or "")
    if "{files}" not in command:
        raise PlanError("tests.list is the runner's command that lists the tests in {files}, one per line "
                        "(" + ", ".join(f"`{h}`" for h in STACK_HINTS["list"]) + ")")
    if current_branch(project) not in (branch_of(item), slice_branch(item)):
        raise PlanError(f"switch to {slice_branch(item)} first: the tests now are listed in this tree")
    base = base or project.config.get("main_branch", default("main_branch"))
    fork = fork_point(project, base)
    prefix = git_prefix(project.root)
    tests = project._test_globs()
    touched = [p for p in diff_files(project, base) if any(g.match(p) for g in tests)]
    before = [p for p in touched if git(project.root, "cat-file", "-e", f"{fork}:{prefix}{p}").returncode == 0]
    after = [p for p in touched if os.path.isfile(native(os.path.join(project.root, p)))]
    timeout = int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout")))

    def listed(tree, files, env=None):
        if not files:
            return collections.Counter()
        code, output = run_command(fill_command(command, files), tree, timeout, env)
        if code != 0:
            last = (ANSI.sub("", output).strip().split("\n") or [""])[-1]
            raise PlanError(f"tests.list failed ({'timed out' if code is None else f'exit {code}'}): {last}")
        names = collections.Counter()
        for line in ANSI.sub("", output).split("\n"):
            for f in sorted(files, key=len, reverse=True):
                line = line.replace(f, "").replace(os.path.basename(f), "")
            line = re.sub(r"^[\s>:›|-]+", "", line).strip()
            if line:
                names[line] += 1
        return names

    with scratch_tree(project, fork, say) as (tree, env):
        was = listed(tree, before, env)
    now = listed(project.root, after)
    lost, new = was - now, now - was
    if not lost and not new:
        return [f"split: the same {sum(now.values())} tests before and after, in {len(before)} → {len(after)} files"]
    out = [f"split: the tests differ — {sum(lost.values())} gone, {sum(new.values())} new"]
    out += [f"- gone: {n}" for n in sorted(lost)[:10]] + [f"- new: {n}" for n in sorted(new)[:10]]
    return out


def test_file_count(project: Project) -> int:
    """How many test files the repository holds: a bigger suite and a slower one read apart."""
    listed = git(project.root, "ls-files", "--", ".", ":(exclude)spry").stdout.split("\n")
    globs = project._test_globs()
    return sum(1 for r in listed if r and any(g.match(r) for g in globs) and EXPECT_FILE_NAME.match(r.rsplit("/", 1)[-1]))


def test_all_record(project: Project, parts: list) -> str:
    """`tests --record part=seconds …`: a `test-all` row in the step log — the total, each part, and
    the number of test files — for the upkeep line (§28). The step log is this checkout's."""
    seconds = {}
    for given in parts:
        name, _, value = given.partition("=")
        try:
            seconds[name.strip()] = float(value)
        except ValueError:
            raise SystemExit(f"--record {given}: a part and its seconds, such as unit=41")
    total = seconds.pop("total", None)
    total = sum(seconds.values()) if total is None else total
    files = test_file_count(project)
    pace_log(project, "test-all", total, parts={k: round(v, 1) for k, v in seconds.items()}, files=files)
    return f"recorded · whole suite {duration(total)} · {files} test files"


DAY = 86400


UPKEEP_SUITE_DAYS = 7   # under ci.mode light or off, the days after which the whole suite is said to be due


def upkeep_line(project: Project) -> str:
    """`Upkeep: …` — slices merged since the last tidy, tidy tasks open, when the whole suite last ran
    (CH-180) and its time against 30 days before, from `tidy.md`, the plan and the step log. Shown, never written into a
    page the tool commits: the suite's times are this checkout's."""
    runs = tidy_runs(project)
    since = runs[-1][0].strip() if runs else ""
    merged = [s for s in project.of_type("slice") if project.done(s) and closed_on(s) and closed_on(s) > since]
    parts = [f"{len(merged)} slice{'s' if len(merged) != 1 else ''} merged "
             + (f"since the last tidy ({since})" if since else "and no tidy yet")]
    open_tasks = [t for t in project.of_type("task") if str(t.fm.get("tidy", "")).strip() in TIDY_KINDS
                  and not project.done(t) and t.state != "dropped"]
    parts.append(f"{len(open_tasks)} tidy task{'s' if len(open_tasks) != 1 else ''} open")
    rows = [r for r in pace_steps(project) if r.get("command") == "test-all" and isinstance(r.get("seconds"), (int, float))]
    mode = ci_mode(project)
    if not rows:
        parts.append("whole suite not timed yet — /spry:test-all"
                     + (f"; CI never runs it (ci.mode {mode})" if mode != "full" else ""))
    else:
        last = rows[-1]
        now = time.time()
        days = max(0, (date(*time.localtime(now)[:3]) - date(*time.localtime(float(last.get("at") or now))[:3])).days)
        ran = "today" if days == 0 else "yesterday" if days == 1 else f"{days} days ago"
        said = (f"whole suite last run {ran}, {duration(last['seconds'])}"
                + (f", {last['files']} test files" if last.get("files") else ""))
        older = [r for r in rows[:-1] if r.get("at", 0) <= last.get("at", 0) - 30 * DAY]
        before = older[-1] if older else (rows[0] if len(rows) > 1 else None)
        if before and before.get("seconds"):
            when = "in 30 days" if older else "since " + time.strftime("%Y-%m-%d", time.localtime(before.get("at", 0)))
            grew = round(100 * (last["seconds"] - before["seconds"]) / before["seconds"])
            said += f" — {grew:+d}% time"
            if last.get("files") and before.get("files"):
                said += f", {round(100 * (last['files'] - before['files']) / before['files']):+d}% files"
            said += f" {when}"
        if mode != "full" and days >= UPKEEP_SUITE_DAYS:
            said += f" — CI never runs it (ci.mode {mode}): /spry:test-all"
        parts.append(said)
    return "Upkeep: " + " · ".join(parts)


# ---------------------------------------------------------------- commands

def args_tidy_signals(p):
    p.add_argument("scope", nargs="*", help="folders or files (default: what changed since the last tidy in "
                   "spry/knowledge/tidy.md, else the repository)")
    p.add_argument("--since", metavar="DATE", help="the files changed since DATE instead of a scope")
    p.add_argument("--top", type=int, default=15, help="rows in each list (default 15)")


def cmd_tidy_signals(project, args) -> int:
    print(tidy_signals(project, args.scope, args.since, args.top), end="")
    return 0


command("tidy-signals", "what /spry:tidy reads to find mess: names defined twice, churn, size, "
                       "the test files the gate picks, and the files slices in progress hold (§28)",
        args_tidy_signals, cmd_tidy_signals)


def args_tidy_split(p):
    p.add_argument("slice")
    p.add_argument("--base", help="branch to diff against (default: main_branch in config)")


def cmd_tidy_split(project, args) -> int:
    try:
        said = split_check(project, args.slice, args.base)
    except PlanError as e:
        print(str(e), file=sys.stderr)
        return 1
    print("\n".join(said))
    return 0 if said[0].startswith("split: the same") else 1


command("tidy-split", "a split's proof: tests.list names the same tests before and after (§28)",
        args_tidy_split, cmd_tidy_split)
# module: serve.py
# ---------------------------------------------------------------- view / hooks

VIEWS = (("BACKLOG.md", "backlog", backlog_block), ("COVERAGE.md", "coverage", coverage_block),
         ("DONE.md", "done", done_block))
HOOK_MARK = "# spry: refresh .spry/view/"


def view(project: Project, since: str | None = None) -> list:
    """Write the backlog, coverage and done pages for this working tree to `.spry/view/`, never committed.

    With `since` (a git hook passes the commit it came from), only when the plan or a test file
    changed since then, or no view exists yet. Returns the files written."""
    folder = os.path.join(project.root, ".spry", "view")
    if since and all(os.path.isfile(native(os.path.join(folder, name))) for name, _, _ in VIEWS):
        diff = git(project.root, "diff", "--relative", "--name-only", since, "HEAD", "--", ".")
        globs = project._test_globs()
        paths = [p for p in diff.stdout.split("\n") if p]
        if diff.returncode == 0 and not any(p.startswith("spry/") or any(g.match(p) for g in globs) for p in paths):
            return []
    os.makedirs(native(folder), exist_ok=True)
    stamp = f"> Local view of this working tree, written {time.strftime('%Y-%m-%d %H:%M')} by `spry view`. Not committed."
    written = []
    for name, block, make in VIEWS:
        target = os.path.join(folder, name)
        content = make(project, target)
        if block == "backlog":
            content = backlog_times(project, content)   # this clone's hint: in the local page only
        source = os.path.join(project.spry, name)
        frame = read(source) if os.path.isfile(native(source)) else f"# {name[:-3].title()}\n\n<!-- spry:{block} -->\n<!-- /spry:{block} -->\n"
        text = replace_block(frame, block, content) or frame
        text = re.sub(r"^(# .*)$", lambda m: m.group(1) + "\n\n" + stamp, text, count=1, flags=re.M)
        write(target, text)
        written.append(project.rel(target))
    return written


def hooks(project: Project, remove: bool = False) -> list:
    """Install (or remove) git hooks that run `spry view --since` after a checkout or a pull.
    A hook spry did not write is never touched: the line to add is reported instead."""
    found = git(project.root, "rev-parse", "--git-path", "hooks")
    prefix = git(project.root, "rev-parse", "--show-prefix")
    if found.returncode != 0:
        raise SystemExit("not a git repository — hooks need one")
    folder = os.path.join(project.root, found.stdout.strip())
    prefix = prefix.stdout.strip()
    tool, config = shlex.quote(prefix + "spry/tool/spry.py"), shlex.quote(prefix + "spry/spry.config.json")
    run = (f"[ -f {config} ] && [ -f {tool} ] && command -v python3 >/dev/null 2>&1 || exit 0\n"
           f"python3 {tool} --root {shlex.quote(prefix or '.')} view --since \"$since\" || true\n")
    scripts = {"post-checkout": '[ "$3" = 1 ] || exit 0\nsince="$1"\n', "post-merge": "since=ORIG_HEAD\n"}
    out = []
    for name, head in scripts.items():
        path = os.path.join(folder, name)
        ours = os.path.isfile(native(path)) and HOOK_MARK in read(path)
        if remove:
            if ours:
                os.remove(native(path))
                out.append(f"removed: {name}")
            continue
        if os.path.isfile(native(path)) and not ours:
            out.append(f"kept: {name} is not spry's — add to it: python3 {tool} view --since <previous commit>")
            continue
        os.makedirs(native(folder), exist_ok=True)
        write(path, f"#!/bin/sh\n{HOOK_MARK} when the plan or a test changed. "
                    f"Remove: python3 {tool} hooks --remove\n{head}{run}")
        os.chmod(path, 0o755)
        out.append(f"wrote: {name}")
    return out


# ---------------------------------------------------------------- serve

SERVE_PORT = 8765
SERVE_STALE = 1.0  # seconds a read of the plan answers pages before the next request reads it again
SERVE_RAW = {"image/png", "image/jpeg", "image/gif", "image/webp", "image/svg+xml"}
SAFE_ATTRS = {"href", "src", "alt", "title", "open", "colspan", "rowspan", "align", "width", "height"}
LIST_ITEM = re.compile(r"^( *)([-*+]|\d{1,9}[.)])( +|$)(.*)$")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
RULE = re.compile(r"^ {0,3}([-*_])( *\1){2,} *$")


def safe_url(url: str) -> str:
    """A link target, or `#` for a scheme a page should never follow (`javascript:` …)."""
    url = url.strip()
    probe = re.sub(r"[\x00-\x20\x7f]", "", url)  # browsers drop these inside a URL: `java\tscript:` runs
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", probe) and not re.match(r"^(https?|mailto):", probe, re.I):
        return "#"
    return url if probe == url else re.sub(r"[\x00-\x1f\x7f]", "", url)


def serve_href(project: Project, path: str) -> str:
    """The URL of a file under the project, quoted: a `#`, `?` or `%` in a name stays part of it."""
    import html
    from urllib.parse import quote
    return html.escape("/" + quote(project.rel(path)))


def heading_slug(text: str) -> str:
    """GitHub's anchor for a heading: lower case, punctuation dropped, spaces to `-`."""
    text = re.sub(r"<[^>]*>|[`*_~]|\[([^\]]*)\]\([^)]*\)", r"\1", text).strip().lower()
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", text))


def md_inline(text: str, keep: list | None = None) -> str:
    """One paragraph's Markdown to HTML: code, links, images, emphasis, and the raw tags GitHub
    allows (HTML_TAGS, safe attributes only). Everything else is escaped — `<n>` stays text."""
    import html
    nested = keep is not None
    keep = [] if keep is None else keep  # shared with the call for a link's text, which holds its placeholders
    if not nested:
        text = text.replace("\x00", "\ufffd")  # \x00 marks a placeholder below

    def stash(s: str) -> str:
        keep.append(s)
        return f"\x00{len(keep) - 1}\x00"

    def tag(m):
        name = m.group(2).lower()
        if name not in HTML_TAGS:
            return m.group(0)
        if m.group(1):
            return stash(f"</{name}>")
        attrs = ""
        for key, value in re.findall(r"([a-zA-Z-]+)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", m.group(3)):
            key, value = key.lower(), value.strip("\"'")
            if key in SAFE_ATTRS:
                value = safe_url(value) if key in ("href", "src") else value
                attrs += f' {key}="{html.escape(value)}"'
        if re.search(r"\bopen\b(?!\s*=)", m.group(3)) and name == "details":
            attrs += " open"
        return stash(f"<{name}{attrs}>")

    def link(m):
        return stash(f'<a href="{html.escape(safe_url(m.group(2)))}">{md_inline(m.group(1), keep)}</a>')

    def image(m):
        return stash(f'<img src="{html.escape(safe_url(m.group(2)))}" alt="{html.escape(m.group(1))}">')

    def bare(m):
        return stash(f'<a href="{html.escape(m.group(1))}">{html.escape(m.group(1))}</a>')

    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"(`+)(.+?)\1", lambda m: stash("<code>" + html.escape(m.group(2).strip()) + "</code>"), text)
    text = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|~<>])", lambda m: stash(html.escape(m.group(1))), text)
    text = re.sub(r"<(https?://[^\s>]+)>", lambda m: bare(m), text)
    text = re.sub(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)((?:\s[^<>]*)?)/?>", tag, text)
    text = re.sub(r"!\[([^\]]*)\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)", image, text)
    text = re.sub(r"\[([^\]]+)\]\(<?([^)\s>]*)>?(?:\s+\"[^\"]*\")?\)", link, text)
    text = re.sub(r"(?<![\w/\"'=])(https?://[^\s<>\x00]*[^\s<>\x00.,;:!?)\]'\"])", bare, text)
    text = html.escape(text, quote=False)
    if len(text) < 20_000:  # the emphasis patterns are quadratic: a pathological paragraph stays plain
        text = re.sub(r"\*\*(?!\s)(.+?)(?<!\s)\*\*|(?<!\w)__(?!\s)(.+?)(?<!\s)__(?!\w)",
                      lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", text)
        text = re.sub(r"(?<![\w*])\*(?![\s*])(.+?)(?<![\s*])\*(?![\w*])|(?<!\w)_(?![\s_])(.+?)(?<![\s_])_(?!\w)",
                      lambda m: f"<em>{m.group(1) or m.group(2)}</em>", text)
        text = re.sub(r"~~(?!\s)(.+?)(?<!\s)~~", r"<del>\1</del>", text)
    text = re.sub(r"(?: {2,}|\\)\n", "<br>\n", text)
    if nested:
        return text
    restore = re.compile(r"\x00(\d+)\x00")
    for _ in range(3):  # a link's text holds placeholders of its own: two rounds, and one to spare
        text = restore.sub(lambda m: keep[int(m.group(1))], text)
    return text


def table_cells(line: str) -> list:
    """A table row's cells: split on `|`, but not on `\\|` or inside `code`."""
    cells, cell, code = [], "", False
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and s[i + 1:i + 2] == "|":
            cell, i = cell + "|", i + 2
            continue
        if c == "`":
            code = not code
        if c == "|" and not code:
            cells.append(cell.strip())
            cell = ""
        else:
            cell += c
        i += 1
    return cells + [cell.strip()]


def starts_block(lines: list, i: int) -> bool:
    """Does line `i` begin a block other than a paragraph or a list?"""
    s = lines[i].strip()
    return bool(FENCE.match(lines[i]) or HEADING.match(s) or RULE.match(lines[i]) or s.startswith((">", "<!--"))
                or ("|" in s and i + 1 < len(lines) and "-" in lines[i + 1] and TABLE_SEP.match(lines[i + 1])))


GHERKIN_KEYWORD = re.compile(r"^(\s*)(Feature:|Rule:|Background:|Scenario Outline:|Scenario Template:|Scenario:|Examples:|"
                             r"Example:|Scenarios:|Given\b|When\b|Then\b|And\b|But\b|\*)")


def gherkin_html(lines: list) -> str:
    """A Gherkin block, escaped, its keywords, quoted values, table bars and comments marked."""
    import html
    out = []
    for line in (line.rstrip("\r") for line in lines):   # a CRLF file, as a Windows checkout writes it
        if line.lstrip().startswith("#"):
            out.append(f'<span class="gc">{html.escape(line)}</span>')
            continue
        m = GHERKIN_KEYWORD.match(line)
        head, rest = (m.group(1) + f'<span class="gk">{html.escape(m.group(2))}</span>', line[m.end():]) if m else ("", line)
        rest = re.sub(r"&quot;.*?&quot;|\|", lambda q: f'<span class="gp">|</span>' if q.group(0) == "|"
                      else f'<span class="gs">{q.group(0)}</span>', html.escape(rest))
        out.append(head + rest)
    return "\n".join(out)


def md_html(text: str, slugs: dict | None = None, tight: bool = False) -> str:
    """Markdown to HTML, standard library only: what spry's documents use — headings, paragraphs,
    lists (nested, tasks), tables, quotes, code fences, rules, and the raw tags GitHub allows.
    HTML comments, spry's markers among them, are dropped."""
    import html
    slugs = {} if slugs is None else slugs
    lines = [re.sub(r"^\s+", lambda m: m.group(0).expandtabs(4), line) for line in text.split("\n")]
    out, i, n = [], 0, len(lines)
    while i < n:
        line, s = lines[i], lines[i].strip()
        if not s:
            i += 1
            continue
        fence = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence:
            mark, indent = fence.group(1), len(line) - len(line.lstrip())
            lang = s[len(mark):].strip().split()[0] if s[len(mark):].strip() else ""
            close = re.compile(r"^\s*" + re.escape(mark[0]) + "{" + str(len(mark)) + r",}\s*$")
            body, i = [], i + 1
            while i < n and not close.match(lines[i]):
                body.append(lines[i][indent:] if not lines[i][:indent].strip() else lines[i])
                i += 1
            i += 1
            cls = f' class="language-{html.escape(lang)}"' if lang else ""
            code = gherkin_html(body) if lang.lower() == "gherkin" else html.escape(chr(10).join(body))
            out.append(f"<pre><code{cls}>{code}</code></pre>")
            continue
        if s.startswith("<!--"):
            while i < n and "-->" not in lines[i]:
                i += 1
            rest = lines[i].split("-->", 1)[1].strip() if i < n else ""
            if rest:
                out.append(md_inline(rest))
            i += 1
            continue
        heading = HEADING.match(s)
        if heading:
            level, title = len(heading.group(1)), heading.group(2)
            slug = base = heading_slug(title)
            if base in slugs:
                slugs[base] += 1
                slug = f"{base}-{slugs[base]}"
            else:
                slugs[base] = 0
            out.append(f'<h{level} id="{html.escape(slug)}">{md_inline(title)}</h{level}>')
            i += 1
            continue
        if RULE.match(line):
            out.append("<hr>")
            i += 1
            continue
        if "|" in s and i + 1 < n and "-" in lines[i + 1] and TABLE_SEP.match(lines[i + 1]):
            aligns = []
            for cell in table_cells(lines[i + 1]):
                left, right = cell.startswith(":"), cell.endswith(":")
                aligns.append("center" if left and right else "right" if right else "left" if left else "")
            head = table_cells(line)
            rows, i = [], i + 2
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(table_cells(lines[i]))
                i += 1

            def cells(row, tag):
                row = (row + [""] * len(head))[:len(head)]
                return "".join(f"<{tag}" + (f' style="text-align:{aligns[k]}"' if k < len(aligns) and aligns[k] else "")
                               + f">{md_inline(c)}</{tag}>" for k, c in enumerate(row))
            body = "".join(f"<tr>{cells(r, 'td')}</tr>" for r in rows)
            out.append(f"<div class=\"table\"><table><thead><tr>{cells(head, 'th')}</tr></thead><tbody>{body}</tbody></table></div>")
            continue
        if s.startswith(">"):
            quote = []
            while i < n and lines[i].strip().startswith(">"):
                quote.append(re.sub(r"^\s*> ?", "", lines[i]))
                i += 1
            out.append(f"<blockquote>{md_html(chr(10).join(quote), slugs)}</blockquote>")
            continue
        item = LIST_ITEM.match(line)
        if item:
            depth, ordered = len(item.group(1)), item.group(2)[0].isdigit()
            start = int(item.group(2)[:-1]) if ordered else 1
            entries, loose = [], False
            while i < n:
                item = LIST_ITEM.match(lines[i])
                if not item or len(item.group(1)) != depth or item.group(2)[0].isdigit() != ordered or RULE.match(lines[i]):
                    break
                inner = depth + len(item.group(2)) + (len(item.group(3)) if item.group(4) else 1)
                body, i = [item.group(4)], i + 1
                while i < n:
                    if not lines[i].strip():
                        j = i
                        while j < n and not lines[j].strip():
                            j += 1
                        if j < n and len(lines[j]) - len(lines[j].lstrip()) > depth:
                            if not LIST_ITEM.match(lines[j]):
                                loose = True
                            body += [""] * (j - i)
                            i = j
                            continue
                        break
                    indent = len(lines[i]) - len(lines[i].lstrip())
                    if indent > depth:
                        body.append(lines[i][min(indent, inner):])
                    elif LIST_ITEM.match(lines[i]) or starts_block(lines, i):
                        break
                    else:
                        body.append(lines[i].strip())
                    i += 1
                entries.append(body)
                j = i
                while j < n and not lines[j].strip():
                    j += 1
                after = LIST_ITEM.match(lines[j]) if j < n else None
                if j > i and after and len(after.group(1)) == depth and after.group(2)[0].isdigit() == ordered:
                    loose, i = True, j
            parts = []
            for body in entries:
                box = re.match(r"^\[([ xX])\] ", body[0])
                if box:
                    body = [body[0][4:]] + body[1:]
                content = md_html("\n".join(body), slugs, tight=not loose)
                if box:
                    checked = " checked" if box.group(1) != " " else ""
                    parts.append(f'<li class="task"><input type="checkbox" disabled{checked}> {content}</li>')
                else:
                    parts.append(f"<li>{content}</li>")
            tag = "ol" if ordered else "ul"
            first = f' start="{start}"' if ordered and start != 1 else ""
            out.append(f"<{tag}{first}>{''.join(parts)}</{tag}>")
            continue
        if re.match(r"^</?([a-zA-Z][a-zA-Z0-9]*)", s) and re.match(r"^</?([a-zA-Z][a-zA-Z0-9]*)", s).group(1).lower() in HTML_TAGS:
            out.append(md_inline(s))
            i += 1
            continue
        para = []
        while i < n and lines[i].strip() and not starts_block(lines, i) and not (para and LIST_ITEM.match(lines[i])):
            para.append(lines[i].strip() if not lines[i].endswith("  ") else lines[i].lstrip())
            i += 1
        text_html = md_inline("\n".join(para))
        out.append(text_html if tight else f"<p>{text_html}</p>")
    return "\n".join(out)


def github_url(root: str) -> str | None:
    """https://github.com/<owner>/<repo> from the `origin` remote, for PR, issue and branch links."""
    done = git(root, "remote", "get-url", REMOTE)
    m = re.search(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$", done.stdout.strip()) if done.returncode == 0 else None
    return f"https://github.com/{m.group(1)}/{m.group(2)}" if m else None


def serve_short(project: Project, item: Item) -> str:
    """A tree row's count: a slice's state, or done/total of what the item counts."""
    if item.type == "slice":
        return "done" if project.done(item) else item.state
    kind = project.child_level(item.type)
    kids = project.counted(item, kind) if kind else []
    return f"{sum(map(project.done, kids))}/{len(kids)}" if kids else ""


def serve_mark(project: Project, item: Item) -> str:
    if project.done(item):
        return "done"
    if item.state in ("dropped", "draft", "open", "closed"):
        return item.state
    if item.type == "slice" and claimed(item):
        return "open"
    return "todo"


def serve_tree(project: Project, current: Item | None) -> str:
    import html
    chain = {current.id} | {a.id for a in current.ancestors()} if current else set()
    order = {"task": 1, "bug": 2, "slice": 3}

    def node(item: Item) -> str:
        here = ' aria-current="page"' if current is item else ""
        mark = serve_mark(project, item)
        struck = ' class="dropped"' if mark == "dropped" else ""
        row = (f'<a href="{serve_href(project, item.doc)}"{here}{struck} title="{html.escape(project.progress(item))}">'
               f'<i class="mark {mark}"></i><b>{html.escape(item.id)}</b> '
               f'<span>{html.escape(item.title)}</span><small>{html.escape(serve_short(project, item))}</small></a>')
        kids = sorted(item.children, key=lambda c: order.get(c.type, 0))
        if not kids:
            return f"<li>{row}</li>"
        open_ = " open" if item.id in chain or (not current and item in project.top) else ""
        return f"<li><details{open_}><summary>{row}</summary><ul>{''.join(map(node, kids))}</ul></details></li>"

    return f"<ul>{''.join(map(node, project.top))}</ul>" if project.top else "<p>No plan yet.</p>"


def serve_bar(project: Project, item: Item, caption: bool = False) -> str:
    """One bar for all the work under an item — done stories, tasks and bugs in their own colours,
    the rest empty — and a tick where the stories alone stand: one total, both figures (§13)."""
    import html
    if item.type in ("story", "task", "bug", "slice") or item.state == "dropped":
        return ""
    work = project.work(item)
    total = sum(t for _, t in work.values())
    if not total:
        return ""
    pct = lambda d, t: round(100 * d / t) if t else 0  # noqa: E731
    done = sum(d for d, _ in work.values())
    segs = "".join(f'<i class="{kind}" style="width:{100 * work[kind][0] / total:.2f}%"></i>'
                   for kind in ("story", "task", "bug") if work[kind][0])
    sd, st = work["story"]
    tick = f'<b style="left:{pct(sd, st)}%" title="stories {sd} of {st}"></b>' if st else ""
    parts = [f'<span class="{k}">{PLURAL[k]} {d} of {t}</span>' for k, (d, t) in work.items() if t]
    said = f"all work {done} of {total} ({pct(done, total)}%) · stories alone {sd} of {st} ({pct(sd, st)}%)"
    name = f'<figcaption><a href="{serve_href(project, item.doc)}">{html.escape(item.label)}</a></figcaption>' if caption else ""
    head = f"{item.label}: " if caption else ""
    return (f'<figure class="bar" aria-label="{html.escape(head + said)}">{name}'
            f'<div class="track">{segs}{tick}</div><p>{" · ".join(parts)} · <strong>all work {done} of {total} '
            f'({pct(done, total)}%)</strong>{f" · stories alone {pct(sd, st)}%" if st else ""}</p></figure>')


def serve_meta(project: Project, item: Item, repo: str | None) -> str:
    """Breadcrumbs and front-matter as badges; IDs link to their items."""
    import html

    def ref(ident: str) -> str:
        target = project.items.get(ident.split("/")[0])
        if not target:
            return html.escape(ident)
        return f'<a href="{serve_href(project, target.doc)}" title="{html.escape(target.title)}">{html.escape(ident)}</a>'

    crumbs = " › ".join(f'<a href="{serve_href(project, a.doc)}">{html.escape(a.label)}</a>'
                        for a in reversed(item.ancestors()))
    badges = [f'<span class="badge type">{html.escape(item.type)}</span>',
              f'<span class="badge {serve_mark(project, item)}">{html.escape(project.progress(item))}</span>']
    fm = item.fm
    for key in ("owner", "audience", "severity", "closed"):
        if fm.get(key):
            badges.append(f'<span class="badge">{key} {html.escape(str(fm[key]))}</span>')
    pr, issue, branch = fm.get("pr", ""), fm.get("issue", ""), fm.get("branch", "")
    for key, value, path in (("PR", pr, "pull"), ("issue", issue, "issues")):
        if isinstance(value, str) and value.isdigit():
            label = f"{key} #{value}"
            badges.append(f'<a class="badge" href="{repo}/{path}/{value}">{label}</a>' if repo
                          else f'<span class="badge">{label}</span>')
    for value in item_issues(item):
        label = f"issue #{value}"
        badges.append(f'<a class="badge" href="{repo}/issues/{value}">{label}</a>' if repo
                      else f'<span class="badge">{label}</span>')
    if branch:
        badges.append(f'<span class="badge"><code>{html.escape(branch)}</code></span>')
    rows = []
    for key, label in (("covers", "Covers"), ("blocked_by", "Blocked by"), ("breaks", "Breaks"),
                       ("introduced_by", "Introduced by"), ("related", "Related")):
        values = fm.get(key) or []
        values = [values] if isinstance(values, str) else values
        if isinstance(values, list) and values:
            if key == "covers" and item.parent:
                values = [f"{item.parent.id}/{v}" if "/" not in v else v for v in values]
            rows.append(f"<dt>{label}</dt><dd>{', '.join(ref(v) for v in values)}</dd>")
    links = f"<dl>{''.join(rows)}</dl>" if rows else ""
    return ((f'<nav class="crumbs">{crumbs}</nav>' if crumbs else "") + f'<div class="badges">{"".join(badges)}</div>'
            + serve_bar(project, item) + links)


# The tree's show/hide boxes: done shown, dropped hidden, until changed; kept per browser. The path
# to the page open is never hidden, and a done item with unfinished work under it (a bug) stays.
SERVE_TREE_SHOW = ('<p class="show">Show <label><input type="checkbox" id="show-done" checked> done</label> '
                   '<label><input type="checkbox" id="show-dropped"> dropped</label></p>')
SERVE_TREE_JS = ("for(const b of document.querySelectorAll('aside .show input')){const k='spry-'+b.id,"
                 "v=localStorage.getItem(k);if(v!==null)b.checked=v==='1';"
                 "b.onchange=()=>localStorage.setItem(k,b.checked?'1':'0')}")

SERVE_CSS = """
:root{--bg:#fff;--soft:#f7f8f5;--muted:#eef1ea;--code:#f4f6f1;--text:#171a16;--dim:#5c6458;--line:#e2e6dd;
--accent:#2f7d32;--accent-soft:#e9f4e6;--warn:#9a5b00;--warn-soft:#fdf3e2;--note:#2563a8;--note-soft:#eaf2fb;
--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#0e110e;--soft:#141814;--muted:#1b201b;--code:#161b16;--text:#e6ebe3;
--dim:#9aa496;--line:#252b24;--accent:#7cd67f;--accent-soft:rgb(124 214 127/10%);--warn:#f0b962;
--warn-soft:rgb(240 185 98/10%);--note:#7db3f0;--note-soft:rgb(125 179 240/10%);color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);
font:15px/1.6 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--accent)}header{position:sticky;top:0;z-index:2;display:flex;gap:16px;align-items:center;
padding:10px 20px;background:var(--bg);border-bottom:1px solid var(--line);flex-wrap:wrap}
header .brand{font-weight:700;color:var(--text);text-decoration:none}header nav{display:flex;gap:14px;flex-wrap:wrap}
header nav a{color:var(--dim);text-decoration:none}header nav a:hover{color:var(--accent)}
header form{margin-left:auto}header input{font:inherit;padding:5px 10px;border:1px solid var(--line);
border-radius:8px;background:var(--soft);color:var(--text);width:220px}
.wrap{display:grid;grid-template-columns:320px minmax(0,1fr)}
aside{position:sticky;top:53px;height:calc(100vh - 53px);overflow:auto;padding:12px 8px 40px;
border-right:1px solid var(--line);background:var(--soft);font-size:13.5px}
aside ul{list-style:none;margin:0;padding-left:12px}aside>ul{padding-left:0}
aside a{display:flex;gap:6px;align-items:baseline;padding:2px 6px;border-radius:6px;color:var(--text);text-decoration:none}
aside a:hover{background:var(--muted)}aside a[aria-current]{background:var(--accent-soft);color:var(--accent)}
aside a span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
aside small{color:var(--dim);font-family:var(--mono);font-size:11px}aside summary{list-style:none;cursor:pointer}
aside summary::-webkit-details-marker{display:none}aside summary>a::before{content:"▸";color:var(--dim);width:8px}
aside details[open]>summary>a::before{content:"▾"}aside li>a{padding-left:20px}
.mark{flex:none;width:8px;height:8px;border-radius:50%;border:1.5px solid var(--dim);align-self:center}
.mark.done{background:var(--accent);border-color:var(--accent)}.mark.open,.mark.closed{background:var(--warn);border-color:var(--warn)}
.mark.draft{border-style:dashed}.mark.dropped{background:var(--accent);border-color:var(--accent)}
aside a.dropped b,aside a.dropped span,.badge.dropped{text-decoration:line-through}
aside .show{margin:0 6px 8px;font-size:12px;color:var(--dim)}aside .show label{margin-left:8px}
aside:has(#show-dropped:not(:checked)) li:is(:has(>a.dropped),:has(>details>summary>a.dropped)):not(:has([aria-current])),
aside:has(#show-done:not(:checked)) li:is(:has(>a>.mark.done),:has(>details>summary>a>.mark.done)):not(:has([aria-current])):not(:has(.mark:not(.done):not(.dropped))){display:none}
.upkeep{font-size:13px;margin:8px 0 4px;padding:6px 12px;border-left:3px solid var(--line);color:var(--dim)}
.pick{display:flex;gap:6px 14px;flex-wrap:wrap;align-items:center;font-size:13px;margin:8px 0 4px;padding:8px 12px;
border:1px solid var(--line);border-radius:8px;background:var(--soft)}.pick b{font-weight:600}
.pick button{font:inherit;padding:2px 10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--text)}.badge.dropped{background:var(--accent-soft);color:var(--accent)}
main details{margin:8px 0}main summary{cursor:pointer}main summary small{color:var(--dim);margin-left:6px}
main{padding:24px 40px 80px;max-width:1200px}.path{font-family:var(--mono);font-size:12px;color:var(--dim)}
.crumbs{font-size:13px;color:var(--dim)}.crumbs a{color:var(--dim)}.badges{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}
.badge{font-size:12px;padding:2px 8px;border-radius:999px;background:var(--muted);color:var(--text);text-decoration:none}
.badge.type{text-transform:uppercase;letter-spacing:.04em;font-weight:600}.badge.done{background:var(--accent-soft);color:var(--accent)}
.badge.open,.badge.closed{background:var(--warn-soft);color:var(--warn)}dl{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;font-size:13px;margin:6px 0}
dt{color:var(--dim)}dd{margin:0}h1,h2,h3{line-height:1.25}h1{font-size:28px;margin:12px 0 8px}h2{margin-top:32px;
padding-bottom:4px;border-bottom:1px solid var(--line)}code{font-family:var(--mono);font-size:.9em;background:var(--code);
padding:1px 4px;border-radius:4px}pre{background:var(--code);padding:12px 14px;border-radius:8px;overflow:auto}
pre code{padding:0;background:none}.dadd{color:var(--accent)}.ddel{color:var(--warn)}.dhunk{color:var(--note)}
.dhead{color:var(--dim)}p.warn{background:var(--warn-soft);color:var(--warn);padding:8px 12px;border-radius:8px}.gk{color:var(--accent);font-weight:600}.gs{color:var(--note)}.gc{color:var(--dim)}.gp{color:var(--dim)}.table{overflow:auto;margin:12px 0}table{border-collapse:collapse;width:100%}
th,td{border:1px solid var(--line);padding:5px 10px;text-align:left;vertical-align:top}th{background:var(--soft)}td:first-child{white-space:nowrap}
blockquote{margin:12px 0;padding:4px 14px;border-left:3px solid var(--note);background:var(--note-soft)}
li.task{list-style:none}li.task input{margin-left:-20px}mark{background:var(--warn-soft);color:inherit}
.hits li{margin:10px 0}.hits small{display:block;color:var(--dim)}
.bar{margin:10px 0 14px;max-width:640px}.bar figcaption{font-size:13px;font-weight:600}
.bar .track{position:relative;display:flex;height:10px;border-radius:999px;background:var(--muted);overflow:visible}
.bar .track i:first-child{border-radius:999px 0 0 999px}.bar .track i{height:100%}
.bar .track b{position:absolute;top:-4px;bottom:-4px;width:2px;margin-left:-1px;background:var(--text)}
.bar p{margin:4px 0 0;font-size:12px;color:var(--dim)}.bar p span{padding-left:12px;position:relative}
.bar p span::before{content:"";position:absolute;left:0;top:.35em;width:8px;height:8px;border-radius:2px}
.bar .track .story,.bar p .story::before{background:var(--accent)}.bar .track .task,.bar p .task::before{background:var(--note)}
.bar .track .bug,.bar p .bug::before{background:var(--warn)}
@media (max-width:800px){.wrap{display:block}aside{position:static;height:auto;max-height:40vh;border-right:0;
border-bottom:1px solid var(--line)}main{padding:16px}header input{width:100%}header form{margin-left:0;width:100%}}
"""


def qa_built(project: Project, story: Item) -> dict:
    """{"AC-1": (closed date, slice)} — the last closed slice that built each criterion: a slice of
    the story covering it, or any slice of a bug that `breaks` it, so a fix asks for a new run."""
    out = {}

    def note(ac: str, s: Item):
        when = str(s.fm.get("closed") or "")
        if s.state == "closed" and when and (ac not in out or when > out[ac][0]):
            out[ac] = (when, s)

    for s in story.kids("slice"):
        for ac in s.fm.get("covers") or []:
            note(ac, s)
    for b in project.of_type("bug"):
        for ref in b.fm.get("breaks") or []:
            if isinstance(ref, str) and ref.startswith(story.id + "/") and not gone(b):
                for s in b.kids("slice"):
                    note(ref.split("/", 1)[1], s)
    return out


def qa_rows(project: Project) -> list:
    """One dict per live criterion of a ready story: what built it, what proves it, its scenarios,
    its runs, and the one list of the QA page it belongs on (`ready`, `failing`, `retest`, `needs`;
    `tested` when no scenario checks it but a test does), or `""` when nothing is due."""
    out = []
    stories = sorted((s for s in project.of_type("story") if s.state == "ready" and not gone(s)),
                     key=lambda s: natural_key(s.id))
    for story in stories:
        built, scenarios, runs = qa_built(project, story), project.scenarios.get(story.id, []), project.runs.get(story.id, [])
        for ac, v in story.acs.items():
            if v["dropped"]:
                continue
            mine = [sc for sc in scenarios if ac in sc["acs"]]
            row = {"story": story, "ac": ac, "built": built.get(ac), "tests": project.tests.get(f"{story.id}/{ac}", []),
                   "scenarios": mine, "runs": [r for r in runs if r["ac"] == ac],
                   "decided": project.manual.get(story.id, {}).get(ac), "list": ""}
            decided, when = row["decided"], row["built"][0] if row["built"] else ""
            if decided and decided[3] == "fail":
                row["list"] = "failing"
            elif decided and when > decided[0]:
                row["list"] = "retest"
            elif not mine:
                row["list"] = "tested" if row["tests"] else "needs"
            elif when and not decided and any(sc["ready"] for sc in mine):
                row["list"] = "ready"
            out.append(row)
    return out


def patches_html(project: Project) -> str:
    """The project's own patches to the tool: why each, whether it went upstream, what it changes and
    its diff — and what `check` says of the tool. Read-only: `spry patch` saves and applies them."""
    import html
    esc = html.escape
    patches, problem = read_patches(project), unsaved_edit(project)
    path = tool_path(project)
    version = tool_line(tool_text(path), "VERSION") if os.path.isfile(native(path)) else "?"
    out = ["<h1>Tool patches</h1>",
           f"<p>Tool: <strong>{esc(version_said(version, len(patches)))}</strong>. A patch is this project's own "
           "change to <code>spry/tool/spry.py</code>, kept across updates: <code>spry patch save</code> keeps one, "
           "and <code>/spry:update</code> merges each back onto the new release.</p>"]
    if problem:
        out.append(f'<p class="warn">spry/tool/spry.py: {esc(problem)}</p>')
    if not patches:
        out.append("<p>No local patches: the tool is as spry shipped it.</p>")
    for p in patches:
        flags = [f for f, on in (("changes a check", changes_a_check(p)), ("not contributed yet", upstream_open(p))) if on]
        lines = []
        for line in p.body:
            kind = ("dhead" if line.startswith(("--- ", "+++ ")) else "dhunk" if line.startswith("@@")
                    else "dadd" if line.startswith("+") else "ddel" if line.startswith("-") else "")
            lines.append(f'<span class="{kind}">{esc(line)}</span>' if kind else esc(line))
        changed = len(patch_changes(p.body))
        out.append(f'<h2 id="{esc(p.name)}">{p.number:02d} · {esc(p.name)}'
                   + "".join(f' <span class="badge open">{esc(f)}</span>' for f in flags) + "</h2>"
                   f"<dl><dt>Why</dt><dd>{esc(p.header.get('Why', 'no reason given'))}</dd>"
                   f"<dt>Upstream</dt><dd>{esc(p.header.get('Upstream', 'not yet'))}</dd>"
                   f"<dt>Changes</dt><dd>{esc(p.header.get('Modules', '?'))}</dd>"
                   f"<dt>File</dt><dd><code>{esc(project.rel(p.path))}</code></dd></dl>"
                   f"<details><summary>The diff<small>{changed} line{'s' if changed != 1 else ''} changed</small></summary>"
                   f'<pre><code>{chr(10).join(lines).rstrip()}</code></pre></details>')
    return "".join(out)


def qa_html(project: Project) -> str:
    """The QA page: what to test next, what failed, what to run again, what needs scenarios, what
    waits, then every ready story criterion by criterion — read from the stories, their slices and
    `checks.md`. Read-only: a run is logged in `checks.md` (`spry/process/qa.md`)."""
    import html
    esc = html.escape
    rows = qa_rows(project)
    href = lambda item: serve_href(project, item.doc)  # noqa: E731

    def checks(story: Item, text: str, anchor: str = "") -> str:
        path = os.path.join(story.folder, "checks.md")
        if not os.path.isfile(native(path)):
            return esc(text)
        return f'<a href="{serve_href(project, path)}{"#" + esc(anchor) if anchor else ""}">{esc(text)}</a>'

    def scenario(sc: dict, fallback: str = "", story: Item | None = None) -> str:
        """A scenario as a link into the checks.md that holds it — another story's, when it covers `story`'s."""
        label = " · ".join(x for x in (sc["id"], sc["name"]) if x) or fallback
        return checks(sc["home"], label, heading_slug(sc["title"])) + (
            f' <small>in {esc(sc["home"].id)}</small>' if story and sc["home"] is not story else "")

    def ids(text: str) -> str:
        """Plan IDs in a note as links — the bug a `fail` names."""
        parts = re.split(r"\b([A-Z]+-\d+)\b", text)
        return "".join(f'<a href="{href(project.items[p])}" title="{esc(project.items[p].title)}">{esc(p)}</a>'
                       if n % 2 and p in project.items else esc(p) for n, p in enumerate(parts))

    def ref(r: dict) -> str:
        story = r["story"]
        return f'<a href="{href(story)}" title="{esc(story.title)}">{esc(story.id)}</a>/{esc(r["ac"])}'

    def built(r: dict) -> str:
        if not r["built"]:
            return "not yet"
        when, s = r["built"]
        return f'<a href="{href(s)}" title="{esc(s.title)}">{esc(s.id)}</a> {esc(when)}'

    def run(d) -> str:
        return f"{esc(d[0])} · <code>{esc(d[1].strip('`'))}</code> · {esc(d[2])}" if d else "—"

    def table(head: list, body: list) -> str:
        if not body:
            return "<p>Nothing.</p>"
        th = "".join(f"<th>{h}</th>" for h in head)
        return (f'<div class="table"><table><thead><tr>{th}</tr></thead><tbody>'
                + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>" for cells in body)
                + "</tbody></table></div>")

    def of(name: str) -> list:
        return [r for r in rows if r["list"] == name]

    def names(r: dict, ready_only: bool = False) -> str:
        return "<br>".join(scenario(sc, r["ac"], r["story"]) for sc in r["scenarios"]
                           if sc["ready"] or not ready_only) or "—"

    ready = sorted(of("ready"), key=lambda r: r["built"][0], reverse=True)
    failing, retest, needs, tested = of("failing"), of("retest"), of("needs"), of("tested")
    waiting = [(story, sc) for story in dict.fromkeys(r["story"] for r in rows)
               for sc in project.scenarios.get(story.id, []) if not sc["ready"] and sc["home"] is story]
    out = ["<h1>QA</h1>",
           "<p>Manual testing, from each ready story's <code>checks.md</code>, its slices and the tests that cite "
           "its criteria. Log a run in the story's <code>checks.md</code>; this page reads it. "
           f"<strong>{len(ready)}</strong> to test · <strong>{len(failing)}</strong> failing · "
           f"<strong>{len(retest)}</strong> to run again · <strong>{len(needs)}</strong> need scenarios, "
           f"<strong>{len(tested)}</strong> more a test proves · "
           f"<strong>{len(waiting)}</strong> waiting.</p>"]
    out += ["<h2>Ready to test</h2><p>Built, with a scenario that is ready, and never checked by hand. Newest first.</p>",
            table(["Criterion", "Story", "Built", "Scenarios", "Test"],
                  [[ref(r), esc(r["story"].title), built(r), names(r, True), "yes" if r["tests"] else "—"] for r in ready])]
    out += ["<h2>Failing</h2><p>The latest run of one of its scenarios failed. The criterion is not proven until it passes.</p>",
            table(["Criterion", "Story", "Failed", "Notes", "Built since"],
                  [[ref(r), esc(r["story"].title), run(r["decided"]),
                    ids(next((x["notes"] for x in r["runs"] if (x["line"], x["path"]) == r["decided"][4:6]), "")),
                    built(r) + " — run it again" if r["built"] and r["built"][0] > r["decided"][0] else "—"]
                   for r in failing])]
    out += ["<h2>Run again</h2><p>Passed by hand, then built again: a slice covering it, or a fix for a bug that "
            "breaks it, closed after the last run.</p>",
            table(["Criterion", "Story", "Last pass", "Built since"],
                  [[ref(r), esc(r["story"].title), run(r["decided"]), built(r)] for r in retest])]
    out += ["<h2>Needs scenarios</h2><p>No scenario in <code>checks.md</code> and no test cites it: nothing checks it. "
            "<code>/spry:test-scenarios</code> writes them.</p>",
            table(["Criterion", "Story", "Built"], [[ref(r), esc(r["story"].title), built(r)] for r in needs])]
    tests = lambda r: "<br>".join(f'<code>{esc(path)}</code>' for path in dict.fromkeys(t[0] for t in r["tests"]))  # noqa: E731
    out += ["<h2>No scenario, a test proves it</h2><p>A test cites it, and no scenario checks it by hand. Write one "
            "when a person should see it work too.</p>",
            f"<details><summary>{len(tested)} criteri{'on' if len(tested) == 1 else 'a'}</summary>"
            + table(["Criterion", "Story", "Built", "Tests"], [[ref(r), esc(r["story"].title), built(r), tests(r)] for r in tested])
            + "</details>" if tested else "<p>Nothing.</p>"]
    out += ["<h2>Waiting</h2><p>Scenarios written but not ready to run, and what each waits for.</p>",
            table(["Story", "Scenario", "Criteria", "Waits for"],
                  [[f'<a href="{href(story)}">{esc(story.label)}</a>', scenario(sc),
                    esc(", ".join(f"{o}/{a}" if o else a for o, a in sc["covers"])), ids(sc["waits"]) or "—"]
                   for story, sc in waiting])]
    out.append("<h2>By story</h2>")
    words = {"ready": "to test", "failing": "failing", "retest": "run again", "needs": "needs scenarios",
             "tested": "no scenario · a test proves it"}
    for story in dict.fromkeys(r["story"] for r in rows):
        mine = [r for r in rows if r["story"] is story]
        due = sum(1 for r in mine if r["list"] not in ("", "tested"))
        body = []
        for r in mine:
            d = r["decided"]
            result = "—" if not d else (f'<span class="badge {"done" if d[3] == "pass" else "open"}">{esc(d[3])}</span>')
            body.append([esc(r["ac"]), built(r), "yes" if r["tests"] else "—", names(r),
                         run(d) + (f" · {len(r['runs'])} run{'s' if len(r['runs']) != 1 else ''}" if r["runs"] else ""),
                         result, esc(words.get(r["list"], ""))])
        open_ = " open" if due else ""
        out.append(f"<details{open_}><summary><b>{esc(story.id)}</b> {esc(story.title)} "
                   f"<small>{due} due · {checks(story, 'checks.md') if os.path.isfile(native(os.path.join(story.folder, 'checks.md'))) else 'no checks.md'}"
                   f"</small></summary>"
                   + table(["AC", "Built", "Test", "Scenarios", "Last run", "Result", "Due"], body) + "</details>")
    if not rows:
        out.append("<p>No ready stories yet.</p>")
    return "".join(out)


def serve_pick(project: Project, hide: set) -> str:
    """The backlog's milestone picker: a box per top-level item, ticked when its rows show. A plain
    GET form, so a view is a link to keep; nothing is written, and `spry backlog` is unchanged."""
    import html
    boxes = "".join(f'<label><input type="checkbox" name="show" value="{html.escape(m.id)}"'
                    f'{"" if m.id in hide else " checked"}> {html.escape(m.label)}</label>' for m in project.top)
    return (f'<form class="pick" method="get"><b>Show</b><input type="hidden" name="pick" value="1">{boxes}'
            f'<button>Apply</button></form>')


def serve_page(project: Project, title: str, main: str, current: Item | None = None) -> bytes:
    import html
    s = project.spry
    nav = [("Home", os.path.join(s, "README.md")), ("Roadmap", os.path.join(project.plan_dir, "README.md")),
           ("Backlog", os.path.join(s, "BACKLOG.md")), ("Coverage", os.path.join(s, "COVERAGE.md")),
           ("Done", os.path.join(s, "DONE.md")), ("Knowledge", os.path.join(s, "knowledge")),
           ("Glossary", os.path.join(project.root, project.config.get("glossary", default("glossary")))),
           ("AGENTS.md", os.path.join(project.root, "AGENTS.md"))]
    links = "".join(f'<a href="{serve_href(project, p)}{"/" if os.path.isdir(native(p)) else ""}">{label}</a>'
                    for label, p in nav if os.path.exists(native(p)))
    if project.of_type("story"):
        links += '<a href="/-/qa">QA</a>'
    if os.path.isfile(native(os.path.join(project.root, ".spry", "view", "pace.md"))):
        links += '<a href="/-/pace">Pace</a>'
    if read_patches(project) or unsaved_edit(project):
        links += '<a href="/-/patches">Patches</a>'
    product = html.escape(project.config.get("product") or "spry")
    page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{html.escape(title)} · {product}</title><style>{SERVE_CSS}</style></head><body>"
            f'<header><a class="brand" href="/">{product}</a><nav>{links}</nav>'
            f'<form action="/-/search"><input name="q" type="search" placeholder="Search the plan and knowledge"></form></header>'
            f'<div class="wrap"><aside>{SERVE_TREE_SHOW}{serve_tree(project, current)}</aside><main>{main}</main></div>'
            f'<script>{SERVE_TREE_JS}</script></body></html>')
    return page.encode("utf-8")


# ---------------------------------------------------------------- when a row was added, and since when at its stage
# Read from this clone's git history, so shown in `serve` alone: CI's shallow checkout has no history,
# and `backlog` and `view` stay as they are (a git walk on every checkout hook would slow them).

ADDED_CACHE, SINCE_CACHE, ADDED_LOCK = {}, {}, threading.Lock()


def local_time(seconds: int) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(seconds))


def backlog_added(project: Project) -> dict:
    """{item ID: when its file was first committed} — from `git log` over the plan folder, the earliest
    add kept for each ID, so a renamed file or folder keeps its date. Kept in `.spry/view/added.json`
    with the commit it was read at; a later read walks only the commits that one lacks — after a rebase
    or a switch of branch too — and the whole history only when that commit is gone. None when the history
    cannot be read: no commit yet, a shallow clone, git failing."""
    with ADDED_LOCK:   # `serve` reads it ahead in the background (`Snapshot`); a page waits for that read
        return added_read(project)


def added_read(project: Project) -> dict | None:
    head = git(project.root, "rev-parse", "HEAD").stdout.strip()
    if not head or git(project.root, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        return None
    if (project.root, head) in ADDED_CACHE:
        return ADDED_CACHE[(project.root, head)]
    path = os.path.join(project.root, ".spry", "view", "added.json")
    try:
        kept = json.loads(read(path))
        found, since = {k: int(v) for k, v in kept["added"].items()}, str(kept["head"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        found, since = {}, ""
    if since != head:
        if not since or git(project.root, "cat-file", "-e", f"{since}^{{commit}}").returncode != 0:
            found, span = {}, [head]
        else:   # what that commit lacks; an ID it dated keeps the earliest date either way
            span = [f"{since}..{head}"]
        done = git(project.root, "-c", "log.showRoot=true", "log", "--diff-filter=A", "--no-renames", "--format=@%at",
                   "--name-only", *span, "--", project.rel(project.plan_dir) or ".")
        if done.returncode != 0:
            return None
        prefixes = "|".join(sorted((re.escape(p) for p in project.type_of_prefix), key=len, reverse=True))
        named = re.compile(rf"^({prefixes})-(\d+)(?:-|\.md$|$)")
        at = 0
        for line in done.stdout.split("\n"):
            if line.startswith("@"):
                at = int(line[1:] or 0)
                continue
            ids = [m.group(1) + "-" + m.group(2) for part in line.split("/") for m in [named.match(part)] if m]
            if ids and at:
                found[ids[-1]] = min(at, found.get(ids[-1], at))
        try:
            os.makedirs(native(os.path.dirname(path)), exist_ok=True)
            write(path, json.dumps({"head": head, "added": found}, sort_keys=True) + "\n")
        except OSError:
            pass
    ADDED_CACHE.clear()
    ADDED_CACHE[(project.root, head)] = found
    return found


def stage_since(project: Project, item: Item, ref: str, stage: str) -> str:
    """When a slice being worked on reached the stage the backlog shows: the first commit of the run of
    revisions on its branch that give that stage — the fork's time when the stage began at or before it.
    "not committed" when this tree is on the branch and its own text gives another stage than its last
    commit. "" when the branch cannot be read."""
    name = ref.split("/", 1)[1] if ref.startswith(REMOTE + "/") else ref
    if not name:
        return ""
    path = "./" + project.rel(item.doc)

    def stage_at(rev):
        done = git(project.root, "show", f"{rev}:{path}")
        if done.returncode != 0:
            return None
        fm, _, _ = parse_front_matter(done.stdout)
        return slice_stage(fm or {}, done.stdout)[0]

    if current_branch(project) == name:
        tip = "HEAD"
        if stage_at(tip) != stage:
            return "not committed"
    else:
        tip = next((c for c in (f"{REMOTE}/{name}", name)
                    if git(project.root, "rev-parse", "-q", "--verify", f"{c}^{{commit}}").returncode == 0), None)
        if tip is None:
            return ""
    sha = git(project.root, "rev-parse", tip).stdout.strip()
    key = (project.root, item.id, sha, stage)
    if key in SINCE_CACHE:
        return SINCE_CACHE[key]
    main = main_branch(project)
    fork = next((f for f in (git(project.root, "merge-base", base, tip).stdout.strip() for base in (f"{REMOTE}/{main}", main)) if f), "")
    span = f"{fork}..{tip}" if fork else tip
    revs = [line.split() for line in git(project.root, "log", "--format=%H %at", span, "--", path).stdout.split("\n") if line.strip()]
    at = None
    for rev, when in revs:   # newest first, back to the first of the run at this stage
        if stage_at(rev) != stage:
            break
        at = int(when)
    else:
        if fork and (not revs or stage_at(fork) == stage):   # it began at or before the fork: the earlier time
            forked = int(git(project.root, "log", "-1", "--format=%at", fork).stdout.strip() or 0)
            at = min(forked, at) if at and forked else at or forked or None
    said = local_time(at) if at else ""
    SINCE_CACHE[key] = said
    return said


def backlog_local(project: Project) -> dict:
    """What `backlog_block` adds in `serve`: each row's *Added*, and *since* on a slice's stage."""
    added = backlog_added(project)
    branches = slice_branches(project)
    return {"added": lambda item: "—" if added is None else local_time(added[item.id]) if item.id in added else "not committed",
            "since": lambda item, stage: stage_since(project, item, branches.get(item.id) or branch_of(item), stage)}


class Snapshot:
    """The plan as last read, for `serve`. A page asked for more than SERVE_STALE seconds after the
    last read is answered from it while a fresh read runs in the background, so pages come at once
    even where reading the plan takes seconds, and a change shows by the next click. The page's own
    document is always read fresh."""

    def __init__(self, root: str):
        self.root, self.lock, self.busy = root, threading.Lock(), False
        self.project = Project(root)
        self.makers, self.at = block_makers(self.project), time.time()
        threading.Thread(target=self.ahead, args=(self.project,), daemon=True).start()

    @staticmethod
    def ahead(project):
        """The backlog's *Added* dates, read before a page asks: the first walk of a long history takes seconds."""
        try:
            backlog_added(project)
        except Exception:  # a page reads them again, and says what went wrong
            pass

    def get(self) -> tuple:
        with self.lock:
            if not self.busy and time.time() - self.at > SERVE_STALE:
                self.busy = True
                threading.Thread(target=self._read, daemon=True).start()
            return self.project, self.makers

    def _read(self):
        try:
            project = Project(self.root)
            makers = block_makers(project)
            with self.lock:
                self.project, self.makers = project, makers
            self.ahead(project)
        except BaseException:  # a config broken mid-edit: keep showing the last good read
            pass
        finally:
            with self.lock:
                self.at, self.busy = time.time(), False


def serve_response(project: Project, path: str, repo: str | None = None, makers: dict | None = None) -> tuple:
    """(status, content type, body, headers) for one GET. Read-only: nothing here writes a document."""
    import html
    import mimetypes
    from urllib.parse import parse_qs, quote, unquote, urlsplit
    url = urlsplit(path)
    redirect = lambda to: (302, "text/plain", b"", {"Location": quote(to)})  # noqa: E731
    if url.path == "/":
        home = os.path.join(project.spry, "README.md")
        return redirect("/" + project.rel(home if os.path.isfile(native(home)) else os.path.join(project.plan_dir, "README.md")))
    if url.path == "/-/search":
        query = (parse_qs(url.query).get("q") or [""])[0]
        hits = find(project, query, limit=30, marks=("\x01", "\x02")) if query.strip() else []
        rows = []
        for rel, _line, heading, snippet in hits:
            anchor = heading_slug(heading.split(" › ", 1)[1]) if " › " in heading else ""
            snippet = html.escape(snippet).replace("\x01", "<mark>").replace("\x02", "</mark>")
            rows.append(f'<li><a href="/{html.escape(quote(rel))}{"#" + html.escape(anchor) if anchor else ""}">{html.escape(heading)}</a>'
                        f'<small>{html.escape(rel)}</small>{snippet}</li>')
        found = f'<ol class="hits">{"".join(rows)}</ol>' if rows else ("<p>Nothing found.</p>" if query.strip() else "")
        return 200, "text/html; charset=utf-8", serve_page(project, f"Search {query}", f"<h1>Search: {html.escape(query)}</h1>{found}"), {}
    if url.path == "/-/pace":
        page = os.path.join(project.root, ".spry", "view", "pace.md")
        text = read(page) if os.path.isfile(native(page)) else "# Pace\n\nNo page yet: run `spry pace` to write it.\n"
        return 200, "text/html; charset=utf-8", serve_page(project, "Pace", md_html(text)), {}
    if url.path == "/-/qa":
        return 200, "text/html; charset=utf-8", serve_page(project, "QA", qa_html(project)), {}
    if url.path == "/-/patches":
        return 200, "text/html; charset=utf-8", serve_page(project, "Patches", patches_html(project)), {}
    if url.path.startswith("/-/item/"):
        ident = url.path[len("/-/item/"):]
        item, ts = project.items.get(ident), TS_ID.fullmatch(ident.upper())
        if item:
            return redirect("/" + project.rel(item.doc))
        story = project.items.get(f"{project.ids['story']}-{ts.group(1)}") if ts else None
        found = [sc for sc in project.scenarios.get(story.id, []) if sc["id"] == ts.group(0) and sc["home"] is story] if story else []
        if found:
            return 302, "text/plain", b"", {"Location": quote("/" + project.rel(os.path.join(story.folder, "checks.md")))
                                            + "#" + quote(heading_slug(found[0]["title"]))}
        return 404, "text/plain", b"no such item", {}
    rel = unquote(url.path).lstrip("/")
    parts = [p for p in rel.split("/") if p]
    doc = os.path.join(project.root, *parts)
    target = os.path.realpath(native(doc))
    real_root = os.path.realpath(native(project.root))
    inside = target == real_root or target.startswith(real_root + os.sep)
    real_parts = os.path.relpath(target, real_root).split(os.sep) if inside else []
    hidden = any(p.startswith(".") or p in SKIP_DIRS for p in parts + [p for p in real_parts if p != "."])
    if not inside or hidden or not os.path.exists(native(target)):  # a link to `.git` or `.env` is hidden too
        return 404, "text/html; charset=utf-8", serve_page(project, "Not found", f"<h1>Not found</h1><p><code>{html.escape(rel)}</code></p>"), {}
    if os.path.isdir(native(target)):
        for name in ("README.md", "INDEX.md"):
            if os.path.isfile(native(os.path.join(target, name))):
                return redirect("/" + "/".join(parts + [name]))
        if not url.path.endswith("/"):
            return redirect("/" + "/".join(parts) + "/")
        names = [n for n in sorted(os.listdir(native(target)), key=natural_key) if not n.startswith(".") and n not in SKIP_DIRS]
        items = "".join(f'<li><a href="./{html.escape(quote(n))}{"/" if os.path.isdir(native(os.path.join(target, n))) else ""}">'
                        f'{html.escape(n)}</a></li>' for n in names)
        return 200, "text/html; charset=utf-8", serve_page(project, rel or "/", f'<p class="path">{html.escape(rel)}</p><ul>{items}</ul>'), {}
    with open(native(target), "rb") as handle:
        data = handle.read()
    kind = mimetypes.guess_type(target)[0] or ""
    if kind in SERVE_RAW:  # an image a document shows; never a page that could run script
        return 200, kind, data, {"Content-Security-Policy": "sandbox; script-src 'none'"}
    try:
        text = data.decode("utf-8").replace("\r\n", "\n")  # a Windows checkout's CRLF, as `read` gives it
    except UnicodeDecodeError:
        return 200, "application/octet-stream", data, {"Content-Security-Policy": "sandbox; script-src 'none'"}
    head = f'<p class="path">{html.escape(project.rel(doc))}</p>'
    if not target.endswith(".md"):
        return 200, "text/html; charset=utf-8", serve_page(project, os.path.basename(target),
                                                           f"{head}<pre><code>{html.escape(text)}</code></pre>"), {}
    query = parse_qs(url.query)
    hide = ({m.id for m in project.top} - set(query.get("show", []))) if "pick" in query else set()
    same = lambda p: os.path.normcase(os.path.normpath(p))  # noqa: E731 — Windows: `/` and `\` name one file
    makers = {same(k): v for k, v in (block_makers(project) if makers is None else makers).items()}
    for name, make, _required in makers.get(same(doc), []):
        page = name == "backlog" and same(doc) == same(os.path.join(project.spry, "BACKLOG.md"))
        if page or (name == "backlog" and hide):   # the backlog page: this clone's dates, rendered only
            make = lambda: backlog_block(project, doc, hide=hide, local=backlog_local(project) if page else None)  # noqa: E731
        made = make()
        if page:
            made = backlog_times(project, made)   # this clone's hint, rendered only: never in the file
        text = replace_block(text, name, made) or text
    item = next((i for i in project.items.values() if same(i.doc) == same(doc)), None)
    fm, start, _ = parse_front_matter(text)
    body = "\n".join(text.split("\n")[start:]) if fm is not None else text
    meta = serve_meta(project, item, repo) if item else ""
    if item is not None and item.type in ("slice", "story", "task", "bug") and not project.done(item) and not gone(item) \
            and pace_estimator(project)["fit"] is not None:
        got = pace_estimate(project, item)
        kind = (pace_estimator(project)["kinds"].get(item.type) if item.type != "slice" and got is None else None)
        said = estimate_text(got) if got else f"a {item.type} typically {rough_time(kind[0])}–{rough_time(kind[2])}" if kind else ""
        if said:
            meta += f'<p class="upkeep">Time: {html.escape(said)} — a hint from this clone\'s pace history, never a target</p>'
    if doc in (os.path.join(project.spry, "BACKLOG.md"), os.path.join(project.spry, "README.md")):
        meta += f'<p class="upkeep">{html.escape(upkeep_line(project))}</p>'  # this checkout's: never in the file
    if doc == os.path.join(project.spry, "BACKLOG.md") and len(project.top) > 1:
        meta += serve_pick(project, hide)
    if doc == os.path.join(project.spry, "README.md"):  # the home page: a bar for each top-level item
        meta += "".join(serve_bar(project, m, True)
                        for m in project.top)
    title = item.label if item else (fm or {}).get("title") or os.path.basename(target)
    return 200, "text/html; charset=utf-8", serve_page(project, title, head + meta + md_html(body), item), {}


def serve(root: str, port: int | None = None, open_browser: bool = True, say=print) -> None:
    """Browse the plan and knowledge at http://127.0.0.1:<port>/ until Ctrl-C. Local only."""
    import http.server
    import webbrowser
    say("spry: reading the plan …")
    snapshot, repo = Snapshot(root), github_url(root)
    lock = threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            if host not in ("127.0.0.1", "localhost"):
                self.send_error(403, "spry serve answers only on 127.0.0.1 and localhost")
                return
            try:
                with lock:  # one page at a time: `find` writes the search index
                    project, makers = snapshot.get()
                    code, ctype, body, headers = serve_response(project, self.path, repo, makers)
            except Exception as e:  # a broken document shows as an error page, not a dead server
                code, ctype, headers = 500, "text/plain; charset=utf-8", {}
                body = f"spry serve: {type(e).__name__}: {e}".encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = None
    for candidate in [port] if port else range(SERVE_PORT, SERVE_PORT + 10):
        try:
            server = http.server.ThreadingHTTPServer(("127.0.0.1", candidate), Handler)
            break
        except OSError as e:
            if port:
                raise SystemExit(f"cannot listen on port {candidate}: {e}")
    if server is None:
        raise SystemExit(f"ports {SERVE_PORT}–{SERVE_PORT + 9} are all taken — pass --port")
    server.daemon_threads = True

    def warm():
        with lock:
            find(snapshot.project, "spry")  # builds the search index once, so the first search is quick
    threading.Thread(target=warm, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_address[1]}/"
    say(f"spry: serving {address} — read-only, this machine only. Ctrl-C stops it.")
    sys.stdout.flush()
    if open_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


# ---------------------------------------------------------------- commands

def args_view(p):
    p.add_argument("--since", help="only when the plan or a test changed since this commit (for git hooks)")


def cmd_view(project, args) -> int:
    written = view(project, args.since)
    if written:
        print(("spry: refreshed " if args.since else "wrote: ") + ", ".join(written))
    return 0


command("view", "write the backlog, coverage and done pages for this working tree to .spry/view/", args_view, cmd_view)


def args_serve(p):
    p.add_argument("--port", type=int, help=f"default: the first free one from {SERVE_PORT}")
    p.add_argument("--no-open", action="store_true", help="do not open a browser")


def cmd_serve(project, args) -> int:
    serve(project.root, args.port, not args.no_open)
    return 0


command("serve", "browse the plan and knowledge in a browser, read-only, on this machine", args_serve, cmd_serve)


def args_hooks(p):
    p.add_argument("--remove", action="store_true", help="remove the hooks spry wrote")


def cmd_hooks(project, args) -> int:
    print("\n".join(hooks(project, args.remove)) or "no spry hooks here")
    return 0


command("hooks", "git hooks that refresh .spry/view/ after a checkout or a pull", args_hooks, cmd_hooks)
# module: merge.py
# ---------------------------------------------------------------- merge-check / merge-message

def falsify_table(item: Item) -> list:
    """Cells of each result row in the slice's Falsify table, row keys left out."""
    return falsify_table_of(item.text)


def falsify_table_of(text: str) -> list:
    lines = section_lines(text, "Falsify") or []
    rows = [[ROW_KEY.sub("", c) for c in cells] for _i, cells in table_rows(lines)]
    return [r for r in rows if r and r[0].lower() != "control"]


LOST_TEST = re.compile(r"caught at \S+: this branch lost")


def falsify_outcomes(text: str) -> dict | None:
    """What a slice's Falsify table returned (CH-122): survivors a test now notices, survivors accepted with
    a reason, tests the branch lost (`caught at <ref>`), and the rest. None when it has no table."""
    rows = [r for r in falsify_table_of(text) if len(r) >= 4]
    if not rows:
        return None
    results = [r[-1].strip() for r in rows]
    # Only the tool's own row: a reason written by hand may say "caught at" of something else.
    lost = [r for r in results if r.startswith("survived") and LOST_TEST.search(r)]
    out = {"controls": len(results), "caught": sum(1 for r in results if r.startswith("caught")),
           "turned": sum(1 for r in results if r.startswith("caught") and TURNED in r),
           "lost": len(lost),
           "skipped": sum(1 for r in results if r.startswith("skipped")),
           "unreliable": sum(1 for r in results if r.startswith("unreliable"))}
    survived = [r for r in results if r.startswith("survived") and r not in lost and not NOTHING_LOST_ROW.search(r)]
    out["accepted"] = sum(1 for r in survived if re.match(r"survived\s*(?:—|–|--|-)\s*\S", r) and not PENDING_ROW.match(r))
    out["open"] = len(survived) - out["accepted"]
    return out


def falsify_outcomes_said(f: dict) -> str:
    return (f"{f['turned']} survivor{'s' if f['turned'] != 1 else ''} now caught by a test, {f['accepted']} accepted"
            + (f", {f['open']} with no reason yet" if f["open"] else "") + (f", {f['lost']} lost a test" if f["lost"] else "")
            + f" — of {f['controls']} controls")


def falsify_keys(item: Item) -> set:
    return {m.group(1) for _i, line in section_lines(item.text, "Falsify") or [] for m in ROW_KEY.finditer(line)}


def falsify_pending_keys(item: Item) -> set:
    """The keys of rows a cut run left pending: the next piece runs them again."""
    out = set()
    for _i, line in section_lines(item.text, "Falsify") or []:
        cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
        if len(cells) >= 4 and PENDING_ROW.match(cells[-1].strip()):
            out |= {m.group(1) for m in ROW_KEY.finditer(line)}
    return out


def merge_check(project: Project, slice_id: str, base: str | None = None) -> list:
    """[(status, line)] — status `ok`, `warn` (merge may go ahead, someone must act) or `block`."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    out = []
    out.append(("ok", "state is closed") if item.state == "closed"
               else ("block", f"state is `{item.state}` — run /spry:slice-close first"))
    out.append(("ok", f"closed {closed_on(item)}") if closed_on(item)
               else ("block", "no `closed:` date — set it to the day the slice closed (YYYY-MM-DD)"))
    out.append(("ok", f"built by {owner_of(item)}") if owner_of(item)
               else ("block", f"no `owner:` — who built it: `link {item.id} --owner`"))
    out.append(("ok", f"PR #{item.fm['pr']}") if str(item.fm.get("pr", "")).isdigit()
               else ("block", "no `pr:` number in the slice"))
    out += design_review_lines(project, item, base)
    if close_review(item.text):
        out.append(("ok", f"review: {close_review_said(close_review(item.text))}"))
    rows = falsify_table(item)
    if not rows and base and not added_or_none(project, base) and loosened_tests(project, base):
        out.append(("block", f"falsify: the branch adds no source lines but may loosen tests — prove they notice what "
                             f"they did: `falsify suggest {item.id} --whole`, then `falsify run … --before {base} "
                             f"--record {item.id}`"))
    elif not rows and base and not added_or_none(project, base):
        out.append(("ok", "falsify: the branch adds no source lines — nothing to falsify"))
    elif not rows:
        out.append(("block", "no falsify results — run `falsify run … --record` at close"))
    for cells in rows:
        result = cells[-1].strip()
        control = cells[0].replace("\\|", "|")
        reason = re.sub(r"^\w+\s*(—|--|-|:)?\s*", "", result)
        if result.lower().startswith("survived — no test names"):
            out.append(("block", f"falsify: `{control}` was not run — {reason}: write a test that does and re-run, "
                                 "or remove `files` from the control to run every test citing its `expect`"))
        elif PENDING_ROW.match(result):
            out.append(("block", f"falsify: `{control}` is not finished — {reason}"))
        elif result.startswith("survived") and NOTHING_LOST_ROW.search(result):
            out.append(("ok", f"falsify: `{control}` — {reason}"))
        elif re.match(r"survived\s*(—|--|-|:)\s*caught at\b", result.lower()):
            out.append(("block", f"falsify: `{control}` survived — {reason}; put back what noticed it"))
        elif result.lower() == "survived":
            out.append(("block", f"falsify: `{control}` survived — add a test and re-run, or write the reason after `survived`"))
        elif result.lower().startswith("survived"):
            out.append(("warn", f"falsify: `{control}` survived, because \"{reason}\" — a person accepts this at the merge, or it gets a test"))
        elif result.lower().startswith("skipped"):
            out.append(("warn", f"falsify: `{control}` was not run, because \"{reason}\" — a person accepts this at the merge, or it is run"))
        elif result.lower().startswith("unreliable"):
            out.append(("warn", f"falsify: `{control}` unreliable — its tests never ran green; say why or re-run"))
    if base:
        out += required_controls(project, item, rows, base)
        out += criteria_and_code(project, item, base)
        out += loosened_lines(project, base)
        if slice_steps(item.text):
            out += step_merge_lines(project, item, base)
    else:
        out.append(("warn", "no --base: the controls the diff requires and any criteria it changes were not checked"))
    story = item.parent if item.parent and item.parent.type == "story" else None
    for ac in (item.fm.get("covers") or []) if story else []:
        ref = f"{story.id}/{ac}"
        tests = len(project.tests.get(ref, []))
        manual = project.manual.get(story.id, {}).get(ac)
        said = [f"{tests} test{'s' if tests != 1 else ''}"] if tests else []
        if manual:
            said.append(f"manual {manual[3]} {manual[0]}")
        if project.proof(story, ac)[0]:
            out.append(("ok", f"{ref} proven — {', '.join(said)}"))
        elif manual and manual[3] == "fail":
            out.append(("warn", f"{ref} — the latest manual check failed ({manual[0]}, {manual[2]}); is there a bug for it?"))
        else:
            out.append(("warn", f"{ref} — no test cites it; QA must check it by hand after the merge"))
    if base:
        changed_criteria(project, base)
        id_collisions(project, base)
    errors = [p for p in check(project) if p.level == "error"]
    out.append(("ok", "spry check clean") if not errors
               else ("block", f"spry check: {len(errors)} error{'s' if len(errors) != 1 else ''} — first: {errors[0]}"))
    for p in project.problems:
        if p.level == "warning" and "changed since" in p.message:
            out.append(("warn", p.message))
    return out


DESIGN_REVIEW = re.compile(r"(\d+)\s+Blockers?\s*,\s*(\d+)\s+Shoulds?\s*(?:—|–|--|-)\s*(\d+)\s+asked", re.I)


def design_review(text: str) -> dict | None:
    """What a slice's `### Design review` says: the findings that stood, and how many went to the person.
    None when the section or its count line is missing."""
    lines = [line for _i, line in section_lines(text, "Design review") or []]
    for line in lines:
        m = DESIGN_REVIEW.search(line)
        if m:
            found = {"blockers": int(m.group(1)), "shoulds": int(m.group(2)), "asked": int(m.group(3))}
            # Each Blocker's line: `- Blocker: <it> → <what the plan does now>`, or `→ unchanged: <why>`.
            answered = [l.split("→")[-1] for l in lines if re.match(r"^[-*]\s+Blocker\b", l, re.I) and "→" in l]
            if answered:
                found["changed"] = sum(1 for a in answered if not re.match(r"\s*unchanged\b", a, re.I))
            return found
    return None


CLOSE_REVIEW = re.compile(r"(\d+)\s+Blockers?\s*,\s*(\d+)\s+Shoulds?\s*(?:,\s*(\d+)\s+Nits?)?\s*(?:—|–|--|-)\s*(\d+)\s+fixed", re.I)


def close_review(text: str) -> dict | None:
    """What a slice's `### Review` says: the findings that stood at the close, and how many were fixed.
    One count line per review, summed. None when the section or a count line is missing."""
    found = [m for m in (CLOSE_REVIEW.search(line) for _i, line in section_lines(text, "Review") or []) if m]
    if not found:
        return None
    return {"reviews": len(found), "blockers": sum(int(m.group(1)) for m in found),
            "shoulds": sum(int(m.group(2)) for m in found), "nits": sum(int(m.group(3) or 0) for m in found),
            "fixed": sum(int(m.group(4)) for m in found)}


def review_rejected(found: dict) -> int:
    """Findings that stood at the close and were not fixed: the person turned them down."""
    return max(0, found["blockers"] + found["shoulds"] + found["nits"] - found["fixed"])


def close_review_said(found: dict) -> str:
    return (f"{found['blockers']} Blocker, {found['shoulds']} Should, {found['nits']} Nit — {found['fixed']} fixed, "
            f"{review_rejected(found)} rejected"
            + (f", over {found['reviews']} reviews" if found["reviews"] > 1 else ""))


def choices_taken(text: str) -> int | None:
    """How many choices a slice lists under `### Choices taken` — a section a project's own process
    may ask for; spry's does not. None when the slice has no such section."""
    found = section_lines(text, "Choices taken")
    return None if found is None else sum(1 for _i, line in found if re.match(r"^[-*] ", line))


def design_review_said(found: dict) -> str:
    return (f"{found['blockers']} Blocker, {found['shoulds']} Should — {found['asked']} asked"
            + (f"; {found['changed']} Blocker{'s' if found['changed'] != 1 else ''} changed the plan" if "changed" in found else ""))


def design_review_lines(project: Project, item: Item, base: str | None = None) -> list:
    """With `slices.design_review` on, a work order nobody read before the code is a warning, and so is
    a Blocker that was not asked. Never a block: the review is a reading, and the merge is the person's.
    A light slice (level 0) is not read before the code; one that outgrew light with no design review
    is a warning whatever the config says."""
    found = design_review(item.text)
    state = light(project, item, base, step_head(project, item, None) if base else None)
    if state is not None and found is None:
        fits, why = state
        return [("ok", f"design review: not asked — light (level 0): {why}") if fits else
                ("warn", f"design review: none — planned light (level 0), and it is not: {why}. Nobody read its "
                         "design before the code; the review at close is in full and reads the design too")]
    if not (project.config.get("slices") or {}).get("design_review"):
        return []
    if found is None:
        return [("warn", "design review: none recorded — `slices.design_review` is on and the work order has no "
                         "`### Design review` with `<n> Blocker, <n> Should — <n> asked` (slicing.md *Open* step 4); "
                         "the plan was built unread")]
    if found["asked"] < found["blockers"]:
        return [("warn", f"design review: {design_review_said(found)} — every Blocker is an ask before any code; "
                         f"{found['blockers'] - found['asked']} went unasked")]
    return [("ok", f"design review: {design_review_said(found)}")]


def added_or_none(project: Project, base: str) -> bool:
    """Did the branch add any source line? True when unsure, so an unreadable base never waives falsify."""
    try:
        return any(line.strip() for _path, line in added_source(project, base))
    except PlanError:
        return True


def required_controls(project: Project, item: Item, rows: list, base: str) -> list:
    """Every control `falsify suggest` finds in the diff must have a row: the agent adds, never drops.
    It follows `suggest`, so a line that only builds a value, or that the branch only moved, needs none."""
    try:
        wanted = falsify_suggest(project, item.id, base, fallback=False)
    except PlanError as e:
        return [("block", f"falsify: cannot list the controls the diff requires — {e}")]
    have = {" ".join(cells[0].replace("\\|", "|").split()) for cells in rows}
    keys = falsify_keys(item)
    missing = [e for e in wanted if control_key(e["file"], e["find"]) not in keys
               and " ".join(e["control"].split()) not in have]
    if not missing:
        return [("ok", f"falsify: all {len(wanted)} control{'s' if len(wanted) != 1 else ''} the diff adds were run")] if wanted else []
    return [("block", f"falsify: `{e['control']}` ({e['file']}) was not run — run it, or record it as "
                      f"`skipped — <reason>` for a person to accept") for e in missing]


def criteria_and_code(project: Project, item: Item, base: str) -> list:
    """Criteria changed in a branch that also changes code need the story owner's approval in the slice."""
    edits = criteria_edits(project, base)
    if not edits or not code_changed(project, base):
        return []
    approved = str(item.fm.get("criteria_approved_by") or "").strip()
    owners = {owner_of(story) for story, *_ in edits} - {""}
    said = "; ".join(f"{story.id}/{ac}: \"{old}\" → " + (f"\"{new}\"" if new is not None else "removed")
                     for story, ac, old, new in edits)
    if approved and (not owners or approved in owners):
        return [("ok", f"criteria changed with the code, approved by {approved}: {said}")]
    who = " or ".join(sorted(owners)) or "the story's owner"
    return [("block", f"criteria changed in the same branch as the code — {said}. Only {who} approves this: "
                      f"after reading it, they add `criteria_approved_by: <name>` to {item.id}")]


def merge_message(project: Project, slice_id: str, ci_local: str | None = None) -> str:
    """Subject, blank line, body: the slice summary, then the trailers. For `gh pr merge --squash`.
    `ci_local`: why CI never ran — the trailer says the gate stood in for it, at which commit. Under
    `ci.mode` light or off the gate is the proof, and the trailer says so without a reason."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    pr = f" (#{item.fm['pr']})" if str(item.fm.get("pr", "")).isdigit() else ""
    summary = [line.rstrip() for _i, line in (section_lines(item.text, "Summary") or [])
               if line.strip() and not line.strip().startswith("<!--")]
    trailers = [f"Slice: {item.id}"]
    if item.parent:
        trailers.append(f"Parent: {item.parent.id}")
    if item.parent and item.parent.type == "story" and item.fm.get("covers"):
        trailers.append("Covers: " + ", ".join(f"{item.parent.id}/{ac}" for ac in item.fm["covers"]))
    mode = ci_mode(project)
    if ci_local or mode != "full":
        head = git(project.root, "rev-parse", "--short", "HEAD").stdout.strip() or "?"
        trailers.append(f"CI: did not run ({' '.join(ci_local.split())}); gate green locally at {head}" if ci_local
                        else f"CI: ci.mode {mode}; gate green locally at {head}")
    steps = [f"{s['n']}. {s['title']}" for s in slice_steps(item.text) if s["n"]]
    steps = ["Steps:"] + steps if len(steps) > 1 else []
    return (f"{item.id} {item.title}{pr}\n\n" + ("\n".join(summary) + "\n\n" if summary else "") +
            ("\n".join(steps) + "\n\n" if steps else "") + "\n".join(trailers) + "\n")


# ---------------------------------------------------------------- merge-ready / merge-finish (merging.md → Merge)

RUN_IN_LINK = re.compile(r"/actions/runs/(\d+)")


def gh_json(project: Project, *args: str):
    """`gh … --json` parsed — None when gh cannot answer."""
    done = gh_run(project, *args)
    try:
        return json.loads(done.stdout) if done.stdout.strip() else None
    except ValueError:
        return None


def merge_slice_pr(project: Project, given: str | None) -> tuple:
    """(the slice, its PR number) from a PR number, `#n`, a slice ID, or — with none — the current branch."""
    slices = project.of_type("slice")
    given = (given or "").strip().lstrip("#")
    if given.isdigit():
        found = [s for s in slices if str(s.fm.get("pr", "")).lstrip("#") == given]
        if not found:
            raise SystemExit(f"no slice names PR #{given} in `pr:` — not a slice's pull request; merge it by "
                             "merging.md alone, or `link <slice> --pr` first")
    elif given:
        found = [s for s in slices if s.id == given]
        if not found:
            raise SystemExit(f"no slice {given}")
    else:
        here = current_branch(project)
        found = [s for s in slices if here and here in (branch_of(s), slice_branch(s))]
        if not found:
            raise SystemExit(f"the branch `{here or 'HEAD'}` is no slice's — name the PR or the slice")
    if len(found) != 1:
        raise SystemExit("more than one slice matches: " + ", ".join(s.id for s in found) + " — name one")
    item = found[0]
    pr = str(item.fm.get("pr", "")).lstrip("#")
    if not pr.isdigit():
        raise SystemExit(f"{item.id} has no `pr:` — `link {item.id} --pr <n>`")
    return item, pr


def has_ci(project: Project) -> bool:
    top = tree_top(project.root) or project.root
    flows = os.path.join(top, ".github", "workflows")
    return os.path.isdir(native(flows)) and any(n.endswith((".yml", ".yaml")) for n in os.listdir(native(flows)))


def ci_state(project: Project, pr: str) -> tuple:
    """(`green` | `red` | `pending` | `not-run` | `unknown`, what it rests on) for the PR's checks. A check
    whose run started no step never ran — a billing lock, minutes used up, an outage — and is not red."""
    done = gh_run(project, "pr", "checks", pr, "--json", "name,bucket,link")
    try:
        checks = json.loads(done.stdout) if done.stdout.strip() else []
    except ValueError:
        checks = None
    if checks is None or (done.returncode != 0 and not checks and "no checks" not in (done.stderr or "")):
        return "unknown", f"gh could not read the checks: {last_line(done)}"
    if not checks:
        return "not-run", ("the PR has no checks though the repository has CI" if has_ci(project)
                           else "the repository has no CI")
    pending = [c["name"] for c in checks if c.get("bucket") == "pending"]
    failed = [c for c in checks if c.get("bucket") in ("fail", "cancel")]
    if failed:
        ran = []
        for run in sorted({m.group(1) for c in failed for m in [RUN_IN_LINK.search(c.get("link") or "")] if m}):
            jobs = (gh_json(project, "run", "view", run, "--json", "jobs") or {}).get("jobs")
            if not isinstance(jobs, list) or any(j.get("steps") for j in jobs):
                ran.append(run)
        unlinked = [c for c in failed if not RUN_IN_LINK.search(c.get("link") or "")]
        if ran or unlinked:
            return "red", "red: " + ", ".join(c["name"] for c in failed)
        if not pending:
            return "not-run", "CI could not start — " + ", ".join(c["name"] for c in failed) + " ran no step"
    if pending:
        return "pending", "pending: " + ", ".join(pending)
    return "green", f"{len(checks)} check{'s' if len(checks) != 1 else ''} green"


def base_check_errors(root: str, base: str) -> list:
    """`check --base`'s errors, on a fresh read of the plan."""
    project = Project(root)
    changed_criteria(project, base)
    changed_blocks(project, base)
    id_collisions(project, base)
    step_warnings(project, base)
    return [str(p) for p in check(project) if p.level == "error"]


MERGE_WAIT_POLL = 20   # seconds between two looks at a PR's pending checks, under `merge-ready --wait`


def ci_wait(project: Project, pr: str, minutes: float, say=print) -> tuple:
    """`ci_state`, after waiting up to `minutes` for pending checks to finish — on this machine, so the
    wait costs the agent one call, not a call a look."""
    start = time.monotonic()
    state, said = ci_state(project, pr)
    if state != "pending":
        return state, said
    say(f"… checks {said} — waiting up to {minutes:g} min")
    while state == "pending" and time.monotonic() - start < minutes * 60:
        time.sleep(MERGE_WAIT_POLL)
        state, said = ci_state(project, pr)
    say(f"… waited {pace_time(time.monotonic() - start)} for the checks")
    return state, said


def head_gate(project: Project, view: dict, base: str, on_branch: bool, head_here: str, why: str, say=print) -> list:
    """[(level, text)]: `check --base`, then the gate, on the PR's head — the proof when CI runs no tests.
    A green stamp for this exact code counts, so a gate that just passed is not run again."""
    dirty = git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip()
    if not on_branch or dirty or head_here != view.get("headRefOid"):
        return [("block", f"{why}; the gate stands in on the PR's head — check out `{view.get('headRefName')}` at "
                          f"{str(view.get('headRefOid'))[:7]}, working tree clean, and run this again")]
    errors = base_check_errors(project.root, base)
    if errors:
        return [("block", f"check --base {base}: {e}") for e in errors]
    if gate(project, say=lambda text: say("  " + text)) != 0:
        return [("block", f"{why}, and the gate on the PR's head is red — fix it as for red CI")]
    return [("ok", f"{why}; gate green on the PR's head")]


def merge_ready(project: Project, given: str | None, say=print, wait: float | None = None) -> int:
    """merging.md → Merge, steps 1–5: every check the merge needs, then the one ask and the command
    that merges. Changes nothing but a stale PR body. Exit 0 ready, 1 not. With `wait`, pending checks
    are waited for, up to that many minutes."""
    item, pr = merge_slice_pr(project, given)
    main = main_branch(project)
    base = f"{REMOTE}/{main}"
    lines: list = []
    view = gh_json(project, "pr", "view", pr, "--json", "state,isDraft,headRefName,headRefOid,body,reviewDecision,author")
    if not isinstance(view, dict):
        say(f"✗ gh could not read PR #{pr} — `gh auth status`")
        return 1
    if view.get("state") != "OPEN":
        say(f"✗ PR #{pr} is {str(view.get('state', '?')).lower()}, not open")
        return 1
    git(project.root, "fetch", "-q", REMOTE)
    here = current_branch(project)
    on_branch = here == view.get("headRefName")
    head_here = git(project.root, "rev-parse", "HEAD").stdout.strip()
    if not on_branch:
        lines.append(("block", f"this tree is on `{here or 'HEAD'}` — `git checkout {view.get('headRefName')}`: "
                               "merge-check reads the PR's copy of the slice"))
    if view.get("isDraft"):
        lines.append(("block", f"PR #{pr} is a draft — /spry:slice-close marks it ready"))

    # 1. checks
    state, said = ci_wait(project, pr, wait, say) if wait else ci_state(project, pr)
    ci_local, mode, gated = None, ci_mode(project), False
    if mode != "full" and state in ("green", "not-run"):
        # CI runs no tests under light or off: the gate on the PR's head is the proof, not an exception.
        lines.append(("ok", f"checks: {said}" if state == "green" else f"checks: none ran — {said}"))
        gated = True
        lines += head_gate(project, view, base, on_branch, head_here,
                           f"the tests run in the local gate (ci.mode {mode})", say)
    elif state == "green":
        lines.append(("ok", f"checks: {said}"))
    elif state == "pending":
        lines.append(("block", f"checks {said} — `spry.py merge-ready {pr} --wait` waits for them, in the background"))
    elif state in ("red", "unknown"):
        lines.append(("block", f"checks {said} — never merge a red PR"))
    else:
        ci_local = said
        dirty = git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip()
        if not on_branch or dirty or head_here != view.get("headRefOid"):
            lines.append(("block", f"CI did not run ({said}); the gate stands in for it on the PR's head — "
                                   f"check out `{view.get('headRefName')}` at {str(view.get('headRefOid'))[:7]}, "
                                   "working tree clean, and run this again"))
        else:
            gated = True
            found = head_gate(project, view, base, on_branch, head_here, f"CI did not run ({said})", say)
            lines += [("warn", f"CI did not run ({said}); gate green locally — the person accepts this, "
                               "and the commit says so") if level == "ok" else (level, text) for level, text in found]

    stop = context_stop(project, f"/spry:merge {pr}")
    if stop:
        say(f"… {stop} — before the ask")

    # 2. the slice
    if on_branch:
        project = Project(project.root)
        checked = merge_check(project, item.id, base)
        item = project.items[item.id]
        lines += [(level, f"merge-check: {text}") for level, text in checked]
        if not any(level == "block" for level, _ in checked):
            pace_on_merge_check(project, item.id)

    # 3. the PR body
    if on_branch:
        body = pr_body(project, item.id, base)
        if (view.get("body") or "").strip() == body.strip():
            lines.append(("ok", "PR body is the slice file's"))
        else:
            done = gh_run(project, "pr", "edit", pr, "--body-file", "-", input=body)
            lines.append(("ok", "PR body refreshed from the slice file") if done.returncode == 0
                         else ("block", f"PR body is stale and `gh pr edit` failed: {last_line(done)}"))

    # 4. approval
    if members(project):
        lines.append(approval_line(project, view))

    # 5. the base
    fork = git(project.root, "merge-base", base, "HEAD").stdout.strip() if on_branch else ""
    if fork:
        theirs = set(git(project.root, "diff", "--name-only", fork, base).stdout.split())
        mine = set(git(project.root, "diff", "--name-only", fork, "HEAD").stdout.split())
        moved = git(project.root, "rev-list", "--count", f"{fork}..{base}").stdout.strip() or "0"
        both = sorted(theirs & mine)
        if both:
            lines.append(("block", f"{main} gained {moved} commit{'s' if moved != '1' else ''} touching this PR's files "
                                   f"({', '.join(both[:5])}{', …' if len(both) > 5 else ''}) — the checks are against an old "
                                   f"base: rebase, push, and run this again"))
        else:
            lines.append(("ok", f"base: {main} has not moved" if moved == "0"
                          else f"base: {main} gained {moved} commit{'s' if moved != '1' else ''}, none on this PR's files"))
        if not gated:  # with the gate standing in, step 1 ran it already
            lines += [("block", f"check --base {base}: {e}") for e in base_check_errors(project.root, base)]

    mark = {"ok": "✓", "warn": "!", "block": "✗"}
    for level, text in lines:
        say(f"{mark[level]} {text}")
    blocks = [t for level, t in lines if level == "block"]
    claim_touch(project)
    if blocks:
        say(f"{len(blocks)} thing{'s block' if len(blocks) != 1 else ' blocks'} the merge")
        return 1
    accept = [t for level, t in lines if level == "warn"]
    say(f"ready — ask: squash PR #{pr} `{item.id} {item.title}` into {main} with `Slice: {item.id}`"
        + (f", the person accepting the {len(accept)} `!` above" if accept else ""))
    say(f"then: spry.py merge-finish {pr}" + (f' --ci-local "{ci_local}"' if ci_local else ""))
    return 0


def approval(project: Project) -> dict:
    """`team.approval`: what a team PR with no approval does (`missing`: block or warn), and the GitHub
    logins whose own PRs merge without one (`exempt`) — a lead whose approvals nobody else gives."""
    conf = (project.config.get("team") or {}).get("approval") or {}
    return {"missing": conf.get("missing", "block"),
            "exempt": {str(login).lstrip("@").lower() for login in conf.get("exempt") or []}}


def approval_line(project: Project, view: dict) -> tuple:
    """merging.md step 4 on a team: approved, or why it may merge without, or what blocks it."""
    decision = view.get("reviewDecision") or "none"
    if decision == "APPROVED":
        return ("ok", "approved")
    said = decision.lower().replace("_", " ")
    if decision == "CHANGES_REQUESTED":  # someone objected: neither setting below waives that
        return ("block", f"review decision is {said} — answer the review first")
    conf, author = approval(project), str((view.get("author") or {}).get("login") or "")
    if author.lower() in conf["exempt"]:
        return ("ok", f"review decision is {said} — @{author} merges without an approval (`team.approval.exempt`)")
    if conf["missing"] == "warn":
        return ("warn", f"review decision is {said} — the person merges without an approval "
                        "(`team.approval.missing` is `warn`)")
    return ("block", f"review decision is {said} — a team PR merges approved")


def merge_update_main(project: Project, conf: dict | None, say) -> bool:
    """This tree on the main branch's head: a spry worktree goes home, the main checkout fast-forwards."""
    main = main_branch(project)
    row = here_row(project, worktree_rows(project, conf)) if conf else None
    if row and not row.get("main"):
        return worktree_home(project, conf, None, say=lambda text: say("  " + text)) == 0
    git(project.root, "fetch", "-q", REMOTE, main)
    for args in (("checkout", "-q", main), ("merge", "-q", "--ff-only", f"{REMOTE}/{main}")):
        done = git(project.root, *args)
        if done.returncode != 0:
            say(f"✗ `git {' '.join(args)}` failed: {last_line(done)}")
            return False
    return True


def watch_run(project: Project, run: str) -> bool:
    """Wait for a CI run; True when it ends green."""
    try:
        done = subprocess.run(["gh", "run", "watch", run, "--exit-status", "-i", "20"], cwd=project.root,
                              capture_output=True, text=True)
    except OSError:
        return False
    return done.returncode == 0


def main_runs(project: Project, *filters: str) -> list:
    runs = gh_json(project, "run", "list", "--branch", main_branch(project), *filters, "--json", "databaseId,status")
    return [str(r["databaseId"]) for r in runs or [] if isinstance(r, dict) and r.get("databaseId")]


def merge_tables(project: Project, pr: str, conf: dict | None, say) -> bool:
    """merging.md step 8: the progress tables fresh on the main branch — CI writes them; when it left them
    stale, write them here and push, three tries when someone merged meanwhile."""
    main = main_branch(project)
    for _ in range(3):
        stale = index(Project(project.root), dry=True)
        if not stale:
            say("✓ progress tables up to date")
            return True
        going = main_runs(project, "--status", "in_progress")
        if going:
            say(f"  waiting for CI on {main} ({len(going)} run{'s' if len(going) != 1 else ''}) — it writes the tables")
            for run in going:
                watch_run(project, run)
            merge_update_main(project, conf, say)
            continue
        written = index(Project(project.root), dry=False)
        rels = list(written)
        git(project.root, "add", "--", *rels)
        done = git(project.root, "commit", "-q", "-m", f"chore(spry): refresh progress after #{pr} [skip ci]", "--", *rels)
        if done.returncode != 0:
            say(f"✗ committing the progress tables failed: {last_line(done)}")
            return False
        before = git(project.root, "rev-parse", "HEAD~1").stdout.strip()
        done = git(project.root, "push", "-q", REMOTE, f"HEAD:{main}")
        if done.returncode == 0:
            say(f"✓ progress tables written and pushed ({len(rels)} file{'s' if len(rels) != 1 else ''})")
            return True
        tip = remote_tip(project, main)
        git(project.root, "fetch", "-q", REMOTE, main)
        git(project.root, "reset", "-q", "--keep", f"{REMOTE}/{main}")
        if tip is None or tip == before:
            say(f"✗ {REMOTE} refused the push to {main} ({last_line(done)}) — the tables stay stale until CI runs")
            return False
        say(f"  {main} moved while writing — again")
    say(f"✗ {main} moved under three pushes — run `spry.py index` there later")
    return False


def unblocked_by(project: Project, slice_id: str) -> list:
    """What this slice's merge set free: items whose `blocked_by` named it or its parent, with nothing
    else in the way, then the next planned slice under its parent."""
    item = project.items.get(slice_id)
    if item is None:
        return []
    named = {slice_id} | ({item.parent.id} if item.parent and project.done(item.parent) else set())
    out = []
    for other in project.items.values():
        refs = other.fm.get("blocked_by") if isinstance(other.fm.get("blocked_by"), list) else []
        if named & set(refs) and not project.done(other) and not blockers(project, other):
            out.append(f"{other.id} {other.title} — nothing blocks it now")
    if item.parent:
        nxt = next((s for s in sorted(project.of_type("slice"), key=lambda s: s.num)
                    if s.parent is item.parent and s.state == "planned" and not claimed(s)
                    and not blockers(project, s)), None)
        if nxt:
            out.append(f"{nxt.id} {nxt.title} — the next planned slice of {item.parent.id}")
    return out


def merge_finish(project: Project, given: str | None, ci_local: str | None, say=print) -> int:
    """merging.md → Merge, steps 7–8, on the person's yes: squash with the slice's commit, bring this tree
    to the main branch, wait for CI there when the main branch moved under the PR, the progress tables,
    the request issues, and what is unblocked. Refuses what `merge-ready` would."""
    if os.environ.get(RUN_ENV):
        say(f"✗ {RUN_NO_MERGE}")
        return 1
    item, pr = merge_slice_pr(project, given)
    main = main_branch(project)
    view = gh_json(project, "pr", "view", pr, "--json", "state,isDraft,headRefName,headRefOid")
    if not isinstance(view, dict) or view.get("state") != "OPEN":
        say(f"✗ PR #{pr} is not open" if isinstance(view, dict) else f"✗ gh could not read PR #{pr}")
        return 1
    branch = view.get("headRefName") or ""
    head = view.get("headRefOid") or ""
    if current_branch(project) != branch:
        say(f"✗ this tree is on `{current_branch(project) or 'HEAD'}` — `git checkout {branch}` and run merge-ready first")
        return 1
    state, said = ci_state(project, pr)
    mode = ci_mode(project)
    if mode != "full":
        ci_local = None   # under light or off the gate is the proof; the trailer says the mode
        if state not in ("green", "not-run"):
            say(f"✗ checks {said} — never merge a red or pending PR; merge-ready says what to do")
            return 1
    elif ci_local and state != "not-run":
        say(f"✗ --ci-local, but CI {'ran: ' + said if state != 'unknown' else 'cannot be read: ' + said} — run merge-ready again")
        return 1
    elif not ci_local and state != "green":
        say(f"✗ checks {said} — never merge a red or pending PR; merge-ready says what to do")
        return 1
    if (ci_local or mode != "full") and git(project.root, "rev-parse", "HEAD").stdout.strip() != head:
        say(f"✗ the gate stood in on this tree's HEAD, which is not the PR's head {head[:7]} — run merge-ready again")
        return 1
    checked = merge_check(project, item.id, f"{REMOTE}/{main}")
    blocks = [t for level, t in checked if level == "block"]
    if blocks:
        say("\n".join("✗ merge-check: " + t for t in blocks))
        return 1
    message = merge_message(project, item.id, ci_local)
    subject, _, body = message.partition("\n\n")
    done = gh_run(project, "pr", "merge", pr, "--squash", "--subject", subject.strip(), "--body", body.strip(),
                  "--match-head-commit", head)
    if done.returncode != 0:
        say(f"✗ gh pr merge failed: {last_line(done)} — nothing merged")
        return 1
    say(f"✓ merged PR #{pr} — {subject.strip()}")
    claim_touch(project)
    git(project.root, "push", "-q", REMOTE, "--delete", branch)  # gone already when GitHub deletes head branches

    conf = worktrees_config(project)
    if not merge_update_main(project, conf, say):
        say(f"✗ this tree is not on {main} — bring it there, then `spry.py index --check` and `issues --sync`")
        return 1
    git(project.root, "fetch", "-q", "--prune", REMOTE)
    if git(project.root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}").returncode == 0:
        git(project.root, "branch", "-q", "-D", branch)
    say(f"✓ on {main} at {git(project.root, 'rev-parse', '--short', 'HEAD').stdout.strip()}; `{branch}` deleted")

    project = Project(project.root)
    code = 0
    if not code_changed_since(project, head):
        say(f"✓ {main} gained no code the PR's checks did not see — nothing to run")
    else:
        sha = git(project.root, "rev-parse", "HEAD").stdout.strip()
        runs: list = []
        for _ in range(6):  # a push takes a moment to start its run
            runs = main_runs(project, "--commit", sha)
            if runs:
                break
            time.sleep(5)
        if not runs or ci_local or mode != "full":
            say(f"! {main} gained code the PR's checks never saw, and no CI runs on it here — "
                "run the full suite once: /spry:test-all")
        else:
            say(f"  {main} gained code the PR's checks never saw — waiting for CI on {main} (run {runs[0]})")
            if watch_run(project, runs[0]):
                say(f"✓ CI on {main} green at {sha[:7]}")
            else:
                say(f"✗ CI on {main} is red at {sha[:7]} — `gh run view {runs[0]}`; offer a bug or a revert")
                code = 1
    if not merge_tables(project, pr, conf, say):
        code = 1
    project = Project(project.root)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        synced = issues_command(project, argparse.Namespace(legacy=False, sync=True, dry_run=False, offline=False,
                                                            json=False, close=False))
    for line in out.getvalue().splitlines():
        say("  issues: " + line)
    if synced != 0:
        say("! issues --sync failed — run it again: `spry.py issues --sync`")
    for line in unblocked_by(project, item.id):
        say("→ unblocked: " + line)
    for level, text in checked:
        if level == "warn":
            say("[Test] " + text)
    return code


# ---------------------------------------------------------------- commands

def args_merge_check(p):
    p.add_argument("slice")
    p.add_argument("--base", help="git ref the PR merges into, to catch cited criteria that changed")


def cmd_merge_check(project, args) -> int:
    started = time.time()
    lines = merge_check(project, args.slice, args.base)
    mark = {"ok": "✓", "warn": "!", "block": "✗"}
    for level, text in lines:
        print(f"{mark[level]} {text}")
    blocks = sum(1 for s, _ in lines if s == "block")
    pace_log(project, "merge-check", time.time() - started, slice=args.slice, blocks=blocks)
    claim_touch(project)
    if not blocks:
        pace_on_merge_check(project, args.slice)
    print("ready to merge" if not blocks else f"{blocks} thing{'s block' if blocks != 1 else ' blocks'} the merge")
    return 1 if blocks else 0


command("merge-check", "is a closed slice ready to merge? exit 1 if anything blocks it",
        args_merge_check, cmd_merge_check)


def args_merge_message(p):
    p.add_argument("slice")
    p.add_argument("--ci-local", metavar="REASON", help="CI never ran, for this reason; the gate stood in for it")


def cmd_merge_message(project, args) -> int:
    print(merge_message(project, args.slice, args.ci_local), end="")
    return 0


command("merge-message", "the squash commit for a slice: subject, summary, trailers",
        args_merge_message, cmd_merge_message)


def args_merge_ready(p):
    p.add_argument("target", nargs="?", help="PR number or slice ID (default: the current branch's slice)")
    p.add_argument("--wait", nargs="?", type=float, const=30.0, metavar="MINUTES",
                   help="wait for pending checks on this machine, up to MINUTES (default 30), instead of stopping")


def cmd_merge_ready(project, args) -> int:
    return merge_ready(project, args.target, wait=args.wait)


command("merge-ready", "merging.md steps 1–5: checks, merge-check, PR body, approval, base — then the ask",
        args_merge_ready, cmd_merge_ready)


def args_merge_finish(p):
    p.add_argument("target", nargs="?", help="PR number or slice ID (default: the current branch's slice)")
    p.add_argument("--ci-local", metavar="REASON", help="CI never ran, for this reason; merge-ready's gate stood in")


def cmd_merge_finish(project, args) -> int:
    return merge_finish(project, args.target, args.ci_local)


command("merge-finish", "on the person's yes: squash, the main branch, CI there, tables, issues, unblocked",
        args_merge_finish, cmd_merge_finish)
# module: slice.py
# ---------------------------------------------------------------- publish (slicing.md → Open step 6, Close steps 5 and 8)

PR_URL = re.compile(r"/pull/(\d+)")


def tree_changes(project: Project) -> list:
    """Files changed in this tree since HEAD, untracked ones included, relative to the project root."""
    done = git(project.root, "diff", "--name-only", "--relative", "--no-renames", "HEAD")
    new = git(project.root, "ls-files", "-o", "--exclude-standard")
    return sorted(p for p in set(done.stdout.split("\n") + new.stdout.split("\n")) if p and not p.startswith(".spry/"))


def commit_docs(project: Project, paths: list, message: str, say) -> bool:
    """Commit just these files; True when a commit was made."""
    if not paths:
        return False
    git(project.root, "add", "--", *paths)
    done = git(project.root, "commit", "-q", "-F", "-", "--", *paths, input=message + "\n")
    if done.returncode != 0:
        raise SystemExit(f"`git commit` failed: {last_line(done)}")
    say(f"✓ committed {len(paths)} file{'s' if len(paths) != 1 else ''}: {message.splitlines()[0]}")
    return True


def push_branch(project: Project, branch: str, say) -> None:
    done = git(project.root, "push", "-q", "--force-with-lease", "-u", REMOTE, branch)
    if done.returncode != 0:
        raise SystemExit(f"`git push` of `{branch}` failed: {last_line(done)}")
    say(f"✓ pushed `{branch}`")


def publish(project: Project, slice_id: str, stage: str, owner: str | None = None, say=print, build: bool = False) -> int:
    """The git and GitHub bookkeeping around a slice's pull request, so the agent writes and builds and
    the tool files: `open` (slicing.md → Open step 6), `review` (Close step 5), `ready` (Close step 8).
    Commits only the plan and knowledge under `spry/`; code is the agent's to commit, step by step."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    branch = current_branch(project)
    if not branch or branch not in (branch_of(item), slice_branch(item)):
        raise SystemExit(f"this tree is on `{branch or 'HEAD'}`, not {slice_id}'s branch — "
                         f"`claim {slice_id}` makes it, or `git checkout {branch_of(item) or slice_branch(item)}`")
    main = main_branch(project)
    rel = project.rel(item.doc)
    changed = tree_changes(project)
    docs = [p for p in changed if p == rel or p.startswith("spry/")]
    code = [p for p in changed if p not in docs]
    if code:
        raise SystemExit(f"{len(code)} file{'s' if len(code) != 1 else ''} outside spry/ not committed "
                         f"({', '.join(code[:3])}{', …' if len(code) > 3 else ''}) — publish commits only the plan; "
                         "commit the code first" + (f" (`step {slice_id} --commit`)" if slice_steps(item.text) else ""))

    def refresh_body(pr: str, base: str | None) -> None:
        done = gh_run(project, "pr", "edit", pr, "--body-file", "-", input=pr_body(Project(project.root), slice_id, base))
        if done.returncode != 0:
            raise SystemExit(f"`gh pr edit {pr}` failed: {last_line(done)}")
        say(f"✓ PR #{pr} body from the slice file")

    if stage == "open":
        if item.state not in ("planned", "open"):
            raise SystemExit(f"{slice_id} is {item.state} — only a planned slice opens")
        fields = {"state": "open", "branch": branch}
        if not unset_if_template(item.fm.get("planned_by")):
            fields["planned_by"] = resolve_owner(project, "")
        if owner is not None or build:   # the builder: named, or you when you build next (`slice-open`); else `take` sets it (§27)
            fields["owner"] = resolve_owner(project, owner or "")
        before = item.text
        write(item.doc, set_fields(item.text, fields))
        errors = [str(p) for p in check(Project(project.root)) if p.level == "error"]
        if errors:
            write(item.doc, before)
            say("\n".join("✗ " + e for e in errors))
            say(f"✗ check refuses {slice_id} open — nothing committed; finish the work order")
            return 1
        commit_docs(project, [p for p in tree_changes(project) if p == rel or p.startswith("spry/")],
                    f"docs(slice): {slice_id} work order", say)
        push_branch(project, branch, say)
        pr = str(Project(project.root).items[slice_id].fm.get("pr", "")).lstrip("#")
        if pr.isdigit():
            refresh_body(pr, None)
        else:
            done = gh_run(project, "pr", "create", "--draft", "--base", main, "--head", branch,
                          "--title", f"{slice_id} {item.title}", "--body-file", "-",
                          input=pr_body(Project(project.root), slice_id))
            found = PR_URL.search(done.stdout or "")
            if done.returncode != 0 or not found:
                raise SystemExit(f"`gh pr create` failed: {last_line(done)} — the work order is pushed; "
                                 f"open the draft PR, then `link {slice_id} --pr <n>`")
            pr = found.group(1)
            say(f"✓ draft PR #{pr} opened: {done.stdout.strip()}")
            link_slice(Project(project.root), slice_id, {"pr": pr})
            commit_docs(project, [rel], f"docs(slice): {slice_id} PR #{pr}", say)
            push_branch(project, branch, say)
        claim_touch(project)
        fresh = Project(project.root)
        pace_record_estimate(fresh, slice_id)   # silent: a hint for people, never told to the agent
        built_by = owner_of(fresh.items[slice_id])
        say(f"next: build {slice_id}" + (f" — `step {slice_id}`" if slice_steps(item.text) else "")
            + ("" if built_by else f" — it needs a builder: `/spry:slice-build {slice_id}` takes it"))
        return 0

    pr = str(item.fm.get("pr", "")).lstrip("#")
    if not pr.isdigit():
        raise SystemExit(f"{slice_id} has no `pr:` — `publish {slice_id} open` opens it")
    base = f"{REMOTE}/{main}"
    if stage == "review":
        commit_docs(project, docs, f"docs(slice): {slice_id} close notes", say)
        push_branch(project, branch, say)
        refresh_body(pr, base)
        say(f"next: /spry:review {slice_id} — the PR stays a draft")
        return 0

    # ready
    if item.state not in ("open", "closed"):
        raise SystemExit(f"{slice_id} is {item.state} — only an open slice closes")
    before = item.text
    write(item.doc, set_fields(item.text, {"state": "closed", "closed": closed_on(item) or date.today().isoformat()}))
    if gate(Project(project.root), say=lambda text: say("  " + text)) != 0:
        write(item.doc, before)
        say(f"✗ the gate is red — {slice_id} left open, nothing committed")
        return 1
    commit_docs(project, [p for p in tree_changes(project) if p == rel or p.startswith("spry/")],
                f"docs(slice): {slice_id} close summary\n\nSlice: {slice_id}", say)
    push_branch(project, branch, say)
    refresh_body(pr, base)
    done = gh_run(project, "pr", "ready", pr)
    if done.returncode != 0:
        raise SystemExit(f"`gh pr ready {pr}` failed: {last_line(done)}")
    say(f"✓ PR #{pr} ready for review")
    claim_touch(project)
    return 0


def take(project: Project, slice_id: str, part: str = "build", force: bool = False, owner: str = "",
         say=print) -> int:
    """Hold a slice's next stage (§27): `build` sets `owner:`, `close` sets `closed_by:` when the closer is
    not the builder. Brings the branch up to the remote's first, then commits the slice file alone and
    pushes — the push is the claim, read by every backlog. A stage someone else holds is refused (exit 1)
    unless `force`: taking over is the person's call, asked by the skill. Who takes it is `owner` (a
    member's name or login) or, empty, the person git says is at this clone. 0 when nothing needed doing."""
    if part not in ("build", "close"):
        raise SystemExit("take --for build or close")
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    branch = current_branch(project)
    if not branch or branch not in (branch_of(item), slice_branch(item)):
        raise SystemExit(f"this tree is on `{branch or 'HEAD'}`, not {slice_id}'s branch — `git switch "
                         f"{branch_of(item) or slice_branch(item)}` first")
    if git(project.root, "fetch", "-q", REMOTE, branch).returncode == 0:
        theirs = f"{REMOTE}/{branch}"
        if git(project.root, "merge-base", "--is-ancestor", theirs, "HEAD").returncode != 0:
            if git(project.root, "merge", "-q", "--ff-only", theirs).returncode != 0:
                raise SystemExit(f"`{branch}` and `{theirs}` have both moved — bring them together first; nothing taken")
            say(f"✓ brought `{branch}` up to `{theirs}`")
            project = Project(project.root)
            item = project.items[slice_id]
    if item.state != "open" or "## Work order" not in item.text:
        raise SystemExit(f"{slice_id} is {item.state} with no published work order — `/spry:slice-plan {slice_id}` first")
    me = resolve_owner(project, owner)
    builder, closer = owner_of(item), unset_if_template(item.fm.get("closed_by"))
    if part == "close" and not builder:
        raise SystemExit(f"nobody has taken {slice_id} to build — `take {slice_id}` first; nothing taken")
    # Closing another's build is the handover, not a takeover: only a closer already named holds the close.
    held = builder if part == "build" else closer
    if held.lower() == me.lower() or (part == "close" and not closer and builder.lower() == me.lower()):
        say(f"✓ {slice_id} is yours to {part} — nothing to take")
        return 0
    if held and not force:
        say(f"✗ {slice_id} is being {'built' if part == 'build' else 'closed'} by {held} — taking it over is the "
            f"person's call: ask, then `take {slice_id} --for {part} --force`")
        return 1
    rel = project.rel(item.doc)
    if rel in tree_changes(project):
        raise SystemExit(f"{rel} has uncommitted changes — commit them first; nothing taken")
    fields = ({"owner": me} if part == "build"
              else {"closed_by": "" if me.lower() == builder.lower() else me})   # the builder closing needs no closed_by
    write(item.doc, set_fields(item.text, fields))
    took = ("closing " if part == "close" else "") + (f"taken over from {held} by {me}" if held else f"taken by {me}")
    commit_docs(project, [rel], f"docs(slice): {slice_id} {took}", say)
    done = git(project.root, "push", "-q", "-u", REMOTE, branch)
    if done.returncode != 0:
        git(project.root, "reset", "-q", "--soft", "HEAD^")
        git(project.root, "restore", "-q", "--staged", "--worktree", "--", rel)
        raise SystemExit(f"`git push` of `{branch}` was refused: {last_line(done)} — someone pushed first; "
                         f"`take {slice_id}` again reads what they did. Nothing taken")
    say(f"✓ pushed `{branch}` — {slice_id} is {me}'s to {part}")
    claim_touch(project)
    return 0


# ---------------------------------------------------------------- run (§26): a slice across fresh sessions

RUN_ENV = "SPRY_RUN"   # set for every session `run` starts; the merge hook and `merge-finish` refuse under it
RUN_NO_MERGE = "this session was started by `spry.py run`, with nobody at the keyboard: the merge is the person's — they run /spry:merge"
RUN_DEFAULTS = defaults("run", "command", "args", "models", "review", "timeout", "max_sessions")
RUN_SKILL = {"plan": "slice-plan", "build": "slice-build", "close": "slice-close"}
RUN_ASKS = re.compile(r"^\W*(ASK|BLOCKED)\W*$", re.M)
RUN_NOTE = ("This session was started by `spry.py run`: nobody is at the keyboard, and each skill runs in a session of "
            "its own. Where the procedure has you ask the person or wait for an answer, end your reply with that ASK "
            "and stop — never answer it yourself, and never take the recommended option for them. Where it says "
            "`[Run] /clear` and then a skill, just stop: the runner starts that skill in a fresh session. Never "
            "merge: the merge is the person's.")
RUN_REVIEW = {"b": "post the findings and fix every Blocker and Should as found", "c": "post the findings only",
              "d": "neither post nor fix"}


def run_config(project: Project) -> dict:
    given = project.config.get("run")
    conf = {**RUN_DEFAULTS, "models": {}}
    if isinstance(given, dict):
        for key in ("command", "args"):
            if isinstance(given.get(key), list) and all(isinstance(v, str) for v in given[key]) and (given[key] or key == "args"):
                conf[key] = list(given[key])
        if isinstance(given.get("models"), dict):
            conf["models"] = {k: v for k, v in given["models"].items() if k in RUN_SKILL and isinstance(v, str) and v}
        if given.get("review") in ("ask", *RUN_REVIEW):
            conf["review"] = given["review"]
        for key in ("timeout", "max_sessions"):
            if isinstance(given.get(key), int) and not isinstance(given.get(key), bool) and given[key] > 0:
                conf[key] = given[key]
    return conf


def run_phase(project: Project, item: Item) -> tuple:
    """(the phase a slice is in — `plan`, `build`, `close`, or None once it is closed — and how far it
    has got), read from the slice file and the branch's commits, never from what a session said."""
    if item.state in ("closed", "dropped"):
        return None, item.state
    if item.state == "planned" or "## Work order" not in item.text or not str(item.fm.get("pr", "")).isdigit():
        return "plan", item.state
    steps = [s for s in slice_steps(item.text) if s["n"]]
    if not steps:
        raise PlanError(f"{item.id} has no `### Steps` — a work order written before slices had steps: run its skills by hand")
    head = step_head(project, item, None)
    if head is None:
        raise PlanError(f"cannot find {item.id}'s branch here or on {REMOTE} — `git fetch {REMOTE}`")
    done = len(step_state(project, item, step_base(project), head)["done"])
    if done < len(steps):
        return "build", f"{done} of {len(steps)} steps"
    review = "reviewed" if close_review(item.text) else "not reviewed"
    return "close", f"{review}, {len(falsify_table(item))} falsify rows"


def run_session(project: Project, conf: dict, phase: str, prompt: str, resume: str | None = None) -> dict:
    """One headless session, start to end: {reply, session, denied, turns, seconds, error}."""
    note = RUN_NOTE
    if phase == "close" and conf["review"] in RUN_REVIEW:
        note += (f" The review's Ask 1 is answered in advance, in `run.review`: {conf['review']} — "
                 f"{RUN_REVIEW[conf['review']]}; stop before the merge. Do not stop for Ask 1. Every other ask still stops.")
    command = conf["command"] + ["-p", prompt, "--output-format", "json", "--append-system-prompt", note]
    if resume:
        command += ["--resume", resume]
    if conf["models"].get(phase):
        command += ["--model", conf["models"][phase]]
    command += conf["args"]
    started = time.time()
    try:
        done = subprocess.run(command, cwd=project.root, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=conf["timeout"] * 60, env={**os.environ, RUN_ENV: "1"})
    except FileNotFoundError:
        return {"error": f"`{conf['command'][0]}` is not on the PATH — `run.command` names the agent's command"}
    except subprocess.TimeoutExpired:
        return {"error": f"the session ran past `run.timeout` ({conf['timeout']} min) and was stopped"}
    out = {"seconds": time.time() - started}
    try:
        result = json.loads(done.stdout.strip().split("\n")[-1])
    except (ValueError, IndexError):
        return {**out, "error": f"the agent's command gave no JSON result (exit {done.returncode}): "
                                + (done.stderr.strip() or done.stdout.strip())[-400:]}
    if not isinstance(result, dict):
        return {**out, "error": "the agent's command gave no JSON result"}
    denied = [str((d.get("tool_input") or {}).get("command") or d.get("tool_name") or "?")
              for d in result.get("permission_denials") or [] if isinstance(d, dict)]
    return {**out, "reply": str(result.get("result") or "").strip(), "session": result.get("session_id"),
            "denied": denied, "turns": result.get("num_turns"),
            "error": "the session ended in an error" if result.get("is_error") else None}


def run_slice(project: Project, slice_id: str, answer: str | None = None, dry_run: bool = False, say=print) -> int:
    """`spry.py run SL-n`: plan, build and close, each in a session of its own, until the slice is
    closed or a session needs the person. 0 closed and ready for /spry:merge · 3 stopped for the
    person · 1 it could not go on."""
    conf = run_config(project)
    kept = os.path.join(project.root, ".spry", "run", f"{slice_id}.json")
    try:
        last = json.loads(read(kept))
    except (OSError, ValueError):
        last = {}

    def stop(code: int, why: str, session: dict | None = None) -> int:
        say(f"! {why}")
        if session and session.get("reply"):
            say("\n" + session["reply"] + "\n")
        if session and session.get("session"):
            say(f"answer it: spry.py run {slice_id} --answer \"<your answer>\" · or talk it through: "
                f"{conf['command'][0]} --resume {session['session']} · or start the phase afresh: spry.py run {slice_id}")
        return code

    before = None
    for count in range(conf["max_sessions"]):
        fresh = Project(project.root)
        item = fresh.items.get(slice_id)
        if item is None or item.type != "slice":
            raise SystemExit(f"no slice {slice_id}")
        try:
            phase, progress = run_phase(fresh, item)
        except PlanError as e:
            return stop(1, str(e))
        if phase is None:
            if item.state == "dropped":
                return stop(1, f"{slice_id} is dropped")
            say(f"✓ {slice_id} is closed and its pull request is ready — the merge is yours: /spry:merge {slice_id}")
            return 0
        resume = last.get("session") if answer and count == 0 else None
        if answer and count == 0 and not resume:
            return stop(1, f"no session of {slice_id} is waiting for an answer — `spry.py run {slice_id}` starts the {phase}")
        prompt = answer if resume else f"/spry:{RUN_SKILL[phase]} {slice_id}"
        if dry_run:
            say(f"{slice_id} · next: {phase} ({progress}) · " + shlex.join(conf["command"] + ["-p", prompt] + conf["args"]))
            return 0
        if before == (phase, progress):
            return stop(3, f"the {phase} session ended with {slice_id} where it was ({progress}) and no question", last)
        before = (phase, progress)
        say(f"→ {phase} · {'the answer, to the session that asked' if resume else prompt + ' · a fresh session'} · {progress}")
        session = run_session(fresh, conf, phase, prompt, resume)
        last = {"phase": phase, "session": session.get("session"), "at": time.time()}
        os.makedirs(native(os.path.dirname(kept)), exist_ok=True)
        write(kept, json.dumps(last) + "\n")
        pace_log(fresh, "run", session.get("seconds") or 0, slice=slice_id, phase=phase, turns=session.get("turns"))
        took = f"{pace_time(session.get('seconds') or 0)}" + (f", {session['turns']} turns" if session.get("turns") else "")
        if session.get("error") and not session.get("reply"):
            return stop(1, f"{phase}: {session['error']}")
        if session.get("denied"):
            say(f"✗ {phase} · {took}")
            return stop(3, f"the session was refused {len(session['denied'])} call{'s' if len(session['denied']) != 1 else ''} it "
                           f"had no permission for — the first: `{session['denied'][0][:160]}`. Allow what a slice needs in "
                           "`.claude/settings.json`, or in `run.args` (`--allowedTools`, `--permission-mode`)", session)
        if RUN_ASKS.search(session["reply"]):
            say(f"? {phase} · {took}")
            return stop(3, f"the {phase} session needs you", session)
        say(f"✓ {phase} session · {took}")
    return stop(3, f"{conf['max_sessions']} sessions (`run.max_sessions`) and {slice_id} is not closed", last)


# ---------------------------------------------------------------- steps (§15 *Steps mode*)

STEP_HEAD = re.compile(r"^Step\s+(\d+)\s*(?:·|—|–|-|:)\s*(\S.*)$")
STEP_COVERS = re.compile(r"^\s*(?:-\s*)?Covers:\s*(.*)$", re.I)
STEP_DEFAULTS = defaults("slices.steps", "max", "max_lines", "step_lines")
# Only `fixup!`: a `squash!` fold keeps its own message after the step's, so `Step:` is no longer
# the last paragraph and git stops reading it as a trailer.
FIXUP_SUBJECT = ("fixup! ",)


def steps_config(project: Project) -> dict:
    """`slices.steps`, each value an integer, over the defaults. `max` is at least 1; a line cap of 0
    is off — `max_lines` for the whole slice, `step_lines` (off by default) for each step's commit."""
    slices = project.config.get("slices") or {}
    given = slices.get("steps")
    # A config from before CH-88 that still says `mode: split` keeps one change a slice until it is migrated.
    defaults = {**STEP_DEFAULTS, "max": 1} if slices.get("mode", "steps") != "steps" else dict(STEP_DEFAULTS)
    if not isinstance(given, dict):
        return defaults
    return {**defaults, **{k: v for k, v in given.items() if k in STEP_DEFAULTS and isinstance(v, int)
                                and not isinstance(v, bool) and v >= (1 if k == "max" else 0)}}


def step_tests_on(project: Project) -> bool:
    given = (project.config.get("slices") or {}).get("steps")
    return isinstance(given, dict) and given.get("tests") is True


def step_tests(project: Project, paths: list) -> tuple:
    """([test files `step --commit` runs], [ones left to the gate]) — with `slices.steps.tests` on, the
    test files the step added or changed, less `slices.steps.tests_skip` (the ones that need the stack).
    A file no falsify runner takes is left to the gate, and named. ([], []) with the switch off."""
    if not step_tests_on(project):
        return [], []
    skip = project.config["slices"]["steps"].get("tests_skip") or []
    skip = [glob_regex(str(g)) for g in (skip if isinstance(skip, list) else [skip])]
    tests = project._test_globs()
    wanted = [p for p in paths if any(g.match(p) for g in tests) and not any(g.match(p) for g in skip)
              and os.path.isfile(native(os.path.join(project.root, p)))]
    if not wanted:
        return [], []
    table = runners(project)
    files = [p for p in wanted if any(glob_regex(g).match(p) for r in table for g in r.get("match", ["**"]))]
    return files, [p for p in wanted if p not in files]


def step_related_on(project: Project) -> bool:
    given = ((project.config.get("slices") or {}).get("steps") or {}).get("related")
    return isinstance(given, str) and "{files}" in given and not PLACEHOLDER.search(given)


def step_related(project: Project, paths: list) -> tuple:
    """(command, [source files]) — `slices.steps.related` run on the step's changed source files: what
    the project's runner finds of the existing tests that import them (`vitest related`, `jest
    --findRelatedTests`). A test elsewhere that still asserts the old value goes red here, at the
    step, not at the full gate. (None, []) when it is not set, or the step changed no source file."""
    if not step_related_on(project):
        return None, []
    given = project.config["slices"]["steps"]["related"]
    tests, generated = project._test_globs(), generated_globs(project)
    files = [p for p in paths if not any(g.match(p) for g in tests) and not any(g.match(p) for g in generated)
             and not documents_only(project, [p]) and os.path.isfile(native(os.path.join(project.root, p)))]
    if not files:
        return None, []
    return given.replace("{files}", " ".join(shell_quote(f) for f in files)), files


def fast_fixes(project: Project) -> dict:
    """{check name: command} — the `checks.fast` entries that carry a `fix`: the same tool in write
    mode, as a formatter has. A `fix` still in `<…>` is not set."""
    entries = (project.config.get("checks") or {}).get("fast") or []
    out = {}
    for (name, _command, _key), entry in zip(named_commands(entries, "checks.fast"), entries):
        fix = str(entry.get("fix") or "").strip() if isinstance(entry, dict) else ""
        if fix and not re.search(r"<[a-z][a-z ,/-]*>", fix):
            out[name] = fix
    return out


def step_paths(project: Project) -> list:
    """Every file the working tree changed or added since HEAD — what a step's commit takes."""
    tracked = git(project.root, "diff", "--relative", "--name-only", "--no-renames", "HEAD", "--", ".")
    untracked = git(project.root, "ls-files", "-o", "--exclude-standard", "--", ".")
    return sorted(set(filter(None, (tracked.stdout + "\n" + untracked.stdout).split("\n"))))


def file_digest(path: str) -> str | None:
    try:
        with open(native(path), "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()
    except OSError:
        return None


def step_fix(project: Project, paths: list, said: list, say) -> bool:
    """A step's fast gate went red (`said` is what it printed). When every red check carries a `fix`
    (`checks.fast`), run each on the step's files and name the files it changed. True when one did,
    so the checks are worth running again; a check without a `fix` — lint, types — stops it as before."""
    red = [m.group(1) for m in (re.match(r"✗ (.+) · [\d.]+s$", line) for line in said) if m]
    if not red and any(line.startswith("– not run again") for line in said):
        red = [n for n, _c in red_steps(gate_failure(project) or {})]   # the same code, the same red
    fixes = fast_fixes(project)
    if not red or any(name not in fixes for name in red):
        return False
    here = [p for p in paths if os.path.isfile(native(os.path.join(project.root, p)))]
    before = {p: file_digest(os.path.join(project.root, p)) for p in paths}
    started = time.time()
    try:
        for name in red:
            if "{files}" in fixes[name] and not here:
                continue
            command = fixes[name].replace("{files}", " ".join(shell_quote(p) for p in here))
            at = time.time()
            done = subprocess.run(**shell(command), cwd=project.root, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
            if done.returncode != 0:
                say(f"✗ {name}, fix · {time.time() - at:.1f}s — {command}")
                say("\n".join("  " + line for line in (done.stdout + done.stderr).rstrip().split("\n")[-10:]))
                return False
    except PlanError as e:
        say(f"– `{', '.join(red)}` not fixed: {e}")
        return False
    changed = [p for p in step_paths(project) if before.get(p) != file_digest(os.path.join(project.root, p))]
    pace_log(project, "fix", time.time() - started, checks=red, files=len(changed))
    if not changed:
        say(f"– the `fix` of {', '.join(red)} changed no file, so the red stands")
        return False
    say(f"– {', '.join(red)} fixed by its `fix` command — files changed: {', '.join(changed)}; the checks run again")
    return True


def step_fix_first(project: Project, paths: list, say) -> None:
    """Before a step's checks: run every `fix` in `checks.fast` on the step's files, so a fault the
    tool can mend never turns a check red, and the checks run once. Says which files changed; a
    `fix` that fails is said and left to its check."""
    fixes = fast_fixes(project)
    here = [p for p in paths if os.path.isfile(native(os.path.join(project.root, p)))]
    if not fixes or not here:
        return
    before = {p: file_digest(os.path.join(project.root, p)) for p in here}
    started, ran = time.time(), []
    for name, fix in fixes.items():
        command = fix.replace("{files}", " ".join(shell_quote(p) for p in here))
        at = time.time()
        done = subprocess.run(**shell(command), cwd=project.root, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        if done.returncode != 0:
            say(f"✗ {name}, fix · {time.time() - at:.1f}s — {command}")
            say("\n".join("  " + line for line in (done.stdout + done.stderr).rstrip().split("\n")[-10:]))
            continue
        ran.append(name)
    changed = [p for p in here if before[p] != file_digest(os.path.join(project.root, p))]
    if ran:
        pace_log(project, "fix", time.time() - started, checks=ran, files=len(changed), first=True)
    if changed:
        say(f"– {', '.join(ran)}: the `fix` ran before the checks — files changed: {', '.join(changed)}")


def slice_steps(text: str) -> list:
    """[{n, title, covers, plan, line}] — each `#### Step <k> · <title>` under the work order's
    `### Steps`; [] for a slice without one, which is one step. `n` is None for a heading that is not
    a step's; `covers` is None without a `Covers:` line, else the criteria it names (none for `—`)."""
    lines, heads = text.split("\n"), sections(text)
    found = next(((at, end) for level, title, at, end in heads if level == 3 and title.lower() == "steps"), None)
    if not found:
        return []
    out = []
    for level, title, at, end in heads:
        if level != 4 or not found[0] < at < found[1]:
            continue
        m = STEP_HEAD.match(title)
        step = {"n": int(m.group(1)) if m else None, "title": m.group(2).strip() if m else title,
                "covers": None, "plan": [], "line": at + 1}
        for i in range(at + 1, min(end, found[1])):
            covers = STEP_COVERS.match(lines[i])
            if covers and step["covers"] is None:
                step["covers"] = re.findall(r"\bAC-\d+\b", covers.group(1))
            elif lines[i].strip() and not lines[i].strip().startswith("<!--"):
                step["plan"].append(lines[i].rstrip())
        out.append(step)
    return out


def step_plan_problems(project: Project, item: Item, steps: list) -> list:
    """[(line, message)] — what `check` refuses in a slice's `### Steps`."""
    if not steps:
        return []
    out, limit = [], steps_config(project)["max"]
    for s in steps:
        if s["n"] is None:
            out.append((s["line"], f"`#### {s['title']}` under `### Steps` is not `#### Step <k> · <title>`"))
    numbers = [s["n"] for s in steps if s["n"] is not None]
    if numbers and numbers != list(range(1, len(numbers) + 1)):
        out.append((steps[0]["line"], "steps are numbered 1, 2, 3 … in order — found " + ", ".join(map(str, numbers))))
    if len(steps) > limit:
        out.append((steps[0]["line"], f"{len(steps)} steps, over `slices.steps.max` ({limit}) — /spry:slice "
                                      f"splits the story into more slices"))
    if item.state not in ("open", "closed"):
        return out
    for s in steps:
        if s["covers"] is None:
            out.append((s["line"], f"step {s['n'] or '?'} has no `Covers:` line — the criteria it covers, or `—` "
                                   f"for a step that only prepares"))
    covers = item.fm.get("covers") if isinstance(item.fm.get("covers"), list) else []
    for s in steps:
        for ac in s["covers"] or []:
            if ac not in covers:
                out.append((s["line"], f"step {s['n'] or '?'} covers {ac}, which the slice's `covers` does not list"))
    if all(s["covers"] is not None for s in steps):
        named = {ac for s in steps for ac in s["covers"]}
        for ac in covers:
            if ac not in named:
                out.append((steps[0]["line"], f"the slice covers {ac}, but no step does"))
    return out


def step_base(project: Project, base: str | None = None) -> str:
    if base:
        return base
    remote = f"{REMOTE}/{main_branch(project)}"
    found = git(project.root, "rev-parse", "--verify", "--quiet", f"{remote}^{{commit}}").returncode == 0
    return remote if found else main_branch(project)


def step_commits(project: Project, item: Item, base: str, head: str = "HEAD") -> list:
    """[{sha, subject, kind, step}] — the branch's own commits since it left `base`, oldest first;
    commits merged in from the main branch left out. `kind`: `step` (its `Step:` trailer names this
    slice), `fixup` (`fixup!` and the like, folded in before the gate), `docs` (only `checks.docs`
    changed) or `stray` (code without a trailer)."""
    fork = git(project.root, "merge-base", base, head).stdout.strip() or base
    span = ("--first-parent", "--no-merges", "--reverse", f"{fork}..{head}")
    log = git(project.root, "log", *span, "--format=%H%x1f%s%x1f%(trailers:key=Step,valueonly,separator=%x1d)%x1e")
    names = git(project.root, "log", *span, "--format=%x1e%H", "--name-only", "--no-renames", "--relative")
    if log.returncode != 0 or names.returncode != 0:
        raise PlanError(f"cannot read the branch's commits since {base}: {last_line(log) or last_line(names)}")
    paths = {}
    for chunk in names.stdout.split("\x1e"):
        head, _, rest = chunk.strip("\n").partition("\n")
        if head:
            paths[head.strip()] = [p for p in rest.split("\n") if p.strip()]
    out = []
    for record in log.stdout.split("\x1e"):
        if not record.strip():
            continue
        sha, subject, trailer = (record.strip("\n").split("\x1f") + ["", ""])[:3]
        step, kind = None, "stray"
        marks = [t.strip() for t in trailer.split("\x1d") if t.strip()]
        ours = [m for m in marks if m.partition("/")[0] == item.id and m.partition("/")[2].isdigit()]
        if subject.startswith(FIXUP_SUBJECT):
            kind = "fixup"
        elif ours:
            kind, step = "step", int(ours[0].partition("/")[2])
        elif documents_only(project, paths.get(sha, [])):
            kind = "docs"
        out.append({"sha": sha, "subject": subject, "kind": kind, "step": step})
    return out


def step_state(project: Project, item: Item, base: str, head: str = "HEAD") -> dict:
    """The steps of a slice against its commits: what is done, what comes next, what is wrong."""
    steps = [s for s in slice_steps(item.text) if s["n"]]
    commits = step_commits(project, item, base, head)
    done = [c for c in commits if c["kind"] == "step"]
    wrong, seen = [], {}
    for c in done:
        if c["step"] in seen:
            wrong.append(f"step {c['step']} committed twice ({seen[c['step']][:7]}, {c['sha'][:7]}) — one commit "
                         f"per step: fold the second into the first")
        seen.setdefault(c["step"], c["sha"])
    numbers = [c["step"] for c in done]
    if not wrong and numbers != list(range(1, len(numbers) + 1)):
        wrong.append("steps committed out of order: " + ", ".join(map(str, numbers)) + " — each step after the one before")
    for c in done:
        if c["step"] > len(steps):
            wrong.append(f"{c['sha'][:7]} says step {c['step']}, but the work order has {len(steps)}")
    stray = [c for c in commits if c["kind"] == "stray"]
    for c in stray:
        wrong.append(f"{c['sha'][:7]} \"{c['subject']}\" changes code without a `Step:` trailer — fold it into its "
                     f"step's commit; `spry.py step {item.id} --commit` makes each step's commit")
    return {"steps": steps, "commits": commits, "done": done, "wrong": wrong,
            "fixups": [c for c in commits if c["kind"] == "fixup"],
            "next": len(numbers) + 1 if numbers == list(range(1, len(numbers) + 1)) else None}


def generated_list(project: Project) -> list:
    """`checks.generated`: files a command writes — a client, a schema dump, a lock file. Their lines
    are counted apart, so a size reads as what a person wrote, and a reviewer's diff leaves them out."""
    given = (project.config.get("checks") or {}).get("generated") or []
    if not isinstance(given, list) or not all(isinstance(g, str) for g in given):
        raise SystemExit("spry.config.json: checks.generated is a list of globs")
    return given


def generated_globs(project: Project) -> list:
    return [glob_regex(g) for g in generated_list(project)]


def generated_pathspec(project: Project) -> list:
    """The pathspec that leaves `checks.generated` out of a `git diff` — a reviewer reads what a person
    wrote; a generated file's own `--check` proves it matches its source. Empty with none set. Git's
    `glob` magic reads `*`, `**/` and `?` as spry does."""
    given = generated_list(project)
    return ["--", ":/", *(f":(exclude,glob){g}" for g in given)] if given else []


def generated_left_out(project: Project, span: str) -> str | None:
    """The line under a reviewer's diff that names what it left out, or None when nothing was."""
    if not generated_list(project):
        return None
    done = git(project.root, "diff", "--numstat", "--no-renames", "--relative", span)
    generated = generated_globs(project)
    files = lines = 0
    for row in (done.stdout if done.returncode == 0 else "").split("\n"):
        parts = row.split("\t")
        if len(parts) == 3 and any(g.match(parts[2]) for g in generated):
            files += 1
            lines += int(parts[0]) + int(parts[1]) if parts[0].isdigit() and parts[1].isdigit() else 0
    if not files:
        return None
    return (f"generated (`checks.generated`), left out of the diff: {files} file{'s' if files != 1 else ''}, "
            f"{lines} lines — `git diff {span} -- <path>` reads one")


def numstat_lines(text: str, generated: list, skip=None) -> tuple:
    """(lines changed, of generated files) from `git --numstat` output; `skip(path)` leaves a file out."""
    lines = made = 0
    for row in text.split("\n"):
        parts = row.split("\t")
        if len(parts) != 3 or not (parts[0].isdigit() and parts[1].isdigit()):
            continue
        if any(g.match(parts[2]) for g in generated):
            made += int(parts[0]) + int(parts[1])
        elif not (skip and skip(parts[2])):
            lines += int(parts[0]) + int(parts[1])
    return lines, made


def code_lines(project: Project, base: str) -> tuple:
    """(lines, generated lines) added and removed since the branch left `base`: `lines` outside
    `checks.docs` and `checks.generated`, `generated` in the files `checks.generated` names."""
    return span_lines(project, f"{fork_point(project, base)}..HEAD")


def span_lines(project: Project, span: str) -> tuple:
    """`code_lines` for any diff span: a branch, or one step's commit (`<sha>^..<sha>`)."""
    done = git(project.root, "diff", "--numstat", "--no-renames", "--relative", span)
    return numstat_lines(done.stdout if done.returncode == 0 else "", generated_globs(project),
                         lambda path: documents_only(project, [path]))


def step_size_line(project: Project, k: int, sha: str) -> str | None:
    """The warning for one step's commit over `slices.steps.step_lines`; None under it, or with it off."""
    limit = steps_config(project)["step_lines"]
    if not limit:
        return None
    lines, made = span_lines(project, f"{sha}^..{sha}")
    if lines <= limit:
        return None
    aside = f" ({made} generated, not counted)" if made else ""
    return f"step {k}: {lines} lines of code changed{aside}, over `slices.steps.step_lines` ({limit})"


def step_merge_lines(project: Project, item: Item, base: str) -> list:
    """`merge-check`'s lines for a slice built in steps: every step one commit, in order, nothing
    left to fold in, and the size a person accepts when it is over the cap."""
    try:
        state = step_state(project, item, base)
    except PlanError as e:
        return [("block", f"steps: {e}")]
    out = [("block", "steps: " + w) for w in state["wrong"]]
    have = {c["step"] for c in state["done"]}
    missing = [s for s in state["steps"] if s["n"] not in have]
    for s in missing:
        out.append(("block", f"steps: step {s['n']} \"{s['title']}\" has no commit — `spry.py step {item.id} --commit`"))
    if state["fixups"]:
        out.append(("block", f"steps: {len(state['fixups'])} fixup commit{'s' if len(state['fixups']) != 1 else ''} "
                             f"not folded in — `spry.py step {item.id} --squash`, then the gate"))
    if not out:
        out.append(("ok", f"steps: all {len(state['steps'])} committed, one commit each, in order"))
    for c in state["done"]:
        over = step_size_line(project, c["step"], c["sha"])
        if over:
            out.append(("warn", f"steps: {over} — a person accepts the size at the merge, or the step is split"))
    (lines, made), limit = code_lines(project, base), steps_config(project)["max_lines"]
    aside = f" ({made} generated, not counted)" if made else ""
    if limit and lines > limit:
        out.append(("warn", f"steps: {lines} lines of code changed{aside}, over `slices.steps.max_lines` ({limit}) — a "
                            f"person accepts the size at the merge, or it is split"))
    elif made:
        out.append(("ok", f"steps: {lines} lines of code changed{aside}"))
    return out


def step_slice_here(project: Project) -> Item | None:
    """The slice this branch builds, when it is built in steps."""
    branch = current_branch(project)
    if not branch or branch in ("HEAD", main_branch(project)):
        return None
    found = [s for s in project.of_type("slice") if branch in (branch_of(s), slice_branch(s))]
    return found[0] if len(found) == 1 and slice_steps(found[0].text) else None


def step_warnings(project: Project, base: str) -> None:
    """`check --base`: a code commit without a trailer, or steps out of order, on a steps branch."""
    item = step_slice_here(project)
    if item is None:
        return
    try:
        state = step_state(project, item, base)
    except PlanError:
        return
    for w in state["wrong"]:
        project.problem(item.doc, 1, "steps: " + w, "warning")


def step_ranges(project: Project, item: Item, base: str, head: str = "HEAD") -> list:
    """[(step, sha, title, covers)] for each step committed, for a review one step at a time."""
    state = step_state(project, item, base, head)
    by_n = {s["n"]: s for s in state["steps"]}
    return [(c["step"], c["sha"], by_n.get(c["step"], {}).get("title", "?"), by_n.get(c["step"], {}).get("covers") or [])
            for c in state["done"]]


def step_head(project: Project, item: Item, head: str | None) -> str | None:
    """Where the slice's commits are: `head` as given; HEAD on the slice's branch; else the branch on
    the remote — a reviewer never checks the branch out. None when it cannot be found."""
    if head:
        return head
    if current_branch(project) in (branch_of(item), slice_branch(item)):
        return "HEAD"
    for name in (branch_of(item), slice_branch(item)):
        ref = f"{REMOTE}/{name}"
        if name and git(project.root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").returncode == 0:
            return ref
    return None


def step_command(project: Project, slice_id: str, base: str | None, commit: bool, ranges: bool,
                 squash: bool, say=print, head: str | None = None) -> int:
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    on_branch = current_branch(project) in (branch_of(item), slice_branch(item))
    if ranges:
        head = step_head(project, item, head)
        if head is None:
            say(f"cannot find {item.id}'s branch here or on {REMOTE} — `git fetch {REMOTE}`, or pass --head <ref>")
            return 1
        if head != "HEAD":  # the slice as the branch has it: the work order there may differ from this tree's
            there = git(project.root, "show", f"{head}:./{project.rel(item.doc)}")
            if there.returncode == 0:
                item = replace(item, text=there.stdout)
    elif head:
        say("--head goes with --ranges; --commit and --squash work on the slice's branch, checked out")
        return 1
    elif (commit or squash) and not on_branch:
        say(f"this is not {item.id}'s branch (`{slice_branch(item)}`)")
        return 1
    head = head or "HEAD"
    if not slice_steps(item.text):
        say(f"{item.id} has no `### Steps` — a work order written before slices had steps: it is one step, committed by hand "
            "and read by one reviewer")
        return 1
    base = step_base(project, base)
    try:
        state = step_state(project, item, base, head)
    except PlanError as e:
        say(str(e))
        return 2
    total = len(state["steps"])
    if ranges:
        fork = git(project.root, "merge-base", base, head).stdout.strip() or base
        tip = git(project.root, "rev-parse", "--short=12", head).stdout.strip() or head
        # Each range leaves `checks.generated` out, as `brief --diff` does; the last line says what.
        spec = "".join(" " + shlex.quote(a) if a != "--" else " --" for a in generated_pathspec(project))
        left = generated_left_out(project, f"{fork[:12]}..{tip}")
        if total == 1 and state["done"]:
            say(f"one step · one reviewer reads the whole diff · git diff {fork[:12]} {tip}{spec} · {state['steps'][0]['title']}")
            if left:
                say(left)
            return 0
        lit = light(project, item, base, head)
        if lit is not None and lit[0]:
            say(f"light · one reviewer reads the whole diff · git diff {fork[:12]} {tip}{spec} · {lit[1]}")
            if left:
                say(left)
            return 0
        if lit is not None:
            say(f"not light: {lit[1]} — a reviewer for each step and one for the seams; no design review was done, "
                "so the seams reviewer also runs the checks of slicing.md *Plan* step 4")
        for n, sha, title, covers in step_ranges(project, item, base, head):
            say(f"step {n} · git diff {sha[:12]}^ {sha[:12]}{spec} · {title} · " + (", ".join(covers) or "—"))
        if not state["done"]:
            say(f"no step committed yet on {head}")
        say(f"seams · git diff {fork[:12]} {tip}{spec}")
        if left:
            say(left)
        return 0
    if squash:
        if not state["fixups"]:
            say("nothing to fold in: no fixup commits")
            return 0
        if git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
            say("commit or stash the working tree first — the rebase needs it clean")
            return 1
        done = git(project.root, "-c", "sequence.editor=:", "rebase", "-i", "--autosquash", fork_point(project, base),
                   env={**os.environ, "GIT_EDITOR": ":"})
        if done.returncode != 0:
            git(project.root, "rebase", "--abort")
            merged = git(project.root, "rev-list", "--merges", f"{fork_point(project, base)}..HEAD").stdout.strip()
            hint = (f"the branch merged {base} in: rebase onto it instead (`git rebase {base}`), then --squash again"
                    if merged else "fold the fixups in by hand")
            say(f"the rebase stopped, so it was undone — {last_line(done)}; {hint}")
            return 1
        say(f"folded {len(state['fixups'])} fixup commit{'s' if len(state['fixups']) != 1 else ''} into their steps")
        return 0
    for w in state["wrong"]:
        say("✗ " + w)
    if state["wrong"]:
        return 1
    k = state["next"]
    if k > total:
        say(f"{item.id}: all {total} steps committed — /spry:slice-close is next")
        return 1 if commit else 0
    step = state["steps"][k - 1]
    if not commit:
        say(f"{item.id} · step {k} of {total}: {step['title']}")
        say("Covers: " + (", ".join(step["covers"] or []) or "—"))
        for line in step["plan"]:
            say(line)
        say(f"Build it, then `spry.py step {item.id} --commit`: the fast checks"
            + (", the test files the step touched," if step_tests_on(project) else "")
            + (" the tests related to its code," if step_related_on(project) else "") + " then the step's commit.")
        return 0
    paths = step_paths(project)
    if not paths:
        say(f"nothing changed — build step {k} first")
        return 1
    if documents_only(project, paths):
        say(f"only documents changed — step {k} changes code; commit documents as usual")
        return 1
    try:
        files, left = step_tests(project, paths)
    except PlanError as e:
        say(f"step {k} not committed: `slices.steps.tests` is on, but {e}")
        return 2
    try:
        related, sources = step_related(project, paths)
    except PlanError as e:
        say(f"step {k} not committed: `slices.steps.related` is set, but {e}")
        return 2
    if files:
        say(f"– the step's tests: {', '.join(files)}")
    if left:
        say(f"– left to the gate, no falsify runner takes them: {', '.join(left)}")
    if related:
        say(f"– the tests related to {len(sources)} source file{'s' if len(sources) != 1 else ''} (`slices.steps.related`)")
    step_fix_first(project, paths, say)
    said = []
    code = gate(project, fast=True, say=lambda line: (said.append(line), say(line))[1], step_tests=files, related=related)
    if code and step_fix(project, paths, said, say):
        # Only what a `fix` can mend was red, and it changed files: the checks answer for the result.
        said.clear()
        code = gate(project, fast=True, say=lambda line: (said.append(line), say(line))[1], step_tests=files, related=related)
    if code:
        if any(line.startswith("✗ " + STEP_TESTS) for line in said):
            named = (gate_failure(project) or {}).get("files") or files
            say(f"step {k} not committed: its tests are red — {', '.join(named)}")
        elif any(line.startswith("✗ " + STEP_RELATED) for line in said):
            named = (gate_failure(project) or {}).get("files") or []
            say(f"step {k} not committed: tests related to its code are red"
                + (f" — {', '.join(named)}" if named else f" — {GATE_LOG}"))
        else:
            say(f"step {k} not committed: the fast checks are red")
        claim_touch(project)
        return code
    added = git(project.root, "add", "-A", "--", ".")
    made = git(project.root, "commit", "-q", "-m", f"{item.id} step {k}: {step['title']}", "-m", f"Step: {item.id}/{k}") \
        if added.returncode == 0 else added
    if made.returncode != 0:
        say(f"git commit failed — {last_line(made)}")
        return 1
    sha = git(project.root, "rev-parse", "--short", "HEAD").stdout.strip()
    after = f"step {k + 1}: `spry.py step {item.id}`" if k < total else "/spry:slice-close"
    say(f"committed step {k} of {total} as {sha} — next, {after}")
    over = step_size_line(project, k, sha)
    if over:
        say(f"! {over} — split it before the next step (`git reset --soft HEAD^`), or a person accepts it at the merge")
    claim_touch(project)
    stop = context_stop(project, f"/spry:slice-build {item.id}") if k < total else None
    if stop:
        # The step is committed, so nothing is lost: the next session starts at step k + 1 from the commits.
        say(f"! {stop} — `spry.py step {item.id}` there names step {k + 1}")
    return 0


# ---------------------------------------------------------------- commands

def args_publish(p):
    p.add_argument("slice")
    p.add_argument("stage", choices=("open", "review", "ready"))
    p.add_argument("--owner", help="open: who builds it, a team.members name or login (default: nobody yet — `take` sets it)")
    p.add_argument("--build", action="store_true", help="open: you build it next, in this session (`slice-open`)")


def cmd_publish(project, args) -> int:
    return publish(project, args.slice, args.stage, args.owner, build=args.build)


command("publish", "a slice's PR bookkeeping: open (commit, push, draft PR), review (push, body), ready (close, gate, ready)",
        args_publish, cmd_publish)


def args_take(p):
    p.add_argument("slice")
    p.add_argument("--for", dest="part", choices=("build", "close"), default="build")
    p.add_argument("--force", action="store_true", help="take it over from whoever holds it — only on the person's yes")
    p.add_argument("--owner", default="", help="who takes it: a team.members name or login (default: the person git names)")


def cmd_take(project, args) -> int:
    return take(project, args.slice, args.part, args.force, args.owner)


command("take", "hold a slice's next stage: build (owner) or close (closed_by) — commits and pushes the claim",
        args_take, cmd_take)


def args_run(p):
    p.add_argument("slice")
    p.add_argument("--answer", metavar="TEXT", help="your answer to the session that stopped with a question; the run goes on from there")
    p.add_argument("--dry-run", action="store_true", help="say which phase is next and the command it would start")


def cmd_run(project, args) -> int:
    return run_slice(project, args.slice, args.answer, args.dry_run)


command("run", "plan, build and close a slice, each in a fresh headless session; stops when one needs you, and before the merge",
        args_run, cmd_run)


def args_step(p):
    p.add_argument("slice")
    p.add_argument("--commit", action="store_true", help="run `gate --fast` — and, with `slices.steps.tests`, the test files the step touched — then commit the step with its `Step:` trailer")
    p.add_argument("--ranges", action="store_true", help="each committed step's diff, and the whole one, for the review")
    p.add_argument("--squash", action="store_true", help="fold `fixup!` commits into their steps")
    p.add_argument("--base", help="the ref the branch merges into (default origin/<main>)")
    p.add_argument("--head", help="with --ranges: where the slice's commits are (default HEAD on its branch, "
                                  "else origin/<branch>)")


def cmd_step(project, args) -> int:
    return step_command(project, args.slice, args.base, args.commit, args.ranges, args.squash, head=args.head)


command("step", "a slice's next step, or --commit it after the fast checks", args_step, cmd_step)
# module: gate.py
# ---------------------------------------------------------------- gate

def code_fingerprint(project: Project, base: str | None = None):
    """A hash of every file a test result can depend on — tracked and untracked, minus `checks.docs`.
    None outside git, so the gate always runs there."""
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    staged = git(project.root, "ls-files", "-s", "--", ".")
    dirty = git(project.root, "ls-files", "-m", "-o", "--exclude-standard", "--", ".")
    if staged.returncode != 0 or dirty.returncode != 0:
        return None
    changed = {line for line in dirty.stdout.split("\n") if line}
    entries = {}
    for line in staged.stdout.split("\n"):
        meta, _, path = line.partition("\t")
        if path and path not in changed:
            entries[path] = meta.split()[1]
    for path in changed:
        full = os.path.join(project.root, path)
        try:
            with open(native(full), "rb") as handle:
                entries[path] = hashlib.sha1(handle.read()).hexdigest()
        except OSError:
            entries[path] = "deleted"
    digest = hashlib.sha256()
    for path in sorted(entries):
        # Untracked output a run leaves behind (`__pycache__`, `coverage`, `.spry/green` itself) is not code.
        if path in changed and SKIP_DIRS.intersection(path.split("/")[:-1]):
            continue
        if not any(g.match(path) for g in docs):
            digest.update(f"{path} {entries[path]}\n".encode())
    return digest.hexdigest()


def named_commands(entries, key: str, prefix: str = "") -> list:
    """[(name, command, key)] from a config list of commands, each a string or {"name", "run"}."""
    out = []
    for n, entry in enumerate(entries or [], 1):
        name, command = (entry.get("name"), entry.get("run")) if isinstance(entry, dict) else (None, entry)
        command = str(command or "")
        out.append((prefix + (name or (command.split()[0] if command.split() else f"check {n}")), command, key))
    return out


STEP_TESTS = "step tests"
STEP_RELATED = "related tests"
# The test steps whose files the runner chooses, not spry: their files go in the step log (CH-103).
PICKED_STEPS = ("affected tests", STEP_RELATED)


def step_estimates(project: Project, names: list) -> dict:
    """{step name: seconds} — the median of the last five green runs of each of `names` in the step
    log (§17). Steps that run given files (the changed tests, a step's tests) vary with the files, so
    they get none; nor does a step never timed green."""
    wanted = {n for n in names if not n.startswith(("changed tests", STEP_TESTS, STEP_RELATED))}
    times = {}
    for row in reversed(pace_steps(project)):
        if row.get("command") != "gate" or not isinstance(row.get("steps"), list):
            continue
        for step in row["steps"]:
            if (isinstance(step, list) and len(step) == 3 and step[0] in wanted and step[2] is True
                    and isinstance(step[1], (int, float)) and len(times.setdefault(step[0], [])) < 5):
                times[step[0]].append(float(step[1]))
        if wanted and all(len(times.get(n, [])) == 5 for n in wanted):
            break
    def median(values):
        v, m = sorted(values), len(values) // 2
        return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2
    return {n: median(t) for n, t in times.items() if t}


def parse_span(text: str) -> float:
    """Seconds in `30m`, `1h`, `1h30m`, `90s`; a bare number is minutes."""
    found = re.fullmatch(r"\s*(?:(\d+)\s*h)?\s*(?:(\d+)\s*m)?\s*(?:(\d+)\s*s)?\s*", text or "")
    if text and text.strip().isdigit():
        return int(text) * 60.0
    if not found or not any(found.groups()):
        raise PlanError(f"--for {text}: a time such as 30m, 1h or 1h30m")
    h, m, sec = (int(g or 0) for g in found.groups())
    return h * 3600.0 + m * 60 + sec


def duration(seconds: float) -> str:
    """`42s`, `3m40s`, `1h05m` — a duration as a person reads it."""
    s = max(0, round(seconds))
    return f"{s}s" if s < 60 else f"{s // 60}m{s % 60:02d}s" if s < 3600 else f"{s // 3600}h{s % 3600 // 60:02d}m"


def gate_steps(project: Project, fast: bool = False, changed_tests: list | None = None,
               label: str = "changed tests", related: str | None = None) -> list:
    """[(name, command, cwd)] — fast checks cheapest first, then, unless `fast`, the affected tests —
    or, given `changed_tests`, those files through their falsify runners — then `tests.always`.
    `fast` with `changed_tests` is a step's commit (§15): the fast checks, then the step's own tests,
    then, given `related`, the tests the project's runner relates to the step's source files."""
    tests = project.config.get("tests", {})
    steps = named_commands(project.config.get("checks", {}).get("fast"), "checks.fast")
    if not fast and changed_tests is None:
        steps.append(("affected tests", str(tests.get("affected") or ""), "tests.affected"))
    if not fast:
        steps += named_commands(tests.get("always"), "tests.always", "always: ")
    for name, command, key in steps:
        if not command.strip() or re.search(r"<[a-z][a-z ,/-]*>", command):
            raise SystemExit(f"spry.config.json: `{name}` has no command yet — set {key}")
    steps = [(name, command, project.root) for name, command, _key in steps]
    if changed_tests:
        at = len(steps) - (0 if fast else len(tests.get("always") or []))
        table = runners(project)
        steps[at:at] = [(f"{label}{'' if cwd == project.root else ' in ' + os.path.relpath(cwd, project.root).replace(os.sep, '/')}",
                         runner_command(project, table[index], cwd, files), cwd)
                        for (index, cwd), files in group_files(project, changed_tests).items()]
    if related:
        steps.append((STEP_RELATED, related, project.root))
    return steps


DEFAULT_RETRY_WHEN = default("tests.retry_when")
# Output of a run that broke from the machine, not the code: a rerun is what it needs.
LOAD_FAILURE = default("tests.load_when")
GATE_LOG = ".spry/gate/last.log"
GATE_FIRST = ".spry/gate/first.log"  # the first red since the last green, kept while reruns write last.log
GATE_KEEP_GOING = ("fast", "all", "off")
PICKED_KEPT = 30   # a step-log line stays short: the slowest files a test step ran


def package_dirs(project: Project) -> dict:
    """{package name: its folder from the root}, from every stack module that knows its manifests."""
    if getattr(project, "_package_dirs", None) is None:
        found = {}
        for m in STACK_MODULES:
            for name, folder in (m.package_dirs(project) if m.package_dirs else {}).items():
                found.setdefault(name, folder.replace(os.sep, "/"))
        project._package_dirs = found
    return project._package_dirs


def dirs_for(project: Project, output: str) -> dict:
    """The package folders, when a task runner's prefix is in the output; else nothing to look up."""
    return package_dirs(project) if any(TASK_LINE.match(line) for line in ANSI.sub("", output).split("\n")) else {}


def qualified(name: str, line: str, dirs: dict) -> str:
    """A path a task printed is its package's: `@pulse/ui:test: … src/a.test.ts` is `packages/ui/src/a.test.ts`,
    so namesakes in other packages stay apart."""
    m = TASK_LINE.match(line) if dirs else None
    folder = dirs.get(m.group(1)) if m else None
    if not folder or name.startswith((folder + "/", "/")):
        return name
    return folder + "/" + name


def ran_files(output: str, dirs: dict | None = None) -> dict:
    """{test file: seconds, or None when the runner printed none} — every file a runner's output
    says it ran. What `pace` counts as the files the affected tests picked (§17)."""
    found = {}
    for line in ANSI.sub("", output).split("\n"):
        for pattern in RAN_FILE:
            m = pattern.search(line)
            if not m:
                continue
            name = qualified(m.group(1).replace("\\", "/"), line, dirs or {})
            seconds = None
            if m.lastindex and m.lastindex >= 3 and m.group(2):
                seconds = float(m.group(2)) / (1000 if m.group(3) == "ms" else 1)
            if found.get(name) is None or seconds is not None:
                found[name] = seconds if seconds is None else round(max(seconds, found.get(name) or 0), 1)
            break
    return found


def picked(output: str, dirs: dict | None = None) -> dict:
    """What a gate's step-log line keeps of the files a test step ran: how many, and the
    `PICKED_KEPT` slowest as [path, seconds or None]."""
    files = ran_files(output, dirs)
    top = sorted(files.items(), key=lambda kv: (kv[1] is None, -(kv[1] or 0), kv[0]))[:PICKED_KEPT]
    return {"n": len(files), "top": [[name, seconds] for name, seconds in top]}


def failing_files(output: str, dirs: dict | None = None) -> list:
    """The test files a runner's output names as failed, as it printed them — with a task's package
    folder in front, given `dirs` — in order."""
    found = []
    for line in ANSI.sub("", output).split("\n"):
        for pattern in FAILING_FILE:
            m = pattern.search(line)
            name = qualified(m.group(1).replace("\\", "/"), line, dirs or {}) if m else None
            if name and name not in found:
                found.append(name)
    return found


GATE_RULES_KEPT = 12   # a step-log line stays short: the rules a red check named most


def gate_rules(output: str) -> dict:
    """{rule: times} a failed check's output names, the most frequent first. Empty when its lines name
    none — a formatter lists files, not rules."""
    found = {}
    for line in ANSI.sub("", output).split("\n"):
        for pattern in GATE_RULES:
            m = pattern.search(line)
            if m:
                found[m.group(1)] = found.get(m.group(1), 0) + 1
                break
    return dict(sorted(found.items(), key=lambda kv: (-kv[1], kv[0]))[:GATE_RULES_KEPT])


def gate_pointer(steps: list, files: list, first: bool = False) -> str:
    """The last line of a red gate, so that even `| tail -1` says where the cause is; `first`, when an
    earlier red on the way here kept its own output."""
    named = f" — failing: {', '.join(files[:3])}{f' (+{len(files) - 3} more)' if len(files) > 3 else ''}" if files else ""
    return f"✗ {', '.join(steps)}{named} · full output {GATE_LOG}" + (f", the first red's {GATE_FIRST}" if first else "")


def gate_dir(project: Project) -> str:
    return os.path.join(project.root, ".spry", "gate")


def gate_failure(project: Project):
    """What the last red gate left in this checkout, or None."""
    try:
        record = json.loads(read(os.path.join(gate_dir(project), "last.json")))
    except (OSError, ValueError):
        return None
    return record if isinstance(record, dict) else None


def record_gate_failure(project: Project, failed: list, fingerprint: str, fast: bool, load: re.Pattern,
                        keep_files: list | None = None, files: list | None = None) -> None:
    """The full output of every failed step in `.spry/gate/last.log`, and what a rerun needs in `last.json`
    (`files`, when given, are the test files still failing). The first red since the last green is kept
    in `first.log` too (CH-177): a rerun that fails another way, or a flaky test, never loses the
    output that started it. Never fails the gate."""
    output = "\n".join(o for _n, _c, o in failed)
    files = files or failing_files(output, dirs_for(project, output)) or keep_files or []
    try:
        os.makedirs(native(gate_dir(project)), exist_ok=True)
        log = "".join(f"== {name} · {command}\n{out.rstrip()}\n\n" for name, command, out in failed)
        write(os.path.join(gate_dir(project), "last.log"), log)
        if first_red_branch(project) != current_branch(project):   # none yet, or another branch's
            write(os.path.join(project.root, GATE_FIRST), f"# the first red since the last green on "
                  f"{current_branch(project)}, {time.strftime('%Y-%m-%d %H:%M')}{' (fast gate)' if fast else ''}\n\n{log}")
        write(os.path.join(gate_dir(project), "last.json"),
              json.dumps({"code": fingerprint, "at": time.strftime("%Y-%m-%d %H:%M"), "fast": fast,
                          "steps": [n for n, _c, _o in failed], "commands": [c for _n, c, _o in failed], "files": files,
                          "load": bool(load.search(ANSI.sub("", output)))}) + "\n")
    except OSError:
        pass


def current_branch(project: Project) -> str:
    return git(project.root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()


def first_red_branch(project: Project) -> str | None:
    """The branch `first.log` was written on, or None without one: a checkout outlives a slice, so a red
    on the next branch starts its own."""
    try:
        head = read(os.path.join(project.root, GATE_FIRST)).split("\n", 1)[0]
    except OSError:
        return None
    found = re.match(r"# the first red since the last green on (\S+),", head)
    return found.group(1) if found else ""


def first_red_kept(project: Project) -> bool:
    """`first.log`, of this branch, holds another run's output than `last.log`: a red came before this one."""
    try:
        return (first_red_branch(project) == current_branch(project)
                and read(os.path.join(project.root, GATE_FIRST)).split("\n\n", 1)[-1] != read(os.path.join(project.root, GATE_LOG)))
    except OSError:
        return False


def clear_gate_failure(project: Project, ran: set | None = None) -> None:
    """A pass forgets the red it follows — all of it, or, for a fast pass, only the steps it ran."""
    last = gate_failure(project)
    if ran is None:   # a full green: the first red it follows goes too, whatever else is left
        with contextlib.suppress(OSError):
            os.remove(native(os.path.join(project.root, GATE_FIRST)))
    if last is None or (ran is not None and not set(last.get("steps") or ()) <= ran):
        return
    for name in ("last.json", "last.log"):
        try:
            os.remove(native(os.path.join(gate_dir(project), name)))
        except OSError:
            pass


def gate_load(project: Project) -> re.Pattern:
    """Output that says the machine, not the code, broke a run: `tests.retry_when` (timeouts) and
    `tests.load_when`, which replaces the built-in list of other signs."""
    tests = project.config.get("tests", {})
    return re.compile((tests.get("retry_when") or DEFAULT_RETRY_WHEN) + "|" + (tests.get("load_when") or LOAD_FAILURE), re.I)


def red_steps(last: dict) -> list:
    """[(step, command)] a red gate left that nothing has since cleared."""
    commands = list(last.get("commands") or [])
    commands += [None] * (len(last.get("steps") or []) - len(commands))
    return [(n, c) for n, c in zip(last.get("steps") or [], commands) if n not in (last.get("cleared") or [])]


def gate_keep_going(project: Project) -> str:
    keep = str((project.config.get("gate") or {}).get("keep_going") or default("gate.keep_going"))
    if keep not in GATE_KEEP_GOING:
        raise SystemExit(f"spry.config.json: gate.keep_going is `{keep}` — use one of {', '.join(GATE_KEEP_GOING)}")
    return keep


def gate(project: Project, force: bool = False, say=print, fast: bool = False, full: bool = False,
         failed: bool = False, step_tests: list | None = None, related: str | None = None, pull: bool = False) -> int:
    """The gate, timed into the step log (§17). `pull`: a full gate pulls in the main branch first
    (`pull_main`) — the command does, unless `--no-pull`; the gate on a PR's head standing in for CI
    (`merge-ready`'s, merging.md step 1's) tests that exact commit."""
    started, seen = time.time(), {"steps": []}
    if failed:
        code = rerun_failed(project, say, seen)
        pace_log(project, "gate", time.time() - started - seen.get("waited", 0), ok=code == 0, fast=True,
                 failed=True, **seen)
        claim_touch(project)
        return code
    if pull and not fast and not step_tests:
        pulled = pull_main(project, say)
        if pulled == "conflict":
            return 1
        if pulled:
            seen["pulled"] = True   # pace: a rebase the gate did before it ran, not one the merge sent back
    if not fast:   # the fork point, so pace can tell a gate after a rebase from one after the slice's own change
        fork = git(project.root, "merge-base", f"{REMOTE}/{main_branch(project)}", "HEAD")
        if fork.returncode == 0 and fork.stdout.strip():
            seen["base"] = fork.stdout.strip()[:12]
    code = run_gate(project, force, say, fast, full, seen, step_tests, related)
    # A wait for the lock is another run's time: `waited` records it, `seconds` leaves it out.
    pace_log(project, "gate", time.time() - started - seen.get("waited", 0), ok=code == 0, fast=fast, full=full,
             force=force, **seen)
    claim_touch(project)
    return code


def known_test_files(project: Project) -> list:
    """Every test file git knows of or would add, from the root."""
    tracked = git(project.root, "ls-files", "--", ".").stdout.split("\n")
    tracked += git(project.root, "ls-files", "-o", "--exclude-standard", "--", ".").stdout.split("\n")
    return sorted({p for p in tracked if p and any(g.match(p) for g in project._test_globs())})


def run_test_files(project: Project, groups: dict, say, steps: list, label: str = "failed files") -> list:
    """Run test files through their falsify runners, one run per runner and folder (`group_files`),
    taking no lock (the caller holds it). A run fails on its exit code, on saying it ran no test, or
    when it names the files it ran and leaves one of its own out — a runner that matched nothing
    passes nothing. Returns the runs that failed as (label, command, output, the files still failing:
    those of its own it names, or all of them)."""
    table, failed = runners(project), []
    for (index, cwd), group in groups.items():
        command = runner_command(project, table[index], cwd, group)
        name = f"{label}{'' if cwd == project.root else ' in ' + os.path.relpath(cwd, project.root).replace(os.sep, '/')}"
        started = time.time()
        done = subprocess.run(**shell(command), cwd=cwd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        output = done.stdout + done.stderr
        ran = ran_files(output)
        missed = [f for f in group if ran and not any(f == r or f.endswith("/" + r) for r in ran)]
        empty = any(NO_TESTS.search(line) for line in ANSI.sub("", output).split("\n"))
        ok = done.returncode == 0 and not missed and not empty
        say(f"{'✓' if ok else '✗'} {name} · {time.time() - started:.1f}s"
            + (f" — it ran no test of {', '.join(missed)}" if done.returncode == 0 and missed else "")
            + (" — it ran no test" if done.returncode == 0 and empty else ""))
        steps.append([name, round(time.time() - started, 1), ok])
        if not ok:
            say("\n".join("  " + line for line in output.rstrip().split("\n")[-40:]))
            named = failing_files(output)
            still = [f for f in group if any(f == n or f.endswith("/" + n) for n in named)] if done.returncode else missed
            failed.append((name, command, output, still or group))
    return failed


RETRY_MAX = default("tests.retry_max")
MORE_THAN_ONE_PASS = re.compile(r"&&|\|\||(?<!\\);|\n")


def summary_count(lines: list) -> int | None:
    """The failed test files the runs' summaries count, or None when no summary counts any."""
    counts = [int(m.group(1)) for line in lines for pattern in SUMMARIES if (m := pattern.search(line))]
    return sum(counts) if counts else None


def rerun_plan(project: Project, command: str, cwd: str, output: str) -> tuple:
    """`tests.retry_files`: ([test files from the root], "") when a red affected run provably finished
    and named every file that failed, so rerunning only those reruns all that failed; else
    ([], why not), and the gate takes today's path. Never trusts the exit code: the summaries prove
    the run finished."""
    lines = ANSI.sub("", output).split("\n")
    stop = next((line for line in lines if INCOMPLETE.search(TASK_LINE.sub("", line))), None)
    if stop is not None:
        return [], f"the output says a run did not finish, or failed outside a test file: {stop.strip()[:80]}"
    short = next((w for line in lines for m in STACK_MODULES if m.summary_short
                  and (w := m.summary_short(TASK_LINE.sub("", line)))), "")
    if short:
        return [], short
    if MORE_THAN_ONE_PASS.search(command):
        return [], "tests.affected runs more than one command, and a later one may not have run"
    dirs = dirs_for(project, output)
    runs = next((r for m in STACK_MODULES if m.task_runs and (r := m.task_runs(lines, TASK_LINE.match)) is not None), None)
    named = []
    if runs is not None:
        if not runs["complete"]:
            return [], "the task runner's totals do not account for every task"
        if not runs["failed"]:
            return [], "the task runner names no failed task"
        for package, task in runs["failed"]:
            mine = [line for line in lines if (t := TASK_LINE.match(line)) and t.groups() == (package, task)]
            counted, files = summary_count(mine), failing_files("\n".join(mine), dirs)
            if counted is None:
                return [], f"{package}#{task} printed no summary that counts failed test files"
            if not files or counted != len(files):
                return [], f"{package}#{task} counts {counted} failed test files and names {len(files)}"
            named += [f for f in files if f not in named]
        if any(f not in named for f in failing_files(output, dirs)):
            return [], "a failed test file is named outside the tasks that failed"
    else:
        counted, named = summary_count(lines), failing_files(output)
        if counted is None:
            return [], "no summary counts the failed test files"
        if not named or counted != len(named):
            return [], f"the summaries count {counted} failed test files and the output names {len(named)}"
    limit = project.config.get("tests", {}).get("retry_max") or RETRY_MAX
    if len(named) > limit:
        return [], f"{len(named)} test files failed, more than tests.retry_max ({limit})"
    known, here = known_test_files(project), os.path.relpath(cwd, project.root).replace(os.sep, "/")
    files = []
    for name in named:
        # a name with a package folder in front is exact; one as printed may be any file it ends
        hits = sorted({p for p in known if p == name or p.endswith("/" + name) or (here != "." and p == here + "/" + name)})
        if len(hits) != 1:
            return [], f"{name}: {'no such test file' if not hits else 'more than one test file has that name'}"
        files.append(hits[0])
    try:
        groups = group_files(project, files)
    except PlanError as e:
        return [], str(e)
    table = runners(project)
    commands = [runner_command(project, table[i], c, g) for (i, c), g in groups.items()]
    failed_tasks = runs["failed"] if runs else []
    why = next((w for m in STACK_MODULES if m.retry_blocker
                and (w := m.retry_blocker(project, command, failed_tasks, dirs, lines, commands))), "")
    if why:
        return [], why
    return files, ""


def rerun_failed(project: Project, say, seen: dict) -> int:
    """`gate --failed`: only the test files the last red gate named, through their falsify runners. It
    stamps nothing, so the full gate stays the proof. When every named file passes it marks the test
    steps cleared — the full gate may run on the same code — but a red check stays red, and a file it
    could not find or name keeps the whole thing from counting as a pass."""
    last = gate_failure(project)
    if last is None:
        say("no red gate to rerun here — `spry.py gate` runs it")
        return 1
    wanted = last.get("files") or []
    if not wanted:
        say(f"the gate failed at {', '.join(last.get('steps') or ['?'])} and named no test file — "
            f"read {GATE_LOG}, then `spry.py gate --fast` or `spry.py gate`")
        return 1
    known = known_test_files(project)
    files, missing = [], []
    for name in wanted:
        hits = [p for p in known if p == name or p.endswith("/" + name)]
        files += hits
        if not hits:
            missing.append(name)
    if missing:
        say(f"– no such test file in the project: {', '.join(missing)}")
    if not files:
        return 1
    try:
        groups = group_files(project, files)
    except PlanError as e:
        say(str(e))
        return 1
    with heavy_lock(project, "gate --failed", say) as waited:
        if waited >= 0.1:
            seen["waited"] = round(waited, 1)
        failed = run_test_files(project, groups, say, seen["steps"])
    if failed:
        # The record keeps the code and steps of the gate that went red: this run did not check the rest.
        still = [f for *_, group in failed for f in group]
        failed = [(n, c, o) for n, c, o, _g in failed]
        try:
            write(os.path.join(gate_dir(project), "last.log"),
                  "".join(f"== {name} · {command}\n{out.rstrip()}\n\n" for name, command, out in failed))
            write(os.path.join(gate_dir(project), "last.json"),
                  json.dumps({**last, "files": still}) + "\n")
        except OSError:
            pass
        say(gate_pointer([n for n, _c in red_steps(last)] or last.get("steps") or [], still, first=first_red_kept(project)))
        return 1
    if missing:
        say("– not cleared: a file the gate named is not in the project, so this run did not check all of it")
        return 1
    checks = {n for n, _c, _k in named_commands(project.config.get("checks", {}).get("fast"), "checks.fast")}
    last["cleared"] = sorted(set(last.get("cleared") or []) | {n for n in last.get("steps") or [] if n not in checks})
    last["files"] = []
    try:
        write(os.path.join(gate_dir(project), "last.json"), json.dumps(last) + "\n")
    except OSError:
        pass
    left = [n for n, _c in red_steps(last)]
    if left:
        say(f"the failing tests pass — but {', '.join(left)} is still red; `spry.py gate --fast` checks it")
        return 1
    say("the failing tests pass — nothing stamped; `spry.py gate` is still the proof")
    return 0


def run_gate(project: Project, force: bool, say, fast: bool, full: bool, seen: dict,
             step_tests: list | None = None, related: str | None = None) -> int:
    """`spry check`, then the fast checks, then the affected tests, then `tests.always`. A failed fast
    check does not stop the other fast checks (`gate.keep_going`), and the tests do not run after one;
    a failed test step stops the gate. A red gate leaves its output in `.spry/gate/last.log` and does
    not run again on the same code. A branch that changed only test files runs those files instead of
    the affected tests, unless `full`: a test file breaks no other package's tests. A pass is stamped
    with the code's fingerprint; while the code is unchanged, only `check` runs again.
    `fast` leaves out the tests, for each change while building, and stamps nothing; with `step_tests`
    it runs those files after the checks, as a step's commit does when `slices.steps.tests` is on."""
    started = time.time()
    errors = [p for p in check(project) if p.level == "error"]
    say(f"{'✗' if errors else '✓'} spry check · {time.time() - started:.1f}s")
    seen["steps"].append(["spry check", round(time.time() - started, 1), not errors])
    if errors:
        for p in errors[:10]:
            say(f"  {p}")
        return 1
    steps = gate_steps(project, fast, changed_tests=step_tests or None, label=STEP_TESTS, related=related if fast else None)
    stamp_path = os.path.join(project.root, ".spry", "green")
    fingerprint = code_fingerprint(project)
    try:
        stamp = json.loads(read(stamp_path))
    except (OSError, ValueError):
        stamp = {}
    if fingerprint and stamp.get("code") != fingerprint:
        stamp = next((g for g in shared_greens(project) if g.get("code") == fingerprint), stamp)
    # A tests-only pass does not vouch for the affected tests `--full` asks for.
    if fingerprint and stamp.get("code") == fingerprint and not force and not (full and stamp.get("mode")):
        done = f"the {stamp['mode']} gate" if stamp.get("mode") else ", ".join(n for n, *_ in steps)
        say(f"– {done} skipped: no code changed since it passed at {stamp.get('at', '?')}")
        seen["skipped"] = "stamp"
        return 0
    changes = branch_changes(project)
    if changes and documents_only(project, changes[1]) and not force:
        say(f"– {', '.join(n for n, *_ in steps)} skipped: only documents changed since {changes[0]}")
        seen["skipped"] = "documents"
        return 0
    mode = None
    if changes and not fast and not full:
        files, why_not = tests_only(project, changes[1])
        if files is not None and why_not:
            say(f"– the branch changes only test files, but {why_not} — running the affected tests")
        elif files is not None:
            mode = "tests-only"
            steps = gate_steps(project, fast, changed_tests=files)
            say(f"– tests-only: the branch changes only test files since {changes[0]} — "
                + (f"running {len(files)} of them" if files else "it only removed them, so none to run")
                + ", not the affected tests (`gate --full` runs those)")
    tests = project.config.get("tests", {})
    retry_files = tests.get("retry_files") is True
    still = None
    retry = str(tests.get("retry") or "").strip()
    retry_when = re.compile(tests.get("retry_when") or DEFAULT_RETRY_WHEN, re.I)
    load = gate_load(project)
    keep = gate_keep_going(project)
    seen.update({"code": fingerprint, "tests": False, **({"mode": mode} if mode else {})})
    names = {n for n, *_ in steps}
    last = None if force else gate_failure(project)
    red = red_steps(last) if last else []
    if (red and fingerprint and last.get("code") == fingerprint and not last.get("load")
            and {n for n, _c in red} <= names and {c for _n, c in red} <= {c for _n, c, _d in steps}):
        # The same code, the same red. A rerun that cannot differ is minutes for the same answer.
        say(f"– not run again: the code has not changed since the gate failed at {last.get('at', '?')}")
        say("  `gate --failed` reruns the failing tests; `gate --force` runs it all again — if the cause was "
            "outside the code (a service that was down, an install), or a flaky test")
        say(gate_pointer([n for n, _c in red], last.get("files") or [], first=first_red_kept(project)))
        seen["skipped"] = "failed"
        return 1
    fast_count = len(project.config.get("checks", {}).get("fast") or [])
    failed, left_out = [], False
    usual = step_estimates(project, [name for name, *_ in steps])
    timed = [name for name, *_ in steps if not name.startswith(("changed tests", STEP_TESTS, STEP_RELATED))]
    known = sum(usual.values()) if all(name in usual for name in timed) else None
    seen.update({"expected": round(known)} if known else {})
    with heavy_lock(project, "gate --fast" if fast else "gate", say, known) as waited:
        if waited >= 0.1:
            seen["waited"] = round(waited, 1)
        if usual:
            untimed = [name for name, *_ in steps if name not in usual]
            say(f"– about {duration(sum(usual.values()))} by the last green runs"
                + (f", {', '.join(untimed)} not counted" if untimed else ""))
        for n, (name, command, cwd) in enumerate(steps):
            if failed and keep != "all" and (keep == "off" or n >= fast_count):
                left_out = keep == "fast" and any(f[0] in {s[0] for s in steps[:fast_count]} for f in failed)
                break
            seen["tests"] = seen["tests"] or "test" in name
            later = [usual.get(s) for s, *_ in steps[n + 1:]]
            run_note(step=name, k=n + 1, n=len(steps), after=None if None in later else sum(later),
                     left=None if name not in usual or None in later else usual[name] + sum(later))
            say(f"→ {name}" + (f" · usually {duration(usual[name])}" if name in usual else ""))
            started = time.time()
            done = subprocess.run(**shell(command), cwd=cwd, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
            say(f"{'✓' if done.returncode == 0 else '✗'} {name} · {time.time() - started:.1f}s")
            first = done.stdout + done.stderr
            files, why = rerun_plan(project, command, cwd, first) if (
                done.returncode != 0 and name == "affected tests" and retry_files) else ([], "")
            if files:
                # Every other file passed in this run; only these failed. A flaky one passes now, a real
                # failure fails again, so the retry never turns red into green.
                say(f"  {len(files)} test file{'s' if len(files) > 1 else ''} failed — once more, only "
                    f"{'those' if len(files) > 1 else 'that one'}: {', '.join(files)}")
                again = time.time()
                bad = run_test_files(project, group_files(project, files), lambda text: say("  " + text), [],
                                     "the failed files")
                seen["rerun"] = round(time.time() - again, 1)
                if bad:
                    still = [f for *_, group in bad for f in group]
                    done = subprocess.CompletedProcess(done.args, 1, first + "".join(
                        f"\n== {n} · {c}\n{o}" for n, c, o, _g in bad), "")
                else:
                    seen["rescued"] = files
                    done = subprocess.CompletedProcess(done.args, 0, first, "")
                say(f"{'✓' if not bad else '✗'} {name}, the failed files again · {seen['rerun']}s")
            elif why:
                say(f"  – not only the failed files again: {why}")
            if done.returncode != 0 and not files and name == "affected tests" and retry and retry_when.search(done.stdout + done.stderr):
                # A test that times out under load and passes on a quiet machine is load, not code.
                # A real failure fails both runs, so the retry never turns red into green.
                say(f"  timed out under load — once more, quietly: {retry}")
                seen["retry_lost"] = round(time.time() - started, 1)   # the first attempt's time, which bought nothing
                started = time.time()
                done = subprocess.run(**shell(retry), cwd=project.root, capture_output=True, text=True,
                                      encoding="utf-8", errors="replace")
                say(f"{'✓' if done.returncode == 0 else '✗'} {name}, quiet retry · {time.time() - started:.1f}s")
                seen["retried"] = True
            seen["steps"].append([name, round(time.time() - started, 1), done.returncode == 0])
            if name in PICKED_STEPS:   # the files the runner chose: what `pace` ranks by picks and time
                chose = picked(first if files else done.stdout + done.stderr, dirs_for(project, done.stdout + done.stderr))
                if chose["n"]:
                    seen.setdefault("picked", {})[name] = chose
            if done.returncode != 0:
                output = done.stdout + done.stderr
                say("\n".join("  " + line for line in output.rstrip().split("\n")[-40:]))
                failed.append((name, command, output))
    if failed:
        # after a rerun of only the failed files, the files still failing — and any other red step's
        others = "\n".join(o for n, _c, o in failed if still is None or n != "affected tests")
        named = None if still is None else still + [f for f in failing_files(others, dirs_for(project, others))
                                                    if f not in still]
        record_gate_failure(project, failed, fingerprint, fast, load, files=named)
        checks = {name for name, *_ in steps[:fast_count]}
        red = {name: gate_rules(output) for name, _command, output in failed if name in checks}
        if any(red.values()):
            seen["red"] = {name: rules for name, rules in red.items() if rules}
        if left_out:
            say("– the tests did not run: the checks above come first (`gate.keep_going: all` runs them anyway)")
        output = "\n".join(o for _n, _c, o in failed)
        say(gate_pointer([n for n, _c, _o in failed], named or failing_files(output, dirs_for(project, output)),
                         first=first_red_kept(project)))
        return 1
    if fast:
        clear_gate_failure(project, names)
        say("fast checks and the step's tests green — the affected tests not run; `spry.py gate` runs them"
            if step_tests or related else "fast checks green — tests not run; `spry.py gate` runs them")
        return 0
    clear_gate_failure(project)
    if fingerprint:
        os.makedirs(native(os.path.dirname(stamp_path)), exist_ok=True)
        green = {"code": fingerprint, "at": time.strftime("%Y-%m-%d %H:%M"), **({"mode": mode} if mode else {})}
        write(stamp_path, json.dumps(green) + "\n")
        share_green(project, green)
        say(f"green{' (' + mode + ')' if mode else ''} — stamped; until the code changes, the gate runs only `spry check`")
    return 0


SHARED_GREENS = 50


def shared_greens_path(project: Project) -> str:
    return os.path.join(pace_root(project), ".spry", "greens.json")


def shared_greens(project: Project) -> list:
    """The clone's last green stamps, newest last. The code fingerprint hashes file contents, not
    where they sit, so a pass in one worktree vouches for the same code in another — the merge run
    from a second worktree, or a branch checked out again after another was gated."""
    try:
        greens = json.loads(read(shared_greens_path(project)))
    except (OSError, ValueError):
        return []
    return [g for g in greens if isinstance(g, dict) and g.get("code")] if isinstance(greens, list) else []


def share_green(project: Project, green: dict) -> None:
    """Add `green` to the clone's stamps, keeping the last `SHARED_GREENS`. Never fails the gate."""
    try:
        greens = [g for g in shared_greens(project) if g.get("code") != green["code"]] + [green]
        path = shared_greens_path(project)
        os.makedirs(native(os.path.dirname(path)), exist_ok=True)
        write(path, json.dumps(greens[-SHARED_GREENS:]) + "\n")
    except OSError:
        pass


FETCH_TIMEOUT = 60  # seconds a fetch before a heavy run may take; past it the run goes on without
REBASE_TIMEOUT = 120  # seconds the rebase may take; past it, it is undone and the run goes on without


def git_dir(project: Project) -> str:
    """This checkout's own git directory — a worktree's, not the clone's."""
    done = git(project.root, "rev-parse", "--path-format=absolute", "--git-dir")
    return done.stdout.strip() if done.returncode == 0 else os.path.join(project.root, ".git")


def pull_main(project: Project, say) -> str:
    """Before a full gate or a falsify run (CH-176): fetch the main branch and, when it changed a file
    this branch changes, rebase onto it, by merging.md step 5's own rule — so the run is not done
    again at the merge. "rebased" then; "conflict" when that rebase conflicts: it is undone, and the
    run stops; else "" — a rebase that fails another way (an untracked file in the way, signing that
    asks) is undone too, said, and the run goes on.
    Nothing to do on the main branch, off a branch, with no remote, or offline; with uncommitted
    changes it says so and goes on, never stashing them."""
    main = main_branch(project)
    branch = git(project.root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if not branch or branch in ("HEAD", main) or git(project.root, "remote").stdout.split().count(REMOTE) == 0:
        return ""
    try:
        done = subprocess.run(["git", "-C", project.root, "fetch", "-q", REMOTE, main], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=FETCH_TIMEOUT,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except (OSError, subprocess.TimeoutExpired):
        done = None
    if done is None or done.returncode != 0:
        say(f"– {main} not fetched ({last_line(done) if done else 'no answer in a minute'}) — going on without it")
        return ""
    base = f"{REMOTE}/{main}"
    fork = git(project.root, "merge-base", base, "HEAD").stdout.strip()
    if not fork:
        return ""
    theirs = set(git(project.root, "diff", "--name-only", fork, base).stdout.split())
    mine = set(git(project.root, "diff", "--name-only", fork, "HEAD").stdout.split())
    both = sorted(theirs & mine)
    if not both:
        return ""
    named = ", ".join(both[:3]) + (", …" if len(both) > 3 else "")
    if git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        say(f"– {main} changed {named}, which this branch changes too — not rebased: the tree has uncommitted "
            "changes. Commit them and rebase, or the merge sends the slice back")
        return ""
    try:   # never a prompt: no terminal to answer it (a signing passphrase), and a time limit
        done = subprocess.run(["git", "-C", project.root, "-c", "core.editor=true", "rebase", "-q", base],
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              stdin=subprocess.DEVNULL, timeout=REBASE_TIMEOUT,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true"})
    except (OSError, subprocess.TimeoutExpired):
        done = None
    if done is None or done.returncode != 0:
        clash = git(project.root, "diff", "--name-only", "--diff-filter=U").stdout.split()
        if os.path.isdir(native(os.path.join(git_dir(project), "rebase-merge"))) or os.path.isdir(
                native(os.path.join(git_dir(project), "rebase-apply"))):
            git(project.root, "rebase", "--abort")
        if clash:
            say(f"✗ {main} changed {named}, which this branch changes too, and rebasing onto it conflicts in "
                f"{', '.join(clash[:3])} — undone. Rebase onto {base} by hand, resolve, and run this again")
            return "conflict"
        say(f"– {main} changed {named}, which this branch changes too — not rebased "
            f"({last_line(done) if done else 'no answer in two minutes'}); going on. Rebase by hand, or the merge "
            "sends the slice back")
        return ""
    say(f"– rebased onto {base} first: it changed {named}, which this branch changes too — push with "
        "`--force-with-lease`")
    return "rebased"


def code_changed_since(project: Project, base: str) -> bool:
    """Did anything outside `checks.docs` change between `base` and the working tree? True when unsure."""
    if git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        return True
    done = git(project.root, "diff", "--relative", "--name-only", "--no-renames", base, "--", ".")
    if done.returncode != 0:
        return True
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    return any(not any(g.match(path) for g in docs) for path in done.stdout.split("\n") if path)


def branch_changes(project: Project):
    """(`origin/<main>`, [paths]) — every file the branch changed since it left the main branch, working
    tree, deletions and untracked files included; None when unsure. From the fork point, so what a
    rebase brought in, or what the main branch did since, is not the branch's."""
    main = f"{REMOTE}/{main_branch(project)}"
    fork = git(project.root, "merge-base", main, "HEAD")
    if fork.returncode != 0 or not fork.stdout.strip():
        return None
    done = git(project.root, "diff", "--relative", "--name-only", "--no-renames", fork.stdout.strip(), "--", ".")
    new = git(project.root, "ls-files", "-o", "--exclude-standard", "--", ".")
    if done.returncode != 0 or new.returncode != 0:
        return None
    paths = set(filter(None, done.stdout.split("\n")))
    paths |= {p for p in filter(None, new.stdout.split("\n")) if not SKIP_DIRS.intersection(p.split("/")[:-1])}
    return main, sorted(paths)


def documents_only(project: Project, paths: list) -> bool:
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    return all(any(g.match(path) for g in docs) for path in paths)


def tests_only(project: Project, paths: list):
    """([test files to run], why not) — the branch changed test files and nothing else outside
    `checks.docs`. `why not` names what sends it to the affected tests after all: a test file another
    file mentions (a shared helper its importers would need), or one no falsify runner takes.
    (None, None) when the branch changed anything else."""
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    code = [p for p in paths if not any(g.match(p) for g in docs)]
    tests = project._test_globs()
    if not code or not all(any(g.match(p) for g in tests) for p in code):
        return None, None
    for path in code:
        if not TEST_FILE_NAME.match(os.path.basename(path)):
            return code, f"{path} is not named as a test file, so tests that never name it may use it"
        # A mention is enough: it may be an import. Wrong only in sending the gate the long way.
        stem = os.path.splitext(os.path.basename(path))[0]
        done = git(project.root, "grep", "-l", "-F", "--untracked", "-e", stem, "--", ".")
        if done.returncode not in (0, 1):
            return code, f"`git grep` failed on {path}"
        for other in filter(None, done.stdout.split("\n")):
            if other not in code and not any(g.match(other) for g in docs):
                return code, f"{other} mentions {path}"
    present = [p for p in code if os.path.isfile(native(os.path.join(project.root, p)))]
    try:
        group_files(project, present)
    except PlanError as e:
        return code, str(e)
    return present, None


# ---------------------------------------------------------------- review-check

REVIEW_EVENTS = ("COMMENT", "REQUEST_CHANGES", "APPROVE")
SUGGESTION = re.compile(r"^(`{3,})suggestion[ \t]*\n(.*?)^\1[ \t]*$", re.S | re.M)


def diff_lines(diff: str) -> dict:
    """{path: {side: {line: (hunk, text)}}} — the lines of a unified diff GitHub lets a comment sit on."""
    files, old_path, current, hunk, left, right = {}, None, None, 0, 0, 0
    for raw in diff.split("\n"):
        if raw.startswith("diff --git "):
            current = None
        elif raw.startswith("--- "):
            old_path = raw[6:] if raw.startswith("--- a/") else None
        elif raw.startswith("+++ "):
            path = raw[6:] if raw.startswith("+++ b/") else old_path
            current = files.setdefault(path, {"LEFT": {}, "RIGHT": {}}) if path else None
        elif raw.startswith("@@ ") and current is not None:
            m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", raw)
            if m:
                hunk, left, right = hunk + 1, int(m.group(1)), int(m.group(2))
        elif current is not None and hunk and raw[:1] in (" ", "+", "-"):
            if raw[0] in " -":
                current["LEFT"][left] = (hunk, raw[1:])
                left += 1
            if raw[0] in " +":
                current["RIGHT"][right] = (hunk, raw[1:])
                right += 1
    return files


def review_check(payload, diff: str, own: bool = False) -> list:
    """What GitHub would refuse, or a reader would trip on, in a review payload — before it is posted."""
    if not isinstance(payload, dict):
        return ["the payload is not a JSON object"]
    problems = []
    if not isinstance(payload.get("commit_id"), str) or not payload["commit_id"].strip():
        problems.append("commit_id: missing — use the pull request's headRefOid")
    event = payload.get("event")
    if event not in REVIEW_EVENTS:
        problems.append(f"event: {event!r} is not one of {', '.join(REVIEW_EVENTS)}")
    elif own and event != "COMMENT":
        problems.append(f"event: GitHub refuses {event} on your own pull request — use COMMENT")
    if not isinstance(payload.get("body"), str) or not payload["body"].strip():
        problems.append("body: empty — one line saying what the review found")
    comments = payload.get("comments", [])
    if not isinstance(comments, list):
        return problems + ["comments: not a list"]
    files, spans = diff_lines(diff), []
    for n, c in enumerate(comments, 1):
        if not isinstance(c, dict):
            problems.append(f"comment {n}: not a JSON object")
            continue
        path, line, start = c.get("path"), c.get("line"), c.get("start_line", c.get("line"))
        where = f"comment {n} ({path}:{line})"
        if not isinstance(c.get("body"), str) or not c["body"].strip():
            problems.append(f"{where}: empty body")
        if not isinstance(path, str) or type(line) is not int or type(start) is not int:
            problems.append(f"{where}: needs path, and line (and start_line) as numbers")
            continue
        side = c.get("side", "RIGHT")
        if side not in ("LEFT", "RIGHT") or c.get("start_side", side) != side:
            problems.append(f"{where}: side and start_side must both be RIGHT, or both LEFT")
            continue
        if start >= line and "start_line" in c:
            problems.append(f"{where}: start_line {start} must be above line {line} — leave it out for one line")
            continue
        if path not in files:
            problems.append(f"{where}: {path} is not in the pull request's diff")
            continue
        lines = files[path][side]
        outside = [k for k in range(start, line + 1) if k not in lines]
        if outside:
            problems.append(f"{where}: line {outside[0]} is outside the diff — a comment sits only on lines the diff shows")
            continue
        if len({lines[k][0] for k in range(start, line + 1)}) > 1:
            problems.append(f"{where}: lines {start}–{line} span two parts of the diff — split the comment")
            continue
        body = c.get("body") or ""
        found = SUGGESTION.findall(body)
        if len(found) != len(re.findall(r"^`{3,}suggestion", body, re.M)):
            problems.append(f"{where}: a suggestion block is not closed")
            continue
        if not found:
            continue
        if side == "LEFT":
            problems.append(f"{where}: a suggestion replaces new lines — anchor it on the RIGHT side")
        elif len(found) > 1:
            problems.append(f"{where}: {len(found)} suggestions in one comment — one per comment, on exactly the lines it replaces")
        elif found[0][1].rstrip("\n") == "\n".join(lines[k][1] for k in range(start, line + 1)) and found[0][1]:
            problems.append(f"{where}: the suggestion is the same as the lines it replaces")
        for other, (p, a, b) in spans:
            if p == path and a <= line and start <= b:
                problems.append(f"{where}: its suggestion overlaps comment {other}'s — fold one into the other")
        spans.append((n, (path, start, line)))
    return problems


# ---------------------------------------------------------------- commands

def args_gate(p):
    p.add_argument("--force", action="store_true", help="run everything even if the code is unchanged")
    p.add_argument("--fast", action="store_true", help="spry check and the fast checks only, no tests; stamps nothing")
    p.add_argument("--full", action="store_true", help="the affected tests even when the branch changes only test files")
    p.add_argument("--failed", action="store_true", help="only the test files the last red gate named; stamps nothing")
    p.add_argument("--no-pull", action="store_true", help="test this exact commit: do not rebase onto the main branch "
                   "first (the gate that stands in for CI on a PR's head)")


def cmd_gate(project, args) -> int:
    if args.fast and not args.failed:
        # A fault a `fix` can mend never turns the fast gate red. The full gate stays read-only:
        # it is the record that the code as committed passes.
        step_fix_first(project, step_paths(project), print)
    return gate(project, args.force, fast=args.fast, full=args.full, failed=args.failed, pull=not args.no_pull)


command("gate", "spry check, fast checks, affected tests — skipped while no code changed since green",
        args_gate, cmd_gate)


def args_changed(p):
    p.add_argument("--base", required=True, help="git ref to compare with")


def cmd_changed(project, args) -> int:
    print(f"code={'true' if code_changed_since(project, args.base) else 'false'}")
    return 0


command("changed", "for CI: prints code=true when files outside checks.docs changed since --base",
        args_changed, cmd_changed)


def args_review_check(p):
    p.add_argument("payload", help="the review's JSON: commit_id, event, body, comments")
    p.add_argument("--diff", required=True, help="the pull request's diff (`gh pr diff <n>`), or - for stdin")
    p.add_argument("--own", action="store_true", help="the reviewer wrote the pull request")


def cmd_review_check(project, args) -> int:
    try:
        payload = json.loads(read(args.payload))
    except (OSError, ValueError) as e:
        print(f"cannot read {args.payload}: {e}", file=sys.stderr)
        return 2
    problems = review_check(payload, sys.stdin.read() if args.diff == "-" else read(args.diff), args.own)
    for p in problems:
        print("✗ " + p)
    comments = payload.get("comments") if isinstance(payload, dict) else None
    count = len(comments) if isinstance(comments, list) else 0
    said = (f"ready to post: {count} comment{'s' if count != 1 else ''}" if not problems
            else f"{len(problems)} problem{'s' if len(problems) != 1 else ''} — fix them before posting")
    print(said)
    here = args.root or find_root(os.getcwd())
    if here:
        with contextlib.suppress(SystemExit, OSError):
            claim_touch(Project(here, load=False))
    return 1 if problems else 0


command("review-check", "would GitHub take this review as it stands? exit 1 if not",
        args_review_check, cmd_review_check, needs="none")
# module: pace.py
# ---------------------------------------------------------------- pace (§17)

PACE_VERSION = 6
# Every second of active time gets one of these; `away` is left out of every total.
PACE_KINDS = (("agent", "the agent, thinking and writing"), ("gate", "gate"), ("falsify", "falsify"),
              ("tests", "tests outside the gate"), ("fast", "fast checks outside the gate"),
              ("spry", "other spry commands"), ("git", "git"), ("gh", "gh"), ("stack", "local services"),
              ("polling", "polling loops"), ("files", "file tools"), ("subagent", "subagents waited on"),
              ("tool", "other tools"), ("you", "waiting on you"), ("question", "a question to you"),
              ("elsewhere", "you, busy in another session"), ("background", "waiting on a background task"),
              ("session", "waiting on another session"), ("lock", "waiting for the check lock"),
              ("wake", "waiting on a scheduled wake-up"))
PACE_LABEL = dict(PACE_KINDS)
PACE_GROUPS = (("agent", ("agent",)), ("checks", ("gate", "falsify", "tests", "fast")),
               ("other tools", ("spry", "git", "gh", "stack", "polling", "files", "tool")),
               ("subagents", ("subagent",)),
               ("you", ("you", "question")), ("you elsewhere", ("elsewhere",)),
               ("waits", ("background", "session", "lock", "wake")))
PACE_PHASES = ("open", "build", "close", "review", "fixes", "merge", "other")
PACE_FLAGS = default("pace.flags")
PACE_LONE_MIN = 20   # requests that called a tool, before the share of reads in a row is worth a flag
PACE_LIMIT = 590       # a tool call this long ran into the agent's 10-minute limit
PACE_OTHER = re.compile(r'^\{"type":\s*"(?!(?:user|assistant|system)")')  # a record pace never reads, by its first key
PACE_GATE_STEP = re.compile(r"^([✓✗]) (.+?) · ([\d.]+)s", re.M)
PACE_ORDER = ("gate", "falsify", "tests", "fast", "polling", "spry", "stack", "gh", "git")
# Spend is in input-token equivalents: what each kind of token costs against one fresh input token.
# These are the usual price ratios, not looked-up prices — `pace.token_weights` replaces any of them.
PACE_WEIGHTS = default("pace.token_weights")
PACE_BUCKETS = tuple(default("pace.buckets"))   # changed lines: where one size bucket ends and the next starts
PACE_AGENTS = ("build", "design review", "review", "fix", "tests", "other")   # what a subagent was for
PACE_LAUNCHED = re.compile(r"async agent launched.*?\bagentId:\s*([\w-]+)", re.I | re.S)
PACE_HAND_BACK = "[Subagent hand-back]"


def pace_config(project: Project) -> dict:
    conf = project.config.get("pace") or {}
    flags = {**PACE_FLAGS, **(conf.get("flags") or {})}
    try:
        weights = {**PACE_WEIGHTS, **{k: float(v) for k, v in (conf.get("token_weights") or {}).items() if k in PACE_WEIGHTS}}
        buckets = sorted({int(b) for b in conf.get("buckets") or PACE_BUCKETS if int(b) > 0})
    except (TypeError, ValueError, AttributeError):
        raise SystemExit("spry.config.json: pace.token_weights takes a number for each kind of token, "
                         "and pace.buckets a list of line counts")
    return {"away": float(conf.get("away", default("pace.away"))) * 60, "logs": list(conf.get("logs") or []), "flags": flags,
            "weights": weights, "buckets": buckets or list(PACE_BUCKETS)}


def pace_root(project: Project) -> str:
    """The project's folder in the main checkout, so every worktree of one clone shares one step log."""
    done = git(project.root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    common = done.stdout.strip() if done.returncode == 0 else ""
    if os.path.basename(common) != ".git":
        return project.root
    return os.path.join(os.path.dirname(common), git_prefix(project.root))


def pace_home(project: Project) -> str:
    return os.path.join(pace_root(project), ".spry", "pace")


def pace_log(project: Project, command: str, seconds: float, **fields) -> None:
    """One line in `.spry/pace/steps.jsonl` for a step spry ran. Never fails the command it times."""
    try:
        branch = git(project.root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        home = pace_home(project)
        os.makedirs(native(home), exist_ok=True)
        line = json.dumps({"at": round(time.time(), 1), "branch": branch, "command": command,
                           "seconds": round(seconds, 1), **fields})
        with open(native(os.path.join(home, "steps.jsonl")), "a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
    except (OSError, ValueError, subprocess.SubprocessError):
        pass


def pace_segments(command: str):
    """The simple commands in a shell line, each as its words, heredoc bodies and env prefixes dropped."""
    command = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n.*?\n\1\b", " ", command, flags=re.S)
    for part in re.split(r"&&|\|\||;|\||\n|\(|\)|\bdo\b|\bthen\b", command):
        words = part.split()
        while words and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]) or words[0] in ("export", "env", "time", "exec", "sudo", "{")):
            words = words[1:]
        if words:
            yield words


def pace_word_kind(words: list) -> str | None:
    head = words[0].split("/")[-1]
    rest = " ".join(words[1:6])
    spry_tool = re.compile(r"(spry|writ)(\.py)?$")
    if spry_tool.search(head) or (head.startswith("python") and len(words) > 1 and spry_tool.search(words[1])):
        sub = next((w for w in words[1:] if not w.startswith("-") and not spry_tool.search(w) and "/" not in w), "")
        return {"gate": "gate", "falsify": "falsify"}.get(sub, "spry")
    if head in ("until", "while", "sleep") or (head == "for" and "sleep" in words):
        return "polling"
    package = head in PACE_PACKAGE_HEADS
    script_test = "|".join(PACE_PACKAGE_TEST + ("test", r"test:\S+", "e2e", "falsify"))
    script_fast = "|".join(("lint", "typecheck") + PACE_PACKAGE_FAST + ("format", "check-types"))
    if head in PACE_RUNNERS or (package and re.search(r"(^|\s)(" + script_test + r")\b", rest)):
        return "falsify" if "falsify" in rest else "tests"
    if head in PACE_TEST_HEADS and rest.startswith("test"):
        return "tests"
    if head in PACE_FAST_TOOLS or (package and re.search(r"\b(" + script_fast + r")\b", rest)):
        return "fast"
    if head in ("docker", "docker-compose"):
        return "stack"
    if head in ("gh", "git"):
        return head
    return None


def pace_bash_kind(command: str) -> str:
    """A shell line's kind: the costliest kind of any command in it."""
    kinds = {pace_word_kind(w) for w in pace_segments(command)} - {None}
    return next((k for k in PACE_ORDER if k in kinds), "tool")


def pace_runs_suite(command: str, suite: list) -> bool:
    """A simple command in `command` is one of `suite` exactly, give or take a redirection: a run
    filtered to a package or a file is not the whole suite."""
    for words in pace_segments(command):
        words = [w for w in words if not re.match(r"^\d?>", w)]
        if words[:1] and words[0] in PACE_STRIP_HEADS:
            words = words[1:]
        if " ".join(words) in suite:
            return True
    return False


def pace_head(command: str) -> str:
    """A command's first line, short, without `NAME=value` words or a bearer token — what is kept."""
    line = command.strip().split("\n")[0] if command.strip() else ""
    line = " ".join(w for w in line.split() if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w))
    return re.sub(r"(?i)(bearer|token)\s+\S+", r"\1 …", line)[:100]


def pace_tool_kind(block: dict) -> str:
    name, given = block.get("name", ""), block.get("input") or {}
    if name == "Bash":
        return pace_bash_kind(str(given.get("command", "")))
    if name in ("Agent", "Task"):
        return "subagent"
    if name in ("Edit", "Write", "Read", "Grep", "Glob", "NotebookEdit", "MultiEdit"):
        return "files"
    if name == "AskUserQuestion":
        return "question"
    if name in ("Monitor", "TaskOutput", "BashOutput"):
        return "background"
    return "tool"


PACE_READS = {"cat", "head", "tail", "grep", "egrep", "rg", "ls", "find", "wc", "jq", "sed", "awk", "tree", "stat",
              "file", "less", "diff", "sort", "uniq", "cut", "tr", "column", "nl", "echo", "printf", "pwd", "which", "true"}
PACE_GIT_READS = {"log", "show", "diff", "status", "grep", "blame", "ls-files", "ls-tree", "rev-parse", "branch",
                  "merge-base", "cat-file", "describe", "shortlog", "reflog"}


def pace_bash_reads(command: str) -> bool:
    """Does the shell line only read — `cat`, `grep`, `sed -n`, `git log` and the like, writing no file?
    Unsure is no: the count it feeds errs low, never high."""
    if re.search(r"(?<![0-9&])>(?!&|\s*/dev/null)|\btee\b|<<", command):
        return False   # output into a file, or a heredoc (a script, often one that writes)
    found = False
    for words in pace_segments(command):
        head = words[0].split("/")[-1]
        if head == "git":
            rest = words[1:]
            while rest[:1] == ["-C"] or (rest and rest[0].startswith("-")):
                rest = rest[2:] if rest[0] == "-C" else rest[1:]
            sub, args = (rest[0], rest[1:]) if rest else ("", [])
            if sub not in PACE_GIT_READS or (sub == "branch" and any(not a.startswith("-") for a in args)):
                return False   # `git branch <name>` makes one
        elif head not in PACE_READS or (head == "sed" and any(w.startswith("-i") for w in words)) \
                or (head == "find" and any(w in ("-delete", "-exec", "-execdir") for w in words)):
            return False
        found = True
    return found


def pace_lone_kind(block: dict) -> str:
    """What a tool call is, finer than its kind: a file tool by its name (Read, Edit, Grep), a shell
    line by the kind of command in it, or `Bash read` when it only reads — so the lone calls that most
    need batching can be named."""
    name = str(block.get("name", "") or "tool")
    if name == "Bash":
        command = str((block.get("input") or {}).get("command", ""))
        return "Bash read" if pace_bash_reads(command) else "Bash " + pace_bash_kind(command)
    return name


PACE_READ_KINDS = {"Read", "Grep", "Glob", "Bash read", "WebFetch", "WebSearch"}
PACE_KNOWLEDGE = re.compile(r"(?:^|[\s/'\"])spry/knowledge/")   # a read of the project's knowledge files


def pace_is_review(block: dict) -> bool:
    given = block.get("input") or {}
    text = f"{given.get('description', '')} {given.get('subagent_type', '')} {str(given.get('prompt', ''))[:400]}"
    return block.get("name") in ("Agent", "Task") and bool(re.search(r"\breview", text, re.I))


def pace_agent_kind(said: str) -> str:
    """What a subagent was for, from the description it was started with: the first of these words."""
    text = said.lower()
    if re.search(r"\bdesign[- ]review", text):
        return "design review"
    first = re.search(r"\b(review|fix|build|implement|test|falsify|survivor)", text)
    if not first:
        return "other"
    return {"review": "review", "fix": "fix", "build": "build", "implement": "build"}.get(first.group(1), "tests")


def pace_phase_of(skill: str) -> str | None:
    name = skill.split(":")[-1].lstrip("/").strip()
    return {"slice-open": "open", "slice-plan": "open", "slice-build": "build", "slice-close": "close",
            "merge": "merge"}.get(name)


def pace_text(content) -> str:
    if isinstance(content, str):
        return content
    return " ".join(str(c.get("text", "")) for c in content or [] if isinstance(c, dict))


def pace_stamp(text: str) -> float:
    from datetime import datetime
    return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def pace_records(path: str):
    """The user, assistant and system records of a session log, oldest first; others skipped unread."""
    with open(native(path), encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if PACE_OTHER.match(line):
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if not isinstance(record, dict) or record.get("type") not in ("user", "assistant", "system"):
                continue
            try:
                record["_t"] = pace_stamp(str(record.get("timestamp")))
            except ValueError:
                continue
            message = record.get("message") if isinstance(record.get("message"), dict) else {}
            content = message.get("content")
            if not isinstance(content, str):  # a record of an unexpected shape loses its content, not the log
                message["content"] = [c for c in content if isinstance(c, dict)] if isinstance(content, list) else []
            record["message"] = message
            if not isinstance(record.get("origin"), dict):
                record["origin"] = {}
            yield record


def pace_branch_entry() -> dict:
    return {"kinds": {}, "phases": {}, "first": None, "last": None, "prompts": 0, "questions": 0,
            "compactions": 0, "gates": [], "limit": 0, "slowest": [], "suite": 0,
            "tokens": {}, "phase_tokens": {}, "requests": 0, "peak": 0, "close": None, "tool_requests": 0, "lone": 0,
            "lone_kinds": {}, "batchable": 0, "knowledge": 0}


def pace_usage(record: dict, seen: set) -> dict | None:
    """The tokens of one request to the model, counted once: the log holds a record per content
    block, and each repeats the whole request's usage."""
    usage = record["message"].get("usage")
    ident = record.get("requestId") or record["message"].get("id")
    if not isinstance(usage, dict) or (ident is not None and ident in seen):
        return None
    seen.add(ident)

    def count(value):
        return value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0
    made = usage.get("cache_creation") if isinstance(usage.get("cache_creation"), dict) else None
    # A cache write with no lifetime given is counted at the 5-minute rate, the API's default.
    return {"input": count(usage.get("input_tokens")), "cache_read": count(usage.get("cache_read_input_tokens")),
            "cache_write_5m": count(made.get("ephemeral_5m_input_tokens")) if made else count(usage.get("cache_creation_input_tokens")),
            "cache_write_1h": count(made.get("ephemeral_1h_input_tokens")) if made else 0,
            "output": count(usage.get("output_tokens"))}


def pace_context(used: dict) -> float:
    """What the model read for one request: everything sent, cached or not."""
    return sum(v for k, v in used.items() if k != "output")


def pace_read_log(path: str, away: float, suite: list) -> dict:
    """What one Claude Code session log says, per git branch: seconds by kind and by phase, and the
    events pace counts. A gap between two records takes the kind of what filled it: a tool still
    running, the agent writing, or a wait — on you only once the agent's turn has ended."""
    branches, prompts, you_gaps, checks = {}, [], [], []
    pending = {}    # tool_use id → (start, kind, head, gate fast flag or None, review, agent: is it a review, or None)
    background = set()  # background tasks started and not yet reported finished, by tool_use id
    own, started = {}, set()   # subagents this session started: {id: is a review} still working, and every id
    agents = pace_subagents(path, away)
    worked_until = {a[5]: a[6] for a in agents}   # a subagent that never reported stops counting where its own log ends
    prev, branch, ended, phase = None, "", True, "other"
    turn = phase_turn = 0   # a phase set in this turn follows the agent to a new branch; an older one does not
    requests = set()
    calls = {}       # request → [branch, tool calls it made, the first call's kind]
    knowledge = set()   # tool_use ids of reads of `spry/knowledge/`, until their results come
    timeline = []    # [time, phase] each time the phase changed — the phase a subagent started in

    def entry(name):
        return branches.setdefault(name or "", pace_branch_entry())

    for record in pace_records(path):
        t = record["_t"]
        kind_of_record = record["type"]
        origin = record["origin"].get("kind")
        message = record["message"]
        content = message.get("content")
        # A subagent hands its report back as a message from another session, and as a task notice.
        sender = mine = None
        if origin == "peer":
            sender = record["origin"].get("senderTaskId") or record["origin"].get("from")
            mine = sender in started or PACE_HAND_BACK in pace_text(content)[:400]
        elif origin == "task-notification":
            named = re.search(r"<task-id>(.*?)</task-id>", pace_text(content))
            sender = named.group(1) if named else None
            mine = sender in started
        if prev is not None and t > prev:
            gap = t - prev
            if pending:
                kind = min(pending.values(), key=lambda v: v[0])[1]
                kind = "away" if kind == "question" and gap > away else kind
            elif kind_of_record == "assistant":
                kind = "agent"
            elif mine:
                kind = "subagent"   # however long it worked: the slice was not idle
            elif gap > away:
                kind = "away"
            elif record.get("subtype") == "scheduled_task_fire":
                kind = "wake"
            elif origin == "peer":
                kind = "session"
            elif ended and any(worked_until.get(ident, t) > prev for ident in own):
                kind = "subagent"
            elif origin == "task-notification" or (ended and background):
                kind = "background"
            elif not ended:
                kind = "agent"
            else:
                kind = "you"
            spot = entry(branch)
            spot["kinds"][kind] = spot["kinds"].get(kind, 0) + gap
            if kind != "away":
                cell = spot["phases"].setdefault(phase, {})
                cell[kind] = cell.get(kind, 0) + gap
                spot["first"] = prev if spot["first"] is None else min(spot["first"], prev)
                spot["last"] = t if spot["last"] is None else max(spot["last"], t)
            if kind == "you":
                you_gaps.append([prev, t, branch, phase])
        if record.get("gitBranch") and record["gitBranch"] != branch:
            branch = record["gitBranch"]
            phase = phase if phase_turn == turn else "other"
        spot = entry(branch)
        if kind_of_record == "assistant":
            made = sum(1 for b in content if b.get("type") == "tool_use") if isinstance(content, list) else 0
            if made:
                first = next(b for b in content if b.get("type") == "tool_use")
                calls.setdefault(record.get("requestId") or message.get("id") or id(record),
                                 [branch, 0, pace_lone_kind(first)])[1] += made
            for block in content if isinstance(content, list) else []:
                if block.get("type") != "tool_use":
                    continue
                given = block.get("input") or {}
                kind = pace_tool_kind(block)
                command = str(given.get("command", ""))
                if block.get("name") == "Skill" and pace_phase_of(str(given.get("skill", ""))):
                    phase, phase_turn = pace_phase_of(str(given.get("skill", ""))), turn
                elif kind == "question":
                    spot["questions"] += 1
                elif block.get("name") == "Bash":
                    if re.search(r"\blink\b.*--pr\b|\bpublish\s+\S+\s+open\b", command):
                        phase, phase_turn = "build", turn
                    elif re.search(r"\bmerge-(?:check|ready|finish)\b", command):
                        phase, phase_turn = "merge", turn
                    if pace_runs_suite(command, suite):
                        spot["suite"] += 1
                review = pace_is_review(block)
                if review:
                    phase, phase_turn = "review", turn
                if given.get("run_in_background"):
                    background.add(block.get("id"))
                    kind = "tool"
                head = pace_head(command) or block.get("name", "")
                if PACE_KNOWLEDGE.search(str(given.get("file_path", "")).replace("\\", "/") if block.get("name") == "Read" else
                                         command if block.get("name") == "Bash" and pace_bash_reads(command) else ""):
                    knowledge.add(block.get("id"))
                gate_fast = ("--fast" in command or "--failed" in command) if kind == "gate" else None
                pending[block.get("id")] = (t, kind, head, gate_fast, review and not given.get("run_in_background"),
                                            review if block.get("name") in ("Agent", "Task") else None)
            used = pace_usage(record, requests)
            if used:
                pace_add(spot["tokens"], used)
                pace_add(spot["phase_tokens"].setdefault(phase, {}), used)
                spot["requests"] += 1
                spot["peak"] = max(spot["peak"], pace_context(used))
                if phase == "close" and spot["close"] is None:
                    spot["close"] = [t, pace_context(used)]
            ended = message.get("stop_reason") == "end_turn" and not pending
        elif kind_of_record == "user" and isinstance(content, list) and any(c.get("type") == "tool_result" for c in content if isinstance(c, dict)):
            for c in content:
                if isinstance(c, dict) and c.get("tool_use_id") in knowledge:   # what the read gave back, in lines
                    knowledge.discard(c["tool_use_id"])
                    spot["knowledge"] += len(pace_text(c.get("content")).strip().split("\n"))
                if not isinstance(c, dict) or c.get("type") != "tool_result" or c.get("tool_use_id") not in pending:
                    continue
                start, kind, head, gate_fast, review, agent = pending.pop(c["tool_use_id"])
                seconds = t - start
                launched = PACE_LAUNCHED.search(pace_text(c.get("content"))[:600]) if agent is not None else None
                if launched:   # it works on while the session does: the wait for it is counted when it hands back
                    own[launched.group(1)] = agent
                    started.add(launched.group(1))
                    background.discard(c["tool_use_id"])
                    review = False
                if kind in ("gate", "falsify"):   # its wait for the check lock is matched in pace_slices
                    checks.append([start, t, branch, phase, kind])
                if seconds >= PACE_LIMIT and kind not in ("question", "you"):
                    spot["limit"] += 1
                if kind not in ("question",):
                    spot["slowest"] = sorted(spot["slowest"] + [[round(seconds, 1), kind, head]], reverse=True)[:5]
                if gate_fast is not None:
                    out = pace_text(c.get("content"))
                    steps = {m.group(2): float(m.group(3)) for m in PACE_GATE_STEP.finditer(out)}
                    if steps:
                        spot["gates"].append({"at": start, "fast": gate_fast, "ok": "✗" not in out,
                                              "tests": any("test" in s for s in steps) or "tests-only" in out,
                                              "retried": "quiet retry" in out, "steps": steps})
                if review:
                    phase = "fixes"
        elif kind_of_record == "user":
            text = pace_text(content)
            if mine:
                was_review = own.pop(sender, None)
                if (was_review or sender is None) and phase == "review" and not any(own.values()):
                    phase = "fixes"   # the last review agent has reported
            named = re.search(r"<command-name>(.*?)</command-name>", text)
            if origin == "human":
                turn += 1
            if named and pace_phase_of(named.group(1)):
                phase, phase_turn = pace_phase_of(named.group(1)), turn
            if named:
                if named.group(1).strip() == "/compact":
                    spot["compactions"] += 1
            if origin == "human":
                spot["prompts"] += 1
                prompts.append(t)
                pending.clear()
                ended = False
            elif origin == "task-notification":
                finished = re.search(r"<tool-use-id>(.*?)</tool-use-id>", text)
                if finished:
                    background.discard(finished.group(1))
                elif background:
                    background.pop()
                if phase == "review" and not any(own.values()):
                    phase = "fixes"
            if "[Request interrupted" in text:
                pending.clear()
                ended = True
        elif kind_of_record == "system":
            subtype = record.get("subtype")
            if subtype == "local_command":
                ended = True
                background.clear()  # `/clear` stops what the session had running
            elif subtype == "turn_duration":
                ended = ended or not pending
            elif subtype == "compact_boundary":
                spot["compactions"] += 1
        if not timeline or timeline[-1][1] != phase:
            timeline.append([t, phase])
        prev = t if prev is None else max(prev, t)  # a record a few ms out of order is not counted twice
    last_read = {}   # branch → the request before was one call that only read
    for name, made, kind in calls.values():
        entry(name)["tool_requests"] += 1
        entry(name)["lone"] += made == 1
        if made == 1:
            entry(name)["lone_kinds"][kind] = entry(name)["lone_kinds"].get(kind, 0) + 1
        # One read right after another: the two could have gone in one request. A read after an edit or
        # a run may need what it did, so only reads in a row count.
        reads = made == 1 and kind in PACE_READ_KINDS
        entry(name)["batchable"] = entry(name).get("batchable", 0) + (reads and last_read.get(name, False))
        last_read[name] = reads
    import bisect
    starts = [at for at, _ in timeline]
    phases = {a[5]: timeline[bisect.bisect_right(starts, a[7]) - 1][1] if a[7] is not None and starts and a[7] >= starts[0]
              else "other" for a in agents}
    return {"branches": branches, "prompts": prompts, "you": you_gaps, "agents": agents, "checks": checks,
            "agent_phases": phases}


def pace_subagents(path: str, away: float) -> list:
    """[branch, seconds, review, tokens, kind, id, last record's time, first's] for each subagent this session
    started. Its seconds leave out each gap over `away`, as the session's do: a subagent resumed hours
    later did not work in between. Its kind comes from the description in its `.meta.json`; without
    one, a review agent is one whose first prompt says review, and any other is `other`."""
    found = []
    for sub in sorted(glob.glob(os.path.join(glob.escape(path[:-6]), "subagents", "*.jsonl"))):
        first = last = None
        try:
            said = str(json.loads(read(sub[:-6] + ".meta.json")).get("description") or "")
        except (OSError, ValueError, AttributeError):
            said = ""
        branch, review, tokens, requests, worked = "", False, {}, set(), 0.0
        for record in pace_records(sub):
            t = record["_t"]
            if first is None:
                first = t
                review = bool(re.search(r"\breview", pace_text(record["message"]["content"])[:3000], re.I))
            elif away >= t - last > 0:
                worked += t - last
            last = t if last is None else max(last, t)
            branch = branch or record.get("gitBranch") or ""
            used = pace_usage(record, requests) if record["type"] == "assistant" else None
            if used:
                pace_add(tokens, used)
        if first is not None:
            kind = pace_agent_kind(said) if said else "review" if review else "other"
            ident = re.sub(r"^agent-", "", os.path.basename(sub)[:-6])
            found.append([branch, round(worked, 1), kind == "review", tokens, kind, ident, last, first])
    return found


def pace_log_dirs(project: Project) -> list:
    """Claude Code's session-log folders for this clone and its worktrees, plus `pace.logs`."""
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    folder = os.path.join(home, "projects")
    names = {re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(r).rstrip(os.sep)) for r in (project.root, pace_root(project))}
    dirs = []
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if any(name == n or name.startswith(n + "--claude-worktrees-") for n in names):
                dirs.append(os.path.join(folder, name))
    for pattern in pace_config(project)["logs"]:
        dirs += [d for d in sorted(glob.glob(os.path.expanduser(pattern))) if os.path.isdir(d) and d not in dirs]
    return dirs


def pace_suite(project: Project) -> list:
    """The commands that run the whole suite — an agent running one breaks §15."""
    tests = project.config.get("tests") or {}
    found = [tests.get("all")] + [p.get("run") for p in tests.get("parts") or [] if isinstance(p, dict)]
    return [str(c).strip() for c in found if c and not PLACEHOLDER.search(str(c)) and str(c).strip()]


def pace_logs(project: Project, newer_than: float | None = None, say=None) -> dict:
    """{log path: what it says}, read once per size and mtime and kept in `.spry/pace/logs.json`."""
    conf = pace_config(project)
    suite = pace_suite(project)
    key = hashlib.sha256(json.dumps([PACE_VERSION, conf["away"], suite]).encode()).hexdigest()[:12]
    cache_path = os.path.join(pace_home(project), "logs.json")
    try:
        cache = json.loads(read(cache_path))
    except (OSError, ValueError):
        cache = {}
    known = cache.get("logs", {}) if cache.get("key") == key else {}
    found, fresh = {}, 0
    for folder in pace_log_dirs(project):
        for path in sorted(glob.glob(os.path.join(glob.escape(folder), "*.jsonl"))):
            try:  # a log deleted or rotated under us is simply not there
                stat = os.stat(native(path))
                subs = glob.glob(os.path.join(glob.escape(path[:-6]), "subagents", "*.jsonl"))
                subs += glob.glob(os.path.join(glob.escape(path[:-6]), "subagents", "*.meta.json"))
                sign = [stat.st_size, int(stat.st_mtime), sum(os.path.getsize(native(s)) for s in subs)]
            except OSError:
                continue
            old = known.get(path)
            if old and old.get("sign") == sign:
                found[path] = old
                continue
            if newer_than is not None and stat.st_mtime < newer_than:
                if old:
                    found[path] = old
                continue
            try:
                found[path] = {"sign": sign, **pace_read_log(path, conf["away"], suite)}
                fresh += 1
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
                if say:
                    say(f"  skipped {os.path.basename(path)}: {error}")
    if fresh:
        keep = {**known, **found} if newer_than is not None else found
        try:
            os.makedirs(native(os.path.dirname(cache_path)), exist_ok=True)
            write(cache_path, json.dumps({"key": key, "logs": keep}) + "\n")
        except OSError:
            pass
    return found


def pace_steps(project: Project) -> list:
    try:
        lines = read(os.path.join(pace_home(project), "steps.jsonl")).split("\n")
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            out.append(json.loads(line)) if line.strip() else None
        except ValueError:
            continue
    return out


def pace_branch_map(project: Project) -> dict:
    """{branch: slice ID} — a slice's `branch:`, else the branch named after its file."""
    out = {}
    for item in project.items.values():
        if item.type != "slice":
            continue
        out.setdefault(slice_branch(item), item.id)
        if branch_of(item):
            out[branch_of(item)] = item.id
    return out


def file_kinds(project: Project):
    """`kind(path)` → `generated`, `test`, `document` or `source`: one reading of what a changed file is,
    for every count that splits a diff. `checks.generated` first, then `tests.match`, then
    `checks.docs` (by default `spry/**` and `**/*.md` — a slice's own files, and any falsify file
    beside it, among them); the rest is source."""
    generated, tests = generated_globs(project), project._test_globs()
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    seen = {}

    def kind(path: str) -> str:
        if path not in seen:
            seen[path] = ("generated" if any(g.match(path) for g in generated) else
                          "test" if any(g.match(path) for g in tests) else
                          "document" if any(g.match(path) for g in docs) else "source")
        return seen[path]
    return kind


def numstat_kinds(text: str, kind) -> dict:
    """{kind: lines changed} from `git --numstat` output."""
    out = {}
    for row in text.split("\n"):
        parts = row.split("\t")
        if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
            k = kind(parts[2])
            out[k] = out.get(k, 0) + int(parts[0]) + int(parts[1])
    return out


def pace_lines(project: Project) -> dict:
    """{slice ID: (lines changed, generated lines, {kind: lines})}, from the `Slice:` trailer of each
    squash commit on the main branch. Files under `checks.generated` are counted apart; the split
    is by `file_kinds`."""
    done = git(project.root, "log", main_branch(project), "--format=%x1e%B", "--numstat", "--no-renames", "--relative")
    out, generated, kind = {}, generated_globs(project), file_kinds(project)
    for chunk in done.stdout.split("\x1e") if done.returncode == 0 else []:
        named = re.search(r"^Slice:\s*(\S+)\s*$", chunk, re.M)
        lines, made = numstat_lines(chunk, generated)
        if named and (lines or made):
            out[named.group(1)] = (lines, made, numstat_kinds(chunk, kind))
    return out


def pace_written(s: dict) -> dict:
    """What a slice wrote, from its split: document lines per 100 lines of code (tests and source), and
    test lines per source line. Each None where its count is missing or would divide by nothing."""
    split = s.get("split") or {}
    code = split.get("test", 0) + split.get("source", 0)
    return {"document lines per 100 code lines": split.get("document", 0) * 100 / code if split and code else None,
            "test lines per source line": split.get("test", 0) / split["source"] if split.get("source") else None}


def pace_bugs(project: Project) -> dict | None:
    """{slice ID: [[bug ID, severity]]} — the bugs that name the slice in `introduced_by`, dropped ones
    left out. None while no bug in the plan names a slice: the count is then unknown, not zero."""
    out, named = {}, False
    for bug in sorted(project.of_type("bug"), key=lambda b: natural_key(b.id)):
        if gone(bug):
            continue
        for slice_id in introduced_by(bug):
            named = True
            out.setdefault(slice_id, []).append([bug.id, str(bug.fm.get("severity") or "")])
    return out if named else None


def pace_bugs_said(bugs: list) -> str:
    return ", ".join(f"{ident} ({severity})" if severity else ident for ident, severity in bugs)


def pace_add(into: dict, more: dict) -> None:
    for key, value in more.items():
        into[key] = into.get(key, 0) + value


def pace_lone_line(s: dict, top: int = 4) -> str:
    """The calls that went alone, by what they were, the most first: `Read 41%, Bash git 22%, …`."""
    kinds, lone = s.get("lone_kinds") or {}, s.get("lone", 0)
    if not kinds or not lone:
        return "by kind: not recorded"
    ranked = sorted(kinds.items(), key=lambda kv: (-kv[1], kv[0]))
    return "alone: " + ", ".join(f"{k} {pace_share(n, lone)}" for k, n in ranked[:top]) + (", …" if len(ranked) > top else "")


def pace_lock_wait(s: dict, waits: list, start: float, end: float, phase: str, kind: str) -> None:
    """Move a gate or falsify call's wait for the check lock from its kind to `lock`. The call is
    matched to the first unmatched step-log line of its slice that ended inside it; a call with no
    match keeps its time, so the lock can be under-counted, never over."""
    for line in waits:
        if not line[2] and start - 1 <= line[0] <= end + 5:
            line[2] = True
            cell = s["phases"].setdefault(phase, {})
            moved = min(line[1], end - start, s["kinds"].get(kind, 0), cell.get(kind, 0))
            for kinds in (s["kinds"], cell):
                kinds[kind] = kinds.get(kind, 0) - moved
                kinds["lock"] = kinds.get("lock", 0) + moved
            return


def pace_slices(project: Project, logs: dict, only: str | None = None) -> dict:
    """{slice ID: its numbers} from the session logs, the step log and the summaries kept in
    `.spry/pace/slices/` — a summary outlives the logs it came from."""
    by_branch = pace_branch_map(project)
    slices = {}

    def spot(slice_id):
        return slices.setdefault(slice_id, {"id": slice_id, "kinds": {}, "phases": {}, "first": None, "last": None,
                                            "sessions": 0, "prompts": 0, "questions": 0, "compactions": 0,
                                            "reviews": [], "limit": 0, "slowest": [], "suite": 0, "gates": [],
                                            "log_gates": [], "tokens": {}, "phase_tokens": {}, "sub_phase_tokens": {}, "sub_tokens": {},
                                            "tool_requests": 0, "lone": 0, "lone_kinds": {}, "batchable": 0, "knowledge": 0, "requests": 0,
                                            "peak": 0, "close": None, "agents": 0, "falsify": [], "subs": {}})
    steps = pace_steps(project)
    waits = {}   # (slice ID, command) → [[at, seconds waited for the lock, matched]]
    for step in steps:
        slice_id = by_branch.get(step.get("branch", ""))
        if slice_id and step.get("command") in ("gate", "falsify") and step.get("waited"):
            waits.setdefault((slice_id, step["command"]), []).append([step.get("at", 0), step["waited"], False])
    prompts = sorted((t, path) for path, data in logs.items() for t in data.get("prompts", []))
    times = [p[0] for p in prompts]
    import bisect
    for path, data in logs.items():
        for branch, d in data["branches"].items():
            slice_id = by_branch.get(branch)
            if not slice_id or (only and slice_id != only) or d["first"] is None:
                continue
            s = spot(slice_id)
            pace_add(s["kinds"], d["kinds"])
            for phase, kinds in d["phases"].items():
                pace_add(s["phases"].setdefault(phase, {}), kinds)
            s["first"] = d["first"] if s["first"] is None else min(s["first"], d["first"])
            s["last"] = d["last"] if s["last"] is None else max(s["last"], d["last"])
            s["sessions"] += 1
            for key in ("prompts", "questions", "compactions", "limit", "suite", "tool_requests", "lone", "batchable", "knowledge"):
                s[key] += d.get(key, 0)
            pace_add(s["lone_kinds"], d.get("lone_kinds") or {})
            s["slowest"] = sorted(s["slowest"] + d["slowest"], reverse=True)[:5]
            s["log_gates"] += d["gates"]
            pace_add(s["tokens"], d.get("tokens") or {})
            for phase, used in (d.get("phase_tokens") or {}).items():
                pace_add(s["phase_tokens"].setdefault(phase, {}), used)
            s["requests"] += d.get("requests", 0)
            s["peak"] = max(s["peak"], d.get("peak", 0))
            if d.get("close") and (s["close"] is None or d["close"][0] < s["close"][0]):
                s["close"] = d["close"]   # the first time the slice entered its close, across sessions
        for start, end, branch, phase in data.get("you", []):
            slice_id = by_branch.get(branch)
            if slice_id not in slices:
                continue
            i, j = bisect.bisect_right(times, start), bisect.bisect_left(times, end)
            if any(prompts[x][1] != path for x in range(i, j)):
                s, gap = slices[slice_id], end - start
                for kinds in (s["kinds"], s["phases"].setdefault(phase, {})):
                    kinds["you"] = kinds.get("you", 0) - gap
                    kinds["elsewhere"] = kinds.get("elsewhere", 0) + gap
        for start, end, branch, phase, kind in data.get("checks", []):
            slice_id = by_branch.get(branch)
            if slice_id in slices:
                pace_lock_wait(slices[slice_id], waits.get((slice_id, kind), []), start, end, phase, kind)
        for branch, seconds, review, *more in data.get("agents", []):
            if by_branch.get(branch) not in slices:
                continue
            s = slices[by_branch[branch]]
            s["agents"] += 1
            pace_add(s["sub_tokens"], more[0] if more else {})
            if more and len(more) > 2:
                phase = (data.get("agent_phases") or {}).get(more[2], "other")
                pace_add(s["sub_phase_tokens"].setdefault(phase, {}), more[0])
            cell = s["subs"].setdefault(more[1] if len(more) > 1 else "review" if review else "other",
                                        {"n": 0, "seconds": 0, "tokens": {}})
            cell["n"] += 1
            cell["seconds"] += seconds
            pace_add(cell["tokens"], more[0] if more else {})
            if review:
                s["reviews"].append(seconds)
    for step in steps:
        slice_id = by_branch.get(step.get("branch", ""))
        if not slice_id or (only and slice_id != only):
            continue
        if step.get("command") == "gate":
            spot(slice_id)["gates"].append(step)
        elif step.get("command") == "falsify":
            spot(slice_id)["falsify"].append({k: step[k] for k in ("at", "seconds", "controls", "caught", "survived",
                                                                  "unreliable") if k in step})
    lines = {} if only else pace_lines(project)  # a slice at merge-check has no squash commit yet
    folder = os.path.join(pace_home(project), "slices")
    for slice_id, s in slices.items():
        if not s["gates"]:  # no step log (before CH-44, or another clone): the gate's own output
            s["gates"] = [{"fast": g["fast"], "ok": g["ok"], "tests": g["tests"], "retried": g["retried"],
                           "steps": [[n, v, True] for n, v in g["steps"].items()], "at": g["at"]} for g in s["log_gates"]]
        del s["log_gates"]
        s["lines"], s["generated"], s["split"] = lines.get(slice_id) or (None, None, None)
    kept = glob.glob(os.path.join(glob.escape(folder), "*.json"))
    for path in kept:
        slice_id = os.path.basename(path)[:-5]
        if only and slice_id != only:
            continue
        try:
            stored = json.loads(read(path))
        except (OSError, ValueError):
            continue
        if slice_id not in slices or pace_active(stored) > pace_active(slices[slice_id]):
            if slice_id in lines:
                stored["lines"], stored["generated"], stored["split"] = lines[slice_id]
            slices[slice_id] = stored
    bugs = pace_bugs(project)
    for slice_id, s in slices.items():
        item = project.items.get(slice_id)
        if item is not None:   # what the plan records: read on every run, so a kept summary follows the files
            s["bugs"] = None if bugs is None else bugs.get(slice_id, [])
            # light as planned and as built: level 0, and no more code than the light limit
            s["rigor"] = 0 if (item.type == "slice" and rigor_of(project, item) == 0
                               and (s.get("lines") or 0) <= light_config(project)["max_lines"]) else 1
            for key, read_it in (("design", design_review), ("review", close_review), ("choices", choices_taken),
                                 ("returned", falsify_outcomes)):
                found = read_it(item.text)
                if found is not None:
                    s[key] = found
        if item is not None and item.state == "closed" and s["first"] is not None:
            try:
                os.makedirs(native(folder), exist_ok=True)
                write(os.path.join(folder, f"{slice_id}.json"), json.dumps(s) + "\n")
            except OSError:
                pass
    return slices


def pace_active(s: dict) -> float:
    return sum(v for k, v in s["kinds"].items() if k != "away")


def pace_group(s: dict, kinds) -> float:
    return sum(s["kinds"].get(k, 0) for k in kinds)


def pace_time(seconds: float) -> str:
    seconds = int(round(seconds))
    if seconds >= 3600:
        return f"{seconds // 3600}h{seconds % 3600 // 60:02d}"
    return f"{seconds // 60}m{seconds % 60:02d}"


def pace_share(part: float, whole: float) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "–"


def pace_median(values: list):
    values = sorted(v for v in values if v is not None)
    if not values:
        return None
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2


def pace_quartiles(values) -> tuple | None:
    """(p25, median, p75) of the values there are; None when there are none."""
    values = sorted(v for v in values if v is not None)
    if not values:
        return None
    return values[len(values) // 4], pace_median(values), values[3 * len(values) // 4]


def pace_full_gates(s: dict) -> list:
    return [g for g in s["gates"] if not g.get("fast") and g.get("skipped") != "failed"]


def pace_spend(tokens: dict, weights: dict) -> float:
    """Tokens as input-token equivalents (`pace.token_weights`)."""
    return sum((tokens or {}).get(kind, 0) * weight for kind, weight in weights.items())


def pace_tokens(count) -> str:
    if count is None:
        return "–"
    if count >= 999_950:
        return f"{count / 1e6:.1f}M"
    return f"{count / 1e3:.0f}k" if count >= 1000 else f"{count:.0f}"


def pace_bucket(lines, buckets) -> str | None:
    """The size bucket a slice of `lines` changed lines falls in (`pace.buckets`), as its label."""
    if not lines:
        return None
    edges = [0] + list(buckets)
    for low, high in zip(edges, edges[1:]):
        if lines < high:
            return f"under {high}" if not low else f"{low}–{high - 1}"
    return f"{edges[-1]} or more"


def pace_token_numbers(s: dict, weights: dict) -> dict | None:
    """A slice's spend, the main session and its subagents apart; None when no log gave a count."""
    main, sub = pace_spend(s.get("tokens"), weights), pace_spend(s.get("sub_tokens"), weights)
    if not main and not sub:
        return None
    return {"spend": main + sub, "main": main, "sub": sub, "requests": s.get("requests", 0), "agents": s.get("agents", 0),
            "peak": s.get("peak") or None, "close": s["close"][1] if s.get("close") else None,
            "per100": (main + sub) / s["lines"] * 100 if s.get("lines") else None}


def pace_falsify(s: dict) -> dict | None:
    """Every `falsify run` of a slice, summed, and its last run alone."""
    runs = sorted(s.get("falsify") or [], key=lambda r: r.get("at", 0))
    if not runs:
        return None
    out = {k: sum(r.get(k, 0) for r in runs) for k in ("controls", "caught", "survived", "unreliable", "seconds")}
    return {**out, "runs": len(runs), "last": runs[-1],
            "each": out["seconds"] / out["controls"] if out["controls"] else None}


def pace_retry_lost(gate: dict) -> float:
    """Seconds a gate's first attempt took before its quiet retry. A line from before CH-57 did not
    record it: there, the gate's seconds less its steps' — the retried step holds only its second run."""
    if not gate.get("retried"):
        return 0.0
    if "retry_lost" in gate:
        return float(gate["retry_lost"])
    if "seconds" not in gate:
        return 0.0
    return max(0.0, float(gate["seconds"]) - sum(seconds for _name, seconds, *_ in gate.get("steps", [])))


def pace_reruns(s: dict) -> dict:
    """Gates run more than once: full gates that ran tests, how many of those ran on code a full
    gate had already tested, quiet retries and the time their first attempts took, and lock waits."""
    tested = sorted((g for g in pace_full_gates(s) if g.get("tests")), key=lambda g: g.get("at", 0))
    codes, same, rebased = set(), 0, 0
    for before, g in zip([None] + tested, tested):
        if g.get("code") in codes:
            same += 1
        if g.get("code"):
            codes.add(g["code"])
        # The branch moved onto a newer main branch since the last full gate: the code changed under it,
        # not by the slice's work. Only a gate that logs its fork point (0.112.0) can say so.
        if before and before.get("base") and g.get("base") and g["base"] != before["base"]:
            rebased += 1
    retried = [g for g in s.get("gates", []) if g.get("retried")]
    return {"tested": len(tested), "repeats": max(0, len(tested) - 1 - rebased), "same": same, "rebased": rebased,
            "retries": len(retried), "lost": sum(pace_retry_lost(g) for g in retried)}


def pace_test_step(name: str) -> bool:
    """A gate step that runs tests, not a check."""
    return "test" in name or name.startswith("failed files")


def pace_red_steps(g: dict) -> list:
    """The steps that went red in one gate; empty in a log line from before steps were marked."""
    return [name for name, _seconds, *ok in g.get("steps", []) if ok and not ok[0]]


def pace_failed_full(s: dict) -> dict:
    """{step: red full gates} for a slice — the step a failed full gate went red in, a test step
    or a check; `None` counts a failed full gate whose step was not recorded."""
    out = {}
    for g in pace_full_gates(s):
        if not g.get("ok", True):
            pace_add(out, dict.fromkeys(pace_red_steps(g) or [None], 1))
    return out


def pace_red_checks(s: dict) -> dict:
    """{check: {runs, rules: {rule: times}, rule_runs: {rule: red runs}}} — each check that failed a
    gate of this slice, fast or full, and the rules its output named (recorded from CH-61 on). A
    test step is not a check."""
    out = {}
    for g in s.get("gates", []):
        for name in pace_red_steps(g):
            if pace_test_step(name):
                continue
            cell = out.setdefault(name, {"runs": 0, "rules": {}, "rule_runs": {}})
            cell["runs"] += 1
            rules = (g.get("red") or {}).get(name) or {}
            pace_add(cell["rules"], rules)
            pace_add(cell["rule_runs"], dict.fromkeys(rules, 1))
    return out


def pace_subs(s: dict, weights: dict) -> list:
    """[(kind, agents, seconds of their own work, spend)] for a slice's subagents, in PACE_AGENTS' order."""
    subs = s.get("subs") or {}
    return [(kind, subs[kind]["n"], subs[kind]["seconds"], pace_spend(subs[kind].get("tokens"), weights))
            for kind in PACE_AGENTS if kind in subs]


def pace_flag_pairs(project: Project, s: dict) -> list:
    """What stands out in one slice — (the kind of flag, the line with its number). Flags describe; they never judge."""
    conf = pace_config(project)["flags"]
    active = pace_active(s) or 1
    full = pace_full_gates(s)
    out = []
    add = lambda kind, line: out.append((kind, line))
    failed = sum(1 for g in full if not g.get("ok", True))
    if failed:
        red = pace_failed_full(s)
        named = sorted(((n, k) for k, n in red.items() if k), key=lambda x: (-x[0], x[1]))
        tests = any(pace_test_step(k) for _n, k in named)
        checks = any(not pace_test_step(k) for _n, k in named)
        hint = ("the step's tests while building (`slices.steps.tests`) and `gate --failed` catch that earlier"
                if tests and not checks else
                "fast checks while building catch the checks earlier; `gate --failed` reruns the tests" if tests else
                "fast checks while building catch most of that earlier")
        add("the full gate failed", f"the full gate failed {failed}×" + (": " + ", ".join(f"{k} {n}×" for n, k in named) if named else "")
                   + " — " + hint)
    r = pace_reruns(s)
    if r["repeats"]:
        add("tests ran through the full gate more than once", f"tests ran through the full gate {r['repeats'] + 1}×"
                   + (f", besides {r['rebased']} after a rebase" if r["rebased"] else "") + " — §15 expects one full gate")
    passed, again = set(), 0
    for g in sorted(full, key=lambda g: g.get("at", 0)):
        code = g.get("code")
        if code and g.get("tests") and code in passed and not (g.get("force") or g.get("full")):
            again += 1
        if code and g.get("ok", True):
            passed.add(code)
    if again:
        add("tests ran again on code that had passed", f"tests ran again {again}× on code that had passed — the stamp missed: a spry bug, worth /spry:contribute")
    retried = sum(1 for g in s["gates"] if g.get("retried"))
    if retried:
        lost = sum(pace_retry_lost(g) for g in s["gates"])
        add("quiet retries", f"{retried} quiet retr{'y' if retried == 1 else 'ies'}" + (f", {pace_time(lost)} lost to the first attempt" if lost >= 1 else "")
                   + " — the machine was loaded, or a test is flaky")
    reran = [g for g in s["gates"] if "rerun" in g]
    if reran:
        rescued = sum(1 for g in reran if g.get("rescued"))
        add("reruns of the failed files", f"{len(reran)} rerun{'s' if len(reran) != 1 else ''} of only the failed files, "
                                          f"{rescued} rescued, {pace_time(sum(float(g['rerun']) for g in reran))} in all"
                                          + (" — a flaky test" if rescued else ""))
    if s.get("limit"):
        add("calls ran to the 10-minute limit", f"{s['limit']} call{'s' if s['limit'] != 1 else ''} ran to the agent's 10-minute limit — a wait that belonged in the background, or a hung test")
    asked = s.get("tool_requests", 0)
    # Only one read right after another could have gone in one request: an edit after a read, or a
    # read of what a run printed, waits on the call before it. A summary from before 0.112.0 has no count.
    if asked >= PACE_LONE_MIN and "batchable" in s and s["batchable"] / asked > conf["lone_share"]:
        add("one tool call a request", f"{pace_share(s['batchable'], asked)} of {asked} requests that called a tool were one read "
                   "right after another — " + pace_lone_line(s) + " — each re-reads the whole session: independent reads "
                   "go in one call (slicing.md *While building*)")
    session = s["kinds"].get("session", 0)
    if session / active > conf["session_share"]:
        add("waiting on another session", f"waiting on another session took {pace_share(session, active)} ({pace_time(session)})")
    lock = s["kinds"].get("lock", 0)
    if lock / active > conf["lock_share"]:
        add("waiting for the check lock", f"waiting for the check lock took {pace_share(lock, active)} ({pace_time(lock)}) — other sessions' gates held it")
    merge = s["phases"].get("merge", {})
    merge_all = sum(merge.values())
    merge_you = merge.get("you", 0) + merge.get("question", 0)
    if merge_all >= 600 and merge_you / merge_all > conf["merge_wait_share"]:
        add("the merge waited on you", f"the merge waited on you for {pace_share(merge_you, merge_all)} of its {pace_time(merge_all)}")
    item = getattr(project, "items", {}).get(s.get("id"))
    steps = len(slice_steps(item.text)) if item is not None and item.type == "slice" else 0
    # A slice built in steps has one review agent per step and one for the seams between them.
    if len(s.get("reviews", [])) > conf["review_agents"] + (steps if steps > 1 else 0):
        add("more review agents than expected", f"{len(s['reviews'])} review agents — the slice may be too big, or its work order unclear")
    if s.get("compactions"):
        add("compactions", f"{s['compactions']} compaction{'s' if s['compactions'] != 1 else ''} — the slice outgrew one context")
    falsify = s["kinds"].get("falsify", 0)
    if falsify / active > conf["falsify_share"]:
        add("falsify took long", f"falsify took {pace_share(falsify, active)} ({pace_time(falsify)}) — `falsify.parallel` or `falsify.setup`")
    if s.get("suite"):
        add("the agent ran the whole suite", f"the agent ran the whole suite {s['suite']}× — §15 leaves that to CI and /spry:test-all")
    return out


def pace_flags(project: Project, s: dict) -> list:
    return [line for _kind, line in pace_flag_pairs(project, s)]


def pace_by_level(chosen: list, numbers: dict) -> list:
    """Light slices against the rest of their size (§25): what skipping the design review and reading
    the diff once saved, and what it let through. Absent until a slice is light."""
    if not any(s.get("rigor") == 0 for s in chosen):
        return []
    cap = max((s.get("lines") or 0) for s in chosen if s.get("rigor") == 0)
    rows = ["", "## By level", "", f"Light slices (level 0) against the level 1 slices no bigger than the largest of them "
            f"({cap} lines). Fewer than 10 on a side is a reading, not a difference.", "",
            "| level | slices | spend | spend per 100 lines | review agents | review at close: Blocker | Should | bugs filed later |",
            "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for level, name in ((0, "0 · light"), (1, "1")):
        group = [s for s in chosen if s.get("rigor", 1) == level and s.get("lines") and s["lines"] <= cap]
        if not group:
            continue
        tokens = [numbers.get(s["id"]) or {} for s in group]
        reviews = [s["review"] for s in group if s.get("review")]
        later = [len(s["bugs"]) for s in group if s.get("bugs") is not None]
        def mean(values):
            return f"{sum(values) / len(values):.2f}" if values else "–"
        rows.append(f"| {name} | {len(group)} | {pace_tokens(pace_median([t.get('spend') for t in tokens]))} | "
                    f"{pace_tokens(pace_median([t.get('per100') for t in tokens]))} | {mean([len(s.get('reviews', [])) for s in group])} | "
                    f"{mean([r.get('blockers', 0) for r in reviews])} | {mean([r.get('shoulds', 0) for r in reviews])} | "
                    + (f"{sum(later)} ({sum(later) / len(later):.2f} a slice)" if later else "–") + " |")
    return rows


PACE_OFTEN = (6, 1 / 3)   # with this many slices, a flag in more than this share of them is marked


def pace_flags_counted(project: Project, chosen: list) -> list:
    """The flags by kind, with the slices each is on. One in more than a third of the slices is marked:
    a rule broken that often is not being read, and wording it again has not helped."""
    counts = {}
    for s in chosen:
        for kind in {kind for kind, _line in pace_flag_pairs(project, s)}:
            counts[kind] = counts.get(kind, 0) + 1
    if not counts:
        return []
    least, share = PACE_OFTEN
    rows = ["## Flags, counted", "", "| flag | slices | share |", "|---|---:|---:|"]
    often = []
    for kind, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        marked = len(chosen) >= least and n / len(chosen) > share
        often += [kind] if marked else []
        rows.append(f"| {'**' + kind + '**' if marked else kind} | {n} | {pace_share(n, len(chosen))} |")
    if often:
        rows += ["", f"In bold: on more than a third of the {len(chosen)} slices. A rule broken that often is not fixed by "
                 "wording it again — the tool or the config has to do it, or the flag's threshold (`pace.flags`) is wrong."]
    return rows + [""]


PACE_HOOKS_ON = ("session", "link_fields", "cited_criteria", "check_edit", "merge", "check_stop", "step_commit", "session_end",
                 "long_checks")


def pace_guards(project: Project, chosen: list, numbers: dict) -> list:
    """Config values that turn one of spry's limits off, or set it looser than spry ships it — each beside
    what the slices in range did. It describes; whether the value is right is the reader's call."""
    conf = project.config.get("slices") or {}
    out = []
    def was(value, default):
        return "is off (0)" if not value else f"is {value}"
    given = conf.get("fresh_context", FRESH_CONTEXT)
    limit = fresh_context(project)
    if not limit or limit > FRESH_CONTEXT:
        peaks = [t["peak"] for t in numbers.values() if t and t.get("peak")]
        over = sum(1 for v in peaks if v > FRESH_CONTEXT)
        seen = (f"{over} of {len(peaks)} slices peaked above the default, median peak {pace_tokens(pace_median(peaks))}"
                if peaks else "no slice in range has a measured context")
        out.append(f"- `slices.fresh_context` {was(limit and given, FRESH_CONTEXT)} — spry ships {FRESH_CONTEXT}: {seen}; "
                   + ("no session is told to start fresh" if not limit or (peaks and max(peaks) <= limit) else
                      "a session is told to start fresh only above it"))
    steps = steps_config(project)
    cap = steps["max_lines"]
    if not cap or cap > STEP_DEFAULTS["max_lines"]:
        sized = [s for s in chosen if s.get("lines")]
        big = [s for s in sized if s["lines"] > STEP_DEFAULTS["max_lines"]]
        def later(group):
            known = [len(s["bugs"]) for s in group if s.get("bugs") is not None]
            return f"{sum(known)} bug{'' if sum(known) == 1 else 's'} filed later ({sum(known) / len(known):.2f} a slice)" if known else "bugs filed later unknown"
        seen = (f"{len(big)} of {len(sized)} slices changed more than the default — {later(big)}, against "
                f"{later([s for s in sized if s not in big])} in the rest" if big else
                f"none of {len(sized)} slices changed more than the default")
        out.append(f"- `slices.steps.max_lines` {was(cap, 0)} — spry ships {STEP_DEFAULTS['max_lines']}: {seen}")
    if steps["max"] > STEP_DEFAULTS["max"]:
        counts = [len(slice_steps(i.text)) for i in (project.items.get(s["id"]) for s in chosen) if i is not None and i.type == "slice"]
        over = sum(1 for n in counts if n > STEP_DEFAULTS["max"])
        out.append(f"- `slices.steps.max` is {steps['max']} — spry ships {STEP_DEFAULTS['max']}: {over} of {len(counts)} slices have more steps than the default")
    hooks = project.config.get("hooks") or {}
    off = [k for k in PACE_HOOKS_ON if hooks.get(k) is False]
    if off:
        out.append("- hooks switched off: " + ", ".join(f"`hooks.{k}`" for k in off) + " — what each one checked is no longer checked as the agent works")
    if not out:
        return []
    return ["## Limits loosened or off", "", "Each is this project's choice, set beside what its slices did.", ""] + out + [""]


PACE_UPDATE = "spry update"
PACE_CHANGES_SHOWN = 5   # the newest change points on the page; every spry update is shown besides


def pace_changes(project: Project) -> list:
    """[(time, what)] — each dated change to how the project runs spry: a process-changes row, a
    commit that changed the config (a new `spry_baseline` among them)."""
    from datetime import datetime
    out = []
    log = os.path.join(project.spry, "knowledge", "process-changes.md")
    try:
        text = read(log)
    except OSError:
        text = ""
    for line in text.split("\n"):
        cells = table_cells(line) if line.lstrip().startswith("|") else []
        if len(cells) > 1 and DATE.match(cells[0].strip()):
            out.append((datetime.strptime(cells[0].strip(), "%Y-%m-%d").timestamp(), f"process change: {cells[1].strip()}"))
    config = os.path.relpath(os.path.join(project.spry, "spry.config.json"), project.root)
    done = git(project.root, "log", "--format=%ct%x09%h %s", "--", config)
    # A commit that changed the `spry` version is an update: the page always lists it (`pace_page`).
    updates = git(project.root, "log", "--format=%h", "-G", '"spry"[[:space:]]*:', "--", config)
    updated = set(updates.stdout.split()) if updates.returncode == 0 else set()
    for line in done.stdout.split("\n") if done.returncode == 0 else []:
        if "\t" in line:
            stamp, what = line.split("\t", 1)
            out.append((float(stamp), f"{PACE_UPDATE if what.split(' ', 1)[0] in updated else 'config'}: {what}"))
    return sorted(out)


def pace_point(project: Project, point: str) -> tuple:
    """(time, label) for `--compare`: a date, a CH-n taken (its process-changes row) or a commit."""
    from datetime import datetime
    if DATE.match(point):
        return datetime.strptime(point, "%Y-%m-%d").timestamp(), "the day you named"
    if re.match(r"^CH-\d+$", point):
        for t, what in pace_changes(project):
            if re.search(rf"\b{point}\b", what):
                return t, what
        raise PlanError(f"no process-changes row or config commit names {point}")
    done = git(project.root, "show", "-s", "--format=%ct%x09%h %s", point)
    if done.returncode != 0 or "\t" not in done.stdout:
        raise PlanError(f"{point} is not a date (YYYY-MM-DD), a CH-n or a commit")
    stamp, what = done.stdout.strip().split("\t", 1)
    return float(stamp), what


def pace_merged(slices: list, changes: list) -> list:
    """Changes with no slice ending between them become one: their before and after are the same."""
    out = []
    for at, label in changes:
        label = label if len(label) <= 100 else label[:99] + "…"
        if out and not any(out[-1][0] < s["last"] <= at for s in slices):
            out[-1] = (at, out[-1][1] + "; " + label)
        else:
            out.append((at, label))
    return out


PACE_COUNTED = ("full gates failed", "full gates failed in tests", "quiet retries", "time lost to quiet retries",
                "reruns of the failed files", "time in reruns of the failed files",
                "full gates repeated on unchanged code", "full gates after a rebase",
                "falsify controls", "falsify controls survived", "fast checks failed", "questions asked",
                "design-review Blockers", "design-review Blockers that changed the plan", "review Blockers", "review Shoulds",
                "review findings rejected",
                "choices taken without asking", "bugs filed later")   # a mean per slice that has the number; every other measure is a median
# What a slice is set against slices of its own size by, each as p25 / median / p75.
PACE_SIZED = ("spend per 100 lines", "active time per 100 lines", "context entering close")


def pace_measures(s: dict, weights: dict | None = None) -> dict:
    active = pace_active(s)
    full = pace_full_gates(s)
    out = {"active time": active}
    for name, kinds in PACE_GROUPS:
        out[f"{name} share"] = pace_group(s, kinds) / active if active else None
    reruns, falsify = pace_reruns(s), pace_falsify(s) or {}
    tokens = pace_token_numbers(s, weights or PACE_WEIGHTS) or {}
    out["full gates failed"] = sum(1 for g in full if not g.get("ok", True))
    out["full gates failed in tests"] = sum(1 for g in full if not g.get("ok", True)
                                            and any(pace_test_step(k) for k in pace_red_steps(g)))
    out["quiet retries"] = reruns["retries"]
    out["time lost to quiet retries"] = reruns["lost"]
    reran = [g for g in s.get("gates", []) if "rerun" in g]   # tests.retry_files (CH-174)
    out["reruns of the failed files"] = len(reran)
    out["time in reruns of the failed files"] = sum(float(g["rerun"]) for g in reran)
    out["full gates repeated on unchanged code"] = reruns["same"]
    out["full gates after a rebase"] = reruns["rebased"] if any(g.get("base") for g in full) else None
    out["falsify controls"] = falsify.get("controls", 0)
    out["falsify controls survived"] = falsify.get("survived", 0)
    out["active time per 100 lines"] = active / s["lines"] * 100 if s.get("lines") else None
    out["spend"] = tokens.get("spend")
    out["spend per 100 lines"] = tokens.get("per100")
    out["peak context"] = tokens.get("peak")
    out["context entering close"] = tokens.get("close")
    out["fast checks failed"] = sum(c["runs"] for c in pace_red_checks(s).values())
    out["questions asked"] = s.get("questions", 0)
    out["design-review Blockers"] = s["design"]["blockers"] if s.get("design") else None
    out["review Blockers"] = s["review"]["blockers"] if s.get("review") else None
    out["review Shoulds"] = s["review"]["shoulds"] if s.get("review") else None
    out["review findings rejected"] = review_rejected(s["review"]) if s.get("review") else None
    out["design-review Blockers that changed the plan"] = (s.get("design") or {}).get("changed")
    out["choices taken without asking"] = s.get("choices")
    out["bugs filed later"] = None if s.get("bugs") is None else len(s["bugs"])
    out.update(pace_written(s))
    out["knowledge lines read"] = s.get("knowledge")   # None in a summary from before 0.112.0
    return out


def pace_shown(key: str, value) -> str:
    if value is None:
        return "–"
    if key.endswith("share"):
        return f"{100 * value:.0f}%"
    if key.startswith(("active", "time lost")):
        return pace_time(value)
    if key.startswith(("spend", "peak", "context")):
        return pace_tokens(value)
    return f"{value:.2f}"


def pace_spread(key: str, quartiles: tuple) -> str:
    return " / ".join(pace_shown(key, v) for v in quartiles)


def pace_compare_sizes(slices: list, at: float, weights: dict | None, buckets) -> list:
    """Markdown: within each size bucket, the slices ended after `at` against the 20 before it, as
    p25 / median / p75 — then the bugs later filed against them, per slice. A bucket needs 10 slices
    before; one slice after is already a reading."""
    rows, bugs = [], []
    for label in [pace_bucket(n, buckets) for n in [1] + list(buckets)]:
        group = sorted((s for s in slices if pace_bucket(s.get("lines"), buckets) == label), key=lambda s: s["last"])
        before = [pace_measures(s, weights) for s in group if s["last"] <= at][-20:]
        after = [pace_measures(s, weights) for s in group if s["last"] > at][:20]
        for key in PACE_SIZED:
            was, now = [m[key] for m in before if m[key] is not None], [m[key] for m in after if m[key] is not None]
            if len(was) >= 10 and now:
                rows.append(f"| {label} | {key} | {len(was)} | {pace_spread(key, pace_quartiles(was))} | "
                            f"{len(now)} | {pace_spread(key, pace_quartiles(now))} |")
        was, now = ([m["bugs filed later"] for m in side if m["bugs filed later"] is not None] for side in (before, after))
        if len(was) >= 10 and now:
            bugs.append(f"| {label} | {len(was)} | {sum(was)} | {sum(was) / len(was):.2f} | "
                        f"{len(now)} | {sum(now)} | {sum(now) / len(now):.2f} |")
    out = []
    if rows:
        out += ["Slices of one size, as p25 / median / p75 (`pace.buckets`). With fewer than 10 after the change, the "
                "row shows where they fall against the earlier slices; it is not yet a difference.", "",
                "| lines changed | | before | p25 / median / p75 | after | p25 / median / p75 |", "|---|---|---:|---:|---:|---:|"] + rows + [""]
    if bugs:
        out += ["Bugs filed later against slices of one size (`introduced_by`). A slice merged lately has had less "
                "time for its bugs to be found, so the later side reads low until it has aged as long.", "",
                "| lines changed | before | bugs | per slice | after | bugs | per slice |", "|---|---:|---:|---:|---:|---:|---:|"] + bugs + [""]
    return out


def pace_compare(slices: list, at: float, label: str, weights: dict | None = None, buckets=None) -> list:
    """Markdown: the slices ended after `at` against as many ended before it, by median — then, with
    `buckets`, each size bucket by itself."""
    after = sorted((s for s in slices if s["last"] > at), key=lambda s: s["last"])[:20]
    before = sorted((s for s in slices if s["last"] <= at), key=lambda s: s["last"])[-max(len(after), 1):]
    head = f"### {time.strftime('%Y-%m-%d', time.localtime(at))} — {label}"
    sized = pace_compare_sizes(slices, at, weights, buckets) if buckets else []
    if len(after) < 10 or len(before) < 10:
        return [head, "", f"- too few slices to tell: {len(before)} before, {len(after)} after (10 a side needed)", ""] + sized
    rows = [head, "", f"| {len(before)} slices a side | before | after |", "|---|---:|---:|"]
    measured = [pace_measures(s, weights) for s in before], [pace_measures(s, weights) for s in after]
    for key in measured[0][0]:
        counted = key in PACE_COUNTED
        values = []
        for side in measured:
            got = [m[key] for m in side if m[key] is not None]
            values.append((sum(got) / len(got) if got else None) if counted else pace_median(got))
        if values == [None, None]:
            continue   # no log or slice file on either side gave this number
        rows.append(f"| {key + ', per slice' if counted else 'median ' + key} | {pace_shown(key, values[0])} | {pace_shown(key, values[1])} |")
    return rows + [""] + sized


def pace_against_size(s: dict, slices: dict, conf: dict) -> str | None:
    """One slice against the others of its size bucket; None with fewer than four of them."""
    label = pace_bucket(s.get("lines"), conf["buckets"])
    others = [pace_measures(o, conf["weights"]) for o in slices.values()
              if o["id"] != s["id"] and label and pace_bucket(o.get("lines"), conf["buckets"]) == label]
    mine, parts = pace_measures(s, conf["weights"]), []
    for key in PACE_SIZED:
        spread = pace_quartiles(m[key] for m in others)
        if mine[key] is not None and spread and len([m for m in others if m[key] is not None]) >= 4:
            parts.append(f"{key} {pace_shown(key, mine[key])} against {pace_spread(key, spread)}")
    if not parts:
        return None
    return f"- against the {len(others)} other slices of {label} lines (p25 / median / p75): " + "; ".join(parts)


def pace_size(s: dict) -> str:
    """The slice's size, with its generated lines beside it and never inside it."""
    made = s.get("generated") or 0
    if not s.get("lines") and not made:
        return ""
    return f", {s.get('lines') or 0} lines changed" + (f" and {made} generated" if made else "")


def pace_check_lines(s: dict, conf: dict) -> list:
    """A slice's tokens, falsify runs and gate reruns, one line each, only where there is one to show."""
    rows = []
    t = pace_token_numbers(s, conf["weights"])
    if t:
        row = (f"- tokens: {pace_tokens(t['spend'])} spend, in input-token equivalents — the main session "
               f"{pace_tokens(t['main'])} over {t['requests']} request{'s' if t['requests'] != 1 else ''}")
        if t["agents"]:
            row += f", {t['agents']} subagent{'s' if t['agents'] != 1 else ''} {pace_tokens(t['sub'])} ({pace_share(t['sub'], t['spend'])})"
        if t["peak"]:
            row += f"; peak context {pace_tokens(t['peak'])}" + (f", {pace_tokens(t['close'])} entering close" if t["close"] else "")
        if t["per100"] is not None:
            row += f"; {pace_tokens(t['per100'])} per 100 lines"
        rows.append(row)
        main_by, sub_by = s.get("phase_tokens") or {}, s.get("sub_phase_tokens") or {}
        phases = [(p, pace_spend(main_by.get(p), conf["weights"]), pace_spend(sub_by.get(p), conf["weights"]))
                  for p in PACE_PHASES if main_by.get(p) or sub_by.get(p)]
        if len(phases) > 1:
            rows.append("- spend by phase: " + ", ".join(
                f"{p} {pace_tokens(m + u)} ({pace_share(m + u, t['spend'])}" + (f"; subagents {pace_tokens(u)}" if u else "") + ")"
                for p, m, u in phases if m + u))
        if s.get("tool_requests"):
            rows.append(f"- requests that called a tool: {s['tool_requests']}, {pace_share(s.get('lone', 0), s['tool_requests'])} "
                        "of them called one" + (f" — {pace_lone_line(s)}" if s.get("lone_kinds") else "")
                        + (f"; {pace_share(s['batchable'], s['tool_requests'])} one read right after another" if "batchable" in s else ""))
    if s.get("lines"):
        written = pace_written(s)
        rows.append(f"- size: {pace_bucket(s['lines'], conf['buckets'])} lines; {pace_time(pace_active(s) / s['lines'] * 100)} active per 100 lines"
                    + "".join(f"; {value:.{0 if key.startswith('document') else 2}f} {key}" for key, value in written.items() if value is not None))
    subs = pace_subs(s, conf["weights"])
    if subs:
        rows.append(f"- subagents: {sum(n for _k, n, _t, _c in subs)}, {pace_time(sum(t for _k, _n, t, _c in subs))} of their own work — "
                    + ", ".join(f"{kind} {n} ({pace_time(seconds)}" + (f", {pace_tokens(spend)}" if spend else "") + ")"
                                for kind, n, seconds, spend in subs))
    if s.get("knowledge"):
        rows.append(f"- knowledge read: {s['knowledge']} lines of `spry/knowledge/`, by the slice's sessions")
    if s.get("rigor") == 0:
        rows.append("- rigor: light (level 0) — no design review, one reviewer at close")
    if s.get("design"):
        rows.append(f"- design review: {design_review_said(s['design'])}")
    if s.get("review"):
        rows.append(f"- review: {close_review_said(s['review'])}")
    if s.get("choices") is not None:
        rows.append(f"- choices taken without asking: {s['choices']}")
    if s.get("bugs"):
        rows.append(f"- bugs filed later: {len(s['bugs'])} — {pace_bugs_said(s['bugs'])}")
    red = pace_red_checks(s)
    if red:
        def named(cell):
            top = sorted(cell["rules"].items(), key=lambda kv: (-kv[1], kv[0]))[:3]
            return " — " + ", ".join(f"{rule} {times}" for rule, times in top) if top else ""
        rows.append("- red checks: " + "; ".join(f"{name} {cell['runs']}×{named(cell)}"
                                                  for name, cell in sorted(red.items(), key=lambda kv: -kv[1]["runs"])))
    f = pace_falsify(s)
    if f:
        row = (f"- falsify: {f['runs']} run{'s' if f['runs'] != 1 else ''}, {f['controls']} control{'s' if f['controls'] != 1 else ''} — "
               f"{f['caught']} caught, {f['survived']} survived, {f['unreliable']} unreliable; {pace_time(f['seconds'])}"
               + (f", {f['each']:.1f}s a control" if f["each"] else ""))
        if f["runs"] > 1:
            last = f["last"]
            row += (f"; the last run: {last.get('caught', 0)} caught, {last.get('survived', 0)} survived, "
                    f"{last.get('unreliable', 0)} unreliable of {last.get('controls', 0)}")
        rows.append(row)
    if s.get("returned"):
        rows.append(f"- falsify returned: {falsify_outcomes_said(s['returned'])}")
    r = pace_reruns(s)
    parts = []
    if r["tested"] > 1:
        parts.append(f"{r['tested']} full gates ran tests, {r['same']} on code a full gate had already tested"
                     + (f", {r['rebased']} after a rebase" if r["rebased"] else ""))
    if r["retries"]:
        parts.append(f"{r['retries']} quiet retr{'y' if r['retries'] == 1 else 'ies'} lost {pace_time(r['lost'])} to the first attempt")
    if parts:
        rows.append("- reruns: " + "; ".join(parts))
    return rows


def pace_slice_lines(s: dict, flags: list, conf: dict | None = None) -> list:
    """Markdown for one slice."""
    active = pace_active(s)
    rows = [f"## {s['id']}", "",
            f"- {pace_time(active)} active over {s['sessions']} session{'s' if s['sessions'] != 1 else ''}, "
            f"{s['prompts']} prompt{'s' if s['prompts'] != 1 else ''}, {s['questions']} question{'s' if s['questions'] != 1 else ''}"
            + pace_size(s), ""]
    rows += ["| | time | share |", "|---|---:|---:|"]
    for kind, label in PACE_KINDS:
        if s["kinds"].get(kind, 0) >= 1:
            rows.append(f"| {label} | {pace_time(s['kinds'][kind])} | {pace_share(s['kinds'][kind], active)} |")
    rows += ["", "| phase | time | most of it |", "|---|---:|---|"]
    for phase in PACE_PHASES:
        cell = s["phases"].get(phase) or {}
        total = sum(cell.values())
        if total >= 1:
            top = sorted(((v, k) for k, v in cell.items() if v > 0), reverse=True)[:3]
            rows.append(f"| {phase} | {pace_time(total)} | " + ", ".join(f"{PACE_LABEL.get(k, k)} {pace_share(v, total)}" for v, k in top) + " |")
    full = pace_full_gates(s)
    rows += ["", f"- gate: {len(full)} full ({sum(1 for g in full if not g.get('ok', True))} failed, "
             f"{sum(1 for g in full if g.get('tests'))} ran tests), {len(s['gates']) - len(full)} fast"
             + (f"; {len(s['reviews'])} review agent{'s' if len(s['reviews']) != 1 else ''}, {pace_time(sum(s['reviews']))}" if s.get("reviews") else "")]
    rows += pace_check_lines(s, conf or {"weights": PACE_WEIGHTS, "buckets": PACE_BUCKETS})
    if s.get("slowest"):
        rows.append("- slowest calls: " + "; ".join(f"{pace_time(v)} {PACE_LABEL.get(k, k)} `{h[:60]}`" for v, k, h in s["slowest"][:3]))
    rows += [f"- flag: {f}" for f in flags]
    return rows + [""]


def pace_page(project: Project, slices: dict, since: str | None = None, last: int | None = None,
              compare: tuple | None = None) -> str:
    """The page, `.spry/view/pace.md`: where the slices' time went, before and after each change."""
    from datetime import datetime
    chosen = sorted((s for s in slices.values() if s["first"] is not None), key=lambda s: s["last"])
    if since:
        if not DATE.match(since):
            raise PlanError(f"--since takes a day, YYYY-MM-DD, not {since}")
        cut = datetime.strptime(since, "%Y-%m-%d").timestamp()
        chosen = [s for s in chosen if s["last"] >= cut]
    if last:
        chosen = chosen[-last:]
    rows = ["# Pace", "",
            f"> Local to this clone, written {time.strftime('%Y-%m-%d %H:%M')} by `spry pace`. Not committed. "
            "Away time (a gap over `pace.away`) is left out of every number.", ""]
    if not chosen:
        return "\n".join(rows + ["No slice time found yet: none of this clone's session logs or step logs name a slice's branch.", ""])
    actives = sorted(pace_active(s) for s in chosen)
    total = sum(actives)
    kinds = {}
    for s in chosen:
        pace_add(kinds, {k: v for k, v in s["kinds"].items() if k != "away"})
    conf = pace_config(project)
    numbers = {s["id"]: pace_token_numbers(s, conf["weights"]) for s in chosen}
    counted = [t for t in numbers.values() if t]
    rows += [f"- {len(chosen)} slices, {time.strftime('%Y-%m-%d', time.localtime(chosen[0]['first']))} to "
             f"{time.strftime('%Y-%m-%d', time.localtime(chosen[-1]['last']))}; median {pace_time(pace_median(actives))} "
             f"active, the slowest quarter from {pace_time(actives[3 * len(actives) // 4])}"]
    if counted:
        per100 = pace_median([t["per100"] for t in counted])
        rows.append(f"- tokens, in input-token equivalents: median {pace_tokens(pace_median([t['spend'] for t in counted]))} a slice"
                    + (f", {pace_tokens(per100)} per 100 lines" if per100 is not None else "")
                    + f"; median peak context {pace_tokens(pace_median([t['peak'] for t in counted]))}"
                    + f"; subagents {pace_share(sum(t['sub'] for t in counted), sum(t['spend'] for t in counted))} of the spend")
    rows += pace_estimates_held(project, chosen)
    rows.append("")
    rows += pace_guards(project, chosen, numbers)
    rows += ["## Where the time went", "", "| | time | share |", "|---|---:|---:|"]
    for name, group in PACE_GROUPS:
        part = sum(kinds.get(k, 0) for k in group)
        if part >= 1:
            rows.append(f"| **{name}** | {pace_time(part)} | {pace_share(part, total)} |")
            if len(group) > 1:
                for k in group:
                    if kinds.get(k, 0) >= 1:
                        rows.append(f"| {PACE_LABEL[k]} | {pace_time(kinds[k])} | {pace_share(kinds[k], total)} |")
    rows += pace_returned(chosen, conf["weights"])
    changes = [compare] if compare else pace_merged(chosen, [c for c in pace_changes(project) if chosen[0]["first"] < c[0] < chosen[-1]["last"]])
    if not compare:   # the newest few, and every spry update however busy the day around it
        changes = [c for n, c in enumerate(changes) if n >= len(changes) - PACE_CHANGES_SHOWN or PACE_UPDATE + ":" in c[1]]
    rows += ["", "## Before and after each change", ""]
    if not changes:
        rows += ["- no dated change in this range: a process-changes row or a config commit marks one", ""]
    for at, label in reversed(changes):
        rows += pace_compare(chosen, at, label, conf["weights"], conf["buckets"])
    flagged = [(s, pace_flags(project, s)) for s in reversed(chosen)]
    rows += pace_flags_counted(project, chosen)
    rows += ["## Flags", ""]
    listed = [f"- {s['id']}: {f}" for s, flags in flagged for f in flags]
    rows += (listed[:40] or ["- none"]) + [""]
    rows += ["## Slices, newest first", "",
             "| slice | active | " + " | ".join(name for name, _ in PACE_GROUPS) + " | full gates (failed) | review agents | sessions |",
             "|---|---:|" + "---:|" * len(PACE_GROUPS) + "---:|---:|---:|"]
    for s, _ in flagged[:60]:
        active = pace_active(s)
        shares = [pace_share(pace_group(s, group), active) for _, group in PACE_GROUPS]
        full = pace_full_gates(s)
        rows.append(f"| {s['id']} | {pace_time(active)} | " + " | ".join(shares)
                    + f" | {len(full)} ({sum(1 for g in full if not g.get('ok', True))}) | {len(s.get('reviews', []))} | {s['sessions']} |")
    sized = {}
    for s in chosen:
        if s.get("lines"):
            sized.setdefault(pace_bucket(s["lines"], conf["buckets"]), []).append(s)
    if sized:
        def spread(key, values):   # the quartiles once four slices give them, else the median alone
            values = [v for v in values if v is not None]
            return pace_spread(key, pace_quartiles(values)) if len(values) >= 4 else pace_shown(key, pace_median(values))
        rows += ["", "## By size", "", "Medians; each *per 100 lines* is p25 / median / p75 once a size has four slices. "
                 "A slice is set against slices of its own size (`pace.buckets`, in changed lines).", "",
                 "| lines changed | slices | active | active per 100 lines | spend | spend per 100 lines | peak context | bugs filed later |",
                 "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for label in [pace_bucket(n, conf["buckets"]) for n in [1] + conf["buckets"]]:
            group = sized.get(label)
            if group:
                tokens = [numbers[s["id"]] or {} for s in group]
                later = [len(s["bugs"]) for s in group if s.get("bugs") is not None]
                rows.append(f"| {label} | {len(group)} | {pace_time(pace_median([pace_active(s) for s in group]))} | "
                            f"{spread('active time per 100 lines', [pace_active(s) / s['lines'] * 100 for s in group])} | "
                            f"{pace_tokens(pace_median([t.get('spend') for t in tokens]))} | "
                            f"{spread('spend per 100 lines', [t.get('per100') for t in tokens])} | "
                            f"{pace_tokens(pace_median([t.get('peak') for t in tokens]))} | "
                            + (f"{sum(later)} ({sum(later) / len(later):.2f} a slice)" if later else "–") + " |")
    rows += pace_by_level(chosen, numbers)
    if counted or any(s.get("falsify") or pace_reruns(s)["retries"] for s in chosen):
        rows += ["", "## Tokens, falsify and reruns, newest first", "",
                 "Spend is in input-token equivalents (`pace.token_weights`). *Same code*: full gates that ran tests "
                 "on code a full gate had already tested.", "",
                 "| slice | lines | spend | per 100 lines | subagents | peak context | entering close | falsify runs | controls "
                 "| caught | survived | unreliable | a control | full gates with tests (same code) | quiet retries (lost) |",
                 "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for s, _ in flagged[:60]:
            t, f, r = numbers[s["id"]] or {}, pace_falsify(s) or {}, pace_reruns(s)
            cells = [str(s.get("lines") or "–"), pace_tokens(t.get("spend")), pace_tokens(t.get("per100")),
                     pace_share(t["sub"], t["spend"]) if t else "–", pace_tokens(t.get("peak")), pace_tokens(t.get("close"))]
            cells += [str(f.get(k, "–")) for k in ("runs", "controls", "caught", "survived", "unreliable")]
            cells += [f"{f['each']:.1f}s" if f.get("each") else "–", f"{r['tested']} ({r['same']})",
                      f"{r['retries']} ({pace_time(r['lost'])})" if r["retries"] else "0"]
            rows.append(f"| {s['id']} | " + " | ".join(cells) + " |")
    subs = {}
    for s in chosen:
        for kind, n, seconds, spend in pace_subs(s, conf["weights"]):
            cell = subs.setdefault(kind, {"n": 0, "slices": 0, "seconds": 0, "spend": 0, "each": []})
            cell["n"], cell["slices"], cell["seconds"], cell["spend"] = cell["n"] + n, cell["slices"] + 1, cell["seconds"] + seconds, cell["spend"] + spend
            cell["each"].append(seconds / n)
    if subs:
        rows += ["", "## Subagents", "", "By what each was started for, from its description. The time is the subagent's own "
                 "work, beside the session's; the session's wait for it is *subagents waited on*.", "",
                 "| started for | subagents | slices | their time | median a subagent | spend |", "|---|---:|---:|---:|---:|---:|"]
        for kind in PACE_AGENTS:
            if kind in subs:
                c = subs[kind]
                rows.append(f"| {kind} | {c['n']} | {c['slices']} | {pace_time(c['seconds'])} | {pace_time(pace_median(c['each']))} | "
                            f"{pace_tokens(c['spend']) if c['spend'] else '–'} |")
    found = [s for s, _ in flagged[:60] if s.get("design") or s.get("review") or s.get("returned") or s.get("choices") is not None
             or s.get("bugs")]
    if found:
        rows += ["", "## Findings, newest first", "", "What each slice file records: the design review before any code, the "
                 "review at close, what falsify returned — survivors a test now catches, survivors accepted with a reason, tests the "
                 "branch lost — and, where the project's process lists them, the choices taken without asking. "
                 "*Questions* are the ones the agent put to you, from the session log. *Bugs filed later* are the bugs whose "
                 "`introduced_by` names the slice — what got past both reviews.", "",
                 "| slice | design review: Blocker | Should | asked | review: Blocker | Should | Nit | fixed "
                 "| falsify: now caught | accepted | lost | questions | choices taken | bugs filed later |",
                 "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
        for s in found:
            d, r, f = s.get("design") or {}, s.get("review") or {}, s.get("returned") or {}
            cells = [d.get(k, "–") for k in ("blockers", "shoulds", "asked")] + [r.get(k, "–") for k in ("blockers", "shoulds", "nits", "fixed")]
            cells += [f.get(k, "–") for k in ("turned", "accepted", "lost")]
            later = "–" if s.get("bugs") is None else pace_bugs_said(s["bugs"]) or "0"
            rows.append(f"| {s['id']} | " + " | ".join(str(c) for c in cells + [s.get("questions", 0), "–" if s.get("choices") is None else s["choices"], later]) + " |")
    red = {}
    for s in chosen:
        for name, cell in pace_red_checks(s).items():
            into = red.setdefault(name, {"runs": 0, "slices": 0, "rules": {}})
            into["runs"], into["slices"] = into["runs"] + cell["runs"], into["slices"] + 1
            for rule, times in cell["rules"].items():
                r = into["rules"].setdefault(rule, [0, 0, 0])   # times named, red runs, slices
                r[0], r[1], r[2] = r[0] + times, r[1] + cell["rule_runs"][rule], r[2] + 1
    if red:
        rows += ["", "## Red checks", "", "Each check that failed a gate, fast or full. A test step is not a check.", "",
                 "| check | red runs | slices |", "|---|---:|---:|"]
        rows += [f"| {name} | {c['runs']} | {c['slices']} |" for name, c in sorted(red.items(), key=lambda kv: -kv[1]["runs"])]
        ruled = sorted(((r[1], r[0], name, rule, r[2]) for name, c in red.items() for rule, r in c["rules"].items()), reverse=True)[:20]
        if ruled:
            rows += ["", "The rules their output named, by red runs — each one a convention to teach or a rule to fix "
                     "automatically. Recorded since spry 0.50.0.", "",
                     "| check | rule | red runs | times named | slices |", "|---|---|---:|---:|---:|"]
            rows += [f"| {name} | `{rule}` | {runs} | {times} | {slices} |" for runs, times, name, rule, slices in ruled]
    steps = {}
    for s in chosen:
        for g in s["gates"]:
            for name, seconds, *_ in g.get("steps", []):
                steps.setdefault(name, []).append(seconds)
    if steps:
        rows += ["", "## Gate steps", "", "| step | runs | total | median | longest |", "|---|---:|---:|---:|---:|"]
        for name, values in sorted(steps.items(), key=lambda kv: -sum(kv[1])):
            rows.append(f"| {name} | {len(values)} | {pace_time(sum(values))} | {pace_median(values):.1f}s | {max(values):.1f}s |")
    rows += pace_picked(chosen)
    rows += pace_rescued(chosen)
    calls =sorted(([v, k, h, s["id"]] for s in chosen for v, k, h in s.get("slowest", [])), reverse=True)[:15]
    if calls:
        rows += ["", "## Slowest single calls", "", "| time | slice | kind | command |", "|---:|---|---|---|"]
        for v, k, h, slice_id in calls:
            rows.append(f"| {pace_time(v)} | {slice_id} | {PACE_LABEL.get(k, k)} | `{h[:80].replace('|', '¦').replace('`', '')}` |")
    return "\n".join(rows) + "\n"


def pace_picked(chosen: list, top: int = 15) -> list:
    """The section *Test files picked*: the files the affected and related tests ran most, by the time
    they took across the slices' gates (CH-103). A file the runner picks often and slowly is where
    splitting it — when its tests import different code — keeps a change from picking all of it."""
    files, runs = {}, 0
    for s in chosen:
        for g in s["gates"]:
            for record in (g.get("picked") or {}).values():
                runs += 1
                for name, seconds in record.get("top") or []:
                    cell = files.setdefault(name, {"picked": 0, "times": [], "slices": set()})
                    cell["picked"] += 1
                    cell["slices"].add(s["id"])
                    if seconds is not None:
                        cell["times"].append(seconds)
    if not files:
        return []
    ranked = sorted(files.items(), key=lambda kv: (-sum(kv[1]["times"]), -kv[1]["picked"], kv[0]))[:top]
    rows = ["", "## Test files picked", "",
            f"The files the affected and related tests ran, across {runs} test steps, by their time in all of them — "
            f"each run keeps its {PICKED_KEPT} slowest. A file picked often and slowly, whose tests import different "
            "code, may split into files a change picks apart; read its imports first. Recorded since spry 0.92.0.", "",
            "| file | picked | slices | total | median |", "|---|---:|---:|---:|---:|"]
    for name, c in ranked:
        timed = c["times"]
        rows.append(f"| `{name}` | {c['picked']} | {len(c['slices'])} | "
                    + (f"{pace_time(sum(timed))} | {pace_median(timed):.1f}s |" if timed else "– | – |"))
    return rows


def pace_rescued(chosen: list) -> list:
    """The section *Rescued by a retry*: the test files that failed, then passed when only the failed
    files ran again (`tests.retry_files`), at least twice in the period — the flaky files to fix."""
    files, reruns = {}, 0
    for s in chosen:
        for g in s["gates"]:
            reruns += "rerun" in g
            for name in g.get("rescued") or []:
                cell = files.setdefault(name, {"times": 0, "slices": set()})
                cell["times"] += 1
                cell["slices"].add(s["id"])
    flaky = sorted(((n, c) for n, c in files.items() if c["times"] >= 2), key=lambda kv: (-kv[1]["times"], kv[0]))
    if not flaky:
        return []
    rows = ["", "## Rescued by a retry", "",
            f"Test files that failed, then passed when only the failed files ran again, at least twice — of {reruns} "
            "such reruns. A file here is flaky: it passes or fails on the same code. Fix it or record why it waits.", "",
            "| file | rescued | slices |", "|---|---:|---:|"]
    rows += [f"| `{name}` | {c['times']} | {len(c['slices'])} |" for name, c in flaky]
    return rows


PACE_SUMMARY = ("Limits loosened or off", "Flags, counted", "What each step returned", "By size", "By level",
                "Before and after each change")


def pace_returned(chosen: list, weights: dict) -> list:
    """`## What each step returned` (CH-122): each reading step's cost beside what the slice files say it
    found, so a step that costs and returns nothing can be named — the page never judges which."""
    def subs(kind):
        cells = [c for s in chosen for c in pace_subs(s, weights) if c[0] == kind]
        if not cells:
            return "–"
        spend = sum(c[3] for c in cells)
        return f"{sum(c[1] for c in cells)} agents, {pace_time(sum(c[2] for c in cells))}" + (f", {pace_tokens(spend)}" if spend else "")
    def some(key, field):
        return sum(1 for s in chosen if (s.get(key) or {}).get(field))
    rows = []
    design = [s["design"] for s in chosen if s.get("design")]
    if design:
        rows.append(f"| design review | {len(design)} | {subs('design review')} | {sum(d['blockers'] for d in design)} Blockers "
                    f"(in {some('design', 'blockers')} slices), {sum(d['shoulds'] for d in design)} Shoulds; "
                    f"{sum(d['asked'] for d in design)} asked"
                    + (f"; {sum(d['changed'] for d in design if 'changed' in d)} of the "
                       f"{sum(d['blockers'] for d in design if 'changed' in d)} Blockers answered changed the plan"
                       if any("changed" in d for d in design) else "") + " |")
    review = [s["review"] for s in chosen if s.get("review")]
    if review:
        rows.append(f"| review at close | {len(review)} | {subs('review')} | {sum(r['blockers'] for r in review)} Blockers "
                    f"(in {some('review', 'blockers')} slices), {sum(r['shoulds'] for r in review)} Shoulds, "
                    f"{sum(r['nits'] for r in review)} Nits; {sum(r['fixed'] for r in review)} fixed, "
                    f"{sum(review_rejected(r) for r in review)} rejected |")
    proof = [s["returned"] for s in chosen if s.get("returned")]
    if proof:
        ran = [pace_falsify(s) for s in chosen if s.get("returned")]
        seconds = sum(f["seconds"] for f in ran if f)
        rows.append(f"| falsify | {len(proof)} | " + (f"{pace_time(seconds)} of runs" if seconds else "–") + " | "
                    f"{sum(f['turned'] for f in proof)} survivors now caught by a test (in {some('returned', 'turned')} slices), "
                    f"{sum(f['accepted'] for f in proof)} accepted, {sum(f['lost'] for f in proof)} tests lost — "
                    f"of {sum(f['controls'] for f in proof)} controls |")
    bugs = [s["bugs"] for s in chosen if s.get("bugs") is not None]
    if bugs:
        rows.append(f"| what got past them | {len(bugs)} | – | {sum(len(b) for b in bugs)} bugs filed later "
                    f"(in {sum(1 for b in bugs if b)} slices) |")
    if not rows:
        return []
    return ["", "## What each step returned", "",
            "Each reading step's cost beside what the slice files say it found. A survivor counts as caught by a test only "
            "once a run on spry 0.110.0 or later records it; a slice with no record of a step is left out of its row.", "",
            "| step | slices with a record | cost | returned |", "|---|---:|---|---|"] + rows


def pace_summary(page: str) -> str:
    """The part of the page a reader judges from: its head and the sections in PACE_SUMMARY — a tenth
    of the page, with no row for each slice."""
    head, *sections = page.split("\n## ")
    kept = [head.rstrip()] + ["## " + s.rstrip() for s in sections if s.split("\n", 1)[0].strip() in PACE_SUMMARY]
    return "\n\n".join(kept) + "\n"


def pace(project: Project, slice_id: str | None = None, since: str | None = None, last: int | None = None,
         compare: str | None = None, say=print, summary: bool = False) -> int:
    """`spry pace`: read what changed, keep each closed slice's numbers, write the page."""
    if slice_id and slice_id not in project.items:
        raise PlanError(f"no slice {slice_id}")
    if since and not DATE.match(since):
        raise PlanError(f"--since takes a day, YYYY-MM-DD, not {since}")
    point = pace_point(project, compare) if compare else None
    logs = pace_logs(project, say=say)
    slices = pace_slices(project, logs)
    if slice_id:
        s = slices.get(slice_id)
        if not s:
            say(f"no time found for {slice_id}: no session or step log names its branch")
            return 1
        conf = pace_config(project)
        say("\n".join(pace_slice_lines(s, pace_flags(project, s), conf)).rstrip())
        against = pace_against_size(s, slices, conf)
        if against:
            say(against)
        return 0
    page = pace_page(project, slices, since, last, point)
    target = os.path.join(project.root, ".spry", "view", "pace.md")
    os.makedirs(native(os.path.dirname(target)), exist_ok=True)
    write(target, page)
    if summary:
        say(pace_summary(page).rstrip())
        say(f"\nthe whole page, a row for each slice: {project.rel(target)}; one slice: `spry.py pace SL-n`")
        return 0
    head = page.split("## Flags")[0].split("\n")
    say("\n".join(line for line in head if line.startswith("- ")))
    say(f"page: {project.rel(target)} — `spry serve` shows it at /-/pace; `pace --summary` prints what a reader judges from")
    return 0


# ---------------------------------------------------------------- a time range for picking work up (§17)
# A hint for the person choosing what to pick up — never part of development. Only `serve` and the local
# `view` show it; no command a skill or process file runs prints it, and it is written into no plan file.

ESTIMATE_MIN = 30        # measured slices with a work order before any estimate
ESTIMATE_KIND_MIN = 10   # finished items of a kind before its typical range is given
ESTIMATES = "estimates.json"


def order_size(item: Item) -> tuple | None:
    """(words in its `## Work order`, its steps — one without `### Steps`) for a slice whose work order
    is written; else None."""
    lines = item.text.split("\n")
    found = next(((at, end) for level, title, at, end in sections(item.text) if level == 2 and title == "Work order"), None)
    if found is None:
        return None
    return len(" ".join(lines[found[0] + 1:found[1]]).split()), max(1, len(slice_steps(item.text)))


def estimate_kind(item: Item) -> str:
    return item.parent.type if item.parent and item.parent.type in ("task", "bug") else "story"


def estimate_row(size: tuple, rigor: int, kind: str) -> list:
    return [1.0, math.log(max(size[0], 1)), float(size[1]), float(rigor), float(kind == "task"), float(kind == "bug")]


def solve(a: list, b: list) -> list | None:
    """x with a·x = b, by elimination with partial pivoting; None when `a` is singular."""
    k = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(k):
        pivot = max(range(c, k), key=lambda r: abs(m[r][c]))
        if abs(m[pivot][c]) < 1e-12:
            return None
        m[c], m[pivot] = m[pivot], m[c]
        for r in range(k):
            if r != c:
                factor = m[r][c] / m[c][c]
                m[r] = [x - factor * y for x, y in zip(m[r], m[c])]
    return [m[i][k] / m[i][i] for i in range(k)]


def pace_estimator(project: Project) -> dict:
    """What `pace_estimate` reads, made once a project: from the closed slices pace keeps
    (`.spry/pace/slices/`), a log-linear fit of active time on the work order's words, its steps, its
    rigor and its item's kind, with the middle half of actual ÷ estimate — each slice estimated from the
    others only; the typical time of a slice of each rigor, and of a finished story, task and bug.
    `fit` is None below `ESTIMATE_MIN` measured slices."""
    if getattr(project, "_estimator", None) is not None:
        return project._estimator
    kept = {}
    for path in glob.glob(os.path.join(glob.escape(os.path.join(pace_home(project), "slices")), "*.json")):
        try:
            kept[os.path.basename(path)[:-5]] = pace_active(json.loads(read(path)))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    rows, ys, by_rigor = [], [], {0: [], 1: []}
    for slice_id, active in kept.items():
        item = project.items.get(slice_id)
        if item is None or item.type != "slice" or item.state != "closed" or active < 60:
            continue
        rigor = rigor_of(project, item)
        by_rigor[rigor].append(active)
        size = order_size(item)
        if size:
            rows.append(estimate_row(size, rigor, estimate_kind(item)))
            ys.append(math.log(active))
    out = {"measured": len(rows), "fit": None, "rigor": {r: pace_quartiles(v) for r, v in by_rigor.items() if len(v) >= ESTIMATE_KIND_MIN}}
    kinds = {}
    for item in project.items.values():
        if item.type in ("story", "task", "bug") and project.done(item) and not gone(item):
            parts = [kept.get(s.id) for s in project.counted(item, "slice")]
            if parts and all(parts):
                kinds.setdefault(item.type, []).append(sum(parts))
    out["kinds"] = {k: pace_quartiles(v) for k, v in kinds.items() if len(v) >= ESTIMATE_KIND_MIN}
    if len(rows) >= ESTIMATE_MIN:
        k = len(rows[0])
        ridge = [[1e-3 if i == j and i else 0.0 for j in range(k)] for i in range(k)]
        xtx = [[sum(r[i] * r[j] for r in rows) + ridge[i][j] for j in range(k)] for i in range(k)]
        xty = [sum(r[i] * y for r, y in zip(rows, ys)) for i in range(k)]
        coef = solve(xtx, xty)
        ratios = []
        for r, y in zip(rows, ys):   # each slice from the others only
            own = solve([[xtx[i][j] - r[i] * r[j] for j in range(k)] for i in range(k)], [xty[i] - r[i] * y for i in range(k)])
            if own:
                ratios.append(math.exp(y - sum(c * x for c, x in zip(own, r))))
        middle = pace_quartiles(ratios)
        if coef and middle:
            out["fit"] = (coef, middle[0], middle[2])
    project._estimator = out
    return out


def pace_estimate(project: Project, item: Item) -> tuple | None:
    """(about, low, high) in seconds for a slice, story, task or bug not yet done; None when there is
    none. A slice with its work order: the fit; without one, the typical slice of its rigor. A story, task
    or bug: the sum of its unfinished slices once every one has its work order — else None, and its
    kind's typical range is given once, in the backlog's legend (`estimate_legend`)."""
    if item is None or project.done(item) or gone(item):
        return None
    est = pace_estimator(project)
    if est["fit"] is None:
        return None
    if item.type == "slice":
        size = order_size(item)
        if size is None:
            typical = est["rigor"].get(rigor_of(project, item))
            return (typical[1], typical[0], typical[2]) if typical else None
        coef, low, high = est["fit"]
        about = math.exp(sum(c * x for c, x in zip(coef, estimate_row(size, rigor_of(project, item), estimate_kind(item)))))
        return about, about * low, about * high
    if item.type not in ("story", "task", "bug"):
        return None
    left = [s for s in project.counted(item, "slice") if not project.done(s) and not gone(s)]
    if not left or any(order_size(s) is None for s in left):
        return None
    parts = [pace_estimate(project, s) for s in left]
    return None if None in parts else tuple(sum(p[i] for p in parts) for i in range(3))


def rough_time(seconds: float) -> str:
    """5m steps under an hour, 15m steps under ten hours, whole hours after: 45m, 1h30, 12h."""
    minutes, quarters = int(round(seconds / 300)) * 5, int(round(seconds / 900))
    if minutes < 60:
        return f"{max(5, minutes)}m"
    if quarters < 40:
        return f"{quarters // 4}h" + (f"{quarters % 4 * 15:02d}" if quarters % 4 else "")
    return f"{int(round(seconds / 3600))}h"


def estimate_text(found: tuple) -> str:
    return f"about {rough_time(found[0])}, likely {rough_time(found[1])}–{rough_time(found[2])}"


def estimate_legend(project: Project) -> str:
    est = pace_estimator(project)
    if est["fit"] is None:
        return (f"*Time*: no estimate yet — this clone's pace history holds {est['measured']} measured slice"
                f"{'s' if est['measured'] != 1 else ''} with a work order; estimates start at {ESTIMATE_MIN}.")
    kinds = [f"a {kind} {rough_time(q[0])}–{rough_time(q[2])} (median {rough_time(q[1])})"
             for kind in ("story", "task", "bug") for q in [est["kinds"].get(kind)] if q]
    return (f"*Time*: a rough range of active time from this clone's pace history ({est['measured']} slices) — a hint "
            "for picking work up, never a target; half of past slices landed inside their range."
            + (f" Typically, {', '.join(kinds)}." if kinds else ""))


def backlog_times(project: Project, text: str) -> str:
    """The backlog block with a *Time* column on each slice table and the legend after it — added when a
    page is rendered (`serve`, `view`), never to the committed block."""
    est = pace_estimator(project)
    out, table = [], False
    for line in text.split("\n"):
        if est["fit"] is not None and line.startswith("| # | Slice |"):
            table = True
            out.append(line + " Time |")
        elif table and line.startswith("|--:|"):
            out.append(line + "---|")
        elif table and line.startswith("| "):
            found = re.match(r"\| \d+ \| \[([A-Z]+-\d+) ", line)
            got = pace_estimate(project, project.items.get(found.group(1))) if found else None
            out.append(line + f" {estimate_text(got) if got else '—'} |")
        else:
            table = False
            out.append(line)
    return "\n".join(out) + "\n\n" + estimate_legend(project)


def pace_record_estimate(project: Project, slice_id: str) -> None:
    """Keep the estimate made when a slice's work order is first published, in `.spry/pace/estimates.json`
    (never committed), so `pace` can show whether estimates hold. Never fails, never prints."""
    try:
        got = pace_estimate(project, project.items.get(slice_id))
        if got is None:
            return
        path = os.path.join(pace_home(project), ESTIMATES)
        kept = json.loads(read(path)) if os.path.isfile(native(path)) else {}
        if slice_id in kept:
            return
        kept[slice_id] = {"at": round(time.time()), "about": round(got[0]), "low": round(got[1]), "high": round(got[2])}
        os.makedirs(native(os.path.dirname(path)), exist_ok=True)
        write(path, json.dumps(kept, indent=1, sort_keys=True) + "\n")
    except Exception:  # noqa: BLE001 — an estimate never stands in a slice's way
        pass


def pace_estimates_held(project: Project, chosen: list) -> list:
    """The page's line on the estimates recorded for these slices: how often the real time fell inside
    the range, and within twice the estimate either way."""
    try:
        kept = json.loads(read(os.path.join(pace_home(project), ESTIMATES)))
    except (OSError, ValueError):
        return []
    if not isinstance(kept, dict):
        return []
    pairs = [(kept[s["id"]], pace_active(s)) for s in chosen if isinstance(kept.get(s["id"]), dict) and pace_active(s) > 0]
    pairs = [(e, real) for e, real in pairs if all(isinstance(e.get(k), (int, float)) and e[k] > 0 for k in ("about", "low", "high"))]
    if not pairs:
        return []
    inside = sum(1 for e, real in pairs if e["low"] <= real <= e["high"])
    within = sum(1 for e, real in pairs if e["about"] / 2 <= real <= e["about"] * 2)
    return [f"- time estimates, recorded when a work order was first published: {len(pairs)} slices; the real time inside "
            f"the range in {pace_share(inside, len(pairs))}, within 2× of the estimate in {pace_share(within, len(pairs))}"]


def pace_on_merge_check(project: Project, slice_id: str) -> None:
    """Keep a passing slice's numbers, reading only logs touched since its file was made."""
    try:
        item = project.items[slice_id]
        made = git(project.root, "log", "-1", "--diff-filter=A", "--format=%ct", "--", project.rel(item.doc)).stdout.strip()
        newer = float(made) - 86400 if made else time.time() - 30 * 86400
        pace_slices(project, pace_logs(project, newer_than=newer), only=slice_id)
    except Exception:  # noqa: BLE001 — pace never stands between a slice and its merge
        pass


# ---------------------------------------------------------------- commands

def args_pace(p):
    p.add_argument("slice", nargs="?", help="one slice in detail")
    p.add_argument("--since", metavar="YYYY-MM-DD", help="slices active since this day")
    p.add_argument("--last", type=int, metavar="N", help="the last N slices")
    p.add_argument("--compare", metavar="POINT", help="before and after a date, a CH-n or a commit")
    p.add_argument("--summary", action="store_true", help="print the head, the limits loosened, the flags counted, "
                                                            "the size table and before/after — not a row for each slice")


def cmd_pace(project, args) -> int:
    try:
        return pace(project, args.slice, args.since, args.last, args.compare, summary=args.summary)
    except PlanError as e:
        print(str(e), file=sys.stderr)
        return 2


command("pace", "where slices' time and tokens went — the agent, checks, waiting on you — from this clone's logs",
        args_pace, cmd_pace)
# module: memory.py
# ---------------------------------------------------------------- memory-check

# Claude Code's auto-memory lives outside the repository, one folder per checkout that all its
# worktrees share: `~/.claude/projects/<the checkout's path, each other character a dash>/memory/`,
# an index (MEMORY.md, loaded into every session) and one file per fact. `memory-check` finds what
# can be told for certain — the index against the files, dates gone by, and the IDs, pull requests,
# commits and paths the memories name — and leaves what a claim means to `/spry:memory-check`.
MEMORY_DEFAULTS = defaults("memory", "index_lines", "index_bytes", "line_chars", "stale_days")
# Claude Code loads the index's first 200 lines or 25 KB, whichever comes first; a session never sees the rest.
MEMORY_LOADED, MEMORY_LOADED_BYTES = 200, 25_000
MEMORY_TYPES = ("user", "feedback", "project", "reference")
MEMORY_LINE = re.compile(r"^\s*[-*]\s+\[([^\]]+)\]\(([^)\s]+)\)\s*(?:[—–-]\s*)?(.*)$")
MEMORY_WIKI = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
MEMORY_PENDING = re.compile(r"\b(?:pending|queued|due(?!\s+to\b)|overdue|owed|decides|deciding|waiting (?:on|for)|awaiting|"
                            r"remind(?:er)?|revisit|scheduled|follow[- ]?up|todo|tbd|deadline|not yet|to be decided)\b", re.I)
MEMORY_RELATIVE = re.compile(r"\b(?:tomorrow|yesterday|today|tonight|(?:next|this|last) (?:week|month|sprint))\b", re.I)
MEMORY_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
# `by` and `on` read too many ranges ("on 2-3 worktrees") to take a day without two digits each.
MEMORY_SHORT_DATE = re.compile(r"\b(?:(?:decides?|due|revisit)\s+(\d{1,2})-(\d{1,2})|(?:by|on)\s+(\d{2})-(\d{2}))\b(?!-)", re.I)
MEMORY_REF = re.compile(r"(?:(?<![\w/&])#|\b(?:PR|pull request|issue)\s+#?)(\d{1,6})\b", re.I)
MEMORY_COMMIT = re.compile(r"\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{7,40}\b")
MEMORY_VERSION = re.compile(r"\b(\d+\.\d+\.\d+)\b")
MEMORY_PATH = re.compile(r"`([^`\s]+)`")
MEMORY_URL = re.compile(r"\bhttps?://\S+")
MEMORY_EXTENSIONS = (".md", ".py", ".json", ".ts", ".tsx", ".js", ".mjs", ".yml", ".yaml", ".toml", ".html",
                     ".css", ".sh", ".sql", ".go", ".rs", ".java", ".kt", ".swift", ".rb", ".txt")


def memory_config(project: Project) -> dict:
    conf = project.config.get("memory") or {}
    return {k: type(v)(conf.get(k, v)) for k, v in MEMORY_DEFAULTS.items()}


def memory_dir(project: Project, given: str | None = None) -> str:
    """This checkout's memory folder: the main checkout's, which its worktrees share."""
    if given:
        return os.path.abspath(os.path.expanduser(given))
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    # `autoMemoryDirectory` moves it: the local settings win over the project's, the project's over the user's.
    for settings in (os.path.join(project.root, ".claude", "settings.local.json"),
                     os.path.join(project.root, ".claude", "settings.json"), os.path.join(home, "settings.json")):
        try:
            moved = json.loads(read(settings)).get("autoMemoryDirectory")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(moved, str) and moved.strip():
            return os.path.abspath(os.path.join(project.root, os.path.expanduser(moved.strip())))
    roots = []
    done = git(project.root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    common = done.stdout.strip() if done.returncode == 0 else ""
    if os.path.basename(common) == ".git":
        roots.append(os.path.dirname(common))
    done = git(project.root, "rev-parse", "--show-toplevel")
    if done.returncode == 0 and done.stdout.strip():
        roots.append(done.stdout.strip())
    roots.append(project.root)
    dirs = []
    for root in roots:
        for path in (os.path.abspath(root), os.path.realpath(root)):
            d = os.path.join(home, "projects", re.sub(r"[^A-Za-z0-9]", "-", path.rstrip("/\\")), "memory")
            if d not in dirs:
                dirs.append(d)
    return next((d for d in dirs if os.path.isdir(native(d))), dirs[0])


def memory_front_matter(text: str):
    """({key: value}, first body line). Claude Code's memories nest `type` under `metadata:`."""
    lines = text.split("\n")
    if not lines or lines[0].lstrip("﻿").strip() != "---":
        return None, 0
    fields, parent = {}, None
    for i in range(1, len(lines)):
        line = lines[i]
        if line.strip() == "---":
            return fields, i + 1
        m = re.match(r"^(\s*)([A-Za-z_][\w-]*):\s*(.*)$", line)
        if not m:
            continue
        key, value = m.group(2), m.group(3).strip()
        if len(value) > 1 and value[0] == value[-1] == '"':
            try:
                value = json.loads(value)
            except ValueError:
                value = value[1:-1]
        elif len(value) > 1 and value[0] == value[-1] == "'":
            value = value[1:-1].replace("''", "'")
        if m.group(1) and parent:
            fields[f"{parent}.{key}"] = value
        else:
            fields[key], parent = value, key if not value else None
    return None, 0


def memory_day(year: int, month: int, day: int) -> date | None:
    """The day, or None for one that does not exist (2026-02-31): a typo must not stop the report."""
    try:
        return date(year, month, day)
    except ValueError:
        return None


def memory_clauses(line: str) -> list:
    """A line in the parts a date or an ID belongs to, so one `pending` reaches only its own clause."""
    return [c for c in re.split(r"(?<=[.;])\s+|\s+[—–]\s+|\s+-\s+|;\s*", line) if c.strip()]


def memory_words(text: str) -> list:
    return re.findall(r"[a-z0-9]+", text.lower())


def memory_shingles(text: str, size: int = 5) -> set:
    words = memory_words(text)
    return {" ".join(words[i:i + size]) for i in range(len(words) - size + 1)}


def memory_refs(project: Project, numbers: list) -> dict | None:
    """{number: {kind, state, title, date}} from one `gh api graphql` call per hundred numbers, or None
    when gh cannot answer. A number the repository does not have maps to None."""
    if not numbers:
        return {}
    if not shutil.which("gh"):
        return None
    found = {}
    for i in range(0, len(numbers), 100):
        fields = " ".join(f"n{n}: issueOrPullRequest(number: {n}) {{ __typename ... on PullRequest "
                          "{ state title mergedAt closedAt } ... on Issue { state title closedAt } }"
                          for n in numbers[i:i + 100])
        query = f"query($owner: String!, $name: String!) {{ repository(owner: $owner, name: $name) {{ {fields} }} }}"
        try:
            # A number it cannot find fails the call, with the rest of the answer still on stdout.
            done = subprocess.run(["gh", "api", "graphql", "-F", "owner={owner}", "-F", "name={repo}", "-f",
                                   f"query={query}"], cwd=project.root, capture_output=True, text=True, timeout=60)
            repo = (json.loads(done.stdout or "null") or {}).get("data", {}).get("repository")
        except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired):
            repo = None
        if repo is None:
            return None
        for n in numbers[i:i + 100]:
            said = repo.get(f"n{n}")
            found[n] = said and {"kind": "pr" if said.get("__typename") == "PullRequest" else "issue",
                                 "state": str(said.get("state", "")).lower(), "title": said.get("title", ""),
                                 "date": (said.get("mergedAt") or said.get("closedAt") or "")[:10]}
    return found


def memory_commit(project: Project, sha: str, main: str) -> str:
    """`main`, `elsewhere` (in this clone, not on the main branch) or `missing`."""
    if git(project.root, "cat-file", "-e", f"{sha}^{{commit}}").returncode != 0:
        return "missing"
    for ref in (f"origin/{main}", main):
        if git(project.root, "rev-parse", "--verify", "--quiet", ref).returncode == 0:
            return "main" if git(project.root, "merge-base", "--is-ancestor", sha, ref).returncode == 0 else "elsewhere"
    return "elsewhere"


def memory_path_exists(tracked: set, token: str) -> bool | None:
    """Whether a backticked path a memory names is tracked — as given, or as the end of a longer
    path, since a memory often names a file by its last parts. None when the token is not a path."""
    path = re.sub(r":\d+(?:-\d+)?$", "", token)
    folder = path.endswith("/")
    path = path.rstrip("/")
    if path.startswith("/") or (folder and "/" not in path):
        return None  # a URL's path, or a branch prefix like `fix/`
    name = path.rsplit("/", 1)[-1]
    if (not path or not re.match(r"^[\w./@+-]+$", path) or ".." in path.split("/") or path.startswith(("~", "-"))
            or not (folder or (name.endswith(MEMORY_EXTENSIONS) and not name.startswith(".") and "." in name[1:]))):
        return None
    return any(f == path or f.endswith("/" + path) or (folder and (f.startswith(path + "/") or f"/{path}/" in f))
               for f in tracked)


def memory_items(project: Project) -> tuple:
    """({ID: state}, ID pattern) from file names, opening only the files a memory names."""
    names = Names(project)
    located = names.located()
    for n in names.numbers("decision"):
        located.setdefault(f"{project.ids['decision']}-{n}", []).append(("decision", None, None))
    prefixes = sorted(set(project.ids.values()), key=len, reverse=True)
    pattern = re.compile(r"(?<![\w/-])(" + "|".join(map(re.escape, prefixes)) + r")-(\d+)\b")

    def state(ident):
        if ident not in located:
            return None
        kind, rel, _ = located[ident][0]
        if not rel:
            return "recorded"
        fm, _, _ = parse_front_matter(names.read(rel) or "")
        return (fm or {}).get("state") or "unknown"

    return state, pattern


def memory_check(project: Project, folder: str | None = None, offline: bool = False, today: str | None = None) -> dict:
    """The memory folder's index and files, each with what can be told for certain about it."""
    conf, folder = memory_config(project), memory_dir(project, folder)
    now = date.fromisoformat(today) if today else date.today()
    report = {"dir": folder, "exists": os.path.isdir(native(folder)), "today": now.isoformat(),
              "index": {}, "problems": [], "memories": [], "gh": "offline" if offline else "unused"}
    if not report["exists"]:
        return report

    def finding(level, kind, text, line=0, where="file"):
        return {"level": level, "kind": kind, "text": text, "line": line, "where": where}

    index_path = os.path.join(folder, "MEMORY.md")
    index_text = read(index_path) if os.path.isfile(native(index_path)) else None
    files = sorted((f for f in os.listdir(native(folder)) if f.endswith(".md") and f != "MEMORY.md"), key=natural_key)
    problems, listed, long_lines = report["problems"], {}, []
    if index_text is None:
        problems.append(finding("error", "no_index", "there is no MEMORY.md, so no memory reaches a session", where="index"))
        index_lines = []
    else:
        index_lines = index_text.split("\n")
        while index_lines and not index_lines[-1].strip():
            index_lines.pop()
        size = len(index_text.encode("utf-8"))
        report["index"] = {"lines": len(index_lines), "bytes": size, "budget_lines": conf["index_lines"],
                           "budget_bytes": conf["index_bytes"]}
        if len(index_lines) > MEMORY_LOADED or size > MEMORY_LOADED_BYTES:
            problems.append(finding("error", "cut_off", f"{len(index_lines)} lines, {size / 1000:.1f} KB — Claude Code "
                                    f"loads the first {MEMORY_LOADED} lines or {MEMORY_LOADED_BYTES // 1000} KB, so the "
                                    "rest never reaches a session", where="index"))
        if len(index_lines) > conf["index_lines"] or size > conf["index_bytes"]:
            problems.append(finding("warning", "over_budget", f"{len(index_lines)} lines, {size / 1000:.1f} KB — over the "
                                    f"budget of {conf['index_lines']} lines, {conf['index_bytes'] / 1000:.1f} KB "
                                    "(`memory` in the config); every session pays for it", where="index"))
    for number, line in enumerate(index_lines, 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = MEMORY_LINE.match(line)
        if not m:
            problems.append(finding("warning", "not_a_line", "not an index line `- [Title](file.md) — hook`: "
                                    + line.strip()[:80], number, "index"))
            continue
        target = posixpath.normpath(urllib.parse.unquote(m.group(2).split("#")[0]))
        if target in listed:
            problems.append(finding("warning", "twice", f"{target} is listed again (first on line {listed[target][0]})",
                                    number, "index"))
            continue
        listed[target] = (number, m.group(1), m.group(3), line)
        if not os.path.isfile(native(os.path.join(folder, target))):
            problems.append(finding("error", "dead_line", f"points at {target}, which does not exist", number, "index"))
        if len(line) > conf["line_chars"]:
            long_lines.append(f"{target} ({len(line)})")

    if long_lines:
        problems.append(finding("warning", "long_line", f"{len(long_lines)} line{'s' if len(long_lines) != 1 else ''} "
                                f"over {conf['line_chars']} characters — the detail belongs in the file: "
                                + ", ".join(long_lines), where="index"))
    state_of, id_pattern = memory_items(project)
    done = git(project.root, "ls-files", "-z")
    tracked = set(done.stdout.split("\0")) - {""} if done.returncode == 0 else set()
    main = main_branch(project)
    current = version_tuple(str(project.config.get("spry", "")))
    corpus = {}
    for rel in ("AGENTS.md", "CLAUDE.md"):
        if os.path.isfile(native(os.path.join(project.root, rel))):
            corpus[rel] = memory_shingles(read(os.path.join(project.root, rel)))
    for dirpath, _, filenames in walk_dir(os.path.join(project.spry, "knowledge")):
        for f in filenames:
            if f.endswith(".md"):
                path = os.path.join(dirpath, f)
                corpus[project.rel(path)] = memory_shingles(read(path))

    memories, names, refs_wanted = [], {}, set()
    for f in files:
        path = os.path.join(folder, f)
        text = read(path)
        fm, start = memory_front_matter(text)
        fm = fm or {}
        kind = fm.get("metadata.type") or fm.get("type") or ""
        body_lines = text.split("\n")[start:]
        days = int((time.time() - os.path.getmtime(native(path))) // 86400)
        m = {"file": f, "name": fm.get("name", ""), "type": kind, "description": fm.get("description", ""),
             "days": days, "findings": [], "ids": {}, "refs": {}, "commits": {}, "_body": "\n".join(body_lines)}
        memories.append(m)
        if not fm:
            m["findings"].append(finding("error", "front_matter", "no front-matter (`name`, `description`, `metadata.type`)", 1))
        else:
            for key in ("name", "description"):
                if not fm.get(key):
                    m["findings"].append(finding("error", "front_matter", f"front-matter has no `{key}`", 1))
            if kind not in MEMORY_TYPES:
                m["findings"].append(finding("error", "front_matter", f"type `{kind or '—'}` is not one of "
                                             + ", ".join(MEMORY_TYPES), 1))
        if m["name"]:
            names.setdefault(m["name"], []).append(f)
        if kind in ("feedback", "project"):
            missing = [w for w in ("**Why:**", "**How to apply:**") if w not in m["_body"]]
            if missing:
                m["findings"].append(finding("warning", "why_missing", f"a {kind} memory without "
                                             + " or ".join(missing)))
        if f not in listed:
            problems.append(finding("error", "orphan", f"{f} is not in MEMORY.md, so no session knows it is there",
                                    where="index"))
        if kind == "project" and days > conf["stale_days"]:
            m["findings"].append(finding("note", "old", f"unchanged for {days} days"))

        # An index line is one statement: its title says what the hook's clauses are about. A
        # **Why:** line tells what happened, so nothing in it is still to do.
        lines = [(n + start + 1, line, "file", "") for n, line in enumerate(body_lines)]
        if f in listed:
            lines.append((listed[f][0], f"{listed[f][1]} — {listed[f][2]}", "index", listed[f][1]))
        relative = []
        for number, line, where, title in lines:
            plain = MEMORY_URL.sub("", line)
            relative += [(number, where, match.group(0)) for match in MEMORY_RELATIVE.finditer(plain)]
            history = "**Why:**" in line
            for clause in memory_clauses(plain):
                pending = not history and bool(MEMORY_PENDING.search(clause) or MEMORY_PENDING.search(title))
                quote = clause.strip()[:90]
                if pending:
                    days_named = [memory_day(int(y), int(mo), int(d)) for y, mo, d in MEMORY_DATE.findall(clause)]
                    if not MEMORY_DATE.search(clause):
                        for groups in MEMORY_SHORT_DATE.findall(clause):
                            mo, d = [int(g) for g in groups if g]
                            # A month-day with no year is this year's — next year's for January or February, said in December.
                            days_named.append(memory_day(now.year + (now.month == 12 and mo < 3), mo, d))
                    days_named = [d for d in days_named if d]
                    past = [d for d in days_named if d < now]
                    if past and len(past) == len(days_named):
                        m["findings"].append(finding("warning", "past_date", f"“{quote}” — {max(past).isoformat()} "
                                                     "has passed", number, where))
                for prefix, num in id_pattern.findall(clause):
                    ident = f"{prefix}-{num}"
                    state = state_of(ident)
                    m["ids"][ident] = state or "missing"
                    if pending and state in ("closed", "dropped"):
                        m["findings"].append(finding("warning", "item_done", f"{ident} is {state}, but “{quote}” "
                                                     "reads as still to do", number, where))
                for num in MEMORY_REF.findall(clause):
                    refs_wanted.add(int(num))
                    m["refs"].setdefault(int(num), []).append((number, where, pending, quote))
                for sha in MEMORY_COMMIT.findall(clause):
                    m["commits"].setdefault(sha, (number, where))
                older = [v for v in MEMORY_VERSION.findall(clause) if current and version_tuple(v) < current]
                if older and "spry" in line.lower():
                    m["findings"].append(finding("note", "version", f"names {', '.join(older)}; this project is on "
                                                 f"spry {project.config.get('spry')}", number, where))
            for token in MEMORY_PATH.findall(line):
                if tracked and memory_path_exists(tracked, token) is False:
                    m["findings"].append(finding("warning", "path_missing", f"names `{token}`, which is not in "
                                                 "this checkout", number, where))
            for target in MEMORY_WIKI.findall(line):
                m.setdefault("_links", []).append((target.strip(), number))
        if relative:
            said = ", ".join(f"“{w}” ({'index line' if where == 'index' else 'line'} {n})" for n, where, w in relative)
            m["findings"].append(finding("warning", "relative_date", f"says {said} — with no day, nobody can tell "
                                         "when that was"))

    for name, owners in names.items():
        if len(owners) > 1:
            problems.append(finding("error", "same_name", f"{', '.join(owners)} share the name `{name}`", where="index"))
    for m in memories:
        for target, number in m.pop("_links", []):
            if target not in names:
                m["findings"].append(finding("note", "link_dangling", f"links [[{target}]], which no memory has yet",
                                             number))
        missing = [i for i, s in m["ids"].items() if s == "missing"]
        if missing:
            m["findings"].append(finding("note", "item_missing", "names " + ", ".join(missing) + ", not in this "
                                         "project's plan"))
        if m["commits"]:
            m["commits"] = {sha: memory_commit(project, sha, main) for sha in m["commits"]}
            for sha, where in m["commits"].items():
                if where == "missing":
                    m["findings"].append(finding("note", "commit_missing", f"names commit {sha}, which this clone "
                                                 "does not have — fetch, or it was rewritten"))
                elif where == "elsewhere":
                    m["findings"].append(finding("note", "commit_off_main", f"names commit {sha}, which is not on {main}"))
        shingles = memory_shingles(m["_body"])
        if len(shingles) >= 5:
            best = max(((len(shingles & s) / len(shingles), rel) for rel, s in corpus.items()), default=(0, ""))
            if best[0] >= 0.4:
                m["findings"].append(finding("warning", "repeats", f"{round(best[0] * 100)}% of it is already in "
                                             f"{best[1]}, which the repository keeps"))

    words = {m["file"]: {w for w in memory_words(m["description"] + " " + m["_body"])
                         if len(w) > 3 and w not in STOPWORDS and not w.isdigit()} for m in memories}
    for i, a in enumerate(memories):
        for b in memories[i + 1:]:
            wa, wb = words[a["file"]], words[b["file"]]
            if len(wa) >= 8 and len(wb) >= 8 and len(wa & wb) / len(wa | wb) >= 0.45:
                a["findings"].append(finding("note", "overlap", f"overlaps {b['file']} "
                                             f"({round(len(wa & wb) / len(wa | wb) * 100)}% of words shared)"))

    refs = {} if offline else memory_refs(project, sorted(refs_wanted))
    if not offline:
        report["gh"] = "unavailable" if refs is None else "checked" if refs_wanted else "unused"
    for m in memories:
        wanted, m["refs"] = m["refs"], {}
        for num, uses in wanted.items():
            said = (refs or {}).get(num)
            m["refs"][num] = said or {"state": "unknown"}
            if said and said["state"] in ("merged", "closed"):
                for number, where, pending, quote in uses:
                    if pending:
                        m["findings"].append(finding("warning", "ref_done", f"#{num} ({said['kind']}) was "
                                                     f"{said['state']} {said['date']}, but “{quote}” reads as still "
                                                     "to do", number, where))
        del m["_body"]
        m["findings"] = [f for i, f in enumerate(m["findings"]) if f not in m["findings"][:i]]
        m["findings"].sort(key=lambda x: (("error", "warning", "note").index(x["level"]), x["line"]))
    report["memories"] = memories
    return report


def memory_text(report: dict) -> str:
    marks = {"error": "✗", "warning": "!", "note": "·"}
    if not report["exists"]:
        return (f"no memory at {report['dir']} — Claude Code has not saved one for this checkout, or it lives "
                "elsewhere: `autoMemoryDirectory` in Claude Code's settings, or --dir")
    out = [f"memory: {report['dir']}"]
    idx = report["index"]
    if idx:
        out.append(f"index: {idx['lines']} lines, {idx['bytes'] / 1000:.1f} KB "
                   f"(budget {idx['budget_lines']} lines, {idx['budget_bytes'] / 1000:.1f} KB)")
    out.append({"checked": "pull requests and issues: read with gh", "offline": "pull requests and issues: not read (--offline)",
                "unavailable": "pull requests and issues: gh could not answer — not checked",
                "unused": "pull requests and issues: none named"}[report["gh"]])

    def at(f):
        return f"{'index line' if f['where'] == 'index' else 'line'} {f['line']}: " if f["line"] else ""

    if report["problems"]:
        out += ["", "MEMORY.md"] + [f"  {marks[f['level']]} {at(f)}{f['text']}" for f in report["problems"]]
    clean = 0
    for m in report["memories"]:
        named = []
        for what, states in (("items", list(m["ids"].values())), ("pull requests and issues",
                                                                   [r["state"] for r in m["refs"].values()])):
            if states:
                counts = {s: states.count(s) for s in states}
                named.append(f"{len(states)} {what} (" + ", ".join(f"{c} {s}" for s, c in counts.items()) + ")")
        if not m["findings"]:
            clean += 1
            if not named:
                continue
        out += ["", f"{m['file']} · {m['type'] or '?'} · {m['days']}d · {m['description'][:80]}"]
        out += [f"  {marks[f['level']]} {at(f)}{f['text']}" for f in m["findings"]]
        if named:
            out.append("  names " + "; ".join(named))
    found = sum(1 for m in report["memories"] if m["findings"])
    out += ["", f"{len(report['memories'])} memories: {found} with findings, {clean} without"]
    return "\n".join(out)


# ---------------------------------------------------------------- commands

def args_memory_check(p):
    p.add_argument("--dir", help="the memory folder (default: this checkout's, under ~/.claude/projects/)")
    p.add_argument("--offline", action="store_true", help="do not ask gh about pull requests and issues")
    p.add_argument("--json", action="store_true")


def cmd_memory_check(project, args) -> int:
    report = memory_check(project, args.dir, args.offline)
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else memory_text(report))
    return 0


command("memory-check", "Claude Code's memory for this checkout: index against files, dates gone by, "
                                            "and the IDs, pull requests, commits and paths it names",
        args_memory_check, cmd_memory_check, needs="light")
# module: worktree.py
# ---------------------------------------------------------------- worktrees and progress (§24)

# A person running several agent sessions gives each its own git worktree. `worktrees` in the config
# says where they live and how one is set up; spry knows nothing of what the project isolates in it
# (a database, ports, an `.env`) — the project's `worktrees.setup` does that. Claims and the progress
# log live in the main checkout's `.spry/`, so every worktree of one clone reads and writes the same.

WORKTREE_DEFAULTS = defaults("worktrees", "dir", "home_branch", "max", "setup", "share", "stale_after")
SESSION_ENV = ("SPRY_SESSION", "CLAUDE_CODE_SESSION_ID")
AGENT_PID_ENV = ("SPRY_SESSION_PID", "CLAUDE_PID")
AGENT_PROCESS = re.compile(r"(?:^|[/\\\s])(?:claude(?:\.exe)?|claude-code)(?:\s|$)|@anthropic-ai[/\\]claude-code", re.I)
SLOT_PREFIX = "spry-falsify-"


def worktrees_config(project: Project) -> dict | None:
    """`worktrees` with its defaults, or None when the project has no such block."""
    given = project.config.get("worktrees")
    if given is None:
        return None
    if not isinstance(given, dict):
        raise SystemExit("spry.config.json: worktrees is an object — {\"dir\": …, \"max\": …, \"setup\": …}")
    conf = {**WORKTREE_DEFAULTS, **given}
    try:
        conf["max"], conf["stale_after"] = int(conf["max"]), float(conf["stale_after"])
    except (TypeError, ValueError):
        raise SystemExit("spry.config.json: worktrees.max is a number of worktrees, worktrees.stale_after a number of hours")
    if conf["max"] < 1 or conf["stale_after"] <= 0:
        raise SystemExit("spry.config.json: worktrees.max is at least 1 and worktrees.stale_after above 0")
    if not isinstance(conf["share"], list) or not all(isinstance(s, str) for s in conf["share"]):
        raise SystemExit("spry.config.json: worktrees.share is a list of paths")
    if not isinstance(conf["home_branch"], str) or not re.search(r"\{(?:index|name)\}", conf["home_branch"]):
        raise SystemExit("spry.config.json: worktrees.home_branch names each worktree's branch: `alt{index}` or `{name}`")
    return conf


def spry_home(project: Project, *parts: str) -> str:
    """A path under the main checkout's `.spry/` — one for every worktree of this clone."""
    return os.path.join(pace_root(project), ".spry", *parts)


def tree_top(root: str) -> str:
    done = git(root, "rev-parse", "--show-toplevel")
    return os.path.realpath(done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else root)


def pid_alive(pid) -> bool:
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if WINDOWS:
        import ctypes
        kernel = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = ctypes.c_ulong()
        try:
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def agent_pid() -> int:
    """The process a claim lives as long as: `SPRY_SESSION_PID`, else the agent's (`CLAUDE_PID`, or its process
    found among this one's ancestors), else the parent — the shell a person typed the command in."""
    for name in AGENT_PID_ENV:
        given = os.environ.get(name, "")
        if given.isdigit():
            return int(given)
    if not WINDOWS:
        pid = os.getppid()
        for _ in range(12):
            if pid <= 1:
                break
            try:
                done = subprocess.run(["ps", "-o", "ppid=,args=", "-p", str(pid)], capture_output=True, text=True, timeout=5)
            except (OSError, subprocess.SubprocessError):
                break
            parent, _, args = done.stdout.strip().partition(" ")
            if done.returncode != 0 or not parent.strip().isdigit():
                break
            if AGENT_PROCESS.search(args.strip()):
                return pid
            pid = int(parent.strip())
    return os.getppid()


def session_id(project: Project, pid: int) -> str:
    """The agent session's id: from the environment, else the one the session-start hook noted for its process."""
    for name in SESSION_ENV:
        if os.environ.get(name):
            return os.environ[name]
    try:
        return str(json.loads(read(spry_home(project, "worktrees", "sessions", f"{pid}.json"))).get("session") or "")
    except (OSError, ValueError, AttributeError):
        return ""


@contextlib.contextmanager
def file_lock(path: str, wait: float = 30.0):
    """Hold `path` locked for the body; two sessions writing one claim cannot both win."""
    os.makedirs(native(os.path.dirname(path)), exist_ok=True)
    handle = open(native(path), "a+")
    started = time.time()
    try:
        while not lock_try(handle):
            if time.time() - started > wait:
                raise SystemExit(f"{path} stayed locked for {int(wait)}s — another spry command is stuck; try again")
            time.sleep(0.05)
        yield
    finally:
        handle.close()


def write_json(path: str, data: dict) -> None:
    os.makedirs(native(os.path.dirname(path)), exist_ok=True)
    temporary = path + f".{os.getpid()}.tmp"
    write(temporary, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    os.replace(native(temporary), native(path))


def worktree_records(project: Project) -> dict:
    """{name: record} from `.spry/worktrees/<name>.json`: index, path, home branch, and the claim if any."""
    folder, out = spry_home(project, "worktrees"), {}
    if not os.path.isdir(native(folder)):
        return out
    for name in sorted(os.listdir(native(folder)), key=natural_key):
        if name.endswith(".json"):
            try:
                record = json.loads(read(os.path.join(folder, name)))
            except (OSError, ValueError):
                continue
            if isinstance(record, dict) and record.get("name") == name[:-5]:
                out[record["name"]] = record
    return out


def record_path(project: Project, name: str) -> str:
    return spry_home(project, "worktrees", f"{name}.json")


def slot_parent(path: str) -> bool:
    """A falsify slot: a worktree under a `spry-falsify-…` folder, kept or made for one run."""
    return os.path.basename(os.path.dirname(os.path.realpath(path))).startswith(SLOT_PREFIX)


def git_worktrees(project: Project) -> list:
    """[{path, branch, head, main, slot}] from `git worktree list`, the main checkout first."""
    done = git(project.root, "worktree", "list", "--porcelain")
    out = []
    for block in done.stdout.strip().split("\n\n") if done.returncode == 0 else []:
        fields = {}
        for line in block.split("\n"):
            key, _, value = line.partition(" ")
            fields[key] = value
        if "worktree" not in fields:
            continue
        branch = fields.get("branch", "")
        out.append({"path": os.path.realpath(fields["worktree"]), "head": fields.get("HEAD", ""),
                    "branch": branch[len("refs/heads/"):] if branch.startswith("refs/heads/") else "",
                    "main": not out, "slot": bool(out) and slot_parent(fields["worktree"]),
                    "prunable": "prunable" in fields})
    return out


def claim_state(record: dict | None, conf: dict) -> str:
    """free | live | stale for a worktree's claim."""
    held = (record or {}).get("claim")
    if not held:
        return "free"
    if not pid_alive(held.get("pid")) or time.time() - float(held.get("at") or 0) > conf["stale_after"] * 3600:
        return "stale"
    return "live"


def worktree_rows(project: Project, conf: dict) -> list:
    """Every worktree a person works in: the main checkout, each git worktree that is not a falsify slot,
    and each record whose worktree is gone — with its record."""
    records, rows, seen = worktree_records(project), [], set()
    home = os.path.realpath(os.path.join(pace_root(project), conf["dir"]))
    by_path = {os.path.realpath(r.get("path") or ""): r for r in records.values()}
    for tree in git_worktrees(project):
        if tree["slot"]:
            continue
        record = by_path.get(tree["path"])
        name = "main" if tree["main"] else (record or {}).get("name") or os.path.basename(tree["path"])
        if record:
            seen.add(record["name"])
        rows.append({**tree, "name": name, "record": record, "under_dir": os.path.dirname(tree["path"]) == home})
    for name, record in records.items():
        if name not in seen:
            rows.append({"path": os.path.realpath(record.get("path") or ""), "branch": "", "head": "", "main": False,
                         "slot": False, "prunable": True, "name": name, "record": record, "gone": True,
                         "under_dir": True})
    return rows


def free_index(rows: list, conf: dict, wanted: int | None = None) -> int | None:
    taken = {r["record"].get("index") for r in rows if r.get("record")}
    if wanted and wanted not in taken:
        return wanted
    return next((i for i in range(1, conf["max"] + 1) if i not in taken), None)


def find_worktree(rows: list, given: str) -> dict | None:
    for row in rows:
        if row["name"] == given or (given.isdigit() and (row.get("record") or {}).get("index") == int(given)):
            return row
    return None


def here_row(project: Project, rows: list) -> dict | None:
    top = tree_top(project.root)
    return next((r for r in rows if r["path"] == top), None)


def home_branch(conf: dict, name: str, index: int) -> str:
    return conf["home_branch"].replace("{index}", str(index)).replace("{name}", name)


def main_ref(project: Project, fetch: bool = True) -> str:
    """The main branch's head: `origin/<main>` after a fetch when there is a remote, else the local branch."""
    main = main_branch(project)
    if fetch and git(project.root, "remote", "get-url", REMOTE).returncode == 0:
        git(project.root, "fetch", "-q", REMOTE, main)
    remote = f"{REMOTE}/{main}"
    if git(project.root, "rev-parse", "--verify", "--quiet", f"{remote}^{{commit}}").returncode == 0:
        return remote
    return main


def worktree_env(project: Project) -> dict:
    """`SPRY_WORKTREE` and `SPRY_WORKTREE_NAME` of the tree a command runs in: 0 and `main` in the main
    checkout, so a slot's set-up can tell its tree apart from every other."""
    conf = worktrees_config(project)
    if conf is None:
        return {}
    row = here_row(project, worktree_rows(project, conf)) or {}
    record = row.get("record") or {}
    return {"SPRY_WORKTREE": str(record.get("index", 0)), "SPRY_WORKTREE_NAME": row.get("name") or "main"}


def run_setup(project: Project, conf: dict, cwd: str, env: dict) -> tuple:
    """(ok, why) of `worktrees.setup` run once in a new worktree."""
    command = str(conf.get("setup") or "")
    if not command:
        return True, ""
    code, output = run_command(command, cwd, 1800, env)
    if code == 0:
        return True, ""
    last = ANSI.sub("", output).strip().split("\n")[-1] if output.strip() else ""
    return False, "timed out" if code is None else f"exit {code}" + (f": {last}" if last else "")


def worktree_new(project: Project, conf: dict, name: str | None, say=print) -> int:
    if name is not None and (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or name == "main"):
        say(f"`{name}` cannot name a worktree: letters, digits, `.`, `_` and `-`, and not `main`")
        return 2
    rows = worktree_rows(project, conf)
    mine = [r for r in rows if r.get("record") and not r.get("gone")]
    if len(mine) >= conf["max"]:
        say(f"already {len(mine)} worktrees, `worktrees.max` — claim a free one (`worktree list`), or raise the limit")
        return 1
    index = free_index(rows, conf)
    if index is None:
        say("no free index under `worktrees.max` — `worktree prune` drops the records of worktrees that are gone")
        return 1
    name = name or re.sub(r"[^A-Za-z0-9._-]", "-", os.path.basename(tree_top(pace_root(project)))).lstrip("._-") + str(index)
    if find_worktree(rows, name):
        say(f"{name} exists — `worktree claim {name}`")
        return 1
    path = os.path.join(pace_root(project), conf["dir"], name)
    if os.path.lexists(native(path)):
        say(f"{path} exists and is no worktree of this clone — move it away, or pick another name")
        return 1
    home, base = home_branch(conf, name, index), main_ref(project)
    done = git(project.root, "worktree", "add", "-q", "-B", home, path, base)
    if done.returncode != 0:
        say(f"git worktree add failed — {last_line(done)}")
        return 1
    record = {"name": name, "index": index, "path": os.path.realpath(path), "home": home, "made": round(time.time(), 1)}
    write_json(record_path(project, name), record)
    root = os.path.join(path, git_prefix(project.root))
    for rel in conf["share"]:
        source = os.path.join(pace_root(project), rel)
        if os.path.isfile(native(source)) and not os.path.exists(native(os.path.join(root, rel))):
            os.makedirs(native(os.path.dirname(os.path.join(root, rel))), exist_ok=True)
            shutil.copy2(native(source), native(os.path.join(root, rel)))
    ok, why = run_setup(project, conf, root, {"SPRY_WORKTREE": str(index), "SPRY_WORKTREE_NAME": name})
    if not ok:
        say(f"{name} made at {path}, on `{home}`, but worktrees.setup failed ({why}) — fix it, then run it there "
            f"with SPRY_WORKTREE={index} SPRY_WORKTREE_NAME={name}")
        return 1
    say(f"{name} · index {index} · `{home}` at {base}" + (" · set up" if conf.get("setup") else ""))
    say(path)
    return 0


def worktree_claim(project: Project, conf: dict, given: str, say=print) -> int:
    rows = worktree_rows(project, conf)
    row = find_worktree(rows, given)
    if row is None:
        say(f"no worktree `{given}` — `worktree new{' ' + given if not given.isdigit() else ''}` makes it")
        return 1
    if row["main"]:
        say("the main checkout is never claimed: plan-only sessions share it")
        return 2
    if row.get("gone"):
        say(f"{row['name']} is gone from git — `worktree prune` drops its record")
        return 1
    pid = agent_pid()
    with file_lock(spry_home(project, "worktrees", ".lock")):
        record = (worktree_records(project).get(row["name"]) or row.get("record") or {}).copy()
        if not record:
            index = free_index(rows, conf, int(m.group(1)) if (m := re.search(r"(\d+)$", row["name"])) else None)
            record = {"name": row["name"], "index": index, "path": row["path"],
                      "home": home_branch(conf, row["name"], index) if index else row["branch"], "made": round(time.time(), 1)}
        state, held = claim_state(record, conf), record.get("claim") or {}
        if state == "live" and int(held.get("pid") or 0) != pid:
            say(f"{row['name']} is claimed by another session (pid {held.get('pid')}"
                + (f", {held['session'][:8]}" if held.get("session") else "")
                + f") since {time.strftime('%H:%M', time.localtime(float(held.get('since') or 0)))} — pick another")
            return 1
        if state == "stale":
            say(f"{row['name']}: the claim of pid {held.get('pid')} was stale — taken")
        now = round(time.time(), 1)
        record["claim"] = {"session": session_id(project, pid), "pid": pid, "at": now,
                           "since": held.get("since", now) if state == "live" else now}
        write_json(record_path(project, row["name"]), record)
    index = f" · index {record['index']}" if record.get("index") else ""
    say(f"{row['name']} claimed{index} · `{row['branch'] or 'detached'}`")
    say(row["path"])
    return 0


def worktree_release(project: Project, conf: dict, given: str | None, say=print, force: bool = False,
                     pid: int | None = None, session: str = "") -> int:
    rows = worktree_rows(project, conf)
    row = find_worktree(rows, given) if given else here_row(project, rows)
    if row is None or row["main"]:
        say("not in a worktree spry knows — name one: `worktree release <name>`")
        return 1
    pid = pid or agent_pid()
    with file_lock(spry_home(project, "worktrees", ".lock")):
        record = worktree_records(project).get(row["name"])
        held = (record or {}).get("claim")
        if not held:
            say(f"{row['name']} is not claimed")
            return 0
        ours = int(held.get("pid") or 0) == pid or (session and held.get("session") == session)
        if not ours and claim_state(record, conf) == "live" and not force:
            say(f"{row['name']} is claimed by another live session (pid {held.get('pid')}) — `--force` drops it anyway")
            return 1
        record.pop("claim", None)
        write_json(record_path(project, row["name"]), record)
    say(f"{row['name']} released")
    return 0


def worktree_home(project: Project, conf: dict, given: str | None, say=print) -> int:
    rows = worktree_rows(project, conf)
    row = find_worktree(rows, given) if given else here_row(project, rows)
    if row is None or row.get("gone"):
        say("not in a worktree spry knows — name one: `worktree home <name>`")
        return 1
    if row["main"]:
        say(f"the main checkout rests on `{main_branch(project)}`: `git checkout {main_branch(project)} && git pull --ff-only`")
        return 1
    record = row.get("record") or {}
    home = record.get("home") or (home_branch(conf, row["name"], record["index"]) if record.get("index") else "")
    if not home:
        say(f"{row['name']} has no home branch yet — `worktree claim {row['name']}` gives it one")
        return 1
    if git(row["path"], "status", "--porcelain", "--untracked-files=no").stdout.strip():
        say(f"{row['name']} has uncommitted changes — commit or stash them first")
        return 1
    base = main_ref(project)
    done = git(row["path"], "checkout", "-q", "-B", home, base)
    if done.returncode != 0:
        say(f"git checkout failed — {last_line(done)}")
        return 1
    sha = git(row["path"], "rev-parse", "--short", "HEAD").stdout.strip()
    say(f"{row['name']} on `{home}` at {base} ({sha})")
    claim_touch(project, root=row["path"])
    return 0


def worktree_prune(project: Project, conf: dict | None, kept: bool = False, say=print) -> int:
    """Remove falsify slot trees no run owns, and the records of worktrees that are gone. Kept slot trees
    — warm for the next run — go only with `kept`."""
    git(project.root, "worktree", "prune")
    trees = git_worktrees(project)
    homes = {os.path.realpath(falsify_home(Project(os.path.join(t["path"], git_prefix(project.root)), load=False,
                                                   config=project.config)))
             for t in trees if not t["slot"]}
    removed = 0
    by_parent: dict = {}
    for t in trees:
        if t["slot"]:
            by_parent.setdefault(os.path.dirname(t["path"]), []).append(t["path"])
    for parent, paths in sorted(by_parent.items()):
        if os.path.realpath(parent) in homes and not kept:
            continue
        held = take_home(parent) if os.path.isdir(native(parent)) else None
        if os.path.isdir(native(parent)) and held is None:
            say(f"in use by a falsify run: {parent}")
            continue
        try:
            for path in paths:
                drop_links(path)
                git(project.root, "worktree", "remove", "--force", path)
                shutil.rmtree(native(path), ignore_errors=True)
                say(f"removed: {path}")
                removed += 1
        finally:
            if held:
                held.close()
        if os.path.realpath(parent) not in homes:
            shutil.rmtree(native(parent), ignore_errors=True)
    git(project.root, "worktree", "prune")
    if conf is not None:
        for row in worktree_rows(project, conf):
            if row.get("gone"):
                os.remove(native(record_path(project, row["name"])))
                say(f"forgot: {row['name']} — its worktree is gone")
                removed += 1
    if not removed:
        say("nothing to prune")
    return 0


def row_slice(row: dict) -> tuple:
    """(ID, slice file text, ID of the story, task or bug it belongs to) of the slice a worktree's branch
    builds, or (None, None, None)."""
    if not row.get("branch") or not os.path.isdir(native(row["path"])):
        return None, None, None
    root = find_root(row["path"])
    if not root:
        return None, None, None
    try:
        project = Project(root, load=False)
        names = Names(project)
        named = branch_slices(names, row["branch"])
    except (SystemExit, OSError, ValueError):
        return None, None, None
    if not named:
        return None, None, None
    ident, doc = named[0]
    folder = project.item_dir.match(os.path.basename(os.path.dirname(doc)))
    return ident, names.read(doc) or "", f"{folder.group(1)}-{folder.group(2)}" if folder else None


def worktree_list(project: Project, conf: dict, say=print, now: float | None = None) -> int:
    """Each worktree: its index, branch and claim; the step its slice is at; what its agent session is
    doing, from Claude Code's session log."""
    rows, now = worktree_rows(project, conf), now or time.time()
    for row in rows:
        record = row.get("record") or {}
        index = f"#{record['index']}" if record.get("index") else ("—" if not row["main"] else "main")
        state = claim_state(record, conf)
        held = record.get("claim") or {}
        claim = ("" if row["main"] else "free" if state == "free" else
                 f"claimed by pid {held.get('pid')}" + (f" ({held['session'][:8]})" if held.get("session") else "")
                 + f" since {time.strftime('%m-%d %H:%M', time.localtime(float(held.get('since') or 0)))}"
                 + (" · stale" if state == "stale" else ""))
        if row.get("gone"):
            say(f"{row['name']} · {index} · gone — `worktree prune` forgets it")
            continue
        parts = [row["name"], index, f"`{row['branch'] or 'detached'}`"] + ([claim] if claim else [])
        say(" · ".join(parts))
        say(f"    {row['path']}")
        stage = worktree_stage(row, project)
        if stage:
            say(f"    {stage}")
        try:
            session = session_log(row, project, now)
        except (OSError, ValueError):
            session = None
        if session:
            doing, _asks = session.state(now)
            say(f"    {doing} · context {session.context // 1000}k")
    try:
        locks = [p for p in lock_paths(project) if os.path.exists(native(p))]
    except SystemExit:
        locks = []
    for lock in locks:
        with open(native(lock), "a+") as handle:
            if not lock_try(handle):
                say(lock_holder(lock))
    left = conf["max"] - sum(1 for r in rows if r.get("record") and not r.get("gone"))
    if left > 0:
        say(f"{left} more under `worktrees.max` — `worktree new` makes one")
    return 0


# -- a claim lives while its worktree works

def claim_touch(project: Project, root: str | None = None) -> None:
    """Renew the claim of the worktree this command runs in: a step, a gate, a falsify run, an open, a close, a
    merge. A claim nobody renews for `worktrees.stale_after` hours is stale. Never fails the command."""
    try:
        conf = worktrees_config(project)
        if conf is None:
            return
        top = tree_top(root or project.root)
        row = next((r for r in worktree_rows(project, conf) if r["path"] == top), None)
        record = (row or {}).get("record") or {}
        if record.get("claim"):
            with file_lock(spry_home(project, "worktrees", ".lock"), wait=5):
                fresh = worktree_records(project).get(record["name"])
                if fresh and fresh.get("claim"):
                    fresh["claim"]["at"] = round(time.time(), 1)
                    write_json(record_path(project, record["name"]), fresh)
    except (OSError, ValueError, SystemExit, subprocess.SubprocessError):
        pass


# -- what a worktree is doing: its slice's step, and its agent session


def ago(seconds: float) -> str:
    s = max(0, int(seconds))
    return f"{s}s" if s < 60 else f"{s // 60}m" if s < 3600 else f"{s // 3600}h{s % 3600 // 60:02d}"


def worktree_stage(row: dict, project: Project) -> str | None:
    """`S-2 › SL-4 <title> · step 2 of 4 · <step>` from the slice file, the folder it sits in and the
    branch's `Step:` trailers."""
    ident, text, parent = row_slice(row)
    if not ident:
        return None
    fm = parse_front_matter(text)[0] or {}
    state, title = fm.get("state", "?"), fm.get("title", "")
    steps = [s for s in slice_steps(text) if s["n"]]
    head = f"{parent + ' › ' if parent else ''}{ident} {title}".strip()
    if not steps:
        return f"{head} · {state}"
    base = f"{REMOTE}/{main_branch(project)}"
    if git(row["path"], "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        base = main_branch(project)
    log = git(row["path"], "log", f"{base}..HEAD", "--format=%(trailers:key=Step,valueonly=true)").stdout
    done = {int(n) for n in re.findall(re.escape(ident) + r"/(\d+)", log)}
    total = len(steps)
    if state == "closed":
        return f"{head} · all {total} steps · closed — merging"
    if len(done) >= total:
        return f"{head} · all {total} steps committed · closing"
    k = min(set(range(1, total + 1)) - done)
    return f"{head} · step {k} of {total} · {steps[k - 1]['title']}" if state == "open" else f"{head} · {state}"


class Transcript:
    """One Claude Code session log, read a little further on every refresh (`progress.transcripts`)."""

    OVER = {"completed", "failed", "killed", "stopped", "cancelled", "error"}

    def __init__(self, path: str):
        self.path, self.offset, self.rest = path, 0, b""
        self.seen, self.spend, self.context = set(), 0.0, 0
        self.stop, self.last = None, 0.0
        self.begun, self.cleared = 0.0, False  # the session's first line, or its last `/clear`
        self.pending, self.background = {}, {}

    def read(self, weights: dict):
        try:
            with open(native(self.path), "rb") as handle:
                handle.seek(self.offset)
                data = self.rest + handle.read()
                self.offset = handle.tell()
        except OSError:
            return
        lines = data.split(b"\n")
        self.rest = lines.pop()
        for raw in lines:
            try:
                record = json.loads(raw)
            except ValueError:
                continue
            if isinstance(record, dict):
                self.row(record, weights)

    def row(self, record: dict, weights: dict):
        kind = record.get("type")
        try:
            at = pace_stamp(str(record.get("timestamp")))
            self.begun = min(self.begun, at) if self.begun else at
        except ValueError:
            at = self.last
        if kind == "queue-operation":
            text = str(record.get("content") or "")
            use, status = re.search(r"<tool-use-id>([^<]+)<", text), re.search(r"<status>([^<]+)<", text)
            if use and status and status.group(1) in self.OVER:
                self.background.pop(use.group(1), None)
            return
        message = record.get("message") if isinstance(record.get("message"), dict) else {}
        record["message"], content = message, message.get("content")
        if kind == "assistant":
            self.last, self.stop = at, message.get("stop_reason") or self.stop
            used = pace_usage(record, self.seen)
            if used:
                self.context = int(pace_context(used))
                self.spend += pace_spend(used, weights)
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    given = block.get("input") if isinstance(block.get("input"), dict) else {}
                    self.pending[block.get("id")] = (block.get("name"), tool_doing(block), at,
                                                     bool(given.get("run_in_background")))
        elif kind == "user":
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_result" and block.get("tool_use_id") in self.pending:
                    name, text, started, background = self.pending.pop(block["tool_use_id"])
                    result = record.get("toolUseResult") if isinstance(record.get("toolUseResult"), dict) else {}
                    if background or result.get("isAsync") or result.get("status") == "async_launched":
                        self.background[block["tool_use_id"]] = (name, text, started)
            if isinstance(content, str) and content.lstrip().startswith("<command-name>/clear<"):
                self.begun, self.cleared = at, True
            if isinstance(content, str) and content.lstrip().startswith(("<command-name>", "<local-command-")):
                self.stop, self.last = "end_turn", at  # `/clear` and its kind: the session waits, nothing runs
                self.pending.clear()
            elif (record.get("origin") or {}).get("kind") == "human" or isinstance(content, str):
                self.stop, self.last = None, at
                self.pending.clear()  # a new prompt: whatever was unanswered was interrupted

    def state(self, now: float) -> tuple:
        """(text, waits_on_you) — what the session is doing now."""
        asked = [p for p in self.pending.values() if p[0] == "AskUserQuestion"]
        if asked:
            return f"asked you a question · {ago(now - asked[0][2])}", True
        if self.pending:
            name, text, started, _bg = max(self.pending.values(), key=lambda p: p[2])
            return f"running: {text} · {ago(now - started)}", False
        waiting = [w for w in self.background.values() if now - w[2] < 3 * 3600]
        if self.stop == "end_turn":
            if waiting:
                name, text, started = max(waiting, key=lambda p: p[2])
                return f"waiting on: {text} · {ago(now - started)}", False
            return f"waiting on you · {ago(now - self.last)}", True
        return f"working · {ago(now - self.last)} ago", False


def tool_doing(block: dict) -> str:
    given = block.get("input") if isinstance(block.get("input"), dict) else {}
    name = block.get("name") or "?"
    if name == "Bash":
        return str(given.get("description") or re.sub(r"\s+", " ", str(given.get("command", ""))))[:80]
    if name in ("Write", "Edit", "Read"):
        return f"{name.lower()} {os.path.basename(str(given.get('file_path', '')))}"
    if name == "Agent":
        return str(given.get("description") or "an agent")
    return f"{name} {given.get('description') or given.get('skill') or ''}".strip()


TRANSCRIPTS: dict = {}


def session_log(row: dict, project: Project, now: float) -> Transcript | None:
    """The session log of the worktree that spoke last, among the three written most recently in 48 hours:
    `/clear` starts a new file and touches the old one."""
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    folder = os.path.join(home, "projects", re.sub(r"[^A-Za-z0-9]", "-", row["path"].rstrip(os.sep)))
    logs = [p for p in glob.glob(os.path.join(folder, "*.jsonl")) if now - os.path.getmtime(p) < 48 * 3600]
    if not logs:
        return None
    weights, read_ = pace_config(project)["weights"], []
    for path in sorted(logs, key=os.path.getmtime)[-3:]:
        transcript = TRANSCRIPTS.setdefault(path, Transcript(path))
        transcript.read(weights)
        read_.append(transcript)
    return max(read_, key=lambda t: t.last)


def worktree_command(project: Project, args, say=print) -> int:
    if args.action == "prune":
        return worktree_prune(project, worktrees_config(project), args.kept, say)
    conf = worktrees_config(project)
    if conf is None:
        say("no `worktrees` block in spry/spry.config.json — add one to let spry make and hand out worktrees "
            "(DESIGN.md §24); `worktree prune` works without it")
        return 2
    if args.action == "list":
        return worktree_list(project, conf, say)
    if args.action == "new":
        return worktree_new(project, conf, args.name, say)
    if args.action == "claim":
        return worktree_claim(project, conf, args.name, say)
    if args.action == "release":
        return worktree_release(project, conf, args.name, say, force=args.force)
    return worktree_home(project, conf, args.name, say)


def hook_worktree_lines(project: Project, payload: dict) -> list:
    """The session-start hook's lines about the worktree the session is in; and the session noted for its process."""
    conf = worktrees_config(project)
    if conf is None:
        return []
    pid = agent_pid()
    if payload.get("session_id"):
        write_json(spry_home(project, "worktrees", "sessions", f"{pid}.json"),
                   {"session": str(payload["session_id"]), "pid": pid, "at": round(time.time(), 1)})
    rows = worktree_rows(project, conf)
    row = here_row(project, rows)
    if row is None or row["main"]:
        made = [r for r in rows if r.get("record") and not r.get("gone")]
        return [f"The main checkout, with {len(made)} worktree{'s' if len(made) != 1 else ''} beside it: "
                "`/spry:worktree` claims one to build in."] if made else []
    record = row.get("record") or {}
    index = f" (index {record['index']})" if record.get("index") else ""
    held, state = record.get("claim") or {}, claim_state(record, conf)
    if state == "live" and int(held.get("pid") or 0) == pid:
        session = str(payload.get("session_id") or "")
        if session and held.get("session") != session:  # a `/clear` keeps the claim under a new session id
            with file_lock(spry_home(project, "worktrees", ".lock"), wait=5):
                fresh = worktree_records(project).get(row["name"]) or {}
                if int((fresh.get("claim") or {}).get("pid") or 0) == pid:
                    fresh["claim"]["session"] = session
                    write_json(record_path(project, row["name"]), fresh)
        return [f"This session is in worktree {row['name']}{index}, claimed by this session."]
    if state == "live":
        return [f"This session is in worktree {row['name']}{index}, which another live session claimed (pid "
                f"{held.get('pid')}). Leave it: `/spry:worktree` picks a free one (spry/process/slicing.md *Worktrees*)."]
    return [f"This session is in worktree {row['name']}{index}, not claimed — `python3 spry/tool/spry.py worktree "
            f"claim {row['name']}` before building here."]


def hook_session_end(project: Project, payload: dict) -> dict | None:
    """When a session ends, its worktree claims go with it — but not on `/clear`, which goes on in the same
    process: the session-start hook that follows moves the claim to the new session id."""
    conf = worktrees_config(project)
    if conf is None or payload.get("reason") == "clear":
        return None
    pid, session = agent_pid(), str(payload.get("session_id") or "")
    with file_lock(spry_home(project, "worktrees", ".lock"), wait=5):
        for name, record in worktree_records(project).items():
            held = record.get("claim") or {}
            if held and (int(held.get("pid") or 0) == pid or (session and held.get("session") == session)):
                record.pop("claim", None)
                write_json(record_path(project, name), record)
    with contextlib.suppress(OSError):
        os.remove(native(spry_home(project, "worktrees", "sessions", f"{pid}.json")))
    return None


# ---------------------------------------------------------------- commands

def args_worktree(p):
    wsub = p.add_subparsers(dest="action", required=True)
    wsub.add_parser("list", help="every worktree: index, branch, claim, its slice's step, what its session is doing")
    q = wsub.add_parser("new", help="make one under worktrees.dir on its home branch at the main branch's head, then set it up")
    q.add_argument("name", nargs="?")
    q = wsub.add_parser("claim", help="take a worktree for this session; refuses one a live session holds")
    q.add_argument("name", metavar="name|index")
    q = wsub.add_parser("release", help="give back this worktree's claim (or the one named)")
    q.add_argument("name", nargs="?")
    q.add_argument("--force", action="store_true", help="drop a claim another live session holds")
    q = wsub.add_parser("home", help="put the worktree back on its home branch at the main branch's head")
    q.add_argument("name", nargs="?")
    q = wsub.add_parser("prune", help="remove falsify slot trees no run owns, and records of worktrees that are gone")
    q.add_argument("--kept", action="store_true", help="also the slot trees kept warm between runs")


def cmd_worktree(project, args) -> int:
    return worktree_command(project, args)


command("worktree", "the worktrees sessions build in: list, make, claim, release, home, prune (§24)",
        args_worktree, cmd_worktree, needs="light")
# module: hooks.py
# ---------------------------------------------------------------- agent hooks

# Claude Code runs these from the plugin's hooks/hooks.json, each filtered so that no process starts
# for a tool call it cannot be about. Each acts only when its key under `hooks` in the config is true;
# `SPRY_HOOKS=off` turns all of them off. A hook's own failure lets the call through: `check`, CI and
# `merge-check` stay the authority, and a hook only says it sooner.
AGENT_HOOKS = ("session", "link_fields", "cited_criteria", "check_edit", "merge", "check_stop", "step_commit",
               "session_end", "long_checks")
HOOKS_SINCE = (0, 34, 0)
LINK_FIELDS = ("branch", "pr", "owner")
IN_PLACE = re.compile(r"\b(?:g?sed|perl)\b[^|;&\n]*\s-[a-zA-Z]*i")
LINK_KEY = re.compile(r"\b(?:branch|pr|owner):")
GH_VALUE_FLAGS = {"-t", "--subject", "-b", "--body", "-F", "--body-file", "-A", "--author-email",
                  "--match-head-commit", "-R", "--repo"}


def version_tuple(text: str) -> tuple:
    return tuple(int(n) for n in re.findall(r"\d+", text)[:3])


def vendored_version(path: str) -> tuple | None:
    """The `VERSION` of a copy of this tool, read from its head without running it."""
    try:
        with open(native(path), encoding="utf-8") as handle:
            m = re.search(r'^VERSION = "([^"]+)"', handle.read(32768), re.M)
    except OSError:
        return None
    return version_tuple(m.group(1)) if m else None


def vendored_patches(path: str) -> int:
    """How many local patches a copy of this tool carries (`PATCHES`): a patched copy runs its own hooks."""
    try:
        with open(native(path), encoding="utf-8") as handle:
            m = re.search(r"^PATCHES = (\d+)", handle.read(32768), re.M)
    except OSError:
        return 0
    return int(m.group(1)) if m else 0


def edited_text(payload: dict, before: str | None) -> str | None:
    """The file as an Edit or Write in the payload would leave it — None when it cannot be known."""
    given = payload.get("tool_input") or {}
    if payload.get("tool_name") == "Write":
        return given.get("content")
    old, new = given.get("old_string"), given.get("new_string")
    if before is None or not isinstance(old, str) or not isinstance(new, str) or old not in before:
        return None
    return before.replace(old, new) if given.get("replace_all") else before.replace(old, new, 1)


def hook_file(project: Project, payload: dict) -> tuple:
    """(absolute path, path from the root, current text or None) of the file an Edit or Write names."""
    path = (payload.get("tool_input") or {}).get("file_path") or ""
    if not path:
        return "", "", None
    path = os.path.abspath(os.path.join(payload.get("cwd") or project.root, path))
    text = read(path) if os.path.isfile(native(path)) else None
    return path, project.rel(path), text


def deny(reason: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def current_branch(project: Project) -> str:
    done = git(project.root, "rev-parse", "--abbrev-ref", "HEAD")
    return done.stdout.strip() if done.returncode == 0 else ""


def hook_session(project: Project, payload: dict) -> dict | None:
    """What a new or compacted session would otherwise look for: the config, the tool, this branch's slice."""
    lines = ["spry project: the config is spry/spry.config.json; run the tool as "
             "`python3 spry/tool/spry.py <command>`; the rules are in spry/process/."]
    branch, main = current_branch(project), main_branch(project)
    if branch and branch not in (main, "HEAD"):
        names = Names(project)
        named = branch_slices(names, branch)
        if named:
            ident, doc = named[0]
            fm = parse_front_matter(names.read(doc) or "")[0] or {}
            who = unset_if_template(fm.get("owner"))
            owner = f", owner {who}" if who else ""
            lines.append(f"This branch builds {ident} {fm.get('title', '')} — {fm.get('state', '?')}{owner}: "
                         f"{doc}. Its work order is the plan; spry/process/slicing.md says what comes next.")
            steps = [st for st in slice_steps(names.read(doc) or "") if st["n"]]
            if steps:
                lines.append(f"{ident} is built in {len(steps)} steps, one commit each: `python3 spry/tool/spry.py "
                             f"step {ident}` names the next one, and `step {ident} --commit` commits it "
                             f"(slicing.md *Build* step 3).")
        else:
            lines.append(f"This branch, `{branch}`, is no slice's branch.")
    elif branch and branch != "HEAD":
        lines.append(f"On `{main}`, the main branch.")
    try:
        lines += hook_worktree_lines(project, payload)
    except (OSError, ValueError, SystemExit, subprocess.SubprocessError):
        pass
    tone = os.path.join(project.root, ".spry", "tone")
    if os.path.isfile(native(tone)) and read(tone).strip():
        lines.append(f"The person set their tone to {read(tone).strip()} (spry/process/chat.md *Audience*).")
    on = [n for n in AGENT_HOOKS if (project.config.get("hooks") or {}).get(n)]
    lines.append("spry hooks on: " + ", ".join(on) + " (`hooks` in the config; SPRY_HOOKS=off turns them off).")
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines)}}


def branch_slices(names: "Names", branch: str) -> list:
    """[(ID, file)] of the slices a branch builds, from file names alone — no plan loaded. By file name
    first, as slice-open names branches; only then each slice's `branch:`."""
    docs = sorted((ident, d) for ident, places in names.located().items() for kind, d, _ in places if kind == "slice")
    return [(i, d) for i, d in docs if os.path.basename(d)[:-3].lower() == branch.lower()] or \
        [(i, d) for i, d in docs if (parse_front_matter(names.read(d) or "")[0] or {}).get("branch") == branch]


def hook_link_fields(project: Project, payload: dict) -> dict | None:
    """A slice's `branch`, `pr` and `owner` are set by `link`, which checks them, not by hand."""
    given = payload.get("tool_input") or {}
    if payload.get("tool_name") == "Bash":
        command = given.get("command") or ""
        slice_doc = re.search(r"\b" + re.escape(project.ids["slice"]) + r"-\d+[\w-]*\.md\b", command)
        if IN_PLACE.search(command) and slice_doc and LINK_KEY.search(command):
            return deny("A slice's `branch`, `pr` and `owner` are set with `python3 spry/tool/spry.py "
                        "link SL-<n> --branch <b> --pr <n> --owner [<name>]`, which checks each one — "
                        "not with an in-place edit.")
        return None
    path, rel, before = hook_file(project, payload)
    if before is None or not rel.startswith("spry/plan/") or not project.slice_file.match(os.path.basename(path)):
        return None
    after = edited_text(payload, before)
    old, new = parse_front_matter(before)[0], parse_front_matter(after or "")[0]
    if old is None or new is None:
        return None  # `check` names a broken front-matter
    changed = [k for k in LINK_FIELDS if str(old.get(k) or "") != str(new.get(k) or "")]
    if not changed:
        return None
    flags = " ".join(f"--{k} {shlex.quote(str(new[k]))}" if new.get(k) else "--owner" if k == "owner" else f"--{k} <{k}>"
                     for k in changed)
    return deny(f"`{'`, `'.join(changed)}` in {old.get('id', rel)} {'is' if len(changed) == 1 else 'are'} set by the "
                f"tool, which checks {'it' if len(changed) == 1 else 'them'}: `python3 spry/tool/spry.py link "
                f"{old.get('id', 'SL-<n>')} {flags}`. Make the rest of the edit without changing "
                f"{'that line' if len(changed) == 1 else 'those lines'}.")


def hook_cited_criteria(project: Project, payload: dict) -> dict | None:
    """Changing a criterion that tests already cite is the story owner's call: ask the person now,
    not at `merge-check`."""
    path, rel, before = hook_file(project, payload)
    if before is None or not rel.startswith("spry/plan/") or os.path.basename(path) != "README.md":
        return None
    fm = parse_front_matter(before)[0] or {}
    story = str(fm.get("id", ""))
    if not story.startswith(project.ids["story"] + "-"):
        return None
    old, new = ac_texts(before, struck=True), ac_texts(edited_text(payload, before) or before, struck=True)
    cited = {}
    for ac in [a for a in old if new.get(a) != old[a]]:
        done = git(project.root, "grep", "-l", "-E", "--untracked", "-e", f"{re.escape(story)}/{ac}([^0-9]|$)", "--", ".",
                   ":(exclude)spry", ":(exclude)*.md")
        if done.returncode == 0 and done.stdout.strip():
            cited[ac] = done.stdout.split()
    if not cited:
        return None
    where = "; ".join(f"{story}/{ac} by {', '.join(files[:3])}{' …' if len(files) > 3 else ''}"
                      for ac, files in cited.items())
    who = unset_if_template(fm.get("owner"))
    owner = f" ({who})" if who else ""
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "ask",
        "permissionDecisionReason": f"This changes criteria that tests already cite — {where}. The story's owner{owner} "
                                    f"decides a criterion: with code changed on the same branch, the slice needs "
                                    f"`criteria_approved_by:` them before merge-check passes."}}


def check_file(project: Project, path: str, text: str) -> list:
    """`check` of one document by its text: front-matter, budget, guides and placeholders, links, glossary."""
    gloss = os.path.join(project.root, project.config.get("glossary", default("glossary")))
    terms = glossary_terms(read(gloss)) if os.path.isfile(native(gloss)) else []
    project.problems = []
    fm = {}
    if project.rel(path) != "AGENTS.md":
        fm, _start, errors = parse_front_matter(text)
        for line, message in errors:
            project.problem(path, line, message)
    check_text(project, path, text, fm or {}, banned_patterns(terms), budget_patterns(project), gloss)
    return project.problems


def hook_check_edit(project: Project, payload: dict) -> dict | None:
    """After an edit to a document `check` reads, the errors in that one file — not the whole plan."""
    path, rel, text = hook_file(project, payload)
    skipped = ("spry/process/", "spry/tool/", "spry/skills/", "spry/history/")
    if text is None or not rel.endswith(".md") or rel.startswith(skipped) or \
            not (rel.startswith("spry/") or rel == "AGENTS.md"):
        return None
    errors = [p for p in check_file(project, path, text) if p.level == "error"]
    if not errors:
        return None
    return {"decision": "block", "reason": f"spry check of {rel}: {len(errors)} error{'s' if len(errors) != 1 else ''} "
                                           f"— fix {'it' if len(errors) == 1 else 'them'} now:\n" +
                                           "\n".join(str(p) for p in errors[:15])}


def merge_target(command: str):
    """What a `gh pr merge` in the command names — a PR number, a branch, or "" for the current
    branch; False when the command merges no pull request."""
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return False
    parts, part = [], []
    for token in tokens:
        if token and set(token) <= set(";&|"):
            parts.append(part)
            part = []
        else:
            part.append(token)
    for words in parts + [part]:
        if words[:3] != ["gh", "pr", "merge"]:
            continue
        rest, i, found = words[3:], 0, ""
        while i < len(rest):
            word = rest[i]
            if word in ("-R", "--repo") or word.startswith("--repo="):
                return False  # another repository's pull request
            if word in GH_VALUE_FLAGS:
                i += 2
                continue
            if not word.startswith("-") and not found:
                m = re.search(r"/pull/(\d+)", word)
                found = m.group(1) if m else word.lstrip("#")
            i += 1
        return found
    return False


def hook_merge(project: Project, payload: dict) -> dict | None:
    """`merge-check` before `gh pr merge` of a slice's pull request — it holds even when CI never ran."""
    target = merge_target((payload.get("tool_input") or {}).get("command") or "")
    if target is False:
        return None
    if os.environ.get(RUN_ENV):
        return deny(RUN_NO_MERGE)
    full = Project(project.root)
    slices = full.of_type("slice")
    if target.isdigit():
        found = [s for s in slices if str(s.fm.get("pr", "")).lstrip("#") == target]
    else:
        branch = target or current_branch(full)
        found = [s for s in slices if branch and branch in (branch_of(s), slice_branch(s))]
    if len(found) != 1:
        return None  # not a slice's pull request: a plan PR, or one spry does not track
    if current_branch(full) not in (branch_of(found[0]), slice_branch(found[0])):
        return None  # this tree holds another branch's copy of the slice; merging.md runs merge-check on the PR's
    lines = merge_check(full, found[0].id, f"origin/{main_branch(full)}")
    blocks = [text for level, text in lines if level == "block"]
    if not blocks:
        return None
    return deny(f"merge-check {found[0].id}: {len(blocks)} thing{'s block' if len(blocks) != 1 else ' blocks'} the "
                f"merge —\n" + "\n".join("✗ " + b for b in blocks) + "\n/spry:merge says what to do with each.")


GIT_COMMIT = re.compile(r"(?:^|[;&|(]\s*|\s)git\s+(?:-[cC]\s+\S+\s+)*commit\b")
FOLDS = re.compile(r"\s--(?:fixup(?!=(?:amend|reword):)|amend)\b")
# A commit that takes more than what is staged: `-a`/`--all` (also in a cluster such as `-am`),
# `-i`/`--include`, `-o`/`--only`, a pathspec, or files staged by `git add` in the same command.
COMMIT_TAKES_MORE = re.compile(r"(?:^|\s)-(?:[a-zA-Z]*[aio][a-zA-Z]*|-all|-include|-only)(?=\s|$)|\s--(?:\s|$)|\bgit\s+add\b")


# A spry command that runs the tests: `gate` (not `--fast`), `falsify run`, `step <slice> --commit`,
# and `merge-ready`, which runs the gate when CI did not run and waits on CI with `--wait`.
LONG_CHECK = re.compile(r"spry\.py\b(?:\s+--root\s+\S+)?\s+(gate|falsify\s+run|step|merge-ready)(?![\w-])([^;&|\n]*)")


def long_check(command: str, busy: bool = False) -> str | None:
    """The spry command in `command` that runs tests and can outlast a tool call's 10 minutes, or None.
    `busy`: the check lock has no slot free, so a `gate --fast` waits for one and can outlast it too."""
    for m in LONG_CHECK.finditer(command):
        verb, rest = m.group(1), m.group(2)
        if ((verb == "gate" and ("--fast" not in rest or busy)) or verb.startswith("falsify") or verb == "merge-ready"
                or (verb == "step" and "--commit" in rest)):
            return re.sub(r"\s+", " ", f"{verb}{rest}").strip()
    return None


def lock_busy(project: Project) -> str:
    """Who holds or waits for the check lock when a `gate --fast` arriving now would wait (CH-179), else
    "". The lock hands a slot to the run waiting longest that may take it, so the fast gate waits unless
    one of the slots it may take is free and wanted by no one ahead. With no green fast gate timed yet,
    or one of `long` minutes or more, it may take only the first. From the clone's run files; never fails."""
    try:
        conf = lock_config(project)
        if conf is None or os.environ.get(LOCK_ENV):
            return ""
        rows = live_runs(project)
        mine = conf["slots"]
        if conf["long"] is not None and mine > 1:
            steps = [name for name, *_ in gate_steps(project, fast=True)]
            usual = step_estimates(project, steps)
            known = sum(usual.values()) if all(name in usual for name in steps) else None
            if known is None or known >= conf["long"] * 60:
                mine = 1
    except (SystemExit, OSError, ValueError):
        return ""
    now = time.time()
    waiting = [r for r in rows if r.get("waiting") and now - float(r.get("at") or 0) <= QUEUE_STALE]
    held = {int(r["slot"]) for r in rows if not r.get("waiting") and isinstance(r.get("slot"), int)}
    if any(n + 1 not in held and not any(n < may_take(w) for w in waiting) for n in range(mine)):
        return ""
    return "; ".join(f"{r.get('what', '?')} {run_who(r)}" + (" (waiting)" if r.get("waiting") else "")
                     for r in [r for r in rows if not r.get("waiting") and r.get("slot")] + waiting) or "another run"


def hook_long_checks(project: Project, payload: dict) -> dict | None:
    """A gate, a falsify run, a step's commit or `merge-ready` run in the foreground can pass the agent's 10-minute
    limit on one call — waiting on the check lock, or on the affected tests — and the agent starts it
    again or polls. In the background, it is told when the run ends. A `gate --fast` is let through
    while the lock has a slot free; when it would wait, it goes to the background too (#91). A session
    `run` started is let through: it has no one to come back to, so it waits in the foreground."""
    given = payload.get("tool_input") or {}
    if given.get("run_in_background") or os.environ.get(RUN_ENV):
        return None
    command = str(given.get("command") or "")
    found = long_check(command)
    busy = "" if found else (lock_busy(project) if long_check(command, busy=True) else "")
    if busy:
        return deny(f"`spry.py {long_check(command, busy=True)}` would wait for the check lock, held by {busy}, and can "
                    "pass the 10-minute limit on a tool call: run it with `run_in_background: true` — you are told "
                    "when it ends, so never poll it; `spry.py runs` shows the line. (`hooks.long_checks: false` turns "
                    "this off.)")
    if not found:
        return None
    return deny(f"`spry.py {found}` can run the tests and pass the 10-minute limit on a tool call: run the same "
                "command with `run_in_background: true` — you are told when it ends, so never poll it; asked how it "
                "is going, `spry.py runs` says. "
                "`gate --fast` needs no background while the check lock has a slot free. "
                "(`hooks.long_checks: false` turns this off.)")


def hook_step_commit(project: Project, payload: dict) -> dict | None:
    """On a slice built in steps, code is committed by `spry.py step --commit`, so each step is one
    commit that passed the fast checks and carries its trailer. A fixup, an amend and a commit of
    documents alone go through."""
    command = (payload.get("tool_input") or {}).get("command") or ""
    if not GIT_COMMIT.search(command) or FOLDS.search(command):
        return None
    branch = current_branch(project)
    if not branch or branch in ("HEAD", main_branch(project)):
        return None
    names = Names(project)  # file names only: this runs on every commit, so it never loads the plan
    named = branch_slices(names, branch)
    if len(named) != 1 or not slice_steps(names.read(named[0][1]) or ""):
        return None
    ident = named[0][0]
    if COMMIT_TAKES_MORE.search(command):  # unsure what it takes: everything changed, untracked included
        tracked = git(project.root, "diff", "--relative", "--name-only", "--no-renames", "HEAD", "--", ".")
        untracked = git(project.root, "ls-files", "-o", "--exclude-standard", "--", ".").stdout
    else:  # it commits what is staged, and only that
        tracked = git(project.root, "diff", "--cached", "--relative", "--name-only", "--no-renames", "--", ".")
        untracked = ""
    if tracked.returncode != 0:
        return None
    paths = sorted(set(filter(None, (tracked.stdout + "\n" + untracked).split("\n"))))
    if documents_only(project, paths):
        return None  # the work order, the close summary — or nothing to commit, which git says itself
    return deny(f"{ident} is built in steps: commit code with `python3 spry/tool/spry.py step {ident} --commit` "
                f"— it runs the fast checks and gives the commit its `Step:` trailer. A review fix or a test for a "
                f"survivor is `git commit --fixup=<its step's commit>` (`step {ident} --ranges` lists them).")


def hook_check_stop(project: Project, payload: dict) -> dict | None:
    """Before the agent stops with documents changed, `check` — once for each state of them."""
    if payload.get("stop_hook_active"):
        return None  # it already went back once this turn: let the person see what is left
    status = git(project.root, "status", "--porcelain", "-z", "--untracked-files=all", "--", "spry", "AGENTS.md")
    if status.returncode != 0:
        return None
    main = main_branch(project)
    fork = git(project.root, "merge-base", f"origin/{main}", "HEAD").stdout.strip() or \
        git(project.root, "merge-base", main, "HEAD").stdout.strip()
    branch = git(project.root, "diff", "--name-only", f"{fork}..HEAD", "--", "spry", "AGENTS.md").stdout if fork else ""
    if not status.stdout.strip() and not branch.strip():
        return None
    top = git(project.root, "rev-parse", "--show-toplevel").stdout.strip() or project.root
    seen = [git(project.root, "rev-parse", "HEAD").stdout.strip(), status.stdout]
    entries = status.stdout.split("\0")
    for i, entry in enumerate(entries):
        if len(entry) < 4 or (i and entries[i - 1][:1] in ("R", "C")):
            continue  # the old name of a rename or copy
        path = os.path.join(top, entry[3:])
        if os.path.isfile(native(path)):
            info = os.stat(native(path))
            seen.append(f"{entry[3:]}:{info.st_size}:{info.st_mtime_ns}")
    mark = hashlib.sha1("\n".join(seen).encode()).hexdigest()
    stamp = os.path.join(project.root, ".spry", "hooks", "check-stop")
    if os.path.isfile(native(stamp)) and read(stamp).strip() == mark:
        return None
    errors = [p for p in check(Project(project.root)) if p.level == "error"]
    os.makedirs(native(os.path.dirname(stamp)), exist_ok=True)
    write(stamp, mark + "\n")  # failing too: the agent goes back once for this state, not at every turn
    if not errors:
        return None
    return {"decision": "block", "reason": f"spry check: {len(errors)} error{'s' if len(errors) != 1 else ''} in the "
                                           f"documents — fix them before you finish, or say why they stay:\n" +
                                           "\n".join(str(p) for p in errors[:15])}


AGENT_HOOK_RUN = {"session": hook_session, "link_fields": hook_link_fields, "cited_criteria": hook_cited_criteria,
                  "check_edit": hook_check_edit, "merge": hook_merge, "check_stop": hook_check_stop,
                  "step_commit": hook_step_commit, "session_end": hook_session_end, "long_checks": hook_long_checks}


def agent_hook(name: str, stdin: str, root: str | None = None) -> tuple:
    """(exit code, JSON to print or None) for one hook call. The project's own copy of the tool runs
    it when that copy is another version or carries local patches, so a hook follows the rules the
    project took."""
    if os.environ.get("SPRY_HOOKS", "").lower() in ("off", "0", "false", "no"):
        return 0, None
    try:
        payload = json.loads(stdin or "{}")
    except ValueError:
        return 0, None
    root = root or find_root(payload.get("cwd") or os.getcwd())
    if not root:
        return 0, None
    try:
        config = json.loads(read(os.path.join(root, "spry", "spry.config.json")))
    except (OSError, ValueError):
        return 0, None
    if not isinstance(config, dict) or not (config.get("hooks") or {}).get(name):
        return 0, None
    own = os.path.join(root, "spry", "tool", "spry.py")
    if os.path.isfile(native(own)) and os.path.realpath(own) != os.path.realpath(__file__):
        version = vendored_version(own)
        if version != version_tuple(VERSION) or vendored_patches(own):
            if version is None or version < HOOKS_SINCE:
                return 0, None
            done = subprocess.run([sys.executable, own, "agent-hook", name], input=stdin.encode("utf-8"),
                                  capture_output=True, cwd=root)
            out = done.stdout.decode("utf-8", "replace").strip()
            return 0, (json.loads(out) if out.startswith("{") else None)
    try:
        return 0, AGENT_HOOK_RUN[name](Project(root, load=False, config=config), payload)
    except (Exception, SystemExit) as e:  # noqa: BLE001 — a hook's own failure lets the call through
        print(f"spry hook {name}: {e}", file=sys.stderr)
        return 0, None


def find_root(start: str):
    here = os.path.abspath(start)
    while True:
        if os.path.isfile(native(os.path.join(here, "spry", "spry.config.json"))):
            return here
        parent = os.path.dirname(here)
        if parent == here:
            return None
        here = parent


# ---------------------------------------------------------------- commands

def args_agent_hook(p):
    p.add_argument("name", choices=AGENT_HOOKS)


def cmd_agent_hook(project, args) -> int:
    # Bytes in, ASCII out: Windows' console code page would garble both.
    code, reply = agent_hook(args.name, sys.stdin.buffer.read().decode("utf-8", "replace"), args.root)
    if reply:
        print(json.dumps(reply))
    return code


command("agent-hook", "for Claude Code's hooks: one hook call, its payload on stdin (hooks/hooks.json)",
        args_agent_hook, cmd_agent_hook, needs="none")
# module: main.py
# The order `spry --help` lists the commands in; each registers itself beside its code (`command`).
COMMAND_ORDER = ["check", "status", "coverage", "backlog", "done", "work", "view", "serve", "runs",
                 "statusline", "hooks", "index", "related", "link", "claim", "release", "next",
                 "new", "qa-id", "issues", "brief", "pr-body", "vendor", "patch", "scrub", "proc", "find", "install",
                 "codeowners", "tests", "draw", "merge-check", "merge-message", "publish", "take",
                 "merge-ready", "merge-finish", "run", "step", "gate", "pace", "memory-check",
                 "changed", "tidy-signals", "tidy-split", "falsify", "agent-hook", "worktree",
                 "review-check"]


def main(argv=None) -> int:
    # a cp1252 console (Windows PowerShell) cannot print ✓ and ✗: speak UTF-8 whatever the console says.
    # Line by line even into a pipe, so a gate run in the background shows each step as it happens.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    parser = argparse.ArgumentParser(prog="spry", description="spry project tool")
    parser.add_argument("--root", help="project root (default: nearest folder holding spry/spry.config.json)")
    parser.add_argument("--version", action="version", version=version_said())
    sub = parser.add_subparsers(dest="command", required=True)
    for name in COMMAND_ORDER:
        c = COMMANDS[name]
        p = sub.add_parser(name, help=c.help)
        if c.args:
            c.args(p)
    args = parser.parse_args(argv)
    c = COMMANDS[args.command]
    needs = c.needs(args) if callable(c.needs) else c.needs
    if needs == "none":
        return c.run(None, args)
    root = args.root or find_root(os.getcwd())
    if not root:
        print("not inside a spry project — no spry/spry.config.json above here; pass --root", file=sys.stderr)
        return 2
    # A "light" command opens only the files it reads or writes (`new` of a slice, task or bug, `claim`,
    # `release` — `Names`; `memory-check` only the items a memory names); the rest load the plan.
    return c.run(Project(root, load=needs == "plan"), args)


if __name__ == "__main__":
    sys.exit(main())
