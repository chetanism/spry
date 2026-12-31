"""What a gate may take as already passed (`step_keys`, `green_stamp`, `keep_passes`): never a red, a forced run,
code edited under the run, another command or another document. `python3 tests/test_spry.py` runs every file."""
import signal

from common import *  # noqa: F401,F403


class Clone(unittest.TestCase):
    """A clone whose gate runs `lint` and `types`, the affected tests, and `scan`, which reads a register under spry/.
    Each step appends its name to a log outside the tree, and is red while `<its name>.red` exists beside it."""

    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.addCleanup(rmtree, self.out)
        self.root = os.path.join(self.out, "tree")
        os.makedirs(self.root)
        self.config(scan={"inputs": ["spry/knowledge/register.txt"], "reuse": False})
        self.write({"src/a.py": "x = 1\n", "spry/knowledge/register.txt": "ok\n", ".gitignore": ".spry/\n",
                    "spry/plan/M-1-m/README.md": "---\nid: M-1\ntitle: m\nstate: draft\n---\n# M-1\n"})
        self.git("init", "-q", "-b", "main")
        self.commit("base")
        remote = os.path.join(self.out, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
        self.git("remote", "add", "origin", remote)
        self.git("push", "-q", "origin", "main")
        self.git("checkout", "-q", "-b", "sl-1")
        self.write({"src/a.py": "x = 2\n"})

    def step(self, name, more=""):
        out = self.out.replace(os.sep, "/")
        return f"echo {name} >> {out}/ran; test ! -e {out}/{name}.red" + more

    def config(self, scan=None, checks=None, **tests):
        value = {"main_branch": "main", "checks": {"fast": checks or [{"name": n, "run": self.step(n)} for n in ("lint", "types")]},
                 "tests": {"match": ["tests/test_*.py"], "affected": self.step("tests"),
                           "always": [{"name": "scan", "run": self.step("scan", " && grep -q ok spry/knowledge/register.txt"),
                                       **(scan or {})}], **tests}}
        self.write({"spry/spry.config.json": json.dumps(value)})

    def write(self, files):
        for path, text in files.items():
            full = os.path.join(self.root, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], cwd=self.root, check=True,
                              capture_output=True, text=True).stdout

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def red(self, name, on=True):
        path = os.path.join(self.out, name + ".red")
        if on:
            open(path, "w").close()
        else:
            os.remove(path)

    def gate(self, **given):
        """(exit code, the steps it ran, what it said)"""
        log = os.path.join(self.out, "ran")
        if os.path.exists(log):
            os.remove(log)
        said, self.seen = [], {}
        code = spry.gate(spry.Project(self.root), say=said.append, seen=self.seen, **given)
        return code, self.text(log).split(), said

    def text(self, path):
        if not os.path.exists(path):
            return ""
        with open(path, encoding="utf-8") as handle:
            return handle.read()

    ALL = ["lint", "types", "tests", "scan"]

    def state(self):
        return spry.code_state(spry.Project(self.root, load=False))


