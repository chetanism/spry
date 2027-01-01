# ---------------------------------------------------------------- falsify

class PlanError(Exception):
    pass


class Interrupted(KeyboardInterrupt):
    """Ctrl-C or SIGTERM in the middle of a falsify run: `results` holds what finished — None for a
    control that did not — so they are recorded before the run exits."""

    def __init__(self, results: list):
        super().__init__()
        self.results = results


@contextlib.contextmanager
def term_as_interrupt():
    """SIGTERM, as Ctrl-C: every file is restored on the way out, and what finished is kept."""
    previous = signal.getsignal(signal.SIGTERM)

    def interrupt(*_):
        raise KeyboardInterrupt()

    signal.signal(signal.SIGTERM, interrupt)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)


def git(root: str, *args: str, input: str | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    if input is not None:  # as bytes: a text pipe turns "\n" into "\r\n" on Windows, and the blob with it
        done = subprocess.run(["git", "-C", root, *args], capture_output=True, input=input.encode("utf-8"), env=env)
        return subprocess.CompletedProcess(done.args, done.returncode, done.stdout.decode("utf-8", "replace"),
                                           done.stderr.decode("utf-8", "replace"))
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env)


def git_prefix(root: str) -> str:
    """Where `root` sits inside its git repository, as `a/b/` — empty at the top."""
    done = git(root, "rev-parse", "--show-prefix")
    return done.stdout.strip() if done.returncode == 0 else ""


def git_clean(root: str, rel: str) -> bool:
    done = git(root, "status", "--porcelain", "--", rel)
    return done.returncode == 0 and not done.stdout.strip()


def in_line_endings(data: bytes, snippet: str) -> str:
    return snippet.replace("\r\n", "\n").replace("\n", "\r\n") if b"\r\n" in data else snippet


WARM_TRIALS = ("fresh-by-run", "map")


def warm_trials(project: Project) -> set:
    """`falsify.experimental`: the warm runner's trials this project turned on (CH-167, CH-168). Each is
    off unless named, and taking its name out puts the run back as it was."""
    given = project.config.get("falsify", {}).get("experimental") or []
    if not isinstance(given, list) or any(t not in WARM_TRIALS for t in given):
        raise PlanError(f"falsify.experimental lists warm-runner trials, of {', '.join(WARM_TRIALS)}: {json.dumps(given)}")
    return set(given)


def runners(project: Project) -> list:
    warm_trials(project)
    table = project.config.get("falsify", {}).get("runners") or []
    if not table:
        raise PlanError("spry.config.json has no falsify.runners — say how to run a list of test files")
    for runner in table:
        command = str(runner.get("command") or "")
        if "{files}" not in command:
            raise PlanError("a falsify runner's command needs `{files}`: " + json.dumps(runner))
        for key in ("coverage", "coverage_named"):
            if runner.get(key) and re.search(r"<[a-z][a-z ,/-]*>", str(runner[key])):
                raise PlanError(f"a falsify runner's `{key}` is still the template's placeholder: " + str(runner[key]))
        named = runner.get("named")
        if named and not ("{files}" in str(named) and "{names}" in str(named)):
            raise PlanError("a falsify runner's `named` runs named tests: it needs `{files}` and `{names}`: " + json.dumps(runner))
        if re.search(r"<[a-z][a-z ,/-]*>", command):
            raise PlanError("a falsify runner is still the template's placeholder: " + command)
        warm = runner.get("warm")
        if warm is not None and not isinstance(warm, str):
            raise PlanError("a falsify runner's `warm` is a command that starts a warm runner, or \"\" for none: " + json.dumps(runner))
        if warm and ("{files}" in warm or "{names}" in warm):
            raise PlanError("a falsify runner's `warm` starts a driver, which is sent the files itself — no `{files}` or "
                            "`{names}`: " + json.dumps(runner))
        try:
            re.compile(str(runner.get("failed") or ""))
        except re.error as e:
            raise PlanError(f"a falsify runner's `failed` is not a pattern ({e}): " + json.dumps(runner))
    return table


def runner_cwd(project: Project, runner: dict, rel: str) -> str:
    """The folder a runner runs in for this test file: the project root, or its nearest package."""
    if runner.get("cwd") != "package":
        return project.root
    folder = os.path.dirname(os.path.join(project.root, rel))
    while os.path.abspath(folder).startswith(project.root):
        if any(os.path.isfile(native(os.path.join(folder, m))) for m in PACKAGE_MARKERS):
            return folder
        if os.path.abspath(folder) == project.root:
            break
        folder = os.path.dirname(folder)
    return project.root


def group_files(project: Project, files) -> dict:
    """{(runner index, cwd): [rel paths]} — the first runner whose `match` takes each file."""
    table = runners(project)
    groups: dict = {}
    for rel in sorted(set(files)):
        index = next((i for i, r in enumerate(table) if any(glob_regex(g).match(rel) for g in r.get("match", ["**"]))), None)
        if index is None:
            raise PlanError(f"no falsify runner matches {rel}")
        groups.setdefault((index, runner_cwd(project, table[index], rel)), []).append(rel)
    return groups


def load_plan(project: Project, path: str) -> list:
    try:
        plan = json.loads(read(path))
    except (OSError, json.JSONDecodeError) as e:
        raise PlanError(f"cannot read the plan {path}: {e}")
    if not isinstance(plan, list) or not plan:
        raise PlanError("a plan is a non-empty JSON list of controls")
    for n, entry in enumerate(plan, 1):
        where = f"control {n} ({entry.get('control', '?')})" if isinstance(entry, dict) else f"control {n}"
        if not isinstance(entry, dict):
            raise PlanError(f"{where} is not an object")
        for key in ("control", "file", "find", "expect"):
            if not entry.get(key):
                raise PlanError(f"{where} has no `{key}`")
        if entry.get("mutation") == WRITE_ONE or ("with" in entry and entry["with"] is None):
            raise PlanError(f"{where}: no mutation yet — deleting the line would not parse. Set `with` to what the "
                            "line becomes with the control gone, and `mutation` to a few words saying so")
        entry.setdefault("with", "")
        if entry["find"] == entry["with"]:
            raise PlanError(f"{where}: `find` equals `with` — nothing would change")
        target = os.path.join(project.root, entry["file"])
        if not os.path.isfile(native(target)):
            raise PlanError(f"{where}: no file {entry['file']}")
        if not git_clean(project.root, entry["file"]):
            raise PlanError(f"{where}: {entry['file']} has uncommitted changes — commit first; restoring would lose them")
        with open(native(target), "rb") as handle:
            data = handle.read()
        count = data.decode("utf-8").count(in_line_endings(data, entry["find"]))
        if count != 1:
            raise PlanError(f"{where}: `find` occurs {count} times in {entry['file']} — it must occur exactly once")
        if not isinstance(entry["expect"], list):
            raise PlanError(f"{where}: `expect` must be a list such as [\"S-1/AC-2\"], [\"B-4\"] or [\"T-7\"]")
        cited = set()
        for ref in entry["expect"]:
            cited |= {path for path, _, _ in expected_tests(project, ref, where)}
        if entry.get("files"):
            entry["files"] = [posixpath.normpath(f.replace("\\", "/")) for f in entry["files"]]
        if "names" in entry and not (isinstance(entry["names"], list) and all(isinstance(n, str) and n for n in entry["names"])):
            raise PlanError(f"{where}: `names` is a list of test names, run first by a runner's `named` command")
        cited = sorted(cited)
        if not cited:
            loose = sorted({f"{path}:{line}" for path, line, ref in project.item_unproving if ref in entry["expect"]})
            hint = f" (cited only outside a test's name: {', '.join(loose[:3])})" if loose else ""
            raise PlanError(f"{where}: no test cites {', '.join(entry['expect'])} — nothing could notice{hint}; "
                            "put the ID in a test's name, or name the test file that guards it")
        # `files: []` is the draft's word that no test citing `expect` names the source file: nothing is run
        # `unreached: true`: coverage saw no test run the line (CH-197), so removing it cannot be noticed
        entry["_unnamed"] = entry.get("files") == [] or bool(entry.get("unreached"))
        chosen = [] if entry["_unnamed"] else entry.get("files") or cited
        stray = sorted(set(chosen) - set(cited))
        if stray:
            raise PlanError(f"{where}: {', '.join(stray)} cites none of {', '.join(entry['expect'])}")
        entry["_tests"] = chosen
    return plan


def expected_tests(project: Project, ref: str, where: str) -> list:
    """The tests one `expect` names: a criterion's (`S-1/AC-2`), a bug's or a task's (`B-4`, `T-7`) —
    by the ID in a test's name — or one test file by its path, for a guard a test already covers."""
    if re.fullmatch(re.escape(project.ids["story"]) + r"-\d+/AC-\d+", ref):
        return project.tests.get(ref, [])
    item = project.items.get(ref)
    if item is not None and item.type in ("bug", "task"):
        return project.item_tests.get(ref, [])
    rel = posixpath.normpath(ref.replace("\\", "/"))
    if os.path.isfile(native(os.path.join(project.root, rel))):
        parts = rel.split("/")
        # Only where the test scan looks: a path outside the project, or in `spry/`, a dot-folder or
        # installed dependencies, would run code a worktree never mutated — a false `survived`.
        if (posixpath.isabs(rel) or ntpath.splitdrive(rel)[0] or parts[0] in ("..", "spry")
                or any(p.startswith(".") or p in SKIP_DIRS for p in parts[:-1])):
            raise PlanError(f"{where}: `expect` names {ref}, which is not a test file inside the project")
        if not (any(g.match(rel) for g in project._test_globs()) and EXPECT_FILE_NAME.match(parts[-1])):
            raise PlanError(f"{where}: `expect` names {ref}, which is not named as a test file "
                            "(tests.match, and test_*.py, *_test.*, *.test.* or *.spec.*)")
        return [(rel, 0, "")]
    raise PlanError(f"{where}: `expect` names {ref}, which is not a criterion, a bug, a task or a test file")


def runner_command(project: Project, runner: dict, cwd: str, files: list, root: str | None = None,
                   names=None) -> str:
    """The runner's command for these test files, each relative to `cwd`; with `names`, its `named`
    command, which runs only the tests so named."""
    base = root or project.root
    # `/` on every platform: test runners take it on Windows, and a `\` would need quoting
    rels = [os.path.relpath(os.path.join(base, f), cwd).replace(os.sep, "/") for f in files]
    return fill_command(runner["named"] if names else runner["command"], rels, names or None)


ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_failed(runner: dict, output: str) -> bool:
    """Did a test fail, by the runner's own report? A non-zero exit alone says only that something did."""
    text = ANSI.sub("", output)
    if runner.get("failed"):
        return bool(re.search(runner["failed"], text, re.MULTILINE))
    if any(re.search(p, text, re.MULTILINE) for p in BROKEN_PATTERNS):
        return False
    return any(re.search(p, text, re.MULTILINE) for p in FAILED_PATTERNS)


LOCK_ENV = "SPRY_LOCK_HELD"
LOCK_POLL = 1.0
LOCK_BYTE = 1 << 30  # Windows locks a byte, and a locked byte cannot be read: far past what the holder writes
LOCK_WAITED = [0.0]  # seconds this process spent waiting, for the step log


def lock_config(project: Project) -> dict | None:
    """`checks.lock` as {"slots": n, "long": minutes or None, "untimed": "long" or "short"}, or None when off. `true` is one slot;
    `{"slots": 2, "long": 5}` is two, and a run of five minutes or more — or of no known time — takes
    only the first, so one long run never holds up a short one and two long ones never run together.
    `"untimed": "short"` lets a `heavy` run never timed take any (CH-257).
    On by default (CH-175): `"slots": "auto"` sizes it to the machine (`machine_slots`)."""
    on = (project.config.get("checks") or {}).get("lock", default("checks.lock"))
    if on is False:
        return None
    if on is True:
        return {"slots": 1, "long": None, "untimed": "long"}
    if isinstance(on, dict) and set(on) <= {"slots", "long", "untimed"}:
        slots, long = on.get("slots", default("checks.lock.slots")), on.get("long")
        untimed = on.get("untimed", default("checks.lock.untimed"))
        if slots == "auto":
            slots = machine_slots()
        if (isinstance(slots, int) and not isinstance(slots, bool) and slots >= 1
                and (long is None or isinstance(long, (int, float)) and not isinstance(long, bool) and long > 0)
                and untimed in ("long", "short")):
            return {"slots": slots, "long": float(long) if long is not None else None, "untimed": untimed}
    raise SystemExit(f"spry.config.json: checks.lock is `{json.dumps(on)}` — use true, false, or "
                     "{\"slots\": 2 or \"auto\", \"long\": <minutes>, \"untimed\": \"long\" or \"short\"}")


def machine_memory() -> float | None:
    """The machine's memory in GiB, or None where the system cannot say."""
    try:
        if os.name == "nt":
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                            ("free", ctypes.c_ulonglong), ("page_total", ctypes.c_ulonglong),
                            ("page_free", ctypes.c_ulonglong), ("virtual_total", ctypes.c_ulonglong),
                            ("virtual_free", ctypes.c_ulonglong), ("extended", ctypes.c_ulonglong)]
            status = Status(length=ctypes.sizeof(Status))
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return None
            return status.total / 2 ** 30
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
    except (OSError, ValueError, AttributeError):
        return None


def machine_slots(cpus: int | None = None, memory: float | None = None) -> int:
    """Heavy runs this machine takes at once: one for every 4 cores and every 8 GiB, the fewer of the
    two, from 1 to 4. A test run wants both: cores for its workers, memory for its databases."""
    cpus = cpus if cpus is not None else os.cpu_count() or 1
    memory = memory if memory is not None else machine_memory()
    fit = cpus // 4 if memory is None else min(cpus // 4, int(memory // 8))
    return max(1, min(4, fit))


