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
# a script run in one package: `pnpm -C apps/web test`, `pnpm --filter web test`, `yarn workspace web test`
TS_PACKAGE_SCRIPT = re.compile(r"\b(?:pnpm\s+(?:-C|--dir|--filter|-F)[\s=]+|yarn\s+workspace\s+|npm\s+(?:run\s+)?(?:-w|--workspace)[\s=]+)"
                               r"(\S+)\s+(?:run\s+)?([\w:.-]+)")
TS_FILE_RUN = re.compile(r"\b(?:node|tsx|bash|sh)\s+(?:-{1,2}[\w-]+(?:=\S+)?\s+)*((?:\./)?[\w./-]+\.(?:[mc]?[jt]s|sh))\b")
# a command that is the test runner itself, so one process and one summary: no script, no package filter.
# The first group holds `pnpm` or `yarn` without `exec`, which runs a root script of the runner's name first.
TS_SINGLE_RUN = re.compile(r"^\s*(?:[A-Za-z_]\w*=[\w./:,-]*\s+)*(?:nice\s+(?:(?:-n\s*|-)\d+\s+)?)?"
                           r"(?:(?:pnpm|yarn)\s+(?:-s\s+)?exec\s+|((?:pnpm|yarn)\s+(?:-s\s+)?)|npm\s+exec\s+(?:--\s+)?"
                           r"|npx\s+(?:(?:--no-install|--yes|-y)\s+)*|bunx\s+|(?:\./)?node_modules/\.bin/)?(vitest|jest)\s")
TS_STRING = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"|`[^`]*`")
# a second pass, or a run that stops at its first failure
TS_MORE_THAN_ONE = re.compile(r"&&|\|\||\n|(?:^|\s)(?:-r|--recursive|--workspaces|--bail|-b)(?:\s|=|$)"
                              r"|\b(?:run-s|run-p|npm-run-all|concurrently)\b")
TS_COMMANDISH = re.compile(r"^\s*(?:pnpm|npm|npx|yarn|node|turbo|vitest|jest|tsx)\b")
TS_CODE = (".ts", ".js", ".mjs", ".cjs", ".mts", ".cts")
TS_CONFIG = re.compile(r"^(?:vitest|vite|jest)\.(?:config|workspace)\.[mc]?[jt]s$")
TS_CONFIG_FLAG = re.compile(r"(?:^|\s)(?:-c|--config)[\s=]+(\S+)")
TS_BAIL = re.compile(r"\bbail\s*:(?!\s*(?:0|false)\b)")
TS_IMPORT = re.compile(r"""\bfrom\s+['"](\.\.?/[^'"]+)['"]""")
TS_BADGE = re.compile(r"\bFAIL\s+(?:\|[^|\s]+\||[\w.-]+)\s+[^\s:>|]+\.[A-Za-z]{1,5}(?=[\s>:]|$)")
TS_VITEST_FILES = re.compile(r"\bTest Files\s+(.+?)\s+\((\d+)\)\s*$")
TS_JEST_SUITES = re.compile(r"\bTest Suites:\s+(.+?)\s*$")


def ts_scripts(folder: str) -> dict:
    try:
        scripts = json.loads(read(os.path.join(folder, "package.json"))).get("scripts")
    except (OSError, ValueError, AttributeError):
        return {}
    return scripts if isinstance(scripts, dict) else {}


def ts_single_run(project, command: str) -> bool:
    m = TS_SINGLE_RUN.match(command)
    return bool(m) and not (m.group(1) and m.group(2) in ts_scripts(project.root))


def ts_summary_short(line: str) -> str:
    """Why a summary line shows a run that stopped before its end — a bail, wherever it was set:
    vitest's `Test Files  1 failed | 1 passed (6)` counts fewer files than its total, jest's
    `Test Suites: 1 failed, 1 of 6 total` says so. Empty when it adds up, or is no summary."""
    m = TS_VITEST_FILES.search(line)
    if m:
        counted = sum(int(n) for n in re.findall(r"(\d+)\s+(?:failed|passed|skipped|todo)\b", m.group(1)))
        return "" if counted == int(m.group(2)) else f"vitest counted {counted} of {m.group(2)} test files: the run stopped early"
    m = TS_JEST_SUITES.search(line)
    if m and re.search(r"\d+ of \d+ total", m.group(1)):
        return "jest ran only some of its test files: the run stopped early"
    return ""


