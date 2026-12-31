# ---------------------------------------------------------------- owners and work

def unset_if_template(owner) -> str:
    """An `owner:` value — empty while it is still the template's `<name>`."""
    owner = str(owner or "").strip()
    return "" if owner.startswith("<") else owner


def owner_of(item: Item) -> str:
    """An item's `owner:` — empty while it is still the template's `<name>`. A slice's is who built it."""
    return unset_if_template(item.fm.get("owner"))


def members(project: Project) -> list:
    return [m for m in project.config.get("team", {}).get("members", []) if isinstance(m, dict) and m.get("name")]


def member_named(project: Project, who: str) -> dict | None:
    """The team member a name or a GitHub login stands for, ignoring case."""
    who = who.strip().lower()
    return next((m for m in members(project) if who in (m["name"].lower(), str(m.get("github") or "").lower())), None)


def whoami(project: Project) -> str | None:
    """The person at this clone, as `owner:` names them: their `team.members` name, found by git's
    user.name or the start of user.email; solo, git's user.name. None when neither says."""
    said = [git(project.root, "config", key).stdout.strip() for key in ("user.name", "user.email")]
    if not members(project):
        return said[0] or None
    for word in (said[0], said[1].split("@")[0]):
        found = member_named(project, word) if word else None
        if found:
            return found["name"]
    return None


def resolve_owner(project: Project, given: str) -> str:
    """`--owner NAME` as `owner:` writes it — a member's name, given by name or login — or, bare, `whoami`."""
    names = ", ".join(m["name"] for m in members(project))
    if not given:
        me = whoami(project)
        if me is None:
            raise SystemExit("who is building this? git's user.name and user.email match no one in team.members "
                             f"— pass --owner <name>, one of: {names}" if names else
                             "who is building this? git has no user.name — pass --owner <name>")
        return me
    if not members(project):
        return given.strip()
    found = member_named(project, given)
    if found is None:
        raise SystemExit(f"{given} is not in team.members — one of: {names}")
    return found["name"]


def work(project: Project, who: str, since: str, until: str) -> dict:
    """What one person built between two days: their slices closed in the range, under the story, task
    or bug each builds — newest first, by the last of their slices to close — and their slices being
    built now. Read from the slice files alone (`owner:`, `closed:`), never from git."""
    for day in (since, until):
        try:
            date.fromisoformat(day if DATE.match(day) else "")
        except ValueError:
            raise SystemExit(f"{day!r} is not a date — YYYY-MM-DD")
    if since > until:
        raise SystemExit(f"--since {since} is after --until {until}")
    found = member_named(project, who)
    name = found["name"] if found else who.strip()
    aliases = {name.lower()} | ({str(found.get("github") or "").lower()} - {""} if found else set())

    def theirs(s):
        return owner_of(s).lower() in aliases

    def rel(item):
        return project.rel(item.doc)

    # A slice under something dropped later was still built, so only a dropped slice is left out.
    slices = sorted((s for s in project.of_type("slice") if s.state != "dropped"), key=lambda s: natural_key(s.id))
    closed = [s for s in slices if s.state == "closed"]
    in_range = [s for s in closed if since <= closed_on(s) <= until]
    groups = {}
    for s in in_range:
        if theirs(s) and s.parent is not None:
            groups.setdefault(s.parent.id, (s.parent, []))[1].append(s)
    items = []
    for parent, mine in groups.values():
        others = {}
        for s in project.counted(parent, "slice"):
            if s.state == "closed" and not theirs(s):
                found = member_named(project, owner_of(s)) if owner_of(s) else None
                key = found["name"] if found else owner_of(s)
                others[key] = others.get(key, 0) + 1
        items.append({"id": parent.id, "title": parent.title, "type": parent.type, "doc": rel(parent),
                      "part_of": [a.label for a in reversed(parent.ancestors())],
                      "progress": project.progress(parent),
                      "slices": [{"id": s.id, "title": s.title, "closed": closed_on(s), "doc": rel(s)} for s in mine],
                      "others": dict(sorted(others.items()))})
    items.sort(key=lambda i: max(s["closed"] for s in i["slices"]), reverse=True)
    return {
        "owner": name, "since": since, "until": until, "items": items,
        "in_progress": [{"id": s.id, "title": s.title, "state": s.state if s.state == "open" else "claimed",
                         "parent": s.parent.label if s.parent else "", "doc": rel(s)}
                        for s in slices if theirs(s) and held(project, s)],
        # §27: planning and closing someone else's build, apart — *built* is still counted by `owner:`
        "planned": [{"id": s.id, "title": s.title, "closed": closed_on(s), "doc": rel(s)} for s in in_range
                    if unset_if_template(s.fm.get("planned_by")).lower() in aliases and not theirs(s)],
        "closed_for": [{"id": s.id, "title": s.title, "closed": closed_on(s), "doc": rel(s), "builder": owner_of(s)}
                       for s in in_range if unset_if_template(s.fm.get("closed_by")).lower() in aliases],
        "unowned": [s.id for s in in_range if not owner_of(s)],
        "undated": [s.id for s in closed if theirs(s) and not closed_on(s)],
        "owners": sorted({owner_of(s) for s in slices if owner_of(s)}, key=str.lower),
    }


def work_text(report: dict) -> str:
    """`work` for a person to read: one heading per story, task or bug, its slices under it."""
    who = report["owner"]
    count = sum(len(i["slices"]) for i in report["items"])
    out = [f"# Work by {who} · {report['since']} to {report['until']}", ""]
    if not report["items"] and not report["in_progress"] and not report.get("planned") and not report.get("closed_for") \
            and who.lower() not in (o.lower() for o in report["owners"]):
        out.append(f"No slice names {who} as its owner. Owners: {', '.join(report['owners']) or 'none yet'}.")
    else:
        out.append(f"{count} slice{'s' if count != 1 else ''} closed, under {len(report['items'])} "
                   f"item{'s' if len(report['items']) != 1 else ''}." if count else "Nothing closed in this range.")
    for i in report["items"]:
        out += ["", f"## {i['id']} {i['title']}", "", f"{i['type']} · {i['progress']} · {' › '.join(i['part_of']) or '—'}", ""]
        out += [f"- {s['id']} {s['title']} — closed {s['closed']}" for s in i["slices"]]
        if i["others"]:
            out.append("- also closed here: " + ", ".join(f"{n} by {o}" if o else f"{n} with no owner"
                                                          for o, n in i["others"].items()))
    if report.get("planned"):
        out += ["", "## Planned for others to build", ""]
        out += [f"- {s['id']} {s['title']} — closed {s['closed']}" for s in report["planned"]]
    if report.get("closed_for"):
        out += ["", "## Closed for others", ""]
        out += [f"- {s['id']} {s['title']} — built by {s['builder'] or 'no one named'}, closed {s['closed']}"
                for s in report["closed_for"]]
    if report["in_progress"]:
        out += ["", "## In progress now", ""]
        out += [f"- {s['id']} {s['title']} — {s['state']} · {s['parent']}" for s in report["in_progress"]]
    notes = []
    if report["unowned"]:
        notes.append(f"{len(report['unowned'])} slice{'s' if len(report['unowned']) != 1 else ''} closed in this range "
                     f"name{'s' if len(report['unowned']) == 1 else ''} no owner, so may be missing here: "
                     f"{', '.join(report['unowned'])} — `link <slice> --owner <name>` sets one")
    if report["undated"]:
        one = len(report["undated"]) == 1
        notes.append(f"{len(report['undated'])} of {who}'s closed slices {'has' if one else 'have'} no `closed:` date "
                     f"and {'is' if one else 'are'} left out: "
                     + ", ".join(report["undated"]))
    if notes:
        out += ["", "## Not counted", ""] + [f"- {n}" for n in notes]
    return "\n".join(out)


def index_block(project: Project, index_path: str) -> str:
    folder = os.path.dirname(index_path)
    lines = []
    for name in sorted(os.listdir(native(folder)), key=natural_key):
        path = os.path.join(folder, name)
        target = None
        if name.endswith(".md") and name != "INDEX.md":
            target = path
        elif os.path.isdir(native(path)) and os.path.isfile(native(os.path.join(path, "INDEX.md"))):
            target = os.path.join(path, "INDEX.md")
        if not target:
            continue
        fm, _, _ = parse_front_matter(read(target))
        fm = fm or {}
        title = fm.get("title") or name
        if fm.get("id") and not title.startswith(fm["id"]):
            title = f"{fm['id']} {title}"
        summary = fm.get("summary", "")
        if not summary and target != path:
            # A folder's own index: its count says enough, and setup writes these by the dozen.
            count = sum(1 for n in os.listdir(native(path)) if n != "INDEX.md" and (n.endswith(".md") or os.path.isdir(native(os.path.join(path, n)))))
            summary = f"{count} entr{'y' if count == 1 else 'ies'}"
        if not summary:
            project.problem(target, 1, "no `summary` in front-matter — the index line needs one", "warning")
        rel = os.path.relpath(target, folder).replace(os.sep, "/")
        lines.append(f"- [{title}]({rel})" + (f" — {summary}" if summary else ""))
    return "\n".join(lines) or "_Nothing here yet._"


def block_makers(project: Project) -> dict:
    """{absolute path: [(block, make, required)]} — every generated block and what fills it.
    `make()` builds the content, so `serve` builds only the blocks of the page it shows."""
    out = {}

    def add(path: str, name: str, make, required: bool):
        out.setdefault(path, []).append((name, make, required))

    for item in project.items.values():
        if item.folder:
            add(item.doc, "children", lambda i=item: children_block(project, i), True)
        if item.type == "story":
            add(item.doc, "proof", lambda i=item: proof_block(project, i), True)
    roadmap = os.path.join(project.plan_dir, "README.md")
    add(roadmap, "children", lambda: top_block(project, roadmap, False), True)
    front = os.path.join(project.spry, "README.md")
    add(front, "children", lambda: top_block(project, front, True), False)
    cover = os.path.join(project.spry, "COVERAGE.md")
    add(cover, "coverage", lambda: coverage_block(project, cover), True)
    queue = os.path.join(project.spry, "BACKLOG.md")
    add(queue, "backlog", lambda: backlog_block(project, queue), True)
    finish = os.path.join(project.spry, "DONE.md")
    add(finish, "done", lambda: done_block(project, finish), True)
    for dirpath, dirnames, filenames in walk_dir(os.path.join(project.spry, "knowledge")):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        if "INDEX.md" in filenames:
            path = os.path.join(dirpath, "INDEX.md")
            add(path, "index", lambda p=path: index_block(project, p), True)
    return out


def index(project: Project, dry: bool):
    """Regenerate every marker block. Returns the files that changed (or would)."""
    changed = []
    for path, blocks in block_makers(project).items():
        for name, make, required in blocks:
            if not os.path.isfile(native(path)):
                continue
            text = read(path)
            new = replace_block(text, name, make())
            if new is None:
                if required:
                    project.problem(path, 1, f"no `<!-- spry:{name} -->` block to fill", "warning")
                continue
            if new != text:
                changed.append(project.rel(path))
                if not dry:
                    write(path, new)
    return sorted(changed)


# ---------------------------------------------------------------- status

STATUS_LINES = 100


def status(project: Project, level: str | None, item_id: str | None = None, everything: bool = False):
    """The tree with done/total. With no level, as deep as fits in STATUS_LINES — a big plan is read
    top down, one branch at a time — unless `everything`."""
    if level and level not in project.levels:
        raise SystemExit(f"unknown level `{level}` — one of {', '.join(project.levels)}")
    if item_id and item_id not in project.items:
        raise SystemExit(f"no item {item_id}")
    roots = [project.items[item_id]] if item_id else project.top
    if level or everything:
        return status_tree(project, roots, project.levels.index(level)) if level else \
            status_tree(project, roots, None, start_advice(project))
    full = status_tree(project, roots, None)
    if full.count("\n") < STATUS_LINES:   # the depth is chosen without the advice, which adds a line
        return status_tree(project, roots, None, start_advice(project))
    for stop in range(len(project.levels) - 1, -1, -1):
        cut = status_tree(project, roots, stop)
        if cut.count("\n") < STATUS_LINES or stop == 0:
            deeper = project.levels[stop + 1] if stop + 1 < len(project.levels) else "slices"
            return (cut + f"\n\n(down to {project.levels[stop]}s, to fit {STATUS_LINES} lines; deeper: "
                    f"`status <ID>` for one branch, `--level {deeper}`, or `--all` for all "
                    f"{full.count(chr(10)) + 1} lines)")
    return full


def status_tree(project: Project, roots: list, stop: int | None, start: dict | None = None) -> str:
    """The tree down to level `stop`. `start` is `start_advice`: which skill starts each slice nobody holds."""
    out, opens = [], []

    def advice(item: Item) -> str:
        if not start or item.id not in start:
            return ""
        skill, why = start[item.id]
        if skill == "slice-open":
            opens.append(item.id)
        waits = ", ".join(b.id for b in blockers(project, item))
        return f" · /spry:{skill} — {why}" + (f", after {waits}" if waits else "")

    def show(item: Item, depth: int):
        if stop is not None and item.type in project.levels and project.levels.index(item.type) > stop:
            return
        if stop is not None and item.type == "slice":
            return
        name = item.label if item.type in project.levels else f"{item.type} {item.label}"
        out.append(f"{'  ' * depth}{name[:60]:<{max(8, 62 - 2 * depth)}}{project.progress(item)}{advice(item)}")
        order = {"task": 1, "bug": 2}
        for child in sorted(item.children, key=lambda c: order.get(c.type, 0)):
            show(child, depth + 1)

    for item in roots:
        show(item, 0)
    if opens:
        out += ["", "Planning first, with /spry:slice-plan, is still right when another person or a smaller model will build it."]
    return "\n".join(out) or "No plan yet — spry/plan/ is empty."


# ---------------------------------------------------------------- related

def plan_paths(text: str):
    body = (section_lines(text, "Plan") or []) + (section_lines(text, "Steps") or [])
    return {p for _, line in body for p in re.findall(r"`([^`\s]+[/.][^`\s]*)`", line.split(" — ")[0])}


