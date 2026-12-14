# ---------------------------------------------------------------- tidy (§28)

TIDY_KINDS = ("code", "tests", "split")
TIDY_DEFAULTS = defaults("tidy", "falsify_cap", "tests")
# Where a name is defined, by file extension — what `tidy-signals` counts copies of. `tidy.definitions`
# ({".ext": pattern with one group per name}) adds to it or replaces a row.
DEFINITIONS = {
    ".py": r"^\s*(?:async\s+)?def\s+(\w+)|^\s*class\s+(\w+)",
    ".ts": r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\*?\s+(\w+)"
           r"|^\s*(?:export\s+)?(?:const|let)\s+(\w+)\s*(?::[^=]+)?=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*(?::[^=]+)?=>"
           r"|^\s*(?:export\s+)?(?:const|let)\s+(\w+)\s*=\s*(?:async\s+)?function\b"
           # A type's own shape, so `  type X,` in a formatter's one-name-a-line import list is no copy (CH-120).
           r"|^\s*(?:export\s+)?(?:declare\s+)?(?:default\s+)?(?:abstract\s+)?class\s+(\w+)"
           r"|^\s*(?:export\s+)?(?:declare\s+)?interface\s+(\w+)\s*(?:<|\{|extends\b)"
           r"|^\s*(?:export\s+)?(?:declare\s+)?type\s+(\w+)\s*(?:<.*?>)?\s*="
           r"|^\s*(?:export\s+)?(?:declare\s+)?(?:const\s+)?enum\s+(\w+)",
    ".go": r"^func\s+(?:\([^)]*\)\s*)?(\w+)|^type\s+(\w+)",
    ".rs": r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+(\w+)|^\s*(?:pub\s+)?(?:struct|enum|trait)\s+(\w+)",
    ".rb": r"^\s*def\s+(?:self\.)?(\w+[?!]?)|^\s*class\s+(\w+)",
}
for _ext in (".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts"):
    DEFINITIONS[_ext] = DEFINITIONS[".ts"]
# Names every file of a kind may define: a copy of one says nothing.
COMMON_NAMES = {"main", "constructor", "default", "render", "handler", "setUp", "tearDown", "__init__", "__repr__",
                "__str__", "__eq__", "__hash__", "toString", "init", "run", "Props", "State", "GET", "POST", "PUT",
                "PATCH", "DELETE", "loader", "action", "meta", "config", "setup", "Error", "Meta", "Config"}


def tidy_config(project: Project) -> dict:
    given = project.config.get("tidy") or {}
    if not isinstance(given, dict):
        raise SystemExit("spry.config.json: tidy is {\"falsify_cap\": minutes, \"tests\": [globs of shared test code]}")
    return {**TIDY_DEFAULTS, **given}


def tidy_kind(project: Project, item: Item | None):
    """`tidy:` of the task a slice builds, else None."""
    parent = item.parent if item is not None else None
    kind = str(parent.fm.get("tidy", "")).strip() if parent is not None and parent.type == "task" else ""
    return kind if kind in TIDY_KINDS else None


def slice_here(project: Project) -> Item | None:
    """The slice this branch builds, when one names it. In a pull request's CI the checkout is the
    merge commit, on no branch: GitHub names the PR's branch in `GITHUB_HEAD_REF`."""
    branch = current_branch(project)
    if branch in ("", "HEAD") and os.environ.get("GITHUB_HEAD_REF"):
        branch = os.environ["GITHUB_HEAD_REF"]
    if not branch or branch in ("HEAD", main_branch(project)):
        return None
    found = [s for s in project.of_type("slice") if branch in (branch_of(s), slice_branch(s))]
    return found[0] if len(found) == 1 else None


def tidy_exceptions(item: Item) -> dict:
    """{file: reason} from the work order's `### Tidy exceptions`: `- `path` — why`."""
    out = {}
    for _i, line in section_lines(item.text, "Tidy exceptions") or []:
        found = re.match(r"^\s*[-*]\s+`([^`]+)`\s*(?:[—–:-]\s*(.*))?$", line)
        if found:
            out[posixpath.normpath(found.group(1))] = (found.group(2) or "").strip()
    return out


