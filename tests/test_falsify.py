"""Tests of falsify; `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403


class Falsify(unittest.TestCase):
    """A git repository whose slice adds two guards: one a test notices, one no test checks."""

    def test_a_string_with_spaces_and_brackets_is_still_a_whole_statement(self):
        self.assertTrue(spry.whole_statement('    throw new Error("bad (x");', "if (a) {", "}"))
        self.assertTrue(spry.whole_statement("    log('a ) b');", "x();", "y();"))
        self.assertFalse(spry.whole_statement('    foo("a", (b', "x();", "y();"))

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(rmtree, self.root)
        story = "spry/plan/M-1-m/E-1-e/F-1-f/S-1-s"
        config = {"main_branch": "main", "tests": {"match": ["tests/test_*.py"]},
                  "falsify": {"runners": [{"match": ["tests/**"], "cwd": "root", "command": "python3 run.py {files}"}]}}
        files = {
            "spry/spry.config.json": json.dumps(config),
            "spry/plan/M-1-m/README.md": "---\nid: M-1\ntitle: m\nstate: draft\n---\n# M-1\n",
            "spry/plan/M-1-m/E-1-e/README.md": "---\nid: E-1\ntitle: e\nstate: draft\n---\n# E-1\n",
            "spry/plan/M-1-m/E-1-e/F-1-f/README.md": "---\nid: F-1\ntitle: f\nstate: draft\n---\n# F-1\n",
            f"{story}/README.md": story_text(),
            "run.py": RUNNER, "src/loans.py": LOANS_BEFORE,
            "tests/test_limit.py": TEST_LIMIT, "tests/test_overdue.py": TEST_OVERDUE,
        }
        self.write(files)
        self.git("init", "-q", "-b", "main")
        self.commit("base")
        self.git("checkout", "-q", "-b", "sl-1")
        self.write({"src/loans.py": LOANS_AFTER, f"{story}/SL-1-refuse.md": (
            "---\nid: SL-1\ntitle: Refuse\nstate: open\ncovers: [AC-1, AC-2]\n---\n# SL-1\n\n"
            "## Close summary\n\n### Falsify\n\n| Control | Mutation | Expect | Result |\n|---|---|---|---|\n")})
        self.commit("slice")
        self.slice_doc = os.path.join(self.root, story, "SL-1-refuse.md")
        self.sidecar = os.path.join(self.root, story, "SL-1.falsify.md")   # CH-198: where its table is recorded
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

    def plan(self, entries):
        path = os.path.join(self.root, ".spry", "plan.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(entries, handle)
        return path

    def guard(self, find, expect, **extra):
        return dict({"control": find.strip(), "file": "src/loans.py", "find": find,
                     "with": find.replace("if ", "if False and (").replace(":", "):"), "expect": expect}, **extra)

    def run_plan(self, entries, **kw):
        return spry.falsify_run(spry.Project(self.root), self.plan(entries), say=lambda *_: None, **kw)

    def source(self):
        with open(os.path.join(self.root, "src", "loans.py"), encoding="utf-8") as handle:
            return handle.read()

    def test_caught_and_survived_and_everything_restored(self):
        results = self.run_plan([self.guard("    if count >= 3:", ["S-1/AC-1", "S-1/AC-2"]),
                                 self.guard("    if overdue:", ["S-1/AC-1", "S-1/AC-2"])])
        self.assertEqual([r for _, r, _ in results], ["caught", "survived"],
                         "the second mutation has the first's size: a stale compiled file would make it a false catch")
        self.assertEqual(self.source(), LOANS_AFTER)
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=no", "--", "src"), "")

    def test_runs_only_the_files_that_cite_expect(self):
        results = self.run_plan([self.guard("    if count >= 3:", ["S-1/AC-2"])])
        self.assertEqual(results[0][1], "survived", "only test_overdue ran, and it cannot notice the limit")

    def test_red_baseline_is_unreliable_not_caught(self):
        self.write({"tests/test_overdue.py": TEST_OVERDUE + "assert False\n"})
        self.commit("red")
        results = self.run_plan([self.guard("    if overdue:", ["S-1/AC-2"])])
        self.assertEqual(results[0][1], "unreliable")

    def test_a_run_that_breaks_before_a_test_fails_is_unreliable_not_caught(self):
        broken = dict(self.guard("    if count >= 3:", ["S-1/AC-1"]), **{"with": "    if count >= 3"})
        result, note = self.run_plan([broken])[0][1:]
        self.assertEqual(result, "unreliable", "a syntax error stops the run before any test fails")
        self.assertIn("failed, but no test did: SyntaxError", note)
        self.configure(runners=[{"match": ["tests/**"], "cwd": "root", "command": "python3 run.py {files}",
                                 "failed": "^(1 failed|SyntaxError)"}])
        self.assertEqual(self.run_plan([broken])[0][1], "caught", "a runner's own `failed` replaces the built-in ones")
        self.configure(runners=[{"match": ["tests/**"], "cwd": "root", "command": "python3 run.py {files}", "failed": "(1 failed"}])
        with self.assertRaises(spry.PlanError) as caught:
            self.run_plan([broken])
        self.assertIn("`failed` is not a pattern", str(caught.exception))

    def test_failed_patterns(self):
        cases = {
            " Test Files  1 failed (1)\n      Tests  1 failed | 2 passed (3)": True,
            " Test Files  1 failed (1)\n      Tests  no tests\nError: connect ECONNREFUSED": False,
            "\x1b[1m      Tests \x1b[22m \x1b[1m\x1b[31m1 failed\x1b[39m\x1b[22m": True,
            "Tests:       1 failed, 4 passed, 5 total": True,
            "Test Suites: 1 failed, 1 total\nTests:       0 total": False,
            "========= 1 failed, 3 passed in 0.12s =========": True,
            "1 failed, 3 passed in 0.12s": True,
            "ERROR tests/test_a.py - ModuleNotFoundError\n!!! Interrupted: 1 error during collection !!!": False,
            "--- FAIL: TestLimit (0.00s)\nFAIL": True,
            "FAIL\texample.com/loans [build failed]": False,
            "  2 passing\n  1 failing": True,
            "test result: FAILED. 1 passed; 1 failed": True,
            "FAILED (failures=1)": True,
            "FAILED (errors=1)": True,
            "ERROR: test_a (unittest.loader._FailedTest.test_a)\nImportError: Failed to import test module: test_a\nFAILED (errors=1)": False,
            '  1 failing\n  1) Loans\n       "before all" hook for "lends":\n     Error: connect ECONNREFUSED': False,
            "api:test:       Tests  1 failed | 2 passed (3)": True,
            "api-1  | ========= 1 failed in 0.12s =========": True,
            "Error: 3 failed attempts to reach the database": False,
            "3 examples, 1 failure": True,
            "3 examples, 0 failures": False,
            "ℹ fail 1": True,
            "ERR_PNPM_VERIFY_DEPS_BEFORE_RUN  Cannot run scripts because node_modules is out of date": False,
        }
        for output, failed in cases.items():
            self.assertEqual(spry.test_failed({}, output), failed, output)

    def test_refusals(self):
        cases = {
            "nothing would change": [dict(self.guard("    if overdue:", ["S-1/AC-2"]), **{"with": "    if overdue:"})],
            "occurs 3 times": [dict(self.guard("    if overdue:", ["S-1/AC-2"]), find="return")],
            "no test cites S-1/AC-9": [self.guard("    if overdue:", ["S-1/AC-9"])],
            "cites none of": [self.guard("    if overdue:", ["S-1/AC-2"], files=["tests/test_limit.py"])],
        }
        for fragment, entries in cases.items():
            with self.assertRaises(spry.PlanError) as caught:
                self.run_plan(entries)
            self.assertIn(fragment, str(caught.exception))

    def test_refuses_a_file_with_uncommitted_changes(self):
        self.write({"src/loans.py": LOANS_AFTER + "# work in progress\n"})
        with self.assertRaises(spry.PlanError) as caught:
            self.run_plan([self.guard("    if overdue:", ["S-1/AC-2"])])
        self.assertIn("uncommitted", str(caught.exception))

    def test_restores_when_interrupted(self):
        original = spry.run_tests
        calls = []

        def interrupt(*args):
            calls.append(1)
            if len(calls) > 1:
                raise KeyboardInterrupt()
            return original(*args)

        spry.run_tests = interrupt
        self.addCleanup(setattr, spry, "run_tests", original)
        with self.assertRaises(KeyboardInterrupt):
            self.run_plan([self.guard("    if overdue:", ["S-1/AC-2"])])
        self.assertEqual(self.source(), LOANS_AFTER)

    def test_dry_run_changes_nothing(self):
        said = []
        spry.falsify_run(spry.Project(self.root), self.plan([self.guard("    if overdue:", ["S-1/AC-2"])]),
                         dry=True, say=said.append)
        self.assertTrue(any("would remove" in s for s in said))
        self.assertEqual(self.source(), LOANS_AFTER)

    def test_suggest_drafts_never_true_guards_with_expect_from_covers(self):
        plan = spry.falsify_suggest(spry.Project(self.root), "SL-1", "main")
        self.assertEqual([e["find"] for e in plan], ["    if count >= 3:", "    if overdue:"])
        self.assertEqual(plan[1]["with"], "    if False and (overdue):")
        self.assertEqual(plan[0]["expect"], ["S-1/AC-1", "S-1/AC-2"])

    def test_a_bugs_slice_expects_the_bug(self):
        bug = "spry/plan/M-1-m/E-1-e/F-1-f/bugs/B-1-limit"
        self.write({f"{bug}/README.md": "---\nid: B-1\ntitle: limit\nstate: open\n---\n# B-1\n",
                    f"{bug}/SL-2-fix.md": "---\nid: SL-2\ntitle: Fix\nstate: open\ncovers: []\n---\n# SL-2\n",
                    "tests/test_bug.py": TEST_LIMIT.replace('"""S-1/AC-1', '"""B-1'),
                    "tests/test_note.py": "# B-1 only in a comment\n" + TEST_OVERDUE.replace("S-1/AC-2", "nothing")})
        self.commit("a bug and its test")
        project = spry.Project(self.root)
        self.assertEqual(sorted(p for p, _, _ in project.item_tests["B-1"]), ["tests/test_bug.py"],
                         "a bug cited only in a comment selects nothing")
        self.assertEqual(spry.falsify_suggest(project, "SL-2", "main")[0]["expect"], ["B-1"])
        results = self.run_plan([self.guard("    if count >= 3:", ["B-1"])])
        self.assertEqual(results[0][1], "caught")
        for fragment, expect in {"not a criterion, a bug, a task or a test file": ["B-9"],
                                 "outside a test's name: tests/test_note.py:1": ["B-1"]}.items():
            if expect == ["B-1"]:
                self.write({"tests/test_bug.py": TEST_LIMIT.replace('"""S-1/AC-1', '"""fixtures/B-1.json, B-1.json')})
                self.commit("only data names the bug")
            with self.assertRaises(spry.PlanError) as caught:
                self.run_plan([self.guard("    if count >= 3:", expect)])
            self.assertIn(fragment, str(caught.exception))

    def test_a_tasks_slice_expects_the_task_or_a_test_file(self):
        task = "spry/plan/M-1-m/tasks/T-1-pool"
        self.write({f"{task}/README.md": "---\nid: T-1\ntitle: pool\nstate: open\n---\n# T-1\n",
                    f"{task}/SL-2-pool.md": "---\nid: SL-2\ntitle: Pool\nstate: open\ncovers: []\n---\n# SL-2\n",
                    "tests/test_pool.py": TEST_LIMIT.replace('"""S-1/AC-1', '"""T-1'),
                    "tests/helper.py": "VALUE = 1\n", "spry/tests/test_x.py": "assert True\n"})
        self.commit("a task and its test")
        project = spry.Project(self.root)
        self.assertEqual(sorted(p for p, _, _ in project.item_tests["T-1"]), ["tests/test_pool.py"])
        self.assertEqual(spry.falsify_suggest(project, "SL-2", "main")[0]["expect"], ["T-1"])
        results = self.run_plan([self.guard("    if count >= 3:", ["T-1"]),
                                 self.guard("    if overdue:", ["./tests/test_limit.py"], files=["tests/test_limit.py"])])
        self.assertEqual([r for _, r, _ in results], ["caught", "survived"])
        for fragment, expect in {"not a criterion, a bug, a task or a test file": ["tests/test_gone.py"],
                                 "not named as a test file": ["tests/helper.py"],
                                 "not a test file inside the project": ["../" + os.path.basename(self.root) + "/tests/test_limit.py"],
                                 "inside the project": ["spry/tests/test_x.py"],
                                 "put the ID in a test's name, or name the test file": ["S-1/AC-9"]}.items():
            with self.assertRaises(spry.PlanError) as caught:
                self.run_plan([self.guard("    if count >= 3:", expect)])
            self.assertIn(fragment, str(caught.exception))

    def test_suggest_offers_value_lines_when_no_guard_was_added(self):
        self.git("checkout", "-q", "-b", "digest")
        self.write({"src/loans.py": LOANS_AFTER + "\ndef key(org, body):\n    salted = org.secret + body\n    return hash(salted)\n",
                    "notes.md": "if this were code it would be a guard\n"})
        self.commit("a keyed digest, no guard")
        plan = spry.falsify_suggest(spry.Project(self.root), "SL-1", "sl-1")
        self.assertEqual([e["find"] for e in plan], ["    salted = org.secret + body", "    return hash(salted)"])
        self.assertTrue(plan[0]["mutation"].startswith("delete the line — no guard was added"))
        self.assertEqual(spry.falsify_suggest(spry.Project(self.root), "SL-1", "sl-1", fallback=False), [],
                         "merge-check never requires a fallback line")

    def test_suggest_drafts_only_the_tests_that_name_the_source(self):
        self.write({"tests/test_far.py": '"""S-1/AC-1 from far away"""\nassert True\n'})
        self.commit("a test citing the criterion that never names the source file")
        plan = spry.falsify_suggest(spry.Project(self.root), "SL-1", "main")
        self.assertEqual(plan[0]["files"], ["tests/test_limit.py", "tests/test_overdue.py"])
        self.assertEqual([r for _, r, _ in self.run_plan(plan)], ["caught", "survived"])

    def test_a_control_no_test_names_is_not_run(self):
        self.write({"tests/test_limit.py": TEST_LIMIT.replace("from loans import lend", "lend = lambda *a: 'limit' if a[0] > 2 else 'ok'"),
                    "tests/test_overdue.py": TEST_OVERDUE.replace("from loans import lend", "lend = lambda *a: 'ok'")})
        self.commit("tests that never name the source file")
        notes = []
        plan = spry.falsify_suggest(spry.Project(self.root), "SL-1", "main", notes=notes)
        self.assertEqual([e["files"] for e in plan], [[], []])
        self.assertTrue(any("`files: []`" in n for n in notes), notes)
        ran = spry.run_tests
        spry.run_tests = lambda *a, **k: self.fail("nothing should run")
        self.addCleanup(setattr, spry, "run_tests", ran)
        results = self.run_plan(plan)
        self.assertEqual([(r, n) for _, r, n in results], [("survived", "no test names loans")] * 2)
        spry.run_tests = ran
        lines = self.merge_lines("\n".join(spry.falsify_rows(results)) + "\n")
        self.assertEqual(sum(1 for s, x in lines if s == "block" and "was not run — no test names loans" in x), 2, lines)
        for entry in plan:
            del entry["files"]
        self.assertEqual([(r, n) for _, r, n in self.run_plan(plan)], [("survived", "")] * 2,
                         "without `files`, every test citing `expect` runs")

    def test_suggest_leaves_out_guards_the_branch_only_moved(self):
        old = "def check(n):\n    if n > 9:\n        raise ValueError(n)\n    return n\n"
        self.write({"src/old.py": old})
        self.commit("a guard, before the slice")
        self.git("checkout", "-q", "-b", "move")
        self.write({"src/old.py": "from fresh import check\n",
                    "src/fresh.py": old.replace("    return n", "    if n < 0:\n        raise KeyError(n)\n    return n")})
        self.commit("the function moves to its own file and gains a guard")
        notes = []
        plan = spry.falsify_suggest(spry.Project(self.root), "SL-1", "sl-1", notes=notes)
        self.assertEqual([(e["find"], e["mutation"]) for e in plan],
                         [("    if n < 0:", "never true"), ("        raise KeyError(n)", "replace with `pass`")])
        self.assertEqual(plan[1]["with"], "        pass", "deleting an `if`'s only statement would not parse")
        self.assertTrue(any(n.startswith("2 guards the branch only moved") for n in notes), notes)

    def test_suggest_leaves_out_excluded_files_and_marked_invariants(self):
        """CH-96: `falsify.exclude` and an `invariant` comment leave lines out of the draft and of merge-check."""
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["falsify"]["exclude"] = ["src/testing/**"]
        self.git("checkout", "-q", "-b", "trivial")
        self.write({"spry/spry.config.json": json.dumps(config),
                    "src/testing/build.py": "def member(n):\n    if n < 0:\n        raise ValueError(n)\n    return n\n",
                    "src/loans.py": LOANS_AFTER.replace('    return "ok"\n',
                                                        '    if count < 0:  # invariant: counted rows never go below zero\n'
                                                        '        raise AssertionError(count)\n    return "ok"\n')})
        self.commit("a fixture builder and an invariant")
        notes = []
        project = spry.Project(self.root)
        plan = spry.falsify_suggest(project, "SL-1", "sl-1", notes=notes)
        self.assertEqual([e["find"] for e in plan], ["        raise AssertionError(count)"],
                         "the marked line is left out; the line under it is drafted on its own")
        self.assertIn("1 guard marked `invariant` is left out: no test can reach it", notes)
        self.assertIn("4 added lines in `falsify.exclude` left out — 4 by src/testing/**", notes)
        config["falsify"]["exclude"] = "src/testing/**"
        self.write({"spry/spry.config.json": json.dumps(config)})
        with self.assertRaises(spry.PlanError) as caught:
            spry.falsify_suggest(spry.Project(self.root), "SL-1", "sl-1")
        self.assertIn("falsify.exclude must be a list", str(caught.exception))

    def test_a_line_whose_spacing_alone_changed_counts_as_moved(self):
        """CH-97: a formatter's spacing change is not a new guard."""
        self.write({"src/old.py": "def check(n):\n    if n>9:\n        raise ValueError(n)\n    return n\n"})
        self.commit("a guard, before the slice")
        self.git("checkout", "-q", "-b", "format")
        self.write({"src/old.py": "def check(n):\n    if n > 9:\n        raise ValueError(n)\n    return n\n"})
        self.commit("a formatter run")
        notes = []
        self.assertEqual(spry.falsify_suggest(spry.Project(self.root), "SL-1", "format~1", notes=notes), [])
        self.assertTrue(any(n.startswith("1 guard the branch only moved is left out") for n in notes), notes)

    def test_suggest_drafts_no_line_that_only_builds_a_value(self):
        js = ("export function lend(input, member) {\n"
              "  const name = input.name || 'none';\n"
              "  const extra = { ...(input.note === undefined ? {} : { note: input.note }) };\n"
              "  if (\n    member.loans >= 3 &&\n    member.kind !== 'staff'\n  ) {\n"
              "    throw new Error(\n      'limit'\n    );\n  }\n"
              "  return { name, ...extra };\n}\n")
        self.write({"src/lend.js": js})
        self.commit("javascript with defaults, a pass-through and a condition over several lines")
        project = spry.Project(self.root)
        plan = {e["find"]: e for e in spry.falsify_suggest(project, "SL-1", "main") if e["file"] == "src/lend.js"}
        self.assertEqual(sorted(plan), ["    member.kind !== 'staff'", "    member.loans >= 3 &&", "    throw new Error(", "  if ("])
        self.assertEqual(plan["    member.loans >= 3 &&"]["mutation"], "`>=` → `>`")
        for find in ("    member.kind !== 'staff'", "    throw new Error(", "  if ("):
            self.assertEqual((plan[find]["with"], plan[find]["mutation"]), (None, "write one"), find)
        with self.assertRaises(spry.PlanError) as caught:
            self.run_plan([dict(plan["  if ("], expect=["S-1/AC-1"], files=["tests/test_limit.py"])])
        self.assertIn("no mutation yet", str(caught.exception))
        with open(os.path.join(self.root, "spry", "spry.config.json"), encoding="utf-8") as handle:
            config = json.load(handle)
        config["falsify"]["controls"] = "operators"
        self.write({"spry/spry.config.json": json.dumps(config)})
        self.commit("the old reach")
        wide = [e["find"] for e in spry.falsify_suggest(spry.Project(self.root), "SL-1", "main") if e["file"] == "src/lend.js"]
        self.assertIn("  const name = input.name || 'none';", wide)
        config["falsify"]["controls"] = "everything"
        self.write({"spry/spry.config.json": json.dumps(config)})
        with self.assertRaises(spry.PlanError):
            spry.falsify_suggest(spry.Project(self.root), "SL-1", "main")

    def test_a_branch_that_adds_no_source_needs_no_falsify(self):
        self.git("checkout", "-q", "-b", "tests-only")
        self.write({"tests/test_more.py": '"""S-1/AC-1 more"""\nassert True\n'})
        self.commit("a test only")
        lines = spry.merge_check(spry.Project(self.root), "SL-1", "sl-1")
        self.assertIn(("ok", "falsify: the branch adds no source lines — nothing to falsify"), lines)
        self.assertFalse(any("no falsify results" in x for _s, x in lines))
        self.assertTrue(any("no falsify results" in x for _s, x in spry.merge_check(spry.Project(self.root), "SL-1")),
                        "without a base, nothing is waived")

    def test_check_base_warns_on_a_cited_criterion_that_changed(self):
        path = os.path.join(self.root, "spry/plan/M-1-m/E-1-e/F-1-f/S-1-s/README.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace("| AC-1 | a | b | c |", "| AC-1 | a | b | something else |"))
        p = spry.Project(self.root)
        spry.changed_criteria(p, "main")
        warnings = [str(x) for x in p.problems if x.level == "warning"]
        self.assertEqual(len(warnings), 1, warnings)
        self.assertIn("S-1/AC-1 changed since main, and tests/test_limit.py cite it", warnings[0])

    def test_check_base_warns_on_a_criterion_that_changed_under_its_scenarios(self):
        story = "spry/plan/M-1-m/E-1-e/F-1-f/S-1-s"
        checks = ("# Checks\n\n## Scenarios\n\n### Before you start (data for AC-1)\n\n1. log in → home\n\n"
                  "### AC-1 · limit · unlike AC-2\n\n1. lend → refused\n\n### AC-1, AC-2 · both\n\n1. lend → refused\n\n"
                  "### Limit, unlike AC-2\n\n1. x → y\n\n"
                  "## Check log\n\n| Date | AC | Build | By | Result | Notes |\n|---|---|---|---|---|---|\n"
                  "| 2026-10-01 | AC-2 | b1 | Q | pass | |\n| x | AC-2 |\n\n## Runs under writ\n\n### AC-2 run\n")
        self.assertEqual({ac: [n for n, _ in spry.manual_reliance(checks, "S-1", "S-1", ac)] for ac in ("AC-1", "AC-2", "AC-3")},
                         {"AC-1": [9, 13], "AC-2": [13, 25], "AC-3": []},
                         "only scenarios whose heading starts with the AC, and dated log rows")
        self.git("checkout", "-q", "main")
        self.write({f"{story}/checks.md": checks})
        self.commit("scenarios")
        self.git("checkout", "-q", "sl-1")
        self.git("merge", "-q", "--no-edit", "main")
        path = os.path.join(self.root, story, "README.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.write({f"{story}/README.md": text.replace("| a | b | c |", "| a | b | changed |"),
                    f"{story}/checks.md": checks, "tests/test_overdue.py": "assert True\n"})

        def warnings():
            p = spry.Project(self.root)
            spry.changed_criteria(p, "main")
            return [str(x) for x in p.problems if x.level == "warning"]
        found = warnings()
        self.assertEqual(len(found), 3, found)
        self.assertIn("S-1/AC-1 changed since main, and tests/test_limit.py cite it", found[0])
        self.assertIn("S-1/AC-1 changed since main, and checks.md:9, 13 still check the old wording", found[1])
        self.assertIn("S-1/AC-2 changed since main, and checks.md:13, 25 still check", found[2],
                      "no test cites AC-2, and the scenarios alone still warn")
        self.git("checkout", "-q", "main")
        self.write({f"{story}/checks.md": checks.replace("| x | AC-2 |", "| 2026-10-13 | AC-2 | b9 | Q | pass | |")})
        self.commit("a run on main after the branch left it")
        self.git("checkout", "-q", "sl-1")
        self.write({f"{story}/README.md": text.replace("| a | b | c |", "| a | b | changed |"),
                    f"{story}/checks.md": checks, "tests/test_overdue.py": "assert True\n"})
        self.assertEqual(len(warnings()), 3, "main's later run is not the branch's re-read")
        edited = checks.replace("1. lend → refused\n\n### AC-1, AC-2", "1. lend a fourth → refused\n\n### AC-1, AC-2")
        self.write({f"{story}/checks.md": edited.replace("## Check log", "### AC-1 · a new one\n\n1. a → b\n\n## Check log")})
        found = warnings()
        self.assertIn("checks.md:13 still check", found[1], "each scenario on its own; a new one re-reads none")
        self.write({f"{story}/checks.md": edited.replace("| Q | pass | |", "| Q | pass | typo fixed |")})
        self.assertIn("checks.md:13 still check", warnings()[2], "an edited old row is off the list, and is not a new run")
        self.write({f"{story}/checks.md": edited.replace("### AC-1, AC-2 · both\n", "### AC-1, AC-2 · both\n\n#### Steps\n\n1. new → step\n")})
        self.assertIn("S-1/AC-2 changed since main, and checks.md:29 still check the old wording — log a new run",
                      warnings()[1], "a scenario changed under its sub-heading is off the list; a log row is run again, not changed")
        today = datetime.date.today().isoformat()
        self.write({f"{story}/checks.md": edited.replace("| x | AC-2 |", f"| {today} | AC-2 | b2 | Q | pass | |")})
        self.assertEqual(len(warnings()), 2, "a new run re-checks every scenario of its criterion")
        self.write({f"{story}/README.md": text.replace("| AC-2 | a | b | c |", "| ~~AC-2~~ | a | b | changed |")
                    .replace("| AC-1 | a | b | c |", "| AC-1 | a | b | changed |")})
        self.assertEqual(len(warnings()), 2, "a struck criterion needs no re-read")

    def test_a_scenario_ends_at_the_next_heading(self):
        text = "## Scenarios\n\n### AC-1 · a\n\n1. x → y\n\n#### AC-2 · variant\n\n1. z → w\n"
        self.assertEqual(spry.manual_reliance(text, "S-1", "S-1", "AC-1"), [(3, "a\n\n1. x → y")])
        ided = "## Scenarios\n\n### TS-1-1 · a\n\n**Covers** AC-1\n1. x → y\n\n#### AC-2 · variant\n\n1. z → w\n"
        self.assertEqual(spry.manual_reliance(ided, "S-1", "S-1", "AC-1")[0][1].replace("\n", ""), "a1. x → y",
                         "qa-id's new heading and Covers line are no re-read")

    def test_another_storys_criterion_relies_on_a_scenario_that_covers_it(self):
        text = ("## Scenarios\n\n### TS-1-1 · both\n\n**Covers** AC-1, S-2/AC-1\n\n1. x → y\n\n### TS-1-2 · mine\n\n**Covers** AC-1\n\n"
                "## Check log\n\n| Date | Scenario | Build | By | Result | Notes |\n|---|---|---|---|---|---|\n"
                "| 2026-10-01 | TS-1-1 | b | Q | pass | |\n| 2026-10-01 | TS-1-2 | b | Q | pass | |\n| 2026-10-02 | AC-1 | b | Q | pass | |\n")
        self.assertEqual([n for n, _ in spry.manual_reliance(text, "S-1", "S-2", "AC-1")], [3, 17])
        self.assertEqual([n for n, _ in spry.manual_reliance(text, "S-1", "S-1", "AC-1")], [3, 9, 17, 18, 19],
                         "a row names its scenario, and AC-1 in the Scenario column runs the whole criterion")

    def test_check_base_ignores_scenarios_the_branch_wrote(self):
        story = "spry/plan/M-1-m/E-1-e/F-1-f/S-1-s"
        path = os.path.join(self.root, story, "README.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.write({f"{story}/README.md": text.replace("| AC-2 | a | b | c |", "| AC-2 | a | b | changed |"),
                    f"{story}/checks.md": "# Checks\n\n## Scenarios\n\n### AC-2 · new\n\n1. x → y\n",
                    "tests/test_overdue.py": "assert True\n"})
        p = spry.Project(self.root)
        spry.changed_criteria(p, "main")
        self.assertEqual([x for x in p.problems if x.level == "warning"], [])

    def test_check_base_reports_a_ref_it_cannot_read(self):
        p = spry.Project(self.root)
        spry.changed_criteria(p, "origin/nowhere")
        self.assertTrue(any("is not a commit here" in str(x) and x.level == "error" for x in p.problems))

    def test_check_base_when_spry_sits_in_a_subfolder(self):
        outer = tempfile.mkdtemp()
        self.addCleanup(rmtree, outer)
        shutil.copytree(self.root, os.path.join(outer, "app"), ignore=shutil.ignore_patterns(".git"))
        run = lambda *a: subprocess.run(["git", "-C", outer, "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                        capture_output=True, text=True, check=True)
        run("init", "-q", "-b", "main")
        run("add", "-A")
        run("commit", "-q", "-m", "base")
        path = os.path.join(outer, "app", "spry/plan/M-1-m/E-1-e/F-1-f/S-1-s/README.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace("| AC-1 | a | b | c |", "| AC-1 | a | b | changed |"))
        p = spry.Project(os.path.join(outer, "app"))
        spry.changed_criteria(p, "main")
        self.assertEqual(len([x for x in p.problems if x.level == "warning"]), 1, p.problems)

    def configure(self, **falsify):
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["falsify"].update(falsify)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)

    def both_guards(self):
        return [self.guard("    if count >= 3:", ["S-1/AC-1", "S-1/AC-2"]),
                self.guard("    if overdue:", ["S-1/AC-1", "S-1/AC-2"])]

    def worktrees(self):
        return [l for l in self.git("worktree", "list").splitlines() if l.strip()]

    def test_parallel_matches_serial_and_never_touches_this_tree(self):
        self.configure(keep_worktrees=False)
        self.commit("worktrees not kept")
        self.run_plan(self.both_guards(), jobs=2)
        self.assertEqual(len(self.worktrees()), 1, "every worktree removed")
        self.configure(keep_worktrees=True)
        self.commit("worktrees kept")
        before = os.stat(os.path.join(self.root, "src", "loans.py")).st_mtime_ns
        said = []
        results = spry.falsify_run(spry.Project(self.root), self.plan(self.both_guards()), say=said.append, jobs=2)
        self.assertEqual([r for _, r, _ in results], ["caught", "survived"])
        self.assertTrue(any(s.startswith("2 worktrees") for s in said), said)
        self.assertEqual(os.stat(os.path.join(self.root, "src", "loans.py")).st_mtime_ns, before)
        self.assertEqual(len(self.worktrees()), 3, "both worktrees kept for the next run")

    def test_kept_worktrees_are_reset_like_fresh_ones(self):
        said = []
        spry.falsify_run(spry.Project(self.root), self.plan(self.both_guards()), say=said.append, jobs=2)
        stray = os.path.join(spry.falsify_home(spry.Project(self.root)), "w1", "dist", "old.js")
        os.makedirs(os.path.dirname(stray))
        with open(stray, "w", encoding="utf-8") as handle:
            handle.write("built from an older commit\n")
        self.write({"tests/test_limit.py": TEST_LIMIT + "# newer\n"})
        self.commit("a newer commit")
        said = []
        results = spry.falsify_run(spry.Project(self.root), self.plan(self.both_guards()), say=said.append, jobs=2)
        self.assertEqual([r for _, r, _ in results], ["caught", "survived"])
        self.assertTrue(any(s.startswith("2 worktrees · 2 kept from the last run") for s in said), said)
        self.assertFalse(os.path.exists(stray), "an ignored or untracked file never outlives its run")
        with open(os.path.join(os.path.dirname(os.path.dirname(stray)), "tests", "test_limit.py"), encoding="utf-8") as handle:
            self.assertTrue(handle.read().endswith("# newer\n"), "checked out at the new commit")
        home = spry.falsify_home(spry.Project(self.root))
        held = spry.take_home(home)
        said = []
        spry.falsify_run(spry.Project(self.root), self.plan(self.both_guards()), say=said.append, jobs=2)
        held.close()
        self.assertIn("another run holds the kept worktrees — fresh ones for this run", said)
        self.assertEqual(len(self.worktrees()), 3, "the fresh ones are removed, the kept ones stay")

    def test_a_kept_worktree_a_cleaner_deleted_is_made_again(self):
        # The temporary folder inside a repository, as a project-local tmp in CI would be.
        home = os.path.join(self.root, "tmp", "kept")
        original = spry.falsify_home
        spry.falsify_home = lambda _project: home
        self.addCleanup(setattr, spry, "falsify_home", original)
        self.run_plan(self.both_guards(), jobs=2)
        rmtree(os.path.join(home, "w1"))
        os.remove(os.path.join(home, "w2", ".git"))
        results = self.run_plan(self.both_guards(), jobs=2)
        self.assertEqual([r for _, r, _ in results], ["caught", "survived"])
        self.assertEqual(self.git("branch", "--show-current").strip(), "sl-1", "the repository above was never checked out")
        self.assertTrue(os.path.isfile(os.path.join(home, "w2", ".git")))

    def slot_config(self, setup):
        """A test that needs its slot prepared — its own database, say — and a setup that logs what it sees."""
        log = os.path.join(self.root, ".git", "slots.log")
        self.write({"tests/test_limit.py": "import os\nif not os.path.exists('.slot-' + os.environ['SPRY_FALSIFY_SLOT']):\n"
                    "    raise SystemExit('no database for this slot')\n" + TEST_LIMIT, ".gitignore": ".slot-*\n__pycache__/\n"})
        self.configure(setup=setup.replace("LOG", log.replace(os.sep, "/")))  # no `\U` in a Python string
        self.commit("a test that needs its slot prepared")
        return log

    def test_each_slot_is_set_up_before_its_first_test(self):
        log = self.slot_config("python3 -c \"import os; e = os.environ; open('.slot-' + e['SPRY_FALSIFY_SLOT'], 'w'); "
                               "open('LOG', 'a').write(e['SPRY_FALSIFY_SLOT'] + '/' + e['SPRY_FALSIFY_SLOTS'] + ' ' "
                               "+ e.get('npm_config_verify_deps_before_run', '-') + '\\n')\"")
        for jobs, seen in ((1, ["1/1 -"]), (2, ["1/2 false", "2/2 false"])):
            open(log, "w", encoding="utf-8").close()
            results = self.run_plan(self.both_guards(), jobs=jobs)
            self.assertEqual([r for _, r, _ in results], ["caught", "survived"], jobs)
            with open(log, encoding="utf-8") as handle:
                self.assertEqual(handle.read().split("\n")[:-1], seen)
        self.configure(setup="")
        os.remove(os.path.join(self.root, ".slot-1"))
        results = self.run_plan(self.both_guards())
        self.assertEqual([r for _, r, _ in results], ["unreliable", "unreliable"], "no slot set up: a red baseline")

    def test_worktrees_setup_readies_a_slot_with_its_worktree_and_slot(self):
        log = self.slot_config("")
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["falsify"]["setup"] = "python3 -c \"raise SystemExit('the old name is not used')\""
        config["worktrees"] = {"setup": "python3 -c \"import os; e = os.environ; open('.slot-' + e['SPRY_FALSIFY_SLOT'], 'w'); "
                               "open('LOG', 'a').write(e['SPRY_WORKTREE'] + '/' + e['SPRY_WORKTREE_NAME'] + '/' "
                               "+ e['SPRY_FALSIFY_SLOT'] + '\\n')\"".replace("LOG", log.replace(os.sep, "/"))}
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.commit("worktrees.setup")
        for jobs, seen in ((1, ["0/main/1"]), (2, ["0/main/1", "0/main/2"])):
            open(log, "w", encoding="utf-8").close()
            results = self.run_plan(self.both_guards(), jobs=jobs)
            self.assertEqual([r for _, r, _ in results], ["caught", "survived"], jobs)
            with open(log, encoding="utf-8") as handle:
                self.assertEqual(sorted(handle.read().split("\n")[:-1]), seen)

    def test_a_slot_with_a_red_baseline_says_why_once_and_hands_its_controls_on(self):
        # The set-up readies every slot but the second: its baseline breaks, the others' do not.
        self.slot_config("python3 -c \"import os; n = os.environ['SPRY_FALSIFY_SLOT']; "
                         "n == '2' or open('.slot-' + n, 'w')\"")
        said = []
        results = spry.falsify_run(spry.Project(self.root), self.plan(self.both_guards()), say=said.append, jobs=3)
        self.assertEqual([(r, note) for _, r, note in results], [("caught", ""), ("survived", "")])
        left = [s for s in said if "left out" in s]
        self.assertEqual(left, ["slot 2 left out — baseline broken · 2 test files · `python3 run.py {files}` — "
                                "no database for this slot — its controls run in the other slots"])
        self.assertEqual([s for s in said if s.startswith("baseline")], ["baseline green · 2 test files"])

    def test_every_slot_green_says_what_it_always_said(self):
        said = []
        spry.falsify_run(spry.Project(self.root), self.plan(self.both_guards()), say=said.append, jobs=2)
        self.assertEqual([s for s in said if "baseline" in s or "left out" in s], ["baseline green · 2 test files"])

    def test_a_baseline_red_in_every_slot_is_the_tests_own(self):
        self.slot_config("")
        for jobs in (1, 2):
            said = []
            results = spry.falsify_run(spry.Project(self.root), self.plan(self.both_guards()), say=said.append, jobs=jobs)
            self.assertEqual([(r, note) for _, r, note in results],
                             [("unreliable", "baseline broken: no database for this slot")] * 2)
            self.assertEqual([s for s in said if "baseline" in s],
                             ["baseline broken · 2 test files · `python3 run.py {files}` — no database for this slot"])

    def test_a_failed_setup_stops_the_run(self):
        self.slot_config("python3 -c \"import sys; sys.exit('no database server')\"")
        for jobs in (1, 2):
            with self.assertRaises(spry.PlanError) as caught:
                self.run_plan(self.both_guards(), jobs=jobs)
            self.assertIn("falsify.setup failed in slot 1 (exit 1: no database server) — no control was run",
                          str(caught.exception))
            self.assertEqual(self.source(), LOANS_AFTER)

    def test_parallel_falls_back_to_serial_with_uncommitted_changes(self):
        self.write({"run.py": RUNNER + "# edited\n"})
        said = []
        results = spry.falsify_run(spry.Project(self.root), self.plan(self.both_guards()), say=said.append, jobs=2)
        self.assertTrue(any(s.startswith("serial: tracked files") for s in said), said)
        self.assertEqual([r for _, r, _ in results], ["caught", "survived"])

    def needs_untracked_dependency(self, folder):
        self.write({".gitignore": f"{folder}/\n__pycache__/\n", f"{folder}/helper.py": "READY = True\n",
                    "tests/test_limit.py": f"import sys; sys.path.insert(0, '{folder}')\nimport helper\n" + TEST_LIMIT})
        self.commit("tests need an installed dependency")

    def test_installed_dependencies_are_shared_into_worktrees(self):
        self.needs_untracked_dependency("node_modules")
        results = self.run_plan(self.both_guards(), jobs=2)
        self.assertEqual([r for _, r, _ in results], ["caught", "survived"])

    def test_a_worktree_missing_a_dependency_is_unreliable_never_caught(self):
        self.needs_untracked_dependency("deps")
        results = self.run_plan(self.both_guards(), jobs=2)
        self.assertEqual([r for _, r, _ in results], ["unreliable", "unreliable"])
        self.configure(share=["deps"])
        results = self.run_plan(self.both_guards(), jobs=2)
        self.assertEqual([r for _, r, _ in results], ["caught", "survived"])

    def test_a_serial_runner_still_runs_in_a_worktree(self):
        self.configure(runners=[{"match": ["tests/**"], "cwd": "root", "parallel": False,
                                 "command": "python3 run.py {files}"}])
        results = self.run_plan(self.both_guards(), jobs=2)
        self.assertEqual([r for _, r, _ in results], ["caught", "survived"])
        self.assertEqual(self.source(), LOANS_AFTER)

    def test_jobs_setting(self):
        p = spry.Project(self.root)
        self.assertEqual(spry.jobs_for(p, None, 5), 1, "serial unless asked")
        self.assertEqual(spry.jobs_for(p, 8, 3), 3, "never more worktrees than controls")
        self.configure(parallel=True)
        self.assertGreaterEqual(spry.jobs_for(spry.Project(self.root), None, 5), 2)

    def test_record_writes_the_table_beside_the_slice(self):
        """CH-198: the table goes to `SL-1.falsify.md`; the slice's `### Falsify` keeps one line counting it."""
        with open(self.slice_doc, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.slice_doc, "w", encoding="utf-8") as handle:
            handle.write(text.replace("## Close summary", "## Work order\n\nRefuse.\n\n## Close summary"))
        results = self.run_plan([self.guard("    if overdue:", ["S-1/AC-2"])])
        doc, _kept = spry.record_falsify(spry.Project(self.root), "SL-1", spry.falsify_rows(results))
        self.assertEqual(os.path.normpath(doc), os.path.normpath(self.sidecar))
        with open(self.sidecar, encoding="utf-8") as handle:
            self.assertIn("| if overdue: <!-- f:", handle.read())
        with open(self.slice_doc, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("### Falsify\n\n- 1 control: 1 survived — the table: [SL-1.falsify.md](SL-1.falsify.md)\n", text)
        self.assertNotIn("| if overdue:", text)
        rows = spry.falsify_table(spry.Project(self.root).items["SL-1"])
        self.assertEqual(rows, [["if overdue:", "`if overdue:` → `if False and (overdue):`", "S-1/AC-2", "survived"]])
        spry.record_falsify(spry.Project(self.root), "SL-1", ["| New | — | S-1/AC-1 | caught |"])
        with open(self.slice_doc, encoding="utf-8") as handle:
            self.assertEqual(handle.read().count("the table: [SL-1.falsify.md]"), 1, "the count line is rewritten, not added")
        p = spry.Project(self.root)
        spry.check(p)
        self.assertEqual([x.message for x in p.problems if "falsify.md" in x.path], [], "no front-matter asked of it")
        config_path = os.path.join(self.root, "spry", "spry.config.json")
        with open(config_path, encoding="utf-8") as handle:
            config = json.load(handle)
        with open(config_path, "w", encoding="utf-8") as handle:
            json.dump({**config, "budgets": {"spry/plan/**/SL-*.md": 50}}, handle)
        with open(self.sidecar, "a", encoding="utf-8") as handle:
            handle.write("".join(f"| r{n} | — | S-1/AC-1 | caught |\n" for n in range(300)))
        p = spry.Project(self.root)
        spry.check(p)
        self.assertEqual([x.message for x in p.problems if "falsify.md" in x.path], [], "its rows count against no budget")
        self.assertIn("### Falsify\n\n| Control |", spry.pr_body(p, "SL-1", "main"), "the PR shows the table itself")
        os.rename(self.sidecar, os.path.join(self.root, "spry", "plan", "SL-1.falsify.md"))
        self.assertTrue(any("no SL-1 beside it" in x.message for x in spry.Project(self.root).problems))

    def test_a_slice_that_holds_its_table_keeps_it(self):
        """CH-198: a slice recorded before 0.129.0 keeps its table in the slice; nothing moves."""
        with open(self.slice_doc, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.slice_doc, "w", encoding="utf-8") as handle:
            handle.write(text.replace("|---|---|---|---|\n", "|---|---|---|---|\n| Old | — | S-1/AC-1 | caught |\n"))
        doc, _kept = spry.record_falsify(spry.Project(self.root), "SL-1", ["| New | — | S-1/AC-1 | caught |"])
        self.assertEqual(os.path.normpath(doc), os.path.normpath(self.slice_doc))
        self.assertFalse(os.path.exists(self.sidecar))
        self.assertEqual([r[0] for r in spry.falsify_table(spry.Project(self.root).items["SL-1"])], ["Old", "New"])

    def test_recording_a_subset_keeps_the_other_rows(self):
        first = spry.falsify_rows(self.run_plan(self.both_guards()))
        spry.record_falsify(spry.Project(self.root), "SL-1", first + ["| No key | — | S-1/AC-1 | skipped — clock |"])
        # The survivor got a test and is run again alone, renamed in plain words; its key still matches.
        again = first[1].replace("survived", "caught").replace("| if overdue: <!--", "| An overdue member <!--")
        spry.record_falsify(spry.Project(self.root), "SL-1",
                            [again, "| No key | — | S-1/AC-1 | skipped — no clock here |", "| New | — | S-1/AC-2 | caught |"])
        rows = spry.falsify_table(spry.Project(self.root).items["SL-1"])
        self.assertEqual([(r[0], r[3]) for r in rows],
                         [("if count >= 3:", "caught"), ("An overdue member", "caught — once survived; a test now notices it"),
                          ("No key", "skipped — no clock here"), ("New", "caught")])
        # A row written by hand, then run from the plan, is replaced — not added a second time.
        keyed = "| New <!-- f:0000abcd --> | m | S-1/AC-2 | caught |"
        _, kept = spry.record_falsify(spry.Project(self.root), "SL-1", [keyed, keyed.replace("caught", "survived")])
        rows = spry.falsify_table(spry.Project(self.root).items["SL-1"])
        self.assertEqual([r[0] for r in rows], ["if count >= 3:", "An overdue member", "No key", "New", "New"],
                         "two mutations of one line in one run keep both rows")
        self.assertEqual(kept, 3)
        _, kept = spry.record_falsify(spry.Project(self.root), "SL-1", first, replace=True)
        self.assertEqual(len(spry.falsify_table(spry.Project(self.root).items["SL-1"])), 2)
        self.assertEqual(kept, 0)

        results = self.run_plan(self.both_guards())
        rows = [r.replace("| if count >= 3: <!--", "| A fourth book is refused <!--")
                 .replace("| if overdue: <!--", "| An overdue member is refused <!--") for r in spry.falsify_rows(results)]
        lines = self.merge_lines("\n".join(rows) + "\n")
        self.assertIn(("ok", "falsify: all 2 controls the diff adds were run"), lines)

    def test_tests_naming_the_source_run_first(self):
        self.write({"tests/test_other.py": '"""S-1/AC-1 elsewhere"""\nassert True\n'})
        entry = {"file": "src/loans.py", "_tests": ["tests/test_limit.py", "tests/test_other.py"]}
        self.assertEqual(spry.likely_first(spry.Project(self.root), entry),
                         [["tests/test_limit.py"], ["tests/test_other.py"]])
        entry["_tests"] = ["tests/test_other.py"]
        self.assertEqual(spry.likely_first(spry.Project(self.root), entry), [["tests/test_other.py"]])


    def merge_lines(self, rows):
        with open(self.slice_doc, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.slice_doc, "w", encoding="utf-8") as handle:
            handle.write(text + rows)
        return spry.merge_check(spry.Project(self.root), "SL-1", "main")

    def test_merge_needs_every_control_the_diff_adds(self):
        lines = self.merge_lines("| if count >= 3: | m | S-1/AC-1 | caught |\n")
        self.assertIn(("block", "falsify: `if overdue:` (src/loans.py) was not run — run it, or record it as "
                                "`skipped — <reason>` for a person to accept"), lines)
        self.assertFalse(any("`if count >= 3:`" in x and s == "block" for s, x in lines))

    def test_a_skipped_control_waits_for_a_person(self):
        lines = self.merge_lines("| if count >= 3: | m | S-1/AC-1 | caught |\n| if overdue: | m | S-1/AC-2 | skipped — needs a clock |\n")
        self.assertIn(("ok", "falsify: all 2 controls the diff adds were run"), lines)
        self.assertTrue(any(s == "warn" and '"needs a clock"' in x for s, x in lines), lines)

    def test_criteria_changed_with_the_code_need_the_owner(self):
        path = os.path.join(self.root, "spry/plan/M-1-m/E-1-e/F-1-f/S-1-s/README.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace("state: draft\n", "state: draft\nowner: Asha\n")
                             .replace("| AC-2 | a | b | c |", "| AC-2 | a | b | anything |"))
        blocked = [x for s, x in self.merge_lines("") if s == "block" and "criteria changed" in x]
        self.assertEqual(len(blocked), 1)
        self.assertIn('S-1/AC-2: "a | b | c" → "a | b | anything". Only Asha approves this', blocked[0])
        with open(self.slice_doc, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.slice_doc, "w", encoding="utf-8") as handle:
            handle.write(text.replace("covers:", "criteria_approved_by: Asha\ncovers:"))
        lines = spry.merge_check(spry.Project(self.root), "SL-1", "main")
        self.assertTrue(any(s == "ok" and "approved by Asha" in x for s, x in lines), lines)

    def test_falsify_off_still_checks_the_criteria_the_tests_and_the_steps(self):
        """CH-241: with `falsify.enabled: false`, merge-check against a base asks for no controls, but still
        blocks a criterion changed without its owner and warns on a loosened test — and never says `no --base`."""
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["falsify"]["enabled"] = False
        story = os.path.join(self.root, "spry/plan/M-1-m/E-1-e/F-1-f/S-1-s/README.md")
        with open(story, encoding="utf-8") as handle:
            text = handle.read()
        self.write({"spry/spry.config.json": json.dumps(config),
                    "spry/plan/M-1-m/E-1-e/F-1-f/S-1-s/README.md":
                        text.replace("state: draft\n", "state: draft\nowner: Asha\n").replace("| AC-2 | a | b | c |", "| AC-2 | a | b | anything |"),
                    "tests/test_limit.py": TEST_LIMIT.replace('== "limit"', 'in ("limit", "ok")')})
        self.commit("criteria and a test loosened, falsify off")
        lines = spry.merge_check(spry.Project(self.root), "SL-1", "main")
        said = " ".join(x for _s, x in lines)
        self.assertNotIn("no --base", said)
        self.assertFalse(any("was not run" in x for _s, x in lines), "no controls are asked for")
        self.assertTrue(any(s == "block" and "criteria changed" in x for s, x in lines), lines)
        self.assertTrue(any(s == "warn" and "may loosen a test" in x for s, x in lines), lines)

    def test_a_test_may_gain_never_lose(self):
        """CH-98: an assertion removed or changed, a test switched off, a criterion no test cites now —
        each a `!` a person reads at the merge; an added or moved assertion is none."""
        self.write({"tests/test_limit.py": TEST_LIMIT + 'assert lend(4, False) == "limit"\n'})
        self.commit("gains one")
        self.assertEqual(spry.loosened_tests(spry.Project(self.root), "main"), [])
        self.write({"tests/test_limit.py": TEST_LIMIT.replace('assert lend(2, False) == "ok"\n', "") +
                    'assert  lend(4, False)=="limit"\nassert lend(2,False)=="ok"\n'})
        self.commit("moves one, respaced")
        self.assertEqual(spry.loosened_tests(spry.Project(self.root), "main"), [], "moved, spaces aside")
        self.write({"tests/test_limit.py": TEST_LIMIT.replace('== "limit"', 'in ("limit", "ok")'),
                    "tests/test_overdue.py": "import pytest\n@pytest.mark.skip\ndef test_x(): pass\n"})
        self.commit("loosens")
        found = {(path, what) for path, _at, _text, what in spry.loosened_tests(spry.Project(self.root), "main")}
        self.assertEqual(found, {("tests/test_limit.py", "assertion removed or changed"),
                                 ("tests/test_overdue.py", "assertion removed or changed"),
                                 ("tests/test_overdue.py", "test switched off"),
                                 ("tests/test_overdue.py", "no test cites this criterion now")})
        with open(self.slice_doc, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.slice_doc, "w", encoding="utf-8") as handle:
            handle.write(text.replace("covers:", "criteria_approved_by: Asha\ncovers:"))
        lines = spry.merge_check(spry.Project(self.root), "SL-1", "main")
        warned = [x for s, x in lines if s == "warn" and "may loosen a test" in x]
        self.assertEqual(len(warned), 2, "one per file, and an approval clears none")
        self.assertIn('tests/test_limit.py — 1 change that may loosen a test: 4: assertion removed or changed — '
                      '`assert lend(3, False) == "limit"`', warned[0])
        p = spry.Project(self.root)
        spry.loosened_warnings(p, "main")
        self.assertEqual(sum(1 for x in p.problems if "may loosen a test since main" in x.message), 2)

    def test_a_merge_of_tests_proves_they_notice_what_they_did(self):
        """CH-99: a branch that only changed tests drafts the guards of the code they import (`--whole`);
        a survivor caught where the branch began was lost by it, and blocks. CH-101: only by a module's
        path — never a name brought in from it — and each control expects only the tests importing its
        file; the cost is said before the lock."""
        self.assertEqual(spry.imported_names("import { describe, expect } from 'vitest'\n"
                                             "import { lend } from '../src/loans/index.ts'\n"
                                             "import {\n  fees,\n} from \"@acme/billing\"\nconst x = describe('a')\n"),
                         {"vitest", "loans", "billing"})
        self.git("checkout", "-q", "-b", "merge-tests")
        self.write({"tests/test_limit.py": TEST_LIMIT.replace('assert lend(3, False) == "limit"\n', ""),
                    "tests/test_other.py": '"""S-1/AC-2 nothing of loans"""\nimport os\nassert os.sep\n'})
        self.commit("drops the limit's assertion")
        p = spry.Project(self.root)
        lines = spry.merge_check(p, "SL-1", "sl-1")
        self.assertTrue(any(s == "block" and "--whole" in x for s, x in lines), lines)
        notes = []
        plan = spry.falsify_suggest(p, "SL-1", "sl-1", notes=notes, whole=True)
        self.assertEqual([(e["find"].strip(), e["expect"], e["files"]) for e in plan],
                         [("if count >= 3:", ["tests/test_limit.py"], ["tests/test_limit.py"]),
                          ("if overdue:", ["tests/test_limit.py"], ["tests/test_limit.py"])])
        self.assertIn("whole: 1 source files imported by 2 changed test files", notes[0])
        spry.pace_log(p, "falsify", 100, controls=4, whole=True)
        spry.pace_log(p, "falsify", 9, controls=9)
        self.assertEqual(spry.falsify_estimate(p, plan),
                         "2 controls · 2 test-file runs · about 50s at 25s a control, as the last runs took",
                         "CH-146: from the `--whole` runs only")
        self.assertIn("about 2s at 1s a control", spry.falsify_estimate(p, [dict(e, whole=False) for e in plan]),
                      "a plan of the slice's own guards, from the other runs")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            spry.main(["--root", self.root, "falsify", "run", self.plan(plan[:1]), "--jobs", "1"])
        logged = [r for r in spry.pace_steps(spry.Project(self.root)) if r.get("command") == "falsify"]
        self.assertTrue(logged[-1].get("whole"), "a `--whole` run is logged as one")
        results = self.run_plan(plan)
        self.assertEqual([r for _, r, _ in results], ["survived", "survived"])
        results = spry.falsify_before(spry.Project(self.root), results, "sl-1", say=lambda *_: None)
        self.assertEqual([(r, n) for _, r, n in results],
                         [("survived", "caught at sl-1: this branch lost the test that noticed"),
                          ("survived", "survived at sl-1 too")])
        rows = spry.falsify_rows(results)
        self.merge_lines("\n".join(rows) + "\n")
        lines = spry.merge_check(spry.Project(self.root), "SL-1", "sl-1")
        self.assertTrue(any(s == "block" and "`if count >= 3:` survived — caught at sl-1" in x for s, x in lines), lines)
        self.assertTrue(any(s == "warn" and "`if overdue:` survived, because \"survived at sl-1 too\"" in x
                            for s, x in lines), lines)   # not listed in spry/baseline.json: a person accepts it

    COVER_RUNNER = (
        "import os, re, runpy, sys\n"
        "args, names, lcov, seen, failed = sys.argv[1:], None, None, {}, False\n"
        "if '-k' in args:\n    i = args.index('-k'); names = args[i + 1]; del args[i:i + 2]\n"
        "if '--lcov' in args:\n    i = args.index('--lcov'); lcov = args[i + 1]; del args[i:i + 2]\n"
        "open('ran.log', 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
        "def trace(frame, event, arg):\n"
        "    if os.sep + 'src' + os.sep in frame.f_code.co_filename:\n"
        "        if event == 'line':\n            seen.setdefault(frame.f_code.co_filename, set()).add(frame.f_lineno)\n"
        "        return trace\n"
        "sys.settrace(trace)\n"
        "for f in args:\n"
        "    for name, fn in runpy.run_path(f).items():\n"
        "        if name.startswith('test') and callable(fn) and (names is None or re.search(names, name)):\n"
        "            try:\n                fn()\n            except AssertionError:\n                failed = True\n"
        "sys.settrace(None)\n"
        "if lcov:\n    os.makedirs(os.path.dirname(lcov), exist_ok=True)\n"
        "    with open(lcov, 'w') as out:\n"
        "        for path, lines in seen.items():\n"
        "            body = [t.strip() for t in open(path).read().split('\\n')]\n"
        "            idle = [n for n, t in enumerate(body, 1) if t and not t.startswith(('def ', '#')) and n not in lines]\n"
        "            out.write('SF:' + path + '\\n' + ''.join(f'DA:{n},1\\n' for n in sorted(lines))\n"
        "                      + ''.join(f'DA:{n},0\\n' for n in idle) + 'end_of_record\\n')\n"
        "if failed:\n    print('1 failed'); sys.exit(1)\n")
    LEND_TESTS = ('"""S-1/AC-1"""\nimport sys; sys.path.insert(0, "src")\nfrom loans import lend, renew\n\n\n'
                  'def test_limit():\n    assert lend(3, False) == "limit"\n\n\n'
                  'def test_ok():\n    assert lend(2, False) == "ok"\n    assert lend(0, False) == "ok"\n\n\n'
                  'def test_renew():\n    try:\n        renew(40)\n    except ValueError:\n        return\n    assert False\n')

    def covered_repo(self, coverage=True):
        """A test file of three tests; the branch changes one of them. CH-106."""
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["falsify"]["runners"][0].update(command="python3 cover.py {files}", named="python3 cover.py {files} -k {names}")
        if coverage:
            config["falsify"]["coverage"] = {"command": "python3 cover.py {files} --lcov cov/lcov.info",
                                             "named": "python3 cover.py {files} -k {names} --lcov cov/lcov.info",
                                             "lcov": "cov/lcov.info"}
        self.write({"spry/spry.config.json": json.dumps(config), "cover.py": self.COVER_RUNNER,
                    ".gitignore": "cov/\nran.log\n", "tests/test_lend.py": self.LEND_TESTS,
                    "src/loans.py": LOANS_AFTER + '\n\ndef renew(days):\n    if days > 30:\n'
                                                  '        raise ValueError("too long")\n    return days\n'})
        self.commit("lend tests")
        self.git("checkout", "-q", "-b", "merge-tests")
        self.write({"tests/test_lend.py": self.LEND_TESTS.replace('    assert lend(0, False) == "ok"\n', "")})
        self.commit("one assertion fewer in test_ok")
        return spry.Project(self.root)

    def whole_order(self, base_tests, branch_tests):
        """`covered_repo` with `base_tests` where the branch began and `branch_tests` on it; the
        `--whole` plan, run `--before` the fork: [(control, result, note)]."""
        if not getattr(self, "covered", False):
            self.covered_repo(coverage=False)
            self.covered = True
        self.git("checkout", "-q", "sl-1")
        for tests, message in ((base_tests, "the tests where the branch began"), (branch_tests, "the branch's tests")):
            self.write({"tests/test_lend.py": tests})
            if self.git("status", "--porcelain").strip():
                self.commit(message)
            if tests is base_tests:
                self.git("checkout", "-q", "-B", "merge-tests")
        p = spry.Project(self.root)
        plan = self.plan(spry.falsify_suggest(p, "SL-1", "sl-1", whole=True))
        results = spry.falsify_run(p, plan, say=lambda *_: None, before="sl-1")
        results = spry.falsify_before(spry.Project(self.root), results, "sl-1", say=lambda *_: None)
        return [(e["find"].strip(), r, n) for e, r, n in results]

    LIMIT_TEST = 'def test_limit():\n    assert lend(3, False) == "limit"\n\n\n'

    def test_whole_runs_the_changed_tests_where_the_branch_began_before_any_whole_file(self):
        """CH-143: a control the changed tests miss here runs by their names at the fork — a test the
        branch deleted among them. Missed there too, nothing was lost and no whole file runs; noticed
        there, the whole files here decide, and only when none notices is the test lost."""
        changed = self.LEND_TESTS.replace(self.LIMIT_TEST, "").replace('    assert lend(0, False) == "ok"\n', "")
        found = self.whole_order(self.LEND_TESTS, changed)
        lost, kept = "caught at sl-1: this branch lost the test that noticed", \
            "missed by the changed tests at sl-1 too: nothing they noticed was lost"
        self.assertEqual(found, [("if count >= 3:", "survived", lost), ("if overdue:", "survived", kept),
                                 ("if days > 30:", "survived", kept), ('raise ValueError("too long")', "survived", kept)],
                         "test_renew, untouched, would catch renew's: the same on both sides, so not run")
        rows = [r for r in spry.falsify_rows([({"control": c, "find": c, "file": "src/loans.py", "expect": ["t"], "with": "",
                                                "mutation": "m"}, r, n) for c, r, n in found])]
        lines = self.merge_lines("\n".join(rows) + "\n")
        self.assertTrue(any(s == "block" and "`if count >= 3:` survived — caught at sl-1" in x for s, x in lines), lines)
        self.assertTrue(any(s == "ok" and "`if days > 30:` — missed by the changed tests" in x for s, x in lines), lines)
        self.assertEqual(spry.falsify_outcomes(open(self.slice_doc, encoding="utf-8").read())["lost"], 1)

    def test_a_removed_test_another_still_covers_stays_caught(self):
        """CH-143: the test the branch removed noticed the control at the fork, but a kept test notices
        it too — the whole files here catch it, so a merge of tests is never blocked for nothing. A
        renamed test is found by its new name here."""
        cap = 'def test_cap():\n    assert lend(4, False) == "limit"\n\n\n'
        base = self.LEND_TESTS.replace(self.LIMIT_TEST, self.LIMIT_TEST + cap)
        found = self.whole_order(base, base.replace(self.LIMIT_TEST, "").replace('    assert lend(0, False) == "ok"\n', ""))
        self.assertEqual(found[0], ("if count >= 3:", "caught", ""))
        renamed = self.LEND_TESTS.replace("def test_limit():", "def test_limit_reached():")
        self.assertEqual(self.whole_order(self.LEND_TESTS, renamed)[0], ("if count >= 3:", "caught", ""),
                         "caught by its new name, before anything runs at the fork")

    def test_a_test_is_found_by_the_declaration_its_line_sits_under(self):
        """CH-106: a changed line names its test by indentation; a line outside any test names none."""
        js = ["describe('orders', () => {", "  beforeEach(() => {", "    db = make()", "  })",
              "  it('refuses a (fourth) book', async () => {", "    const x = await f({", "      y: 1,", "    })",
              "    expect(x).toBe(1)", "  })", "})"]
        self.assertEqual([spry.test_around(js, n) for n in (2, 4, 6, 8)],
                         [None, "refuses a (fourth) book", "refuses a (fourth) book", "refuses a (fourth) book"])
        go = ["func helper() int {", "\treturn 1", "}", "func TestLend(t *testing.T) {", "\tif lend(3) != 1 {"]
        self.assertEqual([spry.test_around(go, 1), spry.test_around(go, 4)], [None, "TestLend"])
        self.assertEqual(spry.names_pattern({"refuses a (fourth) book", "b"}), r"b|refuses a \(fourth\) book")
        p = self.covered_repo(coverage=False)
        self.assertEqual(spry.touched_tests(p, spry.fork_point(p, "sl-1")), {"tests/test_lend.py": ({"test_ok"}, {"test_ok"})})
        self.write({"tests/test_lend.py": "import os\n" + self.LEND_TESTS.replace('    assert lend(0, False) == "ok"\n', "")})
        self.commit("an import")
        self.assertEqual(spry.touched_tests(p, spry.fork_point(p, "sl-1"))["tests/test_lend.py"], (None, None),
                         "an import may change every test: the whole file")

    def test_a_tests_closing_line_is_placed_in_that_test(self):
        """CH-117: `  });` under `  it(` is that test's line, so a branch that removes or adds a whole
        test keeps `--whole` narrowed; a closer of a describe, a helper or a nested call is not."""
        js = ["describe('d', () => {", "  it('y', async () => {", "    foo({", "    });", "  });",
              "  const h = () => {", "  };", "});"]
        self.assertEqual([spry.test_around(js, n) for n in (3, 4, 6, 7)], ["y", "y", None, None])
        self.assertEqual(spry.test_around(["func TestLend(t *testing.T) {", "\tx := 1", "}"], 2), "TestLend")
        self.covered_repo(coverage=False)
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["match"].append("**/*.test.ts")
        two = "describe('d', () => {\n" + "".join(f"  it('t{i}', () => {{\n    expect({i}).toBe({i});\n  }});\n\n"
                                                   for i in (1, 2, 3)) + "});\n"
        self.write({"spry/spry.config.json": json.dumps(config), "tests/d.test.ts": two})
        self.commit("three tests")
        p, fork = spry.Project(self.root), self.git("rev-parse", "HEAD").strip()
        self.write({"tests/d.test.ts": two.replace("  it('t2', () => {\n    expect(2).toBe(2);\n  });\n\n", "")})
        self.commit("t2 removed")
        self.assertEqual(spry.touched_tests(p, fork)["tests/d.test.ts"], ({"t2"}, set()))

    def test_a_regular_expression_does_not_end_a_table(self):
        """CH-118: a quote, bracket or `/` inside a regular expression is not code; a `/` after a value
        still divides; a merge into a table whose body holds one keeps `--whole` narrowed."""
        table = ["  it.each([", "    { a: 1 },", "  ])(", "    'x $a',", "    async ({ a }) => {",
                 "      const m = [...s.matchAll(/'([^']*)'::text/g)];",
                 "      const n = /[/]\"`(]/.test(x) ? a / b / c : (x) / 2;", "    },", "  );"]
        self.assertEqual(spry.table_tests(table), [(0, 8, "x $a")])
        for code in ("x = a / b / c)", "x = (y) / 2)", "a = [1] / 2)", "return /'/.test(s))", "n = 4 / 2 /* c */ + /)/)"):
            self.assertEqual(spry.skip_code(code, 0, ")"), len(code), code)
        self.covered_repo(coverage=False)
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["match"].append("**/*.test.ts")
        one = lambda i: f"  it('t{i}', () => {{\n    expect({i}).toBe({i});\n  }});\n\n"
        before = "describe('d', () => {\n" + one(1) + one(2) + one(3) + "});\n"
        self.write({"spry/spry.config.json": json.dumps(config), "tests/d.test.ts": before})
        self.commit("three tests")
        p, fork = spry.Project(self.root), self.git("rev-parse", "HEAD").strip()
        self.write({"tests/d.test.ts": "describe('d', () => {\n" + one(1) + "\n".join(table) + "\n});\n"})
        self.commit("t2 and t3 merged into a table")
        self.assertEqual(spry.touched_tests(p, fork)["tests/d.test.ts"], ({"t2", "t3"}, {"x $a"}))

    TABLE_TESTS = ("describe('nodes', () => {\n"
                   "  it.each([\n"
                   "    { kind: 'a', expected: 1 }, // don't split\n"
                   "  ])(\n"
                   "    'S-1/AC-2 a $kind node',\n"
                   "    async ({ kind }) => {\n"
                   "      expect(kind).toBe('a');\n"
                   "    },\n"
                   "  );\n"
                   "  test.each`\n"
                   "    a    | b\n"
                   "    ${1} | ${')'}\n"
                   "  `('adds %i to %s', ({ a }) => {\n"
                   "    expect(a).toBe(1);\n"
                   "  });\n"
                   "});\n"
                   "it.each([[1]])('top %d', (n) => {\n"
                   "  expect(n).toBe(1);\n"
                   "});\n")

    def test_a_table_test_is_named_by_the_name_after_its_table(self):
        """CH-115: a row, the line closing the table and a body line under `it.each([` or `` test.each` ``
        all name the test; a table changed alone keeps `--whole` narrowed; its name matches every row."""
        lines = self.TABLE_TESTS.split("\n")
        self.assertEqual([spry.test_around(lines, n) for n in (1, 2, 3, 6, 10, 11, 13, 16, 17)],
                         ["S-1/AC-2 a $kind node"] * 4 + ["adds %i to %s"] * 3 + ["top %d"] * 2)
        self.assertIsNone(spry.test_around(["it.each([", "  [1],"], 1), "a table never closed names nothing")
        pattern = re.compile(spry.names_pattern({"S-1/AC-2 a $kind node", "100%% of %s"}))
        self.assertTrue(pattern.search("S-1/AC-2 a closed node") and pattern.search("100% of x"))
        self.assertFalse(pattern.search("S-1/AC-2 b node"))
        self.covered_repo(coverage=False)
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["match"].append("**/*.test.ts")
        self.write({"spry/spry.config.json": json.dumps(config), "tests/nodes.test.ts": self.TABLE_TESTS})
        self.commit("table tests")
        p = spry.Project(self.root)
        fork = self.git("rev-parse", "HEAD").strip()
        self.write({"tests/nodes.test.ts": self.TABLE_TESTS.replace("{ kind: 'a', expected: 1 },",
                                                                    "{ kind: 'a', expected: 1 }, { kind: 'b', expected: 2 },")
                                                           .replace("${1} | ${')'}", "${2} | ${')'}")})
        self.commit("rows changed")
        names = {"S-1/AC-2 a $kind node", "adds %i to %s"}
        self.assertEqual(spry.touched_tests(p, fork)["tests/nodes.test.ts"], (names, names))

    WRAPPED = ("describe('slow', () => {\n"
               "  it(\n"
               "    // the limit below is the second request's\n"
               "    'S-1/AC-1 a second request is answered once',\n"
               "    { timeout: 60_000 },\n"
               "    async () => {\n"
               "      expect(1).toBe(1);\n"
               "    },\n"
               "  );\n"
               "  it(\n"
               "    prefix + ' built',\n"
               "    () => {},\n"
               "  );\n"
               "  it.each([[1], [2]])(\n"
               "    'row %s',\n"
               "    (n) => {},\n"
               "  );\n"
               "});\n")

    def ts_repo(self, text):
        """`covered_repo` with `.test.ts` files matched and `tests/w.test.ts` holding `text`; the project
        and its fork commit."""
        self.covered_repo(coverage=False)
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["match"].append("**/*.test.ts")
        self.write({"spry/spry.config.json": json.dumps(config), "tests/w.test.ts": text})
        self.commit("ts tests")
        return spry.Project(self.root), self.git("rev-parse", "HEAD").strip()

    def test_a_test_whose_name_is_on_the_line_after_it_is_found(self):
        """CH-147: a formatter wraps `it(` and puts the name on a line of its own: every line of that test,
        from `it(` to its closing `);`, names it; a comment before the name is skipped; a name built from
        code names nothing; a branch that wraps a test names it on both sides."""
        lines = self.WRAPPED.split("\n")
        self.assertEqual([spry.test_around(lines, n) for n in range(1, 9)], ["S-1/AC-1 a second request is answered once"] * 8)
        self.assertEqual([spry.test_around(lines, n) for n in (9, 10, 12)], [None] * 3, "a name built from code")
        self.assertEqual([spry.test_around(lines, n) for n in (13, 14, 16)], ["row %s"] * 3)
        self.assertEqual(spry.test_names(lines), {"S-1/AC-1 a second request is answered once", "row %s"})
        flat = "describe('d', () => {\n  it('t1', async () => {\n    expect(1).toBe(1);\n  });\n});\n"
        p, fork = self.ts_repo(flat)
        self.write({"tests/w.test.ts": flat.replace("  it('t1', async () => {\n    expect(1).toBe(1);\n  });\n",
                                                   "  it(\n    't1',\n    { timeout: 9 },\n    async () => {\n"
                                                   "      expect(1).toBe(1);\n    },\n  );\n")})
        self.commit("t1 wrapped, with a time limit")
        self.assertEqual(spry.touched_tests(p, fork)["tests/w.test.ts"], ({"t1"}, {"t1"}))

    def test_a_comment_or_an_imported_name_alone_does_not_change_every_test(self):
        """CH-148: outside any test, a comment alone, or an import line that only adds or drops a name from
        a module the file imports on both sides, changes no test; a pragma, a template's line, a new module
        or a name bound to something else still may — the whole file."""
        js = ["import { a } from './x';", "/* one", " * @vitest-environment jsdom", " */", "const s = `",
              "// inside a template", "`;", "// a comment"]
        self.assertEqual(spry.comment_lines(js, "w.test.ts"), {1, 3, 7})
        self.assertEqual(spry.comment_lines(['x = """', "# in a string", '"""', "# a comment"], "test_x.py"), {3})
        more = ["import { a, b } from './x';"] + js[1:]
        self.assertEqual(spry.inert_lines(js, more, "w.test.ts")[1], {0, 1, 3, 7})
        self.assertEqual(spry.inert_lines(js, ["import { b as a } from './x';"] + js[1:], "w.test.ts")[1], {1, 3, 7},
                         "`a` bound to something else")
        self.assertEqual(spry.inert_lines(js, ["import { a } from './y';"] + js[1:], "w.test.ts")[1], {1, 3, 7},
                         "a module the file did not import")
        two = ("import { a } from './x';\n\ndescribe('d', () => {\n  it('t1', () => {\n    expect(a).toBe(1);\n  });\n"
               "  it('t2', () => {\n    expect(2).toBe(2);\n  });\n});\n")
        p, fork = self.ts_repo(two)
        self.write({"tests/w.test.ts": two.replace("{ a }", "{\n  a,\n  b,\n}").replace(
            "  it('t2'", "  // t2 reads b now\n  it('t2'").replace("expect(2).toBe(2)", "expect(b).toBe(2)")})
        self.commit("t2 reads b")
        self.assertEqual(spry.touched_tests(p, fork)["tests/w.test.ts"], ({"t2"}, {"t2"}))
        self.write({"tests/w.test.ts": "// @vitest-environment jsdom\n" + two})
        self.commit("a pragma")
        self.assertEqual(spry.touched_tests(p, fork)["tests/w.test.ts"], (None, None))

    HELPERS = ("import { a } from './x';\n\n"
               "const LIMIT = 3;\n"
               "const make = (n: number) => ({ n, limit: LIMIT });\n"
               "function build(n) {\n  return make(n);\n}\n"
               "function Card() {\n  return <div />;\n}\n"
               "function other() {\n  return 2;\n}\n\n"
               "describe('d', () => {\n"
               "  it('t1', () => {\n    expect(build(1).n).toBe(1);\n  });\n"
               "  it('t2', () => {\n    expect(other()).toBe(2);\n  });\n"
               "  it('t3', () => {\n    expect(make(3).limit).toBe(LIMIT);\n    render(<Card />);\n  });\n"
               "});\n")

    def test_a_changed_helper_names_only_the_tests_that_call_it(self):
        """#107: a line in a function or constant at the left edge names the tests that call it, through the
        helpers that call it in turn; a component rendered in JSX is called. Every other use falls back to
        the whole file: passed on as a value, in a set-up hook, at the top level, exported, declared twice,
        `let`, a value that runs code when the file loads, a decorated `def` (a pytest fixture)."""
        lines, at = self.HELPERS.split("\n"), lambda text: self.HELPERS.split("\n").index(text)
        reach = lambda text, path="w.test.tsx", src=lines: spry.helper_tests(src, src.index(text), path)
        self.assertEqual(reach("const LIMIT = 3;"), {"t1", "t3"}, "LIMIT → make → build → t1, and t3 itself")
        self.assertEqual(reach("  return make(n);"), {"t1"})
        self.assertEqual(reach("  return <div />;"), {"t3"}, "rendered as <Card />")
        self.assertIsNone(reach("  return <div />;", "w.test.ts"), "`<Card` is no call outside JSX")
        self.assertEqual(reach("  return 2;"), {"t2"})
        self.assertIsNone(spry.helper_tests(lines, at("describe('d', () => {"), "w.test.tsx"), "not in a helper")
        fallbacks = {"passed on as a value": "const helpers = { other };\n",
                     "a set-up hook": "beforeEach(() => {\n  other();\n});\n",
                     "the top level": "const two = other();\n",
                     "exported": "export { other };\n",
                     "declared twice": "function other() {\n  return 3;\n}\n"}
        for why, extra in fallbacks.items():
            src = (self.HELPERS + extra).split("\n")
            self.assertIsNone(reach("  return 2;", src=src), why)
        for why, decl in {"let": "let LIMIT = 3;", "a value that runs code": "const LIMIT = limit();",
                          "exported": "export const LIMIT = 3;"}.items():
            src = self.HELPERS.replace("const LIMIT = 3;", decl).split("\n")
            self.assertIsNone(spry.helper_tests(src, src.index(decl), "w.test.tsx"), why)
        py = ("import pytest\n\nLIMIT = 3\n\n\ndef make(n):\n    return {'n': n, 'limit': LIMIT}\n\n\n"
              "def test_one():\n    assert make(2)['n'] == 2\n\n\nclass TestX:\n    def test_two(self):\n"
              "        assert LIMIT == 3\n").split("\n")
        self.assertEqual(reach("LIMIT = 3", "test_x.py", py), {"test_one", "test_two"})
        fixture = py + ["@pytest.fixture", "def user():", "    return make(1)"]
        self.assertIsNone(reach("    return {'n': n, 'limit': LIMIT}", "test_x.py", fixture), "a fixture calls it")
        self.assertIsNone(reach("LIMIT = 3", "test_x.py", py + ["NAME = f'{LIMIT}'"]), "an f-string runs code")
        framework = {"setup_module": ["def setup_module():", "    make(1)"], "unused": ["def unused():", "    make(1)"],
                     "a fixture over lines": ["@pytest.fixture(", "    autouse=True,", ")", "# seeds", "def seed():",
                                              "    make(1)"],
                     "a default on a test's def line": ["def test_three(n=make(1)):", "    assert n"]}
        for why, extra in framework.items():
            self.assertIsNone(reach("    return {'n': n, 'limit': LIMIT}", "test_x.py", py + extra), why)
        self.assertIsNone(reach("LIMIT = DEFAULT = 3", "test_x.py", [l.replace("LIMIT = 3", "LIMIT = DEFAULT = 3") for l in py]),
                          "two names bound")
        self.assertEqual(spry.file_helpers(["try:", "    x = 1", "else: LIMIT = 3"], "test_x.py"), {})
        go = ["func make() int {", "\treturn 1", "}", "func init() {", "\tmake()", "}", "func TestA(t *testing.T) {",
              "\tmake()", "}"]
        self.assertIsNone(reach("\treturn 1", "x_test.go", go), "init calls it, by no name a test runs")
        self.assertEqual(reach("\treturn 1", "x_test.go", go[:3] + go[6:]), {"TestA"})
        two = self.HELPERS.replace("const LIMIT = 3;", "const LIMIT = 3, OTHER = 4;").split("\n")
        self.assertIsNone(spry.helper_tests(two, two.index("const LIMIT = 3, OTHER = 4;"), "w.test.tsx"), "two names bound")
        built = (self.HELPERS + "it(`limit is ${LIMIT}`, () => {});\n").split("\n")
        self.assertIsNone(spry.helper_tests(built, built.index("const LIMIT = 3;"), "w.test.tsx"), "a test whose name is built")
        p, fork = self.ts_repo(self.HELPERS)
        self.write({"tests/w.test.ts": self.HELPERS.replace("  return 2;", "  return 1 + 1;")
                                                   .replace("const LIMIT = 3;", "const LIMIT = 4;")})
        self.commit("two helpers changed")
        self.assertEqual(spry.touched_tests(p, fork)["tests/w.test.ts"], ({"t1", "t2", "t3"}, {"t1", "t2", "t3"}))
        self.write({"tests/w.test.ts": self.HELPERS.replace("  return 2;", "  return 1 + 1;")})
        self.commit("other alone")
        self.assertEqual(spry.touched_tests(p, fork)["tests/w.test.ts"], ({"t2"}, {"t2"}))
        self.write({"tests/w.test.ts": self.HELPERS.replace("  return 2;", "  return 1 + 1;")
                                                   + "beforeEach(() => {\n  other();\n});\n"})
        self.commit("a set-up hook calls other")
        self.assertEqual(spry.touched_tests(p, fork)["tests/w.test.ts"], (None, None))

    def test_coverage_says_when_it_ran_named_tests_whole(self):
        """CH-149: with no coverage command by name, coverage runs the changed tests' files whole; its note
        says so, and `check` warns a runner that runs tests by name."""
        p = self.covered_repo()
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        del config["falsify"]["coverage"]["named"]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        p = spry.Project(self.root)
        notes = []
        spry.falsify_suggest(p, "SL-1", "sl-1", notes=notes, whole=True)
        self.assertTrue(any("ran 0 changed tests by name and 1 whole file (no `coverage_named` for their runner: "
                            "tests/test_lend.py)" in n for n in notes), notes)
        spry.check(p)
        self.assertTrue(any("falsify runner 1 runs tests by name but its coverage runs whole files" in x.message
                            and "`falsify.coverage.named`" in x.message and x.level == "warning" for x in p.problems),
                        [x.message for x in p.problems])

    def test_whole_drafts_only_the_guards_the_changed_tests_reached(self):
        """CH-106: with falsify.coverage, `--whole` runs the changed tests as they were where the branch
        began, and drafts only the guards they reached; each control runs those tests by name first."""
        p = self.covered_repo()
        notes = []
        plan = spry.falsify_suggest(p, "SL-1", "sl-1", notes=notes, whole=True)
        self.assertEqual([(e["find"].strip(), e["files"], e.get("names")) for e in plan],
                         [("if count >= 3:", ["tests/test_lend.py"], ["test_ok"]),
                          ("if overdue:", ["tests/test_lend.py"], ["test_ok"])],
                         "renew's guards no changed test reached are left out")
        self.assertTrue(any("2 of 4 guards reached" in n for n in notes), notes)
        self.assertTrue(any("ran 1 changed test by name" in n for n in notes), notes)
        self.assertEqual(self.git("worktree", "list").count("\n"), 1, "the coverage tree is gone")
        results = self.run_plan(plan)
        self.assertEqual([r for _, r, _ in results], ["caught", "survived"],
                         "test_ok by name misses the limit; the whole file catches it")
        with open(os.path.join(self.root, "ran.log"), encoding="utf-8") as handle:
            ran = handle.read().split("\n")
        self.assertEqual(ran[:3], ["tests/test_lend.py", "tests/test_lend.py -k test_ok", "tests/test_lend.py"],
                         "baseline, by name, then the whole file")

    def test_a_guard_no_test_reaches_is_recorded_without_a_run(self):
        """CH-197: with falsify.coverage, an ordinary draft runs the tests that could notice once, with
        coverage; a guard none of them ran is `unreached`, recorded `survived — no test reaches it`, unrun."""
        p = self.covered_repo()
        self.git("checkout", "-q", "-b", "guards")
        self.write({"src/loans.py": LOANS_AFTER.replace("def lend(count, overdue):\n",
                                                        "def lend(count, overdue):\n    if count < 0:\n        return 'bad'\n")
                    + '\n\ndef renew(days):\n    if days > 30:\n        raise ValueError("too long")\n    return days\n'
                    + '\n\ndef extend(days):\n    if days > 60:\n        raise ValueError("long")\n    return days\n'})
        self.commit("two guards")
        notes = []
        plan = spry.falsify_suggest(spry.Project(self.root), "SL-1", "merge-tests", notes=notes)
        self.assertEqual([(e["find"].strip(), bool(e.get("unreached"))) for e in plan],
                         [("if count < 0:", False), ("if days > 60:", True), ('raise ValueError("long")', True)])
        self.assertTrue(any("2 of 3 guards no test reached are marked `unreached`" in n for n in notes), notes)
        self.assertEqual(self.git("worktree", "list").count("\n"), 1, "the coverage tree is gone")
        results = self.run_plan(plan)
        self.assertEqual([(r, n) for _, r, n in results][1], ("survived", "no test reaches it"))

    def test_coverage_runs_in_each_runners_folder_with_its_own_command(self):
        """CH-113: a monorepo runs each package's tests from that package, with its own config: the
        coverage run does the same, once per runner and folder, and reads that folder's lcov. A changed
        test under a runner with no coverage command is refused, never silently narrowed."""
        top = 'python3 "$(git rev-parse --show-toplevel)/cover.py"'
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["match"] = ["tests/test_*.py", "pkg/tests/test_*.py"]
        config["falsify"]["runners"] = [
            {"match": ["pkg/**"], "cwd": "package", "command": f"{top} {{files}}", "named": f"{top} {{files}} -k {{names}}",
             "coverage": f"{top} {{files}} --lcov cov/lcov.info", "coverage_named": f"{top} {{files}} -k {{names}} --lcov cov/lcov.info",
             "lcov": "cov/lcov.info"},
            {"match": ["tests/**"], "cwd": "root", "command": "python3 run.py {files}"}]
        fees = 'def charge(days):\n    if days > 14:\n        return 2\n    return 0\n\n\ndef waive(member):\n    if member == "staff":\n        return True\n    return False\n'
        tests = ('import sys; sys.path.insert(0, "src")\nfrom fees import charge, waive\n\n\n'
                 'def test_late():\n    assert charge(20) == 2\n    assert charge(1) == 0\n\n\n'
                 'def test_staff():\n    assert waive("staff")\n')
        self.write({"spry/spry.config.json": json.dumps(config), "cover.py": self.COVER_RUNNER, ".gitignore": "cov/\nran.log\n",
                    "pkg/pyproject.toml": "[project]\nname = 'pkg'\n", "pkg/src/fees.py": fees, "pkg/tests/test_fees.py": tests})
        self.commit("a package")
        self.git("checkout", "-q", "-b", "fees-tests")
        self.write({"pkg/tests/test_fees.py": tests.replace("    assert charge(1) == 0\n", "")})
        self.commit("one assertion fewer")
        notes = []
        plan = spry.falsify_suggest(spry.Project(self.root), "SL-1", "sl-1", notes=notes, whole=True)
        self.assertEqual([(e["file"], e["find"].strip(), e.get("names")) for e in plan],
                         [("pkg/src/fees.py", "if days > 14:", ["test_late"])],
                         "run from pkg/, by name: waive's guard no changed test reached")
        self.assertTrue(any("1 of 3 guards reached" in n for n in notes), notes)
        self.write({"tests/test_limit.py": TEST_LIMIT + "assert lend(1, False) == 'ok'\n"})
        self.commit("a root test too")
        with self.assertRaises(spry.PlanError) as refused:
            spry.falsify_suggest(spry.Project(self.root), "SL-1", "sl-1", whole=True)
        self.assertIn("has no `coverage` command, and tests/test_limit.py runs under it", str(refused.exception))

    def test_estimate_counts_what_proving_a_change_would_cost(self):
        """CH-106: `falsify estimate --tests` before the change exists — controls, runs and time, from
        each file's usual seconds; with coverage only the guards the named tests reach."""
        p = self.covered_repo()
        said = spry.falsify_estimate_tests(p, ["tests/test_lend.py::test_ok"], say=lambda *_: None)
        self.assertEqual(said[0], "estimate · 2 controls · 2 test-file runs · no usual time yet")
        self.assertIn("no usual time for tests/test_lend.py", said[2])
        spry.pace_log(p, "gate", 30, picked={"affected tests": {"n": 1, "top": [["tests/test_lend.py", 4.0]]}})
        said = spry.falsify_estimate_tests(p, ["tests/test_lend.py::test_ok"], say=lambda *_: None)
        self.assertEqual(said[0], "estimate · 2 controls · 2 test-file runs · about 12s, from each file's usual "
                                  "time and a baseline run of each")
        said = spry.falsify_estimate_tests(p, ["tests/test_lend.py"], say=lambda *_: None)
        self.assertTrue(said[0].startswith("estimate · 4 controls · 4 test-file runs · about 20s"), said)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(spry.main(["--root", self.root, "falsify", "estimate", "--tests", "tests/test_lend.py::test_ok"]), 0)
        self.assertIn("estimate · 2 controls", out.getvalue())

    def test_over_the_cap_a_big_files_runs_ask_for_a_split_first(self):
        """CH-114: when one file's runs are most of a proof over `tidy.falsify_cap`, smaller groups
        rerun it whole just the same — the estimate says to split the file first."""
        p = self.covered_repo()
        spry.pace_log(p, "gate", 300, picked={"affected tests": {"n": 1, "top": [["tests/test_lend.py", 132.0]]}})
        said = spry.falsify_estimate_tests(p, ["tests/test_lend.py::test_ok"], say=lambda *_: None)
        self.assertEqual(said[0], "estimate · 2 controls · 2 test-file runs · about 6m36s, from each file's usual time "
                                  "and a baseline run of each")
        self.assertFalse(any("over tidy.falsify_cap" in x for x in said), "under the default 30 minutes: nothing to say")
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tidy"] = {"falsify_cap": 5}
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        said = spry.falsify_estimate_tests(spry.Project(self.root), ["tests/test_lend.py::test_ok"], say=lambda *_: None)
        self.assertEqual(said[1], "over tidy.falsify_cap (5m00s): 100% of it is tests/test_lend.py's runs, 2m12s each, "
                                  "once per control — smaller pieces rerun it whole just the same. Split tests/test_lend.py "
                                  "first (`tidy: split`, its own task; the change waits on it), then estimate the change "
                                  "again")
        self.assertEqual(spry.over_cap(400, 5, [["a.test.ts"], ["b.test.ts"]], {"a.test.ts": 100, "b.test.ts": 100}),
                         "over tidy.falsify_cap (5m00s): smaller — one helper, one package — until each part fits",
                         "no one file is most of it")

    def test_a_run_in_pieces_stops_starting_controls_and_the_next_skips_those_with_rows(self):
        """CH-107: `run --for` starts no control once the time is up and records what ran; the next
        run skips every control with a row, unless `--again`."""
        self.assertEqual([spry.parse_span(t) for t in ("30m", "1h", "1h30m", "90s", "45")], [1800, 3600, 5400, 90, 2700])
        with self.assertRaises(spry.PlanError):
            spry.parse_span("soon")
        both = [self.guard("    if count >= 3:", ["S-1/AC-1"]), self.guard("    if overdue:", ["S-1/AC-2"])]
        said = []
        results = spry.falsify_run(spry.Project(self.root), self.plan(both), say=said.append,
                                   stop=iter([False, True]).__next__)
        self.assertEqual([(e["control"], r) for e, r, _ in results], [("if count >= 3:", "caught")])
        self.assertIn("time is up: 1 of 2 controls ran, 1 left", "\n".join(said))
        spry.record_falsify(spry.Project(self.root), "SL-1", spry.falsify_rows(results))
        done = spry.falsify_keys(spry.Project(self.root).items["SL-1"])
        said = []
        results = spry.falsify_run(spry.Project(self.root), self.plan(both), say=said.append, done=done)
        self.assertEqual([(e["control"], r) for e, r, _ in results], [("if overdue:", "survived")])
        self.assertIn("skipped 1 control with a row already — `--again` runs them", said)
        said = []
        self.assertEqual(spry.falsify_run(spry.Project(self.root), self.plan(both), say=said.append, jobs=2,
                                          stop=lambda: True), [], "in worktrees too, no control starts after the time")
        self.assertIn("time is up: 0 of 2 controls ran, 2 left", "\n".join(said))

    def test_a_survivor_the_time_ran_out_on_is_pending_blocks_and_runs_again(self):
        """CH-144: a survivor `--for` cut before `--before` checked it is recorded `pending`, which
        blocks the merge; the next piece runs only it, of the controls with rows."""
        self.git("checkout", "-q", "-b", "merge-tests")
        self.write({"tests/test_other.py": '"""S-1/AC-2 elsewhere"""\nassert True\n'})
        self.commit("a test")
        both = [self.guard("    if count >= 3:", ["S-1/AC-1"]), self.guard("    if overdue:", ["S-1/AC-2"])]
        said = []
        results = spry.falsify_before(spry.Project(self.root), self.run_plan(both), "sl-1", say=said.append,
                                      stop=lambda: True)
        self.assertEqual([(r, n) for _, r, n in results],
                         [("caught", ""), ("survived", "pending: not yet checked at sl-1 — the same command again checks it")])
        self.assertIn("recorded as pending", "\n".join(said))
        spry.record_falsify(spry.Project(self.root), "SL-1", spry.falsify_rows(results))
        item = spry.Project(self.root).items["SL-1"]
        self.assertEqual(spry.falsify_pending_keys(item), {spry.control_key("src/loans.py", "    if overdue:")})
        lines = spry.merge_check(spry.Project(self.root), "SL-1", "sl-1")
        self.assertTrue(any(s == "block" and "`if overdue:` is not finished — pending" in x for s, x in lines), lines)
        self.assertEqual(spry.falsify_outcomes(spry.falsify_text(item))["open"], 1, "pending is open, never accepted")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(spry.main(["--root", self.root, "falsify", "run", self.plan(both), "--for", "30m",
                                        "--before", "sl-1", "--record", "SL-1"]), 0)
        self.assertIn("skipped 1 control with a row already", out.getvalue())
        with open(self.sidecar, encoding="utf-8") as handle:
            text = handle.read()
        self.assertNotIn("pending", text)
        self.assertIn("| survived — survived at sl-1 too |", text)
        # CH-199: a guard no test noticed before the branch either is listed once, and never drafted again
        self.assertIn("listed 1 guard that survived on the main branch too in spry/baseline.json", out.getvalue())
        p = spry.Project(self.root)
        self.assertEqual([(v["file"], v["line"], v["slice"]) for v in spry.survivors_on_main(p).values()],
                         [("src/loans.py", "if overdue:", "SL-1")])
        lines = spry.merge_check(p, "SL-1", "sl-1")
        self.assertTrue(any(s == "ok" and "a gap older than this slice" in x for s, x in lines), lines)
        notes = []
        plan = spry.falsify_suggest(p, "SL-1", "main", notes=notes)
        self.assertNotIn("    if overdue:", [e["find"] for e in plan])
        self.assertIn("    if count >= 3:", [e["find"] for e in plan])
        self.assertTrue(any("1 guard already survives on the main branch" in n for n in notes), notes)
        self.write({"src/loans.py": LOANS_AFTER.replace("    if overdue:\n        return \"overdue\"\n", "")})
        self.assertEqual(spry.keep_survivors(p, "SL-2", [({"file": "src/loans.py", "find": "    if count >= 3:"}, "survived",
                                                          "survived at main too")]), 1)
        self.assertEqual([v["line"] for v in spry.survivors_on_main(p).values()], ["if count >= 3:"],
                         "a listed guard whose line is gone is dropped")
        self.assertEqual(spry.keep_survivors(p, "SL-3", [({"file": "src/loans.py", "find": "    if count >= 3:"}, "caught", "")]), 0)
        self.assertEqual(spry.survivors_on_main(p), {}, "a listed guard a test now catches leaves the list")

    def test_a_stopped_run_records_the_controls_that_finished(self):
        """CH-145: Ctrl-C or SIGTERM mid-run records what finished, serial or in worktrees; a survivor
        `--before` had not checked yet is pending, and the run still exits 130."""
        both = [self.guard("    if overdue:", ["S-1/AC-2"]), self.guard("    if count >= 3:", ["S-1/AC-1"])]
        for jobs in (1, 2):
            calls = []

            def stop():
                calls.append(1)
                if len(calls) > 1:
                    raise KeyboardInterrupt()
                return False
            with self.assertRaises(spry.Interrupted) as stopped:
                spry.falsify_run(spry.Project(self.root), self.plan(both), say=lambda *_: None, stop=stop, jobs=jobs)
            self.assertEqual([(e["control"], r) for e, r, _ in stopped.exception.results], [("if overdue:", "survived")],
                             f"jobs={jobs}")
            self.assertEqual(self.source(), LOANS_AFTER)
        self.git("checkout", "-q", "-b", "merge-tests")
        self.write({"tests/test_other.py": '"""S-1/AC-2 elsewhere"""\nassert True\n'})
        self.commit("a test")
        real, ran = spry.run_control, []

        def second_stops(*a, **kw):
            ran.append(1)
            if len(ran) == 2:
                raise KeyboardInterrupt()
            return real(*a, **kw)
        err = io.StringIO()
        with unittest.mock.patch.object(spry, "run_control", second_stops), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(err):
            code = spry.main(["--root", self.root, "falsify", "run", self.plan(both), "--jobs", "1", "--before", "sl-1",
                              "--record", "SL-1"])
        self.assertEqual(code, 130)
        self.assertIn("the 1 control that finished are recorded", err.getvalue())
        with open(self.sidecar, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("| survived — pending: not yet checked at sl-1", text)
        self.assertEqual(spry.falsify_keys(spry.Project(self.root).items["SL-1"]),
                         {spry.control_key("src/loans.py", "    if overdue:")}, "the control it was running has no row")

    def test_a_run_in_pieces_records_each_piece(self):
        """CH-107: `--for` needs `--record` — a piece not kept is lost — and refuses `--replace`."""
        path = self.plan([self.guard("    if count >= 3:", ["S-1/AC-1"]), self.guard("    if overdue:", ["S-1/AC-2"])])
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(spry.main(["--root", self.root, "falsify", "run", path, "--for", "30m"]), 1)
            self.assertEqual(spry.main(["--root", self.root, "falsify", "run", path, "--for", "30m", "--record", "SL-1",
                                        "--replace"]), 1)
        self.assertIn("add --record SL-n", err.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(spry.main(["--root", self.root, "falsify", "run", path, "--for", "30m", "--record", "SL-1"]), 0)
            self.assertEqual(spry.main(["--root", self.root, "falsify", "run", path, "--for", "30m", "--record", "SL-1"]), 0)
        self.assertIn("every control has a row — nothing left to run", out.getvalue())
        with open(self.sidecar, encoding="utf-8") as handle:
            self.assertEqual(handle.read().count("<!-- f:"), 2)

    def gate_config(self, fast, affected="python3 run.py tests/test_limit.py"):
        log = os.path.join(tempfile.mkdtemp(), "ran")
        self.addCleanup(rmtree, os.path.dirname(log))
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        slashed = log.replace(os.sep, "/")  # bash takes `\` as an escape
        config["checks"] = {"fast": [{"name": "lint", "run": fast.replace("LOG", slashed)}]}
        config["tests"]["affected"] = f"{affected} && echo t >> {slashed}"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        with open(self.slice_doc, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.slice_doc, "w", encoding="utf-8") as handle:
            handle.write(text.replace("## Close summary", "## Work order\n\n### Conflict check\n\n"
                                      "- Checked 2026-10-01 against: S-1\n\n## Close summary"))
        return slashed  # what later commands write to, opened as well by `ran`

    def gate(self):
        said = []
        code = spry.gate(spry.Project(self.root), say=said.append)
        return code, said

    def ran(self, log):
        return open(log, encoding="utf-8").read().split() if os.path.exists(log) else []

    def test_gate_skips_checks_and_tests_until_code_changes(self):
        log = self.gate_config("echo f >> LOG")
        self.assertEqual(self.gate()[0], 0)
        self.assertEqual(self.ran(log), ["f", "t"])
        code, said = self.gate()
        self.assertEqual(code, 0)
        self.assertTrue(any("skipped: no code changed" in x for x in said), said)
        with open(self.slice_doc, "a", encoding="utf-8") as handle:
            handle.write("\nA note.\n")
        self.gate()
        self.assertEqual(self.ran(log), ["f", "t"], "a document change runs nothing")
        self.write({"src/loans.py": LOANS_AFTER + "# changed\n"})
        self.gate()
        self.assertEqual(self.ran(log), ["f", "t", "f", "t"], "a code change runs everything")

    def lock_on(self, value=True):
        """`checks.lock` on, with a lock file of the test's own. Returns its path."""
        lock = os.path.join(tempfile.mkdtemp(), "heavy.lock")
        self.addCleanup(rmtree, os.path.dirname(lock))
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config.setdefault("checks", {}).update({"lock": value, "lock_path": lock})
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        return lock

    def hold(self, lock):
        """Another run holds the lock, until the returned call, or the test's end."""
        import fcntl
        handle = open(lock, "w", encoding="utf-8")
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        handle.write(json.dumps({"pid": 4242, "what": "falsify run", "root": "/work/other", "at": time.time() - 125}))
        handle.flush()
        self.addCleanup(handle.close)
        return handle.close

    def gate_until_it_waits(self, free):
        """The gate, with the lock freed 0.3 s after it says it waits — not after it starts, which a busy machine outlasts."""
        said = []

        def say(line):
            said.append(line)
            if "waiting for the lock" in line:
                timer = threading.Timer(0.3, free)
                timer.start()
                self.addCleanup(timer.join)
        return spry.gate(spry.Project(self.root), say=say), said

    @unittest.skipIf(os.name == "nt", "holds the lock with flock")
    @unittest.skipIf(os.environ.get("SPRY_TESTS_POOL"), "timed: run alone after the pool (tests/test_spry.py)")
    def test_a_gate_waits_for_the_lock_and_says_who_holds_it(self):
        log = self.gate_config("echo f >> LOG")
        lock = self.lock_on()
        free = self.hold(lock)
        with unittest.mock.patch.object(spry, "LOCK_POLL", 0.05):
            code, said = self.gate_until_it_waits(free)
        self.assertEqual(code, 0, said)
        waiting = [x for x in said if "waiting for the lock" in x]
        self.assertEqual(len(waiting), 1, "one line, however long the wait")
        self.assertTrue(waiting[0].startswith("– waiting for the lock: falsify run in /work/other (pid 4242) "
                                              "has held it for 2m0"), waiting)
        self.assertLess(said.index(waiting[0]), next(i for i, x in enumerate(said) if "lint" in x), "spry check does not wait")
        self.assertEqual(self.ran(log), ["f", "t"])
        self.assertNotIn("SPRY_LOCK_HELD", os.environ)
        with open(os.path.join(spry.pace_home(spry.Project(self.root)), "steps.jsonl"), encoding="utf-8") as handle:
            step = json.loads(handle.read().strip().split("\n")[-1])
        self.assertGreaterEqual(step["waited"], 0.2)
        self.assertLess(step["seconds"], step["waited"] + 5, "the wait is not the gate's own time")

    @unittest.skipIf(os.name == "nt", "holds the lock with flock")
    def test_a_call_under_a_held_lock_runs_directly(self):
        log = self.gate_config("echo f >> LOG")
        self.hold(self.lock_on())
        with unittest.mock.patch.dict(os.environ, {"SPRY_LOCK_HELD": "1"}):
            code, said = self.gate()
        self.assertEqual(code, 0, said)
        self.assertFalse([x for x in said if "lock" in x], said)
        self.assertEqual(self.ran(log), ["f", "t"])

    def test_the_gate_s_commands_see_that_the_lock_is_held(self):
        log = self.gate_config("echo held=$SPRY_LOCK_HELD >> LOG")
        lock = self.lock_on()
        self.assertEqual(self.gate()[0], 0)
        self.assertEqual(self.ran(log), [f"held={lock}", "t"])
        with open(lock, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "", "nobody holds it after the run")

    def test_the_lock_is_on_unless_turned_off_sized_to_the_machine_and_one_per_clone(self):
        """CH-175: with no `checks.lock`, heavy runs queue for slots sized to the machine, a long run in the first."""
        project = spry.Project(self.root)
        with unittest.mock.patch.object(spry, "machine_slots", return_value=3):
            self.assertEqual(spry.lock_config(project), {"slots": 3, "long": 15.0, "untimed": "long"})
        self.assertEqual([spry.machine_slots(c, m) for c, m in [(2, 4.0), (8, 16.0), (16, 16.0), (16, 64.0), (64, 512.0)]],
                         [1, 2, 2, 4, 4])
        with unittest.mock.patch.object(spry, "machine_memory", return_value=None):
            self.assertEqual(spry.machine_slots(8), 2, "memory unknown: the cores alone")
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({**config, "checks": {"lock": False}}, handle)
        self.assertIsNone(spry.lock_path(spry.Project(self.root)))
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({**config, "checks": {"lock": True}}, handle)
        self.commit("lock")
        other = os.path.join(tempfile.mkdtemp(), "wt")
        self.addCleanup(rmtree, os.path.dirname(other))
        self.git("worktree", "add", "-q", other, "-b", "sl-2")
        here, there = spry.lock_path(spry.Project(self.root)), spry.lock_path(spry.Project(other))
        self.assertEqual(here, there, "every worktree of a clone shares one lock")
        self.assertTrue(here.startswith(tempfile.gettempdir()), here)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({**config, "checks": {"lock": "yes"}}, handle)
        with self.assertRaises(SystemExit):
            spry.lock_path(spry.Project(self.root))

    def test_falsify_run_holds_the_lock(self):
        lock = self.lock_on()
        self.commit("lock")
        with unittest.mock.patch.object(spry, "heavy_lock", wraps=spry.heavy_lock) as taken:
            results = self.run_plan([self.guard("    if count >= 3:", ["S-1/AC-1"])])
        self.assertEqual([r for _e, r, _n in results], ["caught"])
        self.assertEqual(taken.call_args[0][1], "falsify run")
        self.assertTrue(os.path.exists(lock))
        with unittest.mock.patch.object(spry, "heavy_lock", wraps=spry.heavy_lock) as taken:
            self.run_plan([self.guard("    if count >= 3:", ["S-1/AC-1"])], dry=True)
        taken.assert_not_called()

    @unittest.skipIf(os.name == "nt", "holds the lock with flock")
    def test_a_lock_of_two_slots_keeps_one_for_short_runs(self):
        """CH-102: a long run takes only the first slot, so a short one never waits behind it."""
        lock = self.lock_on({"slots": 2, "long": 5})
        project = spry.Project(self.root)
        self.assertEqual(spry.lock_paths(project), [lock, lock + ".2"])
        self.hold(lock)
        said = []
        with spry.heavy_lock(project, "gate", said.append, 60) as waited:
            self.assertEqual(os.environ["SPRY_LOCK_HELD"], lock + ".2", "a short run takes the free slot")
            with open(lock + ".2", encoding="utf-8") as handle:
                self.assertEqual(json.loads(handle.read())["what"], "gate")
        self.assertEqual((round(waited), said), (0, []))
        for seconds, why in [(600, "about 10m00s"), (None, "no usual time yet")]:
            said = []   # the second slot is free, but a long run does not take it: it waits, and the test stops it there
            with self.assertRaises(TimeoutError):
                with unittest.mock.patch.object(spry.time, "sleep", side_effect=TimeoutError):
                    with spry.heavy_lock(project, "falsify run", said.append, seconds):
                        pass
            self.assertEqual([re.sub(r"2m\d\d$", "2m05", x) for x in said],
                             [f"– waiting for the lock: a long run ({why}) takes only the first slot — "
                              "falsify run in /work/other (pid 4242) has held it for 2m05"], said)

    @unittest.skipIf(os.name == "nt", "holds the lock with flock")
    def test_a_run_by_hand_never_timed_can_count_as_short(self):
        """CH-257: `"untimed": "short"` lets a `heavy` run with no usual time take any slot. Off by default, and
        only for a run by hand: a gate of unknown time, or a run by hand known to be long, keeps to the first."""
        def slot(seconds, **how):
            try:
                with unittest.mock.patch.object(spry.time, "sleep", side_effect=TimeoutError):
                    with spry.heavy_lock(spry.Project(self.root), "x", lambda _x: None, seconds, **how):
                        return os.environ["SPRY_LOCK_HELD"]
            except TimeoutError:
                return "waits"
        lock = self.lock_on({"slots": 2, "long": 5})
        self.hold(lock)
        self.assertEqual(slot(None, by_hand=True), "waits", "as before without the setting")
        lock = self.lock_on({"slots": 2, "long": 5, "untimed": "short"})
        self.hold(lock)
        self.assertEqual(slot(None, by_hand=True), lock + ".2")
        self.assertEqual(slot(600, by_hand=True), "waits", "its usual time is known, and long")
        self.assertEqual(slot(None), "waits", "a gate or a falsify run of unknown time")
        with unittest.mock.patch.object(spry, "heavy_lock", wraps=spry.heavy_lock) as taken, \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(spry.heavy_run(spry.Project(self.root), [sys.executable, "-c", "pass"], "new-name"), 0)
        self.assertEqual((taken.call_args[0][3], taken.call_args[1]), (None, {"by_hand": True}))

    def test_a_slot_goes_to_the_run_waiting_longest_that_may_take_it(self):
        """CH-178: slots go in turn. A run already waiting comes first, even for a slot free now; a long one
        waiting may take only the first slot, so a short run arriving after it still takes the second. A
        waiter that stopped polling, or an older spry's that says nothing of the slots it may take, holds
        back no slot it would not take."""
        lock = self.lock_on({"slots": 2, "long": 5})
        project = spry.Project(self.root)
        folder = spry.runs_dir(project)
        os.makedirs(folder, exist_ok=True)
        other, now = os.getppid(), time.time()   # a live process that is not this one

        def waiting(at=None, **more):
            with open(os.path.join(folder, f"{other}.json"), "w", encoding="utf-8") as handle:
                json.dump({"pid": other, "what": "falsify run", "branch": "sl-9-x", "started": now - 60,
                           "at": time.time() if at is None else at, "waiting": "gate in /x", "waiting_since": now - 30,
                           "slots": 2, **more}, handle)

        def takes():
            said = []
            try:
                with unittest.mock.patch.object(spry.time, "sleep", side_effect=TimeoutError):
                    with spry.heavy_lock(project, "gate", said.append, 60) as waited:
                        self.assertEqual(waited, 0.0)
                        return os.environ["SPRY_LOCK_HELD"], said
            except TimeoutError:
                return None, said

        waiting(may_take=2)
        held, said = takes()
        self.assertIsNone(held, "a short run in line comes first, for either slot")
        self.assertTrue(said and said[0].startswith("– waiting for the lock: 2nd in line; "), said)
        waiting(may_take=1)
        self.assertEqual(takes()[0], lock + ".2", "the second slot is not the long run's to take")
        waiting()
        self.assertEqual(takes()[0], lock + ".2", "an older spry's waiter: the first slot only")
        waiting(may_take=2, at=time.time() - 60)
        self.assertEqual(takes()[0], lock, "a waiter that stopped polling loses its place")
        waiting(may_take=2, lock=lock + "-other")
        self.assertEqual(takes(), (lock, []), "CH-231: a run waiting for another lock is not in this line")
        waiting(may_take=2, lock=os.path.realpath(lock))
        self.assertIsNone(takes()[0], "one waiting for this lock still comes first")
        row = {"pid": 1, "waiting": "x", "waiting_since": now, "slots": 2, "may_take": 2, "lock": "/a"}
        ahead = {"pid": 2, "waiting": "x", "waiting_since": now - 9, "at": now, "slots": 2, "lock": "/b"}
        self.assertEqual(spry.queue_place(row, [ahead, row], now)[0], 1, "`runs` counts the same line")
        self.assertEqual(spry.queue_place(row, [{**ahead, "lock": "/a"}, row], now)[0], 2)
        waiting(may_take=1)
        with spry.heavy_lock(project, "gate", lambda _x: None, 60):
            with open(os.path.join(folder, f"{os.getpid()}.json"), encoding="utf-8") as handle:
                self.assertEqual(json.load(handle)["slot"], 2, "the run file says which slot it holds")

    @unittest.skipIf(os.name == "nt", "holds the lock with flock")
    @unittest.skipIf(os.environ.get("SPRY_TESTS_POOL"), "timed: run alone after the pool (tests/test_spry.py)")
    def test_a_gate_of_unknown_time_waits_for_the_first_slot_and_a_short_one_goes_on(self):
        log = self.gate_config("echo f >> LOG")
        lock = self.lock_on({"slots": 2, "long": 5})
        free = self.hold(lock)
        with unittest.mock.patch.object(spry, "LOCK_POLL", 0.05):
            code, said = self.gate_until_it_waits(free)
        self.assertEqual(code, 0, said)
        self.assertTrue(any("a long run (no usual time yet) takes only the first slot" in x for x in said), said)
        rows = [{"command": "gate", "steps": [["spry check", 0.1, True], ["lint", 1.0, True], ["affected tests", 20.0, True]]}]
        with open(os.path.join(self.root, ".spry", "pace", "steps.jsonl"), "a", encoding="utf-8") as handle:
            handle.write("".join(json.dumps(r) + "\n" for r in rows))
        self.hold(lock)
        said = []
        self.assertEqual(spry.gate(spry.Project(self.root), force=True, say=said.append), 0, said)
        self.assertFalse([x for x in said if "waiting for the lock" in x], said)

    def test_the_lock_s_slots_are_checked(self):
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        for bad in [{"slots": 0}, {"slots": 2, "long": "5m"}, {"slots": True}, {"slots": 2, "short": 1}, {"slots": 2, "untimed": "any"}, {"untimed": 1}, 2]:
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({**config, "checks": {"lock": bad}}, handle)
            with self.assertRaises(SystemExit, msg=bad):
                spry.lock_path(spry.Project(self.root))
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({**config, "checks": {"lock": {"slots": 3}}}, handle)
        project = spry.Project(self.root)
        self.assertEqual(spry.lock_config(project), {"slots": 3, "long": None, "untimed": "long"})
        first = spry.lock_path(project)
        self.assertEqual(spry.lock_paths(project), [first, first + ".2", first + ".3"])

    def red_config(self, log, output="FAIL  tests/test_limit.py > nothing"):
        """The affected tests fail with this output, and count their runs as `r`."""
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["affected"] = f"echo r >> {log}; echo '{output}'; false"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)

    def gate_state(self):
        with open(os.path.join(self.root, ".spry", "gate", "last.json"), encoding="utf-8") as handle:
            return json.load(handle)

    def test_a_red_gate_ends_on_a_line_saying_where_its_output_is(self):
        log = self.gate_config("echo f >> LOG")
        self.red_config(log)
        code, said = self.gate()
        self.assertEqual(code, 1)
        self.assertEqual(said[-1], "✗ affected tests — failing: tests/test_limit.py · full output .spry/gate/last.log", said)
        with open(os.path.join(self.root, ".spry", "gate", "last.log"), encoding="utf-8") as handle:
            self.assertIn("FAIL  tests/test_limit.py > nothing", handle.read())
        state = self.gate_state()
        self.assertEqual((state["steps"], state["files"], state["load"]), (["affected tests"], ["tests/test_limit.py"], False))

    def test_a_red_gate_does_not_run_again_on_the_same_code(self):
        log = self.gate_config("echo f >> LOG")
        self.red_config(log)
        self.gate()
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (1, ["f", "r"]), "nothing ran the second time")
        self.assertTrue(any("not run again" in x for x in said) and any("gate --force" in x for x in said), said)
        self.assertTrue(said[-1].startswith("✗ affected tests — failing: tests/test_limit.py"), said)
        self.assertEqual(spry.gate(spry.Project(self.root), force=True, say=lambda *_: None), 1)
        self.assertEqual(self.ran(log), ["f", "r", "f", "r"], "--force runs it all")
        self.write({"src/loans.py": LOANS_AFTER + "# changed\n"})
        self.gate()
        self.assertEqual(self.ran(log)[4:], ["f", "r"], "changed code runs it")
        self.red_config(log, "FAIL  tests/test_limit.py > another")
        self.gate()
        self.assertEqual(self.ran(log)[6:], ["r"], "a changed command runs it too, and `lint`, which passed on this code, does not")

    def test_a_red_gate_from_load_runs_again_on_the_same_code(self):
        log = self.gate_config("echo f >> LOG")
        self.red_config(log, "Error: [vitest-pool]: Failed to start forks worker")
        self.gate()
        self.assertTrue(self.gate_state()["load"])
        self.gate()
        self.assertEqual(self.ran(log), ["f", "r", "r"], "the machine broke it, not the code")

    def test_a_pass_forgets_the_red_before_it_and_a_fast_pass_only_its_own(self):
        log = self.gate_config("echo f >> LOG")
        self.red_config(log)
        self.gate()
        spry.gate(spry.Project(self.root), say=lambda *_: None, fast=True)
        self.assertTrue(os.path.exists(os.path.join(self.root, ".spry", "gate", "last.json")),
                        "fast checks passing say nothing of the tests")
        self.write({"src/loans.py": LOANS_AFTER + "# changed\n"})
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["affected"] = f"echo t >> {log}"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.assertEqual(self.gate()[0], 0)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry", "gate", "last.json")))
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry", "gate", "last.log")))

    def two_failing_fast_checks(self, keep=None):
        log = self.gate_config("echo f >> LOG; echo bad lint; exit 1")
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["checks"]["fast"].append({"name": "types", "run": f"echo y >> {log}; echo bad type; exit 2"})
        if keep:
            config["gate"] = {"keep_going": keep}
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        return log

    def test_every_fast_check_runs_and_the_tests_wait_for_them(self):
        log = self.two_failing_fast_checks()
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (1, ["f", "y"]), "both fast checks ran, the tests did not")
        self.assertTrue(any("tests did not run" in x for x in said), said)
        self.assertEqual(said[-1], "✗ lint, types · full output .spry/gate/last.log")
        self.assertEqual(self.gate_state()["steps"], ["lint", "types"])

    def timed_checks(self, red="copies", **gate):
        """Four fast checks, the slow `lint` listed first; the step log knows every time but `fresh`'s."""
        log = self.gate_config("echo lint >> LOG")
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        names = ["lint", "fresh", "copies", "types"]
        config["checks"]["fast"] = [{"name": n, "run": f"echo {n} >> {log}" + ("; exit 1" if n == red else "")} for n in names]
        config["gate"] = gate
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        os.makedirs(os.path.join(self.root, ".spry", "pace"), exist_ok=True)
        with open(os.path.join(self.root, ".spry", "pace", "steps.jsonl"), "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"command": "gate", "steps": [["lint", 90.0, True], ["copies", 4.0, True],
                                                                  ["types", 20.0, True]]}) + "\n")
        return log

    def test_quick_checks_run_first_and_a_red_one_holds_back_the_slow(self):
        """CH-233: a 4-second check failed after a 2-minute lint, 22 times in three days in one pilot."""
        log = self.timed_checks()
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (1, ["copies", "types", "fresh"]), "every quick check, and one never timed")
        self.assertTrue(any(x.startswith("– lint did not run: over 20s each, and a check above is red (`gate.quick`); "
                                         "`gate --force` runs them all in the order listed") for x in said), said)
        self.assertEqual((self.gate_state()["steps"], self.last_step_line()["held_back"]), (["copies"], ["lint"]))
        log = self.timed_checks(red=None)
        self.assertEqual((self.gate()[0], self.ran(log)), (0, ["copies", "types", "fresh", "lint", "t"]), "green: all of them")
        self.assertNotIn("held_back", self.last_step_line())

    def test_force_runs_every_check_in_the_order_listed(self):
        """CH-235: `types` needs what the slow `build` writes; run first it was red, `build` was held back,
        and no run of the gate could pass."""
        self.gate_config("true")
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        made = os.path.join(self.root, ".spry", "made").replace(os.sep, "/")
        config["checks"]["fast"] = [{"name": "build", "run": f"echo x > {made}"}, {"name": "types", "run": f"test -f {made}"}]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        os.makedirs(os.path.join(self.root, ".spry", "pace"), exist_ok=True)
        with open(os.path.join(self.root, ".spry", "pace", "steps.jsonl"), "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"command": "gate", "steps": [["build", 40.0, True], ["types", 5.0, True]]}) + "\n")
        self.assertEqual(self.gate()[0], 1, "the quick one first, without what it needs")
        said = []
        os.remove(os.path.join(self.root, ".spry", "gate", "last.json"))
        self.assertEqual(spry.gate(spry.Project(self.root), fast=True, say=said.append), 1)
        self.assertTrue(any("`gate --fast --force` runs them all" in x for x in said), said)
        said = []
        self.assertEqual(spry.gate(spry.Project(self.root), force=True, say=said.append), 0, said)
        self.assertEqual([x.split(" ·")[0] for x in said if x.startswith("✓")][1:3], ["✓ build", "✓ types"])

    def test_after_a_red_the_time_left_counts_only_what_will_run(self):
        self.timed_checks()
        notes = []
        with unittest.mock.patch.object(spry, "run_note", lambda **f: notes.append(f)):
            self.gate()
        left = {f["step"]: f["left"] for f in notes if "step" in f}
        self.assertEqual(left["types"], None, "`fresh`, never timed, still runs")
        self.assertIsNone(left["fresh"])
        after = {f["step"]: f["after"] for f in notes if "step" in f}
        self.assertEqual(after["fresh"], 0, "lint's 90 s and the tests are held back")

    def test_quick_is_off_at_0_and_under_another_keep_going(self):
        for gate, ran in [({"quick": 0}, ["lint", "fresh", "copies", "types"]), ({"keep_going": "off"}, ["lint", "fresh", "copies"]),
                          ({"keep_going": "all"}, ["lint", "fresh", "copies", "types", "t"])]:
            log = self.timed_checks(**gate)
            rmtree(os.path.join(self.root, ".spry", "gate"), True)
            self.assertEqual((self.gate()[0], self.ran(log)), (1, ran), gate)
        log = self.timed_checks(quick=None)
        rmtree(os.path.join(self.root, ".spry", "gate"), True)
        self.assertEqual((self.gate()[0], self.ran(log)), (1, ["copies", "types", "fresh"]), "null is the default")
        self.timed_checks(quick="soon")
        with self.assertRaises(SystemExit) as raised:
            self.gate()
        self.assertIn("gate.quick is `soon`", str(raised.exception))

    def test_keep_going_off_stops_at_the_first_failure_and_all_runs_the_tests_too(self):
        log = self.two_failing_fast_checks("off")
        self.assertEqual((self.gate()[0], self.ran(log)), (1, ["f"]))
        log = self.two_failing_fast_checks("all")
        rmtree(os.path.join(self.root, ".spry", "gate"))
        self.assertEqual((self.gate()[0], self.ran(log)), (1, ["f", "y", "t"]))
        self.assertEqual(self.gate_state()["steps"], ["lint", "types"])

    def test_keep_going_takes_only_the_values_it_knows(self):
        self.two_failing_fast_checks("sometimes")
        with self.assertRaises(SystemExit) as raised:
            self.gate()
        self.assertIn("gate.keep_going is `sometimes`", str(raised.exception))

    def test_a_failing_test_step_stops_the_gate_with_no_note_about_checks(self):
        log = self.gate_config("echo f >> LOG")
        self.red_config(log)
        code, said = self.gate()
        self.assertFalse(any("did not run" in x for x in said), said)

    def test_gate_failed_reruns_only_the_files_the_red_gate_named(self):
        log = self.gate_config("echo f >> LOG")
        self.red_config(log, "FAILED tests/test_limit.py::t - boom")
        self.gate()
        code, said = [], []
        said = []
        self.assertEqual(spry.gate(spry.Project(self.root), say=said.append, failed=True), 0, said)
        self.assertEqual(self.ran(log), ["f", "r"], "only the runner ran, not the fast checks or the affected tests")
        self.assertTrue(any("nothing stamped" in x for x in said), said)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry", "green")))
        self.assertEqual(self.gate_state()["cleared"], ["affected tests"], "the record stays, with the step marked cleared")
        self.gate()
        self.assertEqual(self.ran(log)[2:], ["r"], "so the full gate runs the tests, though the code is the same")

    def on_main(self, files, message):
        """The main branch gains a commit on the remote, while sl-1 stays where it was. The rebase spry runs
        commits, so it gets a name, as a person's machine has (CI's has none)."""
        for key in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
            patched = unittest.mock.patch.dict(os.environ, {key: "t@t" if "EMAIL" in key else "t"})
            patched.start()
            self.addCleanup(patched.stop)
        self.git("checkout", "-q", "main")
        self.write(files)
        self.git("add", "--", *files)
        self.git("commit", "-q", "-m", message)
        self.git("push", "-q", "origin", "main")
        self.git("checkout", "-q", "sl-1")

    def test_a_full_gate_and_falsify_run_pull_in_main_when_it_changed_the_slice_s_files(self):
        """CH-176: merging.md step 5's rule, before the run instead of after it: main changed a file the slice
        changes, so the gate rebases first — or stops, the rebase undone, when it conflicts."""
        remote = tempfile.mkdtemp()
        self.addCleanup(rmtree, remote)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
        self.git("remote", "add", "origin", remote)
        self.git("push", "-q", "origin", "main")
        log = self.gate_config("echo f >> LOG")
        self.commit("gate config")
        project, said = spry.Project(self.root), []
        self.assertEqual(spry.pull_main(project, said.append), "")
        self.on_main({"README.md": "about\n"}, "docs")
        self.assertEqual((spry.pull_main(project, said.append), said), ("", []), "main changed none of the slice's files")
        self.on_main({"src/loans.py": "# loans\n" + LOANS_BEFORE}, "a header")
        self.write({"notes.txt": "x"})
        self.git("add", "notes.txt")
        self.assertEqual(spry.pull_main(project, said.append), "")
        self.assertIn("not rebased: the tree has uncommitted changes", said[-1])
        self.git("reset", "-q", "notes.txt")
        os.remove(os.path.join(self.root, "notes.txt"))
        said = []
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(spry.main(["--root", self.root, "gate"]), 0)
        self.assertIn("– rebased onto origin/main first: it changed src/loans.py", out.getvalue())
        self.assertEqual(self.git("merge-base", "origin/main", "HEAD").strip(), self.git("rev-parse", "origin/main").strip())
        self.assertTrue(spry.pace_steps(project)[-1].get("pulled"), "pace tells this rebase from one the merge sent back")
        self.on_main({"src/loans.py": "def lend(count, overdue):\n    return 'no'\n"}, "a clash")
        before = self.git("rev-parse", "HEAD")
        code, said = self.gate_pulling()
        self.assertEqual(code, 1)
        self.assertTrue(said[-1].startswith("✗ main changed src/loans.py, which this branch changes too, and rebasing "
                                            "onto it conflicts in src/loans.py — undone"), said)
        self.assertEqual((self.git("rev-parse", "HEAD"), self.git("status", "--porcelain", "--untracked-files=no")), (before, ""))
        self.assertEqual(self.ran(log), ["f", "t"], "the conflicted gate ran nothing")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(spry.main(["--root", self.root, "gate", "--no-pull", "--force"]), 0)
        self.assertNotIn("rebas", out.getvalue(), "--no-pull tests this exact commit (merging.md step 1)")
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        plan = self.plan([self.guard("    if count >= 3:", ["S-1/AC-1"])])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(spry.main(["--root", self.root, "falsify", "run", plan]), 1)
        self.assertIn("rebasing onto it conflicts", out.getvalue())

    def test_a_rebase_that_fails_for_another_reason_than_a_conflict_is_undone_and_the_run_goes_on(self):
        """CH-176: an untracked file in the way of main's own is no conflict to resolve: say it, and go on."""
        remote = tempfile.mkdtemp()
        self.addCleanup(rmtree, remote)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
        self.git("remote", "add", "origin", remote)
        self.git("push", "-q", "origin", "main")
        self.on_main({"src/loans.py": "# loans\n" + LOANS_BEFORE, "notes.txt": "main's\n"}, "a header and notes")
        self.write({"notes.txt": "mine, untracked\n"})
        before, said = self.git("rev-parse", "HEAD"), []
        self.assertEqual(spry.pull_main(spry.Project(self.root), said.append), "")
        self.assertTrue(said[-1].startswith("– main changed src/loans.py, which this branch changes too — not rebased ("),
                        said)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        with open(os.path.join(self.root, "notes.txt"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "mine, untracked\n", "nothing of the person's is touched")
        self.assertFalse(os.path.isdir(os.path.join(self.root, ".git", "rebase-merge")), "no rebase left half done")

    def gate_pulling(self):
        said = []
        return spry.gate(spry.Project(self.root), say=said.append, pull=True), said

    def test_gate_failed_that_fails_keeps_the_red_for_the_next_one(self):
        log = self.gate_config("echo f >> LOG")
        self.red_config(log, "FAILED tests/test_limit.py::t - boom")
        self.gate()
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["falsify"]["runners"][0]["command"] = "echo 'FAILED {files}::t'; false"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        said = []
        self.assertEqual(spry.gate(spry.Project(self.root), say=said.append, failed=True), 1)
        self.assertEqual(said[-1], "✗ affected tests — failing: tests/test_limit.py · full output .spry/gate/last.log, "
                                   "the first red's .spry/gate/first.log", said)
        self.assertEqual(self.gate_state()["steps"], ["affected tests"])
        # CH-177: the rerun failed another way; the output that started it is kept until a full green
        with open(os.path.join(self.root, ".spry", "gate", "first.log"), encoding="utf-8") as handle:
            self.assertIn("boom", handle.read())
        with open(os.path.join(self.root, ".spry", "gate", "last.log"), encoding="utf-8") as handle:
            self.assertNotIn("boom", handle.read())
        spry.clear_gate_failure(spry.Project(self.root), {"lint"})
        self.assertTrue(os.path.exists(os.path.join(self.root, ".spry", "gate", "first.log")), "a fast green keeps it")
        self.git("checkout", "-q", "-b", "sl-2")
        self.assertFalse(spry.first_red_kept(spry.Project(self.root)), "another branch's first red is not named")
        spry.record_gate_failure(spry.Project(self.root), [("lint", "lint", "E1 bad")], "x", True, re.compile("^$"))
        with open(os.path.join(self.root, ".spry", "gate", "first.log"), encoding="utf-8") as handle:
            self.assertIn("on sl-2", handle.read(), "the next branch's first red replaces it")
        spry.clear_gate_failure(spry.Project(self.root))
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry", "gate", "first.log")), "a full green drops it")

    def test_gate_failed_says_why_it_has_nothing_to_run(self):
        said = []
        self.assertEqual(spry.gate(spry.Project(self.root), say=said.append, failed=True), 1)
        self.assertTrue(any("no red gate" in x for x in said), said)
        log = self.gate_config("echo f >> LOG; echo bad; exit 1")
        self.gate()
        said = []
        self.assertEqual(spry.gate(spry.Project(self.root), say=said.append, failed=True), 1)
        self.assertTrue(any("named no test file" in x for x in said), said)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(spry.main(["--root", self.root, "gate", "--failed"]), 1)

    def test_gate_failed_is_no_pass_when_a_named_file_is_missing(self):
        log = self.gate_config("echo f >> LOG")
        self.red_config(log, "FAILED tests/test_limit.py::t\nFAILED tests/test_gone.py::t")
        self.gate()
        said = []
        self.assertEqual(spry.gate(spry.Project(self.root), say=said.append, failed=True), 1, said)
        self.assertTrue(any("tests/test_gone.py" in x for x in said), said)
        self.assertEqual(self.gate_state().get("cleared", []), [], "a run that missed a file clears nothing")
        self.assertEqual(self.gate()[0], 1)
        self.assertEqual(self.ran(log), ["f", "r"], "the red still stands for the full gate")

    def test_gate_failed_does_not_clear_a_check_that_is_still_red(self):
        log = self.two_failing_fast_checks("all")
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["checks"]["fast"] = config["checks"]["fast"][:1]
        config["tests"]["affected"] = f"echo r >> {log}; echo 'FAILED tests/test_limit.py::t'; false"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.gate()
        self.assertEqual(self.gate_state()["steps"], ["lint", "affected tests"])
        said = []
        self.assertEqual(spry.gate(spry.Project(self.root), say=said.append, failed=True), 1, said)
        self.assertTrue(any("lint is still red" in x for x in said), said)
        code, said = self.gate()
        self.assertEqual(code, 1)
        self.assertTrue(said[-1].startswith("✗ lint"), said)
        self.assertNotIn("affected tests", said[-1])

    def test_a_failed_gate_failed_leaves_the_record_as_the_red_gate_made_it(self):
        log = self.gate_config("echo f >> LOG")
        self.red_config(log, "FAILED tests/test_limit.py::t - boom")
        self.gate()
        before = self.gate_state()
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["falsify"]["runners"][0]["command"] = "echo 'FAILED {files}::t'; false"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.write({"src/loans.py": LOANS_AFTER + "# changed\n"})
        spry.gate(spry.Project(self.root), say=lambda *_: None, failed=True)
        after = self.gate_state()
        self.assertEqual((after["code"], after["steps"], after["commands"]), (before["code"], before["steps"], before["commands"]))

    def test_the_machine_is_told_from_the_code_by_a_list_a_project_can_replace(self):
        log = self.gate_config("echo f >> LOG")
        self.red_config(log, "connect ECONNREFUSED 127.0.0.1:5432")
        self.gate()
        self.assertTrue(self.gate_state()["load"], "a service that was down is not the code")
        self.gate()
        self.assertEqual(self.ran(log), ["f", "r", "r"])
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["load_when"] = "my own worker message"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        rmtree(os.path.join(self.root, ".spry", "gate"))
        self.gate()
        self.assertFalse(self.gate_state()["load"], "load_when replaces the built-in list")

    def test_pace_does_not_count_a_red_gate_that_was_not_run_again_as_another_failure(self):
        gates = [{"fast": False, "ok": False}, {"fast": False, "ok": False, "skipped": "failed"},
                 {"fast": False, "ok": True, "skipped": "stamp"}]
        self.assertEqual(len(spry.pace_full_gates({"gates": gates})), 2)

    def test_failing_files_works_out_the_file_unittest_does_not_print(self):
        rule = "=" * 70 + "\n"
        cases = {"FAIL: test_a (tests.test_limit.Loans.test_a)": "tests/test_limit.py",
                 "FAIL: test_a (test_limit.Loans)": "test_limit.py",                               # before 3.11
                 "FAIL: test_a (tests.test_limit.loans.test_a)": "tests/test_limit.py",            # a lower-case class
                 "ERROR: test_a (test_limit.Loans.test_a) (n=1)": "test_limit.py",                 # a subtest
                 "FAIL: test_a (test_limit.Loans.test_a) [a (b) c]": "test_limit.py",
                 "ERROR: setUpClass (pkg.limit_test.Loans)": "pkg/limit_test.py",
                 "ERROR: setUpModule (tests.test_limit)": "tests/test_limit.py",
                 "UNEXPECTED SUCCESS: test_a (test_limit.Loans.test_a)": "test_limit.py",
                 "ERROR: tests.test_limit (unittest.loader._FailedTest.tests.test_limit)": "tests/test_limit.py"}
        for line, file in cases.items():
            with self.subTest(line):
                out = f"{rule}{line}\n{'-' * 70}\nFAILED (errors=1, skipped=2)\n"
                self.assertEqual(spry.failing_files(out), [file])
                self.assertEqual(spry.failing_files(out, printed=True), [])
        one = f"{rule}FAIL: test_a (test_limit.Loans.test_a)\n"
        both = one + f"{rule}ERROR: setUpModule (test_other)\nFAILED (failures=1, errors=1)\n"
        self.assertEqual(spry.failing_files(both), ["test_limit.py", "test_other.py"])
        self.assertEqual(spry.failing_files(one + "FAILED (failures=1)\n" + one + "FAILED (failures=1)\n"), ["test_limit.py"],
                         "two runs, one file")
        for why, out in {"one more failed than is named": one + "FAILED (failures=1, unexpected successes=1)\n",
                         "one has no module": one + f"{rule}FAIL: test_a (__main__.Loans.test_a)\nFAILED (failures=2)\n",
                         "one is in no form known": one + f"{rule}ERROR: something else\nFAILED (failures=1, errors=1)\n",
                         "the run did not finish": one, "no failure": "ERROR: test_a (test_limit.Loans.test_a)\nOK\n"}.items():
            self.assertEqual(spry.failing_files(out), [], why)
        tasks = "".join(f"api:test: {line}\n" for line in (one + "FAILED (failures=1)").split("\n"))
        self.assertEqual(spry.failing_files(tasks, {"api": "apps/api"}), ["apps/api/test_limit.py"])

    def test_what_unittest_itself_prints_names_the_file(self):
        self.write({"tests/test_red.py": "import unittest\n\n\nclass Red(unittest.TestCase):\n    def test_a(self):\n"
                                         "        self.assertEqual(1, 2)\n",
                    "tests/test_worse.py": "import unittest\n\n\ndef setUpModule():\n    raise ValueError\n\n\n"
                                           "class worse(unittest.TestCase):\n    def test_b(self):\n        pass\n"})
        done = subprocess.run([sys.executable, "-m", "unittest", "tests/test_red.py", "tests/test_worse.py"], cwd=self.root,
                              capture_output=True, text=True)
        self.assertEqual(sorted(spry.failing_files(done.stderr)), ["tests/test_red.py", "tests/test_worse.py"], done.stderr)
        for args in (["discover", "-s", "tests", "-p", "test_red.py"], ["tests/test_red.py"]):
            done = subprocess.run([sys.executable, "-m", "unittest", *args], cwd=self.root, capture_output=True, text=True)
            self.assertEqual([os.path.basename(f) for f in spry.failing_files(done.stderr)], ["test_red.py"], done.stderr)

    def test_failing_files_reads_what_vitest_jest_and_pytest_print(self):
        out = ("\x1b[41m FAIL \x1b[49m unit src/routes/users.test.ts > inviting > refuses\n"
               "@connect/web:test: FAIL  src/a.spec.tsx\nFAILED tests/test_x.py::test_a - boom\n"
               "FAIL  src/routes/users.test.ts > again\nFAIL  |integration| src/send.integration.test.ts > sends > S-1/AC-1 x\n"
               "Tests  3 failed\n")
        self.assertEqual(spry.failing_files(out), ["src/routes/users.test.ts", "src/a.spec.tsx", "tests/test_x.py",
                                                   "src/send.integration.test.ts"])
        self.assertEqual(spry.failing_files("ERROR tests/test_y.py - ImportError\nFAIL  src\\win.test.ts > x\n"),
                         ["tests/test_y.py", "src/win.test.ts"], "a test that would not load, and a Windows path")
        self.assertEqual(spry.failing_files("all fine\nFAIL\tgithub.com/x/pkg\t0.1s\n--- FAIL: TestX (0.00s)\nFAIL: test_y (m.C)\n"), [])
        self.assertEqual(spry.gate_pointer(["affected tests"], list("abcde")),
                         "✗ affected tests — failing: a, b, c (+2 more) · full output .spry/gate/last.log")

    def test_a_green_stamp_counts_in_every_worktree_of_the_clone(self):
        """#92, #95: gated green at close in one worktree, the merge's gate in another ran every test
        again on the same code."""
        log = self.gate_config("echo f >> LOG")
        self.commit("config")
        self.assertEqual(self.gate()[0], 0)
        self.assertEqual(self.ran(log), ["f", "t"])
        other = os.path.join(tempfile.mkdtemp(), "merge")
        self.addCleanup(rmtree, os.path.dirname(other))
        self.git("worktree", "add", "-q", "--detach", other)
        said = []
        self.assertEqual(spry.gate(spry.Project(other), say=said.append), 0)
        self.assertEqual(self.ran(log), ["f", "t"], "the same code, gated in another worktree: nothing runs again")
        self.assertTrue(any("skipped: no code changed since it passed" in x for x in said), said)
        with open(os.path.join(other, "src", "new.py"), "w", encoding="utf-8") as handle:
            handle.write("x = 1\n")
        spry.gate(spry.Project(other), say=lambda *_: None)
        self.assertEqual(self.ran(log), ["f", "t", "f", "t"], "different code there runs everything")
        os.remove(os.path.join(other, "src", "new.py"))
        self.write({"src/loans.py": LOANS_AFTER + "# moved on\n"})
        self.gate()
        self.assertEqual(self.ran(log)[4:], ["f", "t"])
        os.remove(os.path.join(self.root, "src", "loans.py"))
        self.git("checkout", "-q", "--", "src/loans.py")
        self.gate()
        self.assertEqual(self.ran(log)[6:], [], "back on code that passed before: the stamp of it still counts")

    def test_gate_fast_runs_no_tests_and_stamps_nothing(self):
        log = self.gate_config("echo f >> LOG")
        said = []
        self.assertEqual(spry.gate(spry.Project(self.root), say=said.append, fast=True), 0)
        self.assertEqual(self.ran(log), ["f"], "fast checks only")
        self.assertTrue(any("tests not run" in x for x in said), said)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry", "green")), "never stamped green")
        self.gate()
        self.assertEqual(self.ran(log), ["f", "t"], "the full gate runs what the fast one did not")
        spry.gate(spry.Project(self.root), say=lambda *_: None, fast=True)
        self.assertEqual(self.ran(log), ["f", "t"], "green already covers the fast checks")

    def test_gate_fast_from_the_command_line_and_its_failure(self):
        log = self.gate_config("echo f >> LOG && exit 3", affected="<affected tests command>")
        with contextlib.redirect_stdout(io.StringIO()):
            code = spry.main(["--root", self.root, "gate", "--fast"])
        self.assertEqual(code, 1, "a failing fast check fails, and an unset tests.affected is no matter")
        self.assertEqual(self.ran(log), ["f"])

    def test_gate_skips_a_documents_only_branch_after_a_rebase(self):
        remote = os.path.join(tempfile.mkdtemp(), "remote.git")
        self.addCleanup(rmtree, os.path.dirname(remote))
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
        self.git("remote", "add", "origin", remote)
        self.git("push", "-q", "origin", "sl-1:main")
        self.git("checkout", "-q", "-b", "other", "sl-1")
        self.write({"src/loans.py": LOANS_AFTER + "# another merge\n"})
        self.commit("code")
        self.git("checkout", "-q", "-b", "docs", "sl-1")
        log = self.gate_config("echo f >> LOG")
        self.commit("docs")
        self.git("push", "-q", "origin", "other:main")
        self.git("fetch", "-q", "origin")
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (0, []), "main moved on with code: not the branch's")
        self.git("rebase", "-q", "origin/main")
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (0, []), said)
        self.assertTrue(any("skipped: only documents changed since origin/main" in x for x in said), said)
        self.assertEqual(spry.gate(spry.Project(self.root), force=True, say=lambda *_: None), 0)
        self.assertEqual(self.ran(log), ["f", "t"], "--force runs everything")
        os.remove(os.path.join(self.root, ".spry", "green"))
        self.git("mv", "tests/test_overdue.py", "tests/test_overdue.md")
        self.gate()
        self.assertEqual(self.ran(log), ["f", "t", "f"], "a test renamed to a document is a test removed: tests-only")
        self.git("mv", "tests/test_overdue.md", "tests/test_overdue.py")
        self.write({"src/new.py": "x = 1\n"})
        self.gate()
        self.assertEqual(self.ran(log), ["f", "t", "f"] + ["f", "t"], "an untracked code file runs everything")
        os.remove(os.path.join(self.root, "src/new.py"))
        self.write({"src/loans.py": LOANS_AFTER + "# dirty\n"})
        self.gate()
        self.assertEqual(self.ran(log), ["f", "t", "f"] + ["f", "t"] * 2, "a dirty code file runs everything")
        self.commit("code on the branch")
        os.remove(os.path.join(self.root, ".spry", "green"))
        self.gate()
        self.assertEqual(self.ran(log), ["f", "t", "f"] + ["f", "t"] * 3, "a committed code change runs everything")

    def test_a_generated_file_edited_by_hand_turns_the_full_gate_red(self):
        """`checks.generate`: a branch that changes a file a command writes has the full gate run it."""
        self.origin_main()
        log = self.gate_config("true")
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["checks"]["generate"] = [{"name": "docs", "files": ["docs/gen/**"], "run": "python3 gen.py"}]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.write({"gen.py": "import os\nos.makedirs('docs/gen', exist_ok=True)\nopen('docs/gen/api.md', 'w').write('# written\\n')\n"})
        self.commit("the generator")
        self.git("push", "-q", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")
        self.write({"docs/gen/api.md": "# edited by hand\n"})
        self.commit("a hand edit")
        code, said = self.gate()
        self.assertEqual(code, 1, said)
        self.assertTrue(any("generated: docs" in x and "✗" in x for x in said), said)
        self.assertIn("docs/gen/api.md", "\n".join(said))
        self.assertEqual(self.ran(log), [], "a document alone: the generator runs, never the tests")
        self.commit("what the generator writes")
        code, said = self.gate()
        self.assertEqual(code, 0, said)
        self.assertFalse(spry.gate(spry.Project(self.root), fast=True, say=lambda *_: None),
                         "the fast gate never runs it")

    def origin_main(self):
        remote = os.path.join(tempfile.mkdtemp(), "remote.git")
        self.addCleanup(rmtree, os.path.dirname(remote))
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
        self.git("remote", "add", "origin", remote)
        self.git("push", "-q", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin")

    def config_tests_only(self, log):
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["always"] = [{"name": "words", "run": f"echo a >> {log}"}]
        config["falsify"]["runners"][0]["command"] += f" && echo c >> {log}"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)

    def test_gate_runs_only_the_changed_tests_when_the_branch_changed_only_tests(self):
        log = self.gate_config("echo f >> LOG")
        self.config_tests_only(log)
        self.commit("config")
        self.origin_main()
        self.git("checkout", "-q", "-b", "steadier")
        self.write({"tests/test_limit.py": TEST_LIMIT + "# steadier\n"})
        self.commit("a steadier test")
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (0, ["f", "c", "a"]), said)
        self.assertTrue(any("tests-only: the branch changes only test files since origin/main" in x for x in said), said)
        with open(os.path.join(self.root, ".spry", "green"), encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["mode"], "tests-only", "the stamp says what it vouches for")
        fork = subprocess.run(["git", "-C", self.root, "merge-base", "origin/main", "HEAD"], capture_output=True, text=True).stdout
        self.assertEqual(spry.pace_steps(spry.Project(self.root))[-1]["base"], fork.strip()[:12],
                         "2a: the fork point, so pace tells a gate after a rebase apart")
        self.gate()
        self.assertEqual(self.ran(log), ["f", "c", "a"], "stamped: nothing runs again")
        said = []
        self.assertEqual(spry.gate(spry.Project(self.root), say=said.append, full=True), 0)
        self.assertEqual(self.ran(log), ["f", "c", "a", "t"], "--full runs the affected tests past a tests-only stamp")
        self.assertFalse(any("tests-only" in x for x in said), said)
        self.git("rm", "-q", "tests/test_overdue.py")
        self.git("commit", "-q", "-m", "a test removed")
        self.gate()
        self.assertEqual(self.ran(log)[4:], ["f", "c", "a"], "a removed test file is not run; the changed one still is")
        self.write({"src/loans.py": LOANS_AFTER + "# changed\n"})
        self.gate()
        self.assertEqual(self.ran(log)[7:], ["f", "t", "a"], "a source change runs the affected tests")

    def test_gate_takes_the_long_way_when_another_file_mentions_a_changed_test(self):
        log = self.gate_config("echo f >> LOG")
        self.config_tests_only(log)
        self.write({"tests/shared.py": "from test_limit import lend\n"})
        self.commit("a helper that imports a test file")
        self.origin_main()
        self.git("checkout", "-q", "-b", "steadier")
        self.write({"tests/test_limit.py": TEST_LIMIT + "# steadier\n"})
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (0, ["f", "t", "a"]), said)
        self.assertTrue(any("tests/shared.py mentions tests/test_limit.py" in x for x in said), said)
        with open(os.path.join(self.root, ".spry", "green"), encoding="utf-8") as handle:
            self.assertNotIn("mode", json.load(handle))

    def test_gate_takes_the_long_way_when_no_runner_takes_a_changed_test(self):
        log = self.gate_config("echo f >> LOG")
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["falsify"]["runners"][0]["match"] = ["other/**"]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.commit("config")
        self.origin_main()
        self.git("checkout", "-q", "-b", "steadier")
        self.write({"tests/test_limit.py": TEST_LIMIT + "# steadier\n"})
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (0, ["f", "t"]), said)
        self.assertTrue(any("no falsify runner matches tests/test_limit.py" in x for x in said), said)

    def test_gate_takes_the_long_way_for_a_test_file_not_named_as_one(self):
        log = self.gate_config("echo f >> LOG")
        self.config_tests_only(log)
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["match"] = ["tests/**"]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.commit("config")
        self.origin_main()
        self.git("checkout", "-q", "-b", "fixture")
        self.write({"tests/conftest.py": "LIMIT = 3\n"})
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (0, ["f", "t", "a"]), said)
        self.assertTrue(any("tests/conftest.py is not named as a test file" in x for x in said), said)

    def test_gate_tests_only_takes_an_uncommitted_test_and_always_waits_for_tests(self):
        log = self.gate_config("echo f >> LOG")
        self.config_tests_only(log)
        self.commit("config")
        self.origin_main()
        self.git("checkout", "-q", "-b", "new-test")
        self.write({"tests/test_more.py": TEST_LIMIT})
        spry.gate(spry.Project(self.root), say=lambda *_: None, fast=True)
        self.assertEqual(self.ran(log), ["f"], "--fast runs no tests, so not tests.always either")
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (0, ["f", "c", "a"]), said)
        self.write({"tests/test_more.py": TEST_LIMIT + "# again\n"})
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["always"] = ["exit 4"]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.assertEqual(self.gate()[0], 1, "a failing tests.always fails the gate")
        config["tests"]["always"] = ["<banned words>"]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        with self.assertRaises(SystemExit):
            self.gate()

    def test_gate_runs_everything_when_it_cannot_find_the_main_branch(self):
        log = self.gate_config("echo f >> LOG")
        self.git("checkout", "-q", "-b", "docs", "sl-1")
        self.commit("docs")
        self.gate()
        self.assertEqual(self.ran(log), ["f", "t"], "no origin/main: unsure, so it runs")

    def test_gate_stops_at_the_first_failure(self):
        log = self.gate_config("echo f >> LOG && exit 3")
        code, said = self.gate()
        self.assertEqual(code, 1)
        self.assertEqual(self.ran(log), ["f"], "tests never ran after lint failed")
        self.assertIn("✗ lint", " ".join(said))
        code, _ = self.gate()
        self.assertEqual((code, self.ran(log)), (1, ["f"]), "the same red on the same code is shown, not run again")
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry", "green")), "a failure is never stamped green")
        spry.gate(spry.Project(self.root), force=True, say=lambda *_: None)
        self.assertEqual(self.ran(log), ["f", "f"], "--force runs it again")

    def test_gate_retries_a_timeout_quietly_but_never_a_real_failure(self):
        flag = os.path.join(self.root, "busy").replace(os.sep, "/")  # bash takes `\` as an escape
        retry = "python3 run.py tests/test_limit.py"
        flaky = f"if [ -f {flag} ]; then rm {flag}; echo 'Test timed out in 5000ms'; exit 1; fi; {retry}"
        log = self.gate_config("true", affected=flaky)
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["tests"]["retry"] = f"{retry} && echo r >> {log}"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        open(flag, "w", encoding="utf-8").close()
        code, said = self.gate()
        self.assertEqual(code, 0, said)
        self.assertEqual(self.ran(log), ["r"], "the quiet retry ran, once")
        with open(os.path.join(self.root, ".spry", "pace", "steps.jsonl"), encoding="utf-8") as handle:
            line = [json.loads(x) for x in handle][-1]
        self.assertTrue(line["retried"])
        self.assertGreaterEqual(line["retry_lost"], 0, "the first attempt's seconds stand in the step log")
        self.write({"src/loans.py": "broken(\n"})
        code, said = self.gate()
        self.assertEqual(code, 1)
        self.assertFalse(any("quiet retry" in x for x in said), "an assertion or syntax error is not retried")

    def quiet_retry_config(self, first: str, retry: str):
        """The affected tests print `first` and fail; `tests.retry` prints `retry` and passes, counting
        its runs as `r`. Returns the log."""
        log = self.gate_config("true")
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        utf8 = "import sys\nsys.stdout.reconfigure(encoding='utf-8')\n"   # Windows' console encoding has no ✓
        self.write({"aff.py": f"{utf8}print({first!r})\nsys.exit(1)\n",
                    "quiet.py": f"{utf8}open({log!r}, 'a').write('r\\n')\nprint({retry!r})\n"})
        config["tests"].update({"affected": "python3 aff.py", "retry": "python3 quiet.py"})
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        return log

    def test_a_quiet_retry_clears_a_red_whose_runner_prints_no_file(self):
        failed = "=" * 70 + "\nERROR: test_a (tests.test_limit.Loans.test_a)\nTimeoutError: Test timed out in 5000ms\nFAILED (errors=1)"
        log = self.quiet_retry_config(failed, "Ran 3 tests in 0.1s\n\nOK")
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (0, ["r"]), said)

    def test_a_quiet_retry_that_never_ran_the_failed_file_stays_red(self):
        failed = " FAIL  tests/test_limit.py > refuses a fourth\nTest timed out in 5000ms"
        log = self.quiet_retry_config(failed, " ✓ tests/test_other.py (3 tests) 12ms")
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (1, ["r"]), "the retry ran, passed, and ran other tests: still red")
        self.assertTrue(any("never ran what failed the first time: tests/test_limit.py" in x for x in said), said)
        self.assertEqual(self.last_step_line()["retry_missed"], ["tests/test_limit.py"])
        self.assertIn("tests/test_limit.py", spry.gate_failure(spry.Project(self.root))["files"],
                      "`gate --failed` reruns the file the retry left out")
        self.quiet_retry_config(failed, " ✓ tests/test_limit.py (3 tests) 12ms")
        code = spry.gate(spry.Project(self.root), force=True, say=lambda *_: None)
        self.assertEqual(code, 0, "a retry that ran the failed file again, and passed, is green")

    def test_a_timeout_s_words_in_a_passing_test_s_name_are_not_load(self):
        log = self.quiet_retry_config(" ✓ src/timeout.test.ts (5 tests) 31ms\n"
                                      "   ✓ [S-133/AC-1] will not send a time outside 1 to 480 minutes 371ms\n"
                                      " FAIL  tests/test_limit.py > refuses a fourth", "")
        code, said = self.gate()
        self.assertEqual((code, self.ran(log)), (1, []), "an assertion failure beside a passing timeout.test.ts is not retried")
        self.assertFalse(spry.gate_failure(spry.Project(self.root))["load"], "nor counted as load")

    def retry_files_config(self, summary="Test Files  1 failed | 1 passed (2)"):
        """`tests.retry_files` on; the affected tests print a vitest red naming tests/test_limit.py and
        count their runs as `r`. Returns the log."""
        log = self.gate_config("true")
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        self.write({"aff.py": f"import sys\nopen({log!r}, 'a').write('r\\n')\n"
                              f"print(' FAIL  tests/test_limit.py > refuses a fourth')\nprint(' {summary}')\nsys.exit(1)\n"})
        config["tests"].update({"affected": "python3 aff.py", "retry_files": True})
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        return log

    def last_step_line(self):
        with open(os.path.join(self.root, ".spry", "pace", "steps.jsonl"), encoding="utf-8") as handle:
            return [json.loads(x) for x in handle][-1]

    def test_retry_files_reruns_only_the_failed_file_and_a_flaky_one_passes(self):
        log = self.retry_files_config()
        code, said = self.gate()
        self.assertEqual(code, 0, said)
        self.assertEqual(self.ran(log), ["r"], "the affected tests ran once; only the failed file ran again")
        self.assertTrue(any("once more, only that one: tests/test_limit.py" in x for x in said), said)
        line = self.last_step_line()
        self.assertEqual(line["rescued"], ["tests/test_limit.py"])
        self.assertIn("rerun", line)
        self.assertNotIn("retried", line, "today's retry did not run")
        self.assertTrue(os.path.exists(os.path.join(self.root, ".spry", "green")), "the gate stamps as after a retry")

    def test_retry_files_never_turns_a_real_failure_green(self):
        self.retry_files_config()
        self.write({"src/loans.py": LOANS_BEFORE})   # test_limit fails for real
        code, said = self.gate()
        self.assertEqual(code, 1, said)
        self.assertNotIn("rescued", self.last_step_line())
        self.assertEqual(self.gate_state()["files"], ["tests/test_limit.py"], "the file still failing is named")
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry", "green")))

    def test_a_step_s_related_tests_rerun_only_the_failed_file_too(self):
        """CH-232: a step's commit reran its whole related run for one flaky file."""
        log, said = self.retry_files_config(), []
        self.write({"bin/vitest": "#!/bin/sh\nexec python3 aff.py\n"})
        os.chmod(os.path.join(self.root, "bin", "vitest"), 0o755)
        path = os.path.join(self.root, "bin") + os.pathsep + os.environ["PATH"]
        on_path = unittest.mock.patch.dict(os.environ, {"PATH": path})
        on_path.start()
        self.addCleanup(on_path.stop)
        related = lambda: spry.gate(spry.Project(self.root), say=said.append, fast=True, related="vitest related --run src/loans.py")
        self.assertEqual(related(), 0, said)
        self.assertEqual(self.ran(log), ["r"], "the related tests ran once; only the failed file ran again")
        self.assertTrue(any(x.startswith("✓ related tests, the failed files again") for x in said), said)
        self.assertEqual(self.last_step_line()["rescued"], ["tests/test_limit.py"], "pace names it as flaky")
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry", "green")), "a fast gate stamps nothing")
        self.write({"src/loans.py": LOANS_BEFORE})   # now it fails for real
        said.clear()
        self.assertEqual(related(), 1, said)
        self.assertNotIn("rescued", self.last_step_line())
        self.assertEqual(self.gate_state()["files"], ["tests/test_limit.py"])
        self.assertTrue(said[-1].startswith("✗ related tests — failing: tests/test_limit.py"), said)

    def test_a_related_command_that_is_a_script_is_never_rescued(self):
        """CH-234: one that runs the tests once a package says nothing of a run that died; the rest add up."""
        log, said = self.retry_files_config(), []
        code = spry.gate(spry.Project(self.root), say=said.append, fast=True, related="python3 aff.py")
        self.assertEqual((code, self.ran(log)), (1, ["r"]), said)
        self.assertTrue(any("one run of the test runner itself" in x for x in said), said)
        self.assertFalse({"rerun", "rescued"} & set(self.last_step_line()))

    def test_a_red_run_that_prints_its_load_split_is_reported_and_kept(self):
        """CH-230 (#166): the split's loop took the name of the pattern that tells load from code, and the
        red gate crashed — nothing in `last.json`, no step-log line."""
        self.retry_files_config(summary="Test Files  2 failed | 1 passed (3)\\n   Duration  10.00s (transform 0ms, "
                                        "setup 0ms, import 8.00s, tests 2.00s)")
        code, said = self.gate()
        self.assertEqual(code, 1, said)
        self.assertEqual((self.gate_state()["files"], self.gate_state()["load"]), (["tests/test_limit.py"], False))
        line = self.last_step_line()
        self.assertEqual((line["ok"], line["load"]), (False, {"": [8.0, 2.0]}))
        self.assertTrue(said[-1].startswith("✗ affected tests — failing: tests/test_limit.py"), said)

    def test_retry_files_takes_today_s_path_when_the_run_may_not_have_finished(self):
        self.retry_files_config(summary="Test Files  2 failed | 1 passed (3)")
        code, said = self.gate()
        self.assertEqual(code, 1, said)
        self.assertTrue(any("not only the failed files again: the summaries count 2 failed test files and the "
                            "output names 1" in x for x in said), said)
        self.assertNotIn("rerun", self.last_step_line())

    def test_gate_logs_the_files_the_affected_tests_ran(self):
        """CH-103: the step-log line names the files the runner picked, with their seconds; nothing is printed."""
        self.gate_config("true", affected="printf ' ✓ src/a.test.ts (3 tests) 1200ms\\n PASS  src/b.test.js\\n'")
        code, said = self.gate()
        self.assertEqual(code, 0, said)
        with open(os.path.join(self.root, ".spry", "pace", "steps.jsonl"), encoding="utf-8") as handle:
            line = [json.loads(x) for x in handle][-1]
        self.assertEqual(line["picked"], {"affected tests": {"n": 2, "top": [["src/a.test.ts", 1.2], ["src/b.test.js", None]]}})
        self.assertFalse(any("src/a.test.ts" in x for x in said), "the files go to the log, not to the agent")

    def test_gate_logs_what_the_affected_tests_spent_loading(self):
        """CH-219: the first run's loading against its testing, by package; a run turbo replayed counts for nothing."""
        self.gate_config("true", affected="printf '"
                         "@p/cli:test: cache miss, executing 1\\n"
                         "@p/cli:test:    Duration  10.00s (transform 1.00s, setup 0ms, import 80.00s, tests 20.00s, environment 0ms)\\n"
                         "@p/ui:test: cache hit, replaying logs 2\\n"
                         "@p/ui:test:    Duration  9.00s (transform 1.00s, setup 0ms, import 8.00s, tests 1.00s, environment 0ms)\\n"
                         "'")
        code, said = self.gate()
        self.assertEqual(code, 0, said)
        self.assertEqual(self.last_step_line()["load"], {"@p/cli": [8.0, 2.0]})

    def test_a_cold_falsify_run_adds_up_what_it_spent_loading(self):
        """CH-219: each cold run's summary, for falsify's pace row; vitest 5 prints shares, not seconds."""
        spry.COLD_LOAD[:] = [0.0, 0.0]
        runner = {"command": "echo ' Duration  4.00s (tests 25%, transform 25%, import 50%)' {files}"}
        outcome, _tail = spry.run_tests(spry.Project(self.root), runner, self.root, ["tests/test_limit.py"], 30)
        self.assertEqual(outcome, "pass")
        self.assertEqual(spry.COLD_LOAD, [3.0, 1.0])

    def test_ran_files_reads_what_vitest_jest_and_pytest_print(self):
        out = ("\x1b[32m ✓\x1b[39m src/a.test.ts (3 tests) 120ms\n ❯ |web| src/b.test.ts (4 tests | 1 failed) 2.5s\n"
               "   ✓ src/a.test.ts > suite > one 5ms\n FAIL  src/b.test.ts > suite > two\n"
               "@x/api:test: PASS  src/c.test.js (5.123 s)\n PASS  unit  src/d.spec.tsx\n"
               "tests/test_x.py ..F.s   [ 50%]\ntests/test_y.py::test_a PASSED  [ 75%]\n[gw0] [ 90%] PASSED tests/test_z.py::test_b\n"
               "FAILED tests/test_x.py::test_c - boom\nTests  3 failed\nFAIL\tgithub.com/x/pkg\t0.1s\n")
        self.assertEqual(spry.ran_files(out), {"src/a.test.ts": 0.1, "src/b.test.ts": 2.5, "src/c.test.js": 5.1,
                                               "src/d.spec.tsx": None, "tests/test_x.py": None, "tests/test_y.py": None,
                                               "tests/test_z.py": None})
        many = "".join(f" ✓ t{n}.test.ts (1 test) {n}00ms\n" for n in range(40))
        kept = spry.picked(many)
        self.assertEqual((kept["n"], len(kept["top"]), kept["top"][0][0]), (40, spry.PICKED_KEPT, "t39.test.ts"))

    def test_pace_ranks_the_files_the_tests_picked_by_their_time(self):
        def gate(*files):
            return {"steps": [], "picked": {"affected tests": {"n": len(files), "top": [list(f) for f in files]}}}
        slices = [{"id": "SL-1", "gates": [gate(("a.test.ts", 30.0), ("b.test.ts", 2.0)), gate(("a.test.ts", 40.0))]},
                  {"id": "SL-2", "gates": [gate(("b.test.ts", 3.0), ("c.py", None)), {"steps": []}]}]
        rows = spry.pace_picked(slices)
        self.assertIn("## Test files picked", rows)
        self.assertIn("across 3 test steps", rows[3])
        table = [r for r in rows if r.startswith("| `")]
        self.assertEqual(table, ["| `a.test.ts` | 2 | 1 | 1m10 | 35.0s |", "| `b.test.ts` | 2 | 2 | 0m05 | 2.5s |",
                                 "| `c.py` | 1 | 1 | – | – |"])
        self.assertEqual(spry.pace_picked([{"id": "SL-1", "gates": [{"steps": []}]}]), [], "no section before 0.92.0")

    def test_gate_refuses_a_placeholder(self):
        self.gate_config("<lint command>")
        with self.assertRaises(SystemExit):
            self.gate()

    def test_gate_logs_no_tests_when_a_fast_check_stops_it(self):
        self.gate_config("false")
        self.gate()
        with open(os.path.join(self.root, ".spry", "pace", "steps.jsonl"), encoding="utf-8") as handle:
            line = json.loads(handle.read())
        self.assertEqual((line["ok"], line["tests"], [s[0] for s in line["steps"]]), (False, False, ["spry check", "lint"]))

    def test_gate_logs_the_rules_a_red_check_names(self):
        self.gate_config("echo 'a.ts:1:2: error oxc(no-map-spread): slow'; echo 'a.ts:9:2: error oxc(no-map-spread): slow'; "
                         "echo 'b.ts(3,7): error TS2741: missing'; exit 1")
        self.gate()
        with open(os.path.join(self.root, ".spry", "pace", "steps.jsonl"), encoding="utf-8") as handle:
            line = json.loads(handle.read())
        self.assertEqual(line["red"], {"lint": {"oxc(no-map-spread)": 2, "TS2741": 1}})
        self.gate_config("echo 'x.ts (0ms)'; echo 'Format issues found in above 1 files.'; exit 1")
        self.gate()
        with open(os.path.join(self.root, ".spry", "pace", "steps.jsonl"), encoding="utf-8") as handle:
            line = [json.loads(x) for x in handle][-1]
        self.assertNotIn("red", line, "a check that names no rule adds nothing: its failed step already says it was red")

    def test_a_rule_is_read_from_each_linter_s_own_line(self):
        said = {"a.ts:1:2: error unicorn(no-array-sort): Use toSorted": "unicorn(no-array-sort)",
                "  × eslint(no-unused-vars): 'x' is declared but never used.": "eslint(no-unused-vars)",
                "@app/api:typecheck: src/a.ts(33,7): error TS2741: Property 'x' is missing": "TS2741",
                "  12:5  error  Unexpected any. Specify a different type  @typescript-eslint/no-explicit-any": "@typescript-eslint/no-explicit-any",
                "src/a.py:1:8: F401 `os` imported but unused": "F401",
                "F401 [*] `os` imported but unused": "F401",
                "src/a.py:3: error: Argument 1 has incompatible type \"str\"  [arg-type]": "arg-type",
                "a.ts:2:1 lint/style/noVar  FIXABLE": "lint/style/noVar"}
        for line, rule in said.items():
            self.assertEqual(spry.gate_rules(line), {rule: 1}, line)
        self.assertEqual(spry.gate_rules("Checking formatting...\napps/a.ts (0ms)\n  12:5  warning  later  no-console\n"
                                         "see index of(things): here\n"), {})
        many = "\n".join(f"a.ts:1:1: error p(rule-{n}): x" for n in range(30)) + "\na.ts:1:1: error p(rule-7): x"
        self.assertEqual((len(spry.gate_rules(many)), next(iter(spry.gate_rules(many)))), (spry.GATE_RULES_KEPT, "p(rule-7)"))

    def test_gate_writes_each_run_to_the_step_log(self):
        self.gate_config("echo f >> LOG")
        self.gate()
        self.gate()
        with open(os.path.join(self.root, ".spry", "pace", "steps.jsonl"), encoding="utf-8") as handle:
            first, second = [json.loads(line) for line in handle]
        self.assertEqual((first["command"], first["branch"], first["ok"], first["tests"]), ("gate", "sl-1", True, True))
        self.assertEqual([s[0] for s in first["steps"]], ["spry check", "lint", "affected tests"])
        self.assertEqual(second["skipped"], "stamp")
        self.assertEqual(second["steps"][0][0], "spry check")

    def test_gate_says_each_step_as_it_starts_and_how_long_it_usually_takes(self):
        self.gate_config("echo f >> LOG")
        code, said = self.gate()
        self.assertEqual(code, 0)
        self.assertIn("→ lint", said, "no history: the step is named, with no estimate")
        self.assertFalse(any(x.startswith("– about") for x in said), said)
        rows = [{"command": "gate", "steps": [["spry check", 0.1, True], ["lint", lint, ok], ["affected tests", tests, True],
                                              ["changed tests", 9.0, True]]}
                for lint, ok, tests in [(1.0, True, 60.0), (2.0, True, 240.0), (3.0, True, 200.0), (100.0, False, 200.0)]]
        with open(os.path.join(self.root, ".spry", "pace", "steps.jsonl"), "w", encoding="utf-8") as handle:
            handle.write("".join(json.dumps(r) + "\n" for r in rows) + "not json\n")
        self.assertEqual(spry.step_estimates(spry.Project(self.root), ["lint", "affected tests", "changed tests"]),
                         {"lint": 2.0, "affected tests": 200.0}, "the median of green runs; a red one and given files never count")
        said = []
        self.assertEqual(spry.gate(spry.Project(self.root), force=True, say=said.append), 0)
        self.assertIn("– about 3m22s by the last green runs", said)
        self.assertLess(said.index("→ lint · usually 2s"), said.index("→ affected tests · usually 3m20s"))
        self.assertEqual([spry.duration(s) for s in (42, 220, 3900)], ["42s", "3m40s", "1h05m"])

    def test_the_tool_writes_each_line_as_it_goes_even_into_a_pipe(self):
        done = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import spry\n"
                               "try: spry.main(['--version'])\nexcept SystemExit: pass\n"
                               "sys.stderr.write(str(sys.stdout.line_buffering))", os.path.dirname(spry.__file__)],
                              capture_output=True, text=True)
        self.assertEqual(done.stderr, "True")

    def test_changed_tells_ci_whether_tests_must_run(self):
        p = spry.Project(self.root)
        self.assertTrue(spry.code_changed_since(p, "main"))
        self.git("checkout", "-q", "-b", "docs-only", "main")
        self.write({"spry/plan/M-1-m/README.md": "---\nid: M-1\ntitle: m2\nstate: draft\n---\n# M-1\n", "notes.md": "x\n"})
        self.commit("docs")
        self.assertFalse(spry.code_changed_since(spry.Project(self.root), "main"))
        self.assertTrue(spry.code_changed_since(spry.Project(self.root), "0000000000000000000000000000000000000000"))


