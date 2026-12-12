# A warm runner (CH-165): one long-lived test process per runner, folder and slot, which runs each
# control's tests in place of a fresh process per control. Opt in per runner with `warm`; a runner
# without it runs exactly as before. spry depends on the protocol below, not on vitest: its vitest
# driver is one program that speaks it, and a project may name its own (DESIGN.md §16).

WARM_PREFIX = "@@spry@@ "  # a reply line; every other line a driver prints is the tests' own output
WARM_PROTOCOL = 1
WARM_CAP = 4               # drivers alive at once in one slot
WARM_EVERY = 50            # controls a driver runs before it is started again
WARM_QUIT = 10             # seconds a driver has to stop after `quit`
WARM_BREAKER = "@@ spry self-check ("  # a line JavaScript, TypeScript and Python cannot parse
WARM_NO_BREAKER = (".vue", ".svelte", ".mdx", ".astro")  # a stray line in their outer text may still parse
WARM_START = 2.0     # seconds a fresh test process spends before its first test, when nothing better is known
WARM_MARGIN = 2.0    # warm only where the start-ups it saves come to twice its setup: 4 controls and up
WARM_NO_TEST = "^@@spry: no test has this name@@$"  # the self-check's: the file loads, no test runs
WARM_MAP_OFF = [False]   # `run --before`: every survivor runs on all its files at the fork (the map's rule)
# A test file that starts a child process: v8 coverage in the test's process cannot see a line run there.
WARM_SPAWNS = re.compile(r"child_process|worker_threads|\bnew Worker\(|\bspawn(?:Sync)?\(|\bexec(?:Sync|File(?:Sync)?)\(|"
                         r"(?<![.\w])exec\(|\bfork\(|\bexeca\b|\bsubprocess\b")
# Words on a mutated line that bind a name: deleting one can change what a name means where the line never runs.
WARM_BINDS = re.compile(r"(?:^|[^=!<>])=(?:$|[^=])|:=|\b(?:import|from|def|class|for|with|except|del|global|nonlocal|"
                        r"var|let|const|function|export|as)\b")
WARM_MODES: dict = {}      # runner number → "warm" | "cold", for pace's falsify line (§17)
WARM_OFF = [False]         # `--no-warm`
WARM_COMPARE: list = [None]  # `--compare`: the controls whose warm and cold results differ


def children_cpu():
    """User and system seconds this process's finished children used, or None where `resource` is missing."""
    try:
        import resource
    except ImportError:
        return None
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    return used.ru_utime + used.ru_stime


class DriverGone(Exception):
    """A driver that exited, timed out or could not be written to."""

    def __init__(self, why: str, timed_out: bool = False):
        super().__init__(why)
        self.timed_out = timed_out


class Driver:
    """One warm runner's process: JSON requests on its stdin, `@@spry@@ {…}` replies on its stdout.
    Its own process group, as a runner's command has, so stopping it stops its workers too."""

    def __init__(self, command: str, cwd: str, env: dict | None):
        import queue
        self.proc = subprocess.Popen(command, shell=True, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", bufsize=1,
                                     start_new_session=True, env={**os.environ, **env} if env else None)
        self.replies = queue.Queue()
        self.stderr = collections.deque(maxlen=50)  # drained, so a chatty test cannot fill the pipe and hang it
        self.threads = [threading.Thread(target=self._read, daemon=True), threading.Thread(target=self._drain, daemon=True)]
        for thread in self.threads:
            thread.start()

    def _read(self):
        for line in self.proc.stdout:
            if line.startswith(WARM_PREFIX):
                try:
                    reply = json.loads(line[len(WARM_PREFIX):])
                except ValueError:
                    reply = None
                self.replies.put(reply if isinstance(reply, dict) else {"error": "a reply that is not a JSON object"})
        self.replies.put(None)

    def _drain(self):
        for line in self.proc.stderr:
            self.stderr.append(line.rstrip("\n"))

    def last(self) -> str:
        return next((ANSI.sub("", line).strip() for line in reversed(self.stderr) if line.strip()), "")

    def gone(self) -> str:
        try:
            code = self.proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            code = None
        last = self.last()
        return ("it stopped answering" if code is None else f"it exited {code}") + (f": {last}" if last else "")

    def ask(self, request: dict, timeout: float) -> dict:
        import queue
        try:
            self.proc.stdin.write(json.dumps(request) + "\n")
            self.proc.stdin.flush()
        except (OSError, ValueError):
            raise DriverGone(self.gone()) from None
        try:
            reply = self.replies.get(timeout=timeout)
        except queue.Empty:
            raise DriverGone("timed out", timed_out=True) from None
        if reply is None:
            raise DriverGone(self.gone())
        return reply

    def close(self):
        """`quit`, so the runner's teardown runs; whatever is still alive after WARM_QUIT seconds is killed."""
        if self.proc.poll() is None:
            deadline = time.time() + WARM_QUIT
            try:
                self.ask({"op": "quit"}, WARM_QUIT)
                self.proc.wait(timeout=max(0.1, deadline - time.time()))
            except (DriverGone, subprocess.TimeoutExpired):
                pass
        self.kill()

    def kill(self):
        """Stop it and everything it started, now, and let go of its pipes."""
        stop_group(self.proc)
        for thread in self.threads:
            thread.join(timeout=2)
        # A pipe a reader still reads is left open: closing it would wait for whatever still holds its
        # other end — a server `globalSetup` started outside the process group — for as long as it lives.
        for stream, reader in ((self.proc.stdin, None), (self.proc.stdout, self.threads[0]), (self.proc.stderr, self.threads[1])):
            if reader is None or not reader.is_alive():
                try:
                    stream.close()
                except (OSError, ValueError):
                    pass


def warm_driver_path(project: Project) -> str:
    return os.path.join(project.root, ".spry", "falsify", "driver.mjs")


def warm_command(project: Project, runner: dict, given: str | None = None) -> str:
    """A runner's `warm`, with `{driver}` the shell-quoted path of spry's vitest driver — written from
    this tool, so the driver is always the tool's own version."""
    command = str(given if given is not None else runner.get("warm") or "")
    if "{driver}" in command:
        path = warm_driver_path(project)
        os.makedirs(native(os.path.dirname(path)), exist_ok=True)
        try:
            current = read(path)
        except (OSError, UnicodeDecodeError):
            current = None
        if current != VITEST_DRIVER:
            write(path, VITEST_DRIVER)
        command = command.replace("{driver}", shell_quote(path))
    return command


def warm_why_not(runner: dict) -> str:
    """Why a runner with `warm` still runs cold, or "" when it may run warm."""
    if runner.get("failed"):
        return "its own `failed` pattern decides `caught` from output, which a warm runner does not read"
    return ""


def warm_indexes(project: Project, table: list, say=None, used=None) -> dict:
    """{runner index: its warm command} for every runner that may run warm in this run — of those in
    `used`, the runners its plan's tests run under."""
    asked = {i: r for i, r in enumerate(table) if str(r.get("warm") or "").strip() and (used is None or i in used)}
    if not asked or WARM_OFF[0]:
        return {}
    if WINDOWS:
        if say:
            say("warm · not tried on Windows yet — every runner runs cold")
        return {}
    out = {}
    for i, runner in asked.items():
        why = warm_why_not(runner)
        if why:
            WARM_MODES[str(i + 1)] = "cold"
            if say:
                say(f"warm · runner {i + 1} · cold — {why}")
        else:
            out[i] = warm_command(project, runner)
    return out