def ts_read_imports(project, path: str, budget: set) -> str:
    """The first `bail` in a config or the repository files it imports, `vitest.shared.ts` say."""
    todo = [path]
    while todo:
        path = todo.pop()
        if path in budget or len(budget) >= 30:
            continue
        budget.add(path)
        try:
            text = read(path)
        except OSError:
            return f"{os.path.relpath(path, project.root)} could not be read"
        if TS_BAIL.search(text):
            return f"{os.path.relpath(path, project.root)} sets bail: a run stops at its first failure"
        for rel in TS_IMPORT.findall(text):
            base = os.path.normpath(os.path.join(os.path.dirname(path), rel))
            for candidate in (base, base + ".ts", base + ".mts", base + ".js", base + ".mjs"):
                if candidate.startswith(project.root + os.sep) and os.path.isfile(native(candidate)):
                    todo.append(candidate)
                    break
    return ""


# vitest's summary: `Duration 87.32s (transform 9.1s, setup 0ms, import 430.2s, tests 4.5s, environment 1ms)` in
# vitest 4, the phases summed across workers; `Duration 165.54s (tests 65%, transform 21%, import 14%)` in 5,
# each a share of their sum; vitest 3 calls `import` `collect`. turbo puts `@pulse/cli:test:` in front, and
# replays a cached task's old log; pnpm -r puts `packages/cli test:`.
TS_DURATION = re.compile(r"^\s*(?:([\w@./-]+)(?::|\s)([\w:-]+?):\s+)?Duration\s+(\d+(?:\.\d+)?)(ms|s)\s+\(([^)]*)\)")
TS_PHASE = re.compile(r"\b(\w+) (\d+(?:\.\d+)?)(ms|s|%)")
TS_REPLAY = re.compile(r"^\s*([\w@./-]+:[\w:-]+?): cache (hit, replaying logs|miss, executing)\b")


def ts_load_split(text: str) -> dict:
    """{package: (load seconds, testing seconds)} from each vitest summary: the run's wall time split by
    each phase's share of the phases' sum, so vitest 4 and 5 read alike. Loading is `import` — in 5,
    `import` and `transform`, which 4 counts inside `import` and times again on its own; setup and
    the environment are neither, so the share errs low. A summary turbo replayed from its cache is
    skipped: it is an old run's."""
    replayed, out = set(), {}
    for line in text.split("\n"):
        m = TS_REPLAY.match(line)
        if m:   # a task turbo runs again after a replay in the same output counts once more
            (replayed.add if m.group(2).startswith("hit") else replayed.discard)(m.group(1))
            continue
        m = TS_DURATION.match(line)
        if not m or (m.group(1) and f"{m.group(1)}:{m.group(2)}" in replayed):
            continue
        wall = float(m.group(3)) / (1000 if m.group(4) == "ms" else 1)
        phases = {name: float(n) / (1000 if unit == "ms" else 1) for name, n, unit in TS_PHASE.findall(m.group(5))}
        shares = "%" in m.group(5)
        total = sum(v for k, v in phases.items() if shares or k != "transform")
        if not total or "tests" not in phases or not ("import" in phases or "collect" in phases):
            continue
        load = phases.get("import", phases.get("collect", 0)) + (phases.get("transform", 0) if shares else 0)
        was = out.get(m.group(1) or "", (0.0, 0.0))
        out[m.group(1) or ""] = (was[0] + wall * load / total, was[1] + wall * phases["tests"] / total)
    return out


TS_ISOLATE_OFF = re.compile(r"\bisolate\s*:\s*false\b")
TS_ISOLATE_FLAG = re.compile(r"(?:^|\s)--isolate(?:=true)?(?=\s|$)")
TS_ISOLATE_NAMED = re.compile(r"\b(?:const|let|var)\s+(\w+)\s*=\s*\{[^{}]*\bisolate\s*:\s*false\b")


def ts_isolate_off(project, path: str) -> str:
    """Where a vitest config sets `isolate: false`: in its own text, or through an object it uses from
    a repository file it imports (`shareModules` in `vitest.shared.ts`, say) — one import deep."""
    try:
        text = read(path)
    except OSError:
        return ""
    rel = os.path.relpath(path, project.root).replace(os.sep, "/")
    if TS_ISOLATE_OFF.search(text):
        return rel
    for imported in TS_IMPORT.findall(text):
        base = os.path.normpath(os.path.join(os.path.dirname(path), imported))
        for candidate in (base, base + ".ts", base + ".mts", base + ".js", base + ".mjs"):
            if candidate.startswith(project.root + os.sep) and os.path.isfile(native(candidate)):
                try:
                    names = TS_ISOLATE_NAMED.findall(read(candidate))
                except OSError:
                    names = []
                used = [n for n in names if len(re.findall(rf"\b{re.escape(n)}\b", text)) > 1]   # imported and used
                if used:
                    return f"{rel} (`{used[0]}`, from {os.path.relpath(candidate, project.root).replace(os.sep, '/')})"
                break
    return ""


