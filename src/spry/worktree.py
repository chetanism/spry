# ---------------------------------------------------------------- worktrees and progress (§24)

# A person running several agent sessions gives each its own git worktree. `worktrees` in the config
# says where they live and how one is set up; spry knows nothing of what the project isolates in it
# (a database, ports, an `.env`) — the project's `worktrees.setup` does that. Claims and the progress
# log live in the main checkout's `.spry/`, so every worktree of one clone reads and writes the same.

WORKTREE_DEFAULTS = defaults("worktrees", "dir", "home_branch", "max", "setup", "share", "stale_after")
SESSION_ENV = ("SPRY_SESSION", "CLAUDE_CODE_SESSION_ID")
AGENT_PID_ENV = ("SPRY_SESSION_PID", "CLAUDE_PID")
AGENT_PROCESS = re.compile(r"(?:^|[/\\\s])(?:claude(?:\.exe)?|claude-code)(?:\s|$)|@anthropic-ai[/\\]claude-code", re.I)
SLOT_PREFIX = "spry-falsify-"


def worktrees_config(project: Project) -> dict | None:
    """`worktrees` with its defaults, or None when the project has no such block."""
    given = project.config.get("worktrees")
    if given is None:
        return None
    if not isinstance(given, dict):
        raise SystemExit("spry.config.json: worktrees is an object — {\"dir\": …, \"max\": …, \"setup\": …}")
    conf = {**WORKTREE_DEFAULTS, **given}
    try:
        conf["max"], conf["stale_after"] = int(conf["max"]), float(conf["stale_after"])
    except (TypeError, ValueError):
        raise SystemExit("spry.config.json: worktrees.max is a number of worktrees, worktrees.stale_after a number of hours")
    if conf["max"] < 1 or conf["stale_after"] <= 0:
        raise SystemExit("spry.config.json: worktrees.max is at least 1 and worktrees.stale_after above 0")
    if not isinstance(conf["share"], list) or not all(isinstance(s, str) for s in conf["share"]):
        raise SystemExit("spry.config.json: worktrees.share is a list of paths")
    if not isinstance(conf["home_branch"], str) or not re.search(r"\{(?:index|name)\}", conf["home_branch"]):
        raise SystemExit("spry.config.json: worktrees.home_branch names each worktree's branch: `alt{index}` or `{name}`")
    return conf


def spry_home(project: Project, *parts: str) -> str:
    """A path under the main checkout's `.spry/` — one for every worktree of this clone."""
    return os.path.join(pace_root(project), ".spry", *parts)


def tree_top(root: str) -> str:
    done = git(root, "rev-parse", "--show-toplevel")
    return os.path.realpath(done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else root)


def pid_alive(pid) -> bool:
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if WINDOWS:
        import ctypes
        kernel = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = ctypes.c_ulong()
        try:
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def agent_pid() -> int:
    """The process a claim lives as long as: `SPRY_SESSION_PID`, else the agent's (`CLAUDE_PID`, or its process
    found among this one's ancestors), else the parent — the shell a person typed the command in."""
    for name in AGENT_PID_ENV:
        given = os.environ.get(name, "")
        if given.isdigit():
            return int(given)
    if not WINDOWS:
        pid = os.getppid()
        for _ in range(12):
            if pid <= 1:
                break
            try:
                done = subprocess.run(["ps", "-o", "ppid=,args=", "-p", str(pid)], capture_output=True, text=True, timeout=5)
            except (OSError, subprocess.SubprocessError):
                break
            parent, _, args = done.stdout.strip().partition(" ")
            if done.returncode != 0 or not parent.strip().isdigit():
                break
            if AGENT_PROCESS.search(args.strip()):
                return pid
            pid = int(parent.strip())
    return os.getppid()


def session_id(project: Project, pid: int) -> str:
    """The agent session's id: from the environment, else the one the session-start hook noted for its process."""
    for name in SESSION_ENV:
        if os.environ.get(name):
            return os.environ[name]
    try:
        return str(json.loads(read(spry_home(project, "worktrees", "sessions", f"{pid}.json"))).get("session") or "")
    except (OSError, ValueError, AttributeError):
        return ""