def related(project: Project, target_path: str, limit: int = 8):
    target_path = os.path.abspath(target_path)
    if not os.path.isfile(native(target_path)):
        raise SystemExit(f"no such file: {target_path}")
    item = next((i for i in project.items.values() if i.doc == target_path), None)
    text = read(target_path)
    out, listed = [], set()

    def section(title, rows):
        out.append(f"## {title}")
        out.extend(rows or ["- none"])
        out.append("")

    if item:
        chain = item.ancestors()
        section("Parents", [f"- {p.label} — {project.rel(p.doc)}" for p in chain])
        listed.update(p.id for p in chain)
        siblings = [c for c in (item.parent.children if item.parent else project.top)
                    if c is not item and c.type == item.type]
        section("Siblings", [f"- {s.label} ({s.state}) — {project.rel(s.doc)}" for s in siblings])
        listed.update(s.id for s in siblings)
        listed.add(item.id)

    docs = [i for i in project.items.values() if i.id not in listed]
    corpus = {i.id: tokens(strip_blocks(i.text)) for i in project.items.values()}
    df: dict[str, int] = {}
    for words in corpus.values():
        for w in set(words):
            df[w] = df.get(w, 0) + 1
    n = max(1, len(corpus))

    def vector(words):
        v: dict[str, float] = {}
        for w in words:
            v[w] = v.get(w, 0) + 1
        return {w: c * math.log(1 + n / df.get(w, 1)) for w, c in v.items()}

    mine = vector(tokens(strip_blocks(text)))
    norm = math.sqrt(sum(x * x for x in mine.values())) or 1
    scored = []
    for d in docs:
        theirs = vector(corpus[d.id])
        dot = sum(mine.get(w, 0) * x for w, x in theirs.items())
        score = dot / (norm * (math.sqrt(sum(x * x for x in theirs.values())) or 1))
        if score > 0.05:
            scored.append((score, d))
    scored.sort(key=lambda p: -p[0])
    section("Similar text", [f"- {d.label} ({d.state}) — {project.rel(d.doc)} · {s:.2f}" for s, d in scored[:limit]])

    _, banned = glossary(project)
    terms = sorted({t for _, t in banned})
    used = [t for t in terms if re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", text, re.I)]
    section("Glossary terms used", [f"- {t}" for t in used])

    always = project.config.get("always_check", [])
    section("Always check", [f"- {p}" + ("" if os.path.exists(native(os.path.join(project.root, p))) else " (missing)") for p in always])

    ids = {item.id, *(p.id for p in item.ancestors())} if item else set()
    hits = []
    for d_id, path in project.decisions.items():
        fm, _, _ = parse_front_matter(read(path))
        affects = (fm or {}).get("affects") or []
        if ids & set(affects if isinstance(affects, list) else []):
            hits.append(f"- {d_id} {(fm or {}).get('title', '')} — {project.rel(path)}")
    section("Decisions affecting this", hits)

    if item and item.type == "slice":
        mine_paths = plan_paths(text)
        rows = []
        branches = slice_branches(project)
        for s in project.of_type("slice"):
            if s is item or not (claimed(s) or (s.state == "planned" and s.id in branches)):
                continue
            shared = sorted(mine_paths & plan_paths(s.text))
            rows.append(f"- {s.label}" + ("" if s.state == "open" else " (claimed, no work order yet)")
                        + f" — {project.rel(s.doc)}" + (f" · same files: {', '.join(shared)}" if shared else ""))
        section("Open slices", rows)
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------- next

def next_id(project: Project, kind: str) -> str:
    if kind not in project.ids:
        raise SystemExit(f"unknown type `{kind}` — one of {', '.join(project.ids)}")
    prefix = project.ids[kind]
    if kind in FILED_IDS:
        nums = [int(d.rsplit("-", 1)[1]) for d in project.filed(kind)]
    else:
        nums = [i.num for i in project.items.values() if i.type == kind]
        # Folders and files that failed to load still hold their number.
        taken = re.compile(r"^" + re.escape(prefix) + r"-(\d+)(?:-|\.md$|$)")
        for _dir, dirnames, filenames in walk_dir(project.plan_dir):
            nums += [int(m.group(1)) for n in dirnames + filenames if (m := taken.match(n))]
    return f"{prefix}-{max(nums, default=0) + 1}"


# ---------------------------------------------------------------- new

def link_slice(project: Project, slice_id: str, fields: dict) -> str:
    """Set front-matter fields on a slice — `branch`, `pr`, `owner` — in place. Returns the file."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    if "issue" in fields:
        raise SystemExit("a slice gets no GitHub issue — link the issue to the story, bug or task it asked "
                         f"for: `link {item.parent.id if item.parent else '<item>'} --issue N`")
    if not fields:
        raise SystemExit("nothing to set — give --branch, --pr or --owner")
    if "pr" in fields:
        fields["pr"] = str(fields["pr"]).lstrip("#")
        if not fields["pr"].isdigit():
            raise SystemExit(f"`pr` is a number, not {fields['pr']!r}")
    write(item.doc, set_fields(item.text, fields))
    return item.doc


def link_issue(project: Project, item_id: str, issue: str) -> str:
    """Add a GitHub issue to a plan item's `issues:` — the request it came from. Returns the file."""
    item = project.items.get(item_id)
    if item is None:
        raise SystemExit(f"no item {item_id}")
    if item.type == "slice":
        return link_slice(project, item_id, {"issue": issue})
    number = str(issue).lstrip("#")
    if not number.isdigit():
        raise SystemExit(f"an issue is a number, not {issue!r}")
    value = item.fm.get("issues")
    have = [str(v).lstrip("#") for v in value] if isinstance(value, list) else []
    if number not in have:
        have.append(number)
    write(item.doc, set_fields(item.text, {"issues": "[" + ", ".join(have) + "]"}))
    return item.doc


def set_fields(text: str, fields: dict) -> str:
    """The document with these front-matter fields set — replaced where present, added at the end."""
    lines = text.split("\n")
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    for key, value in fields.items():
        at = next((i for i in range(1, end) if lines[i].split(":", 1)[0] == key), None)
        if at is None:
            lines.insert(end, f"{key}: {value}".rstrip())
            end += 1
        else:
            lines[at] = f"{key}: {value}".rstrip()
    return "\n".join(lines)


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(slug) > 20:  # a bug's slice six slugs deep, three-digit IDs, stays under `LONG_PATH`
        slug = slug[:20].rsplit("-", 1)[0]
    return slug or "untitled"


def fill_template(template: str, kind: str, ident: str, title: str, owner: str | None, today: str) -> str:
    lines = template.split("\n")
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                break
            key = lines[i].split(":", 1)[0]
            value = {"id": ident, "title": title, "state": "planned" if kind == "slice" else "draft",
                     "covers": "[]", "breaks": "[]", "introduced_by": "", "branch": "", "pr": "", "closed": "", "estimate_lines": "",
                     "date": today}.get(key)
            if key == "owner" and owner:
                value = owner
            if value is not None:
                lines[i] = f"{key}: {value}".rstrip()
    for i, line in enumerate(lines):
        if line.startswith("# "):
            lines[i] = f"# {ident} · {title}"
            break
    return "\n".join(lines)


def in_levels(template: str, kind: str, levels: list) -> str:
    """The template of a level, naming the level that comes next in this project: a milestone's says
    features, where epics were dropped."""
    if kind not in levels[:-1] or kind not in DEFAULT_LEVELS[:-1]:
        return template
    usual, own = DEFAULT_LEVELS[DEFAULT_LEVELS.index(kind) + 1], levels[levels.index(kind) + 1]
    if usual == own:
        return template
    many = {"story": "stories"}
    for a, b in ((many.get(usual, usual + "s"), many.get(own, own + "s")), (usual, own)):
        template = re.sub(rf"\b{a}\b", b, template)
        template = re.sub(rf"\b{a.capitalize()}\b", b.capitalize(), template)
    return template


DOCUMENT_KINDS = ("checks", "convention", "external", "audit", "test-map")


def ensure_index(project: Project, folder: str, name: str):
    """An INDEX.md for a knowledge folder, from the template, when there is none yet."""
    path = os.path.join(folder, "INDEX.md")
    if not os.path.exists(native(path)):
        template = read(os.path.join(project.spry, "process", "templates", "index.md"))
        template = re.sub(r"(?m)^<!-- guide:.*-->\n\n?", "", template)   # finished as written: check refuses a guide
        write(path, template.replace("<folder> index", f"{name} index").replace("# <folder>", f"# {name}"))


def new_document(project: Project, kind: str, parent_id: str | None, title: str,
                 dependency: str | None, today: str) -> str:
    """Create a knowledge or QA document — no ID of its own — from its template."""
    source = os.path.join(project.spry, "process", "templates", f"{kind}.md")
    if not os.path.isfile(native(source)):
        raise SystemExit(f"no template {project.rel(source)} — " + ("take the audit add-on: `kit addon audit`"
                         if kind == "audit" else "bring the process in with `vendor`"))
    template = read(source)
    knowledge = os.path.join(project.spry, "knowledge")
    if kind == "checks":
        story = project.items.get(parent_id or "")
        if story is None or story.type != "story":
            raise SystemExit("checks need --parent: a story")
        path = os.path.join(story.folder, "checks.md")
        text = template.replace("S-<n>", story.id).replace("<story title>", story.title)
        text = re.sub(r"(?m)^(#+ )TS-<story>-<n>", lambda m: f"{m.group(1)}TS-{story.id.split('-', 1)[-1]}-1", text)
    elif kind == "convention":
        folder = os.path.join(knowledge, "conventions")
        os.makedirs(native(folder), exist_ok=True)
        ensure_index(project, folder, "Conventions")
        path = os.path.join(folder, f"{slugify(title)}.md")
        text = template.replace("<area>", title)
    elif kind == "test-map":   # CH-205: one a package, matched to its files by applies_to
        package = title.strip().replace("\\", "/").strip("/")
        folder = os.path.join(knowledge, "conventions", "test-maps")
        os.makedirs(native(folder), exist_ok=True)
        ensure_index(project, os.path.join(knowledge, "conventions"), "Conventions")
        ensure_index(project, folder, "Test maps")
        path = os.path.join(folder, re.sub(r"[^a-z0-9]+", "-", package.lower()).strip("-") + ".md")   # whole: two packages never share a map
        text = template.replace("<package>/**", f"{package}/**").replace("<package>", package)
    elif kind == "external":
        if not dependency:
            raise SystemExit("an external behaviour needs --dependency: the service it is about")
        folder = os.path.join(knowledge, "external", slugify(dependency))
        os.makedirs(native(folder), exist_ok=True)
        ensure_index(project, folder, dependency)
        path = os.path.join(folder, f"{slugify(title)}.md")
        text = (template.replace("<dependency>", dependency).replace("<behaviour, as a statement>", title)
                .replace("<behaviour>", title).replace("observed: <YYYY-MM-DD>", f"observed: {today}")
                .replace("dependency: <name>", f"dependency: {dependency}").replace("affects: [<item IDs>]", "affects: []"))
    else:
        folder = os.path.join(knowledge, "audits")
        os.makedirs(native(folder), exist_ok=True)
        ensure_index(project, folder, "Audits")
        path = os.path.join(folder, f"{today}-{slugify(title)}.md")
        text = re.sub(r"(?m)^title: .*$", f"title: {title}", template, count=1)
        text = text.replace("date: <YYYY-MM-DD>", f"date: {today}").replace("# <title>", f"# {title}")
    if os.path.exists(native(path)):
        raise SystemExit(f"{project.rel(path)} already exists — edit it instead")
    write(path, text)
    return path


def new_item(project: Project, kind: str, parent_id: str | None, title: str,
             owner: str | None = None, today: str | None = None, dependency: str | None = None) -> str:
    """Create an item from its template at the right place with the next ID. Returns the path."""
    if kind in DOCUMENT_KINDS:
        return new_document(project, kind, parent_id, title, dependency, today or date.today().isoformat())
    if kind not in project.ids:
        raise SystemExit(f"unknown type `{kind}` — one of {', '.join([*project.ids, *DOCUMENT_KINDS])}")
    template = os.path.join(project.spry, "process", "templates", f"{kind}.md")
    if not os.path.isfile(native(template)):
        raise SystemExit(f"no template {project.rel(template)} — bring the process in with `vendor`")
    ident, slug = next_id(project, kind), slugify(title)
    parent = None
    if parent_id:
        parent = project.items.get(parent_id)
        if parent is None:
            raise SystemExit(f"no item {parent_id} in the plan")
    if kind in FILED_IDS:
        folder = os.path.join(project.spry, "knowledge", FILED_IDS[kind])
        os.makedirs(native(folder), exist_ok=True)
        path = os.path.join(folder, f"{ident}-{slug}.md")
    elif kind == "slice":
        if parent is None or parent.type not in ("story", "task", "bug"):
            raise SystemExit("a slice needs --parent: a story, task or bug")
        path = os.path.join(parent.folder, f"{ident}-{slug}.md")
    else:
        container = {"task": "tasks", "bug": "bugs"}.get(kind)
        if not project._placed_well(kind, parent, container):
            where = f"{parent.type} {parent.id}" if parent else "the top of the plan (pass --parent)"
            raise SystemExit(f"a {kind} cannot sit under {where}")
        base = parent.folder if parent else project.plan_dir
        folder = os.path.join(base, container, f"{ident}-{slug}") if container else os.path.join(base, f"{ident}-{slug}")
        os.makedirs(native(folder))
        path = os.path.join(folder, "README.md")
    if os.path.exists(native(path)):
        raise SystemExit(f"{project.rel(path)} already exists")
    write(path, fill_template(read(template), kind, ident, title, owner, today or date.today().isoformat()))
    return path


# ---------------------------------------------------------------- mint and claim on the main branch

# With `"mint": "main"` the main branch on the remote is the counter and the push is the lock: an ID
# is taken, and a slice claimed, by a commit pushed straight to it. Two sessions racing both build on
# the same tip; one push is refused as behind, and that one fetches, recomputes and tries again.
# `"mint": "local"` (the default) takes the next number in this tree.
#
# Neither way loads the plan: the next number, the parent and the slice come from the plan's file
# names (`Names`), and only the files written are opened. On the main branch the commit is made with
# git's plumbing from the fetched tip — nothing is checked out — so where a virus scanner reads every
# file opened, `new` costs the network and little else (Pulse: a minute before, mostly file opens).

REMOTE = "origin"
MAIN_TRIES = 5


def mint_mode(project: Project) -> str:
    mode = project.config.get("mint", default("mint"))
    if mode not in ("main", "local"):
        raise SystemExit(f"`mint` is `{mode}` in spry/spry.config.json — one of main, local")
    return mode


def trunk(project: Project) -> str:
    """The repository's default branch."""
    return project.config.get("main_branch", default("main_branch"))


def main_branch(project: Project) -> str:
    """The branch a slice starts from and lands on: the default branch, or the build branch this tree works on
    (`quick_base`), so publishing, the steps, the gate and the merge measure from it."""
    return quick_base(project) or trunk(project)


def ci_mode(project: Project) -> str:
    """`ci.mode`: `full` (the tests run in CI), `light` (CI runs `check` alone; the local gate on a PR's
    head is the proof) or `off` (no workflow). Any other word reads as the default, and `check` warns."""
    mode = (project.config.get("ci") or {}).get("mode") if isinstance(project.config.get("ci"), dict) else None
    return mode if mode in CONFIG_WORDS["ci.mode"] else default("ci.mode")


def remote_tip(project: Project, main: str) -> str | None:
    """The main branch's commit on the remote now, or None when the remote cannot be read."""
    done = git(project.root, "ls-remote", REMOTE, f"refs/heads/{main}")
    return done.stdout.split()[0] if done.returncode == 0 and done.stdout.strip() else None


def last_line(done: subprocess.CompletedProcess) -> str:
    lines = [l.strip() for l in (done.stderr or done.stdout).splitlines() if l.strip()]
    return lines[-1] if lines else f"exit {done.returncode}"


class Names:
    """The plan and the decisions by file name alone — from `git ls-tree` at a commit, or from the
    folders of this tree — plus `read` for the few files `new`, `claim` and `release` open."""

    def __init__(self, project: Project, commit: str | None = None):
        self.project, self.commit = project, commit
        self.cache: dict = {}
        if commit:
            self.top = git(project.root, "rev-parse", "--show-toplevel").stdout.strip()
            self.prefix = git_prefix(project.root)
            done = git(self.top, "ls-tree", "-r", "-z", "--name-only", f"{commit}:{self.prefix}spry")
            self.files = {"spry/" + n for n in done.stdout.split("\0") if n}
            self.dirs = {d for f in self.files for d in parents(f)}
        else:
            self.files, self.dirs = set(), set()
            for top in (project.plan_dir, *(os.path.join(project.spry, "knowledge", s) for s in FILED_IDS.values())):
                for dirpath, dirnames, filenames in walk_dir(top):
                    self.files |= {project.rel(os.path.join(dirpath, f)) for f in filenames}
                    self.dirs |= {project.rel(os.path.join(dirpath, d)) for d in dirnames}
            self.dirs |= {d for f in self.files for d in parents(f)}

    def read(self, rel: str) -> str | None:
        if rel not in self.cache:
            if self.commit:
                done = git(self.top, "cat-file", "blob", f"{self.commit}:{self.prefix}{rel}")
                self.cache[rel] = done.stdout if done.returncode == 0 else None
            else:
                path = os.path.join(self.project.root, rel)
                self.cache[rel] = read(path) if os.path.isfile(native(path)) else None
        return self.cache[rel]

    def exists(self, rel: str) -> bool:
        if rel in self.files or rel in self.dirs:
            return True
        if rel.startswith(("spry/",) if self.commit else ("spry/plan/", *(f"spry/knowledge/{s}/" for s in FILED_IDS.values()))):
            return False  # listed in full above
        if self.commit:
            return git(self.top, "cat-file", "-e", f"{self.commit}:{self.prefix}{rel}").returncode == 0
        return os.path.exists(native(os.path.join(self.project.root, rel)))

    def located(self) -> dict:
        """{ID: [(type, document, folder or None)]}, paths from the project root."""
        p, out = self.project, {}
        for rel in sorted(self.files):
            if not rel.startswith("spry/plan/") or any(n.startswith(".") for n in rel.split("/")):
                continue  # as the plan loads: hidden folders are not part of it
            head, name = rel.rsplit("/", 1)
            if name == "README.md":
                m = p.item_dir.match(head.rsplit("/", 1)[-1])
                kind = p.type_of_prefix.get(m.group(1)) if m else None
                if kind not in (None, "slice", *FILED_IDS):
                    out.setdefault(f"{m.group(1)}-{m.group(2)}", []).append((kind, rel, head))
            elif m := p.slice_file.match(name):
                out.setdefault(f"{p.ids['slice']}-{m.group(1)}", []).append(("slice", rel, None))
        return out

    def numbers(self, kind: str) -> set:
        """Every number of this type a name holds — an item that fails to load still holds its own."""
        prefix = re.escape(self.project.ids[kind])
        if kind in FILED_IDS:
            taken = re.compile(r"^" + prefix + r"-(\d+)\b.*\.md$")
            names = [f.rsplit("/", 1)[1] for f in self.files if f.startswith(f"spry/knowledge/{FILED_IDS[kind]}/")]
        else:
            taken = re.compile(r"^" + prefix + r"-(\d+)(?:-|\.md$|$)")
            names = {n for f in self.files | self.dirs if f.startswith("spry/plan/") for n in f.split("/")[2:]}
        return {int(m.group(1)) for n in names if (m := taken.match(n))}


def parents(rel: str):
    while "/" in rel:
        rel = rel.rsplit("/", 1)[0]
        yield rel


def batch_entries(raw) -> list:
    """`new --batch`: a JSON list of {type, title, parent?, owner?, key?}. `parent` names an item in
    the plan or the `key` of an earlier entry."""
    if not isinstance(raw, list) or not raw:
        raise SystemExit("--batch takes a JSON list of {type, title, parent, owner, key}")
    keys, out = set(), []
    for n, entry in enumerate(raw, 1):
        if not isinstance(entry, dict) or set(entry) - {"type", "title", "parent", "owner", "key"}:
            raise SystemExit(f"--batch entry {n}: an object with type, title and optionally parent, owner, key")
        if not all(isinstance(entry.get(k), str) and entry[k].strip() for k in ("type", "title")) \
                or not all(isinstance(entry.get(k), (str, type(None))) for k in ("parent", "owner")):
            raise SystemExit(f"--batch entry {n}: `type` and `title` are needed, and every value is a string")
        key = entry.get("key")
        if key is not None:
            if not isinstance(key, str) or re.fullmatch(r"[A-Z]+-\d+", key) or key in keys:
                raise SystemExit(f"--batch entry {n}: `key` {key!r} must be unique and not look like an ID")
            keys.add(key)
        out.append({k: entry.get(k) for k in ("type", "title", "parent", "owner", "key")})
    for n, entry in enumerate(out, 1):
        later = {e["key"] for e in out[n:]}
        if entry["parent"] and entry["parent"] in later and entry["parent"] not in {e["key"] for e in out[:n - 1]}:
            raise SystemExit(f"--batch entry {n}: its parent `{entry['parent']}` comes later — put parents first")
    return out


def plan_new(project: Project, names: Names, entries: list, missing) -> list:
    """[(ID, title, path from the root, text)] for each entry, numbered on from `names` in order —
    nothing written. `missing(parent)` is the refusal for a parent the plan does not have."""
    today, made, keyed, numbers, templates = date.today().isoformat(), [], {}, {}, {}
    located = names.located()
    for entry in entries:
        kind, title, parent_id, owner = entry["type"], entry["title"].strip(), entry["parent"], entry["owner"]
        if kind in DOCUMENT_KINDS:
            raise SystemExit(f"a {kind} has no ID of its own — `new {kind}` makes one at a time")
        if kind not in project.ids:
            raise SystemExit(f"unknown type `{kind}` — one of {', '.join([*project.ids, *DOCUMENT_KINDS])}")
        if kind not in templates:
            templates[kind] = names.read(f"spry/process/templates/{kind}.md")
            if templates[kind] is None:
                raise SystemExit(f"no template spry/process/templates/{kind}.md — bring the process in with `vendor`")
            templates[kind] = in_levels(templates[kind], kind, project.levels)
            numbers[kind] = names.numbers(kind)
        parent = None
        if parent_id:
            if parent_id in keyed:
                parent = keyed[parent_id]
            else:
                found = [Item(t, parent_id, 0, doc, folder, {}, "", 0) for t, doc, folder in located.get(parent_id, [])]
                if not found:
                    raise SystemExit(missing(parent_id))
                if len(found) > 1:
                    raise SystemExit(f"{parent_id} is {' and '.join(i.doc for i in found)} — `check` names the "
                                     f"one to rename; fix that first")
                parent = found[0]
        num = max(numbers[kind], default=0) + 1
        numbers[kind].add(num)
        ident, slug = f"{project.ids[kind]}-{num}", slugify(title)
        if kind in FILED_IDS:
            path = f"spry/knowledge/{FILED_IDS[kind]}/{ident}-{slug}.md"
        elif kind == "slice":
            if parent is None or parent.type not in ("story", "task", "bug"):
                raise SystemExit("a slice needs --parent: a story, task or bug")
            path = f"{parent.folder}/{ident}-{slug}.md"
        else:
            container = {"task": "tasks", "bug": "bugs"}.get(kind)
            if not project._placed_well(kind, parent, container):
                where = f"{parent.type} {parent.id}" if parent else "the top of the plan (pass --parent)"
                raise SystemExit(f"a {kind} cannot sit under {where}")
            folder = "/".join(filter(None, (parent.folder if parent else "spry/plan", container, f"{ident}-{slug}")))
            path = f"{folder}/README.md"
        folder = os.path.dirname(path) if path.endswith("/README.md") else None
        if names.exists(folder or path):
            raise SystemExit(f"{folder or path} already exists")
        if entry["key"]:
            keyed[entry["key"]] = Item(kind, ident, num, path, folder, {}, "", 0)
        made.append((ident, title, path, fill_template(templates[kind], kind, ident, title, owner, today)))
    return made


def check_new(project: Project, names: Names, files: dict):
    """`check` of the files about to be written, by their text, before anything is written: the rest
    of the plan is not loaded, and a template, title or glossary that fails stops here."""
    gloss = project.config.get("glossary", default("glossary"))
    text = names.read(gloss)
    banned_res = banned_patterns(glossary_terms(text) if text else [])
    budgets = budget_patterns(project)

    def exists(path: str) -> bool:
        rel = project.rel(path)
        return rel in files or any(f.startswith(rel + "/") for f in files) or names.exists(rel)

    project.problems = []
    for rel, text in files.items():
        path = os.path.join(project.root, rel)
        fm, _start, errors = parse_front_matter(text)
        for line, message in errors:
            project.problem(path, line, message)
        for key in ("id", "title", "state"):
            if not (fm or {}).get(key):
                project.problem(path, 1, f"front-matter has no `{key}`")
        check_text(project, path, text, fm or {}, banned_res, budgets, os.path.join(project.root, gloss), exists)
    mine = [p for p in project.problems if p.level == "error"]
    if mine:
        raise SystemExit("the new item fails `check` — nothing written:\n" + "\n".join(map(str, mine)))


def mid_operation(project: Project) -> str | None:
    """Why a merge into this tree would fail now — checked before anything is pushed."""
    for name, what in (("MERGE_HEAD", "a merge"), ("rebase-merge", "a rebase"), ("rebase-apply", "a rebase"),
                       ("CHERRY_PICK_HEAD", "a cherry-pick")):
        path = git(project.root, "rev-parse", "--git-path", name).stdout.strip()
        if path and os.path.exists(native(os.path.join(project.root, path))):
            return f"{what} is in progress — finish it first"
    if git(project.root, "diff", "--cached", "--quiet").returncode != 0:
        return "files are staged — commit or unstage them first"
    return None


NO_HOOKS = ("-c", f"core.hooksPath={os.devnull}")


def commit_on(names: Names, files: dict, message: str) -> subprocess.CompletedProcess:
    """A commit on `names.commit` with `files` (paths from the project root) written — by plumbing,
    in an index of its own: no worktree, no checkout, no hook, and nothing here changes."""
    folder = tempfile.mkdtemp(prefix="spry-index-")
    try:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(folder, "index")}
        done = git(names.top, "read-tree", names.commit, env=env)
        entries = []
        for rel, text in files.items():
            if done.returncode != 0:
                return done
            done = git(names.top, "hash-object", "-w", "--stdin", input=text)
            entries.append(f"100644 {done.stdout.strip()}\t{names.prefix}{rel}")
        for args, given in ((("update-index", "--add", "--index-info"), "\n".join(entries) + "\n"),
                            (("write-tree",), None)):
            if done.returncode != 0:
                return done
            done = git(names.top, *args, input=given, env=env)
        if done.returncode != 0:
            return done
        subject, _, body = message.partition("\n\n")
        return git(names.top, "commit-tree", done.stdout.strip(), "-p", names.commit, "-m", subject,
                   *(("-m", body) if body else ()))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def pushed(done: subprocess.CompletedProcess, main: str) -> bool:
    """Did `push --porcelain` update the main branch? Its line starts with a flag: ` ` fast-forward,
    `*` new, `=` up to date; `!` is refused."""
    lines = [l.split("\t") for l in done.stdout.splitlines()]
    return done.returncode == 0 and any(len(l) >= 2 and l[0] in (" ", "*", "+", "=")
                                        and l[1].endswith(f":refs/heads/{main}") for l in lines)


