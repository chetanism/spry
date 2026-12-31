"""Tests of check, index and the generated pages; `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403


class GhText(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "a stub `gh` on PATH needs a .exe on Windows")
    def test_gh_reads_and_writes_utf8_whatever_the_locale(self):
        """#90: in a Windows code page, a `→` sent on stdin stopped the writer and `gh` waited forever."""
        import locale
        folder = tempfile.mkdtemp()
        self.addCleanup(rmtree, folder)
        stub = os.path.join(folder, "gh")
        with open(stub, "w", encoding="utf-8") as handle:
            handle.write(f"#!{sys.executable}\nimport sys\nsys.stdout.buffer.write(sys.stdin.buffer.read())\n")
        os.chmod(stub, 0o755)
        project = unittest.mock.Mock(root=folder)
        body = "fixed → green ✓"
        with unittest.mock.patch.dict(os.environ, {"PATH": folder + os.pathsep + os.environ["PATH"]}), \
                unittest.mock.patch.object(locale, "getpreferredencoding", lambda *_: "cp1252"), \
                unittest.mock.patch.object(locale, "getencoding", lambda: "cp1252", create=True):
            done = spry.gh_run(project, "pr", "edit", "1", "--body-file", "-", input=body)
        self.assertEqual((done.returncode, done.stdout), (0, body), done.stderr)


class FrontMatter(unittest.TestCase):
    def test_values_and_lists(self):
        fm, start, errors = spry.parse_front_matter("---\nid: S-1\ncovers: [AC-1, AC-2]\nempty: []\n---\nbody")
        self.assertEqual(fm, {"id": "S-1", "covers": ["AC-1", "AC-2"], "empty": []})
        self.assertEqual((start, errors), (5, []))

    def test_rejects_other_yaml(self):
        _, _, errors = spry.parse_front_matter("---\nid: S-1\n  nested: x\n---\n")
        self.assertTrue(errors)

    def test_unclosed(self):
        fm, _, errors = spry.parse_front_matter("---\nid: S-1\n")
        self.assertIsNone(fm)
        self.assertTrue(errors)

    def test_a_title_in_brackets_is_text_not_a_list(self):
        fm, _, errors = spry.parse_front_matter("---\ntitle: [FR-IAM-07] Sign in\nrelated: [S-1]\n---\n")
        self.assertEqual((fm["title"], fm["related"], errors), ("[FR-IAM-07] Sign in", ["S-1"], []))

    def test_byte_order_mark(self):
        fm, _, errors = spry.parse_front_matter("\ufeff---\nid: S-1\n---\n")
        self.assertEqual((fm, errors), ({"id": "S-1"}, []))


class Glob(unittest.TestCase):
    def test_double_star(self):
        r = spry.glob_regex("spry/plan/**/SL-*.md")
        self.assertTrue(r.match("spry/plan/M-1/S-1/SL-3-x.md"))
        self.assertFalse(r.match("spry/plan/M-1/S-1/README.md"))
        self.assertTrue(spry.glob_regex("**/*.test.ts").match("a.test.ts"))


class Check(Base):
    def test_clean_tree(self):
        self.assertEqual(self.tree().problems(), [])

    def test_duplicate_id(self):
        t = self.tree(**{f"{F}/S-1-other/README.md".replace("/", "__"): story("S-1")})
        self.assertProblem(t.problems(), "S-1 is also")

    def test_misplaced_item(self):
        t = self.tree(**{f"{M}/S-2-x/README.md".replace("/", "__"): story("S-2")})
        self.assertProblem(t.problems(), "a story cannot sit under milestone M-1")

    def test_id_must_match_folder(self):
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): item("F-9")})
        self.assertProblem(t.problems(), "does not match the name `F-1`")

    def test_unknown_file_in_plan(self):
        t = self.tree(**{f"{F}/notes.md".replace("/", "__"): "x"})
        self.assertProblem(t.problems(), "not part of the plan")

    def test_banned_synonym(self):
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): item("F-1", body="- A patron borrows.\n")})
        self.assertProblem(t.problems(), "`patron` — the glossary says `Member`")

    def test_banned_synonym_allowed_in_code_and_conflict_check(self):
        body = "- Uses `patron` in code.\n\n```\npatron\n```\n"
        text = item("F-1", body=body, check=False).replace(
            "## Children", "## Conflict check\n\n- Checked 2026-10-01 against: x\n- Term: said patron → Member\n\n## Children")
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): text})
        self.assertEqual(t.problems(), [])

    def test_broken_link(self):
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): item("F-1", body="- See [x](../nope.md)\n")})
        self.assertProblem(t.problems(), "does not resolve")

    def test_line_numbers_count_generated_blocks(self):
        body = "<!-- spry:x -->\n- a\n- b\n<!-- /spry:x -->\n- See [x](nope.md)\n"
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): item("F-1", body=body)})
        line = item("F-1", body=body).split("\n").index("- See [x](nope.md)") + 1
        self.assertProblem(t.problems(), f"README.md:{line}:")

    def test_a_link_from_the_repository_root(self):
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): item("F-1", body="- See [x](/src/a.test.ts)\n")})
        self.assertEqual(t.problems(), [])

    def test_template_test_glob_is_reported_not_used(self):
        config = dict(CONFIG, tests={"match": ["<glob of test files, e.g. **/*.test.ts>"]})
        t = self.tree(**{"spry__spry.config.json": json.dumps(config)})
        self.assertProblem(t.problems(), "tests.match is still the template's placeholder")
        self.assertIn("S-1/AC-1", t.project().tests, "the defaults still find the test")

    def test_a_skipped_test_proves_nothing(self):
        t = self.tree(**{"src__a.test.ts": 'test.skip("S-1/AC-1 does the thing", () => {})\n'})
        self.assertNotIn("S-1/AC-1", t.project().tests)

    def test_a_citation_in_a_comment_or_code_proves_nothing(self):
        for text in ['// S-1/AC-1 does the thing\ntest("x", () => {})\n',
                     'test("x", () => { expect(f()).toBe(1) }) // "S-1/AC-1"\n',
                     ' * S-1/AC-1 in a doc comment\n']:
            t = self.tree(**{"src__a.test.ts": text})
            p = t.project()
            self.assertNotIn("S-1/AC-1", p.tests, text)
            warnings = [str(x) for x in spry.check(p) if x.level == "warning"]
            self.assertTrue(any("cited outside a test's name" in w for w in warnings), warnings)

    def test_a_citation_in_a_title_or_docstring_proves(self):
        config = dict(CONFIG, tests={"match": ["**/*.test.ts", "**/test_*.py"]})
        t = self.tree(**{"spry__spry.config.json": json.dumps(config), "src__a.test.ts": None,
                         "tests__test_a.py": 'def test_lends():\n    """\n    S-1/AC-1 lends a book\n    """\n',
                         "tests__test_b.py": "@pytest.mark.parametrize('x', [1], ids=['S-1/AC-1 one'])\ndef test_x(x): pass\n"})
        tests = t.project().tests["S-1/AC-1"]
        self.assertEqual(sorted((p, n) for p, n, _ in tests), [("tests/test_a.py", 3), ("tests/test_b.py", 1)])

    def test_string_spans(self):
        self.assertEqual(spry.string_spans('test("a # b", () => {}) // "c"', None), ([(6, 11)], None))
        self.assertEqual(spry.string_spans('    """opens', None), ([(7, 12)], '"""'))
        self.assertEqual(spry.string_spans('still in""" + "x"', '"""'), ([(0, 8), (15, 16)], None))

    def test_skills_copied_for_another_agent_are_not_checked(self):
        t = self.tree()
        spry.install(t.root, "generic")
        self.assertEqual(t.problems(), [])

    def test_guide_left_in_ready_but_not_draft(self):
        guided = item("F-1", body="<!-- guide: fill me -->\n- <thing>\n")
        self.assertProblem(self.tree(**{f"{F}/README.md".replace("/", "__"): guided}).problems(), "template guide left")
        draft = item("F-1", state="draft", body="<!-- guide: fill me -->\n- <thing>\n")
        self.assertEqual(self.tree(**{f"{F}/README.md".replace("/", "__"): draft}).problems(), [])

    def test_placeholder(self):
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): item("F-1", body="- Lent to <member>\n")})
        self.assertProblem(t.problems(), "placeholder `<member>`")

    def test_a_test_name_in_a_generated_block_is_not_a_placeholder(self):
        body = "<!-- spry:proof -->\n- `S-1/AC-1` — keyed by <token>\n<!-- /spry:proof -->\n"
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): item("F-1", body=body)})
        self.assertFalse([p for p in t.problems() if "placeholder" in str(p)])

    def test_ready_needs_conflict_check(self):
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): item("F-1", check=False)})
        self.assertProblem(t.problems(), "without a `Conflict check` section")

    def test_a_check_that_found_nothing_is_one_line(self):
        def problems(body):
            text = re.sub(r"(## Conflict check\n\n)- Checked [^\n]*\n- No conflicts found\.\n", lambda m: m.group(1) + body, item("F-1"))
            return [p for p in self.tree(**{f"{F}/README.md".replace("/", "__"): text}).problems() if "onflict" in p]
        self.assertEqual(problems("None.\n"), [])
        self.assertProblem(problems("None, I think.\n"), "no `- Checked <date> against: …` line")
        self.assertProblem(problems("None.\n- Contradiction: D-1 → open\n"), "no `- Checked")

    def test_open_finding(self):
        text = item("F-1").replace("- No conflicts found.", "- Contradiction: D-1 → open")
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): text})
        self.assertProblem(t.problems(), "conflict finding still open")

    def test_slice_conflict_check_under_work_order(self):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): slice_("SL-1", check=False)})
        self.assertProblem(t.problems(), "without a `Conflict check`")

    def test_planned_slice_needs_no_check(self):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): slice_("SL-1", state="planned", check=False)})
        self.assertEqual(t.problems(), [])

    def test_slice_covers_unknown_ac(self):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): slice_("SL-1", covers="[AC-1, AC-7]")})
        self.assertProblem(t.problems(), "covers AC-7")

    def test_test_cites_unknown_ac(self):
        t = self.tree(**{"src/a.test.ts": 'test("S-1/AC-9 x", () => {})\n'})
        self.assertProblem(t.problems(), "S-1 has no AC-9")

    def test_unknown_reference(self):
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): item("F-1", extra="blocked_by: [T-9]\n")})
        self.assertProblem(t.problems(), "names T-9")

    def test_budget(self):
        long = GLOSSARY + "\n".join(f"- line {i}" for i in range(40))
        t = self.tree(**{"spry/knowledge/glossary.md".replace("/", "__"): long})
        self.assertProblem(t.problems(), "budget 40")
        self.assertProblem(t.problems(), "compact it: `proc --for compact`")

    def test_a_file_near_its_budget_is_a_warning(self):
        """CH-108: at `budget_warn` (0.9) of its budget a file is named, so it is compacted before a
        slice needs the room; over budget is still an error; 0 turns the warning off."""
        def found(lines, **config):
            text = GLOSSARY + "\n".join(f"- line {i}" for i in range(lines))
            t = self.tree(**{"spry/knowledge/glossary.md".replace("/", "__"): text,
                             "spry__spry.config.json": json.dumps(dict(CONFIG, **config))})
            return [(p.level, str(p)) for p in spry.check(t.project()) if "budget" in str(p)]
        size = len(GLOSSARY.split("\n")) - 1
        self.assertEqual(found(34 - size), [], "under 90% of 40 lines")
        near = found(36 - size)
        self.assertEqual([level for level, _ in near], ["warning"])
        self.assertIn("near budget: 36 lines of 40 (spry/knowledge/**) — compact it before a slice adds to it (`proc --for compact`)", near[0][1])
        self.assertEqual([level for level, _ in found(41 - size)], ["error"], "over budget is an error, not both")
        self.assertEqual(found(36 - size, budget_warn=0), [])
        with self.assertRaises(SystemExit):
            found(36 - size, budget_warn=2)

    def slice_with_falsify(self, prose, rows, after=0):
        table = "| Control | Mutation | Expect | Result |\n|---|---|---|---|\n" + "".join(
            f"| `src/a.ts:{i}` | delete the line | S-1/AC-1 | caught |\n" for i in range(rows))
        text = (slice_("SL-1") + "\n".join(f"- line {i}" for i in range(prose)) + "\n\n### Falsify\n\n" + table
                + "\n### Demo\n\n" + "".join(f"- after {i}\n" for i in range(after)))
        config = dict(CONFIG, budgets={"spry/plan/**/SL-*.md": 60})
        return self.tree(**{"spry__spry.config.json": json.dumps(config), f"{S}/SL-1-a.md".replace("/", "__"): text})

    def test_budget_leaves_a_slices_falsify_table_out(self):
        self.assertEqual([p for p in self.slice_with_falsify(prose=10, rows=200).problems() if "budget" in p], [])

    def test_budget_counts_a_slices_prose_and_says_what_it_left_out(self):
        problems = self.slice_with_falsify(prose=70, rows=200).problems()
        self.assertProblem(problems, "(202 of the Falsify table not counted), budget 60")
        # lines after the table are counted again: only the table is left out, not the rest of the file
        self.assertProblem(self.slice_with_falsify(prose=10, rows=200, after=70).problems(), "budget 60")

    def test_budget_counts_prose_under_falsify(self):
        text = slice_("SL-1") + "\n### Falsify\n\n" + "".join(f"prose {i}\n" for i in range(70))
        config = dict(CONFIG, budgets={"spry/plan/**/SL-*.md": 60})
        t = self.tree(**{"spry__spry.config.json": json.dumps(config), f"{S}/SL-1-a.md".replace("/", "__"): text})
        self.assertProblem(t.problems(), "budget 60")

    def test_budget_counts_a_table_named_falsify_outside_a_slice(self):
        long = GLOSSARY + "\n### Falsify\n\n" + "".join(f"| row {i} |\n" for i in range(40))
        t = self.tree(**{"spry/knowledge/glossary.md".replace("/", "__"): long})
        self.assertProblem(t.problems(), "budget 40")

    def index_with_entries(self, entries, hand=0):
        text = ("---\ntitle: Decisions\nsummary: Every decision.\naudience: 7\n---\n# Decisions\n\n"
                + "".join(f"- note {i}\n" for i in range(hand))
                + "<!-- spry:index -->\n" + "".join(f"- [D-{i}](D-{i}.md) — decision {i}\n" for i in range(entries))
                + "<!-- /spry:index -->\n")
        config = dict(CONFIG, budgets={"spry/knowledge/decisions/INDEX.md": 30})
        return self.tree(**{"spry__spry.config.json": json.dumps(config),
                            "spry/knowledge/decisions/INDEX.md".replace("/", "__"): text})

    def test_budget_leaves_an_indexs_generated_lines_out(self):
        self.assertEqual([p for p in self.index_with_entries(entries=300, hand=3).problems() if "budget" in p], [])

    def test_budget_counts_an_indexs_hand_written_lines_and_says_what_it_left_out(self):
        problems = self.index_with_entries(entries=300, hand=40).problems()
        self.assertProblem(problems, "lines counted (300 of generated blocks not counted), budget 30")

    def test_budget_leaves_a_readmes_children_table_out(self):
        text = ("---\ntitle: Decisions\nsummary: Every decision.\naudience: 7\n---\n# Decisions\n\n"
                + "<!-- spry:children -->\n" + "".join(f"| T-{i} | done |\n" for i in range(300))
                + "<!-- /spry:children -->\n")
        config = dict(CONFIG, budgets={"spry/knowledge/decisions/INDEX.md": 30})
        t = self.tree(**{"spry__spry.config.json": json.dumps(config),
                         "spry/knowledge/decisions/INDEX.md".replace("/", "__"): text})
        self.assertEqual([p for p in t.problems() if "budget" in p], [])

    def test_citations_are_in_path_and_line_order_whatever_the_walk(self):
        t = self.tree(**{"src__a.test.ts": 'test("x", () => {})\ntest("S-1/AC-1 two", () => {})\ntest("S-1/AC-1 three", () => {})\n',
                         "src__b.test.ts": 'test("S-1/AC-1 b", () => {})\n', "lib__z.test.ts": 'test("S-1/AC-1 z", () => {})\n'})
        walk = spry.walk_dir

        def backwards(top):
            for dirpath, dirnames, filenames in walk(top):
                dirnames.sort(reverse=True)
                yield dirpath, dirnames, sorted(filenames, reverse=True)
        spry.walk_dir = backwards
        self.addCleanup(setattr, spry, "walk_dir", walk)
        self.assertEqual([(p, n) for p, n, _ in t.project().tests["S-1/AC-1"]],
                         [("lib/z.test.ts", 1), ("src/a.test.ts", 2), ("src/a.test.ts", 3), ("src/b.test.ts", 1)])

    def test_speaks_utf8_on_a_console_that_cannot(self):
        t = self.tree()
        raw = io.BytesIO()
        narrow = io.TextIOWrapper(raw, encoding="cp1252")
        out, err = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = narrow
        try:
            spry.main(["--root", t.root, "status"])
            print("✓")
            narrow.flush()
        finally:
            sys.stdout, sys.stderr = out, err
        self.assertIn("✓".encode("utf-8"), raw.getvalue())

    def test_bug_breaks_must_exist(self):
        bug = item("B-1", extra="breaks: [S-1/AC-4]\n", check=False)
        t = self.tree(**{f"{F}/bugs/B-1-x/README.md".replace("/", "__"): bug})
        self.assertProblem(t.problems(), "`breaks` names S-1/AC-4")

    def test_a_bug_names_the_slice_that_introduced_it_or_nothing(self):
        def problems(extra):
            bug = item("B-1", extra=extra, check=False)
            return self.tree(**{f"{F}/bugs/B-1-x/README.md".replace("/", "__"): bug}).problems()
        self.assertProblem(problems("introduced_by: SL-9\n"), "`introduced_by` names SL-9, which is not a slice")
        self.assertProblem(problems("introduced_by: S-1\n"), "`introduced_by` names S-1, which is not a slice")
        for fine in ("introduced_by: SL-1\n", "introduced_by: [SL-1]\n", "introduced_by:\n", ""):
            self.assertFalse([p for p in problems(fine) if "introduced_by" in p], fine)


