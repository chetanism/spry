"""Tests of `spry.py remove` and `build --graduate`: leaving spry, and going on without the build."""
from common import *  # noqa: F401,F403

PLUGIN = os.path.join(REPO, "plugins", "spry")


class Remove(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(rmtree, self.tmp, True)
        self.root = os.path.join(self.tmp, "app")
        config = {**CONFIG, "main_branch": "main", "team": {"members": [{"name": "A", "github": "a", "roles": ["dev"]}], "review": {"src/": ["dev"]}}}
        files = {**base(), "spry/spry.config.json": json.dumps(config), ".gitignore": ".spry/\n", "spry/README.md": "# spry\n", "spry/notes.txt": "mine\n",
                 "spry/history/x.md": "x\n", "package.json": '{"scripts": {"gate": "python3 spry/tool/spry.py gate", "test": "x"}}\n',
                 "src/read.test.ts": "read('../spry/knowledge/glossary.md')\n// spry.py runs this\n", "AGENTS.md": "Run `python3 spry/tool/spry.py check`.\n"}
        shutil.move(Tree(files).root, self.root)
        spry.vendor(self.root)
        with open(os.path.join(PLUGIN, "tool", "spry.py"), encoding="utf-8") as handle:
            config["tool"] = {"stock": spry.tool_hash(handle.read())}
        config["tool"]["patched"] = config["tool"]["stock"]
        self.put("spry/spry.config.json", json.dumps(config))
        with open(os.path.join(PLUGIN, "process", "templates", "ci-light.yml"), encoding="utf-8") as handle:
            self.put(".github/workflows/spry.yml", handle.read())
        self.put(".github/CODEOWNERS", spry.codeowners(spry.Project(self.root)))
        self.run_git = git_repo(self.root)

    def put(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def commit(self):
        self.run_git("add", "-A")
        self.run_git("commit", "-qm", "more")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, check=True).stdout.strip()

    def spry(self, *args):
        out = io.StringIO()
        with unittest.mock.patch.object(spry, "gh_run", return_value=subprocess.CompletedProcess([], 1, "", "no gh")), contextlib.redirect_stdout(out):
            try:
                return spry.main(["--root", self.root, *args]), out.getvalue()
            except SystemExit as stop:
                return 1, out.getvalue() + str(stop)

    def test_the_list_changes_nothing_and_says_what_would_break(self):
        code, out = self.spry("remove")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.git("status", "--porcelain"), self.git("branch", "--format=%(refname:short)")), ("", "main"))
        self.assertIn("- spry/README.md: written for this project", out)
        for part in ("- spry/process/ (", "- .github/workflows/spry.yml\n", "- .github/CODEOWNERS\n", "- spry/notes.txt", "- spry/plan/ (",
                     '- package.json:1: {"scripts"', "- AGENTS.md (1)", "- src/read.test.ts (1)", "GitHub does not say every check"):
            self.assertIn(part, out)
        self.assertNotIn("Changed here", out)
        self.assertNotIn("read('../spry/knowledge", out, "what it reads stays")

    def test_removing_keeps_the_record_and_the_main_branch(self):
        record = lambda ref: self.git("ls-tree", "-r", ref, "spry/plan", "spry/knowledge", "spry/history", "spry/notes.txt")
        before, main = record("main"), self.git("rev-parse", "main")
        checked = self.spry("check")
        self.assertIn("wrote: post-merge", self.spry("hooks")[1])
        code, out = self.spry("remove", "--yes")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.git("branch", "--show-current"), self.git("rev-parse", "main")), ("remove-spry", main))
        self.commit()
        self.assertEqual(record("HEAD"), before, "byte for byte")
        self.assertEqual(self.git("ls-files", "spry/process", "spry/tool", "spry/spry.config.json", ".github"), "")
        self.assertIn("! package.json:1:", out)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".git", "hooks", "post-merge")))
        self.run_git("checkout", "-q", "main")
        self.assertEqual(self.spry("check"), checked, "the main branch works as before")
        self.assertIn("exists already", self.spry("remove", "--yes")[1])

    def test_what_the_project_made_its_own_is_kept_unless_named(self):
        self.put("spry/process/chat.md", "ours\n")
        self.put("spry/process/catch-up.md", "ours too\n")
        self.put("spry/tool/patches/01-a.patch", "Why: a reason\nUpstream: not yet\n\n--- a\n")
        self.put("spry/tool/spry.py", "# edited\n")
        self.put(".github/CODEOWNERS", "/spry/ @b\n")
        self.put(".github/workflows/spry.yml", "jobs: spry hardened\n")
        self.put(".github/ISSUE_TEMPLATE/bug.yml", "name: a form of ours\n")
        self.commit()
        out = self.spry("remove")[1]
        for part in ("chat.md: edited here", "catch-up.md: not a file spry wrote", "01-a.patch: a change to the tool this project made: a reason",
                     "spry.py: edited, and not saved", "CODEOWNERS: holds owners", "spry.yml: filled in or changed"):
            self.assertIn(part, out)
        self.assertNotIn("bug.yml", out, "a form that never names spry is not spry's")
        code, out = self.spry("remove", "--yes", "--also", "spry/tool", "--also", "spry/history/")
        self.assertEqual(code, 0, out)
        left = self.git("ls-files", "spry", ".github")
        for kept in ("spry/process/chat.md", "spry/process/catch-up.md", ".github/CODEOWNERS", ".github/workflows/spry.yml", "spry/plan/README.md"):
            self.assertIn(kept, left)
        self.assertNotIn("spry/tool", left)
        self.assertNotIn("spry/history", left)

    def test_it_refuses_rather_than_lose_something(self):
        self.assertIn("nothing is deleted without it", self.spry("remove", "--also", "x")[1])
        self.put("new.txt", "x")
        self.assertIn("uncommitted changes", self.spry("remove", "--yes")[1])
        self.commit()
        self.run_git("checkout", "-q", "--detach")
        head = self.git("rev-parse", "HEAD")
        self.assertIn("not among", self.spry("remove", "--yes", "--also", "nope")[1])
        self.assertEqual((self.git("rev-parse", "--abbrev-ref", "HEAD"), self.git("rev-parse", "HEAD")), ("HEAD", head), "a detached head too")
        self.run_git("checkout", "-q", "main")
        for outside in ("src/a.test.ts", "../elsewhere", ".", "/etc"):
            self.assertIn("not among what this can delete", self.spry("remove", "--yes", "--also", outside)[1])
            self.assertEqual((self.git("branch", "--format=%(refname:short)"), self.git("status", "--porcelain")), ("main", ""), "put back as it was")
        with unittest.mock.patch.dict(os.environ, {"SPRY_RUN": "1"}):
            self.assertIn("nobody at the keyboard", self.spry("remove", "--yes")[1])
        with unittest.mock.patch.object(spry, "quick_running", return_value=True):
            self.assertIn("is running here", self.spry("remove", "--yes")[1])

    def test_a_check_github_requires_is_named(self):
        project = spry.Project(self.root)
        said = lambda code, out: subprocess.CompletedProcess([], code, out, "")
        rules = [{"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": "spry/gate"}, {"context": "test"}]}}]
        none, hidden = said(1, '{"message": "Branch not protected"}'), said(1, '{"message": "Not Found"}')
        for answers, want in (((said(0, json.dumps(rules)), none), "requires these checks: spry/gate, test"), ((said(0, "[]"), none), None),
                              ((said(0, "[]"), hidden), "GitHub does not say"), ((said(0, json.dumps(rules)), hidden), "GitHub does not say")):
            with unittest.mock.patch.object(spry, "gh_run", side_effect=answers):
                out = spry.remove_required(project)
            self.assertIn(want, out) if want else self.assertEqual(out, "")

    def test_a_project_in_a_folder_of_a_larger_repository(self):
        """Its own folder is not all there is to lose, or to break."""
        whole = os.path.join(self.tmp, "whole")
        os.makedirs(os.path.join(whole, ".github", "workflows"))
        rmtree(os.path.join(self.root, ".git"))
        shutil.move(self.root, os.path.join(whole, "app"))
        self.root = os.path.join(whole, "app")
        self.put("../top.txt", "one\n")
        self.put("../.github/workflows/x.yml", "run: python3 app/spry/tool/spry.py check\n")
        git_repo(whole)
        self.assertIn("- .github/workflows/x.yml:1: run: python3 app/spry/tool", self.spry("remove")[1])
        self.put("../top.txt", "unsaved\n")
        self.assertIn("uncommitted changes", self.spry("remove", "--yes", "--also", "nope")[1])
        with open(os.path.join(whole, "top.txt"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "unsaved\n")
        subprocess.run(["git", "checkout", "-q", "top.txt"], cwd=whole, check=True)
        code, out = self.spry("remove", "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("! .github/workflows/x.yml:1", out)

    def test_a_failure_part_way_puts_back_what_was_deleted(self):
        real, calls = spry.quick_git, []

        def failing(project, *args):
            done = real(project, *args)
            if "rm" in args:
                calls.append(1)
                raise KeyboardInterrupt
            return done
        with unittest.mock.patch.object(spry, "quick_git", side_effect=failing), self.assertRaises(KeyboardInterrupt):
            self.spry("remove", "--yes")
        self.assertEqual((calls, self.git("branch", "--format=%(refname:short)"), self.git("status", "--porcelain")), ([1], "main", ""))
        self.assertTrue(os.path.isfile(os.path.join(self.root, "spry/tool/spry.py")))

    def test_the_projects_own_skills_hooks_and_jobs_are_not_taken_for_sprys(self):
        self.put("spry/skills/ours.md", "ours\n")
        self.put("spry/skills/plan.md", "spry's\n")
        self.put("AGENTS.md", "<!-- spry:skills -->\n- `/spry:plan` — x → `spry/skills/plan.md`\n<!-- /spry:skills -->\n")
        with open(os.path.join(PLUGIN, "process", "templates", "ci-light.yml"), encoding="utf-8") as handle:
            hard = handle.read() + "# pinned by us\n"
        self.put(".github/workflows/spry.yml", hard)
        self.put("spry/process/templates/ci-light.yml", hard)
        self.put("job.yml", "run: tool\n  --config spry/spry.config.json\n")
        self.put("spry/history/h-a.md", "a\n")
        self.put("spry/history/h-[ab].md", "b\n") if os.name != "nt" else None
        self.commit()
        self.spry("hooks")
        hook = os.path.join(self.root, ".git", "hooks", "post-merge")
        with open(hook, "a", encoding="utf-8") as handle:
            handle.write("echo mine\n")
        os.makedirs(os.path.join(self.root, ".claude"), exist_ok=True)
        self.put(".gitignore", ".spry/\n.claude/\n")
        self.commit()
        self.put(".claude/settings.local.json", "{ not json")
        out = self.spry("remove")[1]
        self.assertIn("spry.yml: filled in or changed", out, "though its template was changed the same way")
        self.assertIn("- job.yml:2: --config", out)
        self.assertIn("- .github/workflows/spry.yml:", out, "a job that is kept breaks without the tool")
        code, out = self.spry("remove", "--yes", *(["--also", "spry/history/h-[ab].md"] if os.name != "nt" else []))
        self.assertEqual(code, 0, out)
        self.assertIn("! not taken out:", out)
        self.assertIn("next: mend", out)
        left = self.git("ls-files", "spry")
        self.assertIn("spry/skills/ours.md", left)
        self.assertIn("spry/history/h-a.md", left, "a name is not a pattern")
        self.assertNotIn("spry/skills/plan.md", left)
        with open(hook, encoding="utf-8") as handle:
            self.assertIn("echo mine", handle.read())

    def test_a_tool_with_no_record_is_known_by_this_release(self):
        with open(os.path.join(self.root, "spry/spry.config.json"), encoding="utf-8") as handle:
            config = json.load(handle)
        config.pop("tool")
        self.put("spry/spry.config.json", json.dumps(config))
        found = spry.remove_find(spry.Project(self.root))
        self.assertIn("spry/tool/spry.py", found.gone)


class Graduate(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(rmtree, self.tmp, True)
        self.root = os.path.join(self.tmp, "app")

    def app(self, state="closed", covers=("AC-1",)):
        """One story, its slice in the given state; `quick` between two other keys, and once more deeper in the file."""
        config = {**CONFIG, "main_branch": "main", "merge": {"ask": "full"}, "quick": {"allow": {"packages": ["a"]}, "merge": "person"},
                  "pace": {"flags": {"quick": 3}}}
        files = {**base(), "spry/spry.config.json": json.dumps(config, indent=2) + "\n", ".gitignore": ".spry/\n"}
        path = next(p for p in files if p.endswith("SL-1-a.md"))
        files[path] = re.sub(r"(?m)^state: .*$", f"state: {state}", files[path])
        story = next(p for p in files if "/S-1" in p and p.endswith("README.md"))
        files[path] = re.sub(r"(?m)^covers: .*$", f"covers: [{', '.join(re.findall(r'(?m)^.(AC-[0-9]+)', files[story].replace('| ', '|')))}]", files[path])
        shutil.move(Tree(files).root, self.root)
        self.run_git = git_repo(self.root)

    def graduate(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                return spry.main(["--root", self.root, "build", "--graduate", *args]), out.getvalue()
            except SystemExit as stop:
                return 1, out.getvalue() + str(stop)

    def config(self):
        with open(os.path.join(self.root, "spry/spry.config.json"), encoding="utf-8") as handle:
            return json.load(handle)

    def test_it_waits_for_the_whole_build(self):
        self.app(state="open")
        code, out = self.graduate("--yes")
        self.assertEqual(code, 1)
        self.assertIn("not built yet: S-1", out)
        self.run_git("branch", "quick/3")
        self.assertIn("`quick/3` is not merged", self.graduate("--yes")[1])
        spry.quick_save(spry.Project(self.root), {"aside": {"S-1": {"slice": "SL-1", "why": "?"}}})
        self.assertIn("S-1 waits for you", self.graduate()[1])
        self.assertIn("quick", self.config())

    def test_a_story_under_a_draft_feature_is_not_called_built(self):
        self.app(state="open")
        path = os.path.join(self.root, next(p for p in base() if "/F-1" in p and p.endswith("README.md") and "/S-" not in p))
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(re.sub(r"(?m)^state: .*$", "state: draft", text))
        self.run_git("commit", "-qam", "draft")
        code, out = self.graduate("--yes")
        self.assertEqual(code, 1)
        self.assertIn("still open: SL-1", out)
        slice_ = os.path.join(self.root, next(p for p in base() if p.endswith("SL-1-a.md")))
        with open(slice_, encoding="utf-8") as handle:
            text = handle.read()
        with open(slice_, "w", encoding="utf-8") as handle:
            handle.write(re.sub(r"(?m)^state: .*$", "state: planned", text))
        self.run_git("commit", "-qam", "planned")
        self.assertIn("! not ready, so not built: S-1", self.graduate()[1])

    def test_it_takes_quick_out_and_keeps_the_critical_check(self):
        self.app()
        before = self.config()
        code, out = self.graduate()
        self.assertEqual((code, self.config()), (0, before), out)
        self.assertIn('rigor: 1', out)
        code, out = self.graduate("--yes")
        self.assertEqual(code, 0, out)
        after = self.config()
        self.assertEqual(after, {**{k: v for k, v in before.items() if k != "quick"}, "merge": {"ask": "full", "critical_tests": True}})
        self.assertIn("built a slice at a time already", self.graduate()[1])

    def test_the_critical_check_is_the_settings_own(self):
        self.app()
        project = spry.Project(self.root)
        slice_ = project.items["SL-1"]
        slice_.parent.fm["critical"], slice_.fm["covers"], project.tests = ["AC-1"], ["AC-1"], {}
        for config, blocks in (({"quick": {}}, 1), ({"merge": {"critical_tests": True}}, 1), ({"merge": {}}, 0), ({}, 0)):
            project.config = {**{k: v for k, v in project.config.items() if k not in ("quick", "merge")}, **config}
            self.assertEqual(len(spry.critical_lines(project, slice_)), blocks, config)

    def test_a_key_is_taken_out_wherever_it_stands(self):
        for text in ('{"quick": {"a": [1, {"b": 2}]}, "x": 1}', '{\n  "x": {"quick": 2},\n  "quick": 3\n}\n', '{"quick": "}"}'):
            t = Tree({"spry/spry.config.json": text})
            self.addCleanup(t.close)
            spry.config_drop(t.root, "quick")
            with open(os.path.join(t.root, "spry/spry.config.json"), encoding="utf-8") as handle:
                self.assertEqual(json.load(handle), {k: v for k, v in json.loads(text).items() if k != "quick"})


if __name__ == "__main__":
    unittest.main()
