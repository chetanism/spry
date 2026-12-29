# module: trial.py
# ---------------------------------------------------------------- trial: spry on a project that has not adopted it (§30)

# Everything a trial writes for itself is under `.spry-trial/`, which ignores itself, so one person tries spry and the
# team's repository never shows it. The tool and the rules run from the plugin: nothing is vendored.

TRIAL_DIR = ".spry-trial"
TRIAL_CHECKS = {   # in the order the page asks them: what each adds, in the words the report card uses
    "plan": "a short plan you approve before any code",
    "follow": "your project's own style: the nearest similar file, and the conventions learned so far",
    "tests": "a test for each change, written like yours",
    "review": "a second agent reads the diff before you do"}
TRIAL_NEXT = ("review", "tests", "plan", "follow")   # which check to suggest first, when several are off
TRIAL_CARD_EVERY = 3
TRIAL_NEVER = ("spry/plan", "spry/process", "spry/knowledge", "spry/tool", "spry/spry.config.json")   # what an adopted project has


def trial_trees(start: str) -> list:
    """[the working tree `start` is in, then the main checkout when that tree is a linked worktree]; [] outside git.
    Read from `.git` itself, never by running git: the session hook asks this in every project."""
    here = os.path.abspath(start)
    while not os.path.lexists(native(os.path.join(here, ".git"))):
        parent = os.path.dirname(here)
        if parent == here:
            return []
        here = parent
    dot = os.path.join(here, ".git")
    if os.path.isdir(native(dot)):
        return [here]
    try:   # a linked worktree's `.git` names its folder in the main one, whose `commondir` leads back; a submodule has none
        folder = os.path.normpath(os.path.join(here, trial_text(dot).split("gitdir:", 1)[1].strip()))
        common = os.path.normpath(os.path.join(folder, trial_text(os.path.join(folder, "commondir")).strip()))
    except (OSError, IndexError):
        return [here]
    return [here] + ([os.path.dirname(common)] if os.path.basename(common) == ".git" else [])


def find_trial(start: str) -> tuple | None:
    """(where the trial's folder is, the working tree this session changes); None with no trial. A worktree
    shares the main checkout's trial, and another repository inside the project never does."""
    trees = trial_trees(start)
    home = next((t for t in trees if os.path.isfile(native(os.path.join(t, TRIAL_DIR, "config.json")))), None)
    return (home, trees[0]) if home else None


def trial_text(path: str) -> str:
    """A file of the trial's, whatever wrote it: PowerShell saves UTF-16, and a bad byte never stops a trial."""
    with open(native(path), "rb") as handle:
        raw = handle.read()
    text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace")
    return text.replace("\r\n", "\n")


def trial_path(root: str, *parts: str) -> str:
    return os.path.join(root, TRIAL_DIR, *parts)


def trial_write(root: str, name: str, text: str, mode: str = "w") -> None:
    with open(native(trial_path(root, name)), mode, encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def trial_config(root: str) -> dict:
    try:
        config = json.loads(trial_text(trial_path(root, "config.json")))
        assert isinstance(config, dict) and isinstance(config.get("checks", {}), dict)
    except (OSError, ValueError, AssertionError):
        raise SystemExit(f"{TRIAL_DIR}/config.json cannot be read: mend it, or take the trial out with `trial remove`") from None
    return config


def trial_on(config: dict) -> list:
    return [name for name in TRIAL_CHECKS if config.get("checks", {}).get(name, True)]


def trial_rules() -> str:
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "process", "trial.md")


def trial_session(root: str) -> dict | None:
    """The one line a trial adds to a session: that it is one, what is on, and where the rules are. All off, none."""
    on = trial_on(trial_config(root))
    if not on:
        return None
    text = (f"spry is on trial here, checks on: {', '.join(on)}. Before you change code, read *A change* in "
            f"`{trial_rules()}`; a question or a look around needs none of it.")
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}


def trial_paths(tree: str, paths: list) -> list:
    """Paths as a glob matches them: from the working tree's root, with `/`. One is read from the current folder,
    or from the root when it is not there."""
    out, real = [], os.path.realpath(tree)
    for path in paths:
        full = os.path.abspath(path)
        full = os.path.join(os.path.realpath(os.path.dirname(full)), os.path.basename(full))   # through a link to the project
        inside = os.path.normcase(full + os.sep).startswith(os.path.normcase(real.rstrip(os.sep) + os.sep))
        if not os.path.isabs(path) and not os.path.lexists(native(full)):
            inside = False
        out.append((os.path.relpath(full, real) if inside else os.path.normpath(path)).replace("\\", "/"))
    return out


