"""Tests of vendor, install, proc, find, and the release's own checks; `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403


class Vendor(unittest.TestCase):
    def test_copies_process_and_tool_and_refuses_to_overwrite(self):
        root = tempfile.mkdtemp()
        self.addCleanup(rmtree, root)
        spry.vendor(root)
        self.assertTrue(os.path.isfile(os.path.join(root, "spry", "process", "templates", "story.md")))
        self.assertTrue(os.path.isfile(os.path.join(root, "spry", "tool", "spry.py")))
        with self.assertRaises(SystemExit):
            spry.vendor(root)
        spry.vendor(root, force=True)


class UpdateKeepsSettings(unittest.TestCase):
    def test_a_project_s_settings_are_as_they_were(self):
        """CH-281/AC-5: neither command of `/spry:update` turns on what only a new project starts with."""
        root = tempfile.mkdtemp()
        self.addCleanup(rmtree, root)
        spry.vendor(root)
        with open(os.path.join(REPO, "plugins", "spry", "process", "templates", "spry.config.json"), encoding="utf-8") as handle:
            config = json.load(handle)
        config.update(spry="0.154.12", spry_baseline="CH-280")
        config["slices"].update(design_review="always", break_review="never",
                                story={"whole": False, "max_lines": 4000, "max_steps": 10, "test_all": False})
        del config["falsify"]["enabled"]
        path = os.path.join(root, "spry", "spry.config.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle, indent=2)
        for command in (("vendor", "--update"), ("patch", "apply")):
            done = subprocess.run([sys.executable, os.path.join(REPO, "plugins", "spry", "tool", "spry.py"), "--root", root, "kit", *command],
                                  capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        with open(path, encoding="utf-8") as handle:
            after = json.load(handle)
        after.pop("tool", None)
        self.assertEqual(after, config)


class VendorDiff(unittest.TestCase):
    def test_lists_changed_new_and_local_files(self):
        root = tempfile.mkdtemp()
        self.addCleanup(rmtree, root)
        spry.vendor(root)
        self.assertEqual(spry.vendor_diff(root), [])
        with open(os.path.join(root, "spry", "process", "chat.md"), "a", encoding="utf-8") as handle:
            handle.write("\n- a local rule\n")
        os.remove(os.path.join(root, "spry", "process", "writing.md"))
        with open(os.path.join(root, "spry", "process", "ours.md"), "w", encoding="utf-8") as handle:
            handle.write("x")
        self.assertEqual(spry.vendor_diff(root), ["changed: process/chat.md", "new in spry: process/writing.md",
                                                  "only in project: process/ours.md"])


class Scrub(Base):
    def test_finds_private_words(self):
        config = dict(CONFIG, product="Shelf", team={"members": [{"name": "Asha", "github": "asha-k"}]})
        t = self.tree(**{"spry__spry.config.json": json.dumps(config)})
        path = os.path.join(t.root, "issue.md")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("Shelf lets a patron borrow.\nAsk asha-k at a@b.io\nA member is generic now.\nClean line.\n")
        hits = spry.scrub(t.project(), path)
        found = {w.split(" ")[0] for _, w in hits}
        self.assertEqual(found, {"Shelf", "patron", "asha-k", "a@b.io", "member"})
        self.assertNotIn(4, [n for n, _ in hits])


class Draw(unittest.TestCase):
    """A walk is replayable only if (seed, counter) alone decides every choice."""

    CHOICES = [f"operator {i}" for i in range(14)]

    def test_same_seed_and_counter_same_choice(self):
        self.assertEqual(spry.draw("abc", "3", self.CHOICES, "pick"), spry.draw("abc", "3", self.CHOICES, "pick"))

    def test_counter_changes_the_choice(self):
        picks = {spry.draw("abc", str(n), self.CHOICES, "pick")[0] for n in range(30)}
        self.assertGreater(len(picks), 5)

    def test_sample_is_distinct_and_shuffle_is_a_permutation(self):
        sample = spry.draw("abc", "1", self.CHOICES, "sample", 5)
        self.assertEqual(len(set(sample)), 5)
        self.assertEqual(sorted(spry.draw("abc", "1", self.CHOICES, "shuffle")), sorted(self.CHOICES))

    def test_int_in_range(self):
        self.assertTrue(all(0 <= int(spry.draw("s", str(n), [], "int", 6)[0]) < 6 for n in range(50)))

    def test_cli_needs_no_project(self):
        out = subprocess.run([sys.executable, spry.__file__, "draw", "abc", "3", "--pick"], input="a\nb\nc\n",
                             capture_output=True, text=True, cwd=tempfile.gettempdir())
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.strip(), spry.draw("abc", "3", ["a", "b", "c"], "pick")[0])


from unittest import mock  # noqa: E402


class WindowsShell(unittest.TestCase):
    """Which shell a configured command runs in on Windows (CH-169), found on any machine."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        alone = {"SPRY_SHELL": "", "ProgramFiles": os.path.join(self.dir, "Program Files")}
        for patcher in (mock.patch.object(spry, "BASH", []), mock.patch.dict(os.environ, alone)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def file(self, *parts):
        path = os.path.join(self.dir, *parts)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8").close()
        return path

    def found(self, which):
        with mock.patch.object(spry.shutil, "which", lambda name: which.get(name)):
            return spry.windows_bash()

    def test_git_for_windows_bash_is_found_beside_git(self):
        git = self.file("Git", "cmd", "git.exe")
        bash = self.file("Git", "bin", "bash.exe")
        self.assertEqual(self.found({"git": git}), bash)

    def test_git_bash_is_found_from_inside_it_and_in_the_default_folder(self):
        """B-4: Git Bash itself finds `git` in `mingw64\\bin`; without `git` on the PATH, the install folder is looked at."""
        bash = self.file("Git", "bin", "bash.exe")
        self.assertEqual(self.found({"git": self.file("Git", "mingw64", "bin", "git.exe")}), bash)
        spry.BASH.clear()
        installed = self.file("Program Files", "Git", "bin", "bash.exe")
        self.assertEqual(self.found({"bash": self.file("Windows", "System32", "bash.exe")}), installed)

    def test_wsl_bash_is_never_taken_and_without_a_bash_it_is_cmd(self):
        wsl = self.file("Windows", "System32", "bash.exe")
        self.assertEqual(self.found({"bash": wsl}), "")
        spry.BASH.clear()
        self.assertEqual(self.found({}), "")

    def test_spry_shell_names_another_or_cmd_and_a_missing_file_stops(self):
        own = self.file("tools", "bash.exe")
        with mock.patch.dict(os.environ, {"SPRY_SHELL": f'"{own}"'}):
            self.assertEqual(self.found({}), own, "the quotes a cmd user adds are taken off")
        spry.BASH.clear()
        with mock.patch.dict(os.environ, {"SPRY_SHELL": "cmd.exe"}):
            self.assertEqual(self.found({"git": self.file("Git", "cmd", "git.exe"), "bash": own}), "")
        spry.BASH.clear()
        with mock.patch.dict(os.environ, {"SPRY_SHELL": os.path.join(self.dir, "nope.exe")}):
            with self.assertRaises(SystemExit) as stopped:
                self.found({})
        self.assertIn("is not a file", str(stopped.exception))

    def test_a_command_runs_in_bash_on_windows_and_in_sh_elsewhere(self):
        if os.name != "nt":
            self.assertEqual(spry.shell("a; b"), {"args": "a; b", "shell": True}, "sh, as before")
        spry.BASH[:] = ["C:/Git/bin/bash.exe"]
        with mock.patch.object(spry.os, "name", "nt"):
            self.assertEqual(spry.shell("a; b"), {"args": ["C:/Git/bin/bash.exe", "-c", "a; b"], "shell": False})
            self.assertEqual(spry.shell_quote("tests/a b.py"), "'tests/a b.py'", "bash takes POSIX quoting")
        spry.BASH[0] = ""
        with mock.patch.object(spry.os, "name", "nt"):
            self.assertEqual(spry.shell("a; b"), {"args": "a; b", "shell": True}, "cmd.exe, as shell=True runs it")


class Windows(unittest.TestCase):
    """The Windows paths, taken on any machine by setting `spry.WINDOWS`."""

    def setUp(self):
        from unittest import mock
        self.mock = mock
        patcher = mock.patch.object(spry, "WINDOWS", True)
        patcher.start()
        self.addCleanup(patcher.stop)
        no_bash = mock.patch.object(spry, "BASH", [""])  # cmd.exe, as on a Windows without Git Bash
        no_bash.start()
        self.addCleanup(no_bash.stop)

    def test_cmd_takes_double_quotes_not_single(self):
        self.assertEqual(spry.shell_quote("tests/a.py"), "tests/a.py")
        self.assertEqual(spry.shell_quote("tests/a b.py"), '"tests/a b.py"')
        self.assertEqual(spry.shell_quote("tests/a&b.py"), '"tests/a&b.py"')
        with self.assertRaises(spry.PlanError):
            spry.shell_quote("tests/%PATH%.py")

    def test_a_timeout_stops_the_whole_tree(self):
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        with self.mock.patch.object(spry.subprocess, "run") as run:
            spry.stop_group(proc)
        self.assertEqual(run.call_args[0][0], ["taskkill", "/T", "/F", "/PID", str(proc.pid)])
        self.assertIsNotNone(proc.returncode, "the shell itself is stopped too")

    def test_a_refused_symlink_becomes_a_junction_or_says_what_to_do(self):
        root = tempfile.mkdtemp()
        self.addCleanup(rmtree, root)
        source, link = os.path.join(root, "node_modules"), os.path.join(root, "w1", "node_modules")
        os.makedirs(source)
        refused = OSError("A required privilege is not held by the client")
        project = self.mock.Mock(root=root)  # no node_modules/.pnpm: no stack module's hook takes it
        with self.mock.patch.object(spry.os, "symlink", side_effect=refused), \
                self.mock.patch.object(spry.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, "", "")
            spry.borrow(project, source, link, "node_modules")
            self.assertEqual(run.call_args[0][0], ["cmd", "/c", "mklink", "/J", os.path.normpath(link),
                                                   os.path.normpath(source)])
            run.return_value = subprocess.CompletedProcess([], 1, "", "no")
            with self.assertRaises(spry.PlanError) as caught:
                spry.borrow(project, source, link, "node_modules")
            self.assertIn("Developer Mode", str(caught.exception))
            with self.mock.patch.object(spry, "WINDOWS", False), self.assertRaises(OSError):
                spry.borrow(project, source, link, "node_modules")

    def test_cleanup_removes_a_borrowed_link_never_what_it_points_at(self):
        root = tempfile.mkdtemp()
        self.addCleanup(rmtree, root)
        source, link = os.path.join(root, "node_modules"), os.path.join(root, "w1", "node_modules")
        os.makedirs(source)
        open(os.path.join(source, "kept"), "w", encoding="utf-8").close()
        os.makedirs(os.path.dirname(link))
        os.symlink(source, link)
        self.assertTrue(spry.unborrow(link))
        self.assertFalse(os.path.lexists(link))
        self.assertTrue(os.path.isfile(os.path.join(source, "kept")))
        self.assertTrue(spry.unborrow(link), "nothing borrowed is nothing to remove")
        os.makedirs(link)
        self.assertFalse(spry.unborrow(link), "a real folder on Windows: leave it to rmtree, not git")

    def test_a_file_someone_reads_is_replaced_once_they_are_done(self):
        """B-4: Windows refuses it meanwhile: tried again for a second, then raised; elsewhere raised at once."""
        with self.mock.patch.object(spry.time, "sleep") as slept:
            with self.mock.patch.object(spry.os, "replace", side_effect=[PermissionError, PermissionError, None]) as replace:
                spry.replace_file("a.new", "a")
            self.assertEqual((replace.call_count, slept.call_count), (3, 2))
            with self.mock.patch.object(spry.os, "replace", side_effect=PermissionError) as replace:
                with self.assertRaises(PermissionError):
                    spry.replace_file("a.new", "a")
                self.assertEqual(replace.call_count, 21)
                replace.reset_mock()
                with self.mock.patch.object(spry, "WINDOWS", False), self.assertRaises(PermissionError):
                    spry.replace_file("a.new", "a")
                self.assertEqual(replace.call_count, 1)

    def test_written_files_keep_lf(self):
        path = os.path.join(tempfile.mkdtemp(), "a.md")
        self.addCleanup(rmtree, os.path.dirname(path))
        spry.write(path, "one\ntwo\n")
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(), b"one\ntwo\n")


