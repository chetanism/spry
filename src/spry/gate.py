# ---------------------------------------------------------------- gate

@dataclass
class CodeState:
    """What the working tree holds: `files`, {path: "mode blob"} for every file git tracks or would add;
    `code`, a hash of those outside `checks.docs`; `base`, the same of the commit the branch left the main
    branch at, since what a run "affected" depends on it. `loose`: the size and time of each new file in a
    folder of build output, which is not code until git has it. `head` is the commit, and `turns` how often
    git put another tree here (a checkout, a stash), from HEAD's log."""
    files: dict
    code: str
    base: str
    loose: str = ""
    head: str = ""
    turns: int = 0


def doc_globs(project: Project) -> list:
    return [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]


def code_digest(project: Project, files: dict) -> str:
    """The hash of the files outside `checks.docs`, by path, mode and content."""
    docs, digest = doc_globs(project), hashlib.sha256()
    for path in sorted(files):
        if not any(g.match(path) for g in docs):
            digest.update(f"{path} {files[path]}\n".encode("utf-8", "replace"))
    return digest.hexdigest()


LOOSE_DIRS = {"build", "dist", "target", "coverage"}   # of SKIP_DIRS, the names a source folder has too


def loose_files(project: Project) -> str:
    """New files in a folder of build output (`LOOSE_DIRS`) that git does not ignore, by size and time: what a run
    leaves, or a source folder named `build`. No pass outlives a change to one, but a stamp does: once
    committed they are in its key."""
    new = git(project.root, "ls-files", "-z", "-o", "--exclude-standard", "--", ".")
    said = []
    for path in sorted(filter(None, new.stdout.split("\0"))):
        if LOOSE_DIRS.intersection(path.split("/")[:-1]):
            with contextlib.suppress(OSError):
                was = os.lstat(native(os.path.join(project.root, path)))
                said.append(f"{path} {was.st_size} {was.st_mtime_ns}")
    return hashlib.sha256("\n".join(said).encode("utf-8", "replace")).hexdigest() if said else ""


def head_turns(project: Project) -> int:
    """How often HEAD's log says git changed the files here: every entry but a commit, which leaves them."""
    done = git(project.root, "reflog", "show", "--format=%gs", "HEAD", "--")
    return sum(1 for line in done.stdout.split("\n") if line and not line.startswith("commit")) if done.returncode == 0 else 0


def tree_status(project: Project) -> str:
    """What git says of the code not committed yet, staged apart from not: a check that compares with the commit
    (`git diff --exit-code`) answers otherwise once it is."""
    docs, prefix = doc_globs(project), git_prefix(project.root)
    done = git(project.root, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--", ".")
    return "\n".join(x for x in done.stdout.split("\0") if x and not any(g.match(x[3:].removeprefix(prefix)) for g in docs)
                     and not (x.startswith("??") and SKIP_DIRS.intersection(x[3:].split("/")[:-1])))   # what a run leaves


def tree_files(project: Project) -> dict | None:
    """{path: "mode blob"} — each file as git would commit it now, so the same content gives the same
    answer before `git add`, after it, and once committed. None outside git, or when git cannot say: the
    gate then runs. A deleted file is not there; untracked output a run leaves (`coverage`, `.spry`) is
    not code."""
    root = project.root
    staged = git(root, "ls-files", "-z", "-s", "--", ".")
    dirty = git(root, "ls-files", "-z", "-m", "--", ".")
    new = git(root, "ls-files", "-z", "-o", "--exclude-standard", "--", ".")
    if staged.returncode != 0 or dirty.returncode != 0 or new.returncode != 0:
        return None
    files = {}
    for line in filter(None, staged.stdout.split("\0")):
        meta, _, path = line.partition("\t")
        files[path] = " ".join(meta.split()[:2])
    changed = set(filter(None, dirty.stdout.split("\0")))
    changed |= {p for p in filter(None, new.stdout.split("\0")) if not SKIP_DIRS.intersection(p.split("/")[:-1])}
    if not changed:
        return files
    modes = os.name != "nt" and git(root, "config", "--type=bool", "--get", "core.fileMode").stdout.strip() != "false"
    plain = []
    for path in sorted(changed):
        full, was = native(os.path.join(root, path)), files.pop(path, "").split(" ")[0]
        if os.path.islink(full):
            done = git(root, "hash-object", "--stdin", input=os.readlink(full))
            if done.returncode != 0:
                return None
            files[path] = f"120000 {done.stdout.strip()}"
        elif os.path.isdir(full):   # a submodule at another commit; an untracked repository inside this one is just named
            head = git(full, "rev-parse", "HEAD").stdout.strip() if was == "160000" else "repository"
            files[path] = f"160000 {head}"
        elif os.path.isfile(full):
            runs = os.stat(full).st_mode & 0o100 if modes else was == "100755"
            plain.append((path, "100755" if runs else "100644"))
    if plain:
        if any("\n" in path or path.startswith('"') for path, _mode in plain):
            return None
        prefix = git_prefix(root)   # these paths git reads from the top of the repository, wherever it is asked
        done = git(root, "hash-object", "--stdin-paths", input="".join(f"{prefix}{path}\n" for path, _mode in plain))
        blobs = done.stdout.split()
        if done.returncode != 0 or len(blobs) != len(plain):
            return None
        files.update({path: f"{mode} {blob}" for (path, mode), blob in zip(plain, blobs)})
    return files


def code_state(project: Project) -> CodeState | None:
    """The working tree as the gate keys it, or None when git cannot say."""
    files = tree_files(project)
    if files is None:
        return None
    base, fork = "", git(project.root, "merge-base", f"{REMOTE}/{main_branch(project)}", "HEAD")
    if fork.returncode == 0 and fork.stdout.strip():
        listed = git(project.root, "ls-tree", "-r", "-z", fork.stdout.strip())
        if listed.returncode != 0:
            return None
        there = {}
        for line in filter(None, listed.stdout.split("\0")):
            meta, _, path = line.partition("\t")
            mode, _kind, blob = meta.split()
            there[path] = f"{mode} {blob}"
        base = code_digest(project, there)
    return CodeState(files, code_digest(project, files), base, loose_files(project),
                     git(project.root, "rev-parse", "HEAD").stdout.strip(), head_turns(project))


def named_commands(entries, key: str, prefix: str = "") -> list:
    """[(name, command, key)] from a config list of commands, each a string or {"name", "run"}."""
    out = []
    for n, entry in enumerate(entries or [], 1):
        name, command = (entry.get("name"), entry.get("run")) if isinstance(entry, dict) else (None, entry)
        command = str(command or "")
        out.append((prefix + (name or (command.split()[0] if command.split() else f"check {n}")), command, key))
    return out


STEP_TESTS = "step tests"
STEP_RELATED = "related tests"
# The test steps whose files the runner chooses, not spry: their files go in the step log (CH-103).
PICKED_STEPS = ("affected tests", STEP_RELATED)
TEST_FILE_STEPS = ("affected tests", "changed tests", STEP_TESTS, STEP_RELATED)


def step_estimates(project: Project, names: list) -> dict:
    """{step name: seconds} — the median of the last five green runs of each of `names` in the step
    log (§17). Steps that run given files (the changed tests, a step's tests) vary with the files, so
    they get none; nor does a step never timed green."""
    wanted = {n for n in names if not n.startswith(("changed tests", STEP_TESTS, STEP_RELATED))}
    times = {}
    for row in reversed(pace_steps(project)):
        if row.get("command") != "gate" or not isinstance(row.get("steps"), list):
            continue
        for step in row["steps"]:
            if (isinstance(step, list) and len(step) == 3 and step[0] in wanted and step[2] is True
                    and isinstance(step[1], (int, float)) and len(times.setdefault(step[0], [])) < 5):
                times[step[0]].append(float(step[1]))
        if wanted and all(len(times.get(n, [])) == 5 for n in wanted):
            break
    def median(values):
        v, m = sorted(values), len(values) // 2
        return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2
    return {n: median(t) for n, t in times.items() if t}


def parse_span(text: str) -> float:
    """Seconds in `30m`, `1h`, `1h30m`, `90s`; a bare number is minutes."""
    found = re.fullmatch(r"\s*(?:(\d+)\s*h)?\s*(?:(\d+)\s*m)?\s*(?:(\d+)\s*s)?\s*", text or "")
    if text and text.strip().isdigit():
        return int(text) * 60.0
    if not found or not any(found.groups()):
        raise PlanError(f"--for {text}: a time such as 30m, 1h or 1h30m")
    h, m, sec = (int(g or 0) for g in found.groups())
    return h * 3600.0 + m * 60 + sec


def duration(seconds: float) -> str:
    """`42s`, `3m40s`, `1h05m` — a duration as a person reads it."""
    s = max(0, round(seconds))
    return f"{s}s" if s < 60 else f"{s // 60}m{s % 60:02d}s" if s < 3600 else f"{s // 3600}h{s % 3600 // 60:02d}m"


def gate_steps(project: Project, fast: bool = False, changed_tests: list | None = None,
               label: str = "changed tests", related: str | None = None) -> list:
    """[(name, command, cwd)] — fast checks cheapest first, then, unless `fast`, the affected tests —
    or, given `changed_tests`, those files through their falsify runners — then `tests.always`.
    `fast` with `changed_tests` is a step's commit (§15): the fast checks, then the step's own tests,
    then, given `related`, the tests the project's runner relates to the step's source files."""
    tests = project.config.get("tests", {})
    steps = named_commands(project.config.get("checks", {}).get("fast"), "checks.fast")
    if not fast and changed_tests is None:
        steps.append(("affected tests", str(tests.get("affected") or ""), "tests.affected"))
    if not fast:
        steps += named_commands(tests.get("always"), "tests.always", "always: ")
    for name, command, key in steps:
        if not command.strip() or re.search(r"<[a-z][a-z ,/-]*>", command):
            raise SystemExit(f"spry.config.json: `{name}` has no command yet — set {key}")
    steps = [(name, command, project.root) for name, command, _key in steps]
    if changed_tests:
        at = len(steps) - (0 if fast else len(tests.get("always") or []))
        table = runners(project)
        steps[at:at] = [(f"{label}{'' if cwd == project.root else ' in ' + os.path.relpath(cwd, project.root).replace(os.sep, '/')}",
                         runner_command(project, table[index], cwd, files), cwd)
                        for (index, cwd), files in group_files(project, changed_tests).items()]
    if related:
        steps.append((STEP_RELATED, related, project.root))
    return steps


def step_options(project: Project) -> dict:
    """{(step, command): (input globs, reuse)} from `checks.fast` and `tests.always`. `inputs` are documents
    the step reads: they count in its key, though `checks.docs` leaves them out of the code. `reuse:
    false` marks one whose answer can change with no file changing (a scan against today's advisories);
    `"commit"` one that reads commits (their messages, the history), whose pass is of one commit."""
    out = {}
    for entries, key, prefix in ((project.config.get("checks", {}).get("fast"), "checks.fast", ""),
                                 (project.config.get("tests", {}).get("always"), "tests.always", "always: ")):
        for (name, command, _key), entry in zip(named_commands(entries, key, prefix), entries or []):
            if not isinstance(entry, dict):
                continue
            inputs, reuse = entry.get("inputs", []), entry.get("reuse", True)
            if not isinstance(inputs, list) or not all(isinstance(g, str) and g for g in inputs):
                raise SystemExit(f"spry.config.json: `inputs` of {key}'s `{name}` takes a list of globs")
            if not isinstance(reuse, bool) and reuse != "commit":
                raise SystemExit(f"spry.config.json: `reuse` of {key}'s `{name}` takes true, false or \"commit\"")
            out[name, command] = (inputs, reuse)
    return out


@dataclass
class GatePlan:
    """What a gate would run: `steps` as [(name, command, cwd)], the first `checks` of them fast checks;
    `inputs`, {step: the globs of documents its key counts}; `fresh`, the steps `reuse: false` marks;
    `commits`, those whose pass is of one commit;
    `generated`, the steps of `checks.generate`; `said`, what to print."""
    steps: list
    checks: int
    mode: str | None
    inputs: dict
    fresh: set
    commits: set
    generated: dict
    documents: bool
    said: list


def gate_plan(project: Project, changes, fast: bool = False, full: bool = False, step_tests: list | None = None,
              related: str | None = None, force: bool = False) -> GatePlan:
    """The steps for what the branch changed (`branch_changes`): all of them; the changed test files in place of
    the affected tests when only tests changed; or, when only documents did, those that read one."""
    steps = gate_steps(project, fast, changed_tests=step_tests or None, label=STEP_TESTS, related=related if fast else None)
    checks, options = len(project.config.get("checks", {}).get("fast") or []), step_options(project)
    paths, said, mode = changes[1] if changes else [], [], None
    documents = bool(changes) and documents_only(project, paths) and not force
    if documents:
        def reads(step):
            globs = [glob_regex(g) for g in options.get(step[:2], ((), True))[0]]
            return any(g.match(p) for g in globs for p in paths)
        kept = [reads(step) for step in steps]
        left = [step[0] for step, keep in zip(steps, kept) if not keep]
        said += [f"– {', '.join(left)} skipped: only documents changed since {changes[0]}"] if left else []
        checks = sum(kept[:checks])
        steps = [step for step, keep in zip(steps, kept) if keep]
    elif changes and not fast and not full:
        files, why_not = tests_only(project, paths)
        if files is not None and why_not:
            said.append(f"– the branch changes only test files, but {why_not} — running the affected tests")
        elif files is not None:
            mode = "tests-only"
            steps = gate_steps(project, fast, changed_tests=files)
            said.append(f"– tests-only: the branch changes only test files since {changes[0]} — "
                        + (f"running {len(files)} of them" if files else "it only removed them, so none to run")
                        + ", not the affected tests (`gate --full` runs those)")
    generated = {} if fast or not changes else {(n, c): globs for n, c, _d, globs in generate_steps(project, paths)}
    # after the checks, before the tests: a stale file is told of before minutes of tests
    steps = steps[:checks] + [(n, c, project.root) for n, c in generated] + steps[checks:]
    inputs = {step: options[step][0] for step in options if options[step][0]}
    return GatePlan(steps, checks, mode, {**inputs, **generated}, {s for s in options if not options[s][1]},
                    {s for s in options if options[s][1] == "commit"}, generated,
                    documents, said)


def step_keys(project: Project, state: CodeState | None, plan: GatePlan) -> list:
    """One key a step: the code, the code where the branch began, the command and its folder, and the
    documents it reads. Two runs with one key ask the same question. [None, …] outside git."""
    if state is None:
        return [None] * len(plan.steps)
    keys = []
    for name, command, cwd in plan.steps:
        globs = [glob_regex(g) for g in plan.inputs.get((name, command), ())]
        read_too = [f"{p} {state.files[p]}" for p in sorted(state.files) if any(g.match(p) for g in globs)] if globs else []
        said = [state.code, state.base, os.path.relpath(cwd, project.root).replace(os.sep, "/"), command, *read_too]
        said += ["at " + state.head] if (name, command) in plan.commits else []
        keys.append(hashlib.sha256("\0".join(said).encode("utf-8", "replace")).hexdigest())
    return keys


def gate_key(keys: list) -> str | None:
    """A whole gate's key: every step's. None when one has none."""
    return None if None in keys else hashlib.sha256("\n".join(sorted(keys)).encode()).hexdigest()


def moved_files(project: Project, plan: GatePlan, before: CodeState, after: CodeState | None) -> list:
    """What changed under a run, of the code and the documents its steps read. ["?"] when git cannot say."""
    if after is None:
        return ["?"]
    if after.turns != before.turns:   # put back since or not, some step may have read the other tree
        return ["the whole tree (a checkout, stash or reset)"]
    docs, globs = doc_globs(project), [glob_regex(g) for step in plan.steps for g in plan.inputs.get(step[:2], ())]
    return [p for p in sorted(set(before.files) | set(after.files)) if before.files.get(p) != after.files.get(p)
            and (not any(g.match(p) for g in docs) or any(g.match(p) for g in globs))]


def passes_path(project: Project) -> str:
    return os.path.join(project.root, ".spry", "gate", "passes.json")


def step_id(project: Project, step) -> str:
    return os.path.relpath(step[2], project.root).replace(os.sep, "/") + " " + step[1]


def step_passes(project: Project) -> dict:
    """{step: {"key", "at"}} — each step whose last run in this checkout was green, and what it ran on. The last
    run alone, and per checkout: a step may read what another wrote (`types` after `build`), and those files
    are of the last run here."""
    try:
        kept = json.loads(read(passes_path(project)))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in kept.items() if isinstance(v, dict) and v.get("key")} if isinstance(kept, dict) else {}


