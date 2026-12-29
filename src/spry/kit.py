# ---------------------------------------------------------------- proc

def proc_heading(line: str):
    """(level, name) of a markdown heading — the name without its `— /spry:…` tail — else None."""
    found = re.match(r"^(#{2,6})\s+(.*\S)\s*$", line)
    if not found:
        return None
    return len(found.group(1)), re.split(r"\s+[—–]\s+", found.group(2), maxsplit=1)[0].strip()


def proc(project: Project, name: str, sections: list, listing: bool = False, opening: bool = True) -> str:
    """A process file, or only the sections a skill needs: the file's opening, then each `##`
    section named, with everything under it. A name matches a heading it starts, ignoring case.
    `opening` false leaves the opening out."""
    base = name if name.endswith(".md") else name + ".md"
    here = os.path.join(project.spry, "process", base)
    plugin = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "process", base)
    path = here if os.path.isfile(native(here)) else plugin
    if "/" in base or "\\" in base or not os.path.isfile(native(path)):
        raise SystemExit(f"no process file {base} in spry/process/")
    lines = read(path).split("\n")
    _fm, start, _errors = parse_front_matter("\n".join(lines))
    lines = lines[start:]
    heads = [(i, *proc_heading(line)) for i, line in enumerate(lines) if proc_heading(line)]
    if listing:
        out = []
        for k, (i, level, title) in enumerate(heads):
            end = next((j for j, lv, _ in heads[k + 1:] if lv <= level), len(lines))
            out.append(f"{'  ' * (level - 2)}{title} · {end - i} lines")
        return "\n".join(out) + "\n"
    if not sections:
        return "\n".join(lines).strip("\n") + "\n"
    before = lines[:heads[0][0]] if heads else lines
    chunks = ["\n".join(before).strip("\n")] if opening else []
    for want in sections:
        hit = next(((k, h) for k, h in enumerate(heads) if h[2].lower() == want.lower()), None) or \
            next(((k, h) for k, h in enumerate(heads) if h[2].lower().startswith(want.lower())), None)
        if hit is None:
            raise SystemExit(f"no section `{want}` in {base} — its sections: "
                             + ", ".join(t for _, lv, t in heads if lv == 2))
        k, (i, level, _title) = hit
        end = next((j for j, lv, _ in heads[k + 1:] if lv <= level), len(lines))
        chunks.append("\n".join(lines[i:end]).strip("\n"))
    return "\n\n".join(c for c in chunks if c) + "\n"


# What each skill reads before it starts — `proc --for <skill>` prints it in one call, and
# `brief <slice> --as <skill>` ends with it.
PROC_FOR = {
    "slice-open": [("slicing", ["When to stop", "What a slice", "Open", "Plan", "Test kinds", "Build", "While building"]),
                   ("conflicts", []), ("writing", []), ("chat", [])],
    "slice-plan": [("slicing", ["When to stop", "What a slice", "Plan", "Test kinds"]), ("conflicts", []), ("writing", []), ("chat", [])],
    "slice-build": [("slicing", ["When to stop", "Build", "While building"]), ("chat", [])],
    "slice-close": [("slicing", ["Close", "When to stop", "While building"]), ("writing", []), ("chat", [])],
    "merge": [("merging", ["Merge"]), ("chat", [])],
    # The six a person starts (§3 *One command conducts*): a session that needs one mid-procedure reads it here,
    # since the Skill tool no longer starts them.
    "review": [("reviewing", []), ("chat", [])],
    "record": [("recording", []), ("writing", []), ("chat", [])],
    "compact": [("compacting", []), ("writing", []), ("chat", [])],
    "task": [("planning", ["Bugs and tasks"]), ("interview", []), ("conflicts", []), ("chat", [])],
    "process-change": [("changing", []), ("chat", [])],
    "worktree": [("slicing", ["Worktrees"]), ("chat", [])],
    "build": [("quick", ["Build"]), ("chat", [])],
    # A reviewer is a new agent: its part of reviewing.md, and nothing the reviewing session needs.
    "review-slice": [("reviewing", ["1. What", "a. Slice", "4. Findings", "6. How"])],
    "review-break": [("reviewing", ["Break it", "4. Findings", "6. How"])],
    "review-plan": [("reviewing", ["1. What", "b. Plan", "4. Findings", "6. How"])],
    "review-other": [("reviewing", ["1. What", "c. Other", "4. Findings", "6. How"])],
}


def proc_for(project: Project, skill: str, item: Item | None = None, without: tuple = ()) -> str:
    """Everything `skill` reads before it starts, in one call: the sections of its process file, then
    the files it reads beside it, whole. A project whose `slicing.md` is from before CH-88 still has
    a *Steps* section apart: it is added, as it was. One from before CH-200 has no *Test kinds*: it is
    left out, never asked for. `without` names sections left out of the first file."""
    if skill not in PROC_FOR:
        raise SystemExit(f"no skill `{skill}` — proc --for takes: " + ", ".join(PROC_FOR))
    listed = proc(project, "slicing", [], listing=True).split("\n")
    steps = any(line.startswith("Steps · ") for line in listed)
    kinds = any(line.startswith("Test kinds · ") for line in listed)
    out = []
    for name, wanted in PROC_FOR[skill]:
        wanted = wanted + ["Steps"] if name == "slicing" and steps else wanted
        if name == "slicing" and not kinds:   # a slicing.md from before 0.130.0 keeps its test kinds in testing.md
            wanted = [w for w in wanted if w != "Test kinds"]
        if "Break it" in wanted and not any(line.strip().startswith("Break it · ") for line in proc(project, name, [], listing=True).split("\n")):
            wanted = ["a. Slice" if w == "Break it" else w for w in wanted]   # a reviewing.md of the project's own, from before it
        wanted = [w for w in wanted if w not in without]
        out.append(proc(project, name, wanted).rstrip("\n"))
    return "\n\n".join(out) + "\n"


# ---------------------------------------------------------------- find

def searchable_files(project: Project) -> list:
    out = markdown_files(project) + history_files(project)
    process = os.path.join(project.spry, "process")
    if os.path.isdir(native(process)):
        for dirpath, dirs, filenames in walk_dir(process):
            if os.path.normpath(dirpath) == os.path.normpath(process):
                dirs[:] = [d for d in dirs if d not in (OVERLAY_LOCAL, OVERLAY_STOCK)]   # the built file holds them
            out += [os.path.join(dirpath, f) for f in filenames if f.endswith(".md")]
    return sorted(set(out))


