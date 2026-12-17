"""Stack modules (CH-171): what spry knows of each stack's tools, joined into the tables core reads,
must be exactly what 0.121.1 read. `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403

FIXTURES = os.path.join(HERE, "fixtures")
TABLES = json.load(open(os.path.join(FIXTURES, "stack-tables.json"), encoding="utf-8"))
ORDER = ["core", "ts", "py", "go", "rust", "ruby", "ts last"]
ONE_REGEX = ("TEST_FILE_NAME", "EXPECT_FILE_NAME", "ASSERTION_LINE", "SKIP_LINE", "NOT_RUN", "NAME_FORMAT")


def fixture_rows(name: str) -> list:
    rows = TABLES["tables"][name]["rows"]
    return [r for m in ORDER for r in rows.get(m, [])]


class Tables(unittest.TestCase):
    def test_every_table_joins_the_rows_0_121_1_read(self):
        for name, table in TABLES["tables"].items():
            rows, joined = fixture_rows(name), spry.STACK_ROWS[name]
            with self.subTest(name):
                if table["order"]:
                    self.assertEqual(joined, rows)
                else:
                    self.assertEqual(sorted(joined), sorted(rows))
                    self.assertEqual(len(joined), len(set(joined)), "no row is copied into two modules")
        self.assertEqual(spry.LINE_PREFIX, TABLES["LINE_PREFIX"])
        self.assertEqual(spry.WORKTREE_ENV, TABLES["WORKTREE_ENV"])
        self.assertEqual({k: v for k, v in spry.STACK_HINTS.items() if k != "imports"}, TABLES["hints"])
        self.assertEqual(spry.STACK_HINTS["imports"], ["npx vitest run {file} --experimental.importDurations.print"],
                         "CH-219, after 0.121.1")
        self.assertEqual([list(s) for s in spry.WARM_IMPORT_STRIP], TABLES["WARM_IMPORT_STRIP"])

    def test_pace_sorts_commands_as_0_121_1_did(self):
        cases = {"npx tsc --noEmit": "fast", "ruff check .": "fast", "mypy src": "fast", "go test ./...": "tests",
                 "cargo test": "tests", "yarn lint": "fast", "pnpm typecheck": "fast", "bunx biome check": "tool",
                 "npm run test:unit": "tests", "npx eslint .": "fast", "prettier --check .": "fast", "pnpm e2e": "tests",
                 "npx playwright test": "tests", "jest": "tests", "pytest -q": "tests", "go build": "tool",
                 "cargo build": "tool", "yarn format": "fast", "pnpm check-types": "fast", "npm run falsify": "falsify",
                 "pnpm vitest run a": "tests"}
        self.assertEqual({c: spry.pace_bash_kind(c) for c in cases}, cases)
        self.assertTrue(spry.pace_runs_suite("npx vitest run", ["vitest run"]), "npx is dropped from the head")
        self.assertFalse(spry.pace_runs_suite("pnpm vitest run", ["vitest run"]))

    def test_every_table_is_built_from_its_rows(self):
        for name in ONE_REGEX:
            rows = spry.STACK_ROWS[name]
            joined = "|".join("(?:" + r + ")" for r in rows)
            whole = TABLES["tables"][name].get("whole")
            with self.subTest(name):
                self.assertEqual(getattr(spry, name).pattern, "^(?:" + joined + ")$" if whole else joined)
                self.assertEqual(getattr(spry, name).flags, re.UNICODE)
        self.assertEqual(spry.FAILED_PATTERNS, tuple(spry.LINE_PREFIX + r for r in spry.STACK_ROWS["FAILED_PATTERNS"]))
        self.assertEqual(spry.BROKEN_PATTERNS, tuple(spry.STACK_ROWS["BROKEN_PATTERNS"]))
        for name in ("FAILING_FILE", "RAN_FILE", "GATE_RULES"):
            with self.subTest(name):
                self.assertEqual([p.pattern for p in getattr(spry, name)], spry.STACK_ROWS[name])
                self.assertTrue(all(p.flags == re.UNICODE for p in getattr(spry, name)))
        self.assertEqual(spry.SKIP_DIRS, set(spry.STACK_ROWS["SKIP_DIRS"]))
        self.assertEqual(spry.PACKAGE_MARKERS, tuple(spry.STACK_ROWS["PACKAGE_MARKERS"]))
        self.assertEqual(spry.DEFAULT_SHARE, tuple(spry.STACK_ROWS["DEFAULT_SHARE"]))

    def test_a_one_regex_table_matches_what_it_matched(self):
        cases = {"TEST_FILE_NAME": ["a.test.ts", "test_a.py", "a_test.py", "a.spec.js", "!a_test.go", "!helper.ts"],
                 "EXPECT_FILE_NAME": ["a_test.go", "a.test.tsx", "test_x.py", "!conftest.py"],
                 "ASSERTION_LINE": ["  expect(x).toBe(1)", "    .not.toHaveBeenCalled()", "assert x", "x.should.equal(1)",
                                    "t.Fatalf(\"x\")", "require.Equal(t, 1, x)", "!const y = 1"],
                 "SKIP_LINE": ["it.skip('x', () => {})", "xit('x')", "@pytest.mark.skip", "@unittest.skip('x')",
                               "t.SkipNow()", "pytest.skip('x')", "!it('x')"],
                 "NOT_RUN": ["context.skip", "xdescribe('x')", "@pytest.mark.xfail", "t.Skip(", "!t.SkipNow()"]}
        for name, lines in cases.items():
            for line in lines:
                with self.subTest(name=name, line=line):
                    method = "match" if name.endswith("FILE_NAME") else "search"
                    self.assertEqual(bool(getattr(getattr(spry, name), method)(line.lstrip("!"))), not line.startswith("!"))
        self.assertEqual(spry.NAME_FORMAT.split("adds %s to $a.b — 100%%"), ["adds ", " to ", " — 100", ""])

    def test_every_check_rule_line_names_the_rule_it_named(self):
        with open(os.path.join(FIXTURES, "gate-rules.txt"), encoding="utf-8") as f:
            cases = [line.rstrip("\n").split("\t") for line in f if not line.startswith("#")]
        for line, rule in cases:
            with self.subTest(line):
                found = spry.gate_rules(line)
                self.assertEqual(next(iter(found)) if found else "-", rule)

    def test_a_mixed_stack_output_gives_every_file_in_order(self):
        output = ("FAIL  src/a.test.ts > lends a book\n ✓ src/b.test.ts (3 tests) 120ms\n"
                  " ❯ src/c.test.ts (2 tests | 1 failed) 1.2s\nPASS lib/d.test.js (5.1 s)\n"
                  "tests/test_e.py ..F.  [ 50%]\ntests/test_f.py::test_x PASSED\nPASSED tests/test_g.py::test_y\n"
                  "FAILED tests/test_e.py::test_z - assert 1 == 2\nERROR tests/test_h.py\n")
        self.assertEqual(spry.failing_files(output), ["src/a.test.ts", "tests/test_e.py", "tests/test_h.py"])
        self.assertEqual(list(spry.ran_files(output)), ["src/b.test.ts", "src/c.test.ts", "lib/d.test.js",
                                                        "tests/test_e.py", "tests/test_f.py", "tests/test_g.py"])
        self.assertTrue(spry.test_failed({}, "api:test:  Tests  1 failed | 3 passed\n"))
        self.assertTrue(spry.test_failed({}, "===== 1 failed, 3 passed in 0.2s =====\n"))
        self.assertFalse(spry.test_failed({}, "1 failed\nunittest.loader._FailedTest\n"))


sys.path.insert(0, os.path.join(REPO, "src"))
import build  # noqa: E402

CORE = [m for m in build.MODULES if not m.startswith("stacks/")]
JOINED_NAMES = {"FAILED_PATTERNS", "BROKEN_PATTERNS", "FAILING_FILE", "RAN_FILE", "GATE_RULES", "SKIP_LINE", "NOT_RUN",
                "ASSERTION_LINE", "TEST_FILE_NAME", "EXPECT_FILE_NAME", "SKIP_DIRS", "PACKAGE_MARKERS", "NAME_FORMAT",
                "DEFAULT_SHARE", "WORKTREE_ENV", "PACE_RUNNERS", "PACE_PACKAGE_HEADS", "PACE_STRIP_HEADS", "PACE_TEST_HEADS",
                "PACE_PACKAGE_TEST", "PACE_FAST_TOOLS", "PACE_PACKAGE_FAST", "WARM_IMPORT_EXTENSIONS", "WARM_NO_BREAKER",
                "WARM_IMPORT_STRIP", "STACK_HINTS", "STACK_DRIVER", "LINE_PREFIX", "SUMMARIES", "INCOMPLETE", "NO_TESTS", "TASK_LINE"}


def code_tokens(path: str):
    """(line, text) of every name and string in a module, its comments and docstrings left out."""
    import io, tokenize
    prev = None
    with open(path, encoding="utf-8") as f:
        source = f.read()
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        doc = (tok.type == tokenize.STRING and prev in (tokenize.INDENT, tokenize.NEWLINE, tokenize.NL, None)
               and tok.string.lstrip("rbuRBU").startswith(('"""', "'''")))
        if tok.type in (tokenize.STRING, tokenize.NAME) and not doc:
            for n, text in enumerate(tok.string.split("\n"), tok.start[0]):
                yield n, text
        if tok.type not in (tokenize.NL, tokenize.COMMENT):
            prev = tok.type


