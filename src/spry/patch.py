# ---------------------------------------------------------------- patch

# A project's own changes to its copy of the tool, kept across updates (v2 release 3b): each is a diff in
# `spry/tool/patches/<n>-<name>.patch`, against the release with the patches before it. Two hashes in
# config say what is true — `tool.stock`, the release as shipped, and `tool.patched`, the tool with every
# patch applied — so no second copy of the tool is kept and nothing is read from git history. The tool's
# `PATCHES = <n>` line counts them; it is the one line a patch never carries.

PATCH_COUNT = re.compile(r"^PATCHES = \d+", re.M)
PATCH_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
PATCH_FILE = re.compile(r"^(\d+)-([a-z0-9][a-z0-9-]*)\.patch$")
PATCH_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
PATCH_MODULE = re.compile(r"^# module: (\S+\.py)$")
PATCH_KEYS = ("Why", "Upstream", "Modules")
# A patch with a hunk in one of these changes what a check proves: `status` and the update's ask name it.
# Every stack module (`stacks/<name>/stack.py`) counts too: its rows decide `caught`, failed files, skips.
CHECK_MODULES = ("check.py", "merge.py", "gate.py", "falsify.py", "joined.py")
PATCH_STATE = "patch-apply"   # under .spry/: an update stopped on a patch, until --continue, --drop or --abort


@dataclass
class ToolPatch:
    number: int
    name: str
    path: str
    header: dict
    body: list   # the diff's lines, from its `--- a/` line on


def tool_path(project) -> str:
    return os.path.join(project.spry, "tool", "spry.py")


def patches_dir(project) -> str:
    return os.path.join(project.spry, "tool", "patches")


def tool_text(path: str) -> str:
    """The tool as text, LF line ends: a CRLF checkout is the same tool."""
    with open(native(path), encoding="utf-8", newline="") as handle:
        return handle.read().replace("\r\n", "\n")


def tool_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def without_count(text: str) -> str:
    return PATCH_COUNT.sub("PATCHES = 0", text, count=1)


def with_count(text: str, n: int) -> str:
    return PATCH_COUNT.sub(f"PATCHES = {n}", text, count=1)


def tool_line(text: str, name: str) -> str:
    """`VERSION` or `PATCHES` of a copy of the tool, from its text — empty when it has none."""
    m = re.search(rf'^{name} = "?([^"\s]+)"?', text[:32768], re.M)
    return m.group(1) if m else ""


def patches_said(n: int) -> str:
    return f"+{n} local patch{'es' if n != 1 else ''}" if n else ""


def version_said(version: str = VERSION, n: int = PATCHES) -> str:
    """`0.120.0`, or `0.120.0 +2 local patches`: a report against a patched tool is never read as one against spry."""
    return f"{version} {patches_said(n)}".strip()


def patch_diff(old: str, new: str) -> list:
    """The unified diff from `old` to `new`, three lines of context, as lines without their ends."""
    return list(difflib.unified_diff(old.split("\n"), new.split("\n"), "a/spry/tool/spry.py", "b/spry/tool/spry.py",
                                     n=3, lineterm=""))


def patch_hunks(body: list) -> list:
    """[(old start, [old lines], [new lines], new start)] of a diff's hunks, each as long as its `@@` line says; an
    empty line in a hunk is an empty context line, which an editor that strips trailing spaces leaves."""
    hunks, i = [], 0
    while i < len(body):
        m = PATCH_HUNK.match(body[i])
        i += 1
        if not m:
            continue
        old_left = 1 if m.group(2) is None else int(m.group(2))
        new_left = 1 if m.group(4) is None else int(m.group(4))
        start = int(m.group(1)) - (0 if old_left == 0 else 1)
        new_start = int(m.group(3)) - (0 if new_left == 0 else 1)
        old, new = [], []
        while i < len(body) and (old_left > 0 or new_left > 0):
            line = body[i]
            i += 1
            if line.startswith("\\"):
                continue
            kind, text = (line[:1], line[1:]) if line else (" ", "")
            if kind == "-":
                old.append(text)
                old_left -= 1
            elif kind == "+":
                new.append(text)
                new_left -= 1
            else:
                old.append(text)
                new.append(text)
                old_left -= 1
                new_left -= 1
        hunks.append((start, old, new, new_start))
    return hunks