class Kit(unittest.TestCase):
    """Versions and the changelog agree, so /spry:update has something true to compare against."""

    def test_the_tool_is_what_its_modules_build(self):
        out = subprocess.run([sys.executable, os.path.join(REPO, "src", "build.py"), "--check"],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_every_command_is_listed_once(self):
        self.assertEqual(sorted(spry.COMMAND_ORDER), sorted(spry.COMMANDS))
        self.assertEqual(len(spry.COMMAND_ORDER), len(set(spry.COMMAND_ORDER)))

    def test_versions_and_baseline_agree(self):
        plugin = os.path.join(REPO, "plugins", "spry")
        with open(os.path.join(plugin, ".claude-plugin", "plugin.json"), encoding="utf-8") as handle:
            version = json.load(handle)["version"]
        with open(os.path.join(plugin, "process", "templates", "spry.config.json"), encoding="utf-8") as handle:
            template = json.load(handle)
        import re
        with open(os.path.join(plugin, "changelog", "0.x.md"), encoding="utf-8") as handle:
            frozen = re.findall(r"^## CH-(\d+) · .*\n+- \*\*Date:\*\* \S+ · \*\*Version:\*\* (\S+)", handle.read(), re.M)
        self.assertEqual([int(n) for n, _v in frozen], list(range(1, 121)), "0.x holds CH-1 to CH-120, frozen (CH-121)")
        with open(os.path.join(plugin, "CHANGELOG.md"), encoding="utf-8") as handle:
            changelog = handle.read().split("\n## ", 1)[1]   # the releases, after the format's own example lines
        releases = re.split(r"^## ", "## " + changelog, flags=re.M)[1:]
        self.assertTrue(releases)
        numbers = [n for n, _v in frozen]
        for release in releases:
            self.assertRegex(release, r"^\d+\.\d+\.\d+ · \d{4}-\d{2}-\d{2}\n", "a release is `## <version> · <date>`")
            alone = re.findall(r"^### CH-(\d+) · ", release, re.M)
            tool = re.findall(r"^- CH-(\d+) · .+ — ", release.split("### Taken with the tool", 1)[1], re.M) \
                if "### Taken with the tool" in release else []
            self.assertTrue(alone or tool, f"release {release.split()[0]} carries no entry")
            numbers += sorted(alone + tool, key=int)
        numbers = [int(n) for n in numbers]
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)), "CH numbers run 1, 2, 3 … with none reused")
        self.assertEqual(spry.VERSION, version)
        self.assertEqual(template["spry"], version)
        self.assertEqual(template["spry_baseline"], f"CH-{numbers[-1]}", "a new project starts at the last entry")
        self.assertEqual(releases[-1].split(" ·")[0], version, "the last release is the current version")
        with open(os.path.join(REPO, ".claude-plugin", "marketplace.json"), encoding="utf-8") as handle:
            listed = json.load(handle)["plugins"]
        self.assertEqual(sorted(p["name"] for p in listed), sorted(os.listdir(os.path.join(REPO, "plugins"))),
                         "the marketplace lists every plugin")
        for entry in listed:
            with open(os.path.join(REPO, entry["source"], ".claude-plugin", "plugin.json"), encoding="utf-8") as handle:
                self.assertEqual(json.load(handle)["version"], version, f"{entry['name']} is released with spry")

    FOUR_KEYS = ("slices.story.whole", "slices.design_review", "slices.break_review", "falsify.enabled")

    @staticmethod
    def shipped(*rel):
        with open(os.path.join(REPO, "plugins", "spry", *rel), encoding="utf-8") as handle:
            return handle.read()

    def test_setup_says_how_the_project_starts_and_asks_nothing_of_it(self):
        """CH-281/AC-4: read from the config, each part with its key, and `/spry:new` says the same lines."""
        before, finish = self.shipped("process", "setup.md").split("\n## 4. Finish\n")
        self.assertNotIn("steps one slice", before)
        self.assertNotIn("slices.steps.max", before)
        said = re.search(r"^2\. .*?(?=^3\. )", finish, re.M | re.S).group(0)
        for word in (*self.FOUR_KEYS, "slices.steps.max: 1", "slices.story.whole: false", "config --explain slices", "ask nothing"):
            self.assertIn(word, said)
        approval = self.shipped("process", "quick.md").split("4. **One approval:**")[1].split("\n5. ")[0]
        self.assertIn("`setup.md` §4 step 2", approval, "said before the spec is committed")

    def test_the_stack_never_turns_falsify_back_on(self):
        """CH-281/AC-2: a whole `falsify` block written over would drop `enabled: false`."""
        topic = re.search(r"^\| i \|.*$", self.shipped("process", "setup.md"), re.M).group(0)
        first = self.shipped("process", "quick.md").split("**Set up first")[1].split("**Then one interview")[0]
        for text in (topic, first):
            self.assertIn("`falsify.runners`", text)
            self.assertNotIn("`falsify`,", text)
            self.assertNotIn("`falsify` and", text)
            self.assertNotIn("`falsify` from", text)
        self.assertIn("`falsify.enabled` stays as the config has it", topic)

    def test_a_build_leaves_a_risky_slice_its_reviews(self):
        """CH-281/AC-3: a light slice skips both, so `/spry:build` never makes the app light."""
        self.assertNotIn("rigor: 0", self.shipped("process", "quick.md"))

    def test_a_build_offers_an_older_app_the_lighter_way_and_writes_it_on_a_yes(self):
        """CH-281/AC-6: an app shaped before 2.0.0 has no `falsify.enabled`; it is never filled in unasked."""
        build = self.shipped("process", "quick.md").split("\n## Build")[1]
        page = re.search(r"^2\. .*?(?=^3\. )", build, re.M | re.S).group(0)
        wrote = re.search(r"^3\. .*?(?=^\*\*Start)", build, re.M | re.S).group(0)
        self.assertIn("**How it is built:** as the config has it", page)
        for name in self.FOUR_KEYS:
            self.assertIn(f"`{name}`", wrote)
        self.assertIn("only what the page offered", wrote)

    def test_the_update_says_it_and_changes_nothing(self):
        """CH-281/AC-7"""
        entry = self.shipped("CHANGELOG.md").split("### CH-281 · ")[1].split("\n#")[0]
        for field in ("Adapt", "Migrate"):
            self.assertRegex(entry, rf"\*\*{field}:\*\* nothing")
        for name in self.FOUR_KEYS:
            self.assertIn(f"`{name}: ", entry.split("**Adapt:**")[1])

    # Lines each process file may hold. A session reads these on every slice and every request
    # reads them again, so a rule added is paid for until it is cut. Over budget → cut or merge
    # something first; raise a number only with the reason in the commit message.
    PROCESS_BUDGETS = {"slicing.md": 403, "reviewing.md": 295, "merging.md": 115, "chat.md": 85, "writing.md": 50,
                       "conflicts.md": 55, "planning.md": 145, "interview.md": 65, "testing.md": 95,
                       "setup.md": 115, "updating.md": 83, "compacting.md": 75, "contributing.md": 55,
                       "recording.md": 45, "changing.md": 25, "tidying.md": 75, "quick.md": 101, "whole.md": 55, "trial.md": 60}

    # An add-on's process files, read only where it is taken.
    ADDON_BUDGETS = {"spry-audit": {"audits.md": 77}, "spry-qa": {"explore.md": 118, "qa.md": 51}}

    def test_every_process_file_keeps_to_its_line_budget(self):
        core = os.path.join(REPO, "plugins", "spry", "process")
        for plugin, budgets in [("spry", self.PROCESS_BUDGETS)] + sorted(self.ADDON_BUDGETS.items()):
            folder = os.path.join(REPO, "plugins", plugin, "process")
            files = sorted(f for f in os.listdir(folder) if f.endswith(".md"))
            self.assertEqual(sorted(budgets), files, f"every {plugin} process file has a budget, and none is left over")
            for name in files:
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    lines = len(handle.read().split("\n")) - 1
                self.assertLessEqual(lines, budgets[name], f"{plugin}'s {name} has {lines} lines, over its budget of "
                                     f"{budgets[name]} — cut or merge a rule before adding one")
            if plugin != "spry":   # an add-on's files land in spry/process/ beside the core's
                theirs = set(spry.overlay_rel_files(folder))
                self.assertEqual(theirs & set(spry.overlay_rel_files(core)), set(), f"{plugin} ships a file the core does")

    def test_the_release_this_repository_runs_on_is_not_edited(self):
        """`spry/process/` and `spry/tool/` are the last release, installed; a change to spry goes in `plugins/spry/`."""
        project = spry.Project(REPO)
        gone = [f for f in spry.overlay_manifest(REPO) if not os.path.isfile(os.path.join(REPO, "spry", "process", f))]
        self.assertEqual(gone, [], "a file of the installed release was deleted")
        self.assertEqual(spry.overlay_status(REPO), [], "edit plugins/spry/process/, never spry/process/")
        said = [str(p) for p in spry.check(project) if "spry/tool" in str(p) or "spry/process" in str(p)]
        self.assertEqual(said, [], "edit src/spry/, never spry/tool/")

    # DESIGN.md's budget: lowered as content leaves, raised only with the reason in the commit (AGENTS.md).
    DESIGN_BUDGET = 1285

    def test_design_keeps_to_its_budget_and_cites_no_change_or_version(self):
        """DESIGN.md says what spry is; the changelog says when each part came (course check, 2026-12-17)."""
        with open(os.path.join(REPO, "DESIGN.md"), encoding="utf-8") as handle:
            text = handle.read()
        lines = len(text.split("\n")) - 1
        self.assertLessEqual(lines, self.DESIGN_BUDGET, f"DESIGN.md has {lines} lines, over its budget of "
                             f"{self.DESIGN_BUDGET} — cut before adding")
        cited = [(n, line.strip()[:80]) for n, line in enumerate(text.split("\n"), 1)
                 if re.search(r"\bCH-\d|(?<![\d.])v?\d+\.\d+\.\d+(?![\d.])|\b(?:v2 )?release \d+[a-z]?\b", line)]
        self.assertEqual(cited, [], "DESIGN.md cites a CH entry or a version: the changelog holds those")

    def test_the_concept_list_names_every_skill_and_config_key(self):
        """docs/v2/concepts.md counts what a person meets (Principle 6): a skill or a top-level config
        key added without its line would leave the count low."""
        with open(os.path.join(REPO, "docs", "v2", "concepts.md"), encoding="utf-8") as handle:
            text = handle.read()
        part = lambda head: re.findall(r"^- `([^`]+)`", text.split(head)[1].split("\n### ")[0], re.M)
        skills = sorted(os.listdir(os.path.join(REPO, "plugins", "spry", "skills")))
        self.assertEqual(sorted(s.removeprefix("/spry:") for s in part("### Skills a person starts")), skills)
        with open(os.path.join(REPO, "plugins", "spry", "process", "templates", "spry.config.json"), encoding="utf-8") as handle:
            keys = sorted(json.load(handle))
        self.assertEqual(sorted(part("### Config keys a person sets")), keys)

    def test_shipped_text_uses_the_names_help_lists(self):
        """CH-263: a command has one name in what spry ships and says; the names from before the groups still parse."""
        found = []
        done = subprocess.run(["git", "-C", REPO, "ls-files", "plugins", "src/spry", "site", "docs/example", "DESIGN.md", "README.md"],
                              capture_output=True, text=True)
        for rel in done.stdout.split():
            if not rel.endswith((".md", ".yml", ".py", ".html", ".json")) or "changelog" in rel.lower() or \
                    rel.endswith(("tool/spry.py", "src/spry/rename.py")):
                continue
            with open(os.path.join(REPO, rel), encoding="utf-8") as handle:
                text = handle.read()
            if rel.endswith(".html"):
                text = text.replace("<code>", "`").replace("</code>", "`")
            for line in text.split("\n"):   # but where the text is about an old name, or a file spry wrote before
                if "old name" not in line and "`spry view --since`" not in line and "Generated by `spry.py codeowners`" not in line:
                    found += [f"{rel}: {line.strip()[:120]}"] if spry.rename_text(line)[1] else []
        self.assertEqual(found, [], "`kit rename` names the listed one")
        for old, new in spry.grouped_names().items():
            self.assertIn(old, spry.COMMAND_ORDER)
            self.assertIn(new.split()[0], spry.GROUPS)

    def test_the_parts_ci_runs_hold_every_test_once(self):
        """The Windows job splits the suite over machines: a test in no part would pass by never running."""
        import test_spry as runner
        work = runner.batches([("m", c, f"t{i}") for c, n in (("Build", 9), ("Big", 50), ("Small", 3)) for i in range(n)])
        with open(os.path.join(REPO, ".github", "workflows", "kit.yml"), encoding="utf-8") as handle:
            text = handle.read()
        parts = [int(n) for n in re.search(r"part: \[(.*)\]", text).group(1).split(",")]
        total = int(re.search(r"--part \$\{\{ matrix\.part \}\}/(\d+)", text).group(1))
        self.assertEqual(parts, list(range(1, total + 1)))
        dealt = [t for n in parts for batch in runner.share(work, f"{n}/{total}") for t in batch]
        self.assertEqual(sorted(dealt), sorted(t for batch in work for t in batch))
        for wrong in ("0/4", "5/4", "2", "?"):
            with self.assertRaises(SystemExit):
                runner.share(work, wrong)

    def workflow(self, name):
        """A workflow template: its text, what stands above its jobs, and each job's own text."""
        with open(os.path.join(REPO, "plugins", "spry", "process", "templates", name), encoding="utf-8") as handle:
            text = handle.read()
        top, jobs = text.split("\njobs:\n")
        parts = re.split(r"^  ([\w-]+):\n", jobs, flags=re.M)
        return text, top, dict(zip(parts[1::2], parts[2::2]))

    @staticmethod
    def granted(text, indent):
        """The access a job, or the workflow's top, names: {} when it names none."""
        found = re.search(rf"^{indent}permissions:(.*)\n((?:{indent}  .*\n?)*)", text, re.M)
        if not found:
            return {}
        if found.group(1).strip():   # `write-all` grants everything: never read it as naming nothing
            raise AssertionError(f"permissions:{found.group(1)} — name each access")
        return dict(re.findall(r"([\w-]+): *(\w+)", found.group(2)))

    def test_the_daily_commit_is_by_githubs_own_bot(self):
        """CH-268/AC-1: any other `users.noreply` address belongs to whoever holds that account."""
        for name in ("ci-light.yml", "ci-github.yml"):
            text = self.workflow(name)[0]
            self.assertEqual(re.findall(r'git config user\.(\w+) "(.*)"', text),
                             [("name", "github-actions[bot]"),
                              ("email", "41898282+github-actions[bot]@users.noreply.github.com")], name)
            self.assertEqual(text.count("users.noreply"), 1, name)

    def test_a_pull_request_runs_with_read_access_alone(self):
        """CH-268/AC-2"""
        _text, top, jobs = self.workflow("ci-light.yml")
        self.assertEqual(self.granted(top, ""), {"contents": "read"})
        self.assertEqual(sorted(jobs), ["check", "main"])
        self.assertIn("    if: github.event_name == 'pull_request'\n", jobs["check"])
        self.assertEqual(self.granted(jobs["check"], "    "), {"contents": "read"})
        self.assertIn("spry.py check --base origin/${{ github.base_ref }}\n", jobs["check"])
        self.assertIn("    if: github.event_name != 'pull_request'\n", jobs["main"])
        self.assertEqual(self.granted(jobs["main"], "    "), {"contents": "write", "issues": "write"})
        _text, top, jobs = self.workflow("ci-github.yml")
        self.assertEqual(self.granted(top, ""), {"contents": "read"})
        writes = [j for j, body in jobs.items() if "write" in self.granted(body, "    ").values()]
        self.assertEqual(writes, ["issues", "index"])
        for job in set(jobs) - set(writes):   # named on each: the jobs may be added to a workflow that has no top block
            self.assertEqual(self.granted(jobs[job], "    "), {"contents": "read"}, job)
        for job in writes:   # neither runs on a pull request
            condition = re.search(r"^    if: (.*)$", jobs[job], re.M).group(1)
            self.assertNotIn("pull_request", condition)
            self.assertRegex(condition, r"github\.event_name == '(push|schedule)'")

    def test_a_job_that_names_its_access_can_still_read_the_project(self):
        """CH-268/AC-3: naming one permission sets the rest to none, and a private project's checkout then fails."""
        for name in ("ci-light.yml", "ci-github.yml"):
            for job, body in self.workflow(name)[2].items():
                access = self.granted(body, "    ")
                self.assertTrue(not access or "contents" in access, f"{name}: {job} cannot check the project out")

    def test_the_update_says_which_lines_of_a_workflow_to_change(self):
        """CH-268/AC-4: the update never edits a project's workflow, so its entry is all an adopter has."""
        with open(os.path.join(REPO, "plugins", "spry", "CHANGELOG.md"), encoding="utf-8") as handle:
            entry = re.split(r"^#+ ", handle.read().split("\n### CH-268 · ")[1], flags=re.M)[0]
        touches, migrate = re.search(r"\*\*Touches:\*\*(.*)", entry).group(1), entry.split("**Migrate:**")[1]
        for name in ("ci-light.yml", "ci-github.yml"):
            self.assertIn(f"`templates/{name}`", touches)
            for line in re.findall(r"git config user\..*", self.workflow(name)[0]):
                self.assertIn(f"`{line}`", migrate, "the lines the template holds")
        light, full = migrate.split("**Light:**")[1].split("**Full:**")
        jobs = self.workflow("ci-light.yml")[2]
        for job, body in jobs.items():
            said = light.split(f"`{job}` gets")[1].split("` gets")[0]
            self.assertIn(re.search(r"^    (if: .*)$", body, re.M).group(1), said)
            for access, level in self.granted(body, "    ").items():
                self.assertIn(f"`{access}: {level}`", said)
        self.assertIn("`contents: read` above `jobs:`", full)
        self.assertIn("`contents: read` beside `issues: write` in the job `issues`", full)

    def test_the_reviewer_agent_cannot_edit(self):
        """CH-85: the plugin's reviewer is read-only by its tools, and every command it names exists."""
        path = os.path.join(REPO, "plugins", "spry", "agents", "reviewer.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertTrue(text.startswith("---\nname: reviewer\n"))
        tools = re.search(r"^tools: (.*)$", text, re.M).group(1).split(", ")
        self.assertEqual(tools, ["Bash", "Read", "Grep", "Glob"])
        for kind in re.findall(r"proc --for ([\w-]+)", text):
            self.assertIn(kind, spry.PROC_FOR)

    def test_every_skill_names_files_that_exist(self):
        import re
        core = os.path.join(REPO, "plugins", "spry")
        for plugin in os.listdir(os.path.join(REPO, "plugins")):
            folder = os.path.join(REPO, "plugins", plugin)
            for name in os.listdir(os.path.join(folder, "skills")):
                with open(os.path.join(folder, "skills", name, "SKILL.md"), encoding="utf-8") as handle:
                    text = handle.read()
                self.assertTrue(text.startswith(f"---\nname: {name}\n"), name)
                for ref in re.findall(r"`(?:spry|<plugin root>)/process/([\w/.-]+\.md)`", text):
                    self.assertTrue(any(os.path.isfile(os.path.join(f, "process", ref)) for f in (folder, core)),
                                    f"{plugin}:{name} names {ref}")
                if plugin != "spry":
                    self.assertIn("disable-model-invocation: true", text, "an add-on's skill is started by a person")
                    self.assertIn(f"`{plugin[len('spry-'):]}` not in `addons`", text,
                                  "taken is what the config names: a project from before the add-on has its files")


class Find(Base):
    def test_ranks_the_section_that_matters(self):
        t = self.tree(**{"spry__knowledge__decisions__D-1-x.md":
                         "---\nid: D-1\ntitle: Store the due date\nsummary: s\n---\n# D-1\n\n## Decision\n\n- The due date is stored on the loan.\n"})
        hits = spry.find(t.project(), "due date")
        self.assertEqual(hits[0][0], "spry/knowledge/decisions/D-1-x.md")
        self.assertIn("D-1 Store the due date › Decision", hits[0][2])
        self.assertEqual(spry.find(t.project(), "nothing-like-this"), [])

    def test_index_follows_edits(self):
        t = self.tree()
        self.assertEqual(spry.find(t.project(), "zebra"), [])
        with open(os.path.join(t.root, F, "README.md"), "a", encoding="utf-8") as handle:
            handle.write("\n## Notes\n\n- A zebra crossing.\n")
        self.assertEqual(spry.find(t.project(), "zebra")[0][0], f"{F}/README.md")

    def test_plain_search_without_fts(self):
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): item("F-1", body="## Notes\n\n- A zebra crossing.\n")})
        p = t.project()
        hits = spry.find_plain(p, spry.searchable_files(p), ["zebra"], 5)
        self.assertEqual(hits[0][0], f"{F}/README.md")


