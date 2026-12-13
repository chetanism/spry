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


def ts_package_dirs(project) -> dict:
    """{package name: its folder from the root} for every `package.json` git knows of — what a task
    runner's `@pulse/ui:test: ` prefix names."""
    found = {}
    listed = git(project.root, "ls-files", "--", "package.json", "*/package.json").stdout.split("\n")
    for rel in filter(None, listed):
        if "node_modules/" in rel:
            continue
        try:
            name = json.loads(read(os.path.join(project.root, rel))).get("name")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(name, str) and name:
            found.setdefault(name, os.path.dirname(rel))
    return found


TS_TURBO_HEAD = re.compile(r"^\s*• (?:Packages in scope:|Running \S+ in \d+ packages)")
TS_TURBO_TOTALS = re.compile(r"^\s*Tasks:\s+(\d+) successful, (\d+) total")
TS_TURBO_FAILED = re.compile(r"^\s*Failed:\s+(.+?)\s*$")


def ts_task_runs(lines: list, task_line) -> dict | None:
    """turbo's account of the run: None when it never ran; else whether every task is accounted for
    (successful plus failed equals the total) and the failed tasks as (package, task)."""
    if not any(TS_TURBO_HEAD.search(line) or task_line(line) for line in lines):
        return None
    totals, failed = None, []
    for line in lines:
        if task_line(line):
            continue
        m = TS_TURBO_TOTALS.search(line)
        totals = (int(m.group(1)), int(m.group(2))) if m else totals
        m = TS_TURBO_FAILED.search(line)
        if m:
            failed += [tuple(t.strip().rsplit("#", 1)) for t in m.group(1).split(",") if "#" in t]
    return {"complete": bool(totals) and totals[0] + len(failed) == totals[1], "failed": failed}


TS_SCRIPT_NAMED = re.compile(r"\b(?:pnpm|yarn|npm\s+run|npm)\s+(?:-s\s+|--silent\s+)?(?:run\s+)?([\w:.-]+)")
TS_FILE_RUN = re.compile(r"\b(?:node|tsx|bash|sh)\s+((?:\./)?[\w./-]+\.(?:[mc]?[jt]s|sh))\b")
TS_STRING = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"|`[^`]*`")
TS_MORE_THAN_ONE = re.compile(r"&&|\|\||(?:^|\s)(?:-r|--recursive|--workspaces|--bail)\b")
TS_CODE = (".ts", ".js", ".mjs", ".cjs", ".mts", ".cts")
TS_CONFIG = re.compile(r"^(?:vitest|vite|jest)\.(?:config|workspace)\.[mc]?[jt]s$")
TS_BAIL = re.compile(r"\bbail\s*:(?!\s*(?:0|false)\b)")
TS_IMPORT = re.compile(r"""\bfrom\s+['"](\.\.?/[^'"]+)['"]""")


def ts_scripts(folder: str) -> dict:
    try:
        scripts = json.loads(read(os.path.join(folder, "package.json"))).get("scripts")
    except (OSError, ValueError, AttributeError):
        return {}
    return scripts if isinstance(scripts, dict) else {}


