# ---------------------------------------------------------------- check

def history_files(project: Project) -> list:
    """Documents kept from an earlier process, as they were: `spry/history/<source>/**/*.md`."""
    out, top = [], os.path.join(project.spry, "history")
    for dirpath, dirnames, filenames in walk_dir(top):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        if os.path.abspath(dirpath) != os.path.abspath(top):
            out += [os.path.join(dirpath, f) for f in filenames if f.endswith(".md")]
    return sorted(out)


def markdown_files(project: Project):
    """Every .md under spry/ except the copied process/, tool/ and skills/, and history kept as it
    was (`history_files`), plus AGENTS.md."""
    out = []
    agents = os.path.join(project.root, "AGENTS.md")
    if os.path.isfile(native(agents)):
        out.append(agents)
    for dirpath, dirnames, filenames in walk_dir(project.spry):
        rel = project.rel(dirpath)
        if rel in ("spry/process", "spry/tool", "spry/skills") or rel.startswith(("spry/process/", "spry/tool/", "spry/skills/", "spry/history/")):
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        out += [os.path.join(dirpath, f) for f in filenames if f.endswith(".md")]
    return sorted(out)


def glossary(project: Project):
    """[(banned phrase, preferred term)]."""
    path = os.path.join(project.root, project.config.get("glossary", "spry/knowledge/glossary.md"))
    if not os.path.isfile(native(path)):
        return path, []
    return path, glossary_terms(read(path))


def glossary_terms(text: str) -> list:
    out = []
    for _i, cells in table_rows(enumerate(text.split("\n"))):
        if len(cells) >= 3 and cells[0].lower() != "term":
            out += [(b.strip(), cells[0]) for b in cells[2].split(",") if b.strip() and not b.strip().startswith("<")]
    return out


def banned_patterns(banned: list) -> list:
    return [(re.compile(r"(?<![\w-])" + re.escape(b) + r"(?![\w-])", re.I), b, t) for b, t in banned]


def budget_patterns(project: Project) -> list:
    return [(glob_regex(g), n, g) for g, n in project.config.get("budgets", {}).items()]


BUDGET_WARN = 0.9


def budget_warn(project: Project) -> float:
    """`budget_warn`: the share of a file's budget at which `check` warns it is near — so it is
    compacted before a slice needs the room. 0 turns the warning off."""
    value = project.config.get("budget_warn", BUDGET_WARN)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise SystemExit(f"spry.config.json: budget_warn is a share of the budget, from 0 (off) to 1, not {value!r}")
    return float(value)


def check_text(project: Project, path: str, text: str, fm: dict, banned_res: list, budgets: list, gloss_path: str,
               exists=lambda path: os.path.exists(native(path))):
    """`check` of one document's text: budget, guides and placeholders, links, glossary words.
    `exists` says whether a link's target is there — on disk, or at a commit for `new` on the main branch."""
    rel = project.rel(path)
    lines = text.split("\n")

    # a slice's Falsify table and every generated block are written by the tool: no prose to move out of them
    record = falsify_record_lines(text) if project.slice_file.match(os.path.basename(path)) else 0
    generated = generated_block_lines(text)
    counted = len(lines) - record - generated
    left_out = ([f"{record} of the Falsify table"] if record else []) + ([f"{generated} of generated blocks"] if generated else [])
    near = budget_warn(project)
    for regex, limit, pattern in budgets:
        size = f"{counted} lines counted ({', '.join(left_out)} not counted)" if left_out else f"{len(lines)} lines"
        if regex.match(rel) and counted > limit:
            project.problem(path, len(lines), f"{size}, budget {limit} ({pattern}) — /spry:compact moves sections to the files that own them")
        elif regex.match(rel) and near and counted >= math.ceil(limit * near):
            # a file reaches its budget mid-slice, when nobody can stop to compact it: room is made first
            project.problem(path, len(lines), f"near budget: {size} of {limit} ({pattern}) — /spry:compact it before a "
                            "slice adds to it", level="warning")

    unfinished_ok = fm.get("state") in ("draft", "planned")
    if not unfinished_ok:
        in_fence = False
        for n, line in enumerate(lines, 1):
            if FENCE.match(line):
                in_fence = not in_fence
            if not in_fence and "<!-- guide:" in line:
                project.problem(path, n, "template guide left in a finished document")
        for n, line in prose(strip_blocks(text)):
            for m in PLACEHOLDER.finditer(line):
                word = m.group(1).split()[0].lower()
                if word not in HTML_TAGS and not m.group(1).startswith(("http", "/")):
                    project.problem(path, n, f"placeholder `<{m.group(1)}>` left in a finished document")

    visible = strip_blocks(text)
    skip = set()
    for _level, title, at, end in sections(visible):
        if title.lower() == "conflict check":
            skip.update(range(at + 1, end + 1))
    check_words = os.path.abspath(path) != os.path.abspath(gloss_path) and rel != "AGENTS.md"
    for n, line in prose(visible):
        for target in LINK.findall(line):
            if target.startswith(("http:", "https:", "mailto:", "#")):
                continue
            base = project.root if target.startswith("/") else os.path.dirname(path)
            resolved = os.path.normpath(os.path.join(base, target.split("#")[0].lstrip("/")))
            if not exists(resolved):
                project.problem(path, n, f"link to `{target}` does not resolve")
        if check_words and n not in skip:
            for regex, phrase, term in banned_res:
                if regex.search(line):
                    project.problem(path, n, f"`{phrase}` — the glossary says `{term}`")