def split_sections(path: str, text: str):
    """(document title, [(heading, first line, body)]) — one entry per heading, so a hit points at
    the part that matters. Link targets are dropped: a file name is not what a section is about."""
    fm, start, _ = parse_front_matter(text)
    title = (fm or {}).get("title") or os.path.basename(path)
    if (fm or {}).get("id") and not title.startswith(fm["id"]):
        title = f"{fm['id']} {title}"
    text = re.sub(r"\]\([^)]*\)", "]", strip_blocks(text))
    chunks, heading, first, body, in_fence = [], title, start + 1, [], False
    for n, line in enumerate(text.split("\n")[start:], start + 1):
        if FENCE.match(line):
            in_fence = not in_fence
        m = None if in_fence else HEADING.match(line)
        if m:
            if any(b.strip() for b in body):
                chunks.append((heading, first, "\n".join(body)))
            heading, first, body = m.group(2).strip(), n, []
        else:
            body.append(line)
    if any(b.strip() for b in body):
        chunks.append((heading, first, "\n".join(body)))
    return title, chunks


def search_terms(query: str) -> list:
    return [w for w in re.findall(r"[\w-]+", query.lower()) if w]


def find(project: Project, query: str, limit: int = 10, rebuild: bool = False, marks=("[", "]")) -> list:
    """[(rel path, line, heading, snippet)] best first, matches in the snippet between `marks`.
    SQLite FTS5 when the stdlib has it."""
    import sqlite3
    terms = search_terms(query)
    if not terms:
        return []
    files = searchable_files(project)
    db_path = os.path.join(project.root, ".spry", "index.db")
    os.makedirs(native(os.path.dirname(db_path)), exist_ok=True)
    if rebuild and os.path.exists(native(db_path)):
        os.remove(native(db_path))
    con = sqlite3.connect(db_path)
    columns = [r[1] for r in con.execute("PRAGMA table_info(sections)")]
    if columns and "title" not in columns:
        con.close()
        os.remove(native(db_path))
        con = sqlite3.connect(db_path)
    try:
        con.execute("CREATE VIRTUAL TABLE IF NOT EXISTS sections USING "
                    "fts5(path UNINDEXED, line UNINDEXED, title, heading, body, tokenize='porter unicode61')")
    except sqlite3.OperationalError:
        con.close()
        return find_plain(project, files, terms, limit)
    con.execute("CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, stamp TEXT)")
    known = dict(con.execute("SELECT path, stamp FROM files"))
    current = {}
    for path in files:
        st = os.stat(native(path))
        current[project.rel(path)] = (path, f"{st.st_mtime_ns}:{st.st_size}")
    for rel in set(known) - set(current):
        con.execute("DELETE FROM sections WHERE path = ?", (rel,))
        con.execute("DELETE FROM files WHERE path = ?", (rel,))
    for rel, (path, stamp) in current.items():
        if known.get(rel) == stamp:
            continue
        con.execute("DELETE FROM sections WHERE path = ?", (rel,))
        title, chunks = split_sections(path, read(path))
        con.executemany("INSERT INTO sections(path, line, title, heading, body) VALUES (?, ?, ?, ?, ?)",
                        [(rel, line, title, heading, body) for heading, line, body in chunks])
        con.execute("INSERT OR REPLACE INTO files(path, stamp) VALUES (?, ?)", (rel, stamp))
    con.commit()
    rows = []
    for joiner in (" ", " OR "):
        match = joiner.join('"' + t.replace('"', "") + '"*' for t in terms)
        rows = con.execute("SELECT path, line, title || ' › ' || heading, snippet(sections, 4, ?, ?, '…', 12) "
                           "FROM sections WHERE sections MATCH ? ORDER BY bm25(sections, 0, 0, 1.5, 2.0, 1.0) LIMIT ?",
                           (*marks, match, limit * 3)).fetchall()
        if rows:
            break
    con.close()
    return history_last([(path, int(line), heading, " ".join(snippet.split())) for path, line, heading, snippet in rows], limit)


def history_last(rows: list, limit: int) -> list:
    """Current documents first; what an earlier process left in spry/history/<source>/ after them, marked."""
    def old(row):
        return row[0].startswith("spry/history/") and row[0].count("/") > 2
    rows = [r for r in rows if not old(r)] + [(r[0], r[1], "history · " + r[2], r[3]) for r in rows if old(r)]
    return rows[:limit]


def find_plain(project: Project, files: list, terms: list, limit: int) -> list:
    scored = []
    for path in files:
        title, chunks = split_sections(path, read(path))
        for heading, line, body in chunks:
            text = (title + " " + heading + " " + body).lower()
            hits = sum(text.count(t) for t in terms)
            if hits and all(t in text for t in terms):
                at = text.find(terms[0])
                snippet = " ".join((heading + " " + body)[max(0, at - 40):at + 80].split())
                scored.append((hits, project.rel(path), line, f"{title} › {heading}", snippet))
    scored.sort(key=lambda s: -s[0])
    return history_last([s[1:] for s in scored], limit)


# ---------------------------------------------------------------- install

AGENTS = ("generic",)


