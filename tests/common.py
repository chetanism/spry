"""What every test file shares: the tool imported, and the trees and helpers the tests build."""
import contextlib
import io
import datetime
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "plugins", "spry", "tool"))
# git 2.5x runs maintenance in the background after a commit, and it can still be writing in a test's
# repository while the test removes it (`maintenance.lock`). The tests' repositories need none.
os.environ.update({"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "maintenance.auto", "GIT_CONFIG_VALUE_0": "false"})
# This repository's own gate runs these tests: what it tells its commands (the lock is held, a build runs) is not theirs.
for name in ("SPRY_LOCK_HELD", "SPRY_RUN"):
    os.environ.pop(name, None)
import spry  # noqa: E402

EXAMPLE = os.path.join(REPO, "docs", "example")
CONFIG = {"product": "Test", "glossary": "spry/knowledge/glossary.md",
          "tests": {"match": ["**/*.test.ts"]}, "budgets": {"spry/knowledge/**": 40}}

GLOSSARY = """---
title: Glossary
summary: terms
audience: 2
---
# Glossary

| Term | Means | Don't say |
|---|---|---|
| Member | a person who borrows | patron, borrower |
"""

CHECKED = "## Conflict check\n\n- Checked 2026-10-01 against: everything\n- No conflicts found.\n"


def item(ident, state="ready", extra="", body="", check=True):
    head = f"---\nid: {ident}\ntitle: Title of {ident}\nstate: {state}\nowner: A\naudience: 3\n{extra}---\n# {ident}\n\n"
    return head + body + ("\n" + CHECKED if check else "") + "\n## Children\n\n<!-- spry:children -->\n<!-- /spry:children -->\n"


def story(ident, acs=("AC-1",), state="ready", check=True):
    rows = "".join(f"| {a} | x | y | z |\n" for a in acs)
    body = f"## Acceptance criteria\n\n| AC | Given | When | Then |\n|---|---|---|---|\n{rows}\n"
    return item(ident, state, body=body, check=check) + "\n## Proof\n\n<!-- spry:proof -->\n<!-- /spry:proof -->\n"


def slice_(ident, state="closed", covers="[AC-1]", plan="", check=True, closed="2026-10-01"):
    date = f"closed: {closed}\n" if state == "closed" and closed else ""
    head = f"---\nid: {ident}\ntitle: Slice {ident}\nstate: {state}\nowner: A\naudience: 8\ncovers: {covers}\npr: 1\n{date}---\n# {ident}\n\n"
    body = "## Work order\n\n### Plan\n\n" + plan + "\n"
    return head + body + ("### Conflict check\n\n- Checked 2026-10-01 against: S-1\n" if check else "")


M, E, F, S = "spry/plan/M-1-m", "spry/plan/M-1-m/E-1-e", "spry/plan/M-1-m/E-1-e/F-1-f", "spry/plan/M-1-m/E-1-e/F-1-f/S-1-s"


def base():
    return {
        "spry/spry.config.json": json.dumps(CONFIG),
        "spry/knowledge/glossary.md": GLOSSARY,
        "spry/plan/README.md": "---\ntitle: Roadmap\naudience: 2\n---\n# Roadmap\n\n<!-- spry:children -->\n<!-- /spry:children -->\n",
        f"{M}/README.md": item("M-1"),
        f"{E}/README.md": item("E-1"),
        f"{F}/README.md": item("F-1"),
        f"{S}/README.md": story("S-1"),
        f"{S}/SL-1-a.md": slice_("SL-1"),
        "src/a.test.ts": 'test("S-1/AC-1 does the thing", () => {})\n',
    }

# An empty backlog page, its block ready for `index` to fill.
BACKLOG_PAGE = "---\ntitle: Backlog\naudience: 4\n---\n# Backlog\n\n<!-- spry:backlog -->\n<!-- /spry:backlog -->\n"



def rmtree(path, ignore_errors=False):
    """shutil.rmtree, read-only files too: git's objects are read-only, and Windows refuses to remove them.
    It also refuses a file or folder that a process just ended still holds, for a moment: that is tried again."""
    def unlock(func, failed, _info):
        for left in range(20, -1, -1):
            try:
                os.chmod(failed, stat.S_IWRITE)
                func(failed)
                return
            except OSError as e:
                if getattr(e, "winerror", None) == 32 and left:
                    time.sleep(0.25)
                elif ignore_errors:
                    return
                else:
                    raise
    shutil.rmtree(path, onerror=unlock)


class Tree:
    def __init__(self, files):
        self.root = tempfile.mkdtemp()
        for rel, text in files.items():
            if text is None:
                continue
            path = os.path.join(self.root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)

    def project(self):
        return spry.Project(self.root)

    def problems(self):
        return [str(p) for p in spry.check(self.project()) if p.level == "error"]

    def close(self):
        rmtree(self.root)


class Base(unittest.TestCase):
    def tree(self, **changes):
        files = base()
        for key, value in changes.items():
            files[key.replace("__", "/")] = value
        t = Tree(files)
        self.addCleanup(t.close)
        return t

    def tree_files(self, files):
        t = Tree(files)
        self.addCleanup(t.close)
        return t

    def assertProblem(self, problems, fragment):
        self.assertTrue(any(fragment in p for p in problems), f"no problem containing {fragment!r} in {problems}")


def git_repo(root):
    def run(*args):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    run("init", "-q", "-b", "main")
    run("config", "user.email", "t@t")
    run("config", "user.name", "t")
    run("add", "-A")
    run("commit", "-qm", "init")
    return run


TEAM = {**CONFIG, "team": {"members": [{"name": "Asha", "github": "asha-k"}, {"name": "Ravi", "github": "ravi-dev"}]}}


def owned(text, owner):
    return text.replace("owner: A\n", f"owner: {owner}\n" if owner else "")


def memory(name, kind, body, description="a fact"):
    return f"---\nname: {name}\ndescription: {description}\nmetadata:\n  type: {kind}\n---\n\n{body}\n"


LOANS_BEFORE = 'def lend(count, overdue):\n    return "ok"\n'
LOANS_AFTER = ('def lend(count, overdue):\n    if count >= 3:\n        return "limit"\n'
               '    if overdue:\n        return "overdue"\n    return "ok"\n')
# Reports a failed assertion as pytest does; anything else breaks the run, as a missing database would.
RUNNER = ("import runpy, sys\nfor f in sys.argv[1:]:\n    try:\n        runpy.run_path(f)\n"
          "    except AssertionError:\n        print('1 failed')\n        sys.exit(1)\n")
TEST_LIMIT = ('"""S-1/AC-1 refuses a fourth book"""\nimport sys; sys.path.insert(0, "src")\nfrom loans import lend\n'
              'assert lend(3, False) == "limit"\nassert lend(2, False) == "ok"\n')
TEST_OVERDUE = ('"""S-1/AC-2 refuses an overdue member, but never checks it"""\nimport sys; sys.path.insert(0, "src")\n'
                'from loans import lend\nassert lend(0, False) == "ok"\n')


def story_text():
    return ("---\nid: S-1\ntitle: Lend\nstate: draft\n---\n# S-1\n\n## Acceptance criteria\n\n"
            "| AC | Given | When | Then |\n|---|---|---|---|\n| AC-1 | a | b | c |\n| AC-2 | a | b | c |\n")


T0 = 1_790_000_000  # a fixed moment, so the logs below read the same on every run


def at(seconds):
    return datetime.datetime.fromtimestamp(T0 + seconds, datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def said(t, text, branch="sl-1-a", origin="human"):
    return {"type": "user", "timestamp": at(t), "gitBranch": branch, "origin": {"kind": origin} if origin else None,
            "message": {"role": "user", "content": text}}


def tool(t, ident, name="Bash", branch="sl-1-a", **given):
    return {"type": "assistant", "timestamp": at(t), "gitBranch": branch, "message": {
        "stop_reason": "tool_use", "content": [{"type": "tool_use", "id": ident, "name": name, "input": given}]}}


def result(t, ident, out="", branch="sl-1-a"):
    return {"type": "user", "timestamp": at(t), "gitBranch": branch,
            "message": {"content": [{"type": "tool_result", "tool_use_id": ident, "content": out}]}}


def reply(t, branch="sl-1-a"):
    return {"type": "assistant", "timestamp": at(t), "gitBranch": branch,
            "message": {"stop_reason": "end_turn", "content": [{"type": "text", "text": "done"}]}}


def used(record, request, **usage):
    """`record`, an assistant record, as part of the request `request` that used these tokens."""
    record["requestId"] = request
    record["message"]["usage"] = usage
    return record


GATE_OUT = "✓ spry check · 1.0s\n✗ lint · 20.0s\n"


STEPS = ("### Steps\n\n#### Step 1 · Refuse a fifth book\n\nCovers: AC-1\n\n- `src/lend.ts` — the limit\n\n"
         "#### Step 2 · Show the limit\n\nCovers: AC-2\n\n- `src/page.ts` — the count\n\n")


SETUP_SEEN = ("python3 -c \"import os; e = os.environ; open('.setup-seen', 'w').write("
              "e['SPRY_WORKTREE'] + ' ' + e['SPRY_WORKTREE_NAME'] + ' ' + e.get('SPRY_FALSIFY_SLOT', '-'))\"")


class Conducted(unittest.TestCase):
    """A clone with a remote, where `next` runs with GitHub and the gate stood in for."""

    def files(self):
        files = base()
        files["spry/spry.config.json"] = json.dumps({**CONFIG, "main_branch": "main"})
        files[".gitignore"] = ".spry/\n"
        files[f"{S}/SL-2-b.md"] = slice_("SL-2", state="planned").replace("pr: 1\n", "").replace("owner: A\n", "")
        files[f"{S}/SL-3-c.md"] = slice_("SL-3", state="planned").replace("pr: 1\n", "").replace("owner: A\n", "")
        return files

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(rmtree, self.tmp, True)
        self.remote = os.path.join(self.tmp, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", self.remote], check=True)
        files = self.files()
        seed = Tree(files).root
        self.addCleanup(rmtree, seed, True)
        git_repo(seed)("push", "-q", self.remote, "main")
        self.root = os.path.join(self.tmp, "clone")
        subprocess.run(["git", "clone", "-q", self.remote, self.root], check=True)
        for key, value in (("user.email", "t@t"), ("user.name", "Tess")):
            self.git("config", key, value)
        self.doc = os.path.join(self.root, S, "SL-2-b.md")
        self.calls = []
        self.green, self.blocks, self.red = False, [], 0

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()

    def gh(self, _project, *args, input=None):
        self.calls.append(args)
        out = "https://github.com/o/r/pull/12\n" if args[:2] == ("pr", "create") else ""
        return subprocess.CompletedProcess(args, 0, out, "")

    def next(self, *args):
        out = io.StringIO()
        with unittest.mock.patch.object(spry, "gh_run", self.gh), \
                unittest.mock.patch.object(spry, "gate", lambda *a, **k: self.red), \
                unittest.mock.patch.object(spry, "gate_green_on", lambda *a, **k: self.green), \
                unittest.mock.patch.object(spry, "merge_check", lambda *a, **k: [("block", b) for b in self.blocks]), \
                contextlib.redirect_stdout(out):
            code = spry.main(["--root", self.root, "next", *args])
        return code, out.getvalue()

    def edit(self, old, new):
        with open(self.doc, encoding="utf-8") as handle:
            text = handle.read()
        assert old in text, old
        with open(self.doc, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new, 1))

    def steps_logged(self):
        path = os.path.join(self.root, ".spry", "pace", "steps.jsonl")
        if not os.path.isfile(path):
            return []
        with open(path, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if '"next"' in line]