def check(project: Project):
    gloss_path, banned = glossary(project)
    banned_res, budgets = banned_patterns(banned), budget_patterns(project)
    by_doc = {i.doc: i for i in project.items.values()}

    for path in markdown_files(project):
        rel = project.rel(path)
        if len(rel) > LONG_PATH:
            project.problem(path, 0, f"{len(rel)} characters from the repository root — Windows without long paths "
                                     f"stops at 260 in all: shorten a folder's slug (`git mv`)", "warning")
        text = project.readable(path)
        if text is None:
            continue
        item = by_doc.get(path)
        fm = item.fm if item else None
        start = item.body_start if item else 0
        if item is None and rel != "AGENTS.md":
            fm, start, errors = parse_front_matter(text)
            for line, message in errors:
                project.problem(path, line, message)
        check_text(project, path, text, fm or {}, banned_res, budgets, gloss_path)

    if "issue" in (project.config.get("slices") or {}):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`slices.issue` is gone: a slice no longer gets a GitHub issue — remove the key; "
                        "issues now link to the plan items they asked for (`link <item> --issue N`)", "warning")
    mode = (project.config.get("slices") or {}).get("mode")
    if mode is not None:
        steps_max = ((project.config.get("slices") or {}).get("steps") or {}).get("max")
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`slices.mode` is gone: every slice is built in steps — remove the key"
                        + ("; to keep one change a slice, as `split` did, set `slices.steps.max` to 1 "
                           "(until then the tool reads it as 1)" if mode != "steps" and steps_max is None else ""), "warning")
    related = ((project.config.get("slices") or {}).get("steps") or {}).get("related")
    if related and not (isinstance(related, str) and "{files}" in related):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`slices.steps.related` is a command with `{files}` where the step's changed source files go, "
                        "e.g. `npx vitest related --run {files}`", "error")
    falsify_conf = project.config.get("falsify") if isinstance(project.config.get("falsify"), dict) else {}
    cover_conf = falsify_conf.get("coverage") if isinstance(falsify_conf.get("coverage"), dict) else {}
    for n, runner in enumerate(falsify_conf.get("runners") or [], 1):
        if isinstance(runner, dict) and runner.get("named") and (runner.get("coverage") or cover_conf.get("command")) \
                and not named_coverage(runner, cover_conf):
            project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                            f"falsify runner {n} runs tests by name but its coverage runs whole files, so `suggest --whole` "
                            "makes controls for what every test in a changed file reaches, not only the changed tests — add "
                            + ("its `coverage_named`: its `coverage` command" if runner.get("coverage") else
                               "`falsify.coverage.named`: `falsify.coverage.command`") + " with `{names}`, as in its `named`",
                            "warning")
    conf = (project.config.get("team") or {}).get("approval")
    if conf is not None and (not isinstance(conf, dict) or conf.get("missing", "block") not in ("block", "warn")
                             or not isinstance(conf.get("exempt", []), list)):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`team.approval` is `{\"missing\": \"block\" or \"warn\", \"exempt\": [GitHub logins]}`")
    fresh = (project.config.get("slices") or {}).get("fresh_context")
    if fresh is not None and (isinstance(fresh, bool) or not isinstance(fresh, int) or fresh < 0):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        f"`slices.fresh_context` is `{fresh}` — tokens of context, a whole number; 0 turns the check off")
    run_conf = project.config.get("run")
    if run_conf is not None and (not isinstance(run_conf, dict) or run_conf.get("review", "ask") not in ("ask", *RUN_REVIEW)
                                 or not isinstance(run_conf.get("command", ["x"]), list) or not run_conf.get("command", ["x"])
                                 or not isinstance(run_conf.get("args", []), list)):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`run` is `{\"command\": [the agent's command], \"args\": [more arguments], \"models\": {phase: model}, "
                        "\"review\": \"ask\", \"b\", \"c\" or \"d\"}` — never `a`: the merge is the person's")
    rigor = project.config.get("rigor")
    if rigor is not None and (isinstance(rigor, bool) or rigor not in RIGOR_LEVELS):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        f"`rigor` is `{rigor}` — 0 (light where a slice fits `slices.light`) or 1; levels 2–5 are not built (§25)")
    light_conf = (project.config.get("slices") or {}).get("light")
    if light_conf is not None and (not isinstance(light_conf, dict)
                                   or not isinstance(light_conf.get("max_lines", 1), int) or isinstance(light_conf.get("max_lines", 1), bool)
                                   or light_conf.get("max_lines", 1) < 1 or not isinstance(light_conf.get("never", []), list)):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`slices.light` is `{\"max_lines\": <lines of code, 1 or more>, \"never\": [globs]}`")
    for item in project.items.values():
        kind = str(item.fm.get("tidy", "")).strip()
        if kind and (item.type != "task" or kind not in TIDY_KINDS):
            project.problem(item.doc, 1, f"`tidy: {kind}` — on a task, one of {', '.join(TIDY_KINDS)}: which side a "
                            "cleanup moves (§28)" if item.type == "task" else "`tidy:` is a task's field (§28)")
    for item in project.items.values():
        level = str(item.fm.get("rigor", "")).strip()
        if level and level not in {str(n) for n in RIGOR_LEVELS}:
            project.problem(item.doc, 1, f"`rigor: {level}` — 0 (light where a slice fits `slices.light`) or 1; levels 2–5 are not built (§25)")
    review = (project.config.get("slices") or {}).get("design_review")
    if review not in (None, True, False):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        f"`slices.design_review` is `{review}` — `true` or `false`")
    if "review" in (project.config.get("planning") or {}):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`planning.review` is gone: every new plan item is reviewed before it goes `ready` — remove the key",
                        "warning")
    if "progress" in project.config:
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`progress` is gone: `worktree list` shows each worktree's step and what its session is doing, "
                        "with no log — remove the key", "warning")
    if "pick" in (project.config.get("slices") or {}):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`slices.pick` is gone: `slice-open` with no ID lists the first four ready slices and recommends "
                        "none — remove the key", "warning")
    known = set(project.items) | set(project.decisions)
    for item in project.items.values():
        for key in ("blocked_by", "related"):
            value = item.fm.get(key, [])
            if not isinstance(value, list):
                project.problem(item.doc, 1, f"`{key}` must be a list")
                continue
            for ref in value:
                if ref not in known:
                    project.problem(item.doc, 1, f"`{key}` names {ref}, which does not exist")
        if item.type == "slice" and item.fm.get("closed") and not closed_on(item):
            project.problem(item.doc, 1, f"`closed: {item.fm['closed']}` is not a date — YYYY-MM-DD, the day the slice closed")
        if item.type == "slice" and item.state == "open" and not owner_of(item) \
                and not unset_if_template(item.fm.get("planned_by")):
            project.problem(item.doc, 1, f"open without an `owner:` — who is building it: `link {item.id} --owner`", "warning")
        for key in ("planned_by", "closed_by"):
            who = unset_if_template(item.fm.get(key))
            if key in item.fm and item.type != "slice":
                project.problem(item.doc, 1, f"`{key}` is for slices only (§27)")
            elif who and members(project) and member_named(project, who) is None:
                project.problem(item.doc, 1, f"`{key}: {who}` is not in team.members", "warning")
        if "issues" in item.fm:
            for line, message in issues_problems(item):
                project.problem(item.doc, line, message)
        needs_check = (item.type == "slice" and item.state in ("open", "closed")) or \
                      (item.type not in ("slice", "bug") and item.state == "ready")
        if needs_check:
            body = section_lines(item.text, "Conflict check")
            if body is None:
                project.problem(item.doc, 1, f"{item.state} without a `Conflict check` section — spry/process/conflicts.md")
            elif [line.strip() for _, line in body if line.strip() and not line.lstrip().startswith("<!--")] != ["None."]:
                if not any(CHECKED_LINE.match(line) for _, line in body):
                    project.problem(item.doc, (body[0][0] if body else 0) + 1,
                                    "conflict check has no `- Checked <date> against: …` line")
                for i, line in body:
                    if OPEN_FINDING.search(line):
                        project.problem(item.doc, i + 1, "conflict finding still open: " + line.strip(" -"))
        if item.type == "slice" and item.parent is not None and isinstance(item.fm.get("covers"), list):
            if item.parent.type == "story":
                for ac in item.fm["covers"]:
                    if ac not in item.parent.acs:
                        project.problem(item.doc, 1, f"covers {ac}, which {item.parent.id} does not have")
            elif item.fm["covers"]:
                project.problem(item.doc, 1, f"`covers` lists acceptance criteria, but {item.parent.id} is a "
                                             f"{item.parent.type}, not a story — leave `covers: []`: the slice "
                                             f"fixes what its {item.parent.type} says, and a test that re-proves a "
                                             f"story's criterion still cites it in its name")
        if item.type == "slice":
            for line, message in step_plan_problems(project, item, slice_steps(item.text)):
                project.problem(item.doc, line, message)
        if item.type == "bug":
            for ref in item.fm.get("breaks", []) if isinstance(item.fm.get("breaks"), list) else []:
                story_id, _, ac = ref.partition("/")
                story = project.items.get(story_id)
                if story is None or story.type != "story" or ac not in story.acs:
                    project.problem(item.doc, 1, f"`breaks` names {ref}, which does not exist")
            for ref in introduced_by(item):
                if getattr(project.items.get(ref), "type", None) != "slice":
                    project.problem(item.doc, 1, f"`introduced_by` names {ref}, which is not a slice — name the slice "
                                                 f"whose change brought the bug in, or leave it empty")
        if not gone(item):
            for ref in item.fm.get("blocked_by") if isinstance(item.fm.get("blocked_by"), list) else []:
                if ref in project.items and gone(project.items[ref]):
                    project.problem(item.doc, 1, f"`blocked_by` names {ref}, which is dropped — it never finishes; remove it")
    for source, chain in blocked_cycles(project):
        project.problem(source.doc, 1, f"`blocked_by` goes in a circle, so none of it can start: {chain}")

    for ref, hits in sorted(project.tests.items()):
        story_id, ac = ref.split("/")
        story = project.items.get(story_id)
        for path, line, _ in hits:
            if story is None or story.type != "story":
                project.problem(os.path.join(project.root, path), line, f"test cites {ref}, but there is no story {story_id}")
            elif ac not in story.acs:
                project.problem(os.path.join(project.root, path), line, f"test cites {ref}, but {story_id} has no {ac}")
            elif story.acs[ac]["dropped"]:
                project.problem(os.path.join(project.root, path), line, f"test cites {ref}, which is dropped", "warning")
    for path, line, ref in project.unproving:
        if ref not in project.tests:
            project.problem(os.path.join(project.root, path), line,
                            f"{ref} is cited outside a test's name (a comment or code), which proves nothing — "
                            f"put it in the test's title string", "warning")
    return project.problems