class Reuse(Clone):
    # ---- one content, one fingerprint

    def test_the_same_content_is_the_same_code_before_and_after_its_commit(self):
        self.write({"src/new.py": "n = 1\n", "src/sub dir/é.py": "e = 1\n"})
        os.remove(os.path.join(self.root, ".gitignore"))
        self.write({".git/info/exclude": ".spry/\n"})
        dirty = self.state()
        self.assertNotIn(".gitignore", dirty.files, "a deleted file is not there")
        self.assertEqual(self.gate()[:2], (0, self.ALL))
        self.git("add", "-A")
        self.assertEqual(self.state().code, dirty.code, "staged")
        self.commit("the same")
        self.assertEqual((self.state().code, self.state().files), (dirty.code, dirty.files), "committed")
        code, ran, said = self.gate()
        self.assertEqual((code, ran), (0, []), said)
        self.assertEqual(self.seen["skipped"], "stamp")
        self.write({"src/new.py": "n = 2\n"})
        self.assertNotEqual(self.state().code, dirty.code)

    @unittest.skipIf(os.name == "nt", "no executable bit, no plain symlinks")
    def test_a_mode_and_a_link_count_as_git_would_commit_them(self):
        before = self.state().code
        os.chmod(os.path.join(self.root, "src/a.py"), 0o755)
        self.assertNotEqual(self.state().code, before, "a script that gained its executable bit")
        os.symlink("a.py", os.path.join(self.root, "src/link.py"))
        dirty = self.state()
        self.assertTrue(dirty.files["src/link.py"].startswith("120000 "))
        self.commit("both")
        self.assertEqual(self.state().files, dirty.files)

    def test_outside_git_or_when_git_cannot_say_the_gate_runs(self):
        with unittest.mock.patch.object(spry, "tree_files", lambda _p: None):
            self.assertEqual([self.gate()[:2] for _ in range(2)], [(0, self.ALL)] * 2)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry", "green")))
        self.assertEqual(spry.step_passes(spry.Project(self.root, load=False)), {})

    # ---- a pass that must not stand

    def test_a_forced_red_takes_back_the_green_before_it(self):
        self.assertEqual(self.gate()[0], 0)
        self.red("tests")
        self.assertEqual(self.gate(force=True)[0], 1)
        code, ran, said = self.gate()
        self.assertEqual((code, ran), (1, []), said)
        self.assertTrue(any("not run again" in x for x in said), said)
        project = spry.Project(self.root)
        self.assertIsNone(spry.green_stamp(project, self.state(), spry.branch_changes(project)))
        self.assertEqual(spry.shared_greens(spry.Project(self.root, load=False)), [], "nor in the clone's")
        self.red("tests", False)
        self.assertEqual(self.gate(force=True)[:2], (0, self.ALL))

    def test_a_forced_run_reads_no_pass_and_a_killed_one_leaves_none(self):
        self.assertEqual(self.gate()[0], 0)
        real = subprocess.run

        def killed(*args, **kwargs):
            if "echo types" in str(kwargs.get("args", args)):
                raise KeyboardInterrupt
            return real(*args, **kwargs)
        with unittest.mock.patch.object(spry.subprocess, "run", killed), self.assertRaises(KeyboardInterrupt):
            self.gate(force=True)
        self.assertEqual(self.gate()[:2], (0, self.ALL), "the stamp and every pass went before the forced run began")

    def test_code_edited_under_a_run_is_neither_stamped_nor_kept(self):
        self.write({"src/a.py": "x = 'broken'\n"})
        path = os.path.join(self.root, "src/a.py").replace(os.sep, "/")
        self.config(affected=self.step("tests", f"; echo mended > {path}; grep -q mended {path}"))
        code, ran, said = self.gate()
        self.assertEqual((code, ran), (0, self.ALL))
        self.assertEqual(self.seen["moved"], ["src/a.py"])
        self.assertTrue(any("src/a.py changed while the gate ran" in x for x in said), said)
        self.assertFalse(any("stamped;" in x for x in said), said)
        self.write({"src/a.py": "x = 'broken'\n"})
        self.assertEqual(self.gate()[1], self.ALL, "nothing it passed is known to have passed on this code")

    def test_a_red_on_code_edited_under_the_run_is_not_held_against_it(self):
        path = os.path.join(self.root, "src/a.py").replace(os.sep, "/")
        self.config(affected=self.step("tests", f"; echo moved >> {path}; false"))
        self.assertEqual(self.gate()[0], 1)
        self.write({"src/a.py": "x = 2\n"})
        self.assertIn("tests", self.gate()[1])

    def test_another_command_is_another_question(self):
        self.assertEqual(self.gate()[0], 0)
        self.config(scan={"inputs": ["spry/knowledge/register.txt"], "reuse": False}, checks=[
            {"name": "lint", "run": self.step("lint")}, {"name": "types", "run": self.step("types")},
            {"name": "copies", "run": self.step("copies", " && false")}])
        code, ran, _said = self.gate()
        self.assertEqual((code, ran), (1, ["copies"]), "a check added after the green runs, alone")

    def test_a_rebase_onto_other_code_asks_again(self):
        """The affected tests are chosen against where the branch began, so that is in the key; documents there are not."""
        self.commit("work")
        self.assertEqual(self.gate()[0], 0)
        self.git("checkout", "-q", "main")
        self.write({"notes.md": "# notes\n"})
        self.commit("a document")
        self.git("push", "-q", "origin", "main")
        self.git("checkout", "-q", "sl-1")
        self.git("rebase", "-q", "main")
        self.assertEqual(self.gate()[1], [], "documents alone: the green stands")
        before = self.state()
        self.git("update-ref", "refs/remotes/origin/main", "HEAD~2")   # the same tree, begun elsewhere
        self.assertEqual(self.state().code, before.code)
        self.write({"src/b.py": "b = 1\n"})
        self.commit("more")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD~1")
        self.assertNotEqual(self.state().base, before.base)

    # ---- a pass that stands

    def test_a_red_step_leaves_the_passes_of_the_others(self):
        self.red("tests")
        self.assertEqual(self.gate()[:2], (1, ["lint", "types", "tests"]))
        self.red("tests", False)
        self.config(scan={"reuse": False}, affected=self.step("tests", " && true"))
        code, ran, said = self.gate()
        self.assertEqual((code, ran), (0, ["tests", "scan"]), said)
        self.assertTrue(any(x.startswith("– lint, types not run again: passed on this code at") for x in said), said)
        self.assertEqual(self.seen["reused"], ["lint", "types"])

    def test_a_fast_pass_counts_at_the_next_fast_gate_and_in_the_full_one_after_the_commit(self):
        self.assertEqual(self.gate(fast=True)[:2], (0, ["lint", "types"]))
        self.commit("the step")
        code, ran, said = self.gate(fast=True)
        self.assertEqual((code, ran, self.seen["skipped"]), (0, [], "passed"), said)
        self.assertTrue(said[-1].startswith("fast checks green"), said)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry", "green")), "a fast gate stamps nothing")
        self.assertEqual(self.gate()[:2], (0, ["tests", "scan"]))
        self.write({"src/a.py": "x = 3\n"})
        self.assertEqual(self.gate(fast=True)[1], ["lint", "types"], "changed code runs them")

    def test_only_a_step_s_last_run_here_counts(self):
        """`types` may read what `lint` wrote: once either ran on other code, its pass on this code is gone."""
        self.gate(fast=True)
        self.write({"src/a.py": "x = 3\n"})
        self.gate(fast=True)
        self.write({"src/a.py": "x = 2\n"})
        self.assertEqual(self.gate(fast=True)[1], ["lint", "types"])

    def test_a_step_that_answers_for_today_counts_only_in_a_whole_green(self):
        self.config(scan={"reuse": False}, always=[{"name": "scan", "run": self.step("scan"), "reuse": False},
                                                   {"name": "last", "run": self.step("last")}])
        self.red("last")
        self.assertEqual(self.gate()[1], self.ALL + ["last"])
        self.red("last", False)
        path = os.path.join(self.root, ".spry", "gate", "last.json")
        os.remove(path)
        self.assertEqual(self.gate()[:2], (0, ["scan", "last"]), "the scan again, the tests not")
        self.assertEqual(self.gate()[1], [], "a whole green covers it")

    def test_a_red_that_answers_for_today_runs_again_unforced(self):
        self.red("scan")
        self.assertEqual(self.gate()[0], 1)
        self.red("scan", False)
        self.assertEqual(self.gate()[:2], (0, ["scan"]), "no file changed, but its answer can")

    # ---- the documents a step reads

    def test_mending_the_document_a_red_step_reads_runs_that_step_alone(self):
        self.write({"spry/knowledge/register.txt": "bad\n"})
        self.config(scan={"inputs": ["spry/knowledge/register.txt"]})
        self.assertEqual(self.gate()[:2], (1, self.ALL))
        self.assertEqual(self.gate()[1], [], "held: nothing it reads changed")
        self.write({"spry/knowledge/register.txt": "ok\n"})
        self.assertEqual(self.gate()[:2], (0, ["scan"]))
        self.write({"spry/knowledge/other.txt": "x\n"})
        self.assertEqual(self.gate()[1], [], "a document no step reads")
        self.write({"spry/knowledge/register.txt": "bad\n"})
        self.assertEqual(self.gate()[:2], (1, ["scan"]), "and breaking it after the green is seen")

    def test_a_documents_only_branch_runs_the_steps_that_read_one(self):
        self.write({"src/a.py": "x = 1\n", "spry/knowledge/other.txt": "x\n"})
        project = spry.Project(self.root)
        self.assertEqual((self.gate()[1], self.seen["skipped"]), ([], "documents"))
        self.assertFalse(spry.code_changed_since(project, "HEAD"))
        self.write({"spry/knowledge/register.txt": "bad\n"})
        code, ran, said = self.gate()
        self.assertEqual((code, ran), (1, ["scan"]), said)
        self.assertTrue(any(x.startswith("– lint, types, affected tests skipped: only documents changed") for x in said), said)
        self.assertTrue(spry.code_changed_since(project, "HEAD"), "`changed` says so too")
        self.assertEqual(self.gate(fast=True)[1], [])

    def documents_green(self):
        """A branch of documents only, committed, its gate green."""
        self.write({"src/a.py": "x = 1\n", "spry/knowledge/other.txt": "x\n"})
        self.commit("documents only")
        self.assertEqual(self.gate()[:2], (0, []))

    def green_on_head(self):
        return spry.gate_green_on(spry.Project(self.root), self.git("rev-parse", "HEAD").strip())

    def test_a_documents_only_green_is_stamped(self):
        """B-2: `next` asks `gate_green_on`, with no status on GitHub to answer it: a full gate stamps, a fast one never."""
        self.write({"src/a.py": "x = 1\n", "spry/knowledge/other.txt": "x\n"})
        self.commit("documents only")
        self.assertFalse(self.green_on_head())
        self.assertEqual(self.gate(fast=True)[:2], (0, []))
        self.assertFalse(self.green_on_head(), "a fast gate stamps nothing")
        self.assertEqual(self.gate()[:2], (0, []))
        self.assertEqual(self.seen["skipped"], "documents")
        self.assertTrue(self.green_on_head())

    def test_a_documents_only_green_leaves_another_worktrees(self):
        """B-2: a gate with no step has the same key on any code, and the stamp of one branch outlives another's."""
        self.documents_green()
        there = os.path.join(self.out, "there")
        self.git("worktree", "add", "-q", "--detach", there, "main")
        here, self.root = self.root, there
        self.write({"src/a.py": "x = 5\n"})
        self.commit("the main branch moves on")
        self.git("push", "-q", "origin", "HEAD:main")
        self.write({"spry/knowledge/more.txt": "y\n"})
        self.commit("documents only, on newer code")
        self.assertEqual(self.gate()[:2], (0, []))
        self.assertTrue(self.green_on_head())
        self.root = here
        self.assertTrue(self.green_on_head())

    def test_a_documents_only_green_never_stands_for_code(self):
        """B-2/K-1: once the slice changes code, every check and test runs."""
        self.documents_green()
        self.write({"src/a.py": "x = 3\n"})
        self.commit("code")
        self.assertFalse(self.green_on_head())
        self.assertEqual(self.gate()[:2], (0, self.ALL))

    def test_a_documents_only_green_never_stands_for_a_document_a_check_reads(self):
        """B-2/K-2: once the slice changes a document a check reads, that check runs."""
        self.documents_green()
        self.write({"spry/knowledge/register.txt": "ok, and more\n"})
        self.commit("the register")
        self.assertFalse(self.green_on_head())
        self.assertEqual(self.gate()[:2], (0, ["scan"]))

    def test_a_forced_green_on_documents_counts_as_an_unforced_one(self):
        """B-3 and B-3/K-1: `gate --force` runs every step, after a green too, and `next` finds its green."""
        self.documents_green()
        self.assertEqual(self.gate(force=True)[:2], (0, self.ALL))
        self.assertTrue(self.green_on_head())
        self.write({"spry/knowledge/register.txt": "ok, and more\n"})
        self.commit("a document a step reads")
        self.assertFalse(self.green_on_head())
        self.assertEqual(self.gate(force=True)[:2], (0, self.ALL))
        self.assertTrue(self.green_on_head())
        self.assertEqual(self.gate()[1], [])

    def test_a_forced_green_on_documents_never_stands_for_code(self):
        """B-3/K-2: code changed after it runs every step."""
        self.write({"src/a.py": "x = 1\n", "spry/knowledge/other.txt": "x\n"})
        self.commit("documents only")
        self.assertEqual(self.gate(force=True)[:2], (0, self.ALL))
        self.write({"src/a.py": "x = 3\n"})
        self.commit("code")
        self.assertFalse(self.green_on_head())
        self.assertEqual(self.gate()[:2], (0, self.ALL))

    # ---- where the first version of this went wrong

    def test_a_project_in_a_folder_of_its_repository_hashes_its_own_files(self):
        """`git hash-object --stdin-paths` reads paths from the repository's top: `app/src/a.py` was hashed as `src/a.py`."""
        app = os.path.join(self.root, "app")
        os.makedirs(app)
        for name in ("spry", "src"):
            shutil.copytree(os.path.join(self.root, name), os.path.join(app, name))
        self.commit("the project moves to a folder, a file of the same name stays at the top")
        self.root = app
        self.write({"src/a.py": "x = 5\n", "src/only_here.py": "y = 1\n"})
        state = self.state()
        self.assertEqual(self.gate()[:2], (0, self.ALL))
        self.assertEqual(self.gate()[1], [], "a new file with no namesake at the top is hashed too")
        self.write({"src/a.py": "x = 'broken'\n"})
        self.assertNotEqual(self.state().code, state.code)
        self.assertEqual(self.gate()[1], self.ALL)
        dirty = self.state().files
        self.commit("in the folder")
        self.assertEqual(self.state().files, dirty)

    def test_committing_what_a_red_compared_with_the_commit_lets_it_run_again(self):
        self.config(checks=[{"name": "gen", "run": self.step("gen", " && git diff --exit-code HEAD -- src")}])
        self.assertEqual(self.gate()[0], 1)
        self.assertEqual(self.gate()[1], [], "held while nothing changed")
        self.commit("what it wrote")
        self.assertEqual(self.gate()[:2], (0, ["gen", "tests", "scan"]))

    def test_a_generated_file_committed_as_told_turns_the_gate_green(self):
        path = os.path.join(self.root, "spry", "spry.config.json")
        config = json.loads(self.text(path))
        config["checks"]["generate"] = [{"files": ["src/gen.py"], "run": "cp src/a.py src/gen.py"}]
        self.write({"spry/spry.config.json": json.dumps(config), "src/gen.py": "x = 2\n"})
        self.commit("work")
        self.write({"src/a.py": "x = 3\n", "src/gen.py": "x = 3\n"})
        self.git("add", "src/a.py")
        self.assertEqual(self.gate()[0], 1, "not committed yet")
        self.commit("what it wrote")
        self.assertEqual(self.gate()[0], 0)

    def test_a_step_that_reads_commits_passes_for_one_commit(self):
        self.commit("work")
        self.config(checks=[{"name": "lint", "run": self.step("lint")},
                            {"name": "messages", "run": self.step("messages", " && ! git log -1 --format=%s | grep -q bad"),
                             "reuse": "commit"}])
        self.assertEqual(self.gate()[0], 0)
        self.assertEqual(self.gate()[1], [])
        self.git("commit", "-q", "--allow-empty", "-m", "bad message")
        self.assertEqual(self.gate()[:2], (1, ["messages"]), "that step alone")

    def test_a_red_posts_even_when_files_changed_under_it(self):
        path = os.path.join(self.root, "src/a.py").replace(os.sep, "/")
        with unittest.mock.patch.object(spry, "post_gate_status") as post:
            self.config(affected=self.step("tests", f"; echo moved >> {path}"))
            self.gate()
            self.assertFalse(post.called, "a green of no one commit is not posted")
            self.config(affected=self.step("tests", f"; echo moved >> {path}; false"))
            self.gate()
        self.assertEqual(post.call_args.args[1], 1, "a red is, or an older green on the commit stands")

    def test_a_red_of_the_failed_files_forgets_the_green_of_the_code_it_ran_on(self):
        path = os.path.join(self.root, "spry", "spry.config.json")
        config = {**json.loads(self.text(path)), "falsify": {"runners": [{"match": ["tests/**"], "cwd": "root", "command": "false {files}"}]}}
        self.write({"spry/spry.config.json": json.dumps(config), "tests/test_a.py": "a = 1\n"})
        self.assertEqual(self.gate()[0], 0)
        self.write({"src/a.py": "x = 9\n"})
        self.red("tests")
        self.gate()
        self.red("tests", False)
        self.write({"src/a.py": "x = 2\n"})
        last = os.path.join(self.root, ".spry", "gate", "last.json")
        self.write({".spry/gate/last.json": json.dumps({**json.loads(self.text(last)), "files": ["tests/test_a.py"]})})
        self.assertEqual(self.gate(failed=True)[0], 1)
        self.assertIn("tests", self.gate()[1])

    def test_a_red_in_another_worktree_takes_back_the_green_here(self):
        self.commit("work")
        self.assertEqual(self.gate()[0], 0)
        here, there = self.root, os.path.join(self.out, "other")
        self.git("worktree", "add", "-q", "--detach", there)
        self.root = there
        self.assertEqual(self.gate()[1], [], "its green counts there")
        self.red("tests")
        self.assertEqual(self.gate(force=True)[0], 1)
        self.root = here
        self.assertIn("tests", self.gate()[1])

    def test_code_put_back_before_the_run_ends_is_still_code_that_moved(self):
        self.config(affected=self.step("tests", "; git stash -q; git stash pop -q"))
        self.assertEqual(self.gate()[0], 0)
        self.assertEqual(self.seen["moved"], ["the whole tree (a checkout, stash or reset)"])
        self.assertIn("tests", self.gate()[1])
        self.config(affected=self.step("tests", "; git commit -q --allow-empty -m a-document"))
        self.gate()
        self.assertNotIn("moved", self.seen, "a commit leaves the files as they are")

    def test_a_new_file_in_a_folder_named_build_is_not_reused_over(self):
        self.write({"src/build/new.py": "n = 1\n"})
        self.assertEqual(self.gate(fast=True)[1], ["lint", "types"])
        self.assertEqual(self.gate(fast=True)[1], [])
        self.write({"src/build/new.py": "n = 'broken'\n"})
        self.assertEqual(self.gate(fast=True)[1], ["lint", "types"])

    def test_a_red_of_the_affected_tests_is_not_answered_by_the_changed_tests_alone(self):
        path = os.path.join(self.root, "spry", "spry.config.json")
        config = {**json.loads(self.text(path)), "falsify": {"runners": [{"match": ["tests/**"], "cwd": "root", "command": "true {files}"}]}}
        self.write({"spry/spry.config.json": json.dumps(config), "src/a.py": "x = 1\n", "tests/test_a.py": "a = 1\n"})
        self.assertEqual((self.gate()[0], self.seen["mode"]), (0, "tests-only"))
        self.red("tests")
        self.assertEqual(self.gate(full=True, force=True)[0], 1)
        self.assertEqual(self.gate()[0], 1)

    def test_a_red_of_test_files_outdates_the_pass_of_the_affected_tests(self):
        """A step's related tests, or `gate --failed`, red on code the affected tests passed on: they run again."""
        self.red("scan")
        self.assertEqual(self.gate()[1], self.ALL)
        self.red("scan", False)
        self.assertEqual(self.gate(fast=True, related="false")[0], 1)
        self.assertEqual(self.gate()[:2], (0, ["tests", "scan"]))

    @unittest.skipIf(os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() == 0, "folder permissions")
    def test_a_clone_list_that_cannot_be_written_neither_loops_nor_hides_a_red(self):
        self.commit("work")
        main, there = self.root, os.path.join(self.out, "other")
        self.assertEqual(self.gate()[0], 0)
        self.git("worktree", "add", "-q", "--detach", there)
        self.root = there
        shared = os.path.join(main, ".spry")
        self.write({"src/a.py": "x = 7\n"})
        os.chmod(shared, 0o555)
        self.addCleanup(os.chmod, shared, 0o755)
        self.assertEqual(self.gate()[:2], (0, self.ALL))
        self.assertEqual((self.gate()[1], self.seen["skipped"]), ([], "stamp"), "its own stamp counts")
        self.write({"src/a.py": "x = 2\n"})
        self.red("tests")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(self.gate(force=True)[0], 1)
        self.assertIn("an older green of this code stays in", err.getvalue())
        self.assertTrue(os.path.exists(os.path.join(there, ".spry", "gate", "last.json")))

    def test_a_red_is_not_posted_on_a_commit_checked_out_meanwhile(self):
        self.commit("work")
        self.config(affected=self.step("tests", "; git checkout -q --detach main; false"))
        self.git("commit", "-q", "-am", "config")
        with unittest.mock.patch.object(spry, "post_gate_status") as post:
            self.assertEqual(self.gate()[0], 1)
        self.assertFalse(post.called)

    def test_a_step_with_only_a_new_file_under_build_is_checked(self):
        self.write({"src/a.py": "x = 1\n", "spry/spry.config.json": self.text(os.path.join(self.root, "spry/spry.config.json")),
                    "src/build/new.py": "n = 1\n"})
        self.assertEqual(self.gate(fast=True)[1], ["lint", "types"])

    def test_the_command_does_not_end_green_when_files_changed_under_it(self):
        path = os.path.join(self.root, "src/a.py").replace(os.sep, "/")
        self.config(affected=self.step("tests", f"; echo '#' >> {path}"))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(spry.main(["--root", self.root, "gate", "--no-pull"]), 1)
        self.assertIn(".gitignore", out.getvalue())

    def test_a_check_of_the_whole_repository_runs_after_any_document_changed(self):
        """A secret scan: with `inputs` as wide as `checks.docs`, no document is edited behind its pass."""
        secrets = {"name": "secrets", "run": self.step("secrets", " && ! grep -rq KEY= spry/knowledge src"), "inputs": ["spry/**", "**/*.md"]}
        self.config(checks=[{"name": "lint", "run": self.step("lint")}, secrets])
        self.assertEqual(self.gate(fast=True)[:2], (0, ["lint", "secrets"]))
        self.write({"spry/knowledge/notes.txt": "KEY=abc\n"})
        self.assertEqual(self.gate(fast=True)[:2], (1, ["secrets"]))
        self.write({"src/a.py": "x = 1\n"})
        self.assertEqual(self.gate()[:2], (1, ["secrets"]), "on a branch of documents alone too")

    def test_inputs_and_reuse_are_checked(self):
        self.config(scan={"inputs": ["spry/knowledge/regster.txt"]})
        self.assertTrue(any("`inputs` name `spry/knowledge/regster.txt`, which matches no file" in x for x in self.gate()[2]))
        for bad in ({"inputs": "spry/x"}, {"inputs": [1]}, {"reuse": "no"}, {"reuse": 1}):
            self.config(scan=bad)
            with self.assertRaises(SystemExit, msg=bad):
                self.gate()


