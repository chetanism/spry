# ---------------------------------------------------------------- rename

# Every command has one name in spry's text: the one `--help` lists, `spry.py <group> <name>`. The names from
# before the groups go on working, so nothing breaks where one is left; this moves a project's own text.

RENAME_TEXT = (".md", ".yml", ".yaml")
RENAME_CODE = (".json", ".toml", ".sh", ".ts", ".tsx", ".js", ".mjs", ".cjs", ".py", ".rb", ".go", ".rs")


def grouped_names() -> dict:
    """{old name: the name it is listed under}, for every name `--help` no longer lists by itself."""
    out = {key: f"{group} {name}" for group, (_text, names) in GROUPS.items() for name, key in names if key not in TOP}
    return {**out, **FOLDED}


def rename_pattern():
    """A command as text runs or quotes it: `spry.py <name>`, `spry.py --root <dir> <name>`, or `spry <name>` in
    code marks. A name that only starts the same (`steps`, `new-project`) is another word, and `spry release 1.2` is prose."""
    names = "|".join(sorted(map(re.escape, grouped_names()), key=len, reverse=True))
    gap = r"(?:[ \t]+|[ \t]*\r?\n[ \t]*)"
    return re.compile(r"(\bspry\.py[\"']?(?:[ \t]+--root[= \t]\S+)?" + gap + "|`spry" + gap + ")(" + names + r")(?![\w-]|[ \t]+v?\d+\.\d)")


def rename_text(text: str) -> tuple:
    """(text, how many) — each old command name in it as the grouped one. A command wrapped onto the next line is one
    only inside an open code mark: in a script, the next line is another command."""
    names, count = grouped_names(), 0

    def one(m):
        nonlocal count
        if "\n" in m.group(1):
            before = re.split(r"\n[ \t]*\r?\n", text[:m.start(2)])[-1]
            if "```" in before or "~~~" in before or before.count("`") % 2 == 0:
                return m.group(0)
        count += 1
        return m.group(1) + names[m.group(2)]
    return rename_pattern().sub(one, text), count


def rename_kept(rel: str) -> bool:
    """Files `kit rename` leaves: the plan and knowledge are history, spry writes the generated pages, the tool, the
    process files and their stock copies, and a patch must match the tool it was made against."""
    if rel.startswith("spry/process/local/"):
        return False
    return rel.startswith("spry/") or not rel.endswith(RENAME_TEXT + RENAME_CODE)


def rename_overlays(text: str) -> tuple:
    """A file of overlays: their bodies, never the line that names the section each is on."""
    count, out = 0, []
    for part in re.split(r"(?m)^(<!-- overlay: .*)$", text):
        new, n = (part, 0) if part.startswith("<!-- overlay: ") else rename_text(part)
        out.append(new)
        count += n
    return "".join(out), count


def rename_paths(project) -> list:
    """The files git tracks in the project, and its repository's workflows when the project is a folder of it."""
    done = git(project.root, "ls-files", "-z")
    if done.returncode != 0:
        raise SystemExit("kit rename reads the files git tracks: " + (done.stderr.strip() or "git ls-files failed"))
    paths = sorted(p for p in done.stdout.split("\0") if p)
    up = git(project.root, "rev-parse", "--show-cdup").stdout.strip()
    if up:
        above = git(os.path.join(project.root, up), "ls-files", "-z", "--", ".github")
        paths += [up + p for p in sorted(above.stdout.split("\0")) if p]
    return paths


def cmd_rename(project, args) -> int:
    prefix = "would change" if args.dry_run else "changed"
    total, overlays, code, unread = 0, False, [], []
    for rel in rename_paths(project):
        path = native(os.path.join(project.root, rel))
        if rename_kept(rel) or os.path.islink(path) or not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8", newline="") as handle:
                text = handle.read()
        except (OSError, UnicodeDecodeError):
            unread.append(rel)
            continue
        local = rel.startswith("spry/process/local/")
        new, n = rename_overlays(text) if local else rename_text(text)
        if not n:
            continue
        if rel.endswith(RENAME_CODE):   # code may build the command from parts no search finds, and a test expect it whole
            code.append(f"{rel} ({n})")
            continue
        total, overlays = total + n, overlays or local
        print(f"{prefix}: {rel} — {n}")
        for was, now in zip(text.splitlines(), new.splitlines()):
            if was != now:
                print(f"  {now.strip()[:150]}")
        if not args.dry_run:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(new)
    if overlays and not args.dry_run:
        print("\n".join(overlay_apply(project.root)))
    print(f"{total} old command name{'s' if total != 1 else ''} {prefix}" if total else
          "no old command name is left in the documents and workflows git tracks here")
    if code:
        print("left, since the old names work and code may say one in parts: " + ", ".join(code))
    if unread:
        print("not read, not UTF-8 text: " + ", ".join(unread))
    return 0


command("rename", "this project's documents and workflows moved to the command names --help lists; the old names go on working",
        lambda p: p.add_argument("--dry-run", action="store_true", help="say what would change, and change nothing"),
        cmd_rename, needs="light")