def keep_passes(project: Project, drop: list, add: dict | None = None) -> None:
    """Forget `drop`'s passes and keep `add`'s. A step's pass goes before it runs, so a killed run leaves none:
    when it cannot be forgotten, the gate stops."""
    kept = step_passes(project)
    after = {**{k: v for k, v in kept.items() if k not in drop}, **(add or {})}
    if after == kept:
        return
    path = passes_path(project)
    os.makedirs(native(os.path.dirname(path)), exist_ok=True)
    write(path + ".new", json.dumps(after) + "\n")
    replace_file(path + ".new", path)


DEFAULT_RETRY_WHEN = default("tests.retry_when")
# Output of a run that broke from the machine, not the code: a rerun is what it needs.
LOAD_FAILURE = default("tests.load_when")
GATE_LOG = ".spry/gate/last.log"
GATE_FIRST = ".spry/gate/first.log"  # the first red since the last green, kept while reruns write last.log
GATE_KEEP_GOING = ("fast", "all", "off")
PICKED_KEPT = 30   # a step-log line stays short: the slowest files a test step ran


def package_dirs(project: Project) -> dict:
    """{package name: its folder from the root}, from every stack module that knows its manifests."""
    if getattr(project, "_package_dirs", None) is None:
        found = {}
        for m in STACK_MODULES:
            for name, folder in (m.package_dirs(project) if m.package_dirs else {}).items():
                found.setdefault(name, folder.replace(os.sep, "/"))
        project._package_dirs = found
    return project._package_dirs


def dirs_for(project: Project, output: str) -> dict:
    """The package folders, when a task runner's prefix is in the output; else nothing to look up."""
    return package_dirs(project) if any(TASK_LINE.match(line) for line in ANSI.sub("", output).split("\n")) else {}


def qualified(name: str, line: str, dirs: dict) -> str:
    """A path a task printed is its package's: `@pulse/ui:test: … src/a.test.ts` is `packages/ui/src/a.test.ts`,
    so namesakes in other packages stay apart."""
    m = TASK_LINE.match(line) if dirs else None
    folder = dirs.get(m.group(1)) if m else None
    if not folder or name.startswith((folder + "/", "/")):
        return name
    return folder + "/" + name


def ran_files(output: str, dirs: dict | None = None) -> dict:
    """{test file: seconds, or None when the runner printed none} — every file a runner's output
    says it ran. What `pace` counts as the files the affected tests picked (§17)."""
    found = {}
    for line in ANSI.sub("", output).split("\n"):
        for pattern in RAN_FILE:
            m = pattern.search(line)
            if not m:
                continue
            name = qualified(m.group(1).replace("\\", "/"), line, dirs or {})
            seconds = None
            if m.lastindex and m.lastindex >= 3 and m.group(2):
                seconds = float(m.group(2)) / (1000 if m.group(3) == "ms" else 1)
            if found.get(name) is None or seconds is not None:
                found[name] = seconds if seconds is None else round(max(seconds, found.get(name) or 0), 1)
            break
    return found


def picked(output: str, dirs: dict | None = None) -> dict:
    """What a gate's step-log line keeps of the files a test step ran: how many, and the
    `PICKED_KEPT` slowest as [path, seconds or None]."""
    files = ran_files(output, dirs)
    top = sorted(files.items(), key=lambda kv: (kv[1] is None, -(kv[1] or 0), kv[0]))[:PICKED_KEPT]
    return {"n": len(files), "top": [[name, seconds] for name, seconds in top]}


def failing_files(output: str, dirs: dict | None = None, printed: bool = False) -> list:
    """The test files a runner's output names as failed, as it printed them — with a task's package
    folder in front, given `dirs` — in order. `printed` leaves out those a stack module works out from
    another name, for a runner that prints no file."""
    lines = ANSI.sub("", output).split("\n")
    named = [(m.group(1).replace("\\", "/"), line) for line in lines for pattern in FAILING_FILE if (m := pattern.search(line))]
    if not printed:
        named += [pair for m in STACK_MODULES if m.failing_names for pair in m.failing_names(lines)]
    found = []
    for name in (qualified(n, line, dirs or {}) for n, line in named):
        if name not in found:
            found.append(name)
    return found