def ts_runner_warning(project, runner: dict) -> str:
    """A falsify runner that runs vitest in a package whose config sets `isolate: false`, with a command
    lacking `--isolate`: a cold control over several files would share their modules, and could read
    caught for state another file left missing, not for the change (CH-220)."""
    keys = ("command", "named", "coverage", "coverage_named")
    bare = [k for k in keys if isinstance(runner.get(k), str) and "vitest" in runner[k]
            and not TS_ISOLATE_FLAG.search(runner[k])]
    if not bare:
        return ""
    named = sorted({c for k in bare for c in TS_CONFIG_FLAG.findall(runner[k])})
    # only the packages its `match` can reach: the folder each glob names before its first wildcard
    globs = [g for g in runner.get("match") or [] if isinstance(g, str)]
    heads = [re.split(r"[*?\[{]", g, 1)[0].rsplit("/", 1)[0] if "/" in re.split(r"[*?\[{]", g, 1)[0] else "" for g in globs]
    folders = {d for d in (ts_package_dirs(project) or {}).values()} | {""}
    folders = {d for d in folders if not heads or any(not h or d == h or d.startswith(h + "/") or h.startswith(d + "/" if d else "")
                                                      for h in heads)}
    for here in sorted(os.path.join(project.root, d) if d else project.root for d in folders):
        try:
            found = ([os.path.join(here, c) for c in named] if named else
                     [os.path.join(here, f) for f in sorted(os.listdir(native(here))) if TS_CONFIG.match(f)])
        except OSError:
            continue
        for path in found:
            off = ts_isolate_off(project, path) if os.path.isfile(native(path)) else ""
            if off:
                return (f"{off} sets isolate: false, and its `{'`, `'.join(bare)}` {'lacks' if len(bare) == 1 else 'lack'} "
                        "`--isolate` — add it to each, "
                        "so a cold control over several files never reads caught for state another left missing")
    return ""


def ts_folder_blocker(project, folder: str, script: str, where: str) -> str:
    """A package's script and the configs it runs with: its `-c` file, its vitest or jest config,
    and a `jest.bail` in its package.json."""
    here = os.path.join(project.root, folder)
    if re.search(r"(?<!\\);", script) or TS_MORE_THAN_ONE.search(script):
        return f"{where} runs more than one pass, or stops at the first failure: {script.strip()[:80]}"
    try:
        manifest = json.loads(read(os.path.join(here, "package.json")))
    except (OSError, ValueError):
        manifest = {}
    jest = manifest.get("jest") if isinstance(manifest, dict) else None
    if isinstance(jest, dict) and jest.get("bail"):
        return f"{where}: package.json sets jest's bail"
    named = [os.path.normpath(os.path.join(here, c)) for c in TS_CONFIG_FLAG.findall(script)]
    try:
        found = [os.path.join(here, f) for f in sorted(os.listdir(native(here))) if TS_CONFIG.match(f)]
    except OSError:
        found = []
    budget = set()
    for path in named + found:
        why = ts_read_imports(project, path, budget)
        if why:
            return why
    return ""


def ts_retry_blocker(project, command: str, failed: list, dirs: dict, lines: list, commands: list) -> str:
    """Why a red run may hold a pass that never ran, or a rerun may not run what failed: a second pass
    after `&&`, a run that stops at its first failure (`-r`, `--bail`, a config's `bail`), a file that
    failed in one vitest project rerun by a runner pinned to `--project`. Reads the command, the root
    and package scripts and repository files it runs, each failed task's package script and config,
    and the root config when no task runner ran. It cannot read every wrapper: setting
    `tests.retry_files` vouches for the rest. Empty when none is found."""
    root, seen, todo = ts_scripts(project.root), set(), [("the step's command", command, 0)]
    while todo:
        where, text, depth = todo.pop()
        if where.endswith(".sh"):
            return f"{where} is a shell script: spry cannot tell whether it runs one pass"
        code = where.endswith(TS_CODE)
        for part in ([t[1:-1] for t in TS_STRING.findall(text)] if code else [text]):   # in code, only its strings run
            commandish = not code or TS_COMMANDISH.search(part)
            if TS_MORE_THAN_ONE.search(part) or (commandish and re.search(r"(?<!\\);", part)):
                return f"{where} runs more than one pass, or stops at the first failure: {part.strip()[:80]}"
            if depth >= 4:
                continue
            for package, name in TS_PACKAGE_SCRIPT.findall(part):
                folder = dirs.get(package) or (package if os.path.isfile(native(os.path.join(project.root, package, "package.json"))) else
                                               next((d for n, d in ts_package_dirs(project).items() if n == package or n.endswith("/" + package)), None))
                if folder is None:
                    return f"{where} runs `{name}` in {package}, which spry cannot find"
                script = ts_scripts(os.path.join(project.root, folder)).get(name)
                why = ts_folder_blocker(project, folder, str(script or ""), f"{package}'s `{name}` script")
                if why:
                    return why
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
        script = ts_scripts(os.path.join(project.root, folder)).get(task)
        if not isinstance(script, str):
            return f"{package} has no `{task}` script spry can read"
        why = ts_folder_blocker(project, folder, script, f"{package}'s `{task}` script")
        if why:
            return why
    if not failed:   # one run from the root: the root config, and a `-c` the command names
        why = ts_folder_blocker(project, "", command, "tests.affected")
        if why:
            return why
    if any(TS_BADGE.search(line) for line in lines) and any("--project" in c for c in commands):
        return "a file failed in one vitest project, and its falsify runner picks a project with --project"
    return ""