def push_said(done: subprocess.CompletedProcess) -> str:
    refused = [l.split("\t")[2] for l in done.stdout.splitlines() if l.startswith("!\t") and l.count("\t") >= 2]
    return refused[0] if refused else last_line(done)


def remote_url(project: Project) -> str:
    main = main_branch(project)
    if git(project.root, "rev-parse", "--show-toplevel").returncode != 0:
        raise SystemExit("`mint: main` needs a git repository — set `mint` to local in spry/spry.config.json")
    url = git(project.root, "remote", "get-url", REMOTE).stdout.strip()
    if not url:
        raise SystemExit(f"no remote `{REMOTE}` — nothing written. `mint: main` takes IDs from {REMOTE}/{main}")
    return url


def fetch_main(project: Project, url: str, ready=None) -> tuple:
    """(tip, names) of the remote main branch now, with `names.project` carrying its config."""
    main = main_branch(project)
    # By URL, into FETCH_HEAD alone: FETCH_HEAD is per worktree, while a fetch from the named remote
    # also updates refs/remotes/…, shared by every worktree, which fails to lock when two fetch at once.
    done = git(project.root, "fetch", "-q", url, f"refs/heads/{main}")
    tip = git(project.root, "rev-parse", "-q", "--verify", "FETCH_HEAD^{commit}").stdout.strip()
    if done.returncode != 0 or not tip:
        raise SystemExit(f"cannot fetch `{main}` from {REMOTE} ({last_line(done)}) — nothing written. "
                         f"The ID comes from {REMOTE}/{main}; never from this tree alone while `mint` is main")
    if ready:
        ready(tip)
    names = Names(project, tip)
    config = names.read("spry/spry.config.json")
    if config is None:
        raise SystemExit(f"spry is not on {REMOTE}/{main} yet — nothing written. Keep `mint` local "
                         f"until the setup is merged; IDs are taken on {main} after that")
    try:
        config = json.loads(config)
    except json.JSONDecodeError as e:
        raise SystemExit(f"spry/spry.config.json on {REMOTE}/{main} is not valid JSON: {e} — nothing written")
    if not isinstance(config, dict):
        raise SystemExit(f"spry/spry.config.json on {REMOTE}/{main} is not a JSON object — nothing written")
    names.project = Project(project.root, load=False, config=config)
    return tip, names


def on_main(project: Project, step, ready=None) -> tuple:
    """Run `step(names of the remote main branch)`, which returns (result, commit message, {path:
    text}), commit those files on that tip and push it to the main branch — again from a fresh fetch
    when the remote moved under the push. `ready(tip)` runs after each fetch and may refuse before
    anything is written. `names.project` carries the main branch's config. Returns (step's result,
    the pushed commit, tries). Nothing is written to this tree, and no shared ref is written: two
    worktrees of one clone can mint at once."""
    url = remote_url(project)
    main = main_branch(project)
    for attempt in range(1, MAIN_TRIES + 1):
        tip, names = fetch_main(project, url, ready)
        result, message, files = step(names)
        done = commit_on(names, files, message)
        if done.returncode != 0:
            raise SystemExit(f"cannot commit on {main}: {last_line(done)} — nothing written")
        commit = done.stdout.strip()
        done = git(project.root, *NO_HOOKS, "push", "--porcelain", "--no-verify", url, f"{commit}:refs/heads/{main}")
        if pushed(done, main):
            return result, commit, attempt
        # Judge a failure by where the remote stands, not by the message: a race reads "fetch first",
        # "non-fast-forward" or "cannot lock ref" depending on timing and host.
        now = remote_tip(project, main)
        if now == commit:
            return result, commit, attempt
        if now is None:
            raise SystemExit(f"cannot reach {REMOTE} to push `{main}` ({push_said(done)}) — nothing written")
        if now == tip:
            raise SystemExit(f"{REMOTE} refused the push to `{main}` ({push_said(done)}) — nothing written. "
                             f"A project that never commits to {main} directly sets `mint` to local")
        print(f"{main} moved while writing — fetching and trying again ({attempt}/{MAIN_TRIES})", file=sys.stderr)
    raise SystemExit(f"`{main}` moved under every one of {MAIN_TRIES} pushes — nothing written; try again")


def can_bring_in(project: Project):
    """A check for `on_main(ready=…)`: refuse before pushing when the pushed commit could not be merged here."""
    main = main_branch(project)

    def ready(tip: str):
        why = mid_operation(project)
        here = git(project.root, "symbolic-ref", "-q", "--short", "HEAD").stdout.strip()
        if not why and here == main and git(project.root, "merge-base", "--is-ancestor", "HEAD", tip).returncode != 0:
            why = f"your `{main}` has commits {REMOTE}/{main} does not — push them, or `git pull --rebase`, first"
        if why:
            raise SystemExit(f"nothing written: {why}. The new item is merged in here after it is pushed")
    return ready