def lock_path(project: Project) -> str | None:
    """The file `gate` and `falsify run` lock while they run — the first slot's — or None with
    `checks.lock` off. By default one file per clone, named after its common git directory, so every
    worktree shares it."""
    if lock_config(project) is None:
        return None
    given = str((project.config.get("checks") or {}).get("lock_path") or "")
    if given:
        return os.path.abspath(os.path.join(project.root, os.path.expanduser(given)))
    done = git(project.root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    common = done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else project.root
    key = hashlib.sha1(os.path.realpath(common).encode("utf-8")).hexdigest()[:12]
    return os.path.join(tempfile.gettempdir(), f"spry-{key}.lock")


def lock_paths(project: Project) -> list:
    """Every slot's file, the first slot's first: `x.lock`, then `x.lock.2`, `x.lock.3` …"""
    conf, first = lock_config(project), lock_path(project)
    return [] if first is None else [first] + [f"{first}.{n}" for n in range(2, conf["slots"] + 1)]


def lock_try(handle) -> bool:
    """Take the lock without waiting. The system holds it, so it goes when the process dies."""
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(LOCK_BYTE)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def lock_holder(path: str) -> str:
    """Who holds the lock and for how long, as the holder wrote it."""
    try:
        with open(native(path), encoding="utf-8") as handle:
            held = json.loads(handle.read(4096))
        return (f"{held['what']} in {held['root']} (pid {held['pid']}) has held it for "
                f"{pace_time(max(0.0, time.time() - float(held['at'])))}")
    except (OSError, ValueError, KeyError, TypeError):
        return f"another run holds {path}"


@contextlib.contextmanager
def heavy_lock(project: Project, what: str, say=print, seconds: float | None = None, by_hand: bool = False):
    """A heavy run: shown in `.spry/runs/` while it lasts (`run_shown`), and one at a time on this
    machine (`lock_slot`). Yields the seconds waited."""
    with run_shown(project, what, seconds):
        with lock_slot(project, what, say, seconds, by_hand) as waited:
            yield waited


@contextlib.contextmanager
def lock_slot(project: Project, what: str, say=print, seconds: float | None = None, by_hand: bool = False):
    """One heavy run at a time on this machine (`checks.lock`): wait for a slot, hold it for the
    body, yield the seconds waited. `seconds` is the run's usual time, None when unknown; with
    `long` set, a run that long or of unknown time takes only the first slot, a shorter one any —
    and one `by_hand` of unknown time too with `"untimed": "short"`.
    `SPRY_LOCK_HELD` in the environment means a caller holds it — a gate a test command starts, a
    wrapper script — so the body runs directly."""
    paths = [] if os.environ.get(LOCK_ENV) else lock_paths(project)
    if not paths:
        yield 0.0
        return
    conf, slots = lock_config(project), len(paths)
    limit, any_slot = conf["long"], by_hand and seconds is None and conf["untimed"] == "short"
    if limit is not None and len(paths) > 1 and not any_slot and (seconds is None or seconds >= limit * 60):
        why = f"about {duration(seconds)}" if seconds is not None else "no usual time yet"
        paths, kind = paths[:1], f"a long run ({why}) takes only the first slot — "
    else:
        kind = ""
    os.makedirs(native(os.path.dirname(paths[0])), exist_ok=True)
    handles = [os.fdopen(os.open(native(p), os.O_RDWR | os.O_CREAT, 0o666), "r+", encoding="utf-8") for p in paths]
    started, told, handle, path = time.time(), False, None, None
    lock = os.path.realpath(paths[0])   # which lock this run queues for: a test's own is not the clone's
    me = {"pid": os.getpid(), "waiting_since": round(started, 1), "lock": lock}
    run_note(slots=slots, may_take=len(paths), lock=lock)
    try:
        while handle is None:
            ahead = queue_ahead(project, me)
            for n, (h, p) in enumerate(zip(handles, paths)):
                # In turn (CH-178): a slot goes to the run waiting longest that may take it.
                if any(n < may_take(w) for w in ahead):
                    continue
                if lock_try(h):
                    handle, path = h, p
                    run_note(slot=n + 1)
                    break
            else:
                if not told:
                    holders = '; '.join(lock_holder(p) for p in paths)
                    place = len(ahead) + 1
                    say(f"– waiting for the lock: {kind}" + (f"{ordinal(place)} in line; " if place > 1 else "") + holders)
                    run_note(waiting=holders, waiting_since=me["waiting_since"])
                    told = True
                else:
                    run_note()   # still polling: a waiter whose file stops moving loses its place (`queue_ahead`)
                time.sleep(LOCK_POLL)
        for h in handles:
            if h is not handle:
                h.close()
        waited = time.time() - started if told else 0.0   # taken at the first try: no wait, whatever the set-up took
        LOCK_WAITED[0] += waited
        if told:
            say(f"– the lock is free after {pace_time(waited)}")
            run_note(waiting=None, waiting_since=None, left=seconds)
        handle.seek(0)
        handle.truncate()
        handle.write(json.dumps({"pid": os.getpid(), "what": what, "root": project.root, "at": round(time.time(), 1)}))
        handle.flush()
        os.environ[LOCK_ENV] = path
        try:
            yield waited
        finally:
            os.environ.pop(LOCK_ENV, None)
            try:
                handle.seek(0)
                handle.truncate()
                handle.flush()
            except OSError:
                pass
    finally:
        for h in handles:
            if not h.closed:
                h.close()  # closing the file gives the lock back


QUEUE_STALE = 15  # seconds: a waiter that has not touched its file for this long is not polling (stopped, hung)


def may_take(row: dict) -> int:
    """How many slots, from the first, a waiting run may take. A file without it — an older spry's —
    counts as the first slot only: it then holds back no slot it might never take."""
    n = row.get("may_take")
    return n if isinstance(n, int) and not isinstance(n, bool) and n >= 1 else 1


def same_lock(a: dict, b: dict) -> bool:
    """Two runs queue for one lock. A file that names none — an older spry's — counts as the same."""
    return not a.get("lock") or not b.get("lock") or a["lock"] == b["lock"]


def queue_ahead(project: Project, me: dict, now: float | None = None) -> list:
    """The runs waiting in this clone for the lock `me` waits for ({"pid", "waiting_since", "lock"})
    that came before it, from their files in `.spry/runs/` — the order the lock hands out its slots in.
    A waiter that has stopped polling (Ctrl-Z, a hang: its file older than `QUEUE_STALE`) is passed
    over, so it never holds back a free slot; so is one waiting for another lock (`checks.lock_path`)."""
    key, now = (me["waiting_since"], me["pid"]), time.time() if now is None else now
    return [r for r in live_runs(project) if r.get("waiting") and r.get("pid") != me["pid"] and same_lock(r, me)
            and now - float(r.get("at") or 0) <= QUEUE_STALE
            and (float(r.get("waiting_since") or 0), r.get("pid") or 0) < key]


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


# ---------------------------------------------------------------- runs

RUN = [None]          # this process's heavy run: {"path": its file, "row": what the file says}
RUN_STALE = 24 * 3600  # a file this old is a run that died without cleaning up, whatever its pid says
STATUSLINE_REFRESH = 5  # seconds between Claude Code's reruns of the status line, so it moves during a wait


def runs_dir(project: Project) -> str:
    return os.path.join(pace_root(project), ".spry", "runs")


@contextlib.contextmanager
def run_shown(project: Project, what: str, seconds: float | None = None):
    """While a heavy run lasts, `.spry/runs/<pid>.json` at the clone's main checkout says what it is,
    where, its step and about how long is left — for `spry.py runs` and the status line. Written when
    something changes, never on a timer: a reader works out the time since. Nested runs (`merge-ready`'s
    gate, a falsify estimate inside a run) keep the outer file. Never fails the run."""
    if RUN[0] is not None:
        yield
        return
    now = round(time.time(), 1)
    try:
        branch = git(project.root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        path = os.path.join(runs_dir(project), f"{os.getpid()}.json")
    except (OSError, subprocess.SubprocessError):
        yield
        return
    RUN[0] = {"path": path, "row": {"pid": os.getpid(), "what": what, "root": project.root, "branch": branch,
                                    "started": now, "at": now, "left": seconds, "after": None}}
    run_note()
    try:
        yield
    finally:
        RUN[0] = None
        with contextlib.suppress(OSError):
            os.remove(native(path))


def run_note(**fields) -> None:
    """Change what this process's run file says: `step`, `k` of `n`, `left` (seconds, from now, or
    None), `after` (seconds the steps after this one need), `waiting` (who holds the lock)."""
    run = RUN[0]
    if run is None:
        return
    run["row"].update(fields, at=round(time.time(), 1))
    try:
        os.makedirs(native(os.path.dirname(run["path"])), exist_ok=True)
        part = run["path"] + ".part"
        write(part, json.dumps(run["row"]) + "\n")
        replace_file(part, run["path"])
    except OSError:
        pass


def run_control_done() -> None:
    """One more falsify control finished: count it, and what is left from the usual time of one."""
    run = RUN[0]
    if run is None:
        return
    row = run["row"]
    k, n, each, jobs = row.get("k", 0) + 1, row.get("n") or 0, row.get("each"), row.get("jobs") or 1
    run_note(k=k, left=each * max(0, n - k) / jobs if each else None)


def live_runs(project: Project) -> list:
    """The clone's heavy runs, oldest first. A file whose process is gone is removed."""
    folder, out, now = runs_dir(project), [], time.time()
    try:
        names = sorted(os.listdir(native(folder)))
    except OSError:
        return []
    for name in names:
        if not name.endswith(".json"):
            continue
        path = os.path.join(folder, name)
        try:
            row = json.loads(read(path))
        except (OSError, ValueError):
            continue
        if not isinstance(row, dict) or not pid_alive(row.get("pid")) or now - float(row.get("at") or 0) > RUN_STALE:
            with contextlib.suppress(OSError):
                os.remove(native(path))
            continue
        out.append(row)
    return sorted(out, key=lambda r: r.get("started") or 0)


def run_who(row: dict) -> str:
    """`SL-821` for a slice's branch, else the branch."""
    branch = str(row.get("branch") or "")
    found = re.match(r"(?i)sl-(\d+)", branch)
    return f"SL-{found.group(1)}" if found else branch[:30] or "?"


def run_left(row: dict, now: float) -> float | None:
    """Seconds a running run still needs, by its file; None when it has no estimate."""
    left = row.get("left")
    return max(0.0, left - (now - float(row.get("at") or now))) if isinstance(left, (int, float)) else None


def queue_place(row: dict, rows: list, now: float) -> tuple:
    """A waiting run's (place in line, seconds until it starts or None). The start is worked out as the
    lock would hand out its slots: each run ahead, in turn, takes the slot that frees first among those
    it may take, and holds it for its usual time. Unknown as soon as one time on the way is."""
    slots, rows = int(row.get("slots") or 1), [r for r in rows if same_lock(r, row)]
    me = (float(row.get("waiting_since") or 0), row.get("pid") or 0)
    ahead = sorted((r for r in rows if r.get("waiting") and r is not row and r.get("pid") != row.get("pid")
                    and now - float(r.get("at") or 0) <= QUEUE_STALE
                    and (float(r.get("waiting_since") or 0), r.get("pid") or 0) < me),
                   key=lambda r: (float(r.get("waiting_since") or 0), r.get("pid") or 0))
    free = [0.0] * slots
    for r in rows:   # a run holding no slot (the lock off, a nested run) frees none
        n = int(r.get("slot") or 0) - 1 if not r.get("waiting") else -1
        if 0 <= n < slots:
            free[n] = run_left(r, now)
            if free[n] is None:
                return len(ahead) + 1, None
    for r in ahead + [row]:
        open_to = range(min(may_take(r), slots))
        n = min(open_to, key=lambda i: free[i])
        if r is row:
            return len(ahead) + 1, free[n]
        if not isinstance(r.get("left"), (int, float)):
            return len(ahead) + 1, None
        free[n] += r["left"]
    return len(ahead) + 1, None


def run_line(row: dict, now: float | None = None, rows: list | None = None) -> str:
    """`gate SL-821 · affected tests (5 of 6) · 6m10 in · about 4m left`; with the clone's `rows`, a
    waiting run says its place in line and when it starts, and with more than one slot, a running run
    says which it holds."""
    now = time.time() if now is None else now
    out = [f"{row.get('what', '?')} {run_who(row)}"]
    if row.get("waiting"):
        since = float(row.get("waiting_since") or row.get("started") or now)
        out.append(f"waiting for the lock {pace_time(now - since)}")
        if rows is not None:
            place, start = queue_place(row, rows, now)
            out.append(f"{ordinal(place)} in line" + (f", starts in about {duration(start)}" if start is not None else ""))
        return " · ".join(out) + f": {row['waiting']}"
    if row.get("slot") and int(row.get("slots") or 1) > 1:
        out.append(f"slot {row['slot']} of {row['slots']}")
    if row.get("step"):
        out.append(row["step"] + (f" ({row['k']} of {row['n']})" if row.get("n") else ""))
    elif row.get("n"):
        out.append(f"{row.get('k', 0)} of {row['n']}")
    out.append(f"{pace_time(now - float(row.get('started') or now))} in")
    left, after = row.get("left"), row.get("after") or 0
    if not isinstance(left, (int, float)):
        out.append("no estimate yet")
    else:
        this = left - after - (now - float(row.get("at") or now))  # what the current step still needs
        out.append(f"about {duration(max(this, 0) + after)} left" + (", this step past its usual time" if this < -30 else ""))
    return " · ".join(out)


def machine_load() -> str:
    """`load 9.1 on 8 cores`, or "" where the system cannot say."""
    try:
        return f"load {os.getloadavg()[0]:.1f} on {os.cpu_count() or '?'} cores"
    except (OSError, AttributeError):
        return ""


def machine_busy() -> bool:
    try:
        return os.getloadavg()[0] > (os.cpu_count() or 1)
    except (OSError, AttributeError):
        return False


def runs_report(project: Project) -> list:
    """`spry.py runs`: every heavy run in this clone, then the machine."""
    rows, load = live_runs(project), machine_load()
    lines = [run_line(r, rows=rows) + ("" if r.get("root") == project.root else f" · in {r.get('root')}") for r in rows]
    return (lines or ["no heavy run in this clone"]) + ([f"– machine: {load}"] if load else [])


def session_line(payload: dict, here: str, project: Project | None) -> str:
    """`spry1 · sl-5-the-status-line · Opus · 84k of 300k`: the folder, the branch, the model, and the context
    used out of `slices.fresh_context`, yellow from 80% of it and red above it. A part not known is left out."""
    def branch():
        return git(here, "branch", "--show-current").stdout.strip() or git(here, "rev-parse", "--short", "HEAD").stdout.strip()

    def model():
        name = payload["model"]["display_name"]
        return name if isinstance(name, str) else ""

    def context():
        usage = payload["context_window"]["current_usage"]
        counts = [usage.get(k) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")]
        counts = [n for n in counts if isinstance(n, int) and not isinstance(n, bool)]
        if not counts:
            return ""
        used, limit = sum(counts), 0
        with contextlib.suppress(Exception):   # a setting of the wrong type is no limit
            limit = fresh_context(project) if project else 0
        if not limit:
            return pace_tokens(used)
        said = f"{pace_tokens(used)} of {pace_tokens(limit)}"
        color = 31 if used > limit else 33 if used * 5 >= limit * 4 else None
        return f"\x1b[{color}m{said}\x1b[0m" if color else said

    out = []
    for part in (lambda: quick_plain(os.path.basename(tree_top(here))), lambda: quick_plain(branch()),
                 lambda: quick_plain(model()), context):
        with contextlib.suppress(Exception):
            out.append(part())
    return " · ".join(p for p in out if p)


def statusline(given: str, after: str | None, root: str | None) -> str:
    """The status line: the session's line — or, in its place, what `after` printed (a status line the person
    had) — then the build that runs here, then this clone's heavy runs: the one in this session's folder
    first, the rest counted. Never fails."""
    try:
        payload = json.loads(given) if given.strip() else {}
    except ValueError:
        payload = {}
    payload = payload if isinstance(payload, dict) else {}
    space = payload.get("workspace")
    folders = (space.get("current_dir") if isinstance(space, dict) else None, payload.get("cwd"))
    here = next((f for f in folders if f and isinstance(f, str)), None) or os.getcwd()
    home = None
    with contextlib.suppress(Exception, SystemExit):   # SystemExit: a config that is not JSON
        found = root or find_root(here)
        home = Project(found, load=False) if found else None
    out = []
    if after:
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            done = subprocess.run(**shell(after), input=given, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=4)
            out += [line for line in done.stdout.rstrip("\n").split("\n") if line]
    else:
        with contextlib.suppress(Exception):
            line = session_line(payload, here, home)
            out += [line] if line else []
    with contextlib.suppress(Exception):
        if home:
            with contextlib.suppress(Exception):   # a build's odd state never hides the gate's line
                line = quick_line(home, quick_state(home))
                out += [line] if line else []
            rows = live_runs(home)
            if rows:
                mine = [r for r in rows if os.path.realpath(r.get("root") or "") == os.path.realpath(home.root)] or rows
                line = run_line(mine[0], rows=rows) + (f" · +{len(rows) - 1} more" if len(rows) > 1 else "")
                out.append(line + (" · machine busy" if machine_busy() else ""))
    return "\n".join(out)


def statusline_ours(command) -> bool:
    return bool(re.search(r"spry\.py'?\s+(?:hook\s+)?statusline\b", str(command or "")))


def statusline_install(project: Project, remove: bool = False) -> list:
    """Point Claude Code's status line at `spry.py hook statusline`, in `.claude/settings.local.json` of the
    main checkout — this person's, not committed. A status line already set is kept, in place of the session's line.
    `remove` puts back what was there."""
    common = git(project.root, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip()
    top = os.path.dirname(common) if os.path.basename(common) == ".git" else project.root
    path = os.path.normpath(os.path.join(top, ".claude", "settings.local.json")).replace(os.sep, "/")
    kept = os.path.join(pace_root(project), ".spry", "statusline.json")
    try:
        settings = json.loads(read(path)) if os.path.isfile(native(path)) else {}
    except ValueError:
        raise SystemExit(f"{path} is not valid JSON — fix it first")
    current = settings.get("statusLine")
    ours = isinstance(current, dict) and statusline_ours(current.get("command"))
    if remove:
        if not ours:
            return ["no spry status line here"]
        try:
            before = json.loads(read(kept))
        except (OSError, ValueError):
            before = None
        if before:
            settings["statusLine"] = before
        else:
            settings.pop("statusLine", None)
        write(path, json.dumps(settings, indent=2) + "\n")
        with contextlib.suppress(OSError):
            os.remove(native(kept))
        return [f"removed from {path}" + (" — your own status line is back" if before else "")]
    if ours:
        return [f"already on, in {path}"]
    previous = current if isinstance(current, dict) else None
    if previous is None:  # a status line from the project's or the person's own settings
        for other in (os.path.join(top, ".claude", "settings.json"), os.path.expanduser("~/.claude/settings.json")):
            with contextlib.suppress(OSError, ValueError, AttributeError):
                found = json.loads(read(other)).get("statusLine")
                if isinstance(found, dict) and found.get("command"):
                    previous = found
                    break
    tool = os.path.abspath(__file__)
    command = f"python3 {shlex.quote(tool)} statusline"
    if previous and previous.get("command"):
        command += f" --after {shlex.quote(str(previous['command']))}"
    if isinstance(current, dict):
        os.makedirs(native(os.path.dirname(kept)), exist_ok=True)
        write(kept, json.dumps(current) + "\n")
    settings["statusLine"] = {"type": "command", "command": command, "refreshInterval": STATUSLINE_REFRESH}
    os.makedirs(native(os.path.dirname(path)), exist_ok=True)
    write(path, json.dumps(settings, indent=2) + "\n")
    out = [f"wrote: the status line in {path}" + (" — yours stays, in place of spry's folder, branch, model and context; a run shows under it" if previous else "")]
    if git(top, "check-ignore", "-q", path).returncode != 0:
        out.append(f"– git does not ignore {path}: add it to .gitignore, or it is committed for everyone")
    return out + ["Claude Code shows it from the next session; `statusline --remove` takes it out"]


def run_command(command: str, cwd: str, timeout: int, env: dict | None = None):
    """(exit code, or None on a timeout; output). Its own process group, so a timeout or Ctrl-C
    stops the command's children too (pnpm → vitest workers) — none may keep running against a
    mutated file."""
    proc = subprocess.Popen(**shell(command), cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", start_new_session=True,
                            env={**os.environ, **env} if env else None)
    try:
        output, _ = proc.communicate(timeout=timeout)
    except BaseException as e:
        stop_group(proc)
        if isinstance(e, subprocess.TimeoutExpired):
            return None, ""
        raise
    return proc.returncode, output or ""


COLD_LOAD = [0.0, 0.0]   # seconds loading, seconds testing, over this run's cold test runs (CH-219)
COLD_LOAD_LOCK = threading.Lock()


def run_tests(project: Project, runner: dict, cwd: str, files: list, timeout: int, root: str | None = None,
              env: dict | None = None, names=None):
    """('pass' | 'fail' | 'broken' | 'timeout', last lines of output). `root` is the tree the files
    live in. `broken` is a non-zero exit with no failed test in the output."""
    code, output = run_command(runner_command(project, runner, cwd, files, root, names), cwd, timeout, env)
    if code is None:
        return "timeout", ""
    split = load_split(output)
    if split:   # a cold run's loading against its testing, for falsify's pace row (CH-219)
        with COLD_LOAD_LOCK:
            for load, tests in split.values():
                COLD_LOAD[0], COLD_LOAD[1] = COLD_LOAD[0] + load, COLD_LOAD[1] + tests
    tail = "\n".join(ANSI.sub("", output).strip().split("\n")[-5:])
    if code == 0:
        return "pass", tail
    return ("fail" if test_failed(runner, output) else "broken"), tail


def stop_group(proc: subprocess.Popen):
    try:
        if WINDOWS:  # no process groups: stop the shell and everything under it
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    finally:
        try:
            proc.kill()
        except OSError:
            pass
    proc.wait()


def describe(entry: dict) -> str:
    if entry.get("mutation"):
        return entry["mutation"]
    find = " ".join(entry["find"].split())
    return f"delete `{find}`" if not entry["with"] else f"`{find}` → `{' '.join(entry['with'].split())}`"


class Writer:
    """Writes files so no build cache can mistake one version for another.

    Every write gets its own whole-second mtime, later than the last. Build caches that judge
    "unchanged" by size and mtime (Python's .pyc among them) would otherwise run the previous
    mutation's compiled code when two mutations have the same size — a false `caught`."""

    def __init__(self):
        self.clock = int(time.time())
        self.lock = threading.Lock()

    def put(self, path: str, data: bytes):
        with open(native(path), "wb") as handle:
            handle.write(data)
        with self.lock:
            self.clock = max(self.clock + 1, int(time.time()))
            stamp = self.clock
        os.utime(native(path), (stamp, stamp))


def mutate(entry: dict, original: bytes) -> bytes:
    text = original.decode("utf-8")
    return text.replace(in_line_endings(original, entry["find"]), in_line_endings(original, entry["with"]), 1).encode("utf-8")


def in_tree(project: Project, root: str, cwd: str) -> str:
    """The same folder as `cwd` (under the project root), inside another tree."""
    return os.path.join(root, os.path.relpath(cwd, project.root))


GENERIC_STEMS = ("index", "__init__", "mod", "main", "lib")


def source_name(path: str) -> str:
    """What a test would call this source file: its name without the extension, or its folder's
    when the name says nothing (`index.ts`, `__init__.py`)."""
    stem = os.path.splitext(os.path.basename(path))[0]
    return os.path.basename(os.path.dirname(path)) if stem in GENERIC_STEMS else stem


def naming_tests(project: Project, path: str, tests: list) -> list:
    """The test files among `tests` that name this source file."""
    stem = source_name(path)
    if not stem:
        return []
    word = re.compile(r"(?<![\w-])" + re.escape(stem) + r"(?![\w-])")
    out = []
    for rel in tests:
        try:
            if word.search(read(os.path.join(project.root, rel))):
                out.append(rel)
        except (OSError, UnicodeDecodeError):
            pass
    return out


# A survivor of its changed tests run by name, whose whole files have not run yet: never a row (`falsify_before`).
NAMES_ONLY = "by name only, the whole files not yet run"


# The changed tests missed a control at the fork as they do now: the branch lost nothing that noticed it,
# whatever the untouched tests do. `merge-check` passes it.
NOTHING_LOST = "missed by the changed tests at {ref} too: nothing they noticed was lost"
NOTHING_LOST_ROW = re.compile(r"missed by the changed tests at \S+ too: nothing they noticed was lost")
# A survivor the time ran out on before `--before` checked it: a row, so the piece's work is kept, that
# `merge-check` blocks and the next piece runs again (`falsify_pending_keys`).
PENDING = "pending: not yet checked at {ref} — the same command again checks it"
PENDING_ROW = re.compile(r"^survived\s*(?:—|–|--|-|:)\s*pending:")


def likely_first(project: Project, entry: dict) -> list:
    """The control's tests in tiers: those that name its source file first, then the rest.
    One failure is enough, so a cheap tier that catches it saves running a criterion's every test."""
    tests = entry.get("_tests") or []
    first = naming_tests(project, entry.get("file") or "", tests)
    rest = [rel for rel in tests if rel not in first]
    return [tier for tier in (first, rest) if tier] or [tests]


def run_control(project: Project, entry: dict, table: list, timeout: int, red: dict, root: str,
                env: dict | None = None, warm=None) -> tuple:
    """Run the tests one mutated control should fail, in the tree at `root`. Returns (result, note).
    `caught` only when a test failed: a run that broke before any test did proves nothing. `warm`: the
    slot's warm runners (CH-165), which run the groups they are ready for."""
    outcomes, notes = [], []
    if warm is not None and warm.left_out(entry):  # map: no test file ran its lines, so none can notice it
        warm.say(f"map · `{entry['control']}` — no test ran its lines: survived, not run")
        return "survived", ""
    if entry.get("names"):  # the tests a change touched, by name: a catch there spares the whole files
        named = []
        for key, files in group_files(project, entry.get("_tests") or []).items():
            if key not in red and table[key[0]].get("named"):  # warm or cold, only where the runner names tests
                hot = warm is not None and warm.ready(key)
                outcome, tail = run_group(project, table, key, files, timeout, root, env, warm, names=entry["names"])
                if outcome == "fail":
                    return "caught", ""
                if hot and (outcome == "timeout" or tail.startswith("the warm runner died")):  # never a second wait
                    return "unreliable", "timed out" if outcome == "timeout" else f"failed, but no test did: {tail}"
                named.append(outcome)  # a warm run by name in which no test ran is a miss, never a pass
            else:
                named.append(None)
        # `run --before`: the whole files wait until the same tests, as they were at the fork, are known to notice
        if entry.get("_names_only") and named and all(o == "pass" for o in named):
            return "survived", NAMES_ONLY
    elif warm is not None:  # on a warm runner, the tests citing its criteria first — when they pass unmutated
        ids = warm_ids(project, entry["expect"])
        for key, files in group_files(project, entry.get("_tests") or []).items() if ids else ():
            files = warm.narrow(key, files)
            if files and key not in red and warm.ready(key) and warm.cites_green(key, files, ids):
                outcome, tail = run_group(project, table, key, files, timeout, root, env, warm, cite=ids)
                if outcome == "fail":
                    return "caught", ""
                if outcome == "timeout" or tail.startswith("the warm runner died"):  # never a second wait, cold
                    return "unreliable", "timed out" if outcome == "timeout" else f"failed, but no test did: {tail}"
    for tier in likely_first(project, entry):
        for key, files in group_files(project, tier).items():
            if key in red:
                outcomes.append("unreliable")
                notes.append(red[key])
                continue
            if warm is not None:
                files = warm.narrow(key, files)
                if not files:  # map: no file of this group ran the control's lines in this tier
                    continue
            outcome, tail = run_group(project, table, key, files, timeout, root, env, warm)
            outcomes.append({"fail": "caught", "pass": "survived"}.get(outcome, "unreliable"))
            if outcome == "timeout":
                notes.append("timed out")
            if outcome == "broken":
                notes.append("failed, but no test did" + (f": {tail.splitlines()[-1]}" if tail else ""))
            if outcome == "fail":
                break
        if "caught" in outcomes:
            break
    if "caught" in outcomes:
        return "caught", "; ".join(notes)
    if "survived" in outcomes and "unreliable" not in outcomes:
        return "survived", "; ".join(notes)
    return "unreliable", "; ".join(notes)


def baseline(project: Project, groups: dict, table: list, timeout: int, root: str, say, env: dict | None = None) -> dict:
    """{group key: why it is red} for every group whose tests fail before anything is changed.
    A red group is said with the runner's command and the last line it printed."""
    red = {}
    for key, files in groups.items():
        outcome, tail = run_tests(project, table[key[0]], in_tree(project, root, key[1]), files, timeout, root, env)
        last = tail.splitlines()[-1] if tail else ""
        why = ""
        if outcome != "pass":
            red[key] = f"baseline {outcome}" + (f": {last}" if last else "")
            why = f" · `{table[key[0]]['command']}`" + (f" — {last}" if last else "")
        say(f"baseline {'green' if outcome == 'pass' else outcome} · {len(files)} test files{why}")
    return red


def cold_first(groups: dict, commands: dict) -> dict:
    """The groups whose cold baseline runs before any control: all of them with `--compare`, else those
    no warm runner serves. A warm group's baseline is its warm one; its cold one runs only if it goes cold."""
    if WARM_COMPARE[0] is not None:
        return groups
    return {key: files for key, files in groups.items() if key[0] not in commands}


def warm_live(live: list, reds: dict, warms: dict, envs: dict, table: list, say) -> list:
    """The slots still in use once each slot's warm runners are set up. A warm group that went cold ran its
    cold baseline then; red in one slot where another is green, that slot is broken itself, as
    `slot_baselines` decides, and is left out — its drivers stopped. A `"parallel": false` group runs in
    the first slot only, so it decides nothing here."""
    apart = {tree: {k for k in reds[tree] if table[k[0]].get("parallel") is not False} for tree in live}
    everywhere = set.intersection(*apart.values())
    keep = [tree for tree in live if apart[tree] == everywhere] or list(live)
    for tree in live:
        if tree not in keep:
            key = next(k for k in apart[tree] if k not in everywhere)
            say(f"slot {envs[tree]['SPRY_FALSIFY_SLOT']} left out — {reds[tree][key]} — its controls run in the other slots")
            warm_close([warms.pop(tree, None)])
    return keep


def slot_baselines(project: Project, groups: dict, table: list, timeout: int, trees: list, envs: dict, say) -> tuple:
    """(the slots to use, {slot: {group key: why it is red}}). The baseline runs in every slot, all
    at once, so a slot that is not ready is found before a control is given to it.

    A group red in every slot is the tests' own failure: its controls are `unreliable`, as in a
    serial run. A slot red where another is green is broken itself (its set-up, a dependency it
    lacks): it is named once and left out, and the other slots run its controls. A runner with
    `"parallel": false` shares something between slots, so its baseline runs once, in one slot."""
    from concurrent.futures import ThreadPoolExecutor

    apart = {key: files for key, files in groups.items() if table[key[0]].get("parallel") is not False}
    said = {tree: [] for tree in trees}
    with ThreadPoolExecutor(max_workers=len(trees)) as pool:
        futures = [pool.submit(baseline, project, apart, table, timeout, tree, said[tree].append, envs[tree])
                   for tree in trees]
        try:
            reds = {tree: future.result() for tree, future in zip(trees, futures)}
        except BaseException:
            pool.shutdown(wait=True, cancel_futures=True)
            raise
    everywhere = set.intersection(*(set(red) for red in reds.values()))
    live = [tree for tree in trees if set(reds[tree]) == everywhere]
    if not live:  # each slot red on something of its own: none is a reference for the others
        live = list(trees)
    for line in said[live[0]]:
        say(line)
    for tree in trees:
        if tree not in live:
            line = next(l for key, l in zip(apart, said[tree]) if key in reds[tree] and key not in everywhere)
            say(f"slot {envs[tree]['SPRY_FALSIFY_SLOT']} left out — {line} — its controls run in the other slots")
    together = {key: files for key, files in groups.items() if key not in apart}
    if together:
        red = baseline(project, together, table, timeout, live[0], say, envs[live[0]])
        for tree in live:
            reds[tree] = {**reds[tree], **red}
    return live, reds


def shared_paths(project: Project) -> list:
    """Untracked folders each worktree borrows from the main tree: installed dependencies."""
    names = set(DEFAULT_SHARE)
    found = list(project.config.get("falsify", {}).get("share", []))
    for dirpath, dirnames, _files in walk_dir(project.root):
        depth = os.path.relpath(dirpath, project.root).count(os.sep)
        keep = []
        for d in dirnames:
            if d in names:
                found.append(os.path.relpath(os.path.join(dirpath, d), project.root))
            elif not d.startswith(".") and d not in SKIP_DIRS and depth < 3:
                keep.append(d)
        dirnames[:] = keep
    return sorted(set(found))


def borrow(project: Project, source: str, link: str, rel: str):
    """Give a worktree the main tree's installed dependencies: linked, unless a stack module's
    `borrow` hook handles the folder itself."""
    if any(m.borrow and m.borrow(project, source, link, rel) for m in STACK_MODULES):
        return
    try:
        os.symlink(source, link, target_is_directory=os.path.isdir(native(source)))
    except OSError:
        if not WINDOWS:
            raise
        # A symlink needs Developer Mode or an administrator on Windows; a junction needs neither.
        done = subprocess.run(["cmd", "/c", "mklink", "/J", os.path.normpath(link),
                               os.path.normpath(os.path.abspath(source))], capture_output=True, text=True)
        if done.returncode != 0:
            raise PlanError(f"cannot link {rel} into a worktree ({done.stdout.strip() or done.stderr.strip()}) — "
                            "turn on Developer Mode, or set falsify.parallel to false")


def is_link(path: str) -> bool:
    """A symlink or a Windows junction — anything whose removal must not reach what it points at."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return os.path.islink(path) or getattr(st, "st_reparse_tag", 0) == 0xA0000003  # a mount point


def unborrow(link: str) -> bool:
    """Remove a borrowed link itself, never its target. False when it could not be removed."""
    if not is_link(link):
        return not os.path.lexists(link) or not WINDOWS  # a copy a hook made holds only links on POSIX
    try:
        os.unlink(link)
    except OSError:
        try:
            os.rmdir(link)  # a junction or a directory symlink on Windows
        except OSError:
            return False
    return True


def parallel_blocker(project: Project, plan: list):
    """Why a worktree would not see what the main tree has — or None when parallel is safe."""
    status = git(project.root, "status", "--porcelain", "--untracked-files=no")
    if status.returncode != 0:
        return "not a git repository"
    if status.stdout.strip():
        return "tracked files have uncommitted changes, which a worktree would not see"
    for path in sorted({f for e in plan for f in e["_tests"]}):
        if git(project.root, "ls-files", "--error-unmatch", "--", path).returncode != 0:
            return f"{path} is not committed, so a worktree would not have it"
    return next((why for m in STACK_MODULES if m.parallel_blocker and (why := m.parallel_blocker(project, plan))), None)


def jobs_for(project: Project, wanted, controls: int) -> int:
    setting = wanted if wanted is not None else project.config.get("falsify", {}).get("parallel", default("falsify.parallel"))
    if setting is True:
        setting = max(2, (os.cpu_count() or 2) // 2)
    try:
        jobs = int(setting or 1)
    except (TypeError, ValueError):
        raise PlanError(f"falsify.parallel must be true, false or a number, not {setting!r}")
    return max(1, min(jobs, controls))


WIDE_CONTROL = 20


def plan_whole(plan: list) -> bool:
    """A plan from `suggest --whole`: its controls run whole test files, so they take far longer each."""
    return any(e.get("whole") or e.get("names") for e in plan)


def falsify_per_control(project: Project, whole: bool = False, warm: bool = False):
    """The median seconds a control took over the last five recorded runs of the same kind — `--whole`
    or not, warm or cold — or None. One median for both printed 9s a control for a `--whole` run that
    took 70–150s. A run with no `mode` ran cold. A warm run with no warm run recorded yet takes the
    cold median, an upper bound. A `--compare` run, which ran each control both ways, counts for neither."""
    per = []
    for row in reversed(pace_steps(project)):
        modes = row.get("mode").values() if isinstance(row.get("mode"), dict) else ()
        ran_warm = "warm" in modes
        if "compare" in modes:
            continue
        if row.get("command") == "falsify" and isinstance(row.get("seconds"), (int, float)) \
                and isinstance(row.get("controls"), int) and row["controls"] > 0 and bool(row.get("whole")) == whole \
                and ran_warm == warm:
            per.append(row["seconds"] / row["controls"])
            if len(per) == 5:
                break
    if not per and warm:
        return falsify_per_control(project, whole, False)
    return sorted(per)[len(per) // 2] if per else None


def plan_warm(project: Project, plan: list) -> bool:
    """Will this plan try a warm runner? A runner its tests run under has `warm`, `--no-warm` was not
    given, not Windows."""
    if WARM_OFF[0] or WINDOWS or not plan:
        return False
    table = runners(project)
    used = {index for index, _cwd in group_files(project, [f for e in plan for f in e.get("_tests") or []])}
    return any(str(table[i].get("warm") or "").strip() and not warm_why_not(table[i]) for i in used)


def falsify_estimate(project: Project, plan: list) -> str:
    """What a plan will cost, said before the heavy lock is taken: its controls, the test-file runs
    they ask for, and — from the median seconds a control took over the last five recorded runs —
    about how long. A plan of days is stopped before it holds every other session's `gate`."""
    gaps = [e for e in plan if e.get("unreached")]   # recorded with nothing run (CH-197)
    plan = [e for e in plan if not e.get("unreached")]
    runs = sum(len(e["_tests"] if "_tests" in e else e.get("files") or []) for e in plan)
    out = f"{len(plan)} control{'s' if len(plan) != 1 else ''} · {runs} test-file run{'s' if runs != 1 else ''}"
    if gaps:
        out += f" · {len(gaps)} unreached, recorded unrun"
    each = falsify_per_control(project, plan_whole(plan), plan_warm(project, plan))
    if each is not None and plan:
        out += f" · about {duration(each * len(plan))} at {duration(each)} a control, as the last runs took"
    return out


def falsify_seconds(project: Project, plan: list):
    """About how long a plan takes, for the lock's slots; None when no run was recorded."""
    each = falsify_per_control(project, plan_whole(plan), plan_warm(project, plan))
    return None if each is None else each * len(plan)


def falsify_run(project: Project, plan_path: str, dry: bool = False, say=print, jobs=None, stop=None,
                done: set | frozenset = frozenset(), before: str | None = None) -> list:
    """Run a plan. Returns [(entry, result, note)], result caught | survived | unreliable.
    `stop()` true: no control starts after it — a run in pieces (`--for`); the controls it left are
    not in the result. `done`: row keys already recorded — those controls are left out.
    `before`: `falsify_before` runs next — a control with `names` whose changed tests are named at the
    fork too runs only those here; its whole files run after, only if those tests noticed it there."""
    whole = load_plan(project, plan_path)
    if done:
        left = [e for e in whole if control_key(e["file"], e["find"]) not in done]
        if len(left) < len(whole):
            said = len(whole) - len(left)
            say(f"skipped {said} control{'s' if said != 1 else ''} with a row already — `--again` runs them")
        if not left:
            say("every control has a row — nothing left to run")
            return []
        whole = left
    plan = [e for e in whole if not e["_unnamed"]]
    table = runners(project)
    timeout = int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout")))
    groups = group_files(project, [f for e in plan for f in e["_tests"]])
    unnamed = {id(e): (e, "survived", UNREACHED if e.get("unreached") else f"no test names {source_name(e['file'])}")
               for e in whole if e["_unnamed"]}
    for entry, _result, note in unnamed.values():
        if entry.get("unreached"):
            say(f"not run: `{entry['control']}` — {note}: no test that could notice it ran the line; write one that "
                "does, commit it, and delete `\"unreached\": true` from the control (or run suggest again) — or "
                "write the reason after the row's note, for a person to accept at the merge")
            continue
        say(f"not run: `{entry['control']}` — {note} among those citing {', '.join(entry['expect'])}; "
            "write one that does, or remove `files` from the control to run them all")
    for entry in plan:
        if len(entry["_tests"]) > WIDE_CONTROL and not entry.get("files"):
            say(f"wide: `{entry['control']}` may run {len(entry['_tests'])} test files — the ones naming "
                f"{os.path.basename(entry['file'])} run first; list the ones that matter under `files` to cap it")
    jobs = jobs_for(project, jobs, len(plan))
    if jobs > 1:
        blocker = parallel_blocker(project, plan)
        if blocker:
            say(f"serial: {blocker}")
            jobs = 1
    if before and not dry:
        names_first(project, plan, fork_of(project, before))
    say("estimate · " + falsify_estimate(project, plan))
    if dry:
        say(f"{jobs} worktrees in parallel" if jobs > 1 else "serial, in this tree")
        for (index, cwd), files in groups.items():
            say(f"baseline · runner {index + 1} · {project.rel(cwd) if cwd != project.root else '.'} · {len(files)} test files")
        if plan_warm(project, plan):
            for index in sorted({key[0] for key in groups}):
                if str(table[index].get("warm") or "").strip() and not warm_why_not(table[index]):
                    say(f"warm · runner {index + 1} · `{table[index]['warm']}`, if it passes its checks")
        for entry in plan:
            say(f"would remove: {entry['control']} — {describe(entry)} — then run {', '.join(entry['_tests'])}")
        return []
    if not plan:
        return [unnamed[id(e)] for e in whole]
    stopped = False
    with term_as_interrupt():
        try:
            # The wait is before the first command starts, so it never counts against `falsify.timeout`.
            with heavy_lock(project, "falsify run", say, falsify_seconds(project, plan)):
                run_note(step="controls", k=0, n=len(plan), jobs=jobs,
                         each=falsify_per_control(project, plan_whole(plan), plan_warm(project, plan)))
                if jobs > 1:
                    results = falsify_parallel(project, plan, table, timeout, groups, jobs, say, stop=stop)
                else:
                    results = falsify_serial(project, plan, table, timeout, groups, say, stop=stop)
        except Interrupted as e:
            results, stopped = e.results, True
    dirty = [e["file"] for e in plan if not git_clean(project.root, e["file"])]
    if dirty:
        raise PlanError("after the run these files are not as committed — check them now: " + ", ".join(dirty))
    ran = iter(results)
    out = [unnamed[id(e)] if e["_unnamed"] else next(ran) for e in whole]
    if stopped:
        raise Interrupted([r for r in out if r is not None])
    left = sum(1 for r in out if r is None)
    if left:
        say(f"time is up: {len(out) - left} of {len(out)} controls ran, {left} left — the same command again runs "
            "the rest; it skips every control with a row")
    return [r for r in out if r is not None]


def fork_of(project: Project, ref: str) -> str:
    """Where this branch left `ref`."""
    commit = git(project.root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").stdout.strip()
    if not commit:
        raise PlanError(f"--before {ref} is not a commit here")
    return git(project.root, "merge-base", commit, "HEAD").stdout.strip() or commit


def at_fork(project: Project, entry: dict, fork: str) -> list | None:
    """The control's test files that are there at `fork`, when its line is there once too; else None."""
    prefix = git_prefix(project.root)
    there = [f for f in entry["_tests"] if git(project.root, "cat-file", "-e", f"{fork}:{prefix}{f}").returncode == 0]
    shown = git(project.root, "show", f"{fork}:{prefix}{entry['file']}")
    return there if there and shown.returncode == 0 and shown.stdout.count(entry["find"]) == 1 else None


def names_first(project: Project, plan: list, fork: str) -> None:
    """Mark each control with `names` that `falsify_before` can check by name: its changed tests, as
    they were at `fork` — so a test the branch renamed or deleted is among them. A file whose change
    sat outside any test (both None) has no names, so its control keeps the whole files."""
    touched = None
    for entry in plan:
        if not entry.get("names") or at_fork(project, entry, fork) is None:
            continue
        if touched is None:
            touched = touched_tests(project, fork)
        were = [touched.get(t) for t in entry["_tests"] if t in touched]
        if not were or any(w[0] is None for w in were):
            continue
        base = set().union(*(w[0] for w in were))
        if base:
            entry["_names_only"], entry["_base_names"] = True, sorted(base)


def falsify_before(project: Project, results: list, ref: str, say=print, jobs=None, stop=None) -> list:
    """`run --before <ref>`: each bare survivor runs again on the code at `ref` — where the branch left the
    main branch — with the tests as they were there. Caught there, the branch lost the test that noticed:
    `survived — caught at <ref>`, which `merge-check` blocks. Survived there too, nothing was lost:
    `survived — survived at <ref> too`, a person's to accept. Anything else stays a bare `survived`.

    A survivor run by name only (`NAMES_ONLY`) runs by its names at the fork. Missed there too, nothing
    was lost (`NOTHING_LOST`): the tests the branch did not touch are the same on both sides. Caught or
    unsure there, its whole files run here: a test the branch kept may still notice — `caught` — and only
    when none does was the test lost. Most controls stop before any whole file."""
    fork = fork_of(project, ref)
    again = []
    for n, (entry, result, note) in enumerate(results):
        if result != "survived" or entry.get("_unnamed"):
            continue
        there = at_fork(project, entry, fork)
        if there is None:
            continue
        if note == NAMES_ONLY:
            again.append((n, dict(entry, _tests=there, names=entry["_base_names"], _names_only=True)))
        else:  # names are this branch's: the whole files there
            again.append((n, dict(entry, _tests=there, names=None, _names_only=False)))
    out = list(results)
    if not again:
        return out
    say(f"before · {len(again)} survivor{'s' if len(again) != 1 else ''} again at {ref} ({fork[:9]})")
    table = runners(project)
    timeout = int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout")))
    plan = [e for _n, e in again]
    groups = group_files(project, [f for e in plan for f in e["_tests"]])
    whole, resolved, stopped = [], set(), False
    lost = f"caught at {ref}: this branch lost the test that noticed"

    def at_base(ran):
        for (n, _e), got in zip(again, ran):
            entry, by_name = results[n][0], results[n][2] == NAMES_ONLY
            if got is None:  # not run: the time was up, or the run was stopped
                continue
            if got[1] == "survived" and got[2] == NAMES_ONLY:  # what the changed tests missed there, no test lost
                out[n] = (entry, "survived", NOTHING_LOST.format(ref=ref))
            elif got[1] == "survived":
                out[n] = (entry, "survived", f"survived at {ref} too")
            elif by_name:  # noticed (or unsure) at the fork: the whole files here decide
                whole.append((n, got[1]))
                continue
            elif got[1] == "caught":
                out[n] = (entry, "survived", lost)
            resolved.add(n)

    def here(ran):
        for (n, there), got in zip(whole, ran):
            if got is not None:
                entry = results[n][0]
                out[n] = (entry, "survived", lost if there == "caught" else "") if got[1] == "survived" \
                    else (entry, got[1], got[2])
                resolved.add(n)

    WARM_MAP_OFF[0] = True  # a test the branch removed may be what reached a line: every file runs at the fork
    try:
        with term_as_interrupt(), heavy_lock(project, "falsify run", say, falsify_seconds(project, plan)):
            jobs = jobs_for(project, jobs, len(plan))
            run_note(step="survivors again", k=0, n=len(plan), jobs=jobs,
                         each=falsify_per_control(project, plan_whole(plan), plan_warm(project, plan)))
            try:
                ran = falsify_parallel(project, plan, table, timeout, groups, jobs, say, commit=fork, stop=stop)
            except Interrupted as e:
                at_base(e.results)
                raise
            at_base(ran)
            if whole:
                heads = [dict(results[n][0], names=None, _names_only=False) for n, _r in whole]
                say(f"whole · {len(heads)} noticed at {ref}: their whole files here")
                jobs = jobs_for(project, jobs, len(heads))
                run_note(step="whole files", k=0, n=len(heads), each=falsify_per_control(project, True), jobs=jobs)
                try:
                    ran = falsify_parallel(project, heads, table, timeout,
                                           group_files(project, [f for e in heads for f in e["_tests"]]), jobs, say, stop=stop)
                except Interrupted as e:
                    here(e.results)
                    raise
                here(ran)
    except KeyboardInterrupt:
        stopped = True
    finally:
        WARM_MAP_OFF[0] = False
    for n, _e in again:  # the time was up, or the run stopped: a row that blocks, which the next run checks again
        if n not in resolved:
            out[n] = (results[n][0], "survived", PENDING.format(ref=ref))
    cut = sum(1 for _e, r, n in out if r == "survived" and n.startswith("pending:"))
    if cut:
        say(f"{'stopped' if stopped else 'time is up'}: {cut} survivor{'s' if cut != 1 else ''} not yet checked at {ref} "
            "— recorded as pending, which blocks the merge; the same command again checks only those")
    if stopped:
        raise Interrupted(out)
    return out


def falsify_pending(project: Project, results: list, ref: str) -> list:
    """A run stopped before `--before` began: each survivor it would have checked is pending."""
    fork = fork_of(project, ref)
    return [(e, "survived", PENDING.format(ref=ref))
            if r == "survived" and not e.get("_unnamed") and at_fork(project, e, fork) is not None else (e, r, n)
            for e, r, n in results]


def slot_env(slot: int, slots: int) -> dict:
    """What every command in a slot sees, so a project can give each slot its own database and port."""
    return {"SPRY_FALSIFY_SLOT": str(slot), "SPRY_FALSIFY_SLOTS": str(slots)}


def slot_setup(project: Project) -> tuple:
    """(key, command) that readies a slot: `worktrees.setup`, which isolates a worktree and a slot the
    same way, else `falsify.setup`, its older name."""
    for key, block in (("worktrees.setup", project.config.get("worktrees")), ("falsify.setup", project.config.get("falsify"))):
        command = str((block or {}).get("setup") or "") if isinstance(block, dict) else ""
        if command:
            return key, command
    return "", ""


def prepare_slot(project: Project, cwd: str, env: dict, timeout: int, say):
    """Run the slot set-up once in a slot, before its first test. A failure stops the run: a slot
    that is not ready would turn every control after it into a result."""
    key, command = slot_setup(project)
    if not command:
        return
    code, output = run_command(command, cwd, timeout, env)
    slot = env["SPRY_FALSIFY_SLOT"]
    if code != 0:
        last = ANSI.sub("", output).strip().split("\n")[-1]
        why = "timed out" if code is None else f"exit {code}" + (f": {last}" if last else "")
        raise PlanError(f"{key} failed in slot {slot} ({why}) — no control was run")
    say(f"setup · slot {slot}")


def falsify_serial(project: Project, plan: list, table: list, timeout: int, groups: dict, say, stop=None) -> list:
    """One control at a time, in this tree; every file restored, whatever happens. A control not
    started before `stop()` is None in the result."""
    env = {**slot_env(1, 1), **worktree_env(project)}
    prepare_slot(project, project.root, env, timeout, say)
    commands = warm_indexes(project, table, say, {key[0] for key in groups})
    red = baseline(project, cold_first(groups, commands), table, timeout, project.root, say, env)
    writer, results, touched, warm = Writer(), [], {}, None

    def restore():
        for path, data in touched.items():
            writer.put(path, data)
            if warm is not None:
                warm.wrote(path)
        touched.clear()

    try:
        if commands:
            warm = warm_slot(project, table, commands, project.root, env, timeout, writer, say, groups, red, plan)
        for entry in plan:
            if stop and stop():
                results.append(None)
                continue
            if warm is not None:  # drivers start only here, between controls, every file as committed
                warm.prepare(entry, red)
            target = os.path.join(project.root, entry["file"])
            with open(native(target), "rb") as handle:
                original = handle.read()
            touched[target] = original
            writer.put(target, mutate(entry, original))
            if warm is not None:
                warm.wrote(target)
            try:
                result, note = control_once(project, entry, table, timeout, red, project.root, env, warm)
            finally:
                restore()
            if warm is not None:
                warm.after(result)
            results.append((entry, result, note))
            run_control_done()
            say(f"{result}: {entry['control']}")
    except KeyboardInterrupt:  # the control it was running is not finished; those before it are
        raise Interrupted(results + [None] * (len(plan) - len(results))) from None
    finally:
        restore()  # every file first, then the drivers
        cut = warm_close([warm])
    if cut:  # stopped while the drivers closed: every control finished, so every row is kept
        raise Interrupted(results)
    return results


def falsify_home(project: Project) -> str:
    """Where this checkout's worktrees are kept between runs: outside the repository, one per checkout."""
    key = hashlib.sha1(os.path.realpath(project.root).encode("utf-8")).hexdigest()[:8]
    return os.path.join(tempfile.gettempdir(), f"spry-falsify-{key}")


def take_home(home: str):
    """Claim the kept worktrees for this run: an open, locked file, or None while another run of this
    checkout holds them. The system lets go of the lock when the process ends, however it ends."""
    os.makedirs(native(home), exist_ok=True)
    handle = open(native(os.path.join(home, "lock")), "a+")
    try:
        if WINDOWS:
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def drop_links(tree: str):
    """Remove every link and junction in a tree without following one. Windows only needs it: git
    there walks into a junction as if it were a folder, and would clean the main tree through it."""
    for dirpath, dirnames, filenames in os.walk(tree):
        keep = []
        for name in dirnames:
            path = os.path.join(dirpath, name)
            if is_link(path):
                unborrow(path)
            elif name != ".git":
                keep.append(name)
        dirnames[:] = keep
        for name in filenames:
            if is_link(os.path.join(dirpath, name)):
                unborrow(os.path.join(dirpath, name))


def reset_tree(tree: str, commit: str) -> bool:
    """A kept worktree made exactly like a fresh one at `commit`: tracked files checked out, every
    untracked and ignored file gone — no build output from an older commit survives into this run.
    Files that did not change keep their identity, so a virus scanner does not read them again."""
    # Only a tree that is still its own worktree: without its `.git` file, git would look upward and
    # reset whatever repository holds the temporary folder.
    top = git(tree, "rev-parse", "--show-toplevel").stdout.strip()
    if not os.path.isfile(native(os.path.join(tree, ".git"))) or os.path.realpath(top) != os.path.realpath(tree):
        return False
    if WINDOWS:
        drop_links(tree)
    return (git(tree, "checkout", "-q", "-f", "--detach", commit).returncode == 0
            and git(tree, "clean", "-q", "-ffdx").returncode == 0)


def registered_worktrees(project: Project) -> set:
    done = git(project.root, "worktree", "list", "--porcelain")
    return {os.path.realpath(line[len("worktree "):]) for line in done.stdout.splitlines()
            if line.startswith("worktree ")}


def falsify_parallel(project: Project, plan: list, table: list, timeout: int, groups: dict, jobs: int, say,
                     commit: str | None = None, stop=None) -> list:
    """Controls spread over `jobs` git worktrees of HEAD. This tree is never written to.

    The baseline runs inside the worktrees, not here: something every worktree lacks that the tests
    need (a dependency not shared, a generated file) must show as a red baseline — `unreliable` —
    never as every control `caught`. A worktree red by itself is left out (`slot_baselines`).

    The worktrees are kept between runs (`falsify.keep_worktrees`) and reset at the start of each:
    a fresh one is cold — a virus scanner reads every file it holds on the first run."""
    from concurrent.futures import ThreadPoolExecutor
    import queue

    commit = commit or git(project.root, "rev-parse", "HEAD").stdout.strip()
    home = falsify_home(project) if project.config.get("falsify", {}).get("keep_worktrees", default("falsify.keep_worktrees")) is not False else None
    held = take_home(home) if home else None
    if home and not held:
        say("another run holds the kept worktrees — fresh ones for this run")
        home = None
    if home:  # forget kept worktrees a temporary-folder cleaner deleted, or `worktree add` refuses them
        git(project.root, "worktree", "prune")
    parent = home or tempfile.mkdtemp(prefix=SLOT_PREFIX + "run-")
    if not home:  # held for the run, so `worktree prune` leaves these trees alone while it lasts
        held = take_home(parent)
    trees, made, writer, lock, envs, results, warms, cut = [], [], Writer(), threading.Lock(), {}, {}, {}, False
    where = worktree_env(project)
    share = shared_paths(project)
    prefix = git_prefix(project.root)
    try:
        listed, reused = registered_worktrees(project) if home else set(), 0
        for n in range(jobs):
            tree = os.path.join(parent, f"w{n + 1}")
            if home and os.path.realpath(tree) in listed and reset_tree(tree, commit):
                reused += 1
            else:
                if os.path.lexists(native(tree)):  # not a worktree of this checkout, or would not reset
                    if WINDOWS:
                        drop_links(tree)
                    git(project.root, "worktree", "remove", "--force", tree)
                    shutil.rmtree(native(tree), ignore_errors=True)
                    git(project.root, "worktree", "prune")
                done = git(project.root, "worktree", "add", "--detach", "-q", tree, commit)
                if done.returncode != 0:
                    raise PlanError(f"git worktree add failed: {done.stderr.strip()}")
            made.append(tree)
            tree = os.path.join(tree, prefix)
            trees.append(tree)
            envs[tree] = {**slot_env(n + 1, jobs), **WORKTREE_ENV, **where}
            for rel in share:
                link = os.path.join(tree, rel)
                if not os.path.exists(native(link)):
                    os.makedirs(native(os.path.dirname(link)), exist_ok=True)
                    borrow(project, os.path.join(project.root, rel), link, rel)
        kept = f" · {reused} kept from the last run" if reused else ""
        say(f"{jobs} worktrees{kept} · sharing {', '.join(share) or 'nothing'}")
        for tree in trees:
            prepare_slot(project, tree, envs[tree], timeout, say)
        commands = warm_indexes(project, table, say, {key[0] for key in groups})
        live, reds = slot_baselines(project, cold_first(groups, commands), table, timeout, trees, envs, say)
        if commands:  # a runner with `"parallel": false` gets its one driver in the first live slot
            apart = {key: files for key, files in groups.items() if table[key[0]].get("parallel") is not False}

            def set_up(tree):
                slot = envs[tree]["SPRY_FALSIFY_SLOT"]

                def told(line):
                    if tree == live[0] or "cold" in line or line.startswith("map ·"):
                        with lock:
                            say(line if tree == live[0] else f"slot {slot} · {line}")
                # every slot knows the `"parallel": false` groups: if the first slot is left out, the next
                # runs their cold baseline before running them
                return warm_slot(project, table, commands, tree, envs[tree], timeout, writer, told,
                                 groups, reds[tree], plan, groups if tree == live[0] else apart, len(live))

            with ThreadPoolExecutor(max_workers=len(live)) as pool:
                futures = {tree: pool.submit(set_up, tree) for tree in live}
                try:
                    for tree, future in futures.items():
                        warms[tree] = future.result()
                except BaseException:  # the slots set up so far are closed with the rest, below
                    pool.shutdown(wait=True, cancel_futures=True)
                    for tree, future in futures.items():
                        if tree not in warms and future.done() and not future.cancelled() and future.exception() is None:
                            warms[tree] = future.result()
                    raise
            live = warm_live(live, reds, warms, envs, table, say)

        def serial_only(entry):
            keys = group_files(project, entry["_tests"])
            return any(table[index].get("parallel") is False for index, _cwd in keys)

        free = queue.Queue()
        for tree in live:
            free.put(tree)

        def one(entry, pinned=None):
            tree = pinned or free.get()
            if stop and stop():  # no control starts once the time is up
                if not pinned:
                    free.put(tree)
                return None
            target = os.path.join(tree, entry["file"])
            warm = warms.get(tree)
            try:
                if warm is not None:  # drivers start only here, between controls, every file as committed
                    warm.prepare(entry, reds[tree])
                with open(native(target), "rb") as handle:
                    original = handle.read()
                writer.put(target, mutate(entry, original))
                if warm is not None:
                    warm.wrote(target)
                try:
                    got = control_once(project, entry, table, timeout, reds[tree], tree, envs[tree], warm)
                finally:
                    writer.put(target, original)
                    if warm is not None:
                        warm.wrote(target)
                if warm is not None:
                    warm.after(got[0])
                return got
            finally:
                if not pinned:
                    free.put(tree)

        pool_entries = [(i, e) for i, e in enumerate(plan) if not serial_only(e)]
        with ThreadPoolExecutor(max_workers=len(live)) as pool:
            futures = {pool.submit(one, e): (i, e) for i, e in pool_entries}
            try:
                for future in futures:
                    i, entry = futures[future]
                    got = future.result()
                    results[i] = None if got is None else (entry, *got)
                    if got is not None:
                        run_control_done()
                        with lock:
                            say(f"{results[i][1]}: {entry['control']}")
            except BaseException:
                pool.shutdown(wait=True, cancel_futures=True)
                raise
        for i, entry in enumerate(plan):
            if i not in results:  # with warm runners, pinned to the first live slot, where their driver is
                got = one(entry, live[0] if warms else None)
                results[i] = None if got is None else (entry, *got)
                if got is not None:
                    run_control_done()
                    say(f"{results[i][1]}: {entry['control']} (serial runner)")
        out = [results[i] for i in range(len(plan))]
    except KeyboardInterrupt:  # the controls running are not finished; those that said so are
        raise Interrupted([results.get(i) for i in range(len(plan))]) from None
    finally:
        cut = warm_close(warms.values())  # every control restored its file; then the drivers stop
        # Take the borrowed links out first: git on Windows walks into a junction as if it were a
        # folder, and would delete the main tree's dependencies through it. A kept tree loses them
        # too, so nothing that deletes the temporary folder can reach the main tree's.
        for made_tree, tree in zip(made, trees):
            if all(unborrow(os.path.join(tree, rel)) for rel in share) and not home:
                git(project.root, "worktree", "remove", "--force", made_tree)
        if held:
            held.close()
        if not home:
            for made_tree in made[len(trees):]:
                git(project.root, "worktree", "remove", "--force", made_tree)
            shutil.rmtree(parent, ignore_errors=True)
        git(project.root, "worktree", "prune")
    if cut:  # stopped while the drivers closed: every control finished, so every row is kept
        raise Interrupted(out)
    return out


ROW_KEY = re.compile(r"\s*<!--\s*(f:[0-9a-f]{8})\s*-->")


def control_key(path: str, find: str) -> str:
    """Names a control by where it is, not by its label: a row renamed in plain words still matches."""
    return "f:" + hashlib.sha1(f"{path}\n{' '.join(find.split())}".encode()).hexdigest()[:8]


def falsify_rows(results) -> list:
    rows = []
    for entry, result, note in results:
        expect = ", ".join(entry["expect"])
        control = entry["control"]
        if entry.get("file") and entry.get("find"):
            control += f" <!-- {control_key(entry['file'], entry['find'])} -->"
        cells = [control, describe(entry), expect, result + (" — " + note if note else "")]
        rows.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
    return rows


TURNED = "once survived; a test now notices it"   # a survivor caught on a later run: a test was added or sharpened


def turned(old: str, new: str) -> str:
    """`new`, marked when it catches a control `old` let survive (CH-122). The control's key — its file and
    line — is the same, so only the tests changed: the one return of falsify a slice file can show."""
    cell = lambda row: re.split(r"(?<!\\)\|", row.strip().strip("|"))[-1].strip()
    before, after = cell(old), cell(new)
    if not after.startswith("caught") or TURNED in after or PENDING_ROW.match(before) \
            or not (before.startswith("survived") or TURNED in before):
        return new
    note = after[len("caught"):].lstrip(" —-–")
    return new[:new.rstrip().rstrip("|").rstrip().rindex(after)] + f"caught — {TURNED}" + (f"; {note}" if note else "") + " |"


def record_falsify(project: Project, slice_id: str, rows: list, replace: bool = False) -> tuple:
    """Write rows into the slice's Falsify table: a row for a control already there replaces it in place —
    matched by its `<!-- f:… -->` key, or by its control cell when the old row has none (written by hand) —
    and a new control is added at the end. Rows this run did not touch stay, so a run of only the survivors
    keeps the rest; `replace` drops them. A survivor now caught says so (`TURNED`).
    CH-198: a slice with no rows in its own table records into `SL-<n>.falsify.md` beside it, and its
    `### Falsify` keeps one line that counts them. Returns (the file written, how many rows were kept untouched)."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise PlanError(f"no slice {slice_id}")
    side = falsify_sidecar(item)
    if not os.path.isfile(native(side)) and falsify_table_of(item.text):   # recorded in the slice before: stays there
        text, kept = table_into(item.text, rows, replace, project.rel(item.doc))
        write(item.doc, text)
        return item.doc, kept
    if not any(l.strip() == "### Falsify" for l in item.text.split("\n")):
        raise PlanError(f"{project.rel(item.doc)} has no `### Falsify` section")
    start = read(side) if os.path.isfile(native(side)) else (
        f"# {item.id} · Falsify\n\n<!-- The Falsify table of [{item.id}]({os.path.basename(item.doc)}), written by "
        f"`spry.py falsify run --record {item.id}`. A reason after `survived` is written here. -->\n\n### Falsify\n")
    text, kept = table_into(start, rows, replace, project.rel(side))
    write(side, text.rstrip("\n") + "\n")
    write(item.doc, falsify_summary_into(item.text, os.path.basename(side), falsify_table_of(text)))
    return side, kept


def falsify_summary_into(text: str, side: str, rows: list) -> str:
    """The slice's `### Falsify` section as one line counting the sidecar's rows, its guide comment kept."""
    lines = text.split("\n")
    at = next(i for i, l in enumerate(lines) if l.strip() == "### Falsify")
    end = next((i for i in range(at + 1, len(lines)) if re.match(r"^#{1,3} ", lines[i])), len(lines))
    tally = collections.Counter(r[-1].strip().split(" ")[0].strip("—-:;,").lower() or "?" for r in rows if len(r) >= 4)
    said = ", ".join(f"{n} {word}" for word, n in sorted(tally.items(), key=lambda kv: (-kv[1], kv[0])))
    line = f"- {len(rows)} control{'s' if len(rows) != 1 else ''}" + (f": {said}" if said else "") + f" — the table: [{side}]({side})"
    keep = [l for l in lines[at + 1:end] if not l.startswith("|") and f"]({side})" not in l]
    while keep and not keep[0].strip():
        keep.pop(0)
    while keep and not keep[-1].strip():
        keep.pop()
    lines[at + 1:end] = [""] + keep + ([""] if keep else []) + [line, ""]
    return "\n".join(lines)


def table_into(text: str, rows: list, replace: bool, where: str) -> tuple:
    """`text` with `rows` merged into its Falsify table (see `record_falsify`): (the new text, rows kept untouched)."""
    lines = text.split("\n")
    head = next((i for i, l in enumerate(lines) if re.match(r"^\|\s*Control\s*\|", l)), None)
    if head is None:
        at = next((i for i, l in enumerate(lines) if l.strip() == "### Falsify"), None)
        if at is None:
            raise PlanError(f"{where} has no `### Falsify` section")
        lines[at + 1:at + 1] = ["", "| Control | Mutation | Expect | Result |", "|---|---|---|---|"]
        head = at + 2
    end = head + 2
    while end < len(lines) and lines[end].startswith("|"):
        end += 1

    def control(row: str) -> str:
        return ROW_KEY.sub("", re.split(r"(?<!\\)\|", row.strip().strip("|"))[0]).strip()

    kept = [] if replace else lines[head + 2:end]
    by_key, by_control = {}, {}
    for i, row in enumerate(kept):
        found = ROW_KEY.search(row)
        if found:
            by_key.setdefault(found.group(1), i)
        else:
            by_control.setdefault(control(row), i)
    touched = set()
    for row in rows:
        found = ROW_KEY.search(row)
        at = by_key.get(found.group(1)) if found else None
        if at is None:
            at = by_control.pop(control(row), None)
        if at is None or at in touched:  # two mutations of one line in one run: both rows stay
            kept.append(row)
            at = len(kept) - 1
        kept[at] = turned(kept[at], row)
        touched.add(at)
        if found:
            by_key.setdefault(found.group(1), at)
    lines[head + 2:end] = kept
    return "\n".join(lines), len(kept) - len(touched)


# A control is a line that refuses, stops or decides. An operator in an expression that only builds
# a value — a default (`a || b`), a pass-through (`x === undefined ? {} : { x }`), a JSX condition — is
# not one: about a third of one slice's drafted controls guarded nothing.
GUARD_LINE = re.compile(r"^\s*(?:\}\s*)?(if\b|elif\b|else if\b|unless\b|guard\b|throw\b|raise\b"
                        r"|return\s+(err|Err|error|None|null|false|False)\b|assert\b|require\b)")
OPERATOR = re.compile(r"\|\||&&|>=|<=|===|!==|==|!=")
# a comparison that decides which rows a query reads: SQL's WHERE and its AND / OR lines, a builder's `.where(`
WHERE_LINE = re.compile(r"\bWHERE\b.*(?:[=<>]|\b(?:IN|IS|LIKE|BETWEEN)\b)|^\s*[\"'`]?\s*(?:AND|OR)\b.*(?:[=<>]|\b(?:IN|IS|LIKE|BETWEEN)\b)"
                        r"|\.where\(")
COMMENT_ONLY = re.compile(r"^\s*(#|//|/\*|\*|--\s)")
CONDITION_HEAD = re.compile(r"(?:\b(?:if|elif|while|unless|guard)|\belse\s+if)\s*$")
CONTROL_RULES = ("guards", "operators")
# what `falsify.controls: operators` restores: any line holding one of these operators, wherever it stands
CONTROL_LINE = re.compile(GUARD_LINE.pattern + "|(" + OPERATOR.pattern + ")")
# Boundaries only: `==` ↔ `!=` is negation (§16). A bare `>` / `<` needs spaces round it, so a
# generic (`Array<Item>`) is never taken for a comparison.
COMPARISON_FLIPS = [(">=", ">"), ("<=", "<"), (" > ", " >= "), (" < ", " <= ")]
WRITE_ONE = "write one"
IMPORT_WORDS = {"import", "from", "use", "using", "require", "mod", "as", "type", "pub", "crate", "super", "self"}
# A whole string literal, spaces and brackets inside it included — blanked before brackets are counted.
STRING_LITERAL = re.compile(r"""(["'`])(?:\\.|(?!\1).)*\1""")
ENDS_OPEN = re.compile(r"(?:[,(\[+\-*/%&|=?<>\\.]|\b(?:and|or|not)\b)\s*$")
STARTS_OPEN = re.compile(r"^\s*(?:[)\]}.?:&|,]|(?:and|or)\b)")
BARE_BLOCK = re.compile(r"^\s*(?:\}\s*)?(?:(?:if|else if|for|while)\b.*\)|else)\s*$")


def inside_condition(text: str, at: int) -> bool:
    """Whether the line starting at offset `at` stands inside the brackets of an `if` or a `while`
    opened on an earlier line — a clause of a condition written over several lines."""
    depth, i, floor = 0, at - 1, max(0, at - 4000)
    while i >= floor:
        c = text[i]
        if c == ")":
            depth += 1
        elif c == "(":
            if depth:
                depth -= 1
            elif CONDITION_HEAD.search(text[max(0, i - 12):i]):
                return True
        elif c in ";{}" and depth == 0:
            return False  # a statement ended, or a block opened, between here and any condition
        i -= 1
    return False


def is_control(line: str, text: str = "", rule: str = "guards") -> bool:
    """Whether an added source line is a safeguard falsify should remove. `text` is its file, in
    which it occurs once."""
    if rule == "operators":
        return bool(CONTROL_LINE.search(line))
    if COMMENT_ONLY.match(line):
        return False
    if GUARD_LINE.match(line) or WHERE_LINE.search(line):
        return True
    at = text.find(line) if text else -1
    return bool(OPERATOR.search(line)) and at >= 0 and inside_condition(text, at)


def neighbours(text: str, line: str) -> tuple:
    """(the line of code before, the line after) the one line of `text` equal to `line`; blank
    lines and comments skipped, '' at either end of the file."""
    lines = text.split("\n")
    at = next((i for i, l in enumerate(lines) if l == line), None)
    if at is None:
        return "", ""
    code = lambda l: l.strip() and not COMMENT_ONLY.match(l)
    before = next((l for l in reversed(lines[:at]) if code(l)), "")
    after = next((l for l in lines[at + 1:] if code(l)), "")
    return before, after


def whole_statement(line: str, before: str, after: str) -> bool:
    """Whether deleting `line` leaves a file that still parses: it is a statement by itself — its
    brackets closed, nothing carried over from the line before or on to the line after."""
    bare = STRING_LITERAL.sub('""', line)
    if any(bare.count(o) != bare.count(c) for o, c in ("()", "[]", "{}")):
        return False
    if ENDS_OPEN.search(bare):
        return False
    if STARTS_OPEN.match(bare):
        return False
    before = STRING_LITERAL.sub('""', before)
    if ENDS_OPEN.search(before) or BARE_BLOCK.match(before):
        return False  # the tail of an expression, or the only statement of an `if` without braces
    return not re.match(r"^\s*(?:[.?&|]|(?:and|or|AND|OR)\b)", after)


def never_true(line: str):
    """The line with its `if (…)` or `while (…)` made never true, or None when the condition does not
    close on this line."""
    m = re.match(r"^(\s*(?:\}\s*)?(?:else\s+)?(?:if|while)\s*)\(", line)
    if not m:
        return None
    depth, quote, i = 0, None, m.end() - 1
    while i < len(line):
        c = line[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = None
        elif c in "\"'`":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return f"{line[:m.end()]}false && ({line[m.end():i]}){line[i:]}"
        i += 1
    return None


def mutations_for(line: str, before: str | None = None, after: str = "") -> list:
    """Candidate (with, label) mutations for one added source line, most telling first. Given the
    lines of code round it (`before`, `after`), never one that cannot parse: a line that is not a
    statement by itself gets (None, "write one"), for a person to fill."""
    stripped = line.strip()
    out = []
    # A guard is removed by making it never true. Negating it would also break the normal path,
    # so any test at all would "catch" it — a false catch, the one result falsify must not give.
    never = never_true(line)
    if never:
        out.append((never, "never true"))
    m = re.match(r"^(\s*(?:if|elif|while)\s+)(.*?)(:\s*)$", line)
    if m and not out:
        out.append((f"{m.group(1)}False and ({m.group(2)}){m.group(3)}", "never true"))
    # Go, Rust, Swift: `if cond {` with no brackets — but not one that also declares (`if x := f(); …`, `if let`)
    m = re.match(r"^(\s*(?:\}\s*else\s+)?if\s+)([^(\s].*?)(\s*\{\s*)$", line)
    if m and not out and not re.search(r";|:=|\b(?:let|var|case)\b", m.group(2)):
        out.append((f"{m.group(1)}false && ({m.group(2)}){m.group(3)}", "never true"))
    for old, new in COMPARISON_FLIPS:
        at = re.search(r"(?<![=!<>])" + re.escape(old) + r"(?![=>])", line)
        if at and old.strip() in "<>" and re.search(r"\w<\w|<\w[\w.]*>", line):
            at = None
        if at:
            out.append((line[:at.start()] + new + line[at.end():], f"`{old}` → `{new}`"))
            break

    def delete():
        # one `AND …` line of a query's WHERE goes whatever follows it; the WHERE line itself only
        # when no `AND` hangs from it — a query that no longer parses fails every test, a false catch
        more = "" if re.match(r"^\s*(?:AND|OR)\b", line) else after
        if before is None or whole_statement(line, before, more):
            # the only statement under a Python `if x:` — deleting it leaves a block with no body
            if before and before.rstrip().endswith(":") and indent_of(before) < indent_of(line) and indent_of(after) < indent_of(line):
                return (line[:indent_of(line)] + "pass", "replace with `pass`")
            return ("", "delete the line")
        return (None, WRITE_ONE)

    if re.match(r"^\s*(throw|raise|return\s+(err|Err|error|None|null|false|False)\b|assert\b|require\b)", line):
        out.append(delete())
    if not out and stripped:
        out.append(delete())
    return out


def falsify_exclude(project: Project) -> list:
    """`falsify.exclude`: globs of files whose lines are never falsified — fixtures, seeds, demo data."""
    given = project.config.get("falsify", {}).get("exclude") or []
    if not isinstance(given, list) or not all(isinstance(g, str) and g for g in given):
        raise PlanError("falsify.exclude must be a list of globs, such as [\"src/testing/**\"]")
    return given


def unspaced(line: str) -> str:
    """A line with every space taken out: a formatter's change to spacing alone leaves it the same."""
    return "".join(line.split())


def diff_source(project: Project, base: str, dropped: collections.Counter | None = None) -> tuple:
    """([(path, line)] added outside tests, `spry/`, `checks.docs` and `falsify.exclude`; Counter of
    the lines the branch removed, every space taken out) — from the diff against `base`. `dropped`
    counts the added lines each `falsify.exclude` glob left out."""
    diff = git(project.root, "diff", "--relative", "-U0", f"{base}...HEAD", "--", ".", ":(exclude)spry")
    if diff.returncode != 0:
        raise PlanError(f"git diff against {base} failed: {diff.stderr.strip()}")
    skip = project._test_globs() + [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    exclude = [(g, glob_regex(g)) for g in falsify_exclude(project)]
    out, removed, current, body, excluded = [], collections.Counter(), None, False, None
    for line in diff.stdout.split("\n"):
        if line.startswith("diff --git "):
            body = False
        elif line.startswith("@@"):
            body = True
        elif not body and line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
            current = path if path and not any(g.match(path) for g in skip) else None
            excluded = next((g for g, rx in exclude if current and rx.match(current)), None)
            if excluded:
                current = None
        elif body and line.startswith("-"):
            removed[unspaced(line[1:])] += 1
        elif body and current and line.startswith("+"):
            out.append((current, line[1:]))
        elif body and excluded and line.startswith("+") and line[1:].strip() and dropped is not None:
            dropped[excluded] += 1
    return out, removed


def added_source(project: Project, base: str) -> list:
    """[(path, line)] — every line this branch added outside tests, `spry/` and `checks.docs`."""
    return diff_source(project, base)[0]


# A line worth deleting when a slice adds no guard: it computes or stores something. Not an import,
# a declaration's head, a brace, a comment or a bare return.
STATEMENT_LINE = re.compile(r"^\s*(?!(import|from|export|def|class|function|interface|type|#|//|/\*|\*|return\s*;?$))"
                            r".*(\w\s*=[^=>]|\w\(|\.\w+\()")
FALLBACK_CONTROLS = 5


def control_rule(project: Project) -> str:
    rule = project.config.get("falsify", {}).get("controls", default("falsify.controls"))
    if rule not in CONTROL_RULES:
        raise PlanError(f"falsify.controls must be one of {', '.join(CONTROL_RULES)}, not {rule!r}")
    return rule


# A guard its author says no test can reach — "the row just written is not visible": `// invariant`
# or `# invariant` on the line. Opt-in, never inferred; review sees the marker in the diff.
INVARIANT_MARK = re.compile(r"(?:#|//|/\*)\s*invariant\b", re.I)


# A test's line that brings code in: what `suggest --whole` reads to find the code it tests.
IMPORT_LINE = re.compile(r"^\s*(?:import|from|use|using|require)\b|\brequire\s*\(|\bimport\s*\(|\bmod\s+\w+\s*;"
                         r"|\bfrom\s*['\"`]")
QUOTED = re.compile(r"""['"`]([^'"`\s]+)['"`]""")


def imported_names(text: str) -> set:
    """What a test file imports, as `source_name` would call each: a quoted module path gives its last
    part (`'../src/orders/index'` → `orders`, `'@acme/domain'` → `domain`), never the names brought in
    from it or the folders on the way; a line with no quoted path (Python, Rust, Java) gives its words
    up to any `{`, keywords aside."""
    names = set()
    for line in text.split("\n"):
        if not IMPORT_LINE.search(line):
            continue
        quoted = QUOTED.findall(line)
        if not quoted:  # the words before any `{`: a JavaScript import's names wait for its quoted path
            names |= set(re.findall(r"[\w-]+", line.split("{")[0])) - IMPORT_WORDS
        for spec in quoted:
            parts = [s for s in re.split(r"[/\\]", spec) if s not in ("", ".", "..")]
            if not parts:
                continue
            parts[-1] = os.path.splitext(parts[-1])[0] if "." in parts[-1][1:] else parts[-1]
            names.add(parts[-2] if parts[-1] in GENERIC_STEMS and len(parts) > 1 else parts[-1])
    return names


def whole_sources(project: Project, base: str) -> tuple:
    """(changed test files, [(source file, line)], {test file: names it imports}) for `suggest --whole`:
    the test files this branch changed that are still there, and every line of each source file one of
    them imports, by its name."""
    done = git(project.root, "diff", "--relative", "--name-only", f"{base}...HEAD", "--", ".", ":(exclude)spry")
    if done.returncode != 0:
        raise PlanError(f"git diff against {base} failed: {done.stderr.strip()}")
    globs = project._test_globs()
    tests = sorted(rel for rel in done.stdout.split("\n") if rel and any(g.match(rel) for g in globs)
                   and EXPECT_FILE_NAME.match(rel.rsplit("/", 1)[-1]) and os.path.isfile(native(os.path.join(project.root, rel))))
    imports = {rel: imported_names(read(os.path.join(project.root, rel))) for rel in tests}
    return tests, imported_lines(project, imports), imports


def imported_lines(project: Project, imports: dict) -> list:
    """[(source file, line)] — every line of each source file a test imports ({test: names}), by its
    name; tests, `checks.docs` and `falsify.exclude` aside."""
    words = set().union(*imports.values()) if imports else set()
    skip = project._test_globs() + [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    exclude = [glob_regex(g) for g in falsify_exclude(project)]
    listed = git(project.root, "ls-files", "--", ".", ":(exclude)spry").stdout.split("\n")
    lines = []
    for rel in sorted(r for r in listed if r and source_name(r) in words):
        if any(g.match(rel) for g in skip + exclude):
            continue
        try:
            lines += [(rel, line) for line in read(os.path.join(project.root, rel)).split("\n")]
        except (OSError, UnicodeDecodeError):
            continue
    return lines


# A test's declaration, and its name: `it(` / `test(` with a quoted name (JavaScript, Ruby), `def test…`
# (Python), `func Test…` (Go), `fn test_…` (Rust). What `--whole` reads to name the tests a change touched.
TEST_DECL = re.compile(r"""^\s*(?:(?:it|test)(?:\.\w+)*\s*\(?\s*(['"`])((?:\\.|(?!\1).)+)\1"""
                       r"|(?:async\s+)?def\s+(test\w*)\s*\(|func\s+(Test\w*)\s*\(|(?:pub\s+)?(?:async\s+)?fn\s+(test_\w*)\s*\()")


# A table test, `it.each([…])('name', …)` or `` test.each`a | b`('name', …) ``: its name follows the
# table, often lines below. A format: vitest and jest put each row's values where `$kind`, `%s` stand.
TEST_EACH = re.compile(r"^\s*(?:it|test)(?:\.\w+)*\.each\s*([(`])")


def test_decl(line: str):
    if TEST_EACH.match(line):
        return None
    found = TEST_DECL.match(line)
    return next((g for g in found.groups()[1:] if g), None) if found else None


# `it(` alone on its line, the name on a line of its own after it: how a formatter wraps a long call,
# as soon as an options object (`{ timeout }`) joins it.
TEST_OPEN = re.compile(r"^\s*(?:it|test)(?:\.\w+)*\s*\(\s*$")
TEST_NAME_LINE = re.compile(r"""^\s*(['"`])((?:\\.|(?!\1).)+)\1\s*,""")


def decl_at(lines: list, n: int):
    """The name of the test declared on line `n` (from 0): on the line itself, or — `it(` alone — the
    quoted name on the next line that is not blank or a comment. None for a name built from code."""
    name = test_decl(lines[n])
    if name or not TEST_OPEN.match(lines[n]) or TEST_EACH.match(lines[n]):
        return name
    for line in lines[n + 1:n + 20]:
        if line.strip() and not COMMENT_LINE.match(line):
            found = TEST_NAME_LINE.match(line)
            return found.group(2) if found else None
    return None


# A `/` starts a regular expression, not a division, after an operator, an opening bracket, a
# keyword, or nothing; after a value — a name, `)`, `]`, a number — it divides.
REGEX_BEFORE = re.compile(r"(?:^|[(,=:\[!&|?{};+\-*%<>~^]|\b(?:return|typeof|case))\s*$")
REGEX_BODY = re.compile(r"/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\[\n])+/[a-z]*")


def skip_code(text: str, i: int, close: str):
    """The index just past the `close` (`)`, `}` or a backtick) that ends what starts at `i`, skipping
    strings, templates, regular expressions, comments and brackets nested inside; None when the text
    ends first."""
    depth = 0
    while i < len(text):
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if close == "`" and c == "`":
            return i + 1
        if close == "`" and text.startswith("${", i):
            i = skip_code(text, i + 2, "}")
        elif close != "`" and c in "'\"":
            end = re.compile(r"(?:\\.|[^\\\n])*?" + c).match(text, i + 1)
            if end is None:
                return None
            i = end.end()
        elif close != "`" and c == "`":
            i = skip_code(text, i + 1, "`")
        elif close != "`" and text.startswith("//", i):
            i = text.find("\n", i)
        elif close != "`" and text.startswith("/*", i):
            i = text.find("*/", i) + 2 if "*/" in text[i:] else -1
        elif close != "`" and c == "/" and REGEX_BEFORE.search(text, max(0, i - 40), i):
            end = REGEX_BODY.match(text, i)
            if end is None:
                return None
            i = end.end()
        elif close != "`" and c in "([{":
            depth += 1
            i += 1
        elif close != "`" and c in ")]}":
            if depth == 0:
                return i + 1 if c == close else None
            depth -= 1
            i += 1
        else:
            i += 1
        if i is None or i < 0:
            return None
    return None


def table_tests(lines: list) -> list:
    """[(first line, last line, name)] of each table test (`TEST_EACH`), from 0: the declaration, its
    rows and its body. The name is None when the table cannot be read to its end — never a wrong name."""
    out = []
    for n, line in enumerate(lines):
        found = TEST_EACH.match(line)
        if not found:
            continue
        text = "\n".join(lines[n:n + 2000])
        end = skip_code(text, found.end(), ")" if found.group(1) == "(" else "`")
        name = re.compile(r"""\s*\(\s*(['"`])((?:\\.|(?!\1).)+)\1""").match(text, end) if end else None
        stop = skip_code(text, name.end(), ")") if name else None
        out.append((n, n + text.count("\n", 0, stop), name.group(2)) if stop else (n, n, None))
    return out


def test_names(lines: list) -> set:
    """Every test a file declares, by name — table tests' among them."""
    return ({decl_at(lines, n) for n in range(len(lines))} | {name for _, _, name in table_tests(lines)}) - {None}


# A line of closing brackets only — `});`, `);`, `}` — at the indentation of what it closes.
CLOSER = re.compile(r"^\s*[)\]}]+[);,]*\s*$")


def indent_of(line: str) -> int:
    wide = line.expandtabs(4)
    return len(wide) - len(wide.lstrip())


def test_around(lines: list, n: int, tables=None):
    """The name of the test whose body holds line `n` (from 0): the table test it lies in (`tables`,
    from `table_tests`), else the declaration it sits under by indentation (`decl_at`: its name on a
    line of its own counts), or the one it closes at its own indentation (`  });` under `  it(`).
    None for a line outside any test — an import, a helper, a shared set-up, which may change every
    test in the file — or one the indentation cannot place."""
    inside = [t for t in (table_tests(lines) if tables is None else tables) if t[0] <= n <= t[1]]
    if inside:
        return inside[-1][2]
    name = decl_at(lines, n)
    if name:
        return name
    floor = indent_of(lines[n])
    if CLOSER.match(lines[n]):
        above = next((k for k in range(n - 1, -1, -1) if lines[k].strip() and indent_of(lines[k]) <= floor), None)
        if above is not None and indent_of(lines[above]) == floor and decl_at(lines, above):
            return decl_at(lines, above)
    for k in range(n - 1, -1, -1):
        if not lines[k].strip() or indent_of(lines[k]) >= floor:
            continue
        name = decl_at(lines, k)
        if name:
            return name
        floor = indent_of(lines[k])
    return None


# A comment that changes how a file runs: `@vitest-environment jsdom`, `@jest-environment`, `@ts-…`.
PRAGMA = re.compile(r"@[A-Za-z][\w-]*")
HASH_COMMENTS = (".py", ".rb", ".sh", ".bash")


def comment_lines(lines: list, path: str) -> set:
    """The lines (from 0) that are a comment and nothing else: `#` in Python, Ruby and shell; elsewhere
    `//`, or inside a `/* … */` that opens its line. Never a line a backtick or triple-quoted string
    may span, nor one holding a pragma (`PRAGMA`), which can change how the file runs."""
    hashed = path.endswith(HASH_COMMENTS)
    out, block, open_string = set(), False, False
    for n, line in enumerate(lines):
        bare = line.strip()
        if hashed:
            comment = not open_string and bare.startswith("#")
            if not comment:
                open_string ^= (line.count('"""') + line.count("'''")) % 2 == 1
        elif block:
            comment, block = True, "*/" not in bare
            comment = comment and (block or bare.endswith("*/"))
        elif not open_string and bare.startswith("/*"):
            block = "*/" not in bare[2:]
            comment = block or bare.endswith("*/") and bare.count("*/") == 1
        else:
            comment = not open_string and bare.startswith("//")
            if not comment:
                open_string ^= len(re.findall(r"(?<!\\)`", line)) % 2 == 1
        if comment and not PRAGMA.search(bare):
            out.add(n)
    return out


ES_IMPORT = re.compile(r"^import\b(?!\s*[(.])")
ES_MODULE = re.compile(r"""(?:\bfrom|^import)\s*(['"])([^'"\n]+)\1""")


def es_imports(lines: list) -> tuple:
    """({line from 0: module} for every line of an ES `import` statement at the left edge,
    {local name: (module, name there)} for what they bind). A statement whose module cannot be read
    is in neither."""
    lines_of, binds = {}, {}
    n = 0
    while n < len(lines):
        if not ES_IMPORT.match(lines[n]):
            n += 1
            continue
        end = n
        while end < min(len(lines), n + 200) - 1 and not ES_MODULE.search(lines[end]) and not lines[end].rstrip().endswith(";"):
            end += 1
        text = " ".join(lines[n:end + 1])
        found = ES_MODULE.search(text)
        if found:
            module = found.group(2)
            for k in range(n, end + 1):
                lines_of[k] = module
            head = re.sub(r"\btype\s+", "", text[len("import"):found.start()].replace("from", " "))
            brace = re.search(r"\{([^}]*)\}", head)
            for part in (brace.group(1).split(",") if brace else []):
                words = part.split()
                if words:
                    binds[words[-1]] = (module, words[0])
            rest = re.sub(r"\{[^}]*\}", " ", head)
            star = re.search(r"\*\s*as\s+(\w+)", rest)
            if star:
                binds[star.group(1)] = (module, "*")
            default = re.match(r"\s*([A-Za-z_$][\w$]*)", rest.replace(star.group(0), " ") if star else rest)
            if default:
                binds[default.group(1)] = (module, "default")
        n = end + 1
    return lines_of, binds


def inert_lines(before: list, after: list, path: str) -> tuple:
    """({lines of `before`}, {lines of `after`}), from 0, that no test can notice changing: a comment
    alone (`comment_lines`), or a line of an ES import that only adds or drops names from a module the
    file imports on both sides — what loads is the same, and a name no test used before is used only
    by the tests that changed. A name bound to something else on the other side keeps them all."""
    quiet = (comment_lines(before, path), comment_lines(after, path))
    if path.endswith(HASH_COMMENTS):
        return quiet
    (was, bound), (now, binds) = es_imports(before), es_imports(after)
    if any(bound[name] != binds[name] for name in bound.keys() & binds.keys()):
        return quiet
    both = set(was.values()) & set(now.values())
    return (quiet[0] | {n for n, m in was.items() if m in both}, quiet[1] | {n for n, m in now.items() if m in both})


# A helper at the file's left edge, outside any test: a function (JS, TypeScript, Python, Go) or a
# `const` — what `helper_tests` follows to the tests that call it. `export`, `let`, `var`, a method and a
# decorated `def` are not among them: something outside the tests may reach those.
HELPER_FUNCTION = re.compile(r"^(?:async\s+)?(?:function\s*\*?\s*([A-Za-z_$][\w$]*)\s*[<(]|def\s+([A-Za-z_]\w*)\s*\("
                             r"|func\s+([A-Za-z_]\w*)\s*[\[(])")
HELPER_CONST = re.compile(r"^const\s+([A-Za-z_$][\w$]*)\s*(?::[^=]*)?=(?![=>])")
PY_CONST = re.compile(r"^(?!(?:else|try|finally|if|elif|while|for|with|except|match|case|lambda|class|def)\b)"
                      r"([A-Za-z_]\w*)\s*(?::[^=]*)?=(?!=)")
ARROW = re.compile(r"\s*(?:async\s+)?(?:function\b|[A-Za-z_$][\w$]*\s*=>|(?:<[^>()]*>\s*)?\()")
# What a constant's value may hold to be computed when the file loads with no code of its own run:
# strings, numbers, names and brackets — never a call, a template, a getter's `.`, `await` or `new`.
RUNS_CODE = re.compile(r"[(`.@\\]|=>|\b(?:await|new|yield|function|class|import|require|lambda|async|for)\b")
STRING = re.compile(r"""([A-Za-z_]*)(?:'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*")""")


def helper_end(lines: list, start: int, python: bool) -> int:
    """The last line (from 0) of what starts at the left edge on line `start`: the lines indented under
    it, and in a language with braces the closing line back at the edge (`}`, `});`). A line of its own
    back at the edge ends it early — never late."""
    end = start
    for k in range(start + 1, len(lines)):
        if not lines[k].strip():
            continue
        if indent_of(lines[k]) > 0:
            end = k
            continue
        return k if not python and CLOSER.match(lines[k]) else end
    return end


def literal_value(text: str, python: bool = False) -> bool:
    """Whether a constant's value runs no code when the file loads (`RUNS_CODE`)."""
    if any("f" in found.group(1).lower() for found in STRING.finditer(text)):  # an f-string runs code
        return False
    bare = re.sub(r"\b\d[\d_]*(?:\.\d+)?(?:e[+-]?\d+)?\b", "0", STRING.sub("''", text))
    return not RUNS_CODE.search(re.sub(r"#.*" if python else r"//.*", "", bare))


def binds_more(value: str) -> bool:
    """Whether a declaration's value binds another name too — `A = B = 3`, `const A = 1, B = 2` — which
    `file_helpers` would file under the first name only: an `=` that compares or points (`==`, `=>`) aside,
    or a comma outside every bracket."""
    bare = STRING.sub("''", value)
    if re.search(r"(?<![=!<>])=(?![=>])", bare):
        return True
    depth = 0
    for c in bare:
        depth += c in "([{"
        depth -= c in ")]}"
        if c == "," and depth == 0:
            return True
    return False


def decorated(lines: list, n: int) -> bool:
    """Whether the Python `def` on line `n` has a decorator above it, over comments and a decorator's
    own lines (`@pytest.fixture(\n    autouse=True\n)`)."""
    k = n - 1
    while k >= 0 and (not lines[k].strip() or lines[k].lstrip().startswith("#") or indent_of(lines[k]) > 0
                      or lines[k].lstrip().startswith(")")):
        k -= 1
    return k >= 0 and lines[k].startswith("@")


def file_helpers(lines: list, path: str) -> dict:
    """{name: (first line, last line, "function" or "const")} for each helper at the left edge
    (`HELPER_FUNCTION`, `HELPER_CONST`): a `const` that holds a function counts as one; one whose value
    runs code when the file loads (`literal_value`) is no helper. A name declared twice maps to None."""
    python = path.endswith(".py")
    out: dict = {}
    for n, line in enumerate(lines):
        if not line[:1].strip() or test_decl(line) or (python and decorated(lines, n)):
            continue
        found = HELPER_FUNCTION.match(line)
        kind, name = "function", next((g for g in found.groups() if g), None) if found else None
        if name is None:
            const = (PY_CONST if python else HELPER_CONST).match(line)
            if const is None:
                continue
            name, end = const.group(1), helper_end(lines, n, python)
            value = "\n".join([line[const.end():]] + lines[n + 1:end + 1])
            arrow = None if python else ARROW.match(value)
            if arrow and arrow.group(0).rstrip().endswith("("):
                close = skip_code(value, arrow.end(), ")")
                arrow = arrow if close and re.match(r"\s*(?::[^=]*?)?=>", value[close:]) else None
            kind = None if binds_more(value) else "function" if arrow else "const" if literal_value(value, python) else None
            if kind is None:
                out[name] = None if name in out else (n, end, None)
                continue
        out[name] = None if name in out else (n, helper_end(lines, n, python), kind)
    return out


def helper_tests(lines: list, n: int, path: str, tables=None, helpers=None, memo=None):
    """The names of the tests a change to line `n` (from 0) can reach when it sits in a helper at the
    left edge (`file_helpers`): the tests that call it, through any helper that calls it in turn.
    None — the whole file — unless every use of each such helper in the file is a call (any use of a
    constant) inside a named test or another such helper: a use anywhere else — a set-up hook, the
    file's top level, a value passed on — may reach any test."""
    tables = table_tests(lines) if tables is None else tables
    helpers = file_helpers(lines, path) if helpers is None else helpers
    spans = {name: h for name, h in helpers.items() if h}
    start = next((name for name, h in spans.items() if h[0] <= n <= h[1]), None)
    if start is None or spans[start][2] is None:
        return None
    memo = {} if memo is None else memo
    if start not in memo:
        memo[start] = callers(lines, path, tables, spans, start)
    return memo[start]


def callers(lines: list, path: str, tables: list, spans: dict, start: str):
    """`helper_tests` for the helper `start`: the tests that reach it, or None. A helper with no use in
    the file may be called by the framework by its name — `setup_module`, `init`, `FuzzX` — so it
    reaches every test; so does a test whose name is built (`${…}`) or `TestMain`, which no name runs."""
    quiet, jsx = comment_lines(lines, path), path.endswith((".jsx", ".tsx"))
    names, seen, todo = set(), {start}, [start]
    while todo:
        name = todo.pop()
        first, last, kind = spans[name]
        used = False
        for k, line in enumerate(lines):
            if first <= k <= last or k in quiet:
                continue
            for found in re.finditer(r"(?<![\w$])" + re.escape(name) + r"(?![\w$])", line):
                call = re.match(r"\s*(?:<[^()<>]*>\s*)?\(", line[found.end():]) or \
                    (jsx and re.search(r"</?$", line[:found.start()]))
                if kind == "function" and not call:
                    return None
                used = True
                if path.endswith(".py") and test_decl(line):
                    return None  # a default value on a test's `def` line runs when the file loads
                test = test_around(lines, k, tables)
                if test is not None and ("${" in test or test == "TestMain"):
                    return None
                if test is not None:
                    names.add(test)
                    continue
                around = next((g for g, h in spans.items() if h[0] <= k <= h[1]), None)
                if around is None or spans[around][2] is None:
                    return None
                if around not in seen:
                    seen.add(around)
                    todo.append(around)
        if not used:
            return None
    return names


def touched_tests(project: Project, fork: str) -> dict:
    """{test file: (names at `fork`, names now)} — the tests a branch changed since `fork`, by the
    declaration above each line it removed or added; a line in a helper names the tests that call it
    (`helper_tests`). Both None — the whole file — when a change sits outside any test and any such
    helper, or the file is new or gone; a line no test can notice (`inert_lines`) is not such a change. A test added since `fork` is not among the names
    there; a test the branch removed is not among the names now."""
    done = git(project.root, "diff", "--relative", "--no-renames", "-U0", f"{fork}..HEAD", "--", ".", ":(exclude)spry")
    if done.returncode != 0:
        raise PlanError(f"git diff against {fork} failed: {done.stderr.strip()}")
    globs, prefix = project._test_globs(), git_prefix(project.root)
    files: dict = {}
    old = new = None
    at = [0, 0]
    for line in done.stdout.split("\n"):
        if line.startswith("diff --git "):
            old = new = None
        elif line.startswith("--- ") and old is None and new is None:
            old = line[6:] if line.startswith("--- a/") else ""
        elif line.startswith("+++ ") and new is None:
            new = line[6:] if line.startswith("+++ b/") else ""
            rel = new or old
            if rel and any(g.match(rel) for g in globs):
                files[rel] = {"old": old, "new": new, "removed": [], "added": []}
        elif line.startswith("@@"):
            found = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", line)
            at = [int(found.group(1)), int(found.group(2))] if found else [0, 0]
        elif (new or old) in files and line[:1] in "-+" and line:
            side = 0 if line[0] == "-" else 1
            files[new or old]["removed" if side == 0 else "added"].append(at[side])
            at[side] += 1
    out = {}
    for rel, f in files.items():
        if not f["old"] or not f["new"]:
            out[rel] = (None, None)
            continue
        before = git(project.root, "show", f"{fork}:{prefix}{f['old']}").stdout.split("\n")
        after = git(project.root, "show", f"HEAD:{prefix}{f['new']}").stdout.split("\n")
        quiet = inert_lines(before, after, f["new"])

        def owners(lines, numbers, side):
            tables, helpers, memo, out = table_tests(lines), None, {}, []
            for n in numbers:
                if 0 < n <= len(lines) and lines[n - 1].strip():
                    name = test_around(lines, n - 1, tables)
                    if name is not None:
                        out.append(name)
                    elif n - 1 not in quiet[side]:  # in a helper: the tests that call it, else the whole file
                        helpers = file_helpers(lines, f["new"]) if helpers is None else helpers
                        reached = helper_tests(lines, n - 1, f["new"], tables, helpers, memo)
                        out.extend([None] if reached is None else reached)
            return out
        gone, came = owners(before, f["removed"], 0), owners(after, f["added"], 1)
        if None in gone or None in came:
            out[rel] = (None, None)
            continue
        there, here = test_names(before), test_names(after)
        out[rel] = (set(gone) | (set(came) & there), set(came) | (set(gone) & here))
    return out


def names_pattern(names) -> str:
    """Test names as one regular expression, `a|b`, each name's characters taken literally but for a
    table test's placeholders (`$kind`, `%s`), which match any row's value. A plain name that holds
    one matches a little more than itself, never less."""
    def one(name):
        parts = NAME_FORMAT.split(name)
        holes = ["%" if hole == "%%" else None for hole in NAME_FORMAT.findall(name)] + [""]
        return "".join(re.sub(r"([\\^$.|?*+()\[\]{}])", r"\\\1", part + (hole or "")) + ("" if hole is not None else ".*")
                       for part, hole in zip(parts, holes))
    return "|".join(one(n) for n in sorted(names))


def fill_command(command: str, files: list, names=None) -> str:
    """A command with `{files}` (and `{names}`) filled in, each quoted for the shell."""
    out = command.replace("{files}", " ".join(shell_quote(f) for f in files))
    return out if names is None else out.replace("{names}", shell_quote(names_pattern(names)))


def coverage_config(project: Project) -> dict | None:
    """`falsify.coverage`, or None when nothing runs tests with coverage. Each runner may carry its own
    `coverage` (`{files}`) and `coverage_named` (`{files}` and `{names}`) — run in the runner's folder,
    as its tests are — and its own `lcov`; `falsify.coverage`'s `command`, `named` and `lcov` serve a
    runner that has none."""
    given = project.config.get("falsify", {}).get("coverage") or {}
    table = project.config.get("falsify", {}).get("runners") or []
    if not isinstance(given, dict):
        raise PlanError("falsify.coverage is {\"command\": \"… {files} …\", \"named\": \"… {files} … {names} …\", "
                        "\"lcov\": \"coverage/lcov.info\"}, or each runner's `coverage`, `coverage_named` and `lcov`")
    if not given.get("command") and not any(isinstance(r, dict) and r.get("coverage") for r in table):
        return None
    for where, command, named, lcov in [("falsify.coverage", given.get("command"), given.get("named"), given.get("lcov"))] + \
            [(f"runner {n}", r.get("coverage"), r.get("coverage_named"), r.get("lcov") or given.get("lcov"))
             for n, r in enumerate(table, 1) if isinstance(r, dict) and r.get("coverage")]:
        if not command:
            continue
        if "{files}" not in str(command) or (named and not ("{files}" in str(named) and "{names}" in str(named))):
            raise PlanError(f"{where}: a coverage command needs `{{files}}`, and its named one `{{files}}` and `{{names}}`")
        if not lcov:
            raise PlanError(f"{where}: say where the coverage run writes its lcov file (`lcov`, from the runner's folder)")
    return given


def lcov_files(tree: str, pattern: str) -> list:
    return sorted(glob.glob(os.path.join(tree, pattern), recursive=True))


def lcov_records(tree: str, path: str, cwd: str | None = None):
    """(file relative to `tree`, [its records' lines]) for each file one lcov file covers, inside `tree`.
    A file's path may be absolute, or relative to the folder the run ran in, the tree, the lcov file's
    folder or the one above it."""
    real = os.path.realpath(tree)
    bases = [b for b in (cwd, tree, os.path.dirname(path), os.path.dirname(os.path.dirname(path))) if b]
    current, body = None, []
    for line in read(path).split("\n"):
        if line.startswith("SF:"):
            name, current, body = line[3:].strip(), None, []
            for at in ([""] if os.path.isabs(name) else bases):
                full = os.path.realpath(os.path.join(at, name))
                if os.path.isfile(native(full)) and full.startswith(real + os.sep):
                    current = os.path.relpath(full, real).replace(os.sep, "/")
                    break
        elif line.startswith("end_of_record"):
            if current is not None:
                yield current, body
            current, body = None, []
        elif current is not None:
            body.append(line)


def read_lcov(tree: str, path: str, cwd: str | None = None) -> dict:
    """{file relative to `tree`: {line numbers run}} from one lcov file (`lcov_records`)."""
    out: dict = {}
    for source, body in lcov_records(tree, path, cwd):
        numbers = out.setdefault(source, set())
        for line in body:
            parts = line[3:].split(",") if line.startswith("DA:") else []
            if len(parts) >= 2 and parts[0].isdigit() and parts[1].strip().lstrip("-").isdigit():
                # a line run, by its number; one lcov saw and never ran, by its number negated (CH-197)
                numbers.add(int(parts[0]) if int(parts[1]) > 0 else -int(parts[0]))
    return out


def read_lcov_detail(tree: str, path: str, cwd: str | None = None) -> dict:
    """{file relative to `tree`: {"lines": {numbers run}, "branches": {(line, block, branch) taken},
    "functions": {names run}, "branched" and "named": whether it records branches and functions at all}}
    from one lcov file (`FNDA`, or lcov 2's `FNA`):
    what `tidy-merge` compares (CH-209). On the same source, the same coverage command gives each line,
    branch and function the same id on both sides."""
    out: dict = {}
    for source, body in lcov_records(tree, path, cwd):
        got = out.setdefault(source, {"lines": set(), "branches": set(), "functions": set(), "branched": False, "named": False})
        for line in body:
            kind, _, rest = line.partition(":")
            parts = [x.strip() for x in rest.split(",")]
            if kind == "DA" and len(parts) >= 2 and parts[0].isdigit() and parts[1].lstrip("-").isdigit():
                if int(parts[1]) > 0:
                    got["lines"].add(int(parts[0]))
            elif kind == "BRDA" and len(parts) >= 4:
                got["branched"] = True
                if parts[3].isdigit() and int(parts[3]) > 0:
                    got["branches"].add(tuple(parts[:3]))
            elif kind == "FNDA" and len(parts) >= 2 and parts[0].isdigit():
                got["named"] = True
                if int(parts[0]) > 0:
                    got["functions"].add(",".join(parts[1:]))
            elif kind == "FNA" and len(parts) >= 3 and parts[1].isdigit():   # lcov 2: index, hits, name
                got["named"] = True
                if int(parts[1]) > 0:
                    got["functions"].add(",".join(parts[2:]))
            elif kind in ("FN", "FNF") and parts and parts[0].isdigit():
                got["named"] = True
            elif kind in ("BRF", "BRH") and parts and parts[0].isdigit() and int(parts[0]) > 0:
                got["branched"] = True
    return out


def named_coverage(runner: dict, cover: dict):
    """The command that runs a runner's tests by name with coverage: its `coverage_named`, or
    `falsify.coverage.named` for a runner with no `coverage` of its own. None: named tests run whole."""
    return runner.get("coverage_named") or (cover.get("named") if not runner.get("coverage") else None)


def coverage_runs(project: Project, tree: str, tests: dict, env: dict | None = None, notes: list | None = None):
    """Run `tests` ({test file: names, or None for the whole file}) with coverage in `tree`: once for
    each runner and folder the falsify runners put them in, in that folder — the named tests by the
    named command, the rest whole. Yields (an lcov file the run wrote, the folder it ran in, whether
    the run passed) before the next run clears it; a note in `notes` for each run that failed."""
    cover = coverage_config(project) or {}
    table = runners(project)
    timeout = int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout")))
    for (index, cwd), files in group_files(project, list(tests)).items():
        runner = table[index]
        command = runner.get("coverage") or cover.get("command")
        named_command = named_coverage(runner, cover)
        lcov = runner.get("lcov") or cover.get("lcov")
        if not command:
            raise PlanError(f"falsify runner {index + 1} (`{runner['command'][:60]}`) has no `coverage` command, and "
                            f"{', '.join(files[:2])} runs under it — give it one, or unset the coverage settings")
        here = in_tree(project, tree, cwd)
        rel = lambda fs: [os.path.relpath(os.path.join(tree, f), here).replace(os.sep, "/") for f in fs]  # noqa: E731
        named = {f: tests[f] for f in files if tests[f] and named_command}
        whole = sorted(f for f in files if tests[f] is None or (tests[f] and not named_command))
        runs = ([fill_command(command, rel(whole))] if whole else []) + \
            ([fill_command(named_command, rel(sorted(named)), set().union(*named.values()))] if named else [])
        for line in runs:
            for stale in lcov_files(here, lcov):
                os.remove(native(stale))
            code, output = run_command(line, here, timeout, env)
            found = lcov_files(here, lcov)
            last = (ANSI.sub("", output).strip().split("\n") or [""])[-1]
            where = project.rel(cwd) if cwd != project.root else "."
            if not found:
                why = "timed out" if code is None else f"exited {code}" + (f": {last}" if last else "")
                raise PlanError(f"the coverage run in {where} wrote no {lcov} — `{line}` {why}")
            if code != 0 and notes is not None:
                notes.append(f"the coverage run in {where} exited {code}" + (f" ({last})" if last else "")
                             + " — its lcov is used as written")
            for path in found:
                yield path, here, code == 0


def covered_lines(project: Project, tree: str, tests: dict, env: dict | None = None, zero: dict | None = None) -> tuple:
    """({source file: {lines run, spaces taken out}}, [notes]) — what `tests` ({test file: names, or
    None for the whole file}) reached, run with coverage in `tree` (`coverage_runs`)."""
    reached: dict = {}
    notes: list = []
    for path, here, passed in coverage_runs(project, tree, tests, env, notes):
        if not passed and zero is not None:
            zero[None] = True   # a run that failed proves no line unreached
        for source, numbers in read_lcov(tree, path, here).items():
            reached.setdefault(source, set()).update(numbers)
    out = {}
    for source, numbers in reached.items():
        try:
            lines = read(os.path.join(tree, source)).split("\n")
        except (OSError, UnicodeDecodeError):
            continue
        out[source] = {unspaced(lines[n - 1]) for n in numbers if 0 < n <= len(lines)}
        if zero is not None:   # lines lcov records with no hit: the only ones a run proves no test reached
            zero[source] = {unspaced(lines[-n - 1]) for n in numbers if 0 < -n <= len(lines)} - out[source]
    return out, notes


@contextlib.contextmanager
def scratch_tree(project: Project, commit: str, say=print):
    """A worktree of `commit` for one run — sharing this tree's installed dependencies, set up as a
    falsify slot is — removed after. Yields (the project's folder in it, its environment)."""
    parent = tempfile.mkdtemp(prefix=SLOT_PREFIX + "cover-")
    held = take_home(parent)  # `worktree prune` leaves a tree alone while its run holds it
    tree = os.path.join(parent, "w")
    done = git(project.root, "worktree", "add", "--detach", "-q", tree, commit)
    if done.returncode != 0:
        held.close()
        shutil.rmtree(parent, ignore_errors=True)
        raise PlanError(f"git worktree add failed: {done.stderr.strip()}")
    inner = os.path.join(tree, git_prefix(project.root))
    share = shared_paths(project)
    env = {**slot_env(1, 1), **WORKTREE_ENV, **worktree_env(project)}
    try:
        for rel in share:
            link = os.path.join(inner, rel)
            if not os.path.exists(native(link)):
                os.makedirs(native(os.path.dirname(link)), exist_ok=True)
                borrow(project, os.path.join(project.root, rel), link, rel)
        prepare_slot(project, inner, env, int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout"))), say)
        yield inner, env
    finally:
        if all(unborrow(os.path.join(inner, rel)) for rel in share):
            git(project.root, "worktree", "remove", "--force", tree)
        held.close()
        shutil.rmtree(parent, ignore_errors=True)
        git(project.root, "worktree", "prune")


def usual_file_seconds(project: Project) -> dict:
    """{test file, as a runner or report named it: seconds} — the latest the step log has for each
    (§17), else its total in the JUnit report (`tests.junit`)."""
    out: dict = {}
    try:
        for seconds, where, _name in junit_cases(project):
            out[where] = out.get(where, 0) + seconds
    except SystemExit:
        pass
    for row in pace_steps(project):
        for record in (row.get("picked") or {}).values():
            for name, seconds in record.get("top") or []:
                if isinstance(seconds, (int, float)):
                    out[name] = seconds
    return out


def file_seconds(usual: dict, rel: str):
    """A test file's usual seconds from `usual_file_seconds`, matched by its path's end: a runner in a
    package prints the path from there. A report that names a case by its dotted class (pytest's
    `tests.test_lend.TestLend`, with no `file`) matches the file that module is."""
    if rel in usual:
        return usual[rel]
    hits = [k for k in usual if (lambda k2: k2 == rel or rel.endswith("/" + k2.lstrip("./")) or k2.endswith("/" + rel))(k.replace("\\", "/"))]
    if not hits and rel.endswith(".py"):
        dotted = rel[:-3].replace("/", ".")
        def module_of(k: str) -> bool:   # some leading part of the dotted name is this file's module
            parts = k.split(".")
            return any(dotted == m or dotted.endswith("." + m) for m in (".".join(parts[:i]) for i in range(1, len(parts) + 1))
                       if "." in m or m == dotted)
        found = [k for k in usual if "/" not in k and "." in k and module_of(k)]
        if found:
            return sum(usual[k] for k in found)
    return usual[max(hits, key=len)] if hits else None


def falsify_estimate_tests(project: Project, wanted: list, say=print) -> list:
    """`falsify estimate --tests <file>[::<name>]…` — what proving a change to these tests would cost,
    before the change exists: the guards they reach (with `falsify.coverage`, run once here) or every
    guard in the code they import, the test-file runs those ask for, and the time from each file's
    usual seconds. Lines, the first `estimate · …`."""
    tests: dict = {}
    for spec in wanted:
        rel, _, name = spec.partition("::")
        rel = posixpath.normpath(rel.replace("\\", "/"))
        if not os.path.isfile(native(os.path.join(project.root, rel))):
            raise PlanError(f"no test file {rel}")
        if not name:
            tests[rel] = None
        elif tests.get(rel, set()) is not None:
            tests.setdefault(rel, set()).add(name)
    imports = {rel: imported_names(read(os.path.join(project.root, rel))) for rel in tests}
    usual = usual_file_seconds(project)
    seconds = {rel: file_seconds(usual, rel) for rel in tests}
    known = None if None in seconds.values() else sum(seconds.values())
    reached, notes = None, []
    if coverage_config(project) is not None:
        with heavy_lock(project, "falsify estimate", say, known):
            reached, notes = covered_lines(project, project.root, tests, worktree_env(project))
    rule, rows, by_file = control_rule(project), [], {}
    for path, source in imported_lines(project, imports):
        by_file.setdefault(path, []).append(source)
    for path, sources in by_file.items():
        text, counts = "\n".join(sources), collections.Counter(sources)
        for source in sources:
            if counts[source] != 1 or INVARIANT_MARK.search(source):
                continue
            if reached is not None and unspaced(source) not in reached.get(path, ()):
                continue
            if is_control(source, text, rule):
                rows.append([t for t in tests if source_name(path) in imports[t]])
    runs = sum(len(r) for r in rows)
    out = f"{len(rows)} control{'s' if len(rows) != 1 else ''} · {runs} test-file run{'s' if runs != 1 else ''}"
    total = None
    if known is not None:
        total = sum(seconds[t] for r in rows for t in r) + (known if rows else 0)
        out += f" · about {duration(total)}, from each file's usual time and a baseline run of each"
    else:
        each = falsify_per_control(project, True)
        if each is not None and rows:
            total = each * len(rows)
            out += f" · about {duration(total)} at {duration(each)} a control, as the last runs took"
        elif rows:
            out += " · no usual time yet"
    said = ["estimate · " + out]
    cap = float(tidy_config(project)["falsify_cap"])
    if total is not None and total > cap * 60:
        said.append(over_cap(total, cap, rows, seconds if known is not None else {}))
    said.append(("reached by the tests named, run once with coverage" if reached is not None else
                 "every guard in the code they import — set falsify.coverage to count only the ones they reach"))
    missing = sorted(t for t, s in seconds.items() if s is None)
    if missing:
        said.append("no usual time for " + ", ".join(missing[:3]) + (" …" if len(missing) > 3 else "")
                    + " — the gate or test-all records one")
    return said + notes


def over_cap(total: float, cap: float, rows: list, seconds: dict) -> str:
    """What to do with a proof over `tidy.falsify_cap`. When one test file's runs are most of it —
    each control reruns the whole file — smaller pieces rerun it just the same: the file is split
    first, its own task, and the change is estimated again in the part it lands in (§28). A test merge
    needs no estimate: `tidy-merge` proves it (CH-209)."""
    share = {t: s * (1 + sum(1 for r in rows if t in r)) / total for t, s in seconds.items() if s}
    big = max(share, key=share.get) if share else None
    if big and share[big] > 0.5:
        return (f"over tidy.falsify_cap ({duration(cap * 60)}): {round(100 * share[big])}% of it is {big}'s runs, "
                f"{duration(seconds[big])} each, once per control — smaller pieces rerun it whole just the same. "
                f"Split {big} first (`tidy: split`, its own task; the change waits on it), then estimate the change "
                "again")
    return (f"over tidy.falsify_cap ({duration(cap * 60)}): smaller — one helper, one package — until each part fits")


def whole_reached(project: Project, fork: str, touched: dict, notes: list | None = None) -> dict:
    """{source file: {lines run, spaces taken out}} — what the tests a branch changed reached as they
    were at `fork`, run once there with `falsify.coverage`. A guard none of them reached cannot have
    lost the test that noticed it. A test added since `fork` lost nothing, so is not run."""
    prefix = git_prefix(project.root)
    there = {rel: before for rel, (before, _after) in touched.items()
             if (before is None or before) and git(project.root, "cat-file", "-e", f"{fork}:{prefix}{rel}").returncode == 0}
    if not there:
        if notes is not None:
            notes.append(f"coverage: no test that was there at {fork[:9]} changed — nothing it noticed can be lost")
        return {}
    say = (lambda line: notes.append(line)) if notes is not None else (lambda *_: None)
    with heavy_lock(project, "falsify coverage", print):
        with scratch_tree(project, fork, say) as (tree, env):
            reached, said = covered_lines(project, tree, there, env)
    if notes is not None:
        cover, table = coverage_config(project) or {}, runners(project)
        unnamed = sorted(f for (index, _cwd), files in group_files(project, sorted(there)).items()
                         if not named_coverage(table[index], cover) for f in files if there[f])
        named = sum(len(n) for rel, n in there.items() if n and rel not in unnamed)
        outside = sorted(rel for rel, n in there.items() if n is None)
        whole = [f"{len(fs)} whole file{'s' if len(fs) != 1 else ''} ({why}: {', '.join(fs[:3])})"
                 for fs, why in ((outside, "a change outside any test"), (unnamed, "no `coverage_named` for their runner"))
                 if fs]
        notes.append(f"coverage: ran {named} changed test{'s' if named != 1 else ''} by name"
                     + "".join(f" and {w}" for w in whole) + f" at {fork[:9]}")
        notes.extend(said)
    return reached


UNREACHED = "no test reaches it"


SURVIVED_THERE_TOO = re.compile(r"survived at \S+ too")


def read_baseline(project: Project) -> dict:
    """`spry/baseline.json` as a dict; empty when it is missing or unreadable."""
    try:
        data = json.loads(read(os.path.join(project.spry, "baseline.json")))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def survivors_on_main(project: Project) -> dict:
    """CH-199: `spry/baseline.json`'s `survivors` — {control key: {file, line, slice}}: guards that survived on
    the main branch too, so no test noticed them before any slice. They are not drafted again."""
    try:
        data = json.loads(read(os.path.join(project.spry, "baseline.json")))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}
    found = data.get("survivors") if isinstance(data, dict) else None
    return found if isinstance(found, dict) else {}


def keep_survivors(project: Project, slice_id: str, results: list) -> int:
    """List in `spry/baseline.json` each control `results` found surviving where the branch began too
    (`survived at <ref> too`); drop a listed one this run caught — a test now notices it — and one whose
    line is gone from its file. One entry a line, sorted by key, so two slices that each add one rarely
    touch the same lines. Returns how many it added."""
    new = {control_key(e["file"], e["find"]): {"file": e["file"], "line": " ".join(e["find"].split()), "slice": slice_id}
           for e, r, n in results
           if r == "survived" and e.get("file") and e.get("find") and SURVIVED_THERE_TOO.fullmatch((n or "").strip())}
    caught = {control_key(e["file"], e["find"]) for e, r, _n in results if r == "caught" and e.get("file") and e.get("find")}
    data = read_baseline(project)
    before = survivors_on_main(project)
    known = {k: v for k, v in before.items() if k not in caught}
    lines_of: dict = {}
    for key, entry in list(known.items()):
        source = entry.get("file") if isinstance(entry, dict) else None
        if source not in lines_of:
            try:
                lines_of[source] = {unspaced(l) for l in read(os.path.join(project.root, source)).split("\n")} if source else set()
            except (OSError, UnicodeDecodeError):
                lines_of[source] = set()
        if unspaced(entry.get("line", "") if isinstance(entry, dict) else "") not in lines_of[source]:
            del known[key]   # its line is gone: nothing left to test
    added = len(set(new) - set(known))
    known.update(new)
    if known == before:
        return 0
    write_baseline(project, {**data, "survivors": known})
    return added


def write_baseline(project: Project, data: dict) -> None:
    """Write `spry/baseline.json`: each object in it one entry a line, sorted by key, so two slices that
    each change one entry rarely touch the same lines. Refuses over a file it cannot read — one left
    with conflict markers — rather than write it again without what it held."""
    path = os.path.join(project.spry, "baseline.json")
    if os.path.exists(native(path)):
        try:
            json.loads(read(path))
        except (OSError, ValueError, UnicodeDecodeError) as e:
            raise PlanError(f"spry/baseline.json cannot be read ({e}) — mend it first; nothing was written")
    parts = []
    for key in sorted(data):
        value = data[key]
        if isinstance(value, dict):
            body = ",\n".join(f"  {json.dumps(k)}: {json.dumps(value[k], sort_keys=True)}" for k in sorted(value))
            parts.append(f" {json.dumps(key)}: {{" + (f"\n{body}\n " if body else "") + "}")
        else:
            parts.append(f" {json.dumps(key)}: {json.dumps(value, sort_keys=True)}")
    write(os.path.join(project.spry, "baseline.json"), "{\n" + ",\n".join(parts) + "\n}\n")


def mark_unreached(project: Project, plan: list, notes: list | None = None) -> None:
    """CH-197: with `falsify.coverage` set, the tests that could notice the drafted guards run once, with
    coverage, at HEAD; a guard none of them ran is marked `unreached`, and `run` records it `survived — no
    test reaches it` with nothing run — the gap falsify exists to find, found for the price of one run.
    A coverage run that fails marks nothing: every guard is then run as before."""
    tests = sorted({f for e in plan for f in e.get("files") or []})
    if not tests:
        return
    say = (lambda line: notes.append(line)) if notes is not None else (lambda *_: None)
    head = git(project.root, "rev-parse", "HEAD").stdout.strip()
    try:
        with heavy_lock(project, "falsify coverage", print):
            with scratch_tree(project, head, say) as (tree, env):
                zero: dict = {}
                reached, said = covered_lines(project, tree, {f: None for f in tests}, env, zero)
    except PlanError as e:
        say(f"coverage: not used — {e}; every guard is drafted to run")
        return
    if not reached or zero.get(None):
        say("coverage: " + ("a coverage run failed" if zero.get(None) else "the run reported no line reached")
            + " — every guard is drafted to run")
        for line in said:
            say(line)
        return
    gaps = 0
    for entry in plan:
        # Unreached only on a line lcov records with no hit: lcov names only the line a statement starts
        # on, so a wrapped condition's second line, or a clause in a query string, is never named at all.
        if entry.get("files") and unspaced(entry["find"]) in zero.get(entry["file"], ()):
            entry["unreached"] = True
            gaps += 1
    say(f"coverage: {len(tests)} test file{'s' if len(tests) != 1 else ''} run once at {head[:9]}; {gaps} of {len(plan)} "
        f"guard{'s' if len(plan) != 1 else ''} no test reached {'are' if gaps != 1 else 'is'} marked `unreached` — "
        "recorded `survived — no test reaches it`, nothing run")
    for line in said:
        say(line)


def falsify_suggest(project: Project, slice_id: str, base: str, fallback: bool = True, notes: list | None = None,
                    whole: bool = False) -> list:
    """A draft plan from the source lines this branch added: the lines that refuse, stop or decide.
    A line the branch only moved — its text was removed elsewhere in the same diff — is left out: its
    tests were another slice's. With no guard among them, the lines that compute or store something
    are offered instead (`fallback`), so a slice that changes a value — a key, a digest — still has
    candidates. `notes` collects what a person should know about the draft.
    `whole`: for a branch that changed only tests — the guards of the code its changed tests import,
    expected of those test files, so a merge of tests shows what they still notice (`run --before`)."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise PlanError(f"no slice {slice_id}")
    story = item.parent.id if item.parent and item.parent.type == "story" else None
    expect = [f"{story}/{ac}" for ac in item.fm.get("covers") or []] if story else []
    if item.parent and item.parent.type in ("bug", "task"):
        expect = [item.parent.id]  # no criteria: its tests cite the bug or the task
    rule = control_rule(project)
    dropped: collections.Counter = collections.Counter()
    reached = None
    if whole:
        changed, added, imports = whole_sources(project, base)
        removed, expect, fallback = collections.Counter(), changed, False
        if notes is not None:
            notes.append(f"whole: {len({p for p, _ in added})} source files imported by {len(changed)} changed test "
                         f"files — {', '.join(changed[:3])}{' …' if len(changed) > 3 else ''}")
        fork = fork_point(project, base)
        touched = touched_tests(project, fork)
        names_now = {rel: after for rel, (_before, after) in touched.items()}
        if coverage_config(project) is not None and changed:
            reached = whole_reached(project, fork, touched, notes)
    else:
        added, removed = diff_source(project, base, dropped)
    texts: dict = {}

    def text_of(path):
        if path not in texts:
            try:
                texts[path] = read(os.path.join(project.root, path))
            except (OSError, UnicodeDecodeError):
                texts[path] = ""
        return texts[path]

    def once(path, source):
        return text_of(path).count(source) == 1

    cited = list(expect) if whole else \
        sorted({path for ref in expect for path, _, _ in project.tests.get(ref, []) + project.item_tests.get(ref, [])})

    def entry(path, source, with_, label):
        out = {"control": " ".join(source.split())[:70], "file": path, "find": source,
               "with": with_, "mutation": label, "expect": list(expect)}
        if whole:
            out["whole"] = True  # only the changed tests that import this file can notice it, so only they are expected
            out["expect"] = out["files"] = [t for t in changed if source_name(path) in imports[t]]
            names = set().union(*(names_now.get(t) or set() for t in out["files"])) if out["files"] else set()
            if names:  # the changed tests by name first, where a runner has `named`; the whole files after
                out["names"] = sorted(names)
        elif cited:  # only the tests that can notice: those naming the source file; none → nothing to run
            out["files"] = naming_tests(project, path, cited)
        return out

    plan, moved, marked, unreached = [], 0, 0, 0
    for path, source in added:
        if once(path, source) and is_control(source, text_of(path), rule):
            if reached is not None and unspaced(source) not in reached.get(path, ()):
                unreached += 1
                continue
            squeezed = unspaced(source)
            if removed[squeezed] > 0:
                removed[squeezed] -= 1
                moved += 1
                continue
            if INVARIANT_MARK.search(source):
                marked += 1
                continue
            for with_, label in mutations_for(source, *neighbours(text_of(path), source))[:1]:
                plan.append(entry(path, source, with_, label))
    if notes is not None:
        if reached is not None:
            notes.append(f"coverage: {len(plan)} of {len(plan) + unreached} guards reached by the changed tests at "
                         f"{fork[:9]} are drafted; {unreached} no changed test reached {'are' if unreached != 1 else 'is'} "
                         "left out — only a test that reached a guard can lose it")
        if moved:
            notes.append(f"{moved} guard{'s' if moved != 1 else ''} the branch only moved "
                         f"{'are' if moved != 1 else 'is'} left out: the text was removed elsewhere in the same diff, "
                         "spaces aside")
        if marked:
            notes.append(f"{marked} guard{'s' if marked != 1 else ''} marked `invariant` "
                         f"{'are' if marked != 1 else 'is'} left out: no test can reach {'them' if marked != 1 else 'it'}")
        if dropped:
            notes.append(f"{sum(dropped.values())} added line{'s' if sum(dropped.values()) != 1 else ''} in "
                         "`falsify.exclude` left out — " + ", ".join(f"{n} by {g}" for g, n in dropped.most_common()))
        unwritten = sum(1 for e in plan if e["mutation"] == WRITE_ONE)
        if unwritten:
            notes.append(f"{unwritten} control{'s' if unwritten != 1 else ''} with `mutation: {WRITE_ONE}`: deleting the "
                         "line would not parse — set `with` and `mutation` before the run")
        unnamed = sum(1 for e in plan if e.get("files") == [])
        if unnamed:
            notes.append(f"{unnamed} control{'s' if unnamed != 1 else ''} with `files: []`: no test citing `expect` names the "
                         "source file, so the run reports `survived` without running — write a test that does, or remove "
                         "`files` to run them all")
    known = {} if whole else survivors_on_main(project)   # test-review's --whole proves the tests it adds for them
    on_main = [e for e in plan if known and e.get("file") and e.get("find") and control_key(e["file"], e["find"]) in known]
    if on_main:
        plan = [e for e in plan if e not in on_main]
        if notes is not None:
            notes.append(f"{len(on_main)} guard{'s' if len(on_main) != 1 else ''} already survive{'s' if len(on_main) == 1 else ''} "
                         f"on the main branch, listed in spry/baseline.json — not drafted; test-review offers each a test")
    if plan and not whole and coverage_config(project) is not None:
        mark_unreached(project, plan, notes)
    if plan or not fallback or on_main:
        return plan
    for path, source in added:
        if len(plan) == FALLBACK_CONTROLS:
            break
        if STATEMENT_LINE.match(source) and once(path, source) and whole_statement(source, *neighbours(text_of(path), source)):
            plan.append(entry(path, source, "", "delete the line — no guard was added; keep the lines a test must notice"))
    return plan


# ---------------------------------------------------------------- commands

def cmd_runs(project, args) -> int:
    print("\n".join(runs_report(project)))
    return 0


command("runs", "the heavy runs in this clone — gates, falsify — each with its step and about how long is left",
        None, cmd_runs, needs="light")


def args_statusline(p):
    p.add_argument("--after", metavar="COMMAND", help="a status line of your own, run first: its line takes the place of the session's")
    p.add_argument("--install", action="store_true", help="set Claude Code's status line to this, in .claude/settings.local.json")
    p.add_argument("--remove", action="store_true", help="take it out again, putting back the status line you had")


def cmd_statusline(project, args) -> int:
    if not (args.install or args.remove):
        print(statusline(sys.stdin.read() if not sys.stdin.isatty() else "", args.after, args.root))
        return 0
    print("\n".join(statusline_install(project, args.remove)))
    return 0


command("statusline", "Claude Code's status line: the session's folder, branch, model and context used, then this folder's build and "
        "this clone's heavy runs (reads the session's JSON on stdin)",
        args_statusline, cmd_statusline, needs=lambda args: "light" if args.install or args.remove else "none")


def args_falsify(p):
    fsub = p.add_subparsers(dest="action", required=True)
    q = fsub.add_parser("suggest", help="draft a plan from the source lines this branch added")
    q.add_argument("slice")
    q.add_argument("--base", help="branch to diff against (default: main_branch in config)")
    q.add_argument("--out", help="where to write the plan (default: .spry/falsify/<slice>.json)")
    q.add_argument("--whole", action="store_true", help="for a branch that changed only tests: the guards of the "
                   "code its changed tests import, expected of those tests (/spry:test-review)")
    q = fsub.add_parser("estimate", help="what proving a change to these tests would cost, before it is made "
                        "(/spry:test-review, /spry:tidy)")
    q.add_argument("--tests", nargs="+", required=True, metavar="FILE[::NAME]",
                   help="test files, or tests in them by name")
    q = fsub.add_parser("run", help="remove each control, run the tests that should notice, restore")
    q.add_argument("plan")
    q.add_argument("--dry-run", action="store_true", help="validate and list what would run")
    q.add_argument("--record", metavar="SLICE", help="write the results into this slice's Falsify table; "
                   "rows of controls not run stay")
    q.add_argument("--replace", action="store_true", help="with --record: drop the rows this run did not write")
    q.add_argument("--before", metavar="REF", help="run each survivor again where the branch left REF: caught there "
                   "means the branch lost the test that noticed")
    q.add_argument("--jobs", type=int, help="worktrees to run in parallel (default: falsify.parallel; 1 = serial)")
    q.add_argument("--for", dest="span", metavar="TIME", help="a run in pieces: start no control after TIME (30m, 1h, "
                   "1h30m) and record what ran; the next run skips every control with a row (needs --record)")
    q.add_argument("--again", action="store_true", help="with --for: run the controls that have a row too")
    q.add_argument("--no-warm", action="store_true", help="every runner cold, as with no `warm` in the config")
    q.add_argument("--compare", action="store_true", help="each control warm, then cold: the cold result is kept, and "
                   "every difference is said and logged in .spry/falsify/compare.jsonl")
    q = fsub.add_parser("warm-check", help="prove each runner's `warm` on this project: start it, compare its baseline "
                        "with the cold one, run the self-check (writes no config)")
    q.add_argument("--plan", help="check on this plan's first test file and control for each runner")
    q.add_argument("--try", dest="candidate", metavar="COMMAND", help="a candidate `warm` line, tested in memory "
                   "(needs --runner)")
    q.add_argument("--runner", type=int, metavar="N", help="the runner --try is for, counted from 1")
    q.add_argument("--slot", type=int, default=1, help="the slot number its environment gets (default 1)")


def falsify_off(project: Project) -> bool:
    """`falsify.enabled: false`: the project has turned falsify off."""
    conf = project.config.get("falsify")
    return isinstance(conf, dict) and conf.get("enabled") is False


def asked_by_name(args) -> bool:
    """The proof `merge-check` asks of a branch that changed only tests: `suggest --whole`, and a run of the
    plan it drafts. It works with falsify off too: a project with no coverage command has no other way."""
    if args.action == "suggest" or getattr(args, "before", None):
        return bool(getattr(args, "whole", False) or getattr(args, "before", None))
    try:
        plan = json.loads(read(args.plan))
    except (OSError, ValueError):
        return False
    return isinstance(plan, list) and plan_whole([e for e in plan if isinstance(e, dict)])


def cmd_falsify(project, args) -> int:
    try:
        if args.action in ("suggest", "run") and falsify_off(project) and not asked_by_name(args):
            print("falsify is off in this project (`falsify.enabled: false`): nothing to run, and merge-check "
                  "asks for no controls — go on to the gate. Only a branch that changes nothing but tests, and may "
                  "loosen one, is asked for a proof: `suggest SL-n --whole` drafts it")
            return 0
        if args.action == "estimate":
            print("\n".join(falsify_estimate_tests(project, args.tests)))
            return 0
        if args.action == "warm-check":
            return warm_check(project, plan_path=args.plan, candidate=args.candidate, runner_n=args.runner, slot=args.slot)
        if args.action == "suggest":
            base = args.base or project.config.get("main_branch", default("main_branch"))
            notes: list = []
            plan = falsify_suggest(project, args.slice, base, notes=notes, whole=args.whole)
            out = args.out or os.path.join(project.root, ".spry", "falsify", f"{args.slice}.json")
            os.makedirs(native(os.path.dirname(out)), exist_ok=True)
            write(out, json.dumps(plan, indent=2, ensure_ascii=False) + "\n")
            if not plan and not args.whole and not added_or_none(project, base):
                print("the branch adds no source lines — nothing to falsify; merge-check accepts an empty table")
                return 0
            print(f"{len(plan)} candidate control{'s' if len(plan) != 1 else ''} → {project.rel(out)}")
            if plan:
                print("estimate · " + falsify_estimate(project, plan))
            if plan and not plan[0]["expect"]:
                print("fill in `expect` — the slice covers no story criteria and is not under a bug or a task; "
                      "name a test file if one guards it")
            for note in notes:
                print(note)
            if plan:
                print("keep every control — `merge-check` blocks one with no row; narrow each `expect` to the criteria "
                      "it serves; one that cannot run (a clock, a network) gets the row `skipped — <reason>`; fixtures and demo "
                      "data go in `falsify.exclude`, a guard no test can reach takes a `// invariant` comment")
            print(f"then: falsify run {project.rel(out)} --dry-run, and with --record {args.slice}")
            return 0
        if not args.dry_run and pull_main(project, print) == "conflict":
            return 1
        started, cpu = time.time(), children_cpu()
        WARM_MODES.clear()
        COLD_LOAD[:] = [0.0, 0.0]
        WARM_OFF[0] = bool(args.no_warm)
        WARM_COMPARE[0] = [] if args.compare else None
        if args.compare and args.no_warm:
            raise PlanError("--compare runs each control warm and cold: not with --no-warm")
        stop, done = None, frozenset()
        if args.span:
            span = parse_span(args.span)
            if not args.record:
                raise PlanError("a run in pieces keeps what each piece ran: add --record SL-n")
            if args.replace:
                raise PlanError("--replace would drop the rows the earlier pieces wrote — not with --for")
            # the time waited for the lock is not the run's: other sessions ran in it
            stop = lambda: time.time() - started - LOCK_WAITED[0] >= span  # noqa: E731
            item = project.items.get(args.record)
            if item is not None and not args.again:  # a pending row is checked again, never skipped
                done = falsify_keys(item) - falsify_pending_keys(item)
        stopped = False
        try:
            results = falsify_run(project, args.plan, dry=args.dry_run, jobs=args.jobs, stop=stop, done=done,
                                  before=args.before)
        except Interrupted as e:  # what finished is recorded; a survivor `--before` did not reach is pending
            results, stopped = e.results, True
            if args.before:
                results = falsify_pending(project, results, args.before)
        if args.before and not args.dry_run and not stopped:
            try:
                results = falsify_before(project, results, args.before, jobs=args.jobs, stop=stop)
            except Interrupted as e:
                results, stopped = e.results, True
        if not args.dry_run and not stopped:
            waited = round(LOCK_WAITED[0], 1)
            counts = {r: sum(1 for _, x, _ in results if x == r) for r in ("caught", "survived", "unreliable")}
            spent = children_cpu()
            pace_log(project, "falsify", time.time() - started - waited, controls=len(results),
                     **({"waited": waited} if waited >= 0.1 else {}),
                     **({"cpu": round(spent - cpu, 1)} if cpu is not None and spent is not None else {}),
                     **({"mode": dict(sorted(WARM_MODES.items()))} if WARM_MODES else {}),
                     **({"trials": sorted(warm_trials(project))} if WARM_MODES and warm_trials(project) else {}),
                     **({"whole": True} if plan_whole([e for e, _, _ in results]) else {}),
                     **({"load": [round(COLD_LOAD[0], 1), round(COLD_LOAD[1], 1)]} if COLD_LOAD[0] or COLD_LOAD[1] else {}),
                     **counts)
            claim_touch(project)
    except PlanError as e:
        print("plan refused: " + str(e), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted — every file was restored", file=sys.stderr)
        return 130
    if results:
        rows = falsify_rows(results)
        print("\n| Control | Mutation | Expect | Result |\n|---|---|---|---|\n" + "\n".join(rows))
        if args.record:
            try:
                doc, kept = record_falsify(Project(project.root), args.record, rows, replace=args.replace)
                print("recorded in " + project.rel(doc))
                listed = keep_survivors(Project(project.root), args.record, results)
                if listed:
                    print(f"listed {listed} guard{'s' if listed != 1 else ''} that survived on the main branch too in "
                          "spry/baseline.json — not drafted again; test-review offers each a test")
                if kept:
                    print(f"kept {kept} row{'s' if kept != 1 else ''} this run did not touch — "
                          "a control whose line has changed since keeps its old row: `--replace` with the whole plan drops it")
            except PlanError as e:
                print(str(e), file=sys.stderr)
                return 1
        if stopped:
            print(f"interrupted — every file was restored; the {len(results)} control{'s' if len(results) != 1 else ''} "
                  f"that finished {'are recorded' if args.record else 'are above'}", file=sys.stderr)
            return 130
        survivors = sum(1 for _, r, _ in results if r == "survived")
        if survivors:
            print(f"{survivors} survived — each needs a new test or a written reason before the slice closes: "
                  "write the test and run a plan of only the survivors (`--record` keeps the other rows), or, when "
                  "no test should catch it, write the reason after `survived` in its row for a person to accept")
        if WARM_COMPARE[0] is not None:
            differ = len(WARM_COMPARE[0])
            print("compare · " + (f"{differ} control{'s' if differ != 1 else ''} differed warm and cold — the cold results are "
                                  "kept; each is in .spry/falsify/compare.jsonl" if differ else
                                  "warm and cold agreed on every control" if "compare" in WARM_MODES.values() else
                                  "no runner ran warm, so nothing was compared"))
        unreliable = sum(1 for _, r, _ in results if r == "unreliable")
        if unreliable:
            print(f"{unreliable} unreliable — the tests were red, timed out or broke before the control was tried "
                  "(each row's note says which): fix that first, then run those controls again")
    if stopped:
        print("interrupted — every file was restored; no control had finished", file=sys.stderr)
        return 130
    return 0


command("falsify", "prove a slice's tests notice its safeguards", args_falsify, cmd_falsify)