class Install(unittest.TestCase):
    def test_generic_writes_every_skill_and_lists_them_in_agents_md(self):
        root = tempfile.mkdtemp()
        self.addCleanup(rmtree, root)
        skills = sorted(os.listdir(os.path.join(REPO, "plugins", "spry", "skills")))
        spry.install(root)
        self.assertEqual(sorted(f[:-3] for f in os.listdir(os.path.join(root, "spry", "skills"))), skills)
        self.assertEqual(sorted(os.listdir(root)), ["AGENTS.md", "spry"], "nothing for any other agent")
        spry.install(root, "generic")
        with open(os.path.join(root, "AGENTS.md"), encoding="utf-8") as handle:
            agents = handle.read()
        self.assertEqual(agents.count("<!-- spry:skills -->"), 1, "a second install replaces the block")
        self.assertIn("`/spry:plan`", agents)

    def test_a_skill_the_plugin_dropped_is_removed_and_a_projects_own_file_kept(self):
        root = tempfile.mkdtemp()
        self.addCleanup(rmtree, root)
        spry.install(root)
        skills = os.path.join(root, "spry", "skills")
        agents = os.path.join(root, "AGENTS.md")
        with open(agents, encoding="utf-8") as handle:
            text = handle.read()
        with open(agents, "w", encoding="utf-8") as handle:
            handle.write(text.replace("\n<!-- /spry:skills -->", "\n- `/spry:story` — gone → `spry/skills/story.md`\n<!-- /spry:skills -->"))
        for name in ("story.md", "ours.md"):
            with open(os.path.join(skills, name), "w", encoding="utf-8") as handle:
                handle.write("x")
        said = spry.install(root)
        self.assertIn("removed spry/skills/story.md", said)
        self.assertFalse(os.path.exists(os.path.join(skills, "story.md")))
        self.assertTrue(os.path.exists(os.path.join(skills, "ours.md")), "a file no install listed stays")


