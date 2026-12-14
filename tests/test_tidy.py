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


if __name__ == "__main__":
    unittest.main()