def patch_changes(body: list) -> list:
    """What a diff changes, without its places or context: sorted `-line` and `+line`."""
    return sorted(line for line in body if line[:1] in ("-", "+") and not line.startswith(("--- ", "+++ ")))


def apply_hunks(text: str, body: list, reverse: bool = False) -> str | None:
    """`text` with the diff applied — or taken back, with `reverse` — each hunk where its lines stand,
    nearest the place the diff names; None when one is nowhere."""
    lines, out, at, shift = text.split("\n"), [], 0, 0
    for start, old, new, new_start in patch_hunks(body):
        if reverse:
            old, new, start = new, old, new_start
        want = max(at, start + shift)
        found = None
        for distance in range(len(lines) + 1):
            for place in ((want - distance, want + distance) if distance else (want,)):
                if at <= place <= len(lines) - len(old) and lines[place:place + len(old)] == old:
                    found = place
                    break
            if found is not None:
                break
        if found is None:
            return None
        out += lines[at:found] + new
        at = found + len(old)
        shift = found - start
    return "\n".join(out + lines[at:])


def changed_places(body: list) -> list:
    """Where in the old file a diff changes something: each removed line, and where each insertion goes."""
    places = []
    for start, old, new, _new_start in patch_hunks(body):
        matcher = difflib.SequenceMatcher(None, old, new, autojunk=False)
        for tag, i1, i2, _j1, _j2 in matcher.get_opcodes():
            if tag != "equal":
                places += list(range(start + i1, start + max(i2, i1 + 1)))
    return places


def hunk_modules(base: str, body: list) -> list:
    """The source modules a diff changes, from the `# module:` lines of the tool it is against."""
    marks = [(i, m.group(1)) for i, line in enumerate(base.split("\n")) if (m := PATCH_MODULE.match(line))]
    found = set()
    for place in changed_places(body):
        before = [name for i, name in marks if i < place]
        found.add(before[-1] if before else "head.py")
    return sorted(found)


def read_patches(project) -> list:
    folder = patches_dir(project)
    out = []
    if not os.path.isdir(native(folder)):
        return out
    for name in os.listdir(native(folder)):
        m = PATCH_FILE.match(name)
        if not m:
            continue
        lines = tool_text(os.path.join(folder, name)).split("\n")
        start = next((i for i, line in enumerate(lines) if line.startswith("--- ")), len(lines))
        header = {}
        for line in lines[:start]:
            key, sep, value = line.partition(":")
            if sep and key.strip() in PATCH_KEYS:
                header[key.strip()] = value.strip()
        out.append(ToolPatch(int(m.group(1)), m.group(2), os.path.join(folder, name), header, lines[start:]))
    return sorted(out, key=lambda p: (p.number, p.name))


def patch_file_text(patch: ToolPatch) -> str:
    head = [f"{key}: {patch.header[key]}" for key in PATCH_KEYS if patch.header.get(key)]
    body = list(patch.body)
    while body and body[-1] == "":
        body.pop()
    return "\n".join(head + [""] + body) + "\n"


def upstream_open(patch: ToolPatch) -> bool:
    """Neither contributed, declined nor kept for this project only: `status` lists it, so patches lead upstream."""
    said = patch.header.get("Upstream", "").lower()
    return not said.startswith(("contributed", "declined", "this project only"))


def changes_a_check(patch: ToolPatch) -> bool:
    return any(m.strip() in CHECK_MODULES or re.fullmatch(r"stacks/[^/]+/stack\.py", m.strip())
               for m in patch.header.get("Modules", "").split(","))