class AddOn(unittest.TestCase):
    """An add-on is a plugin beside spry's: `kit addon` takes its process files into spry/process/ as the
    core's are taken, `vendor --update` refreshes them, and a section the core moved to one is kept for a
    project that has not taken it."""

    TOOL = os.path.join(REPO, "plugins", "spry", "tool", "spry.py")

    def project(self):
        root = tempfile.mkdtemp()
        self.addCleanup(rmtree, root)
        spry.vendor(root)
        shutil.copy(os.path.join(REPO, "plugins", "spry", "process", "templates", "spry.config.json"),
                    os.path.join(root, "spry", "spry.config.json"))
        return root

    def run_tool(self, root, *args):
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}   # the tool's dashes, read back whole on Windows too
        return subprocess.run([sys.executable, self.TOOL, "--root", root, "kit", *args], capture_output=True,
                              encoding="utf-8", env=env)

    def config(self, root):
        with open(os.path.join(root, "spry", "spry.config.json"), encoding="utf-8") as handle:
            return json.load(handle)

    def as_spry_wrote(self, root, rel, text):
        with open(os.path.join(root, "spry", "process", rel), "w", encoding="utf-8") as handle:
            handle.write(text)
        manifest = spry.overlay_manifest(root)
        manifest[rel] = spry.overlay_text_hash(text)
        spry.overlay_save_manifest(root, manifest)

    def test_taking_one_writes_its_files_and_keys_and_names_it_once(self):
        root = self.project()
        out = self.run_tool(root, "addon", "qa")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        for rel in ("explore.md", "qa.md"):
            with open(os.path.join(REPO, "plugins", "spry-qa", "process", rel), encoding="utf-8") as a, \
                    open(os.path.join(root, "spry", "process", rel), encoding="utf-8") as b:
                self.assertEqual(a.read(), b.read())
        config = self.config(root)
        self.assertEqual(config["addons"], ["qa"])
        self.assertEqual(sorted(config["explore"]), ["down", "env", "fixture", "up"])
        self.assertIn("explore.md", spry.overlay_manifest(root), "an edit made in place is found, as in the core's")
        path = os.path.join(root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace('"env": "<', '"env": "scripts/env.sh", "was": "<'))
        again = self.run_tool(root, "addon", "qa")
        self.assertEqual(self.config(root)["addons"], ["qa"], "named once")
        self.assertEqual(self.config(root)["explore"]["env"], "scripts/env.sh", "a key the project has is never rewritten")
        self.assertNotIn("added", again.stdout)
        self.assertIn("taken", self.run_tool(root, "addon").stdout)

    def test_the_audit_add_on_brings_its_procedure_and_both_templates(self):
        root = self.project()
        self.run_tool(root, "addon", "qa")
        out = self.run_tool(root, "addon", "audit")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        for rel in ("audits.md", "templates/audit.md", "templates/audit-ledger.md"):
            self.assertTrue(os.path.isfile(os.path.join(root, "spry", "process", rel)), rel)
        self.assertEqual(self.config(root)["addons"], ["qa", "audit"])
        self.assertNotIn("added to spry.config.json", out.stdout, "it needs no keys")
        path = spry.new_item(spry.Project(root), "audit", None, "Security audit — product", today="2026-12-18")
        self.assertIn(os.path.join("knowledge", "audits", "2026-12-18-security-audit"), path)

    def test_the_update_keeps_a_moved_section_unless_the_add_on_is_taken(self):
        root = self.project()
        with open(os.path.join(root, "spry", "process", "testing.md"), encoding="utf-8") as handle:
            testing = handle.read()
        old = testing + "\n## Explore\n\nA walk.\n\n### Rules\n\n1. The isolated instance.\n"
        self.as_spry_wrote(root, "testing.md", old)
        out = self.run_tool(root, "vendor", "--update")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("testing.md's *Explore* is now spry/process/explore.md", out.stdout)
        with open(os.path.join(root, "spry", "process", "testing.md"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), testing, "the core's copy taken whole")
        with open(os.path.join(root, "spry", "process", "explore.md"), encoding="utf-8") as handle:
            kept = handle.read()
        self.assertIn("# Explore\n\nA walk.\n\n## Rules\n\n1. The isolated instance.\n", kept)
        self.assertEqual(spry.proc(spry.Project(root), "explore", ["Rules"]).strip().split("\n")[-1], "1. The isolated instance.")
        self.assertEqual(self.run_tool(root, "addon", "qa").returncode, 0)
        with open(os.path.join(REPO, "plugins", "spry-qa", "process", "explore.md"), encoding="utf-8") as a, \
                open(os.path.join(root, "spry", "process", "explore.md"), encoding="utf-8") as b:
            self.assertEqual(a.read(), b.read(), "taking the add-on later replaces the kept copy, which spry wrote")
        taken = self.project()
        self.assertEqual(self.run_tool(taken, "addon", "qa").returncode, 0)
        self.as_spry_wrote(taken, "testing.md", old)
        out = self.run_tool(taken, "vendor", "--update")
        self.assertNotIn("is now", out.stdout, "a project with the add-on has its copy")

    def test_the_update_refreshes_a_taken_add_on_and_keeps_its_overlays(self):
        root = self.project()
        self.run_tool(root, "addon", "qa")
        qa = os.path.join(root, "spry", "process", "qa.md")
        with open(qa, encoding="utf-8") as handle:
            ours = handle.read()
        self.as_spry_wrote(root, "qa.md", ours.replace("Run by", "Once run by"))   # an older add-on's copy
        out = self.run_tool(root, "vendor", "--update")
        self.assertIn("spry-qa: taken: qa.md", out.stdout)
        with open(qa, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), ours)
        with open(qa, "a", encoding="utf-8") as handle:
            handle.write("\n- our own rule\n")
        out = self.run_tool(root, "vendor", "--update")
        self.assertEqual(out.returncode, 1)
        self.assertIn("spry-qa: kept: qa.md — edited in place", out.stdout)

    def test_a_kept_section_with_the_project_s_changes_is_never_taken_over(self):
        root = self.project()
        with open(os.path.join(root, "spry", "process", "testing.md"), encoding="utf-8") as handle:
            testing = handle.read()
        self.as_spry_wrote(root, "testing.md", testing + "\n## Explore\n\nA walk.\n")
        with open(os.path.join(root, "spry", "process", "testing.md"), "a", encoding="utf-8") as handle:
            handle.write("\nOur own line.\n")   # edited in place: the update keeps the file, and the section in it
        out = self.run_tool(root, "vendor", "--update")
        self.assertNotIn("is now", out.stdout)
        self.assertFalse(os.path.exists(os.path.join(root, "spry", "process", "explore.md")))
        overlaid = self.project()
        self.as_spry_wrote(overlaid, "testing.md", testing + "\n## Explore\n\nA walk.\n\n### Rules\n\n1. Ours.\n")
        spry.overlay_new(overlaid, "testing", "Rules")   # an overlay inside Explore
        out = self.run_tool(overlaid, "vendor", "--update")
        self.assertIn("holds this project's own changes", out.stdout)
        self.assertNotIn("explore.md", spry.overlay_manifest(overlaid), "not recorded as the plugin's")
        out = self.run_tool(overlaid, "addon", "qa")
        self.assertIn("spry-qa: kept: explore.md", out.stdout)

    def test_install_keeps_an_add_on_s_skills_where_its_plugin_is_missing(self):
        root = self.project()
        self.run_tool(root, "addon", "qa")
        spry.install(root)
        with mock.patch.object(spry, "addon_plugin", side_effect=SystemExit("no spry-qa plugin beside this one")):
            said = spry.install(root)
        self.assertTrue(os.path.isfile(os.path.join(root, "spry", "skills", "qa-explore.md")))
        with open(os.path.join(root, "AGENTS.md"), encoding="utf-8") as handle:
            self.assertIn("→ `spry/skills/qa-explore.md`", handle.read())
        self.assertFalse([line for line in said if line.startswith("removed")], said)

    def test_the_diff_counts_an_add_on_s_files_as_the_plugin_s_and_keys_come_once(self):
        root = self.project()
        self.run_tool(root, "addon", "qa")
        self.assertEqual([line for line in spry.vendor_diff(root) if "explore" in line or "qa.md" in line], [])
        path = os.path.join(root, "spry", "spry.config.json")
        config = self.config(root)
        del config["explore"]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle, indent=2)
        self.run_tool(root, "vendor", "--update")
        self.assertNotIn("explore", self.config(root), "a key the project dropped stays dropped")

    def test_the_plugin_is_found_in_a_marketplace_folder_and_in_the_cache(self):
        self.assertEqual(spry.addon_plugin("qa"), os.path.join(REPO, "plugins", "spry-qa"))
        cache = tempfile.mkdtemp()
        self.addCleanup(rmtree, cache)
        for plugin, version in (("spry", spry.VERSION), ("spry-qa", "0.1.0"), ("spry-qa", spry.VERSION), ("spry-qa", "9.0.0")):
            folder = os.path.join(cache, plugin, version)
            os.makedirs(os.path.join(folder, ".claude-plugin"))
            os.makedirs(os.path.join(folder, "process"))
            with open(os.path.join(folder, ".claude-plugin", "plugin.json"), "w", encoding="utf-8") as handle:
                json.dump({"name": plugin, "version": version}, handle)
        with mock.patch.object(spry, "__file__", os.path.join(cache, "spry", spry.VERSION, "tool", "spry.py")):
            self.assertEqual(spry.addon_plugin("qa"), os.path.join(cache, "spry-qa", spry.VERSION), "this release's first")
        with self.assertRaises(SystemExit):
            spry.addon_plugin("qa", given=cache)
        with self.assertRaises(SystemExit):
            spry.addon_plugin("nope")

    def test_install_lists_a_taken_add_on_s_skills(self):
        root = self.project()
        self.run_tool(root, "addon", "qa")
        spry.install(root)
        with open(os.path.join(root, "AGENTS.md"), encoding="utf-8") as handle:
            agents = handle.read()
        self.assertIn("- `/spry-qa:explore` — ", agents)
        self.assertIn("→ `spry/skills/qa-explore.md`", agents)
        with open(os.path.join(root, "spry", "skills", "qa-explore.md"), encoding="utf-8") as handle:
            skill = handle.read()
        self.assertIn(f"--from {os.path.join(REPO, 'plugins', 'spry-qa')}` — then commit", skill)