class Heavy(Clone):
    """`spry.py heavy`: a command run by hand, in the gate's line, its time in the step log."""

    def heavy(self, *args):
        with contextlib.redirect_stderr(io.StringIO()) as err:
            code = spry.main(["--root", self.root, "heavy", *args])
        rows = [r for r in spry.pace_steps(spry.Project(self.root, load=False)) if r["command"] == "heavy"]
        return code, rows, err.getvalue()

    def test_it_logs_its_name_result_and_time_and_keeps_the_exit_code(self):
        code, rows, _err = self.heavy("--as", "after-merge", "--", sys.executable, "-c", "import sys; sys.exit(3)")
        self.assertEqual((code, rows[-1]["name"], rows[-1]["ok"], rows[-1]["exit"]), (3, "after-merge", False, 3))
        code, rows, _err = self.heavy(sys.executable, "-c", "pass")
        self.assertEqual((code, rows[-1]["ok"], len(rows)), (0, True, 2))
        self.assertLessEqual(len(rows[-1]["name"]), spry.HEAVY_KEPT)
        self.assertEqual(self.heavy("--as", "x", "--", "no-such-program-here")[0], 127)
        self.assertEqual(self.heavy()[0], 2)
        chosen = [{"first": time.time() - 9, "last": time.time()}]
        page = spry.pace_by_hand(spry.Project(self.root, load=False), chosen)
        self.assertTrue(any(line.startswith("| after-merge | 1 | 1 |") for line in page), page)

    def test_the_command_sees_the_lock_held_and_no_lock_takes_none(self):
        show = "import os; open(os.environ['OUT'], 'w').write(os.environ.get('SPRY_LOCK_HELD', ''))"
        out = os.path.join(self.out, "held")
        with unittest.mock.patch.dict(os.environ, {"OUT": out}):
            os.environ.pop("SPRY_LOCK_HELD", None)
            self.heavy("--", sys.executable, "-c", show)
            self.assertTrue(self.text(out), "a spry it starts runs directly")
            self.heavy("--no-lock", "--", sys.executable, "-c", show)
            self.assertEqual(self.text(out), "")

    @unittest.skipIf(os.name == "nt", "signals a process group")
    def test_a_stop_reaches_every_process_it_started(self):
        """B-4/K-1: on macOS and Linux, its own children with it."""
        mark = os.path.join(self.out, "child")
        script = f"sleep 30 & echo $! > {mark}; wait"
        run = subprocess.Popen([sys.executable, spry.__file__, "--root", self.root, "heavy", "--as", "x", "--", "sh", "-c", script],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            if self.text(mark).strip():
                break
            time.sleep(0.05)
        child = int(self.text(mark))
        run.send_signal(signal.SIGTERM)
        self.assertEqual(run.wait(20), 143)
        for _ in range(100):
            try:
                os.kill(child, 0)
            except ProcessLookupError:
                break
            time.sleep(0.05)
        else:
            self.fail("the command's own child runs on without the lock")

    def test_a_stop_while_the_command_starts_ends_it(self):
        """B-4: kept until the command runs, then it ends it, on Windows too; a second one changes nothing."""
        start = subprocess.Popen
        for stops in (1, 2):
            def popen(command, *args, **how):
                if "time.sleep(60)" in command[-1]:   # not what `taskkill` and git are started with
                    for _ in range(stops):
                        signal.raise_signal(signal.SIGTERM)
                return start(command, *args, **how)
            began = time.monotonic()
            with unittest.mock.patch.object(spry.subprocess, "Popen", popen):
                code, _rows, err = self.heavy("--no-lock", "--as", "x", "--", sys.executable, "-c", "import time; time.sleep(60)")
            self.assertLess(time.monotonic() - began, 40)
            self.assertNotEqual(code, 0)
            self.assertNotIn("did not start", err)

    def test_the_hook_runs_it_in_the_background(self):
        self.assertEqual(spry.long_check("python3 spry/tool/spry.py heavy --as x -- pnpm test"), "heavy --as x -- pnpm test")


if __name__ == "__main__":
    unittest.main()
