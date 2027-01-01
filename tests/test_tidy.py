"""Tests of tidy; `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403


class Tidy(Base):
    """§28: a tidy task's branch moves one side at a time; `tidy-signals` gives what to judge."""
    T = "spry/plan/M-1-m/tasks/T-1-t"
    LEND = "export function lend(n: number) {\n  if (n > 3) throw new Error('limit')\n  return n\n}\n"
    TESTS = ("import { lend } from './lend'\n\ntest('T-1 lends', () => {\n  expect(lend(1)).toBe(1)\n})\n\n"
             "test('T-1 refuses', () => {\n  expect(() => lend(4)).toThrow()\n})\n")

    def repo(self, kind, body="", **extra):
        t = self.tree(**extra, **{f"{self.T}/README.md".replace("/", "__"): item("T-1", extra=f"tidy: {kind}\n"),
                         f"{self.T}/SL-9-tidy.md".replace("/", "__"):
                             slice_("SL-9", state="open", covers="[]", plan=body).replace("pr: 1\n", "branch: sl-9-tidy\n"),
                         "src__lend.ts": self.LEND, "src__lend.test.ts": self.TESTS})
        run = git_repo(t.root)
        run("checkout", "-q", "-b", "sl-9-tidy")
        return t, run

    def change(self, t, run, files):
        for rel, text in files.items():
            path = os.path.join(t.root, rel)
            if text is None:
                os.remove(path)
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
        run("add", "-A")
        run("commit", "-qm", "tidy")
        p = t.project()
        return [(path, what) for path, what in spry.tidy_breaches(p, p.items["SL-9"], "main")]

    def test_tidy_is_a_tasks_field_of_three_kinds(self):
        t = self.tree(**{f"{self.T}/README.md".replace("/", "__"): item("T-1", extra="tidy: docs\n"),
                         f"{F}/README.md".replace("/", "__"): item("F-1", extra="tidy: code\n")})
        self.assertProblem(t.problems(), "`tidy: docs` — on a task, one of code, tests, split")
        self.assertProblem(t.problems(), "`tidy:` is a task's field")

    def test_a_code_tidy_changes_a_test_only_by_a_deletion_an_import_or_a_rename(self):
        t, run = self.repo("code")
        renamed = {"src/lend.ts": self.LEND.replace("lend(", "lendBook("),
                   "src/lend.test.ts": self.TESTS.replace("{ lend }", "{ lendBook }").replace("lend(", "lendBook(")}
        self.assertEqual(self.change(t, run, renamed), [], "a name the source renames, and its import")
        found = self.change(t, run, {"src/lend.test.ts": renamed["src/lend.test.ts"].replace("toBe(1)", "toBe(2)")})
        self.assertEqual([p for p, _ in found], ["src/lend.test.ts"])
        self.assertIn("`tidy: code` changes a test only by deleting lines", found[0][1])
        run("reset", "-q", "--hard", "HEAD~1")
        dropped = renamed["src/lend.test.ts"].split("\n\ntest('T-1 refuses'")[0] + "\n"
        self.assertEqual(self.change(t, run, {"src/lend.test.ts": dropped}), [], "deleting a test is a deletion")

    def test_a_tests_tidy_leaves_the_code_and_a_split_only_moves_lines(self):
        t, run = self.repo("split")
        first, second = self.TESTS.split("\n\ntest('T-1 refuses'")
        moved = {"src/lend.test.ts": first + "\n", "src/refuse.test.ts": "import { lend } from './lend'\n\n"
                 "test('T-1 refuses'" + second}
        self.assertEqual(self.change(t, run, moved), [])
        found = self.change(t, run, {"src/refuse.test.ts": moved["src/refuse.test.ts"] + "// a note\n",
                                     "src/lend.ts": self.LEND + "export const limit = 3\n"})
        self.assertEqual(sorted(p for p, _ in found), ["src/lend.ts", "src/refuse.test.ts"])
        self.assertIn("`tidy: split` changes tests only — this is source", dict(found)["src/lend.ts"])
        self.assertIn("1 added here the branch did not remove: `// a note`", dict(found)["src/refuse.test.ts"])
        with open(os.path.join(t.root, self.T, "SL-9-tidy.md"), "a", encoding="utf-8") as handle:
            handle.write("\n### Tidy exceptions\n\n- `src/lend.ts` — the limit the moved test now names\n")
        p = t.project()
        self.assertEqual([x for x, _ in spry.tidy_breaches(p, p.items["SL-9"], "main")], ["src/refuse.test.ts"],
                         "a file under `### Tidy exceptions` is the reviewer's to judge")
        spry.tidy_warnings(p, "main")
        self.assertTrue(any("tidy: split" in str(x) and x.level == "error" for x in p.problems), p.problems)

    def test_a_split_lists_the_same_tests_before_and_after(self):
        lister = ("import re, sys\nfor f in sys.argv[1:]:\n    for name in re.findall(r\"test\\('([^']+)'\", open(f).read()):\n"
                  "        print(f + ' > ' + name)\n")
        config = dict(CONFIG, tests={"match": ["**/*.test.ts"], "list": "python3 list.py {files}"})
        t, run = self.repo("split", **{"list.py": lister, "spry__spry.config.json": json.dumps(config)})
        first, second = self.TESTS.split("\n\ntest('T-1 refuses'")
        self.change(t, run, {"src/lend.test.ts": first + "\n", "src/refuse.test.ts": "import { lend } from './lend'\n\n"
                             "test('T-1 refuses'" + second})
        self.assertEqual(spry.split_check(t.project(), "SL-9", say=lambda *_: None),
                         ["split: the same 2 tests before and after, in 1 → 2 files"])
        self.change(t, run, {"src/refuse.test.ts": None})
        said = spry.split_check(t.project(), "SL-9", say=lambda *_: None)
        self.assertEqual(said, ["split: the tests differ — 1 gone, 0 new", "- gone: T-1 refuses"])

    def test_the_upkeep_line_counts_merges_since_the_last_tidy_open_tidy_tasks_and_the_suites_time(self):
        """CH-111: one line in serve and status — never in a page the tool commits. CH-180: it says when
        the whole suite last ran."""
        t, run = self.repo("code")
        p = t.project()
        self.assertEqual(spry.upkeep_line(p), "Upkeep: 1 slice merged and no tidy yet · 1 tidy task open · "
                                              "whole suite not timed yet — /spry:test-all")
        os.makedirs(os.path.join(t.root, "spry", "knowledge"), exist_ok=True)
        with open(os.path.join(t.root, "spry", "knowledge", "tidy.md"), "w", encoding="utf-8") as handle:
            handle.write("# Tidy\n\n## Runs\n\n| Date | Scope | Found | Tasks |\n|---|---|---|---|\n"
                         "| 2026-10-01 | src | 1 | T-1 |\n")
        now = time.time()
        os.makedirs(spry.pace_home(p), exist_ok=True)
        with open(os.path.join(spry.pace_home(p), "steps.jsonl"), "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"at": now - 40 * 86400, "command": "test-all", "seconds": 600, "files": 100}) + "\n")
        self.assertIn("recorded · whole suite 12m00s · 2 test files",
                      spry.test_all_record(p, ["unit=120", "integration=600"]))
        line = spry.upkeep_line(t.project())
        self.assertEqual(line, "Upkeep: 0 slices merged since the last tidy (2026-10-01) · 1 tidy task open · "
                               "whole suite last run today, 12m00s, 2 test files — +20% time, -98% files in 30 days")
        with unittest.mock.patch.object(spry.time, "time", return_value=now + 12 * 86400 + 60):   # CH-180
            self.assertIn("whole suite last run 12 days ago, 12m00s", spry.upkeep_line(t.project()))
        with open(os.path.join(t.root, "spry", "BACKLOG.md"), "w", encoding="utf-8") as handle:
            handle.write(BACKLOG_PAGE)
        self.assertIn('<p class="upkeep">Upkeep: 0 slices merged', spry.serve_response(t.project(), "/spry/BACKLOG.md")[2].decode())
        with open(os.path.join(t.root, "spry", "BACKLOG.md"), encoding="utf-8") as handle:
            self.assertNotIn("Upkeep", handle.read(), "the times are this checkout's: never in the file")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            spry.main(["--root", t.root, "status"])
        self.assertTrue(out.getvalue().startswith("Upkeep: "))

    def test_signals_name_copies_churn_size_and_the_files_slices_hold(self):
        t, run = self.repo("code", body="#### Step 1 · x\n\nCovers: T-1\n\n- `src/lend.ts` — rename\n")
        self.change(t, run, {"src/a.ts": "export function isRecord(x) {\n  return true\n}\n",
                             "src/b.ts": "const isRecord = (x: unknown) => true\nexport function only() {}\n"})
        out = spry.tidy_signals(t.project(), ["src"])
        self.assertIn("- `isRecord` × 2 — src/a.ts, src/b.ts", out)
        self.assertNotIn("`only`", out)
        self.assertIn("- src/lend.ts — SL-9", out.split("## Leave alone")[1])
        os.makedirs(os.path.join(t.root, "spry", "knowledge"), exist_ok=True)
        with open(os.path.join(t.root, "spry", "knowledge", "tidy.md"), "w", encoding="utf-8") as handle:
            handle.write("# Tidy\n\n## Settled\n\n| Finding | Why kept |\n|---|---|\n| `isRecord` in src/b.ts | its own |\n\n"
                         "## Runs\n\n| Date | Scope | Found | Tasks |\n|---|---|---|---|\n| 2000-01-01 | src | 1 | T-1 |\n")
        self.assertIn("- `isRecord` × 2 (settled)", spry.tidy_signals(t.project(), ["src"]))
        self.assertTrue(spry.tidy_signals(t.project(), []).startswith("tidy-signals · since the last tidy (2000-01-01)"))

    def test_an_import_list_defines_nothing(self):
        """CH-120: a formatter's one-name-a-line import puts `type X,` at a line's start; only the
        definition counts — with a generic's default, and a default class, still found."""
        t, run = self.repo("code")
        self.change(t, run, {
            "src/seed.ts": "export type Seeded<T = string> = { id: T }\nexport default class Pool {}\n",
            "src/a.ts": "import {\n  aTenant,\n  type Seeded,\n} from './seed.ts'\nexport { type Seeded as S } from './seed.ts'\n",
            "src/b.ts": "import {\n  type Seeded,\n  Pool,\n} from './seed.ts'\nexport interface Pool<T> {\n  t: T\n}\n"})
        out = spry.tidy_signals(t.project(), ["src"])
        self.assertNotIn("`Seeded`", out)
        self.assertIn("- `Pool` × 2 — src/b.ts, src/seed.ts", out)


class TidyMerge(unittest.TestCase):
    """CH-209: a test-only merge proved by equivalence — coverage and assertions — not by falsify."""
    STORY = "spry/plan/M-1-m/E-1-e/F-1-f/S-1-s"
    # Runs the named tests of each file it is given; writes lcov with the lines and functions of src/ they ran.
    RUNNER = (
        "import os, re, runpy, sys\n"
        "args, names, lcov, seen, calls, failed = sys.argv[1:], None, None, {}, {}, False\n"
        "if '-k' in args:\n    i = args.index('-k'); names = args[i + 1]; del args[i:i + 2]\n"
        "if '--lcov' in args:\n    i = args.index('--lcov'); lcov = args[i + 1]; del args[i:i + 2]\n"
        "def trace(frame, event, arg):\n"
        "    if os.sep + 'src' + os.sep in frame.f_code.co_filename:\n"
        "        if event == 'call':\n            calls.setdefault(frame.f_code.co_filename, set()).add(frame.f_code.co_name)\n"
        "        if event == 'line':\n            seen.setdefault(frame.f_code.co_filename, set()).add(frame.f_lineno)\n"
        "        return trace\n"
        "sys.settrace(trace)\n"
        "for f in args:\n"
        "    for name, fn in runpy.run_path(f).items():\n"
        "        if name.startswith('test') and callable(fn) and (names is None or re.search(names, name)):\n"
        "            try:\n                fn()\n            except AssertionError:\n                failed = True\n"
        "sys.settrace(None)\n"
        "os.makedirs(os.path.dirname(lcov), exist_ok=True)\n"
        "with open(lcov, 'w') as out:\n"
        "    for path in sorted(set(seen) | set(calls)):\n"
        "        out.write('SF:' + path + '\\n' + ''.join(f'FNDA:1,{n}\\n' for n in sorted(calls.get(path, ())))\n"
        "                  + ''.join(f'DA:{n},1\\n' for n in sorted(seen.get(path, ()))) + 'end_of_record\\n')\n"
        "if failed:\n    print('1 failed'); sys.exit(1)\n")
    LOANS = ('def lend(count, overdue):\n    if count >= 3:\n        return "limit"\n'
             '    if overdue:\n        return "overdue"\n    return "ok"\n\n\n'
             'def renew(days):\n    return days\n')
    HEAD = 'import sys; sys.path.insert(0, "src")\nfrom loans import lend, renew\n\n\n'
    TESTS = (HEAD + 'def test_limit():\n    assert lend(3, False) == "limit"\n\n\n'
             'def test_ok():\n    assert lend(2, False) == "ok"\n\n\n'
             'def test_overdue():\n    assert lend(0, True) == "overdue"\n\n\n'
             'def test_renew():\n    assert renew(3) == 3\n')
    MERGED = (HEAD + 'def test_lend():\n    assert lend(3, False) == "limit"\n    assert lend(2, False) == "ok"\n'
              '    assert lend(0, True) == "overdue"\n\n\n'
              'def test_renew():\n    assert renew(3) == 3\n')

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(rmtree, self.root)
        config = {"main_branch": "main", "tests": {"match": ["tests/test_*.py"]},
                  "falsify": {"runners": [{"match": ["tests/**"], "cwd": "root", "command": "python3 cover.py {files}"}],
                              "coverage": {"command": "python3 cover.py {files} --lcov cov/lcov.info",
                                           "named": "python3 cover.py {files} -k {names} --lcov cov/lcov.info",
                                           "lcov": "cov/lcov.info"}}}
        self.write({
            "spry/spry.config.json": json.dumps(config),
            "spry/plan/M-1-m/README.md": "---\nid: M-1\ntitle: m\nstate: draft\n---\n# M-1\n",
            "spry/plan/M-1-m/E-1-e/README.md": "---\nid: E-1\ntitle: e\nstate: draft\n---\n# E-1\n",
            "spry/plan/M-1-m/E-1-e/F-1-f/README.md": "---\nid: F-1\ntitle: f\nstate: draft\n---\n# F-1\n",
            f"{self.STORY}/README.md": story_text(),
            f"{self.STORY}/SL-1-merge.md": ("---\nid: SL-1\ntitle: Merge\nstate: open\ncovers: [AC-1]\nbranch: sl-1-merge\n---\n"
                                            "# SL-1\n\n## Close summary\n\n### Falsify\n\n"),
            "cover.py": self.RUNNER, ".gitignore": "cov/\n", "src/loans.py": self.LOANS, "tests/test_lend.py": self.TESTS})
        self.git("init", "-q", "-b", "main")
        self.commit("base")
        self.git("checkout", "-q", "-b", "sl-1-merge")
        self.doc = os.path.join(self.root, self.STORY, "SL-1-merge.md")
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

    def prove(self, tests, also=()):
        self.write({"tests/test_lend.py": tests})
        self.commit("merge tests")
        return spry.equivalence_check(spry.Project(self.root), "SL-1", also=also, say=lambda *_: None)

    def record(self, lines):
        p = spry.Project(self.root)
        spry.record_equivalence(p, p.items["SL-1"], lines)
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "record")

    def merge_line(self):
        lines = spry.merge_check(spry.Project(self.root), "SL-1", "main")
        return next((s, x) for s, x in lines if x.startswith(("tidy-merge", "falsify: the branch adds no source")))

    def test_a_merge_that_keeps_every_line_function_and_assertion_holds(self):
        lines, held = self.prove(self.MERGED)
        self.assertTrue(held)
        self.assertEqual(lines[1:], [
            "- tests 3 → 1, in 1 → 1 test files, against main at " + self.git("rev-parse", "--short=7", "main").strip(),
            "- coverage: lines 7 → 7 · branches: not recorded by this coverage · functions 2 → 2 — nothing lost",
            "- assertions: 3 of 3 word for word, 0 to read"])
        self.assertTrue(lines[0].startswith("<!-- equivalence: "))

    def test_a_rewritten_assertion_is_read_by_a_person_and_merge_check_waits_for_the_tick(self):
        lines, held = self.prove(self.MERGED.replace("lend(0, True)", "lend(1, True)"))
        self.assertTrue(held, "the same lines still run")
        self.assertIn("- assertions: 2 of 3 word for word, 1 to read", lines)
        self.assertIn("- [ ] `tests/test_lend.py` › 'test_overdue': `assert lend(0, True) == \"overdue\"` — nearest: 'test_lend'", lines)
        self.assertEqual(self.merge_line(), ("block", f"falsify: the branch adds no source lines but may loosen tests — prove "
                                                      f"the new tests keep what the old ones ran and checked: `tidy-merge SL-1` "
                                                      f"(or falsify: `falsify suggest SL-1 --whole`, then `falsify run … "
                                                      f"--before main --record SL-1`)"))
        self.record(lines)
        self.assertEqual(self.merge_line(), ("block", "tidy-merge: ### Equivalence does not hold yet — 1 item to read not ticked yet"))
        with open(self.doc, encoding="utf-8") as handle:
            text = handle.read()
        self.assertLess(text.index("### Equivalence"), text.index("### Falsify"))
        self.write({os.path.relpath(self.doc, self.root): text.replace("- [ ] `tests", "- [x] `tests")})
        self.commit("read")
        self.assertEqual(self.merge_line()[0], "ok")
        again, _ = spry.equivalence_check(spry.Project(self.root), "SL-1", say=lambda *_: None)
        self.record(again)
        with open(self.doc, encoding="utf-8") as handle:
            self.assertIn("- [x] `tests/test_lend.py` › 'test_overdue'", handle.read(), "a tick stays when its words do")
        self.assertEqual(self.merge_line()[0], "ok")
        self.write({"tests/test_lend.py": self.MERGED.replace("lend(0, True)", "lend(2, True)")})
        self.commit("change a test after the record")
        self.assertEqual(self.merge_line(), ("block", "tidy-merge: ### Equivalence does not hold yet — the tests changed "
                                                      "since it was written — run `spry.py tidy merge SL-1` again"))

    def test_with_falsify_off_and_no_coverage_a_changed_assertion_can_still_be_proved(self):
        """CH-281/AC-2: what a new project starts with; without this, merge-check blocks and nothing clears it."""
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["falsify"]["enabled"] = False
        del config["falsify"]["coverage"]
        config["falsify"]["runners"][0]["command"] += " --lcov cov/lcov.info"
        self.write({"spry/spry.config.json": json.dumps(config)})
        self.git("checkout", "-q", "main")
        self.commit("falsify off")
        self.git("checkout", "-q", "sl-1-merge")
        self.git("merge", "-q", "main")
        self.write({"tests/test_lend.py": self.TESTS.replace("lend(0, True)", "lend(1, True)")})
        self.commit("change an assertion")
        self.assertEqual(self.merge_line()[0], "block")

        def falsify(*args):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = spry.main(["--root", self.root, "falsify", *args])
            return code, out.getvalue()
        plan = os.path.join(self.root, ".spry", "falsify", "SL-1.json")
        self.assertIn("falsify is off", falsify("suggest", "SL-1")[1])
        code, out = falsify("suggest", "SL-1", "--whole")
        self.assertEqual(code, 0, out)
        self.assertNotIn("falsify is off", out)
        self.assertNotIn("falsify is off", falsify("run", plan, "--dry-run")[1])
        code, out = falsify("run", plan, "--before", "main", "--record", "SL-1")
        self.assertEqual(code, 0, out)
        self.commit("record")
        lines = spry.merge_check(spry.Project(self.root), "SL-1", "main")
        self.assertEqual([x for s, x in lines if s == "block" and "falsify" in x], [])

    def test_the_command_prints_the_record_writes_it_and_exits_on_what_was_lost(self):
        self.write({"tests/test_lend.py": self.MERGED})
        self.commit("merge tests")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(spry.main(["--root", self.root, "tidy-merge", "SL-1", "--dry-run"]), 0)
        self.assertIn("- assertions: 3 of 3 word for word, 0 to read", out.getvalue())
        with open(self.doc, encoding="utf-8") as handle:
            self.assertNotIn("### Equivalence", handle.read(), "a dry run writes nothing")
        self.write({"tests/test_lend.py": self.MERGED.replace('    assert lend(0, True) == "overdue"\n', "")})
        self.commit("drop one")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(spry.main(["--root", self.root, "tidy-merge", "SL-1"]), 1)
        with open(self.doc, encoding="utf-8") as handle:
            self.assertIn("- lost: `src/loans.py` — lines 5", handle.read())

    def test_a_merge_that_drops_what_an_old_test_ran_is_lost_and_blocks(self):
        lines, held = self.prove(self.MERGED.replace('    assert lend(0, True) == "overdue"\n', ""))
        self.assertFalse(held)
        self.assertIn("- lost: `src/loans.py` — lines 5", lines)
        self.assertIn("1 file lost coverage", lines[2])
        self.record(lines)
        self.assertEqual(self.merge_line(), ("block", "tidy-merge: ### Equivalence does not hold yet — the new tests no "
                                                      "longer run what the old ones ran (`- lost:`)"))

    def test_a_deleted_test_file_is_proved_by_the_files_named_with_also(self):
        self.write({"tests/test_more.py": self.HEAD + 'def test_overdue_again():\n    assert lend(0, True) == "overdue"\n'})
        self.commit("another file that already tests the overdue path")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--ff-only", "sl-1-merge")
        self.git("checkout", "-q", "sl-1-merge")
        lines, held = self.prove(self.MERGED.replace('    assert lend(0, True) == "overdue"\n', ""), also=["tests/test_more.py"])
        self.assertTrue(held, lines)

    def test_a_branch_that_changes_source_is_not_a_merge(self):
        self.write({"src/loans.py": self.LOANS + "\nLIMIT = 3\n"})
        with self.assertRaises(spry.PlanError) as e:
            self.prove(self.MERGED)
        self.assertIn("changes tests only; this one changes src/loans.py against main — prove it with falsify", str(e.exception))

    def test_lcov_branches_and_functions_are_read(self):
        path = os.path.join(self.root, "lcov.info")
        self.write({"lcov.info": "SF:src/loans.py\nFN:1,lend\nFNDA:2,lend\nFNDA:0,renew\nDA:2,1\nDA:3,0\n"
                                 "BRDA:2,0,0,1\nBRDA:2,0,1,-\nBRF:2\nBRH:1\nend_of_record\n"})
        got = spry.read_lcov_detail(self.root, path)["src/loans.py"]
        self.assertEqual(got, {"lines": {2}, "branches": {("2", "0", "0")}, "functions": {"lend"}, "branched": True, "named": True})
        self.write({"lcov.info": "SF:src/loans.py\nFNL:0,1,3\nFNA:0,4,lend\nFNA:1,0,renew\nDA:2,1\nend_of_record\n"})
        self.assertEqual(spry.read_lcov_detail(self.root, path)["src/loans.py"]["functions"], {"lend"}, "lcov 2's FNA")
        self.write({"lcov.info": "SF:src/loans.py\nDA:2,1\nend_of_record\n"})
        self.assertFalse(spry.read_lcov_detail(self.root, path)["src/loans.py"]["named"], "no function records: none counted")

    def test_a_value_on_an_assertions_later_line_is_compared(self):
        """Review: the lines after an assertion's first, until its brackets close, are part of it."""
        wrapped = self.TESTS.replace('assert lend(3, False) == "limit"', 'assert lend(3, False) == (\n        "limit"\n    )')
        self.write({"tests/test_lend.py": wrapped})
        self.commit("the limit's assertion wrapped")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--ff-only", "sl-1-merge")
        self.git("checkout", "-q", "sl-1-merge")
        merged = self.MERGED.replace('assert lend(3, False) == "limit"', 'assert lend(3, False) == (\n        "limit" or True\n    )')
        lines, held = self.prove(merged)
        self.assertTrue(held)
        self.assertIn("- assertions: 2 of 3 word for word, 1 to read", lines)
        self.assertIn("- [ ] `tests/test_lend.py` › 'test_limit': `assert lend(3, False) == ( … (3 lines)` — nearest: 'test_lend'", lines)

    def test_one_kept_assertion_stands_for_one_old_one(self):
        """Review: two old tests asserting the same line need two copies of it in the new tests."""
        twice = self.TESTS.replace("def test_ok():\n    assert lend(2, False) == \"ok\"",
                                   "def test_ok():\n    assert lend(3, False) == \"limit\"")
        self.write({"tests/test_lend.py": twice})
        self.commit("two tests assert the same line")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--ff-only", "sl-1-merge")
        self.git("checkout", "-q", "sl-1-merge")
        lines, _ = self.prove(self.MERGED.replace('    assert lend(2, False) == "ok"\n', ""))
        self.assertIn("- assertions: 2 of 3 word for word, 1 to read", lines)
        self.assertIn("- [ ] `tests/test_lend.py` › 'test_ok': `assert lend(3, False) == \"limit\"` — nearest: 'test_lend'", lines)

    def test_a_test_that_asserts_through_a_helper_is_read(self):
        helper = self.TESTS.replace("def test_renew():", "def limited(n):\n    assert lend(n, False) == \"limit\"\n\n\n"
                                                         "def test_limit_again():\n    limited(4)\n\n\ndef test_renew():")
        self.write({"tests/test_lend.py": helper})
        self.commit("a test that asserts through a helper")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--ff-only", "sl-1-merge")
        self.git("checkout", "-q", "sl-1-merge")
        lines, _ = self.prove(helper.replace("def test_limit_again():\n    limited(4)\n\n\n", ""))
        self.assertIn("- [ ] `tests/test_lend.py` › 'test_limit_again': asserts nothing of its own — read what it "
                      "checked through a helper", lines)

    def test_a_test_deleted_from_a_file_is_proved_by_the_files_other_tests(self):
        """Only deletions in a file: it runs whole now, so its other tests must still run what the deleted ran."""
        extra = self.TESTS + '\n\ndef test_limit_four():\n    assert lend(4, False) == "limit"\n'
        self.write({"tests/test_lend.py": extra})
        self.commit("a test the limit test covers")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--ff-only", "sl-1-merge")
        self.git("checkout", "-q", "sl-1-merge")
        lines, held = self.prove(self.TESTS)
        self.assertTrue(held, lines)
        self.assertIn("- [ ] `tests/test_lend.py` › 'test_limit_four': `assert lend(4, False) == \"limit\"` — no new test", lines)

    def test_an_also_file_is_named_in_the_record_and_one_that_is_nowhere_refused(self):
        self.write({"tests/test_more.py": self.HEAD + 'def test_overdue_again():\n    assert lend(0, True) == "overdue"\n'})
        self.commit("another file")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--ff-only", "sl-1-merge")
        self.git("checkout", "-q", "sl-1-merge")
        lines, _ = self.prove(self.MERGED, also=["tests\\test_more.py"])
        self.assertIn("- also run on both sides: `tests/test_more.py`", lines)
        with self.assertRaises(spry.PlanError) as e:
            spry.equivalence_check(spry.Project(self.root), "SL-1", also=["tests/test_gone.py"], say=lambda *_: None)
        self.assertIn("--also tests/test_gone.py: no such test file", str(e.exception))

    def test_a_record_edited_by_hand_does_not_hold(self):
        lines, _ = self.prove(self.MERGED.replace('    assert lend(0, True) == "overdue"\n', ""))
        self.record(lines)
        with open(self.doc, encoding="utf-8") as handle:
            text = handle.read()
        self.write({os.path.relpath(self.doc, self.root): "\n".join(l for l in text.split("\n")
                                                                    if not l.startswith(("- lost:", "- a lost line", "- [ ]")))})
        self.commit("the losses deleted by hand")
        self.assertEqual(self.merge_line(), ("block", "tidy-merge: ### Equivalence does not hold yet — its lines were "
                                                      "changed by hand — run `spry.py tidy merge SL-1` again"))

    def test_the_base_is_origins_main_when_the_clone_has_it(self):
        """Review: merge-check reads the record against origin/<main>, so tidy-merge writes it against that."""
        remote = tempfile.mkdtemp()
        self.addCleanup(rmtree, remote)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
        self.git("remote", "add", "origin", remote)
        self.git("push", "-q", "origin", "main")
        self.git("checkout", "-q", "main")
        self.write({"src/other.py": "X = 1\n"})
        self.commit("main moves on")
        self.git("push", "-q", "origin", "main")
        self.git("reset", "-q", "--hard", "HEAD~1")
        self.git("checkout", "-q", "sl-1-merge")
        self.git("fetch", "-q", "origin")
        self.git("rebase", "-q", "origin/main")
        lines, held = self.prove(self.MERGED)
        self.assertTrue(held)
        self.assertIn("against origin/main at", lines[1])
        self.record(lines)
        self.assertEqual(spry.merge_check(spry.Project(self.root), "SL-1", "origin/main") and
                         spry.equivalence_state(spry.Project(self.root), spry.Project(self.root).items["SL-1"], "origin/main"),
                         (True, "nothing lost, every item read"))

    def test_a_table_test_lists_its_rows_and_its_tests_are_found_by_name(self):
        lines = ("import { lend } from './lend'\n\nit.each([\n  [3, 'limit'],\n  [2, 'ok'],\n])('lends %s', (n, want) => {\n"
                 "  expect(lend(n)).toBe(want)\n})\n\ntest('renews', () => {\n  expect(renew(1)).toBe(1)\n})\n").split("\n")
        bodies = spry.test_bodies(lines)
        self.assertEqual(sorted(bodies), ["(outside any test)", "lends %s", "renews"])
        self.assertEqual(spry.asserted(bodies["renews"]), [("expect(renew(1)).toBe(1)", "expect(renew(1)).toBe(1)")])
        first, _last, name = spry.table_tests(lines)[0]
        self.assertEqual(spry.table_row_count(lines, first, name), 2)


if __name__ == "__main__":
    unittest.main()
