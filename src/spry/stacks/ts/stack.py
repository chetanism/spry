# ---------------------------------------------------------------- stack: TypeScript / Node

def ts_borrow(project, source: str, link: str, rel: str) -> bool:
    """A pnpm package's own `node_modules` holds relative links to its workspace siblings
    (`../../packages/domain`). Linking the whole folder would resolve those in the main tree, so a
    test would run the unmutated sibling — a false `survived`. Copy its links instead: relative ones
    then resolve inside the worktree. The root `node_modules` (the store) is linked as usual."""
    nested = os.path.basename(source) == "node_modules" and os.path.dirname(rel.replace(os.sep, "/")) != ""
    if nested and os.path.isdir(native(os.path.join(project.root, "node_modules", ".pnpm"))):
        shutil.copytree(source, link, symlinks=True)
        return True
    return False


def ts_parallel_blocker(project, plan: list) -> str:
    if WINDOWS and os.path.isdir(native(os.path.join(project.root, "node_modules", ".pnpm"))) and any(
            os.path.basename(rel) == "node_modules" and os.path.dirname(rel.replace(os.sep, "/"))
            for rel in shared_paths(project)):
        # pnpm links packages with junctions there, which a copy follows: a worktree would test the
        # main tree's unmutated packages — a false `survived`
        return "Windows: pnpm's package links cannot be copied into a worktree safely"
    return ""


STACK_MODULES.append(StackModule(
    "ts", "TypeScript / Node",
    words=("vitest", "jest", "mocha", "ava", "playwright", "pnpm", "npm", "npx", "yarn", "bunx", "turbo", "tsc",
           "eslint", "oxlint", "prettier", "biome", "node_modules"),
    markers=("package.json",),
    skip_dirs=("node_modules", ".turbo", ".next"),
    test_files=(r".+\.(test|spec)\.[^./]+",),
    expect_files=(r".+\.(test|spec)\.[^./]+",),
    failed=(
        r"\s*Tests\s+\d+ failed",               # vitest
        r"Tests:\s+\d+ failed",                 # jest
        r"\s*\d+ failing\b",                    # mocha
        r"(# |ℹ )fail [1-9]",                   # node --test
    ),
    broken=(r'"before (all|each)" hook',),       # a mocha hook that failed before its tests
    # vitest (`✓ path (3 tests) 120ms`, `❯ path (3 tests | 1 failed) 1.2s`), jest (`PASS path (5.1 s)`,
    # the time only when slow). A line that names a test, not a file (`FAIL path > test`), is not a file run.
    ran_file=(r"[✓✔❯×✗↓]\s+(?:\|[^|\s]+\|\s+)?([^\s:>|]+\.[A-Za-z]{1,5})\s+\(\d+ tests?[^)]*\)"
              r"(?:\s+(\d+(?:\.\d+)?)\s*(ms|s)\b)?",
              r"\b(?:PASS|FAIL)\s+(?:[\w@./-]+\s+)??([^\s:>|]+\.[A-Za-z]{1,5})"
              r"(?:\s+\((\d+(?:\.\d+)?)\s*(ms|s)\))?\s*$"),
    # oxlint (`error unicorn(no-array-sort):`, `× eslint(no-var):`), tsc (`error TS2741`), eslint's own
    # report (`3:7  error  …  no-var`); biome (`lint/style/noVar`) matches inside a path too, so it
    # goes after every module's precise rows
    check_rules=(r"(?:\berror|[×✖])\s+([a-z][\w-]*\([\w@/.-]+\))\s*:",
                 r"\berror\s+(TS\d+)\b",
                 r"^\s*\d+:\d+\s+error\s+.*?\s{2,}(@?[a-z][\w@/.-]*)\s*$"),
    check_rules_last=(r"\b(lint/[a-z0-9]+/\w+)\b",),
    skip_lines=(r"\b(?:it|test|describe)\.(?:skip|todo)\s*\(", r"\bx(?:it|describe|test)\s*\("),
    not_run=(r"\b(?:it|test|describe|context)\.(?:skip|todo)\b", r"\bx(?:it|test|describe)\s*\("),
    # a matcher on a line of its own (`.toBe(1)` under `expect(x)`) counts too
    assertions=(r"\bexpect\s*\(", r"^\s*\.(?:not\.|resolves\.|rejects\.)*to[A-Z]\w*\s*\("),
    name_format=(r"%%", r"%[sdifjoOcp#]", r"\$#", r"\$\w+(?:\.\w+)*"),   # a table test's filled-in name
    share=("node_modules",),
    # A worktree borrows the main tree's installed dependencies, which pnpm 11 judges stale and tries to
    # reinstall before any script — a red baseline for every control. The main tree installed them.
    worktree_env={"npm_config_verify_deps_before_run": "false", "pnpm_config_verify_deps_before_run": "false"},
    pace={"runners": ("vitest", "jest", "playwright", "mocha", "ava"),
          "package_heads": ("npx", "pnpm", "npm", "yarn", "bunx"),
          "strip_heads": ("npx",),
          "package_test": ("vitest", "jest", "playwright"),
          "fast_tools": ("tsc", "eslint", "prettier", "biome"),
          "package_fast": ("tsc", "eslint", "prettier")},
    files=TS_FILES,
    drivers={"vitest": {"file": "vitest-driver.mjs", "default": True}},
    warm={"extensions": ("", ".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs", "/index.ts", "/index.tsx", "/index.js"),
          "no_breaker": (".vue", ".svelte", ".mdx", ".astro"),   # a stray line in their outer text may still parse
          "strip": (r"\.[mc]?js$", 3)},                          # `./a.js` names `a.ts` in TS
    hints={"related": ("npx vitest related --run {files}",), "list": ("vitest list {files}",)},
    borrow=ts_borrow,
    parallel_blocker=ts_parallel_blocker,
))
