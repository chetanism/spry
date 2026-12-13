"""Tests of `patch`: a project's own changes to the tool, kept across updates (v2 release 3b)."""
from common import *  # noqa: F401,F403

TOOL = os.path.join(REPO, "plugins", "spry", "tool", "spry.py")
LIST_LINE = "no local patches: the tool is as spry shipped it"        # in patch.py
SCRUB_LINE = "    print(f\"{len(hits)} private word"                     # in kit.py
# the releases these tests make: the next two after this tool's own version
NOW = spry.VERSION
NEXT, AFTER = (".".join([NOW.split(".")[0], str(int(NOW.split(".")[1]) + n), "0"]) for n in (1, 2))
FALSIFY_LINE = '    """About how long a plan takes, for the lock\'s slots; None when no run was recorded."""'


class Patch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(rmtree, self.tmp)
        with open(TOOL, encoding="utf-8") as handle:
            self.stock = handle.read()
        for line in (LIST_LINE, SCRUB_LINE, FALSIFY_LINE):
            self.assertEqual(self.stock.count(line), 1, line)
        self.old = self.release("old", [])
        self.root = os.path.join(self.tmp, "project")
        os.makedirs(os.path.join(self.root, "spry", "tool"))
        shutil.copyfile(TOOL, self.own)
        with open(os.path.join(self.root, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            handle.write('{\n  "spry": "' + NOW + '",\n  "product": "Test"\n}\n')
        self.assertIn("no local patches", self.run_tool(self.old, "patch", "apply").stdout)

    @property
    def own(self):
        return os.path.join(self.root, "spry", "tool", "spry.py")

    def release(self, name, changes, version=None, changelog=""):
        """A plugin folder holding this release with each (old, new) text replaced, and a changelog."""
        text = self.stock
        for old, new in changes:
            self.assertIn(old, text)
            text = text.replace(old, new, 1)
        if version:
            text = text.replace(f'VERSION = "{spry.VERSION}"', f'VERSION = "{version}"', 1)
        path = os.path.join(self.tmp, name, "tool", "spry.py")
        os.makedirs(os.path.dirname(path))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        if changelog:
            with open(os.path.join(self.tmp, name, "CHANGELOG.md"), "w", encoding="utf-8") as handle:
                handle.write(changelog)
        return path

    def run_tool(self, tool, *args):
        env = {**os.environ, "HOME": self.tmp, "USERPROFILE": self.tmp}   # no installed plugin, no git config of ours
        return subprocess.run([sys.executable, tool, "--root", self.root, *args], capture_output=True, text=True,
                              encoding="utf-8", env=env)

    def edit(self, old, new):
        with open(self.own, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn(old, text)
        with open(self.own, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new, 1))

    def save(self, name, *more, tool=None):
        done = self.run_tool(tool or self.old, "patch", "save", name, *more)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout

    def text(self):
        with open(self.own, encoding="utf-8") as handle:
            return handle.read()

    def config(self):
        with open(os.path.join(self.root, "spry", "spry.config.json"), encoding="utf-8") as handle:
            return json.load(handle)

    def patch_files(self):
        folder = os.path.join(self.root, "spry", "tool", "patches")
        return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

    def test_an_edit_fails_check_until_it_is_saved_and_the_tool_says_it_is_patched(self):
        self.assertEqual(self.config()["tool"]["stock"], self.config()["tool"]["patched"])
        self.edit(LIST_LINE, "no patches here")
        self.assertIn("edited and not saved as a patch", self.run_tool(self.own, "check").stdout)
        refused = self.run_tool(self.old, "patch", "save", "shorter")
        self.assertIn("--why", refused.stderr)
        out = self.save("shorter", "--why", "our words")
        self.assertIn("saved: spry/tool/patches/01-shorter.patch (patch.py)", out)
        self.assertEqual(self.patch_files(), ["01-shorter.patch"])
        with open(os.path.join(self.root, "spry", "tool", "patches", "01-shorter.patch"), encoding="utf-8") as handle:
            saved = handle.read()
        self.assertTrue(saved.startswith("Why: our words\nUpstream: not yet\nModules: patch.py\n\n--- a/spry/tool/spry.py"))
        self.assertIn('+        return ["no patches here"]', saved)
        self.assertNotIn("PATCHES", saved, "the count is the one line a patch never carries")
        self.assertIn("PATCHES = 1", self.text())
        self.assertEqual(self.run_tool(self.own, "--version").stdout.strip(), f"{spry.VERSION} +1 local patch")
        check = self.run_tool(self.own, "check").stdout
        self.assertNotIn("not saved", check)
        self.assertIn(f"· tool {spry.VERSION} +1 local patch", check)
        project = spry.Project(self.root, load=False)
        self.assertEqual(spry.patch_status(project),
                         f"Tool: {spry.VERSION} +1 local patch — not contributed yet: shorter (/spry:contribute)")
        self.edit("no patches here", "no patches at all")
        self.save("shorter", "--upstream", "this project only")
        self.assertEqual(self.patch_files(), ["01-shorter.patch"], "the last patch is saved again under its name")
        self.assertEqual(spry.patch_status(spry.Project(self.root, load=False)), f"Tool: {spry.VERSION} +1 local patch")
        os.remove(os.path.join(self.root, "spry", "tool", "patches", "01-shorter.patch"))
        self.assertIn("carries 1 local patch but spry/tool/patches/ holds 0", self.run_tool(self.own, "check").stdout)

    def test_a_patch_is_merged_onto_the_next_release_and_kept(self):
        self.edit(LIST_LINE, "no patches here")
        self.save("shorter", "--why", "our words")
        new = self.release("new", [(SCRUB_LINE, "    # upstream's change\n" + SCRUB_LINE)], version=NEXT)
        done = self.run_tool(new, "patch", "apply")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn(f"tool: {NEXT} +1 local patch (from {NOW})\n- shorter: kept", done.stdout)
        text = self.text()
        self.assertIn("no patches here", text)
        self.assertIn("# upstream's change", text)
        self.assertIn(f'VERSION = "{NEXT}"', text)
        self.assertIn("PATCHES = 1", text)
        with open(new, encoding="utf-8") as handle:
            self.assertEqual(self.config()["tool"], {"stock": spry.tool_hash(handle.read()),
                                                     "patched": spry.tool_hash(text)})
        self.assertNotIn("not saved", self.run_tool(self.own, "check").stdout)
        self.assertEqual(self.run_tool(new, "patch", "apply").returncode, 0, "applying again changes nothing")
        self.assertEqual(self.text(), text)

    def test_a_patch_upstream_shipped_is_dropped_and_one_it_partly_shipped_keeps_the_rest(self):
        self.edit(LIST_LINE, "no patches here")
        self.edit(SCRUB_LINE, SCRUB_LINE.replace("private word", "private term"))
        self.save("two", "--why", "both")
        new = self.release("new", [(LIST_LINE, "no patches here")], version=NEXT)
        done = self.run_tool(new, "patch", "apply")
        self.assertIn("- two: partly upstream: what is left is kept — review it", done.stdout)
        with open(os.path.join(self.root, "spry", "tool", "patches", "01-two.patch"), encoding="utf-8") as handle:
            left = handle.read()
        self.assertIn("private term", left)
        self.assertNotIn("no patches here", left)
        self.assertEqual(spry.read_patches(spry.Project(self.root, load=False))[0].header["Modules"], "kit.py")
        newer = self.release("newer", [(LIST_LINE, "no patches here"),
                                       (SCRUB_LINE, SCRUB_LINE.replace("private word", "private term"))],
                             version=AFTER)
        done = self.run_tool(newer, "patch", "apply")
        self.assertIn(f"tool: {AFTER} (from {NEXT})\n- two: upstream has it: dropped", done.stdout)
        self.assertEqual(self.patch_files(), [])
        with open(newer, encoding="utf-8") as handle:
            self.assertEqual(self.text(), handle.read(), "nothing left: the tool is the release as shipped")

    def test_a_conflict_stops_the_update_until_it_is_redone_dropped_or_put_back(self):
        self.edit(LIST_LINE, "no patches here")
        self.save("shorter", "--why", "our words")
        before = self.text()
        new = self.release("new", [(LIST_LINE, "nothing patched")], version=NEXT)
        done = self.run_tool(new, "patch", "apply")
        self.assertEqual(done.returncode, 1)
        self.assertIn("stopped on spry/tool/patches/01-shorter.patch: 1 conflict", done.stdout)
        self.assertIn(f"<<<<<<< spry {NEXT}", self.text())
        self.assertIn("`patch apply` stopped on a patch and is unfinished", self.run_tool(new, "check").stdout)
        self.assertIn("unfinished", self.run_tool(new, "patch", "save", "other", "--why", "x").stderr)
        self.assertIn("stopped on a patch", self.run_tool(new, "patch", "apply").stderr)
        self.assertEqual(self.run_tool(new, "patch", "apply", "--abort").returncode, 0)
        self.assertEqual(self.text(), before, "--abort puts the tool back byte for byte")
        self.assertEqual(self.patch_files(), ["01-shorter.patch"])

        self.run_tool(new, "patch", "apply")
        self.assertIn("still holds conflict markers", self.run_tool(new, "patch", "apply", "--continue").stderr)
        text = re.sub(r"<<<<<<< .*?\n(.*?)=======\n.*?>>>>>>> .*?\n",
                      lambda m: m.group(1).replace("nothing patched", "nothing patched here"), self.text(), flags=re.S)
        with open(self.own, "w", encoding="utf-8") as handle:
            handle.write(text)
        done = self.run_tool(new, "patch", "apply", "--continue")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("- shorter: redone by hand", done.stdout)
        self.assertIn("nothing patched here", self.text())
        self.assertNotIn("not saved", self.run_tool(self.own, "check").stdout)

        newer = self.release("newer", [(LIST_LINE, "patched nowhere")], version=AFTER)
        self.assertEqual(self.run_tool(newer, "patch", "apply").returncode, 1)
        done = self.run_tool(newer, "patch", "apply", "--drop")
        self.assertIn("- shorter: dropped on a yes", done.stdout)
        self.assertEqual(self.patch_files(), [])
        with open(newer, encoding="utf-8") as handle:
            self.assertEqual(self.text(), handle.read())

    def test_an_unsaved_edit_stops_the_update_before_it_is_overwritten(self):
        self.edit(LIST_LINE, "no patches here")
        self.save("shorter", "--why", "our words")
        self.edit(SCRUB_LINE, SCRUB_LINE.replace("private word", "private term"))
        new = self.release("new", [], version=NEXT)
        done = self.run_tool(new, "patch", "apply")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("edited and not saved as a patch", done.stderr)
        self.assertIn("private term", self.text())
        self.assertIn("run `patch apply` with the plugin's spry.py", self.run_tool(self.own, "patch", "apply").stderr)

    def test_a_patch_to_a_check_is_named_and_a_shipped_contribution_asks_for_review(self):
        self.edit(FALSIFY_LINE, FALSIFY_LINE.replace("About how long", "Roughly how long"))
        self.save("slots", "--why", "clearer", "--upstream", "contributed #42")
        project = spry.Project(self.root, load=False)
        self.assertEqual(spry.read_patches(project)[0].header["Modules"], "falsify.py")
        self.assertEqual(spry.patch_status(project), f"Tool: {spry.VERSION} +1 local patch — changes a check: slots")
        self.assertIn("(changes a check)", "\n".join(spry.patch_list(project)))
        new = self.release("new", [(SCRUB_LINE, "    # upstream's change\n" + SCRUB_LINE)], version=NEXT,
                           changelog=f"# Changelog\n\n## {NEXT} · 2026-12-20\n\n- the slots, worded (#42)\n\n"
                                     "## 0.119.0 · 2026-12-12\n\n- older (#7)\n")
        done = self.run_tool(new, "patch", "apply")
        self.assertIn("- slots: kept, but #42 shipped: upstream did it differently — review", done.stdout)

    def test_a_patch_to_a_stack_module_or_the_joined_tables_changes_a_check(self):
        made = lambda modules: spry.ToolPatch(1, "x", "x.patch", {"Modules": modules}, [])  # noqa: E731
        self.assertTrue(spry.changes_a_check(made("stacks/ts/stack.py")))
        self.assertTrue(spry.changes_a_check(made("plan.py, joined.py")))
        self.assertFalse(spry.changes_a_check(made("stack.py, pace.py")))

    def test_a_shallow_clone_saves_with_its_own_copy(self):
        def git(*args, cwd=None):
            subprocess.run(["git", *args], cwd=cwd or self.root, check=True, capture_output=True)
        git("init", "-q")
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "spry")
        clone = os.path.join(self.tmp, "clone")
        git("clone", "-q", "--depth", "1", "file://" + self.root, clone, cwd=self.tmp)
        self.root = clone
        self.edit(LIST_LINE, "no patches here")
        out = self.save("shorter", "--why", "our words", tool=self.own)
        self.assertIn("saved: spry/tool/patches/01-shorter.patch", out)
        self.assertNotIn("not saved", self.run_tool(self.own, "check").stdout)

    def test_a_release_copied_over_a_patched_tool_gets_its_patches_back_from_the_commit(self):
        def git(*args):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        git("init", "-q")
        self.edit(LIST_LINE, "no patches here")
        self.save("shorter", "--why", "our words")
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "patched")
        new = self.release("new", [(SCRUB_LINE, "    # upstream's change\n" + SCRUB_LINE)], version=NEXT)
        shutil.copyfile(new, self.own)
        self.assertIn("a release was copied over the patched tool", self.run_tool(new, "check").stdout)
        done = self.run_tool(new, "patch", "apply")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("- shorter: kept", done.stdout)
        self.assertIn("no patches here", self.text())

    def patch_texts(self):
        out = {}
        for name in self.patch_files():
            with open(os.path.join(self.root, "spry", "tool", "patches", name), encoding="utf-8") as handle:
                out[name] = handle.read()
        return out

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True,
                       env={**os.environ, "HOME": self.tmp})

    def commit(self):
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x")

    def test_saving_a_release_copied_over_the_tool_is_refused_not_saved_as_a_patch_that_undoes_the_others(self):
        self.git("init", "-q")
        self.edit(LIST_LINE, "no patches here")
        self.save("shorter", "--why", "our words")
        self.commit()
        new = self.release("new", [], version=NEXT)
        shutil.copyfile(new, self.own)
        self.assertIn("a release was copied over the patched tool", self.run_tool(new, "check").stdout)
        refused = self.run_tool(new, "patch", "save", "fix", "--why", "x")
        self.assertIn("a release was copied over the patched tool", refused.stderr)
        self.assertEqual(self.patch_files(), ["01-shorter.patch"])
        shutil.copyfile(self.old, self.own)
        self.assertIn("a release was copied over", self.run_tool(self.old, "patch", "save", "fix", "--why", "x").stderr,
                      "the same version copied over, as `vendor --force` does")

    def test_a_patched_tool_whose_patch_file_is_gone_is_not_overwritten(self):
        self.edit(LIST_LINE, "no patches here")
        self.save("shorter", "--why", "our words")
        os.remove(os.path.join(self.root, "spry", "tool", "patches", "01-shorter.patch"))
        done = self.run_tool(self.release("new", [], version=NEXT), "patch", "apply")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("carries 1 local patch but spry/tool/patches/ holds 0", done.stderr)
        self.assertIn("no patches here", self.text())

    def test_with_no_record_an_edit_is_found_against_a_plugin_copy_and_kept(self):
        with open(os.path.join(self.root, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            handle.write('{\n  "spry": "' + NOW + '"\n}\n')
        self.edit(LIST_LINE, "no patches here")
        self.assertNotIn("not saved", self.run_tool(self.own, "check").stdout, "no record: nothing to check against")
        plugins = os.path.join(self.tmp, ".claude", "plugins", "cache", "market", "spry", spry.VERSION, "tool")
        os.makedirs(plugins)
        shutil.copyfile(TOOL, os.path.join(plugins, "spry.py"))
        done = self.run_tool(self.release("new", [], version=NEXT), "patch", "apply")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn(f"differs from spry {spry.VERSION} as shipped — save the edit first", done.stderr)
        self.assertIn("no patches here", self.text())
        self.assertIn("saved:", self.save("shorter", "--why", "our words", tool=self.own))
        shutil.rmtree(os.path.join(self.tmp, ".claude"))
        with open(os.path.join(self.root, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            handle.write('{\n  "spry": "' + NOW + '"\n}\n')
        os.remove(os.path.join(self.root, "spry", "tool", "patches", "01-shorter.patch"))
        shutil.copyfile(TOOL, self.own)
        done = self.run_tool(self.release("newer", [], version=AFTER), "patch", "apply")
        self.assertIn(f"no copy of {NOW} to compare with: the old tool was replaced whole", done.stdout)

    def test_an_interrupted_update_is_put_back_whole_by_abort(self):
        self.edit(LIST_LINE, "no patches here")
        self.save("shorter", "--why", "our words")
        self.edit(SCRUB_LINE, SCRUB_LINE.replace("private word", "private term"))
        self.save("term", "--why", "our words")
        before = self.patch_texts()
        tool_before, config_before = self.text(), self.config()
        project = spry.Project(self.root, load=False)
        with open(os.path.join(project.spry, "spry.config.json"), encoding="utf-8") as handle:
            project.config = json.load(handle)
        write = spry.write

        def cut_off(path, text):
            if path.endswith("02-term.patch"):   # the first patch saved again, the second not yet
                raise KeyboardInterrupt
            write(path, text)
        with unittest.mock.patch.object(spry, "write", cut_off), self.assertRaises(KeyboardInterrupt):
            spry.patch_apply(project)
        self.assertIn("cut off", self.run_tool(TOOL, "patch", "apply", "--continue").stderr)
        done = self.run_tool(TOOL, "patch", "apply", "--abort")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.patch_texts(), before)
        self.assertEqual((self.text(), self.config()), (tool_before, config_before))
        self.assertFalse(os.path.exists(os.path.join(self.root, ".spry", "patch-apply")))

        new = self.release("new", [(LIST_LINE, "nothing patched")], version=NEXT)
        self.assertEqual(self.run_tool(new, "patch", "apply").returncode, 1, "stops on the first of two")
        self.assertEqual(self.run_tool(new, "patch", "apply", "--abort").returncode, 0)
        self.assertEqual((self.text(), self.config()), (tool_before, config_before))
        done = self.run_tool(new, "patch", "apply")
        done = self.run_tool(new, "patch", "apply", "--drop")
        self.assertIn("- shorter: dropped on a yes\n- term: kept", done.stdout)
        self.assertEqual(self.patch_files(), ["01-term.patch"], "renumbered after the dropped one")

    def test_a_merge_that_does_not_compile_stops_like_a_conflict(self):
        self.edit(LIST_LINE, "no patches here")
        self.save("shorter", "--why", "our words")
        project = spry.Project(self.root, load=False)
        with unittest.mock.patch.object(spry, "compiles", side_effect=["line 9: invalid syntax"]):
            code, lines = spry.patch_apply(project)
        self.assertEqual(code, 1)
        self.assertIn("merged, but the tool does not compile (line 9: invalid syntax)", lines[0])
        self.assertEqual(self.run_tool(TOOL, "patch", "apply", "--abort").returncode, 0)

    def test_a_crlf_checkout_is_the_same_tool(self):
        self.edit(LIST_LINE, "no patches here")
        self.save("shorter", "--why", "our words")
        for path in (self.own, os.path.join(self.root, "spry", "tool", "patches", "01-shorter.patch")):
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            with open(path, "w", encoding="utf-8", newline="\r\n") as handle:
                handle.write(text)
        self.assertNotIn("not saved", self.run_tool(self.own, "check").stdout)
        done = self.run_tool(self.release("new", [(SCRUB_LINE, "    # upstream\n" + SCRUB_LINE)], version=NEXT),
                             "patch", "apply")
        self.assertIn("- shorter: kept", done.stdout)

    def test_a_users_conflict_style_changes_nothing(self):
        with open(os.path.join(self.tmp, ".gitconfig"), "w", encoding="utf-8") as handle:
            handle.write("[merge]\n\tconflictStyle = zdiff3\n")
        self.edit(LIST_LINE, "no patches here")
        self.save("shorter", "--why", "our words")
        self.run_tool(self.release("new", [(LIST_LINE, "nothing patched")], version=NEXT), "patch", "apply")
        self.assertNotIn("|||||||", self.text())

    def test_vendor_diff_says_release_and_patches(self):
        self.edit(LIST_LINE, "no patches here")
        self.save("shorter", "--why", "our words")
        plugin = os.path.join(self.tmp, "plugin")
        shutil.copytree(os.path.join(REPO, "plugins", "spry", "process"), os.path.join(plugin, "process"))
        os.makedirs(os.path.join(plugin, "tool"))
        shutil.copyfile(TOOL, os.path.join(plugin, "tool", "spry.py"))
        shutil.copytree(os.path.join(REPO, "plugins", "spry", "process"), os.path.join(self.root, "spry", "process"))
        done = subprocess.run([sys.executable, os.path.join(plugin, "tool", "spry.py"), "vendor", "--diff", "--root",
                               self.root], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.stdout.strip(), "changed: tool/spry.py (release +1 local patch)")


class PatchReleases(unittest.TestCase):
    """Across two releases as really shipped, read from this repository's history; skipped without it."""

    def shipped(self, version):
        found = subprocess.run(["git", "-C", REPO, "log", "--format=%H", "-G", f'^VERSION = "{version}"', "--",
                                "plugins/spry/tool/spry.py"], capture_output=True, text=True)
        commits = found.stdout.split()
        if found.returncode or not commits:
            self.skipTest(f"no history of {version} here")
        done = subprocess.run(["git", "-C", REPO, "show", f"{commits[-1]}:plugins/spry/tool/spry.py"],
                              capture_output=True, text=True, encoding="utf-8")
        if done.returncode:
            self.skipTest(f"no copy of {version} here")
        return done.stdout

    def test_a_patch_on_one_release_merges_onto_the_next(self):
        old, new = self.shipped("0.118.0"), self.shipped("0.119.0")
        self.assertIn(SCRUB_LINE, old)
        edited = old.replace(SCRUB_LINE, SCRUB_LINE.replace("private word", "private term"), 1)
        body = spry.patch_diff(old, edited)
        merged, conflicts = spry.merge_texts(new, old, edited, ("new", "old", "patch"))
        self.assertEqual(conflicts, 0)
        self.assertIn('VERSION = "0.119.0"', merged)
        self.assertEqual(spry.patch_changes(spry.patch_diff(new, merged)), spry.patch_changes(body))
        self.assertEqual(spry.apply_hunks(merged, spry.patch_diff(new, merged), reverse=True), new)

        upstream = spry.patch_diff(old, new)
        first = upstream[:next(i for i, line in enumerate(upstream[3:], 3) if line.startswith("@@"))]
        held = spry.apply_hunks(old, first)
        merged, conflicts = spry.merge_texts(new, old, held, ("new", "old", "patch"))
        self.assertEqual((conflicts, spry.patch_diff(new, merged)), (0, []), "a change the release made is held")

        partly = held.replace(SCRUB_LINE, SCRUB_LINE.replace("private word", "private term"), 1)
        merged, conflicts = spry.merge_texts(new, old, partly, ("new", "old", "patch"))
        patch = spry.ToolPatch(1, "two", "01-two.patch", {}, spry.patch_diff(old, partly))
        self.assertEqual((conflicts, spry.patch_verdict(patch, spry.patch_diff(new, merged), TOOL, "0.118.0")),
                         (0, "partly upstream: what is left is kept — review it"))

        removed = next(line[1:] for line in first if line.startswith("-") and not line.startswith("---") and line[1:].strip())
        clash = old.replace(removed, removed + "  # ours", 1)
        self.assertGreater(spry.merge_texts(new, old, clash, ("new", "old", "patch"))[1], 0,
                           "a line the release changed, changed another way, conflicts")


if __name__ == "__main__":
    unittest.main()