# ---------------------------------------------------------------- index

def link(from_doc: str, item: Item) -> str:
    target = os.path.relpath(item.doc, os.path.dirname(from_doc)).replace(os.sep, "/")
    return f"[{item.label}]({target})"


def children_block(project: Project, item: Item) -> str:
    parts = []
    kind = project.child_level(item.type)
    if kind == "slice":
        rows = item.kids("slice")
        if not rows:
            parts.append("_No slices yet._")
        elif item.type == "story":
            parts.append("| Slice | State | Covers |\n|---|---|---|")
            parts[-1] += "".join(f"\n| {link(item.doc, s)} | {project.slice_state(s)} | {', '.join(s.fm.get('covers', []) or []) or '—'} |" for s in rows)
        else:
            parts.append("| Slice | State |\n|---|---|")
            parts[-1] += "".join(f"\n| {link(item.doc, s)} | {project.slice_state(s)} |" for s in rows)
    elif kind:
        rows = item.kids(kind)
        if rows:
            table = f"| {kind.capitalize()} | State | Progress |\n|---|---|---|"
            table += "".join(f"\n| {link(item.doc, c)} | {c.state} | {project.progress(c)} |" for c in rows)
            parts.append(table)
        else:
            parts.append(f"_No {PLURAL[kind]} yet._")
    tasks, bugs = item.kids("task"), item.kids("bug")
    if tasks:
        table = "| Task | State | Progress |\n|---|---|---|"
        table += "".join(f"\n| {link(item.doc, t)} | {t.state} | {project.progress(t)} |" for t in tasks)
        parts.append(table)
    if bugs:
        table = "| Bug | Severity | State | Progress |\n|---|---|---|---|"
        table += "".join(f"\n| {link(item.doc, b)} | {b.fm.get('severity', '—')} | {b.state} | {project.progress(b)} |" for b in bugs)
        parts.append(table)
    return "\n\n".join(parts)


