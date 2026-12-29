# module: remove.py
# ---------------------------------------------------------------- remove: taking spry out of a project (§31)

# `spry.py kit remove` lists what spry put here and changes nothing; `--yes` deletes, on a branch of its own, what the project
# never made its own. What spry's files record — the plan, the knowledge — stays: products read it from their own tests.

REMOVE_BRANCH = "remove-spry"
REMOVE_RECORD = ("spry/plan", "spry/knowledge", "spry/history")
REMOVE_FILLED = {"spry/spry.config.json": "this project's settings", "spry/README.md": "written for this project at set-up", "spry/baseline.json": "what this project holds itself to"}
REMOVE_PAGES = {"spry/BACKLOG.md": "backlog.md", "spry/COVERAGE.md": "coverage.md", "spry/DONE.md": "done.md"}   # `index` writes them
# Files outside spry/ that set-up writes, each with the template it starts as.
REMOVE_OUTSIDE = {".github/workflows/spry.yml": ("ci-light.yml", "ci-github.yml"),
                  ".github/ISSUE_TEMPLATE/request.yml": ("issue-forms/request.yml",), ".github/ISSUE_TEMPLATE/bug.yml": ("issue-forms/bug.yml",)}
REMOVE_READS = re.compile(r"spry/(?:tool|process|skills)\b|(?<![\w-])spry\.py\b|spry/(?:spry\.config|baseline)\.json|spry/(?:README|BACKLOG|COVERAGE|DONE)\.md")


REMOVE_COMMENT = re.compile(r"^\s*(?:#(?!!)|//|/\*|\*|--(?=\s)|<!--)")


@dataclass
class Leaving:
    gone: list       # spry's, as spry left them
    filled: list     # [(path, what it holds)]: spry's files that hold this project's words; they go, and are said
    changed: list    # [(path, what the project made of it)]: kept unless named
    record: list     # the folders that stay
    others: list     # files under spry/ that spry does not know: the project's
    breaks: list     # [(path, line number, line)] outside spry/ that run or read a file about to go
    documents: list  # [(path, how many lines)]: documents and comments outside spry/ that only mention one


def remove_tracked(project: Project, *under: str) -> list:
    done = git(project.root, "ls-files", "-z", "--", *(under or (".",)))
    return sorted(p for p in done.stdout.split("\0") if p)


def remove_process(project: Project, path: str, manifest: dict, stock: dict) -> str | None:
    """What the project made of a file under spry/process/; None when it is as spry wrote it."""
    rel = path[len("spry/process/"):]
    if rel == OVERLAY_MANIFEST or rel.startswith(OVERLAY_STOCK + "/"):
        return None
    if rel.startswith(OVERLAY_LOCAL + "/"):
        return "this project's changes to the process"
    if rel not in manifest:   # no record: set up before there was one, so compared with the plugin's, where that one runs
        return None if rel in stock and overlay_text_hash(read(os.path.join(project.root, path))) == stock[rel] else "not a file spry wrote, or changed since"
    if overlay_owned(manifest[rel]):
        return "kept as this project's own copy"
    return "edited here" if overlay_edited(project.root, rel, manifest) else None


def remove_plugin(project: Project) -> str:
    """The process folder of the plugin whose tool this is; "" for a project's own copy."""
    beside = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "process")
    return beside if os.path.isdir(native(beside)) and not overlay_same_path(beside, os.path.join(project.spry, "process")) else ""


def remove_templates(project: Project, names: tuple, manifest: dict, stock: dict) -> list:
    """The texts of these templates as spry ships them: the project's copy while it is unchanged, and the plugin's."""
    out = []
    for name in names:
        mine = os.path.join(project.spry, "process", "templates", name)
        if os.path.isfile(native(mine)) and remove_process(project, f"spry/process/templates/{name}", manifest, stock) is None:
            out.append(read(mine))
        if remove_plugin(project) and os.path.isfile(native(os.path.join(remove_plugin(project), "templates", name))):
            out.append(read(os.path.join(remove_plugin(project), "templates", name)))
    return [text.replace("\r\n", "\n").strip() for text in out]


def remove_frame(text: str) -> str:
    """A generated page without what `index` writes into it."""
    return re.sub(r"(?s)(<!-- spry:(\w+) -->).*?(<!-- /spry:\2 -->)", r"\1\3", text.replace("\r\n", "\n")).strip()