def diff_files(project: Project, base: str) -> dict:
    """{path: {"removed": [lines], "added": [lines], "hunks": [(removed, added)]}} for the branch against
    `base`, `spry/` aside."""
    diff = git(project.root, "diff", "--relative", "--no-renames", "-U0", f"{base}...HEAD", "--", ".", ":(exclude)spry")
    if diff.returncode != 0:
        raise PlanError(f"git diff against {base} failed: {diff.stderr.strip()}")
    files: dict = {}
    current, body = None, False
    for line in diff.stdout.split("\n"):
        if line.startswith("diff --git "):
            current, body = None, False
        elif not body and line.startswith("--- "):
            current = line[6:] if line.startswith("--- a/") else None
        elif not body and line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else current
            files.setdefault(current, {"removed": [], "added": [], "hunks": []})
        elif line.startswith("@@"):
            body = True
            if current:
                files[current]["hunks"].append(([], []))
        elif body and current and line[:1] in ("-", "+") and line:
            side = "removed" if line[0] == "-" else "added"
            files[current][side].append(line[1:])
            files[current]["hunks"][-1][0 if side == "removed" else 1].append(line[1:])
    return files


def renamed_names(files: dict, is_test) -> dict:
    """{old name: new name} — names the source diff renames: a removed line and the added line paired
    with it in the same hunk, whose words differ only by names."""
    out = {}
    for path, f in files.items():
        if is_test(path):
            continue
        for removed, added in f["hunks"]:
            if len(removed) != len(added):
                continue
            for old, new in zip(removed, added):
                a, b = re.findall(r"\w+|[^\w\s]", old), re.findall(r"\w+|[^\w\s]", new)
                if len(a) == len(b):
                    pairs = [(x, y) for x, y in zip(a, b) if x != y]
                    if pairs and all(re.fullmatch(r"\w+", x) and re.fullmatch(r"\w+", y) for x, y in pairs):
                        out.update(pairs)
    return out


def tidy_breaches(project: Project, item: Item, base: str) -> list:
    """[(file, what)] — what a branch whose task has `tidy:` changed on the side that must stay still
    (§28): a `code` tidy changes a test only by deleting lines, an import, or a name the source diff
    renames; `tests` and `split` change only test code; a `split` adds only lines it removed, or
    imports. A file named under `### Tidy exceptions` is the reviewer's to judge, not this check's."""
    kind = tidy_kind(project, item)
    if kind is None:
        return []
    shared = [glob_regex(g) for g in tidy_config(project)["tests"]]
    tests = project._test_globs() + shared
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    is_test = lambda path: any(g.match(path) for g in tests)  # noqa: E731
    files = diff_files(project, base)
    allowed = tidy_exceptions(item)
    out = []
    if kind in ("tests", "split"):
        for path in sorted(files):
            if not is_test(path) and not any(g.match(path) for g in docs) and path not in allowed:
                out.append((path, f"`tidy: {kind}` changes tests only — this is source"))
    if kind == "split":
        moved = collections.Counter(unspaced(x) for p, f in files.items() if is_test(p) for x in f["removed"])
        for path in sorted(p for p in files if is_test(p) and p not in allowed):
            new = [x for x in files[path]["added"] if x.strip() and not IMPORT_LINE.search(x)]
            stray = []
            for x in new:
                if moved[unspaced(x)] > 0:
                    moved[unspaced(x)] -= 1
                else:
                    stray.append(x)
            if stray:
                out.append((path, f"`tidy: split` only moves lines — {len(stray)} added here the branch did not remove: "
                                  f"`{' '.join(stray[0].split())[:60]}`"))
    if kind == "code":
        names = renamed_names(files, is_test)
        for path in sorted(p for p in files if is_test(p) and p not in allowed):
            removed = collections.Counter(unspaced(x) for x in files[path]["removed"])
            renamed = collections.Counter(unspaced(renamed_line(x, names)) for x in files[path]["removed"])
            stray = []
            for x in files[path]["added"]:
                key = unspaced(x)
                if not x.strip() or IMPORT_LINE.search(x):
                    continue
                for pool in (removed, renamed):
                    if pool[key] > 0:
                        pool[key] -= 1
                        break
                else:
                    stray.append(x)
            if stray:
                out.append((path, f"`tidy: code` changes a test only by deleting lines, an import, or a name the source "
                                  f"renames — `{' '.join(stray[0].split())[:60]}`; anything else is a slice of its own, "
                                  "or a file under `### Tidy exceptions`"))
    return out


