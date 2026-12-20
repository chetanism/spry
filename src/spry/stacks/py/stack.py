# ---------------------------------------------------------------- stack: Python

def py_dependencies(name: str, text: str):
    """The packages a `pyproject.toml` or a `requirements*.txt` names; None for any other file. Read
    by pattern, as Python 3.10 has no TOML reader."""
    lead = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9_.-]*)")
    if re.fullmatch(r"requirements[\w.-]*\.txt", name):
        return {m.group(1).lower() for line in text.split("\n") if not line.strip().startswith(("#", "-"))
                for m in [lead.match(line)] if m}
    if name != "pyproject.toml":
        return None
    out, section = set(), ""
    for array in re.findall(r"(?m)^\s*[\w-]*dependencies\s*=\s*\[(.*?)\]", text, re.S):
        out |= {m.group(1).lower() for q in re.findall(r"[\"']([^\"']+)[\"']", array) for m in [lead.match(q)] if m}
    for line in text.split("\n"):
        head = re.match(r"^\s*\[([^]]+)\]", line)
        if head:
            section = head.group(1)
        elif re.match(r"tool\.poetry\.(?:[\w.-]+\.)?dependencies$", section):
            found = re.match(r"^\s*([A-Za-z0-9][A-Za-z0-9_.-]*)\s*=", line)
            if found and found.group(1).lower() != "python":
                out.add(found.group(1).lower())
    return out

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
    passed_line=(r"\bPASSED\b", r"^[^\s:]+\.py\s+\.+(?:\s+\[\s*\d+%\])?\s*$"),
    # ruff and flake8 (`a.py:1:1: F401`, `F401 [*] …`), mypy (`error: … [arg-type]`)
    check_rules=(r":\d+:\d+:\s+([A-Z]{1,4}\d{2,4})\b",
                 r"^([A-Z]{1,4}\d{2,4})\s+(?:\[\*\]\s+)?\S",
                 r"\berror:.*\[([a-z][a-z0-9-]+)\]\s*$"),
    skip_lines=(r"@pytest\.mark\.(?:skip|xfail)", r"@unittest\.skip", r"\bpytest\.skip\("),
    suppressions=(r"#\s*noqa\b", r"#\s*type:\s*ignore\b", r"#\s*pragma:\s*no\s*cover\b", r"#\s*pylint:\s*disable\b",
                  r"#\s*(?:mypy|pyright):\s*ignore\b"),
    reasoned=(r"#\s*noqa:\s*[A-Z]+\d+", r"#\s*type:\s*ignore\[[\w-]+", r"#\s*pylint:\s*disable=[\w-]+",
              r"#\s*pyright:\s*ignore\[[\w-]+"),
    floor_files=(r"pyproject\.toml", r"setup\.cfg", r"\.coveragerc", r"mypy\.ini", r"\.?ruff\.toml", r"\.flake8",
                 r"tox\.ini", r"pytest\.ini"),
    dependencies=lambda name, text: py_dependencies(name, text),
    not_run=(r"@pytest\.mark\.(?:skip|xfail)\b", r"@unittest\.skip"),
    share=(".venv", "venv"),
    pace={"runners": ("pytest",), "fast_tools": ("ruff", "mypy")},
    hints={"list": ("pytest --collect-only -q {files}",)},
))