GATE_RULES_KEPT = 12   # a step-log line stays short: the rules a red check named most


def gate_rules(output: str) -> dict:
    """{rule: times} a failed check's output names, the most frequent first. Empty when its lines name
    none — a formatter lists files, not rules."""
    found = {}
    for line in ANSI.sub("", output).split("\n"):
        for pattern in GATE_RULES:
            m = pattern.search(line)
            if m:
                found[m.group(1)] = found.get(m.group(1), 0) + 1
                break
    return dict(sorted(found.items(), key=lambda kv: (-kv[1], kv[0]))[:GATE_RULES_KEPT])


def gate_pointer(steps: list, files: list, first: bool = False) -> str:
    """The last line of a red gate, so that even `| tail -1` says where the cause is; `first`, when an
    earlier red on the way here kept its own output."""
    named = f" — failing: {', '.join(files[:3])}{f' (+{len(files) - 3} more)' if len(files) > 3 else ''}" if files else ""
    return f"✗ {', '.join(steps)}{named} · full output {GATE_LOG}" + (f", the first red's {GATE_FIRST}" if first else "")


def gate_dir(project: Project) -> str:
    return os.path.join(project.root, ".spry", "gate")


def gate_failure(project: Project):
    """What the last red gate left in this checkout, or None."""
    try:
        record = json.loads(read(os.path.join(gate_dir(project), "last.json")))
    except (OSError, ValueError):
        return None
    return record if isinstance(record, dict) else None


def record_gate_failure(project: Project, failed: list, fingerprint: str, fast: bool, load: re.Pattern,
                        keep_files: list | None = None, files: list | None = None, keys: list | None = None,
                        tree: str = "") -> None:
    """The full output of every failed step in `.spry/gate/last.log`, and what a rerun needs in `last.json`
    (`files`, when given, are the test files still failing; `keys`, what each red step ran on, and `tree`, what was not committed then). The first red since the last green is kept
    in `first.log` too (CH-177): a rerun that fails another way, or a flaky test, never loses the
    output that started it. Never fails the gate."""
    output = "\n".join(o for _n, _c, o in failed)
    files = files or failing_files(output, dirs_for(project, output)) or keep_files or []
    try:
        os.makedirs(native(gate_dir(project)), exist_ok=True)
        log = "".join(f"== {name} · {command}\n{out.rstrip()}\n\n" for name, command, out in failed)
        write(os.path.join(gate_dir(project), "last.log"), log)
        if first_red_branch(project) != current_branch(project):   # none yet, or another branch's
            write(os.path.join(project.root, GATE_FIRST), f"# the first red since the last green on "
                  f"{current_branch(project)}, {time.strftime('%Y-%m-%d %H:%M')}{' (fast gate)' if fast else ''}\n\n{log}")
        write(os.path.join(gate_dir(project), "last.json"),
              json.dumps({"code": fingerprint, "at": time.strftime("%Y-%m-%d %H:%M"), "fast": fast,
                          "steps": [n for n, _c, _o in failed], "commands": [c for _n, c, _o in failed], "files": files, "keys": keys or [], "tree": tree,
                          "load": load_signed(load, output)}) + "\n")
    except OSError:
        pass


