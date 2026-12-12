"""Tests of falsify's warm runner (CH-165); `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403

FIXTURE = os.path.join(HERE, "snapshots", "falsify-cold.json")
UPDATE = os.environ.get("SPRY_FALSIFY_FIXTURE") == "update"
# Runs the tests it is given by name or not at all: names are ignored, so a named run is the whole file.
NAMED = "import runpy, sys\nargs = sys.argv[1:]\nfiles = args[:args.index('--names')] if '--names' in args else args\n" \
        "for f in files:\n    try:\n        runpy.run_path(f)\n    except AssertionError:\n        print('1 failed')\n        sys.exit(1)\n"

# A warm runner speaking spry's protocol, for the tests: it keeps each source module it loaded, as vitest
# does, until spry says the file changed. Each test file is one test, named by its docstring; a failed
# assert fails it, any other error breaks the file. FAKE (an environment variable) bends it:
# refuse · deaf (ignores invalidation) · blind (matches no file) · die:<n> (exits on its nth run) ·
# hang:<n> · detach · liar (every run after the self-check passes) · fresh:<file> · log:<file> ·
# lazy (a test file whose tests are filtered out loads nothing).
FAKE = r"""
import json, os, re, sys, time, types
modes = set(os.environ.get("FAKE", "").split(","))
log = next((m[4:] for m in modes if m.startswith("log:")), None)
fresh = [os.path.realpath(m[6:]) for m in modes if m.startswith("fresh:")]
unran = {os.path.realpath(m[6:].rsplit(":", 1)[0]): [int(n) for n in m.rsplit(":", 1)[1].split("+")]
         for m in modes if m.startswith("unran:")}
asked = {}
cache, runs = {}, [0]

def say(reply):
    sys.stdout.write("noise without a newline")
    sys.stdout.write("\n@@spry@@ " + json.dumps(reply) + "\n")
    sys.stdout.flush()

def load(name):
    path = os.path.realpath(os.path.join("src", name + ".py"))
    if path not in cache:
        with open(path) as handle:
            cache[path] = handle.read()
    module = types.ModuleType(name)
    exec(compile(cache[path], path, "exec"), module.__dict__)
    return module

def run(req):
    runs[0] += 1
    if log:
        with open(log, "a") as handle:
            handle.write(json.dumps({"slot": os.environ.get("SPRY_FALSIFY_SLOT"), "pid": os.getpid(), "files": req["files"],
                                     "pattern": req["pattern"]}) + "\n")
    if "die:%d" % runs[0] in modes:
        sys.exit(3)
    if "hang:%d" % runs[0] in modes:
        time.sleep(60)
    matched = {}
    for f in req["invalidate"]:
        matched[f] = 0 if "blind" in modes else int(f in cache)
        if "deaf" not in modes:
            cache.pop(f, None)
    out = dict(failed=0, passed=0, skipped=0, reported=0, module_errors=0, suite_failures=0, unhandled=0,
               first_failure=None, first_error=None, matched=matched, ms=1)
    for f in req["files"]:
        out["reported"] += 1
        with open(f) as handle:
            source = handle.read()
        q = chr(34) * 3
        name = (re.match(r"\s*" + q + "(.*?)" + q, source, re.S) or [None, os.path.basename(f)])[1]
        if req["pattern"] and not re.search(req["pattern"], name):
            if "lazy" not in modes:  # vitest loads a test file to find its tests' names: its imports load too
                try:
                    load("loans")
                except BaseException as e:
                    out["module_errors"] += 1
                    out["first_error"] = out["first_error"] or repr(e)
                    continue
            out["skipped"] += 1
            continue
        if "liar" in modes and runs[0] > 4:
            out["passed"] += 1
            continue
        saved = dict(sys.modules)
        try:
            sys.modules["loans"] = load("loans")
            exec(compile(source, f, "exec"), {"__name__": "t"})
            out["passed"] += 1
        except AssertionError:
            out["failed"] += 1
            out["first_failure"] = out["first_failure"] or name
        except BaseException as e:
            out["module_errors"] += 1
            out["first_error"] = out["first_error"] or repr(e)
        finally:
            sys.modules.clear()
            sys.modules.update(saved)
    out["ran"] = out["failed"] + out["passed"]
    return out

def cover(req):
    import ast
    hits = {}

    def tracer(frame, event, arg):
        if event in ("call", "line"):
            hits.setdefault(os.path.realpath(frame.f_code.co_filename), set()).add(frame.f_lineno)
        return tracer
    sys.settrace(tracer)
    try:
        out = run({"files": [req["file"]], "invalidate": [], "pattern": None})
    finally:
        sys.settrace(None)
    lcov = os.path.join(req["dir"], "lcov.info")
    os.makedirs(req["dir"], exist_ok=True)
    with open(lcov, "w") as handle:
        for f in asked["include"]:
            tree = ast.parse(open(f).read())
            handle.write("SF:%s\n" % f)
            for n in ast.walk(tree):
                if isinstance(n, ast.FunctionDef):
                    handle.write("FN:%d,%s\n" % (n.lineno, n.name))
            for line in sorted({n.lineno for n in ast.walk(tree) if isinstance(n, ast.stmt)}):
                handle.write("DA:%d,%d\n" % (line, int(line in hits.get(os.path.realpath(f), ()))))
            handle.write("end_of_record\n")
    return dict(out, lcov=lcov)