class ConfigSchema(Base):
    """Every key of spry.config.json is in one table (`CONFIG`): check refuses one spry never had."""

    def problems(self, config):
        t = self.tree_files({**base(), "spry/spry.config.json": json.dumps({**CONFIG, **config})})
        return [(p.level, p.message) for p in spry.check(t.project()) if "spry.config.json" in p.path]

    def test_ci_mode_takes_light_off_or_full(self):
        """CH-182: any other word warns, and reads as full."""
        def warned(ci):
            t = self.tree(**{"spry__spry.config.json": json.dumps({**CONFIG, "ci": ci})})
            return [str(p) for p in spry.check(t.project()) if p.level == "warning"], spry.ci_mode(t.project())
        self.assertEqual(warned({"mode": "light"}), ([], "light"))
        said, mode = warned({"mode": "lite"})
        self.assertProblem(said, "`ci.mode` is \"lite\" — it takes light, off, full; read as full")
        self.assertEqual(mode, "full")

    def test_a_key_spry_never_had_is_an_error_naming_its_neighbours(self):
        found = self.problems({"falsify": {"timout": 60}, "colour": "red"})
        self.assertIn(("error", "`colour` is not a spry setting"), found)
        self.assertTrue(any(level == "error" and m.startswith("`falsify.timout` is not a spry setting — under "
                                                              "`falsify`:") and "`timeout`" in m for level, m in found))

    def test_config_explain_says_each_key_its_default_and_what_it_means(self):
        """CH-187: `spry config --explain` — and it refuses only a key spry never had."""
        config = {"ci": {"mode": "light"}, "rigor": 1, "hooks": ["merge"], "slices": {"pick": "ask"}, "colour": "red"}
        lines = spry.config_explain(config)
        self.assertIn('ci.mode = "light" (default "full") — light: check alone, the tests in the local gate · off: no '
                      "workflow · full: the tests in CI too", lines)
        self.assertIn("rigor = 1 (the default) — the level every slice works at: 0 or 1", lines)
        self.assertIn('hooks = ["merge"] — the Claude Code hooks that are on, by name (`spry config --explain hooks` lists them)', lines)
        self.assertIn("  on  merge — merge-check before gh pr merge", lines)
        self.assertIn("  off session — where things stand, at session start", lines)
        self.assertIn('slices.pick = "ask" — retired: check warns until it is removed', lines)
        self.assertIn('colour = "red" — not a spry setting: check refuses it', lines)
        self.assertNotIn("Left at the default:", lines)
        self.assertIn("Left at the default:", spry.config_explain(config, every=True))
        one = spry.config_explain(config, "falsify.timeout")
        self.assertEqual(one, ["", "Not set — the default:", "falsify.timeout = 600 — seconds before a test run is stopped"])
        self.assertEqual(spry.config_explain(config, "timout"), ["`timout` is not a spry setting — did you mean `falsify.timeout`?"])

    def test_hooks_is_one_list_and_the_old_object_is_an_error_naming_it(self):
        """CH-184: the nine booleans are one list of the hooks that are on; the object before them runs none."""
        self.assertEqual(self.problems({"hooks": ["session", "merge"]}), [])
        self.assertEqual(spry.hooks_on({"hooks": ["merge", "session", "nope"]}), ["session", "merge"])
        self.assertEqual(spry.hooks_on({"hooks": {"session": True, "merge": False, "check_edit": True}}), [])
        self.assertEqual(spry.hooks_on({}), [])
        found = self.problems({"hooks": {"session": True, "merge": False, "sesion": True}})
        self.assertIn(("error", '`hooks` is now the list of the hooks that are on — write `"hooks": ["session"]` '
                                  "(no hook is called sesion); until then no hook runs"), found)
        self.assertIn(("warning", '`hooks` names "sesion", which no hook is — the hooks: session, link_fields, '
                                  "cited_criteria, check_edit, merge, check_stop, step_commit, session_end, long_checks"),
                      self.problems({"hooks": ["sesion"]}))

    def test_a_value_of_the_wrong_kind_warns(self):
        found = self.problems({"falsify": {"timeout": "ten"}, "hooks": "all"})
        self.assertIn(("warning", '`falsify.timeout` is "ten" — it takes number'), found)
        self.assertIn(("warning", '`hooks` is "all" — it takes a list of hook names'), found)
        self.assertFalse(any(level == "error" for level, _ in found))

    def test_a_map_takes_any_key_and_a_retired_key_says_only_what_replaced_it(self):
        self.assertEqual(self.problems({"budgets": {"docs/**": 40}, "team": {"review": {"src/**": ["dev"]}}}), [])
        found = self.problems({"slices": {"pick": "first"}, "planning": {"review": True}})
        self.assertFalse(any("not a spry setting" in m for _, m in found), found)
        self.assertTrue(any("`slices.pick` is gone" in m for _, m in found))

    def test_the_defaults_the_tool_uses_are_the_table_s(self):
        self.assertEqual(spry.STEP_DEFAULTS, {"max": 5, "max_lines": 800, "step_lines": 0})
        self.assertEqual(spry.DEFAULT_DOCS, ["spry/**", "**/*.md"])
        spry.DEFAULT_DOCS.append("x")
        self.addCleanup(spry.DEFAULT_DOCS.pop)
        self.assertEqual(spry.default("checks.docs"), ["spry/**", "**/*.md"], "a default is a copy of its own")

    def test_the_config_reference_lists_every_key(self):
        with open(os.path.join(REPO, "site", "reference", "config.html"), encoding="utf-8") as f:
            page = f.read()
        listed = {re.sub(r"<[^>]+>", "", cells[0]).strip()
                  for cells in (re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)
                                for row in re.findall(r"<tr>(.*?)</tr>", page, re.S)) if cells} - {"Key"}
        self.assertEqual(sorted(listed - set(spry.CONFIG_KEYS)), [], "the page lists a key the table lacks")
        unlisted = [k for k, (kind, _, _) in spry.CONFIG_KEYS.items()
                    if kind != "object" and k not in listed and k.rsplit(".", 1)[0] not in listed]
        self.assertEqual(unlisted, [], "a key neither the page nor its block's row describes")

    def test_both_templates_and_the_example_are_clean(self):
        for path in ("plugins/spry/process/templates/spry.config.json", "docs/example/spry/spry.config.json"):
            with open(os.path.join(REPO, path), encoding="utf-8") as f:
                self.assertEqual(spry.config_problems(json.load(f)), [], path)