def tool_record(project) -> dict:
    record = project.config.get("tool")
    return record if isinstance(record, dict) else {}


def apply_all(stock: str, patches: list) -> str:
    text = stock
    for p in patches:
        applied = apply_hunks(text, p.body)
        if applied is None:
            raise SystemExit(f"{project_rel(p.path)} no longer applies to the tool it was saved against")
        text = applied
    return text


def project_rel(path: str) -> str:
    parts = path.replace(os.sep, "/").split("/")
    return "/".join(parts[parts.index("spry"):]) if "spry" in parts else path


def stock_candidates(project, current: str, patches: list):
    """(how, text) of copies that may be the release this tool came from, each checked by its hash before
    use: the plugin running, the installed plugin's copy of the same version, and the tool with its
    patches taken back — as it stands, and as last committed (a blob, so a shallow clone has it too)."""
    here = os.path.abspath(__file__)
    own = os.path.realpath(tool_path(project))
    version = tool_line(current, "VERSION")
    plugins = [here] if os.path.realpath(here) != own else []
    if version:
        plugins.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(here))), version, "tool", "spry.py"))
        plugins += sorted(glob.glob(os.path.join(os.path.expanduser("~"), ".claude", "plugins", "cache", "*", "spry",
                                                 version, "tool", "spry.py")))
    seen = set()
    for path in plugins:
        real = os.path.realpath(path)
        if real != own and real not in seen and os.path.isfile(native(path)):
            seen.add(real)
            yield "plugin", tool_text(path)
    copies = [current]
    committed = committed_tool(project)
    if committed and committed != current:
        copies.append(committed)
    for text in copies:
        text = without_count(text)
        for p in reversed(patches):
            text = apply_hunks(text, p.body, reverse=True)
            if text is None:
                break
        if text is not None:
            yield "reversed", text


def committed_tool(project) -> str:
    """The project's tool as last committed — a blob, which a shallow clone has too — or empty."""
    done = git(project.root, "show", "HEAD:" + project.rel(tool_path(project)))
    return done.stdout.replace("\r\n", "\n") if done.returncode == 0 else ""


def stock_of(project, current: str, patches: list) -> str:
    """The release the project's tool came from, checked against `tool.stock`. With none recorded yet and
    no patches, a plugin's copy of the same version stands in."""
    recorded = tool_record(project).get("stock")
    version = tool_line(current, "VERSION")
    for how, text in stock_candidates(project, current, patches):
        text = without_count(text)
        if recorded and tool_hash(text) == recorded:
            return text
        if not recorded and not patches and how == "plugin" and tool_line(text, "VERSION") == version:
            return text
    if recorded:
        raise SystemExit(f"cannot rebuild spry {version} as shipped: its patches do not come off cleanly — run "
                         f"this with the plugin's spry.py at {version}")
    raise SystemExit(f"no copy of spry {version} as shipped to compare with — run this with the plugin's spry.py "
                     f"at {version}")


def set_tool_record(project, stock: str, patched: str) -> None:
    """`tool.stock` and `tool.patched` in config, the rest of the file as it was written."""
    path = os.path.join(project.spry, "spry.config.json")
    text = read(path)
    value = {"stock": tool_hash(stock), "patched": tool_hash(patched)}
    block = '"tool": ' + json.dumps(value, indent=2).replace("\n", "\n  ")
    m = re.search(r'"tool"\s*:\s*\{[^{}]*\}', text)
    if m:
        text = text[:m.start()] + block + text[m.end():]
    else:
        end = text.rstrip().rfind("}")
        head = text[:end].rstrip()
        text = head + ("," if not head.endswith("{") else "") + "\n  " + block + "\n" + text[end:]
    if json.loads(text).get("tool") != value:
        raise SystemExit("spry.config.json: could not write `tool`")
    write(path, text)
    project.config["tool"] = value


