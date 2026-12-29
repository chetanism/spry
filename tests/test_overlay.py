"""Tests of `overlay`: a project's changes to spry's process files, kept by section across updates (v2 release 8a)."""
from common import *  # noqa: F401,F403

TOOL = os.path.join(REPO, "plugins", "spry", "tool", "spry.py")
PROCESS = os.path.join(REPO, "plugins", "spry", "process")

DOC = """---
title: Doc
summary: a process file
audience: 7
---
# Doc

Opening line.

## Open

Before the steps.

1. **Read** the plan.
2. **Write** the order,
   wrapped onto a second line.
3. **Ask** the person.

After the steps.

### Detail

Detail text.

### More

More text.

## Close

- **Gate:** run it.
- **Merge:** ask first.
"""


def build(base, mine):
    overlays = spry.overlay_diff(base, mine)
    return overlays, spry.overlay_build(base, overlays)


def words(text):
    return " ".join(text.split())


class Sections(unittest.TestCase):
    def assert_rebuilds(self, mine, expect):
        overlays, (text, notes) = build(DOC, mine)
        self.assertEqual(words(text), words(mine))
        self.assertEqual([(o["op"], o["anchor"]) for o in overlays], expect)
        self.assertTrue(all(state == "ok" for _o, state, _m in notes), notes)
        return overlays

    def test_a_changed_step_is_its_own_overlay(self):
        overlays = self.assert_rebuilds(DOC.replace("**Ask** the person.", "**Ask** the owner on the issue."),
                                        [("replace", "## Open › Ask")])
        self.assertEqual(overlays[0]["body"], ["3. **Ask** the owner on the issue."])

    def test_a_step_added_after_one_left_alone_is_added_after_it(self):
        self.assert_rebuilds(DOC.replace("3. **Ask** the person.\n", "3. **Ask** the person.\n4. **Push** it.\n"),
                             [("after", "## Open › Ask")])

    def test_a_section_added_after_one_left_alone_is_added_after_it(self):
        self.assert_rebuilds(DOC.replace("### More\n", "### Lane\n\nLight or full.\n\n### More\n"),
                             [("after", "### Detail")])

    def test_a_changed_paragraph_replaces_its_section(self):
        self.assert_rebuilds(DOC.replace("Before the steps.", "Before every step."), [("replace", "## Open")])

    def test_the_opening_and_a_removed_section(self):
        mine = DOC.replace("Opening line.", "Opening line, and ours.").replace("### More\n\nMore text.\n\n", "")
        self.assert_rebuilds(mine, [("replace", "top"), ("replace", "### More")])

    def test_a_step_moved_past_a_paragraph_replaces_its_section(self):
        mine = DOC.replace("3. **Ask** the person.\n", "").replace("After the steps.\n", "After the steps.\n\n3. **Ask** the person.\n")
        self.assert_rebuilds(mine, [("replace", "## Open")])

    def test_the_last_step_removed_keeps_the_blank_line_before_the_paragraph(self):
        text = spry.overlay_build(DOC, spry.overlay_diff(DOC, DOC.replace("3. **Ask** the person.\n", "")))[0]
        self.assertIn("wrapped onto a second line.\n\nAfter the steps.", text)

    def test_two_additions_at_one_point_build_the_same_in_either_order(self):
        inner = {"op": "after", "anchor": "### More", "base": "0" * 12, "body": ["### Lane", "", "Ours."]}
        outer = {"op": "after", "anchor": "## Open", "base": "0" * 12, "body": ["## Ours", "", "Only here."]}
        one, two = spry.overlay_build(DOC, [inner, outer])[0], spry.overlay_build(DOC, [outer, inner])[0]
        self.assertEqual(one, two)
        self.assertLess(one.index("### Lane"), one.index("## Ours"))

    def test_lines_rewrapped_are_no_change(self):
        self.assertEqual(spry.overlay_diff(DOC, DOC.replace("the order,\n   wrapped", "the order, wrapped")), [])

    def test_every_plugin_file_rebuilds_from_its_overlays(self):
        for dirpath, _dirs, files in os.walk(PROCESS):
            for name in files:
                if not name.endswith(".md"):
                    continue
                with open(os.path.join(dirpath, name), encoding="utf-8") as handle:
                    base = handle.read()
                lines = base.split("\n")
                items = [i for i, line in enumerate(lines) if re.match(r"^(\d+\.|-) ", line)]
                heads = [i for i, line in enumerate(lines) if line.startswith("## ")]
                mine = list(lines)
                for i in reversed(items[1::4]):
                    mine[i] = mine[i] + " And this project's rule."
                for i in reversed(heads[1::3]):
                    mine[i + 1:i + 1] = ["", "A paragraph of ours."]
                if heads:
                    mine += ["", "## Ours", "", "Only here."]
                mine = "\n".join(mine)
                overlays, (text, notes) = build(base, mine)
                with self.subTest(name):
                    self.assertEqual(words(text), words(mine))
                    self.assertTrue(all(state == "ok" for _o, state, _m in notes), notes)

    def test_states_stale_missing_and_overlapping(self):
        overlays = spry.overlay_diff(DOC, DOC.replace("**Ask** the person.", "**Ask** the owner."))
        changed = DOC.replace("3. **Ask** the person.", "3. **Ask** the person, once.")
        self.assertEqual([s for _o, s, _m in spry.overlay_build(changed, overlays)[1]], ["stale"])
        gone = DOC.replace("3. **Ask** the person.\n", "")
        self.assertEqual([s for _o, s, _m in spry.overlay_build(gone, overlays)[1]], ["missing"])
        whole = {"op": "replace", "anchor": "## Open", "base": "0" * 12, "body": ["## Open", "", "Ours."]}
        notes = spry.overlay_build(DOC, [whole] + overlays)[1]
        self.assertEqual([s for _o, s, _m in notes], ["stale", "overlaps"])

    def test_an_overlay_file_reads_back_as_written(self):
        overlays = spry.overlay_diff(DOC, DOC.replace("Detail text.", "Our detail."))
        notes, read = spry.overlay_read(spry.overlay_write([], overlays, "doc.md"))
        self.assertEqual([(o["op"], o["anchor"], o["base"], o["body"]) for o in read],
                         [(o["op"], o["anchor"], o["base"], o["body"]) for o in overlays])
        self.assertTrue(notes[0].startswith("# This project's changes"))