class Index(Base):
    def test_fills_blocks_and_is_idempotent(self):
        t = self.tree()
        changed = spry.index(t.project(), dry=False)
        self.assertIn(f"{S}/README.md", changed)
        with open(os.path.join(t.root, F, "README.md"), encoding="utf-8") as handle:
            self.assertIn("[S-1 Title of S-1](S-1-s/README.md)", handle.read())
        with open(os.path.join(t.root, S, "README.md"), encoding="utf-8") as handle:
            self.assertIn('S-1/AC-1 does the thing', handle.read())
        self.assertEqual(spry.index(t.project(), dry=True), [])

    def test_knowledge_index(self):
        t = self.tree(**{
            "spry__knowledge__decisions__INDEX.md": "---\ntitle: D\naudience: 6\n---\n# D\n\n<!-- spry:index -->\n<!-- /spry:index -->\n",
            "spry__knowledge__decisions__D-1-x.md": "---\nid: D-1\ntitle: Keep it\nsummary: we keep it\n---\n# D-1\n",
        })
        spry.index(t.project(), dry=False)
        with open(os.path.join(t.root, "spry/knowledge/decisions/INDEX.md"), encoding="utf-8") as handle:
            self.assertIn("- [D-1 Keep it](D-1-x.md) — we keep it", handle.read())

    def test_a_folder_index_without_a_summary_shows_its_count_quietly(self):
        idx = "---\ntitle: {0}\naudience: 6\n---\n# {0}\n\n<!-- spry:index -->\n<!-- /spry:index -->\n"
        t = self.tree(**{
            "spry__knowledge__conventions__INDEX.md": idx.format("Conventions"),
            "spry__knowledge__conventions__auth__INDEX.md": idx.format("Auth"),
            "spry__knowledge__conventions__auth__a.md": "---\ntitle: A\nsummary: a\n---\n# A\n",
            "spry__knowledge__conventions__auth__b.md": "---\ntitle: B\nsummary: b\n---\n# B\n",
        })
        p = t.project()
        spry.index(p, dry=False)
        with open(os.path.join(t.root, "spry/knowledge/conventions/INDEX.md"), encoding="utf-8") as handle:
            self.assertIn("- [Auth](auth/INDEX.md) — 2 entries", handle.read())
        self.assertFalse([x for x in p.problems if "summary" in x.message])


class Coverage(Base):
    PAGE = "---\ntitle: Coverage\naudience: 3\n---\n# Coverage\n\n<!-- spry:coverage -->\n<!-- /spry:coverage -->\n"

    def test_totals_when_everything_is_proven(self):
        t = self.tree()
        out = spry.coverage_block(t.project(), os.path.join(t.root, "spry/COVERAGE.md"))
        self.assertIn("| Stories | 1 | 0 | 1 | 100% |", out)
        self.assertIn("| Acceptance criteria proven | 1 | — | 1 | 100% |", out)
        self.assertRegex(out, r"\n\[M-1 Title of M-1\]\([^)]*\) — done\.\n")
        self.assertNotIn("#### ", out)
        self.assertEqual(out.count("_None._"), 2)

    def test_built_but_not_proven_and_cited_only_in_a_comment(self):
        t = self.tree(**{f"{S}/README.md".replace("/", "__"): story("S-1", acs=("AC-1", "AC-2")),
                         "src__b.test.ts": "// S-1/AC-2 covered below\ntest('x', () => {})\n"})
        out = spry.coverage_block(t.project(), os.path.join(t.root, "spry/COVERAGE.md"))
        self.assertIn("| Acceptance criteria proven | 1 | — | 2 | 50% |", out)
        self.assertIn("| [S-1 Title of S-1](plan/M-1-m/E-1-e/F-1-f/S-1-s/README.md) | AC-2 |", out)
        self.assertIn("| [S-1/AC-2](plan/M-1-m/E-1-e/F-1-f/S-1-s/README.md) Title of S-1 | `src/b.test.ts:1` |", out)

    def test_an_open_slice_is_not_built_and_dropped_work_is_not_defined(self):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): slice_("SL-1", state="open"),
                         "src__a.test.ts": "nothing\n",
                         f"{F}/S-2-x/README.md".replace("/", "__"): story("S-2", state="dropped")})
        out = spry.coverage_block(t.project(), os.path.join(t.root, "spry/COVERAGE.md"))
        self.assertIn("| Stories | 0 | 1 | 1 | 0% |", out)
        self.assertIn("| Slices closed | 0 | 1 | 1 | 0% |", out)
        self.assertIn("| Milestones | 0 | 1 | 1 | 0% |", out)
        self.assertIn("#### [M-1 Title of M-1](plan/M-1-m/README.md) — ", out)
        self.assertEqual(out.count("| Stories | 0 | 1 | 1 | 0% |"), 2, "the totals and the milestone's own table")
        self.assertEqual(out.count("| Milestones |"), 1, "a milestone's table starts one level down")
        self.assertIn("### Built, not proven", out)
        self.assertNotIn("| AC-1 |", out)

    def test_a_ready_slice_is_not_in_progress(self):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): slice_("SL-1", state="ready"),
                         "src__a.test.ts": "nothing\n"})
        out = spry.coverage_block(t.project(), os.path.join(t.root, "spry/COVERAGE.md"))
        self.assertIn("| Stories | 0 | 0 | 1 | 0% |", out)
        self.assertIn("| Slices closed | 0 | 0 | 1 | 0% |", out)

    def test_index_fills_the_page(self):
        t = self.tree(**{"spry__COVERAGE.md": self.PAGE})
        self.assertIn("spry/COVERAGE.md", spry.index(t.project(), dry=False))
        with open(os.path.join(t.root, "spry/COVERAGE.md"), encoding="utf-8") as handle:
            self.assertIn("[M-1 Title of M-1](plan/M-1-m/README.md)", handle.read())


