# ---------------------------------------------------------------- stack: Go

def go_dependencies(name: str, text: str):
    """The modules a `go.mod` requires; None for any other file."""
    if name != "go.mod":
        return None
    return set(re.findall(r"(?m)^\s*(?:require\s+)?([\w.~-]+\.[\w./~-]+)\s+v\d", text))

STACK_MODULES.append(StackModule(
    "go", "Go",
    words=("go test", "go.mod"),
    markers=("go.mod",),
    failed=(r"\s*--- FAIL: ",),
    passed_line=(r"^\s*--- PASS: ", r"^ok\s+\S"),
    skip_lines=(r"\bt\.Skip\w*\(",),
    suppressions=(r"//\s*nolint\b", r"//\s*lint:ignore\b"),
    reasoned=(r"//\s*nolint:[\w,-]+", r"//\s*lint:ignore\s+\w+"),
    floor_files=(r"\.golangci\.(?:ya?ml|toml|json)",),
    public_lines=(r"^func\s+(?:\([^)]*\)\s*)?([A-Z]\w*)", r"^type\s+([A-Z]\w*)"),
    dependencies=lambda name, text: go_dependencies(name, text),
    not_run=(r"\bt\.Skip\(",),
    assertions=(r"\bt\.(?:Error|Errorf|Fatal|Fatalf|Fail)\b", r"\brequire\.\w+\("),   # testing, testify's require
    pace={"test_heads": ("go",)},
))