def trial_pages(root: str) -> list:
    """[(file name, globs or None, text without its front matter)] of the conventions learned so far."""
    folder, out = trial_path(root, "conventions"), []
    for name in sorted(os.listdir(native(folder))) if os.path.isdir(native(folder)) else []:
        if name.endswith(".md"):
            text = trial_text(os.path.join(folder, name))
            fm, start, _ = parse_front_matter(text)
            out.append((name, applies_to(fm or {}), "\n".join(text.split("\n")[start:]).strip()))
    return out


def trial_init(start: str, on: list, off: list, test: str | None) -> list:
    trees = trial_trees(start)
    if not trees:
        raise SystemExit("not a git repository: a trial needs one to see what a change touched (`git init`)")
    found = find_trial(start)
    root = found[0] if found else trees[-1]   # the main checkout's, so every worktree shares it
    if any(os.path.isfile(native(os.path.join(t, "spry", "spry.config.json"))) for t in trees):
        raise SystemExit("this project has spry already: a trial is for one that does not (/spry:status)")
    folder = trial_path(root)
    if os.path.islink(folder):
        raise SystemExit(f"{TRIAL_DIR} is a link to somewhere else: a trial writes only in this project")
    if git(root, "ls-files", "--", TRIAL_DIR).stdout.strip():
        raise SystemExit(f"{TRIAL_DIR}/ holds files this project's git tracks: a trial would change them")
    if not found and os.path.isdir(native(folder)) and os.listdir(native(folder)):
        raise SystemExit(f"{TRIAL_DIR}/ is here already and is no trial's: move it first, nothing in it was touched")
    both = sorted(set(on) & set(off))
    if both:
        raise SystemExit(f"--on and --off both name {', '.join(both)}")
    old = trial_config(root) if os.path.isfile(native(trial_path(root, "config.json"))) else {}
    checks = {name: name in on or name not in off and old.get("checks", {}).get(name, True) for name in TRIAL_CHECKS}
    os.makedirs(native(trial_path(root, "conventions")), exist_ok=True)
    os.makedirs(native(trial_path(root, "plans")), exist_ok=True)
    trial_write(root, ".gitignore", "*\n")   # first: from here on git sees nothing of it
    trial_write(root, "config.json", json.dumps({
        "spry": VERSION, "started": old.get("started") or date.today().isoformat(), "checks": checks,
        "test": test if test is not None else old.get("test", "")}, indent=2) + "\n")
    return trial_card(root)


def trial_brief(root: str, tree: str, paths: list, also: bool) -> list:
    """What to know before changing these files. It starts the change's clock, unless it is `--also` one more look."""
    config, paths = trial_config(root), trial_paths(tree, paths)
    on = trial_on(config)
    if not also or not os.path.isfile(native(trial_path(root, "open"))):
        trial_write(root, "open", f"{time.time():.0f}\n")
    out = [f"checks on: {', '.join(on) or 'none'} · tests run with: {config.get('test') or 'not known, ask'}"]
    if "follow" in on:
        pages = [p for p in trial_pages(root) if p[1] is None or any(glob_regex(g).match(f) for g in p[1] for f in paths)]
        out += [f"\n--- {TRIAL_DIR}/conventions/{name}\n{text}" for name, _, text in pages]
        if not pages:
            out.append("no convention learned for these files yet: the nearest similar file is the guide")
    return out


def trial_new(tree: str, path: str) -> str:
    """The diff of one file git does not track yet, or a line that says why there is none to show."""
    shown = git(tree, "diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-index", "--", "/dev/null", path).stdout
    if shown.strip():
        return shown
    full = os.path.join(tree, path)
    what = (f"a link to {os.readlink(full)}" if os.path.islink(full.rstrip("/")) else
            "a git repository of its own" if path.endswith("/") else "git shows nothing of it")
    return f"! new, not shown: {path} ({what})\n"


