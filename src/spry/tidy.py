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
        if not (held(project, item) or item.state == "closed") or project.done(item):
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


# ---------------------------------------------------------------- tidy-merge (CH-209)

EQUIVALENCE_MARK = re.compile(r"<!-- equivalence: ([0-9a-f]{12})\.([0-9a-f]{12}) -->")
OUTSIDE = "(outside any test)"
TICK = re.compile(r"^(\s*[-*]\s+)\[[ xX]\]")


def test_bodies(lines: list) -> dict:
    """{test name, or OUTSIDE: [(line, every space taken out), …]} — each test's lines in a test file, and
    the lines outside any test (imports, helpers, shared set-up) under OUTSIDE. Blank lines aside."""
    tables = table_tests(lines)
    out: dict = {}
    for n, line in enumerate(lines):
        if line.strip():
            out.setdefault(test_around(lines, n, tables) or OUTSIDE, []).append((line.strip(), unspaced(line)))
    return out


def bracket_depth(text: str, triple=None) -> tuple:
    """(how far a line opens brackets, outside its strings and its comment; the triple quote left open)."""
    spans, triple = string_spans(text, triple)
    inside = set()
    for start, end in spans:
        inside.update(range(start, end))
    cut = re.search(r"(?:^|\s)(?:#|//)", text)
    depth = 0
    for i, c in enumerate(text[:cut.start() if cut else len(text)]):
        if i not in inside:
            depth += (c in "([{") - (c in ")]}")
    return depth, triple


def asserted(body: list) -> list:
    """[(what a person reads, the whole statement with every space taken out)] — each assertion in a test's
    lines (`ASSERTION_LINE`, each stack's rows), comments aside: from its first line until its brackets
    close, and any chained line after (`.toBe(1)` under `expect(x)`), so a value on a later line is
    compared too."""
    out, i = [], 0
    while i < len(body):
        text, flat = body[i]
        if not ASSERTION_LINE.search(text) or COMMENT_LINE.match(text):
            i += 1
            continue
        whole, depth, triple, j = [flat], *bracket_depth(text), i + 1
        while j < len(body) and (depth > 0 or body[j][0].startswith(".")):
            step, triple = bracket_depth(body[j][0], triple)
            depth += step
            whole.append(body[j][1])
            j += 1
        out.append((text if j == i + 1 else f"{text} … ({j - i} lines)", "".join(whole)))
        i = j
    return out


def in_order(old: list, new: list) -> list:
    """[(index in `old`, index in `new`)] of the longest run of `old` found in `new` in the same order,
    matched by their second field."""
    rows = [[0] * (len(new) + 1) for _ in range(len(old) + 1)]
    for i in range(len(old) - 1, -1, -1):
        for j in range(len(new) - 1, -1, -1):
            rows[i][j] = rows[i + 1][j + 1] + 1 if old[i][1] == new[j][1] else max(rows[i + 1][j], rows[i][j + 1])
    found, i, j = [], 0, 0
    while i < len(old) and j < len(new):
        if old[i][1] == new[j][1]:
            found.append((i, j))
            i, j = i + 1, j + 1
        elif rows[i + 1][j] >= rows[i][j + 1]:
            i += 1
        else:
            j += 1
    return found


def table_row_count(lines: list, first: int, name: str) -> int:
    """How many rows a table test's table holds: its lines from the declaration to its name, brackets aside."""
    rows = 0
    for line in lines[first + 1:]:
        if name and name in line:
            break
        if line.strip() and not CLOSER.match(line) and not COMMENT_LINE.match(line):
            rows += 1
    return rows


def default_base(project: Project, base: str | None) -> str:
    """`base`, else `origin/<main>` when this clone has it — what `merge-check` reads at the merge — else `<main>`."""
    if base:
        return base
    main = project.config.get("main_branch", default("main_branch"))
    known = git(project.root, "rev-parse", "--verify", "--quiet", f"origin/{main}^{{commit}}").returncode == 0
    return f"origin/{main}" if known else main


def equivalence_print(project: Project, base: str) -> str:
    """A fingerprint of the test files the branch changed, by their committed contents (git's blob ids, so
    line endings and a rebase onto a newer main change nothing): `tidy-merge` records it, and
    `merge-check` finds a record stale once a test changed after it."""
    tests = project._test_globs() + [glob_regex(g) for g in tidy_config(project)["tests"]]
    prefix = git_prefix(project.root)
    digest = hashlib.sha256()
    for path in sorted(p for p in diff_files(project, base) if any(g.match(p) for g in tests)):
        blob = git(project.root, "rev-parse", "--verify", "--quiet", f"HEAD:{prefix}{path}").stdout.strip()
        digest.update(f"{path}\0{blob or '(deleted)'}\0".encode())
    return digest.hexdigest()[:12]