def bring_in(project: Project, commit: str, what: str):
    """Merge the pushed commit into this branch, so the file is here to edit and a later edit of it
    never meets the main branch's copy as a second, different addition."""
    main = main_branch(project)
    here = git(project.root, "symbolic-ref", "-q", "--short", "HEAD").stdout.strip()
    args = ["merge", "-q", "--ff-only", commit] if here == main else ["merge", "-q", "--no-edit", "--no-verify", commit]
    done = git(project.root, *args)
    if done.returncode != 0:
        if git(project.root, "rev-parse", "-q", "--verify", "MERGE_HEAD").returncode == 0:
            git(project.root, "merge", "--abort")
        raise SystemExit(f"{what} is on {REMOTE}/{main} ({commit[:7]}) — do not create it again — but bringing it "
                         f"into `{here or 'HEAD'}` failed: {last_line(done)}. Commit or stash, then `git merge {commit[:12]}`")


def mint(project: Project, kind: str, parent_id: str | None, title: str, owner: str | None = None,
         dependency: str | None = None) -> str:
    """`new` of one item or document. Returns its path."""
    if kind in DOCUMENT_KINDS:
        return new_item(project, kind, parent_id, title, owner, dependency=dependency)
    return mint_batch(project, [{"type": kind, "title": title, "parent": parent_id, "owner": owner, "key": None}])[0]


def mint_batch(project: Project, entries: list) -> list:
    """`new`: items numbered on in order, checked, and written all together or not at all — with
    `mint: main` as one commit pushed to the remote main branch, then brought here. Returns the paths."""
    if mint_mode(project) == "local":
        names = Names(project)
        made = plan_new(project, names, entries, lambda parent: f"no item {parent} in the plan")
        check_new(project, names, {path: text for _, _, path, text in made})
        for _, _, path, text in made:
            os.makedirs(native(os.path.dirname(os.path.join(project.root, path))), exist_ok=True)
            write(os.path.join(project.root, path), text)
        return [os.path.join(project.root, path) for _, _, path, _ in made]
    main = main_branch(project)

    def step(names: Names):
        made = plan_new(names.project, names, entries,
                        lambda parent: f"{parent} is not on {REMOTE}/{main} yet — nothing written. Merge it first: "
                                       f"a new item takes its ID on {main}, so its parent must be there")
        files = {path: text for _, _, path, text in made}
        check_new(names.project, names, files)
        if len(made) == 1:
            message = f"docs(plan): new {made[0][0]} {made[0][1]}"
        else:
            message = (f"docs(plan): new {', '.join(i for i, _, _, _ in made)}\n\n"
                       + "\n".join(f"- {i} {t}" for i, t, _, _ in made))
        return made, message, files

    made, commit, _ = on_main(project, step, can_bring_in(project))
    bring_in(project, commit, ", ".join(i for i, _, _, _ in made))
    return [os.path.join(project.root, path) for _, _, path, _ in made]


def branch_of(item: Item) -> str:
    """A slice's `branch:` — empty while it is still the template's `<sl-n-slug>`."""
    branch = str(item.fm.get("branch") or "")
    return "" if branch.startswith("<") else branch


def holder(item: Item) -> str | None:
    """Who holds a slice, in words — None when it is free to open."""
    branch = branch_of(item)
    who = owner_of(item) or unset_if_template(item.fm.get("planned_by"))
    owner = f" by {who}" if who else ""
    if item.state == "open":
        return f"open on `{branch}`{owner}" if branch else "open"
    if item.state in ("closed", "dropped"):
        return item.state
    if branch:
        return f"claimed on `{branch}`{owner} — `release {item.id}` frees it"
    return None


def claimed(item: Item) -> bool:
    return item.type == "slice" and (item.state == "open" or (item.state == "planned" and bool(branch_of(item))))


def held(project: Project, item: Item) -> bool:
    """Claimed or open — by the file, or by a branch named for the slice, here or fetched from the
    remote: under branch claims (CH-210) a claimed slice is still `planned` with no `branch:` on the
    main branch until it merges."""
    if claimed(item):
        return True
    if item.type != "slice" or item.state != "planned":
        return False
    found = getattr(project, "_slice_branches", None)
    if found is None:
        found = slice_branches(project)
        setattr(project, "_slice_branches", found)
    return item.id in found


def slice_branch(item: Item) -> str:
    return os.path.basename(item.doc)[:-3].lower()


STAGES = ("needs a builder", "planning", "building", "closing", "ready to merge")   # the backlog's order (§27)


def close_written(text: str) -> bool:
    """Whether the close summary says anything yet: past its guides, headings and the empty falsify table."""
    at = text.find("\n## Close summary")
    if at < 0:
        return False
    body = re.sub(r"<!--.*?-->", "", text[at + 1:], flags=re.S)
    return any(line.strip() and not line.startswith("#") and not re.match(r"^\|\s*(Control\s*\||-)", line)
               for line in body.split("\n"))


def slice_stage(fm: dict, text: str) -> tuple:
    """(stage, who holds it) for a slice being worked on, from its file alone — never from commits,
    which a CI checkout of the branch's tip does not have (§27)."""
    owner, planner = unset_if_template(fm.get("owner")), unset_if_template(fm.get("planned_by"))
    closer = unset_if_template(fm.get("closed_by"))
    if fm.get("state") == "closed":
        return "ready to merge", closer or owner
    if fm.get("state") != "open" or "## Work order" not in text:
        return "planning", planner or owner
    if not owner:
        return "needs a builder", planner
    if closer or close_written(text):
        return "closing", closer or owner
    return "building", owner


def stage_text(project: Project, item: Item, ref: str) -> str:
    """A slice file as its branch has it: this tree's when the tree is on that branch, else the tip of
    `ref` — the remote's copy when there is one — else the file on this branch."""
    name = ref.split("/", 1)[1] if ref.startswith(REMOTE + "/") else ref
    if not ref or current_branch(project) == name:
        return item.text
    for candidate in (f"{REMOTE}/{name}", name):
        done = git(project.root, "show", f"{candidate}:./{project.rel(item.doc)}")
        if done.returncode == 0:
            return done.stdout
    return item.text


def stage_of(project: Project, item: Item, ref: str = "") -> tuple:
    text = stage_text(project, item, ref or branch_of(item))
    fm, _, _ = parse_front_matter(text)
    return slice_stage(fm or item.fm, text)


def slice_named(names: Names, slice_id: str) -> Item | None:
    """The slice, read from its one file — None when the plan has no slice by that ID."""
    found = [doc for kind, doc, _ in names.located().get(slice_id, []) if kind == "slice"]
    if len(found) > 1:
        raise SystemExit(f"{slice_id} is {' and '.join(found)} — `check` names the one to rename; fix that first")
    text = names.read(found[0]) if found else None
    if text is None:
        return None
    fm, start, _ = parse_front_matter(text)
    return Item("slice", slice_id, int(slice_id.rsplit("-", 1)[1]), os.path.join(names.project.root, found[0]),
                None, fm or {}, text, start)


# ---------------------------------------------------------------- the claim: the slice's remote branch

# With `mint: main` (or `claims.branch` under `mint: local`) a slice is held by its branch on the
# remote, made by one push that lands only while that branch does not exist: nothing is written to
# the main branch. The claim is its own commit — the slice's `branch:`, `planned_by:` and `owner:`,
# and a nonce — so two clones claiming at once never push the same commit, whose second push would
# read `= [up to date]` and exit 0. A claim with no commit for `claims.stale_after` hours can be taken
# (`claim --take-stale`): the branch's last commit is the heartbeat. A slice claimed the old way —
# `planned` with `branch:` on the main branch — is still held, until `claim --migrate` gives it its
# branch or `release` frees it.

CLAIM_TRAILER = "Claim"


def claims_conf(project: Project) -> dict:
    conf = project.config.get("claims")
    return conf if isinstance(conf, dict) else {}


def branch_claims(project: Project) -> bool:
    return mint_mode(project) == "main" or claims_conf(project).get("branch") is True


def stale_hours(project: Project) -> float:
    value = claims_conf(project).get("stale_after")
    ok = isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0
    return float(value if ok else default("claims.stale_after"))


def remote_branch(project: Project, branch: str) -> str | None:
    """The branch's commit on the remote now, or None when it is not there."""
    done = git(project.root, "ls-remote", "--heads", REMOTE, f"refs/heads/{branch}")
    if done.returncode != 0:
        raise SystemExit(f"cannot read {REMOTE} ({last_line(done)}) — nothing written; a claim is made on {REMOTE}")
    found = [line.split()[0] for line in done.stdout.splitlines() if line.endswith(f"\trefs/heads/{branch}")]
    return found[0] if found else None


def fetch_branch(project: Project, branch: str) -> bool:
    return git(project.root, "fetch", "-q", REMOTE, f"+refs/heads/{branch}:refs/remotes/{REMOTE}/{branch}").returncode == 0


def commit_hours(project: Project, commit: str) -> float:
    at = git(project.root, "log", "-1", "--format=%ct", commit).stdout.strip()
    return (time.time() - int(at)) / 3600 if at.isdigit() else 0.0


def claim_message(subject: str, body: str = "") -> str:
    return subject + "\n\n" + (body + "\n\n" if body else "") + f"{CLAIM_TRAILER}: {uuid.uuid4().hex[:16]}"


def push_claim(project: Project, commit: str, branch: str, expect: str = "") -> bool:
    """Push `commit` as `branch` only while the remote's is `expect` — "" for not there. True when it
    landed; `=`, the same commit already there, is a refusal."""
    done = git(project.root, *NO_HOOKS, "push", "--porcelain", "--no-verify",
               f"--force-with-lease=refs/heads/{branch}:{expect}", REMOTE, f"{commit}:refs/heads/{branch}")
    return done.returncode == 0 and any(
        len(cols) >= 2 and cols[0] in (" ", "*", "+") and cols[1].endswith(f":refs/heads/{branch}")
        for cols in (line.split("\t") for line in done.stdout.splitlines()))


def held_on_branch(project: Project, slice_id: str, branch: str, tip: str) -> str:
    """Who holds a slice by its remote branch, and whether the claim is stale — in words."""
    fetch_branch(project, branch)
    s = slice_named(Names(project, tip), slice_id)
    who = (owner_of(s) or unset_if_template(s.fm.get("planned_by"))) if s else ""
    said = f"`{REMOTE}/{branch}` exists" + (f" — {who} holds it" if who else "")
    hours, limit = commit_hours(project, tip), stale_hours(project)
    if hours >= limit:
        said += (f"; no commit on it for {hours:.0f} h, past claims.stale_after ({limit:g} h) — "
                 f"`claim {slice_id} --take-stale` takes it")
    return said


def claim_base(project: Project) -> tuple:
    """(tip, names) a claim commit is made on: the remote main branch — fetched with `mint: main`, as last
    fetched otherwise, else this clone's main branch — with the slice read from this tree under `mint: local`."""
    if mint_mode(project) == "main":
        return fetch_main(project, remote_url(project))
    main = main_branch(project)
    for ref in (f"{REMOTE}/{main}", main):   # the remote's: a commit only this clone has stays off the slice's branch
        tip = git(project.root, "rev-parse", "-q", "--verify", f"{ref}^{{commit}}").stdout.strip()
        if tip:
            names = Names(project, tip)
            names.project = project
            return tip, names
    raise SystemExit(f"no `{main}` here or on {REMOTE} to cut the slice's branch from — nothing written")


def switch_to_claim(project: Project, slice_id: str, branch: str, commit: str, switch: bool) -> None:
    here = git(project.root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}").stdout.strip()
    on = current_branch(project) == branch
    if here and on:
        done = git(project.root, "merge", "-q", "--ff-only", commit)
    elif here:
        done = git(project.root, "branch", "-q", "-f", branch, commit)
        if done.returncode == 0 and switch:
            done = git(project.root, "switch", "-q", branch)
    else:
        done = git(project.root, *(["switch", "-q", "-c", branch, commit] if switch else ["branch", "-q", branch, commit]))
    if done.returncode != 0:
        raise SystemExit(f"{slice_id} is yours: `{REMOTE}/{branch}` holds the claim — do not claim it again — but "
                         f"bringing `{branch}` here failed: {last_line(done)}. Then: `git switch {branch}`")
    git(project.root, "branch", "-q", f"--set-upstream-to={REMOTE}/{branch}", branch)
    if switch and not on:
        before_record(project, branch)


def claim(project: Project, slice_id: str, owner: str | None = None, switch: bool = True, planner: str | None = None) -> str:
    """`slice-open`'s first step. With branch claims, push the slice's branch with one commit of its
    own — refused when the branch exists or someone holds the slice — then bring it here. Otherwise
    cut the branch here. Returns the branch."""
    main = main_branch(project)
    shared = branch_claims(project)

    def refuse(s: Item | None, where: str):
        if s is None:
            raise SystemExit(f"no slice {slice_id}{where}")
        taken = holder(s)
        if taken:
            raise SystemExit(f"{slice_id} is taken: {taken}")
        branch = slice_branch(s)
        if git(project.root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}").returncode == 0:
            raise SystemExit(f"{slice_id} is taken: a branch `{branch}` exists here — someone opened it before "
                             f"claims, or a release left it. Delete it, or `link {slice_id} --branch {branch}`")
        if shared:
            tip = remote_branch(project, branch)
            if tip:
                raise SystemExit(f"{slice_id} is taken: {held_on_branch(project, slice_id, branch, tip)}")
        return branch

    if not shared:
        branch = refuse(slice_named(Names(project), slice_id), "")
        # The remote's, as last fetched, when it holds all this clone's main branch does: another worktree may
        # hold that one, and a merge from here leaves it behind. With commits of its own there, it is that worktree's.
        ours, theirs = f"refs/heads/{main}", f"{REMOTE}/{main}"
        has = {ref: git(project.root, "rev-parse", "-q", "--verify", ref).returncode == 0 for ref in (ours, theirs)}
        holds = lambda one, other: git(project.root, "merge-base", "--is-ancestor", other, one).returncode == 0
        start = main if has[ours] and not holds(theirs, ours) else theirs
        beside = main_held(project) if start == main and has[theirs] and not holds(ours, theirs) else ""
        if beside:
            start = theirs
            print(f"– `{branch}` starts from {theirs}: {main} in {beside} has commits not pushed, and lacks some of {theirs}'s")
        make = ["switch", "-q", "--no-track", "-c", branch, start] if switch else ["branch", "--no-track", branch, start]
        done = git(project.root, *make)
        if done.returncode != 0:
            raise SystemExit(f"making `{branch}` failed: {last_line(done)}. Then: `git {' '.join(make[:1] + make[2:])}`")
        if switch:
            before_record(project, branch)
        return branch
    if switch and git(project.root, "diff", "--quiet", "HEAD").returncode != 0:
        raise SystemExit("nothing written: this tree has uncommitted changes, and claim switches to the slice's "
                         "branch — commit or stash them, or pass --no-switch")
    tip, names = claim_base(project)
    s = slice_named(names if mint_mode(project) == "main" else Names(project), slice_id)
    refuse(s, f" on {REMOTE}/{main} — merge the slices first" if mint_mode(project) == "main" else "")
    branch = slice_branch(s)
    text = set_fields(s.text, {"branch": branch, **({"planned_by": planner} if planner else {}),
                               **({"owner": owner} if owner else {})})
    done = commit_on(names, {names.project.rel(s.doc): text}, claim_message(f"docs(slice): claim {slice_id} for {branch}"))
    if done.returncode != 0:
        raise SystemExit(f"cannot make the claim commit: {last_line(done)} — nothing written")
    if not push_claim(project, done.stdout.strip(), branch):
        if remote_branch(project, branch):
            raise SystemExit(f"{slice_id} is taken: someone claimed `{branch}` on {REMOTE} first — nothing written")
        raise SystemExit(f"{REMOTE} refused the claim branch `{branch}` — nothing written")
    switch_to_claim(project, slice_id, branch, done.stdout.strip(), switch)
    return branch