@contextlib.contextmanager
def file_lock(path: str, wait: float = 30.0):
    """Hold `path` locked for the body; two sessions writing one claim cannot both win."""
    os.makedirs(native(os.path.dirname(path)), exist_ok=True)
    handle = open(native(path), "a+")
    started = time.time()
    try:
        while not lock_try(handle):
            if time.time() - started > wait:
                raise SystemExit(f"{path} stayed locked for {int(wait)}s — another spry command is stuck; try again")
            time.sleep(0.05)
        yield
    finally:
        handle.close()


def write_json(path: str, data: dict) -> None:
    os.makedirs(native(os.path.dirname(path)), exist_ok=True)
    temporary = path + f".{os.getpid()}.tmp"
    write(temporary, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    os.replace(native(temporary), native(path))


def worktree_records(project: Project) -> dict:
    """{name: record} from `.spry/worktrees/<name>.json`: index, path, home branch, and the claim if any."""
    folder, out = spry_home(project, "worktrees"), {}
    if not os.path.isdir(native(folder)):
        return out
    for name in sorted(os.listdir(native(folder)), key=natural_key):
        if name.endswith(".json"):
            try:
                record = json.loads(read(os.path.join(folder, name)))
            except (OSError, ValueError):
                continue
            if isinstance(record, dict) and record.get("name") == name[:-5]:
                out[record["name"]] = record
    return out


def record_path(project: Project, name: str) -> str:
    return spry_home(project, "worktrees", f"{name}.json")


def slot_parent(path: str) -> bool:
    """A falsify slot: a worktree under a `spry-falsify-…` folder, kept or made for one run."""
    return os.path.basename(os.path.dirname(os.path.realpath(path))).startswith(SLOT_PREFIX)


def git_worktrees(project: Project) -> list:
    """[{path, branch, head, main, slot}] from `git worktree list`, the main checkout first."""
    done = git(project.root, "worktree", "list", "--porcelain")
    out = []
    for block in done.stdout.strip().split("\n\n") if done.returncode == 0 else []:
        fields = {}
        for line in block.split("\n"):
            key, _, value = line.partition(" ")
            fields[key] = value
        if "worktree" not in fields:
            continue
        branch = fields.get("branch", "")
        out.append({"path": os.path.realpath(fields["worktree"]), "head": fields.get("HEAD", ""),
                    "branch": branch[len("refs/heads/"):] if branch.startswith("refs/heads/") else "",
                    "main": not out, "slot": bool(out) and slot_parent(fields["worktree"]),
                    "prunable": "prunable" in fields})
    return out


def claim_state(record: dict | None, conf: dict) -> str:
    """free | live | stale for a worktree's claim."""
    held = (record or {}).get("claim")
    if not held:
        return "free"
    if not pid_alive(held.get("pid")) or time.time() - float(held.get("at") or 0) > conf["stale_after"] * 3600:
        return "stale"
    return "live"


def worktree_rows(project: Project, conf: dict) -> list:
    """Every worktree a person works in: the main checkout, each git worktree that is not a falsify slot,
    and each record whose worktree is gone — with its record."""
    records, rows, seen = worktree_records(project), [], set()
    home = os.path.realpath(os.path.join(pace_root(project), conf["dir"]))
    by_path = {os.path.realpath(r.get("path") or ""): r for r in records.values()}
    for tree in git_worktrees(project):
        if tree["slot"]:
            continue
        record = by_path.get(tree["path"])
        name = "main" if tree["main"] else (record or {}).get("name") or os.path.basename(tree["path"])
        if record:
            seen.add(record["name"])
        rows.append({**tree, "name": name, "record": record, "under_dir": os.path.dirname(tree["path"]) == home})
    for name, record in records.items():
        if name not in seen:
            rows.append({"path": os.path.realpath(record.get("path") or ""), "branch": "", "head": "", "main": False,
                         "slot": False, "prunable": True, "name": name, "record": record, "gone": True,
                         "under_dir": True})
    return rows


def free_index(rows: list, conf: dict, wanted: int | None = None) -> int | None:
    taken = {r["record"].get("index") for r in rows if r.get("record")}
    if wanted and wanted not in taken:
        return wanted
    return next((i for i in range(1, conf["max"] + 1) if i not in taken), None)


def find_worktree(rows: list, given: str) -> dict | None:
    for row in rows:
        if row["name"] == given or (given.isdigit() and (row.get("record") or {}).get("index") == int(given)):
            return row
    return None


def here_row(project: Project, rows: list) -> dict | None:
    top = tree_top(project.root)
    return next((r for r in rows if r["path"] == top), None)


def home_branch(conf: dict, name: str, index: int) -> str:
    return conf["home_branch"].replace("{index}", str(index)).replace("{name}", name)


def main_ref(project: Project, fetch: bool = True) -> str:
    """The main branch's head: `origin/<main>` after a fetch when there is a remote, else the local branch."""
    main = trunk(project)
    if fetch and git(project.root, "remote", "get-url", REMOTE).returncode == 0:
        git(project.root, "fetch", "-q", REMOTE, main)
    remote = f"{REMOTE}/{main}"
    if git(project.root, "rev-parse", "--verify", "--quiet", f"{remote}^{{commit}}").returncode == 0:
        return remote
    return main


def worktree_env(project: Project) -> dict:
    """`SPRY_WORKTREE` and `SPRY_WORKTREE_NAME` of the tree a command runs in: 0 and `main` in the main
    checkout, so a slot's set-up can tell its tree apart from every other."""
    conf = worktrees_config(project)
    if conf is None:
        return {}
    row = here_row(project, worktree_rows(project, conf)) or {}
    record = row.get("record") or {}
    return {"SPRY_WORKTREE": str(record.get("index", 0)), "SPRY_WORKTREE_NAME": row.get("name") or "main"}


def run_setup(project: Project, conf: dict, cwd: str, env: dict) -> tuple:
    """(ok, why) of `worktrees.setup` run once in a new worktree."""
    command = str(conf.get("setup") or "")
    if not command:
        return True, ""
    code, output = run_command(command, cwd, 1800, env)
    if code == 0:
        return True, ""
    last = ANSI.sub("", output).strip().split("\n")[-1] if output.strip() else ""
    return False, "timed out" if code is None else f"exit {code}" + (f": {last}" if last else "")


def worktree_new(project: Project, conf: dict, name: str | None, say=print) -> int:
    if name is not None and (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or name == "main"):
        say(f"`{name}` cannot name a worktree: letters, digits, `.`, `_` and `-`, and not `main`")
        return 2
    rows = worktree_rows(project, conf)
    mine = [r for r in rows if r.get("record") and not r.get("gone")]
    if len(mine) >= conf["max"]:
        say(f"already {len(mine)} worktrees, `worktrees.max` — claim a free one (`worktree list`), or raise the limit")
        return 1
    index = free_index(rows, conf)
    if index is None:
        say("no free index under `worktrees.max` — `worktree prune` drops the records of worktrees that are gone")
        return 1
    name = name or re.sub(r"[^A-Za-z0-9._-]", "-", os.path.basename(tree_top(pace_root(project)))).lstrip("._-") + str(index)
    if find_worktree(rows, name):
        say(f"{name} exists — `worktree claim {name}`")
        return 1
    path = os.path.join(pace_root(project), conf["dir"], name)
    if os.path.lexists(native(path)):
        say(f"{path} exists and is no worktree of this clone — move it away, or pick another name")
        return 1
    home, base = home_branch(conf, name, index), main_ref(project)
    done = git(project.root, "worktree", "add", "-q", "-B", home, path, base)
    if done.returncode != 0:
        say(f"git worktree add failed — {last_line(done)}")
        return 1
    record = {"name": name, "index": index, "path": os.path.realpath(path), "home": home, "made": round(time.time(), 1)}
    write_json(record_path(project, name), record)
    root = os.path.join(path, git_prefix(project.root))
    for rel in conf["share"]:
        source = os.path.join(pace_root(project), rel)
        if os.path.isfile(native(source)) and not os.path.exists(native(os.path.join(root, rel))):
            os.makedirs(native(os.path.dirname(os.path.join(root, rel))), exist_ok=True)
            shutil.copy2(native(source), native(os.path.join(root, rel)))
    ok, why = run_setup(project, conf, root, {"SPRY_WORKTREE": str(index), "SPRY_WORKTREE_NAME": name})
    if not ok:
        say(f"{name} made at {path}, on `{home}`, but worktrees.setup failed ({why}) — fix it, then run it there "
            f"with SPRY_WORKTREE={index} SPRY_WORKTREE_NAME={name}")
        return 1
    say(f"{name} · index {index} · `{home}` at {base}" + (" · set up" if conf.get("setup") else ""))
    say(path)
    return 0


def worktree_claim(project: Project, conf: dict, given: str, say=print) -> int:
    rows = worktree_rows(project, conf)
    row = find_worktree(rows, given)
    if row is None:
        say(f"no worktree `{given}` — `worktree new{' ' + given if not given.isdigit() else ''}` makes it")
        return 1
    if row["main"]:
        say("the main checkout is never claimed: plan-only sessions share it")
        return 2
    if row.get("gone"):
        say(f"{row['name']} is gone from git — `worktree prune` drops its record")
        return 1
    pid = agent_pid()
    with file_lock(spry_home(project, "worktrees", ".lock")):
        record = (worktree_records(project).get(row["name"]) or row.get("record") or {}).copy()
        if not record:
            index = free_index(rows, conf, int(m.group(1)) if (m := re.search(r"(\d+)$", row["name"])) else None)
            record = {"name": row["name"], "index": index, "path": row["path"],
                      "home": home_branch(conf, row["name"], index) if index else row["branch"], "made": round(time.time(), 1)}
        state, held = claim_state(record, conf), record.get("claim") or {}
        if state == "live" and int(held.get("pid") or 0) != pid:
            say(f"{row['name']} is claimed by another session (pid {held.get('pid')}"
                + (f", {held['session'][:8]}" if held.get("session") else "")
                + f") since {time.strftime('%H:%M', time.localtime(float(held.get('since') or 0)))} — pick another")
            return 1
        if state == "stale":
            say(f"{row['name']}: the claim of pid {held.get('pid')} was stale — taken")
        now = round(time.time(), 1)
        record["claim"] = {"session": session_id(project, pid), "pid": pid, "at": now,
                           "since": held.get("since", now) if state == "live" else now}
        write_json(record_path(project, row["name"]), record)
    index = f" · index {record['index']}" if record.get("index") else ""
    say(f"{row['name']} claimed{index} · `{row['branch'] or 'detached'}`")
    say(row["path"])
    return 0


def worktree_release(project: Project, conf: dict, given: str | None, say=print, force: bool = False,
                     pid: int | None = None, session: str = "") -> int:
    rows = worktree_rows(project, conf)
    row = find_worktree(rows, given) if given else here_row(project, rows)
    if row is None or row["main"]:
        say("not in a worktree spry knows — name one: `worktree release <name>`")
        return 1
    pid = pid or agent_pid()
    with file_lock(spry_home(project, "worktrees", ".lock")):
        record = worktree_records(project).get(row["name"])
        held = (record or {}).get("claim")
        if not held:
            say(f"{row['name']} is not claimed")
            return 0
        ours = int(held.get("pid") or 0) == pid or (session and held.get("session") == session)
        if not ours and claim_state(record, conf) == "live" and not force:
            say(f"{row['name']} is claimed by another live session (pid {held.get('pid')}) — `--force` drops it anyway")
            return 1
        record.pop("claim", None)
        write_json(record_path(project, row["name"]), record)
    say(f"{row['name']} released")
    return 0


def own_branch(row: dict, conf: dict) -> str:
    """The branch a worktree rests on between slices; "" for one spry did not make."""
    record = row.get("record") or {}
    return record.get("home") or (home_branch(conf, row["name"], record["index"]) if record.get("index") else "")


def worktree_home(project: Project, conf: dict, given: str | None, say=print) -> int:
    rows = worktree_rows(project, conf)
    row = find_worktree(rows, given) if given else here_row(project, rows)
    if row is None or row.get("gone"):
        say("not in a worktree spry knows — name one: `worktree home <name>`")
        return 1
    if row["main"]:
        say(f"the main checkout rests on `{trunk(project)}`: `git checkout {trunk(project)} && git pull --ff-only`")
        return 1
    home = own_branch(row, conf)
    if not home:
        say(f"{row['name']} has no home branch yet — `worktree claim {row['name']}` gives it one")
        return 1
    if git(row["path"], "status", "--porcelain", "--untracked-files=no").stdout.strip():
        say(f"{row['name']} has uncommitted changes — commit or stash them first")
        return 1
    base = main_ref(project)
    done = git(row["path"], "checkout", "-q", "-B", home, base)
    if done.returncode != 0:
        say(f"git checkout failed — {last_line(done)}")
        return 1
    sha = git(row["path"], "rev-parse", "--short", "HEAD").stdout.strip()
    say(f"{row['name']} on `{home}` at {base} ({sha})")
    claim_touch(project, root=row["path"])
    return 0


def worktree_prune(project: Project, conf: dict | None, kept: bool = False, say=print) -> int:
    """Remove falsify slot trees no run owns, and the records of worktrees that are gone. Kept slot trees
    — warm for the next run — go only with `kept`."""
    git(project.root, "worktree", "prune")
    trees = git_worktrees(project)
    homes = {os.path.realpath(falsify_home(Project(os.path.join(t["path"], git_prefix(project.root)), load=False,
                                                   config=project.config)))
             for t in trees if not t["slot"]}
    removed = 0
    by_parent: dict = {}
    for t in trees:
        if t["slot"]:
            by_parent.setdefault(os.path.dirname(t["path"]), []).append(t["path"])
    for parent, paths in sorted(by_parent.items()):
        if os.path.realpath(parent) in homes and not kept:
            continue
        held = take_home(parent) if os.path.isdir(native(parent)) else None
        if os.path.isdir(native(parent)) and held is None:
            say(f"in use by a falsify run: {parent}")
            continue
        try:
            for path in paths:
                drop_links(path)
                git(project.root, "worktree", "remove", "--force", path)
                shutil.rmtree(native(path), ignore_errors=True)
                say(f"removed: {path}")
                removed += 1
        finally:
            if held:
                held.close()
        if os.path.realpath(parent) not in homes:
            shutil.rmtree(native(parent), ignore_errors=True)
    git(project.root, "worktree", "prune")
    if conf is not None:
        for row in worktree_rows(project, conf):
            if row.get("gone"):
                os.remove(native(record_path(project, row["name"])))
                say(f"forgot: {row['name']} — its worktree is gone")
                removed += 1
    if not removed:
        say("nothing to prune")
    return 0


def row_slice(row: dict) -> tuple:
    """(ID, slice file text, ID of the story, task or bug it belongs to) of the slice a worktree's branch
    builds, or (None, None, None)."""
    if not row.get("branch") or not os.path.isdir(native(row["path"])):
        return None, None, None
    root = find_root(row["path"])
    if not root:
        return None, None, None
    try:
        project = Project(root, load=False)
        names = Names(project)
        named = branch_slices(names, row["branch"])
    except (SystemExit, OSError, ValueError):
        return None, None, None
    if not named:
        return None, None, None
    ident, doc = named[0]
    folder = project.item_dir.match(os.path.basename(os.path.dirname(doc)))
    return ident, names.read(doc) or "", f"{folder.group(1)}-{folder.group(2)}" if folder else None


def worktree_list(project: Project, conf: dict, say=print, now: float | None = None) -> int:
    """Each worktree: its index, branch and claim; the step its slice is at; what its agent session is
    doing, from Claude Code's session log."""
    rows, now = worktree_rows(project, conf), now or time.time()
    for row in rows:
        record = row.get("record") or {}
        index = f"#{record['index']}" if record.get("index") else ("—" if not row["main"] else "main")
        state = claim_state(record, conf)
        held = record.get("claim") or {}
        claim = ("" if row["main"] else "free" if state == "free" else
                 f"claimed by pid {held.get('pid')}" + (f" ({held['session'][:8]})" if held.get("session") else "")
                 + f" since {time.strftime('%m-%d %H:%M', time.localtime(float(held.get('since') or 0)))}"
                 + (" · stale" if state == "stale" else ""))
        if row.get("gone"):
            say(f"{row['name']} · {index} · gone — `worktree prune` forgets it")
            continue
        parts = [row["name"], index, f"`{row['branch'] or 'detached'}`"] + ([claim] if claim else [])
        say(" · ".join(parts))
        say(f"    {row['path']}")
        stage = worktree_stage(row, project)
        if stage:
            say(f"    {stage}")
        try:
            session = session_log(row, project, now)
        except (OSError, ValueError):
            session = None
        if session:
            doing, _asks = session.state(now)
            say(f"    {doing} · context {session.context // 1000}k")
    try:
        locks = [p for p in lock_paths(project) if os.path.exists(native(p))]
    except SystemExit:
        locks = []
    for lock in locks:
        with open(native(lock), "a+") as handle:
            if not lock_try(handle):
                say(lock_holder(lock))
    left = conf["max"] - sum(1 for r in rows if r.get("record") and not r.get("gone"))
    if left > 0:
        say(f"{left} more under `worktrees.max` — `worktree new` makes one")
    return 0


# -- a claim lives while its worktree works

def claim_touch(project: Project, root: str | None = None) -> None:
    """Renew the claim of the worktree this command runs in: a step, a gate, a falsify run, an open, a close, a
    merge. A claim nobody renews for `worktrees.stale_after` hours is stale. Never fails the command."""
    try:
        conf = worktrees_config(project)
        if conf is None:
            return
        top = tree_top(root or project.root)
        row = next((r for r in worktree_rows(project, conf) if r["path"] == top), None)
        record = (row or {}).get("record") or {}
        if record.get("claim"):
            with file_lock(spry_home(project, "worktrees", ".lock"), wait=5):
                fresh = worktree_records(project).get(record["name"])
                if fresh and fresh.get("claim"):
                    fresh["claim"]["at"] = round(time.time(), 1)
                    write_json(record_path(project, record["name"]), fresh)
    except (OSError, ValueError, SystemExit, subprocess.SubprocessError):
        pass


# -- what a worktree is doing: its slice's step, and its agent session


def ago(seconds: float) -> str:
    s = max(0, int(seconds))
    return f"{s}s" if s < 60 else f"{s // 60}m" if s < 3600 else f"{s // 3600}h{s % 3600 // 60:02d}"


def worktree_stage(row: dict, project: Project) -> str | None:
    """`S-2 › SL-4 <title> · step 2 of 4 · <step>` from the slice file, the folder it sits in and the
    branch's `Step:` trailers."""
    ident, text, parent = row_slice(row)
    if not ident:
        return None
    fm = parse_front_matter(text)[0] or {}
    state, title = fm.get("state", "?"), fm.get("title", "")
    steps = [s for s in slice_steps(text) if s["n"]]
    head = f"{parent + ' › ' if parent else ''}{ident} {title}".strip()
    if not steps:
        return f"{head} · {state}"
    base = f"{REMOTE}/{main_branch(project)}"
    if git(row["path"], "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        base = main_branch(project)
    log = git(row["path"], "log", f"{base}..HEAD", "--format=%(trailers:key=Step,valueonly=true)").stdout
    done = {int(n) for n in re.findall(re.escape(ident) + r"/(\d+)", log)}
    total = len(steps)
    if state == "closed":
        return f"{head} · all {total} steps · closed — merging"
    if len(done) >= total:
        return f"{head} · all {total} steps committed · closing"
    k = min(set(range(1, total + 1)) - done)
    return f"{head} · step {k} of {total} · {steps[k - 1]['title']}" if state == "open" else f"{head} · {state}"


class Transcript:
    """One Claude Code session log, read a little further on every refresh (`progress.transcripts`)."""

    OVER = {"completed", "failed", "killed", "stopped", "cancelled", "error"}

    def __init__(self, path: str):
        self.path, self.offset, self.rest = path, 0, b""
        self.seen, self.spend, self.context = set(), 0.0, 0
        self.stop, self.last = None, 0.0
        self.begun, self.cleared = 0.0, False  # the session's first line, or its last `/clear`
        self.pending, self.background = {}, {}

    def read(self, weights: dict):
        try:
            with open(native(self.path), "rb") as handle:
                handle.seek(self.offset)
                data = self.rest + handle.read()
                self.offset = handle.tell()
        except OSError:
            return
        lines = data.split(b"\n")
        self.rest = lines.pop()
        for raw in lines:
            try:
                record = json.loads(raw)
            except ValueError:
                continue
            if isinstance(record, dict):
                self.row(record, weights)

    def row(self, record: dict, weights: dict):
        kind = record.get("type")
        try:
            at = pace_stamp(str(record.get("timestamp")))
            self.begun = min(self.begun, at) if self.begun else at
        except ValueError:
            at = self.last
        if kind == "queue-operation":
            text = str(record.get("content") or "")
            use, status = re.search(r"<tool-use-id>([^<]+)<", text), re.search(r"<status>([^<]+)<", text)
            if use and status and status.group(1) in self.OVER:
                self.background.pop(use.group(1), None)
            return
        message = record.get("message") if isinstance(record.get("message"), dict) else {}
        record["message"], content = message, message.get("content")
        if kind == "assistant":
            self.last, self.stop = at, message.get("stop_reason") or self.stop
            used = pace_usage(record, self.seen)
            if used:
                self.context = int(pace_context(used))
                self.spend += pace_spend(used, weights)
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    given = block.get("input") if isinstance(block.get("input"), dict) else {}
                    self.pending[block.get("id")] = (block.get("name"), tool_doing(block), at,
                                                     bool(given.get("run_in_background")))
        elif kind == "user":
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_result" and block.get("tool_use_id") in self.pending:
                    name, text, started, background = self.pending.pop(block["tool_use_id"])
                    result = record.get("toolUseResult") if isinstance(record.get("toolUseResult"), dict) else {}
                    if background or result.get("isAsync") or result.get("status") == "async_launched":
                        self.background[block["tool_use_id"]] = (name, text, started)
            if isinstance(content, str) and content.lstrip().startswith("<command-name>/clear<"):
                self.begun, self.cleared = at, True
            if isinstance(content, str) and content.lstrip().startswith(("<command-name>", "<local-command-")):
                self.stop, self.last = "end_turn", at  # `/clear` and its kind: the session waits, nothing runs
                self.pending.clear()
            elif (record.get("origin") or {}).get("kind") == "human" or isinstance(content, str):
                self.stop, self.last = None, at
                self.pending.clear()  # a new prompt: whatever was unanswered was interrupted

    def state(self, now: float) -> tuple:
        """(text, waits_on_you) — what the session is doing now."""
        asked = [p for p in self.pending.values() if p[0] == "AskUserQuestion"]
        if asked:
            return f"asked you a question · {ago(now - asked[0][2])}", True
        if self.pending:
            name, text, started, _bg = max(self.pending.values(), key=lambda p: p[2])
            return f"running: {text} · {ago(now - started)}", False
        waiting = [w for w in self.background.values() if now - w[2] < 3 * 3600]
        if self.stop == "end_turn":
            if waiting:
                name, text, started = max(waiting, key=lambda p: p[2])
                return f"waiting on: {text} · {ago(now - started)}", False
            return f"waiting on you · {ago(now - self.last)}", True
        return f"working · {ago(now - self.last)} ago", False


def tool_doing(block: dict) -> str:
    given = block.get("input") if isinstance(block.get("input"), dict) else {}
    name = block.get("name") or "?"
    if name == "Bash":
        return str(given.get("description") or re.sub(r"\s+", " ", str(given.get("command", ""))))[:80]
    if name in ("Write", "Edit", "Read"):
        return f"{name.lower()} {os.path.basename(str(given.get('file_path', '')))}"
    if name == "Agent":
        return str(given.get("description") or "an agent")
    return f"{name} {given.get('description') or given.get('skill') or ''}".strip()


TRANSCRIPTS: dict = {}


def session_log(row: dict, project: Project, now: float) -> Transcript | None:
    """The session log of the worktree that spoke last, among the three written most recently in 48 hours:
    `/clear` starts a new file and touches the old one."""
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    folder = os.path.join(home, "projects", re.sub(r"[^A-Za-z0-9]", "-", row["path"].rstrip(os.sep)))
    logs = [p for p in glob.glob(os.path.join(folder, "*.jsonl")) if now - os.path.getmtime(p) < 48 * 3600]
    if not logs:
        return None
    weights, read_ = pace_config(project)["weights"], []
    for path in sorted(logs, key=os.path.getmtime)[-3:]:
        transcript = TRANSCRIPTS.setdefault(path, Transcript(path))
        transcript.read(weights)
        read_.append(transcript)
    return max(read_, key=lambda t: t.last)


def worktree_command(project: Project, args, say=print) -> int:
    if args.action == "prune":
        return worktree_prune(project, worktrees_config(project), args.kept, say)
    conf = worktrees_config(project)
    if conf is None:
        say("no `worktrees` block in spry/spry.config.json — add one to let spry make and hand out worktrees "
            "(DESIGN.md §24); `worktree prune` works without it")
        return 2
    if args.action == "list":
        return worktree_list(project, conf, say)
    if args.action == "new":
        return worktree_new(project, conf, args.name, say)
    if args.action == "claim":
        return worktree_claim(project, conf, args.name, say)
    if args.action == "release":
        return worktree_release(project, conf, args.name, say, force=args.force)
    return worktree_home(project, conf, args.name, say)


def hook_worktree_lines(project: Project, payload: dict) -> list:
    """The session-start hook's lines about the worktree the session is in; and the session noted for its process."""
    conf = worktrees_config(project)
    if conf is None:
        return []
    pid = agent_pid()
    if payload.get("session_id"):
        write_json(spry_home(project, "worktrees", "sessions", f"{pid}.json"),
                   {"session": str(payload["session_id"]), "pid": pid, "at": round(time.time(), 1)})
    rows = worktree_rows(project, conf)
    row = here_row(project, rows)
    if row is None or row["main"]:
        made = [r for r in rows if r.get("record") and not r.get("gone")]
        return [f"The main checkout, with {len(made)} worktree{'s' if len(made) != 1 else ''} beside it: "
                "`/spry:worktree` claims one to build in."] if made else []
    record = row.get("record") or {}
    index = f" (index {record['index']})" if record.get("index") else ""
    held, state = record.get("claim") or {}, claim_state(record, conf)
    if state == "live" and int(held.get("pid") or 0) == pid:
        session = str(payload.get("session_id") or "")
        if session and held.get("session") != session:  # a `/clear` keeps the claim under a new session id
            with file_lock(spry_home(project, "worktrees", ".lock"), wait=5):
                fresh = worktree_records(project).get(row["name"]) or {}
                if int((fresh.get("claim") or {}).get("pid") or 0) == pid:
                    fresh["claim"]["session"] = session
                    write_json(record_path(project, row["name"]), fresh)
        return [f"This session is in worktree {row['name']}{index}, claimed by this session."]
    if state == "live":
        return [f"This session is in worktree {row['name']}{index}, which another live session claimed (pid "
                f"{held.get('pid')}). Leave it: `/spry:worktree` picks a free one (spry/process/slicing.md *Worktrees*)."]
    return [f"This session is in worktree {row['name']}{index}, not claimed — `python3 spry/tool/spry.py worktree "
            f"claim {row['name']}` before building here."]


def hook_session_end(project: Project, payload: dict) -> dict | None:
    """When a session ends, its worktree claims go with it — but not on `/clear`, which goes on in the same
    process: the session-start hook that follows moves the claim to the new session id."""
    conf = worktrees_config(project)
    if conf is None or payload.get("reason") == "clear":
        return None
    pid, session = agent_pid(), str(payload.get("session_id") or "")
    with file_lock(spry_home(project, "worktrees", ".lock"), wait=5):
        for name, record in worktree_records(project).items():
            held = record.get("claim") or {}
            if held and (int(held.get("pid") or 0) == pid or (session and held.get("session") == session)):
                record.pop("claim", None)
                write_json(record_path(project, name), record)
    with contextlib.suppress(OSError):
        os.remove(native(spry_home(project, "worktrees", "sessions", f"{pid}.json")))
    return None


# ---------------------------------------------------------------- commands

def args_worktree(p):
    wsub = p.add_subparsers(dest="action", required=True)
    wsub.add_parser("list", help="every worktree: index, branch, claim, its slice's step, what its session is doing")
    q = wsub.add_parser("new", help="make one under worktrees.dir on its home branch at the main branch's head, then set it up")
    q.add_argument("name", nargs="?")
    q = wsub.add_parser("claim", help="take a worktree for this session; refuses one a live session holds")
    q.add_argument("name", metavar="name|index")
    q = wsub.add_parser("release", help="give back this worktree's claim (or the one named)")
    q.add_argument("name", nargs="?")
    q.add_argument("--force", action="store_true", help="drop a claim another live session holds")
    q = wsub.add_parser("home", help="put the worktree back on its home branch at the main branch's head")
    q.add_argument("name", nargs="?")
    q = wsub.add_parser("prune", help="remove falsify slot trees no run owns, and records of worktrees that are gone")
    q.add_argument("--kept", action="store_true", help="also the slot trees kept warm between runs")


def cmd_worktree(project, args) -> int:
    return worktree_command(project, args)


command("worktree", "the worktrees sessions build in: list, make, claim, release, home, prune (§24)",
        args_worktree, cmd_worktree, needs="light")
