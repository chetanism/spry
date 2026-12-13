# ---------------------------------------------------------------- stack: Rust

STACK_MODULES.append(StackModule(
    "rust", "Rust",
    words=("cargo", "Cargo.toml"),
    markers=("Cargo.toml",),
    failed=(r"test result: FAILED\.",),
    pace={"test_heads": ("cargo",)},
))
