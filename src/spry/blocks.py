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
                                    f"branch; `spry index --restore {base}` puts it back, "
                                    f"`spry view` shows a fresh copy")


def ids_at(project: Project, ref: str) -> dict:
    """{"T-5": "spry/plan/…/T-5-x/README.md"} — every plan item and decision as committed at `ref`."""
    plan, decisions = project.rel(project.plan_dir), project.rel(os.path.join(project.spry, "knowledge", "decisions"))
    done = git(project.root, "ls-tree", "-r", "--name-only", ref, "--", plan, decisions)
    out = {}
    for path in done.stdout.splitlines() if done.returncode == 0 else []:
        name, folder = os.path.basename(path), os.path.basename(os.path.dirname(path))
        if path.startswith(decisions + "/"):
            m = re.match(r"^(" + re.escape(project.ids["decision"]) + r"-\d+)\b.*\.md$", name)
            ident = m.group(1) if m else None
        elif name == "README.md" and (m := project.item_dir.match(folder)) \
                and project.type_of_prefix.get(m.group(1)) not in (None, "slice", "decision"):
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
    here = {i.id: i.doc for i in project.items.values()} | dict(project.decisions)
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


