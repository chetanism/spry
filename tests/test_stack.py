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


def top_level(pattern: str) -> list:
    """A regex's top-level alternatives, as written."""
    parts, depth, buf, i = [], 0, "", 0
    while i < len(pattern):
        c = pattern[i]
        if c == "\\":
            buf += pattern[i:i + 2]; i += 2; continue
        if c == "[":
            j = i + 1 + (pattern[i + 1] == "^")
            j = pattern.index("]", j + (pattern[j] == "]"))
            buf += pattern[i:j + 1]; i = j + 1; continue
        depth += {"(": 1, ")": -1}.get(c, 0)
        if c == "|" and depth == 0:
            parts.append(buf); buf = ""
        else:
            buf += c
        i += 1
    return parts + [buf]


class Tables(unittest.TestCase):
    def test_the_fixture_is_what_the_tool_compiles(self):
        for name, table in TABLES["tables"].items():
            rows, current = fixture_rows(name), getattr(spry, name)
            with self.subTest(name):
                if name in ONE_REGEX:
                    pattern = current.pattern[2:-2] if table.get("whole") else current.pattern
                    self.assertEqual(sorted(top_level(pattern)), sorted(rows))
                    if table["order"]:
                        self.assertEqual(top_level(pattern), rows)
                elif name == "FAILED_PATTERNS":
                    self.assertEqual(sorted(current), sorted(TABLES["LINE_PREFIX"] + r for r in rows))
                elif name in ("FAILING_FILE", "RAN_FILE", "GATE_RULES"):
                    self.assertEqual([p.pattern for p in current], rows)
                elif table["order"]:
                    self.assertEqual(list(current), rows)
                else:
                    self.assertEqual(sorted(current), sorted(rows))
        self.assertEqual(spry.WORKTREE_ENV, TABLES["WORKTREE_ENV"])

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


class WarmImports(unittest.TestCase):
    def test_imported_sources_finds_what_it_found(self):
        t = Tree({"src/a.ts": "x", "src/a.mts": "x", "src/b/index.ts": "x", "src/c.js": "x",
                  "src/use.test.ts": "import a from './a.js'\nimport m from './a.mjs'\nimport b from './b'\n"
                                      "import c from './c'\nimport n from 'node:fs'\n"})
        self.addCleanup(rmtree, t.root, True)
        project = unittest.mock.Mock(root=t.root)
        # `./a.mjs` strips three characters to the stem `a.`, so it never finds `a.mts`: kept as it is
        self.assertEqual(spry.imported_sources(project, "src/use.test.ts"), ["src/a.ts", "src/b/index.ts", "src/c.js"])


if __name__ == "__main__":
    unittest.main()
