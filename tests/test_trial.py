"""Tests of `spry.py trial`: spry on a project that has not adopted it, and nothing of it left in git."""
from common import *  # noqa: F401,F403

PLUGIN = os.path.join(REPO, "plugins", "spry")


class Trial(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(rmtree, self.tmp, True)
        self.root = os.path.join(self.tmp, "my app")
        self.put("src/a.py", "def a():\n    return 1\n")
        self.put("web/a.ts", "export const a = 1\n")
        self.run_git = git_repo(self.root)

    def put(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def read(self, rel):
        with open(os.path.join(self.root, rel), encoding="utf-8") as handle:
            return handle.read()

    def status(self):
        return subprocess.run(["git", "status", "--porcelain"], cwd=self.root, capture_output=True, text=True, check=True).stdout

    def trial(self, *args, root=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = spry.main(["--root", root or self.root, "trial", *args])
            except SystemExit as stop:
                return 1, out.getvalue() + str(stop)
        return code, out.getvalue() + err.getvalue()

    def hook(self, name="session", cwd=None):
        return spry.agent_hook(name, json.dumps({"cwd": cwd or self.root, "source": "startup"}))

    def test_git_never_sees_a_trial_and_it_leaves_nothing(self):
        before = self.status()
        code, out = self.trial("init", "--test", "pytest -q", root=os.path.join(self.root, "src"))
        self.assertEqual((code, self.status()), (0, before), out)
        self.assertTrue(os.path.isfile(os.path.join(self.root, ".spry-trial", "config.json")), "at the top, wherever it is started")
        self.put(".spry-trial/plans/x.md", "x\n")
        self.trial("brief", "src/a.py")
        self.trial("done", "one")
        self.assertEqual(self.status(), before)
        code, out = self.trial("remove")
        self.assertIn("- plans/x.md", out)
        self.assertTrue(os.path.isdir(os.path.join(self.root, ".spry-trial")), "the list deletes nothing")
        self.assertEqual(self.trial("remove", "--yes")[0], 0)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry-trial")))
        self.assertEqual(self.status(), before)
        self.assertEqual(self.trial("card")[0], 2)

    def test_every_check_starts_on_and_each_turns_off_and_on_alone(self):
        self.trial("init", "--off", "review", "--test", "npm test")
        config = json.loads(self.read(".spry-trial/config.json"))
        self.assertEqual(config["checks"], {"plan": True, "follow": True, "tests": True, "review": False})
        code, out = self.trial("init", "--off", "plan")
        config = json.loads(self.read(".spry-trial/config.json"))
        self.assertEqual((config["checks"]["review"], config["checks"]["plan"], config["test"]), (False, False, "npm test"), "the rest is kept")
        self.assertIn('Say "turn on review"', out)
        self.trial("init", "--on", "review", "--on", "plan")
        self.assertTrue(all(json.loads(self.read(".spry-trial/config.json"))["checks"].values()))
        self.assertEqual(self.trial("init", "--on", "plan", "--off", "plan")[0], 1)

    def test_it_refuses_where_it_cannot_help(self):
        bare = os.path.join(self.tmp, "bare")
        os.makedirs(bare)
        self.assertIn("not a git repository", self.trial("init", root=bare)[1])
        self.put("spry/spry.config.json", "{}")
        self.assertIn("has spry already", self.trial("init")[1])
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry-trial")))

    def test_the_session_hook_says_one_short_line_and_only_in_a_trial(self):
        for name in spry.AGENT_HOOKS:
            self.assertEqual(self.hook(name), (0, None), "silent without a trial")
        self.trial("init", "--off", "tests")
        said = self.hook(cwd=os.path.join(self.root, "src"))[1]["hookSpecificOutput"]["additionalContext"]
        self.assertIn("checks on: plan, follow, review.", said)
        self.assertNotIn("\n", said)
        self.assertLess(len(said.replace(spry.trial_rules(), "")), 220)
        self.assertTrue(os.path.isfile(os.path.join(PLUGIN, "process", "trial.md")))
        self.assertEqual({n: self.hook(n)[1] for n in spry.AGENT_HOOKS if n != "session"}, {n: None for n in spry.AGENT_HOOKS if n != "session"})
        with unittest.mock.patch.dict(os.environ, {"SPRY_HOOKS": "off"}):
            self.assertEqual(self.hook(), (0, None))
        self.put(".spry-trial/config.json", "{")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.hook(), (0, None), "a broken file never stops a session")

    def test_a_brief_gives_the_conventions_of_the_files_named(self):
        self.trial("init", "--test", "pytest -q")
        self.put(".spry-trial/conventions/py.md", "---\napplies_to: [src/**/*.py]\n---\n- short names — house style\n")
        self.put(".spry-trial/conventions/web.md", "---\napplies_to: [web/*.{ts,tsx}]\n---\n- no default export — grep\n")
        self.put(".spry-trial/conventions/all.md", "- say why in a comment — asked\n")
        out = self.trial("brief", "src/a.py")[1]
        self.assertIn("pytest -q", out)
        self.assertIn("short names", out)
        self.assertIn("say why", out)
        self.assertNotIn("default export", out)
        self.assertNotIn("applies_to", out)
        self.assertIn("default export", self.trial("brief", os.path.join(self.root, "web", "a.ts"))[1], "a full path is one too")
        self.trial("init", "--off", "follow")
        self.assertNotIn("short names", self.trial("brief", "src/a.py")[1])

    def test_the_reviewer_gets_its_checks_and_the_diff_with_new_files(self):
        self.trial("init")
        self.assertIn("nothing changed", self.trial("review")[1])
        self.put("src/a.py", "def a():\n    return 2\n")
        self.put("src/new file.py", "NEW = 1\n")
        self.put("web/a.ts", "export const a = 9\n")
        out = self.trial("review", "src")[1]
        for part in ("## For the reviewer", "#### Break it", "+    return 2", "+NEW = 1"):
            self.assertIn(part, out)
        self.assertNotIn("a = 9", out)
        self.assertNotIn(".spry-trial/config.json", out)
        self.run_git("add", "-A")
        self.run_git("commit", "-qm", "change")
        self.assertIn("+NEW = 1", self.trial("review", "--base", "HEAD~1")[1])
        self.assertEqual(self.trial("review", "--base", "nope")[0], 1)

    def test_the_card_counts_the_log_and_comes_every_third_change(self):
        self.trial("init")
        self.assertIn("We have not measured how much", self.trial("card")[1])
        self.trial("brief", "src/a.py")
        self.put(".spry-trial/open", f"{time.time() - 600:.0f}\n")
        self.trial("brief", "web/a.ts", "--also")
        self.assertNotIn("Your spry trial", self.trial("done", "one", "--tests", "2", "--found", "3", "--fixed", "2")[1])
        self.assertNotIn("Your spry trial", self.trial("done", "two", "--tests", "1")[1])
        out = self.trial("done", "three")[1]
        self.assertIn("Changes: 3 · tests added: 3 · found by the review: 3, fixed: 2 · areas learned: 0", out)
        self.assertIn("about 10", out, "only the change whose start is known, and `--also` keeps its clock")
        self.assertIn("/spry:adopt", out)
        self.assertEqual(self.trial("done", "x", "--found", "1", "--fixed", "2")[0], 1)
        self.put("spry/module.py", "x\n")
        self.assertNotIn("!", self.trial("done", "four")[1], "a project's own folder of that name")
        self.put("spry/plan/x.md", "x\n")
        self.assertIn("spry/plan/x.md", self.trial("done", "five")[1])

    def test_a_worktree_shares_the_trial_and_reviews_its_own_diff(self):
        self.trial("init", "--test", "pytest -q")
        self.put(".spry-trial/conventions/py.md", "---\napplies_to: [src/*.py]\n---\n- short names — house style\n")
        self.put("src/a.py", "MAIN = 1\n")
        for where in (os.path.join(self.root, ".claude", "worktrees", "f"), os.path.join(self.tmp, "beside")):
            self.run_git("worktree", "add", "-q", "-b", os.path.basename(where), where)
            with open(os.path.join(where, "src", "a.py"), "w", encoding="utf-8") as handle:
                handle.write("TREE = 1\n")
            out = self.trial("review", "src/a.py", root=where)[1]
            self.assertIn("+TREE = 1", out)
            self.assertNotIn("MAIN", out)
            self.assertIn("short names", self.trial("brief", "src/a.py", root=where)[1])
            self.assertIsNotNone(self.hook(cwd=where)[1])
            self.trial("init", "--off", "plan", root=where)
            self.assertFalse(os.path.exists(os.path.join(where, ".spry-trial")), "one trial, in the main checkout")

    def test_another_repository_inside_the_project_is_not_in_the_trial(self):
        self.trial("init", "--test", "mine")
        self.put("nested/x.py", "x\n")
        git_repo(os.path.join(self.root, "nested"))
        nested = os.path.join(self.root, "nested")
        self.assertEqual((self.trial("card", root=nested)[0], self.hook(cwd=nested)), (2, (0, None)))
        self.trial("init", "--test", "theirs", root=nested)
        self.assertEqual(json.loads(self.read(".spry-trial/config.json"))["test"], "mine")

    def test_the_review_hides_nothing(self):
        self.trial("init")
        self.put(".gitattributes", "*.py diff=quiet\n")
        self.put(".gitignore", "gen.py\n")
        self.run_git("add", "-A")
        self.run_git("commit", "-qm", "attributes")
        self.run_git("config", "diff.quiet.textconv", "true")
        self.put("src/a.py", "def a():\n    return 2\n")
        self.put("gen.py", "x\n")
        self.put("web/a.ts", "changed\n")
        self.put("nested/x.py", "x\n")
        git_repo(os.path.join(self.root, "nested"))
        out = self.trial("review", "src/a.py", "src/typo.py", "gen.py")[1]
        self.assertIn("+    return 2", out, "a text converter does not empty it")
        self.assertIn("! named, not in the diff: src/typo.py (nothing changed there", out)
        self.assertIn("! named, not in the diff: gen.py (git ignores it", out)
        self.assertRegex(out, r"! changed too, not shown: .*web/a\.ts.*nested/")
        self.assertIn("! new, not shown: nested/ (a git repository", self.trial("review")[1])

    def test_a_review_before_the_first_commit(self):
        bare = os.path.join(self.tmp, "young")
        os.makedirs(bare)
        subprocess.run(["git", "init", "-q", bare], check=True)
        with open(os.path.join(bare, "a.py"), "w", encoding="utf-8") as handle:
            handle.write("NEW = 1\n")
        self.assertEqual(self.trial("init", root=bare)[0], 0)
        self.assertIn("+NEW = 1", self.trial("review", "a.py", root=bare)[1])
        subprocess.run(["git", "add", "a.py"], cwd=bare, check=True)
        self.assertIn("+NEW = 1", self.trial("review", root=bare)[1])

    def test_a_folder_that_is_not_the_trials_is_left_alone(self):
        self.put(".spry-trial/notes.md", "mine\n")
        self.assertIn("is no trial's", self.trial("init")[1])
        self.assertIn("nothing was deleted", self.trial("remove", "--yes")[1])
        self.run_git("add", "-A")
        self.run_git("commit", "-qm", "ours")
        self.assertIn("git tracks", self.trial("init")[1])
        self.assertEqual((self.read(".spry-trial/notes.md"), self.status()), ("mine\n", ""))

    @unittest.skipIf(os.name == "nt", "a link needs a right Windows does not give")
    def test_a_link_is_never_followed_out_of_the_project(self):
        away = os.path.join(self.tmp, "away")
        os.makedirs(away)
        os.symlink(away, os.path.join(self.root, ".spry-trial"))
        self.assertIn("is a link", self.trial("init")[1])
        self.assertIn("nothing was deleted", self.trial("remove", "--yes")[1])
        self.assertEqual(os.listdir(away), [])
        os.remove(os.path.join(self.root, ".spry-trial"))
        self.trial("init")
        self.put(".spry-trial/conventions/py.md", "---\napplies_to: [src/*.py]\n---\n- short names — house style\n")
        os.symlink(self.root, os.path.join(self.tmp, "link"))
        self.assertIn("short names", self.trial("brief", os.path.join(self.tmp, "link", "src", "a.py"))[1])

    def test_a_damaged_file_never_stops_a_trial(self):
        self.trial("init")
        folder = os.path.join(self.root, ".spry-trial")
        with open(os.path.join(folder, "conventions", "ps.md"), "wb") as handle:
            handle.write("- from PowerShell — asked\r\n".encode("utf-16"))
        with open(os.path.join(folder, "log"), "wb") as handle:
            handle.write(b'\xff\xfa\n{"title": "old", "tests": 1}')
        self.put(".spry-trial/open", "inf\n")
        self.assertIn("from PowerShell", self.trial("brief", "src/a.py", "--also")[1])
        self.assertEqual(self.trial("done", "one", "--tests", "2")[0], 0)
        self.assertIn("Changes: 2 · tests added: 3", self.trial("card")[1])
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            spry.command_parser().parse_args(["trial", "done", "x", "--tests", "-3"])
        os.remove(os.path.join(folder, "config.json"))
        self.assertEqual(self.trial("remove", "--yes")[0], 0)
        self.assertFalse(os.path.exists(folder))

    def test_with_every_check_off_a_session_hears_nothing(self):
        self.trial("init", *[a for name in spry.TRIAL_CHECKS for a in ("--off", name)])
        self.assertEqual(self.hook(), (0, None))


if __name__ == "__main__":
    unittest.main()