def trial_review(tree: str, base: str, paths: list) -> list:
    """All a reviewer needs, in one call: what to check, then the diff, with files git does not track yet. What it
    leaves out is named: a path with nothing to show, and what else changed."""
    here, rules = argparse.Namespace(spry=os.path.join(tree, TRIAL_DIR)), []
    for name, wanted in (("trial", ["For the reviewer"]), ("reviewing", ["Break it"])):
        rules.append(proc(here, name, wanted, opening=False).rstrip("\n"))
    if base == "HEAD" and git(tree, "rev-parse", "--verify", "-q", "HEAD").returncode != 0:
        base = git(tree, "hash-object", "-t", "tree", "--stdin", input="").stdout.strip()   # nothing committed yet: all of it is new
    plain = ("diff", "--no-ext-diff", "--no-textconv", "--no-color", "--ignore-submodules=none")
    names = git(tree, *plain, "--name-only", "--no-renames", "--no-relative", "-z", base)
    if names.returncode != 0:
        raise SystemExit(f"git diff {base}: {names.stderr.strip()}")
    changed = [p for p in names.stdout.split("\0") if p]
    new = [p for p in git(tree, "ls-files", "--others", "--exclude-standard", "-z").stdout.split("\0") if p]
    if not changed and not new:
        raise SystemExit(f"nothing changed against {base}: name the commit before the change with --base")
    paths = trial_paths(tree, paths)
    under = lambda path, name: name == "." or path.rstrip("/") == name.rstrip("/") or path.startswith(name.rstrip("/") + "/")
    asked = lambda path: not paths or any(under(path, name) for name in paths)
    notes = []
    for name in paths:
        if not any(under(path, name) for path in changed + new):
            ignored = git(tree, "check-ignore", "-q", "--", name).returncode == 0
            notes.append(f"! named, not in the diff: {name} " + ("(git ignores it: open the file)" if ignored else "(nothing changed there: is the path right?)"))
    rest = [path for path in changed + new if not asked(path)]
    if rest:
        notes.append(f"! changed too, not shown: {', '.join(rest[:20])}" + (f" and {len(rest) - 20} more" if len(rest) > 20 else ""))
    text = git(tree, "--literal-pathspecs", *plain, base, "--", *paths).stdout + "".join(trial_new(tree, path) for path in new if asked(path))
    return rules + ["## The diff\n"] + notes + [text.rstrip("\n")]


def trial_log(root: str) -> list:
    path, out = trial_path(root, "log"), []
    for line in trial_text(path).split("\n") if os.path.isfile(native(path)) else []:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


def trial_done(root: str, tree: str, args) -> list:
    if args.fixed > args.found:
        raise SystemExit(f"--fixed {args.fixed} is more than --found {args.found}")
    row = {"title": args.title, "at": time.strftime("%Y-%m-%d %H:%M"), "tests": args.tests,
           "found": args.found, "fixed": args.fixed}
    opened = trial_path(root, "open")
    if os.path.isfile(native(opened)):
        try:
            row["minutes"] = max(1, round((time.time() - float(trial_text(opened))) / 60))
        except (ValueError, OverflowError):
            pass
        os.remove(native(opened))
    log = trial_path(root, "log")
    cut = os.path.isfile(native(log)) and not trial_text(log).endswith("\n") and os.path.getsize(native(log)) > 0
    trial_write(root, "log", ("\n" if cut else "") + json.dumps(row) + "\n", "a")
    count = len(trial_log(root))
    out = [f"change {count} noted: {args.title}"]
    strays = [p for p in git(tree, "ls-files", "--others", "--exclude-standard", "-z", "--", *TRIAL_NEVER).stdout.split("\0") if p]
    if strays:
        out.append(f"! new, and named as spry's own files: {', '.join(strays[:5])}. Written for the trial? They belong in {TRIAL_DIR}/. The project's own? Leave them.")
    if count % TRIAL_CARD_EVERY == 0:
        out += [""] + trial_card(root)
    return out


def trial_card(root: str) -> list:
    """What the trial has done so far, one suggestion, and the way out. Numbers from its own log, none guessed."""
    config, rows = trial_config(root), trial_log(root)
    on, total = trial_on(config), lambda key: sum(r[key] for r in rows if isinstance(r.get(key), int))
    out = ["Your spry trial", ""]
    out += [f"  {'✓' if name in on else '·'} {what}{'' if name in on else ' (off)'}" for name, what in TRIAL_CHECKS.items()]
    if rows:
        minutes = [r["minutes"] for r in rows if isinstance(r.get("minutes"), int)]
        out += ["", f"  Changes: {len(rows)} · tests added: {total('tests')} · found by the review: {total('found')}, fixed: "
                    f"{total('fixed')} · areas learned: {len(trial_pages(root))}"]
        if minutes:
            out.append(f"  Minutes a change, start to finish, your own reading included: about {pace_median(minutes):.0f}")
    else:
        out += ["", "  Each check uses more of your Claude plan than plain Claude does. We have not measured how much."]
    off = [name for name in TRIAL_NEXT if name not in on]
    if off:
        out += ["", f"  Try next: {TRIAL_CHECKS[off[0]]}. Say \"turn on {off[0]}\"."]
    elif len(rows) >= TRIAL_CARD_EVERY:
        out += ["", "  Next: /spry:adopt keeps what the trial learned, and adds a plan your whole team can see."]
    return out + ["", f"  To leave: /spry:remove. All of it is in {TRIAL_DIR}/, which git does not see."]