class Backlog(Base):
    PAGE = BACKLOG_PAGE
    B, T, S2 = f"{F}/bugs/B-1-b", f"{F}/tasks/T-1-t", f"{F}/S-2-x"

    def key(self, path):
        return path.replace("/", "__")

    def sections(self, t):
        items = spry.backlog(t.project())
        return {k: [row[0].id for row in v] for k, v in items.items()}, items

    def test_plan_order_bugs_then_tasks_then_stories(self):
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned"),
                         self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.B}/SL-3-c.md"): slice_("SL-3", state="planned", covers="[]"),
                         self.key(f"{self.T}/README.md"): item("T-1"),
                         self.key(f"{self.T}/SL-2-b.md"): slice_("SL-2", state="planned", covers="[]")})
        ids, _ = self.sections(t)
        self.assertEqual(ids["ready"], ["SL-3", "SL-2", "SL-1"])
        page = spry.backlog_block(t.project(), os.path.join(t.root, "spry/BACKLOG.md"))
        self.assertIn("| [M-1 Title of M-1](plan/M-1-m/README.md) › [E-1 Title of E-1](plan/M-1-m/E-1-e/README.md) › "
                      "[F-1 Title of F-1](plan/M-1-m/E-1-e/F-1-f/README.md) › [S-1 Title of S-1]", page)

    def test_an_owner_still_the_template_shows_as_unset(self):
        """CH-90: `owner: <name>` is no one — the backlog, a blocker and a holder never name `<name>`."""
        waits = slice_("SL-2", state="planned", covers="[]").replace("pr: 1\n", "pr: 1\nblocked_by: [SL-1]\n")
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): owned(slice_("SL-1", state="planned"), "<name>"),
                         self.key(f"{self.T}/README.md"): item("T-1"),
                         self.key(f"{self.T}/SL-2-b.md"): waits})
        page = spry.backlog_block(t.project(), os.path.join(t.root, "spry/BACKLOG.md"))
        self.assertNotIn("<name>", page)
        row = next(line for line in page.splitlines() if line.startswith("| 1 | [SL-1"))
        self.assertIn("| — |", row)
        self.assertIn("[SL-1 Slice SL-1](plan/M-1-m/E-1-e/F-1-f/S-1-s/SL-1-a.md) · ready to build |", page)
        held = owned(slice_("SL-1", state="open"), "<name>")
        self.assertEqual(spry.holder(self.tree(**{self.key(f"{S}/SL-1-a.md"): held}).project().items["SL-1"]), "open")

    def test_needs_slicing_names_criteria_no_slice_covers(self):
        t = self.tree(**{self.key(f"{S}/README.md"): story("S-1", acs=("AC-1", "AC-2")),
                         self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned"),
                         self.key(f"{self.S2}/README.md"): story("S-2")})
        _, items = self.sections(t)
        self.assertEqual([(i.id, need) for i, need, _ in items["slicing"]], [("S-1", "AC-2"), ("S-2", "slices")])

    def test_blocked_names_what_it_waits_on(self):
        blocked = slice_("SL-1", state="planned").replace("pr: 1\n", "pr: 1\nblocked_by: [T-1]\n")
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): blocked, self.key(f"{self.T}/README.md"): item("T-1")})
        ids, items = self.sections(t)
        self.assertEqual(ids["blocked"], ["SL-1"])
        self.assertEqual([b.id for b in items["blocked"][0][1]], ["T-1"])
        self.assertEqual(ids["slicing"], ["T-1"])
        self.assertEqual(ids["ready"], [])

    def test_one_slices_table_ready_first_and_a_blocked_item_to_slice_says_so(self):
        """CH-104: ready and blocked slices share one table, ready rows first; an item to slice that waits
        stays under *Needs slicing*, last, naming what it waits on; `ready_only` keeps the ready rows alone."""
        waits = slice_("SL-1", state="planned").replace("pr: 1\n", "pr: 1\nblocked_by: [T-1]\n")
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): waits, self.key(f"{self.T}/README.md"): item("T-1"),
                         self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.B}/SL-3-c.md"): slice_("SL-3", state="planned", covers="[]"),
                         self.key(f"{self.S2}/README.md"): story("S-2").replace("owner: A\n", "owner: A\nblocked_by: [T-1]\n")})
        page = spry.backlog_block(t.project(), os.path.join(t.root, "spry/BACKLOG.md"))
        self.assertNotIn("### Blocked", page)
        self.assertNotIn("### Ready to build", page)
        rows = [line for line in page.split("### Slices")[1].split("###")[0].splitlines() if line.startswith("| ")]
        self.assertTrue(rows[1].startswith("| 1 | [SL-3") and rows[1].endswith("| — | — |"), rows[1])
        self.assertTrue(rows[2].startswith("| 2 | [SL-1"), rows[2])
        self.assertIn("| [T-1 Title of T-1](plan/M-1-m/E-1-e/F-1-f/tasks/T-1-t/README.md) · needs slicing (A) |", rows[2])
        slicing = page.split("### Needs slicing")[1].split("###")[0]
        self.assertRegex(slicing, r"\| 1 \| \[T-1 [^\n]*\| — \|\n\| 2 \| \[S-2 [^\n]*· needs slicing \(A\) \|")
        ready = spry.backlog_block(t.project(), os.path.join(t.root, "spry/BACKLOG.md"), ready_only=True)
        self.assertIn("### Ready to build", ready)
        self.assertIn("| 1 | [SL-3", ready)
        self.assertNotIn("| [SL-1", ready.split("### Needs")[0])

    def test_the_command_says_how_to_start_each_slice_and_the_saved_page_does_not(self):
        """CH-276/AC-6"""
        def planned(ident, risk, extra=""):
            return slice_(ident, state="planned").replace("pr: 1\n", f"pr: 1\nrisk: {risk}\n{extra}")
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): planned("SL-1", "none"),
                         self.key(f"{S}/SL-2-b.md"): planned("SL-2", "money | access", "blocked_by: [SL-1]\n"),
                         "spry__BACKLOG.md": self.PAGE})

        def shown(*args):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(spry.main(["--root", t.root, "plan", "backlog", *args]), 0)
            return out.getvalue()
        opens, plans = " | `/spry:slice-open` — routine, no estimate |", " | `/spry:slice-plan` — `risk: money \\| access` |"
        page = shown()
        self.assertIn("| Blocked by | Unblocks | Start with |", page)
        self.assertIn("*Start with* is the skill", page)
        rows = {i: next(line for line in page.split("\n") if line.startswith(f"| {n} | [{i} ")) for n, i in ((1, "SL-1"), (2, "SL-2"))}
        self.assertTrue(rows["SL-1"].endswith(opens), page)
        self.assertTrue(rows["SL-2"].endswith(plans), page)
        ready = shown("--section", "ready")
        self.assertIn("| Owner | Unblocks | Start with |", ready)
        self.assertIn(opens, ready)
        with contextlib.redirect_stdout(io.StringIO()):
            spry.main(["--root", t.root, "plan", "index"])
        with open(os.path.join(t.root, "spry", "BACKLOG.md"), encoding="utf-8") as handle:
            saved = handle.read()
        self.assertIn("| [SL-1 ", saved)
        self.assertNotIn("Start with", saved)

    def test_hide_leaves_out_a_milestone_s_rows_but_never_a_blocker(self):
        """CH-104: `serve`'s milestone picker — rows under a hidden top-level item go; one that blocks a
        row shown is still named."""
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned"),
                         "spry__plan__M-2-n__README.md": item("M-2"),
                         "spry__plan__M-2-n__tasks__T-2-u__README.md": item("T-2", extra="blocked_by: [SL-1]\n"),
                         "spry__plan__M-2-n__tasks__T-2-u__SL-2-b.md": slice_("SL-2", state="planned", covers="[]")
                         .replace("pr: 1\n", "pr: 1\nblocked_by: [SL-1]\n")})
        doc = os.path.join(t.root, "spry/BACKLOG.md")
        self.assertIn("| [SL-2", spry.backlog_block(t.project(), doc))
        page = spry.backlog_block(t.project(), doc, hide={"M-1"})
        self.assertNotIn("| 1 | [SL-1", page)
        self.assertIn("| 1 | [SL-2", page)
        self.assertIn("[SL-1 Slice SL-1](plan/M-1-m/E-1-e/F-1-f/S-1-s/SL-1-a.md) · ready to build (A)", page)

    def people(self):
        """Two milestones, a story, tasks and a bug, each with slices: planned, built, waiting for a builder."""
        m2 = "spry__plan__M-2-n"
        def planned(ident, owner):
            return owned(slice_(ident, state="planned", covers="[]"), owner)
        return self.tree(**{
            "spry__spry.config.json": json.dumps(TEAM),
            self.key(f"{S}/README.md"): owned(story("S-1"), "asha-k"),
            self.key(f"{S}/SL-1-a.md"): owned(slice_("SL-1", state="planned"), ""),
            self.key(f"{self.T}/README.md"): owned(item("T-1"), "Ravi"),
            self.key(f"{self.T}/SL-2-b.md"): planned("SL-2", "Ravi"),
            self.key(f"{self.T}/SL-4-d.md"): owned(slice_("SL-4", state="open", covers="[]"), "Asha"),
            self.key(f"{self.T}/SL-5-e.md"): slice_("SL-5", state="open", covers="[]").replace("owner: A\n", "planned_by: Ravi\n"),
            self.key(f"{self.T}/SL-6-f.md"): slice_("SL-6", state="open", covers="[]").replace("owner: A\n", ""),
            f"{m2}__README.md": item("M-2"),
            f"{m2}__bugs__B-1-b__README.md": owned(item("B-1", check=False), ""),
            f"{m2}__bugs__B-1-b__SL-3-c.md": planned("SL-3", "").replace("pr: 1\n", "pr: 1\nblocked_by: [SL-1]\n"),
            f"{m2}__tasks__T-2-u__README.md": owned(item("T-2"), "ASHA")})

    def rows(self, t, **choices):
        """The IDs of the page's rows, and the page."""
        page = spry.backlog_block(t.project(), os.path.join(t.root, "spry/BACKLOG.md"), **choices)
        return set(re.findall(r"(?m)^\| \d+ \| \[([A-Z]+-\d+) ", page)), page

    def test_one_owner_s_rows_stay(self):
        """CH-271/AC-1: by name or login, whatever the capitals; a planned slice nobody owns is its parent's."""
        t = self.people()
        everyone, plain = self.rows(t)
        self.assertEqual(everyone, {"SL-1", "SL-2", "SL-3", "SL-4", "SL-5", "SL-6", "T-2", "M-2"})
        for who in ("Asha", "asha"):
            self.assertEqual(self.rows(t, for_owner=who)[0], {"SL-1", "SL-4", "T-2"}, who)
        self.assertEqual(self.rows(t, for_owner="Ravi")[0], {"SL-2", "SL-5"})
        self.assertEqual(self.rows(t, for_owner="Nobody here")[0], set())
        self.assertNotIn("(story)", plain)
        local = {"added": lambda item: "today", "since": lambda item, stage: ""}
        ids, page = self.rows(t, for_owner="Asha", local=local)
        self.assertEqual(ids, {"SL-1", "SL-4", "T-2"})
        self.assertIn("| asha-k (story) |", page)
        self.assertIn("| Ravi |", self.rows(t, local=local)[1])
        project = t.project()
        self.assertEqual(self.rows(t, items=spry.backlog(project))[1], plain)

    def test_no_owner_keeps_the_rows_nobody_owns(self):
        """CH-271/AC-2: a slice of a bug nobody owns, and one in progress whose *Who* is empty — though its task has an owner."""
        self.assertEqual(self.rows(self.people(), for_owner="—")[0], {"SL-3", "SL-6"})

    def test_a_type_hidden_takes_its_slices_along(self):
        """CH-271/AC-3: a slice's type is what it builds."""
        t = self.people()
        self.assertEqual(self.rows(t, hide_types={"task"})[0], {"SL-1", "SL-3", "M-2"})
        self.assertEqual(self.rows(t, hide_types={"story", "bug"})[0], {"SL-2", "SL-4", "SL-5", "SL-6", "T-2", "M-2"})
        self.assertEqual(self.rows(t, hide_types={"story", "task", "bug", "milestone"})[0], set())

    def test_milestone_owner_and_type_narrow_together(self):
        """CH-271/AC-4: a row stays only when it matches all three."""
        t = self.people()
        self.assertEqual(self.rows(t, hide={"M-2"}, for_owner="Asha", hide_types={"story"})[0], {"SL-4"})
        self.assertEqual(self.rows(t, hide={"M-1"}, for_owner="Asha", hide_types={"story"})[0], {"T-2"})

    def test_a_row_still_names_the_work_it_waits_on_when_that_is_hidden(self):
        """CH-271/AC-5: hidden by the owner or by the type, the blocker keeps its name and where it stands."""
        t = self.people()
        for choice in ({"for_owner": "—"}, {"hide_types": {"story"}}):
            ids, page = self.rows(t, **choice)
            self.assertIn("SL-3", ids)
            self.assertNotIn("SL-1", ids)
            self.assertIn("[SL-1 Slice SL-1](plan/M-1-m/E-1-e/F-1-f/S-1-s/SL-1-a.md) · ready to build", page)

    def test_rows_say_what_they_unblock_and_where_a_blocker_stands(self):
        waits = slice_("SL-2", state="planned", covers="[]").replace("pr: 1\n", "pr: 1\nblocked_by: [SL-1]\n")
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned"),
                         self.key(f"{self.T}/README.md"): item("T-1", extra="blocked_by: [S-1]\n"),
                         self.key(f"{self.T}/SL-2-b.md"): waits})
        page = spry.backlog_block(t.project(), os.path.join(t.root, "spry/BACKLOG.md"))
        ready = next(line for line in page.splitlines() if line.startswith("| 1 | [SL-1"))
        self.assertTrue(ready.endswith("| [SL-2 Slice SL-2](plan/M-1-m/E-1-e/F-1-f/tasks/T-1-t/SL-2-b.md), "
                                       "[T-1 Title of T-1](plan/M-1-m/E-1-e/F-1-f/tasks/T-1-t/README.md) |"), ready)
        self.assertIn("| A | [S-1 Title of S-1](plan/M-1-m/E-1-e/F-1-f/S-1-s/README.md) · ready to build (A); "
                      "[SL-1 Slice SL-1](plan/M-1-m/E-1-e/F-1-f/S-1-s/SL-1-a.md) · ready to build (A) |", page)

    def test_an_agent_reads_only_the_rows_it_needs(self):
        """CH-77: `backlog --section --rows --plain` — the sections named, a few rows, links as text."""
        waits = slice_("SL-2", state="planned", covers="[]").replace("pr: 1\n", "pr: 1\nblocked_by: [SL-1]\n")
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned"),
                         self.key(f"{S}/SL-3-c.md"): slice_("SL-3", state="planned"),
                         self.key(f"{self.T}/README.md"): item("T-1", extra="blocked_by: [S-1]\n"),
                         self.key(f"{self.T}/SL-2-b.md"): waits})
        page = spry.backlog_block(t.project(), os.path.join(t.root, "spry/BACKLOG.md"), ready_only=True)
        cut = spry.page_trim(page, ["ready"], 1, True)
        self.assertTrue(cut.startswith("### Ready to build"), cut)
        self.assertNotIn("### Needs", cut)
        self.assertIn("| 1 | SL-1 Slice SL-1 |", cut)
        self.assertNotIn("| 2 |", cut)
        self.assertIn("… and 1 more", cut)
        self.assertNotIn("](plan/", cut)
        self.assertNotIn("| 3 |", spry.page_trim(page, ["ready"], None, True), "a blocked slice is never offered")
        page = spry.backlog_block(t.project(), os.path.join(t.root, "spry/BACKLOG.md"))
        self.assertIn("](plan/", spry.page_trim(page, ["slices", "needs slicing"], None, False))
        self.assertIn("### Needs slicing", spry.page_trim(page, ["slices", "needs slicing"], None, False))
        self.assertEqual(spry.page_trim(page, ["nothing"]), "")

    def test_check_refuses_a_dropped_blocker(self):
        blocked = slice_("SL-1", state="planned").replace("pr: 1\n", "pr: 1\nblocked_by: [T-1]\n")
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): blocked, self.key(f"{self.T}/README.md"): item("T-1", state="dropped")})
        self.assertProblem(t.problems(), "`blocked_by` names T-1, which is dropped")

    def test_check_refuses_a_circle(self):
        def waits(ident, on):
            return slice_(ident, state="planned", covers="[]").replace("pr: 1\n", f"pr: 1\nblocked_by: [{on}]\n")
        t = self.tree(**{self.key(f"{self.T}/README.md"): item("T-1"),
                         self.key(f"{self.T}/SL-2-b.md"): waits("SL-2", "SL-3"),
                         self.key(f"{self.T}/SL-3-c.md"): waits("SL-3", "SL-2")})
        self.assertProblem(t.problems(), "goes in a circle, so none of it can start: SL-2 waits on SL-3, SL-3 waits on SL-2")
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): waits("SL-1", "F-1").replace("covers: []", "covers: [AC-1]")})
        self.assertProblem(t.problems(), "F-1 needs S-1, S-1 needs SL-1, SL-1 waits on F-1")

    def test_a_circle_is_reported_once_at_the_entry_that_makes_it(self):
        def waits(ident, on):
            return story(ident).replace("owner: A\n", f"owner: A\nblocked_by: [{on}]\n")
        t = self.tree(**{self.key(f"{S}/README.md"): waits("S-1", "S-2"),
                         self.key(f"{S}/SL-5-e.md"): slice_("SL-5", state="planned"),
                         self.key(f"{self.S2}/README.md"): waits("S-2", "S-1"),
                         self.key(f"{self.S2}/SL-2-b.md"): slice_("SL-2", state="planned")})
        circles = [p for p in t.problems() if "circle" in p]
        self.assertEqual(len(circles), 1, circles)
        self.assertNotIn("SL-1 waits on S-2,", circles[0])

    def test_a_bug_under_a_feature_may_wait_on_the_feature(self):
        # done(F-1) counts its stories, not its bugs: SL-3 starts once S-1 is done
        waits = slice_("SL-3", state="planned", covers="[]").replace("pr: 1\n", "pr: 1\nblocked_by: [F-1]\n")
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned"),
                         self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.B}/SL-3-c.md"): waits})
        self.assertFalse([p for p in t.problems() if "circle" in p])

    def test_unblocks_skips_what_is_already_done_and_a_dropped_blocker_says_so(self):
        t = self.tree(**{self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.B}/SL-3-c.md"): slice_("SL-3", state="planned", covers="[]"),
                         "spry/plan/M-1-m/E-2-e/README.md": item("E-2", extra="blocked_by: [F-1]\n"),
                         self.key(f"{self.S2}/README.md"): story("S-2", state="dropped"),
                         self.key(f"{self.B}/SL-4-d.md"): slice_("SL-4", state="planned", covers="[]")
                         .replace("pr: 1\n", "pr: 1\nblocked_by: [S-2]\n")})
        page = spry.backlog_block(t.project(), os.path.join(t.root, "spry/BACKLOG.md"))
        ready = next(line for line in page.splitlines() if "| [SL-3" in line)
        self.assertTrue(ready.endswith("| — |"), ready)
        self.assertIn("· dropped (A)", page)

    def test_a_branch_named_for_a_planned_slice_is_in_progress(self):
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned")})
        run = git_repo(t.root)
        run("branch", "sl-1-a")
        _, items = self.sections(t)
        self.assertEqual([(s.id, where, stage) for s, where, stage, _ in items["progress"]], [("SL-1", "`sl-1-a` · PR #1", "planning")])
        self.assertEqual(items["ready"], [])

    def test_needs_planning_drafts_and_empty_items(self):
        t = self.tree(**{self.key(f"{E}/F-2-y/README.md"): item("F-2", state="draft", check=False),
                         self.key(f"{E}/F-3-z/README.md"): item("F-3"),
                         self.key(f"{E}/F-2-y/S-3-q/README.md"): story("S-3", state="draft", check=False)})
        _, items = self.sections(t)
        self.assertEqual([(i.id, need) for i, need in items["planning"]],
                         [("F-2", "finishing — it is a draft"), ("F-3", "stories")])

    def test_an_item_planned_as_tasks_alone_needs_no_planning(self):
        """CH-119: a feature holding a live task or bug and no story is planned; a dropped task is not enough,
        and an epic holding only a task still needs features."""
        for state, listed in (("ready", []), ("dropped", [("F-3", "stories")])):
            t = self.tree(**{self.key(f"{E}/F-3-z/README.md"): item("F-3"),
                             self.key(f"{E}/F-3-z/tasks/T-9-t/README.md"): item("T-9", state=state)})
            _, items = self.sections(t)
            self.assertEqual([(i.id, need) for i, need in items["planning"]], listed, state)
        t = self.tree(**{"spry__plan__M-1-m__E-2-e__README.md": item("E-2"),
                         "spry__plan__M-1-m__E-2-e__tasks__T-9-t__README.md": item("T-9")})
        _, items = self.sections(t)
        self.assertIn(("E-2", "features"), [(i.id, need) for i, need in items["planning"]], "an epic still needs features")

    def test_every_row_says_its_type_and_a_slice_takes_what_it_builds(self):
        blocked = slice_("SL-1", state="planned").replace("pr: 1\n", "pr: 1\nblocked_by: [T-1]\n")
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): blocked, self.key(f"{self.T}/README.md"): item("T-1"),
                         self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.B}/SL-3-c.md"): slice_("SL-3", state="planned", covers="[]"),
                         self.key(f"{E}/F-3-z/README.md"): item("F-3")})
        page = spry.backlog_block(t.project(), os.path.join(t.root, "spry/BACKLOG.md"))
        for ident, kind in (("SL-3 Slice SL-3", "bug"), ("SL-1 Slice SL-1", "story"), ("T-1 Title of T-1", "task"),
                            ("F-3 Title of F-3", "feature")):
            self.assertRegex(page, r"\| \[" + ident + r"\]\([^)]*\) \| " + kind + r" \|")
        self.assertIn("| # | Slice | Type | Part of |", page)
        self.assertIn("| # | Item | Type | Part of | Missing | Owner | Blocked by |\n|--:|", page)
        self.assertRegex(page, r"\| 2 \| \[SL-1 Slice SL-1\]")

    def test_index_fills_the_page(self):
        t = self.tree(**{"spry__BACKLOG.md": self.PAGE})
        self.assertIn("spry/BACKLOG.md", spry.index(t.project(), dry=False))
        with open(os.path.join(t.root, "spry/BACKLOG.md"), encoding="utf-8") as handle:
            self.assertIn("### Slices", handle.read())