def install(root: str, agent: str = "generic") -> list:
    """Copy the plugin's skills to `spry/skills/` and list them in `AGENTS.md`, which any agent reads.
    Returns the paths written."""
    here = os.path.dirname(os.path.abspath(__file__))
    plugin = os.path.dirname(here)
    skills = os.path.join(plugin, "skills")
    if not os.path.isdir(native(skills)):
        raise SystemExit("run `install` with the plugin's spry.py, not a project's copy")
    if agent not in AGENTS:
        raise SystemExit(f"unknown agent `{agent}` — one of {', '.join(AGENTS)}")
    root = os.path.abspath(root)
    written, listing, sources, kept = [], [], [("spry", "", plugin)], []
    agents_md = os.path.join(root, "AGENTS.md")
    text = read(agents_md) if os.path.isfile(native(agents_md)) else "# AGENTS.md\n"
    old = re.search(r"<!-- spry:skills -->\n(.*?)<!-- /spry:skills -->", text, re.S)
    for addon in addons_taken(root):   # an add-on's skills too, `/spry-qa:explore` in spry/skills/qa-explore.md
        try:
            sources.append((f"spry-{addon}", f"{addon}-", addon_plugin(addon)))
        except SystemExit as e:   # not on this machine: what the last install wrote for it stays
            written.append(f"kept spry-{addon}'s skills as they were: {e}")
            for line in re.findall(rf"^- `/spry-{addon}:.*$", old.group(1) if old else "", re.M):
                kept.append(line)
                written += re.findall(r"→ `(spry/skills/[\w-]+\.md)`", line)
    for prefix, stem, folder in sources:
        for name in sorted(os.listdir(native(os.path.join(folder, "skills"))), key=natural_key):
            source = os.path.join(folder, "skills", name, "SKILL.md")
            if not os.path.isfile(native(source)):
                continue
            text = read(source).replace("two folders above this file's folder (`…/plugins/spry`)",
                                        f"`{plugin}` — a copy of spry's `plugins/spry`")
            text = text.replace("<this plugin>` — two folders above this file's\n  folder —", f"{folder}` —")
            description = (parse_front_matter(text)[0] or {}).get("description", "")
            path = os.path.join(root, "spry", "skills", f"{stem}{name}.md")
            short = re.split(r" — |\. |, ", description)[0].rstrip(".")
            if len(short) > 90:
                short = short[:90].rsplit(" ", 1)[0] + "…"
            listing.append(f"- `/{prefix}:{name}` — {short} → `spry/skills/{stem}{name}.md`")
            os.makedirs(native(os.path.dirname(path)), exist_ok=True)
            write(path, text)
            written.append(os.path.relpath(path, root).replace(os.sep, "/"))
    listing += kept
    block = ("When the person types `/spry:<name>`, or asks for what a skill below does, read its file "
             "and follow it. `$ARGUMENTS` in a skill means what they wrote after the command.\n\n"
             + "\n".join(listing))
    # A skill the plugin no longer has: its file goes, if the last install listed it, so nothing of a
    # project's own in spry/skills/ is touched.
    for gone in sorted(set(re.findall(r"→ `(spry/skills/[\w-]+\.md)`", old.group(1) if old else "")) - set(written)):
        if os.path.isfile(native(os.path.join(root, gone))):
            os.remove(native(os.path.join(root, gone)))
            written.append(f"removed {gone}")
    new = replace_block(text, "skills", block)
    if new is None:
        new = text.rstrip("\n") + "\n\n## spry skills\n\n<!-- spry:skills -->\n" + block + "\n<!-- /spry:skills -->\n"
    write(agents_md, new)
    written.append("AGENTS.md")
    return written


# ---------------------------------------------------------------- codeowners