def renamed_line(line: str, names: dict) -> str:
    return re.sub(r"\w+", lambda m: names.get(m.group(0), m.group(0)), line) if names else line


def tidy_warnings(project: Project, base: str):
    """`check --base`: an error for each file a tidy branch changed on the side that must stay still."""
    item = slice_here(project)
    if item is None:
        return
    try:
        found = tidy_breaches(project, item, base)
    except PlanError:
        return
    for path, what in found:
        project.problem(os.path.join(project.root, path), 1, what + " (§28)")


def tidy_runs(project: Project) -> list:
    """[(date, scope, found, tasks)] from `spry/knowledge/tidy.md`'s *Runs* table, oldest first."""
    try:
        text = read(os.path.join(project.spry, "knowledge", "tidy.md"))
    except OSError:
        return []
    rows = [cells for _i, cells in table_rows(section_lines(text, "Runs") or [])]
    return sorted((r + ["", "", ""])[:4] for r in rows if r and DATE.match(r[0].strip()))


def tidy_settled(project: Project) -> set:
    """The names *Settled* rows of `tidy.md` keep, in backticks: never offered again."""
    try:
        text = read(os.path.join(project.spry, "knowledge", "tidy.md"))
    except OSError:
        return set()
    return {name for _i, line in section_lines(text, "Settled") or [] for name in re.findall(r"`([^`]+)`", line)}


def in_progress_files(project: Project) -> dict:
    """{file: [slice IDs]} — the files the work orders of slices in progress name: a tidy leaves them be."""
    out: dict = {}
    for item in project.of_type("slice"):
        if not (claimed(item) or item.state == "closed") or project.done(item):
            continue
        # the work order is on the slice's branch: the main branch may still say `planned`
        for _i, line in section_lines(stage_text(project, item, branch_of(item)), "Work order") or []:
            for path in re.findall(r"^\s*[-*]\s+`([^`\s]+\.\w+)`", line):
                if item.id not in out.setdefault(path, []):
                    out[path].append(item.id)
    return out


