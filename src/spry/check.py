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
    path = os.path.join(project.root, project.config.get("glossary", default("glossary")))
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


BUDGET_WARN = default("budget_warn")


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
    name = os.path.basename(path)
    record = falsify_record_lines(text) if project.slice_file.match(name) or project.sidecar_file.match(name) else 0
    generated = generated_block_lines(text)
    counted = len(lines) - record - generated
    left_out = ([f"{record} of the Falsify table"] if record else []) + ([f"{generated} of generated blocks"] if generated else [])
    near = budget_warn(project)
    for regex, limit, pattern in budgets:
        size = f"{counted} lines counted ({', '.join(left_out)} not counted)" if left_out else f"{len(lines)} lines"
        if regex.match(rel) and counted > limit:
            project.problem(path, len(lines), f"{size}, budget {limit} ({pattern}) — compact it: `proc --for compact` moves sections to the files that own them")
        elif regex.match(rel) and near and counted >= math.ceil(limit * near):
            # a file reaches its budget mid-slice, when nobody can stop to compact it: room is made first
            project.problem(path, len(lines), f"near budget: {size} of {limit} ({pattern}) — compact it before a "
                            "slice adds to it (`proc --for compact`)", level="warning")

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
        if item is None and rel != "AGENTS.md" and not project.sidecar_file.match(os.path.basename(path)):
            fm, start, errors = parse_front_matter(text)
            for line, message in errors:
                project.problem(path, line, message)
        check_text(project, path, text, fm or {}, banned_res, budgets, gloss_path)

    edited = unsaved_edit(project)
    if edited:
        project.problem(tool_path(project), 1, edited)
    for rel, level, message in overlay_status(project.root):
        project.problem(os.path.join(project.spry, "process", rel), 0, message, level)
    for _key, message, level in config_problems(project.config):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1, message, level)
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
                           "(the tool no longer reads the key)" if mode != "steps" and steps_max is None else ""), "warning")
    related = ((project.config.get("slices") or {}).get("steps") or {}).get("related")
    if related and not (isinstance(related, str) and "{files}" in related):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`slices.steps.related` is a command with `{files}` where the step's changed source files go, "
                        "e.g. " + ", ".join(f"`{h}`" for h in STACK_HINTS["related"]), "error")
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
    for n, runner in enumerate(falsify_conf.get("runners") or [], 1):   # CH-220: a stack's own word on a runner
        why = next((w for m in STACK_MODULES if m.runner_warning and isinstance(runner, dict)
                    and (w := m.runner_warning(project, runner))), "")
        if why:
            project.problem(os.path.join(project.spry, "spry.config.json"), 1, f"falsify runner {n}: {why}", "warning")
    conf = (project.config.get("team") or {}).get("approval")
    if conf is not None and (not isinstance(conf, dict) or conf.get("missing", "block") not in ("block", "warn")
                             or not isinstance(conf.get("exempt", []), list)):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`team.approval` is `{\"missing\": \"block\" or \"warn\", \"exempt\": [GitHub logins]}`")
    fresh = (project.config.get("slices") or {}).get("fresh_context")
    if fresh is not None and (isinstance(fresh, bool) or not isinstance(fresh, int) or fresh < 0):
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        f"`slices.fresh_context` is `{fresh}` — tokens of context, a whole number; 0 turns the check off")
    if "run" in project.config:
        project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                        "`run` is gone with `spry.py run`: a session follows `spry.py next`, and a slice's phases each "
                        "start fresh by `/clear` — remove the key", "warning")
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
        for n, word, dep, closed in waits_built(project, item):
            project.problem(item.doc, n, f"{waits_text(word, dep, closed)}: what it waits for is built — say what holds now", "warning")
    for item in project.items.values():
        level = str(item.fm.get("rigor", "")).strip()
        if level and level not in {str(n) for n in RIGOR_LEVELS}:
            project.problem(item.doc, 1, f"`rigor: {level}` — 0 (light where a slice fits `slices.light`) or 1; levels 2–5 are not built (§25)")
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
    shared = {}
    for kind, prefix in project.ids.items():
        shared.setdefault(prefix, []).append(kind)
    for prefix, kinds in sorted(shared.items()):
        if len(kinds) > 1:
            project.problem(os.path.join(project.spry, "spry.config.json"), 1,
                            f"`ids`: {' and '.join(kinds)} share the prefix `{prefix}`, so one type's folders read as "
                            f"the other's — give `ids.{kinds[-1]}` a prefix of its own")
    known = set(project.items) | set(project.decisions) | set(project.patterns)
    for item in project.items.values():
        for key in ("blocked_by", "related"):
            value = item.fm.get(key, [])
            if not isinstance(value, list):
                project.problem(item.doc, 1, f"`{key}` must be a list")
                continue
            for ref in value:
                if ref not in known:
                    project.problem(item.doc, 1, f"`{key}` names {ref}, which does not exist")
        if "estimate_lines" in item.fm and (item.type != "slice" or (item.fm["estimate_lines"] not in (None, "")
                                                                     and not str(item.fm["estimate_lines"]).startswith("<")
                                                                     and estimate_of(item) is None)):
            project.problem(item.doc, 1, "`estimate_lines` is for slices only (§15)" if item.type != "slice" else
                            f"`estimate_lines: {item.fm['estimate_lines']}` is not a whole number — the code lines "
                            "its steps summed to at /spry:slice, or empty")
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
        for line, message in order_problems(item) + absorbs_problems(project, item):
            project.problem(item.doc, line, message)
        if not gone(item):
            for ref in item.fm.get("blocked_by") if isinstance(item.fm.get("blocked_by"), list) else []:
                if ref in project.items and gone(project.items[ref]):
                    project.problem(item.doc, 1, f"`blocked_by` names {ref}, which is dropped — it never finishes; remove it")
    area_names = []
    for item in project.items.values():
        if "areas" in item.fm and not area_names:
            area_names.append(convention_names(project))
        for message in shaped_keys(project, item, area_names[0] if area_names else set()):
            project.problem(item.doc, 1, message)
    for item, message in absorbed_twice(project):
        project.problem(item.doc, 1, message)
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
    guide_checks(project)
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


def convention_names(project: Project) -> set:
    """What a story's `areas` may name: each convention page by its file name, and each folder under
    the conventions, so a page split into a folder with its own INDEX.md keeps its name."""
    names = {os.path.splitext(os.path.basename(path))[0] for kind, path, _fm, _text in guides(project) if kind == "convention"}
    for dirpath, dirnames, _files in walk_dir(os.path.join(project.spry, "knowledge", "conventions")):
        names.update(d for d in dirnames if not d.startswith("."))
    return names


def shaped_keys(project: Project, item: Item, areas: set) -> list:
    """CH-207: the two keys `/spry:new` writes on a story beside `blocked_by`. `areas` names the
    convention pages, by file name, of the module boundaries the story is expected to touch;
    `critical` names the criteria whose break loses data, money or access, or breaks the flow the
    idea names. Nothing reads either yet, so a wrong one is caught here, while the spec is fresh. A
    story already done keeps its areas unchecked: its pages may since have been split or renamed. A
    dropped story is never checked."""
    out = []
    if "areas" in item.fm and not gone(item):
        value = item.fm["areas"]
        if not isinstance(value, list):
            out.append("`areas` must be a list")
        elif not project.done(item):
            for name in value:
                if str(name) not in areas:
                    out.append(f"`areas` names `{name}`, which is no convention page — name a page in "
                               f"spry/knowledge/conventions/ by its file name, without `.md`")
    if "critical" in item.fm and not gone(item):
        value = item.fm["critical"]
        if item.type != "story":
            out.append(f"`critical` names a story's acceptance criteria, and {item.id} is a {item.type} — remove it")
        elif not isinstance(value, list):
            out.append("`critical` must be a list")
        else:
            for ac in value:
                found = item.acs.get(str(ac))
                if found is None and "/" in str(ac):
                    out.append(f"`critical` names {ac} — name the story's own criterion as `AC-n`, without the story")
                elif found is None:
                    out.append(f"`critical` names {ac}, which {item.id} does not have")
                elif found["dropped"]:
                    out.append(f"`critical` names {ac}, which is struck through — remove it")
    return out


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
        task = project.absorber(item) if item.type in ("task", "bug") else None
        if task is not None and task.id in live:
            out.append((task.id, None))   # CH-213: done only when the task that absorbs it is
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