def codeowners(project: Project) -> str:
    team = project.config.get("team", {})
    members, review = team.get("members", []), team.get("review", {})
    lines = ["# Generated by `spry.py codeowners` from team.review in spry/spry.config.json.",
             "# Change that, not this file. Later lines win, as GitHub reads them."]
    for pattern, roles in review.items():
        owners = sorted({"@" + m["github"] for m in members
                         if m.get("github") and set(m.get("roles", [])) & set(roles)})
        if not owners:
            project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                            f"team.review `{pattern}` names roles nobody has: {', '.join(roles)}", "warning")
            continue
        anchored = pattern if pattern.startswith(("/", "*")) else "/" + pattern
        lines.append(f"{anchored} {' '.join(owners)}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- draw

def _draw_hash(seed: str, counter: str, salt) -> int:
    import hashlib
    return int.from_bytes(hashlib.sha256(f"{seed}:{counter}:{salt}".encode()).digest()[:4], "big")


def draw(seed: str, counter: str, choices: list, mode: str, k: int = 1) -> list:
    """A choice that depends only on (seed, counter), so an exploratory walk can be replayed.

    A hash, not a random stream: no state to carry between shells, and the same pair gives the
    same answer on any machine, in any order."""
    if mode == "int":
        return [str(_draw_hash(seed, counter, "int") % k)]
    if not choices:
        raise SystemExit("nothing to draw from — pass one choice per line on stdin")
    order = list(choices)
    for i in range(len(order) - 1, 0, -1):
        j = _draw_hash(seed, counter, i) % (i + 1)
        order[i], order[j] = order[j], order[i]
    return {"pick": order[:1], "sample": order[:k], "shuffle": order}[mode]


def new_seed() -> str:
    import hashlib
    import random
    return hashlib.sha256(f"{time.time_ns()}:{random.random()}".encode()).hexdigest()[:12]


# ---------------------------------------------------------------- tests --slowest

def junit_paths(project: Project, junit: str | None = None) -> list:
    """The JUnit report files of `tests.junit` (or `junit`): a file, a folder or a glob."""
    import glob as globber
    pattern = junit or project.config.get("tests", {}).get("junit", "")
    if not pattern or pattern.startswith("<"):
        raise SystemExit("no JUnit report — set tests.junit in spry.config.json, or pass --junit <path>")
    base = os.path.join(project.root, pattern)
    paths = sorted(globber.glob(os.path.join(base, "**", "*.xml"), recursive=True)) if os.path.isdir(native(base)) \
        else sorted(globber.glob(base, recursive=True))
    if not paths:
        raise SystemExit(f"no report at {pattern} — run the full test suite first")
    return paths


def junit_cases(project: Project, junit: str | None = None) -> list:
    """[(seconds, file or class, test name)] from the JUnit report (`tests.junit`, or `junit`)."""
    import xml.etree.ElementTree as ElementTree
    cases = []
    paths = junit_paths(project, junit)
    for path in paths:
        try:
            tree = ElementTree.parse(path)
        except ElementTree.ParseError as e:
            raise SystemExit(f"{project.rel(path)} is not JUnit XML: {e}")
        for case in tree.iter("testcase"):
            try:
                seconds = float(case.get("time") or 0)
            except ValueError:
                seconds = 0.0
            where = case.get("file") or case.get("classname") or "?"
            cases.append((seconds, where, case.get("name") or "?"))
    return cases


def slowest(project: Project, junit: str | None = None, limit: int = 10) -> str:
    cases = junit_cases(project, junit)
    if not cases:
        return "no test cases in the report"
    total = sum(c[0] for c in cases)
    by_file: dict = {}
    for seconds, where, _ in cases:
        by_file[where] = by_file.get(where, 0) + seconds
    out = [f"{len(cases)} tests, {total:.1f}s in total", "", "Slowest tests:"]
    out += [f"  {s:7.2f}s  {w} — {n}" for s, w, n in sorted(cases, reverse=True)[:limit]]
    out += ["", "Slowest files:"]
    out += [f"  {s:7.2f}s  {w}" for w, s in sorted(by_file.items(), key=lambda p: -p[1])[:limit]]
    return "\n".join(out)


# ---------------------------------------------------------------- vendor

def vendor(root: str, force: bool = False) -> list:
    """Copy this plugin's process/ and this file into <root>/spry/. Returns what was written."""
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(os.path.dirname(here), "process")
    target = os.path.join(os.path.abspath(root), "spry")
    if not os.path.isdir(native(source)) or os.path.abspath(os.path.dirname(here)) == target:
        raise SystemExit("run `vendor` with the plugin's spry.py, not a project's copy")
    process_target = os.path.join(target, "process")
    if os.path.isdir(native(os.path.join(process_target, OVERLAY_LOCAL))):
        raise SystemExit("spry/process/local/ holds this project's overlays — take a new release with "
                         "`vendor --update`, which keeps them")
    if os.path.exists(native(process_target)) and not force:
        raise SystemExit("spry/process/ already exists — it may hold local process changes; "
                         "use /spry:update to merge, or --force to overwrite")
    if os.path.exists(native(process_target)):
        shutil.rmtree(process_target)
    shutil.copytree(source, process_target, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    overlay_save_manifest(root, {rel: overlay_text_hash(read(os.path.join(process_target, rel)))
                                 for rel in overlay_rel_files(process_target)})
    os.makedirs(native(os.path.join(target, "tool")), exist_ok=True)
    shutil.copy2(os.path.abspath(__file__), os.path.join(target, "tool", "spry.py"))
    return ["spry/process/", "spry/process/" + OVERLAY_MANIFEST, "spry/tool/spry.py"]


def vendor_tool_said(plugin: str, target: str) -> str:
    """` (release + 2 local patches)` when the project's tool is this release with its saved patches."""
    try:
        config = json.loads(read(os.path.join(target, "spry.config.json")))
        record = config.get("tool") or {}
        mine, theirs = tool_text(os.path.join(target, "tool", "spry.py")), tool_text(os.path.join(plugin, "tool", "spry.py"))
    except (OSError, ValueError, AttributeError):
        return ""
    n = int(tool_line(mine, "PATCHES") or 0)
    if not n:
        return ""
    if tool_hash(mine) == record.get("patched") and tool_hash(without_count(theirs)) == record.get("stock"):
        return f" (release {patches_said(n)})"
    return f" ({tool_line(mine, 'VERSION')} {patches_said(n)}; the plugin is {tool_line(theirs, 'VERSION')})"


def vendor_diff(root: str) -> list:
    """['changed: process/chat.md', 'new in spry: …', 'only in project: …'] — plugin vs project."""
    here = os.path.dirname(os.path.abspath(__file__))
    plugin = os.path.dirname(here)
    target = os.path.join(os.path.abspath(root), "spry")
    if not os.path.isdir(native(os.path.join(plugin, "process"))) or os.path.abspath(plugin) == target:
        raise SystemExit("run `vendor --diff` with the plugin's spry.py, not a project's copy")

    def files(base):
        out = {"process/" + rel for rel in overlay_rel_files(os.path.join(base, "process"),
                                                              skip=(OVERLAY_LOCAL, OVERLAY_STOCK))}
        if os.path.isfile(native(os.path.join(base, "tool", "spry.py"))):
            out.add("tool/spry.py")
        return out

    def mine(f):   # a file with overlays is compared by its stock copy: the overlays are the project's own
        stock = os.path.join(target, "process", OVERLAY_STOCK, f[len("process/"):])
        return stock if f.startswith("process/") and os.path.isfile(native(stock)) else os.path.join(target, f)

    ours, theirs = files(plugin), files(target)
    source = {f: os.path.join(plugin, f) for f in ours}
    for name in addons_taken(root):   # an add-on's files are its plugin's, not the project's own
        try:
            folder = addon_plugin(name)
        except SystemExit:
            continue
        for rel in overlay_rel_files(os.path.join(folder, "process")):
            ours.add("process/" + rel)
            source["process/" + rel] = os.path.join(folder, "process", rel)
    lines = [f"changed: {f}" + (vendor_tool_said(plugin, target) if f == "tool/spry.py" else "")
             for f in sorted(ours & theirs)
             if not (read(source[f]) == read(mine(f)) if mine(f) != os.path.join(target, f) or source[f] != os.path.join(plugin, f)
                     else filecmp.cmp(source[f], mine(f), shallow=False))]   # line ends aside: a checkout's, or spry's writes
    lines += [f"new in spry: {f}" for f in sorted(ours - theirs)]
    lines += [f"only in project: {f}" for f in sorted(theirs - ours)]
    return lines


# ---------------------------------------------------------------- add-ons

# An add-on is a plugin of its own beside spry's in the marketplace, `spry-<name>`: its skills, and the
# process files it vendors into spry/process/ as the core does, kept with the project's overlays.
ADDONS = {"qa": "QA scenarios and a seeded exploratory walk — /spry-qa:test-scenarios, /spry-qa:explore",
          "audit": "a security audit or a pre-launch review, with a ledger of findings — /spry-audit:audit"}
# A section the core no longer ships, kept for a project that has not taken its add-on:
# (file, section) → (the add-on's file, the add-on).
ADDON_MOVED = {("testing.md", "Explore"): ("explore.md", "qa")}


def addon_plugin(name: str, given: str | None = None) -> str:
    """Plugin `spry-<name>`'s folder: `given`, else beside this plugin — in a marketplace folder
    (`plugins/spry-<name>`) or in Claude Code's plugin cache (`spry-<name>/<version>`, this release's first)."""
    if name not in ADDONS:
        raise SystemExit(f"no add-on `{name}` — one of: " + ", ".join(ADDONS))
    plugin = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    found = [given] if given else [os.path.join(os.path.dirname(plugin), f"spry-{name}")]
    cache = os.path.join(os.path.dirname(os.path.dirname(plugin)), f"spry-{name}")
    if not given and os.path.isdir(native(cache)):
        versions = sorted(os.listdir(native(cache)), key=natural_key, reverse=True)
        found += [os.path.join(cache, v) for v in sorted(versions, key=lambda v: v != VERSION)]
    for path in found:
        try:
            manifest = json.loads(read(os.path.join(path, ".claude-plugin", "plugin.json")))
        except (OSError, ValueError):
            continue
        if manifest.get("name") == f"spry-{name}" and os.path.isdir(native(os.path.join(path, "process"))):
            return os.path.abspath(path)
    raise SystemExit(f"no spry-{name} plugin {'at ' + given if given else 'beside this one'} — install it: "
                     f"`claude plugin install spry-{name}@<marketplace>`")


def addons_taken(root: str) -> list:
    try:
        taken = json.loads(read(os.path.join(os.path.abspath(root), "spry", "spry.config.json"))).get("addons")
    except (OSError, ValueError, AttributeError):
        return []
    return [a for a in taken if isinstance(a, str)] if isinstance(taken, list) else []


def config_put(root: str, key: str, value) -> None:
    """Set one top-level key of spry.config.json, the rest of the file as it was."""
    path = os.path.join(os.path.abspath(root), "spry", "spry.config.json")
    text = read(path)
    block = f'"{key}": ' + json.dumps(value, indent=2, ensure_ascii=False).replace("\n", "\n  ")
    m = re.search(r'"' + re.escape(key) + r'"\s*:\s*(\[[^\[\]{}]*\]|\{[^{}]*\})', text)
    if m:
        text = text[:m.start()] + block + text[m.end():]
    else:
        end = text.rstrip().rfind("}")
        head = text[:end].rstrip()
        text = head + ("," if not head.endswith("{") else "") + "\n  " + block + "\n" + text[end:]
    if json.loads(text).get(key) != value:
        raise SystemExit(f"spry.config.json: could not write `{key}`")
    write(path, text)


def config_drop(root: str, key: str) -> None:
    """Take one top-level key out of spry.config.json, the rest of the file as it was."""
    path = os.path.join(os.path.abspath(root), "spry", "spry.config.json")
    text = read(path)
    want = {k: v for k, v in json.loads(text).items() if k != key}
    for m in re.finditer(r',?\s*"' + re.escape(key) + r'"\s*:\s*', text):
        try:
            _value, end = json.JSONDecoder().raw_decode(text, m.end())
            cut = text[:m.start()] + (text[end:] if m.group().startswith(",") else re.sub(r"^\s*,", "", text[end:]))
            if json.loads(cut) == want:   # the same name deeper in the file is not this key
                return write(path, cut)
        except ValueError:
            continue
    raise SystemExit(f"spry.config.json: could not take `{key}` out")


def addon_take(root: str, name: str, given: str | None = None, dry: bool = False) -> tuple:
    """(code, lines) — add-on `name`'s process files into spry/process/, as `vendor --update` takes the core's;
    its config keys added where the project has none; its name in `addons`."""
    source = addon_plugin(name, given)
    out = []
    try:
        theirs = json.loads(read(os.path.join(source, ".claude-plugin", "plugin.json"))).get("version")
    except (OSError, ValueError):
        theirs = None
    if theirs and theirs != VERSION:
        out.append(f"note: spry-{name} is {theirs} and this tool {VERSION} — update both plugins to one release")
    code, lines = overlay_take(root, dry, plugin=os.path.join(source, "process"))
    out += [f"spry-{name}: {line}" for line in lines]
    if dry:
        return code, out
    try:
        keys = json.loads(read(os.path.join(source, "config.json")))
        config = json.loads(read(os.path.join(os.path.abspath(root), "spry", "spry.config.json")))
    except (OSError, ValueError):
        keys, config = {}, {}
    for key, value in keys.items() if name not in addons_taken(root) else ():   # once: a key dropped since stays dropped
        if key not in config:
            config_put(root, key, value)
            out.append(f"spry-{name}: `{key}` added to spry.config.json — fill it in before its first run")
    taken = addons_taken(root)
    if name not in taken:
        config_put(root, "addons", taken + [name])
        out.append(f"spry-{name}: taken — `addons` in spry.config.json names it")
    return code, out


def addon_section(text: str, section: str):
    """`## <section>` and what is under it as a file of its own, each heading one level up; None without it."""
    lines = text.split("\n")
    start = next((i for i, line in enumerate(lines) if line.strip() == f"## {section}"), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    body = [line[1:] if re.match(r"^#{2,6} ", line) else line for line in lines[start:end]]
    while body and not body[-1].strip():
        body.pop()
    return (f"---\ntitle: {section}\nsummary: moved from the core's process files to an add-on; kept here, the "
            "project's\naudience: 8\n---\n" + "\n".join(body) + "\n")


def addon_keep_moved(root: str, dry: bool = False) -> tuple:
    """Before the core is taken: each section moving to an add-on the project has not taken, read from
    its file now. Returns a function that, after the take, writes it where the add-on keeps it."""
    process = overlay_dirs(root)[0]
    plugin = overlay_plugin_process(root)
    taken, kept = addons_taken(root), []
    manifest, overlaid = overlay_manifest(root), set(overlay_overlaid(root))
    for (rel, section), (target, name) in ADDON_MOVED.items():
        path, theirs = os.path.join(process, rel), os.path.join(plugin or "", rel)
        if name in taken or os.path.isfile(native(os.path.join(process, target))) or not os.path.isfile(native(path)):
            continue
        text = addon_section(read(path), section)
        # As the plugin wrote it, the kept file is recorded so, and the add-on's copy later replaces it; with the
        # project's overlays or edits in it, it is not, so taking the add-on keeps it and says so.
        stock = rel not in overlaid and rel in manifest and overlay_text_hash(read(path)) == manifest[rel]
        if text and not (os.path.isfile(native(theirs)) and addon_section(read(theirs), section)):
            kept.append((rel, section, target, name, text, stock))

    def after() -> list:
        out = []
        for rel, section, target, name, text, stock in kept:
            if addon_section(read(os.path.join(process, rel)), section) and not dry:
                continue   # the file was kept as it was: its section with it
            out.append(f"kept: {rel}'s *{section}* is now spry/process/{target}, this project's — the spry-{name} "
                       f"add-on's file; `kit addon {name}` takes the add-on's copy")
            if not stock:
                out.append(f"  it holds this project's own changes: taking spry-{name} later keeps it, to merge by hand")
            if not dry:
                write(os.path.join(process, target), text)
                if stock:
                    manifest = overlay_manifest(root)
                    manifest[target] = overlay_text_hash(text)
                    overlay_save_manifest(root, manifest)
        return out
    return after


def args_addon(p):
    p.add_argument("name", nargs="?", help="the add-on: " + "; ".join(f"{k} — {v}" for k, v in ADDONS.items()))
    p.add_argument("--from", dest="source", help="the add-on plugin's folder (default: beside this plugin)")
    p.add_argument("--root", dest="addon_root", help="the project (default: current folder)")
    p.add_argument("--dry-run", action="store_true", help="say what it would write, and write nothing")


def cmd_addon(project, args) -> int:
    root = args.addon_root or args.root or os.getcwd()
    if not args.name:
        taken = addons_taken(root)
        print("\n".join(f"{'taken' if k in taken else '-    '}  {k}: {v}" for k, v in ADDONS.items()))
        return 0
    code, lines = addon_take(root, args.name, args.source, args.dry_run)
    print("\n".join(lines))
    return code


command("addon", "take an add-on's process files into spry/process/: qa (scenarios, explore) or audit",
        args_addon, cmd_addon, needs="none")


# ---------------------------------------------------------------- scrub

def scrub(project: Project, path: str) -> list:
    """[(line, word)] — words private to this project still in a text meant to leave it."""
    words = set()
    if project.config.get("product"):
        words.add(project.config["product"])
    for member in project.config.get("team", {}).get("members", []):
        words |= {member.get("name", ""), member.get("github", "")}
    gloss_path, banned = glossary(project)
    words |= {b for b, _ in banned} | {t for _, t in banned}
    if os.path.isfile(native(gloss_path)):
        for _i, cells in table_rows(enumerate(read(gloss_path).split("\n"))):
            if cells and cells[0].lower() != "term" and not cells[0].startswith("<"):
                words.add(cells[0])
    words = sorted((w for w in words if w and len(w) > 1), key=len, reverse=True)
    patterns = [(re.compile(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", re.I), w) for w in words]
    patterns += [(re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "an email address"),
                 (re.compile(r"https?://\S+"), "a URL")]
    hits = []
    for n, line in enumerate(read(path).split("\n"), 1):
        for regex, word in patterns:
            for m in regex.finditer(line):
                hits.append((n, f"{m.group(0)} ({word})" if word.startswith("a") and " " in word else m.group(0)))
    return hits


# ---------------------------------------------------------------- commands

def args_vendor(p):
    p.add_argument("--force", action="store_true", help="overwrite an existing spry/process/")
    p.add_argument("--root", dest="vendor_root", help="the project to copy into (default: current folder)")
    p.add_argument("--diff", action="store_true", help="change nothing; list what differs from the plugin")
    p.add_argument("--update", action="store_true",
                   help="take the plugin's process files: untouched ones whole, ones with overlays built again, "
                        "ones edited in place kept (the tool comes with `patch apply`)")


def cmd_vendor(project, args) -> int:
    if args.diff:
        lines = vendor_diff(args.vendor_root or args.root or os.getcwd())
        print("\n".join(lines) or "same as the plugin")
        return 0
    if args.update:
        root = args.vendor_root or args.root or os.getcwd()
        moved = addon_keep_moved(root)
        code, lines = overlay_take(root)
        lines += moved()
        for name in addons_taken(root):   # each add-on taken, from its plugin beside this one
            try:
                more, said = addon_take(root, name)
            except SystemExit as e:
                more, said = 1, [f"spry-{name}: {e}"]
            code, lines = max(code, more), lines + said
        print("\n".join(lines or ["same as the plugin"]))
        return code
    for path in vendor(args.vendor_root or args.root or os.getcwd(), args.force):
        print("wrote: " + path)
    return 0


command("vendor", "copy process/ and the tool into a project (run the plugin's copy)",
        args_vendor, cmd_vendor, needs="none")


def args_scrub(p):
    p.add_argument("file")


def cmd_scrub(project, args) -> int:
    hits = scrub(project, args.file)
    for n, word in hits:
        print(f"{args.file}:{n}: {word}")
    print(f"{len(hits)} private word{'s' if len(hits) != 1 else ''}")
    return 1 if hits else 0


command("scrub", "private words still in a file meant to leave the project", args_scrub, cmd_scrub)


def args_proc(p):
    p.add_argument("file", help="e.g. slicing (spry/process/slicing.md)")
    p.add_argument("section", nargs="*", help="`##` headings to print, by their first words; none prints the whole file")
    p.add_argument("--list", action="store_true", help="the headings and their sizes")
    p.add_argument("--for", dest="skill", action="store_true",
                   help="`file` is a skill: everything it reads before it starts, in one call (" + ", ".join(PROC_FOR) + ")")


def cmd_proc(project, args) -> int:
    print(proc_for(project, args.file) if args.skill else proc(project, args.file, args.section, args.list), end="")
    return 0


command("proc", "a process file, or only the sections a skill needs", args_proc, cmd_proc, needs="light")


def args_find(p):
    p.add_argument("query", nargs="+")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--rebuild", action="store_true", help="rebuild the local index from scratch")


def cmd_find(project, args) -> int:
    hits = find(project, " ".join(args.query), args.limit, args.rebuild)
    for path, line, heading, snippet in hits:
        print(f"{path}:{line} · {heading}\n    {snippet}")
    if not hits:
        print("nothing found")
    return 0


command("find", "search spry/ and AGENTS.md", args_find, cmd_find)


def args_install(p):
    p.add_argument("--agent", default="generic", choices=AGENTS)
    p.add_argument("--root", dest="install_root", help="the project (default: current folder)")


def cmd_install(project, args) -> int:
    for path in install(args.install_root or args.root or os.getcwd(), args.agent):
        print("wrote: " + path)
    return 0


command("install", "put the skills in spry/skills/ and list them in AGENTS.md, for another agent (run the plugin's copy)",
        args_install, cmd_install, needs="none")


def args_codeowners(p):
    p.add_argument("--check", action="store_true", help="change nothing; exit 1 if it is stale")


def cmd_codeowners(project, args) -> int:
    text = codeowners(project)
    for p in project.problems:
        print(p)
    path = os.path.join(project.root, ".github", "CODEOWNERS")
    current = read(path) if os.path.isfile(native(path)) else None
    if args.check:
        print("up to date" if current == text else "stale: .github/CODEOWNERS")
        return 0 if current == text else 1
    if current != text:
        os.makedirs(native(os.path.dirname(path)), exist_ok=True)
        write(path, text)
        print("wrote: .github/CODEOWNERS")
    else:
        print("up to date")
    return 0


command("codeowners", "write .github/CODEOWNERS from team.review", args_codeowners, cmd_codeowners)


SLOW_GROWTH = 1.2   # a held test file warns again once it runs this much longer: run time moves with machine load


def report_file_seconds(project: Project) -> dict:
    """{test file, as the JUnit report names it: seconds} — the sum of its cases in the last report,
    a Windows path's `\\` read as `/`."""
    out: dict = {}
    for seconds, where, _name in junit_cases(project):
        where = where.replace("\\", "/")
        out[where] = out.get(where, 0) + seconds
    return out


def report_by_file(project: Project) -> dict:
    """`report_file_seconds` with each dotted class (pytest's `tests.test_lend.TestLend`, no `file`) summed
    into the file its module is: the module whose `.py` exists, else the parts before the first class."""
    out: dict = {}
    for where, seconds in report_file_seconds(project).items():
        if "/" not in where and "." in where and not re.search(r"\.(?:[cm]?[jt]sx?|py|go|rb|rs)$", where):
            parts = where.split(".")
            mods = [".".join(parts[:i]) for i in range(len(parts), 0, -1)]
            found = next((m for m in mods if os.path.isfile(native(os.path.join(project.root, *m.split("."))) + ".py")), None)
            if found is None:
                head = [x for x in parts]
                cut = next((i for i, x in enumerate(head) if x[:1].isupper()), len(head))
                found = ".".join(head[:cut]) or where
            where = found.replace(".", "/") + ".py"
        out[where] = round(out.get(where, 0) + seconds, 3)
    return out


def file_ceiling(project: Project) -> float:
    value = project.config.get("tests", {}).get("file_seconds") or 0
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def load_limits(project: Project) -> tuple:
    """(`tests.load_ratio`, `tests.load_seconds`): 2 and 20 unless set; a ratio of 0 turns the warning off."""
    conf = project.config.get("tests") if isinstance(project.config.get("tests"), dict) else {}
    out = []
    for key, default in (("load_ratio", 2), ("load_seconds", 20)):
        value = conf.get(key, default)
        out.append(value if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0 else default)
    return tuple(out)


def last_load(project: Project, branch: str | None = None, command: str | None = None) -> tuple:
    """(what, {package: [load, tests]}) of the last gate, on `branch` when given, that recorded a load
    split — or of the last `/spry:test-all` when `branch` is None and it is later; only `command`'s when
    given. (None, {}) when none did."""
    rows = [r for r in pace_steps(project) if isinstance(r.get("load"), dict) and r.get("load")
            and (command is None or r.get("command") == command)
            and (r.get("command") == "gate" and (branch is None or r.get("branch") == branch)
                 or r.get("command") == "test-all" and branch is None)]
    if not rows:
        return None, {}
    row = rows[-1]
    return ("the last gate" if row["command"] == "gate" else "the last whole-suite run"), row["load"]


def over_load(project: Project, split: dict) -> dict:
    """{package: ratio} of the packages in `split` past both of `load_limits`."""
    ratio, floor = load_limits(project)
    if not ratio:
        return {}
    return {p: round(lt[0] / max(lt[1], 0.1), 1) for p, lt in split.items()
            if isinstance(lt, list) and len(lt) == 2 and lt[0] > floor and lt[0] > ratio * lt[1]}


def load_held(project: Project) -> dict:
    """`spry/baseline.json`'s `load_share` — {package: its loading over its testing when held}."""
    found = read_baseline(project).get("load_share")
    return {k: v for k, v in found.items() if isinstance(v, (int, float))} if isinstance(found, dict) else {}


def load_findings(project: Project, split: dict | None = None) -> list:
    """Each package that, in `split` — else the last `/spry:test-all`'s —, spent more than `tests.load_ratio`
    × its testing time on loading, and more than `tests.load_seconds` — not held, or held and its ratio
    grown by a fifth (CH-219, CH-222)."""
    if split is None:
        _what, split = last_load(project, command="test-all")
    over = over_load(project, split)
    if not over:
        return []
    ratio, _floor = load_limits(project)
    held, out = load_held(project), []
    hint = STACK_HINTS["imports"][0] if STACK_HINTS.get("imports") else ""
    for package, now in sorted(over.items(), key=lambda kv: -split[kv[0]][0]):
        was = held.get(package)
        if was is not None and now <= was * SLOW_GROWTH:
            continue
        load, tests = split[package]
        name = f"`{package}`" if package else "the test run"
        out.append(f"{name} spent {load:.0f}s loading and {tests:.0f}s testing ({now:g}×)"
                   + (f", up from {was:g}× held" if was is not None else "")
                   + f", over `tests.load_ratio` ({ratio:g}×) — its tests load more than they test: import narrower "
                   + "paths than a package's root" + (f"; its heaviest imports: `{hint}`" if hint else ""))
    return out


def slow_tests_held(project: Project) -> dict:
    """`spry/baseline.json`'s `slow_tests` — {test file, as the report names it: seconds}: the files already over
    `tests.file_seconds` when it was set, each held at its time then."""
    found = read_baseline(project).get("slow_tests")
    return {k: v for k, v in found.items() if isinstance(v, (int, float))} if isinstance(found, dict) else {}


def hold_slow_tests(project: Project) -> str:
    """`tests --hold`: list in `spry/baseline.json` every test file the last JUnit report has over
    `tests.file_seconds`, at today's time, so `/spry:test-all` names one only when it grows; a new file meets
    the ceiling itself. The list is written again whole: a file now under the ceiling leaves it."""
    limit, (ratio, _floor) = file_ceiling(project), load_limits(project)
    if not limit and not ratio:
        raise SystemExit("set tests.file_seconds or tests.load_ratio first — nothing to hold")
    data, said = read_baseline(project), []
    if limit:
        over = {where: round(seconds, 1) for where, seconds in report_by_file(project).items() if seconds > limit}
        if over:
            data["slow_tests"] = over
        else:
            data.pop("slow_tests", None)
        said.append(f"held {len(over)} test file{'s' if len(over) != 1 else ''} over {limit:g}s in spry/baseline.json — "
                    "/spry:test-all names one when it grows by a fifth, or a new one is over" if over else
                    f"no test file is over {limit:g}s — nothing held")
    if ratio:
        what, split = last_load(project, command="test-all")   # a gate's runs under other sessions' load
        heavy = over_load(project, split)
        # a run that did not run a package says nothing of it: what is held for it stays
        kept = {p: v for p, v in load_held(project).items() if p not in split}
        if heavy or kept:
            data["load_share"] = dict(sorted({**kept, **heavy}.items()))
        else:
            data.pop("load_share", None)
        said.append(f"held {len(heavy)} package{'s' if len(heavy) != 1 else ''} over {ratio:g}× loading in {what} — "
                    "/spry:test-all names one when it grows by a fifth, or a new one is over" if heavy else
                    f"no package is over {ratio:g}× loading in {what}" if what else
                    "no whole-suite run has recorded its loading yet — nothing held")
    write_baseline(project, data)
    return "\n".join(said)


def report_unread(project: Project, since: float | None = None) -> str | None:
    """Why the JUnit report cannot speak for a run that started at `since`: none, unreadable, or older."""
    try:
        paths = junit_paths(project)
    except SystemExit as e:
        return str(e)
    if since is not None and max(os.path.getmtime(native(p)) for p in paths) < since:
        return f"the JUnit report at {project.config.get('tests', {}).get('junit')} is older than this run"
    return None


def slow_file_findings(project: Project, since: float | None = None) -> list:
    """Each test file over `tests.file_seconds` in the last JUnit report — not held, or held and grown by a
    fifth (CH-203, CH-222). None when the ceiling is off, or the report is missing or older than `since`."""
    limit = file_ceiling(project)
    if not limit or report_unread(project, since):
        return []
    try:
        seconds_of = report_by_file(project)
    except SystemExit:
        return []
    held, out = slow_tests_held(project), []
    for where, seconds in sorted(seconds_of.items(), key=lambda kv: -kv[1]):
        if seconds <= limit:
            continue
        was = held.get(where)
        if was is not None and seconds <= was * SLOW_GROWTH:
            continue
        out.append(f"`{where}` " + (f"grew from {was:.0f}s to {seconds:.0f}s" if was is not None else f"took {seconds:.0f}s")
                   + f", over `tests.file_seconds` ({limit:g}s) — split it (`tidy: split`)")
    return out


def suite_findings(project: Project, split: dict | None = None, since: float | None = None) -> list:
    """`/spry:test-all`'s findings on test growth (CH-222): the slow test files and the packages that load
    more than they test, each against what `tests --hold` keeps. Said in the run's report and in
    `status --daily`, never as a `!` on a pull request: a gate runs while other sessions load the machine,
    so its times say load as often as growth, and no one slice can act on them."""
    return slow_file_findings(project, since) + load_findings(project, split)


def args_tests(p):
    p.add_argument("--slowest", action="store_true", help="the slowest tests and files")
    p.add_argument("--record", nargs="+", metavar="PART=SECONDS", help="/spry:test-all: the whole suite's time, "
                   "each part's (and total= when the parts overlap), into the step log for the upkeep line")
    p.add_argument("--log", nargs="+", metavar="PART=FILE", help="with --record: each part's output, read for what "
                   "it spent loading against testing")
    p.add_argument("--hold", action="store_true", help="list the test files over tests.file_seconds and the packages "
                   "over tests.load_ratio in spry/baseline.json as they are today, so /spry:test-all names one only when it grows")
    p.add_argument("--all", action="store_true", help="run every part of the suite once, the failed files a second time, and keep "
                   "what still fails for this code: what merge-check asks under slices.story.test_all")
    p.add_argument("--junit", help="report file, folder or glob (default: tests.junit)")
    p.add_argument("--limit", type=int, default=10)


def cmd_tests(project, args) -> int:
    if args.record:
        print(test_all_record(project, args.record, args.log or []))
        return 0
    if args.hold:
        print(hold_slow_tests(project))
        return 0
    if args.all:
        return whole_suite(project)
    if not args.slowest:
        raise SystemExit("tests --all, tests --slowest, tests --hold, or tests --record part=seconds …")
    print(slowest(project, args.junit, args.limit))
    return 0


command("tests", "test-suite reports", args_tests, cmd_tests)


def args_draw(p):
    p.add_argument("seed", nargs="?")
    p.add_argument("counter", nargs="?", help="the step number; add 1 on every draw")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--seed", dest="new_seed", action="store_true", help="print a fresh seed")
    g.add_argument("--pick", action="store_true", help="one line from stdin")
    g.add_argument("--sample", type=int, metavar="K", help="K distinct lines from stdin")
    g.add_argument("--shuffle", action="store_true", help="every line from stdin, reordered")
    g.add_argument("--int", type=int, metavar="N", help="a number from 0 to N-1")


def cmd_draw(project, args) -> int:
    if args.new_seed:
        print(new_seed())
        return 0
    if args.seed is None or args.counter is None:
        print("draw needs <seed> <counter>", file=sys.stderr)
        return 2
    if args.int is not None:
        print("\n".join(draw(args.seed, args.counter, [], "int", args.int)))
        return 0
    choices = [line.strip() for line in sys.stdin.read().split("\n")
               if line.strip() and not line.strip().startswith("#")]
    mode = "pick" if args.pick else "shuffle" if args.shuffle else "sample"
    print("\n".join(draw(args.seed, args.counter, choices, mode, args.sample or 1)))
    return 0


command("draw", "a replayable choice for an exploratory walk", args_draw, cmd_draw, needs="none")