def tidy_signals(project: Project, scope: list, since: str | None = None, top: int = 15) -> str:
    """`tidy-signals`: what a person or agent needs to find mess in one area, or in what changed since
    the last tidy — knowing no language beyond each extension's definition pattern. The agent judges."""
    listed = [r for r in git(project.root, "ls-files", "--", ".", ":(exclude)spry").stdout.split("\n") if r]
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    tests = project._test_globs() + [glob_regex(g) for g in tidy_config(project)["tests"]]
    patterns = dict(DEFINITIONS)
    patterns.update((tidy_config(project).get("definitions") or {}))
    wanted = [posixpath.normpath(s.replace("\\", "/")).rstrip("/") for s in scope if s]
    if since is None and not wanted:
        runs = tidy_runs(project)
        since = runs[-1][0].strip() if runs else None
    if since:
        changed = git(project.root, "log", f"--since={since}", "--name-only", "--format=", "--", ".", ":(exclude)spry")
        touched = {r for r in changed.stdout.split("\n") if r}
        files = [r for r in listed if r in touched]
        head = f"since the last tidy ({since}): {len(files)} files changed"
    else:
        files = [r for r in listed if not wanted or any(r == w or r.startswith(w + "/") for w in wanted)]
        head = f"{', '.join(wanted) or 'the repository'}: {len(files)} files"
    files = [r for r in files if not any(g.match(r) for g in docs) and os.path.splitext(r)[1] in patterns]
    out = [f"tidy-signals · {head}, {len(files)} of them code or tests", ""]
    log = git(project.root, "log", "-n", "1000", "--name-only", "--format=", "--", ".", ":(exclude)spry")
    churn = collections.Counter(r for r in log.stdout.split("\n") if r)
    sizes, defined = {}, collections.defaultdict(set)
    for rel in files:
        try:
            text = read(os.path.join(project.root, rel))
        except (OSError, UnicodeDecodeError):
            continue
        sizes[rel] = text.count("\n") + 1
        rx = re.compile(patterns[os.path.splitext(rel)[1]], re.M)
        for m in rx.finditer(text):
            name = next((g for g in m.groups() if g), None)
            if name and name not in COMMON_NAMES and not name.startswith("test") and len(name) > 2:
                defined[name].add(rel)
    # A copy outside the scope counts too: the first copy is often elsewhere.
    if defined:
        everywhere = [r for r in listed if os.path.splitext(r)[1] in patterns and not any(g.match(r) for g in docs)]
        names = set(defined)
        for rel in everywhere:
            if rel in sizes:
                continue
            try:
                text = read(os.path.join(project.root, rel))
            except (OSError, UnicodeDecodeError):
                continue
            for m in re.compile(patterns[os.path.splitext(rel)[1]], re.M).finditer(text):
                name = next((g for g in m.groups() if g), None)
                if name in names:
                    defined[name].add(rel)
    settled = tidy_settled(project)
    copies = sorted(((n, sorted(p)) for n, p in defined.items() if len(p) > 1),
                    key=lambda np: (-len(np[1]), -sum(churn[p] for p in np[1]), np[0]))
    out.append("## Names defined in more than one file — copies, or one name for two things")
    for name, paths in copies[:top]:
        where = ", ".join(paths[:4]) + (f" … +{len(paths) - 4}" if len(paths) > 4 else "")
        tag = " (settled)" if name in settled else (" (tests)" if all(any(g.match(p) for g in tests) for p in paths) else "")
        out.append(f"- `{name}` × {len(paths)}{tag} — {where}")
    if not copies:
        out.append("- none")
    out += ["", f"## Most changed, of the last {min(1000, len(log.stdout.split(chr(10))))} commits' files"]
    out += [f"- {rel} — {churn[rel]} commits, {sizes[rel]} lines" for rel in sorted(sizes, key=lambda r: (-churn[r], r))[:top]
            if churn[rel]] or ["- none"]
    out += ["", "## Largest"]
    out += [f"- {rel} — {n} lines" for rel, n in sorted(sizes.items(), key=lambda kv: (-kv[1], kv[0]))[:top]] or ["- none"]
    picked: dict = {}
    for row in pace_steps(project):
        for record in (row.get("picked") or {}).values():
            for name, seconds in record.get("top") or []:
                cell = picked.setdefault(name, [0, 0.0])
                cell[0] += 1
                cell[1] += seconds or 0
    mine = {rel: picked[k] for rel in sizes for k in picked if rel == k or rel.endswith("/" + k.lstrip("./"))}
    out += ["", "## Test files the gate picks most (step log)"]
    out += [f"- {rel} — picked {n}×, {duration(t)} in all" for rel, (n, t) in
            sorted(mine.items(), key=lambda kv: (-kv[1][1], -kv[1][0], kv[0]))[:top]] or ["- none recorded"]
    busy = in_progress_files(project)
    near = {p: ids for p, ids in busy.items() if p in sizes}
    out += ["", "## Leave alone — slices in progress name these"]
    out += [f"- {p} — {', '.join(ids)}" for p, ids in sorted(near.items())] or ["- none"]
    return "\n".join(out) + "\n"