def proof_block(project: Project, story: Item) -> str:
    rows = [(ac, project.proof(story, ac)[1]) for ac, v in story.acs.items() if not v["dropped"]]
    out = "| AC | Proven by |\n|---|---|" + "".join(f"\n| {ac} | {how} |" for ac, how in rows) if rows else "_No acceptance criteria yet._"
    bugs = [b for b in project.of_type("bug") if not project.done(b) and b.state != "dropped"
            and any(r.startswith(story.id + "/") for r in (b.fm.get("breaks") or []))]
    for b in bugs:
        acs = ", ".join(r.split("/")[1] for r in b.fm["breaks"] if r.startswith(story.id + "/"))
        out += f"\n\nOpen bug: {link(story.doc, b)} breaks {acs}."
    return out


def top_block(project: Project, doc: str, deep: bool) -> str:
    first = project.levels[0]
    rows = [i for i in project.top if i.type == first]
    if not rows:
        return f"_No {PLURAL[first]} yet._"
    if deep:
        out = f"| {first.capitalize()} | Progress |\n|---|---|"
        for m in rows:
            stories = project.descendants(m, "story")
            plain = m.type == "story" or project.work_note(m)  # the stories are in it already
            progress, _, bugs = project.progress(m).partition(" · ") if project.open_bugs(m) and not plain else (project.progress(m), "", "")
            extra = f" · {sum(map(project.done, stories))} of {len(stories)} stories done" if not plain else ""
            out += f"\n| {link(doc, m)} | {progress}{extra}{' · ' + bugs if bugs else ''} |"
        return out
    out = f"| {first.capitalize()} | State | Progress |\n|---|---|---|"
    return out + "".join(f"\n| {link(doc, m)} | {m.state} | {project.progress(m)} |" for m in rows)