def record_print(lines: list) -> str:
    """A fingerprint of what a record says, ticks aside: a loss or an item deleted by hand shows."""
    said = [TICK.sub(r"\1[ ]", l.rstrip()) for l in lines if l.lstrip().startswith(("- ", "* "))]
    return hashlib.sha256("\n".join(said).encode()).hexdigest()[:12]


def equivalence_state(project: Project, item: Item, base: str):
    """None when the slice has no `### Equivalence`; else (holds, why) — it holds when nothing was lost, every
    item to read is ticked, the record is as `tidy-merge` wrote it and the tests as they were then."""
    found = section_lines(item.text, "Equivalence")
    if found is None:
        return None
    lines = [line for _i, line in found]
    mark = EQUIVALENCE_MARK.search("\n".join(lines))
    if not mark:
        return False, f"it was not written by `spry.py tidy-merge {item.id}` — run it"
    try:
        current = equivalence_print(project, base)
    except PlanError as e:
        return False, str(e)
    if mark.group(1) != current:
        return False, f"the tests changed since it was written — run `spry.py tidy-merge {item.id}` again"
    if mark.group(2) != record_print(lines):
        return False, f"its lines were changed by hand — run `spry.py tidy-merge {item.id}` again"
    if any(line.lstrip().startswith("- lost:") for line in lines):
        return False, "the new tests no longer run what the old ones ran (`- lost:`)"
    open_items = sum(1 for line in lines if re.match(r"^\s*[-*]\s+\[ \]", line))
    if open_items:
        return False, f"{open_items} item{'s' if open_items != 1 else ''} to read not ticked yet"
    return True, "nothing lost, every item read"


