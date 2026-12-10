# ---------------------------------------------------------------- changed criteria

def ac_texts(text: str, struck: bool = False) -> dict:
    """{"AC-1": "given | when | then"}; with `struck`, a dropped (~~struck~~) criterion is marked."""
    out = {}
    for _i, cells in table_rows(section_lines(text, "Acceptance criteria") or []):
        m = re.fullmatch(r"(~~)?(AC-\d+)(~~)?", cells[0]) if cells else None
        if m:
            out[m.group(2)] = ("dropped: " if struck and m.group(1) else "") + " ".join(" | ".join(cells[1:]).split())
    return out


def fork_point(project: Project, base: str) -> str:
    """Where this branch left `base`: what the main branch did since is not the branch's."""
    return git(project.root, "merge-base", base, "HEAD").stdout.strip() or base


def criteria_edits(project: Project, base: str) -> list:
    """[(story, AC, text at the fork, text now or None)] for criteria that existed where the branch
    left `base` and changed."""
    out, fork = [], fork_point(project, base)
    for story in project.of_type("story"):
        before = git(project.root, "show", f"{fork}:./{project.rel(story.doc)}")
        if before.returncode != 0:
            continue
        old, new = ac_texts(before.stdout, struck=True), ac_texts(story.text, struck=True)
        out += [(story, ac, text, new.get(ac)) for ac, text in sorted(old.items()) if new.get(ac) != text]
    return out


def code_changed(project: Project, base: str) -> list:
    """Files outside spry/ that this branch changed since `base` — code, tests and configuration."""
    done = git(project.root, "diff", "--relative", "--name-only", f"{base}...HEAD", "--", ".", ":(exclude)spry")
    return [line for line in done.stdout.split("\n") if line.strip()] if done.returncode == 0 else []


def manual_reliance(text: str, ac: str) -> list:
    """[(line, what)] in a checks.md that rely on `ac`: each scenario under `## Scenarios` whose
    heading starts with it (`### AC-1 · …`, `### AC-1, AC-3 · …`), as its text with its
    sub-headings up to the next scenario, and each dated check-log row that names it."""
    lines, out = text.split("\n"), []
    heads = sections(text)
    scenarios = next(((at, end) for _l, title, at, end in heads if title.lower() == "scenarios"), None)
    for n, (_level, title, at, end) in enumerate(heads):
        m = SCENARIO_ACS.match(title)
        if scenarios and scenarios[0] < at < scenarios[1] and m and ac in re.findall(r"AC-\d+", m.group(1)):
            stop = next((h[2] for h in heads[n + 1:] if h[2] < end and SCENARIO_ACS.match(h[1])), end)
            out.append((at + 1, "\n".join(line.rstrip() for line in lines[at:stop]).strip()))
    for i, cells in table_rows(section_lines(text, "Check log") or []):
        if len(cells) >= 5 and DATE.match(cells[0]) and cells[1] == ac:
            out.append((i + 1, "log:" + lines[i].strip()))
    return out


def changed_criteria(project: Project, base: str):
    """Warn for each acceptance criterion whose text changed since `base` while a test cites it, or
    while its story's checks.md has scenarios or check-log rows for it that this branch left as they were.
    Both are read where the branch left `base`, so what the main branch did since is not the branch's."""
    if git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        project.problem(project.spry, 0, f"--base {base} is not a commit here — fetch it (a shallow CI "
                                         f"clone needs `fetch-depth: 0`), or nothing was compared")
        return
    fork = fork_point(project, base)
    forked_on = git(project.root, "log", "-1", "--format=%cs", fork).stdout.strip()
    for story in project.of_type("story"):
        rel = project.rel(story.doc)
        before = git(project.root, "show", f"{fork}:./{rel}")
        if before.returncode != 0:
            continue
        old, new = ac_texts(before.stdout), ac_texts(story.text)
        checks, checks_then = os.path.join(story.folder, "checks.md"), None
        for ac, text in new.items():
            ref = f"{story.id}/{ac}"
            if ac not in old or old[ac] == text:
                continue
            if project.tests.get(ref):
                tests = ", ".join(sorted({p for p, _, _ in project.tests[ref]}))
                project.problem(story.doc, story.acs[ac]["line"],
                                f"{ref} changed since {base}, and {tests} cite it — check they still prove it",
                                "warning")
            if story.acs[ac]["dropped"] or not os.path.isfile(native(checks)):
                continue
            if checks_then is None:
                checks_then = git(project.root, "show", f"{fork}:./{project.rel(checks)}").stdout
            then, now = {w for _, w in manual_reliance(checks_then, ac)}, manual_reliance(read(checks), ac)
            rerun = any(w.startswith("log:") and w not in then and w[4:].strip("| ")[:10] >= forked_on
                        for _, w in now)
            stale = [(n, w) for n, w in now if w in then]
            if stale and not rerun:
                at = ", ".join(str(n) for n, _ in stale)
                todo = "log a new run" if all(w.startswith("log:") for _, w in stale) else \
                    "re-read those scenarios and change them, or log a new run"
                project.problem(story.doc, story.acs[ac]["line"],
                                f"{ref} changed since {base}, and checks.md:{at} still check the old wording — "
                                f"{todo}", "warning")