class Mutations(unittest.TestCase):
    def test_javascript_guard_is_made_never_true(self):
        self.assertEqual(spry.mutations_for("  if (existing) {")[0], ("  if (false && (existing)) {", "never true"))

    def test_boundary_flip_and_throw(self):
        self.assertEqual(spry.mutations_for("  const ok = n <= max;")[0][1], "`<=` → `<`")
        self.assertEqual(spry.mutations_for("  throw new Conflict();")[0], ("", "delete the line"))

    def test_never_negation_and_never_a_generic(self):
        for line in ("  const same = a === b;", "  return items as Array<Item> || [];",
                     "  const p: Promise<boolean> = check(a && b);"):
            self.assertEqual(spry.mutations_for(line), [("", "delete the line")], line)
        self.assertEqual(spry.mutations_for("  const late = days > limit;")[0][1], "` > ` → ` >= `")

    def test_a_control_refuses_stops_or_decides(self):
        for line in ("  if (a) {", "  } else if (b) {", "    raise Limit()", "  return null;", "  WHERE org_id = $1",
                     "    AND deleted_at IS NULL", "    .where(eq(loans.org, org))", "  assert(count < 3);"):
            self.assertTrue(spry.is_control(line), line)
        for line in ("  const name = input || 'x';", "  ...(x === undefined ? {} : { x }),", "  {open && <Menu />}",
                     "  // if a == b, refuse", "  const same = a === b;", "  return a.id === b.id;"):
            self.assertFalse(spry.is_control(line), line)
            self.assertTrue(spry.is_control(line, rule="operators"), line)

    def test_a_clause_of_a_condition_over_several_lines_is_a_control(self):
        condition = "function f() {\n  if (\n    a === b &&\n    g(c, (d)) !== e\n  ) {\n    stop();\n  }\n}\n"
        self.assertTrue(spry.is_control("    a === b &&", condition))
        self.assertTrue(spry.is_control("    g(c, (d)) !== e", condition))
        call = "function f() {\n  if (ready) {\n    send(\n      a === b,\n    );\n  }\n}\n"
        self.assertFalse(spry.is_control("      a === b,", call), "an argument, inside an `if`'s block but not its condition")

    def test_never_a_deletion_that_cannot_parse(self):
        write_one = (None, "write one")
        self.assertEqual(spry.mutations_for("  throw new Conflict();", "  if (x) {", "  }")[0], ("", "delete the line"))
        self.assertEqual(spry.mutations_for("  throw new Conflict(", "  if (x) {", "    'no'")[0], write_one)
        self.assertEqual(spry.mutations_for("    throw new Conflict();", "  if (x)", "  next();")[0], write_one,
                         "the only statement of an `if` without braces: deleting it would guard the next line")
        self.assertEqual(spry.mutations_for("    a === b,", "  const o = {", "  };")[0], write_one)
        self.assertEqual(spry.mutations_for("    a === b", "    ready &&", "  ) {")[0], write_one)
        self.assertEqual(spry.mutations_for("  const y = a === b", "  go();", "    ? one")[0], write_one)
        self.assertEqual(spry.mutations_for("        raise Limit()", "    if n > 3:", "    return n")[0],
                         ("        pass", "replace with `pass`"))
        self.assertEqual(spry.mutations_for("        raise Limit()", "        log(n)", "    return n")[0], ("", "delete the line"))
        self.assertEqual(spry.mutations_for("    WHERE id = $1", "    SELECT * FROM loans", "      AND org_id = $2")[0], write_one,
                         "the query would no longer parse, and every test would fail: a false catch")
        self.assertEqual(spry.mutations_for("      AND org_id = $2", "    WHERE id = $1", "      AND gone IS NULL")[0], ("", "delete the line"))
        self.assertEqual(spry.mutations_for("    WHERE id = $1", "    SELECT * FROM loans", "  `, [id]);")[0], ("", "delete the line"))

    def test_a_guard_with_its_statement_on_the_same_line_is_made_never_true(self):
        self.assertEqual(spry.mutations_for("  if (!ok(a, ')')) throw new Gone('no (such) loan');", "", "")[0],
                         ("  if (false && (!ok(a, ')'))) throw new Gone('no (such) loan');", "never true"))
        self.assertEqual(spry.mutations_for("  } else if (late) {", "", "")[0], ("  } else if (false && (late)) {", "never true"))
        self.assertEqual(spry.mutations_for("\tif count >= limit {", "", "")[0], ("\tif false && (count >= limit) {", "never true"))
        self.assertEqual(spry.mutations_for("\tif err := save(x); err != nil {", "\tx := 1", "\t\treturn err")[0], (None, "write one"),
                         "a condition that also declares cannot be wrapped")

    def test_a_pipe_in_a_cell_is_escaped_and_read_back(self):
        entry = {"control": "a || b", "find": "a || b", "with": "", "expect": ["S-1/AC-1"]}
        row = spry.falsify_rows([(entry, "caught", "")])[0]
        cells = next(spry.table_rows([(0, row)]))[1]
        self.assertEqual((len(cells), cells[-1]), (4, "caught"))