def write_tool(project, text: str) -> None:
    """Whole or not at all: an interrupted write never leaves half a tool."""
    path = tool_path(project)
    write(path + ".new", text)
    os.replace(native(path + ".new"), native(path))


def compiles(text: str) -> str:
    """Empty when the tool compiles, else where it does not."""
    try:
        compile(text, "spry.py", "exec")
    except SyntaxError as e:
        return f"line {e.lineno}: {e.msg}"
    return ""


COPIED_OVER = ("a release was copied over the patched tool, its patches out of it — "
               "`python3 <plugin>/tool/spry.py kit patch apply` merges them back")


def unsaved_edit(project) -> str:
    """Why `check` fails on the project's tool — an edit not saved as a patch, a patch file without its
    change, or an update stopped on a patch — or empty."""
    if os.path.isfile(native(os.path.join(project.root, ".spry", PATCH_STATE, "state.json"))):
        return ("`patch apply` stopped on a patch and is unfinished — `patch apply --continue`, `--drop` or "
                "`--abort`")
    record, path = tool_record(project), tool_path(project)
    if not record.get("patched") or not os.path.isfile(native(path)):
        return ""
    text = tool_text(path)
    carried, files = int(tool_line(text, "PATCHES") or 0), len(read_patches(project))
    if tool_hash(text) != record["patched"]:
        if carried != files:
            return COPIED_OVER
        return ("edited and not saved as a patch: an update would overwrite it — `spry.py kit patch save <name> "
                "--why \"…\"`, or put it back")
    if carried != files:
        return (f"carries {carried} local patch{'es' if carried != 1 else ''} but spry/tool/patches/ holds {files} — "
                "put the missing file back, or take its change out and `patch save` again")
    return ""


def patch_status(project) -> str:
    """`Tool: 0.120.0 +2 local patches — …` for `status`, or empty for a tool as shipped."""
    patches = read_patches(project)
    if not patches:
        return ""
    path = tool_path(project)
    version = tool_line(tool_text(path), "VERSION") if os.path.isfile(native(path)) else "?"
    parts = []
    checks = [p.name for p in patches if changes_a_check(p)]
    if checks:
        parts.append(f"changes a check: {', '.join(checks)}")
    unoffered = [p.name for p in patches if upstream_open(p)]
    if unoffered:
        parts.append(f"not contributed yet: {', '.join(unoffered)} (/spry:contribute)")
    return f"Tool: {version_said(version, len(patches))}" + (" — " + "; ".join(parts) if parts else "")


# ---------------------------------------------------------------- patch save

