# ---------------------------------------------------------------- stack: Python

STACK_MODULES.append(StackModule(
    "py", "Python",
    words=("pytest", "unittest", "ruff", "mypy", "flake8", "xdist", "testmon", "venv"),
    markers=("pyproject.toml", "setup.py"),
    skip_dirs=("__pycache__", ".venv", "venv"),
    test_files=(r"test_.+\.py", r".+_test\.py"),
    expect_files=(r"test_.+\.py",),
    failed=(
        r"(=+ )?\d+ failed\b",                  # pytest
        r"FAILED \((failures|errors)=",         # unittest: an exception other than an assert is an error
    ),
    # a test module that would not import, which unittest counts as an error
    broken=(r"unittest\.loader\._FailedTest", r"Failed to import test module"),
    failing_file=(r"\b(?:FAILED|ERROR)\s+([^\s:]+\.py)(?=::|\s|$)",),
    # a collection error stops pytest's whole session; it ran no test of any file
    incomplete=(r"^Interrupted: .* during collection", r"^_* ERROR collecting\b"),
    no_tests=(r"\bno tests ran\b",),   # `ERROR path` for one that would not load
    # `path ....  [ 50%]`, `path::test PASSED`, xdist's `PASSED path::test`
    ran_file=(r"^([^\s:]+\.py)(?:\s+[.sSFExX]+(?:\s+\[\s*\d+%\])?\s*$|::\S+\s+(?:PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b)",
              r"\b(?:PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\s+([^\s:]+\.py)::"),
    # ruff and flake8 (`a.py:1:1: F401`, `F401 [*] …`), mypy (`error: … [arg-type]`)
    check_rules=(r":\d+:\d+:\s+([A-Z]{1,4}\d{2,4})\b",
                 r"^([A-Z]{1,4}\d{2,4})\s+(?:\[\*\]\s+)?\S",
                 r"\berror:.*\[([a-z][a-z0-9-]+)\]\s*$"),
    skip_lines=(r"@pytest\.mark\.(?:skip|xfail)", r"@unittest\.skip", r"\bpytest\.skip\("),
    not_run=(r"@pytest\.mark\.(?:skip|xfail)\b", r"@unittest\.skip"),
    share=(".venv", "venv"),
    pace={"runners": ("pytest",), "fast_tools": ("ruff", "mypy")},
    hints={"list": ("pytest --collect-only -q {files}",)},
))
