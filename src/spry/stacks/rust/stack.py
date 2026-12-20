# ---------------------------------------------------------------- stack: Rust

def rust_dependencies(name: str, text: str):
    """The crates a `Cargo.toml` depends on, every kind; None for any other file."""
    if name != "Cargo.toml":
        return None
    out, section = set(), ""
    for line in text.split("\n"):
        head = re.match(r"^\s*\[([^]]+)\]", line)
        if head:
            section = head.group(1).strip()
            table = re.match(r"(?:.+\.)?(?:dev-|build-)?dependencies\.([\w-]+)$", section)
            if table:
                out.add(table.group(1))
        elif re.match(r"(?:.+\.)?(?:dev-|build-)?dependencies$", section):
            found = re.match(r"^\s*([\w-]+)\s*=", line)
            if found:
                out.add(found.group(1))
    return out

STACK_MODULES.append(StackModule(
    "rust", "Rust",
    words=("cargo", "Cargo.toml"),
    markers=("Cargo.toml",),
    suppressions=(r"#!?\[allow\(", r"#\[cfg_attr\([^]]*\ballow\("),
    reasoned=(r"#\[allow\(", r"#!\[allow\([^]]*\breason\s*=\s*\""),   # an item's lint named; a crate's needs a reason
    floor_files=(r"\.?clippy\.toml", r"tarpaulin\.toml"),
    public_lines=(r"^\s*pub\s+(?:async\s+)?(?:unsafe\s+)?(?:fn|struct|enum|trait|type|const|static)\s+(\w+)",),
    dependencies=lambda name, text: rust_dependencies(name, text),
    failed=(r"test result: FAILED\.",),
    passed_line=(r"\.\.\. ok$",),
    pace={"test_heads": ("cargo",)},
))