def take_stale(project: Project, slice_id: str, owner: str | None = None, switch: bool = True) -> tuple:
    """`claim --take-stale`: take a slice whose branch has had no commit for `claims.stale_after` hours,
    with a commit on that branch naming whom it was taken from; the work on it stays. Returns
    (branch, whom it was taken from)."""
    if not branch_claims(project):
        raise SystemExit("--take-stale reads the claim from the slice's remote branch: `mint: main`, or `claims.branch`")
    item = slice_named(Names(project), slice_id)
    if item is None and mint_mode(project) == "main":
        item = slice_named(fetch_main(project, remote_url(project))[1], slice_id)
    if item is None:
        raise SystemExit(f"no slice {slice_id}")
    branch = branch_of(item) or slice_branch(item)
    tip = remote_branch(project, branch)
    if not tip:
        raise SystemExit(f"{slice_id} has no branch `{branch}` on {REMOTE} — nothing to take"
                         + (f": it is claimed on the main branch; `release {slice_id}` frees it" if holder(item)
                            else f"; `claim {slice_id}`"))
    if not fetch_branch(project, branch):
        raise SystemExit(f"cannot fetch `{branch}` from {REMOTE} — nothing taken")
    hours, limit = commit_hours(project, tip), stale_hours(project)
    if hours < limit:
        raise SystemExit(f"{slice_id}'s claim is not stale: the last commit on `{branch}` is {hours:.0f} h old, "
                         f"under claims.stale_after ({limit:g} h) — ask whoever holds it; nothing taken")
    if switch and git(project.root, "diff", "--quiet", "HEAD").returncode != 0:
        raise SystemExit("nothing taken: this tree has uncommitted changes — commit or stash them, or pass --no-switch")
    here = git(project.root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}").stdout.strip()
    if here and git(project.root, "merge-base", "--is-ancestor", here, tip).returncode != 0:
        raise SystemExit(f"`{branch}` here has commits {REMOTE}/{branch} does not — push or delete them first; nothing taken")
    names = Names(project, tip)
    names.project = project
    s = slice_named(names, slice_id)
    if s is None:
        raise SystemExit(f"`{REMOTE}/{branch}` holds no {slice_id} file — nothing taken")
    if slice_stage(s.fm, s.text)[0] != "planning":
        raise SystemExit(f"{slice_id}'s work order is published on `{branch}` — a claim goes stale only before it; "
                         f"taking over the build is the person's call: `take {slice_id} --force`. Nothing taken")
    me = resolve_owner(project, owner or "")
    was = owner_of(s) or unset_if_template(s.fm.get("planned_by")) or "nobody named"
    fields = {"planned_by": me, **({"owner": me} if owner else {})}
    when = git(project.root, "log", "-1", "--format=%cs", tip).stdout.strip()
    done = commit_on(names, {names.project.rel(s.doc): set_fields(s.text, fields)},
                     claim_message(f"docs(slice): {slice_id} stale claim taken from {was} by {me}",
                                   f"No commit on `{branch}` since {when}, past claims.stale_after ({limit:g} h)."))
    if done.returncode != 0:
        raise SystemExit(f"cannot make the commit: {last_line(done)} — nothing taken")
    if not push_claim(project, done.stdout.strip(), branch, expect=tip):
        raise SystemExit(f"`{REMOTE}/{branch}` moved while taking it — someone is working on it; nothing taken")
    switch_to_claim(project, slice_id, branch, done.stdout.strip(), switch)
    return branch, was


def claim_work(project: Project, branch: str, tip: str, rel: str) -> list:
    """The commits on a claim branch past the main branch that are not claims — a claim commit carries
    the trailer and changes the slice file alone. Raises when the branch cannot be read: nothing is
    ever deleted on a guess."""
    main = main_branch(project)
    if git(project.root, "fetch", "-q", REMOTE, f"+refs/heads/{main}:refs/remotes/{REMOTE}/{main}").returncode != 0:
        raise SystemExit(f"cannot fetch `{main}` from {REMOTE} — nothing released")
    done = git(project.root, "log", "--format=%x1e%H%x1f%(trailers:key=" + CLAIM_TRAILER + ",valueonly)%x1f",
               "--name-only", tip, "--not", f"{REMOTE}/{main}")
    if done.returncode != 0:
        raise SystemExit(f"cannot read `{branch}`'s commits ({last_line(done)}) — nothing released")
    work = []
    for row in done.stdout.split("\x1e"):
        if not row.strip():
            continue
        commit, trailer, files = (row.split("\x1f") + ["", ""])[:3]
        if not trailer.strip() or {f.strip() for f in files.split("\n") if f.strip()} - {rel}:
            work.append(commit.strip())
    return work


def release(project: Project, slice_id: str, say=None) -> str:
    """Give back a slice nobody is building. With branch claims, delete its remote branch — refused when
    the branch holds work past its claim, or cannot be read — and the local one when it holds nothing
    more and is not checked out. A claim made the old way, `branch:` on the main branch, is cleared
    there as read from the remote (in this tree under `mint: local`). Returns the branch it was held on."""
    main = main_branch(project)
    say = say or (lambda text: print(text, file=sys.stderr))

    def free(names: Names):
        s = slice_named(names, slice_id)
        if s is None:
            raise SystemExit(f"no slice {slice_id}" + (f" on {REMOTE}/{main}" if names.commit else ""))
        if not claimed(s):
            raise SystemExit(f"{slice_id} is not held — " + (holder(s) or "planned, with no branch"))
        old = branch_of(s) or "no branch"
        text = set_fields(s.text, {"state": "planned", "branch": "", **({"planned_by": ""} if "planned_by" in s.fm else {})})
        return old, f"docs(slice): release {slice_id} from {old}", {names.project.rel(s.doc): text}

    if not branch_claims(project):
        old, _, files = free(Names(project))
        for rel, text in files.items():
            write(os.path.join(project.root, rel), text)
        return old
    shared = mint_mode(project) == "main"
    here = slice_named(Names(project), slice_id)
    there = slice_named(fetch_main(project, remote_url(project))[1], slice_id) if shared else here
    known = there or here
    if known is None:
        raise SystemExit(f"no slice {slice_id}")
    old_claim = there is not None and there.state == "planned" and bool(branch_of(there))   # on the main branch
    branch = branch_of(there) if old_claim else slice_branch(known)
    tip = remote_branch(project, branch)
    if not tip and not old_claim:
        raise SystemExit(f"{slice_id} is not held — no branch `{branch}` on {REMOTE}")
    if tip:
        if not fetch_branch(project, branch):
            raise SystemExit(f"cannot fetch `{branch}` from {REMOTE} — nothing released")
        work = claim_work(project, branch, tip, project.rel(known.doc))
        if work:
            raise SystemExit(f"{slice_id} is being built: `{REMOTE}/{branch}` holds {len(work)} commit"
                             f"{'s' if len(work) != 1 else ''} past its claim — its owner deletes the branch "
                             f"(`git push {REMOTE} --delete {branch}`), or `take {slice_id} --force` takes it over")
        done = git(project.root, *NO_HOOKS, "push", "--porcelain", "--no-verify",
                   f"--force-with-lease=refs/heads/{branch}:{tip}", REMOTE, f":refs/heads/{branch}")
        if done.returncode != 0:
            raise SystemExit(f"`{REMOTE}/{branch}` moved while releasing it ({push_said(done)}) — nothing released")
        mine = git(project.root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}").stdout.strip()
        if mine and git(project.root, "merge-base", "--is-ancestor", mine, tip).returncode == 0:
            if current_branch(project) == branch:
                say(f"this tree is still on `{branch}`: `git switch {main}`, then `git branch -D {branch}`")
            else:
                git(project.root, "branch", "-q", "-D", branch)
    if old_claim:
        if shared:
            on_main(project, free)
        else:
            free_here = free(Names(project))[2]
            for rel, text in free_here.items():
                write(os.path.join(project.root, rel), text)
    return branch


def migrate_claims(project: Project) -> list:
    """`claim --migrate`: each slice claimed the old way — `planned` with `branch:` on the main branch —
    gets its claim on the remote, so nobody loses a slice they hold: this clone's branch when it has
    one, else a claim commit. A branch already there is the claim. Returns [(slice, branch, what was done)]."""
    if mint_mode(project) != "main":
        raise SystemExit("--migrate moves `mint: main`'s claims off the main branch; under `mint: local` there are none")
    tip, names = fetch_main(project, remote_url(project))
    plan = project.rel(project.plan_dir)
    found = git(project.root, "-c", "grep.fullName=false", "grep", "-l", "-E", r"^branch: *[^<[:space:]]", tip, "--",
                f"./{plan}").stdout.split()
    ids = sorted({m.group(1) for path in found if (m := re.match(r"([A-Z]+-\d+)", os.path.basename(path.split(":", 1)[-1])))},
                 key=natural_key)
    out = []
    for slice_id in ids:
        s = slice_named(names, slice_id)
        if s is None or s.state != "planned" or not branch_of(s):
            continue
        branch = branch_of(s)
        if remote_branch(project, branch):
            out.append((s.id, branch, "its branch is on the remote already"))
            continue
        here = git(project.root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}").stdout.strip()
        if here:
            ok, did = push_claim(project, here, branch), "this clone's branch pushed"
        else:
            done = commit_on(names, {names.project.rel(s.doc): s.text},
                             claim_message(f"docs(slice): claim {s.id} for {branch}",
                                           f"Moved off `{main_branch(project)}` by `claim --migrate`."))
            ok, did = done.returncode == 0 and push_claim(project, done.stdout.strip(), branch), "claim branch pushed"
        out.append((s.id, branch, did if ok else "refused — look at it by hand"))
    return out


# ---------------------------------------------------------------- order (CH-212)

def renumbered(names: Names, ids: list, with_order: list) -> tuple:
    """({path: text} of what changes, [(ID, order)]): the items named take 1, 2, 3…; every other item
    that has an `order:` keeps its place among them, renumbered after. `with_order` lists the files
    that have one."""
    located = names.located()
    by_path = {doc: ident for ident, rows in located.items() for _, doc, _ in rows}
    named = []
    for ident in ids:
        rows = located.get(ident, [])
        if len(rows) != 1:
            raise SystemExit(f"no item {ident} in the plan" if not rows else
                             f"{ident} is {' and '.join(r[1] for r in rows)} — `check` names the one to rename; fix that first")
        named.append((ident, rows[0][1]))
    others = []
    for rel in with_order:
        ident = by_path.get(rel)
        if ident is None or ident in ids:
            continue
        value = str((parse_front_matter(names.read(rel) or "")[0] or {}).get("order") or "")
        if value.isdigit() and int(value) > 0:
            others.append((int(value), ident, rel))
    # Items that shared an order still share one, so the plan order still decides between them.
    after = {old: len(named) + k for k, old in enumerate(sorted({o for o, _, _ in others}), 1)}
    files, rows = {}, []
    for n, ident, rel in [(k, i, r) for k, (i, r) in enumerate(named, 1)] + \
            [(after[o], i, r) for o, i, r in sorted(others, key=lambda row: (row[0], natural_key(row[1])))]:
        text = names.read(rel) or ""
        fm = parse_front_matter(text)[0] or {}
        if str(fm.get("order") or "") != str(n):
            files[rel] = set_fields(text, {"order": n})
        rows.append((ident, n))
    return files, rows


def order_items(project: Project, ids: list) -> list:
    """`spry plan order S-3 T-9 B-2`: those first, in that order, written as one commit on the main branch
    under `mint: main` (then brought here), in this tree under `mint: local`. Returns [(ID, order)]."""
    if len(set(ids)) != len(ids):
        raise SystemExit("an item is named twice — each takes one place")
    if mint_mode(project) == "local":
        names = Names(project)
        with_order = [project.rel(i.doc) for i in project.items.values() if "order" in i.fm]
        files, rows = renumbered(names, ids, with_order)
        for rel, text in files.items():
            write(os.path.join(project.root, rel), text)
        return rows
    plan = project.rel(project.plan_dir)

    def step(names: Names):
        found = git(project.root, "-c", "grep.fullName=false", "grep", "-l", "-E", r"^order:", names.commit, "--",
                    f"./{plan}").stdout.split()
        with_order = [os.path.normpath(path.split(":", 1)[1]).replace(os.sep, "/") for path in found]
        files, rows = renumbered(names, ids, with_order)
        if not files:
            raise SystemExit("already in that order — nothing written")
        return rows, f"docs(plan): order {', '.join(ids)}", files

    rows, commit, _ = on_main(project, step, can_bring_in(project))
    bring_in(project, commit, f"the order of {', '.join(ids)}")
    return rows


def args_order(p):
    p.add_argument("items", nargs="*", help="plan items, first first; none lists the order")


def cmd_order(project, args) -> int:
    if not args.items:
        rows = sorted((int(i.fm["order"]), natural_key(i.id), i) for i in project.items.values()
                      if str(i.fm.get("order") or "").isdigit() and int(i.fm["order"]) > 0)
        for n, _, i in rows:
            print(f"{n}. {i.id} {i.title} — {project.progress(i)}")
        if not rows:
            print("no item has an `order:` — the backlog is in plan order")
        return 0
    for ident, n in order_items(project, args.items):
        print(f"{n}. {ident}")
    print("written" + ("; commit it" if mint_mode(project) == "local" else f" on {main_branch(project)} and brought here"))
    return 0


command("order", "put plan items first in the backlog, in the order named; the rest keep theirs",
        args_order, cmd_order)


# ---------------------------------------------------------------- pr-body

PR_BODY_MAX = 60_000    # bytes; past this nobody reads the rows, and GitHub refused a body of 633 KB (it kept one of 119 KB)
FOLDED_ROWS_MAX = 50    # rows a folded body still names one by one