def remove_outside(project: Project, path: str, manifest: dict, stock: dict) -> str | None:
    """What the project made of a file outside spry/; None when it is as set-up writes it."""
    text = read(os.path.join(project.root, path)).replace("\r\n", "\n")
    if path == ".github/CODEOWNERS":
        return None if text.strip() == codeowners(Project(project.root, load=False)).strip() else "holds owners `team.review` does not"
    return None if text.strip() in remove_templates(project, REMOVE_OUTSIDE[path], manifest, stock) else "filled in or changed since set-up"


def remove_find(project: Project) -> Leaving:
    """Every file spry put in the project, by what becomes of it. Reads only what git tracks."""
    root, out = project.root, Leaving([], [], [], [], [], [], [])
    manifest, conf = overlay_manifest(root), project.config.get("tool") or {}
    beside = remove_plugin(project)
    stock = {rel: overlay_text_hash(read(os.path.join(beside, rel))) for rel in overlay_rel_files(beside)} if beside else {}
    shipped = {h for h in (conf.get("patched"), conf.get("stock")) if h} | ({tool_hash(tool_text(os.path.abspath(__file__)))} if beside else set())
    agents = os.path.join(root, "AGENTS.md")
    listed = set(re.findall(r"→ `(spry/skills/[\w-]+\.md)`", read(agents))) if os.path.isfile(native(agents)) else set()
    out.record = [p for p in REMOVE_RECORD if remove_tracked(project, p)]
    for path in remove_tracked(project, "spry"):
        why, known = None, True
        if path.startswith(tuple(p + "/" for p in REMOVE_RECORD)):
            continue
        if path.startswith("spry/process/"):
            why = remove_process(project, path, manifest, stock)
        elif path == "spry/tool/spry.py":
            why = None if tool_hash(tool_text(os.path.join(root, path))) in shipped else \
                "edited, and not saved as a patch" if conf.get("patched") else "no record of what spry wrote, and not this release's"
        elif path.startswith("spry/tool/patches/"):
            why = "a change to the tool this project made" + remove_why(os.path.join(root, path))
        elif path in REMOVE_FILLED:
            out.filled.append((path, REMOVE_FILLED[path]))
            continue
        elif path in REMOVE_PAGES:
            if remove_frame(read(os.path.join(root, path))) not in map(remove_frame, remove_templates(project, (REMOVE_PAGES[path],), manifest, stock)):
                out.filled.append((path, "its generated list, and words around it that are not the template's"))
                continue
        else:
            known = path in listed   # `install` writes these anew each time; any other file there is the project's
        if not known:
            out.others.append(path)
        elif why:
            out.changed.append((path, why))
        else:
            out.gone.append(path)
    for path in remove_tracked(project, ".github/CODEOWNERS", *REMOVE_OUTSIDE):
        why = remove_outside(project, path, manifest, stock)
        if why is None:
            out.gone.append(path)
        elif "spry" in read(os.path.join(root, path)):   # one that never names spry was never spry's
            out.changed.append((path, why))
    prefix = git(root, "rev-parse", "--show-prefix").stdout.strip()   # a project in a folder of a larger repository
    top = git(root, "rev-parse", "--show-toplevel").stdout.strip() or root
    going = {prefix + p for p in out.gone}
    done = git(top, "grep", "-I", "-n", "-z", "-E", r"spry/|spry\.py", "--", ".", f":(exclude){prefix}spry")
    documents: dict = {}
    for row in done.stdout.split("\n"):
        path, _, rest = row.partition("\0")
        number, _, line = rest.partition("\0")
        if not number.isdigit() or path in going or not REMOVE_READS.search(line):
            continue
        if path.endswith((".md", ".mdx")) or REMOVE_COMMENT.match(line):
            documents[path] = documents.get(path, 0) + 1
        else:
            out.breaks.append((path, int(number), line.strip()[:160]))
    out.documents = sorted(documents.items())
    return out


def remove_why(path: str) -> str:
    m = re.search(r"(?m)^#?\s*Why:\s*(.+)$", read(path))
    return f": {m.group(1).strip()[:120]}" if m else ""