def equivalence_check(project: Project, slice_id: str, base: str | None = None, also=(), say=print) -> tuple:
    """`tidy-merge`: a test-only merge proved by equivalence (CH-209), not by falsify. The old changed and
    removed tests run where the branch began, the new changed and added ones now, each by name with
    falsify's coverage commands; a file whose tests were only deleted runs whole now, as its other tests
    must cover what the deleted ones ran. Every line, branch and function the old ran, the new must run.
    Each old assertion is matched to one new one word for word, in order, or listed for a person to read,
    as is each table test changed, each shared helper changed and each old test that asserts nothing of
    its own. Returns (the `### Equivalence` lines, whether nothing was lost)."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise PlanError(f"no slice {slice_id}")
    if current_branch(project) not in (branch_of(item), slice_branch(item)):
        raise PlanError(f"switch to {slice_branch(item)} first: the new tests run in this tree")
    if not coverage_config(project):
        raise PlanError("tidy-merge runs tests with falsify's coverage commands — set `falsify.coverage` (or each "
                        "runner's `coverage`, `coverage_named` and `lcov`)")
    base = default_base(project, base)
    fork = fork_point(project, base)
    prefix = git_prefix(project.root)
    tests = project._test_globs()
    shared = [glob_regex(g) for g in tidy_config(project)["tests"]]
    files = diff_files(project, base)
    source = sorted(p for p in files if not any(g.match(p) for g in tests + shared) and not p.endswith(".md"))
    if source:
        raise PlanError(f"tidy-merge proves a branch that changes tests only; this one changes {', '.join(source[:3])}"
                        + (f" and {len(source) - 3} more" if len(source) > 3 else "") + f" against {base} — prove it with falsify")
    helpers = sorted(p for p in files if not any(g.match(p) for g in tests) and not p.endswith(".md"))
    also = [posixpath.normpath(a.replace("\\", "/")) for a in also]
    old_runs, new_runs, old_pool, new_pool, tables = {}, {}, [], [], []
    for path in sorted(p for p in files if any(g.match(p) for g in tests)):
        was = git(project.root, "show", f"{fork}:{prefix}{path}")
        then = was.stdout.split("\n") if was.returncode == 0 else None
        full = os.path.join(project.root, path)
        now = read(full).split("\n") if os.path.isfile(native(full)) else None
        old, new = test_bodies(then or []), test_bodies(now or [])
        gone = sorted(n for n in old if n != OUTSIDE and new.get(n) != old[n])
        came = sorted(n for n in new if n != OUTSIDE and old.get(n) != new[n])
        setup = old.get(OUTSIDE) != new.get(OUTSIDE)
        if then is not None and (gone or setup):
            old_runs[path] = None if setup or now is None else set(gone)
        if now is not None and (came or setup or gone):
            # only deletions here: the file's other tests must still run what the deleted ones ran
            new_runs[path] = None if setup or then is None or not came else set(came)
        old_pool += [(path, n, old[n]) for n in gone] + ([(path, OUTSIDE, old[OUTSIDE])] if setup and OUTSIDE in old else [])
        new_pool += [(path, n, new[n]) for n in came] + ([(path, OUTSIDE, new[OUTSIDE])] if setup and OUTSIDE in new else [])
        for first, _last, name in table_tests(now or []):
            if name in came:
                tables.append((path, name, table_row_count(now, first, name)))
    for path in also:
        there = git(project.root, "cat-file", "-e", f"{fork}:{prefix}{path}").returncode == 0
        here = os.path.isfile(native(os.path.join(project.root, path)))
        if not there and not here:
            raise PlanError(f"--also {path}: no such test file, where the branch began or now")
        if there:
            old_runs.setdefault(path, None)
        if here:
            new_runs.setdefault(path, None)
    if not old_runs and not new_runs:
        raise PlanError("the branch changes no test — nothing to prove")

    def measured(tree, runs, env=None):
        got: dict = {}
        for path, here, passed in coverage_runs(project, tree, runs, env) if runs else ():
            if not passed:
                raise PlanError("a coverage run failed — the tests must pass on both sides before they can be compared")
            for name, detail in read_lcov_detail(tree, path, here).items():
                if any(g.match(name) for g in tests + shared):
                    continue
                into = got.setdefault(name, {"lines": set(), "branches": set(), "functions": set(),
                                             "branched": False, "named": False})
                for key in ("lines", "branches", "functions"):
                    into[key] |= detail[key]
                for key in ("branched", "named"):
                    into[key] = into[key] or detail[key]
        return got

    say(f"tidy-merge: running {len(old_runs)} old test file(s) at {fork[:7]} with coverage")
    with scratch_tree(project, fork, say) as (tree, env):
        before = measured(tree, old_runs, env)
    say(f"tidy-merge: running {len(new_runs)} new test file(s) here with coverage")
    after = measured(project.root, new_runs)
    total = lambda got, key: sum(len(d[key]) for d in got.values())  # noqa: E731
    seen = lambda key: any(d[key] for d in list(before.values()) + list(after.values()))  # noqa: E731
    lost = []
    for name in sorted(before):
        now = after.get(name, {"lines": set(), "branches": set(), "functions": set()})
        lines = sorted(before[name]["lines"] - now["lines"])
        branches = sorted(before[name]["branches"] - now["branches"])
        functions = sorted(before[name]["functions"] - now["functions"])
        parts = ([f"lines {', '.join(map(str, lines[:12]))}" + (" …" if len(lines) > 12 else "")] if lines else []) + \
            ([f"branches {', '.join('.'.join(b) for b in branches[:8])}" + (" …" if len(branches) > 8 else "")] if branches else []) + \
            ([f"functions {', '.join(functions[:8])}" + (" …" if len(functions) > 8 else "")] if functions else [])
        if parts:
            lost.append(f"- lost: `{name}` — " + "; ".join(parts))
    # Each new assertion stands for one old one: two old tests asserting the same line need two copies of it.
    used: dict = {}
    verbatim, asked, to_read = 0, 0, []
    for path, name, body in old_pool:
        mine = asserted(body)
        where = f"`{path}` › {name if name == OUTSIDE else repr(name)}"
        if not mine:
            if name != OUTSIDE:
                to_read.append(f"- [ ] {where}: asserts nothing of its own — read what it checked through a helper")
            continue
        asked += len(mine)
        best, near = [], None
        for other_path, other, other_body in new_pool:
            free = [(k, a) for k, a in enumerate(asserted(other_body)) if k not in used.get((other_path, other), set())]
            found = [(i, free[j][0]) for i, j in in_order(mine, [a for _k, a in free])]
            if near is None or len(found) > len(best):
                best, near = found, (other_path, other)
        if near is not None:
            used.setdefault(near, set()).update(k for _i, k in best)
        verbatim += len(best)
        hint = f" — nearest: {near[1] if near[1] == OUTSIDE else repr(near[1])}" if near else " — no new test"
        matched = {i for i, _k in best}
        to_read += [f"- [ ] {where}: `{text[:100]}`{hint}" for k, (text, _f) in enumerate(mine) if k not in matched]
    to_read += [f"- [ ] `{p}` › {n!r}: {rows} row{'s' if rows != 1 else ''} — read each against the tests it replaces"
                for p, n, rows in tables]
    to_read += [f"- [ ] `{p}` — shared test code changed: read it; only tests named with `--also` ran for it" for p in helpers]
    named = lambda pool: sum(1 for _p, n, _b in pool if n != OUTSIDE)  # noqa: E731
    body = [f"- tests {named(old_pool)} → {named(new_pool)}, in {len(old_runs)} → {len(new_runs)} test files, against {base} at {fork[:7]}"] + \
        ([f"- also run on both sides: {', '.join(f'`{a}`' for a in also)}"] if also else []) + \
        [f"- coverage: lines {total(before, 'lines')} → {total(after, 'lines')} · "
         + (f"branches {total(before, 'branches')} → {total(after, 'branches')}" if seen("branched") else "branches: not recorded by this coverage")
         + " · " + (f"functions {total(before, 'functions')} → {total(after, 'functions')}" if seen("named") else "functions: not recorded by this coverage")
         + " — " + ("nothing lost" if not lost else f"{len(lost)} file{'s' if len(lost) != 1 else ''} lost coverage"),
         f"- assertions: {verbatim} of {asked} word for word, {asked - verbatim} to read"] + lost + \
        (["- a lost line other unchanged tests now run is no loss: name their files with `--also`"] if lost else []) + to_read
    head = (f"<!-- equivalence: {equivalence_print(project, base)}.{record_print(body)} --> written by "
            f"`spry.py tidy-merge {item.id}`; tick each item once read as the same or stricter")
    return [head] + body, not lost


def record_equivalence(project: Project, item: Item, lines: list) -> str:
    """Write `### Equivalence` into the slice, before `### Falsify` (or at its end): each item ticked in the
    last record stays ticked when its words are the same — as many of them as were ticked."""
    text = item.text
    ticked = collections.Counter(TICK.sub(r"\1[ ]", line.strip()) for _i, line in section_lines(text, "Equivalence") or []
                                 if re.match(r"^\s*[-*]\s+\[[xX]\]", line))
    kept = []
    for l in lines:
        if ticked[l.strip()] > 0:
            ticked[l.strip()] -= 1
            l = TICK.sub(r"\1[x]", l, count=1)
        kept.append(l)
    block = ["### Equivalence", ""] + kept + [""]
    rows = text.split("\n")
    at = next((i for i, l in enumerate(rows) if l.strip() == "### Equivalence"), None)
    if at is not None:
        end = next((i for i in range(at + 1, len(rows)) if re.match(r"^#{1,3} ", rows[i])), len(rows))
        rows[at:end] = block
    else:
        falsify = next((i for i, l in enumerate(rows) if l.strip() == "### Falsify"), None)
        if falsify is None:
            rows = rows + ([""] if rows and rows[-1].strip() else []) + block
        else:
            rows[falsify:falsify] = block
    write(item.doc, "\n".join(rows).rstrip("\n") + "\n")
    return item.doc


def test_file_count(project: Project) -> int:
    """How many test files the repository holds: a bigger suite and a slower one read apart."""
    listed = git(project.root, "ls-files", "--", ".", ":(exclude)spry").stdout.split("\n")
    globs = project._test_globs()
    return sum(1 for r in listed if r and any(g.match(r) for g in globs) and EXPECT_FILE_NAME.match(r.rsplit("/", 1)[-1]))


def test_all_record(project: Project, parts: list, logs: list | None = None) -> str:
    """`tests --record part=seconds … [--log part=file …]`: a `test-all` row in the step log — the total,
    each part, the number of test files and, from each part's output, what it spent loading against
    testing by package (CH-219) — for the upkeep line (§28). The step log is this checkout's."""
    split: dict = {}
    for given in logs or []:
        name, _, path = given.partition("=")
        if not name.strip() or not path.strip():
            raise SystemExit(f"--log {given}: a part and its output file, such as unit=.spry/test-all/unit.log")
        try:
            text = read(path.strip() if os.path.isabs(path.strip()) else os.path.join(project.root, path.strip()))
        except OSError:
            raise SystemExit(f"--log {given}: no such file")
        for package, (load, tests) in load_split(text).items():
            cell = split.setdefault(package, [0.0, 0.0])
            cell[0], cell[1] = round(cell[0] + load, 1), round(cell[1] + tests, 1)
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
    started = time.time() - total - 60   # a report older than this run is not its
    found = suite_findings(project, split, started)   # kept on the run's row, for `status --daily`
    unread = report_unread(project, started) if file_ceiling(project) else None
    pace_log(project, "test-all", total, parts={k: round(v, 1) for k, v in seconds.items()}, files=files,
             findings=found, **({"load": split} if split else {}))
    load, tests = sum(v[0] for v in split.values()), sum(v[1] for v in split.values())
    return (f"recorded · whole suite {duration(total)} · {files} test files"
            + (f" · loading {duration(load)}, testing {duration(tests)}" if split else "")
            + "".join(f"\n! tests: {line}" for line in found)
            + (f"\ntests.file_seconds: not checked — {unread}" if unread else ""))