class Project(unittest.TestCase):
    """A project vendored from a plugin folder of two process files; the plugin's tool and the project's own."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(rmtree, self.tmp)
        self.plugin = os.path.join(self.tmp, "plugin")
        os.makedirs(os.path.join(self.plugin, "tool"))
        os.makedirs(os.path.join(self.plugin, "process", "templates"))
        shutil.copyfile(TOOL, os.path.join(self.plugin, "tool", "spry.py"))
        self.release({"doc.md": DOC, "plain.md": DOC.replace("# Doc", "# Plain"),
                      "templates/ci.yml": "on: push\n"})
        self.root = os.path.join(self.tmp, "project")
        os.makedirs(os.path.join(self.root, "spry"))
        with open(os.path.join(self.root, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            handle.write('{"product": "Test"}\n')
        self.run_tool("plugin", "vendor")
        self.git("init", "-q")
        self.commit()

    def release(self, files):
        for rel, text in files.items():
            with open(os.path.join(self.plugin, "process", rel), "w", encoding="utf-8") as handle:
                handle.write(text)

    def git(self, *args):
        return subprocess.run(["git", "-C", self.root, *args], capture_output=True, text=True,
                              env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                                   "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def run_tool(self, which, *args, code=0):
        tool = os.path.join(self.plugin if which == "plugin" else os.path.join(self.root, "spry"), "tool", "spry.py")
        env = {**os.environ, "HOME": self.tmp, "USERPROFILE": self.tmp}
        done = subprocess.run([sys.executable, tool, "--root", self.root, *args], capture_output=True, text=True,
                              encoding="utf-8", env=env)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout

    def path(self, rel):
        return os.path.join(self.root, "spry", "process", rel)

    def text(self, rel):
        with open(self.path(rel), encoding="utf-8") as handle:
            return handle.read()

    def manifest(self):
        with open(self.path(".vendored.json"), encoding="utf-8") as handle:
            return json.load(handle)["files"]

    def write(self, rel, text):
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with open(self.path(rel), "w", encoding="utf-8") as handle:
            handle.write(text)

    def test_vendor_records_each_file_and_an_edit_in_place_is_found(self):
        self.assertIn("doc.md", self.manifest())
        self.assertEqual(self.run_tool("project", "overlay"), "no overlays\n")
        self.write("doc.md", self.text("doc.md").replace("Detail text.", "Our detail."))
        out = self.run_tool("project", "overlay")
        self.assertIn("doc.md: edited in place, not in an overlay", out)

    def test_an_overlay_is_started_written_and_built(self):
        out = self.run_tool("project", "overlay", "new", "doc", "Ask")
        self.assertIn("local/doc.md: replace ## Open › Ask", out)
        local = self.text("local/doc.md")
        self.assertIn("3. **Ask** the person.", local)
        self.write("local/doc.md", local.replace("3. **Ask** the person.", "3. **Ask** the owner on the issue."))
        self.assertIn("not built from its overlays", self.run_tool("project", "overlay", code=1))
        self.run_tool("project", "overlay", "apply")
        built = self.text("doc.md")
        self.assertIn("3. **Ask** the owner on the issue.", built)
        self.assertIn("<!-- built by spry:", built)
        self.assertEqual(self.text("stock/doc.md"), DOC)
        self.assertIn("· ok", self.run_tool("project", "overlay"))

    def test_an_edit_in_place_is_captured_from_git_history(self):
        self.write("doc.md", self.text("doc.md").replace("More text.", "More of ours."))
        out = self.run_tool("project", "overlay", "capture")
        self.assertIn("doc.md: replace ### More", out)
        self.assertIn("More of ours.", self.text("doc.md"))
        self.assertIn("· ok", self.run_tool("project", "overlay"))

    def test_an_update_takes_untouched_files_and_builds_overlaid_ones(self):
        self.run_tool("project", "overlay", "new", "doc", "Detail")
        self.write("local/doc.md", self.text("local/doc.md").replace("Detail text.", "Our detail."))
        self.run_tool("project", "overlay", "apply")
        self.commit()
        self.release({"doc.md": DOC.replace("More text.", "More, newer."),
                      "plain.md": DOC.replace("# Doc", "# Plain, newer")})
        out = self.run_tool("plugin", "vendor", "--update")
        self.assertIn("taken: plain.md", out)
        self.assertIn("built: doc.md", out)
        self.assertIn("# Plain, newer", self.text("plain.md"))
        self.assertIn("More, newer.", self.text("doc.md"))
        self.assertIn("Our detail.", self.text("doc.md"))

    def test_a_section_changed_under_an_overlay_is_stale_until_rebased(self):
        self.run_tool("project", "overlay", "new", "doc", "Detail")
        self.write("local/doc.md", self.text("local/doc.md").replace("Detail text.", "Our detail."))
        self.run_tool("project", "overlay", "apply")
        self.commit()
        self.release({"doc.md": DOC.replace("Detail text.", "Detail text, newer.")})
        out = self.run_tool("plugin", "vendor", "--update", code=1)
        self.assertIn("! stale: ### Detail", out)
        self.assertIn("    +Detail text, newer.", out)
        self.assertIn("Our detail.", self.text("doc.md"))
        self.assertIn("overlay rebase doc.md", self.run_tool("project", "overlay"))
        self.run_tool("project", "overlay", "rebase", "doc", "Detail")
        self.assertIn("· ok", self.run_tool("project", "overlay"))

    def test_a_section_whose_commands_were_only_renamed_carries_its_overlay_over(self):
        """CH-263: the plugin's text moved to the names `--help` lists. An overlay on such a section needs no
        rereading; one whose section changed in any other word still does."""
        old = DOC.replace("Detail text.", "Run `spry.py step SL-1`, then stop.").replace(
            "1. **Read** the plan.", "1. `spry.py brief SL-1` first.").replace("More text.", "Run `spry.py index` here.")
        self.release({"doc.md": old})
        self.run_tool("plugin", "vendor", "--update")
        self.commit()
        self.write("doc.md", self.text("doc.md").replace("then stop.", "then ask us; `spry.py step SL-1 --commit`.").replace(
            "`spry.py brief SL-1` first.", "`spry.py brief SL-1` first, aloud.").replace("Run `spry.py index` here.", "Ours."))
        self.run_tool("project", "overlay", "capture")
        self.commit()
        self.release({"doc.md": old.replace("`spry.py step", "`spry.py slice step").replace("`spry.py brief", "`spry.py slice brief")
                      .replace("Run `spry.py index` here.", "Run `spry.py plan index` here, daily.")})
        dry = self.run_tool("plugin", "vendor", "--update", code=1)
        self.assertIn("carried over: 2 overlays — only command names changed under them", dry)
        self.assertEqual(dry.count("! "), 1, dry)
        self.assertIn("! stale: ### More", dry)
        text = self.text("doc.md")
        self.assertIn("Run `spry.py slice step SL-1`, then ask us; `spry.py slice step SL-1 --commit`.", text)
        self.assertIn("1. `spry.py slice brief SL-1` first, aloud.", text)
        self.assertIn("Ours.", text)
        self.assertNotIn("carried", self.run_tool("plugin", "vendor", "--update"), "a second update has nothing to move")

    def test_an_overlay_is_never_carried_to_another_section(self):
        """An item gone from its section is a person's, even where the same words stand under another heading;
        and so is one whose code was indented anew."""
        old = DOC.replace("1. **Read** the plan.", "1. Run the gate.").replace("- **Merge:** ask first.", "- **Merge:** ask first.\n- Run the gate.") \
            .replace("Detail text.", "```yaml\na:\n  b: 1\n```")
        self.release({"doc.md": old})
        self.run_tool("plugin", "vendor", "--update")
        self.commit()
        self.write("doc.md", self.text("doc.md").replace("1. Run the gate.", "1. Run the gate. OURS").replace("  b: 1", "  b: 2"))
        self.run_tool("project", "overlay", "capture")
        self.commit()
        self.release({"doc.md": old.replace("1. Run the gate.\n", "").replace("  b: 1", "b: 1")})
        said = self.run_tool("plugin", "vendor", "--update", code=1)
        self.assertNotIn("carried", said)
        self.assertIn("! missing: ## Open › Run the gate.", said)
        self.assertIn("! stale: ### Detail", said)
        self.assertNotIn("OURS", self.text("doc.md").split("## Close")[1])

    def test_a_name_on_the_next_line_is_a_command_only_inside_a_code_mark(self):
        same = ["- run: python3 -m py_compile spry/tool/spry.py\n  find . -name x\n", "```bash\npython3 spry/tool/spry.py\ndone\n```\n",
                "It all lives in `a` spry/tool/spry.py\n\nview it.\n", "Since `spry release 0.153.0`.\n"]
        for text in same:
            self.assertEqual(spry.rename_text(text), (text, 0))
        self.assertEqual(spry.rename_text("Run `python3 spry/tool/spry.py\n  step SL-1`, `spry.py --root=. index`."),
                         ("Run `python3 spry/tool/spry.py\n  slice step SL-1`, `spry.py --root=. plan index`.", 2))

    def test_kit_rename_moves_documents_and_workflows_and_only_names_code(self):
        self.write("doc.md", self.text("doc.md").replace("Detail text.", "Ask, then `spry.py claim SL-1`."))
        self.run_tool("project", "overlay", "capture")
        def put(rel, text):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)) or self.root, exist_ok=True)
            with open(os.path.join(self.root, rel), "w", encoding="utf-8", newline="") as handle:
                handle.write(text)
        def got(rel):
            with open(os.path.join(self.root, rel), encoding="utf-8", newline="") as handle:
                return handle.read()
        agents = ("Run `spry view`, `python3 spry/tool/spry.py --root . tidy-signals`\r\nand `spry.py next SL-1`; "
                  "spry index is prose, `spry.py steps` no command.\r\n")
        put("AGENTS.md", agents)
        put(".github/workflows/spry.yml", "- run: python3 spry/tool/spry.py index\n")
        put("src/run.test.ts", "expect('python3 spry/tool/spry.py changed --base x')\n")
        put("spry/plan/M-1-m/README.md", "Ran `spry.py step SL-1`.\n")
        self.commit()
        said = self.run_tool("project", "kit", "rename", "--dry-run")
        self.assertIn("would change: AGENTS.md — 2", said)
        self.assertEqual(got("AGENTS.md"), agents)
        said = self.run_tool("project", "kit", "rename")
        self.assertIn("left, since the old names work and code may say one in parts: src/run.test.ts (1)", said)
        self.assertEqual(got("AGENTS.md"), "Run `spry plan backlog --write`, `python3 spry/tool/spry.py --root . tidy signals`\r\nand "
                         "`spry.py next SL-1`; spry index is prose, `spry.py steps` no command.\r\n")
        self.assertEqual(got(".github/workflows/spry.yml"), "- run: python3 spry/tool/spry.py plan index\n")
        self.assertIn("spry.py changed", got("src/run.test.ts"))
        self.assertIn("spry.py step", got("spry/plan/M-1-m/README.md"), "the plan is history")
        self.assertIn("Ask, then `spry.py slice claim SL-1`.", self.text("doc.md"), "the built file follows its overlay")
        self.assertIn("· ok", self.run_tool("project", "overlay"))
        with open(os.path.join(self.root, "odd.md"), "wb") as handle:
            handle.write(b"\xff `spry index`\n")
        self.commit()
        self.assertIn("not read, not UTF-8 text: odd.md", self.run_tool("project", "kit", "rename"))
        self.assertIn("no old command name is left", self.run_tool("project", "kit", "rename"))

    def test_an_update_keeps_a_file_edited_in_place(self):
        self.write("plain.md", self.text("plain.md").replace("More text.", "Ours."))
        self.release({"plain.md": DOC.replace("# Doc", "# Plain, newer")})
        out = self.run_tool("plugin", "vendor", "--update", code=1)
        self.assertIn("kept: plain.md — edited in place", out)
        self.assertIn("Ours.", self.text("plain.md"))

    def test_vendor_force_refuses_a_project_with_overlays(self):
        self.run_tool("project", "overlay", "new", "doc", "Detail")
        done = subprocess.run([sys.executable, os.path.join(self.plugin, "tool", "spry.py"), "vendor", "--force",
                               "--root", self.root], capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("vendor --update", done.stderr)

    def test_a_project_from_before_overlays_moves_its_edits_into_them(self):
        os.remove(self.path(".vendored.json"))
        self.write("doc.md", DOC.replace("3. **Ask** the person.\n", "3. **Ask** the person.\n4. **Push** it.\n")
                   .replace("Detail text.", "Our detail."))
        self.write("templates/ci.yml", "on: [push, pull_request]\n")
        self.write("ours.md", "# Only ours\n")
        dry = self.run_tool("plugin", "overlay", "capture", "--dry-run")
        self.assertIn("doc.md: after ## Open › Ask · 1 lines", dry)
        self.assertIn("    4. **Push** it.", dry)
        self.assertFalse(os.path.exists(self.path("local/doc.md")))
        out = self.run_tool("plugin", "overlay", "capture")
        self.assertIn("doc.md: replace ### Detail · 3 lines", out)
        self.assertIn("templates/ci.yml: has no sections — kept as the project's own copy", out)
        self.assertEqual(self.text("stock/doc.md"), DOC)
        self.assertIn("4. **Push** it.", self.text("doc.md"))
        files = self.manifest()
        self.assertTrue(files["templates/ci.yml"].startswith("own:"))
        self.assertNotIn("ours.md", files)
        self.assertNotIn("edited in place", self.run_tool("project", "overlay"))
        self.release({"templates/ci.yml": "on: [push]\n"})
        self.assertIn("kept: templates/ci.yml — the project's own copy", self.run_tool("plugin", "vendor", "--update"))

    def test_a_skipped_change_keeps_the_projects_section(self):
        self.release({"doc.md": DOC.replace("Detail text.", "Detail text, newer.")})
        out = self.run_tool("plugin", "overlay", "capture", "doc", "--section", "Detail")
        self.assertIn("doc.md: replace ### Detail", out)
        self.run_tool("plugin", "vendor", "--update")
        self.assertIn("Detail text.", self.text("doc.md"))
        self.assertNotIn("newer", self.text("doc.md"))
        self.assertIn("· ok", self.run_tool("project", "overlay"))

    def overlay_on(self, section, old, new):
        self.run_tool("project", "overlay", "new", "doc", section)
        self.write("local/doc.md", self.text("local/doc.md").replace(old, new))
        self.run_tool("project", "overlay", "apply")
        self.commit()

    def test_a_capture_that_fails_leaves_the_file_edited_and_says_so(self):
        os.remove(self.path(".vendored.json"))
        self.write("doc.md", self.text("doc.md").replace("More text.", "Ours."))
        with unittest.mock.patch.object(spry, "overlay_plugin_process", lambda root: os.path.join(self.plugin, "process")), \
                unittest.mock.patch.object(spry, "overlay_diff", lambda base, mine: []):
            code, lines = spry.overlay_capture(self.root, [])
            self.assertEqual(code, 1)
            self.assertIn("doc.md: its edits could not be put as overlays", "\n".join(lines))
            self.assertNotIn("doc.md", self.manifest())
            self.assertIn("kept: doc.md", "\n".join(spry.overlay_take(self.root)[1]))
        self.assertIn("Ours.", self.text("doc.md"))

    def test_the_plugins_tool_captures_against_the_copy_spry_wrote_not_the_new_one(self):
        self.write("doc.md", self.text("doc.md").replace("More text.", "More of ours."))
        self.release({"doc.md": DOC.replace("Detail text.", "Detail text, newer.")})
        out = self.run_tool("plugin", "overlay", "capture", "doc")
        self.assertIn("doc.md: replace ### More", out)
        self.assertNotIn("### Detail", out)
        self.run_tool("plugin", "vendor", "--update")
        self.assertIn("Detail text, newer.", self.text("doc.md"))
        self.assertIn("More of ours.", self.text("doc.md"))

    def test_a_capture_reads_git_history_from_a_project_in_a_subfolder(self):
        repo = os.path.join(self.tmp, "repo")
        os.makedirs(repo)
        shutil.move(self.root, os.path.join(repo, "app"))
        rmtree(os.path.join(repo, "app", ".git"))   # git's objects are read-only on Windows
        self.root = os.path.join(repo, "app")
        subprocess.run(["git", "-C", repo, "init", "-q"], check=True)
        self.commit()
        self.write("doc.md", self.text("doc.md").replace("More text.", "More of ours."))
        self.assertIn("doc.md: replace ### More", self.run_tool("project", "overlay", "capture"))

    @unittest.skipIf(os.name == "nt", "a symlink needs a privilege on Windows")
    def test_the_projects_tool_through_a_symlink_is_not_taken_for_the_plugins(self):
        link = os.path.join(self.tmp, "link")
        os.symlink(self.root, link)
        self.write("doc.md", self.text("doc.md").replace("More text.", "More of ours."))
        self.root = link
        out = self.run_tool("project", "overlay", "capture")
        self.assertIn("doc.md: replace ### More", out)

    def test_a_skipped_change_around_an_overlay_keeps_the_whole_section(self):
        self.overlay_on("Ask", "3. **Ask** the person.", "3. **Ask** the owner.")
        self.release({"doc.md": DOC.replace("Before the steps.", "Before every step.")})
        out = self.run_tool("plugin", "overlay", "capture", "doc", "--section", "Open")
        self.assertIn("doc.md: replace ## Open", out)
        self.assertNotIn("## Open › Ask", self.text("local/doc.md"))
        self.run_tool("plugin", "vendor", "--update")
        self.assertIn("Before the steps.", self.text("doc.md"))
        self.assertIn("**Ask** the owner.", self.text("doc.md"))

    def test_a_skipped_change_inside_an_overlaid_section_names_the_section(self):
        self.overlay_on("Open", "Before the steps.", "Before our steps.")
        self.release({"doc.md": DOC.replace("3. **Ask** the person.", "3. **Ask** the person, once.")})
        out = self.run_tool("plugin", "overlay", "capture", "doc", "--section", "Ask", code=1)
        self.assertIn("sits in `## Open`", out)

    def test_overlays_dropped_by_hand_take_their_stock_copy_with_them(self):
        self.overlay_on("Detail", "Detail text.", "Our detail.")
        os.remove(self.path("local/doc.md"))
        self.release({"doc.md": DOC.replace("More text.", "More, newer.")})
        out = self.run_tool("plugin", "vendor", "--update")
        self.assertIn("dropped: stock/doc.md", out)
        self.run_tool("project", "overlay", "apply")
        self.assertIn("More, newer.", self.text("doc.md"))
        self.assertNotIn("Our detail.", self.text("doc.md"))

    def test_a_template_with_no_sections_edited_in_place_is_kept_as_the_projects_own(self):
        self.write("templates/ci.yml", "on: [push, pull_request]\n")
        self.assertIn("keeps it as the project's own copy", self.run_tool("project", "overlay"))
        self.assertIn("kept as the project's own copy", self.run_tool("project", "overlay", "capture", "templates/ci.yml"))
        self.assertNotIn("ci.yml", self.run_tool("project", "overlay"))
        self.release({"templates/ci.yml": "on: [push]\n"})
        self.assertIn("the plugin's changed since", self.run_tool("plugin", "vendor", "--update"))
        self.assertNotIn("ci.yml", self.run_tool("plugin", "vendor", "--update"))

    def test_capturing_a_file_not_edited_changes_nothing(self):
        self.overlay_on("Open", "Before the steps.", "Before our steps.")
        local = self.text("local/doc.md")
        self.assertIn("not edited since spry wrote it", self.run_tool("project", "overlay", "capture", "doc"))
        self.assertEqual(self.text("local/doc.md"), local)

    def test_vendor_diff_compares_an_overlaid_file_by_its_stock_copy(self):
        self.run_tool("project", "overlay", "new", "doc", "Detail")
        self.write("local/doc.md", self.text("local/doc.md").replace("Detail text.", "Our detail."))
        self.run_tool("project", "overlay", "apply")
        self.assertEqual(self.run_tool("plugin", "vendor", "--diff"), "same as the plugin\n")
        with open(os.path.join(self.plugin, "process", "doc.md"), "w", encoding="utf-8", newline="\r\n") as handle:
            handle.write(DOC)   # a checkout with CRLF line ends is the same copy
        self.assertEqual(self.run_tool("plugin", "vendor", "--diff"), "same as the plugin\n")
        self.assertEqual(self.run_tool("plugin", "vendor", "--update"), "same as the plugin\n")


if __name__ == "__main__":
    unittest.main()