def remove_required(project: Project) -> str:
    """What GitHub asks of a pull request that spry's files produce; "" when it asks nothing of the kind."""
    main = trunk(project)

    def ask(path):
        """What GitHub answers; {} where it says there is none, None where it does not say."""
        done = gh_run(project, "api", f"repos/{{owner}}/{{repo}}/{path}")
        if done.returncode != 0:   # a 404's body is JSON too, and it is what someone who may not see gets
            return {} if "Branch not protected" in (done.stdout or "") + (done.stderr or "") else None
        try:
            return json.loads(done.stdout)
        except ValueError:
            return None
    found, old = ask(f"rules/branches/{main}"), ask(f"branches/{main}/protection/required_status_checks")
    unsure = f"GitHub does not say every check `{main}` requires: see the repository's Settings, Rules and Branches, for one spry made (`{GATE_STATUS}`)" \
        if found is None or old is None else ""
    names = [c.get("context") for r in found or [] if isinstance(r, dict) and r.get("type") == "required_status_checks"
             for c in (r.get("parameters") or {}).get("required_status_checks") or []] if isinstance(found, list) else []
    names += (old or {}).get("contexts") or [] if isinstance(old, dict) else []
    names = sorted({str(n) for n in names if n})
    return (f"`{main}` requires these checks: {', '.join(names)}. Lift each one that spry made (`{GATE_STATUS}`, or a job of "
            "`spry.yml`) before the merge, or no later pull request can merge" + (f". {unsure}" if unsure else "")) if names else unsure


def remove_grouped(paths: list) -> list:
    """`spry/process/ (31 files)` for a folder, a path alone for the rest."""
    out: dict = {}
    for path in paths:
        parts = path.split("/")
        key = "/".join(parts[:2]) + "/" if parts[0] == "spry" and len(parts) > 2 else path
        out[key] = out.get(key, 0) + 1
    return [f"{k} ({n} file{'s' if n != 1 else ''})" if k.endswith("/") else k for k, n in out.items()]


def remove_said(project: Project, found: Leaving) -> list:
    out = [f"## Deleted on your yes, on a branch: {len(found.gone)} files, as spry wrote them"] + [f"- {p}" for p in remove_grouped(found.gone)]
    if found.filled:
        out += ["", "## Deleted too, though they hold this project's words"] + [f"- {p}: {what}" for p, what in found.filled]
    if found.changed:
        out += ["", f"## Changed here, so kept unless you name them: {len(found.changed)}"] + [f"- {p}: {why}" for p, why in found.changed]
    out += ["", "## Kept where it is, the project's record"] + [f"- {p}/ ({len(remove_tracked(project, p))} files)" for p in found.record]
    out += [f"- {p}" for p in remove_grouped(found.others)] + ["- criteria IDs in test names, and `.spry/` in this clone"]
    if found.breaks:
        files = list(dict.fromkeys(p for p, _n, _l in found.breaks))
        out += ["", f"## Would break or point at nothing: {len(found.breaks)} lines in {len(files)} files outside `spry/`"]
        out += [f"- {p}:{n}: {line}" for p, n, line in found.breaks[:60]]
        out += [f"- … and {len(found.breaks) - 60} more"] if len(found.breaks) > 60 else []
    if found.documents:
        out += ["", "## Only mentioned, in a document or a comment"] + [f"- {p} ({n})" for p, n in found.documents]
    out += ["", "## Not in the files", "- this clone's git hooks and status line go too, for every worktree of it"]
    here, main = current_branch(project), trunk(project)
    if here != main:
        out.append(f"- this list reads `{here or 'HEAD'}`; the deletion works on `{main}`, and what differs there is judged there")
    required = remove_required(project)
    out += [f"- {required}"] if required else []
    live = [i.id for i in project.of_type("slice") if i.state == "open"]
    if live:
        out.append(f"- slices still open, whose branches will conflict with this: {', '.join(live)}")
    out += ["- the `spry:` labels on GitHub stay: `gh label list --search spry:`, then `gh label delete <name>`",
            "- each other clone keeps its git hooks and status line: `hooks --remove` and `statusline --remove` there, before it pulls this. "
            "The hooks do nothing without the tool; the status line shows nothing",
            "- the plugin itself: `/plugin` in Claude Code"]
    return out