def suites_path(project: Project) -> str:
    return os.path.join(pace_root(project), ".spry", "suites.json")


def suites(project: Project) -> list:
    """The clone's last runs of every test (`tests --all`), newest last."""
    try:
        rows = json.loads(read(suites_path(project)))
    except (OSError, ValueError):
        return []
    return [r for r in rows if isinstance(r, dict) and r.get("code")] if isinstance(rows, list) else []


def suite_usual(project: Project) -> float | None:
    """How long every test took the last time it was timed here, or None."""
    times = [float(r["seconds"]) for r in pace_steps(project) if r.get("command") == "test-all" and isinstance(r.get("seconds"), (int, float))]
    return times[-1] if times else None


def suite_part(project: Project, name: str, command: str, log: str, say) -> tuple:
    """One part of the suite: (seconds, the files that fail, those that passed the second time, why none ran
    again). A red part's failed files run once more, alone, where `rerun_plan` says that proves something: a test
    that lost to the machine's load passes then. A part that names no failed file fails by its own name."""
    started = time.time()
    done = subprocess.run(**shell(command), cwd=project.root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    seconds, output = time.time() - started, done.stdout + done.stderr
    write(log, output)
    if done.returncode == 0:
        say(f"✓ {name} · {duration(seconds)}")
        return seconds, [], [], ""
    named = failing_files(output, dirs_for(project, output))
    say(f"✗ {name} · {duration(seconds)} · {project.rel(log)}")
    if not named:
        say("\n".join("  " + line for line in output.rstrip().split("\n")[-20:]))
        return seconds, [f"{name} (exit {done.returncode}, no test file named)"], [], ""
    try:
        files, why = rerun_plan(project, command, project.root, output)
        if not files:
            return seconds, named, [], why
        # one at a time: a runner that stops at the first failure would leave the next file unrun, and say nothing of it
        still = {f for f in files if run_test_files(project, group_files(project, [f]), say, [], f"{f} again")}
    except PlanError as e:   # no runner says how to run a file alone
        return seconds, named, [], str(e)
    return seconds, [f for f in files if f in still], [f for f in files if f not in still], ""


def whole_suite(project: Project, say=print) -> int:
    """`tests --all`: every part of the suite once, in line for the machine as a gate is; what still fails is
    listed and kept for this code, where `merge-check` reads it. 1 when a test fails."""
    tests = project.config.get("tests", {})
    parts = [p for p in tests.get("parts") or [] if isinstance(p, dict) and str(p.get("run") or "").strip()]
    if not parts and str(tests.get("all") or "").strip():
        parts = [{"name": "all", "run": tests["all"], "stack": True}]
    if not parts:
        raise SystemExit("tests --all: neither `tests.parts` nor `tests.all` is set")
    state, stack, usual = code_state(project), project.config.get("stack") or {}, suite_usual(project)
    if state is None:
        raise SystemExit("tests --all: git cannot say what code this is")
    folder = os.path.join(project.root, ".spry", "test-all")
    os.makedirs(native(folder), exist_ok=True)
    quiet = lambda command: subprocess.run(**shell(command), cwd=project.root, capture_output=True, text=True,
                                           encoding="utf-8", errors="replace")
    failed, flaky, once, times, logs, ours, down = [], [], [], {}, [], False, ""
    with heavy_lock(project, "every test", say, usual):
        say(f"– every test, {len(parts)} part{'s' if len(parts) != 1 else ''}" + (f", about {duration(usual)}" if usual else ""))
        try:
            for n, part in enumerate(parts, 1):
                name = str(part.get("name") or f"part {n}")
                if part.get("stack") and stack.get("running") and not ours and not down and quiet(stack["running"]).returncode != 0:
                    up = quiet(stack["up"]) if stack.get("up") else None
                    ours = up is not None
                    down = "" if up is not None and up.returncode == 0 else "the stack did not start"
                if part.get("stack") and down:
                    say(f"✗ {name} · not run: {down}")
                    failed.append(f"{name} (not run: {down})")
                    continue
                log = os.path.join(folder, re.sub(r"[^\w.-]+", "-", name) + ".log")
                times[name], red, again, why = suite_part(project, name, str(part["run"]), log, say)
                failed, flaky, logs = failed + red, flaky + again, logs + [f"{name}={log}"]
                once += [f"{name}: {why}"] if why else []
        finally:
            if ours and stack.get("down"):
                quiet(stack["down"])
    if times:
        test_all_record(project, [f"{k}={v:.1f}" for k, v in times.items()], logs)
    now = code_state(project)
    if now is None or now.code != state.code:
        say("! the code changed while the tests ran — what they say is of no one state of it, so nothing is kept: run it again")
        return 1
    row = {"code": state.code, "branch": current_branch(project), "at": time.strftime("%Y-%m-%d %H:%M"),
           "seconds": round(sum(times.values())), "failed": failed, "flaky": flaky, "once": once}
    with shared_open(suites_path(project), lambda: suites(project), 40) as rows:
        rows.append(row)
    for path in flaky:
        say(f"! {path} failed, and passed when run again")
    for path in failed:
        say(f"✗ {path}")
    say(f"every test · {duration(row['seconds'])} · " + (f"{len(failed)} still fail" if failed else "green")
        + (f" · not run a second time — {'; '.join(once)}" if once else ""))
    return 1 if failed else 0


def suite_state(project: Project, item: Item) -> tuple:
    """(whether `tests --all` must run for this whole story's slice, its branch's last run or None, whether the
    code changed since). Never due with `slices.story.test_all` off. A run that failed, and whose code was then
    changed, is due again: nothing else says the fix holds."""
    if not story_config(project)["test_all"] or not whole(project, item):
        return False, None, False
    mine = (branch_of(item), slice_branch(item))
    row = next((r for r in reversed(suites(project)) if r.get("branch") in mine), None)
    state = code_state(project) if current_branch(project) in mine else None
    moved = bool(row and state and state.code != row["code"])
    return row is None or bool(moved and row.get("failed")), row, moved


def suite_lines(project: Project, item: Item, base: str | None = None) -> list:
    """`merge-check`'s lines on the run of every test a whole story owes."""
    due, row, moved = suite_state(project, item)
    if (not due and row is None) or (base and not code_changed(project, base)):
        return []
    if due:
        usual = suite_usual(project)
        return [("block", "every test: " + ("not run on this branch" if row is None else "failed, and the code changed since")
                 + " — `spry.py tests --all`" + (f", about {duration(usual)}" if usual else "") + " (`slices.story.test_all`)")]
    out = [("warn", f"every test: `{f}` fails — this change's to fix, unless it failed before it") for f in row.get("failed") or []]
    out += [("warn", f"every test: what failed was not run a second time — {why}") for why in row.get("once") or []]
    if moved:
        out.append(("warn", f"every test: green {row['at']}, and the code changed since — only the gate has run on it"))
    return out or [("ok", f"every test: green {row['at']}")]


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
        split = last.get("load") if isinstance(last.get("load"), dict) else {}
        if split:   # CH-219: what its tests spent loading code against testing it
            said += (f" (loading {duration(sum(v[0] for v in split.values()))}, "
                     f"testing {duration(sum(v[1] for v in split.values()))})")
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


def args_tidy_merge(p):
    p.add_argument("slice")
    p.add_argument("--base", help="branch to diff against (default: origin/<main_branch>, else main_branch)")
    p.add_argument("--also", nargs="*", default=[], metavar="TEST_FILE",
                   help="more test files to run whole on both sides: where the code removed tests ran is tested now")
    p.add_argument("--dry-run", action="store_true", help="print the record; write nothing")


def cmd_tidy_merge(project, args) -> int:
    try:
        lines, held = equivalence_check(project, args.slice, args.base, args.also)
    except PlanError as e:
        print(str(e), file=sys.stderr)
        return 1
    print("\n".join(["### Equivalence", ""] + lines))
    if not args.dry_run:
        print(f"wrote {project.rel(record_equivalence(project, project.items[args.slice], lines))}")
    return 0 if held else 1


command("tidy-merge", "a test-only merge's proof: the old tests' coverage and assertions, kept by the new ones (CH-209)",
        args_tidy_merge, cmd_tidy_merge)
