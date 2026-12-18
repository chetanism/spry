"""The affected tests' retry of only the files that failed (`tests.retry_files`), and the step log's
package-qualified paths. Lines taken from a real red pulse-v2 run under turbo (fixtures/turbo-red.txt).
`python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403

RED = open(os.path.join(HERE, "fixtures", "turbo-red.txt"), encoding="utf-8").read()
CLOSURE, RESTRICTION = "apps/platform/src/closure.test.tsx", "apps/platform/src/restriction.test.tsx"


class RetryFiles(unittest.TestCase):
    def tree(self, platform_script="vitest run", files=None):
        config = {"main_branch": "main", "tests": {"match": ["**/*.test.ts", "**/*.test.tsx"], "retry_files": True},
                  "falsify": {"runners": [{"match": ["**"], "cwd": "package", "command": "pnpm vitest run {files}"}]}}
        t = Tree({"spry/spry.config.json": json.dumps(config),
                  "package.json": json.dumps({"name": "pulse", "scripts": {"test:affected": "turbo run test --continue"}}),
                  "apps/platform/package.json": json.dumps({"name": "@pulse/platform", "scripts": {"test": platform_script}}),
                  "packages/ui/package.json": json.dumps({"name": "@pulse/ui", "scripts": {"test": "vitest run"}}),
                  "packages/db/package.json": json.dumps({"name": "@pulse/db", "scripts": {"test": "vitest run"}}),
                  CLOSURE: "x", RESTRICTION: "x", "apps/platform/src/suspend.test.tsx": "x",
                  "packages/ui/src/closure.test.tsx": "x", "packages/db/src/tenancy.test.ts": "x", **(files or {})})
        self.addCleanup(rmtree, t.root, True)
        subprocess.run(["git", "init", "-q", t.root], check=True)
        subprocess.run(["git", "-C", t.root, "add", "-A"], check=True)
        return t.project()

    def plan(self, project, output=RED, command="pnpm test:affected"):
        return spry.rerun_plan(project, command, project.root, output)

    def test_a_finished_turbo_run_reruns_its_failed_files_with_their_package_folders(self):
        self.assertEqual(self.plan(self.tree()), ([CLOSURE, RESTRICTION], ""))

    def test_a_task_runner_whose_totals_do_not_add_up_takes_today_s_path(self):
        files, why = self.plan(self.tree(), RED.replace("6 successful, 7 total", "6 successful, 8 total"))
        self.assertEqual((files, why), ([], "the task runner's totals do not account for every task"))
        files, why = self.plan(self.tree(), RED.replace(" Tasks:    6 successful, 7 total\n", ""))
        self.assertEqual(files, [], "prefixed lines with no totals: a cancelled task would be invisible")

    def test_a_failed_task_whose_summary_counts_more_files_than_it_names_takes_today_s_path(self):
        files, why = self.plan(self.tree(), RED.replace("Test Files  2 failed | 11", "Test Files  3 failed | 10"))
        self.assertEqual((files, why), ([], "@pulse/platform#test counts 3 failed test files and names 2"))
        killed = "\n".join(line for line in RED.split("\n") if "Test Files  2 failed" not in line)
        self.assertIn("printed no summary", self.plan(self.tree(), killed)[1], "a task killed mid-run prints none")

    def test_an_error_outside_any_file_takes_today_s_path(self):
        for marker in ("⎯⎯⎯ Unhandled Errors ⎯⎯⎯", "   Errors  1 error", "ERROR: Coverage for lines (79%) does not meet",
                       " ERR_PNPM_RECURSIVE_RUN_FIRST_FAIL  @pulse/ui@ test: `vitest run`"):
            with self.subTest(marker):
                files, why = self.plan(self.tree(), RED + "@pulse/platform:test: " + marker + "\n")
                self.assertEqual(files, [])
                self.assertIn("did not finish", why)

    def test_a_second_pass_where_it_hides_takes_today_s_path(self):
        self.assertIn("more than one command", self.plan(self.tree(), command="pnpm a && pnpm b")[1])
        self.assertIn("@pulse/platform's `test` script runs more than one pass",
                      self.plan(self.tree("vitest run --project unit && vitest run --project integration"))[1])
        project = self.tree(files={"package.json": json.dumps({"scripts": {"test:affected": "turbo run test; pnpm x"}})})
        self.assertIn("script test:affected runs more than one pass", self.plan(project)[1], "a root script it names")
        project = self.tree(files={"scripts/first.ts": "const DEFAULT = 'pnpm test:affected --continue && pnpm stmts';\n"
                                                       "if (a && b) run(DEFAULT);\n"})
        self.assertIn("scripts/first.ts runs more than one pass", self.plan(project, command="node scripts/first.ts")[1])
        project = self.tree(files={"scripts/first.ts": "if (a && b) run('pnpm test:affected --continue');\n"})
        self.assertEqual(self.plan(project, command="node scripts/first.ts")[1], "", "code outside a string is not a command")

    def test_a_bail_in_a_failed_package_s_config_or_what_it_imports_takes_today_s_path(self):
        project = self.tree(files={"apps/platform/vitest.config.ts": "import shared from '../../vitest.shared.ts'\n",
                                   "vitest.shared.ts": "export default { test: { bail: 1 } }\n"})
        self.assertIn("vitest.shared.ts sets bail", self.plan(project)[1])
        project = self.tree(files={"apps/platform/vitest.config.ts": "export default { test: { bail: 0 } }\n"})
        self.assertEqual(self.plan(project)[1], "", "bail: 0 never stops a run")
        project = self.tree(files={"packages/ui/vitest.config.ts": "export default { test: { bail: 1 } }\n"})
        self.assertEqual(self.plan(project)[1], "", "a package that passed ran to its end, bail or not")

    def test_a_run_cut_short_by_bail_takes_today_s_path_wherever_bail_was_set(self):
        project = self.tree()
        vitest = " FAIL  apps/platform/src/closure.test.tsx > x\n Test Files  1 failed | 1 passed (6)\n"
        self.assertEqual(self.plan(project, vitest, "pnpm vitest run")[1], "vitest counted 2 of 6 test files: the run stopped early")
        jest = " FAIL  apps/platform/src/closure.test.tsx\nTest Suites: 1 failed, 1 of 6 total\n"
        self.assertIn("jest ran only some", self.plan(project, jest, "npx jest")[1])
        self.assertIn("stops at the first failure", self.plan(project, vitest.replace("(6)", "(2)"), "npx jest -b")[1])
        project = self.tree(files={"vitest.unit.config.ts": "export default { test: { bail: 2 } }\n"})
        self.assertIn("vitest.unit.config.ts sets bail",
                      self.plan(project, vitest.replace("(6)", "(2)"), "pnpm vitest run -c vitest.unit.config.ts")[1])
        project = self.tree(files={"apps/platform/package.json": json.dumps(
            {"name": "@pulse/platform", "scripts": {"test": "vitest run"}, "jest": {"bail": 1}})})
        self.assertIn("jest's bail", self.plan(project)[1])

    def test_the_readers_follow_a_package_script_and_flags_and_refuse_a_runner_of_many(self):
        two = "vitest run --project unit && vitest run --project integration"
        for command in ("pnpm -C apps/platform test", "pnpm --filter @pulse/platform test", "yarn workspace @pulse/platform test"):
            with self.subTest(command):
                one = " FAIL  apps/platform/src/closure.test.tsx > x\n Test Files  1 failed | 4 passed (5)\n"
                files, why = self.plan(self.tree(two), one, command)
                self.assertIn("runs more than one pass", why)
        project = self.tree(files={"package.json": json.dumps({"scripts": {"test:affected": "run-s test:unit test:int"}})})
        self.assertIn("more than one pass", self.plan(project)[1])
        project = self.tree(files={"scripts/t.ts": "run('pnpm vitest run; pnpm test:statements');\nconsole.log('a; b');\n"})
        self.assertIn("scripts/t.ts runs more than one pass",
                      self.plan(project, command="node --experimental-strip-types scripts/t.ts")[1])
        project = self.tree(files={"scripts/t.ts": "console.log('done; all good');\n"})
        self.assertEqual(self.plan(project, command="node scripts/t.ts")[1], "", "a message is not a command")
        self.assertIn("more than one command", self.plan(self.tree(), command="pnpm a\npnpm b")[1])

    def test_a_step_s_related_command_must_be_the_runner_itself(self):
        """CH-234: connect's `related.ts` runs vitest once a package; `b` died with no summary, `a`'s still added up."""
        one = " FAIL  apps/platform/src/closure.test.tsx > x\n Test Files  1 failed | 4 passed (5)\n"
        project = self.tree(files={"related.ts": "for (const dir of dirs) exec('vitest related --run');\n"})
        direct = lambda command: spry.rerun_plan(project, command + " src/a.ts", project.root, one, direct=True)
        for command in ("vitest related --run", "pnpm exec vitest related --run", "npx jest --findRelatedTests",
                        "nice -n 10 pnpm vitest related --run", "yarn vitest related --run", "CI=1 pnpm -s exec vitest related",
                        "npm exec -- vitest related", "npx --no-install vitest related", "./node_modules/.bin/vitest related"):
            self.assertEqual(direct(command), ([CLOSURE], ""), command)
        for command in ("nice -n 10 node related.ts", "pnpm related", "bash related.sh", "pnpm --filter ./apps/* exec vitest related",
                        "pnpm -r exec vitest related", "turbo run test", "make related", "CI=$(node per.js) vitest related"):
            files, why = direct(command)
            self.assertEqual(files, [], command)
            self.assertIn("one run of the test runner itself", why, command)
        self.assertIn("more than one command", direct("vitest related --run a & vitest run")[1], "the first may die unseen")
        self.assertEqual(direct("vitest related --run 'app/a&b.ts' 2>&1")[0], [CLOSURE], "a file name, and a redirect")
        project = self.tree(files={"package.json": json.dumps({"scripts": {"vitest": "node per.js"}}), "per.js": "each(run)\n"})
        for command, files in (("pnpm vitest related", []), ("yarn vitest related", []), ("pnpm exec vitest related", [CLOSURE])):
            self.assertEqual(spry.rerun_plan(project, command + " src/a.ts", project.root, one, direct=True)[0], files, command)
        bare = one + 'Jest: "global" coverage threshold for lines (90%) not met: 66.66%\n'
        self.assertEqual(spry.rerun_plan(project, "npx jest src/a.ts", project.root, bare, direct=True)[0], [])

    def test_a_name_as_printed_that_two_files_end_takes_today_s_path(self):
        project = self.tree(files={"src/closure.test.tsx": "x"})
        bare = " FAIL  src/closure.test.tsx > x\n Test Files  1 failed | 4 passed (5)\n"
        self.assertEqual(self.plan(project, bare, "pnpm -C apps/platform vitest run")[1],
                         "src/closure.test.tsx: more than one test file has that name", "the root file is no surer than the rest")

    def test_a_file_no_runner_takes_is_a_reason_not_a_red(self):
        project = self.tree()
        project.config["falsify"]["runners"][0]["match"] = ["packages/**"]
        self.assertEqual(self.plan(project), ([], f"no falsify runner matches {CLOSURE}"))

    def test_a_file_that_failed_in_one_vitest_project_is_not_rerun_by_a_runner_pinned_to_a_project(self):
        project = self.tree()
        project.config["falsify"]["runners"][0]["command"] = "pnpm vitest run --project unit {files}"
        self.assertIn("--project", self.plan(project)[1])

    def test_without_a_task_runner_the_summaries_must_count_every_named_file(self):
        project = self.tree()
        one = " ❯ src/a.test.ts (2 tests | 1 failed)\n FAIL  apps/platform/src/closure.test.tsx > x\n Test Files  1 failed | 4 passed (5)\n"
        self.assertEqual(self.plan(project, one, "pnpm vitest run"), ([CLOSURE], ""))
        self.assertIn("count 2 failed test files and the output names 1",
                      self.plan(project, one.replace("1 failed | 4 passed (5)", "2 failed | 4 passed (6)"), "pnpm vitest run")[1])
        pytest = "FAILED tests/test_a.py::test_x - boom\n===== 1 failed, 3 passed in 0.2s =====\n"
        self.assertEqual(self.plan(project, pytest, "pytest")[1], "no summary counts the failed test files",
                         "pytest counts tests, not files: the py module declares no summary")

    def test_a_name_that_is_not_one_test_file_takes_today_s_path(self):
        project = self.tree()
        bare = " FAIL  src/closure.test.tsx > x\n Test Files  1 failed | 4 passed (5)\n"
        self.assertEqual(self.plan(project, bare, "pnpm vitest run")[1],
                         "src/closure.test.tsx: more than one test file has that name")
        gone = " FAIL  src/gone.test.tsx > x\n Test Files  1 failed (1)\n"
        self.assertEqual(self.plan(project, gone, "pnpm vitest run")[1], "src/gone.test.tsx: no such test file")

    def test_more_failed_files_than_retry_max_takes_today_s_path(self):
        project = self.tree()
        project.config["tests"]["retry_max"] = 1
        self.assertEqual(self.plan(project)[1], "2 test files failed, more than tests.retry_max (1)")


class RunFiles(unittest.TestCase):
    def project(self, command):
        config = {"main_branch": "main", "tests": {"match": ["**/*.test.ts"]},
                  "falsify": {"runners": [{"match": ["**"], "cwd": "root", "command": command + " # {files}"}]}}
        t = Tree({"spry/spry.config.json": json.dumps(config), "src/a.test.ts": "x", "src/b.test.ts": "x"})
        self.addCleanup(rmtree, t.root, True)
        return t.project()

    def run_files(self, command):
        project = self.project(command)
        return spry.run_test_files(project, spry.group_files(project, ["src/a.test.ts", "src/b.test.ts"]), lambda _t: None, [])

    def test_a_run_that_leaves_out_a_file_it_was_given_passes_nothing(self):
        failed = self.run_files("printf ' ✓ src/a.test.ts (2 tests) 5ms\\n'")
        self.assertEqual(failed[0][3], ["src/b.test.ts"], "b ran no test")
        self.assertEqual(self.run_files("printf 'No test files found, exiting with code 0\\n'")[0][3],
                         ["src/a.test.ts", "src/b.test.ts"])
        self.assertEqual(self.run_files("printf ' ✓ src/a.test.ts (1 test)\\n ✓ src/b.test.ts (1 test)\\n'"), [])
        self.assertEqual(self.run_files("true"), [], "a runner that prints no file is judged by its exit code")

    def test_only_the_files_still_failing_are_named(self):
        failed = self.run_files("printf ' FAIL  src/b.test.ts > x\\n'; exit 1")
        self.assertEqual(failed[0][3], ["src/b.test.ts"])
        self.assertEqual(self.run_files("exit 1")[0][3], ["src/a.test.ts", "src/b.test.ts"], "none named: all of them")


class Rescued(unittest.TestCase):
    def test_pace_names_the_files_a_rerun_rescued_twice_or_more(self):
        def gate(*files):
            return {"steps": [], "rerun": 3.0, "rescued": list(files)}
        chosen = [{"id": "SL-1", "gates": [gate("a.test.ts"), gate("a.test.ts", "b.test.ts")]},
                  {"id": "SL-2", "gates": [gate("a.test.ts"), {"steps": [], "rerun": 2.0}]}]
        rows = spry.pace_rescued(chosen)
        self.assertIn("## Rescued by a retry", rows)
        self.assertIn("of 4 such reruns", rows[3])
        self.assertEqual([r for r in rows if r.startswith("| `")], ["| `a.test.ts` | 3 | 2 |"], "b.test.ts once: not yet a pattern")
        self.assertEqual(spry.pace_rescued([{"id": "SL-1", "gates": [{"steps": []}]}]), [])


class PackagePaths(unittest.TestCase):
    def test_a_task_s_paths_carry_its_package_folder_and_namesakes_stay_apart(self):
        dirs = {"@pulse/platform": "apps/platform", "@pulse/ui": "packages/ui"}
        self.assertEqual(spry.failing_files(RED, dirs), [CLOSURE, RESTRICTION])
        ran = spry.ran_files(RED, dirs)
        self.assertEqual(ran["packages/ui/src/closure.test.tsx"], 0.3)
        self.assertEqual(ran[CLOSURE], 3.7, "the badge `unit`, colour stripped, is read")
        self.assertIn("src/tenancy.test.ts", ran, "a package no manifest names keeps the path it printed")
        self.assertEqual(spry.failing_files(RED), ["src/closure.test.tsx", "src/restriction.test.tsx"], "no dirs: as printed")

    def test_the_ts_module_maps_package_names_to_folders_from_git(self):
        t = Tree({"package.json": '{"name": "root"}', "apps/web/package.json": '{"name": "@x/web"}',
                  "apps/web/node_modules/dep/package.json": '{"name": "dep"}', "bad/package.json": "{"})
        self.addCleanup(rmtree, t.root, True)
        subprocess.run(["git", "init", "-q", t.root], check=True)
        subprocess.run(["git", "-C", t.root, "add", "-A", "-f"], check=True)
        self.assertEqual(spry.ts_package_dirs(unittest.mock.Mock(root=t.root)), {"root": "", "@x/web": "apps/web"})


if __name__ == "__main__":
    unittest.main()