def pr_body(project: Project, slice_id: str, base: str | None = None) -> str:
    """The slice file as the PR's body. One too long to read — a `--whole` falsify table runs to
    hundreds of rows — gives the table as counts and the rows a person must judge."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    lines = item.text.split("\n")
    start = next((i for i in range(item.body_start, len(lines)) if lines[i].strip() == "## Work order"), None)
    if start is None:
        raise SystemExit(f"{project.rel(item.doc)} has no `## Work order` section")
    body = re.sub(r"<!-- guide:.*?-->\n?", "", "\n".join(lines[start:]), flags=re.S)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    if falsify_text(item) is not item.text:   # CH-198: the table from its sidecar, where the slice holds a count
        table = "\n".join(l for _i, l in section_lines(falsify_text(item), "Falsify") if l.startswith("|"))
        body = re.sub(r"^(### Falsify[ \t]*\n.*?)(?=^#{2,3} |\Z)",
                      lambda m: re.sub(r"^- .*\]\(" + re.escape(os.path.basename(falsify_sidecar(item))) + r"\)[ \t]*$\n?", "",
                                       m.group(1), flags=re.M).rstrip() + f"\n\n{table}\n\n", body, flags=re.S | re.M).strip()
    parent = f" · {item.parent.label}" if item.parent else ""
    head = f"**{item.label}**{parent} — `{project.rel(item.doc)}`\n\n"
    whole = f"{head}{reviewer_page(project, item, base)}{body}\n"
    rows = falsify_table(item)
    if len(whole.encode("utf-8")) <= PR_BODY_MAX or not rows:
        return whole
    note = (f"### Falsify\n\n- {len(rows)} rows, left out of a body too long to hold them: the counts are under "
            f"*For the reviewer*, the table in `{project.rel(falsify_sidecar(item) if falsify_text(item) is not item.text else item.doc)}`\n\n")
    body = re.sub(r"^### Falsify[ \t]*\n.*?(?=^#{2,3} |\Z)", lambda _m: note, body, flags=re.S | re.M).strip()
    return f"{head}{reviewer_page(project, item, base, fold=True)}{body}\n"


FRESH_CONTEXT = default("slices.fresh_context")   # `slices.fresh_context`: tokens of context above which a skill, or a slice's next step, starts in a fresh session


def fresh_context(project: Project) -> int:
    value = (project.config.get("slices") or {}).get("fresh_context", FRESH_CONTEXT)
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0 else 0


def session_context(project: Project) -> int | None:
    """Tokens of context this checkout's agent session carries, from its newest log — the session that
    made this call spoke last. None when no log is found."""
    try:
        transcript = session_log({"path": tree_top(project.root)}, project, time.time())
    except (OSError, ValueError):
        return None
    return transcript.context if transcript and transcript.context else None


def context_stop(project: Project, then: str) -> str | None:
    """The line that stops a session too big to go on in (`slices.fresh_context`), naming what to run
    after `/clear`; None when it is small enough, unmeasured, or the check is off."""
    limit = fresh_context(project)
    context = session_context(project) if limit else None
    if not context or context <= limit:
        return None
    return (f"this session carries {pace_tokens(context)} tokens of context, over `slices.fresh_context` "
            f"({pace_tokens(limit)}), and every request reads all of it again — stop here: [Run] `/clear`, "
            f"then `{then}`; the slice file holds everything it needs")


# ---------------------------------------------------------------- rigor (§25): level 0, light

RIGOR_LEVELS = (0, 1)   # 1 is spry as it was; 0 is light; 2–5 are a draft
LIGHT_DEFAULTS = defaults("slices.light", "max_lines", "never")


def rigor_of(project: Project, item: Item) -> int:
    """The level an item works at: its own `rigor:`, else the nearest one above it, else `rigor` in the
    config, else 1."""
    for node in [item] + item.ancestors():
        level = str(node.fm.get("rigor", "")).strip()
        if level in ("0", "1"):
            return int(level)
    level = project.config.get("rigor")
    return 0 if level == 0 and not isinstance(level, bool) else 1


def light_config(project: Project) -> dict:
    given = (project.config.get("slices") or {}).get("light")
    conf = {**LIGHT_DEFAULTS, "never": list(LIGHT_DEFAULTS["never"])}
    if isinstance(given, dict):
        lines = given.get("max_lines")
        if isinstance(lines, int) and not isinstance(lines, bool) and lines > 0:
            conf["max_lines"] = lines
        if isinstance(given.get("never"), list):
            conf["never"] = [str(g) for g in given["never"]]
    return conf


def light(project: Project, item: Item, base: str | None = None, head: str | None = None) -> tuple | None:
    """None for a slice at level 1. At level 0, (True, why) while it fits the light limits and
    (False, why) once it does not: a file its plan names or its branch changed is under
    `slices.light.never`, or the branch changed more code than `slices.light.max_lines`. The tool
    decides this, never the agent — light skips a reading, so its limits are not a judgement call."""
    if item.type != "slice" or rigor_of(project, item) != 0:
        return None
    conf = light_config(project)
    never = [glob_regex(g) for g in conf["never"]]
    paths, lines = set(plan_paths(item.text)), None
    if base and head and item.state != "planned":
        fork = git(project.root, "merge-base", base, head).stdout.strip()
        if fork:
            done = git(project.root, "diff", "--name-only", "--no-renames", "--relative", f"{fork}..{head}")
            paths |= {p for p in done.stdout.split("\n") if p.strip()}
            lines = span_lines(project, f"{fork}..{head}")[0]
    kept = sorted(p for p in paths if any(g.match(p) for g in never))
    if kept:
        return False, f"`{kept[0]}`" + (f" and {len(kept) - 1} more" if len(kept) > 1 else "") + " is under `slices.light.never`"
    if lines is not None:
        found = light_content(project, fork, head)
        if found:
            return False, found + " — never light, whatever the paths"
    if lines is not None and lines > conf["max_lines"]:
        return False, f"{lines} lines of code changed (tests not counted), over `slices.light.max_lines` ({conf['max_lines']})"
    return True, (f"{lines} lines of code changed (tests not counted), " if lines is not None else "") + f"`slices.light.max_lines` is {conf['max_lines']}"


# What no path glob can see, so light never takes it whatever `slices.light.never` says (CH-186): a column
# dropped, and a contract — a schema other programs read — changed.
DROPPED_COLUMN = re.compile(r"(?i)\bDROP\s+COLUMN\b|\b(?:drop_column|remove_column|dropColumns?|RemoveField)\b")
CONTRACT_FILES = ("**/*.proto", "**/*.graphql", "**/*.gql", "**/openapi*.json", "**/openapi*.yaml", "**/openapi*.yml",
                  "**/swagger*.json", "**/swagger*.yaml", "**/swagger*.yml", "**/*.avsc")


def public_head(text: str) -> str | None:
    """A public declaration's head — the line up to its body or value, spaces aside — or None."""
    if not PUBLIC_LINE.pattern or not PUBLIC_LINE.search(text):
        return None
    return unspaced(re.split(r"\{|\s=\s|=>", text, 1)[0])


def light_content(project: Project, fork: str, head: str) -> str | None:
    """Why a branch is not light from what it changed, not where: a new dependency in a manifest a stack
    reads, a dropped column, a contract file changed, or a public declaration removed or changed in
    code. None when it is none of these."""
    tests = project._test_globs()
    for path, new in new_dependencies(project, fork, head)[:1]:
        return f"a new dependency, `{new[0]}`" + (f" and {len(new) - 1} more" if len(new) > 1 else "") + f", in `{path}`"
    names = [p for p in git(project.root, "diff", "--name-only", "--no-renames", "--relative", f"{fork}..{head}").stdout.split("\n") if p]
    contracts = [glob_regex(g) for g in CONTRACT_FILES]
    changed = sorted(p for p in names if any(g.match(p) for g in contracts))
    if changed:
        return f"a contract changed: `{changed[0]}`"
    diff = git(project.root, "diff", "--relative", "-U0", "--no-renames", f"{fork}..{head}", "--", ".", ":(exclude)spry")
    current, removed, added = None, [], set()
    for line in diff.stdout.split("\n"):
        if line.startswith("--- "):   # a deleted file keeps its old path: its declarations went with it
            current = line[6:] if line.startswith("--- a/") else None
        elif line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else current
        elif current is None or any(g.match(current) for g in tests) or line.startswith(("+++", "---")):
            continue
        elif line.startswith("+"):
            if DROPPED_COLUMN.search(line[1:]):
                return f"a dropped column, in `{current}`"
            declared = public_head(line[1:])
            if declared:
                added.add(declared)
        elif line.startswith("-"):
            declared = public_head(line[1:])
            if declared:
                removed.append((current, declared, line[1:].strip()))
    gone = [(path, text) for path, declared, text in removed if declared not in added]
    if gone:
        return f"a public declaration removed or changed, `{gone[0][1][:60]}` in `{gone[0][0]}`"
    return None


def risk(project: Project, item: Item, base: str | None = None, head: str | None = None) -> tuple | None:
    """None unless `slices.design_review` is `risk`; then (risky, why) for a slice. The tool reads what it can —
    a file under `slices.risk`, a contract file, a `critical` criterion — and that always wins. What no path
    shows (personal data, money, permissions) is the planner's word, `risk:` on the slice or the item it
    builds: `none`, or what is at stake. With no word the slice is risky: silence is not a judgement."""
    if item.type != "slice" or (project.config.get("slices") or {}).get("design_review") != "risk":
        return None
    return risk_of(project, item, base, head)


def risk_of(project: Project, item: Item, base: str | None = None, head: str | None = None) -> tuple:
    """(risky, why) for a slice, whatever the settings ask of a risky one."""
    given = (project.config.get("slices") or {}).get("risk", default("slices.risk"))
    globs = [str(g) for g in given] if isinstance(given, list) else default("slices.risk")
    paths = set(plan_paths(item.text))
    if base and head and item.state != "planned":
        done = git(project.root, "diff", "--name-only", "--no-renames", "--relative", f"{base}...{head}")
        paths |= {p for p in done.stdout.split("\n") if p.strip()}
    for wanted, what in ((globs, "is under `slices.risk`"), (CONTRACT_FILES, "is a contract other programs read")):
        found = sorted(p for p in paths if any(glob_regex(g).match(p) for g in wanted))
        if found:
            return True, f"`{found[0]}`" + (f" and {len(found) - 1} more" if len(found) > 1 else "") + f" {what}"
    named = item.parent.fm.get("critical") if item.parent is not None else None
    covers = item.fm.get("covers") if isinstance(item.fm.get("covers"), list) else []
    critical = [str(a) for a in named if a in covers] if isinstance(named, list) else []
    if critical:
        return True, f"it covers a `critical` criterion, {', '.join(critical)}"
    for node in (item, item.parent):
        said = unset_if_template(node.fm.get("risk")).strip() if node is not None else ""
        if said:
            return (False, "`risk: none`, and no file or criterion says otherwise") if said.lower() == "none" else (True, f"`risk: {said}`")
    return True, "no `risk:` says it is routine"


def risk_unread(project: Project, item: Item, base: str | None, head: str | None) -> str:
    """Why a slice is risky, by its plan or by what its branch changed, when nobody read its design; else
    empty. Whether it was planned as routine is not asked: a build corrects the plan it works from."""
    found = risk(project, item, base, head) if design_review(item.text) is None else None
    return found[1] if found and found[0] else ""


def design_due(project: Project, item: Item, base: str | None = None, head: str | None = None) -> bool:
    """Whether a slice's work order must still be read before the code: not when it was, nor for a light
    slice, nor for a routine one under `slices.design_review: risk`."""
    fits, risky = light(project, item, base, head), risk(project, item, base, head)
    return design_review(item.text) is None and not (fits and fits[0]) and not (risky and not risky[0])


def slices_word(project: Project, key: str) -> str:
    """A `slices` setting that takes one of a few words; one it does not take reads as the default."""
    value = (project.config.get("slices") or {}).get(key)
    return value if value in CONFIG_WORDS[f"slices.{key}"] else default(f"slices.{key}")


def break_due(project: Project, item: Item, base: str | None = None, head: str | None = None) -> str:
    """Why a second reviewer tries to break the slice at close, given no work order; empty when none does
    (`slices.break_review`). Never for a light slice: one reading is what light means."""
    asked = slices_word(project, "break_review")
    if asked == "never" or item.type != "slice":
        return ""
    fits = light(project, item, base, head)
    if fits is not None and fits[0]:
        return ""
    risky, why = risk_of(project, item, base, head)
    return "`slices.break_review`: always" if asked == "always" else f"risky: {why}" if risky else ""


