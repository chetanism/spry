# ---------------------------------------------------------------- gate

def code_fingerprint(project: Project, base: str | None = None):
    """A hash of every file a test result can depend on — tracked and untracked, minus `checks.docs`.
    None outside git, so the gate always runs there."""
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    staged = git(project.root, "ls-files", "-s", "--", ".")
    dirty = git(project.root, "ls-files", "-m", "-o", "--exclude-standard", "--", ".")
    if staged.returncode != 0 or dirty.returncode != 0:
        return None
    changed = {line for line in dirty.stdout.split("\n") if line}
    entries = {}
    for line in staged.stdout.split("\n"):
        meta, _, path = line.partition("\t")
        if path and path not in changed:
            entries[path] = meta.split()[1]
    for path in changed:
        full = os.path.join(project.root, path)
        try:
            with open(native(full), "rb") as handle:
                entries[path] = hashlib.sha1(handle.read()).hexdigest()
        except OSError:
            entries[path] = "deleted"
    digest = hashlib.sha256()
    for path in sorted(entries):
        # Untracked output a run leaves behind (`__pycache__`, `coverage`, `.spry/green` itself) is not code.
        if path in changed and SKIP_DIRS.intersection(path.split("/")[:-1]):
            continue
        if not any(g.match(path) for g in docs):
            digest.update(f"{path} {entries[path]}\n".encode())
    return digest.hexdigest()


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


