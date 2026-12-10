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
contains `S-1/AC-1`, or by the story's `checks.md` check log reading `pass` for it — no scenario's
latest run failed; a later `fail` row un-proves it, test or not. Anything above a story is done when every
counted child is.
"""

from __future__ import annotations

import argparse
import collections
import contextlib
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

VERSION = "0.117.0"

DEFAULT_LEVELS = ["milestone", "epic", "feature", "story"]
DEFAULT_IDS = {"milestone": "M", "epic": "E", "feature": "F", "story": "S",
               "slice": "SL", "task": "T", "bug": "B", "decision": "D"}
DEFAULT_TEST_MATCH = ["**/*.test.*", "**/*.spec.*", "**/*_test.*", "**/test_*.py", "**/tests/**"]
# A test file by its name alone. Anything else `tests.match` takes — a conftest, a Go `_test.go`
# helper its package shares unnamed — may feed tests that never mention it.
TEST_FILE_NAME = re.compile(r"^(test_.+\.py|.+_test\.py|.+\.(test|spec)\.[^./]+)$")
SKIP_DIRS = {".git", "node_modules", ".spry", "dist", "build", "__pycache__", ".venv", "venv",
             ".idea", ".turbo", "coverage", ".next", "target"}
CONTAINERS = {"tasks": "task", "bugs": "bug"}
# A change to these alone never needs a test run: the gate skips, and CI skips its test jobs.
DEFAULT_DOCS = ["spry/**", "**/*.md"]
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
# A citation on one of these lines proves nothing: the test is skipped or not written yet.
NOT_RUN = re.compile(r"\b(?:it|test|describe|context)\.(?:skip|todo)\b|\bx(?:it|test|describe)\s*\(|"
                     r"@pytest\.mark\.(?:skip|xfail)\b|@unittest\.skip|\bt\.Skip\(")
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