def brief_break(project: Project, slice_id: str) -> str:
    """What the reviewer who only tries to break a slice reads: what was asked, the diff, and that one check.
    Never the work order, nor what the session wrote down of why: a reader who has it trusts what it says, and
    does not miss what it leaves out."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    base, head, mine = step_base(project), step_head(project, item, None), project.rel(project.spry)
    item = item_at(project, item, head) if head else item
    out, asked = [f"**{item.label}** — you are given no work order on purpose. Open no slice file (`SL-*.md`), no decision or "
                  f"other file this change adds under `{mine}/`, and not the pull request's body. A rule or criterion cited by its ID "
                  f"is in that item's `README.md`, under `{mine}/plan`.\n"], item.parent
    if asked is not None:
        text = "\n".join(strip_blocks(asked.text).split("\n")[asked.body_start:])
        text = re.sub(r"<!--.*?-->\n?", "", text, flags=re.S)
        text = re.sub(r"^## (?:Conflict check|Slices|Children|Proof)\b.*?(?=^## |\Z)", "", text, flags=re.S | re.M | re.I)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        covers = [str(c) for c in item.fm.get("covers") or []] if isinstance(item.fm.get("covers"), list) else []
        out.append(f"## What was asked\n\n{text}\n" + (f"\nThis change covers {', '.join(covers)}. Another criterion is another slice's.\n"
                                                         if covers and asked.type == "story" else ""))
    if head is None:   # never an empty diff that reads as a clean one
        out.append(f"## Diff\n\nThe slice's branch is not known here — `git fetch {REMOTE}`, then this command again\n")
    elif git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode == 0:
        done = git(project.root, "diff", f"{base}...{head}", *(generated_pathspec(project) or ["--", ":/"]), f":(exclude){mine}")
        text, left = done.stdout.rstrip(), generated_left_out(project, f"{base}...{head}")
        out.append((f"## Diff\n\n```diff\n{text}\n```\n" if text else "## Diff\n\nnothing yet\n")
                   + f"\nLeft out: what the change writes under `{mine}/`.\n" + (f"\n{left}\n" if left else ""))
    else:
        out.append(f"## Diff\n\n{base} is not known here — `git fetch`\n")
    return "\n".join(out + ["## Procedure\n\nDo *Break it*, and no other check. Report each finding as *Findings* says; the merge's "
                            "questions and Ask 1 are not yours.\n\n" + proc_for(project, "review-break", item)])


def brief_rigor(project: Project, item: Item, skill: str, base: str | None, head: str | None) -> str:
    """What level 0 changes for the skill about to start — printed only for a slice at level 0."""
    state = light(project, item, base, head)
    if state is not None and not state[0] and (risk(project, item, base, head) or (True,))[0] is False:
        state = None   # over the light limits, and routine: no design review either way
    if state is None:
        read_first = risk(project, item)
        if skill not in ("slice-plan", "slice-open") or design_review(item.text) is not None:
            return ""
        if read_first is None:   # every design is read; whether one more reviewer comes at close is the plan's word too
            if slices_word(project, "break_review") != "risk":
                return ""
            risky, why = risk_of(project, item)
            return ("## Rigor\n\n" + (f"- **Risky:** {why}. One more reviewer tries to break it at close (`slices.break_review`). Nothing at "
                                      "stake → write `risk: none`." if risky else
                                      f"- **Routine:** {why}. No reviewer at close who only breaks it. The plan turns out to touch personal data, "
                                      "money, permissions, a published interface or stored data → say so in `risk:`.") + "\n")
        return "## Rigor\n\n" + (f"- **Risky:** {read_first[1]}. The design review runs (*Plan* step 4)." if read_first[0] else
                                 f"- **Routine:** {read_first[1]}. No design review — skip *Plan* step 4 and write no "
                                 "`### Design review`. The plan turns out to touch personal data, money, permissions, a "
                                 "published interface or stored data → say so in `risk:`, and run it.") + "\n"
    fits, why = state
    conf = light_config(project)
    limits = (f"at most {conf['max_lines']} lines of code changed (`slices.light.max_lines`)"
              + (", and no file under `slices.light.never` (" + ", ".join(f"`{g}`" for g in conf["never"]) + ")" if conf["never"] else ""))
    if skill in ("slice-plan", "slice-open", "slice-build"):
        rows = ([f"- **Light (level 0):** no design review — skip *Plan* step 4 and write no `### Design review`. "
                 f"Everything else in the procedure holds, *When to stop and ask* first.",
                 f"- It stays light with {limits}. The tool measures both; past either, the close reviews it in full. "
                 f"A plan that needs more is not light: say so in the summary, and run step 4."]
                if fits else
                [f"- **Level 0 asked, not light:** {why}. The design review runs (*Plan* step 4), and the close reviews it in full."])
    else:
        rows = ([f"- **Light (level 0):** {why}. One reviewer reads the whole diff at step 5 — `spry.py slice step {item.id} "
                 f"--ranges` prints the one diff — not one for each step and one for the seams."]
                if fits else
                [f"- **No longer light:** {why}. Step 5 reviews it in full, with the reviewers `step {item.id} --ranges` names. "
                 f"No design review was done: tell the reviewer of the whole diff, who also runs the five checks of *Plan* step 4."])
    return "## Rigor\n\n" + "\n".join(rows) + "\n"


BRIEF_SKILLS = ("slice-open", "slice-plan", "slice-build", "slice-close")


def brief(project: Project, slice_id: str, diff: bool = False, skill: str | None = None) -> str:
    """What a session or a reviewer needs of a slice, in one call: its work order with the criteria in
    words, and what the branch changed — the whole diff with `diff`. Without it, a session about to start
    `skill` is told when its context is better left behind (`slices.fresh_context`); with no skill named,
    the one the slice's state calls for."""
    item = project.items.get(slice_id)
    if item is not None and item.type in ("story", "task", "bug") and not diff:
        return brief_parent(project, item)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    base = f"{REMOTE}/{main_branch(project)}"
    branch = str(item.fm.get("branch") or "")
    head = "HEAD" if not branch or current_branch(project) == branch else f"{REMOTE}/{branch}"
    known = git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode == 0
    out, named, stop = [], None if diff else skill, None
    if not diff:
        skill = skill or ("slice-close" if item.state in ("open", "closed") else "slice-open")
        stop = context_stop(project, f"/spry:{skill} {item.id}")
        if stop:
            out.append(f"! {stop}\n")
    if "## Work order" in item.text:
        out.append(pr_body(project, item.id, base if known else None))
    else:   # planned, its work order not written yet: the slice as /spry:slice left it, and what it covers
        page = reviewer_page(project, item, None)
        out.append(f"**{item.label}** — `{project.rel(item.doc)}`\n\n{page}" + "\n".join(item.text.split("\n")[item.body_start:]).strip() + "\n")
    if known:
        stat = git(project.root, "diff", "--stat", f"{base}...{head}").stdout.rstrip()
        out.append(f"## Changed since {base}\n\n" + (f"```\n{stat}\n```" if stat else "nothing yet") + "\n")
        if diff and stat:
            text = git(project.root, "diff", f"{base}...{head}", *generated_pathspec(project)).stdout.rstrip()
            left = generated_left_out(project, f"{base}...{head}")
            out.append(f"## Diff\n\n```diff\n{text}\n```\n" + (f"\n{left}\n" if left else ""))
    else:
        out.append(f"## Changed\n\n{base} is not known here — `git fetch`\n")
    if diff:   # a reviewer: the checks it runs, in the call that gave it the diff
        out.append("## Procedure\n\n" + proc_for(project, "review-slice", item))
    if not diff and item.state in ("planned", "open"):
        waits = brief_waits(project, [item, *([item.parent] if item.parent else [])])
        if waits:
            out.append(waits)
    if named and not stop:
        if named == "slice-open" and whole(project, item) and not work_order_missing(project, item) and not design_due(project, item):
            named = "slice-build"   # its work order came with the plan: what is left to read is the build's
        parts = [("", text, None) for text in out]   # (cut, whole, what stands for it when it is left out)
        rigor = brief_rigor(project, item, named, base if known else None, head)
        if rigor:
            parts.append(("", rigor, None))
        if named in ("slice-plan", "slice-open"):
            parts += brief_plan(project, item)
        if named in ("slice-plan", "slice-open", "slice-build"):
            guides = brief_guides(project, item)
            parts.append(("guides", guides, brief_guides_cut(item, guides)))
        if named == "slice-close" and known:
            parts.append(("", brief_close(project, base), None))
        if named in ("slice-build", "slice-open"):
            parts.append(("", brief_red_rules(project), None))
        if named in ("slice-build", "slice-open", "slice-close") and whole(project, item):
            parts.append(("", proc(project, "whole", ["Build and close"]), None))
        return brief_fit(project, parts, named, "## Procedure\n\n" + proc_for(project, named, item))
    return "\n".join(out)


# What `brief.max_chars` leaves out, in the order it goes, and how the brief's own line names it. An
# agent's shell shows about 30,000 characters of one command: a longer brief is saved to a file and read
# back a page a call, and every call reads the session's whole context again.
BRIEF_CUTS = {"related": "similar items scored low", "stage": "the build's procedure", "feature": "the feature's prose",
              "guides": "every convention page and pattern past the first", "procedure": "the procedure, a call of its own"}
# `slice-open` plans first: what it builds by is not needed until the work order is published.
BRIEF_LATER = ("Build", "While building")


def brief_fit(project: Project, parts: list, skill: str, procedure: str) -> str:
    """A brief for a skill, within `brief.max_chars`: whole when it fits or the setting is 0, else with the
    fewest cuts that fit, taken in BRIEF_CUTS's order. When the four together do not fit, the procedure
    leaves for a call of its own and the others come back, as many as fit."""
    given = (project.config.get("brief") or {}).get("max_chars", default("brief.max_chars"))
    limit = given if isinstance(given, int) and not isinstance(given, bool) and given > 0 else 0
    stage = None
    if limit and skill == "slice-open":
        stage = ("## Procedure\n\n" + proc_for(project, skill, without=BRIEF_LATER).rstrip("\n") + "\n\nLeft out, for when "
                 "you build: `spry.py kit proc slicing " + " ".join(f'"{s}"' for s in BRIEF_LATER) + "`\n")
    apart = "## Procedure\n\nNot printed here. Read it now, before anything else: "
    apart += ("`spry.py kit proc --for slice-plan`; then, when you build, `spry.py kit proc --for slice-build`\n" if skill == "slice-open"
              else f"`spry.py kit proc --for {skill}`\n")
    parts = parts + [("stage", procedure, stage)]
    can = [c for c in ("related", "stage", "feature", "guides") if any(cut == c and short is not None for cut, _whole, short in parts)]

    def page(cuts: list) -> str:
        texts = [short if cut in cuts and short is not None else whole for cut, whole, short in parts]
        if "procedure" in cuts:
            texts[-1] = apart
        note = [f"Left out to fit `brief.max_chars` ({limit}): " + "; ".join(BRIEF_CUTS[c] for c in cuts)
                + ". The command for each is where it was.\n"] if cuts else []
        return "\n".join(note + texts)

    whole = page([])
    if not limit or len(whole) <= limit:
        return whole
    rest = [c for c in can if c != "stage"]
    tries = [can[:n] for n in range(1, len(can) + 1)] + [rest[:n] + ["procedure"] for n in range(len(rest) + 1)]
    shown = whole
    for cuts in tries:
        shown = page(cuts)
        if len(shown) <= limit:
            break
    return shown


WAITS_FOR = re.compile(r"\b(until|once)\s+(?:the\s+)?\[?`?([A-Z]{1,4}-\d+)\b", re.I)


def waits_built(project: Project, item: Item) -> list:
    """[(line, word, the item waited for, its closed slices)] for each line of an unbuilt story, task, bug
    or slice that waits — *until* or *once* — on an item whose slices are all closed: it is built, and the
    line is out of date. *After* is not read: it tells what happened far more often than what is awaited.
    Nor is the conflict check's dated *Checked* line, true the day it was written."""
    if item.type not in ("story", "task", "bug", "slice") or item.state in ("closed", "done", "dropped"):
        return []
    mine = [c for c in item.children if c.type == "slice"]
    if mine and all(c.state in ("closed", "dropped") for c in mine):
        return []
    own, out, fenced = {item.id, *(p.id for p in item.ancestors())}, [], False
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), strip_blocks(item.text), flags=re.S)
    for n, line in enumerate(text.split("\n"), 1):
        if FENCE.match(line):
            fenced = not fenced
        if fenced or n <= item.body_start or re.match(r"\s*- Checked \d", line):
            continue
        for word, ident in WAITS_FOR.findall(line):
            dep = project.items.get(ident.upper())
            if dep is None or dep.id in own or dep.type not in ("story", "task", "bug", "slice"):
                continue
            slices = [dep] if dep.type == "slice" else [c for c in dep.children if c.type == "slice"]
            closed = [s.id for s in slices if s.state == "closed"]
            if closed and all(s.state in ("closed", "dropped") for s in slices) and not any(o[0] == n and o[2] is dep for o in out):
                out.append((n, word.lower(), dep, closed))
    return out


def waits_text(word: str, dep: Item, closed: list) -> str:
    if dep.type == "slice":
        return f'says "{word} {dep.id}", and {dep.id} is closed'
    ids = ", ".join(closed[:4]) + (f" and {len(closed) - 4} more" if len(closed) > 4 else "")
    return f'says "{word} {dep.id}", and {dep.id}\'s slices are closed ({ids})'


def brief_waits(project: Project, items: list) -> str:
    """What the slice or its parent still waits for that is already built; empty when nothing is."""
    rows = [f"- `{project.rel(i.doc)}:{n}` {waits_text(word, dep, closed)} — `{project.rel(dep.doc)}`"
            for i in items for n, word, dep, closed in waits_built(project, i)]
    return ("## Already built\n\nThese lines wait for something that is built. Build on it, not on what the line "
            "says stands in until then, and correct the line:\n\n" + "\n".join(rows) + "\n") if rows else ""


def brief_parent(project: Project, item: Item) -> str:
    """`brief <story|task|bug>`, for /spry:slice's *Split* (CH-215): the caps the slices are packed
    under, and how far this project's estimates usually miss, so the steps are summed and corrected."""
    story = story_config(project)
    if story["whole"] and sum(c.type == "slice" and c.state != "dropped" for c in item.children) < 2:
        return (f"**{item.label}** — `{project.rel(item.doc)}`\n\n- {estimate_line(project)}\n- one slice holds it whole "
                f"(`slices.story.whole`), up to `slices.story.max_steps` {story['max_steps']} steps"
                + (f" and `slices.story.max_lines` {story['max_lines']} code lines" if story["max_lines"] else "")
                + " by the corrected estimate; when to split it instead: `spry.py kit proc whole`\n"
                + ("\n" + waits if (waits := brief_waits(project, [item])) else ""))
    steps = steps_config(project)
    caps = (f"`slices.steps.max_lines` {steps['max_lines']} code lines" if steps["max_lines"] else "no line cap") + \
           f", `slices.steps.max` {steps['max']} steps"
    return (f"**{item.label}** — `{project.rel(item.doc)}`\n\n- {estimate_line(project)}\n- caps: {caps}; pack by the "
            f"corrected estimate, and record each slice's uncorrected sum as `estimate_lines`\n"
            + ("\n" + waits if (waits := brief_waits(project, [item])) else ""))


def brief_plan(project: Project, item: Item) -> list:
    """What a session about to write a work order reads next, so it asks for none of it one file at a
    time: the slice's parent and that parent's feature, whole but for their generated blocks, and
    what the conflict check starts from (`related`). As `brief_fit` takes them: the feature can shrink to
    its rules, and `related` can drop the items scored below `brief.related_min`."""
    out, seen = [], set()
    feature = next((p for p in item.ancestors() if p.type == "feature"), None)
    for doc in (item.parent, feature):
        if doc is None or doc.id in seen:
            continue
        seen.add(doc.id)
        body = "\n".join(doc.text.split("\n")[doc.body_start:])
        body = re.sub(r"\n{3,}", "\n\n", strip_blocks(body)).strip()
        head = f"## {doc.type.capitalize()} — `{project.rel(doc.doc)}`\n\n"
        short = None
        if doc is feature and doc is not item.parent:
            kept = "\n\n".join(m.group(0).strip() for m in BRIEF_RULES.finditer(body))
            short = (f"{head}**{doc.label}**\n\n" + (f"````markdown\n{kept}\n````\n\n" if kept else "")
                     + f"Its other sections are left out: read `{project.rel(doc.doc)}`\n")
            short = short if len(short) < len(head) + len(body) else None
        out.append(("feature" if short else "", f"{head}````markdown\n{body}\n````\n", short))
    found = "## Related — the conflict check starts here\n\n" + re.sub(r"^## ", "### ", related(project, item.doc), flags=re.M)
    least = (project.config.get("brief") or {}).get("related_min", default("brief.related_min"))
    least = least if isinstance(least, (int, float)) and not isinstance(least, bool) else default("brief.related_min")
    low = [m.group(0) for m in re.finditer(r"^- .* · (\d\.\d\d)\n", found, flags=re.M) if float(m.group(1)) < least]
    short = None
    if low:
        short = found
        for line in low[1:]:
            short = short.replace(line, "", 1)
        short = short.replace(low[0], f"- {len(low)} scored below {least} left out: `spry.py plan related {project.rel(item.doc)}`\n", 1)
    out.append(("related", found, short if short and len(short) < len(found) else None))
    return out


BRIEF_RULES = re.compile(r"^## (?:Rules|Acceptance criteria|Criteria)\b.*?(?=^## |\Z)", re.S | re.M)


def slice_files(project: Project, item: Item) -> tuple:
    """(paths, where from) the files a slice will touch: its steps' once written; before that, the
    files its parent's other slices and the items in its `related` name."""
    mine = plan_paths(item.text)
    if mine:
        return sorted(mine), "its steps"
    others = [s for s in (item.parent.children if item.parent else []) if s is not item and s.type == "slice"]
    named = item.fm.get("related") if isinstance(item.fm.get("related"), list) else []
    others += [project.items[r] for r in named if r in project.items]
    return sorted({p for s in others for p in plan_paths(s.text)}), "its parent's slices and `related`"


def brief_guides(project: Project, item: Item) -> str:
    """CH-206: the convention pages and patterns whose `applies_to` matches the slice's files, and
    those that name none — read before the step that touches those files, and no others."""
    paths, source = slice_files(project, item)
    rows = []
    for kind, path, fm, globs in guides_for(project, paths):
        title = str(fm.get("title") or os.path.basename(path)[:-3])
        ident = next((i for i, p in project.patterns.items() if p == path), None) if kind == "pattern" else None
        where = ", ".join(f"`{g}`" for g in globs) if globs else "no `applies_to` — read for every change"
        extra = f" · exemplar `{str(fm.get('exemplar')).strip('`')}`" if ident and fm.get("exemplar") and "<" not in str(fm.get("exemplar")) else ""
        rows.append(f"- {ident + ' ' if ident else ''}{title} — `{project.rel(path)}` · {where}{extra}")
    shown = ", ".join(f"`{p}`" for p in paths[:6]) + (f" and {len(paths) - 6} more" if len(paths) > 6 else "")
    head = (f"Matched against the files {source} name: {shown}." if paths else
            "No files named yet, so only the pages with no `applies_to`.")
    return ("## Conventions and patterns for these files\n\n" + head + " Read each before the step that touches "
            "its files; cite a pattern a step follows by its ID.\n\n" + ("\n".join(rows) or "- none") + "\n")