class Controls(unittest.TestCase):
    def test_a_survivor_in_one_group_and_a_red_one_in_another_is_unreliable(self):
        groups = {(0, "a"): ["a.test.ts"], (0, "b"): ["b.test.ts"]}
        original = spry.group_files, spry.run_tests
        spry.group_files = lambda _p, _f: groups
        spry.run_tests = lambda *_a: ("pass", "")
        try:
            result = spry.run_control(type("P", (), {"root": "/"})(), {"_tests": []}, [{}], 1, {(0, "b"): "baseline fail"}, "/")
        finally:
            spry.group_files, spry.run_tests = original
        self.assertEqual(result[0], "unreliable")

    def test_pnpm_package_links_resolve_inside_the_worktree(self):
        root = os.path.realpath(tempfile.mkdtemp())  # Windows: the long name, not RUNNER~1
        self.addCleanup(rmtree, root)
        main, tree = os.path.join(root, "main"), os.path.join(root, "tree")
        for folder in ("main/node_modules/.pnpm", "main/packages/dom", "main/apps/api/node_modules",
                       "tree/packages/dom", "tree/apps/api"):
            os.makedirs(os.path.join(root, folder))
        os.symlink("../../../packages/dom", os.path.join(main, "apps/api/node_modules/dom"))
        # the ts module's hook: main/node_modules/.pnpm says pnpm
        spry.borrow(type("P", (), {"root": main})(), os.path.join(main, "apps/api/node_modules"),
                    os.path.join(tree, "apps/api/node_modules"), "apps/api/node_modules")
        self.assertEqual(os.path.realpath(os.path.join(tree, "apps/api/node_modules/dom")),
                         os.path.realpath(os.path.join(tree, "packages/dom")))


if __name__ == "__main__":
    unittest.main()