def patch_save(project, name: str, why: str = "", upstream: str = "") -> list:
    """Save the edit to the project's tool as a patch: a new one, or the last one again under its name."""
    if not PATCH_NAME.match(name):
        raise SystemExit(f"`{name}`: a patch's name is lowercase letters, digits and hyphens")
    if os.path.isfile(native(os.path.join(project.root, ".spry", PATCH_STATE, "state.json"))):
        raise SystemExit("`patch apply` is unfinished — `patch apply --continue`, `--drop` or `--abort` first")
    path = tool_path(project)
    if not os.path.isfile(native(path)):
        raise SystemExit("no spry/tool/spry.py in this project")
    current = tool_text(path)
    problem = compiles(current)
    if problem:
        raise SystemExit(f"spry/tool/spry.py does not compile ({problem}) — fix it before saving")
    patches = read_patches(project)
    if int(tool_line(current, "PATCHES") or 0) != len(patches):
        raise SystemExit(COPIED_OVER if patches else unsaved_edit(project) or "the tool's PATCHES line is wrong")
    stock = stock_of(project, current, patches)
    if tool_line(stock, "VERSION") != tool_line(current, "VERSION"):
        raise SystemExit(f"the tool says {tool_line(current, 'VERSION')} but came from spry "
                         f"{tool_line(stock, 'VERSION')}: a release was copied over it — `python3 <plugin>/tool/spry.py "
                         "kit patch apply`")
    same = [p for p in patches if p.name == name]
    if same and same[0] is not patches[-1]:
        raise SystemExit(f"`{name}` is not the last patch: save this change under a new name")
    kept = patches[:-1] if same else patches
    base = apply_all(stock, kept)
    body = patch_diff(base, without_count(current))
    if not body:
        raise SystemExit("the tool has no change to save since its last patch")
    if not same and not why:
        raise SystemExit("say why the project needs it: --why \"…\"")
    header = dict(same[0].header) if same else {}
    header.update({k: " ".join(v.split()) for k, v in (("Why", why), ("Upstream", upstream)) if v})
    header.setdefault("Upstream", "not yet")
    header["Modules"] = ", ".join(hunk_modules(base, body))
    number = same[0].number if same else (patches[-1].number + 1 if patches else 1)
    patch = ToolPatch(number, name, os.path.join(patches_dir(project), f"{number:02d}-{name}.patch"), header, body)
    os.makedirs(native(patches_dir(project)), exist_ok=True)
    write(patch.path, patch_file_text(patch))
    final = with_count(without_count(current), len(kept) + 1)
    write_tool(project, final)
    set_tool_record(project, stock, final)
    out = [f"saved: {project_rel(patch.path)} ({header['Modules']})",
           f"tool: {version_said(tool_line(final, 'VERSION'), len(kept) + 1)}"]
    if changes_a_check(patch):
        out.append("it changes a check: a reviewer reads it as a lowered floor")
    if upstream_open(patch):
        out.append("offer it to spry when other projects would want it: /spry:contribute")
    return out


# ---------------------------------------------------------------- patch apply