def order_of(item: Item):
    """CH-212: the nearest `order:` on the item or above it — a positive whole number — or None."""
    for node in [item] + item.ancestors():
        value = node.fm.get("order")
        if isinstance(value, str) and value.isdigit() and int(value) > 0:
            return int(value)
    return None


def order_key(item: Item) -> tuple:
    """A sort key: items with an `order:` by it, then the rest. Sorted stably, the plan order stands
    between equals."""
    rank = order_of(item)
    return (rank is None, rank or 0)


def order_problems(item: Item) -> list:
    value = item.fm.get("order")
    if "order" not in item.fm or value in ("", None):
        return []
    if not (isinstance(value, str) and value.isdigit() and int(value) > 0):
        return [(1, f"`order: {value}` is not a positive whole number — 1 is first; `spry plan order` renumbers")]
    return []


def absorbs_problems(project: Project, item: Item) -> list:
    """CH-213: `absorbs:` on a task alone, a list of tasks and bugs that exist, none with slices of its own."""
    if "absorbs" not in item.fm:
        return []
    refs = item.fm.get("absorbs")
    if not isinstance(refs, list):
        return [(1, "`absorbs` must be a list — `absorbs: [B-7, T-9]`")]
    if not refs:
        return []
    if item.type != "task":
        return [(1, f"`absorbs` is for tasks alone — {item.id} is a {item.type}; record a task that absorbs "
                    f"them (`proc --for task`)")]
    out = []
    for ref in refs:
        kept = project.items.get(ref)
        if kept is None:
            out.append((1, f"`absorbs` names {ref}, which does not exist"))
        elif kept is item:
            out.append((1, f"`absorbs` names {item.id} itself"))
        elif kept.type not in ("task", "bug"):
            out.append((1, f"`absorbs` names {ref}, a {kept.type} — a task absorbs tasks and bugs alone"))
        elif project.counted(kept, "slice"):
            out.append((1, f"`absorbs` names {ref}, which has slices of its own — drop them, or take {ref} "
                           f"out of `absorbs`"))
        elif isinstance(kept.fm.get("absorbs"), list) and kept.fm["absorbs"]:
            out.append((1, f"`absorbs` names {ref}, which absorbs work itself — name what it absorbs here "
                           f"instead, so one task holds it all"))
    return out


def absorbed_twice(project: Project) -> list:
    """[(item, message)]: an item two live tasks absorb, and tasks that absorb each other."""
    by = {}
    for task in project.items.values():
        refs = task.fm.get("absorbs")
        if task.type == "task" and not gone(task) and task.state != "draft" and isinstance(refs, list):
            for ref in refs:
                if ref in project.items and ref != task.id:
                    by.setdefault(ref, []).append(task)
    out = []
    for ref, tasks in sorted(by.items(), key=lambda kv: natural_key(kv[0])):
        if len(tasks) > 1:
            out.append((tasks[-1], f"{ref} is absorbed by {' and '.join(t.id for t in tasks)} — one task absorbs it"))
    for ref in sorted(by, key=natural_key):
        item = project.items[ref]
        if item.type == "task" and project.absorber(item) is None:
            out.append((item, f"`absorbs` goes in a circle through {ref}, so none of it is ever done — "
                              f"take one out"))
    return out


def absorbs_note(project: Project, doc: str, item: Item) -> str:
    """` · absorbs B-7, T-9` after a task that absorbs work, linked — the backlog lists them there."""
    kept = [i for ref, task in project.absorbed().items() if task is item
            for i in [project.items[ref]] if not gone(i)]
    return (" · absorbs " + ", ".join(link(doc, i) for i in sorted(kept, key=lambda i: natural_key(i.id)))) if kept else ""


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


def closed_on(item: Item) -> str:
    """A slice's `closed:` date, or "" when it has none yet."""
    value = str(item.fm.get("closed") or "")
    return value if DATE.match(value) else ""