def ts_retry_blocker(project, command: str, failed: list, dirs: dict) -> str:
    """Why a red run may hold a pass that never ran, so rerunning only its failed files would not be
    the whole run: a second pass after `&&`, a run that stops at the first failure (`-r`, `--bail`, a
    config's `bail`). Read where it hides: the command, the root scripts and repository files it
    runs, and — for each task that failed, the only runs that can have stopped early — that
    package's script and its vitest or jest config. Empty when none is found."""
    root, seen, todo = ts_scripts(project.root), set(), [("tests.affected", command, 0)]
    while todo:
        where, text, depth = todo.pop()
        if where.endswith(".sh"):
            return f"{where} is a shell script: spry cannot tell whether it runs one pass"
        code = where.endswith(TS_CODE)
        for part in ([t[1:-1] for t in TS_STRING.findall(text)] if code else [text]):   # in code, only its strings run
            if TS_MORE_THAN_ONE.search(part) or (not code and re.search(r"(?<!\\);", part)):
                return f"{where} runs more than one pass, or stops at the first failure: {part.strip()[:80]}"
            if depth >= 4:
                continue
            for name in TS_SCRIPT_NAMED.findall(part):
                if name in root and "script " + name not in seen:
                    seen.add("script " + name)
                    todo.append(("script " + name, str(root[name]), depth + 1))
            for rel in TS_FILE_RUN.findall(part):
                path = os.path.normpath(os.path.join(project.root, rel))
                if rel not in seen and path.startswith(project.root + os.sep) and os.path.isfile(native(path)):
                    seen.add(rel)
                    todo.append((os.path.relpath(path, project.root).replace(os.sep, "/"), read(path), depth + 1))
    for package, task in failed:
        folder = dirs.get(package)
        if folder is None:
            return f"{package}: no package.json names it"
        here = os.path.join(project.root, folder)
        script = ts_scripts(here).get(task)
        if not isinstance(script, str):
            return f"{package} has no `{task}` script spry can read"
        if re.search(r"(?<!\\);", script) or TS_MORE_THAN_ONE.search(script):
            return f"{package}'s `{task}` script runs more than one pass, or stops at the first failure: {script[:80]}"
        try:
            configs = [os.path.join(here, f) for f in sorted(os.listdir(native(here))) if TS_CONFIG.match(f)]
        except OSError:
            configs = []
        read_ones = set()
        while configs:   # a config and the files it imports from the repository, `vitest.shared.ts` say
            path = configs.pop()
            if path in read_ones or len(read_ones) >= 20:
                continue
            read_ones.add(path)
            try:
                text = read(path)
            except OSError:
                return f"{package}: {os.path.relpath(path, project.root)} could not be read"
            if TS_BAIL.search(text):
                return f"{os.path.relpath(path, project.root)} sets bail: a run stops at its first failure"
            for rel in TS_IMPORT.findall(text):
                base = os.path.normpath(os.path.join(os.path.dirname(path), rel))
                for candidate in (base, base + ".ts", base + ".mts", base + ".js", base + ".mjs"):
                    if candidate.startswith(project.root + os.sep) and os.path.isfile(native(candidate)):
                        configs.append(candidate)
                        break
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
    # vitest (`✓ path (3 tests) 120ms`, `❯ path (3 tests | 1 failed) 1.2s`, a project's badge `|unit|`, or
    # `unit` once colour is stripped), jest (`PASS path (5.1 s)`,
    # the time only when slow). A line that names a test, not a file (`FAIL path > test`), is not a file run.
    ran_file=(r"[✓✔❯×✗↓]\s+(?:\|[^|\s]+\|\s+|[\w.-]+\s+)?([^\s:>|]+\.[A-Za-z]{1,5})\s+\(\d+ tests?[^)]*\)"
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
    # what a red run prints once per run, with the failed test files it counts: vitest, jest
    summaries=(r"\bTest Files\s+(\d+) failed", r"\bTest Suites:\s+(\d+) failed"),
    # what says a run did not finish, or failed outside any file: vitest's unhandled errors, a coverage
    # threshold, a config that would not load; pnpm `-r` and npm workspaces stopping at the first failure
    incomplete=(r"\bUnhandled Errors?\b", r"^\s*Errors\s+\d+ errors?\b", r"\bERROR: Coverage\b",
                r"failed to load config", r"\bStartup Error\b", r"ERR_PNPM_RECURSIVE_RUN_FIRST_FAIL",
                r"\bnpm (?:ERR!|error) workspace\b"),
    borrow=ts_borrow,
    parallel_blocker=ts_parallel_blocker,
    package_dirs=ts_package_dirs,
    task_runs=ts_task_runs,
    retry_blocker=ts_retry_blocker,
))