class CoreNamesNoTool(unittest.TestCase):
    """DESIGN §19: core holds what is true for every stack; what one stack's tools print or need lives
    in its module."""

    def test_no_core_module_names_a_stack_s_tool(self):
        words = [w for m in spry.STACK_MODULES for w in m.words]
        found = []
        for module in CORE:
            path = os.path.join(REPO, "src", "spry", module + ".py")
            for n, text in code_tokens(path):
                hit = next((w for w in words if re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", text, re.I)), None)
                if hit:
                    found.append(f"{module}.py:{n}: {hit}")
        self.assertEqual(found, [], "move it to the stack module whose word it is")

    def test_the_joined_tables_are_assigned_in_joined_py_alone(self):
        import ast
        found = []
        for module in CORE:
            if module == "joined":
                continue
            with open(os.path.join(REPO, "src", "spry", module + ".py"), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for node in tree.body:
                targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
                found += [f"{module}.py: {n.id}" for t in targets for n in ast.walk(t)
                          if isinstance(n, ast.Name) and n.id in JOINED_NAMES]
        self.assertEqual(found, [])

    def test_one_driver_is_the_default_and_it_is_its_file(self):
        defaults = [(m.name, d["file"]) for m in spry.STACK_MODULES for d in m.drivers.values() if d.get("default")]
        self.assertEqual(defaults, [("ts", "vitest-driver.mjs")])
        with open(os.path.join(REPO, "src", "spry", "stacks", "ts", "vitest-driver.mjs"), encoding="utf-8") as f:
            self.assertEqual(spry.STACK_DRIVER, f.read())

    def test_each_driver_file_is_javascript_node_reads(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not on PATH")
        for m in spry.STACK_MODULES:
            for name in (f for f in m.files if f.endswith(".mjs")):
                with self.subTest(name):
                    path = os.path.join(REPO, "src", "spry", "stacks", m.name, name)
                    done = subprocess.run([node, "--check", path], capture_output=True, text=True)
                    self.assertEqual(done.returncode, 0, done.stderr)

    def test_a_stack_module_s_names_carry_its_prefix(self):
        text = ("import json\nfrom os import path as p\nTS_OK = 1\nfor loop in []:\n    pass\nif True:\n    bad = 2\n"
                "def ts_fine(a):\n    inner = [x for x in a]\n    return inner\nwith open('f') as handle:\n    pass\n"
                "STACK_MODULES[0] = 1\nasync def stray():\n    pass\n")
        self.assertEqual(build.stray_names("ts", text), ["json", "p", "loop", "bad", "handle", "stray"])

    def test_the_ts_hooks_handle_pnpm_and_nothing_else(self):
        root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(rmtree, root, True)
        project = unittest.mock.Mock(root=root)
        os.makedirs(os.path.join(root, "apps", "api", "node_modules"))
        source, link = os.path.join(root, "apps", "api", "node_modules"), os.path.join(root, "w", "apps", "api", "node_modules")
        self.assertFalse(spry.ts_borrow(project, source, link, "apps/api/node_modules"), "no .pnpm: linked as usual")
        os.makedirs(os.path.join(root, "node_modules", ".pnpm"))
        self.assertFalse(spry.ts_borrow(project, os.path.join(root, "node_modules"), link, "node_modules"), "the root store is linked")
        self.assertTrue(spry.ts_borrow(project, source, link, "apps/api/node_modules"))
        self.assertTrue(os.path.isdir(link) and not os.path.islink(link), "a nested node_modules is copied")
        with unittest.mock.patch.object(spry, "shared_paths", lambda _p: ["node_modules", "apps/api/node_modules"]):
            with unittest.mock.patch.object(spry, "WINDOWS", True):
                self.assertIn("pnpm's package links", spry.ts_parallel_blocker(project, []))
            with unittest.mock.patch.object(spry, "WINDOWS", False):
                self.assertEqual(spry.ts_parallel_blocker(project, []), "")

    def test_core_asks_every_module_s_hook(self):
        calls = []
        module = spry.StackModule("zz", "Z", ("zz",), borrow=lambda *a: calls.append("borrow") or True,
                                  parallel_blocker=lambda *a: calls.append("blocker") or "zz says no")
        project = unittest.mock.Mock(root="/nowhere")
        with unittest.mock.patch.object(spry, "STACK_MODULES", spry.STACK_MODULES + [module]), \
                unittest.mock.patch.object(spry, "git", lambda *a: subprocess.CompletedProcess([], 0, "", "")):
            spry.borrow(project, "/a/node_modules", "/b/node_modules", "node_modules")
            self.assertEqual(spry.parallel_blocker(project, []), "zz says no")
        self.assertEqual(calls, ["borrow", "blocker"])

    def test_every_stack_module_names_its_words_and_no_stray_field(self):
        self.assertEqual([m.name for m in spry.STACK_MODULES], ["ts", "py", "go", "rust", "ruby"])
        self.assertTrue(all(m.words and m.title for m in spry.STACK_MODULES))
        with self.assertRaises(TypeError):
            spry.StackModule("x", "X", ("x",), ruls=())


class WarmImports(unittest.TestCase):
    def test_imported_sources_finds_what_it_found(self):
        t = Tree({"src/a.ts": "x", "src/a.mts": "x", "src/b/index.ts": "x", "src/c.js": "x",
                  "src/use.test.ts": "import a from './a.js'\nimport m from './a.mjs'\nimport b from './b'\n"
                                      "import c from './c'\nimport n from 'node:fs'\n"})
        self.addCleanup(rmtree, t.root, True)
        project = unittest.mock.Mock(root=t.root)
        # `./a.mjs` strips three characters to the stem `a.`, so it never finds `a.mts`: kept as it is
        self.assertEqual(spry.imported_sources(project, "src/use.test.ts"), ["src/a.ts", "src/b/index.ts", "src/c.js"])



class IsolateWarning(unittest.TestCase):
    """CH-220: a falsify runner over a package on `isolate: false` must say `--isolate` in every command."""

    def test_a_shared_object_with_isolate_false_is_followed_one_import(self):
        root = tempfile.mkdtemp()
        self.addCleanup(rmtree, root)
        files = {"package.json": '{"name": "root"}',
                 "vitest.shared.ts": "export const unitConfig = {};\nexport const shareModules = { pool: 'threads', isolate: false } as const;\n",
                 "apps/api/package.json": '{"name": "@p/api"}',
                 "apps/api/vitest.config.ts": "import { shareModules, unitConfig } from '../../vitest.shared.ts';\n"
                                              "export default mergeConfig(unitConfig, { test: shareModules });\n",
                 "apps/api/vitest.integration.config.ts": "import { unitConfig } from '../../vitest.shared.ts';\nexport default unitConfig;\n"}
        for rel, text in files.items():
            os.makedirs(os.path.join(root, os.path.dirname(rel)), exist_ok=True)
            with open(os.path.join(root, rel), "w", encoding="utf-8") as handle:
                handle.write(text)
        os.makedirs(os.path.join(root, "spry"))
        with open(os.path.join(root, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            json.dump({"spry": "0.1.0"}, handle)
        subprocess.run(["git", "init", "-q", root], check=True)
        subprocess.run(["git", "-C", root, "add", "-A"], check=True)
        project = spry.Project(root)
        unit = {"command": "pnpm exec vitest run --bail 1 {files}", "named": "pnpm exec vitest run --isolate {files} -t {names}"}
        said = spry.ts_runner_warning(project, unit)
        self.assertIn("apps/api/vitest.config.ts (`shareModules`, from vitest.shared.ts) sets isolate: false", said)
        self.assertIn("its `command` lacks `--isolate`", said)
        self.assertIn("lack `--isolate`", spry.ts_runner_warning(project, {"command": unit["command"], "named": unit["command"]}))
        self.assertIn("sets isolate: false", spry.ts_runner_warning(project, {"command": "pnpm exec vitest run --isolate=false {files}"}),
                      "--isolate=false shares modules")
        self.assertEqual(spry.ts_runner_warning(project, {**unit, "match": ["packages/web/**/*.test.ts"]}), "",
                         "its match never reaches apps/api")
        self.assertIn("apps/api", spry.ts_runner_warning(project, {**unit, "match": ["apps/**/*.test.ts"]}))
        self.assertEqual(spry.ts_runner_warning(project, {k: v.replace("run ", "run --isolate ") for k, v in unit.items()}), "")
        integration = {"command": "pnpm exec vitest run --config vitest.integration.config.ts {files}"}
        self.assertEqual(spry.ts_runner_warning(project, integration), "", "imports the file, never the object")
        self.assertEqual(spry.ts_runner_warning(project, {"command": "python3 -m unittest {files}"}), "")
        with open(os.path.join(root, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            json.dump({"spry": "0.1.0", "falsify": {"runners": [{"match": ["**/*.test.ts"], **unit}]}}, handle)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            spry.main(["--root", root, "check"])
        self.assertIn("falsify runner 1: apps/api/vitest.config.ts (`shareModules`, from vitest.shared.ts) sets isolate: false",
                      out.getvalue(), "check says it")

class StackTable(unittest.TestCase):
    """site/start/fit.html's table says what each stack module gives, cell by cell (course check F)."""

    # Each column, in the reader's words, and what makes it true of a module.
    COLUMNS = (
        ("Setup profile", lambda m: os.path.exists(os.path.join(REPO, "plugins", "spry", "stacks", f"{m.name}.md"))),
        ("Test failures read", lambda m: bool(m.failed)),
        ("A test-only change runs just its files", lambda m: bool(m.test_files)),
        ("Warm falsify driver", lambda m: bool(m.drivers) and bool(m.warm)),
        ("Lint suppressions guarded", lambda m: bool(m.suppressions)),
        ("Dependencies read", lambda m: m.dependencies is not None),
        ("Its test runs named in pace", lambda m: bool(m.pace)),
        ("Test load split", lambda m: m.load_split is not None),
    )

    def test_every_module_has_a_row_that_agrees(self):
        html = open(os.path.join(REPO, "site", "start", "fit.html")).read()
        table = re.search(r'<table id="stack-capabilities">(.*?)</table>', html, re.S).group(1)
        heads = [re.sub(r"<[^>]+>", "", h) for h in re.findall(r"<th>(.*?)</th>", table.split("</thead>")[0])]
        self.assertEqual(heads[1:], [c for c, _ in self.COLUMNS])
        rows = {k: re.findall(r"<td>(.*?)</td>", r) for k, r in re.findall(r'<tr data-stack="(\w+)">(.*?)</tr>', table)}
        self.assertEqual(sorted(rows), sorted(m.name for m in spry.STACK_MODULES))
        for m in spry.STACK_MODULES:
            self.assertEqual(len(rows[m.name]), len(self.COLUMNS), m.name)
            for (col, has), cell in zip(self.COLUMNS, rows[m.name]):
                with self.subTest(stack=m.name, column=col):
                    self.assertEqual(cell == "yes", has(m))


if __name__ == "__main__":
    unittest.main()
