# ---------------------------------------------------------------- stack modules

# Core holds what is true for every stack, and what two stacks share. A stack module
# (`src/spry/stacks/<name>/stack.py`) holds what is true of one ecosystem's tools — its test runners,
# linters, package managers and drivers — and adds itself here once. `joined.py` joins every
# module's rows into the tables core reads, in module order: core's generic rows, then `ts`, `py`,
# `go`, `rust`, `ruby`, then (in GATE_RULES alone) every module's `check_rules_last`. Every module is
# always on; anything that ever picks a module picks it per runner, never per project (DESIGN §19).
STACK_FIELDS = {
    "markers": (), "skip_dirs": (), "test_files": (), "expect_files": (), "failed": (), "broken": (),
    "failing_file": (), "ran_file": (), "passed_line": (), "check_rules": (), "check_rules_last": (), "skip_lines": (),
    "not_run": (), "assertions": (), "name_format": (), "share": (), "worktree_env": {}, "pace": {},
    "suppressions": (), "reasoned": (), "floor_files": (), "public_lines": (), "dependencies": None,
    "files": {}, "drivers": {}, "warm": {}, "hints": {}, "summaries": (), "incomplete": (), "no_tests": (),
    "borrow": None, "parallel_blocker": None, "package_dirs": None, "task_runs": None, "retry_blocker": None, "single_run": None,
    "summary_short": None, "failing_names": None, "load_split": None, "runner_warning": None,
}
STACK_PACE = ("runners", "package_heads", "strip_heads", "test_heads", "package_test", "fast_tools", "package_fast")


class StackModule:
    """One stack's rows and hooks. `name`, `title` and `words` (the words that name its tools, which
    core never uses) are required; every field of STACK_FIELDS is optional."""

    def __init__(self, name: str, title: str, words: tuple, **fields):
        stray = sorted(set(fields) - set(STACK_FIELDS))
        if stray:
            raise TypeError(f"stack module {name}: no field {', '.join(stray)}")
        self.name, self.title, self.words = name, title, tuple(words)
        for field, empty in STACK_FIELDS.items():
            setattr(self, field, fields.get(field, empty))


STACK_MODULES: list = []