def current_branch(project: Project) -> str:
    return git(project.root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()


def first_red_branch(project: Project) -> str | None:
    """The branch `first.log` was written on, or None without one: a checkout outlives a slice, so a red
    on the next branch starts its own."""
    try:
        head = read(os.path.join(project.root, GATE_FIRST)).split("\n", 1)[0]
    except OSError:
        return None
    found = re.match(r"# the first red since the last green on (\S+),", head)
    return found.group(1) if found else ""


def first_red_kept(project: Project) -> bool:
    """`first.log`, of this branch, holds another run's output than `last.log`: a red came before this one."""
    try:
        return (first_red_branch(project) == current_branch(project)
                and read(os.path.join(project.root, GATE_FIRST)).split("\n\n", 1)[-1] != read(os.path.join(project.root, GATE_LOG)))
    except OSError:
        return False


def clear_gate_failure(project: Project, ran: set | None = None) -> None:
    """A pass forgets the red it follows — all of it, or, for a fast pass, only the steps it ran."""
    last = gate_failure(project)
    if ran is None:   # a full green: the first red it follows goes too, whatever else is left
        with contextlib.suppress(OSError):
            os.remove(native(os.path.join(project.root, GATE_FIRST)))
    if last is None or (ran is not None and not set(last.get("steps") or ()) <= ran):
        return
    for name in ("last.json", "last.log"):
        try:
            os.remove(native(os.path.join(gate_dir(project), name)))
        except OSError:
            pass


def gate_load(project: Project) -> re.Pattern:
    """Output that says the machine, not the code, broke a run: `tests.retry_when` (timeouts) and
    `tests.load_when`, which replaces the built-in list of other signs."""
    tests = project.config.get("tests", {})
    return re.compile((tests.get("retry_when") or DEFAULT_RETRY_WHEN) + "|" + (tests.get("load_when") or LOAD_FAILURE), re.I)


def load_signed(pattern: re.Pattern, output: str) -> bool:
    """Whether `pattern`, a timeout or another sign of load, is on a line of the output that is not a
    passed test or file: a passing `timeout.test.ts`, or a test named for a time out of range, is a name."""
    for line in ANSI.sub("", output).split("\n"):
        line = TASK_LINE.sub("", line)
        if pattern.search(line) and not PASSED_LINE.search(line):
            return True
    return False


def retry_missed(project: Project, first: str, again: str) -> list:
    """What the first run failed that a passing quiet retry never ran: each test file it named as
    failed, and each failed task, when both runs went through a task runner. A retry that ran other
    tests passes without them, so the gate stays red. Empty when the first run named nothing failed. A runner
    that prints no file for a failed test prints none for a passed one, so those cannot be missed."""
    ran = ran_files(again, dirs_for(project, again))
    missed = [f for f in failing_files(first, dirs_for(project, first), printed=True)
              if not any(r == f or r.endswith("/" + f) or f.endswith("/" + r) for r in ran)]
    lines = ANSI.sub("", first).split("\n")
    runs = next((r for m in STACK_MODULES if m.task_runs and (r := m.task_runs(lines, TASK_LINE.match)) is not None), None)
    tasks = {t.groups() for line in ANSI.sub("", again).split("\n") if (t := TASK_LINE.match(line))}
    if runs and tasks:
        missed += [f"{package}#{task}" for package, task in runs["failed"] if (package, task) not in tasks]
    return missed


def red_steps(last: dict) -> list:
    """[(step, command)] a red gate left that nothing has since cleared."""
    commands = list(last.get("commands") or [])
    commands += [None] * (len(last.get("steps") or []) - len(commands))
    return [(n, c) for n, c in zip(last.get("steps") or [], commands) if n not in (last.get("cleared") or [])]


def red_held(project: Project, last: dict, plan: GatePlan, keys: list) -> bool:
    """Whether every step the last gate left red would run on just what it was red on: a rerun is minutes for
    the same answer. Not when the machine broke it, nor for a step `reuse: false` marks, nor once something was
    committed or staged: that is how a stale generated file is mended."""
    red = red_steps(last)
    names, was = last.get("steps") or [], last.get("keys") or []
    held = {k for (n, c, _d), k in zip(plan.steps, keys) if k and (n, c) not in plan.fresh}
    left = [was[i] if i < len(was) else None for i, n in enumerate(names) if n not in (last.get("cleared") or [])]
    return (bool(red) and not last.get("load") and all(k in held for k in left)
            and last.get("tree", "") == hashlib.sha256(tree_status(project).encode("utf-8", "replace")).hexdigest())


def gate_keep_going(project: Project) -> str:
    keep = str((project.config.get("gate") or {}).get("keep_going") or default("gate.keep_going"))
    if keep not in GATE_KEEP_GOING:
        raise SystemExit(f"spry.config.json: gate.keep_going is `{keep}` — use one of {', '.join(GATE_KEEP_GOING)}")
    return keep


def gate_quick(project: Project) -> float:
    quick = (project.config.get("gate") or {}).get("quick")
    quick = default("gate.quick") if quick is None else quick
    if isinstance(quick, bool) or not isinstance(quick, (int, float)) or quick < 0:
        raise SystemExit(f"spry.config.json: gate.quick is `{quick}` — seconds, or 0 to turn it off")
    return float(quick)


def quick_first(steps: list, usual: dict, quick: float) -> list:
    """The fast checks with those usually done within `quick` seconds first, then those never timed, then
    the slow ones, each in the order the project lists them. Untimed is not slow: one green run times it."""
    def rank(step):
        seconds = usual.get(step[0])
        return 1 if seconds is None else 0 if seconds <= quick else 2
    return sorted(steps, key=rank)


def gate(project: Project, force: bool = False, say=print, fast: bool = False, full: bool = False,
         failed: bool = False, step_tests: list | None = None, related: str | None = None, pull: bool = False,
         seen: dict | None = None) -> int:
    """The gate, timed into the step log (§17). `pull`: a full gate pulls in the main branch first
    (`pull_main`) — the command does, unless `--no-pull`; the gate on a PR's head standing in for CI
    (`merge-ready`'s, merging.md step 1's) tests that exact commit. `seen`, when given, is filled with what
    the step log keeps: `moved` says files changed under the run, so its green is of no one commit."""
    started, seen = time.time(), {} if seen is None else seen
    seen["steps"] = []
    if failed:
        code = rerun_failed(project, say, seen)
        pace_log(project, "gate", time.time() - started - seen.get("waited", 0), ok=code == 0, fast=True,
                 failed=True, **seen)
        claim_touch(project)
        return code
    if pull and not fast and not step_tests:
        pulled = pull_main(project, say)
        if pulled == "conflict":
            return 1
        if pulled:
            seen["pulled"] = True   # pace: a rebase the gate did before it ran, not one the merge sent back
    if not fast:   # the fork point, so pace can tell a gate after a rebase from one after the slice's own change
        fork = git(project.root, "merge-base", f"{REMOTE}/{main_branch(project)}", "HEAD")
        if fork.returncode == 0 and fork.stdout.strip():
            seen["base"] = fork.stdout.strip()[:12]
    head = "" if fast else git(project.root, "rev-parse", "HEAD").stdout
    code = run_gate(project, force, say, fast, full, seen, step_tests, related)
    # a red also when files changed: it answers an older green. Never on a commit checked out meanwhile
    if not fast and not step_tests and (code or not seen.get("moved")) and git(project.root, "rev-parse", "HEAD").stdout == head:
        post_gate_status(project, code, seen, time.time() - started - seen.get("waited", 0), say)
    # A wait for the lock is another run's time: `waited` records it, `seconds` leaves it out.
    pace_log(project, "gate", time.time() - started - seen.get("waited", 0), ok=code == 0, fast=fast, full=full,
             force=force, **seen)
    claim_touch(project)
    return code


GATE_STATUS = "spry/gate"   # the commit status a full gate posts on the commit it tested (CH-185)


def post_gate_status(project: Project, code: int, seen: dict, seconds: float, say=print) -> bool:
    """Post the gate's result as the `spry/gate` commit status on HEAD, through `gh api`: it costs no CI
    minutes, shows on the pull request, and `merge-ready` on another machine reads it. Only for a clean
    tree whose HEAD is on GitHub — what the gate tested must be that commit. Never fails the gate;
    `SPRY_GATE_STATUS=off` turns it off."""
    if os.environ.get("SPRY_GATE_STATUS", "").lower() == "off" or os.environ.get("GITHUB_ACTIONS"):
        return False
    if "github.com" not in git(project.root, "remote", "get-url", REMOTE).stdout:
        return False
    if git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        return False
    head = git(project.root, "rev-parse", "HEAD").stdout.strip()
    if not head or not git(project.root, "branch", "-r", "--contains", head).stdout.strip():
        return False
    state = "success" if code == 0 else "failure"
    how = {"stamp": "green, stamped for this code", "documents": "only documents changed",
           "passed": "green, each step passed on this code"}.get(seen.get("skipped"))
    said = how or (f"{'green' if code == 0 else 'red'}" + (f" ({seen['mode']})" if seen.get("mode") else "")
                   + f" in {duration(seconds)}")
    done = gh_run(project, "api", "-X", "POST", f"repos/{{owner}}/{{repo}}/statuses/{head}", "-f", f"state={state}",
                  "-f", f"context={GATE_STATUS}", "-f", f"description=local gate {said}"[:140])
    if done.returncode == 0:
        say(f"– posted `{GATE_STATUS}: {state}` on {head[:7]}")
    return done.returncode == 0


def gate_status(project: Project, sha: str) -> dict | None:
    """The `spry/gate` status on a commit — {state, description, updated_at} — or None when there is
    none or gh cannot say."""
    done = gh_run(project, "api", f"repos/{{owner}}/{{repo}}/commits/{sha}/status")
    try:
        data = json.loads(done.stdout) if done.returncode == 0 and done.stdout.strip() else {}
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    found = [s for s in (data.get("statuses") or []) if isinstance(s, dict) and s.get("context") == GATE_STATUS]
    return found[0] if found else None


def known_test_files(project: Project) -> list:
    """Every test file git knows of or would add, from the root."""
    tracked = git(project.root, "ls-files", "--", ".").stdout.split("\n")
    tracked += git(project.root, "ls-files", "-o", "--exclude-standard", "--", ".").stdout.split("\n")
    return sorted({p for p in tracked if p and any(g.match(p) for g in project._test_globs())})


def run_test_files(project: Project, groups: dict, say, steps: list, label: str = "failed files") -> list:
    """Run test files through their falsify runners, one run per runner and folder (`group_files`),
    taking no lock (the caller holds it). A run fails on its exit code, on saying it ran no test, or
    when it names the files it ran and leaves one of its own out — a runner that matched nothing
    passes nothing. Returns the runs that failed as (label, command, output, the files still failing:
    those of its own it names, or all of them)."""
    table, failed = runners(project), []
    for (index, cwd), group in groups.items():
        command = runner_command(project, table[index], cwd, group)
        name = f"{label}{'' if cwd == project.root else ' in ' + os.path.relpath(cwd, project.root).replace(os.sep, '/')}"
        started = time.time()
        done = subprocess.run(**shell(command), cwd=cwd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        output = done.stdout + done.stderr
        ran = ran_files(output)
        missed = [f for f in group if ran and not any(f == r or f.endswith("/" + r) for r in ran)]
        empty = any(NO_TESTS.search(line) for line in ANSI.sub("", output).split("\n"))
        ok = done.returncode == 0 and not missed and not empty
        say(f"{'✓' if ok else '✗'} {name} · {time.time() - started:.1f}s"
            + (f" — it ran no test of {', '.join(missed)}" if done.returncode == 0 and missed else "")
            + (" — it ran no test" if done.returncode == 0 and empty else ""))
        steps.append([name, round(time.time() - started, 1), ok])
        if not ok:
            say("\n".join("  " + line for line in output.rstrip().split("\n")[-40:]))
            named = failing_files(output)
            still = [f for f in group if any(f == n or f.endswith("/" + n) for n in named)] if done.returncode else missed
            failed.append((name, command, output, still or group))
    return failed


RETRY_MAX = default("tests.retry_max")
MORE_THAN_ONE_PASS = re.compile(r"&&|\|\||(?<!\\);|\n")
IN_BACKGROUND = re.compile(r"(?<![&>])&(?![&>])")   # looked for outside quotes: a file name may hold one
SHELL_QUOTED = re.compile(r"'[^']*'|\"[^\"]*\"")


def summary_count(lines: list) -> int | None:
    """The failed test files the runs' summaries count, or None when no summary counts any."""
    counts = [int(m.group(1)) for line in lines for pattern in SUMMARIES if (m := pattern.search(line))]
    return sum(counts) if counts else None


def rerun_plan(project: Project, command: str, cwd: str, output: str, direct: bool = False) -> tuple:
    """`tests.retry_files`: ([test files from the root], "") when a red affected or related run provably finished
    and named every file that failed, so rerunning only those reruns all that failed; else
    ([], why not), and the gate takes today's path. Never trusts the exit code: the summaries prove
    the run finished. `direct`, for a step's related tests: the command must be the test runner itself.
    A script that runs it once a package prints nothing for a run that died, and the rest add up."""
    if direct and not any(m.single_run and m.single_run(project, command) for m in STACK_MODULES):
        return [], "spry cannot tell that `slices.steps.related` is one run of the test runner itself, so a run may have died unseen"
    lines = ANSI.sub("", output).split("\n")
    stop = next((line for line in lines if INCOMPLETE.search(TASK_LINE.sub("", line))), None)
    if stop is not None:
        return [], f"the output says a run did not finish, or failed outside a test file: {stop.strip()[:80]}"
    short = next((w for line in lines for m in STACK_MODULES if m.summary_short
                  and (w := m.summary_short(TASK_LINE.sub("", line)))), "")
    if short:
        return [], short
    if MORE_THAN_ONE_PASS.search(command) or IN_BACKGROUND.search(SHELL_QUOTED.sub("", command)):
        return [], "it runs more than one command, and a later one may not have run"
    dirs = dirs_for(project, output)
    runs = next((r for m in STACK_MODULES if m.task_runs and (r := m.task_runs(lines, TASK_LINE.match)) is not None), None)
    named = []
    if runs is not None:
        if not runs["complete"]:
            return [], "the task runner's totals do not account for every task"
        if not runs["failed"]:
            return [], "the task runner names no failed task"
        for package, task in runs["failed"]:
            mine = [line for line in lines if (t := TASK_LINE.match(line)) and t.groups() == (package, task)]
            counted, files = summary_count(mine), failing_files("\n".join(mine), dirs)
            if counted is None:
                return [], f"{package}#{task} printed no summary that counts failed test files"
            if not files or counted != len(files):
                return [], f"{package}#{task} counts {counted} failed test files and names {len(files)}"
            named += [f for f in files if f not in named]
        if any(f not in named for f in failing_files(output, dirs)):
            return [], "a failed test file is named outside the tasks that failed"
    else:
        counted, named = summary_count(lines), failing_files(output)
        if counted is None:
            return [], "no summary counts the failed test files"
        if not named or counted != len(named):
            return [], f"the summaries count {counted} failed test files and the output names {len(named)}"
    limit = project.config.get("tests", {}).get("retry_max") or RETRY_MAX
    if len(named) > limit:
        return [], f"{len(named)} test files failed, more than tests.retry_max ({limit})"
    known, here = known_test_files(project), os.path.relpath(cwd, project.root).replace(os.sep, "/")
    files = []
    for name in named:
        # a name with a package folder in front is exact; one as printed may be any file it ends
        hits = sorted({p for p in known if p == name or p.endswith("/" + name) or (here != "." and p == here + "/" + name)})
        if len(hits) != 1:
            return [], f"{name}: {'no such test file' if not hits else 'more than one test file has that name'}"
        files.append(hits[0])
    try:
        groups = group_files(project, files)
    except PlanError as e:
        return [], str(e)
    table = runners(project)
    commands = [runner_command(project, table[i], c, g) for (i, c), g in groups.items()]
    failed_tasks = runs["failed"] if runs else []
    why = next((w for m in STACK_MODULES if m.retry_blocker
                and (w := m.retry_blocker(project, command, failed_tasks, dirs, lines, commands))), "")
    if why:
        return [], why
    return files, ""


def rerun_failed(project: Project, say, seen: dict) -> int:
    """`gate --failed`: only the test files the last red gate named, through their falsify runners. It
    stamps nothing, so the full gate stays the proof. When every named file passes it marks the test
    steps cleared — the full gate may run on the same code — but a red check stays red, and a file it
    could not find or name keeps the whole thing from counting as a pass."""
    last = gate_failure(project)
    if last is None:
        say("no red gate to rerun here — `spry.py gate` runs it")
        return 1
    wanted = last.get("files") or []
    if not wanted:
        say(f"the gate failed at {', '.join(last.get('steps') or ['?'])} and named no test file — "
            f"read {GATE_LOG}, then `spry.py gate --fast` or `spry.py gate`")
        return 1
    known = known_test_files(project)
    files, missing = [], []
    for name in wanted:
        hits = [p for p in known if p == name or p.endswith("/" + name)]
        files += hits
        if not hits:
            missing.append(name)
    if missing:
        say(f"– no such test file in the project: {', '.join(missing)}")
    if not files:
        return 1
    try:
        groups = group_files(project, files)
    except PlanError as e:
        say(str(e))
        return 1
    with heavy_lock(project, "gate --failed", say) as waited:
        if waited >= 0.1:
            seen["waited"] = round(waited, 1)
        state = code_state(project)
        failed = run_test_files(project, groups, say, seen["steps"])
    if failed:
        # The record keeps the code and steps of the gate that went red: this run did not check the rest.
        share_reds(project, [f"tests {state.code}"] if state else [])
        forget_greens(project, last.get("code"))
        forget_greens(project, state.code if state else None)
        still = [f for *_, group in failed for f in group]
        failed = [(n, c, o) for n, c, o, _g in failed]
        try:
            write(os.path.join(gate_dir(project), "last.log"),
                  "".join(f"== {name} · {command}\n{out.rstrip()}\n\n" for name, command, out in failed))
            write(os.path.join(gate_dir(project), "last.json"),
                  json.dumps({**last, "files": still}) + "\n")
        except OSError:
            pass
        say(gate_pointer([n for n, _c in red_steps(last)] or last.get("steps") or [], still, first=first_red_kept(project)))
        return 1
    if missing:
        say("– not cleared: a file the gate named is not in the project, so this run did not check all of it")
        return 1
    checks = {n for n, _c, _k in named_commands(project.config.get("checks", {}).get("fast"), "checks.fast")}
    last["cleared"] = sorted(set(last.get("cleared") or []) | {n for n in last.get("steps") or [] if n not in checks})
    last["files"] = []
    try:
        write(os.path.join(gate_dir(project), "last.json"), json.dumps(last) + "\n")
    except OSError:
        pass
    left = [n for n, _c in red_steps(last)]
    if left:
        say(f"the failing tests pass — but {', '.join(left)} is still red; `spry.py gate --fast` checks it")
        return 1
    say("the failing tests pass — nothing stamped; `spry.py gate` is still the proof")
    return 0


def run_gate(project: Project, force: bool, say, fast: bool, full: bool, seen: dict,
             step_tests: list | None = None, related: str | None = None) -> int:
    """`spry check`, then the fast checks, then the affected tests, then `tests.always`. A failed fast
    check does not stop the other fast checks (`gate.keep_going`) but those that usually take over
    `gate.quick` seconds, which run last, and the tests do not run after one;
    a failed test step stops the gate. A red gate leaves its output in `.spry/gate/last.log` and does
    not run again on the same code. A branch that changed only test files runs those files instead of
    the affected tests, unless `full`: a test file breaks no other package's tests. A pass is stamped
    with every step's key (`step_keys`); while none changes, only `check` runs again. A step whose last
    run here was green on the same key does not run again either, whatever became of that gate.
    `fast` leaves out the tests, for each change while building, and stamps nothing; with `step_tests`
    it runs those files after the checks, as a step's commit does when `slices.steps.tests` is on."""
    started = time.time()
    errors = [p for p in check(project) if p.level == "error"]
    say(f"{'✗' if errors else '✓'} spry check · {time.time() - started:.1f}s")
    seen["steps"].append(["spry check", round(time.time() - started, 1), not errors])
    if errors:
        for p in errors[:10]:
            say(f"  {p}")
        return 1

    def ready(quiet=False):
        """(exit code, None) when nothing needs to run, else (None, what to run)."""
        state, changes = code_state(project), branch_changes(project)
        tell = (lambda _line: None) if quiet else say
        if fast and state and state.loose:   # a new `src/build/x` is in no list of changes: run every check
            changes = None
        last, reds = None if force else gate_failure(project), dict(shared_reds(project))
        # a red of the affected tests on this code is not answered by the changed test files alone
        wide = full or bool(state and f"affected {state.code}" in reds)
        plan = gate_plan(project, changes, fast, wide, step_tests, related, force)
        keys = step_keys(project, state, plan)
        # what a green is stamped with is what an unforced gate would ask; a forced one ran that and more
        asked = gate_key(step_keys(project, state, gate_plan(project, changes, fast, wide, step_tests, related)) if force else keys)
        seen.update({"code": state.code if state else None, "tests": False, **({"mode": plan.mode} if plan.mode else {})})
        if force:   # what is asked again is no longer known, whatever becomes of this run
            forget_greens(project, seen["code"])
            keep_passes(project, list(step_passes(project)))
        else:
            stamp = green_stamp(project, state, changes, wide)
            if stamp and not (fast and state.loose):
                done = f"the {stamp['mode']} gate" if stamp.get("mode") else ", ".join(n for n, *_ in plan.steps) or "the gate"
                say(f"– {done} skipped: no code changed since it passed at {stamp.get('at', '?')}")
                seen["skipped"] = "stamp"
                return 0, None
        for line in plan.said:
            tell(line)
        if plan.documents and not plan.steps:
            seen["skipped"] = "documents"
            # stamped as any green is, for `next` and the merge to find: its key is that of no step at all
            return 0 if fast else gate_green(project, say, fast, seen, state, plan, asked, False), None
        for step, globs in plan.inputs.items():
            for g in globs if state and step in {s[:2] for s in plan.steps} and step not in plan.generated else ():
                if not any(glob_regex(g).match(p) for p in state.files):
                    tell(f"! {step[0]}: its `inputs` name `{g}`, which matches no file")
        if last and red_held(project, last, plan, keys):
            # The same code, the same red. A rerun that cannot differ is minutes for the same answer.
            say(f"– not run again: the code has not changed since the gate failed at {last.get('at', '?')}")
            say("  `gate --failed` reruns the failing tests; `gate --force` runs it all again — if the cause was "
                "outside the code (a service that was down, an install), or a flaky test")
            say(gate_pointer([n for n, _c in red_steps(last)], last.get("files") or [], first=first_red_kept(project)))
            seen["skipped"] = "failed"
            return 1, None
        passed, kept = step_passes(project), []
        todo = []
        for n, (step, key) in enumerate(zip(plan.steps, keys)):
            was = passed.get(step_id(project, step))
            red_at = max(reds.get(key, 0), reds.get(f"tests {state.code}", 0) if state and step[0].startswith(TEST_FILE_STEPS) else 0)
            stands = (key and was and was["key"] == key and was.get("loose", "") == state.loose
                      and was.get("time", 0) > red_at)
            if stands and step[:2] not in plan.fresh and not force:
                kept.append((step[0], was.get("at", "?")))
            else:
                todo.append((n < plan.checks, step))
        if kept:
            tell(f"– {', '.join(n for n, _at in kept)} not run again: passed on this code at {max(at for _n, at in kept)}")
            seen["reused"] = [n for n, _at in kept]
        else:
            seen.pop("reused", None)
        return None, (state, plan, keys, todo, asked)

    code, work = ready()
    if work is None:
        return code
    if not work[3]:
        seen["skipped"] = "passed"
        return gate_green(project, say, fast, seen, *work[:2], work[4], bool(step_tests or related))
    every = [step for _check, step in work[3]]
    usual = step_estimates(project, [name for name, *_ in every])
    timed = [name for name, *_ in every if not name.startswith(("changed tests", STEP_TESTS, STEP_RELATED))]
    known = sum(usual.values()) if all(name in usual for name in timed) else None
    seen.update({"expected": round(known)} if known else {})
    with heavy_lock(project, "gate --fast" if fast else "gate", say, known) as waited:
        if waited >= 0.1:
            seen["waited"] = round(waited, 1)
            code, work = ready(quiet=True)   # the code may have changed in the wait, or passed in another worktree
            if work is None:
                return code
        if work[3]:
            code = run_steps(project, say, fast, seen, usual, force, *work[:4])
            if code:
                return code
        else:
            seen["skipped"] = "passed"
        return gate_green(project, say, fast, seen, *work[:2], work[4], bool(step_tests or related))


MOVED_ADVICE = "A file the checks or tests write themselves belongs in .gitignore, or the gate never ends green"


def gate_green(project: Project, say, fast: bool, seen: dict, state: CodeState | None, plan: GatePlan, key: str | None,
               tested: bool) -> int:
    """Every step passed, now or before: forget the red it follows and, for a full gate, stamp it with `key` — unless a
    file changed under the run, whose green is then of no one state of the code."""
    if seen.get("moved"):
        named = seen["moved"]
        say(f"! {', '.join(named[:5])}{f' (+{len(named) - 5} more)' if len(named) > 5 else ''} changed while the gate ran — "
            f"what passed is not this code, so nothing is {'kept' if fast else 'stamped'}: run the gate again. "
            f"{MOVED_ADVICE}")
        return 0
    if fast:
        clear_gate_failure(project, {n for n, *_ in plan.steps})
        say("fast checks and the step's tests green — the affected tests not run; `spry.py gate` runs them"
            if tested else "fast checks green — tests not run; `spry.py gate` runs them")
        return 0
    clear_gate_failure(project)
    if state and key:
        path = os.path.join(project.root, ".spry", "green")
        os.makedirs(native(os.path.dirname(path)), exist_ok=True)
        green = {"code": state.code, "gate": key, "at": time.strftime("%Y-%m-%d %H:%M"),
                 **({"mode": plan.mode} if plan.mode else {})}
        write(path, json.dumps({**green, **({} if share_green(project, green) else {"alone": True})}) + "\n")
        say(f"green{' (' + plan.mode + ')' if plan.mode else ''} — stamped; until the code changes, the gate runs only `spry check`")
    return 0


def run_steps(project: Project, say, fast: bool, seen: dict, usual: dict, force: bool, state: CodeState | None,
              plan: GatePlan, keys: list, todo: list) -> int:
    """Run the steps left to run, the lock held: 1 when one is red. Each green one is kept (`keep_passes`), but
    those that run files of the moment (a step's tests), rewrite files (`checks.generate`) or answer for
    today only (`reuse: false`)."""
    tests = project.config.get("tests", {})
    retry_files = tests.get("retry_files") is True
    still = None
    retry = str(tests.get("retry") or "").strip()
    retry_when = re.compile(tests.get("retry_when") or DEFAULT_RETRY_WHEN, re.I)
    load, keep = gate_load(project), gate_keep_going(project)
    steps, fast_count = [step for _check, step in todo], sum(1 for is_check, _step in todo if is_check)
    failed, red_ids, left_out, held, green, started_at = [], [], False, [], [], time.time()
    # `--force` keeps the order listed and holds nothing back: the way out for a check that needs a slower one first.
    quick = gate_quick(project) if keep == "fast" and not force else 0
    if quick:
        steps[:fast_count] = quick_first(steps[:fast_count], usual, quick)
    key_of = {step_id(project, step): key for step, key in zip(plan.steps, keys)}
    tree = hashlib.sha256(tree_status(project).encode("utf-8", "replace")).hexdigest()
    if usual:
        untimed = [name for name, *_ in steps if name not in usual]
        say(f"– about {duration(sum(usual.get(name, 0) for name, *_ in steps))} by the last green runs"
            + (f", {', '.join(untimed)} not counted" if untimed else ""))
    for n, (name, command, cwd) in enumerate(steps):
        if failed and keep != "all" and (keep == "off" or n >= fast_count):
            left_out = keep == "fast" and any(f[0] in {s[0] for s in steps[:fast_count]} for f in failed)
            break
        if failed and quick and n < fast_count and usual.get(name, 0) > quick:
            held.append(name)   # a red already: this one's minutes would buy a report the fix makes stale
            continue
        seen["tests"] = seen["tests"] or "test" in name
        # after a red, what is held back or never reached is no time left
        later = [usual.get(s) for i, (s, *_) in enumerate(steps[n + 1:], n + 1) if not failed or keep == "all"
                 or (i < fast_count and not (quick and usual.get(s, 0) > quick))]
        run_note(step=name, k=n + 1, n=len(steps), after=None if None in later else sum(later),
                 left=None if name not in usual or None in later else usual[name] + sum(later))
        say(f"→ {name}" + (f" · usually {duration(usual[name])}" if name in usual else ""))
        keep_passes(project, [step_id(project, (name, command, cwd))])
        started = time.time()
        done = subprocess.run(**shell(command), cwd=cwd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        globs = plan.generated.get((name, command))
        drift = generated_drift(project, globs) if done.returncode == 0 and globs else ""
        if drift:
            done = subprocess.CompletedProcess(done.args, 1, done.stdout + done.stderr + "\n" + drift + "\n"
                                               f"these differ from what `{command}` writes — a hand edit, or code "
                                               "changed after it last ran: commit what it wrote (`git diff` shows it)\n", "")
        say(f"{'✓' if done.returncode == 0 else '✗'} {name} · {time.time() - started:.1f}s")
        first = done.stdout + done.stderr
        files, why = rerun_plan(project, command, cwd, first, direct=name == STEP_RELATED) if (
            done.returncode != 0 and name in PICKED_STEPS and retry_files) else ([], "")
        if files:
            # Every other file passed in this run; only these failed. A flaky one passes now, a real
            # failure fails again, so the retry never turns red into green.
            say(f"  {len(files)} test file{'s' if len(files) > 1 else ''} failed — once more, only "
                f"{'those' if len(files) > 1 else 'that one'}: {', '.join(files)}")
            again = time.time()
            bad = run_test_files(project, group_files(project, files), lambda text: say("  " + text), [],
                                 "the failed files")
            seen["rerun"] = round(time.time() - again, 1)
            if bad:
                still = [f for *_, group in bad for f in group]
                done = subprocess.CompletedProcess(done.args, 1, first + "".join(
                    f"\n== {n} · {c}\n{o}" for n, c, o, _g in bad), "")
            else:
                seen["rescued"] = files
                done = subprocess.CompletedProcess(done.args, 0, first, "")
            say(f"{'✓' if not bad else '✗'} {name}, the failed files again · {seen['rerun']}s")
        elif why:
            say(f"  – not only the failed files again: {why}")
        if (done.returncode != 0 and not files and name == "affected tests" and retry
                and load_signed(retry_when, done.stdout + done.stderr)):
            # A test that times out under load and passes on a quiet machine is load, not code.
            # A real failure fails both runs — when the retry runs it: one that ran other tests
            # passes without it, so the gate stays red until every file that failed has run again.
            say(f"  timed out under load — once more, quietly: {retry}")
            seen["retry_lost"] = round(time.time() - started, 1)   # the first attempt's time, which bought nothing
            started = time.time()
            done = subprocess.run(**shell(retry), cwd=project.root, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
            missed = retry_missed(project, first, done.stdout + done.stderr) if done.returncode == 0 else []
            if missed:
                seen["retry_missed"] = missed
                still = [m for m in missed if "#" not in m] or None
                done = subprocess.CompletedProcess(done.args, 1, first + f"\n== quiet retry · {retry}\n"
                                                   + done.stdout + done.stderr, "")
                say(f"✗ {name}, quiet retry · {time.time() - started:.1f}s — it passed, but never ran what "
                    f"failed the first time: {', '.join(missed)} (`tests.retry` must run those too)")
            else:
                say(f"{'✓' if done.returncode == 0 else '✗'} {name}, quiet retry · {time.time() - started:.1f}s")
            seen["retried"] = True
        seen["steps"].append([name, round(time.time() - started, 1), done.returncode == 0])
        if name in PICKED_STEPS:   # the files the runner chose: what `pace` ranks by picks and time
            chose = picked(first if files else done.stdout + done.stderr, dirs_for(project, done.stdout + done.stderr))
            if chose["n"]:
                seen.setdefault("picked", {})[name] = chose
            # what the first run spent loading against testing (CH-219): never a retry's, which ran other files
            for package, (loading, testing) in load_split(first).items():
                cell = seen.setdefault("load", {}).setdefault(package, [0.0, 0.0])
                cell[0], cell[1] = round(cell[0] + loading, 1), round(cell[1] + testing, 1)
        if done.returncode != 0:
            output = done.stdout + done.stderr
            say("\n".join("  " + line for line in output.rstrip().split("\n")[-40:]))
            failed.append((name, command, output))
            red_ids.append(step_id(project, (name, command, cwd)))
        else:
            green.append((name, command, cwd))
    after = code_state(project) if state else None
    moved = moved_files(project, plan, state, after) if state else []
    if moved:
        seen["moved"] = moved
    elif state:
        at = time.strftime("%Y-%m-%d %H:%M")
        keep_passes(project, [], {step_id(project, s): {"key": key_of[step_id(project, s)], "at": at, "time": started_at,
                                                             **({"loose": state.loose} if state.loose else {})} for s in green
                                  if s[:2] not in plan.fresh and s[:2] not in plan.generated
                                  and not s[0].startswith((STEP_TESTS, STEP_RELATED))})
    if not failed:
        return 0
    # after a rerun of only the failed files, the files still failing — and any other red step's
    others = "\n".join(o for n, _c, o in failed if still is None or n not in PICKED_STEPS)
    named = None if still is None else still + [f for f in failing_files(others, dirs_for(project, others))
                                                if f not in still]
    if state and not moved:
        names = [n for n, _c, _o in failed]
        share_reds(project, [key_of[i] for i in red_ids if key_of.get(i)]
                   + ([f"tests {state.code}"] if any(n.startswith(TEST_FILE_STEPS) for n in names) else [])
                   + ([f"affected {state.code}"] if "affected tests" in names else []))
    forget_greens(project, seen["code"])   # a red says more than a pass before it on the same code
    record_gate_failure(project, failed, seen["code"], fast, load, files=named,
                        keys=[None if moved else key_of.get(i) for i in red_ids], tree=tree)
    checks = {name for name, *_ in steps[:fast_count]}
    red = {name: gate_rules(output) for name, _command, output in failed if name in checks}
    if any(red.values()):
        seen["red"] = {name: rules for name, rules in red.items() if rules}
    if held:
        seen["held_back"] = held
        say(f"– {', '.join(held)} did not run: over {quick:g}s each, and a check above is red (`gate.quick`); "
            f"`gate {'--fast ' if fast else ''}--force` runs them all in the order listed, for a check that needs a slower one first")
    if left_out:
        say("– the tests did not run: the checks above come first (`gate.keep_going: all` runs them anyway)")
    output = "\n".join(o for _n, _c, o in failed)
    say(gate_pointer([n for n, _c, _o in failed], named or failing_files(output, dirs_for(project, output)),
                     first=first_red_kept(project)))
    return 1


SHARED_GREENS = 50


def shared_greens_path(project: Project) -> str:
    return os.path.join(pace_root(project), ".spry", "greens.json")


def shared_greens(project: Project) -> list:
    """The clone's last green stamps, newest last. The code fingerprint hashes file contents, not
    where they sit, so a pass in one worktree vouches for the same code in another — the merge run
    from a second worktree, or a branch checked out again after another was gated."""
    try:
        greens = json.loads(read(shared_greens_path(project)))
    except (OSError, ValueError):
        return []
    return [g for g in greens if isinstance(g, dict) and g.get("code")] if isinstance(greens, list) else []


SHARED_REDS = 200


def shared_reds(project: Project) -> list:
    """[[step key, when]] — the clone's last red steps. A pass older than a red on the same key counts nowhere.
    `tests <code>` is a red of any test files on that code (`gate --failed`, a step's own), which no older pass of
    the affected tests outlives; `affected <code>` one of the affected tests themselves."""
    try:
        reds = json.loads(read(os.path.join(pace_root(project), ".spry", "reds.json")))
    except (OSError, ValueError):
        return []
    return [r for r in reds if isinstance(r, list) and len(r) == 2] if isinstance(reds, list) else []


def share_reds(project: Project, keys: list) -> None:
    """Add the red steps' keys. Never fails the gate, which is red already."""
    if keys:
        with contextlib.suppress(OSError):
            with shared_open(os.path.join(pace_root(project), ".spry", "reds.json"), lambda: shared_reds(project), SHARED_REDS) as reds:
                reds[:] = [r for r in reds if r[0] not in keys] + [[k, time.time()] for k in keys]


@contextlib.contextmanager
def shared_open(path: str, load, keep: int):
    """A list of the clone's, to change alone: a stamp added while another gate forgets one must not bring it back."""
    os.makedirs(native(os.path.dirname(path)), exist_ok=True)
    with open(native(path + ".lock"), "a+", encoding="utf-8") as handle:
        for _ in range(200):   # held for one small write; 10 s, and then go on rather than fail the gate
            if lock_try(handle):
                break
            time.sleep(0.05)
        rows = load()
        yield rows
        write(f"{path}.{os.getpid()}", json.dumps(rows[-keep:]) + "\n")
        replace_file(f"{path}.{os.getpid()}", path)


def greens_open(project: Project):
    return shared_open(shared_greens_path(project), lambda: shared_greens(project), SHARED_GREENS)


def share_green(project: Project, green: dict) -> bool:
    """Add `green` to the clone's stamps, keeping the last `SHARED_GREENS`. False when they cannot be written: it
    never fails the gate."""
    try:
        with greens_open(project) as greens:
            # by code too: every gate with no step to run has the same key
            greens[:] = [g for g in greens if (g["code"], g.get("gate")) != (green["code"], green["gate"])] + [green]
    except OSError:
        return False
    return True


def own_green(project: Project) -> dict:
    try:
        stamp = json.loads(read(os.path.join(project.root, ".spry", "green")))
    except (OSError, ValueError):
        return {}
    return stamp if isinstance(stamp, dict) else {}


def green_stamp(project: Project, state: CodeState | None, changes, full: bool = False) -> dict | None:
    """The green full gate, here or in another worktree, that asked just what one would ask now: the same
    code, commands and documents read. `full`: one that ran the affected tests, never a tests-only pass."""
    if state is None:
        return None
    # this checkout's own counts only while the clone's list has it: a red in another worktree took it from there
    own = own_green(project)
    own = [own] if own.get("alone") or not os.path.exists(native(shared_greens_path(project))) else []
    greens = [g for g in own + shared_greens(project) if g.get("code") == state.code and g.get("gate")]
    for wide in ((True,) if full else (False, True)) if greens else ():
        try:
            plan = gate_plan(project, changes, full=wide)
        except SystemExit:   # `tests.affected` not set yet: a fast gate runs without it
            return None
        key = gate_key(step_keys(project, state, plan))
        for green in greens:
            if key and green["gate"] == key:
                return green
    return None


def forget_greens(project: Project, code: str | None) -> None:
    """Forget every stamp for this code, here and in the clone's: a run of it went red, or `--force` asks again."""
    if not code:
        return
    if own_green(project).get("code") == code:
        os.remove(native(os.path.join(project.root, ".spry", "green")))
    if any(g.get("code") == code for g in shared_greens(project)):
        try:
            with greens_open(project) as greens:
                greens[:] = [g for g in greens if g.get("code") != code]
        except OSError as e:   # a sandbox: the red is still recorded and posted
            print(f"! an older green of this code stays in {shared_greens_path(project)}: {e.strerror or e}", file=sys.stderr)


def input_globs(project: Project) -> list:
    """Every document a gate step reads (`inputs`): a change to one is not a change to documents alone."""
    return [glob_regex(g) for globs, _reuse in step_options(project).values() for g in globs]


FETCH_TIMEOUT = 60  # seconds a fetch before a heavy run may take; past it the run goes on without
REBASE_TIMEOUT = 120  # seconds the rebase may take; past it, it is undone and the run goes on without


def git_dir(project: Project) -> str:
    """This checkout's own git directory — a worktree's, not the clone's."""
    done = git(project.root, "rev-parse", "--path-format=absolute", "--git-dir")
    return done.stdout.strip() if done.returncode == 0 else os.path.join(project.root, ".git")


def pull_main(project: Project, say) -> str:
    """Before a full gate or a falsify run (CH-176): fetch the main branch and, when it changed a file
    this branch changes, rebase onto it, by merging.md step 5's own rule — so the run is not done
    again at the merge. "rebased" then; "conflict" when that rebase conflicts: it is undone, and the
    run stops; else "" — a rebase that fails another way (an untracked file in the way, signing that
    asks) is undone too, said, and the run goes on.
    Nothing to do on the main branch, off a branch, with no remote, or offline; with uncommitted
    changes it says so and goes on, never stashing them."""
    main = main_branch(project)
    branch = git(project.root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if not branch or branch in ("HEAD", main) or git(project.root, "remote").stdout.split().count(REMOTE) == 0:
        return ""
    try:
        done = subprocess.run(["git", "-C", project.root, "fetch", "-q", REMOTE, main], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=FETCH_TIMEOUT,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except (OSError, subprocess.TimeoutExpired):
        done = None
    if done is None or done.returncode != 0:
        say(f"– {main} not fetched ({last_line(done) if done else 'no answer in a minute'}) — going on without it")
        return ""
    base = f"{REMOTE}/{main}"
    fork = git(project.root, "merge-base", base, "HEAD").stdout.strip()
    if not fork:
        return ""
    theirs = set(git(project.root, "diff", "--name-only", fork, base).stdout.split())
    mine = set(git(project.root, "diff", "--name-only", fork, "HEAD").stdout.split())
    both = sorted(theirs & mine)
    if not both:
        return ""
    named = ", ".join(both[:3]) + (", …" if len(both) > 3 else "")
    if git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        say(f"– {main} changed {named}, which this branch changes too — not rebased: the tree has uncommitted "
            "changes. Commit them and rebase, or the merge sends the slice back")
        return ""
    try:   # never a prompt: no terminal to answer it (a signing passphrase), and a time limit
        done = subprocess.run(["git", "-C", project.root, "-c", "core.editor=true", "rebase", "-q", base],
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              stdin=subprocess.DEVNULL, timeout=REBASE_TIMEOUT,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true"})
    except (OSError, subprocess.TimeoutExpired):
        done = None
    if done is None or done.returncode != 0:
        clash = git(project.root, "diff", "--name-only", "--diff-filter=U").stdout.split()
        if os.path.isdir(native(os.path.join(git_dir(project), "rebase-merge"))) or os.path.isdir(
                native(os.path.join(git_dir(project), "rebase-apply"))):
            git(project.root, "rebase", "--abort")
        if clash:
            say(f"✗ {main} changed {named}, which this branch changes too, and rebasing onto it conflicts in "
                f"{', '.join(clash[:3])} — undone. Rebase onto {base} by hand, resolve, and run this again")
            return "conflict"
        say(f"– {main} changed {named}, which this branch changes too — not rebased "
            f"({last_line(done) if done else 'no answer in two minutes'}); going on. Rebase by hand, or the merge "
            "sends the slice back")
        return ""
    say(f"– rebased onto {base} first: it changed {named}, which this branch changes too — push with "
        "`--force-with-lease`")
    return "rebased"


def code_changed_since(project: Project, base: str) -> bool:
    """Did anything outside `checks.docs`, or a document a gate step reads, change between `base` and the
    working tree? True when unsure."""
    if git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        return True
    done = git(project.root, "diff", "--relative", "--name-only", "--no-renames", base, "--", ".")
    if done.returncode != 0:
        return True
    docs, read_too = doc_globs(project), input_globs(project)
    return any(not any(g.match(path) for g in docs) or any(g.match(path) for g in read_too)
               for path in done.stdout.split("\n") if path)


def branch_changes(project: Project):
    """(`origin/<main>`, [paths]) — every file the branch changed since it left the main branch, working
    tree, deletions and untracked files included; None when unsure. From the fork point, so what a
    rebase brought in, or what the main branch did since, is not the branch's."""
    main = f"{REMOTE}/{main_branch(project)}"
    fork = git(project.root, "merge-base", main, "HEAD")
    if fork.returncode != 0 or not fork.stdout.strip():
        return None
    done = git(project.root, "diff", "--relative", "--name-only", "--no-renames", fork.stdout.strip(), "--", ".")
    new = git(project.root, "ls-files", "-o", "--exclude-standard", "--", ".")
    if done.returncode != 0 or new.returncode != 0:
        return None
    paths = set(filter(None, done.stdout.split("\n")))
    paths |= {p for p in filter(None, new.stdout.split("\n")) if not SKIP_DIRS.intersection(p.split("/")[:-1])}
    return main, sorted(paths)


GENERATED_STEP = "generated: "


def generate_steps(project: Project, paths: list) -> list:
    """[(name, command, cwd, globs)] — each `checks.generate` entry whose files the branch changed: the
    full gate runs its command, and is red when those files then differ from what is committed."""
    found = []
    for n, entry in enumerate(project.config.get("checks", {}).get("generate") or []):
        globs, run = list(entry.get("files") or []), str(entry.get("run") or "").strip()
        if not globs or not run:
            raise SystemExit(f"spry.config.json: checks.generate[{n}] needs `files` and `run`")
        if any(glob_regex(g).match(p) for g in globs for p in paths):
            found.append((GENERATED_STEP + str(entry.get("name") or run), run, project.root, globs))
    return found


def generated_drift(project: Project, globs: list) -> str:
    """What `git status` says of the generated files after their command ran: empty when they are as
    committed."""
    return git(project.root, "status", "--porcelain", "--", *[":(glob)" + g for g in globs]).stdout.strip()


def documents_only(project: Project, paths: list) -> bool:
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    return all(any(g.match(path) for g in docs) for path in paths)


def tests_only(project: Project, paths: list):
    """([test files to run], why not) — the branch changed test files and nothing else outside
    `checks.docs`. `why not` names what sends it to the affected tests after all: a test file another
    file mentions (a shared helper its importers would need), or one no falsify runner takes.
    (None, None) when the branch changed anything else."""
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    code = [p for p in paths if not any(g.match(p) for g in docs)]
    tests = project._test_globs()
    if not code or not all(any(g.match(p) for g in tests) for p in code):
        return None, None
    for path in code:
        if not TEST_FILE_NAME.match(os.path.basename(path)):
            return code, f"{path} is not named as a test file, so tests that never name it may use it"
        # A mention is enough: it may be an import. Wrong only in sending the gate the long way.
        stem = os.path.splitext(os.path.basename(path))[0]
        done = git(project.root, "grep", "-l", "-F", "--untracked", "-e", stem, "--", ".")
        if done.returncode not in (0, 1):
            return code, f"`git grep` failed on {path}"
        for other in filter(None, done.stdout.split("\n")):
            if other not in code and not any(g.match(other) for g in docs) and not other.startswith(".spry/"):
                return code, f"{other} mentions {path}"
    present = [p for p in code if os.path.isfile(native(os.path.join(project.root, p)))]
    try:
        group_files(project, present)
    except PlanError as e:
        return code, str(e)
    return present, None


# ---------------------------------------------------------------- review-check

REVIEW_EVENTS = ("COMMENT", "REQUEST_CHANGES", "APPROVE")
SUGGESTION = re.compile(r"^(`{3,})suggestion[ \t]*\n(.*?)^\1[ \t]*$", re.S | re.M)


def diff_lines(diff: str) -> dict:
    """{path: {side: {line: (hunk, text)}}} — the lines of a unified diff GitHub lets a comment sit on."""
    files, old_path, current, hunk, left, right = {}, None, None, 0, 0, 0
    for raw in diff.split("\n"):
        if raw.startswith("diff --git "):
            current = None
        elif raw.startswith("--- "):
            old_path = raw[6:] if raw.startswith("--- a/") else None
        elif raw.startswith("+++ "):
            path = raw[6:] if raw.startswith("+++ b/") else old_path
            current = files.setdefault(path, {"LEFT": {}, "RIGHT": {}}) if path else None
        elif raw.startswith("@@ ") and current is not None:
            m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", raw)
            if m:
                hunk, left, right = hunk + 1, int(m.group(1)), int(m.group(2))
        elif current is not None and hunk and raw[:1] in (" ", "+", "-"):
            if raw[0] in " -":
                current["LEFT"][left] = (hunk, raw[1:])
                left += 1
            if raw[0] in " +":
                current["RIGHT"][right] = (hunk, raw[1:])
                right += 1
    return files


NIT_COMMENT = re.compile(r"^\W*nit(?:s|pick)?\b", re.I)  # `Nit:`, `**Nit**`, `[Nit]`, `Nits:`, `Nitpick:` — CH-191


def review_check(payload, diff: str, own: bool = False) -> list:
    """What GitHub would refuse, or a reader would trip on, in a review payload — before it is posted."""
    if not isinstance(payload, dict):
        return ["the payload is not a JSON object"]
    problems = []
    if not isinstance(payload.get("commit_id"), str) or not payload["commit_id"].strip():
        problems.append("commit_id: missing — use the pull request's headRefOid")
    event = payload.get("event")
    if event not in REVIEW_EVENTS:
        problems.append(f"event: {event!r} is not one of {', '.join(REVIEW_EVENTS)}")
    elif own and event != "COMMENT":
        problems.append(f"event: GitHub refuses {event} on your own pull request — use COMMENT")
    if not isinstance(payload.get("body"), str) or not payload["body"].strip():
        problems.append("body: empty — one line saying what the review found")
    comments = payload.get("comments", [])
    if not isinstance(comments, list):
        return problems + ["comments: not a list"]
    files, spans = diff_lines(diff), []
    for n, c in enumerate(comments, 1):
        if not isinstance(c, dict):
            problems.append(f"comment {n}: not a JSON object")
            continue
        path, line, start = c.get("path"), c.get("line"), c.get("start_line", c.get("line"))
        where = f"comment {n} ({path}:{line})"
        if not isinstance(c.get("body"), str) or not c["body"].strip():
            problems.append(f"{where}: empty body")
        elif NIT_COMMENT.match(c["body"]):
            problems.append(f"{where}: a Nit is not posted inline — it goes in the body's one collapsed list "
                            "(reviewing.md §5), for the author to apply or ignore")
        if not isinstance(path, str) or type(line) is not int or type(start) is not int:
            problems.append(f"{where}: needs path, and line (and start_line) as numbers")
            continue
        side = c.get("side", "RIGHT")
        if side not in ("LEFT", "RIGHT") or c.get("start_side", side) != side:
            problems.append(f"{where}: side and start_side must both be RIGHT, or both LEFT")
            continue
        if start >= line and "start_line" in c:
            problems.append(f"{where}: start_line {start} must be above line {line} — leave it out for one line")
            continue
        if path not in files:
            problems.append(f"{where}: {path} is not in the pull request's diff")
            continue
        lines = files[path][side]
        outside = [k for k in range(start, line + 1) if k not in lines]
        if outside:
            problems.append(f"{where}: line {outside[0]} is outside the diff — a comment sits only on lines the diff shows")
            continue
        if len({lines[k][0] for k in range(start, line + 1)}) > 1:
            problems.append(f"{where}: lines {start}–{line} span two parts of the diff — split the comment")
            continue
        body = c.get("body") or ""
        found = SUGGESTION.findall(body)
        if len(found) != len(re.findall(r"^`{3,}suggestion", body, re.M)):
            problems.append(f"{where}: a suggestion block is not closed")
            continue
        if not found:
            continue
        if side == "LEFT":
            problems.append(f"{where}: a suggestion replaces new lines — anchor it on the RIGHT side")
        elif len(found) > 1:
            problems.append(f"{where}: {len(found)} suggestions in one comment — one per comment, on exactly the lines it replaces")
        elif found[0][1].rstrip("\n") == "\n".join(lines[k][1] for k in range(start, line + 1)) and found[0][1]:
            problems.append(f"{where}: the suggestion is the same as the lines it replaces")
        for other, (p, a, b) in spans:
            if p == path and a <= line and start <= b:
                problems.append(f"{where}: its suggestion overlaps comment {other}'s — fold one into the other")
        spans.append((n, (path, start, line)))
    return problems


# ---------------------------------------------------------------- commands

def args_gate(p):
    p.add_argument("--force", action="store_true", help="run everything even if the code is unchanged")
    p.add_argument("--fast", action="store_true", help="spry check and the fast checks only, no tests; stamps nothing")
    p.add_argument("--full", action="store_true", help="the affected tests even when the branch changes only test files")
    p.add_argument("--failed", action="store_true", help="only the test files the last red gate named; stamps nothing")
    p.add_argument("--no-pull", action="store_true", help="test this exact commit: do not rebase onto the main branch "
                   "first (the gate that stands in for CI on a PR's head)")


def cmd_gate(project, args) -> int:
    if args.fast and not args.failed:
        # A fault a `fix` can mend never turns the fast gate red. The full gate stays read-only:
        # it is the record that the code as committed passes.
        step_fix_first(project, step_paths(project), print)
    seen: dict = {}
    code = gate(project, args.force, fast=args.fast, full=args.full, failed=args.failed, pull=not args.no_pull, seen=seen)
    return code or int(bool(seen.get("moved")))   # `gate && …` must not go on from a green of no one state of the code


command("gate", "spry check, fast checks, affected tests — skipped while no code changed since green",
        args_gate, cmd_gate)


HEAVY_KEPT = 40   # the longest name a hand run gets from its command


def heavy_usual(project: Project, name: str) -> float | None:
    """The median of the last five green runs of this name, or None for one never timed (`checks.lock.untimed`)."""
    times = [float(r["seconds"]) for r in pace_steps(project) if r.get("command") == "heavy" and r.get("name") == name
             and r.get("ok") and isinstance(r.get("seconds"), (int, float))][-5:]
    return sorted(times)[len(times) // 2] if times else None


def heavy_run(project: Project, command: list, name: str = "", lock: bool = True) -> int:
    """A heavy command run by hand — a test file, a typecheck, the tests after a merge — as the gate's are:
    in the lock's line (`lock` false: only shown), named in `runs` and the status line, its time in the step
    log. The command keeps the caller's folder, input and output; its exit code is this one's. On a stop, the
    signal goes to every process it started, so none runs on without the lock. On Windows the console sends a
    Ctrl+C to the command and all it started; a stop from outside the console does not reach the command, which
    then runs on without the lock."""
    name = (name or " ".join(command)[:HEAVY_KEPT]).strip()
    what, usual = f"by hand: {name}", heavy_usual(project, name)
    say = lambda line: print(line, file=sys.stderr, flush=True)
    seen, code = {}, 1
    held = heavy_lock(project, what, say, usual, by_hand=True) if lock else run_shown(project, what, usual)
    with held as waited:
        if waited and waited >= 0.1:
            seen["waited"] = round(waited, 1)
        started = time.time()
        child, early, before = None, [], {}

        def forward(signum, _frame):
            if child is None:   # stopped while the command starts: passed on once it has
                early.append(signum)
                return
            if os.name != "nt":   # Windows: the console has told the command already
                with contextlib.suppress(OSError):
                    os.killpg(child.pid, signum)
        for signum in [signal.SIGINT, signal.SIGTERM] + ([signal.SIGHUP] if hasattr(signal, "SIGHUP") else []):
            before[signum] = signal.signal(signum, forward)
        try:
            # On Windows many tools are a `.cmd`, which only its full path starts.
            child = subprocess.Popen([shutil.which(command[0]) or command[0], *command[1:]], start_new_session=os.name != "nt")
            if early and os.name == "nt":   # it may have missed what came while it started
                stop_group(child)
            for signum in early:
                forward(signum, None)
            code = child.wait()
        except OSError as e:
            say(f"✗ {command[0]} did not start: {e.strerror or e}")
            code = 127
        finally:
            for signum, handler in before.items():
                signal.signal(signum, handler)
            code = 128 - code if code < 0 else code
            pace_log(project, "heavy", time.time() - started, name=name, ok=code == 0, exit=code, **seen)
    return code


def args_heavy(p):
    p.add_argument("--as", dest="name", default="", metavar="NAME", help="what `runs`, the status line and the step log call it "
                   "(default: the command's first words)")
    p.add_argument("--no-lock", action="store_true", help="show and log it, but take no place in line (it has a lock of its own)")
    p.add_argument("run", nargs=argparse.REMAINDER, metavar="-- command …", help="the command and its arguments, run in this folder")


def cmd_heavy(project, args) -> int:
    words = args.run[1:] if args.run[:1] == ["--"] else args.run
    if not words:
        print("heavy needs a command: `spry.py heavy --as after-merge -- make test`", file=sys.stderr)
        return 2
    return heavy_run(project, words, args.name, lock=not args.no_lock)


command("heavy", "a heavy command run by hand: in the lock's line, shown in `runs`, its time in the step log",
        args_heavy, cmd_heavy)


def args_changed(p):
    p.add_argument("--base", required=True, help="git ref to compare with")


def cmd_changed(project, args) -> int:
    print(f"code={'true' if code_changed_since(project, args.base) else 'false'}")
    return 0


command("changed", "for CI: prints code=true when files outside checks.docs changed since --base",
        args_changed, cmd_changed)


def args_review_check(p):
    p.add_argument("payload", help="the review's JSON: commit_id, event, body, comments")
    p.add_argument("--diff", required=True, help="the pull request's diff (`gh pr diff <n>`), or - for stdin")
    p.add_argument("--own", action="store_true", help="the reviewer wrote the pull request")


def cmd_review_check(project, args) -> int:
    try:
        payload = json.loads(read(args.payload))
    except (OSError, ValueError) as e:
        print(f"cannot read {args.payload}: {e}", file=sys.stderr)
        return 2
    problems = review_check(payload, sys.stdin.read() if args.diff == "-" else read(args.diff), args.own)
    for p in problems:
        print("✗ " + p)
    comments = payload.get("comments") if isinstance(payload, dict) else None
    count = len(comments) if isinstance(comments, list) else 0
    said = (f"ready to post: {count} comment{'s' if count != 1 else ''}" if not problems
            else f"{len(problems)} problem{'s' if len(problems) != 1 else ''} — fix them before posting")
    print(said)
    here = args.root or find_root(os.getcwd())
    if here:
        with contextlib.suppress(SystemExit, OSError):
            claim_touch(Project(here, load=False))
    return 1 if problems else 0


command("review-check", "would GitHub take this review as it stands? exit 1 if not",
        args_review_check, cmd_review_check, needs="none")