class Codeowners(Base):
    def test_owners_by_role(self):
        config = dict(CONFIG, team={"members": [{"name": "A", "github": "a", "roles": ["product"]},
                                                {"name": "B", "github": "b", "roles": ["developer", "product"]}],
                                    "review": {"spry/plan/**": ["product"], "src/**": ["developer"], "ops/**": ["ops"]}})
        p = self.tree(**{"spry__spry.config.json": json.dumps(config)}).project()
        text = spry.codeowners(p)
        self.assertIn("/spry/plan/** @a @b\n", text)
        self.assertIn("/src/** @b\n", text)
        self.assertNotIn("ops", text)
        self.assertTrue(any("ops/**" in str(x) for x in p.problems))


class Slowest(Base):
    def test_reads_junit(self):
        t = self.tree(**{"reports__junit.xml": '<testsuite><testcase file="a.test.ts" name="fast" time="0.1"/>'
                                               '<testcase file="b.test.ts" name="slow" time="3.5"/></testsuite>'})
        out = spry.slowest(t.project(), "reports/junit.xml", 5)
        self.assertTrue(out.startswith("2 tests, 3.6s in total"))
        self.assertLess(out.index("slow"), out.index("fast"))


class FileCeiling(Base):
    """CH-203: `tests.file_seconds` — `/spry:test-all` names a test file over it (CH-222); `tests --hold` lists
    the files already over, which are named only once they grow."""

    def report(self, t, **seconds):
        cases = "".join(f'<testcase file="{f}" name="x" time="{s}"/>' for f, s in seconds.items())
        with open(os.path.join(t.root, "reports", "junit.xml"), "w", encoding="utf-8") as handle:
            handle.write(f"<testsuite>{cases}</testsuite>")

    def test_the_whole_suite_names_a_file_over_the_ceiling_and_a_held_one_only_when_it_grows(self):
        """CH-222: named by `/spry:test-all`, never by merge-check."""
        config = {**CONFIG, "tests": {**CONFIG["tests"], "junit": "reports/junit.xml", "file_seconds": 60}}
        t = self.tree(**{"spry__spry.config.json": json.dumps(config), "reports__junit.xml": "<testsuite/>"})
        self.report(t, **{"src/a.test.ts": 90, "src/b.test.ts": 70, "src/c.test.ts": 10})
        self.assertEqual(len(spry.slow_file_findings(t.project())), 2)
        self.assertIn("held 2 test files over 60s", spry.hold_slow_tests(t.project()))
        self.assertEqual(spry.slow_tests_held(t.project()), {"src/a.test.ts": 90, "src/b.test.ts": 70})
        self.assertEqual(spry.slow_file_findings(t.project()), [], "all held")
        self.report(t, **{"src/a.test.ts": 100, "src/b.test.ts": 95, "src/c.test.ts": 61})
        found = spry.slow_file_findings(t.project())
        self.assertEqual(len(found), 2, found)
        self.assertIn("`src/b.test.ts` grew from 70s to 95s, over `tests.file_seconds` (60s)", found[0])
        self.assertIn("`src/c.test.ts` took 61s, over `tests.file_seconds` (60s) — split it", found[1])
        config["tests"]["file_seconds"] = 0
        with open(os.path.join(t.root, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.assertEqual(spry.slow_file_findings(t.project()), [], "off by default")

    def test_merge_check_says_nothing_of_test_times(self):
        """CH-222: a gate runs while other sessions load the machine; its `!` would stop `merge.ask: full`."""
        import inspect
        said = inspect.getsource(spry.merge_check)
        for name in ("file_ceiling", "load_limits", "report_file_seconds", "report_by_file", "last_load",
                     "slow_file_findings", "load_findings", "suite_findings"):
            self.assertNotIn(name, said)

    def test_a_pytest_report_is_summed_by_file(self):
        """pytest names a case by its dotted class: a file's classes add up, and the finding names the file."""
        config = {**CONFIG, "tests": {**CONFIG["tests"], "junit": "reports/junit.xml", "file_seconds": 60}}
        t = self.tree(**{"spry__spry.config.json": json.dumps(config), "reports__junit.xml": "<testsuite/>",
                         "tests__test_lend.py": "x\n"})
        cases = "".join(f'<testcase classname="{c}" name="x" time="40"/>'
                        for c in ("tests.test_lend.TestA", "tests.test_lend.TestB", "tests.test_due.TestDue"))
        with open(os.path.join(t.root, "reports", "junit.xml"), "w", encoding="utf-8") as handle:
            handle.write(f"<testsuite>{cases}</testsuite>")
        self.assertEqual(spry.report_by_file(t.project()), {"tests/test_lend.py": 80.0, "tests/test_due.py": 40.0})
        found = spry.slow_file_findings(t.project())
        self.assertEqual(len(found), 1, found)
        self.assertIn("`tests/test_lend.py` took 80s", found[0])

    def test_a_report_older_than_the_run_is_not_its(self):
        """A part that crashed before writing its report leaves an older one — a gate's, under load."""
        config = {**CONFIG, "tests": {**CONFIG["tests"], "junit": "reports/junit.xml", "file_seconds": 60}}
        t = self.tree(**{"spry__spry.config.json": json.dumps(config), "reports__junit.xml": "<testsuite/>"})
        git_repo(t.root)
        self.report(t, **{"src/a.test.ts": 90})
        old = time.time() - 3600
        os.utime(os.path.join(t.root, "reports", "junit.xml"), (old, old))
        self.assertEqual(spry.slow_file_findings(t.project(), time.time() - 600), [])
        said = spry.test_all_record(t.project(), ["unit=120"])
        self.assertIn("tests.file_seconds: not checked — the JUnit report at reports/junit.xml is older than this run", said)
        self.assertNotIn("! tests:", said)
        os.utime(os.path.join(t.root, "reports", "junit.xml"))
        self.assertIn("! tests: `src/a.test.ts` took 90s", spry.test_all_record(t.project(), ["unit=120"]))

    def test_a_report_without_file_names_matches_by_module_and_by_either_slash(self):
        """pytest's JUnit names a case by its dotted class; a Windows report writes `\\`."""
        usual = {"tests.test_lend.TestLend": 3.0, "tests.test_lend.TestMore": 2.0, "tests.test_due.TestDue": 9.0,
                 "pkg\\b.test.ts": 1.5}
        self.assertEqual(spry.file_seconds(usual, "tests/test_lend.py"), 5.0)
        self.assertEqual(spry.file_seconds(usual, "app/tests/test_lend.py"), 5.0, "run from a package")
        self.assertIsNone(spry.file_seconds(usual, "tests/test_other.py"))
        self.assertEqual(spry.file_seconds(usual, "pkg/b.test.ts"), 1.5)

    def test_no_report_names_nothing(self):
        config = {**CONFIG, "tests": {**CONFIG["tests"], "junit": "reports/junit.xml", "file_seconds": 60}}
        t = self.tree(**{"spry__spry.config.json": json.dumps(config)})
        self.assertEqual(spry.slow_file_findings(t.project()), [])

    def test_an_unreadable_baseline_is_never_written_over(self):
        config = {**CONFIG, "tests": {**CONFIG["tests"], "junit": "reports/junit.xml", "file_seconds": 5}}
        t = self.tree(**{"spry__spry.config.json": json.dumps(config), "reports__junit.xml": "<testsuite/>",
                         "spry__baseline.json": '{\n<<<<<<< HEAD\n "survivors": {}\n'})
        self.report(t, **{"a.test.ts": 9})
        with self.assertRaises(spry.PlanError):
            spry.hold_slow_tests(t.project())
        with open(os.path.join(t.root, "spry", "baseline.json"), encoding="utf-8") as handle:
            self.assertIn("<<<<<<<", handle.read(), "left as it was, to be mended")

    def test_the_held_list_sits_beside_the_survivors(self):
        config = {**CONFIG, "tests": {**CONFIG["tests"], "junit": "reports/junit.xml", "file_seconds": 5}}
        t = self.tree(**{"spry__spry.config.json": json.dumps(config), "reports__junit.xml": "<testsuite/>",
                         "spry__baseline.json": json.dumps({"survivors": {"k": {"file": "a.ts", "line": "x", "slice": "SL-1"}}})})
        self.report(t, **{"a.test.ts": 9})
        spry.hold_slow_tests(t.project())
        with open(os.path.join(t.root, "spry", "baseline.json"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertEqual(json.loads(text), {"slow_tests": {"a.test.ts": 9.0},
                                            "survivors": {"k": {"file": "a.ts", "line": "x", "slice": "SL-1"}}})
        self.assertIn('\n  "a.test.ts": 9.0\n', text, "one entry a line")
        self.report(t, **{"a.test.ts": 1})
        self.assertIn("nothing held", spry.hold_slow_tests(t.project()))
        with open(os.path.join(t.root, "spry", "baseline.json"), encoding="utf-8") as handle:
            self.assertNotIn("slow_tests", json.load(handle))


class LoadShare(Base):
    """CH-219: what a test run spent loading against testing, by package — `/spry:test-all` names those past
    `tests.load_ratio` and `tests.load_seconds` (CH-222); `tests --hold` holds the packages already over."""

    V4 = "@p/cli:test:    Duration  10.00s (transform 9.00s, setup 0ms, import 80.00s, tests 20.00s, environment 0ms)"
    V5 = "  @p/api:test:    Duration  165.54s (tests 65%, transform 21%, import 14%)"

    def test_the_ts_stack_reads_vitest_4_and_5_and_skips_a_replay(self):
        text = "\n".join([self.V4, self.V5, "@p/ui:test: cache hit, replaying logs abc",
                          "@p/ui:test:    Duration  9.00s (transform 1.00s, setup 0ms, import 8.00s, tests 1.00s, environment 0ms)",
                          " Duration  783ms (environment 99%, worker 1%)",
                          " Duration  2.00s (transform 0ms, setup 0ms, import 3.00s, tests 1.00s, environment 0ms)"])
        split = spry.load_split(text)
        self.assertEqual(split["@p/cli"], [8.0, 2.0], "4: transform is inside import, and timed again")
        self.assertEqual(split["@p/api"], [57.9, 107.6], "5: transform and import are loading")
        self.assertEqual(split[""], [1.5, 0.5], "no task runner: the run's own")
        self.assertNotIn("@p/ui", split, "a replayed log is an old run's")
        self.assertEqual(spry.load_split("Tests  3 passed (3)"), {})
        v3 = " Duration  10.00s (transform 1.00s, setup 0ms, collect 8.00s, tests 2.00s, environment 0ms, prepare 0ms)"
        self.assertEqual(spry.load_split(v3), {"": [8.0, 2.0]}, "vitest 3 calls import collect")
        self.assertEqual(spry.load_split(" Duration  2.00s (transform 1.00s, tests 1.00s)"), {}, "no loading phase: nothing")
        self.assertEqual(spry.load_split("packages/cli test:  Duration  10.00s (transform 0ms, setup 0ms, import 8.00s, "
                                         "tests 2.00s, environment 0ms)"), {"packages/cli": [8.0, 2.0]}, "pnpm -r")
        again = "\n".join(["@p/ui:test: cache hit, replaying logs a", "@p/ui:test:    Duration  1.00s (import 1.00s, tests 1.00s)",
                           "@p/ui:test: cache miss, executing b", "@p/ui:test:    Duration  4.00s (import 3.00s, tests 1.00s)"])
        self.assertEqual(spry.load_split(again), {"@p/ui": [3.0, 1.0]}, "run again after a replay: counted")

    def gate(self, t, load, branch="sl-1"):
        os.makedirs(spry.pace_home(t.project()), exist_ok=True)
        with open(os.path.join(spry.pace_home(t.project()), "steps.jsonl"), "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"at": time.time(), "branch": branch, "command": "gate", "seconds": 60, "load": load}) + "\n")

    def suite(self, t, load):
        os.makedirs(spry.pace_home(t.project()), exist_ok=True)
        with open(os.path.join(spry.pace_home(t.project()), "steps.jsonl"), "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"at": time.time(), "branch": "main", "command": "test-all", "seconds": 60, "load": load}) + "\n")

    def test_the_whole_suite_names_a_heavy_package_and_a_held_one_only_when_it_grows(self):
        """CH-222: from the last `/spry:test-all`, never a gate's: a gate runs under other sessions' load."""
        t = self.tree(**{"spry__spry.config.json": json.dumps(CONFIG), "src__a.ts": "a\n"})
        git_repo(t.root)
        self.gate(t, {"@p/x": [90.0, 1.0]}, branch="main")
        self.assertEqual(spry.load_findings(t.project()), [], "a gate's loading is never a finding")
        self.assertIn("no whole-suite run has recorded its loading yet", spry.hold_slow_tests(t.project()),
                      "nor what is held")
        self.suite(t, {"@p/cli": [70.0, 1.0], "@p/web": [60.0, 150.0], "@p/log": [15.0, 1.0]})
        self.assertEqual(len(spry.load_findings(t.project())), 1)
        self.assertIn("held 1 package over 2× loading in the last whole-suite run", spry.hold_slow_tests(t.project()))
        self.assertEqual(spry.load_held(t.project()), {"@p/cli": 70.0})
        self.suite(t, {"@p/cli": [80.0, 1.0], "@p/domain": [90.0, 30.0], "@p/web": [60.0, 150.0], "@p/log": [15.0, 1.0]})
        found = spry.load_findings(t.project())
        self.assertEqual(len(found), 1, found)
        self.assertIn("`@p/domain` spent 90s loading and 30s testing (3×), over `tests.load_ratio` (2×)", found[0])
        self.assertIn("--experimental.importDurations.print", found[0], "how to find the heaviest imports")
        self.suite(t, {"@p/cli": [90.0, 1.0]})
        self.assertIn("up from 70× held", spry.load_findings(t.project())[0], "grown by more than a fifth")
        self.suite(t, {"@p/domain": [90.0, 30.0]})
        spry.hold_slow_tests(t.project())
        self.assertEqual(spry.load_held(t.project()), {"@p/cli": 70.0, "@p/domain": 3.0}, "a run that missed cli keeps it held")
        config = {**CONFIG, "tests": {**CONFIG["tests"], "load_ratio": 0}}
        with open(os.path.join(t.root, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.assertEqual(spry.load_findings(t.project()), [], "0 is off")

    def test_the_record_says_its_findings_and_the_daily_list_shows_them(self):
        heavy = "@p/cli:test:    Duration  90.00s (transform 0ms, setup 0ms, import 80.00s, tests 2.00s, environment 0ms)"
        t = self.tree(**{"spry__spry.config.json": json.dumps(CONFIG), ".spry__test-all__unit.log": heavy + "\n"})
        git_repo(t.root)
        self.assertIn("no whole-suite run since", "\n".join(spry.suite_since(t.project(), 0)))
        said = spry.test_all_record(t.project(), ["unit=120"], ["unit=.spry/test-all/unit.log"])
        self.assertIn("\n! tests: `@p/cli` spent 88s loading and 2s testing (39.9×)", said)
        lines = spry.suite_since(t.project(), 0)
        self.assertTrue(lines[0].startswith("- `@p/cli` spent 88s loading"), lines)
        self.assertEqual(spry.suite_since(t.project(), time.time() + 1)[0][:20], "- no whole-suite run")
        spry.hold_slow_tests(t.project())
        spry.test_all_record(t.project(), ["unit=120"], ["unit=.spry/test-all/unit.log"])
        self.assertTrue(spry.suite_since(t.project(), 0)[0].startswith("- nothing over"), "held: no finding")
        with open(os.path.join(spry.pace_home(t.project()), "steps.jsonl"), "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"at": time.time() + 1, "command": "test-all", "seconds": 9}) + "\n")
        self.assertIn("ran before its findings were kept", spry.suite_since(t.project(), 0)[0], "an older run's row")

    def test_hold_needs_one_of_the_two_and_says_when_nothing_ran(self):
        config = {**CONFIG, "tests": {**CONFIG["tests"], "load_ratio": 0}}
        t = self.tree(**{"spry__spry.config.json": json.dumps(config)})
        with self.assertRaises(SystemExit):
            spry.hold_slow_tests(t.project())
        t = self.tree(**{"spry__spry.config.json": json.dumps(CONFIG)})
        self.assertIn("no whole-suite run has recorded its loading yet", spry.hold_slow_tests(t.project()))

    def test_pace_says_the_median_beside_the_testing(self):
        chosen = [{"gates": [{"load": {"a": [30.0, 10.0], "b": [0.0, 0.0]}}, {"load": {"a": [10.0, 10.0]}}, {}],
                   "falsify": [{"load": [20.0, 10.0]}, {"controls": 3}]}]
        said = spry.pace_loading(chosen)
        self.assertEqual(said[1], "## Loading")
        self.assertIn("gate 2.0× over 2 runs · falsify 2.0× over 1 run", said[3])
        self.assertIn("Loading", spry.PACE_SUMMARY, "pace --summary keeps it")
        self.assertEqual(spry.pace_loading([{"gates": [{}], "falsify": []}]), [], "nothing recorded, nothing said")

    def test_record_reads_each_part_s_log_and_the_upkeep_line_says_it(self):
        t = self.tree(**{"spry__spry.config.json": json.dumps(CONFIG), ".spry__test-all__unit.log": self.V4 + "\n"})
        git_repo(t.root)
        said = spry.test_all_record(t.project(), ["unit=120"], ["unit=.spry/test-all/unit.log"])
        self.assertIn("loading 8s, testing 2s", said)
        self.assertIn("(loading 8s, testing 2s)", spry.upkeep_line(t.project()))
        with self.assertRaises(SystemExit):
            spry.test_all_record(t.project(), ["unit=1"], ["unit=.spry/test-all/none.log"])


class Proc(Base):
    """`proc` (CH-72): only the sections of a process file a skill needs."""

    TEXT = ("---\ntitle: P\naudience: 8\n---\n# P\n\nOpening rule.\n\n## Open — `/spry:x`\n\nopen body\n\n"
            "### Sub\n\nsub body\n\n## Close\n\nclose body\n")

    def test_the_opening_and_each_section_named_with_what_is_under_it(self):
        t = self.tree(**{"spry__process__p.md": self.TEXT})
        out = spry.proc(t.project(), "p", ["open"])
        self.assertEqual(out, "# P\n\nOpening rule.\n\n## Open — `/spry:x`\n\nopen body\n\n### Sub\n\nsub body\n")
        self.assertIn("close body", spry.proc(t.project(), "p.md", ["Clo"]), "a heading's first words match")
        self.assertEqual(spry.proc(t.project(), "p", [], listing=True), "Open · 8 lines\n  Sub · 4 lines\nClose · 4 lines\n")
        with self.assertRaises(SystemExit) as caught:
            spry.proc(t.project(), "p", ["Merge"])
        self.assertIn("its sections: Open, Close", str(caught.exception))

    def test_every_skill_names_sections_that_exist(self):
        import shlex
        t = self.tree()
        plugins = [os.path.join(REPO, "plugins", p) for p in sorted(os.listdir(os.path.join(REPO, "plugins")))]
        for plugin in plugins:   # the add-ons' files beside the core's, as `kit addon` puts them
            shutil.copytree(os.path.join(plugin, "process"), os.path.join(t.root, "spry", "process"), dirs_exist_ok=True)
        seen = 0
        for plugin, name in [(p, n) for p in plugins for n in os.listdir(os.path.join(p, "skills"))]:
            with open(os.path.join(plugin, "skills", name, "SKILL.md"), encoding="utf-8") as handle:
                text = " ".join(handle.read().split())
            for call in re.findall(r"`python3 spry/tool/spry\.py kit proc ([^`]+)`", text):
                words = shlex.split(call.split(";")[0])
                if words[0] == "--for":
                    continue   # counted below
                spry.proc(t.project(), words[0], words[1:])
                seen += 1
            for extra in re.findall(r"adding `([^`]+)`", text):
                file = re.search(r"spry\.py kit proc (\w+)", text).group(1)
                spry.proc(t.project(), file, shlex.split(extra))
            for skill in re.findall(r"spry\.py (?:kit proc --for|slice brief SL-<n> --as) ([\w-]+)", text):
                self.assertEqual(skill, name, "a skill asks for its own reading")
                spry.proc_for(t.project(), skill)
                seen += 1
        self.assertGreaterEqual(seen, 9)

    def test_proc_for_prints_all_a_skill_reads_before_it_starts(self):
        """CH-82: one call, not one per file. CH-88: steps are in the sections themselves."""
        t = self.tree()
        out = spry.proc_for(t.project(), "slice-close")
        for part in ("## Close — `/spry:slice-close [SL-n]`", "## When to stop and ask", "## While building",
                     "# Writing rules", "# Chat rules"):
            self.assertIn(part, out)
        self.assertNotIn("\n## Steps —", out)
        self.assertNotIn("\n## Plan —", out, "only the sections the skill runs")
        self.assertIn("`spry.py slice step SL-<n> --commit`", spry.proc_for(t.project(), "slice-build"))
        self.assertIn("## Test kinds", spry.proc_for(t.project(), "slice-plan"))
        p = t.project()
        self.assertIn("# Conflict check", spry.proc_for(p, "slice-plan"))
        self.assertIn("## Merge", spry.proc_for(p, "merge"))
        with self.assertRaises(SystemExit) as caught:
            spry.proc_for(p, "status")
        self.assertIn("proc --for takes: slice-open, slice-plan, slice-build, slice-close, merge, review, record", str(caught.exception))
        # The six a person starts: a procedure that needs one mid-way reads it here, not through the Skill tool.
        for skill, part in (("review", "## 5a. Fix, then merge"), ("record", "# Recording knowledge"),
                            ("compact", "## 5. Verify and deliver"), ("task", "## Bugs and tasks"),
                            ("process-change", "# Changing the process"), ("worktree", "## Worktrees")):
            out = spry.proc_for(p, skill)
            self.assertIn(part, out, skill)
            self.assertIn("# Chat rules", out, skill)
        self.assertNotIn("## 1. Find the parent", spry.proc_for(p, "task"), "only the section a task reads")
        self.assertIn("### b. Plan", spry.proc_for(p, "review-plan"))
        self.assertNotIn("### a. Slice", spry.proc_for(p, "review-plan"))
        self.assertIn("### c. Other", spry.proc_for(p, "review-other"))

    def test_a_brief_for_a_skill_ends_with_what_it_reads_first(self):
        """CH-82: `brief --as` carries the parent, the feature, `related` and the procedure, so a plan
        session asks for none of them one call at a time; without `--as` the brief is as it was."""
        t = self.tree(**{f"{S}__SL-2-b.md": slice_("SL-2", state="planned")})
        p = t.project()
        out = spry.brief(p, "SL-2", skill="slice-plan")
        self.assertIn(f"## Story — `{S}/README.md`", out)
        self.assertIn("| AC-1 | x | y | z |", out, "the parent, whole")
        self.assertNotIn("<!-- spry:proof -->", out, "generated blocks left out")
        self.assertIn(f"## Feature — `{F}/README.md`", out)
        self.assertIn("## Related — the conflict check starts here", out)
        self.assertIn("### Siblings", out)
        self.assertIn("## Procedure\n\n# Slicing", out)
        self.assertIn("## Plan — `/spry:slice-plan [SL-n]`", out)
        build = spry.brief(p, "SL-1", skill="slice-build")
        self.assertIn("## Build — `/spry:slice-build [SL-n]`", build)
        self.assertNotIn("## Story —", build, "the planning is not read again at the build")
        plain = spry.brief(p, "SL-1")
        self.assertNotIn("## Procedure", plain)
        review = spry.brief(p, "SL-1", diff=True, skill="slice-close")
        self.assertIn("## Procedure\n\n# Reviewing", review, "CH-85: a reviewer's checks come with its diff")
        self.assertIn("### a. Slice", review)
        self.assertNotIn("## 5. Post", review, "the rest is for the session that runs the review")
        self.assertNotIn("## Close —", review)


    def fitted(self, p, skill, limit, ident="SL-2"):
        p.config["brief"] = {"max_chars": limit}
        return spry.brief(p, ident, skill=skill)

    def test_a_brief_over_its_limit_leaves_out_the_least_first_and_names_each(self):
        """`brief.max_chars`: the fewest cuts that fit, in order, each with the command that prints it; off, the
        brief is as it was."""
        t = self.tree(**{f"{S}__SL-2-b.md": slice_("SL-2", state="planned")})
        p = t.project()
        feature = next(a for a in p.items["SL-2"].ancestors() if a.type == "feature")
        feature.text += "\n## Rules\n\n- R-1: four books at most.\n\n## How it works\n\n" + "A long story. " * 300 + "\n"
        rel = "## Similar text\n- S-8 Near (ready) — a.md · 0.51\n" + "".join(
            f"- S-{n} Far, and named at some length (ready) — spry/plan/far/S-{n}/README.md · 0.12\n" for n in range(9, 14))
        with unittest.mock.patch.object(spry, "related", lambda *a, **k: rel):
            whole = self.fitted(p, "slice-open", 0)
            self.assertNotIn("Left out", whole)
            self.assertEqual(self.fitted(p, "slice-open", len(whole)), whole, "one that fits is whole")
            out = self.fitted(p, "slice-open", len(whole) - 1)
            self.assertTrue(out.startswith("Left out to fit `brief.max_chars`"), out[:200])
            self.assertIn("- 5 scored below 0.35 left out: `spry.py plan related ", out)
            out = self.fitted(p, "slice-open", len(whole) - 3000)
            self.assertIn("S-8 Near", out)
            self.assertNotIn("S-9 Far", out)
            self.assertIn('`spry.py kit proc slicing "Build" "While building"`', out)
            self.assertNotIn("## Build — `/spry:slice-build", out)
            self.assertIn("## Plan — `/spry:slice-plan", out, "the stage this session is at stays")
            self.assertIn("A long story.", out, "no more cut than needed")
            out = self.fitted(p, "slice-open", 9000)
            self.assertLessEqual(len(out), 9000)
            self.assertIn("`spry.py kit proc --for slice-plan`; then, when you build, `spry.py kit proc --for slice-build`", out)
            self.assertNotIn("# Slicing", out)
            tight = self.fitted(p, "slice-open", 1)
            self.assertNotIn("A long story.", tight)
            self.assertIn("- R-1: four books at most.", tight, "a feature keeps its rules")
            self.assertIn(f"read `{F}/README.md`", tight)
        close = self.fitted(p, "slice-close", 100, "SL-1")
        self.assertIn("`spry.py kit proc --for slice-close`", close)
        self.assertNotIn("Left out", spry.brief(p, "SL-1", diff=True, skill="slice-close"), "a reviewer's is never cut")

    def test_a_brief_cut_to_its_first_guide_names_the_rest(self):
        t = self.tree()
        item = t.project().items["SL-1"]
        guides = "## Conventions\n\nMatched.\n\n- One — `a.md`\n- Two — `b.md`\n- Three — `c.md`\n"
        cut = spry.brief_guides_cut(item, guides)
        self.assertIn("- One — `a.md`\n- 2 more, left out here", cut)
        self.assertIn("`spry.py slice brief SL-1 --guides`", cut)
        self.assertNotIn("Two", cut)
        self.assertIsNone(spry.brief_guides_cut(item, "## Conventions\n\n- One — `a.md`\n"))


class Grouped(Base):
    """The names `--help` lists: a few top-level commands and groups, each command under one name, every
    old name parsing unlisted to the same command, and `done`, `view` and `hooks` folded."""

    def out(self, root, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            try:
                code = spry.main(["--root", root, *argv])
            except SystemExit as e:
                code = e.code
        return code, buf.getvalue()

    def test_every_command_has_one_listed_name(self):
        named = [n for n in spry.TOP if n not in spry.GROUPS]
        named += [key for g in spry.GROUPS.values() for _, key in g[1]]
        self.assertEqual(len(named), len(set(named)), "a command listed under two names")
        self.assertEqual(sorted(named + list(spry.FOLDED)), sorted(spry.COMMANDS))
        helped = io.StringIO()
        with contextlib.redirect_stdout(helped), self.assertRaises(SystemExit):
            spry.main(["--help"])
        listed = re.findall(r"(?m)^    ([a-z][\w-]*)", helped.getvalue().split("<command>\n", 1)[1])
        self.assertEqual(listed, spry.TOP, "--help lists the top level alone, old names unlisted")

    def test_old_and_grouped_names_run_the_same_command(self):
        for old, new in [(["backlog", "--plain"], ["plan", "backlog", "--plain"]), (["coverage"], ["plan", "coverage"]),
                         (["index", "--check"], ["plan", "index", "--check"]),
                         (["codeowners", "--check"], ["kit", "codeowners", "--check"])]:
            self.assertEqual(self.out(EXAMPLE, *old), self.out(EXAMPLE, *new), new)
        for argv, key in [(["slice", "merge-ready"], "merge-ready"), (["tidy", "merge", "SL-1"], "tidy-merge"),
                          (["hook", "git"], "hooks"), (["hook", "agent", "session"], "agent-hook"), (["kit", "proc", "chat"], "proc")]:
            self.assertEqual(spry.command_key(spry.command_parser().parse_args(argv)), key)

    def test_done_is_a_backlog_section(self):
        done = self.out(EXAMPLE, "done")[1]
        code, page = self.out(EXAMPLE, "plan", "backlog", "--section", "done")
        self.assertEqual(code, 0)
        self.assertEqual(page, "### Done\n\n" + done)
        both = self.out(EXAMPLE, "backlog", "--section", "slices", "--section", "done", "--plain")[1]
        self.assertEqual(re.findall(r"(?m)^### .*", both), ["### Slices", "### Done"])
        self.assertNotIn("### Done", self.out(EXAMPLE, "backlog")[1], "the backlog shows Done only when asked")

    def test_backlog_write_is_what_view_wrote(self):
        t = self.tree()
        self.assertEqual(self.out(t.root, "backlog", "--since", "HEAD")[0], "--since goes with --write")
        self.assertIn("--write writes every page", self.out(t.root, "backlog", "--write", "--plain")[0])
        code, said = self.out(t.root, "plan", "backlog", "--write")
        self.assertEqual(code, 0)
        self.assertIn("wrote: ", said)
        view = os.path.join(t.root, ".spry", "view")
        written = {f: open(os.path.join(view, f), encoding="utf-8").read() for f in os.listdir(view)}
        shutil.rmtree(view)
        self.assertEqual(self.out(t.root, "view"), (0, said))
        self.assertEqual({f: open(os.path.join(view, f), encoding="utf-8").read() for f in os.listdir(view)}, written)

    def test_hooks_see_the_grouped_names(self):
        self.assertEqual(spry.long_check("python3 spry/tool/spry.py slice step SL-1 --commit"), "step SL-1 --commit")
        self.assertEqual(spry.long_check("python3 spry/tool/spry.py slice merge-ready 12"), "merge-ready 12")
        self.assertIsNone(spry.long_check("python3 spry/tool/spry.py slice brief SL-1"))
        self.assertTrue(spry.statusline_ours("python3 spry/tool/spry.py hook statusline"))
        self.assertTrue(spry.statusline_ours("python3 spry/tool/spry.py statusline"))


class Snapshot(unittest.TestCase):
    """What the tool shows the world stays as `tests/snapshots/cli.json` records it: every command's
    arguments, and what the read-only commands print for the worked example. A change meant to show
    differently rewrites it: `python3 tests/snapshot.py --update`."""

    def test_the_commands_and_their_output_are_as_recorded(self):
        sys.path.insert(0, HERE)
        import snapshot
        with open(snapshot.SNAPSHOT, encoding="utf-8") as f:
            recorded = json.load(f)
        now = json.loads(json.dumps(snapshot.current(), sort_keys=True))
        self.assertEqual(recorded["cli"], now["cli"], "a command's arguments changed")
        for argv, out in recorded["example"].items():
            self.assertEqual(out, now["example"].get(argv), f"`{argv}` prints something else")
        self.assertEqual(sorted(recorded["example"]), sorted(now["example"]))


if __name__ == "__main__":
    unittest.main()