def split_check(project: Project, slice_id: str, base: str | None = None, say=print) -> list:
    """`tidy-split`: the tests a split's files hold, listed by `tests.list` where the branch began and
    now — the same names, file paths aside, or the lines did not all move. Lines, the first the verdict."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise PlanError(f"no slice {slice_id}")
    command = str(project.config.get("tests", {}).get("list") or "")
    if "{files}" not in command:
        raise PlanError("tests.list is the runner's command that lists the tests in {files}, one per line "
                        "(" + ", ".join(f"`{h}`" for h in STACK_HINTS["list"]) + ")")
    if current_branch(project) not in (branch_of(item), slice_branch(item)):
        raise PlanError(f"switch to {slice_branch(item)} first: the tests now are listed in this tree")
    base = base or project.config.get("main_branch", default("main_branch"))
    fork = fork_point(project, base)
    prefix = git_prefix(project.root)
    tests = project._test_globs()
    touched = [p for p in diff_files(project, base) if any(g.match(p) for g in tests)]
    before = [p for p in touched if git(project.root, "cat-file", "-e", f"{fork}:{prefix}{p}").returncode == 0]
    after = [p for p in touched if os.path.isfile(native(os.path.join(project.root, p)))]
    timeout = int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout")))

    def listed(tree, files, env=None):
        if not files:
            return collections.Counter()
        code, output = run_command(fill_command(command, files), tree, timeout, env)
        if code != 0:
            last = (ANSI.sub("", output).strip().split("\n") or [""])[-1]
            raise PlanError(f"tests.list failed ({'timed out' if code is None else f'exit {code}'}): {last}")
        names = collections.Counter()
        for line in ANSI.sub("", output).split("\n"):
            for f in sorted(files, key=len, reverse=True):
                line = line.replace(f, "").replace(os.path.basename(f), "")
            line = re.sub(r"^[\s>:›|-]+", "", line).strip()
            if line:
                names[line] += 1
        return names

    with scratch_tree(project, fork, say) as (tree, env):
        was = listed(tree, before, env)
    now = listed(project.root, after)
    lost, new = was - now, now - was
    if not lost and not new:
        return [f"split: the same {sum(now.values())} tests before and after, in {len(before)} → {len(after)} files"]
    out = [f"split: the tests differ — {sum(lost.values())} gone, {sum(new.values())} new"]
    out += [f"- gone: {n}" for n in sorted(lost)[:10]] + [f"- new: {n}" for n in sorted(new)[:10]]
    return out


def test_file_count(project: Project) -> int:
    """How many test files the repository holds: a bigger suite and a slower one read apart."""
    listed = git(project.root, "ls-files", "--", ".", ":(exclude)spry").stdout.split("\n")
    globs = project._test_globs()
    return sum(1 for r in listed if r and any(g.match(r) for g in globs) and EXPECT_FILE_NAME.match(r.rsplit("/", 1)[-1]))


def test_all_record(project: Project, parts: list) -> str:
    """`tests --record part=seconds …`: a `test-all` row in the step log — the total, each part, and
    the number of test files — for the upkeep line (§28). The step log is this checkout's."""
    seconds = {}
    for given in parts:
        name, _, value = given.partition("=")
        try:
            seconds[name.strip()] = float(value)
        except ValueError:
            raise SystemExit(f"--record {given}: a part and its seconds, such as unit=41")
    total = seconds.pop("total", None)
    total = sum(seconds.values()) if total is None else total
    files = test_file_count(project)
    pace_log(project, "test-all", total, parts={k: round(v, 1) for k, v in seconds.items()}, files=files)
    return f"recorded · whole suite {duration(total)} · {files} test files"


DAY = 86400


UPKEEP_SUITE_DAYS = 7   # under ci.mode light or off, the days after which the whole suite is said to be due