def brief_guides_cut(item: Item, guides: str) -> str | None:
    """The guides with their first row alone and the command that lists the rest; None with one or none."""
    rows = re.findall(r"^- .*\n", guides, flags=re.M)
    if len(rows) < 2:
        return None
    first = guides.index(rows[0]) + len(rows[0])
    return (guides[:first] + f"- {len(rows) - 1} more, left out here and read as the first is: "
            f"`spry.py slice brief {item.id} --guides`\n")


RED_RULE_GATES, RED_RULE_RUNS, RED_RULE_ROWS = 400, 3, 6


def brief_red_rules(project: Project) -> str:
    """The rules that turned this project's checks red most often, from the newest gates in the step
    log — shown before any code is written, so the step's checks pass the first time. Empty until a
    rule has failed `RED_RULE_RUNS` gates: one failure teaches nothing."""
    try:
        lines = read(os.path.join(pace_home(project), "steps.jsonl")).split("\n")
    except OSError:
        return ""
    gates = []
    for line in reversed(lines):
        if '"gate"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("command") == "gate":
            gates.append(row)
            if len(gates) == RED_RULE_GATES:
                break
    runs: dict = {}
    for row in gates:
        for check, rules in (row.get("red") or {}).items():
            for rule in rules if isinstance(rules, dict) else {}:
                runs[(check, rule)] = runs.get((check, rule), 0) + 1
    top = sorted(((n, check, rule) for (check, rule), n in runs.items() if n >= RED_RULE_RUNS), reverse=True)[:RED_RULE_ROWS]
    if not top:
        return ""
    rows = [f"- {check} `{rule}` — {n} red gates" for n, check, rule in top]
    return (f"## Rules that failed the checks most\n\nIn this project's last {len(gates)} gates. Write to them, so the "
            "checks pass the first time:\n\n" + "\n".join(rows) + "\n")


def brief_close(project: Project, base: str) -> str:
    """The first facts of a close, so step 1 costs no call of its own: whether the tree is committed,
    and how far the main branch has moved since the branch left it (after a fetch; quiet offline)."""
    main = base.split("/", 1)[1]
    git(project.root, "fetch", "-q", REMOTE, main)
    dirty, left = tree_changes(project), left_out(project)
    behind = git(project.root, "rev-list", "--count", f"HEAD..{base}").stdout.strip()
    rows = [f"- working tree: {len(dirty)} uncommitted file{'s' if len(dirty) != 1 else ''} — commit first" if dirty
            else "- working tree: committed" + (f" ({len(left)} left out, here before the slice)" if left else ""),
            f"- `{base}` has {behind} commit{'s' if behind != '1' else ''} this branch lacks — `git rebase {base}`"
            if behind.isdigit() and int(behind) else f"- `{base}` has not moved: no rebase"]
    return "## Before the close\n\n" + "\n".join(rows) + "\n"


# ---------------------------------------------------------------- commands

def args_status(p):
    p.add_argument("id", nargs="?", help="only this item's branch")
    p.add_argument("--level", help="stop at this level, e.g. feature")
    p.add_argument("--all", action="store_true", help="every level, however long")
    p.add_argument("--daily", action="store_true", help="since your last list: what merged, asked or not, every choice "
                   "taken alone, any `!` after an unasked merge, and the PRs waiting for a yes")
    p.add_argument("--seen", action="store_true", help="with --daily: mark the list read, on the person's word — "
                   "the next starts from now, and unasked merges may go on")


def cmd_status(project, args) -> int:
    tell_hooks_silent(project)
    if args.daily:
        print(daily_list(project, args.seen), end="")
        return 0
    if not args.id:
        print(upkeep_line(project) + "\n")
        patched = patch_status(project)
        if patched:
            print(patched + "\n")
    print(status(project, args.level, args.id, args.all))
    return 0


command("status", "done vs total at every level", args_status, cmd_status)


def args_work(p):
    p.add_argument("owner", help="a slice owner: a team.members name or GitHub login")
    p.add_argument("--since", required=True, help="first day, YYYY-MM-DD")
    p.add_argument("--until", help="last day, YYYY-MM-DD (default: today)")
    p.add_argument("--json", action="store_true", help="for /spry:status work: with each file's path")


def cmd_work(project, args) -> int:
    report = work(project, args.owner, args.since, args.until or date.today().isoformat())
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else work_text(report))
    return 0


command("work", "what one person built in a date range: their closed slices under each story, task or bug",
        args_work, cmd_work)


def args_related(p):
    p.add_argument("file")


def cmd_related(project, args) -> int:
    print(related(project, args.file), end="")
    return 0


command("related", "conflict-check candidates for a document", args_related, cmd_related)


def args_link(p):
    p.add_argument("slice", metavar="item")
    p.add_argument("--branch")
    p.add_argument("--pr")
    p.add_argument("--issue", help="a plan item only: the GitHub issue it came from, added to `issues:`")
    p.add_argument("--owner", nargs="?", const="", help="who is building it: a team.members name or login; "
                                                        "bare, the person git says is at this clone")


def cmd_link(project, args) -> int:
    target = project.items.get(args.slice)
    if target is not None and target.type != "slice":
        if args.branch is not None or args.pr is not None or args.owner is not None or args.issue is None:
            print(f"{args.slice} is a {target.type}: only --issue N links one", file=sys.stderr)
            return 2
        print(project.rel(link_issue(project, args.slice, args.issue)))
        return 0
    fields = {k: getattr(args, k) for k in ("branch", "pr", "issue") if getattr(args, k) is not None}
    if args.branch and target is not None and branch_claims(project):
        # The same lock as `claim`: a slice held on its own branch is not linked to another one.
        own = slice_branch(target)
        tip = remote_branch(project, own) if own != args.branch else None
        if tip:
            print(f"{args.slice} is taken: {held_on_branch(project, args.slice, own, tip)}", file=sys.stderr)
            return 1
    if args.owner is not None:
        fields["owner"] = resolve_owner(project, args.owner)
    print(project.rel(link_slice(project, args.slice, fields)))
    return 0


command("link", "set a slice's branch, pr or owner, or add a GitHub issue to a plan item's `issues:`",
        args_link, cmd_link)


def args_claim(p):
    p.add_argument("slice", nargs="?")
    p.add_argument("--owner", help="who will build it, when known: a team.members name or login (the claim names you as its planner)")
    p.add_argument("--no-switch", action="store_true", help="make the branch without switching to it (for a worktree)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--take-stale", action="store_true",
                   help="take a slice whose branch has had no commit for claims.stale_after hours; the work on it stays")
    g.add_argument("--migrate", action="store_true",
                   help="give every slice claimed on the main branch its claim branch on the remote (mint: main)")


def cmd_claim(project, args) -> int:
    if args.migrate:
        if args.slice or args.owner:
            print("--migrate takes no slice and no --owner", file=sys.stderr)
            return 2
        rows = migrate_claims(project)
        for slice_id, branch, did in rows:
            print(f"{slice_id} `{branch}`: {did}")
        print(f"{len(rows)} claim{'s' if len(rows) != 1 else ''} on the main branch" + ("" if rows else " — nothing to move"))
        return 1 if any(did.startswith("refused") for _, _, did in rows) else 0
    if not args.slice:
        print("claim SL-n — or --migrate", file=sys.stderr)
        return 2
    if args.take_stale:
        branch, was = take_stale(project, args.slice, args.owner, switch=not args.no_switch)
        print(f"{args.slice} taken from {was}; branch `{branch}`" + ("" if args.no_switch else ", checked out")
              + " — the work on it stays; read its commits before going on")
        return 0
    # A branch claim names who plans (§27) — resolve_owner refuses, before anything is written, when no
    # one resolves — and the builder only when `--owner` names one.
    shared = branch_claims(project)
    planner = resolve_owner(project, "") if shared else None
    owner = resolve_owner(project, args.owner) if shared and args.owner else None
    branch = claim(project, args.slice, owner, switch=not args.no_switch, planner=planner)
    print(f"{args.slice} claimed" + (f" by {planner}" if planner else "") + (f" for {owner} to build" if owner else "")
          + (f" on {REMOTE}" if shared else "") + f"; branch `{branch}`" + ("" if args.no_switch else ", checked out"))
    return 0


command("claim", "take a slice before opening it: its branch, pushed to the remote with mint: main or claims.branch",
        args_claim, cmd_claim, needs="light")


def args_release(p):
    p.add_argument("slice")


def cmd_release(project, args) -> int:
    was = release(project, args.slice)
    print(f"{args.slice} released from `{was}` — planned again" + ("" if branch_claims(project) else "; commit it"))
    return 0


command("release", "give back a claimed slice nobody is building: its claim branch deleted, or branch: cleared",
        args_release, cmd_release, needs="light")


def qa_ids(project: Project, story: Item) -> list:
    """Give each scenario of a story's checks.md that has no ID the next one: `### AC-1 · name`
    becomes `### TS-<story>-<n> · name`, its criteria moved to a `**Covers**` line. Names stay, so
    the check log's rows still read. Returns a line per scenario changed."""
    path = os.path.join(story.folder, "checks.md")
    if not os.path.isfile(native(path)):
        raise SystemExit(f"{story.id} has no checks.md — python3 spry/tool/spry.py plan new checks --parent {story.id} --title x")
    text = read(path)
    lines, number, said, inserts = text.split("\n"), story.id.split("-", 1)[-1], [], []
    scenarios = checks_scenarios(text, story.id)
    n = max((int(sc["id"].split("-")[2]) for sc in scenarios if sc["id"].split("-")[1:2] == [number]), default=0)
    for sc in scenarios:
        if sc["id"]:
            continue
        n += 1
        ident, was = f"TS-{number}-{n}", lines[sc["start"]].strip()
        lines[sc["start"]] = f"{HEADING.match(was).group(1)} {ident}" + (f" · {sc['name']}" if sc["name"] else "")
        covers = "**Covers** " + ", ".join(f"{o}/{a}" if o else a for o, a in sc["covers"])
        if sc["covers_line"] is not None:   # the heading's criteria join its Covers line; the rest of it stays
            at = sc["covers_line"]
            listed = re.search(r"\*\*Covers\*\*\s*([^·]*)", lines[at]).group(1)
            missing = [a for o, a in sc["covers"] if not o and not re.search(r"(?<![/\w])" + a + r"\b", listed)]
            if missing:
                lines[at] = re.sub(r"\*\*Covers\*\*\s*", lambda _m: "**Covers** " + ", ".join(missing) + ", ", lines[at], count=1)
        elif sc["meta_line"] is not None:
            lines[sc["meta_line"]] = covers + " · " + lines[sc["meta_line"]]
        else:
            inserts.append((sc["start"], covers))
        said.append(f"{ident} · {sc['name'] or '(no name)'} — was `{was}`")
    for at, covers in reversed(inserts):
        lines[at + 1:at + 1] = ["", covers]
    if said:
        write(path, "\n".join(lines))
    return said


def args_qa_id(p):
    p.add_argument("story", help="the story whose checks.md gets scenario IDs, e.g. S-12")


def cmd_qa_id(project, args) -> int:
    story = project.items.get(args.story)
    if story is None or story.type != "story":
        raise SystemExit(f"{args.story} is not a story")
    said = qa_ids(project, story)
    for line in said:
        print(line)
    print(f"{len(said)} scenario{'s' if len(said) != 1 else ''} given an ID" if said else "every scenario has an ID")
    return 0


command("qa-id", "give each scenario of a story's checks.md that has none its TS-<story>-<n> ID", args_qa_id, cmd_qa_id)


def args_new(p):
    p.add_argument("type", nargs="?")
    p.add_argument("--parent")
    p.add_argument("--title", action="append", help="repeat for several items of one type under one parent")
    p.add_argument("--batch", metavar="FILE", help="a JSON list of {type, title, parent, owner, key}, or - for stdin; "
                                                   "a parent may be the key of an earlier entry")
    p.add_argument("--owner")
    p.add_argument("--dependency", help="external: the service the behaviour belongs to")
    # `new pattern --title …` takes the next P-n (CH-204); `new test-map --title <package folder>` (CH-205)


def cmd_new(project, args) -> int:
    if args.batch:
        if args.type or args.title or args.parent or args.owner:
            print("--batch carries the type, title, parent and owner of each item — give nothing else", file=sys.stderr)
            return 2
        try:
            raw = json.loads(sys.stdin.read() if args.batch == "-" else read(args.batch))
        except (OSError, ValueError) as e:
            print(f"cannot read {args.batch}: {e}", file=sys.stderr)
            return 2
        paths = mint_batch(project, batch_entries(raw))
    elif not args.type or not args.title:
        print("new needs a type and --title, or --batch", file=sys.stderr)
        return 2
    elif args.type in DOCUMENT_KINDS:
        if len(args.title) > 1:
            print(f"a {args.type} is made one at a time — one --title", file=sys.stderr)
            return 2
        paths = [mint(project, args.type, args.parent, args.title[0], args.owner, dependency=args.dependency)]
    else:
        paths = mint_batch(project, [{"type": args.type, "title": t, "parent": args.parent, "owner": args.owner,
                                      "key": None} for t in args.title])
    if any(f"/knowledge/{FILED_IDS['pattern']}/" in p.replace(os.sep, "/") for p in paths):
        ensure_index(project, os.path.join(project.spry, "knowledge", FILED_IDS["pattern"]), "Patterns")
    print("\n".join(project.rel(p) for p in paths))
    return 0


command("new", "create items from their templates, with the next IDs, in the right folders",
        args_new, cmd_new, needs=lambda args: "plan" if args.type in DOCUMENT_KINDS else "light")


def args_brief(p):
    p.add_argument("slice", help="a slice; or the story, task or bug /spry:slice is splitting — its caps and how far "
                                 "estimates here usually miss")
    p.add_argument("--diff", action="store_true", help="for a reviewer: add the branch's whole diff and its part of reviewing.md, and leave out the context check (a reviewer is a fresh agent)")
    p.add_argument("--break", dest="break_it", action="store_true", help="for the reviewer who only tries to break it "
                   "(slices.break_review): what was asked, the diff and that check — never the work order")
    p.add_argument("--as", dest="skill", choices=BRIEF_SKILLS, help="the skill this session runs: the context check names it, and the brief ends with what it reads "
                   "before it starts — its procedure, and for a plan the parent, the feature and `related`; default: by the slice's state, and no procedure")
    p.add_argument("--guides", action="store_true", help="only the convention pages and patterns for the slice's files — "
                   "again once its steps name them")


def cmd_brief(project, args) -> int:
    if args.guides:
        item = project.items.get(args.slice)
        if item is None or item.type != "slice":
            raise SystemExit(f"no slice {args.slice}")
        print(brief_guides(project, item), end="")
        return 0
    if args.break_it and (args.diff or args.skill):
        raise SystemExit("--break is a brief of its own: leave out --diff and --as")
    print(brief_break(project, args.slice) if args.break_it else brief(project, args.slice, args.diff, args.skill), end="")
    return 0


command("brief", "a slice in one call: work order, criteria in words, files changed — and the diff, for a reviewer; "
                 "a story, task or bug: the caps and how far estimates here miss",
        args_brief, cmd_brief)


def args_pr_body(p):
    p.add_argument("slice")
    p.add_argument("--base", help="git ref the PR merges into, to show criteria the branch changed")


def cmd_pr_body(project, args) -> int:
    print(pr_body(project, args.slice, args.base), end="")
    return 0


command("pr-body", "a slice's work order and close summary, for its pull request", args_pr_body, cmd_pr_body)