def coverage_block(project: Project, doc: str) -> str:
    """Defined vs done for the whole plan, and the gaps a total would hide."""
    def pct(done, total):
        return f"{round(100 * done / total)}%" if total else "—"

    def live(kind):
        return [i for i in project.of_type(kind) if i.state != "dropped"
                and not any(a.state == "dropped" for a in i.ancestors())]

    def criteria(story):
        return [a for a, v in story.acs.items() if not v["dropped"]]

    def started(item):
        """Some slice under it — or it, if a slice — is open or closed."""
        slices = [item] if item.type == "slice" else project.descendants(item, "slice")
        return any(s.state in ("open", "closed") for s in slices)

    def tally(items):
        done = sum(map(project.done, items))
        return done, sum(1 for i in items if not project.done(i) and started(i)), len(items)

    def table(levels, under=None):
        """The totals table, for the whole plan or for what sits under one top-level item."""
        def of(kind):
            return [i for i in live(kind) if under is None or under in i.ancestors()]
        rows = [(PLURAL.get(kind, kind).capitalize(), *tally(of(kind))) for kind in levels]
        acs = [(s, a) for s in ([under] if under and under.type == "story" else of("story"))
               for a in criteria(s)]
        rows.append(("Acceptance criteria proven", sum(1 for s, a in acs if project.proof(s, a)[0]), None, len(acs)))
        for kind in ("slice", "task", "bug"):
            label = {"slice": "Slices closed", "task": "Tasks", "bug": "Bugs fixed"}[kind]
            rows.append((label, *tally(of(kind))))
        rows.append(("All work: stories, tasks and bugs", *tally(of("story") + of("task") + of("bug"))))
        return ["| | Done | In progress | Defined | |", "|---|--:|--:|--:|--:|"] + [
            f"| {name} | {done} | {'—' if busy is None else busy} | {total} | {pct(done, total)} |"
            for name, done, busy, total in rows]

    stories = live("story")
    out = ["### Totals", "",
           "In progress: not done, and some slice under it is open or closed. A criterion is proven or not.", ""]
    out += table(project.levels)

    first = project.levels[0]
    tops = [i for i in project.top if i.type == first and i.state != "dropped"]
    out += ["", f"### By {first}", ""]
    if not tops:
        out.append(f"_No {PLURAL.get(first, first)} yet._")
    for m in tops:
        if project.done(m):
            out += [f"{link(doc, m)} — done.", ""]
        else:
            out += [f"#### {link(doc, m)} — {m.state}", ""] + table(project.levels[1:], m) + [""]
    if tops:
        out.pop()

    out += ["", "### Built, not proven", "",
            "Every slice is closed and these criteria still have no passing proof — no test names them "
            "in its title, and no manual check passed.", ""]
    gaps = []
    for s in stories:
        slices = project.counted(s, "slice")
        if s.state == "draft" or not slices or not all(map(project.done, slices)):
            continue
        missing = [a for a in criteria(s) if not project.proof(s, a)[0]]
        if missing:
            gaps.append(f"| {link(doc, s)} | {', '.join(missing)} |")
    out += ["| Story | Not proven |", "|---|---|"] + gaps if gaps else ["_None._"]

    out += ["", "### Cited outside a test's name", "",
            "Not proven, and cited only in a comment or in code. Moving the ID into the test's title "
            "string proves it.", ""]
    cited = {}
    for rel, line, key in project.unproving:
        cited.setdefault(key, []).append(f"{rel}:{line}")
    rows = []
    for key in sorted(cited, key=natural_key):
        sid, ac = key.split("/")
        s = project.items.get(sid)
        if not s or s.type != "story" or s not in stories or ac not in criteria(s) or project.proof(s, ac)[0]:
            continue
        where = cited[key]
        more = f" · {len(where) - 1} more" if len(where) > 1 else ""
        target = os.path.relpath(s.doc, os.path.dirname(doc)).replace(os.sep, "/")
        rows.append(f"| [{key}]({target}) {s.title} | `{where[0]}`{more} |")
    out += ["| Criterion | Cited at |", "|---|---|"] + rows if rows else ["_None._"]
    return "\n".join(out)