def remove_do(project: Project, also: list, say) -> int:
    """Delete, on `remove-spry`, cut from the main branch. Staged, not committed: the files that ran the tool are edited first."""
    if os.environ.get(RUN_ENV):
        raise SystemExit("this session was started with nobody at the keyboard: removing spry is the person's")
    state = quick_state(project)
    if quick_running(state) or quick_alive(state.get("session")):
        raise SystemExit("a build, or a session of one, is running here — `build --stop` first")
    top = git(project.root, "rev-parse", "--show-toplevel").stdout.strip()
    if not top:
        raise SystemExit("not a git repository, so nothing deleted here could come back")
    dirty = [row[3:] for row in git(top, "status", "--porcelain", "--untracked-files=all").stdout.split("\n") if row]
    if dirty:   # anywhere in the repository, not only in a project's folder of it
        raise SystemExit("the tree has uncommitted changes: commit or stash them first — " + ", ".join(dirty[:5]))
    main = trunk(project)
    git(project.root, "fetch", "-q", REMOTE)
    if git(project.root, "rev-parse", "-q", "--verify", f"refs/heads/{REMOVE_BRANCH}").returncode == 0:
        raise SystemExit(f"`{REMOVE_BRANCH}` exists already: merge it, or delete it to start again")
    start = next((ref for ref in (f"{REMOTE}/{main}", main) if git(project.root, "rev-parse", "-q", "--verify", ref).returncode == 0), None)
    if start is None:
        raise SystemExit(f"no `{main}` branch here — `main_branch` in the config names another")
    if start != main and git(project.root, "rev-list", "--count", f"{start}..{main}").stdout.strip() not in ("", "0"):
        raise SystemExit(f"`{main}` has commits {REMOTE} does not: push them first, so nothing is judged by an older copy")
    here = current_branch(project)
    here = git(project.root, "rev-parse", "HEAD").stdout.strip() if here in ("", "HEAD") else here
    paths: list = []
    try:
        quick_git(project, "checkout", "-q", "--no-track", "-b", REMOVE_BRANCH, start)
        project = Project(project.root)
        found = remove_find(project)   # as the main branch has it, not as the branch before had
        named, wrong = [], []
        for given in also:
            path = posixpath.normpath(given.replace(os.sep, "/"))
            mine = [p for p in remove_tracked(project, "spry") + [c for c, _why in found.changed] if p == path or p.startswith(path + "/")]
            named += mine
            wrong += [] if mine else [given]
        if wrong:
            raise SystemExit("not among what this can delete: " + ", ".join(wrong))
        paths = sorted(set(found.gone) | {p for p, _what in found.filled} | set(named))
        if not paths:
            raise SystemExit("nothing of spry's is on the main branch")
        for i in range(0, len(paths), 200):
            quick_git(project, "--literal-pathspecs", "rm", "-q", "--", *paths[i:i + 200])
    except BaseException:   # a Ctrl-C too; only what this deleted is put back, never a reset of the whole tree
        os.makedirs(native(project.root), exist_ok=True)
        for i in range(0, len(paths), 200):
            git(project.root, "--literal-pathspecs", "restore", "--staged", "--worktree", "--source=HEAD", "--", *paths[i:i + 200])
        git(project.root, "checkout", "-q", here)
        git(project.root, "branch", "-q", "-D", REMOVE_BRANCH)
        raise
    for take in (lambda: hooks(project, remove=True), lambda: statusline_install(project, remove=True)):   # last: a branch dropped above needs them
        try:
            for line in take():
                say(f"– {line}")
        except (OSError, SystemExit) as wrong:
            say(f"! not taken out: {wrong}")
    say(f"✓ {len(paths)} files deleted on `{REMOVE_BRANCH}`, not committed yet; `{main}` is as it was")
    left = [p for p, _why in found.changed if p not in paths]
    if left:
        say("– kept, as changed here: " + ", ".join(left))
    for path, number, line in found.breaks:
        say(f"! {path}:{number}: {line}")
    say("next: mend the lines above, AGENTS.md and CLAUDE.md, run the project's own checks, then commit all of it once")
    return 0


def args_remove(p):
    p.add_argument("--yes", action="store_true", help="on the person's yes: delete what is spry's alone, on the branch `remove-spry`")
    p.add_argument("--also", action="append", default=[], metavar="PATH", help="with --yes: a file or folder kept otherwise, which the person named")


def cmd_remove(project, args) -> int:
    if args.also and not args.yes:
        raise SystemExit("--also names what `--yes` deletes too: nothing is deleted without it")
    if args.yes:
        return remove_do(project, args.also, print)
    print("\n".join(remove_said(project, remove_find(project))))
    return 0


command("remove", "what spry put in this project; with --yes, take it out on a branch of its own", args_remove, cmd_remove)
