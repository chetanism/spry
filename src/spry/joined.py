# ---------------------------------------------------------------- joined: the tables core reads

# Every table below is core's generic rows, then each stack module's in module order (stack.py).
# STACK_ROWS keeps the rows each table was joined from, for tests/test_stack.py.
STACK_ROWS: dict = {}


def stack_rows(table: str, field: str, generic=()) -> list:
    rows = list(generic) + [row for m in STACK_MODULES for row in getattr(m, field)]
    STACK_ROWS[table] = rows
    return rows


def stack_regex(table: str, field: str, generic=(), whole=False):
    """One regex: each row in a group of its own, its anchors kept inside it."""
    joined = "|".join("(?:" + row + ")" for row in stack_rows(table, field, generic))
    return re.compile("^(?:" + joined + ")$" if whole else joined)


def stack_pace(field: str) -> tuple:
    words = tuple(word for m in STACK_MODULES for word in m.pace.get(field, ()))
    STACK_ROWS["PACE_" + field.upper()] = list(words)
    return words


# A test file by its name alone. Anything else `tests.match` takes — a conftest, a Go `_test.go`
# helper its package shares unnamed — may feed tests that never mention it.
TEST_FILE_NAME = stack_regex("TEST_FILE_NAME", "test_files", whole=True)
EXPECT_FILE_NAME = stack_regex("EXPECT_FILE_NAME", "expect_files", (r".+_test\.[^./]+",), whole=True)  # a helper or fixture runs no test
SKIP_DIRS = set(stack_rows("SKIP_DIRS", "skip_dirs", (".git", ".spry", "dist", "build", "coverage", ".idea", "target")))
PACKAGE_MARKERS = tuple(stack_rows("PACKAGE_MARKERS", "markers", ("pom.xml", "build.gradle")))
# A citation on one of these lines proves nothing: the test is skipped or not written yet.
NOT_RUN = stack_regex("NOT_RUN", "not_run")
# What a test asserts with — a line holding one, removed or changed, may have loosened the test.
ASSERTION_LINE = stack_regex("ASSERTION_LINE", "assertions", (r"\bassert\w*\b", r"\.should\b"))
# A test switched off: a line added with one of these runs nothing.
SKIP_LINE = stack_regex("SKIP_LINE", "skip_lines")
# The floor guard (CH-183): a comment that switches a checker off, added, is a lowered floor …
SUPPRESSION_LINE = stack_regex("SUPPRESSION_LINE", "suppressions")
# … unless it names its rule and says why — where the tool has no way to say why, names its code.
REASONED_LINE = stack_regex("REASONED_LINE", "reasoned")
# … and so is a threshold lowered in one of these files, by name.
FLOOR_FILE = stack_regex("FLOOR_FILE", "floor_files", whole=True)
# Light (CH-186): a public declaration, its name in the first group.
PUBLIC_LINE = stack_regex("PUBLIC_LINE", "public_lines")
NAME_FORMAT = stack_regex("NAME_FORMAT", "name_format")

# What a runner prints when a test failed — not when it broke before any test could (no database,
# a port in use, an import error, a package manager refusing to run). A runner's `failed` replaces
# these. A line may carry a task runner's `api:test: ` or docker compose's `api-1  | ` in front.
LINE_PREFIX = r"^(?:[\w@./-]+:[\w:-]+: |[\w.-]+\s+\| )?"
FAILED_PATTERNS = tuple(LINE_PREFIX + p for p in stack_rows("FAILED_PATTERNS", "failed"))
# Output that says the run broke, whatever else it reports.
BROKEN_PATTERNS = tuple(stack_rows("BROKEN_PATTERNS", "broken"))
# A failed test's file, as the runner prints it (`FAIL [project|\|project\|] path`, `FAILED path::test`).
# A path that names no test file is dropped when `gate --failed` looks for it in the project.
FAILING_FILE = tuple(re.compile(p) for p in stack_rows(
    "FAILING_FILE", "failing_file", (r"\bFAIL(?:ED)?\s+(?:\|[^|\s]+\|\s+|[\w.-]+\s+)?([^\s:>|]+\.[A-Za-z]{1,5})(?=[\s>:]|$)",)))