def upkeep_line(project: Project) -> str:
    """`Upkeep: …` — slices merged since the last tidy, tidy tasks open, when the whole suite last ran
    (CH-180) and its time against 30 days before, from `tidy.md`, the plan and the step log. Shown, never written into a
    page the tool commits: the suite's times are this checkout's."""
    runs = tidy_runs(project)
    since = runs[-1][0].strip() if runs else ""
    merged = [s for s in project.of_type("slice") if project.done(s) and closed_on(s) and closed_on(s) > since]
    parts = [f"{len(merged)} slice{'s' if len(merged) != 1 else ''} merged "
             + (f"since the last tidy ({since})" if since else "and no tidy yet")]
    open_tasks = [t for t in project.of_type("task") if str(t.fm.get("tidy", "")).strip() in TIDY_KINDS
                  and not project.done(t) and t.state != "dropped"]
    parts.append(f"{len(open_tasks)} tidy task{'s' if len(open_tasks) != 1 else ''} open")
    rows = [r for r in pace_steps(project) if r.get("command") == "test-all" and isinstance(r.get("seconds"), (int, float))]
    mode = ci_mode(project)
    if not rows:
        parts.append("whole suite not timed yet — /spry:test-all"
                     + (f"; CI never runs it (ci.mode {mode})" if mode != "full" else ""))
    else:
        last = rows[-1]
        now = time.time()
        days = max(0, (date(*time.localtime(now)[:3]) - date(*time.localtime(float(last.get("at") or now))[:3])).days)
        ran = "today" if days == 0 else "yesterday" if days == 1 else f"{days} days ago"
        said = (f"whole suite last run {ran}, {duration(last['seconds'])}"
                + (f", {last['files']} test files" if last.get("files") else ""))
        older = [r for r in rows[:-1] if r.get("at", 0) <= last.get("at", 0) - 30 * DAY]
        before = older[-1] if older else (rows[0] if len(rows) > 1 else None)
        if before and before.get("seconds"):
            when = "in 30 days" if older else "since " + time.strftime("%Y-%m-%d", time.localtime(before.get("at", 0)))
            grew = round(100 * (last["seconds"] - before["seconds"]) / before["seconds"])
            said += f" — {grew:+d}% time"
            if last.get("files") and before.get("files"):
                said += f", {round(100 * (last['files'] - before['files']) / before['files']):+d}% files"
            said += f" {when}"
        if mode != "full" and days >= UPKEEP_SUITE_DAYS:
            said += f" — CI never runs it (ci.mode {mode}): /spry:test-all"
        parts.append(said)
    return "Upkeep: " + " · ".join(parts)


# ---------------------------------------------------------------- commands

def args_tidy_signals(p):
    p.add_argument("scope", nargs="*", help="folders or files (default: what changed since the last tidy in "
                   "spry/knowledge/tidy.md, else the repository)")
    p.add_argument("--since", metavar="DATE", help="the files changed since DATE instead of a scope")
    p.add_argument("--top", type=int, default=15, help="rows in each list (default 15)")


def cmd_tidy_signals(project, args) -> int:
    print(tidy_signals(project, args.scope, args.since, args.top), end="")
    return 0


command("tidy-signals", "what /spry:tidy reads to find mess: names defined twice, churn, size, "
                       "the test files the gate picks, and the files slices in progress hold (§28)",
        args_tidy_signals, cmd_tidy_signals)


def args_tidy_split(p):
    p.add_argument("slice")
    p.add_argument("--base", help="branch to diff against (default: main_branch in config)")


def cmd_tidy_split(project, args) -> int:
    try:
        said = split_check(project, args.slice, args.base)
    except PlanError as e:
        print(str(e), file=sys.stderr)
        return 1
    print("\n".join(said))
    return 0 if said[0].startswith("split: the same") else 1


command("tidy-split", "a split's proof: tests.list names the same tests before and after (§28)",
        args_tidy_split, cmd_tidy_split)