def warm_ids(project: Project, expect: list) -> list:
    """The IDs among a control's `expect` that a test's name cites: criteria, bugs, tasks — not test files."""
    story = re.escape(project.ids["story"])
    items = "|".join(re.escape(project.ids[k]) for k in ("bug", "task"))
    return [ref for ref in expect if re.fullmatch(story + r"-\d+/AC-\d+", ref) or re.fullmatch(f"(?:{items})-\\d+", ref)]


def cite_pattern(ids: list) -> str:
    """A regular expression for test names citing any of these IDs, `AC-1` never matching `AC-10`.
    Only syntax JavaScript and Python share."""
    return "|".join(r"(?<![A-Za-z0-9])" + re.sub(r"([\\^$.|?*+()\[\]{}-])", r"\\\1", ref) + r"(?![0-9])"
                    for ref in sorted(set(ids)))


def warm_outcome(reply: dict, sent: int, filtered: bool) -> tuple:
    """(outcome, note) in `run_tests`' words, from a driver's reply (§5.3 of the proposal): `fail` when
    a test failed — that wins over a broken module — `broken` when the run broke, `miss` when a run
    filtered by name ran no test, `pass` only when every file reported and a test ran."""
    if "error" in reply:
        return "broken", "the warm runner: " + str(reply["error"]).strip().split("\n")[0][:200]
    if int(reply.get("failed") or 0) > 0:
        return "fail", str(reply.get("first_failure") or "")
    first = str(reply.get("first_error") or "").strip().split("\n")[0][:200]
    for key, words in (("module_errors", "a test file failed to load"), ("suite_failures", "a suite failed with no test failing"),
                       ("unhandled", "an error no test caught")):
        if int(reply.get(key) or 0) > 0:
            return "broken", words + (f": {first}" if first else "")
    reported = int(reply.get("reported") or 0)
    if reported < sent:
        return "broken", f"{sent - reported} of {sent} test files did not report"
    if int(reply.get("ran") or 0) == 0:
        return ("miss", "") if filtered else ("broken", "no test ran")
    return "pass", ""


