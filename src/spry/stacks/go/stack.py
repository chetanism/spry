# ---------------------------------------------------------------- stack: Go

STACK_MODULES.append(StackModule(
    "go", "Go",
    words=("go test", "go.mod"),
    markers=("go.mod",),
    failed=(r"\s*--- FAIL: ",),
    skip_lines=(r"\bt\.Skip\w*\(",),
    not_run=(r"\bt\.Skip\(",),
    assertions=(r"\bt\.(?:Error|Errorf|Fatal|Fatalf|Fail)\b", r"\brequire\.\w+\("),   # testing, testify's require
    pace={"test_heads": ("go",)},
))
