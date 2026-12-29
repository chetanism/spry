# ---------------------------------------------------------------- overlay

# A project's own changes to spry's process files and templates, kept across updates. Each is an overlay
# on one section of the plugin's file, in `spry/process/local/<file>`: it replaces the section, or adds
# after it, and records a hash of the plugin's section as it was written against. The plugin's copy of
# each file with overlays is kept in `spry/process/stock/<file>`; `spry/process/<file>` is built from the
# two, so every reader — a skill, AGENTS.md, another tool — reads the project's process as it runs. An
# update replaces the stock copy and builds again: only a section the plugin changed under an overlay
# needs a person. `spry/process/.vendored.json` records each file as spry last wrote it, so an edit made
# to a file in place, and not in an overlay, is found and never overwritten.

OVERLAY_DIRECTIVE = re.compile(r"^<!-- overlay: (replace|after) (top|#{2,6} \S.*?) · base ([0-9a-f]{12}) -->\s*$")
OVERLAY_HEADING = re.compile(r"^(#{2,6})\s+(.*\S)\s*$")
OVERLAY_ITEM = re.compile(r"^(?:\d+[.)]|[-*+])\s+(.*\S)")
OVERLAY_STEP = 7   # a list item's level: under every heading
OVERLAY_LOCAL, OVERLAY_STOCK, OVERLAY_MANIFEST = "local", "stock", ".vendored.json"
OVERLAY_OWN = "own"   # in the manifest: a file with no sections the project keeps as its own (a CI template)
OVERLAY_MARK = "<!-- built by spry: the plugin's copy with this project's overlays in local/{rel} — change the overlay, then `spry.py kit overlay apply` -->"


def overlay_anchor(level: int, name: str) -> str:
    return "#" * level + " " + " ".join(name.split())


def overlay_norm(lines) -> str:
    """The words of some lines, spaces collapsed: a section rewrapped is the same section."""
    return " ".join(" ".join(lines).split())


def overlay_hash(lines: list) -> str:
    return hashlib.sha256("\n".join(line.rstrip() for line in lines).encode("utf-8")).hexdigest()[:12]