def merge_texts(current: str, base: str, other: str, labels: tuple) -> tuple:
    """(merged text, conflicts): `other`'s change from `base` merged into `current` by `git merge-file`,
    which needs no repository and no history."""
    folder = tempfile.mkdtemp(prefix="spry-patch-")
    try:
        paths = []
        for name, text in (("current", current), ("base", base), ("other", other)):
            paths.append(os.path.join(folder, name))
            with open(paths[-1], "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
        done = subprocess.run(["git", "-c", "merge.conflictStyle=merge", "merge-file", "-p", "-L", labels[0], "-L", labels[1], "-L", labels[2], *paths],
                              capture_output=True)
    except FileNotFoundError:
        raise SystemExit("`patch apply` needs git on the PATH (`git merge-file`)")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    if done.returncode < 0 or done.returncode > 127:
        raise SystemExit("git merge-file failed: " + done.stderr.decode("utf-8", "replace").strip())
    return done.stdout.decode("utf-8", "replace"), done.returncode


def changelog_mentions(plugin_tool: str, issue: str, after: str) -> bool:
    """True when the plugin's changelog names issue `#n` in a release after version `after`."""
    path = os.path.join(os.path.dirname(os.path.dirname(plugin_tool)), "CHANGELOG.md")
    if not os.path.isfile(native(path)) or not issue:
        return False
    newer, older = False, version_tuple(after) if after else None
    for line in read(path).split("\n"):
        m = re.match(r"^## (\d+\.\d+\.\d+)", line)
        if m:
            newer = older is None or version_tuple(m.group(1)) > older
        elif newer and re.search(rf"#{issue}\b", line):
            return True
    return False


def patch_verdict(patch: ToolPatch, body: list, plugin_tool: str, old_version: str) -> str:
    old, new = patch_changes(patch.body), patch_changes(body)
    if not new:
        return "upstream has it: dropped"
    if new == old:
        issue = re.match(r"contributed:?\s*#?(\d+)", patch.header.get("Upstream", ""), re.I)
        if issue and changelog_mentions(plugin_tool, issue.group(1), old_version):
            return f"kept, but #{issue.group(1)} shipped: upstream did it differently — review"
        return "kept"
    left = list(old)
    for line in new:
        if line not in left:
            return "kept, changed by the merge — review it"
        left.remove(line)
    return "partly upstream: what is left is kept — review it"


def state_dir(project) -> str:
    return os.path.join(project.root, ".spry", PATCH_STATE)


def state_save(project, state: dict, texts: dict) -> None:
    folder = state_dir(project)
    os.makedirs(native(folder), exist_ok=True)
    for name, text in texts.items():
        write(os.path.join(folder, name), text)
    write(os.path.join(folder, "state.json"), json.dumps(state, indent=1, ensure_ascii=False) + "\n")


def state_text(project, name: str) -> str:
    return tool_text(os.path.join(state_dir(project), name))


def patch_abort(project) -> list:
    """Everything `patch apply` touched, as it was before: the tool, its patch files and the config."""
    folder = state_dir(project)
    state = json.loads(read(os.path.join(folder, "state.json")))
    keep = set()
    os.makedirs(native(patches_dir(project)), exist_ok=True)
    for p in state["patches"]:
        patch = ToolPatch(p["number"], p["name"], os.path.join(patches_dir(project), os.path.basename(p["path"])),
                          p["header"], p["body"])
        write(patch.path, patch_file_text(patch))
        keep.add(os.path.basename(patch.path))
    for name in os.listdir(native(patches_dir(project))):
        if PATCH_FILE.match(name) and name not in keep:
            os.remove(native(os.path.join(patches_dir(project), name)))
    write(os.path.join(project.spry, "spry.config.json"), state_text(project, "config.json"))
    write_tool(project, state_text(project, "before.py"))
    shutil.rmtree(folder)
    return ["put the tool, its patches and the config back as they were before `patch apply`"]


def no_record_check(project, current: str, here: str) -> str:
    """With no record of the tool as shipped and no patches, an edit is found against a plugin's copy of
    the tool's own version: refused, never overwritten. Empty when there is none to lose, else a note."""
    version = tool_line(current, "VERSION")
    for how, text in stock_candidates(project, current, []):
        if how == "plugin" and tool_line(text, "VERSION") == version:
            if without_count(text) != without_count(current):
                raise SystemExit(f"spry/tool/spry.py differs from spry {version} as shipped — save the edit first "
                                 "(`spry.py kit patch save <name> --why \"…\"`), or put it back")
            return ""
    return f" (no copy of {version} to compare with: the old tool was replaced whole)"


def patch_apply(project, how: str = "") -> tuple:
    """(exit code, lines) — put the running plugin's tool in place with the project's patches merged
    back, each given a verdict; a patch that conflicts stops it, for `--continue`, `--drop` or `--abort`."""
    here = os.path.abspath(__file__)
    if os.path.realpath(here) == os.path.realpath(tool_path(project)):
        raise SystemExit("run `patch apply` with the plugin's spry.py, not the project's copy")
    folder = state_dir(project)
    stopped = os.path.isfile(native(os.path.join(folder, "state.json")))
    if how and not stopped:
        raise SystemExit("no `patch apply` stopped on a patch")
    if how == "abort":
        return 0, patch_abort(project)
    new_stock = without_count(tool_text(here))
    new_version = tool_line(new_stock, "VERSION")
    if stopped and not how:
        raise SystemExit("`patch apply` stopped on a patch — `--continue` once it is redone, `--drop` it, or `--abort`")
    if stopped:
        state = json.loads(read(os.path.join(folder, "state.json")))
        if not state.get("stopped"):
            raise SystemExit("`patch apply` was cut off before it stopped on a patch — `patch apply --abort`, then "
                             "run it again")
        if state["to"] != tool_hash(new_stock):
            raise SystemExit(f"this `patch apply` was started with spry {state['to_version']}: finish it with that "
                             "plugin, or `--abort`")
        old_stock = state_text(project, "old-stock.py")
        theirs = state_text(project, "theirs.py")
        olds = [ToolPatch(p["number"], p["name"], p["path"], p["header"], p["body"]) for p in state["patches"]]
        k = state["next"]
        if how == "drop":
            state["results"].append([olds[k].name, "dropped on a yes", None])
        else:
            current = without_count(tool_text(tool_path(project)))
            if re.search(r"^(<<<<<<<|\|\|\|\|\|\|\||>>>>>>>)( |$)", current, re.M):
                raise SystemExit("spry/tool/spry.py still holds conflict markers")
            problem = compiles(current)
            if problem:
                raise SystemExit(f"spry/tool/spry.py does not compile ({problem})")
            body = patch_diff(theirs, current)
            state["results"].append([olds[k].name, "redone by hand" if body else "nothing left: dropped", body or None])
            theirs = current
        start = k + 1
    else:
        current = tool_text(tool_path(project))
        record = tool_record(project)
        olds = read_patches(project)
        if record.get("patched") and tool_hash(current) != record["patched"]:
            committed = committed_tool(project) if olds else ""
            if without_count(current) == new_stock and committed and tool_hash(committed) == record["patched"]:
                current = committed   # this release was copied over the patched tool: the patches come from the commit
            elif without_count(current) != new_stock or olds:
                raise SystemExit("spry/tool/spry.py was edited and not saved as a patch — `patch save <name>` "
                                 "first, or put it back")
        carried = int(tool_line(current, "PATCHES") or 0)
        if carried != len(olds) and not (without_count(current) == new_stock and not olds):
            raise SystemExit(f"spry/tool/spry.py carries {carried} local patch{'es' if carried != 1 else ''} but "
                             f"spry/tool/patches/ holds {len(olds)} — put the missing file back first")
        if not olds:
            note = "" if record.get("patched") else no_record_check(project, current, here)
            shutil.copyfile(here, tool_path(project) + ".new")
            os.replace(native(tool_path(project) + ".new"), native(tool_path(project)))
            set_tool_record(project, new_stock, new_stock)
            return 0, [f"tool: {new_version}, no local patches{note}"]
        old_stock = stock_of(project, current, olds)
        state = {"to": tool_hash(new_stock), "to_version": new_version, "stopped": False,
                 "from_version": tool_line(old_stock, "VERSION"), "next": 0, "results": [],
                 "patches": [{"number": p.number, "name": p.name, "path": p.path, "header": p.header, "body": p.body}
                             for p in olds]}
        state_save(project, state, {"old-stock.py": old_stock, "before.py": tool_text(tool_path(project)),
                                    "config.json": read(os.path.join(project.spry, "spry.config.json"))})
        theirs, start = new_stock, 0
    old_version = state["from_version"]
    for k in range(start, len(olds)):
        patch = olds[k]
        base = apply_all(old_stock, olds[:k])
        ours = apply_hunks(base, patch.body)
        if ours is None:
            raise SystemExit(f"{project_rel(patch.path)} no longer applies to spry {old_version}")
        merged, conflicts = merge_texts(theirs, base, ours,
                                        (f"spry {new_version}", f"spry {old_version}", f"patch {patch.name}"))
        problem = "" if conflicts else compiles(merged)
        if conflicts or problem:
            state.update(next=k, stopped=True)
            state_save(project, state, {"theirs.py": theirs})
            write_tool(project, merged)
            said = (f"{conflicts} conflict{'s' if conflicts != 1 else ''}, marked in spry/tool/spry.py" if conflicts
                    else f"merged, but the tool does not compile ({problem})")
            return 1, [f"stopped on {project_rel(patch.path)}: {said}.",
                       "Redo it with the person in spry/tool/spry.py, then `patch apply --continue`; or drop it on a "
                       "yes: `patch apply --drop`; or `patch apply --abort` to put everything back."]
        body = patch_diff(theirs, merged)
        state["results"].append([patch.name, patch_verdict(patch, body, here, old_version), body or None])
        theirs = merged
    return 0, patch_finish(project, state, olds, new_stock, theirs)


def patch_finish(project, state: dict, olds: list, new_stock: str, merged: str) -> list:
    """The patches saved again against the new release, then the tool and the record; the state goes
    last, so an interruption anywhere before leaves `--abort` all it needs."""
    by_name = {p.name: p for p in olds}
    out, written, base = [], [], new_stock
    os.makedirs(native(patches_dir(project)), exist_ok=True)
    for name, verdict, body in state["results"]:
        if not body:
            out.append(f"- {name}: {verdict}")
            continue
        number = len(written) + 1
        header = dict(by_name[name].header, Modules=", ".join(hunk_modules(base, body)))
        patch = ToolPatch(number, name, os.path.join(patches_dir(project), f"{number:02d}-{name}.patch"), header, body)
        write(patch.path, patch_file_text(patch))
        written.append(os.path.basename(patch.path))
        out.append(f"- {name}: {verdict}" + (" — changes a check" if changes_a_check(patch) else ""))
        if verdict.startswith(("partly", "kept, changed", "redone")):
            out += ["    " + line for line in body if line[:1] in ("-", "+") and not line.startswith(("--- ", "+++ "))]
        base = apply_hunks(base, body) or base
    for name in os.listdir(native(patches_dir(project))):
        if PATCH_FILE.match(name) and name not in written:
            os.remove(native(os.path.join(patches_dir(project), name)))
    final = with_count(merged, len(written))
    write_tool(project, final)
    set_tool_record(project, new_stock, final)
    if not os.listdir(native(patches_dir(project))):
        os.rmdir(native(patches_dir(project)))
    shutil.rmtree(state_dir(project))
    return [f"tool: {version_said(state['to_version'], len(written))} (from {state['from_version']})"] + out


# ---------------------------------------------------------------- patch list

def patch_list(project) -> list:
    patches = read_patches(project)
    if not patches:
        return ["no local patches: the tool is as spry shipped it"]
    out = []
    for p in patches:
        flags = [f for f, on in (("changes a check", changes_a_check(p)), ("not contributed yet", upstream_open(p))) if on]
        out.append(f"{project_rel(p.path)} — {p.header.get('Why', 'no reason given')}"
                   + (f" ({'; '.join(flags)})" if flags else ""))
        out.append(f"    upstream: {p.header.get('Upstream', 'not yet')} · modules: {p.header.get('Modules', '?')}")
    return out


# ---------------------------------------------------------------- commands

def args_patch(p):
    p.add_argument("action", choices=["list", "save", "apply"],
                   help="list the project's patches; save an edit to spry/tool/spry.py as one; apply them to the "
                        "plugin's tool (run the plugin's copy, as /spry:update does)")
    p.add_argument("name", nargs="?", help="save: the patch's name, e.g. utf8-gh; the last patch's name saves it again")
    p.add_argument("--why", default="", help="save: why the project needs it")
    p.add_argument("--upstream", default="",
                   help="save: `contributed #n`, `declined #n` or `this project only` (default: not yet)")
    how = p.add_mutually_exclusive_group()
    how.add_argument("--continue", dest="resume", action="store_true", help="apply: go on once the stopped patch is redone")
    how.add_argument("--drop", action="store_true", help="apply: drop the stopped patch (on the person's yes) and go on")
    how.add_argument("--abort", action="store_true", help="apply: put the tool back as it was before")


def cmd_patch(project, args) -> int:
    if args.action == "list":
        print("\n".join(patch_list(project)))
        return 0
    if args.action == "save":
        if not args.name:
            raise SystemExit("patch save <name>")
        print("\n".join(patch_save(project, args.name, args.why, args.upstream)))
        return 0
    how = "continue" if args.resume else "drop" if args.drop else "abort" if args.abort else ""
    code, lines = patch_apply(project, how)
    print("\n".join(lines))
    return code


command("patch", "the project's own patches to the tool, kept across updates", args_patch, cmd_patch, needs="light")