class OrderAndAbsorbs(Base):
    """CH-212 `order:` and CH-213 `absorbs:`."""
    B, T, T2 = f"{F}/bugs/B-1-b", f"{F}/tasks/T-1-t", f"{F}/tasks/T-2-u"

    def key(self, path):
        return path.replace("/", "__")

    def ids(self, t, section):
        return [row[0].id for row in spry.backlog(t.project())[section]]

    def test_order_comes_first_then_the_plan_order(self):
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned"),
                         self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.B}/SL-3-c.md"): slice_("SL-3", state="planned", covers="[]"),
                         self.key(f"{self.T}/README.md"): item("T-1"),
                         self.key(f"{self.T}/SL-2-b.md"): slice_("SL-2", state="planned", covers="[]")})
        self.assertEqual(self.ids(t, "ready"), ["SL-3", "SL-2", "SL-1"])
        # The story's order reaches its slice; what has none keeps the plan order, after.
        t = self.tree(**{self.key(f"{S}/README.md"): story("S-1").replace("owner: A\n", "owner: A\norder: 2\n"),
                         self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned"),
                         self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.B}/SL-3-c.md"): slice_("SL-3", state="planned", covers="[]"),
                         self.key(f"{self.T}/README.md"): item("T-1", extra="order: 5\n"),
                         self.key(f"{self.T}/SL-2-b.md"): slice_("SL-2", state="planned", covers="[]")})
        self.assertEqual(self.ids(t, "ready"), ["SL-1", "SL-2", "SL-3"])
        self.assertFalse([p for p in t.problems() if "order" in p])

    def test_order_is_a_positive_whole_number(self):
        for bad in ("0", "-1", "first", "1.5"):
            t = self.tree(**{self.key(f"{self.T}/README.md"): item("T-1", extra=f"order: {bad}\n")})
            self.assertProblem(t.problems(), f"`order: {bad}` is not a positive whole number")

    def test_an_absorbed_item_is_done_with_its_task_and_listed_under_it(self):
        t = self.tree(**{self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.T2}/README.md"): item("T-2"),
                         self.key(f"{self.T}/README.md"): item("T-1", extra="absorbs: [B-1, T-2]\n"),
                         self.key(f"{self.T}/SL-2-b.md"): slice_("SL-2", state="planned", covers="[]")})
        project = t.project()
        self.assertEqual(t.problems(), [])
        self.assertEqual(self.ids(t, "slicing"), [])          # neither needs slices of its own
        self.assertEqual(self.ids(t, "ready"), ["SL-2"])
        self.assertFalse(project.done(project.items["B-1"]))
        self.assertEqual(project.progress(project.items["B-1"]), "not done · absorbed by T-1")
        page = spry.backlog_block(project, os.path.join(t.root, "spry/BACKLOG.md"))
        row = next(line for line in page.splitlines() if line.startswith("| 1 | [SL-2"))
        self.assertIn("[T-1 Title of T-1](plan/M-1-m/E-1-e/F-1-f/tasks/T-1-t/README.md) · absorbs [B-1", row)
        self.assertIn("[T-2 Title of T-2]", row)
        t = self.tree(**{self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.T}/README.md"): item("T-1", extra="absorbs: [B-1]\n"),
                         self.key(f"{self.T}/SL-2-b.md"): slice_("SL-2", state="closed", covers="[]", closed="2026-12-01"),
                         self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned").replace("pr: 1\n", "pr: 1\nblocked_by: [B-1]\n")})
        project = t.project()
        self.assertTrue(project.done(project.items["B-1"]))
        self.assertIn(("B-1", "2026-12-01"), [(i.id, d) for i, d in spry.finished(project)])
        self.assertEqual(self.ids(t, "ready"), ["SL-1"])     # what waited on B-1 is free

    def test_check_refuses_what_absorbs_cannot_mean(self):
        def problems(**files):
            return self.tree(**{self.key(k): v for k, v in files.items()}).problems()
        self.assertProblem(problems(**{f"{self.B}/README.md": item("B-1", extra="absorbs: [T-1]\n", check=False),
                                       f"{self.T}/README.md": item("T-1")}), "`absorbs` is for tasks alone")
        self.assertProblem(problems(**{f"{self.T}/README.md": item("T-1", extra="absorbs: [S-1]\n")}),
                           "`absorbs` names S-1, a story")
        self.assertProblem(problems(**{f"{self.T}/README.md": item("T-1", extra="absorbs: [B-9]\n")}),
                           "`absorbs` names B-9, which does not exist")
        self.assertProblem(problems(**{f"{self.T}/README.md": item("T-1", extra="absorbs: B-1\n"),
                                       f"{self.B}/README.md": item("B-1", check=False)}), "`absorbs` must be a list")
        self.assertProblem(problems(**{f"{self.T}/README.md": item("T-1", extra="absorbs: [B-1]\n"),
                                       f"{self.B}/README.md": item("B-1", check=False),
                                       f"{self.B}/SL-3-c.md": slice_("SL-3", state="planned", covers="[]")}),
                           "`absorbs` names B-1, which has slices of its own")
        self.assertProblem(problems(**{f"{self.T}/README.md": item("T-1", extra="absorbs: [B-1]\n"),
                                       f"{self.T2}/README.md": item("T-2", extra="absorbs: [B-1]\n"),
                                       f"{self.B}/README.md": item("B-1", check=False)}),
                           "B-1 is absorbed by T-1 and T-2")
        found = problems(**{f"{self.T}/README.md": item("T-1", extra="absorbs: [T-2]\n"),
                            f"{self.T2}/README.md": item("T-2", extra="absorbs: [T-1]\n")})
        self.assertProblem(found, "`absorbs` goes in a circle")

    def test_a_chain_of_absorbs_is_refused_and_the_done_page_still_renders(self):
        t = self.tree(**{self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.T}/README.md"): item("T-1", extra="absorbs: [B-1]\n"),
                         self.key(f"{self.T2}/README.md"): item("T-2", extra="absorbs: [T-1]\n"),
                         self.key(f"{self.T2}/SL-2-b.md"): slice_("SL-2", state="closed", covers="[]")})
        self.assertProblem(t.problems(), "`absorbs` names T-1, which absorbs work itself")
        project = t.project()
        self.assertIn("B-1", [i.id for i, _ in spry.finished(project)])   # no crash on an empty date list
        spry.done_block(project, os.path.join(t.root, "spry/DONE.md"))

    def test_a_task_blocked_by_what_it_absorbs_is_a_circle(self):
        t = self.tree(**{self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.T}/README.md"): item("T-1", extra="absorbs: [B-1]\nblocked_by: [B-1]\n"),
                         self.key(f"{self.T}/SL-2-b.md"): slice_("SL-2", state="planned", covers="[]")})
        self.assertProblem(t.problems(), "`blocked_by` goes in a circle")

    def test_what_waits_on_an_absorbed_item_follows_its_task(self):
        waits = slice_("SL-3", state="planned").replace("pr: 1\n", "pr: 1\nblocked_by: [B-1]\n")
        t = self.tree(**{self.key(f"{self.B}/README.md"): item("B-1", extra="issues: [5]\n", check=False),
                         self.key(f"{self.T}/README.md"): item("T-1", extra="absorbs: [B-1]\n"),
                         self.key(f"{self.T}/SL-2-b.md"): slice_("SL-2", state="open", covers="[]"),
                         self.key(f"{S}/SL-3-c.md"): waits})
        project = t.project()
        page = spry.backlog_block(project, os.path.join(t.root, "spry/BACKLOG.md"))
        self.assertIn("· in progress", next(line for line in page.splitlines() if line.startswith("| 1 | [SL-3")))
        self.assertIn("[SL-3", next(line for line in page.splitlines() if line.startswith("| 1 | [SL-2")))
        self.assertEqual(spry.item_stage(project, project.items["B-1"]), "in-progress")
        t = self.tree(**{self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.T}/README.md"): item("T-1", extra="absorbs: [B-1]\n"),
                         self.key(f"{self.T}/SL-2-b.md"): slice_("SL-2", state="closed", covers="[]"),
                         self.key(f"{S}/SL-3-c.md"): waits})
        self.assertIn("SL-3 Slice SL-3 — nothing blocks it now", spry.unblocked_by(t.project(), "SL-2"))

    def under_a_draft(self, **files):
        """B-1 under a ready feature, absorbed by T-1 under a draft one."""
        return self.tree(**{self.key(f"{self.B}/README.md"): item("B-1", check=False),
                            self.key(f"{M}/E-2-x/F-2-y/README.md"): item("F-2", state="draft", check=False),
                            self.key(f"{M}/E-2-x/README.md"): item("E-2"),
                            self.key(f"{M}/E-2-x/F-2-y/tasks/T-1-t/README.md"): item("T-1", extra="absorbs: [B-1]\n"), **files})

    def test_a_bug_absorbed_under_a_draft_stays_listed_until_its_task_is_done(self):
        """B-7: on no list, it would never be built, and what waits on it would read as built."""
        waits = slice_("SL-3", state="planned").replace("pr: 1\n", "pr: 1\nblocked_by: [B-1]\n")
        t = self.under_a_draft(**{self.key(f"{S}/SL-3-c.md"): waits})
        self.assertEqual(self.ids(t, "slicing"), ["B-1"])
        page = spry.backlog_block(t.project(), os.path.join(t.root, "spry/BACKLOG.md"))
        self.assertIn("· needs slicing", next(line for line in page.splitlines() if line.startswith("| 1 | [SL-3")))

    def test_an_absorbed_bug_is_done_with_its_task_under_a_draft(self):
        """B-7: a draft milestone or feature above a done task leaves nothing to do on the bug."""
        closed = slice_("SL-2", state="closed", covers="[]", closed="2026-12-01")
        trees = {"feature": self.under_a_draft(**{self.key(f"{M}/E-2-x/F-2-y/tasks/T-1-t/SL-2-b.md"): closed}),
                 "milestone": self.tree(**{self.key(f"{M}/README.md"): item("M-1", state="draft", check=False),
                                           self.key(f"{self.B}/README.md"): item("B-1", check=False),
                                           self.key(f"{self.T}/README.md"): item("T-1", extra="absorbs: [B-1]\n"),
                                           self.key(f"{self.T}/SL-2-b.md"): closed})}
        for above, t in trees.items():
            with self.subTest(above):
                project = t.project()
                bug = project.items["B-1"]
                self.assertEqual(project.progress(bug), "done · absorbed by T-1")
                self.assertEqual(spry.item_stage(project, bug), "done")
                self.assertEqual(project.open_bugs(project.items["M-1"]), [])
                self.assertEqual(self.ids(t, "slicing"), [])

    def test_a_bug_built_on_its_own_under_a_draft_task_is_done_by_its_own_slices(self):
        """B-7: listed on its own, it is built on its own; the task that would absorb it is not built yet."""
        for state, stage, left in (("closed", "done", []), ("open", "in-progress", ["B-1"])):
            with self.subTest(state):
                own = slice_("SL-2", state=state, covers="[]", closed="2026-12-01" if state == "closed" else "")
                project = self.under_a_draft(**{self.key(f"{self.B}/SL-2-b.md"): own}).project()
                self.assertEqual(spry.item_stage(project, project.items["B-1"]), stage)
                self.assertEqual([b.id for b in project.open_bugs(project.items["M-1"])], left)

    def test_a_task_that_will_not_be_built_absorbs_nothing(self):
        """B-7/K-1: a draft, dropped, or under something dropped."""
        dropped = {self.key(f"{M}/E-2-x/README.md"): item("E-2"),
                   self.key(f"{M}/E-2-x/F-2-y/README.md"): item("F-2", state="dropped", check=False)}
        for why, where, state, more in (("draft", self.T, "draft", {}), ("dropped", self.T, "dropped", {}),
                                        ("under a dropped feature", f"{M}/E-2-x/F-2-y/tasks/T-1-t", "ready", dropped)):
            with self.subTest(why):
                t = self.tree(**{self.key(f"{self.B}/README.md"): item("B-1", check=False), **more,
                                 self.key(f"{where}/README.md"): item("T-1", state=state, extra="absorbs: [B-1]\n", check=False)})
                self.assertEqual(self.ids(t, "slicing"), ["B-1"])
                self.assertEqual(t.project().absorbed(), {})