def slice_branches(project: Project) -> dict:
    """{"SL-2": "origin/sl-2-refuse-over-limit"} — local or remote-tracking branches named for a slice
    as `slice-open` names them: the slice's file name without `.md`, lower case."""
    done = git(project.root, "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes")
    if done.returncode != 0:
        return {}
    refs = sorted(done.stdout.split())
    out = {}
    for s in project.of_type("slice"):
        stem = os.path.basename(s.doc)[:-3].lower()
        found = next((r for r in refs if r.lower() == stem or r.lower().endswith("/" + stem)), None)
        if found:
            out[s.id] = found
    return out


def introduced_by(item: Item) -> list:
    """The slices a bug says brought it in (`introduced_by: SL-n`, or a list); empty when it does not say."""
    named = item.fm.get("introduced_by") or []
    return [named] if isinstance(named, str) else [n for n in named if n]


def gone(item: Item) -> bool:
    """Dropped, or under something dropped: it will never be done."""
    return item.state == "dropped" or any(a.state == "dropped" for a in item.ancestors())


def blocked_cycles(project: Project) -> list:
    """Waits that never end: [(the item whose `blocked_by` starts it, "SL-5 waits on SL-6, …")].
    An item is done only when what it counts is (`Project.done`), and waits on what it and anything
    above it names — so a slice that names its own story waits on itself."""
    live = {i.id: i for i in project.items.values() if not gone(i) and not project.done(i)}

    def edges(item):
        kind = project.child_level(item.type)
        out = [(c.id, None) for c in (project.counted(item, kind) if kind else []) if c.id in live]
        for node in [item] + item.ancestors():
            refs = node.fm.get("blocked_by") if isinstance(node.fm.get("blocked_by"), list) else []
            out += [(r, node) for r in refs if r in live]
        return out

    state, found, seen = {}, [], set()
    for start in sorted(live, key=natural_key):
        if start in state:
            continue
        state[start] = 1
        path, via, stack = [start], [], [iter(edges(live[start]))]
        while stack:
            step = next(stack[-1], None)
            if step is None:
                state[path.pop()] = 2
                stack.pop()
                if via:
                    via.pop()
            elif state.get(step[0]) == 1:
                at = path.index(step[0])
                ring, sources = path[at:] + [step[0]], via[at:] + [step[1]]
                named = frozenset((s.id, b) for b, s in zip(ring[1:], sources) if s is not None)
                if named not in seen:
                    seen.add(named)
                    chain = ", ".join(f"{a} needs {b}" if s is None else f"{a} waits on {b}" if s.id == a
                                      else f"{a} waits on {b}, as {s.id} does"
                                      for a, b, s in zip(ring, ring[1:], sources))
                    found.append((next(s for s in sources if s is not None), chain))
            elif step[0] not in state:
                state[step[0]] = 1
                path.append(step[0])
                via.append(step[1])
                stack.append(iter(edges(live[step[0]])))
    return found


def blockers(project: Project, item: Item) -> list:
    """Unfinished plan items named in `blocked_by` by the item or anything above it."""
    out = []
    for node in [item] + item.ancestors():
        refs = node.fm.get("blocked_by") if isinstance(node.fm.get("blocked_by"), list) else []
        out += [project.items[r] for r in refs if r in project.items and not project.done(project.items[r])
                and project.items[r] not in out]
    return out


def part_of(doc: str, item: Item) -> str:
    """Everything the item sits under, from the top: what it is part of, at a glance."""
    return " › ".join(link(doc, a) for a in reversed(item.ancestors())) or "—"


def work_type(item: Item) -> str:
    """What kind of work a row is: a slice's is what it builds — story, task or bug."""
    return item.parent.type if item.type == "slice" and item.parent is not None else item.type


DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def closed_on(item: Item) -> str:
    """A slice's `closed:` date, or "" when it has none yet."""
    value = str(item.fm.get("closed") or "")
    return value if DATE.match(value) else ""