class Warm:
    """The warm runners of one slot — one tree, its environment. Drivers start only between controls,
    with every file at its committed state; a runner that fails any check runs cold for the rest of
    the run, read against its cold baseline: run before any driver started with `--compare`, else the
    first time the group runs cold."""

    def __init__(self, project: Project, table: list, commands: dict, tree: str, env: dict | None, timeout: int,
                 writer, say):
        self.project, self.table, self.commands, self.tree, self.env = project, table, commands, tree, env
        self.timeout, self.writer, self.say = timeout, writer, say
        self.alive = collections.OrderedDict()   # key → Driver, the least recently used first
        self.hello: dict = {}
        self.proven: set = set()                 # keys whose self-check passed: they may run warm
        self.cold: dict = {}                     # key → why it runs cold for the rest of the run
        self.deaths = collections.Counter()
        self.uses = collections.Counter()
        self.dirty: dict = {}                    # key → files written since its last run
        self.fresh: dict = {}                    # key → files only a fresh driver sees (`globalSetup`, the config)
        self.unran: dict = {}                    # key → {fresh file: lines its main process never ran} (fresh-by-run)
        self.trials = warm_trials(project)
        self.force = False                       # warm-check: start every driver, paying or not
        self.slots = 1                           # live slots sharing the plan's controls (`pays`)
        self.covering: set = set()               # map: keys whose first driver gathers coverage
        self.passed: set = set()                 # map: keys whose pass ran — a restarted driver gathers none
        self.include: list = []                  # map: the plan's sources, the only files coverage names
        self.maps: dict = {}                     # map: key → {test file: {source: (hit lines, lines, functions)}}
        self.choice: dict = {}                   # map: key → the files this control runs, chosen in `prepare`
        self.cites: dict = {}                    # (key, files, pattern) → were the citing tests green unmutated
        self.used: set = set()
        self.blocked: set = set()                # keys this control runs cold: its file is in their `fresh`
        self.hot = None                          # with `--compare`, this control's warm result
        self.groups: dict = {}                   # key → its test files, as the baseline runs them
        self.unbased: set = set()                # keys whose cold baseline has not run: it runs if they go cold

    def label(self, key) -> str:
        where = self.project.rel(key[1]) if key[1] != self.project.root else "."
        return f"runner {key[0] + 1} · {where}"

    def wants(self, key) -> bool:
        return key[0] in self.commands and key not in self.cold

    def ready(self, key) -> bool:
        """May this control run this group warm?"""
        return self.wants(key) and key in self.proven and key in self.alive and key not in self.blocked

    def go_cold(self, key, why: str):
        if key not in self.cold:
            self.cold[key] = why
            WARM_MODES.setdefault(str(key[0] + 1), "cold")  # a runner warm in any folder ran warm
            self.say(f"warm · {self.label(key)} · cold for the rest of the run — {why}")
        self.stop(key)

    def stop(self, key):
        driver = self.alive.pop(key, None)
        self.dirty.pop(key, None)
        if driver is not None:
            driver.close()

    def close(self) -> bool:
        """Stop every driver. An interrupt while one stops kills the rest at once; True when that happened."""
        cut = False
        for key in list(self.alive):
            driver = self.alive.pop(key)
            self.dirty.pop(key, None)
            try:
                if cut:
                    driver.kill()
                else:
                    driver.close()
            except KeyboardInterrupt:
                cut = True
                driver.kill()
        return cut

    def start(self, key) -> bool:
        """Start a driver and read its hello; False, with the runner cold, when it will not run warm."""
        if key in self.alive:
            self.alive.move_to_end(key)
            return True
        while len(self.alive) >= WARM_CAP:
            self.stop(next(iter(self.alive)))
        cwd = in_tree(self.project, self.tree, key[1])
        driver = Driver(self.commands[key[0]], cwd, self.env)
        covers = key in self.covering and key not in self.passed
        try:
            hello = driver.ask({"op": "start", "protocol": WARM_PROTOCOL, "include": self.include if covers else [],
                                "cover_dir": self.cover_dir(key) if covers else None,
                                "fresh_by_run": "fresh-by-run" in self.trials}, self.timeout)
        except DriverGone as e:
            driver.kill()
            self.go_cold(key, f"no hello: {e}")
            return False
        if "refused" in hello or "error" in hello or hello.get("hello") != WARM_PROTOCOL:
            driver.close()
            why = hello.get("refused") or hello.get("error") or f"protocol {hello.get('hello')!r}, not {WARM_PROTOCOL}"
            self.go_cold(key, f"the driver refused: {str(why).strip().splitlines()[0][:200]}" if "refused" in hello
                         else f"no hello: {str(why).strip().splitlines()[0][:200]}")
            return False
        self.alive[key] = driver
        self.hello[key] = hello
        self.dirty[key] = set()
        self.uses[key] = 0
        return True

    def ask(self, key, request: dict) -> dict:
        """One request; a driver that dies or times out is stopped, and a second time sends it cold."""
        driver = self.alive[key]
        self.alive.move_to_end(key)
        try:
            return driver.ask(request, self.timeout)
        except DriverGone as e:
            self.alive.pop(key, None)
            self.dirty.pop(key, None)
            driver.kill()  # dead or hung: no `quit` to wait for
            self.deaths[key] += 1
            if self.deaths[key] >= 2:
                self.go_cold(key, f"its driver died twice ({e})")
            raise

    def run_raw(self, key, files: list, pattern: str | None = None, names=None, cite=None) -> dict:
        sent = [os.path.realpath(os.path.join(self.tree, f)) for f in files]
        invalidate = sorted(self.dirty.get(key, ()))
        reply = self.ask(key, {"op": "run", "files": sent, "invalidate": invalidate, "pattern": pattern,
                               "names": list(names or []), "cite": list(cite or [])})
        if key in self.dirty:
            self.dirty[key].difference_update(invalidate)
        return reply

    def run(self, key, files: list, names=None, cite=None) -> tuple:
        """(outcome, note) for one group's files, in `run_tests`' words, plus `miss`."""
        pattern = names_pattern(names) if names else cite_pattern(cite) if cite else None
        self.used.add(key)
        try:
            reply = self.run_raw(key, files, pattern, names, cite)
        except DriverGone as e:
            return ("timeout", "") if e.timed_out else ("broken", f"the warm runner died: {e}")
        return warm_outcome(reply, len(files), bool(pattern))

    def wrote(self, path: str):
        """A file in this slot changed: every driver alive drops it before its next run."""
        real = os.path.realpath(path)
        for key in self.alive:
            self.dirty.setdefault(key, set()).add(real)

    def put(self, path: str, data: bytes):
        self.writer.put(path, data)
        self.wrote(path)

    # -- before the controls ------------------------------------------------------------------------

    def cold_baseline(self, key, red: dict):
        """A group's cold baseline, the first time it runs cold, with every file as committed: red, its
        controls are `unreliable`, as when the baseline runs before any control."""
        if key not in self.unbased:
            return
        self.unbased.discard(key)
        label = self.label(key)
        red.update(baseline(self.project, {key: self.groups[key]}, self.table, self.timeout, self.tree,
                            lambda line: self.say(f"warm · {label} · cold {line}"), self.env))

    def setup(self, groups: dict, red: dict, plan: list, unbased=(), serve: dict | None = None):
        """For each group a warm runner serves: its driver, a warm baseline that must pass — and agree
        with the cold one where that ran — the files only a fresh driver sees, and the self-check. One
        driver at a time, every file at its committed state. A group in `unbased` skipped its cold
        baseline: it runs here if the group goes cold."""
        self.groups, self.unbased = dict(groups), set(unbased)
        serve = groups if serve is None else serve
        self.setup_each(serve, red, plan)
        for key in serve:
            if key not in self.proven:
                self.cold_baseline(key, red)

    def cover_dir(self, key) -> str:
        slot = str((self.env or {}).get("SPRY_FALSIFY_SLOT") or 1)
        folder = hashlib.sha1(key[1].encode("utf-8")).hexdigest()[:8]
        return os.path.join(self.project.root, ".spry", "falsify", "cover", slot, f"{key[0] + 1}-{folder}")

    def pass_(self, key, files: list) -> tuple:
        """map: each test file once, alone, with coverage, for the map; then all of them together without,
        the warm baseline. A file red with coverage has no map, so it always runs."""
        cwd = in_tree(self.project, self.tree, key[1])
        maps = {}
        for f in files:
            reply = self.ask(key, {"op": "cover", "file": os.path.realpath(os.path.join(self.tree, f)),
                                   "dir": self.cover_dir(key)})
            if warm_outcome(reply, 1, False)[0] == "pass" and reply.get("lcov"):
                maps[f] = read_lcov_map(reply["lcov"], cwd)  # red with coverage: no map for that file
        self.ask(key, {"op": "nocover"})
        shutil.rmtree(native(self.cover_dir(key)), ignore_errors=True)
        self.passed.add(key)
        self.maps[key] = maps
        # files that pass alone may not pass together (a shared table, a port): the baseline is all of them at once
        return warm_outcome(self.run_raw(key, files), len(files), False)

    def spawns(self, files: list, plan: list) -> bool:
        """map: might a line run in another process or thread, where coverage cannot see it? The group's
        test files, the project files they import by a relative path (up to 300), and the plan's sources."""
        seen, todo = set(), list(files) + [e["file"] for e in plan]
        while todo and len(seen) < 300:
            rel = todo.pop()
            if rel in seen:
                continue
            seen.add(rel)
            if WARM_SPAWNS.search(read_or_empty(os.path.join(self.tree, rel))):
                return True
            todo.extend(imported_sources(self.project, rel))
        return False

    def pays(self, key, files: list, plan: list) -> str:
        """Does this group's warm runner pay for itself in this plan? "" when it does, else why not — counted
        from the plan, running nothing. Each run of the group saves a start-up; its setup beyond the
        baseline it stands in for is the self-check, two runs that only load a test file, and with the map
        each file once more, with coverage. The tests citing criteria, run once unmutated, are left out:
        they are paid back by the controls they catch early (pulse-v2's SL-1205, 86 s → 58 s)."""
        runs = sum(1 for entry in plan if group_files(self.project, entry.get("_tests") or []).get(key))
        if self.table[key[0]].get("parallel") is not False:  # the slots share these controls; a pinned group's are all here
            runs = -(-runs // max(self.slots, 1))
        setup = 2 * WARM_START
        if key in self.covering:
            usual = usual_file_seconds(self.project)
            setup += sum((file_seconds(usual, f) or 0) + WARM_START for f in files)
        saved = runs * WARM_START
        if saved < WARM_MARGIN * setup:
            return (f"it would not pay: {runs} control{'s save' if runs != 1 else ' saves'} about {duration(saved)} of start-up, "
                    f"its setup costs about {duration(setup)}")
        return ""

    def setup_each(self, groups: dict, red: dict, plan: list):
        if "map" in self.trials and not WARM_MAP_OFF[0]:
            self.include = sorted({os.path.realpath(os.path.join(self.tree, e["file"])) for e in plan})
        for key, files in groups.items():
            if key[0] not in self.commands or key in red:
                continue
            started = time.time()
            if self.include and not self.spawns(files, plan):
                self.covering.add(key)
            why = "" if self.force or WARM_COMPARE[0] is not None else self.pays(key, files, plan)
            if why:
                self.go_cold(key, why)
                continue
            if not self.start(key):
                continue
            try:
                if key in self.covering and "cover" in (self.hello[key].get("ops") or []):
                    outcome, note = self.pass_(key, files)
                else:
                    self.passed.add(key)
                    outcome, note = warm_outcome(self.run_raw(key, files), len(files), False)
            except DriverGone as e:
                self.go_cold(key, f"the warm baseline: {e}")
                continue
            if outcome != "pass":
                where = "" if key in self.unbased else " where the cold one was green"
                self.go_cold(key, f"its warm baseline was {outcome}{where}" + (f": {note}" if note else ""))
                continue
            if "fresh" in (self.hello[key].get("ops") or []):
                try:
                    got = self.ask(key, {"op": "fresh"})
                except DriverGone as e:
                    self.go_cold(key, f"asked for its fresh files: {e}")
                    continue
                self.fresh[key] = {os.path.realpath(p) for p in got.get("fresh") or [] if isinstance(p, str)}
                if "fresh-by-run" in self.trials and self.hello[key].get("fresh_by_run") and isinstance(got.get("unran"), dict):
                    self.unran[key] = {os.path.realpath(p): {n for n in lines if isinstance(n, int)}
                                       for p, lines in got["unran"].items() if isinstance(lines, list)}
            why = self.self_check(key, plan)
            if why:
                self.go_cold(key, f"the self-check: {why}")
                continue
            self.proven.add(key)
            WARM_MODES[str(key[0] + 1)] = "compare" if WARM_COMPARE[0] is not None else "warm"
            self.say(f"warm · {self.label(key)} · {(self.hello[key].get('runner') or 'driver')} · "
                     f"ready in {duration(time.time() - started)}")

    @staticmethod
    def broken(reply: dict) -> bool:
        return any(int(reply.get(k) or 0) for k in ("failed", "module_errors", "suite_failures"))

    def pairs(self, key, plan: list) -> list:
        """Up to three (source file, test file) for the self-check, the cheapest first: a control's file and
        one of its tests in this group that names the source, by the test's usual seconds, else its size.
        The self-check runs its test twice before any control — pulse-v2's apps/api spent 26 s on one."""
        instruments = self.hello[key].get("instruments")
        usual = usual_file_seconds(self.project)

        def cost(test):
            try:
                size = os.path.getsize(native(os.path.join(self.tree, test)))
            except OSError:
                size = 0
            seconds = file_seconds(usual, test)
            return (seconds is None, seconds or 0, size)  # an untimed test after every timed one

        found = []
        for entry in plan:
            ext = os.path.splitext(entry["file"])[1].lower()
            if ext in WARM_NO_BREAKER or (instruments and ext not in instruments):
                continue
            mine = set(group_files(self.project, entry["_tests"]).get(key, []))
            tier = next(([t for t in tier if t in mine] for tier in likely_first(self.project, entry)
                         if any(t in mine for t in tier)), [])
            found += [(cost(test), entry["file"], test) for test in tier]
        out = []
        for _cost, source, test in sorted(found, key=lambda f: f[0]):
            if (source, test) not in out:
                out.append((source, test))
            if len(out) == 3:
                break
        return out

    def self_check(self, key, plan: list) -> str:
        """The one property the warm runner rests on: a file spry changes is seen by the driver's next run.
        Break a file a test loads, and the test must break, with the driver knowing the file; restore it,
        and the test must pass. "" when proven, else why not.

        Each run first only loads the test file — a name no test has, so none runs: the breaker fails it
        as it loads, and restored it loads clean. pulse-v2's apps/api spent 26 s running its tests twice
        for this. A file the test loads only inside a test shows nothing that way; then the tests run."""
        breaker = self.hello[key].get("breaker") or WARM_BREAKER
        pairs = self.pairs(key, plan)
        if not pairs:
            return "no control's file to check it on"
        for source, test in pairs:
            path = os.path.join(self.tree, source)
            real = os.path.realpath(path)
            with open(native(path), "rb") as handle:
                original = handle.read()
            newline = b"\r\n" if b"\r\n" in original else b"\n"
            try:
                loaded = True
                try:  # restored whatever stops it, even partway through writing the breaker
                    self.put(path, breaker.encode("utf-8") + newline + original)
                    broke = self.run_raw(key, [test], WARM_NO_TEST)
                    knew = int((broke.get("matched") or {}).get(real) or 0)  # the run that invalidated it says
                    if knew >= 1 and not self.broken(broke):
                        loaded, broke = False, self.run_raw(key, [test])  # loaded only inside a test: run them
                finally:
                    self.put(path, original)
                if knew < 1:
                    continue  # the driver never loaded it, or the path did not match: proves nothing
                if "error" in broke or not self.broken(broke):
                    return f"{test} still passed with {source} broken"
                again = self.run_raw(key, [test], WARM_NO_TEST if loaded else None)
            except DriverGone as e:
                return str(e)
            clean = int(again.get("reported") or 0) >= 1 and not self.broken(again) and not int(again.get("unhandled") or 0) \
                and "error" not in again
            if not clean if loaded else warm_outcome(again, 1, False)[0] != "pass":
                return f"{test} did not pass again after {source} was restored"
            return ""
        return "no test it ran loaded the file it was checked on"

    # -- around each control ------------------------------------------------------------------------

    def prepare(self, entry: dict, red: dict):
        """Before a control's mutation is written: start the drivers it needs, decide which groups run cold
        because its file is in their `fresh`, and run the tests citing its criteria once unmutated."""
        self.used, self.blocked, self.choice = set(), set(), {}
        real = os.path.realpath(os.path.join(self.tree, entry["file"]))
        groups = group_files(self.project, entry["_tests"])
        lines = self.map_lines(entry) if self.maps and not WARM_MAP_OFF[0] else None
        for key, files in groups.items():
            if key in red or not self.wants(key) or key not in self.proven:
                continue
            if key in self.alive and self.uses[key] >= WARM_EVERY:
                self.stop(key)
            if not self.start(key):
                continue
            if real in self.fresh.get(key, ()) and not self.never_ran(key, real, entry):
                self.blocked.add(key)
                continue
            if lines and key in self.maps:
                files = self.choice[key] = [f for f in files if self.reaches(key, f, real, lines) != "not"]
                if not files:
                    continue
            ids = warm_ids(self.project, entry["expect"])
            if ids and not entry.get("names"):
                memo = (key, tuple(files), tuple(sorted(ids)))
                if memo not in self.cites:
                    try:
                        reply = self.run_raw(key, files, cite_pattern(ids), cite=ids)
                        self.cites[memo] = warm_outcome(reply, len(files), True)[0] == "pass"
                    except DriverGone:
                        self.cites[memo] = False
                        if self.wants(key):
                            self.start(key)
        for key in groups:  # a group running cold for this control needs its cold baseline, files as committed
            if key not in red and not self.ready(key):
                self.cold_baseline(key, red)

    def map_lines(self, entry: dict):
        """The lines the map may decide this control by, or None when it must run all its files: a mutation
        `suggest` did not write (a person's), or one that binds a name, or a `find` not there once."""
        path = os.path.join(self.tree, entry["file"])
        text = read_or_empty(path)
        find, with_ = entry.get("find") or "", entry.get("with")
        if "\n" in find.strip("\r\n") or not isinstance(with_, str):
            return None
        if mutations_for(find, *neighbours(text, find))[:1] != [(with_, entry.get("mutation"))]:
            return None
        if WARM_BINDS.search(find) or WARM_BINDS.search(with_):
            return None
        return find_lines(path, find)

    def reaches(self, key, test: str, real: str, lines: set) -> str:
        """reached, not, or unknown: did this test file run the control's lines, by the map? A line with no
        lcov entry takes the nearest instrumented line above it — reached when that ran, else unknown, and
        unknown when a function starts between them. It never infers that a line did not run."""
        found = (self.maps.get(key) or {}).get(test)
        record = found.get(real) if found is not None else None
        if record is None:
            return "unknown"
        hits, instrumented, functions = record
        seen = []
        for n in lines:
            if n in instrumented:
                seen.append("reached" if n in hits else "not")
                continue
            above = max((m for m in instrumented if m < n), default=None)
            if above is None or any(above < f <= n for f in functions):
                seen.append("unknown")
            else:
                seen.append("reached" if above in hits else "unknown")
        return "reached" if "reached" in seen else "unknown" if "unknown" in seen else "not"

    def narrow(self, key, files: list) -> list:
        """The files of this group the map chose for this control: all of them when it chose none."""
        return [f for f in files if f in self.choice[key]] if key in self.choice else files

    def left_out(self, entry: dict) -> bool:
        """Did every test file of every group the control's tests run under say *not reached*?"""
        groups = group_files(self.project, entry.get("_tests") or [])
        return bool(groups) and all(key in self.choice and not self.choice[key] for key in groups)

    def never_ran(self, key, real: str, entry: dict) -> bool:
        """fresh-by-run: did this driver's own process — `globalSetup`, the config — never run the control's
        lines? Then the stale copy it holds cannot reach a result, and the control may run warm. Unknown
        lines, or a file the driver could not read, count as run."""
        lines = find_lines(os.path.join(self.tree, entry["file"]), entry["find"])
        unran = self.unran.get(key, {}).get(real)
        return bool(lines) and unran is not None and lines <= unran

    def cites_green(self, key, files: list, ids: list) -> bool:
        return self.cites.get((key, tuple(files), tuple(sorted(ids))), False)

    def after(self, result: str):
        """After a control, its files restored: count each driver's controls; an `unreliable` result
        restarts the drivers it used, so what it left behind cannot reach the next control."""
        hot, self.hot = self.hot, None
        for key in self.used:
            self.uses[key] += 1
            if "unreliable" in (result, hot):
                self.stop(key)
        self.used, self.blocked = set(), set()


def read_or_empty(path: str) -> str:
    try:
        return read(path)
    except (OSError, UnicodeDecodeError):
        return ""


def read_lcov_map(path: str, base: str) -> dict:
    """{source file: (lines hit, lines instrumented, lines a function starts on)} from one lcov report;
    a relative `SF` is read from the runner's folder."""
    out, current = {}, None
    try:
        with open(native(path), encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if line.startswith("SF:"):
                    source = os.path.realpath(os.path.join(base, line[3:].strip()))
                    current = out.setdefault(source, (set(), set(), set()))
                elif current is None:
                    continue
                elif line.startswith("DA:"):
                    parts = line[3:].split(",")
                    if len(parts) >= 2 and parts[0].strip().isdigit():
                        n = int(parts[0])
                        current[1].add(n)
                        if parts[1].strip().lstrip("-").isdigit() and int(parts[1]) > 0:
                            current[0].add(n)
                elif line.startswith("FN:"):
                    first = line[3:].split(",")[0].strip()
                    if first.isdigit():
                        current[2].add(int(first))
                elif line.startswith("end_of_record"):
                    current = None
    except OSError:
        return {}
    return out


def find_lines(path: str, find: str):
    """The 1-based lines a control's `find` spans in the file as it stands, or None when it is not there
    exactly once."""
    try:
        with open(native(path), "rb") as handle:
            data = handle.read()
        text = data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    snippet = in_line_endings(data, find)
    if text.count(snippet) != 1:
        return None
    first = text[:text.index(snippet)].count("\n") + 1
    return set(range(first, first + snippet.rstrip("\r\n").count("\n") + 1))


def warm_slot(project: Project, table: list, commands: dict, tree: str, env: dict | None, timeout: int, writer, say,
              groups: dict, red: dict, plan: list, serve: dict | None = None, slots: int = 1):
    """A slot's warm runners, set up — or None when no runner in this plan runs warm. `serve`: the groups
    whose drivers start here (the rest of a parallel run's first slot holds the `"parallel": false` ones);
    every warm group, served or not, runs its cold baseline here before this slot runs it cold."""
    if not any(key[0] in commands for key in groups):
        return None
    warm = Warm(project, table, commands, tree, env, timeout, writer, say)
    warm.slots = slots
    try:
        warm.setup(groups, red, plan, set(groups) - set(cold_first(groups, commands)), serve)
    except BaseException:
        warm.close()
        raise
    return warm


def run_group(project: Project, table: list, key, files: list, timeout: int, root: str, env, warm=None,
              names=None, cite=None) -> tuple:
    """One group's files for a control: on its warm runner when that is ready, else as today. A warm group
    whose driver stopped partway through this control has no cold baseline to read a cold run against —
    it runs before the next control — so that run would prove nothing: broken."""
    if warm is not None and warm.ready(key):
        return warm.run(key, files, names=names, cite=cite)
    if warm is not None and key in warm.unbased:
        return "broken", "the warm runner stopped and its cold baseline has not run yet"
    return run_tests(project, table[key[0]], in_tree(project, root, key[1]), files, timeout, root, env, names)


def control_once(project: Project, entry: dict, table: list, timeout: int, red: dict, root: str, env, warm=None) -> tuple:
    """`run_control`, and with `--compare` the same control cold too: the cold result is the one kept,
    and a difference is said and logged in `.spry/falsify/compare.jsonl`."""
    if warm is None or WARM_COMPARE[0] is None or not any(warm.ready(k) for k in group_files(project, entry["_tests"])):
        return run_control(project, entry, table, timeout, red, root, env, warm)
    hot = run_control(project, entry, table, timeout, red, root, env, warm)
    warm.hot = hot[0]
    cold = run_control(project, entry, table, timeout, red, root, env)
    if hot[0] != cold[0]:
        row = {"at": round(time.time(), 1), "control": entry["control"], "file": entry["file"],
               "warm": list(hot), "cold": list(cold)}
        WARM_COMPARE[0].append(row)
        try:
            path = os.path.join(project.root, ".spry", "falsify", "compare.jsonl")
            os.makedirs(native(os.path.dirname(path)), exist_ok=True)
            with open(native(path), "a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(row) + "\n")
        except OSError:
            pass
        warm.say(f"compare · `{entry['control']}` — warm {hot[0]}, cold {cold[0]}; the cold result is kept")
    return cold


def warm_close(warms) -> bool:
    """Stop every slot's drivers, whatever happens; True when an interrupt came while they stopped —
    the caller keeps its results and says it was stopped."""
    cut = False
    for warm in warms:
        if warm is None:
            continue
        try:
            cut = warm.close() or cut
        except KeyboardInterrupt:
            cut = True
            warm.close()
        except Exception:  # noqa: BLE001 — the files are restored; a driver that will not stop was killed
            pass
    return cut


WARM_IMPORT_EXTENSIONS = ("", ".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs", "/index.ts", "/index.tsx", "/index.js")


def imported_sources(project: Project, test: str) -> list:
    """The project's own source files a JS or TS test file imports by a relative path, in order."""
    try:
        lines = read(os.path.join(project.root, test)).split("\n")
    except (OSError, UnicodeDecodeError):
        return []
    out = []
    for module in dict.fromkeys(es_imports(lines)[0].values()):
        if not module.startswith("."):
            continue
        base = posixpath.normpath(posixpath.join(posixpath.dirname(test), module))
        stems = [base] + ([base[:-3]] if re.search(r"\.[mc]?js$", base) else [])  # `./a.js` names `a.ts` in TS
        for stem in stems:
            found = next((stem + ext for ext in WARM_IMPORT_EXTENSIONS if os.path.isfile(native(os.path.join(project.root, stem + ext)))
                          and not EXPECT_FILE_NAME.match(posixpath.basename(stem + ext))), None)
            if found:
                out.append(found)
                break
    return out


def warm_check_target(project: Project, index: int, plan: list | None) -> tuple:
    """(a test file of this runner, the controls the self-check may use) — from the plan, else the
    runner's most recently changed test file and the source files it imports."""
    mine = lambda files: [f for (i, _cwd), fs in group_files(project, files).items() if i == index for f in fs]  # noqa: E731
    if plan:
        for entry in plan:
            tests = mine(entry["_tests"])
            if tests:
                return tests[0], [e for e in plan if mine(e["_tests"])]
        return None, []
    listed = git(project.root, "ls-files").stdout.split("\n")
    tests = [f for f in listed if f and any(g.match(f) for g in project._test_globs())
             and EXPECT_FILE_NAME.match(posixpath.basename(f))]
    try:
        tests = mine(tests)
    except PlanError:
        tests = [f for f in tests if next((i for i, r in enumerate(runners(project))
                                           if any(glob_regex(g).match(f) for g in r.get("match", ["**"]))), None) == index]
    if not tests:
        return None, []
    test = max(tests, key=lambda f: os.path.getmtime(native(os.path.join(project.root, f))))
    return test, [{"file": src, "_tests": [test], "expect": []} for src in imported_sources(project, test)[:3]]


def warm_check(project: Project, plan_path: str | None = None, candidate: str | None = None, runner_n: int | None = None,
               slot: int = 1, say=print) -> int:
    """`falsify warm-check`: for each runner with `warm` (or the one `--try` names), start its driver in
    this tree with slot `slot`'s environment, run the cold and warm baselines on one test file, the
    self-check, and ask for the files only a fresh driver sees. One line a runner. It restores every
    file it wrote, stops its drivers and writes no config. 0 when every runner checked runs warm."""
    table = runners(project)
    if candidate is not None and runner_n is None:
        raise PlanError("--try tests a `warm` line for one runner: add --runner N")
    if runner_n is not None and not 1 <= runner_n <= len(table):
        raise PlanError(f"--runner {runner_n}: there are {len(table)} falsify runners")
    if candidate is not None and ("{files}" in candidate or "{names}" in candidate):
        raise PlanError("a `warm` line starts a driver, which is sent the files itself — no `{files}` or `{names}`")
    if WINDOWS:
        say("warm-check · a warm runner is not tried on Windows yet")
        return 1
    picked = {runner_n - 1: candidate} if candidate is not None else {
        i: str(r.get("warm") or "") for i, r in enumerate(table)
        if str(r.get("warm") or "").strip() and (runner_n is None or i == runner_n - 1)}
    if not picked:
        say("no runner has `warm` — try one with --try 'COMMAND' --runner N")
        return 1
    plan = load_plan(project, plan_path) if plan_path else None
    timeout = int(project.config.get("falsify", {}).get("timeout", default("falsify.timeout")))
    env = {**slot_env(slot, max(slot, 1)), **worktree_env(project)}
    ok = True
    with term_as_interrupt(), heavy_lock(project, "falsify warm-check", say):
        prepare_slot(project, project.root, env, timeout, say)
        for index, command in picked.items():
            runner, name = table[index], f"runner {index + 1}"
            why = warm_why_not(runner)
            if why:
                say(f"{name} · cold ({why})")
                ok = False
                continue
            test, entries = warm_check_target(project, index, plan)
            if test is None:
                say(f"{name} · not checked — no test file of its own" + ("" if plan else " is tracked"))
                ok = False
                continue
            if not entries:
                say(f"{name} · {test} · not checked — no source file it imports by a relative path; give --plan")
                ok = False
                continue
            dirty = sorted({e["file"] for e in entries if not git_clean(project.root, e["file"])})
            if dirty:
                raise PlanError(f"{', '.join(dirty)} has uncommitted changes — commit first; the self-check writes to it")
            cwd = runner_cwd(project, runner, test)
            key = (index, cwd)
            name = f"{name} · {project.rel(cwd) if cwd != project.root else '.'} · {test}"
            began = time.time()
            outcome, tail = run_tests(project, runner, cwd, [test], timeout, None, env)
            cold = time.time() - began
            if outcome != "pass":
                last = tail.splitlines()[-1] if tail else ""
                say(f"{name} · not checked — its cold baseline was {outcome}" + (f": {last}" if last else ""))
                ok = False
                continue
            lines: list = []
            warm = Warm(project, table, {index: warm_command(project, runner, command)}, project.root, env, timeout,
                        Writer(), lines.append)
            warm.force = True
            began = time.time()
            try:
                warm.setup({key: [test]}, {}, entries)
            finally:
                warm.close()
            took = time.time() - began
            if key in warm.proven:
                fresh = len(warm.fresh.get(key, ()))
                say(f"{name} · warm · {warm.hello[key].get('runner') or 'driver'} · cold baseline {duration(cold)}, "
                    f"warm start, baseline and self-check {duration(took)}"
                    + (f" · {fresh} file{'s' if fresh != 1 else ''} only a fresh driver sees" if fresh else ""))
            else:
                say(f"{name} · cold ({warm.cold.get(key) or 'it did not start'})")
                ok = False
    return 0 if ok else 1


# spry's vitest driver, written to `.spry/falsify/driver.mjs` when a runner's `warm` names `{driver}`.
VITEST_DRIVER = r"""// spry's vitest driver (CH-165), written by spry from the tool itself: edit the tool, not this file.
// One long-lived vitest in this folder, driven by spry: one JSON request a line on stdin, each answered
// by one line on stdout, `@@spry@@ ` and a JSON object; every other line is the tests' own output. The
// arguments after the driver are the runner's own flags (`--config vitest.integration.config.ts`),
// read as `vitest run` reads them.
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const PREFIX = '@@spry@@ ';
const POOLS = ['forks', 'threads', 'vmThreads', 'vmForks'];
const INSTRUMENTS = ['.ts', '.tsx', '.js', '.jsx', '.mts', '.cts', '.mjs', '.cjs'];
const cwd = process.cwd();
// a newline first, so test output with none of its own cannot run into a reply
const say = (reply) => process.stdout.write('\n' + PREFIX + JSON.stringify(reply) + '\n');
const real = (f) => { try { return fs.realpathSync(f); } catch { return path.resolve(f); } };
const text = (e) => String((e && (e.message || e.stack)) || e);
process.on('unhandledRejection', (e) => process.stderr.write(`spry driver: ${(e && e.stack) || e}\n`));
let vitest = null;
let profiler = null;          // with `fresh_by_run`: precise coverage of this process, from before vitest starts
const unranSeen = new Map();  // file → lines never run here, as of the last `fresh`
let coverDir = null;          // with `include` (the map): where each `cover` writes its lcov

// The inspector's callback API, as a promise: `node:inspector/promises` is newer than some Node 18s.
async function inspect() {
  const inspector = await import('node:inspector');
  const session = new inspector.Session();
  session.connect();
  const post = (method, params) => new Promise((resolve, reject) =>
    session.post(method, params || {}, (err, result) => (err ? reject(err) : resolve(result))));
  await post('Profiler.enable');
  await post('Profiler.startPreciseCoverage', { callCount: true, detailed: true });
  return post;
}

async function start(msg) {
  if (msg.protocol !== 1) return { refused: `protocol ${msg.protocol}; this driver speaks 1` };
  if (msg.fresh_by_run) {
    try { profiler = await inspect(); } catch { profiler = null; }  // no profiler: every fresh file counts as run
  }
  const req = createRequire(path.join(cwd, 'package.json'));
  let pkgPath;
  try { pkgPath = req.resolve('vitest/package.json'); } catch { return { refused: `vitest is not installed in ${cwd}` }; }
  const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
  const major = Number(String(pkg.version).split('.')[0]);
  if (!(major >= 4)) return { refused: `vitest ${pkg.version}: a warm runner needs 4 or later` };
  let entry;
  try { entry = req.resolve('vitest/node'); } catch { entry = path.join(path.dirname(pkgPath), 'dist', 'node.js'); }
  const api = await import(pathToFileURL(entry).href);
  if (typeof api.createVitest !== 'function' || typeof api.parseCLI !== 'function') {
    return { refused: `vitest ${pkg.version} has no createVitest or parseCLI` };
  }
  const parsed = api.parseCLI(['vitest', 'run', ...process.argv.slice(2)]).options;
  delete parsed['--'];
  delete parsed.color;
  // the map: v8 coverage of the plan's sources, fixed for this driver's life — `include` set later is ignored
  const include = (msg.include || []).filter((f) => INSTRUMENTS.includes(path.extname(f).toLowerCase()));
  let covers = false;
  if (include.length && msg.cover_dir) {
    try { req.resolve('@vitest/coverage-v8/package.json'); covers = true; } catch { /* no map: not installed */ }
  }
  coverDir = covers ? msg.cover_dir : null;
  const options = {
    ...parsed, run: true, watch: false, reporters: [], root: cwd, passWithNoTests: true,
    coverage: covers
      ? { enabled: true, provider: 'v8', reporter: ['lcov'], reportsDirectory: coverDir, reportOnFailure: true,
          allowExternal: true, clean: true, thresholds: {}, include: include.map((f) => path.relative(cwd, f)) }
      : { ...(parsed.coverage || {}), enabled: false },
  };
  // vitest 4 takes the mode first; 5 deprecates that form
  vitest = major >= 5 ? await api.createVitest(options, {}, {}) : await api.createVitest('test', options, {}, {});
  for (const name of ['invalidateFile', 'runTestFiles', 'setGlobalTestNamePattern', 'resetGlobalTestNamePattern']) {
    if (typeof vitest[name] !== 'function') return { refused: `vitest ${pkg.version} has no ${name}` };
  }
  for (const p of projects()) {
    const c = p.config || {};
    const where = p.name ? ` in project ${p.name}` : '';
    if (c.isolate === false) return { refused: `isolate: false${where} — a test file would see the last one's modules` };
    if (c.browser && c.browser.enabled) return { refused: `browser mode${where}` };
    if (c.pool && !POOLS.includes(c.pool)) return { refused: `the ${c.pool} pool${where}` };
  }
  if (typeof vitest.standalone === 'function') await vitest.standalone();
  if (covers && typeof vitest.disableCoverage !== 'function') {
    return { refused: `vitest ${pkg.version} has no disableCoverage` };
  }
  return { hello: 1, runner: `vitest ${pkg.version}`, ops: covers ? ['run', 'fresh', 'cover', 'nocover'] : ['run', 'fresh'],
           instruments: INSTRUMENTS, breaker: null,
           fresh_by_run: Boolean(profiler) };
}

function projects() {
  return vitest.projects && vitest.projects.length ? vitest.projects : [vitest];
}

function servers() {
  const out = new Set();
  for (const p of [vitest, ...projects()]) {
    try { if (p.vite) out.add(p.vite); } catch { /* not created */ }
  }
  return out;
}

// How many modules the driver holds for this file: 0 means invalidating it did nothing.
function matched(file) {
  let n = 0;
  for (const server of servers()) {
    const envs = server.environments ? Object.values(server.environments) : [{ moduleGraph: server.moduleGraph }];
    for (const env of envs) {
      const found = env && env.moduleGraph && env.moduleGraph.getModulesByFile ? env.moduleGraph.getModulesByFile(file) : null;
      n += found ? found.size : 0;
    }
  }
  return n;
}

function summarise(result, files) {
  const wanted = new Set(files);
  const seen = new Set();
  let failed = 0, passed = 0, skipped = 0, moduleErrors = 0, suiteFailures = 0;
  let firstFailure = null, firstError = null;
  // a run's result holds every module the session ran before: only the files sent count
  // a file in two vitest projects has a module for each: every one counts
  const counted = new Set();
  for (const mod of result.testModules || []) {
    const id = real(mod.moduleId);
    const project = mod.project && mod.project.name !== undefined ? mod.project.name : '';
    if (!wanted.has(id) || counted.has(`${project}\0${id}`)) continue;
    counted.add(`${project}\0${id}`);
    seen.add(id);
    if (typeof mod.errors !== 'function') throw new Error('this vitest has no TestModule.errors()');
    let failedHere = 0;
    for (const test of mod.children.allTests()) {
      const state = test.result() ? test.result().state : 'pending';
      if (state === 'failed') {
        failed++;
        failedHere++;
        if (!firstFailure) firstFailure = test.fullName;
      } else if (state === 'passed') passed++;
      else skipped++;
    }
    const errors = mod.errors();
    if (errors.length) {
      moduleErrors++;
      if (!firstError) firstError = text(errors[0]);
    } else if (failedHere === 0 && (mod.state() === 'failed' || [...mod.children.allSuites()].some((s) => s.state() === 'failed'))) {
      suiteFailures++;  // a `beforeAll` that threw: no test failed, yet nothing was proven
      if (!firstError) firstError = `${path.basename(id)}: a suite failed`;
    }
  }
  const unhandled = (result.unhandledErrors || []).length;
  if (unhandled && !firstError) firstError = text(result.unhandledErrors[0]);
  return {
    failed, passed, skipped, ran: failed + passed, reported: seen.size, module_errors: moduleErrors,
    suite_failures: suiteFailures, unhandled, first_failure: firstFailure, first_error: firstError,
  };
}

async function run(msg) {
  const files = (msg.files || []).map(real);
  const counts = {};
  for (const f of msg.invalidate || []) {
    counts[f] = matched(f);
    vitest.invalidateFile(f);
  }
  if (msg.pattern) vitest.setGlobalTestNamePattern(new RegExp(msg.pattern));
  else vitest.resetGlobalTestNamePattern();
  const t0 = Date.now();
  let result;
  try {
    result = await vitest.runTestFiles(files);
  } finally {
    vitest.resetGlobalTestNamePattern();
  }
  return { ...summarise(result, files), matched: counts, ms: Date.now() - t0 };
}

// One test file with coverage, every included file listed — one never loaded with no hits.
async function cover(msg) {
  const file = real(msg.file);
  const t0 = Date.now();
  // `true`: vitest then reports every included file, so a file the test never loads shows 0, not nothing
  const result = await vitest.runTestFiles([file], true);
  const lcov = path.join(coverDir, 'lcov.info');
  return { ...summarise(result, [file]), lcov: fs.existsSync(lcov) ? lcov : null, ms: Date.now() - t0 };
}

// The files a run never loads again: what `globalSetup` loaded in this process, and the config.
function fresh() {
  const out = new Set();
  const add = (f) => {
    if (typeof f === 'string' && path.isAbsolute(f) && !f.includes(`${path.sep}node_modules${path.sep}`)) out.add(real(f.split('?')[0]));
  };
  for (const p of [vitest, ...projects()]) {
    let mods = null;
    try { mods = p.runner && p.runner.evaluatedModules; } catch { /* none */ }
    if (mods && mods.fileToModulesMap) for (const f of mods.fileToModulesMap.keys()) add(f);
    else if (mods && mods.idToModuleMap) for (const m of mods.idToModuleMap.values()) add(m && m.file);
    let config = null;
    try { config = p.vite && p.vite.config; } catch { /* none */ }
    if (config) {
      add(config.configFile);
      for (const f of config.configFileDependencies || []) add(path.resolve(config.root || cwd, f));
    }
  }
  return out;
}

const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
// A source map's mappings, decoded: [generated line, generated column, source, original line], all from 0.
function segments(mappings) {
  const out = [];
  let src = 0, line = 0, col = 0;
  const lines = mappings.split(';');
  for (let g = 0; g < lines.length; g++) {
    let gcol = 0;
    for (const seg of lines[g].split(',')) {
      if (!seg) continue;
      const v = [];
      let value = 0, shift = 0;
      for (const ch of seg) {
        const d = B64.indexOf(ch);
        if (d < 0) return null;
        value += (d & 31) << shift;
        if (d & 32) shift += 5;
        else { v.push(value & 1 ? -(value >>> 1) : value >>> 1); value = 0; shift = 0; }
      }
      gcol += v[0];
      if (v.length >= 4) { src += v[1]; line += v[2]; col += v[3]; out.push([g, gcol, src, line]); }
    }
  }
  return out;
}

// The module's transformed code, as this process's runner evaluated it.
function evaluatedCode(file) {
  for (const p of [vitest, ...projects()]) {
    let nodes = null;
    try { nodes = p.runner && p.runner.evaluatedModules && p.runner.evaluatedModules.fileToModulesMap.get(file); } catch { /* none */ }
    for (const node of nodes || []) if (node && node.meta && typeof node.meta.code === 'string') return node.meta.code;
  }
  return null;
}

// {file: [lines never run in this process]} for each fresh file whose run can be read: a line counts only
// when the source map gives it a place in the evaluated code and every such place has a count of 0.
// Any file left out counts as run, whole.
async function unran(files) {
  const { result } = await profiler('Profiler.takePreciseCoverage');
  await profiler('Profiler.stopPreciseCoverage').catch(() => {});  // once is enough: the rest of the run unmeasured
  const scripts = new Map();
  for (const s of result) {
    if (!s.url.startsWith('file://')) continue;
    let file;
    try { file = real(fileURLToPath(s.url)); } catch { continue; }
    if (files.has(file)) (scripts.get(file) || scripts.set(file, []).get(file)).push(s);
  }
  await profiler('Debugger.enable');
  const out = {};
  try {
    for (const [file, list] of scripts) {
      const code = evaluatedCode(file);
      const inline = code ? [...code.matchAll(/sourceMappingURL=data:application\/json;(?:charset=[^;,]+;)?base64,([A-Za-z0-9+\/=]+)/g)].pop() : null;
      if (!inline) continue;
      let map;
      try {
        map = JSON.parse(Buffer.from(inline[1], 'base64').toString('utf8'));
      } catch { continue; }
      // one source only: a map that merges several cannot say which of them a line is
      const segs = map && typeof map.mappings === 'string' && (map.sources || []).length === 1 ? segments(map.mappings) : null;
      if (!segs) continue;
      const ran = new Set(), placed = new Set();
      for (const script of list) {
        const { scriptSource } = await profiler('Debugger.getScriptSource', { scriptId: script.scriptId });
        const base = scriptSource.indexOf(code.slice(0, Math.min(code.length, 400)));
        if (base < 0) { placed.clear(); ran.clear(); break; }
        const counts = new Int32Array(scriptSource.length).fill(-1);
        const ranges = script.functions.flatMap((f) => f.ranges).sort((a, b) => (b.endOffset - b.startOffset) - (a.endOffset - a.startOffset));
        for (const r of ranges) counts.fill(r.count, r.startOffset, Math.min(r.endOffset, counts.length));
        const starts = [0];
        for (let i = 0; i < code.length; i++) if (code.charCodeAt(i) === 10) starts.push(i + 1);
        for (const [g, gcol, , line] of segs) {
          if (g >= starts.length) continue;
          const offset = base + starts[g] + gcol;
          placed.add(line + 1);
          if (offset >= counts.length || counts[offset] !== 0) ran.add(line + 1);
        }
      }
      const prior = unranSeen.get(file);
      const lines = [...placed].filter((n) => !ran.has(n) && (!prior || prior.has(n)));
      unranSeen.set(file, new Set(lines));
      out[file] = lines.sort((a, b) => a - b);
    }
  } finally {
    await profiler('Debugger.disable').catch(() => {});
  }
  return out;
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
for await (const line of rl) {
  if (!line.trim()) continue;
  let msg;
  try { msg = JSON.parse(line); } catch { say({ error: 'a request that is not JSON' }); continue; }
  if (msg.op === 'quit') break;
  try {
    if (msg.op === 'start') {
      const hello = await start(msg);
      if (hello.refused && vitest) {
        await vitest.close().catch(() => {});
        vitest = null;
      }
      say(hello);
    } else if (!vitest) say({ error: 'not started' });
    else if (msg.op === 'run') say(await run(msg));
    else if (msg.op === 'cover' && coverDir) say(await cover(msg));
    else if (msg.op === 'nocover' && coverDir) {
      await vitest.disableCoverage();
      coverDir = null;
      say({ ok: true });
    }
    else if (msg.op === 'fresh') {
      const files = fresh();
      const reply = profiler ? { fresh: [...files], unran: await unran(files) } : { fresh: [...files] };
      profiler = null;  // measured once, after the warm baseline; a later `fresh` says only the files
      say(reply);
    }
    else say({ error: `unknown op ${msg.op}` });
  } catch (e) {
    say({ error: String((e && e.stack) || e) });
  }
}
if (vitest) await vitest.close().catch(() => {});
say({ bye: true });
process.exit(0);
"""