class Done(Base):
    PAGE = "---\ntitle: Done\naudience: 3\n---\n# Done\n\n<!-- spry:done -->\n<!-- /spry:done -->\n"
    T, B, S2 = f"{F}/tasks/T-1-t", f"{F}/bugs/B-1-b", f"{F}/S-2-x"

    def key(self, path):
        return path.replace("/", "__")

    def test_finished_newest_first_dated_by_the_last_slice(self):
        t = self.tree(**{self.key(f"{S}/SL-2-b.md"): slice_("SL-2", closed="2026-10-05"),
                         self.key(f"{self.T}/README.md"): item("T-1"),
                         self.key(f"{self.T}/SL-3-c.md"): slice_("SL-3", covers="[]", closed="2026-10-03"),
                         self.key(f"{self.B}/README.md"): item("B-1", check=False),
                         self.key(f"{self.B}/SL-4-d.md"): slice_("SL-4", covers="[]", closed=""),
                         self.key(f"{self.S2}/README.md"): story("S-2"),
                         self.key(f"{self.S2}/SL-5-e.md"): slice_("SL-5", state="planned")})
        self.assertEqual([(i.id, d) for i, d in spry.finished(t.project())],
                         [("S-1", "2026-10-05"), ("T-1", "2026-10-03"), ("B-1", "")])
        page = spry.done_block(t.project(), os.path.join(t.root, "spry/DONE.md"))
        self.assertIn("| 1 | [S-1 Title of S-1](plan/M-1-m/E-1-e/F-1-f/S-1-s/README.md) | story | "
                      "[M-1 Title of M-1](plan/M-1-m/README.md) › [E-1 Title of E-1](plan/M-1-m/E-1-e/README.md) › "
                      "[F-1 Title of F-1](plan/M-1-m/E-1-e/F-1-f/README.md) | 2026-10-05 |", page)
        self.assertTrue(page.splitlines()[-1].startswith("| 3 | [B-1") and page.endswith("| — |"), page)

    def test_nothing_done_and_what_is_dropped_stays_off(self):
        t = self.tree(**{"src__a.test.ts": None,
                         self.key(f"{self.T}/README.md"): item("T-1", state="dropped"),
                         self.key(f"{self.T}/SL-3-c.md"): slice_("SL-3", covers="[]")})
        self.assertEqual(spry.done_block(t.project(), os.path.join(t.root, "spry/DONE.md")), "_Nothing done yet._")

    def test_index_fills_the_page(self):
        t = self.tree(**{"spry__DONE.md": self.PAGE})
        self.assertIn("spry/DONE.md", spry.index(t.project(), dry=False))
        with open(os.path.join(t.root, "spry/DONE.md"), encoding="utf-8") as handle:
            self.assertIn("| 2026-10-01 |", handle.read())

    def test_check_refuses_a_closed_that_is_not_a_date(self):
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): slice_("SL-1", closed="last week")})
        self.assertProblem(t.problems(), "`closed: last week` is not a date")

    def test_merge_check_blocks_without_a_closed_date(self):
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): slice_("SL-1", closed="")})
        lines = spry.merge_check(t.project(), "SL-1")
        self.assertIn(("block", "no `closed:` date — set it to the day the slice closed (YYYY-MM-DD)"), lines)


class LongPaths(Base):
    """A plan six folders deep passes Windows' 260 characters; pulse-v2's machines refuse past it."""

    def test_past_260_through_the_extended_prefix(self):
        self.assertEqual(spry.long_path("C:/w/spry/plan/a.md"), "\\\\?\\C:\\w\\spry\\plan\\a.md")
        self.assertEqual(spry.long_path("\\\\srv\\share\\a.md"), "\\\\?\\UNC\\srv\\share\\a.md")
        if os.name != "nt":
            self.assertEqual(spry.native("spry/plan/a.md"), "spry/plan/a.md", "only Windows reads the prefix")

    def test_walk_names_folders_from_the_top_given(self):
        t = self.tree()
        top = os.path.join(t.root, "spry", "plan")
        prefixed = (lambda p: "/" + p if not p.startswith("//") else p)  # stands in for `\\?\`
        with unittest.mock.patch.object(spry, "native", prefixed if os.name != "nt" else spry.native):
            self.assertEqual([d for d, _, _ in spry.walk_dir(top)], [d for d, _, _ in os.walk(top)])

    def test_a_file_that_cannot_be_read_is_a_problem_not_a_crash(self):
        t = self.tree()
        refused, read = os.path.join(t.root, S, "SL-1-a.md"), spry.read

        def refuse(path):
            if os.path.normpath(path) == os.path.normpath(refused):
                raise FileNotFoundError(2, "No such file or directory")
            return read(path)
        with unittest.mock.patch.object(spry, "read", refuse):
            problems = t.problems()
        self.assertEqual([p for p in problems if "cannot be read" in p],
                         [f"{S}/SL-1-a.md:0: error: cannot be read: No such file or directory"])

    def test_a_long_path_is_named_before_windows_refuses_it(self):
        deep = f"{S}/bugs/B-1-{'b' * 100}/SL-2-{'s' * 60}.md"
        t = self.tree(**{f"{S}/bugs/B-1-{'b' * 100}/README.md".replace("/", "__"): item("B-1"),
                         deep.replace("/", "__"): slice_("SL-2", covers="[]")})
        warnings = [str(p) for p in spry.check(t.project()) if p.level == "warning"]
        self.assertProblem(warnings, f"{deep}:0: warning: {len(deep)} characters")
        self.assertFalse(any(f"{S}/README.md" in w for w in warnings), warnings)


