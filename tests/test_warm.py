"""Tests of falsify's warm runner (CH-165); `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403

FIXTURE = os.path.join(HERE, "snapshots", "falsify-cold.json")
UPDATE = os.environ.get("SPRY_FALSIFY_FIXTURE") == "update"
# Runs the tests it is given by name or not at all: names are ignored, so a named run is the whole file.
NAMED = "import runpy, sys\nargs = sys.argv[1:]\nfiles = args[:args.index('--names')] if '--names' in args else args\n" \
        "for f in files:\n    try:\n        runpy.run_path(f)\n    except AssertionError:\n        print('1 failed')\n        sys.exit(1)\n"


class Tree(unittest.TestCase):
    """A git repository whose slice adds two guards, with two runners: one that runs in parallel and
    has a `named` command, and one with `"parallel": false`."""

    RUNNERS = [{"match": ["tests/test_limit.py"], "cwd": "root", "command": "python3 run.py {files}",
                "named": "python3 named.py {files} --names {names}"},
               {"match": ["tests/**"], "cwd": "root", "command": "python3 run.py {files}", "parallel": False}]

    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(rmtree, self.root)
        story = "spry/plan/M-1-m/E-1-e/F-1-f/S-1-s"
        config = {"main_branch": "main", "tests": {"match": ["tests/test_*.py"]},
                  "falsify": {"runners": self.RUNNERS}}
        self.write({
            "spry/spry.config.json": json.dumps(config),
            "spry/plan/M-1-m/README.md": "---\nid: M-1\ntitle: m\nstate: draft\n---\n# M-1\n",
            "spry/plan/M-1-m/E-1-e/README.md": "---\nid: E-1\ntitle: e\nstate: draft\n---\n# E-1\n",
            "spry/plan/M-1-m/E-1-e/F-1-f/README.md": "---\nid: F-1\ntitle: f\nstate: draft\n---\n# F-1\n",
            f"{story}/README.md": story_text(),
            ".gitignore": ".spry/\n", "run.py": RUNNER, "named.py": NAMED, "src/loans.py": LOANS_BEFORE,
            "tests/test_limit.py": TEST_LIMIT, "tests/test_overdue.py": TEST_OVERDUE,
        })
        self.git("init", "-q", "-b", "main")
        self.commit("base")
        self.git("checkout", "-q", "-b", "sl-1")
        self.write({"src/loans.py": LOANS_AFTER, f"{story}/SL-1-refuse.md": (
            "---\nid: SL-1\ntitle: Refuse\nstate: open\ncovers: [AC-1, AC-2]\n---\n# SL-1\n\n"
            "## Close summary\n\n### Falsify\n\n| Control | Mutation | Expect | Result |\n|---|---|---|---|\n")})
        self.commit("slice")
        self.addCleanup(rmtree, spry.falsify_home(spry.Project(self.root)), True)

    def write(self, files):
        for rel, text in files.items():
            path = os.path.join(self.root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)

    def git(self, *args):
        return subprocess.run(["git", "-C", self.root, "-c", "user.name=t", "-c", "user.email=t@t", *args],
                              capture_output=True, text=True, check=True).stdout

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def configure(self, **falsify):
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path) as handle:
            config = json.load(handle)
        config["falsify"].update(falsify)
        self.write({"spry/spry.config.json": json.dumps(config)})
        self.commit("config")

    def plan(self, entries, name="plan.json"):
        path = os.path.join(self.root, ".spry", name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(entries, handle)
        return path

    def guard(self, find, expect, **extra):
        return dict({"control": find.strip(), "file": "src/loans.py", "find": find,
                     "with": find.replace("if ", "if False and (").replace(":", "):"), "expect": expect}, **extra)

    def source(self):
        with open(os.path.join(self.root, "src", "loans.py")) as handle:
            return handle.read()


class ColdFixture(Tree):
    """A project without `warm` runs exactly as 0.120.0 did: the same commands, in the same folders
    with the same environment, the same output, pace line and files. Recorded from 0.120.0, before
    the warm runner was written (§12.1 of the proposal); `SPRY_FALSIFY_FIXTURE=update` records it again."""

    def scrub(self, text: str) -> str:
        home = spry.falsify_home(spry.Project(self.root))
        for path, token in ((home, "<home>"), (os.path.realpath(home), "<home>"), (self.root, "<root>"),
                            (tempfile.gettempdir(), "<tmp>"), (os.path.realpath(tempfile.gettempdir()), "<tmp>")):
            text = text.replace(path, token)
        text = re.sub(r"<tmp>/spry-[\w-]+?run-\w+", "<run>", text)
        text = re.sub(r"<home>/w\d|<run>/w\d", "<tree>", text)
        text = re.sub(r"\(([0-9a-f]{9})\)", "(<commit>)", text)
        return re.sub(r" · about [^\n]*", " · about …", text)

    def run_cli(self, *args):
        calls, real = [], spry.run_command

        def record(command, cwd, timeout, env=None):
            calls.append({"command": self.scrub(command), "cwd": self.scrub(cwd),
                          "env": {k: self.scrub(v) for k, v in sorted((env or {}).items())}})
            return real(command, cwd, timeout, env)

        out, err = io.StringIO(), io.StringIO()
        with unittest.mock.patch.object(spry, "run_command", record), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            code = spry.main(["--root", self.root, "falsify", "run", *args])
        steps = [{k: v for k, v in row.items() if k not in ("at", "seconds", "cpu")}
                 for row in spry.pace_steps(spry.Project(self.root)) if row.get("command") == "falsify"]
        files = sorted(os.path.relpath(os.path.join(d, f), self.root).replace(os.sep, "/")
                       for d, _, fs in os.walk(os.path.join(self.root, ".spry", "falsify")) for f in fs)
        return {"code": code, "stdout": self.scrub(out.getvalue()).split("\n"), "stderr": self.scrub(err.getvalue()).split("\n"),
                "calls": calls, "pace": steps[-1:] if steps else [], "files": files}

    def scenarios(self) -> dict:
        both = [self.guard("    if count >= 3:", ["S-1/AC-1", "S-1/AC-2"]),
                self.guard("    if overdue:", ["S-1/AC-1", "S-1/AC-2"])]
        named = [dict(both[0], names=["S-1/AC-1 refuses a fourth book"]), both[1]]
        got = {"dry run": self.run_cli(self.plan(both), "--dry-run"),
               "serial": self.run_cli(self.plan(both), "--jobs", "1", "--record", "SL-1"),
               "names, serial": self.run_cli(self.plan(named), "--jobs", "1")}
        self.commit("recorded")
        # a test that noticed the overdue guard, then weakened: `--before strong` finds the test lost
        self.write({"tests/test_overdue.py": TEST_OVERDUE + 'assert lend(0, True) == "overdue"\n'})
        self.commit("strong")
        self.git("tag", "strong")
        self.write({"tests/test_overdue.py": TEST_OVERDUE})
        self.commit("weak")
        for name in ("parallel", "before"):
            args = ["--jobs", "2"] if name == "parallel" else ["--jobs", "1", "--before", "strong"]
            got[name] = self.run_cli(self.plan(named if name == "before" else both), *args)
            # threads finish in any order: the parallel commands as a set, each tree just a tree
            got[name]["calls"].sort(key=lambda c: json.dumps(c, sort_keys=True))
            if name == "parallel":
                got[name]["stdout"] = sorted(got[name]["stdout"])
        return got

    def test_a_project_without_warm_runs_as_0_120_0_did(self):
        got = self.scenarios()
        if UPDATE:
            with open(FIXTURE, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(got, handle, indent=1, sort_keys=True)
                handle.write("\n")
        with open(FIXTURE, encoding="utf-8") as handle:
            want = json.load(handle)
        for name in want:
            self.assertEqual(got[name], want[name], name)
        self.assertEqual(self.source(), LOANS_AFTER)


if __name__ == "__main__":
    unittest.main()