def backlog(project: Project) -> dict:
    """What to pick up: by `order:` (CH-212), the nearest on the item or above it; then in plan order —
    by top-level item; inside one, bugs, then tasks, then stories, each in tree order; slices by ID.
    An item a task absorbs (CH-213) is listed under that task, not as work of its own.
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
            if project.listed_under(unit) is not None and not project.counted(unit, "slice"):
                continue   # CH-213: listed under the task that absorbs it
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
    # CH-212: `order:` first, then the plan order, which a stable sort keeps between equals.
    for key in ("ready", "blocked", "planning"):
        out[key].sort(key=lambda row: order_key(row[0]))
    out["slicing"].sort(key=lambda row: (bool(row[2]), order_key(row[0])))  # what can be sliced now, then what waits
    out["progress"].sort(key=lambda row: (STAGES.index(row[2]), order_key(row[0])))  # finish what is planned first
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


def backlog_who(project: Project, item: Item, who: str | None = None) -> str:
    """The name a backlog row counts under, `"—"` for nobody: `who` for a row in progress, else its owner,
    else, for a slice, the owner of what it builds. A login and a name are the same member."""
    if who is None:
        who = owner_of(item) or (owner_of(item.parent) if item.type == "slice" and item.parent is not None else "")
    member = member_named(project, who) if who else None
    return member["name"] if member else who or "—"


def backlog_block(project: Project, doc: str, ready_only: bool = False, hide: set | None = None,
                  local: dict | None = None, stale=None, hide_types: set | None = None, for_owner: str = "",
                  items: dict | None = None, start: dict | None = None) -> str:
    """The backlog page: what is being built, what to build next, and what stands in the way. With
    `ready_only` the slices table is *Ready to build*, its blocked rows left out — what an agent
    choosing a slice reads. `hide` leaves out the rows under those top-level items (`serve`'s
    milestone picker), `hide_types` those of a kind of work, and `for_owner` keeps one person's alone
    (`"—"`: nobody's); a blocker among them is still named, so a row never loses why it waits. `local`
    (`serve` alone, `backlog_local`) adds what this clone's git history says: an *Added* column on every
    table, and on *In progress* since when the slice is at its stage; and a planned slice nobody owns
    shows the owner of what it builds. `items` is a `backlog(project)` already read. `stale(slice)` (the live views
    alone, never the generated page, which would change with the clock) marks a claim gone stale.
    `start` (`start_advice`, for the `backlog` command alone: its correction is read from git, so a saved page
    would go stale with every merge) adds *Start with* to the slices."""
    items = backlog(project) if items is None else items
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

    def shown(item, who=None):
        return (not (hide and ([item] + item.ancestors())[-1].id in hide)
                and not (hide_types and work_type(item) in hide_types)
                and (not for_owner or backlog_who(project, item, who).lower() == for_owner.lower()))

    def owner(item):
        above = item.parent if local and item.type == "slice" and not owner_of(item) else None
        if above is not None and owner_of(above):
            return f"{owner_of(above)} ({above.type})"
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
            task = project.listed_under(item) if item.type in ("task", "bug") else None
            labels = [where[n.id] for n in under(task or item) if n.id in where]
            label = min(labels, key=rank.index) if labels else "built, not yet proven"
        who = owner_of(item)
        return f"{link(doc, item)} · {label}" + (f" ({who})" if who else "")

    def blocked_by(waits):
        return "; ".join(status(b) for b in waits) or "—"

    def unblocks(item):
        """What waits on this slice, or on something it is part of."""
        out = []
        for node in [item] + [a for a in item.ancestors() if not project.done(a)]:
            for ident in [node.id] + [ref for ref, task in project.absorbed().items() if task is node]:
                out += [w for w in waiters.get(ident, []) if w not in out]
        return ", ".join(link(doc, w) for w in sorted(out, key=lambda w: natural_key(w.id))) or "—"

    def trail(item):
        return part_of(doc, item) + (absorbs_note(project, doc, item.parent) if item.type == "slice" and item.parent else "")

    def section(title, intro, head, rows):
        """A table whose rows are numbered from 1, so "SL-4, row 2 of Slices" is easy to say."""
        out = ["", f"### {title}", "", intro, ""]
        if not rows:
            return out + ["_None._"]
        if local:
            head += " Added |"
        rows = [f"{row} {local['added'](item)} |" if local else row for item, row in rows]
        cols = head.count("|") - 1
        return out + ["| # " + head, "|--:|" + "---|" * cols] + [f"| {n} {row}" for n, row in enumerate(rows, 1)]

    def slice_row(s, waits, blocked=True):
        covers = ", ".join(s.fm.get("covers") or []) or "—"
        return (f"| {link(doc, s)} | {work_type(s)} | {trail(s)} | {covers} | {owner(s)} | "
                + (f"{blocked_by(waits)} | " if blocked else "") + f"{unblocks(s)} |" + (f" {start_cell(s)} |" if start is not None else ""))

    def start_cell(s):
        skill, why = start.get(s.id, ("", ""))
        return f"`/spry:{skill}` — {why}".replace("|", "\\|") if skill else "—"

    start_head = " Start with |" if start is not None else ""
    start_intro = (" *Start with* is the skill to begin the slice with, and why; plan first anyway when another person or a "
                   "smaller model will build it. Both skills take the first row when given no ID.") if start is not None else ""

    def since(item, stage):
        said = local["since"](item, stage) if local else ""
        return f" · since {said}" if said else ""

    out = []
    def held(stage, who):
        return f"{who} (planned)" if stage == "needs a builder" and who else who or "—"

    out += section("In progress", "Being worked on now — open, or on a branch named for the slice. *Stage* is read from "
                   "the slice file at its branch's tip. Pick up those that *need a builder* (`/spry:slice-build SL-n`); "
                   "leave the rest to whoever holds them.",
                   "| Slice | Type | Part of | Stage | Who | Where | Unblocks |",
                   [(s, f"| {link(doc, s)} | {work_type(s)} | {trail(s)} | {stage}{since(s, stage)} | {held(stage, who)} | {branch}{stale(s) if stale else ''} | {unblocks(s)} |")
                    for s, branch, stage, who in items["progress"] if shown(s, who)])
    if ready_only:
        out += section("Ready to build", "Planned, and nothing they wait for is unfinished. The first row is next." + start_intro,
                       "| Slice | Type | Part of | Covers | Owner | Unblocks |" + start_head,
                       [(s, slice_row(s, [], False)) for s, _ in items["ready"] if shown(s)])
    else:
        out += section("Slices", "Planned slices: those ready to build first — the first row is next, and "
                       "`/spry:slice-open` with no ID offers it — then those *Blocked by* unfinished work, named "
                       "with where it stands and who owns it. *Unblocks* is what waits on the slice, or on "
                       "something it is part of — between two ready rows, the one that frees more." + start_intro,
                       "| Slice | Type | Part of | Covers | Owner | Blocked by | Unblocks |" + start_head,
                       [(s, slice_row(s, waits)) for s, waits in items["ready"] + items["blocked"] if shown(s)])
    out += section("Needs slicing", "Ready, but no slice is planned for all of it yet — `/spry:slice <ID>` splits it. "
                   "Those *Blocked by* unfinished work come last.",
                   "| Item | Type | Part of | Missing | Owner | Blocked by |",
                   [(i, f"| {link(doc, i)}{absorbs_note(project, doc, i)} | {work_type(i)} | {trail(i)} | {'slices' if need == 'slices' else 'a slice for ' + need} "
                    f"| {owner(i)} | {blocked_by(waits)} |") for i, need, waits in items["slicing"] if shown(i)])
    out += section("Needs planning", "Product's next step: finish a draft, or add what an item is still missing.",
                   "| Item | Type | Part of | Needs | Owner |",
                   [(i, f"| {link(doc, i)} | {work_type(i)} | {trail(i)} | {need} | {owner(i)} |")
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
                task = project.absorber(n) if n.type in ("task", "bug") else None
                dates = [closed_on(s) for s in project.counted(task if task and not project.counted(n, "slice") else n, "slice")]
                dates = dates if dates else [""]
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


# ---------------------------------------------------------------- generated blocks on a branch

BLOCK = re.compile(r"<!-- spry:(\w+) -->\n(.*?)<!-- /spry:\1 -->", re.S)


def block_drift(project: Project, base: str) -> list:
    """[(path, block name, line, the base's content)] for generated blocks this branch changed.

    Only CI on the main branch writes them, so a branch that commits its own copy conflicts with the
    next one CI writes. A block may match `base` as it is now or as it was where the branch forked —
    merging the main branch in brings CI's newer copy, and that is not drift."""
    if git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        return []
    fork = git(project.root, "merge-base", base, "HEAD").stdout.strip()
    refs = [base] + ([fork] if fork else [])
    touched = git(project.root, "diff", "--relative", "--name-only", fork or base, "--", "spry")
    out = []
    for rel in sorted(line for line in touched.stdout.split("\n") if line.endswith(".md")):
        path = os.path.join(project.root, rel)
        if not os.path.isfile(native(path)) or rel.startswith(("spry/process/", "spry/history/")):
            continue
        olds = [dict(BLOCK.findall(shown.stdout)) for shown in
                (git(project.root, "show", f"{ref}:./{rel}") for ref in refs) if shown.returncode == 0]
        if not olds:
            continue  # new on this branch: nothing on the main branch to conflict with
        text = read(path)
        for m in BLOCK.finditer(text):
            name, content = m.group(1), m.group(2)
            known = [old[name] for old in olds if name in old]
            if known and content not in known:
                out.append((path, name, text[:m.start()].count("\n") + 1, known[0]))
    return out


def changed_blocks(project: Project, base: str):
    for path, name, line, _ in block_drift(project, base):
        project.problem(path, line, f"`spry:{name}` block differs from {base} — it is written only on the main "
                                    f"branch; `spry plan index --restore {base}` puts it back, "
                                    f"`spry plan backlog --write` shows a fresh copy")


# ---------------------------------------------------------------- conventions and patterns by file (CH-206)

PATTERN_LINES = 15   # CH-204: a pattern past this many body lines is a convention page, not a pointer


def guides(project: Project) -> list:
    """[(kind, path, front matter, text)] of every convention page and pattern — what `brief` matches
    against a slice's files. A convention folder's INDEX.md is a map, not a page."""
    out = []
    for dirpath, dirnames, filenames in walk_dir(os.path.join(project.spry, "knowledge", "conventions")):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in sorted(filenames):
            if name.endswith(".md") and name != "INDEX.md":
                out.append(("convention", os.path.join(dirpath, name)))
    out += [("pattern", path) for _, path in sorted(project.patterns.items(), key=lambda kv: natural_key(kv[0]))]
    found = []
    for kind, path in out:
        text = project.readable(path)
        if text is not None:
            fm, _, _ = parse_front_matter(text)
            found.append((kind, path, fm or {}, text))
    return found


def applies_to(fm: dict):
    """The globs a page names in `applies_to`, or None when it names none — the template's `<glob>`
    is none."""
    value = fm.get("applies_to")
    pieces, globs = [g.strip().strip("\"'") for g in (value if isinstance(value, list) else [value] if isinstance(value, str) else [])], []
    for piece in pieces:   # the front matter splits `src/*.{ts,tsx}` at its comma: join it again
        if globs and globs[-1].count("{") > globs[-1].count("}"):
            globs[-1] += "," + piece
        else:
            globs.append(piece)
    globs = [g for g in globs if g and "<" not in g]
    return globs or None


def guides_for(project: Project, paths) -> list:
    """[(kind, path, fm, globs or None)] of the pages whose `applies_to` matches one of `paths`, and
    every page that names no `applies_to`: those are read for every change."""
    out = []
    for kind, path, fm, _ in guides(project):
        globs = applies_to(fm)
        if globs is None or any(glob_regex(g).match(p) for g in globs for p in paths):
            out.append((kind, path, fm, globs))
    return out


def guide_checks(project: Project):
    """Warnings on convention pages and patterns `brief` cannot place, and on patterns that do not
    hold: a cited P-n that does not exist, an exemplar that is gone, a pattern past PATTERN_LINES."""
    pages = guides(project)
    done = git(project.root, "ls-files", "-z")
    tracked = sorted(p for p in done.stdout.split("\0") if p) if done.returncode == 0 else None
    seen: dict = {}
    for kind, path, fm, text in pages:
        globs = applies_to(fm)
        if globs is None:
            project.problem(path, 1, f"no `applies_to`: `brief` lists this {kind} for every change — name the files "
                                     f"it governs, as globs", "warning")
        elif tracked is not None:
            for g in globs:
                if g not in seen:
                    seen[g] = glob_matches_any(g, tracked)
                if not seen[g]:
                    project.problem(path, 1, f"`applies_to` glob `{g}` matches no file in the repository", "warning")
        if kind != "pattern":
            continue
        exemplar = str(fm.get("exemplar") or "").strip().strip("`")
        if not exemplar or "<" in exemplar:
            project.problem(path, 1, "a pattern names its `exemplar`: the file that shows it best", "warning")
        elif not os.path.exists(native(os.path.join(project.root, exemplar))):
            project.problem(path, 1, f"`exemplar` {exemplar} does not exist — point it at the code that shows the "
                                     f"pattern now")
        _, start, _ = parse_front_matter(text)
        body = [l for l in strip_comments(text.split("\n")[start:]) if l.strip() and not l.startswith("# ")]
        if len(body) > PATTERN_LINES:
            project.problem(path, start + 1, f"{len(body)} lines — a pattern is at most {PATTERN_LINES}: when it "
                                             f"applies, the exemplar, the test shape, the guards; the rest is a "
                                             f"convention's", "warning")
    for item in project.items.values():
        if gone(item) or (item.type == "slice" and item.state == "closed"):
            continue   # history: a pattern removed later does not reopen what cited it
        for n, line in enumerate(item.text.split("\n")[item.body_start:], item.body_start + 1):
            for ident in pattern_refs(project, line):
                if ident not in project.patterns:
                    project.problem(item.doc, n, f"names {ident}, which is not a pattern in "
                                                 f"spry/knowledge/{FILED_IDS['pattern']}/")


def pattern_refs(project: Project, line: str) -> list:
    """The P-n a line cites — in a code span only when the span is the ID alone — no higher than the
    newest pattern's number: `ECDSA P-256` is a curve, and a project with no patterns cites none."""
    prefix = project.ids["pattern"]
    top = project._memo.get("pattern_top")
    if top is None:
        top = project._memo["pattern_top"] = max((int(p.rsplit("-", 1)[1]) for p in project.patterns), default=0)
    text = re.sub(r"`([^`]*)`", lambda m: m.group(1) if re.fullmatch(re.escape(prefix) + r"-\d+", m.group(1)) else "", line)
    found = re.findall(r"(?<![\w/-])" + re.escape(prefix) + r"-(\d+)\b", text)
    return [f"{prefix}-{m}" for m in found if int(m) <= top]


def glob_matches_any(glob: str, tracked: list) -> bool:
    """Whether a glob matches a path of the sorted list — only the paths under its literal prefix are
    tried, so 400 globs over 50,000 files stay well under a second."""
    rx, head = glob_regex(glob), re.split(r"[*?{\[]", glob, maxsplit=1)[0]
    at = bisect.bisect_left(tracked, head)
    while at < len(tracked) and tracked[at].startswith(head):
        if rx.match(tracked[at]):
            return True
        at += 1
    return False


def strip_comments(lines: list) -> list:
    """The lines outside `<!-- … -->` comments."""
    out, inside = [], False
    for line in lines:
        text = line
        if inside:
            if "-->" not in text:
                continue
            text, inside = text.split("-->", 1)[1], False
        while "<!--" in text:
            head, rest = text.split("<!--", 1)
            if "-->" in rest:
                text = head + rest.split("-->", 1)[1]
            else:
                text, inside = head, True
        out.append(text)
    return out


def ids_at(project: Project, ref: str) -> dict:
    """{"T-5": "spry/plan/…/T-5-x/README.md"} — every plan item, decision and pattern as committed at `ref`."""
    plan = project.rel(project.plan_dir)
    filed = {kind: project.rel(os.path.join(project.spry, "knowledge", sub)) for kind, sub in FILED_IDS.items()}
    done = git(project.root, "ls-tree", "-r", "--name-only", ref, "--", plan, *filed.values())
    out = {}
    for path in done.stdout.splitlines() if done.returncode == 0 else []:
        name, folder = os.path.basename(path), os.path.basename(os.path.dirname(path))
        kind = next((k for k, top in filed.items() if path.startswith(top + "/")), None)
        if kind:
            m = re.match(r"^(" + re.escape(project.ids[kind]) + r"-\d+)\b.*\.md$", name)
            ident = m.group(1) if m else None
        elif name == "README.md" and (m := project.item_dir.match(folder)) \
                and project.type_of_prefix.get(m.group(1)) not in (None, "slice", *FILED_IDS):
            ident = f"{m.group(1)}-{m.group(2)}"
        else:
            m = project.slice_file.match(name)
            ident = f"{project.ids['slice']}-{m.group(1)}" if m else None
        if ident:
            out.setdefault(ident, path)
    return out


def id_collisions(project: Project, base: str):
    """An ID this branch added that `base` also added since they forked, for something else — the
    duplicate `check` would only see after the merge, when the number is in branch names and trailers."""
    if git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        return
    fork = git(project.root, "merge-base", base, "HEAD").stdout.strip()
    if not fork:
        return  # a shallow clone or unrelated histories: every moved item would look new
    theirs, before = ids_at(project, base), ids_at(project, fork)
    here = {i.id: i.doc for i in project.items.values()} | dict(project.decisions) | dict(project.patterns)
    for ident, doc in sorted(here.items(), key=lambda kv: natural_key(kv[0])):
        there = theirs.get(ident)
        if there is None or ident in before:
            continue
        mine = project.rel(doc)
        if there == mine and git(project.root, "rev-parse", f"{base}:./{there}").stdout.strip() == \
                git(project.root, "hash-object", doc).stdout.strip():
            continue
        kind = project.type_of_prefix.get(ident.rsplit("-", 1)[0], "item")
        project.problem(doc, 1, f"{ident} is also {there} on {base} — both took the number. Merge {base} in, "
                                f"rename this one to `next {kind}`, and every place it is cited "
                                f"(`mint: main` takes numbers on the main branch, so this cannot happen)")


def restore_blocks(project: Project, base: str) -> list:
    """Put back the base's content in every generated block this branch changed. Returns the files."""
    changed = {}
    for path, name, _, content in block_drift(project, base):
        changed[path] = replace_block(changed.get(path) or read(path), name, content)
    for path, text in changed.items():
        write(path, text)
    return sorted(project.rel(p) for p in changed)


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


def estimate_changes(project: Project, base: str) -> None:
    """`check --base` (CH-215): an error for each slice past `planned` whose `estimate_lines` the branch
    changed, an empty one given a value included — it is set once, at /spry:slice, so the record
    compares the guess with what was built. A slice file new on the branch is not compared."""
    fork = fork_point(project, base)
    changed = git(project.root, "diff", "--relative", "--name-only", fork, "--", f"./{project.rel(project.plan_dir)}")
    paths = set(changed.stdout.split("\n")) if changed.returncode == 0 else set()
    for item in project.of_type("slice"):
        rel = project.rel(item.doc)
        if rel not in paths or item.state == "planned":
            continue
        before = git(project.root, "show", f"{fork}:./{rel}")
        if before.returncode != 0:
            continue
        fm, _, _ = parse_front_matter(before.stdout)
        then = str((fm or {}).get("estimate_lines") if (fm or {}).get("estimate_lines") is not None else "").strip()
        now = str(item.fm.get("estimate_lines") if item.fm.get("estimate_lines") is not None else "").strip()
        if now != then:
            project.problem(item.doc, 1, f"`estimate_lines` changed from {then or 'nothing'} to {now or 'nothing'} since {base} — it is "
                                         "set once, at /spry:slice; put it back (a slice over the cap is a `!` at the merge)")


def code_changed(project: Project, base: str) -> list:
    """Files outside spry/ that this branch changed since `base` — code, tests and configuration."""
    done = git(project.root, "diff", "--relative", "--name-only", f"{base}...HEAD", "--", ".", ":(exclude)spry")
    return [line for line in done.stdout.split("\n") if line.strip()] if done.returncode == 0 else []


def manual_reliance(text: str, home: str, story: str, ac: str) -> list:
    """[(line, what)] in `home`'s checks.md that rely on `story`'s `ac`: each scenario under
    covering it (`### AC-1 · …`, or `**Covers**`, another story's as `S-2/AC-2`), as its name and body
    up to the next scenario — so giving it an ID is no re-read — and each dated check-log row that runs it."""
    lines, want = text.split("\n"), ("" if story == home else story, ac)
    scenarios = checks_scenarios(text, home)
    mine = [sc for sc in scenarios if want in sc["covers"]]
    out = [(sc["line"], sc["text"]) for sc in mine]
    for i, row in check_log_rows(text):
        named, row_ac = row.get("scenario", ""), row.get("ac", "")
        if not row_ac and re.fullmatch(r"AC-\d+", named):
            row_ac, named = named, ""
        by_id = bool(TS_ID.match(named.strip().upper()))
        runs = (row_ac == ac and story == home) if row_ac and not by_id else any(sc in mine for sc in find_scenario(scenarios, named))
        if runs:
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
        homes = [story] + [h for h in dict.fromkeys(sc["home"] for sc in project.scenarios.get(story.id, [])) if h is not story]
        then_texts = {}
        for ac, text in new.items():
            ref = f"{story.id}/{ac}"
            if ac not in old or old[ac] == text:
                continue
            if project.tests.get(ref):
                tests = ", ".join(sorted({p for p, _, _ in project.tests[ref]}))
                project.problem(story.doc, story.acs[ac]["line"],
                                f"{ref} changed since {base}, and {tests} cite it — check they still prove it",
                                "warning")
            if story.acs[ac]["dropped"]:
                continue
            for home in homes:
                checks = os.path.join(home.folder, "checks.md")
                if not os.path.isfile(native(checks)):
                    continue
                if checks not in then_texts:
                    then_texts[checks] = git(project.root, "show", f"{fork}:./{project.rel(checks)}").stdout
                then = {w for _, w in manual_reliance(then_texts[checks], home.id, story.id, ac)}
                now = manual_reliance(read(checks), home.id, story.id, ac)
                rerun = any(w.startswith("log:") and w not in then and w[4:].strip("| ")[:10] >= forked_on
                            for _, w in now)
                stale = [(n, w) for n, w in now if w in then]
                if stale and not rerun:
                    at = ", ".join(str(n) for n, _ in stale)
                    where = "checks.md" if home is story else project.rel(checks)
                    todo = "log a new run" if all(w.startswith("log:") for _, w in stale) else \
                        "re-read those scenarios and change them, or log a new run"
                    project.problem(story.doc, story.acs[ac]["line"],
                                    f"{ref} changed since {base}, and {where}:{at} still check the old wording — "
                                    f"{todo}", "warning")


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


# ---------------------------------------------------------------- migration numbers (CH-188)

# A migration's number and name, from the file or folder under a `migrations` or `migrate` folder:
# `0042_add_due.sql`, `20261210182637_a_void.sql`, `000001_init.up.sql` (its `.down.sql` is the same
# migration), Diesel's `2024-01-01-000000_create_users/`.
MIGRATION_NAME = re.compile(r"^(\d+(?:[-_]\d+)*)_((?=[A-Za-z0-9]*[A-Za-z])[^.]+)")   # Laravel: 2024_01_01_000000_x
MIGRATION_FOLDER = re.compile(r"(?:^|/)(?:migrations|migrate)/([^/]+)")


def migration_entries(paths) -> dict:
    """{(folder, number): {name: entry}} for the migrations among `paths`, documents and tests aside."""
    out: dict = {}
    for path in paths:
        found = MIGRATION_FOLDER.search(path)
        if not found or path.endswith(".md") or path.startswith("spry/"):
            continue
        entry = found.group(1)
        named = MIGRATION_NAME.match(entry)
        if named:
            folder = path[:found.start(1)]
            out.setdefault((folder, named.group(1)), {}).setdefault(named.group(2), folder + entry)
    return out


def migration_clashes(project: Project, base: str) -> list:
    """[(path, message)]: a migration the branch added that shares its number with another in the same
    folder — the base's, or another the branch added. Merged, the runner refuses to load, or runs one
    and skips the other. Only what the branch brings: a pair already on the base (Django keeps both
    after `makemigrations --merge`) is history, and renaming an applied migration is not a fix."""
    done = git(project.root, "ls-files")
    theirs_done = git(project.root, "ls-tree", "-r", "--name-only", base, "--", ".")
    if done.returncode != 0 or theirs_done.returncode != 0:
        return []
    prefix = git(project.root, "rev-parse", "--show-prefix").stdout.strip()
    theirs_paths = {p[len(prefix):] if prefix and p.startswith(prefix) else p for p in theirs_done.stdout.split("\n")}
    mine, theirs = migration_entries(done.stdout.split("\n")), migration_entries(theirs_paths)
    out = []
    for key, names in sorted(mine.items()):
        # by name, the base's first: an `.up` and a `.down` of one name are one migration
        everyone = sorted({**names, **theirs.get(key, {})}.items(), key=lambda kv: (kv[1] not in theirs_paths, kv[1]))
        for name, entry in sorted(names.items()):
            if name in theirs.get(key, {}):
                continue
            other = next((e for n, e in everyone if n != name), None)
            if other:
                out.append((entry, f"`{entry}` takes the number {key[1]}, which "
                                   + (f"{base} already has as `{other}`" if other in theirs_paths
                                      else f"this branch also gives `{other}`") + " — renumber it"))
    return out


# ---------------------------------------------------------------- the floor guard (CH-183)

# A threshold's key, when a smaller number is a lower floor; a switch's key, when false is a lower one;
# and the words a rule's severity falls to.
FLOOR_NUMBER_KEY = re.compile(r"(?i)(?:lines|branches|functions|statements|fail_under|threshold|minimum|min_coverage|"
                              r"\bbreak\b|coverage)")
FLOOR_SWITCH_KEY = re.compile(r"(?i)(?:strict|noImplicit|noUnchecked|noUnused|noFallthrough|exactOptional|"
                              r"disallow|warn_unused|check_untyped|fail_on|\bfail\b)")
FLOOR_SETTING = re.compile(r"""^\s*["']?([\w.@/-]+)["']?\s*[:=]\s*(.*?)\s*,?\s*$""")
FLOOR_WEAKER = {"warn", "warning", "off", "ignore", "none", "info", "hint", "allow"}
FLOOR_ALLOW = re.compile(r"^\s*(?:[-*]\s+)?allow:\s*`?([^`\s]+)`?\s*(.*)$")
FLOOR_PATCHES = "spry/tool/patches/"
MIGRATION_DIRS = ("**/migrations/**", "**/migrate/**")


def floor_value(text: str):
    """A setting's value: a number, true or false, or a lower-case word; None when it is none of these."""
    text = text.strip().strip("\"'").strip()
    if re.fullmatch(r"-?\d+(?:\.\d+)?", text):
        return float(text)
    low = text.lower()
    return {"true": True, "false": False}.get(low, low if re.fullmatch(r"[a-z]+", low) else None)


def floor_lowered(key: str, old, new) -> bool:
    if isinstance(old, bool) or isinstance(new, bool):
        return old is True and new is not True and bool(FLOOR_SWITCH_KEY.search(key))
    if isinstance(old, float) and isinstance(new, float):
        return new < old and bool(FLOOR_NUMBER_KEY.search(key))
    if isinstance(old, float) and old == 2 and new in FLOOR_WEAKER:   # a rule at 2 (error) set to off or warn
        return True
    return old == "error" and (new in FLOOR_WEAKER or new in (0.0, 1.0))


def floor_allows(item) -> list:
    """[(path or glob, what)] from the work order's `allow: <file> <what>` lines, one under a step."""
    if item is None:
        return []
    return [(re.sub(r"^\./", "", m.group(1)).rstrip("/"), m.group(2).strip()) for line in item.text.split("\n")
            for m in [FLOOR_ALLOW.match(line)] if m]


def floor_breaches(project: Project, base: str, head: str = "HEAD", item="here") -> tuple:
    """([(path, line, what)], [(path, line, what, allowed by)]) — the floors the branch lowered against
    `base`, from the diff alone: a new suppression, a test file deleted or left with no assertion, a
    threshold lowered in a checker's config, a new or changed patch to spry's tool. A line the same
    diff removes elsewhere only moved. Let through: what the work order names in `allow:`; migrations;
    in a `chore(spry): update` branch, all but a patch; in a tidy or test-review task's slice, the
    tests it deletes or empties."""
    fork = git(project.root, "merge-base", base, head).stdout.strip()
    if not fork:
        return [], []
    found = []
    item = slice_here(project) if item == "here" else item
    subjects = git(project.root, "log", "--format=%s", f"{fork}..{head}").stdout.split("\n")
    update = any(s.startswith("chore(spry): update") for s in subjects)
    tidy = bool(item and item.parent and item.parent.type == "task"
                and str(item.parent.fm.get("tidy", "")).strip() in TIDY_KINDS + ("test-review",))
    migrations = [glob_regex(g) for g in MIGRATION_DIRS]
    tests = project._test_globs()
    status = git(project.root, "diff", "--name-status", "-M", "--relative", f"{fork}..{head}")
    rows = [(cells[0][:1], cells[-1]) for cells in (row.split("\t") for row in status.stdout.split("\n")) if len(cells) >= 2]
    gone = {posixpath.splitext(path)[0] for kind, path in rows if kind == "D"}
    for kind, path in rows:
        if path.startswith(FLOOR_PATCHES) and path.endswith(".patch") and kind in "AMR":
            found.append((path, 1, "a new or changed patch to spry's tool — a patch can change a check", True))
        elif kind == "D" and any(g.match(path) for g in tests) and not path.startswith("spry/") \
                and floor_subject(path) not in gone:   # a test whose code went with it lowered nothing
            found.append((path, 1, "test file deleted", False))
    diff = git(project.root, "diff", "--relative", "-U0", "--no-renames", f"{fork}..{head}", "--", ".", ":(exclude)spry")
    removed, added, current, at = {}, [], None, 0
    for line in diff.stdout.split("\n"):
        if line.startswith("--- "):   # a deleted or renamed file keeps its old path: what it held moved or went
            current = line[6:] if line.startswith("--- a/") else None
        elif line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else current
        elif line.startswith("@@"):
            hunk = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", line)
            at = int(hunk.group(1)) if hunk else 0
        elif current is None or line.startswith(("diff ", "index ")):
            continue
        elif line.startswith("-"):
            removed.setdefault(current, []).append(line[1:])
        elif line.startswith("+"):
            added.append((current, at, line[1:]))
            at += 1
    # a suppression the diff also removes, in any file, only moved
    moved = collections.Counter(unspaced(hit.group(0)) for lines in removed.values() for t in lines
                                for hit in [SUPPRESSION_LINE.search(t) if SUPPRESSION_LINE.pattern else None] if hit)
    quiet = [glob_regex(g) for g in (project.config.get("checks") or {}).get("docs", DEFAULT_DOCS)
             + (project.config.get("checks") or {}).get("generated", [])]
    by_file: dict = {}
    for path, at, text in added:
        by_file.setdefault(path, []).append((at, text))
        if any(g.match(path) for g in quiet):   # a document may name a suppression; a generated file is not written
            continue
        hit = SUPPRESSION_LINE.search(text) if SUPPRESSION_LINE.pattern else None
        if hit and ((REASONED_LINE.pattern and REASONED_LINE.search(text))
                    or text[max(0, hit.start() - 1):hit.start()] in ("`", "'", '"')):
            hit = None   # a narrow exception, the linter's own record — or a mention of one, quoted
        if hit and moved[unspaced(hit.group(0))] > 0:
            moved[unspaced(hit.group(0))] -= 1
        elif hit:
            found.append((path, at, f"new suppression `{hit.group(0).strip()}`", False))
    # A setting is matched by its key across every checker config the diff touches: moved from
    # `tsconfig.json` into the `tsconfig.base.json` it extends, it went nowhere.
    floor_paths = sorted(p for p in set(by_file) | set(removed) if FLOOR_FILE.pattern and FLOOR_FILE.match(posixpath.basename(p)))
    old: dict = {}
    for path in floor_paths:
        for text in removed.get(path, []):
            setting = FLOOR_SETTING.match(text)
            if setting and floor_value(setting.group(2)) is not None:
                old.setdefault(setting.group(1), (path, floor_value(setting.group(2))))
    for path in floor_paths:
        for at, text in by_file.get(path, []):
            setting = FLOOR_SETTING.match(text)
            if not setting or setting.group(1) not in old:
                continue
            was, now = old.pop(setting.group(1))[1], floor_value(setting.group(2))
            if now is not None and floor_lowered(setting.group(1), was, now):
                found.append((path, at, f"threshold lowered: `{setting.group(1)}` from {floor_said(was)} to {floor_said(now)}", False))
    for key, (path, was) in old.items():   # a setting removed outright falls to the checker's default
        if floor_lowered(key, was, False if isinstance(was, bool) else 0.0 if isinstance(was, float) else "off"):
            found.append((path, 1, f"threshold removed: `{key}` was {floor_said(was)}", False))
    for path in sorted(p for p in set(by_file) | set(removed) if any(g.match(p) for g in tests)):
        if removed.get(path) and any(ASSERTION_LINE.search(t) for t in removed[path]):
            before = git(project.root, "show", f"{fork}:./{path}")
            after = git(project.root, "show", f"{head}:./{path}")
            if (before.returncode == 0 and after.returncode == 0 and ASSERTION_LINE.search(before.stdout)
                    and not ASSERTION_LINE.search(after.stdout)):
                found.append((path, 1, "test file left with no assertion", False))
    # CH-196: a tool's own ratchet (`checks.baselines`) may not take a new entry — regenerating a clone
    # baseline lets every new clone through, and the tool that reads it never says so.
    ratchets = [glob_regex(g) for g in (project.config.get("checks") or {}).get("baselines") or []]
    # It is the count that may not rise: a clone tool keys its entries by a hash of the code, so a clone
    # that only moved comes back under a new key. A baseline the branch creates is being set up.
    renamed = {cells[-1]: cells[1] for cells in (row.split("\t") for row in status.stdout.split("\n"))
               if len(cells) == 3 and cells[0][:1] == "R"}
    for kind, path in rows if ratchets else []:
        if kind not in "MR" or not any(g.match(path) for g in ratchets):
            continue
        before = git(project.root, "show", f"{fork}:./{renamed.get(path, path)}")
        after = git(project.root, "show", f"{head}:./{path}")
        if before.returncode != 0 or after.returncode != 0:
            continue
        was, now = ratchet_entries(before.stdout), ratchet_entries(after.stdout)
        if sum(now.values()) > sum(was.values()):
            new = next(iter(now - was), "")
            found.append((path, 1, f"ratchet raised: {sum(was.values())} → {sum(now.values())} entries in a baseline the "
                                   f"checks read (`checks.baselines`)" + (f" — e.g. `{new[:60]}`" if new else ""), False))
    allows, refused, allowed = floor_allows(item), [], []
    for path, at, what, patch in found:
        named = next((f"`allow: {p}`" for p, _w in allows if p == path or glob_regex(p).match(path)), None)
        why = (named or ("a migration" if not patch and any(g.match(path) for g in migrations) else None)
               or ("a `chore(spry): update` branch" if update and not patch else None)
               or (f"a {item.parent.fm.get('tidy')} task's slice" if tidy and what.startswith("test file") else None))
        if why:
            allowed.append((path, at, what, why))
        else:
            refused.append((path, at, what))
    return refused, allowed


def ratchet_entries(text: str) -> collections.Counter:
    """What a baseline file holds, as countable entries: a JSON number counts as that many of its key,
    an array's each element (a record whole) and an object's each key one entry under its path; a file that is not JSON,
    one entry a non-empty line. Grown is what the newer file has more of."""
    out: collections.Counter = collections.Counter()
    try:
        data = json.loads(text)
    except ValueError:
        out.update(line.strip() for line in text.split("\n") if line.strip())
        return out

    def walk(value, at):
        if isinstance(value, bool) or value is None or isinstance(value, str):
            out[at + json.dumps(value)] += 1
        elif isinstance(value, (int, float)):
            out[at.rstrip("/")] += max(0, int(value))
        elif isinstance(value, dict):
            counts = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value.values())
            for key, inner in value.items():
                if isinstance(inner, (int, float)) and not isinstance(inner, bool) and not counts:
                    continue   # a number beside other kinds — a date, a line — is a field, not a count
                if not (at == "" and key in ("version", "$schema")):   # the file's format, not an entry
                    walk(inner, f"{at}{key}/")
        else:
            for inner in value:   # a record in a list — a clone with its lines — is one entry, its fields not counts
                if isinstance(inner, dict):
                    out[at + json.dumps(inner, sort_keys=True)] += 1
                else:
                    walk(inner, at)
    walk(data, "")
    return out


def floor_subject(path: str) -> str:
    """The file a test file is named for, without its extension: `src/a.test.ts` → `src/a`,
    `pkg/a_test.go` → `pkg/a`, `tests/test_a.py` → `tests/a`."""
    stem = posixpath.splitext(path)[0]
    folder, name = posixpath.split(stem)
    name = re.sub(r"(?:[._-](?:test|spec|integration))+$", "", re.sub(r"^test_", "", name))
    return posixpath.join(folder, name)


def floor_said(value) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, float):
        return f"{value:g}"
    return f"`{value}`"


def floor_guard(project: Project, base: str, log: bool = False) -> None:
    """`check --base`: an error for each floor the branch lowered, a warning for each the work order or
    the branch's kind lets through. Logged for `pace` when anything was found."""
    refused, allowed = floor_breaches(project, base)
    for path, at, what in refused:
        project.problem(os.path.join(project.root, path), at,
                        f"{what} since {base} — the floor guard refuses it: fix it, or name it in the work order "
                        f"as `allow: {path} <what>` under its step")
    for path, at, what, why in allowed:
        project.problem(os.path.join(project.root, path), at, f"{what} since {base} — let through: {why}", "warning")
    if log and (refused or allowed):
        pace_log(project, "floor", 0, refused=len(refused), allowed=len(allowed),
                 kinds=sorted({re.sub(r"[:`].*", "", w).strip() for _p, _a, w in refused}))


# ---------------------------------------------------------------- commands

def args_check(p):
    p.add_argument("--base", help="git ref the branch merges into: warns on cited criteria that changed, "
                                  "refuses generated blocks the branch changed")


def cmd_check(project, args) -> int:
    started = time.time()
    if args.base:
        changed_criteria(project, args.base)
        changed_blocks(project, args.base)
        id_collisions(project, args.base)
        step_warnings(project, args.base)
        estimate_changes(project, args.base)
        loosened_warnings(project, args.base)
        tidy_warnings(project, args.base)
        floor_guard(project, args.base, log=True)
        for path, message in migration_clashes(project, args.base):   # not in `check()`: a git call the gate need not pay
            project.problem(os.path.join(project.root, path), 1, message)
    problems = check(project)
    for p in problems:
        print(p)
    errors = sum(1 for p in problems if p.level == "error")
    patched = len(read_patches(project))
    own = tool_line(tool_text(tool_path(project)), "VERSION") if patched and os.path.isfile(native(tool_path(project))) else ""
    print(f"{errors} error{'s' if errors != 1 else ''}, {len(problems) - errors} warning{'s' if len(problems) - errors != 1 else ''}"
          + (f" · tool {version_said(own or '?', patched)}" if patched else ""))
    pace_log(project, "check", time.time() - started, errors=errors)
    return 1 if errors else 0


command("check", "consistency of the plan, knowledge and links", args_check, cmd_check)


def config_explain(config: dict, only: str | None = None, every: bool = False) -> list:
    """`spry config --explain`: each key the config sets — its value, its default when it differs, and what
    it means — then, with `every`, each key left at its default. A key spry never had is said so; a key a
    release retired warns until it is removed. `only` narrows to one key and the keys under it."""
    out, seen = [], set()

    def said(value) -> str:
        text = json.dumps(value, ensure_ascii=False)
        return text if len(text) <= 70 else text[:67] + "…"

    def walk(block, path):
        for name, value in block.items():
            key = f"{path}.{name}" if path else str(name)
            seen.add(key)
            if only and not (key == only or key.startswith(only + ".") or only.startswith(key + ".")):
                continue
            if key in CONFIG_RETIRED or any(key.startswith(r + ".") for r in CONFIG_RETIRED):
                out.append(f"{key} = {said(value)} — retired: check warns until it is removed")
                continue
            if key not in CONFIG_KEYS:
                out.append(f"{key} = {said(value)} — not a spry setting: check refuses it")
                continue
            kind, default_value, means = CONFIG_KEYS[key]
            if key == "hooks":
                on = hooks_on(config)
                out.append(f"hooks = {said(on)} — {means}")
                out.extend(f"  {'on ' if n in on else 'off'} {n} — {m}" for n, m in AGENT_HOOK_MEANS.items())
                continue
            if isinstance(value, dict) and "object" in kind.split("|"):
                walk(value, key)
                continue
            differs = default_value is not None and value != default_value
            out.append(f"{key} = {said(value)}" + (f" (default {said(default_value)})" if differs else
                                                    " (the default)" if value == default_value else "") + f" — {means}")

    walk(config if isinstance(config, dict) else {}, "")
    if every or only:
        rest = [(k, v) for k, v in CONFIG_KEYS.items() if k not in seen and v[0] != "object"
                and not any(k.startswith(s + ".") and CONFIG_KEYS.get(s, ("",))[0] != "object" for s in seen)
                and (not only or k == only or k.startswith(only + "."))]
        if rest:
            out.append("")
            out.append("Left at the default:" if not only else "Not set — the default:")
            out += [f"{k} = {said(d) if d is not None else 'off'} — {m}" for k, (_kind, d, m) in rest]
    if only and not out:
        near = [k for k in CONFIG_KEYS if only.lower() in k.lower()] or sorted(
            {k for k in CONFIG_KEYS for _ in difflib.get_close_matches(only.lower(), [k.lower(), k.rsplit(".", 1)[-1].lower()], 1, 0.8)})
        out.append(f"`{only}` is not a spry setting" + (" — did you mean " + ", ".join(f"`{k}`" for k in near[:5]) + "?" if near else ""))
    return out


def args_config(p):
    p.add_argument("--explain", nargs="?", const="", metavar="KEY",
                   help="what each key the config sets means, its default when it differs; a KEY narrows to it")
    p.add_argument("--all", action="store_true", help="also every key left at its default")


def cmd_config(project, args) -> int:
    lines = config_explain(project.config, args.explain or None, args.all)
    print("\n".join(lines) if lines else "the config sets nothing")
    return 1 if any(line.endswith("check refuses it") for line in lines) else 0


command("config", "what each config key means, its value and its default (--explain)", args_config, cmd_config, needs="light")


def cmd_coverage(project, args) -> int:
    print(coverage_block(project, os.path.join(project.spry, "COVERAGE.md")))
    return 0


command("coverage", "defined vs done for the whole plan, and what is built but not proven", None, cmd_coverage)


def args_backlog(p):
    p.add_argument("--section", action="append", metavar="NAME", help="only this section, by its first words (`in progress`, `slices`, `needs slicing`…; `ready` is the slices ready to build alone; `done` the finished items, newest first); repeatable")
    p.add_argument("--rows", type=int, metavar="N", help="at most N rows of each table")
    p.add_argument("--plain", action="store_true", help="links as their text alone, without the paths — for an agent choosing a slice")
    p.add_argument("--write", action="store_true", help="write the backlog, coverage and done pages for this working "
                   "tree to .spry/view/ (what `view` did)")
    p.add_argument("--since", help="with --write: only when the plan or a test changed since this commit (for git hooks)")


def claim_staleness(project: Project, fetch: bool = True):
    """For the live backlog: fetch the slice branches, pruning deleted ones, so *In progress* is the
    remote's (`serve` reads what is here); then a function marking a claim with no commit for
    `claims.stale_after` hours. Only a claim still at *planning* goes stale: once its work order is
    published, the build pushes at close, and taking it over is `take --force`, the person's call."""
    if not branch_claims(project):
        return None
    prefix = project.ids.get("slice", "SL").lower()
    if fetch:
        git(project.root, "fetch", "-q", "--prune", REMOTE, f"+refs/heads/{prefix}-*:refs/remotes/{REMOTE}/{prefix}-*")
    branches, limit = slice_branches(project), stale_hours(project)

    def stale(s: Item) -> str:
        ref = branches.get(s.id, "")
        if s.state == "closed" or not ref.startswith(REMOTE + "/"):
            return ""
        hours = commit_hours(project, ref)
        if hours < limit or stage_of(project, s, ref)[0] != "planning":
            return ""
        return f" · stale, {hours / 24:.0f} d idle — `claim {s.id} --take-stale`" if hours >= limit else ""
    return stale


def cmd_backlog(project, args) -> int:
    if args.write:
        if args.section or args.rows is not None or args.plain:
            raise SystemExit("--write writes every page; --section, --rows and --plain go without it")
        return cmd_view(project, args)
    if args.since:
        raise SystemExit("--since goes with --write")
    ready = any("ready to build".startswith(w.lower()) for w in args.section or [])
    done = [w for w in args.section or [] if w.lower() == "done"]
    rest = [w for w in args.section or [] if w not in done]
    page = ""
    if rest or not done:
        stale = claim_staleness(project)   # fetches the slice branches, which the advice then reads
        page = backlog_block(project, os.path.join(project.spry, "BACKLOG.md"), ready_only=ready, stale=stale,
                             start=start_advice(project))
    if done:  # the finished items, what `done` printed, as the backlog's last section
        page += "\n### Done\n\n" + done_block(project, os.path.join(project.spry, "DONE.md"))
    if args.section or args.rows is not None or args.plain:
        page = page_trim(page, args.section, args.rows, args.plain)
        if not page.strip():
            raise SystemExit("no such section — the backlog's: In progress, Slices (or Ready to build: the ready ones "
                             "alone), Needs slicing, Needs planning, Done")
    print(page)
    return 0


command("backlog", "what is being built, what to build next, and what stands in the way", args_backlog, cmd_backlog)


def cmd_done(project, args) -> int:
    print(done_block(project, os.path.join(project.spry, "DONE.md")))
    return 0


command("done", "finished stories, tasks and bugs, newest first, with the day each closed (`backlog --section done`)",
        None, cmd_done)


def args_index(p):
    g = p.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="change nothing; exit 1 if anything is stale")
    g.add_argument("--restore", metavar="BASE", help="on a branch: put back BASE's copy of every generated block it changed")


def cmd_index(project, args) -> int:
    if args.restore:
        for path in restore_blocks(project, args.restore):
            print("restored: " + path)
        return 0
    changed = index(project, dry=args.check)
    for p in project.problems:
        if p.level == "warning":
            print(p)
    for path in changed:
        print(("stale: " if args.check else "updated: ") + path)
    if args.check and changed:
        return 1
    if not changed:
        print("up to date")
    return 0


command("index", "regenerate marker blocks and INDEX.md files", args_index, cmd_index)