def ts_dependencies(name: str, text: str):
    """The packages a `package.json` depends on, every kind; None for any other file."""
    if name != "package.json":
        return None
    try:
        data = json.loads(text)
    except ValueError:
        return set()
    return {dep for kind in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies")
            for dep in (data.get(kind) or {} if isinstance(data, dict) else {})}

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
    # a test or file that passed (`✓ times out after 5s`, `PASS src/timeout.test.ts`)
    passed_line=(r"[✓✔]\s", r"\bPASS\s"),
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
    # the floor guard (CH-183): a comment that switches a checker off, and the files a threshold lives in
    suppressions=(r"@ts-(?:ignore|expect-error|nocheck)\b", r"\beslint-disable", r"\b(?:istanbul|c8|v8) ignore\b",
                  r"\bStryker disable\b", r"\bbiome-ignore\b", r"\boxlint-disable"),
    # … unless it is narrow: one line and a rule named, a block with a rule and a reason (`-- why`), or an
    # expected error (which fails once nothing is left to quiet). A coverage or mutation ignore hides code
    # from the very measures, and `@ts-ignore` quiets anything, so neither ever is
    reasoned=(r"\b(?:es|ox)lint-disable-(?:next-)?line\s+[\w@/()-]+",
              r"\b(?:es|ox)lint-disable\s+[\w@/()-]+(?:\s*,\s*[\w@/()-]+)*\s+--\s*\S",
              r"\bbiome-ignore\s+\S+:\s*\S", r"@ts-expect-error\b"),
    floor_files=(r"(?:vitest|vite|jest)\.(?:config|workspace)\.[cm]?[jt]s", r"jest\.config\.json", r"tsconfig[\w.-]*\.json",
                 r"\.eslintrc(?:\.\w+)?", r"eslint\.config\.[cm]?[jt]s", r"stryker\.conf(?:ig)?\.\w+", r"\.(?:c8|nyc)rc(?:\.\w+)?",
                 r"biome\.jsonc?", r"\.oxlintrc\.json"),
    # light (CH-186): a public declaration removed or changed is a changed contract
    public_lines=(r"^\s*export\s+(?:default\s+)?(?:declare\s+)?(?:async\s+)?(?:function\*?|class|const|let|var|interface|type|enum)\s+(\w+)",),
    dependencies=lambda name, text: ts_dependencies(name, text),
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
    hints={"related": ("npx vitest related --run {files}",), "list": ("vitest list {files}",),
           "imports": ("npx vitest run {file} --experimental.importDurations.print",)},
    # what a red run prints once per run, with the failed test files it counts: vitest, jest
    summaries=(r"\bTest Files\s+(\d+) failed", r"\bTest Suites:\s+(\d+) failed"),
    # what a run that ran no test file prints, though it may exit 0
    no_tests=(r"\bNo test files found\b", r"\bNo tests found\b"),
    # what says a run did not finish, or failed outside any file: vitest's unhandled errors, a coverage
    # threshold, a config that would not load; pnpm `-r` and npm workspaces stopping at the first failure
    incomplete=(r"\bUnhandled Errors?\b", r"^\s*Errors\s+\d+ errors?\b", r"\bERROR: Coverage\b", r"\bcoverage threshold for\b",
                r"failed to load config", r"\bStartup Error\b", r"ERR_PNPM_RECURSIVE_RUN_FIRST_FAIL",
                r"\bnpm (?:ERR!|error) workspace\b"),
    borrow=ts_borrow,
    parallel_blocker=ts_parallel_blocker,
    package_dirs=ts_package_dirs,
    task_runs=ts_task_runs,
    retry_blocker=ts_retry_blocker,
    single_run=ts_single_run,
    summary_short=ts_summary_short,
    load_split=ts_load_split,
    runner_warning=ts_runner_warning,
))