def overlay_text_hash(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()[:12]


@dataclass
class OverlayPart:
    anchor: str
    level: int
    start: int       # the heading's line (0 for `top`)
    end: int         # the next heading at its level or above, or the end of the file
    stop: int        # end, less the blank lines before it
    own_end: int     # its first subsection, or end
    children: list   # its top-level list items, then its subsections


def overlay_item_key(text: str) -> str:
    """How an item is named: its bold lead, else its first six words — never its number, which moves."""
    bold = re.match(r"\*\*(.+?)\*\*", text)
    return " ".join((bold.group(1) if bold else " ".join(text.split()[:6])).split())


def overlay_items(lines: list, parent, lo: int, hi: int) -> list:
    """The top-level list items between lines lo and hi: each runs to the next one, a heading, or a
    paragraph after a blank line; its indented lines and the lines wrapped into it are its own."""
    starts, fence = [], False
    blocks = []   # (line, kind): an item's start, or a paragraph's
    for j in range(lo, hi):
        line = lines[j]
        if FENCE.match(line):
            if not fence and not line.startswith((" ", "\t")) and (j == lo or not lines[j - 1].strip()):
                blocks.append((j, "text"))
            fence = not fence
            continue
        if fence or not line.strip() or line.startswith((" ", "\t")):
            continue
        found = OVERLAY_ITEM.match(line)
        if found:
            blocks.append((j, overlay_item_key(found.group(1))))
        elif j == lo or not lines[j - 1].strip():
            blocks.append((j, "text"))
    out = []
    for k, (j, key) in enumerate(blocks):
        if key == "text":
            continue
        end = blocks[k + 1][0] if k + 1 < len(blocks) else hi
        stop = end
        while stop > j and not lines[stop - 1].strip():
            stop -= 1
        out.append(OverlayPart(f"{parent.anchor} › {key}", OVERLAY_STEP, j, end, stop, end, []))
    return out


def overlay_tree(lines: list) -> OverlayPart:
    """The file as sections: `top` is everything before the first `##` heading (front matter, title,
    opening); each heading's section runs to the next heading at its level or above."""
    heads, fence = [], False
    for i, line in enumerate(lines):
        if FENCE.match(line):
            fence = not fence
            continue
        found = None if fence else OVERLAY_HEADING.match(line)
        if found:
            heads.append((i, len(found.group(1)), overlay_anchor(len(found.group(1)), found.group(2))))

    def stop(start, end):
        while end > start and not lines[end - 1].strip():
            end -= 1
        return end

    first = heads[0][0] if heads else len(lines)
    root = OverlayPart("top", 1, 0, len(lines), stop(0, len(lines)), first, [])
    stack = [root]
    for k, (i, level, anchor) in enumerate(heads):
        end = next((j for j, lv, _ in heads[k + 1:] if lv <= level), len(lines))
        part = OverlayPart(anchor, level, i, end, stop(i, end), heads[k + 1][0] if k + 1 < len(heads) and heads[k + 1][0] < end else end, [])
        while stack[-1].level >= level:
            stack.pop()
        stack[-1].children.append(part)
        stack.append(part)
    todo = list(root.children)
    while todo:
        part = todo.pop(0)
        todo = part.children + todo
        part.children = overlay_items(lines, part, part.start + 1, part.own_end) + part.children
    return root


def overlay_parts(lines: list) -> dict:
    """{anchor: [OverlayPart]} — `top` is its opening only, never the whole file."""
    root, out = overlay_tree(lines), {}
    top = OverlayPart("top", 1, 0, root.own_end, root.own_end, root.own_end, [])
    while top.stop > 0 and not lines[top.stop - 1].strip():
        top.stop -= 1
    out["top"] = [top]
    todo = list(root.children)
    while todo:
        part = todo.pop(0)
        out.setdefault(part.anchor, []).append(part)
        todo = part.children + todo
    return out


def overlay_read(text: str) -> tuple:
    """(notes before the first overlay, [overlay]) — an overlay is a dict: op, anchor, base, body, line."""
    notes, out = [], []
    for n, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        found = OVERLAY_DIRECTIVE.match(line)
        if found:
            anchor = found.group(2)
            if anchor != "top":
                level, name = anchor.split(" ", 1)
                anchor = overlay_anchor(len(level), name)
            out.append({"op": found.group(1), "anchor": anchor, "base": found.group(3), "body": [], "line": n})
        elif out:
            out[-1]["body"].append(line)
        else:
            notes.append(line)
    for overlay in out:
        body = overlay["body"]
        while body and not body[0].strip():
            body.pop(0)
        while body and not body[-1].strip():
            body.pop()
    while notes and not notes[-1].strip():
        notes.pop()
    return notes, out


def overlay_write(notes: list, overlays: list, rel: str) -> str:
    head = notes or [f"# This project's changes to spry's {rel}", "",
                     "Each overlay replaces a section of the plugin's file, or adds after one. `base` is the hash of the "
                     "plugin's section it was written against: `spry.py kit overlay` says when the plugin changed it."]
    out = list(head)
    for overlay in overlays:
        out += ["", f"<!-- overlay: {overlay['op']} {overlay['anchor']} · base {overlay['base']} -->"] + overlay["body"]
    return "\n".join(out).rstrip("\n") + "\n"


def overlay_build(stock: str, overlays: list) -> tuple:
    """(text, [(overlay, state, message)]): the stock text with each overlay applied. A state is `ok`,
    `stale` (the plugin's section is not the one it was written against: applied, to be reread),
    `missing` (no such section) or `overlaps` (inside a section another overlay changes) — those two are
    not applied."""
    lines = stock.replace("\r\n", "\n").split("\n")
    parts, notes, edits = overlay_parts(lines), [], []
    for overlay in overlays:
        found = parts.get(overlay["anchor"], [])
        if len(found) != 1:
            notes.append((overlay, "missing", f"no section `{overlay['anchor']}` in the plugin's file" if not found else
                          f"`{overlay['anchor']}` is in the plugin's file {len(found)} times"))
            continue
        part = found[0]
        if overlay["op"] == "replace":
            # a step removed before a paragraph keeps the blank line that ends the list
            to = part.end if part.level != OVERLAY_STEP or (part.end < len(lines) and OVERLAY_ITEM.match(lines[part.end])) \
                else part.stop
            edit = (part.start, part.stop, overlay["body"], overlay, part.level) if overlay["body"] else \
                (part.start, to, [], overlay, part.level)
        else:
            if not overlay["body"]:
                notes.append((overlay, "ok", ""))
                continue
            if part.level == OVERLAY_STEP:
                edit = (part.stop, part.stop, overlay["body"], overlay, part.level)
            else:
                after = [""] if part.stop < len(lines) and lines[part.stop].strip() else []
                edit = (part.stop, part.stop, [""] + overlay["body"] + after, overlay, part.level)
        clash = next((e for e in edits if (e[0] < edit[1] and edit[0] < e[1]) or (e[0] < edit[0] < e[1])
                      or (edit[0] < e[0] < edit[1])), None)
        if clash:
            notes.append((overlay, "overlaps", f"inside `{clash[3]['anchor']}`, which another overlay changes"))
            continue
        edits.append(edit)
        state = "ok" if overlay_hash(lines[part.start:part.stop]) == overlay["base"] else "stale"
        notes.append((overlay, state, "" if state == "ok" else
                      f"the plugin's `{overlay['anchor']}` changed since this overlay was written"))
    # Spliced from the end. At one point, a replace goes before an addition, and the addition after an
    # outer section before the one after a section inside it, which lands first.
    for start, end, new, _overlay, _level in sorted(edits, key=lambda e: (e[0], e[1] > e[0], -e[4]), reverse=True):
        lines[start:end] = new
    return "\n".join(lines), notes


def overlay_marked(text: str, rel: str) -> str:
    """A built process file says so after its front matter; a template does not, since it is copied into documents."""
    if "/" in rel or not rel.endswith(".md"):
        return text
    _fm, start, errors = parse_front_matter(text)
    lines = text.split("\n")
    at = start if not errors and start else 0
    return "\n".join(lines[:at] + [OVERLAY_MARK.format(rel=rel)] + lines[at:])


def overlay_unmarked(text: str) -> str:
    return "\n".join(line for line in text.split("\n") if not line.startswith("<!-- built by spry: "))


# ---------------------------------------------------------------- overlay: capture

def overlay_diff(base: str, mine: str) -> list:
    """The overlays that turn `base` into `mine`, each on the smallest section that holds a change:
    a section added after one left as it was is an `after`; any other change replaces its section.
    Rewrapped lines are no change."""
    bl, ml = base.replace("\r\n", "\n").split("\n"), mine.replace("\r\n", "\n").split("\n")
    counts = collections.Counter(a for a, found in overlay_parts(bl).items() for _ in found)
    out = []

    def full(lines, part):
        return lines[part.start:part.stop]

    def own(lines, part, slots=False):
        """The section's own lines: before its first subsection, less its list items — each run of them one
        slot with `slots`, so a step moved past a paragraph is a change of the section, and one added is not."""
        items = {c.start: c.end for c in part.children if c.level == OVERLAY_STEP}
        kept, i = [], part.start
        while i < part.own_end:
            if i in items:
                if slots and [k for k in kept if k.strip()][-1:] != ["\x00"]:
                    kept.append("\x00")
                i = items[i]
                continue
            kept.append(lines[i])
            i += 1
        while kept and not kept[-1].strip():
            kept.pop()
        return kept

    def span(lines, parts):
        return lines[parts[0].start:parts[-1].stop] if parts else []

    def add(op, part, body):
        out.append({"op": op, "anchor": part.anchor, "base": overlay_hash(full(bl, part)) if part.anchor != "top"
                    else overlay_hash(own(bl, part)), "body": body})

    def same(b, m):
        return overlay_norm(full(bl, b)) == overlay_norm(full(ml, m))

    def compare(b, m, root=False):
        if same(b, m):
            return
        if overlay_norm(own(bl, b, True)) != overlay_norm(own(ml, m, True)):
            if not root:
                return add("replace", b, full(ml, m))
            out.append({"op": "replace", "anchor": "top", "base": overlay_hash(own(bl, b)), "body": own(ml, m)})
        ops = difflib.SequenceMatcher(None, [c.anchor for c in b.children], [c.anchor for c in m.children],
                                      autojunk=False).get_opcodes()

        def plain_insert(tag, i1, j1, j2=None):
            j2 = j1 + 1 if j2 is None else j2
            if tag != "insert" or i1 == 0 or counts[b.children[i1 - 1].anchor] != 1 \
                    or not same(b.children[i1 - 1], m.children[j1 - 1]):
                return False
            kinds = {c.level == OVERLAY_STEP for c in [b.children[i1 - 1], *m.children[j1:j2]]}
            return len(kinds) == 1   # an item after an item, a section after a section

        def same_kind(parts):
            return len({c.level == OVERLAY_STEP for c in parts}) == 1

        def can(tag, i1, i2, j1, j2):
            if tag in ("equal", "delete"):
                return True
            if tag == "replace":
                return same_kind(b.children[i1:i2] + m.children[j1:j2])
            if plain_insert(tag, i1, j1, j2):
                return True
            if i1 > 0:   # into the section before it, replaced
                return same_kind([b.children[i1 - 1], *m.children[j1:j2]]) and counts[b.children[i1 - 1].anchor] == 1
            return root   # before the first: the opening takes it

        if not root and (not all(can(*op) for op in ops) or any(counts[c.anchor] > 1 for c in b.children)):
            return add("replace", b, full(ml, m))
        absorbed = {}   # base child index → mine's children that replace it with what follows
        for tag, i1, i2, j1, j2 in ops:
            if tag == "insert" and not plain_insert(tag, i1, j1, j2) and i1 > 0:
                absorbed[i1 - 1] = m.children[j1 - 1:j2]
        for tag, i1, i2, j1, j2 in ops:
            if tag == "equal":
                for k in range(i2 - i1):
                    if i1 + k in absorbed:
                        add("replace", b.children[i1 + k], span(ml, absorbed[i1 + k]))
                    else:
                        compare(b.children[i1 + k], m.children[j1 + k])
            elif plain_insert(tag, i1, j1, j2):
                add("after", b.children[i1 - 1], span(ml, m.children[j1:j2]))
            elif tag == "insert" and i1 > 0:
                continue   # absorbed into the section before it
            elif tag == "insert":
                top = next((o for o in out if o["anchor"] == "top"), None)
                body = (top["body"] if top else own(ml, m)) + [""] + span(ml, m.children[j1:j2])
                if top:
                    top["body"] = body
                else:
                    out.append({"op": "replace", "anchor": "top", "base": overlay_hash(own(bl, b)), "body": body})
            else:   # delete, or replace: the first section takes mine's, the rest go
                for k, child in enumerate(b.children[i1:i2]):
                    add("replace", child, span(ml, m.children[j1:j2]) if k == 0 else [])

    compare(overlay_tree(bl), overlay_tree(ml), root=True)
    return out


# ---------------------------------------------------------------- overlay: the project's files

def overlay_dirs(root: str) -> tuple:
    process = os.path.join(os.path.abspath(root), "spry", "process")
    return process, os.path.join(process, OVERLAY_LOCAL), os.path.join(process, OVERLAY_STOCK)


def overlay_same_path(a: str, b: str) -> bool:
    """Two paths to one place, whatever symlinks or letter case say."""
    try:
        return os.path.samefile(native(a), native(b))
    except OSError:
        return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def overlay_plugin_process(root: str):
    """The plugin's process folder when this is the plugin's tool, else None."""
    plugin = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    process = os.path.join(plugin, "process")
    if os.path.isdir(native(process)) and not overlay_same_path(plugin, os.path.join(os.path.abspath(root), "spry")):
        return process
    return None


def overlay_rel_files(base: str, skip=()) -> list:
    """Every file under `base` as a path from it, `/`-separated — hidden files, caches and `skip` left out."""
    out = []
    for dirpath, dirnames, filenames in walk_dir(base):
        rel_dir = os.path.relpath(dirpath, base).replace(os.sep, "/")
        dirnames[:] = [d for d in dirnames if d != "__pycache__" and not d.startswith(".")
                       and not (rel_dir == "." and d in skip)]
        out += [(f if rel_dir == "." else f"{rel_dir}/{f}") for f in filenames if not f.startswith(".")]
    return sorted(out)


def overlay_overlaid(root: str) -> list:
    """The files that have overlays, as paths under spry/process/."""
    _process, local, _stock = overlay_dirs(root)
    return [rel for rel in overlay_rel_files(local) if rel.endswith(".md")] if os.path.isdir(native(local)) else []


def overlay_manifest(root: str) -> dict:
    path = os.path.join(overlay_dirs(root)[0], OVERLAY_MANIFEST)
    try:
        return json.loads(read(path)).get("files") or {}
    except (OSError, ValueError, AttributeError):
        return {}


def overlay_save_manifest(root: str, files: dict) -> None:
    path = os.path.join(overlay_dirs(root)[0], OVERLAY_MANIFEST)
    write(path, json.dumps({"about": "each file under spry/process/ as spry last wrote it — `spry.py kit overlay` "
                                     "finds an edit made in place", "files": dict(sorted(files.items()))},
                           indent=2, ensure_ascii=False) + "\n")


def overlay_built(root: str, rel: str, stock: str | None = None, overlays: list | None = None) -> tuple:
    """(text, notes) — spry/process/<rel> as its stock copy and overlays (its own, unless given) build it."""
    process, local, stock_dir = overlay_dirs(root)
    stock = read(os.path.join(stock_dir, rel)) if stock is None else stock
    if overlays is None:
        overlays = overlay_read(read(os.path.join(local, rel)))[1]
    text, notes = overlay_build(stock, overlays)
    return overlay_marked(text, rel), notes


def overlay_owned(value) -> bool:
    """A manifest entry for a file with no sections the project keeps as its own: `own:<the plugin's hash>`."""
    return isinstance(value, str) and value.split(":", 1)[0] == OVERLAY_OWN


def overlay_edited(root: str, rel: str, manifest: dict, built: str | None = None) -> bool:
    """spry/process/<rel> differs from what spry last wrote there — a file the project keeps as its own never
    does. A file spry has no record of is edited when it differs from `built`, the text it should hold."""
    path = os.path.join(overlay_dirs(root)[0], rel)
    if not os.path.isfile(native(path)):
        return False
    if rel not in manifest:
        return built is not None and read(path) != built
    return not overlay_owned(manifest[rel]) and overlay_text_hash(read(path)) != manifest[rel]


def overlay_apply(root: str) -> list:
    """Build every file with overlays; a file whose overlays are all gone goes back to its stock copy.
    A file edited in place since spry wrote it is left alone and said."""
    process, local, stock_dir = overlay_dirs(root)
    manifest, out = overlay_manifest(root), []
    overlaid = overlay_overlaid(root)
    for rel in overlaid:
        if not os.path.isfile(native(os.path.join(stock_dir, rel))):
            out.append(f"{rel}: no stock copy in spry/process/stock/ — start an overlay with `overlay new`, "
                       "or `overlay capture` an edit")
            continue
        text, notes = overlay_built(root, rel)
        path = os.path.join(process, rel)
        if os.path.isfile(native(path)) and read(path) != text and overlay_edited(root, rel, manifest, text):
            out.append(f"{rel}: edited in place since spry built it — `overlay capture {rel}` moves the edit into "
                       "its overlays; left as it is")
            continue
        if not os.path.isfile(native(path)) or read(path) != text:
            write(path, text)
            out.append(f"{rel}: built")
        manifest[rel] = overlay_text_hash(text)
        out += [f"{rel}: {state} — {message}" for _o, state, message in notes if state != "ok"]
    if os.path.isdir(native(stock_dir)):
        for rel in overlay_rel_files(stock_dir):
            if rel in overlaid:
                continue
            path = os.path.join(process, rel)
            if os.path.isfile(native(path)) and overlay_edited(root, rel, manifest):
                out.append(f"{rel}: has no overlays left but was edited in place — left as it is")
                continue
            shutil.copy2(native(os.path.join(stock_dir, rel)), native(path))
            os.remove(native(os.path.join(stock_dir, rel)))
            manifest[rel] = overlay_text_hash(read(path))
            out.append(f"{rel}: no overlays left — the plugin's copy put back")
    overlay_save_manifest(root, manifest)
    return out


def overlay_status(root: str) -> list:
    """[(rel, level, message)] — each overlay that needs a person, and each file edited in place."""
    process, local, stock_dir = overlay_dirs(root)
    manifest, out = overlay_manifest(root), []
    overlaid = overlay_overlaid(root)
    for rel in overlaid:
        if not os.path.isfile(native(os.path.join(stock_dir, rel))):
            out.append((rel, "error", f"has overlays but no stock copy in spry/process/stock/{rel}"))
            continue
        text, notes = overlay_built(root, rel)
        for overlay, state, message in notes:
            if state == "stale":
                out.append((rel, "warning", f"{message}: reread it against the overlay in local/{rel}, then "
                                            f"`overlay rebase {rel} \"{overlay['anchor']}\"`"))
            elif state != "ok":
                out.append((rel, "error", f"overlay `{overlay['anchor']}` (local/{rel}:{overlay['line']}) not applied: {message}"))
        path = os.path.join(process, rel)
        current = read(path) if os.path.isfile(native(path)) else None
        if current != text:
            out.append((rel, "error", f"edited in place — `overlay capture {rel}` moves the edit into its overlays"
                        if overlay_edited(root, rel, manifest, text) else f"not built from its overlays — `overlay apply`"))
    for rel in sorted(set(manifest) - set(overlaid)):
        if os.path.isfile(native(os.path.join(stock_dir, rel))):
            out.append((rel, "warning", "has a stock copy but no overlays left — `overlay apply` puts the plugin's copy back"))
        elif overlay_edited(root, rel, manifest):
            out.append((rel, "warning", f"edited in place, not in an overlay: the next update cannot take the plugin's "
                                        f"copy — `overlay capture {rel}`"
                        + ("" if rel.endswith(".md") else ", which keeps it as the project's own copy")))
    return out


def overlay_list(root: str) -> list:
    _process, local, _stock = overlay_dirs(root)
    out = []
    for rel in overlay_overlaid(root):
        _notes, overlays = overlay_read(read(os.path.join(local, rel)))
        try:
            states = {(o["anchor"], o["line"]): s for o, s, _m in overlay_built(root, rel)[1]}
        except OSError:
            states = {}
        for overlay in overlays:
            out.append(f"{rel}: {overlay['op']} {overlay['anchor']} · {len(overlay['body'])} lines · "
                       f"{states.get((overlay['anchor'], overlay['line']), 'no stock copy')}")
    return out


def overlay_names(anchor: str) -> list:
    """What a person may call a section: its heading with or without the `— /spry:…` tail; a step by its
    name alone, or after its section's."""
    heading, _, step = anchor.partition(" › ")
    heading = heading.split(" ", 1)[1]
    short = re.split(r"\s+[—–]\s+", heading, maxsplit=1)[0]
    if not step:
        return [heading.lower(), short.lower()]
    return [f"{heading} › {step}".lower(), f"{short} › {step}".lower(), step.lower()]


def overlay_find_section(lines: list, name: str) -> OverlayPart:
    """A section by its heading, with or without its `#`s, or by the words it starts with; a step by its
    name; `top` is the opening."""
    parts = overlay_parts(lines)
    want = " ".join(name.split()).lstrip("#").strip().lower()
    if want == "top":
        return parts["top"][0]
    named = [(a, ps) for a, ps in parts.items() if a != "top"]
    hit = [(a, ps) for a, ps in named if want in overlay_names(a)] or \
        [(a, ps) for a, ps in named if any(n.startswith(want) for n in overlay_names(a))]
    if len(hit) != 1 or len(hit[0][1]) != 1:
        raise SystemExit(f"no one section `{name}` — its sections: " + ", ".join(a for a, _ in named))
    return hit[0][1][0]


def overlay_rel(name: str) -> str:
    rel = name.replace("\\", "/").strip("/")
    rel = rel[len("spry/process/"):] if rel.startswith("spry/process/") else rel
    rel = rel if os.path.splitext(rel)[1] else rel + ".md"
    if rel.startswith((OVERLAY_LOCAL + "/", OVERLAY_STOCK + "/")) or ".." in rel.split("/"):
        raise SystemExit(f"{name}: name a file of spry/process/, e.g. slicing or templates/slice")
    return rel


def overlay_stock_for(root: str, rel: str) -> str:
    """The plugin's copy of spry/process/<rel> as this project took it: its stock copy, else the file
    itself while untouched, else the version git holds that spry wrote, else the plugin's own when it is
    that one."""
    process, _local, stock_dir = overlay_dirs(root)
    if os.path.isfile(native(os.path.join(stock_dir, rel))):
        return read(os.path.join(stock_dir, rel))
    manifest = overlay_manifest(root)
    path = os.path.join(process, rel)
    if rel not in manifest:
        plugin = overlay_plugin_process(root)
        if plugin and os.path.isfile(native(os.path.join(plugin, rel))):
            return read(os.path.join(plugin, rel))
        raise SystemExit(f"spry/process/{rel}: spry has no record of the plugin's copy here — run it with the plugin's "
                         f"tool (`python3 <plugin>/tool/spry.py --root . kit overlay …`), as the update does")
    if os.path.isfile(native(path)) and overlay_text_hash(read(path)) == manifest[rel]:
        return read(path)
    shown = git(root, "log", "--format=%H", "--", f"spry/process/{rel}")
    for commit in shown.stdout.split() if shown.returncode == 0 else []:
        old = git(root, "show", f"{commit}:./spry/process/{rel}")   # `./`: from the project, in a monorepo too
        if old.returncode == 0 and overlay_text_hash(old.stdout) == manifest[rel]:
            return old.stdout
    plugin = overlay_plugin_process(root)
    if plugin and os.path.isfile(native(os.path.join(plugin, rel))) and \
            overlay_text_hash(read(os.path.join(plugin, rel))) == manifest[rel]:
        return read(os.path.join(plugin, rel))
    raise SystemExit(f"spry/process/{rel}: the copy spry wrote is not in git history — commit before editing a "
                     "process file, or run this with the plugin's tool of the project's release")


def overlay_new(root: str, name: str, section: str, after: bool = False) -> list:
    """Start an overlay on one section, filled with the section as it is (to replace) or empty (to add after)."""
    rel = overlay_rel(name)
    if not rel.endswith(".md"):
        raise SystemExit(f"spry/process/{rel} has no sections: edit it, then `overlay capture {rel}` keeps it as the "
                         "project's own copy")
    process, local, stock_dir = overlay_dirs(root)
    stock = overlay_stock_for(root, rel)
    if not os.path.isfile(native(os.path.join(stock_dir, rel))):
        path = os.path.join(process, rel)
        if os.path.isfile(native(path)) and overlay_unmarked(read(path)) != stock:
            raise SystemExit(f"spry/process/{rel} is edited in place — `overlay capture {rel}` first")
        os.makedirs(native(os.path.dirname(os.path.join(stock_dir, rel))), exist_ok=True)
        write(os.path.join(stock_dir, rel), stock)
        manifest = overlay_manifest(root)
        manifest[rel] = overlay_text_hash(read(path) if os.path.isfile(native(path)) else stock)
        overlay_save_manifest(root, manifest)
    lines = stock.split("\n")
    part = overlay_find_section(lines, section)
    local_path = os.path.join(local, rel)
    notes, overlays = overlay_read(read(local_path)) if os.path.isfile(native(local_path)) else ([], [])
    if any(o["anchor"] == part.anchor for o in overlays):
        raise SystemExit(f"local/{rel} already has an overlay on `{part.anchor}` — edit it there")
    body = [] if after else lines[part.start:part.stop]
    overlays.append({"op": "after" if after else "replace", "anchor": part.anchor,
                     "base": overlay_hash(lines[part.start:part.stop]), "body": body})
    os.makedirs(native(os.path.dirname(local_path)), exist_ok=True)
    write(local_path, overlay_write(notes, overlays, rel))
    return [f"local/{rel}: {'after' if after else 'replace'} {part.anchor} — write it there, then `overlay apply`"] \
        + overlay_apply(root)


def overlay_rebase(root: str, name: str, section: str) -> list:
    """The plugin's section changed under an overlay, and a person has reread it: record its hash now."""
    rel = overlay_rel(name)
    _process, local, stock_dir = overlay_dirs(root)
    local_path = os.path.join(local, rel)
    if not os.path.isfile(native(local_path)) or not os.path.isfile(native(os.path.join(stock_dir, rel))):
        raise SystemExit(f"spry/process/{rel} has no overlays")
    lines = read(os.path.join(stock_dir, rel)).split("\n")
    part = overlay_find_section(lines, section)
    notes, overlays = overlay_read(read(local_path))
    hit = [o for o in overlays if o["anchor"] == part.anchor]
    if not hit:
        raise SystemExit(f"local/{rel} has no overlay on `{part.anchor}`")
    for overlay in hit:
        overlay["base"] = overlay_hash(lines[part.start:part.stop])
    write(local_path, overlay_write(notes, overlays, rel))
    return [f"local/{rel}: {part.anchor} rebased on the plugin's section as it is now"] + overlay_apply(root)


def overlay_inside(lines: list, anchor: str) -> set:
    """A section's anchor and every anchor under it."""
    todo = [p for p in overlay_parts(lines).get(anchor, [])]
    out = set()
    while todo:
        out.add(todo[0].anchor)
        todo = todo[0].children + todo[1:]
    return out


def overlay_keep(root: str, rel: str, section: str, dry: bool = False) -> tuple:
    """(code, lines) — with the plugin's tool, before an update: keep the project's text of one section
    over the plugin's change to it, as an overlay written against the plugin's new section."""
    process, local, stock_dir = overlay_dirs(root)
    plugin = overlay_plugin_process(root)
    path = os.path.join(process, rel)
    if not plugin or not os.path.isfile(native(os.path.join(plugin, rel))) or not os.path.isfile(native(path)):
        raise SystemExit("capture --section keeps a section over the plugin's change: run it with the plugin's tool, "
                         "naming one file spry ships")
    theirs, mine = read(os.path.join(plugin, rel)), overlay_unmarked(read(path))
    tl, ml = theirs.split("\n"), mine.split("\n")
    want = overlay_find_section(tl, section)
    inside = overlay_inside(tl, want.anchor)
    found = overlay_diff(theirs, mine)
    hits = [o for o in found if o["anchor"] in inside]
    if not hits:
        around = [o["anchor"] for o in found if want.anchor in overlay_inside(tl, o["anchor"])]
        if around:
            return 1, [f"{rel}: the change to `{want.anchor}` sits in `{around[0]}`, which holds it — keep that instead"]
        return 0, [f"{rel}: `{want.anchor}` is the same as the plugin's — nothing to keep"]
    covered = set().union(*(overlay_inside(tl, o["anchor"]) for o in hits if o["op"] == "replace"))
    local_path = os.path.join(local, rel)
    notes, kept = overlay_read(read(local_path)) if os.path.isfile(native(local_path)) else ([], [])
    overlays = [o for o in kept if o["anchor"] not in covered and o["anchor"] not in {h["anchor"] for h in hits}] + hits
    built, states = overlay_build(theirs, overlays)
    bad = [m for o, st, m in states if st in ("missing", "overlaps") and o in hits]
    mine_part = overlay_parts(ml).get(want.anchor, [])
    built_part = overlay_parts(built.split("\n")).get(want.anchor, [])
    same = len(mine_part) == len(built_part) == 1 and overlay_norm(ml[mine_part[0].start:mine_part[0].stop]) == \
        overlay_norm(built.split("\n")[built_part[0].start:built_part[0].stop])
    if bad or not same:
        return 1, [f"{rel}: `{want.anchor}` could not be kept as an overlay" + (f" — {bad[0]}" if bad else "")
                   + "; write it by hand after the update (`overlay new`)"]
    out = [f"{rel}: {o['op']} {o['anchor']} · {len(o['body'])} lines — kept over the plugin's change" for o in hits]
    if dry:
        return 0, out
    if not os.path.isfile(native(os.path.join(stock_dir, rel))):
        try:
            stock = overlay_stock_for(root, rel)
        except SystemExit:
            stock = None
        if stock is not None:
            os.makedirs(native(os.path.dirname(os.path.join(stock_dir, rel))), exist_ok=True)
            write(os.path.join(stock_dir, rel), stock)
    os.makedirs(native(os.path.dirname(local_path)), exist_ok=True)
    write(local_path, overlay_write(notes, overlays, rel))
    return 0, out + ["  `vendor --update` next builds it on the plugin's copy"]


def overlay_capture(root: str, names: list, section: str = "", dry: bool = False) -> tuple:
    """(code, lines) — turn edits made in place to process files into overlays, one a changed section,
    against the copy spry wrote: its stock copy, or the one git holds. A file spry has no record of (a
    project from before overlays) is compared with the plugin's, so run the plugin's tool for that. A
    file that cannot be put as overlays is left as it is and still counts as edited: 1."""
    if section:
        if len(names) != 1:
            raise SystemExit("capture --section names one file")
        return overlay_keep(root, overlay_rel(names[0]), section, dry)
    process, local, stock_dir = overlay_dirs(root)
    plugin = overlay_plugin_process(root)
    manifest = overlay_manifest(root)
    overlaid = set(overlay_overlaid(root))
    if names:
        rels = [overlay_rel(n) for n in names]
    elif plugin:
        rels = [r for r in overlay_rel_files(process, skip=(OVERLAY_LOCAL, OVERLAY_STOCK))
                if os.path.isfile(native(os.path.join(plugin, r)))]
    else:
        rels = [r for r in sorted(manifest) if overlay_edited(root, r, manifest)]
    out, failed, done = [], 0, {}
    for rel in rels:
        path = os.path.join(process, rel)
        if not os.path.isfile(native(path)):
            out.append(f"{rel}: not in spry/process/")
            failed += 1
            continue
        current = read(path)
        if rel in manifest or rel in overlaid:
            built = overlay_built(root, rel)[0] if rel in overlaid and \
                os.path.isfile(native(os.path.join(stock_dir, rel))) else None
            if not overlay_edited(root, rel, manifest, built):
                if names:
                    out.append(f"{rel}: not edited since spry wrote it")
                continue
            if rel in overlaid:
                stale = [o["anchor"] for o, st, _m in overlay_built(root, rel)[1] if st != "ok"]
                if stale:
                    out.append(f"{rel}: its overlays on {', '.join(stale)} need a person first — `overlay` says why")
                    failed += 1
                    continue
            try:
                base = overlay_stock_for(root, rel)
            except SystemExit as said:
                out.append(str(said))
                failed += 1
                continue
        elif plugin and os.path.isfile(native(os.path.join(plugin, rel))):
            base = read(os.path.join(plugin, rel))
        else:
            out.append(f"{rel}: spry has no record of the copy it wrote — run this with the plugin's tool")
            failed += 1
            continue
        if not rel.endswith(".md"):
            if current != base:
                out.append(f"{rel}: has no sections — kept as the project's own copy; an update names it "
                           "when the plugin's changes")
                done[rel] = f"{OVERLAY_OWN}:{overlay_text_hash(base)}"
            else:
                done[rel] = overlay_text_hash(current)
            continue
        mine = overlay_unmarked(current)
        overlays = overlay_diff(base, mine)
        rebuilt, notes = overlay_build(base, overlays)
        if overlay_norm(rebuilt.split("\n")) != overlay_norm(mine.split("\n")) or \
                any(st not in ("ok", "stale") for _o, st, _m in notes):
            out.append(f"{rel}: its edits could not be put as overlays — left as it is, still edited in place; "
                       f"move them by hand (`overlay new {rel} <section>`)")
            failed += 1
            continue
        if not overlays and mine != base:
            out.append(f"{rel}: same as the plugin's but for line wrapping — the plugin's copy is taken")
        for overlay in overlays:
            out.append(f"{rel}: {overlay['op']} {overlay['anchor']} · {len(overlay['body'])} lines")
            if dry:
                out += [f"    {line}" for line in overlay["body"]]
        if dry:
            continue
        local_path = os.path.join(local, rel)
        if overlays:
            notes_kept = overlay_read(read(local_path))[0] if os.path.isfile(native(local_path)) else []
            os.makedirs(native(os.path.dirname(local_path)), exist_ok=True)
            write(local_path, overlay_write(notes_kept, overlays, rel))
            os.makedirs(native(os.path.dirname(os.path.join(stock_dir, rel))), exist_ok=True)
            write(os.path.join(stock_dir, rel), base)
            text = overlay_marked(rebuilt, rel)
        else:
            text = base
            for gone in (local_path, os.path.join(stock_dir, rel)):
                if os.path.isfile(native(gone)):
                    os.remove(native(gone))
        if text != current:
            write(path, text)
        done[rel] = overlay_text_hash(text)
    if done and not dry:
        manifest.update(done)
        overlay_save_manifest(root, manifest)
    if failed:
        out.append(f"{failed} file{'s' if failed != 1 else ''} not captured — each still counts as edited in place")
    return (1 if failed else 0), out or ["nothing edited in place"]


# ---------------------------------------------------------------- overlay: an update

def overlay_change(old: dict, new: dict, anchor: str, old_lines: list, new_lines: list) -> list:
    """What the plugin changed in one section, as diff lines, for the person rereading the overlay on it."""
    was, now = old.get(anchor, []), new.get(anchor, [])
    if len(was) != 1 or len(now) != 1:
        return [f"    the plugin's file has no one `{anchor}` now: move the overlay to where its text belongs"] \
            if len(now) != 1 else []
    a = old_lines[was[0].start:was[0].stop]
    b = new_lines[now[0].start:now[0].stop]
    diff = list(difflib.unified_diff(a, b, lineterm="", n=0))[2:]
    return [f"    {line}" for line in diff if not line.startswith("@@")]


def overlay_carry(root: str, rel: str, old_lines: list, theirs: str, dry: bool = False) -> dict:
    """An overlay whose section the plugin changed only by the names its commands are listed under needs no
    rereading: it is moved to the new section, its own text renamed too. {} when there is none, else the
    file's overlays and how many moved. One already stale stays so, and one whose section is gone or says
    anything else, down to an indent, is a person's."""
    local_path = os.path.join(overlay_dirs(root)[1], rel)
    notes, overlays = overlay_read(read(local_path))
    new_lines = theirs.split("\n")
    old, new, count = overlay_parts(old_lines), overlay_parts(new_lines), 0
    held = {o["anchor"] for o in overlays}
    for overlay in overlays:
        was, anchor = old.get(overlay["anchor"], []), overlay["anchor"]
        if len(was) != 1 or overlay_hash(old_lines[was[0].start:was[0].stop]) != overlay["base"]:
            continue
        wanted = overlay_hash(rename_text("\n".join(old_lines[was[0].start:was[0].stop]))[0].split("\n"))
        if anchor not in new:   # an item is named by its first words, which may hold the command: the one under the same heading
            under = rename_text(anchor.rpartition(" › ")[0])[0]
            found = [a for a, parts in new.items() if len(parts) == 1 and a.rpartition(" › ")[0] == under and a not in held
                     and parts[0].level == was[0].level and overlay_hash(new_lines[parts[0].start:parts[0].stop]) == wanted]
            if len(found) != 1:
                continue
            anchor = found[0]
        if len(new[anchor]) != 1:
            continue
        base = overlay_hash(new_lines[new[anchor][0].start:new[anchor][0].stop])
        if base != wanted or (base == overlay["base"] and anchor == overlay["anchor"]):
            continue
        overlay.update(anchor=anchor, base=base, body=rename_text("\n".join(overlay["body"]))[0].split("\n") if overlay["body"] else [])
        count += 1
    if count and not dry:
        write(local_path, overlay_write(notes, overlays, rel))
    return {"overlays": overlays, "count": count} if count else {}


def overlay_take(root: str, dry: bool = False, plugin: str | None = None) -> tuple:
    """(code, lines) — the plugin's process files into the project: a file spry wrote and nobody edited is
    taken whole; one with overlays takes the plugin's as its stock copy and is built again; one edited in
    place is kept, and said. 1 when a person is needed. `plugin`: an add-on's process folder, else the core's."""
    plugin = plugin or overlay_plugin_process(root)
    if not plugin:
        raise SystemExit("run `vendor --update` with the plugin's spry.py, not a project's copy")
    process, local, stock_dir = overlay_dirs(root)
    manifest = overlay_manifest(root)
    overlaid = set(overlay_overlaid(root))
    out, code = [], 0
    capture = "`python3 spry/tool/spry.py kit overlay capture {}`, then `vendor --update` again"
    if os.path.isdir(native(stock_dir)):   # overlays dropped by hand: the stock copy goes with them
        for rel in overlay_rel_files(stock_dir):
            if rel not in overlaid and not dry:
                os.remove(native(os.path.join(stock_dir, rel)))
                out.append(f"dropped: stock/{rel} — {rel} has no overlays left")
    for rel in overlay_rel_files(plugin):
        theirs, path = read(os.path.join(plugin, rel)), os.path.join(process, rel)
        if rel in overlaid:
            stock_path = os.path.join(stock_dir, rel)
            if os.path.isfile(native(stock_path)) and read(stock_path) == theirs:
                continue
            built = overlay_built(root, rel)[0] if os.path.isfile(native(stock_path)) else None
            if overlay_edited(root, rel, manifest, built):
                out.append(f"kept: {rel} — edited in place since spry built it: {capture.format(rel)}")
                code = 1
                continue
            old_text = read(stock_path).split("\n") if os.path.isfile(native(stock_path)) else []
            carried = overlay_carry(root, rel, old_text, theirs, dry) if old_text else {}
            text, notes = overlay_built(root, rel, stock=theirs, overlays=carried.get("overlays"))
            old = overlay_parts(read(stock_path).split("\n")) if os.path.isfile(native(stock_path)) else {}
            new_lines = theirs.split("\n")
            new = overlay_parts(new_lines)
            if not dry:
                os.makedirs(native(os.path.dirname(stock_path)), exist_ok=True)
                write(stock_path, theirs)
                write(path, text)
                manifest[rel] = overlay_text_hash(text)
            out.append(f"built: {rel} — the plugin's copy with its overlays")
            if carried:
                out.append(f"  carried over: {carried['count']} overlay{'s' if carried['count'] != 1 else ''} — only command names changed under them")
            for overlay, state, message in notes:
                if state != "ok":
                    code = 1
                    out.append(f"  ! {state}: {overlay['anchor']} — {message}")
                    out += overlay_change(old, new, overlay["anchor"], old_text, new_lines)
            continue
        if not os.path.isfile(native(path)):
            if not dry:
                os.makedirs(native(os.path.dirname(path)), exist_ok=True)
                write(path, theirs)
                manifest[rel] = overlay_text_hash(theirs)
            out.append(f"new: {rel}")
            continue
        mine = read(path)
        if mine == theirs:
            manifest[rel] = overlay_text_hash(mine)
            continue
        if overlay_owned(manifest.get(rel)):
            now = f"{OVERLAY_OWN}:{overlay_text_hash(theirs)}"
            if manifest[rel] != now:
                out.append(f"kept: {rel} — the project's own copy; the plugin's changed since: compare them")
                manifest[rel] = now
            continue
        if rel in manifest and overlay_text_hash(mine) == manifest[rel]:
            if not dry:
                write(path, theirs)
                manifest[rel] = overlay_text_hash(theirs)
            out.append(f"taken: {rel}")
            continue
        code = 1
        out.append(f"kept: {rel} — " + (f"edited in place, not in an overlay: {capture.format(rel)}; or take the "
                                        "plugin's on a yes" if rel in manifest else
                                        "spry has no record of it here (before overlays): merge by hand"))
    if not dry:
        overlay_save_manifest(root, manifest)
    return code, out or ["same as the plugin"]


# ---------------------------------------------------------------- overlay: command

def args_overlay(p):
    p.add_argument("action", nargs="?", default="list", choices=["list", "new", "apply", "rebase", "capture"],
                   help="list: each overlay and what needs a person · new <file> <section>: start one · apply: build "
                        "the files from their overlays · rebase <file> <section>: the plugin's section was reread · "
                        "capture [<file>…]: turn edits made in place into overlays")
    p.add_argument("names", nargs="*", help="new, rebase: the file (slicing, templates/slice) and its section; "
                                            "capture: files (none: every one edited in place)")
    p.add_argument("--after", action="store_true", help="new: add after the section instead of replacing it")
    p.add_argument("--section", default="", help="capture: only overlays inside this section")
    p.add_argument("--dry-run", action="store_true", help="capture: say what it would write, and write nothing")


def cmd_overlay(project, args) -> int:
    root = project.root
    if args.action in ("new", "rebase"):
        if len(args.names) != 2:
            raise SystemExit(f"overlay {args.action} <file> <section>")
        lines = overlay_new(root, *args.names, after=args.after) if args.action == "new" else \
            overlay_rebase(root, *args.names)
    elif args.action == "apply":
        lines = overlay_apply(root) or ["every file is built"]
    elif args.action == "capture":
        code, lines = overlay_capture(root, args.names, args.section, args.dry_run)
        print("\n".join(lines))
        return code
    else:
        found = overlay_status(root)
        lines = overlay_list(root) or ["no overlays"]
        lines += [f"{'!' if level == 'error' else '~'} {rel}: {message}" for rel, level, message in found]
        print("\n".join(lines))
        return 1 if any(level == "error" for _r, level, _m in found) else 0
    print("\n".join(lines))
    return 0


command("overlay", "the project's changes to spry's process files, kept by section across updates",
        args_overlay, cmd_overlay, needs="light")