# A test file the runner ran, passed or failed, as it printed it, with its seconds when it printed them.
RAN_FILE = tuple(re.compile(p) for p in stack_rows("RAN_FILE", "ran_file"))
# A line for a test or a file that passed: a timeout's words on it are a name, not a timeout.
PASSED_LINE = stack_regex("PASSED_LINE", "passed_line")
# A task runner's `@pulse/ui:test: ` in front of a line: the package, then the task.
TASK_LINE = re.compile(r"^([\w@./-]+):([\w:-]+): ")
# What a red run prints once, counting the test files that failed (group 1) — what proves the run
# finished, so rerunning only the files it names reruns all that failed (`tests.retry_files`).
SUMMARIES = tuple(re.compile(p) for p in stack_rows("SUMMARIES", "summaries"))
# What says a run did not finish, or failed outside any test file.
INCOMPLETE = stack_regex("INCOMPLETE", "incomplete")
# What a run that ran no test prints, though it may pass.
NO_TESTS = stack_regex("NO_TESTS", "no_tests")
# The rule a failed check names on a line of its output — what `pace` counts red gates by (§17). The
# first pattern a line matches is its rule: every module's precise rows, then its catch-all ones.
GATE_RULES = tuple(re.compile(p) for p in stack_rows("GATE_RULES", "check_rules") + stack_rows("GATE_RULES_LAST", "check_rules_last"))
STACK_ROWS["GATE_RULES"] = [p.pattern for p in GATE_RULES]
DEFAULT_SHARE = tuple(stack_rows("DEFAULT_SHARE", "share"))
WORKTREE_ENV = {k: v for m in STACK_MODULES for k, v in m.worktree_env.items()}

PACE_RUNNERS = set(stack_pace("runners"))
PACE_PACKAGE_HEADS = stack_pace("package_heads")
PACE_STRIP_HEADS = stack_pace("strip_heads")
PACE_TEST_HEADS = stack_pace("test_heads")
PACE_PACKAGE_TEST = stack_pace("package_test")
PACE_FAST_TOOLS = stack_pace("fast_tools")
PACE_PACKAGE_FAST = stack_pace("package_fast")

WARM_IMPORT_EXTENSIONS = tuple(ext for m in STACK_MODULES for ext in m.warm.get("extensions", ()))
WARM_NO_BREAKER = tuple(ext for m in STACK_MODULES for ext in m.warm.get("no_breaker", ()))
WARM_IMPORT_STRIP = tuple(tuple(m.warm["strip"]) for m in STACK_MODULES if m.warm.get("strip"))
STACK_ROWS["WARM_IMPORT_EXTENSIONS"], STACK_ROWS["WARM_NO_BREAKER"] = list(WARM_IMPORT_EXTENSIONS), list(WARM_NO_BREAKER)

# Example commands a message gives, by kind: `related`, `list`.
STACK_HINTS = {kind: [h for m in STACK_MODULES for h in m.hints.get(kind, ())] for kind in ("related", "list", "imports")}
# The warm driver `{driver}` names: the one any module marks `default`.
STACK_DRIVER = next((m.files[d["file"]] for m in STACK_MODULES for d in m.drivers.values() if d.get("default")), "")


def load_split(output: str) -> dict:
    """{package, or "" for a run no task runner prefixed: [load seconds, testing seconds]} — what a test
    run spent loading code against what it spent testing (CH-219), from each stack's reading of its
    runners' summaries; empty when no stack reads one. A cache replay of an old run counts for nothing."""
    out: dict = {}
    text = ANSI.sub("", output)
    for m in STACK_MODULES:
        for package, (load, tests) in (m.load_split(text) if m.load_split else {}).items():
            cell = out.setdefault(package, [0.0, 0.0])
            cell[0], cell[1] = round(cell[0] + load, 1), round(cell[1] + tests, 1)
    return out