if "detach" in modes:  # a helper outside the process group that keeps stdout open, as a server can
    import subprocess
    subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
for line in sys.stdin:
    req = json.loads(line)
    if req["op"] == "start":
        asked.update(req)
        say({"refused": "told to"} if "refuse" in modes else
            {"hello": 1, "runner": "fake 1", "ops": ["run", "fresh"] + (["cover", "nocover"] if req.get("include") else []),
             "instruments": [".py"], "breaker": None,
             "fresh_by_run": bool(req.get("fresh_by_run"))})
    elif req["op"] == "run":
        say(run(req))
    elif req["op"] == "cover":
        say(cover(req))
    elif req["op"] == "nocover":
        say({"ok": True})
    elif req["op"] == "fresh":
        say({"fresh": fresh, "unran": unran} if asked.get("fresh_by_run") else {"fresh": fresh})
    elif req["op"] == "quit":
        say({"bye": True})
        break
"""


class Tree(unittest.TestCase):
    """A git repository whose slice adds two guards, with two runners: one that runs in parallel and
    has a `named` command, and one with `"parallel": false`."""

    RUNNERS = [{"match": ["tests/test_limit.py"], "cwd": "root", "command": "python3 run.py {files}",
                "named": "python3 named.py {files} --names {names}"},
               {"match": ["tests/**"], "cwd": "root", "command": "python3 run.py {files}", "parallel": False}]
    EXTRA: dict = {}

    def setUp(self):
        for flag, value in ((spry.WARM_OFF, False), (spry.WARM_COMPARE, None)):
            flag[0] = value
        spry.WARM_MODES.clear()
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
            "tests/test_limit.py": TEST_LIMIT, "tests/test_overdue.py": TEST_OVERDUE, **self.EXTRA,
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
        with open(path, encoding="utf-8") as handle:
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
        with open(os.path.join(self.root, "src", "loans.py"), encoding="utf-8") as handle:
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

    @unittest.skipIf(spry.WINDOWS, "recorded on POSIX: its commands and paths are POSIX's")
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


WARM = {"match": ["tests/**"], "cwd": "root", "command": "python3 run.py {files}", "warm": "python3 fake.py"}


class WarmRuns(Tree):
    """The warm runner, driven through the fake driver: every way it can fail sends that runner cold,
    never to a different result."""

    RUNNERS = [WARM]
    EXTRA = {"fake.py": FAKE, "tests/test_hook.py": '"""S-1/AC-1 also"""\nimport sys; sys.path.insert(0, "src")\n'
                                                  'from loans import lend\nassert lend(5, False) == "limit"\n'}

    # what starts a driver: warm runners are not tried on Windows yet, so there every runner runs cold
    NEEDS_DRIVER = {
        "test_stopping_a_driver_never_waits_on_a_helper_holding_its_output",
        "test_a_driver_restarts_after_its_quota_of_controls_and_after_an_unreliable_result",
        "test_a_driver_that_dies_makes_that_control_unreliable_and_twice_sends_it_cold",
        "test_a_driver_that_hangs_times_out",
        "test_a_group_red_warm_and_cold_makes_its_controls_unreliable",
        "test_a_group_whose_controls_would_not_pay_for_its_setup_runs_cold",
        "test_a_group_whose_tests_start_a_process_gets_no_map",
        "test_a_named_run_in_which_no_test_ran_is_a_miss_and_the_whole_files_run",
        "test_a_refusal_or_a_failed_self_check_runs_cold_with_the_same_results",
        "test_a_runner_with_its_own_failed_pattern_stays_cold",
        "test_a_warm_group_runs_its_cold_baseline_only_when_it_goes_cold",
        "test_an_interrupt_restores_every_file_and_stops_every_driver",
        "test_compare_keeps_the_cold_result_and_logs_each_difference",
        "test_fresh_by_run_keeps_a_control_warm_where_the_drivers_own_process_never_ran_its_line",
        "test_map_runs_only_the_files_that_ran_the_line_and_leaves_out_what_none_ran",
        "test_parallel_runs_a_parallel_false_runner_in_the_first_slot_only",
        "test_the_cli_logs_cpu_and_mode_and_dry_run_says_warm",
        "test_the_estimate_takes_the_median_of_the_plans_own_mode",
        "test_the_self_check_only_loads_the_test_file_unless_the_file_loads_inside_a_test",
        "test_warm_check_says_warm_or_cold_and_leaves_the_tree_as_it_was",
        "test_warm_gives_the_cold_results_and_runs_no_command_per_control",
    }

    def setUp(self):
        if spry.WINDOWS and self._testMethodName in self.NEEDS_DRIVER:
            self.skipTest("warm runners are not tried on Windows yet: every runner runs cold there")
        super().setUp()
        margin = unittest.mock.patch.object(spry, "WARM_MARGIN", 0)  # these plans are small: warm pays here
        margin.start()
        self.addCleanup(margin.stop)

    def both(self):
        return [self.guard("    if count >= 3:", ["S-1/AC-1", "S-1/AC-2"]),
                self.guard("    if overdue:", ["S-1/AC-1", "S-1/AC-2"])]

    def run_plan(self, entries, fake="", **kw):
        said, calls, real = [], [], spry.run_command

        def record(command, cwd, timeout, env=None):
            calls.append(command)
            return real(command, cwd, timeout, env)

        log = os.path.join(self.root, ".spry", "fake.log")
        with unittest.mock.patch.dict(os.environ, {"FAKE": f"{fake},log:{log}"}), \
                unittest.mock.patch.object(spry, "run_command", record):
            results = spry.falsify_run(spry.Project(self.root), self.plan(entries), say=said.append, **kw)
        try:
            with open(log, encoding="utf-8") as handle:
                runs = [json.loads(line) for line in handle]
        except OSError:
            runs = []
        os.makedirs(os.path.dirname(log), exist_ok=True)
        open(log, "w", encoding="utf-8").close()
        return [(r, n) for _e, r, n in results], said, calls, runs

    def test_warm_gives_the_cold_results_and_runs_no_command_per_control(self):
        got, said, calls, runs = self.run_plan(self.both())
        self.assertEqual([r for r, _ in got], ["caught", "survived"])
        self.assertIn("warm · runner 1 · . · fake 1 · ready in", "\n".join(said))
        self.assertEqual(calls, [], "no command ran: the warm baseline stood for the cold one")
        self.assertEqual(self.source(), LOANS_AFTER)
        self.assertEqual(spry.WARM_MODES, {"1": "warm"})
        cited = [r for r in runs if r["pattern"] and r["pattern"] != spry.WARM_NO_TEST]
        self.assertTrue(cited and all("(?![0-9])" in r["pattern"] for r in cited), "the tests citing the criteria ran first")

    def test_a_refusal_or_a_failed_self_check_runs_cold_with_the_same_results(self):
        for fake, why in (("refuse", "the driver refused: told to"), ("deaf", "still passed with src/loans.py broken"),
                          ("blind", "no test it ran loaded the file it was checked on")):
            got, said, calls, _runs = self.run_plan(self.both(), fake)
            self.assertEqual([r for r, _ in got], ["caught", "survived"], fake)
            self.assertTrue(any("cold for the rest of the run" in l and why in l for l in said), (fake, said))
            self.assertGreater(len(calls), 1, "the controls ran as today")
            self.assertEqual(self.source(), LOANS_AFTER, fake)

    def test_a_driver_that_dies_makes_that_control_unreliable_and_twice_sends_it_cold(self):
        # each driver exits on its 5th run: the first in control 1, the second in control 3
        got, said, calls, _ = self.run_plan(self.both() + [self.guard("    if overdue:", ["S-1/AC-2"])], "die:5")
        self.assertEqual(got[0], ("unreliable", "failed, but no test did: the warm runner died: it exited 3"))
        self.assertEqual(got[1][0], "survived", "a new driver ran the next control")
        self.assertEqual(got[2][0], "unreliable")
        self.assertTrue(any("cold for the rest of the run — its driver died twice" in l for l in said), said)
        self.assertEqual(self.source(), LOANS_AFTER)

    def test_a_warm_group_runs_its_cold_baseline_only_when_it_goes_cold(self):
        base = "python3 run.py tests/test_hook.py tests/test_limit.py tests/test_overdue.py"
        _got, _said, calls, _ = self.run_plan(self.both(), "refuse")
        self.assertEqual(calls, [base] * 3, "refused at the start: the cold baseline, then each control, cold")
        # each driver exits on its 5th run: the first in control 1, the second in control 3 — cold for control 4
        plan = self.both() + [self.guard("    if overdue:", ["S-1/AC-2"]), self.both()[0]]
        got, said, calls, _ = self.run_plan(plan, "die:5")
        self.assertEqual([r for r, _ in got], ["unreliable", "survived", "unreliable", "caught"])
        self.assertEqual(calls, [base] * 2, "the cold baseline when the runner went cold, then control 4")
        at = said.index("warm · runner 1 · . · cold baseline green · 3 test files")
        self.assertTrue(at < len(said) - 1 and "unreliable: if count >= 3:" in said[:at], said)

    def test_the_self_check_picks_the_cheapest_test_that_names_the_source(self):
        project = spry.Project(self.root)
        warm = spry.Warm(project, spry.runners(project), {0: "python3 fake.py"}, self.root, None, 30, spry.Writer(),
                         lambda *_: None)
        key = (0, self.root)
        warm.hello[key] = {"instruments": [".py"]}
        plan = spry.load_plan(project, self.plan(self.both()))
        tests = [t for _s, t in warm.pairs(key, plan)]
        self.assertGreater(len(tests), 1, tests)
        slow = {**{t: 9 for t in tests[:-1]}, tests[-1]: 1}
        with unittest.mock.patch.object(spry, "usual_file_seconds", lambda _p: slow):
            again = [t for _s, t in warm.pairs(key, plan)]
        self.assertEqual(again[0], tests[-1], "the quickest test comes first")
        self.assertEqual(sorted(again), sorted(tests))
        with unittest.mock.patch.object(spry, "usual_file_seconds", lambda _p: {tests[0]: 30}):
            again = [t for _s, t in warm.pairs(key, plan)]
        self.assertEqual(again[0], tests[0], "a timed test before untimed ones, which may be slower")

    def test_a_cold_run_with_no_cold_baseline_is_broken_never_caught(self):
        project = spry.Project(self.root)
        warm = spry.Warm(project, [WARM], {0: "python3 fake.py"}, self.root, None, 30, spry.Writer(), lambda *_: None)
        key = (0, self.root)
        warm.unbased = {key}  # its driver died partway through a control: the cold baseline waits for the next
        self.assertEqual(spry.run_group(project, [WARM], key, ["tests/test_limit.py"], 30, self.root, None, warm),
                         ("broken", "the warm runner stopped and its cold baseline has not run yet"))

    def test_a_group_red_warm_and_cold_makes_its_controls_unreliable(self):
        self.write({"tests/test_red.py": '"""S-1/AC-1 red"""\nassert False\n'})
        self.commit("a red test")
        got, said, calls, _ = self.run_plan(self.both())
        self.assertEqual([r for r, _ in got], ["unreliable", "unreliable"])
        self.assertTrue(any("its warm baseline was fail:" in l and "where the cold" not in l for l in said), said)
        self.assertEqual(len(calls), 1, "only the cold baseline ran, red, and no control after it")

    def test_a_slot_that_serves_no_parallel_false_group_still_runs_its_cold_baseline_before_running_it(self):
        # the first slot is left out; the next becomes first and is handed the serial-only controls
        project = spry.Project(self.root)
        table = [dict(WARM, parallel=False)]
        said = []
        warm = spry.Warm(project, table, {0: "python3 fake.py"}, self.root, None, 30, spry.Writer(), said.append)
        self.addCleanup(warm.close)
        key = (0, self.root)
        files = ["tests/test_hook.py", "tests/test_limit.py", "tests/test_overdue.py"]
        plan = spry.load_plan(project, self.plan(self.both()))
        red = {}
        warm.setup({key: files}, red, plan, unbased={key}, serve={})
        self.assertEqual(said, [], "nothing set up here: the group is the first slot's")
        warm.prepare(plan[0], red)
        self.assertIn("warm · runner 1 · . · cold baseline green · 3 test files", said)
        self.assertEqual(spry.run_group(project, table, key, files, 30, self.root, None, warm)[0], "pass",
                         "a cold run, read against a cold baseline that ran")

    def test_a_slot_red_where_another_slot_is_green_is_left_out_after_warm_setup(self):
        table = [WARM, dict(WARM, parallel=False)]
        a, b, together = (0, "a"), (0, "b"), (1, "x")
        reds = {"t1": {together: "baseline failed"}, "t2": {a: "baseline failed"}}
        said = []
        envs = {"t1": {"SPRY_FALSIFY_SLOT": "1"}, "t2": {"SPRY_FALSIFY_SLOT": "2"}}
        self.assertEqual(spry.warm_live(["t1", "t2"], reds, {}, envs, table, said.append), ["t1"],
                         "a `parallel: false` group red in the first slot decides nothing")
        self.assertEqual(said, ["slot 2 left out — baseline failed — its controls run in the other slots"])
        reds = {"t1": {a: "x", b: "y"}, "t2": {a: "x", b: "y"}}
        self.assertEqual(spry.warm_live(["t1", "t2"], reds, {}, envs, table, said.append), ["t1", "t2"],
                         "red in every slot: the tests' own failure, no slot left out")

    def test_the_self_check_only_loads_the_test_file_unless_the_file_loads_inside_a_test(self):
        _got, _said, _calls, runs = self.run_plan(self.both())
        check = [r for r in runs if r["pattern"] == spry.WARM_NO_TEST]
        self.assertEqual(len(check), 2, "broken, then restored: both only load the test file")
        got, said, _calls, runs = self.run_plan(self.both(), "lazy")
        self.assertEqual([r for r, _ in got], ["caught", "survived"])
        self.assertIn("warm · runner 1 · . · fake 1 · ready in", "\n".join(said), "proven by running the tests instead")
        self.assertEqual(sum(r["pattern"] == spry.WARM_NO_TEST for r in runs), 1, "loading showed nothing: the tests ran")

    def test_a_group_whose_controls_would_not_pay_for_its_setup_runs_cold(self):
        with unittest.mock.patch.object(spry, "WARM_MARGIN", 2.0):
            got, said, calls, runs = self.run_plan(self.both())
            self.assertEqual([r for r, _ in got], ["caught", "survived"])
            self.assertIn("warm · runner 1 · . · cold for the rest of the run — it would not pay: 2 controls save about "
                          "4s of start-up, its setup costs about 4s", said)
            self.assertEqual(runs, [], "no driver started")
            self.assertEqual(len(calls), 3, "the cold baseline, then each control")
            got, said, calls, _ = self.run_plan(self.both() * 2)
            self.assertEqual(calls, [], "4 controls pay for it")
            spry.WARM_COMPARE[0] = []
            _got, said, _calls, runs = self.run_plan(self.both())
            self.assertTrue(runs, "--compare proves the runner, paying or not")

    def test_a_driver_that_hangs_times_out(self):
        self.configure(timeout=3)
        got, said, _calls, _ = self.run_plan(self.both(), "hang:5")
        self.assertEqual(got[0], ("unreliable", "timed out"))
        self.assertEqual(got[1][0], "survived")
        self.assertEqual(self.source(), LOANS_AFTER)

    def test_criteria_first_is_skipped_when_the_citing_tests_are_red_unmutated(self):
        warm = spry.Warm(spry.Project(self.root), spry.runners(spry.Project(self.root)), {0: "python3 fake.py"},
                         self.root, None, 30, spry.Writer(), lambda *_: None)
        key = (0, self.root)
        self.addCleanup(warm.close)
        plan = spry.load_plan(spry.Project(self.root), self.plan(self.both()))
        warm.setup({key: ["tests/test_hook.py", "tests/test_limit.py", "tests/test_overdue.py"]}, {}, plan)
        self.assertIn(key, warm.proven)
        warm.prepare(plan[0], {})
        self.assertTrue(warm.cites_green(key, plan[0]["_tests"], plan[0]["expect"]))
        self.write({"tests/test_limit.py": TEST_LIMIT + "assert False\n"})
        warm.wrote(os.path.join(self.root, "tests/test_limit.py"))
        warm.cites.clear()
        warm.prepare(plan[0], {})
        self.assertFalse(warm.cites_green(key, plan[0]["_tests"], plan[0]["expect"]),
                         "a citing test red on unmutated code would read caught for every control")

    def test_a_named_run_in_which_no_test_ran_is_a_miss_and_the_whole_files_run(self):
        self.configure(runners=[dict(WARM, named="python3 named.py {files} --names {names}")])
        entry = dict(self.both()[0], names=["no test is called this"])
        got, _said, calls, runs = self.run_plan([entry])
        self.assertEqual(got[0][0], "caught", "the whole files ran after the miss")
        self.assertTrue(any(r["pattern"] == "no test is called this" for r in runs), "the names ran warm")
        self.assertEqual(calls, [], "no command ran")

    def test_names_run_warm_only_where_the_runner_names_tests(self):
        # a named test that leans on the one before it fails alone: running names where cold never did would
        # read caught for every control naming it
        got, _said, _calls, runs = self.run_plan([dict(self.both()[1], names=["S-1/AC-2 refuses an overdue member"])])
        self.assertEqual(got[0][0], "survived")
        self.assertFalse(any(r["pattern"] and "overdue member" in r["pattern"] for r in runs), runs)

    def test_a_driver_restarts_after_its_quota_of_controls_and_after_an_unreliable_result(self):
        broken = dict(self.both()[0], **{"with": "    if count >= 3"})
        with unittest.mock.patch.object(spry, "WARM_EVERY", 2):
            got, _said, _calls, runs = self.run_plan(self.both() + [broken, self.both()[1]])
        self.assertEqual([r for r, _ in got], ["caught", "survived", "unreliable", "survived"])
        pids = [r["pid"] for r in runs]
        self.assertEqual(len(set(pids)), 3, "one restart after two controls, one after the unreliable control")

    def test_an_interrupt_restores_every_file_and_stops_every_driver(self):
        made, real_init = [], spry.Driver.__init__

        def init(driver, *a, **kw):
            real_init(driver, *a, **kw)
            made.append(driver)

        def stopped(*_a, **_kw):
            raise KeyboardInterrupt

        for where in ("run", "close"):
            made.clear()
            with unittest.mock.patch.object(spry.Driver, "__init__", init), \
                    unittest.mock.patch.object(spry.Warm if where == "run" else spry.Driver, where, stopped):
                with self.assertRaises(spry.Interrupted) as caught:
                    self.run_plan(self.both())
            self.assertEqual(self.source(), LOANS_AFTER, where)
            self.assertTrue(made and all(d.proc.poll() is not None for d in made), where)
            if where == "close":
                self.assertEqual([r for _e, r, _n in caught.exception.results], ["caught", "survived"],
                                 "every control had finished: its rows are kept")

    def test_stopping_a_driver_never_waits_on_a_helper_holding_its_output(self):
        with unittest.mock.patch.dict(os.environ, {"FAKE": "detach"}):
            driver = spry.Driver("python3 fake.py", self.root, None)
            driver.ask({"op": "start", "protocol": 1}, 10)
            began = time.time()
            driver.close()
        self.assertLess(time.time() - began, 8)

    def test_the_estimate_takes_the_median_of_the_plans_own_mode(self):
        project = spry.Project(self.root)
        for seconds, mode in ((40, None), (60, None), (4, {"1": "warm"}), (100, {"1": "compare"})):
            spry.pace_log(project, "falsify", seconds, controls=2, **({"mode": mode} if mode else {}))
        self.assertEqual(spry.falsify_per_control(project, False, False), 30)
        self.assertEqual(spry.falsify_per_control(project, False, True), 2, "a compare run counts for neither")
        plan = spry.load_plan(project, self.plan(self.both()))
        self.assertTrue(spry.plan_warm(project, plan))
        spry.WARM_OFF[0] = True
        self.assertFalse(spry.plan_warm(project, plan))

    def test_a_control_on_a_file_only_a_fresh_driver_sees_runs_cold(self):
        got, _said, calls, _ = self.run_plan(self.both()[:1], "fresh:" + os.path.join(self.root, "src", "loans.py"))
        self.assertEqual(got[0][0], "caught")
        self.assertGreater(len(calls), 1, "the control ran its command, cold")

    def test_fresh_by_run_keeps_a_control_warm_where_the_drivers_own_process_never_ran_its_line(self):
        loans = os.path.join(self.root, "src", "loans.py")
        line = next(i for i, l in enumerate(LOANS_AFTER.split("\n"), 1) if l == "    if count >= 3:")
        for trials, unran, warm in (([], [line], False), (["fresh-by-run"], [line], True),
                                    (["fresh-by-run"], [line + 1], False)):
            if spry.Project(self.root).config["falsify"].get("experimental") != trials:
                self.configure(experimental=trials)
            fake = f"fresh:{loans},unran:{loans}:{'+'.join(map(str, unran))}"
            got, _said, calls, _ = self.run_plan(self.both()[:1], fake)
            self.assertEqual(got[0][0], "caught", (trials, unran))
            self.assertEqual(calls == [], warm, (trials, unran, calls))

    def test_map_runs_only_the_files_that_ran_the_line_and_leaves_out_what_none_ran(self):
        self.write({"src/fees.py": "def fee(days):\n    if days > 30:\n        return 5\n    return 0\n"})
        self.commit("fees")
        overdue = self.guard("    if overdue:", ["S-1/AC-1", "S-1/AC-2"], mutation="never true")
        fees = dict(self.guard("    if days > 30:", ["S-1/AC-1"], mutation="never true"), file="src/fees.py")
        without, _said, _calls, _runs = self.run_plan([overdue, fees])
        self.configure(experimental=["map"])
        got, said, calls, runs = self.run_plan([overdue, fees])
        self.assertEqual(got, without, "the map changes no result")
        self.assertEqual([r for r, _ in got], ["survived", "survived"])
        self.assertIn("map · `if days > 30:` — no test ran its lines: survived, not run", said)
        self.assertEqual(calls, [])
        hook = os.path.realpath(os.path.join(self.root, "tests", "test_hook.py"))
        # the controls, after the pass and the self-check
        after = runs[next(i for i, r in enumerate(runs) if r["pattern"] and r["pattern"] != spry.WARM_NO_TEST):]
        self.assertTrue(after and all(hook not in r["files"] for r in after),
                        ("test_hook.py returns before `if overdue:`: it never runs for that control", after))

    def test_map_runs_every_file_for_a_persons_mutation_or_one_that_binds_a_name(self):
        self.write({"src/fees.py": "def fee(days):\n    if days > 30:\n        return 5\n    return 0\n"})
        self.commit("fees")
        self.configure(experimental=["map"])
        fees = dict(self.guard("    if days > 30:", ["S-1/AC-1"], mutation="never true"), file="src/fees.py")
        mine = dict(fees, **{"with": "    if days > 31:", "mutation": "off by one"})
        got, said, _calls, runs = self.run_plan([mine])
        self.assertEqual(got[0][0], "survived")
        self.assertFalse(any(l.startswith("map ·") for l in said), "a person's mutation always runs")
        project = spry.Project(self.root)
        warm = spry.Warm(project, [WARM], {0: "python3 fake.py"}, self.root, None, 30, spry.Writer(), lambda *_: None)
        self.assertIsNotNone(warm.map_lines(fees))
        for line in ("    total = days * 2", "    count += 1", "    import os", "    for d in days:", "  const x = 1;",
                     "  let y;", "export function f() {", "    x := 1"):
            self.assertTrue(spry.WARM_BINDS.search(line), line)
        for line in ("    if days > 30:", "    if a == b:", "  if (a !== b) {", "    return x <= 3", "  throw new Error();"):
            self.assertFalse(spry.WARM_BINDS.search(line), line)

    def test_the_line_rule_never_infers_that_a_line_did_not_run(self):
        project = spry.Project(self.root)
        warm = spry.Warm(project, [WARM], {0: "python3 fake.py"}, self.root, None, 30, spry.Writer(), lambda *_: None)
        key, src = (0, self.root), "/s.ts"
        warm.maps[key] = {"t.test.ts": {src: ({10, 20}, {10, 14, 20, 30}, {25})}}
        cases = {frozenset({10}): "reached", frozenset({14}): "not", frozenset({12}): "reached",  # 12 takes 10, which ran
                 frozenset({16}): "unknown",  # takes 14, which did not run: another statement's 0 proves nothing
                 frozenset({27}): "unknown",  # a function starts at 25, between 20 and 27
                 frozenset({5}): "unknown",   # above the first instrumented line: imports
                 frozenset({14, 30}): "not", frozenset({14, 16}): "unknown", frozenset({14, 20}): "reached"}
        for lines, want in cases.items():
            self.assertEqual(warm.reaches(key, "t.test.ts", src, set(lines)), want, sorted(lines))
        self.assertEqual(warm.reaches(key, "t.test.ts", "/other.ts", {10}), "unknown", "no record for the source")
        self.assertEqual(warm.reaches(key, "u.test.ts", src, {10}), "unknown", "no map for the test file")

    def test_read_lcov_map_reads_hits_lines_and_functions(self):
        path = os.path.join(self.root, "lcov.info")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("TN:\nSF:src/a.ts\nFN:3,f\nFN:7,8,g\nDA:1,1\nDA:3,0\nDA:4,2\nend_of_record\n"
                         "SF:/abs/b.ts\nDA:2,0\nend_of_record\n")
        got = spry.read_lcov_map(path, self.root)
        self.assertEqual(got[os.path.realpath(os.path.join(self.root, "src/a.ts"))], ({1, 4}, {1, 3, 4}, {3, 7}))
        self.assertEqual(got[os.path.realpath(os.path.join(self.root, "/abs/b.ts"))], (set(), {2}, set()))
        self.assertEqual(spry.read_lcov_map(os.path.join(self.root, "missing"), self.root), {})

    def test_a_group_whose_tests_start_a_process_gets_no_map(self):
        self.write({"tests/test_limit.py": TEST_LIMIT + "import subprocess\n",
                    "src/fees.py": "def fee(days):\n    if days > 30:\n        return 5\n    return 0\n"})
        self.commit("spawns")
        self.configure(experimental=["map"])
        fees = dict(self.guard("    if days > 30:", ["S-1/AC-1"], mutation="never true"), file="src/fees.py")
        overdue = self.guard("    if overdue:", ["S-1/AC-1", "S-1/AC-2"], mutation="never true")
        got, said, calls, runs = self.run_plan([overdue, fees])
        self.assertEqual([r for r, _ in got], ["survived", "survived"])
        self.assertFalse(any(l.startswith("map ·") for l in said), "no map: the control ran, not left out")
        self.assertEqual(calls, [], "warm, all the same")
        self.assertEqual(runs[-1]["files"][-1].rsplit("/", 1)[1], "test_limit.py", "the fees control ran its files")

    def test_the_drivers_source_map_decoder_reads_what_a_source_map_writes(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("no node")
        b64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

        def vlq(n):
            n = (-n << 1) | 1 if n < 0 else n << 1
            out = ""
            while True:
                digit, n = n & 31, n >> 5
                out += b64[digit | (32 if n else 0)]
                if not n:
                    return out
        rng, segs, lines = __import__("random").Random(7), [], []
        src = line = col = 0
        for g in range(40):
            gcol, parts = 0, []
            for _ in range(rng.randrange(0, 5)):
                dg, ds, dl, dc = rng.randrange(0, 30), rng.randrange(-1, 2), rng.randrange(-40, 60), rng.randrange(-20, 20)
                gcol += dg
                src, line, col = src + ds, line + dl, col + dc
                parts.append(vlq(dg) + vlq(ds) + vlq(dl) + vlq(dc))
                segs.append([g, gcol, src, line])
            lines.append(",".join(parts))
        start = spry.VITEST_DRIVER.index("const B64")
        code = spry.VITEST_DRIVER[start:spry.VITEST_DRIVER.index("// The module's transformed code")]
        script = code + "\nprocess.stdout.write(JSON.stringify(segments(process.argv[1])));\n"
        done = subprocess.run([node, "-e", script, ";".join(lines)], capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(done.stdout), segs, done.stderr)

    def test_an_unknown_trial_is_refused(self):
        self.configure(experimental=["faster"])
        with self.assertRaisesRegex(spry.PlanError, "falsify.experimental lists warm-runner trials"):
            spry.runners(spry.Project(self.root))

    def test_find_lines_spans_the_find_or_is_none(self):
        path = os.path.join(self.root, "src", "loans.py")
        line = next(i for i, l in enumerate(LOANS_AFTER.split("\n"), 1) if l == "    if overdue:")
        self.assertEqual(spry.find_lines(path, "    if overdue:"), {line})
        self.assertEqual(spry.find_lines(path, "    if overdue:\n"), {line})
        self.assertIsNone(spry.find_lines(path, "no such line"))

    def test_compare_keeps_the_cold_result_and_logs_each_difference(self):
        spry.WARM_COMPARE[0] = []
        got, said, calls, _ = self.run_plan(self.both(), "liar")
        self.assertEqual(calls[0], "python3 run.py tests/test_hook.py tests/test_limit.py tests/test_overdue.py", "with --compare the cold baseline runs first")
        self.assertEqual([r for r, _ in got], ["caught", "survived"], "the cold result is the one kept")
        self.assertTrue(any("compare · `if count >= 3:` — warm survived, cold caught" in l for l in said), said)
        with open(os.path.join(self.root, ".spry", "falsify", "compare.jsonl"), encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle]
        self.assertEqual([(r["warm"][0], r["cold"][0]) for r in rows], [("survived", "caught")])
        self.assertEqual(spry.WARM_MODES, {"1": "compare"}, "a compare run's time counts for neither median")

    def test_no_warm_runs_everything_cold(self):
        spry.WARM_OFF[0] = True
        got, said, calls, runs = self.run_plan(self.both())
        self.assertEqual([r for r, _ in got], ["caught", "survived"])
        self.assertEqual(runs, [])
        self.assertFalse(any("warm" in l for l in said))

    def test_a_runner_with_its_own_failed_pattern_stays_cold(self):
        self.configure(runners=[dict(WARM, failed="1 failed")])
        got, said, _calls, runs = self.run_plan(self.both())
        self.assertEqual([r for r, _ in got], ["caught", "survived"])
        self.assertEqual(runs, [])
        self.assertIn("warm · runner 1 · cold — its own `failed` pattern decides `caught` from output, which a warm "
                      "runner does not read", said)

    def test_windows_ignores_warm(self):
        said = []
        with unittest.mock.patch.object(spry, "WINDOWS", True):
            self.assertEqual(spry.warm_indexes(spry.Project(self.root), [WARM], said.append), {})
        self.assertEqual(said, ["warm · not tried on Windows yet — every runner runs cold"])

    def test_at_most_four_drivers_alive_in_a_slot(self):
        project = spry.Project(self.root)
        warm = spry.Warm(project, [WARM] * 6, {i: "python3 fake.py" for i in range(6)}, self.root, None, 30,
                         spry.Writer(), lambda *_: None)
        self.addCleanup(warm.close)
        for i in range(6):
            self.assertTrue(warm.start((i, self.root)))
            self.assertLessEqual(len(warm.alive), spry.WARM_CAP)
        self.assertEqual(list(warm.alive), [(i, self.root) for i in range(2, 6)], "the least recently used stopped")

    def test_parallel_runs_a_parallel_false_runner_in_the_first_slot_only(self):
        self.configure(runners=[dict(WARM, match=["tests/test_limit.py"]), dict(WARM, parallel=False)])
        got, _said, _calls, runs = self.run_plan(self.both(), jobs=2)
        self.assertEqual([r for r, _ in got], ["caught", "survived"])
        overdue = [r["slot"] for r in runs if any(f.endswith("test_overdue.py") for f in r["files"])]
        self.assertTrue(overdue and set(overdue) == {"1"}, overdue)

    def test_the_cli_logs_cpu_and_mode_and_dry_run_says_warm(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            spry.main(["--root", self.root, "falsify", "run", self.plan(self.both()), "--dry-run"])
            spry.main(["--root", self.root, "falsify", "run", self.plan(self.both())])
        self.assertIn("warm · runner 1 · `python3 fake.py`, if it passes its checks", out.getvalue())
        row = [r for r in spry.pace_steps(spry.Project(self.root)) if r.get("command") == "falsify"][-1]
        self.assertEqual(row["mode"], {"1": "warm"})
        self.assertNotIn("trials", row)
        if not spry.WINDOWS:
            self.assertIn("cpu", row)
        self.configure(experimental=["map"])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            spry.main(["--root", self.root, "falsify", "run", self.plan(self.both())])
        row = [r for r in spry.pace_steps(spry.Project(self.root)) if r.get("command") == "falsify"][-1]
        self.assertEqual(row["trials"], ["map"], "pace can tell runs with a trial from runs without")

    def test_a_runner_warm_in_one_folder_and_cold_in_another_counts_as_warm(self):
        project = spry.Project(self.root)
        warm = spry.Warm(project, [WARM], {0: "python3 fake.py"}, self.root, None, 30, spry.Writer(), lambda *_: None)
        spry.WARM_MODES["1"] = "warm"
        warm.go_cold((0, os.path.join(self.root, "pkg")), "it would not pay")
        self.assertEqual(spry.WARM_MODES, {"1": "warm"})

    def test_warm_check_says_warm_or_cold_and_leaves_the_tree_as_it_was(self):
        said = []
        with unittest.mock.patch.dict(os.environ, {"FAKE": ""}):
            code = spry.warm_check(spry.Project(self.root), plan_path=self.plan(self.both()), say=said.append)
        self.assertEqual(code, 0, said)
        self.assertRegex(said[-1], r"^runner 1 · \. · tests/test_hook\.py · warm · fake 1 · cold baseline")
        with unittest.mock.patch.dict(os.environ, {"FAKE": "deaf"}):
            code = spry.warm_check(spry.Project(self.root), plan_path=self.plan(self.both()), say=said.append)
        self.assertEqual(code, 1)
        self.assertRegex(said[-1], r"cold \(the self-check: tests/test_\w+\.py still passed with src/loans\.py broken\)$")
        said.clear()
        code = spry.warm_check(spry.Project(self.root), candidate="python3 fake.py", runner_n=1, say=said.append)
        self.assertEqual(code, 1, "a Python test imports no source by a relative path")
        self.assertIn("not checked — no source file it imports by a relative path; give --plan", said[-1])
        code = spry.warm_check(spry.Project(self.root), plan_path=self.plan(self.both()), candidate="python3 fake.py",
                               runner_n=1, say=said.append)
        self.assertEqual(code, 0, said)
        self.assertEqual(self.source(), LOANS_AFTER)
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=no"), "")
        with self.assertRaises(spry.PlanError):
            spry.warm_check(spry.Project(self.root), candidate="python3 fake.py {files}", runner_n=1)

    def test_a_warm_line_with_files_is_refused(self):
        self.configure(runners=[dict(WARM, warm="python3 fake.py {files}")])
        with self.assertRaises(spry.PlanError) as caught:
            spry.runners(spry.Project(self.root))
        self.assertIn("no `{files}` or `{names}`", str(caught.exception))

    def test_cite_pattern_never_matches_a_longer_id(self):
        pattern = spry.cite_pattern(["S-1/AC-1", "B-4"])
        for name, hit in (("S-1/AC-1 lends", True), ("S-1/AC-10 lends", False), ("XS-1/AC-1", False), ("B-4 fix", True),
                          ("B-40", False)):
            self.assertEqual(bool(re.search(pattern, name)), hit, name)


if __name__ == "__main__":
    unittest.main()