def failing_files(output: str, dirs: dict | None = None) -> list:
    """The test files a runner's output names as failed, as it printed them — with a task's package
    folder in front, given `dirs` — in order."""
    found = []
    for line in ANSI.sub("", output).split("\n"):
        for pattern in FAILING_FILE:
            m = pattern.search(line)
            name = qualified(m.group(1).replace("\\", "/"), line, dirs or {}) if m else None
            if name and name not in found:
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
                        keep_files: list | None = None, files: list | None = None) -> None:
    """The full output of every failed step in `.spry/gate/last.log`, and what a rerun needs in `last.json`
    (`files`, when given, are the test files still failing). The first red since the last green is kept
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
                          "steps": [n for n, _c, _o in failed], "commands": [c for _n, c, _o in failed], "files": files,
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
    tests passes without them, so the gate stays red. Empty when the first run named nothing failed."""
    ran = ran_files(again, dirs_for(project, again))
    missed = [f for f in failing_files(first, dirs_for(project, first))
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
         failed: bool = False, step_tests: list | None = None, related: str | None = None, pull: bool = False) -> int:
    """The gate, timed into the step log (§17). `pull`: a full gate pulls in the main branch first
    (`pull_main`) — the command does, unless `--no-pull`; the gate on a PR's head standing in for CI
    (`merge-ready`'s, merging.md step 1's) tests that exact commit."""
    started, seen = time.time(), {"steps": []}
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
    code = run_gate(project, force, say, fast, full, seen, step_tests, related)
    if not fast and not step_tests:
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
    how = {"stamp": "green, stamped for this code", "documents": "only documents changed"}.get(seen.get("skipped"))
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
        failed = run_test_files(project, groups, say, seen["steps"])
    if failed:
        # The record keeps the code and steps of the gate that went red: this run did not check the rest.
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
    with the code's fingerprint; while the code is unchanged, only `check` runs again.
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
    steps = gate_steps(project, fast, changed_tests=step_tests or None, label=STEP_TESTS, related=related if fast else None)
    stamp_path = os.path.join(project.root, ".spry", "green")
    fingerprint = code_fingerprint(project)
    try:
        stamp = json.loads(read(stamp_path))
    except (OSError, ValueError):
        stamp = {}
    if fingerprint and stamp.get("code") != fingerprint:
        stamp = next((g for g in shared_greens(project) if g.get("code") == fingerprint), stamp)
    # A tests-only pass does not vouch for the affected tests `--full` asks for.
    if fingerprint and stamp.get("code") == fingerprint and not force and not (full and stamp.get("mode")):
        done = f"the {stamp['mode']} gate" if stamp.get("mode") else ", ".join(n for n, *_ in steps)
        say(f"– {done} skipped: no code changed since it passed at {stamp.get('at', '?')}")
        seen["skipped"] = "stamp"
        return 0
    changes = branch_changes(project)
    if changes and documents_only(project, changes[1]) and not force:
        say(f"– {', '.join(n for n, *_ in steps)} skipped: only documents changed since {changes[0]}")
        if fast or not generate_steps(project, changes[1]):
            seen["skipped"] = "documents"
            return 0
        steps = []   # a generated document changed: its command still runs (`checks.generate`)
    mode = None
    if changes and not fast and not full and steps:
        files, why_not = tests_only(project, changes[1])
        if files is not None and why_not:
            say(f"– the branch changes only test files, but {why_not} — running the affected tests")
        elif files is not None:
            mode = "tests-only"
            steps = gate_steps(project, fast, changed_tests=files)
            say(f"– tests-only: the branch changes only test files since {changes[0]} — "
                + (f"running {len(files)} of them" if files else "it only removed them, so none to run")
                + ", not the affected tests (`gate --full` runs those)")
    tests = project.config.get("tests", {})
    retry_files = tests.get("retry_files") is True
    still = None
    retry = str(tests.get("retry") or "").strip()
    retry_when = re.compile(tests.get("retry_when") or DEFAULT_RETRY_WHEN, re.I)
    load = gate_load(project)
    keep = gate_keep_going(project)
    seen.update({"code": fingerprint, "tests": False, **({"mode": mode} if mode else {})})
    names = {n for n, *_ in steps}
    last = None if force else gate_failure(project)
    red = red_steps(last) if last else []
    if (red and fingerprint and last.get("code") == fingerprint and not last.get("load")
            and {n for n, _c in red} <= names and {c for _n, c in red} <= {c for _n, c, _d in steps}):
        # The same code, the same red. A rerun that cannot differ is minutes for the same answer.
        say(f"– not run again: the code has not changed since the gate failed at {last.get('at', '?')}")
        say("  `gate --failed` reruns the failing tests; `gate --force` runs it all again — if the cause was "
            "outside the code (a service that was down, an install), or a flaky test")
        say(gate_pointer([n for n, _c in red], last.get("files") or [], first=first_red_kept(project)))
        seen["skipped"] = "failed"
        return 1
    fast_count = len(project.config.get("checks", {}).get("fast") or [])
    generated = {} if fast or not changes else {name: globs for name, *_c, globs in generate_steps(project, changes[1])}
    if generated:   # after the checks, before the tests: a stale file is told of before minutes of tests
        steps[fast_count:fast_count] = [(n, c, d) for n, c, d, _g in generate_steps(project, changes[1])]
    failed, left_out, held = [], False, []
    usual = step_estimates(project, [name for name, *_ in steps])
    # `--force` keeps the order listed and holds nothing back: the way out for a check that needs a slower one first.
    quick = gate_quick(project) if keep == "fast" and not force else 0
    if quick:
        steps[:fast_count] = quick_first(steps[:fast_count], usual, quick)
    timed = [name for name, *_ in steps if not name.startswith(("changed tests", STEP_TESTS, STEP_RELATED))]
    known = sum(usual.values()) if all(name in usual for name in timed) else None
    seen.update({"expected": round(known)} if known else {})
    with heavy_lock(project, "gate --fast" if fast else "gate", say, known) as waited:
        if waited >= 0.1:
            seen["waited"] = round(waited, 1)
        if usual:
            untimed = [name for name, *_ in steps if name not in usual]
            say(f"– about {duration(sum(usual.values()))} by the last green runs"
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
            started = time.time()
            done = subprocess.run(**shell(command), cwd=cwd, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
            drift = generated_drift(project, generated[name]) if done.returncode == 0 and name in generated else ""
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
    if failed:
        # after a rerun of only the failed files, the files still failing — and any other red step's
        others = "\n".join(o for n, _c, o in failed if still is None or n not in PICKED_STEPS)
        named = None if still is None else still + [f for f in failing_files(others, dirs_for(project, others))
                                                    if f not in still]
        record_gate_failure(project, failed, fingerprint, fast, load, files=named)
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
    if fast:
        clear_gate_failure(project, names)
        say("fast checks and the step's tests green — the affected tests not run; `spry.py gate` runs them"
            if step_tests or related else "fast checks green — tests not run; `spry.py gate` runs them")
        return 0
    clear_gate_failure(project)
    if fingerprint:
        os.makedirs(native(os.path.dirname(stamp_path)), exist_ok=True)
        green = {"code": fingerprint, "at": time.strftime("%Y-%m-%d %H:%M"), **({"mode": mode} if mode else {})}
        write(stamp_path, json.dumps(green) + "\n")
        share_green(project, green)
        say(f"green{' (' + mode + ')' if mode else ''} — stamped; until the code changes, the gate runs only `spry check`")
    return 0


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


def share_green(project: Project, green: dict) -> None:
    """Add `green` to the clone's stamps, keeping the last `SHARED_GREENS`. Never fails the gate."""
    try:
        greens = [g for g in shared_greens(project) if g.get("code") != green["code"]] + [green]
        path = shared_greens_path(project)
        os.makedirs(native(os.path.dirname(path)), exist_ok=True)
        write(path, json.dumps(greens[-SHARED_GREENS:]) + "\n")
    except OSError:
        pass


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
    """Did anything outside `checks.docs` change between `base` and the working tree? True when unsure."""
    if git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        return True
    done = git(project.root, "diff", "--relative", "--name-only", "--no-renames", base, "--", ".")
    if done.returncode != 0:
        return True
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    return any(not any(g.match(path) for g in docs) for path in done.stdout.split("\n") if path)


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
            if other not in code and not any(g.match(other) for g in docs):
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
    return gate(project, args.force, fast=args.fast, full=args.full, failed=args.failed, pull=not args.no_pull)


command("gate", "spry check, fast checks, affected tests — skipped while no code changed since green",
        args_gate, cmd_gate)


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