class Example(unittest.TestCase):
    """The worked example in docs/example must stay clean and freshly indexed."""

    def test_check(self):
        problems = spry.check(spry.Project(EXAMPLE))
        self.assertEqual([str(p) for p in problems], [])

    def test_index_is_current(self):
        self.assertEqual(spry.index(spry.Project(EXAMPLE), dry=True), [])

    def test_cli(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = spry.main(["--root", EXAMPLE, "status", "--level", "feature"])
        self.assertEqual(code, 0)
        self.assertIn("F-1 Lend at the desk", out.getvalue())
        self.assertNotIn("S-1", out.getvalue())


class Markdown(unittest.TestCase):
    def test_blocks(self):
        out = spry.md_html("# S-1 Lend a book\n\n## Notes\n\n## Notes\n\n<!-- spry:children -->\n<!-- /spry:children -->\n"
                           "| AC | Then |\n|---|:-:|\n| AC-1 | a \\| b |\n\n- one\n  - two\n- [x] done\n\n"
                           "1. first\n2. second\n\n```ts\nif (a < b) {}\n```\n\n> quoted\n\n---\n")
        self.assertIn('<h1 id="s-1-lend-a-book">S-1 Lend a book</h1>', out)
        self.assertIn('<h2 id="notes-1">', out)
        self.assertNotIn("spry:children", out)
        self.assertIn('<td style="text-align:center">a | b</td>', out)
        self.assertIn("<li>one\n<ul><li>two</li></ul></li>", out)
        self.assertIn('<li class="task"><input type="checkbox" disabled checked> done</li>', out)
        self.assertIn("<ol><li>first</li><li>second</li></ol>", out)
        self.assertIn('<pre><code class="language-ts">if (a &lt; b) {}</code></pre>', out)
        self.assertIn("<blockquote><p>quoted</p></blockquote>", out)
        self.assertIn("<hr>", out)

    def test_inline_escapes_all_but_safe_tags(self):
        out = spry.md_inline("[`a` **b**](x.md) <n> <b>ok</b> <script>x</script> [c](javascript:alert(1)) "
                             '<a href="javascript:x" onclick="y">d</a> snake_case_name')
        self.assertIn('<a href="x.md"><code>a</code> <strong>b</strong></a>', out)
        self.assertIn("&lt;n&gt; <b>ok</b> &lt;script&gt;", out)
        self.assertIn('<a href="#">c</a>', out)
        self.assertIn('<a href="#">d</a>', out)
        self.assertNotIn("onclick", out)
        self.assertIn("snake_case_name", out)

    def test_hostile_input(self):
        self.assertIn("a \ufffd b", spry.md_html("a \x00 b `\x00` \x0099\x00"))  # once hung the server
        for href in ("java\tscript:x", "\x01javascript:x", "java\nscript:x", " javascript:x"):
            self.assertIn('<a href="#">', spry.md_inline(f'<a href="{href}">x</a>'), repr(href))
        self.assertIn('<a href="#">', spry.md_html('see <a href="java\nscript:alert(1)">x</a>'))
        started = __import__("time").time()
        spry.md_inline("*a " * 20000)
        self.assertLess(__import__("time").time() - started, 2)

    def test_longer_fences_hold_shorter_ones(self):
        out = spry.md_html("````md\n```suggestion\nfix\n```\n````\n")
        self.assertEqual(out, '<pre><code class="language-md">```suggestion\nfix\n```</code></pre>')



class FloorGuard(Base):
    """CH-183: `check --base` refuses, from the diff alone, a floor the branch lowered — unless the work
    order names it in `allow: <file> <what>`."""

    def setUp(self):
        files = {**base(), "src/a.ts": "export function a(x: number) { return x }\n",
                 "src/a.test.ts": 'test("S-1/AC-1 does the thing", () => { expect(a(1)).toBe(1) })\n',
                 "src/b.test.ts": 'test("b", () => { expect(1).toBe(1) })\n',
                 "vitest.config.ts": "export default {\n  coverage: {\n    lines: 80,\n  },\n}\n",
                 "tsconfig.json": '{\n  "strict": true\n}\n',
                 "db/migrations/0001.test.ts": 'test("m", () => { expect(1).toBe(1) })\n'}
        self.t = self.tree_files(files)
        self.run = git_repo(self.t.root)
        self.run("switch", "-qc", "sl-1-a")

    def change(self, files, message="change"):
        for rel, text in files.items():
            path = os.path.join(self.t.root, rel)
            if text is None:
                os.remove(path)
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
        self.run("add", "-A")
        self.run("commit", "-qm", message)

    def found(self):
        refused, allowed = spry.floor_breaches(self.t.project(), "main")
        return sorted((p, w) for p, _a, w in refused), sorted((p, w, why) for p, _a, w, why in allowed)

    def test_a_suppression_a_deleted_or_emptied_test_and_a_lowered_threshold_are_refused(self):
        self.change({"src/a.ts": "// @ts-ignore\nexport function a(x: number) { return x }\n",
                     "src/b.test.ts": None,
                     "src/a.test.ts": 'test("S-1/AC-1 does the thing", () => { a(1) })\n',
                     "vitest.config.ts": "export default {\n  coverage: {\n    lines: 60,\n  },\n}\n",
                     "tsconfig.json": '{\n  "strict": false\n}\n'})
        refused, allowed = self.found()
        self.assertEqual(refused, [("src/a.test.ts", "test file left with no assertion"),
                                   ("src/a.ts", "new suppression `@ts-ignore`"),
                                   ("src/b.test.ts", "test file deleted"),
                                   ("tsconfig.json", "threshold lowered: `strict` from true to false"),
                                   ("vitest.config.ts", "threshold lowered: `lines` from 80 to 60")])
        self.assertEqual(allowed, [])
        p = self.t.project()
        spry.floor_guard(p, "main")
        self.assertTrue(any(x.level == "error" and "the floor guard refuses it" in x.message
                            and "`allow: src/a.ts <what>`" in x.message for x in p.problems))

    def test_a_tool_baseline_that_gains_an_entry_is_refused(self):
        """CH-196: `checks.baselines` names a tool's own ratchet — a clone baseline's fingerprints, an unused
        list. A branch that adds to one lowered a floor; one that only removes entries raised it."""
        self.run("switch", "-q", "main")
        config = {**CONFIG, "checks": {"baselines": [".jscpd-baseline.json", "scripts/unused-baseline.json"]}}
        self.change({"spry/spry.config.json": json.dumps(config),
                     ".jscpd-baseline.json": json.dumps({"version": 1, "fingerprints": {"aa": 1, "bb": 2}}),
                     "scripts/unused-baseline.json": json.dumps(["exports a.ts x", "exports b.ts y"])}, "baselines")
        self.run("switch", "-qC", "sl-1-a")
        self.change({".jscpd-baseline.json": json.dumps({"version": 2, "fingerprints": {"aa": 1, "bb": 1}}),
                     "scripts/unused-baseline.json": json.dumps(["exports a.ts x"])}, "fewer")
        self.assertEqual(self.found(), ([], []), "fewer entries, and a new format version, raise nothing")
        self.change({".jscpd-baseline.json": json.dumps({"version": 2, "fingerprints": {"aa": 1, "dd": 1}})}, "moved")
        self.assertEqual(self.found(), ([], []), "a clone that moved comes back under a new hash: the count held")
        self.change({".jscpd-baseline.json": json.dumps({"version": 2, "fingerprints": {"aa": 1, "dd": 1, "cc": 2}}),
                     "scripts/unused-baseline.json": json.dumps(["exports a.ts x", "exports b.ts y", "exports c.ts z"])},
                    "more")
        refused, _allowed = self.found()
        self.assertEqual([p for p, _w in refused], [".jscpd-baseline.json", "scripts/unused-baseline.json"])
        self.assertIn("ratchet raised: 3 → 4 entries in a baseline the checks read (`checks.baselines`) — e.g. "
                      "`fingerprints/", refused[0][1])
        self.assertIn('`"exports c.ts z"`', refused[1][1])
        self.assertEqual(spry.ratchet_entries("a\n\nb\na\n"), spry.collections.Counter({"a": 2, "b": 1}), "a text file, by line")
        self.assertEqual(sum(spry.ratchet_entries(json.dumps({"clones": [{"at": 1700000000, "lines": 40}]})).values()), 1,
                         "numbers beside other fields are fields, not counts")

    def test_a_baseline_created_or_renamed_is_read_as_its_count(self):
        """CH-196: a baseline the branch creates is being set up and passes; a renamed one is read at its old path."""
        self.run("switch", "-q", "main")
        config = {**CONFIG, "checks": {"baselines": ["*.baseline.json"]}}
        self.change({"spry/spry.config.json": json.dumps(config), "old.baseline.json": json.dumps(["a", "b", "c", "d"], indent=1)}, "one")
        self.run("switch", "-qC", "sl-1-a")
        self.change({"new.baseline.json": json.dumps(["x", "y"])}, "a new baseline")
        self.assertEqual(self.found(), ([], []), "a baseline the branch creates is being set up")
        self.run("mv", "old.baseline.json", "kept.baseline.json")
        self.change({"kept.baseline.json": json.dumps(["a", "b", "c", "d", "e"], indent=1)}, "renamed, and one more")
        refused, _allowed = self.found()
        self.assertEqual([p for p, _w in refused], ["kept.baseline.json"])
        self.assertIn("4 → 5 entries", refused[0][1])

    def test_a_raised_threshold_a_moved_suppression_and_a_renamed_test_are_not(self):
        self.change({"src/a.ts": "export function a(x: number) { return x } // @ts-ignore\n"}, "first")
        self.run("switch", "-q", "main")
        self.run("merge", "-q", "--ff-only", "sl-1-a")
        self.run("switch", "-q", "sl-1-a")
        self.change({"src/a.ts": "// @ts-ignore\nexport function a(x: number) { return x }\n",
                     "vitest.config.ts": "export default {\n  coverage: {\n    lines: 90,\n  },\n}\n"})
        self.run("mv", "src/b.test.ts", "src/c.test.ts")
        self.run("commit", "-qm", "rename")
        self.assertEqual(self.found(), ([], []))

    def test_the_work_order_a_migration_and_an_update_branch_let_one_through(self):
        slice_doc = os.path.join(self.t.root, S, "SL-1-a.md")
        with open(slice_doc, encoding="utf-8") as handle:
            text = handle.read()
        self.change({f"{S}/SL-1-a.md": text.replace("### Plan\n", "### Plan\n\nallow: `src/a.ts` @ts-ignore — the library has no types\n"),
                     "src/a.ts": "// @ts-ignore\nexport function a(x: number) { return x }\n",
                     "db/migrations/0001.test.ts": None})
        self.assertEqual(self.found(), ([], [("db/migrations/0001.test.ts", "test file deleted", "a migration"),
                                             ("src/a.ts", "new suppression `@ts-ignore`", "`allow: src/a.ts`")]))
        self.change({"src/b.test.ts": None}, "chore(spry): update to 0.126.0")
        self.assertEqual(self.found()[0], [])

    def test_a_test_deleted_with_its_code_and_a_narrow_or_quoted_suppression_lowered_nothing(self):
        self.change({"src/a.ts": None, "src/a.test.ts": None,
                     "src/c.ts": "// oxlint-disable-next-line no-await-in-loop -- one at a time\n"
                                 "// eslint-disable-next-line no-console\n"
                                 "// @ts-expect-error the old shape\n"
                                 "// the refusal is the `@ts-ignore` line\n"
                                 "/* eslint-disable */\n"
                                 "/* istanbul ignore next */\n"})
        self.assertEqual(self.found()[0], [("src/c.ts", "new suppression `eslint-disable`"),
                                           ("src/c.ts", "new suppression `istanbul ignore`")])

    def test_a_moved_file_a_document_and_a_setting_moved_between_configs_lowered_nothing(self):
        """The review's findings: a rename carries its suppression; a document may name one; a setting moved
        into the file another extends went nowhere."""
        self.change({"src/a.ts": "// @ts-ignore\nexport function a(x: number) { return x }\n",
                     ".coveragerc": "[report]\nfail_under = 90\n"}, "first")
        self.run("switch", "-q", "main")
        self.run("merge", "-q", "--ff-only", "sl-1-a")
        self.run("switch", "-q", "sl-1-a")
        self.run("mv", "src/a.ts", "src/z.ts")
        self.run("commit", "-qm", "rename")
        self.change({"AGENTS.md": "Never add `// @ts-ignore` or a bare # noqa.\n// @ts-ignore\n",
                     "tsconfig.json": '{\n  "extends": "./tsconfig.base.json"\n}\n',
                     "tsconfig.base.json": '{\n  "strict": true\n}\n'})
        self.assertEqual(self.found(), ([], []))
        self.change({".coveragerc": None}, "no coverage floor")
        self.assertEqual(self.found()[0], [(".coveragerc", "threshold removed: `fail_under` was 90")])

    def test_allow_names_a_dotfile(self):
        slice_doc = os.path.join(self.t.root, S, "SL-1-a.md")
        with open(slice_doc, encoding="utf-8") as handle:
            text = handle.read()
        self.change({".eslintrc.json": '{\n  "no-console": "error"\n}\n'}, "first")
        self.run("switch", "-q", "main")
        self.run("merge", "-q", "--ff-only", "sl-1-a")
        self.run("switch", "-q", "sl-1-a")
        self.change({".eslintrc.json": '{\n  "no-console": "warn"\n}\n'})
        self.assertEqual(self.found()[0], [(".eslintrc.json", "threshold lowered: `no-console` from `error` to `warn`")])
        self.change({f"{S}/SL-1-a.md": text.replace("### Plan\n", "### Plan\n\nallow: ./.eslintrc.json no-console warns\n")})
        self.assertEqual(self.found()[0], [])

    def test_a_new_or_changed_patch_counts_even_in_an_update_branch(self):
        self.change({"spry/tool/patches/1-mine.patch": "--- a\n+++ b\n"}, "chore(spry): update to 0.126.0")
        self.assertEqual(self.found()[0], [("spry/tool/patches/1-mine.patch",
                                            "a new or changed patch to spry's tool — a patch can change a check")])

    def test_ci_finds_the_slice_by_the_pr_s_branch(self):
        self.run("checkout", "-q", "--detach")
        with unittest.mock.patch.dict(os.environ, {"GITHUB_HEAD_REF": "sl-1-a"}):
            self.assertEqual(spry.slice_here(self.t.project()).id, "SL-1")


class MigrationNumbers(Base):
    """CH-188: a migration the branch adds never shares a number with another in its folder."""

    def branch(self, base_files, on_main=(), on_branch=()):
        t = self.tree_files({**base(), **base_files})
        run = git_repo(t.root)
        def add(rel):
            path = os.path.join(t.root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("x")
        for rel in on_main:
            add(rel)
        if on_main:
            run("add", "-A")
            run("commit", "-qm", "main moved")
            run("switch", "-qc", "old", "HEAD~1")
        else:
            run("switch", "-qc", "old")
        for rel in on_branch:
            add(rel)
        run("add", "-A")
        run("commit", "-qm", "branch", "--allow-empty")
        return t

    def test_a_number_the_base_or_the_branch_took_under_another_name_is_refused(self):
        t = self.branch({"db/migrations/0001_init.sql": "x", "db/migrations/000003_due.up.sql": "x",
                         "docs/migrations/0001_how.md": "x"},
                        on_main=["db/migrations/0002_loans.sql"],
                        on_branch=["db/migrations/0002_fines.sql", "db/migrations/000003_due.down.sql",
                                   "db/migrations/0004_a.sql", "db/migrations/0004_b.sql"])
        self.assertEqual(spry.migration_clashes(t.project(), "main"), [
            ("db/migrations/0002_fines.sql", "`db/migrations/0002_fines.sql` takes the number 0002, which main already has "
                                             "as `db/migrations/0002_loans.sql` — renumber it"),
            ("db/migrations/0004_a.sql", "`db/migrations/0004_a.sql` takes the number 0004, which this branch also gives "
                                         "`db/migrations/0004_b.sql` — renumber it"),
            ("db/migrations/0004_b.sql", "`db/migrations/0004_b.sql` takes the number 0004, which this branch also gives "
                                         "`db/migrations/0004_a.sql` — renumber it")])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = spry.main(["--root", t.root, "check", "--base", "main"])
        self.assertEqual(code, 1)
        self.assertIn("takes the number 0002", out.getvalue())

    def test_a_pair_already_on_the_base_and_laravel_s_dates_are_no_clash(self):
        t = self.branch({"app/migrations/0004_add_x.py": "x", "app/migrations/0004_add_y.py": "x",
                         "database/migrations/2024_01_01_000000_create_users_table.php": "x"},
                        on_branch=["database/migrations/2024_03_02_101500_create_loans_table.php",
                                   "app/migrations/0005_merge.py"])
        self.assertEqual(spry.migration_clashes(t.project(), "main"), [])


class ShapedKeys(Base):
    """CH-207: the keys `/spry:new` writes on a story are checked while the spec is fresh."""
    S2 = "spry__plan__M-1-m__E-1-e__F-1-f__S-2-t__README.md"
    PAGE = "---\ntitle: Catalog conventions\nsummary: s\napplies_to: [src/**]\naudience: 8\n---\n# Catalog\n\n- a rule — why\n"

    def story2(self, front):
        text = story("S-2", acs=("AC-1", "~~AC-2~~"))
        return text.replace("audience: 3\n", "audience: 3\n" + front, 1)

    def test_areas_name_convention_pages_by_file_name(self):
        t = self.tree(**{self.S2: self.story2("areas: [catalog, loans]\n"),
                         "spry__knowledge__conventions__catalog.md": self.PAGE})
        problems = t.problems()
        self.assertProblem(problems, "`areas` names `loans`, which is no convention page")
        self.assertFalse(any("`catalog`" in p for p in problems), problems)

    def test_areas_must_be_a_list_and_a_done_story_keeps_its_own(self):
        t = self.tree(**{self.S2: self.story2("areas: catalog\n"),
                         "spry__plan__M-1-m__E-1-e__F-1-f__S-1-s__README.md":
                             story("S-1").replace("audience: 3\n", "audience: 3\nareas: [gone]\n", 1)})
        problems = t.problems()
        self.assertProblem(problems, "`areas` must be a list")
        self.assertFalse(any("`gone`" in p for p in problems), "S-1 is done: its pages may have been renamed since")

    def test_critical_names_criteria_the_story_has_and_has_not_struck(self):
        t = self.tree(**{self.S2: self.story2("critical: [AC-1, AC-2, AC-9]\n")})
        problems = t.problems()
        self.assertProblem(problems, "`critical` names AC-9, which S-2 does not have")
        self.assertProblem(problems, "`critical` names AC-2, which is struck through")
        self.assertFalse(any("AC-1," in p or "names AC-1" in p for p in problems), problems)

    def test_critical_is_for_stories(self):
        t = self.tree(**{"spry__plan__M-1-m__E-1-e__F-1-f__README.md":
                             item("F-1", extra="critical: [AC-1]\n")})
        self.assertProblem(t.problems(), "`critical` names a story's acceptance criteria, and F-1 is a feature")

    def test_critical_names_the_criterion_alone_and_must_be_a_list(self):
        t = self.tree(**{self.S2: self.story2("critical: [S-2/AC-1]\n")})
        self.assertProblem(t.problems(), "`critical` names S-2/AC-1 — name the story's own criterion as `AC-n`")
        t = self.tree(**{self.S2: self.story2("critical: AC-1\n")})
        self.assertProblem(t.problems(), "`critical` must be a list")

    def test_a_dropped_story_is_not_checked(self):
        t = self.tree(**{self.S2: self.story2("areas: [nowhere]\ncritical: [AC-9]\n").replace("state: ready", "state: dropped")})
        self.assertEqual([p for p in t.problems() if "`areas`" in p or "`critical`" in p], [])

    def test_a_convention_split_into_a_folder_keeps_its_name(self):
        t = self.tree(**{self.S2: self.story2("areas: [catalog]\n"),
                         "spry__knowledge__conventions__catalog__INDEX.md": "# Catalog\n",
                         "spry__knowledge__conventions__catalog__loans.md": self.PAGE})
        self.assertEqual([p for p in t.problems() if "`areas`" in p], [])

    def test_a_spec_with_good_keys_is_clean(self):
        t = self.tree(**{self.S2: self.story2("blocked_by: [S-1]\nareas: [catalog]\ncritical: [AC-1]\n"),
                         "spry__knowledge__conventions__catalog.md": self.PAGE})
        self.assertEqual([p for p in t.problems() if "S-2" in p or "catalog" in p], [])


class EstimateLines(Base):
    """CH-215: a slice's `estimate_lines` is a whole number, set once at /spry:slice."""

    def with_estimate(self, value, state="closed"):
        return slice_("SL-1", state=state).replace("covers: [AC-1]\n", f"covers: [AC-1]\nestimate_lines: {value}\n")

    def test_a_whole_number_or_nothing_and_only_on_a_slice(self):
        for value in ("450", "", "<code lines its steps summed to>"):
            self.assertEqual([p for p in self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): self.with_estimate(value)}).problems()
                              if "estimate_lines" in p], [], value)
        self.assertProblem(self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): self.with_estimate("about 400")}).problems(),
                           "`estimate_lines: about 400` is not a whole number")
        story_with = story("S-1").replace("audience: 3\n", "audience: 3\nestimate_lines: 300\n")
        self.assertProblem(self.tree(**{f"{S}/README.md".replace("/", "__"): story_with}).problems(),
                           "`estimate_lines` is for slices only")

    def test_a_branch_may_not_change_the_estimate_of_a_slice_it_builds(self):
        key = f"{S}/SL-1-a.md".replace("/", "__")
        t = self.tree(**{key: self.with_estimate(400, "open"), f"{S}/SL-2-b.md".replace("/", "__"): slice_("SL-2", state="open"),
                         f"{S}/SL-3-c.md".replace("/", "__"): slice_("SL-3", state="planned")
                         .replace("covers: [AC-1]\n", "covers: [AC-1]\nestimate_lines: 300\n")})
        new_here = os.path.join(t.root, S, "SL-4-d.md")
        run = git_repo(t.root)
        run("checkout", "-qb", "sl-1")
        edits = {"SL-1-a.md": ("estimate_lines: 400", "estimate_lines: 900"),
                 "SL-2-b.md": ("covers: [AC-1]\n", "covers: [AC-1]\nestimate_lines: 200\n"),
                 "SL-3-c.md": ("estimate_lines: 300", "estimate_lines: 600")}
        for name, (old, new) in edits.items():
            path = os.path.join(t.root, S, name)
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text.replace(old, new))
        with open(new_here, "w", encoding="utf-8") as handle:   # a slice file made on the branch has no fork to compare
            handle.write(slice_("SL-4", state="open").replace("covers: [AC-1]\n", "covers: [AC-1]\nestimate_lines: 500\n"))
        run("add", "-A")
        run("commit", "-qm", "edit")
        p = t.project()
        spry.estimate_changes(p, "main")
        said = sorted(str(x) for x in p.problems if "estimate_lines" in str(x))
        self.assertEqual(len(said), 2, said)
        self.assertIn("SL-1-a.md:1: error: `estimate_lines` changed from 400 to 900 since main — it is set once", said[0])
        self.assertIn("SL-2-b.md:1: error: `estimate_lines` changed from nothing to 200 since main", said[1],
                      "an estimate first written once the slice is being built is a change too")


if __name__ == "__main__":
    unittest.main()