def backlog(project: Project) -> dict:
    """What to pick up, in plan order: by top-level item; inside one, bugs, then tasks, then stories,
    each in tree order; slices by ID. Nothing here is typed — no priority field, no hand-kept queue.
    `blocked` holds slices alone; an item to slice carries what it waits on: (item, need, waits)."""
    branches = slice_branches(project)
    rank = {"bug": 0, "task": 1, "story": 2}
    out = {"progress": [], "ready": [], "blocked": [], "slicing": [], "planning": []}

    def live(item):
        return not gone(item)

    def walk(item):
        yield item
        for child in item.children:
            yield from walk(child)

    for top in project.top:
        nodes = [n for n in walk(top) if live(n)]
        for n in nodes:
            if n.type == "slice" or any(a.state == "draft" for a in n.ancestors()):
                continue
            kind = project.child_level(n.type) if n.type in project.levels else None
            if n.state == "draft":
                out["planning"].append((n, "finishing — it is a draft"))
            elif (kind and kind != "slice" and n.state == "ready" and not project.counted(n, kind)
                  and not (kind == "story" and (project.descendants(n, "task") or project.descendants(n, "bug")))):
                out["planning"].append((n, PLURAL[kind]))   # a feature planned as tasks and bugs alone is planned
        units = sorted((n for n in nodes if n.type in rank), key=lambda n: rank[n.type])
        for unit in units:
            if unit.state != "ready" or any(a.state == "draft" for a in unit.ancestors()) or project.done(unit):
                continue
            waiting = blockers(project, unit)
            slices = sorted(project.counted(unit, "slice"), key=lambda s: s.num)
            for s in slices:
                if claimed(s) or (s.state == "planned" and s.id in branches):
                    where = branch_of(s) or branches.get(s.id, "")
                    pr = s.fm.get("pr", "")
                    stage, who = stage_of(project, s, branches.get(s.id) or where)
                    out["progress"].append((s, f"`{where}`" + (f" · PR #{pr}" if str(pr).isdigit() else ""), stage, who))
                elif s.state == "planned":
                    late = waiting + [b for b in blockers(project, s) if b not in waiting]
                    out["blocked" if late else "ready"].append((s, late))
            if unit.type == "story":
                covered = {ac for s in slices for ac in (s.fm.get("covers") or [])}
                missing = [a for a, v in unit.acs.items() if not v["dropped"] and a not in covered]
                need = "slices" if not slices else ", ".join(missing) if missing else None
            else:
                need = None if slices else "slices"
            if need:
                out["slicing"].append((unit, need, waiting))
    out["slicing"].sort(key=lambda row: bool(row[2]))  # stable: what can be sliced now, then what waits
    out["progress"].sort(key=lambda row: STAGES.index(row[2]))  # stable: finish what is planned before starting more
    return out


def page_trim(text: str, sections: list | None = None, rows: int | None = None, plain: bool = False) -> str:
    """A generated page cut to what a reader asked for: only the `###` sections named (by their first
    words, ignoring case), at most `rows` rows of each table, and with `plain` each link as its text
    alone — most of a row is its links' paths, which an agent does not need to choose a slice."""
    parts = re.split(r"(?m)^(?=### )", text)
    if sections:
        wanted = [w.lower() for w in sections]
        parts = [part for part in parts if part.startswith("### ")
                 and any(part[4:].lower().startswith(w) for w in wanted)]
    if rows is not None:
        kept = []
        for part in parts:
            lines, out, n, cut = part.split("\n"), [], 0, 0
            for line in lines:
                if re.match(r"^\|\s*\d+\s*\|", line):
                    n += 1
                    if n > rows:
                        cut += 1
                        continue
                out.append(line)
            if cut:
                out.insert(len(out) - (1 if out and not out[-1] else 0), f"… and {cut} more")
            kept.append("\n".join(out))
        parts = kept
    out = "".join(parts)
    if plain:
        out = re.sub(r"\[([^\]]+)\]\([^)\s]+\)", r"\1", out)
    return out