def trial_remove(start: str, yes: bool) -> list:
    """The folder, listed or deleted. One that lost its config is still a trial's while its `.gitignore` is spry's."""
    folder = next((f for f in (trial_path(t) for t in trial_trees(start)) if os.path.lexists(f)), None)
    if not folder:
        raise SystemExit(f"no trial here: no {TRIAL_DIR}/")
    if os.path.islink(folder):
        raise SystemExit(f"{TRIAL_DIR} is a link, which no trial makes: nothing was deleted")
    ours, ignore = os.path.isfile(native(os.path.join(folder, "config.json"))), os.path.join(folder, ".gitignore")
    if not ours and not (os.path.isfile(native(ignore)) and trial_text(ignore) == "*\n"):
        raise SystemExit(f"{TRIAL_DIR}/ is no trial's: nothing was deleted")
    files = sorted(os.path.relpath(os.path.join(d, f), native(folder)).replace("\\", "/") for d, _, names in os.walk(native(folder)) for f in names)
    if not yes:
        return [f"The trial is one folder, {TRIAL_DIR}/, with {len(files)} files:"] + [f"- {f}" for f in files] + [
            "The code and tests written during it are yours and stay. `trial remove --yes` deletes the folder."]
    tracked = git(os.path.dirname(folder), "ls-files", "--", TRIAL_DIR).stdout.strip()
    shutil.rmtree(native(folder))
    return [f"deleted {TRIAL_DIR}/ ({len(files)} files)"] + (
        ["! some of it had been committed: commit its deletion too"] if tracked else [])


def trial_count(text: str) -> int:
    if not text.isdigit():
        raise argparse.ArgumentTypeError(f"{text} is no count")
    return int(text)


def args_trial(p):
    sub = p.add_subparsers(dest="action", required=True, metavar="<action>")
    q = sub.add_parser("init", help="start a trial here, or change which checks are on")
    q.add_argument("--on", action="append", default=[], choices=list(TRIAL_CHECKS), help="turn a check on")
    q.add_argument("--off", action="append", default=[], choices=list(TRIAL_CHECKS), help="turn a check off (all four start on)")
    q.add_argument("--test", metavar="COMMAND", help="the command that runs this project's tests")
    q = sub.add_parser("brief", help="before a change: the checks on, and the conventions of the files it will touch")
    q.add_argument("paths", nargs="+", metavar="PATH")
    q.add_argument("--also", action="store_true", help="more files for the change already started")
    q = sub.add_parser("review", help="for the reviewer: what to check, and the diff with new files in it")
    q.add_argument("paths", nargs="*", metavar="PATH", help="only these (default: everything changed)")
    q.add_argument("--base", default="HEAD", metavar="COMMIT", help="the commit before the change (default: HEAD, nothing committed yet)")
    q = sub.add_parser("done", help="after a change: note it for the report card")
    q.add_argument("title")
    q.add_argument("--tests", type=trial_count, default=0, metavar="N", help="tests added")
    q.add_argument("--found", type=trial_count, default=0, metavar="N", help="what the review found and held")
    q.add_argument("--fixed", type=trial_count, default=0, metavar="N", help="how many of those were fixed")
    sub.add_parser("card", help="the report card")
    q = sub.add_parser("remove", help="what the trial holds; with --yes, delete it")
    q.add_argument("--yes", action="store_true", help="on the person's yes: delete the folder")


def cmd_trial(_project, args) -> int:
    start = args.root or os.getcwd()
    if args.action == "init":
        out = trial_init(start, args.on, args.off, args.test)
    elif args.action == "remove":
        out = trial_remove(start, args.yes)
    else:
        found = find_trial(start)
        if not found:
            print(f"no trial here: no {TRIAL_DIR}/config.json in this repository (/spry:try starts one)", file=sys.stderr)
            return 2
        home, tree = found
        out = (trial_brief(home, tree, args.paths, args.also) if args.action == "brief" else
               trial_review(tree, args.base, args.paths) if args.action == "review" else
               trial_done(home, tree, args) if args.action == "done" else trial_card(home))
    print("\n".join(out))
    return 0


command("trial", "spry on a project that has not adopted it: start, brief, review and note a change, leave", args_trial, cmd_trial, needs="none")