# What a test asserts with — a line holding one, removed or changed, may have loosened the test.
# A matcher on a line of its own (`.toBe(1)` under `expect(x)`) counts too.
ASSERTION_LINE = re.compile(r"\bexpect\s*\(|\bassert\w*\b|\.should\b|^\s*\.(?:not\.|resolves\.|rejects\.)*to[A-Z]\w*\s*\("
                            r"|\bt\.(?:Error|Errorf|Fatal|Fatalf|Fail)\b|\brequire\.\w+\(")
# A test switched off: a line added with one of these runs nothing.
SKIP_LINE = re.compile(r"\b(?:it|test|describe)\.(?:skip|todo)\s*\(|\bx(?:it|describe|test)\s*\(|@pytest\.mark\.(?:skip|xfail)"
                       r"|@unittest\.skip|\bt\.Skip\w*\(|\bpytest\.skip\(")


def loosened_tests(project: Project, base: str) -> list:
    """[(test file, line where the branch left it, text, what)] — every assertion the branch removed or
    changed in a test file, every test it switched off, and every criterion a test cited that no test
    cites now. A test may gain, never lose: no field clears these, a person reads each at the merge.
    A line the same diff adds back elsewhere, every space aside, only moved."""
    diff = git(project.root, "diff", "--relative", "-U0", f"{base}...HEAD", "--", ".", ":(exclude)spry")
    if diff.returncode != 0:
        return []
    tests = project._test_globs()
    ref = re.compile(r"(?<![A-Za-z0-9])" + re.escape(project.ids["story"]) + r"-\d+/AC-\d+(?!\d)")
    removed, added, current, old_at, body = [], collections.Counter(), None, 0, False
    gone = []
    for line in diff.stdout.split("\n"):
        if line.startswith("diff --git "):
            body, current = False, None
        elif not body and line.startswith("--- "):
            current = line[6:] if line.startswith("--- a/") else None
        elif not body and line.startswith("+++ ") and current is None and line.startswith("+++ b/"):
            current = line[6:]
        elif line.startswith("@@"):
            body = True
            found = re.match(r"@@ -(\d+)", line)
            old_at = int(found.group(1)) if found else 0
        elif not body or current is None or not any(g.match(current) for g in tests):
            continue
        elif line.startswith("-"):
            text = line[1:]
            if not COMMENT_ONLY.match(text):
                if ASSERTION_LINE.search(text):
                    removed.append((current, old_at, text, "assertion removed or changed"))
                gone += [(current, old_at, r) for r in ref.findall(text)]
            old_at += 1
        elif line.startswith("+"):
            text = line[1:]
            added[unspaced(text)] += 1
            if SKIP_LINE.search(text) and not COMMENT_ONLY.match(text):
                removed.append((current, old_at, text, "test switched off"))
    out = []
    for path, at, text, what in removed:
        key = unspaced(text)
        if what == "assertion removed or changed" and added[key] > 0:
            added[key] -= 1  # moved: the same assertion is back elsewhere in the diff
            continue
        out.append((path, at, " ".join(text.split()), what))
    seen = set()
    for path, at, cited in gone:
        if cited not in seen and not project.tests.get(cited):
            seen.add(cited)
            out.append((path, at, cited, "no test cites this criterion now"))
    return out


def loosened_lines(project: Project, base: str) -> list:
    """merge-check: one `warn` for each test file the branch may have loosened. No field in the slice
    clears it — not `criteria_approved_by:` either: a person reads the lines at the merge."""
    by_file: dict = {}
    for path, at, text, what in loosened_tests(project, base):
        by_file.setdefault(path, []).append((at, text, what))
    out = []
    for path, found in sorted(by_file.items()):
        said = "; ".join(f"{at}: {what} — `{text[:60]}`" for at, text, what in found[:3])
        more = f" (and {len(found) - 3} more: `git diff {base}... -- {path}`)" if len(found) > 3 else ""
        out.append(("warn", f"{path} — {len(found)} change{'s' if len(found) != 1 else ''} that may loosen a test: "
                            f"{said}{more}. A person reads each at the merge"))
    return out


def loosened_warnings(project: Project, base: str):
    """`check --base`: one warning for each test file whose assertions the branch removed or changed."""
    by_file: dict = {}
    for path, at, text, what in loosened_tests(project, base):
        by_file.setdefault(path, []).append((at, text, what))
    for path, found in sorted(by_file.items()):
        first = "; ".join(f"line {at}: {what} — `{text[:60]}`" for at, text, what in found[:3])
        more = f" (and {len(found) - 3} more)" if len(found) > 3 else ""
        project.problem(os.path.join(project.root, path), found[0][0],
                        f"{len(found)} change{'s' if len(found) != 1 else ''} that may loosen a test since {base} — "
                        f"{first}{more}. A test may gain assertions, never lose one; a person reads each at the merge",
                        "warning")