def backlog_block(project: Project, doc: str, ready_only: bool = False, hide: set | None = None) -> str:
    """The backlog page: what is being built, what to build next, and what stands in the way. With
    `ready_only` the slices table is *Ready to build*, its blocked rows left out — what an agent
    choosing a slice reads. `hide` leaves out the rows under those top-level items (`serve`'s
    milestone picker); a blocker under one is still named, so a row never loses why it waits."""
    items = backlog(project)
    where = {}
    for key, label in (("planning", "needs planning"), ("slicing", "needs slicing"), ("blocked", "blocked"),
                       ("ready", "ready to build"), ("progress", "in progress")):
        where.update({row[0].id: label for row in items[key]})
    rank = ["in progress", "ready to build", "blocked", "needs slicing", "needs planning"]
    waiters = {}
    for i in project.items.values():
        if not gone(i) and not project.done(i):
            for ref in i.fm.get("blocked_by") if isinstance(i.fm.get("blocked_by"), list) else []:
                waiters.setdefault(ref, []).append(i)

    def shown(item):
        return not hide or ([item] + item.ancestors())[-1].id not in hide

    def owner(item):
        return owner_of(item) or "—"

    def under(item):
        yield item
        for child in item.children:
            yield from under(child)

    def status(item):
        """Where a blocker stands, in this page's words, and who owns it."""
        if gone(item):
            label = "dropped"
        elif any(a.state == "draft" for a in [item] + item.ancestors()):
            label = "needs planning"
        else:
            labels = [where[n.id] for n in under(item) if n.id in where]
            label = min(labels, key=rank.index) if labels else "built, not yet proven"
        who = owner_of(item)
        return f"{link(doc, item)} · {label}" + (f" ({who})" if who else "")

    def blocked_by(waits):
        return "; ".join(status(b) for b in waits) or "—"

    def unblocks(item):
        """What waits on this slice, or on something it is part of."""
        out = []
        for node in [item] + [a for a in item.ancestors() if not project.done(a)]:
            out += [w for w in waiters.get(node.id, []) if w not in out]
        return ", ".join(link(doc, w) for w in sorted(out, key=lambda w: natural_key(w.id))) or "—"

    def trail(item):
        return part_of(doc, item)

    def section(title, intro, head, rows):
        """A table whose rows are numbered from 1, so "SL-4, row 2 of Slices" is easy to say."""
        out = ["", f"### {title}", "", intro, ""]
        if not rows:
            return out + ["_None._"]
        cols = head.count("|") - 1
        return out + ["| # " + head, "|--:|" + "---|" * cols] + [f"| {n} {row}" for n, row in enumerate(rows, 1)]

    def slice_row(s, waits, blocked=True):
        covers = ", ".join(s.fm.get("covers") or []) or "—"
        return (f"| {link(doc, s)} | {work_type(s)} | {trail(s)} | {covers} | {owner(s)} | "
                + (f"{blocked_by(waits)} | " if blocked else "") + f"{unblocks(s)} |")

    out = []
    def held(stage, who):
        return f"{who} (planned)" if stage == "needs a builder" and who else who or "—"

    out += section("In progress", "Being worked on now — open, or on a branch named for the slice. *Stage* is read from "
                   "the slice file at its branch's tip. Pick up those that *need a builder* (`/spry:slice-build SL-n`); "
                   "leave the rest to whoever holds them.",
                   "| Slice | Type | Part of | Stage | Who | Where | Unblocks |",
                   [f"| {link(doc, s)} | {work_type(s)} | {trail(s)} | {stage} | {held(stage, who)} | {branch} | {unblocks(s)} |"
                    for s, branch, stage, who in items["progress"] if shown(s)])
    if ready_only:
        out += section("Ready to build", "Planned, and nothing they wait for is unfinished. The first row is next.",
                       "| Slice | Type | Part of | Covers | Owner | Unblocks |",
                       [slice_row(s, [], False) for s, _ in items["ready"] if shown(s)])
    else:
        out += section("Slices", "Planned slices: those ready to build first — the first row is next, and "
                       "`/spry:slice-open` with no ID offers it — then those *Blocked by* unfinished work, named "
                       "with where it stands and who owns it. *Unblocks* is what waits on the slice, or on "
                       "something it is part of — between two ready rows, the one that frees more.",
                       "| Slice | Type | Part of | Covers | Owner | Blocked by | Unblocks |",
                       [slice_row(s, waits) for s, waits in items["ready"] + items["blocked"] if shown(s)])
    out += section("Needs slicing", "Ready, but no slice is planned for all of it yet — `/spry:slice <ID>` splits it. "
                   "Those *Blocked by* unfinished work come last.",
                   "| Item | Type | Part of | Missing | Owner | Blocked by |",
                   [f"| {link(doc, i)} | {work_type(i)} | {trail(i)} | {'slices' if need == 'slices' else 'a slice for ' + need} "
                    f"| {owner(i)} | {blocked_by(waits)} |" for i, need, waits in items["slicing"] if shown(i)])
    out += section("Needs planning", "Product's next step: finish a draft, or add what an item is still missing.",
                   "| Item | Type | Part of | Needs | Owner |",
                   [f"| {link(doc, i)} | {work_type(i)} | {trail(i)} | {need} | {owner(i)} |"
                    for i, need in items["planning"] if shown(i)])
    return "\n".join(out[1:])


def finished(project: Project) -> list:
    """[(item, date)] — every finished story, task and bug, newest first; undated ones last, in plan
    order. The date is the day its last slice closed, or "" when a slice it counts has no `closed:`."""
    def walk(item):
        yield item
        for child in item.children:
            yield from walk(child)

    out = []
    for top in project.top:
        for n in walk(top):
            if n.type in ("story", "task", "bug") and not gone(n) and project.done(n):
                dates = [closed_on(s) for s in project.counted(n, "slice")]
                out.append((n, max(dates) if all(dates) else ""))
    return sorted(out, key=lambda row: row[1], reverse=True)


def done_block(project: Project, doc: str) -> str:
    """The done page: what is finished, newest first."""
    rows = finished(project)
    if not rows:
        return "_Nothing done yet._"
    out = ["| # | Item | Type | Part of | Closed |", "|--:|---|---|---|---|"]
    out += [f"| {n} | {link(doc, i)} | {i.type} | {part_of(doc, i)} | {date or '—'} |"
            for n, (i, date) in enumerate(rows, 1)]
    return "\n".join(out)


