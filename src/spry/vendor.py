# ---------------------------------------------------------------- vendor

def vendor(root: str, force: bool = False) -> list:
    """Copy this plugin's process/ and this file into <root>/spry/. Returns what was written."""
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(os.path.dirname(here), "process")
    target = os.path.join(os.path.abspath(root), "spry")
    if not os.path.isdir(native(source)) or os.path.abspath(os.path.dirname(here)) == target:
        raise SystemExit("run `vendor` with the plugin's spry.py, not a project's copy")
    process_target = os.path.join(target, "process")
    if os.path.exists(native(process_target)) and not force:
        raise SystemExit("spry/process/ already exists — it may hold local process changes; "
                         "use /spry:update to merge, or --force to overwrite")
    if os.path.exists(native(process_target)):
        shutil.rmtree(process_target)
    shutil.copytree(source, process_target, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    os.makedirs(native(os.path.join(target, "tool")), exist_ok=True)
    shutil.copy2(os.path.abspath(__file__), os.path.join(target, "tool", "spry.py"))
    return ["spry/process/", "spry/tool/spry.py"]


def vendor_diff(root: str) -> list:
    """['changed: process/chat.md', 'new in spry: …', 'only in project: …'] — plugin vs project."""
    here = os.path.dirname(os.path.abspath(__file__))
    plugin = os.path.dirname(here)
    target = os.path.join(os.path.abspath(root), "spry")
    if not os.path.isdir(native(os.path.join(plugin, "process"))) or os.path.abspath(plugin) == target:
        raise SystemExit("run `vendor --diff` with the plugin's spry.py, not a project's copy")

    def files(base):
        out = set()
        for dirpath, dirnames, filenames in walk_dir(os.path.join(base, "process")):
            dirnames[:] = [d for d in dirnames if d != "__pycache__" and not d.startswith(".")]
            out |= {os.path.relpath(os.path.join(dirpath, f), base).replace(os.sep, "/")
                    for f in filenames if not f.startswith(".")}
        if os.path.isfile(native(os.path.join(base, "tool", "spry.py"))):
            out.add("tool/spry.py")
        return out

    ours, theirs = files(plugin), files(target)
    lines = [f"changed: {f}" for f in sorted(ours & theirs)
             if not filecmp.cmp(os.path.join(plugin, f), os.path.join(target, f), shallow=False)]
    lines += [f"new in spry: {f}" for f in sorted(ours - theirs)]
    lines += [f"only in project: {f}" for f in sorted(theirs - ours)]
    return lines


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


