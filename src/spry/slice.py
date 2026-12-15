# ---------------------------------------------------------------- publish (slicing.md → Open step 6, Close steps 5 and 8)

PR_URL = re.compile(r"/pull/(\d+)")


def tree_changes(project: Project) -> list:
    """Files changed in this tree since HEAD, untracked ones included, relative to the project root."""
    done = git(project.root, "diff", "--name-only", "--relative", "--no-renames", "HEAD")
    new = git(project.root, "ls-files", "-o", "--exclude-standard")
    return sorted(p for p in set(done.stdout.split("\n") + new.stdout.split("\n")) if p and not p.startswith(".spry/"))


def commit_docs(project: Project, paths: list, message: str, say) -> bool:
    """Commit just these files; True when a commit was made."""
    if not paths:
        return False
    git(project.root, "add", "--", *paths)
    done = git(project.root, "commit", "-q", "-F", "-", "--", *paths, input=message + "\n")
    if done.returncode != 0:
        raise SystemExit(f"`git commit` failed: {last_line(done)}")
    say(f"✓ committed {len(paths)} file{'s' if len(paths) != 1 else ''}: {message.splitlines()[0]}")
    return True


def push_branch(project: Project, branch: str, say) -> None:
    done = git(project.root, "push", "-q", "--force-with-lease", "-u", REMOTE, branch)
    if done.returncode != 0:
        raise SystemExit(f"`git push` of `{branch}` failed: {last_line(done)}")
    say(f"✓ pushed `{branch}`")


def publish(project: Project, slice_id: str, stage: str, owner: str | None = None, say=print, build: bool = False) -> int:
    """The git and GitHub bookkeeping around a slice's pull request, so the agent writes and builds and
    the tool files: `open` (slicing.md → Open step 6), `review` (Close step 5), `ready` (Close step 8).
    Commits only the plan and knowledge under `spry/`; code is the agent's to commit, step by step."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    branch = current_branch(project)
    if not branch or branch not in (branch_of(item), slice_branch(item)):
        raise SystemExit(f"this tree is on `{branch or 'HEAD'}`, not {slice_id}'s branch — "
                         f"`claim {slice_id}` makes it, or `git checkout {branch_of(item) or slice_branch(item)}`")
    main = main_branch(project)
    rel = project.rel(item.doc)
    changed = tree_changes(project)
    docs = [p for p in changed if p == rel or p.startswith("spry/")]
    code = [p for p in changed if p not in docs]
    if code:
        raise SystemExit(f"{len(code)} file{'s' if len(code) != 1 else ''} outside spry/ not committed "
                         f"({', '.join(code[:3])}{', …' if len(code) > 3 else ''}) — publish commits only the plan; "
                         "commit the code first" + (f" (`step {slice_id} --commit`)" if slice_steps(item.text) else ""))

    def refresh_body(pr: str, base: str | None) -> None:
        done = gh_run(project, "pr", "edit", pr, "--body-file", "-", input=pr_body(Project(project.root), slice_id, base))
        if done.returncode != 0:
            raise SystemExit(f"`gh pr edit {pr}` failed: {last_line(done)}")
        say(f"✓ PR #{pr} body from the slice file")

    if stage == "open":
        if item.state not in ("planned", "open"):
            raise SystemExit(f"{slice_id} is {item.state} — only a planned slice opens")
        fields = {"state": "open", "branch": branch}
        if not unset_if_template(item.fm.get("planned_by")):
            fields["planned_by"] = resolve_owner(project, "")
        if owner is not None or build:   # the builder: named, or you when you build next (`slice-open`); else `take` sets it (§27)
            fields["owner"] = resolve_owner(project, owner or "")
        before = item.text
        write(item.doc, set_fields(item.text, fields))
        errors = [str(p) for p in check(Project(project.root)) if p.level == "error"]
        if errors:
            write(item.doc, before)
            say("\n".join("✗ " + e for e in errors))
            say(f"✗ check refuses {slice_id} open — nothing committed; finish the work order")
            return 1
        commit_docs(project, [p for p in tree_changes(project) if p == rel or p.startswith("spry/")],
                    f"docs(slice): {slice_id} work order", say)
        push_branch(project, branch, say)
        pr = str(Project(project.root).items[slice_id].fm.get("pr", "")).lstrip("#")
        if pr.isdigit():
            refresh_body(pr, None)
        else:
            done = gh_run(project, "pr", "create", "--draft", "--base", main, "--head", branch,
                          "--title", f"{slice_id} {item.title}", "--body-file", "-",
                          input=pr_body(Project(project.root), slice_id))
            found = PR_URL.search(done.stdout or "")
            if done.returncode != 0 or not found:
                raise SystemExit(f"`gh pr create` failed: {last_line(done)} — the work order is pushed; "
                                 f"open the draft PR, then `link {slice_id} --pr <n>`")
            pr = found.group(1)
            say(f"✓ draft PR #{pr} opened: {done.stdout.strip()}")
            link_slice(Project(project.root), slice_id, {"pr": pr})
            commit_docs(project, [rel], f"docs(slice): {slice_id} PR #{pr}", say)
            push_branch(project, branch, say)
        claim_touch(project)
        fresh = Project(project.root)
        pace_record_estimate(fresh, slice_id)   # silent: a hint for people, never told to the agent
        built_by = owner_of(fresh.items[slice_id])
        say(f"next: build {slice_id}" + (f" — `step {slice_id}`" if slice_steps(item.text) else "")
            + ("" if built_by else f" — it needs a builder: `/spry:slice-build {slice_id}` takes it"))
        return 0

    pr = str(item.fm.get("pr", "")).lstrip("#")
    if not pr.isdigit():
        raise SystemExit(f"{slice_id} has no `pr:` — `publish {slice_id} open` opens it")
    base = f"{REMOTE}/{main}"
    if stage == "review":
        commit_docs(project, docs, f"docs(slice): {slice_id} close notes", say)
        push_branch(project, branch, say)
        refresh_body(pr, base)
        say(f"next: /spry:review {slice_id} — the PR stays a draft")
        return 0

    # ready
    if item.state not in ("open", "closed"):
        raise SystemExit(f"{slice_id} is {item.state} — only an open slice closes")
    before = item.text
    write(item.doc, set_fields(item.text, {"state": "closed", "closed": closed_on(item) or date.today().isoformat()}))
    if gate(Project(project.root), say=lambda text: say("  " + text)) != 0:
        write(item.doc, before)
        say(f"✗ the gate is red — {slice_id} left open, nothing committed")
        return 1
    commit_docs(project, [p for p in tree_changes(project) if p == rel or p.startswith("spry/")],
                f"docs(slice): {slice_id} close summary\n\nSlice: {slice_id}", say)
    push_branch(project, branch, say)
    # The gate ran with the slice file changed, so it could not post; the commit added only documents.
    post_gate_status(project, 0, {"skipped": "stamp"}, 0, lambda text: say("  " + text))
    refresh_body(pr, base)
    done = gh_run(project, "pr", "ready", pr)
    if done.returncode != 0:
        raise SystemExit(f"`gh pr ready {pr}` failed: {last_line(done)}")
    say(f"✓ PR #{pr} ready for review")
    claim_touch(project)
    return 0


def take(project: Project, slice_id: str, part: str = "build", force: bool = False, owner: str = "",
         say=print) -> int:
    """Hold a slice's next stage (§27): `build` sets `owner:`, `close` sets `closed_by:` when the closer is
    not the builder. Brings the branch up to the remote's first, then commits the slice file alone and
    pushes — the push is the claim, read by every backlog. A stage someone else holds is refused (exit 1)
    unless `force`: taking over is the person's call, asked by the skill. Who takes it is `owner` (a
    member's name or login) or, empty, the person git says is at this clone. 0 when nothing needed doing."""
    if part not in ("build", "close"):
        raise SystemExit("take --for build or close")
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    branch = current_branch(project)
    if not branch or branch not in (branch_of(item), slice_branch(item)):
        raise SystemExit(f"this tree is on `{branch or 'HEAD'}`, not {slice_id}'s branch — `git switch "
                         f"{branch_of(item) or slice_branch(item)}` first")
    if git(project.root, "fetch", "-q", REMOTE, branch).returncode == 0:
        theirs = f"{REMOTE}/{branch}"
        if git(project.root, "merge-base", "--is-ancestor", theirs, "HEAD").returncode != 0:
            if git(project.root, "merge", "-q", "--ff-only", theirs).returncode != 0:
                raise SystemExit(f"`{branch}` and `{theirs}` have both moved — bring them together first; nothing taken")
            say(f"✓ brought `{branch}` up to `{theirs}`")
            project = Project(project.root)
            item = project.items[slice_id]
    if item.state != "open" or "## Work order" not in item.text:
        raise SystemExit(f"{slice_id} is {item.state} with no published work order — `/spry:slice-plan {slice_id}` first")
    me = resolve_owner(project, owner)
    builder, closer = owner_of(item), unset_if_template(item.fm.get("closed_by"))
    if part == "close" and not builder:
        raise SystemExit(f"nobody has taken {slice_id} to build — `take {slice_id}` first; nothing taken")
    # Closing another's build is the handover, not a takeover: only a closer already named holds the close.
    held = builder if part == "build" else closer
    if held.lower() == me.lower() or (part == "close" and not closer and builder.lower() == me.lower()):
        say(f"✓ {slice_id} is yours to {part} — nothing to take")
        return 0
    if held and not force:
        say(f"✗ {slice_id} is being {'built' if part == 'build' else 'closed'} by {held} — taking it over is the "
            f"person's call: ask, then `take {slice_id} --for {part} --force`")
        return 1
    rel = project.rel(item.doc)
    if rel in tree_changes(project):
        raise SystemExit(f"{rel} has uncommitted changes — commit them first; nothing taken")
    fields = ({"owner": me} if part == "build"
              else {"closed_by": "" if me.lower() == builder.lower() else me})   # the builder closing needs no closed_by
    write(item.doc, set_fields(item.text, fields))
    took = ("closing " if part == "close" else "") + (f"taken over from {held} by {me}" if held else f"taken by {me}")
    commit_docs(project, [rel], f"docs(slice): {slice_id} {took}", say)
    done = git(project.root, "push", "-q", "-u", REMOTE, branch)
    if done.returncode != 0:
        git(project.root, "reset", "-q", "--soft", "HEAD^")
        git(project.root, "restore", "-q", "--staged", "--worktree", "--", rel)
        raise SystemExit(f"`git push` of `{branch}` was refused: {last_line(done)} — someone pushed first; "
                         f"`take {slice_id}` again reads what they did. Nothing taken")
    say(f"✓ pushed `{branch}` — {slice_id} is {me}'s to {part}")
    claim_touch(project)
    return 0


# ---------------------------------------------------------------- run (§26): a slice across fresh sessions

RUN_ENV = "SPRY_RUN"   # set for every session `run` starts; the merge hook and `merge-finish` refuse under it
RUN_NO_MERGE = "this session was started by `spry.py run`, with nobody at the keyboard: the merge is the person's — they run /spry:merge"
RUN_DEFAULTS = defaults("run", "command", "args", "models", "review", "timeout", "max_sessions")
RUN_SKILL = {"plan": "slice-plan", "build": "slice-build", "close": "slice-close"}
RUN_ASKS = re.compile(r"^\W*(ASK|BLOCKED)\W*$", re.M)
RUN_NOTE = ("This session was started by `spry.py run`: nobody is at the keyboard, and each skill runs in a session of "
            "its own. Where the procedure has you ask the person or wait for an answer, end your reply with that ASK "
            "and stop — never answer it yourself, and never take the recommended option for them. Where it says "
            "`[Run] /clear` and then a skill, just stop: the runner starts that skill in a fresh session. Never "
            "merge: the merge is the person's.")
RUN_REVIEW = {"b": "post the findings and fix every Blocker and Should as found", "c": "post the findings only",
              "d": "neither post nor fix"}


def run_config(project: Project) -> dict:
    given = project.config.get("run")
    conf = {**RUN_DEFAULTS, "models": {}}
    if isinstance(given, dict):
        for key in ("command", "args"):
            if isinstance(given.get(key), list) and all(isinstance(v, str) for v in given[key]) and (given[key] or key == "args"):
                conf[key] = list(given[key])
        if isinstance(given.get("models"), dict):
            conf["models"] = {k: v for k, v in given["models"].items() if k in RUN_SKILL and isinstance(v, str) and v}
        if given.get("review") in ("ask", *RUN_REVIEW):
            conf["review"] = given["review"]
        for key in ("timeout", "max_sessions"):
            if isinstance(given.get(key), int) and not isinstance(given.get(key), bool) and given[key] > 0:
                conf[key] = given[key]
    return conf


def run_phase(project: Project, item: Item) -> tuple:
    """(the phase a slice is in — `plan`, `build`, `close`, or None once it is closed — and how far it
    has got), read from the slice file and the branch's commits, never from what a session said."""
    if item.state in ("closed", "dropped"):
        return None, item.state
    if item.state == "planned" or "## Work order" not in item.text or not str(item.fm.get("pr", "")).isdigit():
        return "plan", item.state
    steps = [s for s in slice_steps(item.text) if s["n"]]
    if not steps:
        raise PlanError(f"{item.id} has no `### Steps` — a work order written before slices had steps: run its skills by hand")
    head = step_head(project, item, None)
    if head is None:
        raise PlanError(f"cannot find {item.id}'s branch here or on {REMOTE} — `git fetch {REMOTE}`")
    done = len(step_state(project, item, step_base(project), head)["done"])
    if done < len(steps):
        return "build", f"{done} of {len(steps)} steps"
    review = "reviewed" if close_review(item.text) else "not reviewed"
    return "close", f"{review}, {len(falsify_table(item))} falsify rows"


def run_session(project: Project, conf: dict, phase: str, prompt: str, resume: str | None = None) -> dict:
    """One headless session, start to end: {reply, session, denied, turns, seconds, error}."""
    note = RUN_NOTE
    if phase == "close" and conf["review"] in RUN_REVIEW:
        note += (f" The review's Ask 1 is answered in advance, in `run.review`: {conf['review']} — "
                 f"{RUN_REVIEW[conf['review']]}; stop before the merge. Do not stop for Ask 1. Every other ask still stops.")
    command = conf["command"] + ["-p", prompt, "--output-format", "json", "--append-system-prompt", note]
    if resume:
        command += ["--resume", resume]
    if conf["models"].get(phase):
        command += ["--model", conf["models"][phase]]
    command += conf["args"]
    started = time.time()
    try:
        done = subprocess.run(command, cwd=project.root, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=conf["timeout"] * 60, env={**os.environ, RUN_ENV: "1"})
    except FileNotFoundError:
        return {"error": f"`{conf['command'][0]}` is not on the PATH — `run.command` names the agent's command"}
    except subprocess.TimeoutExpired:
        return {"error": f"the session ran past `run.timeout` ({conf['timeout']} min) and was stopped"}
    out = {"seconds": time.time() - started}
    try:
        result = json.loads(done.stdout.strip().split("\n")[-1])
    except (ValueError, IndexError):
        return {**out, "error": f"the agent's command gave no JSON result (exit {done.returncode}): "
                                + (done.stderr.strip() or done.stdout.strip())[-400:]}
    if not isinstance(result, dict):
        return {**out, "error": "the agent's command gave no JSON result"}
    denied = [str((d.get("tool_input") or {}).get("command") or d.get("tool_name") or "?")
              for d in result.get("permission_denials") or [] if isinstance(d, dict)]
    return {**out, "reply": str(result.get("result") or "").strip(), "session": result.get("session_id"),
            "denied": denied, "turns": result.get("num_turns"),
            "error": "the session ended in an error" if result.get("is_error") else None}


def run_slice(project: Project, slice_id: str, answer: str | None = None, dry_run: bool = False, say=print) -> int:
    """`spry.py run SL-n`: plan, build and close, each in a session of its own, until the slice is
    closed or a session needs the person. 0 closed and ready for /spry:merge · 3 stopped for the
    person · 1 it could not go on."""
    conf = run_config(project)
    kept = os.path.join(project.root, ".spry", "run", f"{slice_id}.json")
    try:
        last = json.loads(read(kept))
    except (OSError, ValueError):
        last = {}

    def stop(code: int, why: str, session: dict | None = None) -> int:
        say(f"! {why}")
        if session and session.get("reply"):
            say("\n" + session["reply"] + "\n")
        if session and session.get("session"):
            say(f"answer it: spry.py run {slice_id} --answer \"<your answer>\" · or talk it through: "
                f"{conf['command'][0]} --resume {session['session']} · or start the phase afresh: spry.py run {slice_id}")
        return code

    before = None
    for count in range(conf["max_sessions"]):
        fresh = Project(project.root)
        item = fresh.items.get(slice_id)
        if item is None or item.type != "slice":
            raise SystemExit(f"no slice {slice_id}")
        try:
            phase, progress = run_phase(fresh, item)
        except PlanError as e:
            return stop(1, str(e))
        if phase is None:
            if item.state == "dropped":
                return stop(1, f"{slice_id} is dropped")
            say(f"✓ {slice_id} is closed and its pull request is ready — the merge is yours: /spry:merge {slice_id}")
            return 0
        resume = last.get("session") if answer and count == 0 else None
        if answer and count == 0 and not resume:
            return stop(1, f"no session of {slice_id} is waiting for an answer — `spry.py run {slice_id}` starts the {phase}")
        prompt = answer if resume else f"/spry:{RUN_SKILL[phase]} {slice_id}"
        if dry_run:
            say(f"{slice_id} · next: {phase} ({progress}) · " + shlex.join(conf["command"] + ["-p", prompt] + conf["args"]))
            return 0
        if before == (phase, progress):
            return stop(3, f"the {phase} session ended with {slice_id} where it was ({progress}) and no question", last)
        before = (phase, progress)
        say(f"→ {phase} · {'the answer, to the session that asked' if resume else prompt + ' · a fresh session'} · {progress}")
        session = run_session(fresh, conf, phase, prompt, resume)
        last = {"phase": phase, "session": session.get("session"), "at": time.time()}
        os.makedirs(native(os.path.dirname(kept)), exist_ok=True)
        write(kept, json.dumps(last) + "\n")
        pace_log(fresh, "run", session.get("seconds") or 0, slice=slice_id, phase=phase, turns=session.get("turns"))
        took = f"{pace_time(session.get('seconds') or 0)}" + (f", {session['turns']} turns" if session.get("turns") else "")
        if session.get("error") and not session.get("reply"):
            return stop(1, f"{phase}: {session['error']}")
        if session.get("denied"):
            say(f"✗ {phase} · {took}")
            return stop(3, f"the session was refused {len(session['denied'])} call{'s' if len(session['denied']) != 1 else ''} it "
                           f"had no permission for — the first: `{session['denied'][0][:160]}`. Allow what a slice needs in "
                           "`.claude/settings.json`, or in `run.args` (`--allowedTools`, `--permission-mode`)", session)
        if RUN_ASKS.search(session["reply"]):
            say(f"? {phase} · {took}")
            return stop(3, f"the {phase} session needs you", session)
        say(f"✓ {phase} session · {took}")
    return stop(3, f"{conf['max_sessions']} sessions (`run.max_sessions`) and {slice_id} is not closed", last)


# ---------------------------------------------------------------- steps (§15 *Steps mode*)

STEP_HEAD = re.compile(r"^Step\s+(\d+)\s*(?:·|—|–|-|:)\s*(\S.*)$")
STEP_COVERS = re.compile(r"^\s*(?:-\s*)?Covers:\s*(.*)$", re.I)
STEP_DEFAULTS = defaults("slices.steps", "max", "max_lines", "step_lines")
# Only `fixup!`: a `squash!` fold keeps its own message after the step's, so `Step:` is no longer
# the last paragraph and git stops reading it as a trailer.
FIXUP_SUBJECT = ("fixup! ",)


def steps_config(project: Project) -> dict:
    """`slices.steps`, each value an integer, over the defaults. `max` is at least 1; a line cap of 0
    is off — `max_lines` for the whole slice, `step_lines` (off by default) for each step's commit."""
    slices = project.config.get("slices") or {}
    given = slices.get("steps")
    # A config from before CH-88 that still says `mode: split` keeps one change a slice until it is migrated.
    defaults = {**STEP_DEFAULTS, "max": 1} if slices.get("mode", "steps") != "steps" else dict(STEP_DEFAULTS)
    if not isinstance(given, dict):
        return defaults
    return {**defaults, **{k: v for k, v in given.items() if k in STEP_DEFAULTS and isinstance(v, int)
                                and not isinstance(v, bool) and v >= (1 if k == "max" else 0)}}


def step_tests_on(project: Project) -> bool:
    given = (project.config.get("slices") or {}).get("steps")
    return isinstance(given, dict) and given.get("tests") is True


def step_tests(project: Project, paths: list) -> tuple:
    """([test files `step --commit` runs], [ones left to the gate]) — with `slices.steps.tests` on, the
    test files the step added or changed, less `slices.steps.tests_skip` (the ones that need the stack).
    A file no falsify runner takes is left to the gate, and named. ([], []) with the switch off."""
    if not step_tests_on(project):
        return [], []
    skip = project.config["slices"]["steps"].get("tests_skip") or []
    skip = [glob_regex(str(g)) for g in (skip if isinstance(skip, list) else [skip])]
    tests = project._test_globs()
    wanted = [p for p in paths if any(g.match(p) for g in tests) and not any(g.match(p) for g in skip)
              and os.path.isfile(native(os.path.join(project.root, p)))]
    if not wanted:
        return [], []
    table = runners(project)
    files = [p for p in wanted if any(glob_regex(g).match(p) for r in table for g in r.get("match", ["**"]))]
    return files, [p for p in wanted if p not in files]


def step_related_on(project: Project) -> bool:
    given = ((project.config.get("slices") or {}).get("steps") or {}).get("related")
    return isinstance(given, str) and "{files}" in given and not PLACEHOLDER.search(given)


def step_related(project: Project, paths: list) -> tuple:
    """(command, [source files]) — `slices.steps.related` run on the step's changed source files: what
    the project's runner finds of the existing tests that import them (`vitest related`, `jest
    --findRelatedTests`). A test elsewhere that still asserts the old value goes red here, at the
    step, not at the full gate. (None, []) when it is not set, or the step changed no source file."""
    if not step_related_on(project):
        return None, []
    given = project.config["slices"]["steps"]["related"]
    tests, generated = project._test_globs(), generated_globs(project)
    files = [p for p in paths if not any(g.match(p) for g in tests) and not any(g.match(p) for g in generated)
             and not documents_only(project, [p]) and os.path.isfile(native(os.path.join(project.root, p)))]
    if not files:
        return None, []
    return given.replace("{files}", " ".join(shell_quote(f) for f in files)), files


def fast_fixes(project: Project) -> dict:
    """{check name: command} — the `checks.fast` entries that carry a `fix`: the same tool in write
    mode, as a formatter has. A `fix` still in `<…>` is not set."""
    entries = (project.config.get("checks") or {}).get("fast") or []
    out = {}
    for (name, _command, _key), entry in zip(named_commands(entries, "checks.fast"), entries):
        fix = str(entry.get("fix") or "").strip() if isinstance(entry, dict) else ""
        if fix and not re.search(r"<[a-z][a-z ,/-]*>", fix):
            out[name] = fix
    return out


def step_paths(project: Project) -> list:
    """Every file the working tree changed or added since HEAD — what a step's commit takes."""
    tracked = git(project.root, "diff", "--relative", "--name-only", "--no-renames", "HEAD", "--", ".")
    untracked = git(project.root, "ls-files", "-o", "--exclude-standard", "--", ".")
    return sorted(set(filter(None, (tracked.stdout + "\n" + untracked.stdout).split("\n"))))


def file_digest(path: str) -> str | None:
    try:
        with open(native(path), "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()
    except OSError:
        return None


def step_fix(project: Project, paths: list, said: list, say) -> bool:
    """A step's fast gate went red (`said` is what it printed). When every red check carries a `fix`
    (`checks.fast`), run each on the step's files and name the files it changed. True when one did,
    so the checks are worth running again; a check without a `fix` — lint, types — stops it as before."""
    red = [m.group(1) for m in (re.match(r"✗ (.+) · [\d.]+s$", line) for line in said) if m]
    if not red and any(line.startswith("– not run again") for line in said):
        red = [n for n, _c in red_steps(gate_failure(project) or {})]   # the same code, the same red
    fixes = fast_fixes(project)
    if not red or any(name not in fixes for name in red):
        return False
    here = [p for p in paths if os.path.isfile(native(os.path.join(project.root, p)))]
    before = {p: file_digest(os.path.join(project.root, p)) for p in paths}
    started = time.time()
    try:
        for name in red:
            if "{files}" in fixes[name] and not here:
                continue
            command = fixes[name].replace("{files}", " ".join(shell_quote(p) for p in here))
            at = time.time()
            done = subprocess.run(**shell(command), cwd=project.root, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
            if done.returncode != 0:
                say(f"✗ {name}, fix · {time.time() - at:.1f}s — {command}")
                say("\n".join("  " + line for line in (done.stdout + done.stderr).rstrip().split("\n")[-10:]))
                return False
    except PlanError as e:
        say(f"– `{', '.join(red)}` not fixed: {e}")
        return False
    changed = [p for p in step_paths(project) if before.get(p) != file_digest(os.path.join(project.root, p))]
    pace_log(project, "fix", time.time() - started, checks=red, files=len(changed))
    if not changed:
        say(f"– the `fix` of {', '.join(red)} changed no file, so the red stands")
        return False
    say(f"– {', '.join(red)} fixed by its `fix` command — files changed: {', '.join(changed)}; the checks run again")
    return True


def step_fix_first(project: Project, paths: list, say) -> None:
    """Before a step's checks: run every `fix` in `checks.fast` on the step's files, so a fault the
    tool can mend never turns a check red, and the checks run once. Says which files changed; a
    `fix` that fails is said and left to its check."""
    fixes = fast_fixes(project)
    here = [p for p in paths if os.path.isfile(native(os.path.join(project.root, p)))]
    if not fixes or not here:
        return
    before = {p: file_digest(os.path.join(project.root, p)) for p in here}
    started, ran = time.time(), []
    for name, fix in fixes.items():
        command = fix.replace("{files}", " ".join(shell_quote(p) for p in here))
        at = time.time()
        done = subprocess.run(**shell(command), cwd=project.root, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        if done.returncode != 0:
            say(f"✗ {name}, fix · {time.time() - at:.1f}s — {command}")
            say("\n".join("  " + line for line in (done.stdout + done.stderr).rstrip().split("\n")[-10:]))
            continue
        ran.append(name)
    changed = [p for p in here if before[p] != file_digest(os.path.join(project.root, p))]
    if ran:
        pace_log(project, "fix", time.time() - started, checks=ran, files=len(changed), first=True)
    if changed:
        say(f"– {', '.join(ran)}: the `fix` ran before the checks — files changed: {', '.join(changed)}")


def slice_steps(text: str) -> list:
    """[{n, title, covers, plan, line}] — each `#### Step <k> · <title>` under the work order's
    `### Steps`; [] for a slice without one, which is one step. `n` is None for a heading that is not
    a step's; `covers` is None without a `Covers:` line, else the criteria it names (none for `—`)."""
    lines, heads = text.split("\n"), sections(text)
    found = next(((at, end) for level, title, at, end in heads if level == 3 and title.lower() == "steps"), None)
    if not found:
        return []
    out = []
    for level, title, at, end in heads:
        if level != 4 or not found[0] < at < found[1]:
            continue
        m = STEP_HEAD.match(title)
        step = {"n": int(m.group(1)) if m else None, "title": m.group(2).strip() if m else title,
                "covers": None, "plan": [], "line": at + 1}
        for i in range(at + 1, min(end, found[1])):
            covers = STEP_COVERS.match(lines[i])
            if covers and step["covers"] is None:
                step["covers"] = re.findall(r"\bAC-\d+\b", covers.group(1))
            elif lines[i].strip() and not lines[i].strip().startswith("<!--"):
                step["plan"].append(lines[i].rstrip())
        out.append(step)
    return out


def step_plan_problems(project: Project, item: Item, steps: list) -> list:
    """[(line, message)] — what `check` refuses in a slice's `### Steps`."""
    if not steps:
        return []
    out, limit = [], steps_config(project)["max"]
    for s in steps:
        if s["n"] is None:
            out.append((s["line"], f"`#### {s['title']}` under `### Steps` is not `#### Step <k> · <title>`"))
    numbers = [s["n"] for s in steps if s["n"] is not None]
    if numbers and numbers != list(range(1, len(numbers) + 1)):
        out.append((steps[0]["line"], "steps are numbered 1, 2, 3 … in order — found " + ", ".join(map(str, numbers))))
    if len(steps) > limit:
        out.append((steps[0]["line"], f"{len(steps)} steps, over `slices.steps.max` ({limit}) — /spry:slice "
                                      f"splits the story into more slices"))
    if item.state not in ("open", "closed"):
        return out
    for s in steps:
        if s["covers"] is None:
            out.append((s["line"], f"step {s['n'] or '?'} has no `Covers:` line — the criteria it covers, or `—` "
                                   f"for a step that only prepares"))
    covers = item.fm.get("covers") if isinstance(item.fm.get("covers"), list) else []
    for s in steps:
        for ac in s["covers"] or []:
            if ac not in covers:
                out.append((s["line"], f"step {s['n'] or '?'} covers {ac}, which the slice's `covers` does not list"))
    if all(s["covers"] is not None for s in steps):
        named = {ac for s in steps for ac in s["covers"]}
        for ac in covers:
            if ac not in named:
                out.append((steps[0]["line"], f"the slice covers {ac}, but no step does"))
    return out


def step_base(project: Project, base: str | None = None) -> str:
    if base:
        return base
    remote = f"{REMOTE}/{main_branch(project)}"
    found = git(project.root, "rev-parse", "--verify", "--quiet", f"{remote}^{{commit}}").returncode == 0
    return remote if found else main_branch(project)


def step_commits(project: Project, item: Item, base: str, head: str = "HEAD") -> list:
    """[{sha, subject, kind, step}] — the branch's own commits since it left `base`, oldest first;
    commits merged in from the main branch left out. `kind`: `step` (its `Step:` trailer names this
    slice), `fixup` (`fixup!` and the like, folded in before the gate), `docs` (only `checks.docs`
    changed) or `stray` (code without a trailer)."""
    fork = git(project.root, "merge-base", base, head).stdout.strip() or base
    span = ("--first-parent", "--no-merges", "--reverse", f"{fork}..{head}")
    log = git(project.root, "log", *span, "--format=%H%x1f%s%x1f%(trailers:key=Step,valueonly,separator=%x1d)%x1e")
    names = git(project.root, "log", *span, "--format=%x1e%H", "--name-only", "--no-renames", "--relative")
    if log.returncode != 0 or names.returncode != 0:
        raise PlanError(f"cannot read the branch's commits since {base}: {last_line(log) or last_line(names)}")
    paths = {}
    for chunk in names.stdout.split("\x1e"):
        head, _, rest = chunk.strip("\n").partition("\n")
        if head:
            paths[head.strip()] = [p for p in rest.split("\n") if p.strip()]
    out = []
    for record in log.stdout.split("\x1e"):
        if not record.strip():
            continue
        sha, subject, trailer = (record.strip("\n").split("\x1f") + ["", ""])[:3]
        step, kind = None, "stray"
        marks = [t.strip() for t in trailer.split("\x1d") if t.strip()]
        ours = [m for m in marks if m.partition("/")[0] == item.id and m.partition("/")[2].isdigit()]
        if subject.startswith(FIXUP_SUBJECT):
            kind = "fixup"
        elif ours:
            kind, step = "step", int(ours[0].partition("/")[2])
        elif documents_only(project, paths.get(sha, [])):
            kind = "docs"
        out.append({"sha": sha, "subject": subject, "kind": kind, "step": step})
    return out


def step_state(project: Project, item: Item, base: str, head: str = "HEAD") -> dict:
    """The steps of a slice against its commits: what is done, what comes next, what is wrong."""
    steps = [s for s in slice_steps(item.text) if s["n"]]
    commits = step_commits(project, item, base, head)
    done = [c for c in commits if c["kind"] == "step"]
    wrong, seen = [], {}
    for c in done:
        if c["step"] in seen:
            wrong.append(f"step {c['step']} committed twice ({seen[c['step']][:7]}, {c['sha'][:7]}) — one commit "
                         f"per step: fold the second into the first")
        seen.setdefault(c["step"], c["sha"])
    numbers = [c["step"] for c in done]
    if not wrong and numbers != list(range(1, len(numbers) + 1)):
        wrong.append("steps committed out of order: " + ", ".join(map(str, numbers)) + " — each step after the one before")
    for c in done:
        if c["step"] > len(steps):
            wrong.append(f"{c['sha'][:7]} says step {c['step']}, but the work order has {len(steps)}")
    stray = [c for c in commits if c["kind"] == "stray"]
    for c in stray:
        wrong.append(f"{c['sha'][:7]} \"{c['subject']}\" changes code without a `Step:` trailer — fold it into its "
                     f"step's commit; `spry.py step {item.id} --commit` makes each step's commit")
    return {"steps": steps, "commits": commits, "done": done, "wrong": wrong,
            "fixups": [c for c in commits if c["kind"] == "fixup"],
            "next": len(numbers) + 1 if numbers == list(range(1, len(numbers) + 1)) else None}


def generated_list(project: Project) -> list:
    """`checks.generated`: files a command writes — a client, a schema dump, a lock file. Their lines
    are counted apart, so a size reads as what a person wrote, and a reviewer's diff leaves them out."""
    given = (project.config.get("checks") or {}).get("generated") or []
    if not isinstance(given, list) or not all(isinstance(g, str) for g in given):
        raise SystemExit("spry.config.json: checks.generated is a list of globs")
    return given


def generated_globs(project: Project) -> list:
    return [glob_regex(g) for g in generated_list(project)]


def generated_pathspec(project: Project) -> list:
    """The pathspec that leaves `checks.generated` out of a `git diff` — a reviewer reads what a person
    wrote; a generated file's own `--check` proves it matches its source. Empty with none set. Git's
    `glob` magic reads `*`, `**/` and `?` as spry does."""
    given = generated_list(project)
    return ["--", ":/", *(f":(exclude,glob){g}" for g in given)] if given else []


def generated_left_out(project: Project, span: str) -> str | None:
    """The line under a reviewer's diff that names what it left out, or None when nothing was."""
    if not generated_list(project):
        return None
    done = git(project.root, "diff", "--numstat", "--no-renames", "--relative", span)
    generated = generated_globs(project)
    files = lines = 0
    for row in (done.stdout if done.returncode == 0 else "").split("\n"):
        parts = row.split("\t")
        if len(parts) == 3 and any(g.match(parts[2]) for g in generated):
            files += 1
            lines += int(parts[0]) + int(parts[1]) if parts[0].isdigit() and parts[1].isdigit() else 0
    if not files:
        return None
    return (f"generated (`checks.generated`), left out of the diff: {files} file{'s' if files != 1 else ''}, "
            f"{lines} lines — `git diff {span} -- <path>` reads one")


def numstat_lines(text: str, generated: list, skip=None) -> tuple:
    """(lines changed, of generated files) from `git --numstat` output; `skip(path)` leaves a file out."""
    lines = made = 0
    for row in text.split("\n"):
        parts = row.split("\t")
        if len(parts) != 3 or not (parts[0].isdigit() and parts[1].isdigit()):
            continue
        if any(g.match(parts[2]) for g in generated):
            made += int(parts[0]) + int(parts[1])
        elif not (skip and skip(parts[2])):
            lines += int(parts[0]) + int(parts[1])
    return lines, made


def code_lines(project: Project, base: str) -> tuple:
    """(lines, generated lines) added and removed since the branch left `base`: `lines` outside
    `tests.match`, `checks.docs` and `checks.generated`, `generated` in the files `checks.generated`
    names. Tests are not code here: a cap on them would push against writing them."""
    return span_lines(project, f"{fork_point(project, base)}..HEAD")


def span_lines(project: Project, span: str) -> tuple:
    """`code_lines` for any diff span: a branch, or one step's commit (`<sha>^..<sha>`)."""
    done = git(project.root, "diff", "--numstat", "--no-renames", "--relative", span)
    tests = project._test_globs()
    return numstat_lines(done.stdout if done.returncode == 0 else "", generated_globs(project),
                         lambda path: any(g.match(path) for g in tests) or documents_only(project, [path]))


def uncounted(made: int) -> str:
    """What a size leaves out, said beside it: tests always, and the generated lines when there are any."""
    return f" (tests and {made} generated lines not counted)" if made else " (tests not counted)"


def step_size_line(project: Project, k: int, sha: str) -> str | None:
    """The warning for one step's commit over `slices.steps.step_lines`; None under it, or with it off."""
    limit = steps_config(project)["step_lines"]
    if not limit:
        return None
    lines, made = span_lines(project, f"{sha}^..{sha}")
    if lines <= limit:
        return None
    return f"step {k}: {lines} lines of code changed{uncounted(made)}, over `slices.steps.step_lines` ({limit})"


def step_merge_lines(project: Project, item: Item, base: str) -> list:
    """`merge-check`'s lines for a slice built in steps: every step one commit, in order, nothing
    left to fold in, and the size a person accepts when it is over the cap."""
    try:
        state = step_state(project, item, base)
    except PlanError as e:
        return [("block", f"steps: {e}")]
    out = [("block", "steps: " + w) for w in state["wrong"]]
    have = {c["step"] for c in state["done"]}
    missing = [s for s in state["steps"] if s["n"] not in have]
    for s in missing:
        out.append(("block", f"steps: step {s['n']} \"{s['title']}\" has no commit — `spry.py step {item.id} --commit`"))
    if state["fixups"]:
        out.append(("block", f"steps: {len(state['fixups'])} fixup commit{'s' if len(state['fixups']) != 1 else ''} "
                             f"not folded in — `spry.py step {item.id} --squash`, then the gate"))
    if not out:
        out.append(("ok", f"steps: all {len(state['steps'])} committed, one commit each, in order"))
    for c in state["done"]:
        over = step_size_line(project, c["step"], c["sha"])
        if over:
            out.append(("warn", f"steps: {over} — a person accepts the size at the merge, or the step is split"))
    (lines, made), limit = code_lines(project, base), steps_config(project)["max_lines"]
    aside = uncounted(made)
    if limit and lines > limit:
        out.append(("warn", f"steps: {lines} lines of code changed{aside}, over `slices.steps.max_lines` ({limit}) — a "
                            f"person accepts the size at the merge, or it is split"))
    elif made:
        out.append(("ok", f"steps: {lines} lines of code changed{aside}"))
    return out


def step_slice_here(project: Project) -> Item | None:
    """The slice this branch builds, when it is built in steps."""
    branch = current_branch(project)
    if not branch or branch in ("HEAD", main_branch(project)):
        return None
    found = [s for s in project.of_type("slice") if branch in (branch_of(s), slice_branch(s))]
    return found[0] if len(found) == 1 and slice_steps(found[0].text) else None


def step_warnings(project: Project, base: str) -> None:
    """`check --base`: a code commit without a trailer, or steps out of order, on a steps branch."""
    item = step_slice_here(project)
    if item is None:
        return
    try:
        state = step_state(project, item, base)
    except PlanError:
        return
    for w in state["wrong"]:
        project.problem(item.doc, 1, "steps: " + w, "warning")


def step_ranges(project: Project, item: Item, base: str, head: str = "HEAD") -> list:
    """[(step, sha, title, covers)] for each step committed, for a review one step at a time."""
    state = step_state(project, item, base, head)
    by_n = {s["n"]: s for s in state["steps"]}
    return [(c["step"], c["sha"], by_n.get(c["step"], {}).get("title", "?"), by_n.get(c["step"], {}).get("covers") or [])
            for c in state["done"]]


def one_reviewer_steps(project: Project) -> int:
    """`slices.steps.one_reviewer`: up to this many steps, one reviewer reads a slice's whole diff (CH-192)."""
    value = ((project.config.get("slices") or {}).get("steps") or {}).get("one_reviewer", 3)
    return value if type(value) is int and value >= 1 else 1


def step_head(project: Project, item: Item, head: str | None) -> str | None:
    """Where the slice's commits are: `head` as given; HEAD on the slice's branch; else the branch on
    the remote — a reviewer never checks the branch out. None when it cannot be found."""
    if head:
        return head
    if current_branch(project) in (branch_of(item), slice_branch(item)):
        return "HEAD"
    for name in (branch_of(item), slice_branch(item)):
        ref = f"{REMOTE}/{name}"
        if name and git(project.root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").returncode == 0:
            return ref
    return None


def step_command(project: Project, slice_id: str, base: str | None, commit: bool, ranges: bool,
                 squash: bool, say=print, head: str | None = None) -> int:
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    on_branch = current_branch(project) in (branch_of(item), slice_branch(item))
    if ranges:
        head = step_head(project, item, head)
        if head is None:
            say(f"cannot find {item.id}'s branch here or on {REMOTE} — `git fetch {REMOTE}`, or pass --head <ref>")
            return 1
        if head != "HEAD":  # the slice as the branch has it: the work order there may differ from this tree's
            there = git(project.root, "show", f"{head}:./{project.rel(item.doc)}")
            if there.returncode == 0:
                item = replace(item, text=there.stdout)
    elif head:
        say("--head goes with --ranges; --commit and --squash work on the slice's branch, checked out")
        return 1
    elif (commit or squash) and not on_branch:
        say(f"this is not {item.id}'s branch (`{slice_branch(item)}`)")
        return 1
    head = head or "HEAD"
    if not slice_steps(item.text):
        say(f"{item.id} has no `### Steps` — a work order written before slices had steps: it is one step, committed by hand "
            "and read by one reviewer")
        return 1
    base = step_base(project, base)
    try:
        state = step_state(project, item, base, head)
    except PlanError as e:
        say(str(e))
        return 2
    total = len(state["steps"])
    if ranges:
        fork = git(project.root, "merge-base", base, head).stdout.strip() or base
        tip = git(project.root, "rev-parse", "--short=12", head).stdout.strip() or head
        # Each range leaves `checks.generated` out, as `brief --diff` does; the last line says what.
        spec = "".join(" " + shlex.quote(a) if a != "--" else " --" for a in generated_pathspec(project))
        left = generated_left_out(project, f"{fork[:12]}..{tip}")
        if total == 1 and state["done"]:
            say(f"one step · one reviewer reads the whole diff · git diff {fork[:12]} {tip}{spec} · {state['steps'][0]['title']}")
            if left:
                say(left)
            return 0
        lit = light(project, item, base, head)
        if lit is not None and lit[0]:
            say(f"light · one reviewer reads the whole diff · git diff {fork[:12]} {tip}{spec} · {lit[1]}")
            if left:
                say(left)
            return 0
        up_to = one_reviewer_steps(project)
        if total <= up_to:  # CH-192: steps this few, one reader sees each seam with both sides
            say(f"{total} steps · one reviewer reads the whole diff (up to {up_to}: `slices.steps.one_reviewer`) · "
                f"git diff {fork[:12]} {tip}{spec}")
            missing = [str(s["n"]) for s in state["steps"] if s["n"] not in {c["step"] for c in state["done"]}]
            if missing:
                say(f"not committed yet on {head}: step {', '.join(missing)} — review once every step is")
            if lit is not None:
                say(f"not light: {lit[1]} — no design review was done, so the reviewer also runs the checks of "
                    "slicing.md *Plan* step 4")
            for n, sha, title, _covers in step_ranges(project, item, base, head):
                say(f"  step {n} is {sha[:12]} · {title} — a fix to it is `git commit --fixup={sha[:12]}`")
            if left:
                say(left)
            return 0
        if lit is not None:
            say(f"not light: {lit[1]} — a reviewer for each step and one for the seams; no design review was done, "
                "so the seams reviewer also runs the checks of slicing.md *Plan* step 4")
        for n, sha, title, covers in step_ranges(project, item, base, head):
            say(f"step {n} · git diff {sha[:12]}^ {sha[:12]}{spec} · {title} · " + (", ".join(covers) or "—"))
        if not state["done"]:
            say(f"no step committed yet on {head}")
        say(f"seams · git diff {fork[:12]} {tip}{spec}")
        if left:
            say(left)
        return 0
    if squash:
        if not state["fixups"]:
            say("nothing to fold in: no fixup commits")
            return 0
        if git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
            say("commit or stash the working tree first — the rebase needs it clean")
            return 1
        done = git(project.root, "-c", "sequence.editor=:", "rebase", "-i", "--autosquash", fork_point(project, base),
                   env={**os.environ, "GIT_EDITOR": ":"})
        if done.returncode != 0:
            git(project.root, "rebase", "--abort")
            merged = git(project.root, "rev-list", "--merges", f"{fork_point(project, base)}..HEAD").stdout.strip()
            hint = (f"the branch merged {base} in: rebase onto it instead (`git rebase {base}`), then --squash again"
                    if merged else "fold the fixups in by hand")
            say(f"the rebase stopped, so it was undone — {last_line(done)}; {hint}")
            return 1
        say(f"folded {len(state['fixups'])} fixup commit{'s' if len(state['fixups']) != 1 else ''} into their steps")
        return 0
    for w in state["wrong"]:
        say("✗ " + w)
    if state["wrong"]:
        return 1
    k = state["next"]
    if k > total:
        say(f"{item.id}: all {total} steps committed — /spry:slice-close is next")
        return 1 if commit else 0
    step = state["steps"][k - 1]
    if not commit:
        say(f"{item.id} · step {k} of {total}: {step['title']}")
        say("Covers: " + (", ".join(step["covers"] or []) or "—"))
        for line in step["plan"]:
            say(line)
        say(f"Build it, then `spry.py step {item.id} --commit`: the fast checks"
            + (", the test files the step touched," if step_tests_on(project) else "")
            + (" the tests related to its code," if step_related_on(project) else "") + " then the step's commit.")
        return 0
    paths = step_paths(project)
    if not paths:
        say(f"nothing changed — build step {k} first")
        return 1
    if documents_only(project, paths):
        say(f"only documents changed — step {k} changes code; commit documents as usual")
        return 1
    try:
        files, left = step_tests(project, paths)
    except PlanError as e:
        say(f"step {k} not committed: `slices.steps.tests` is on, but {e}")
        return 2
    try:
        related, sources = step_related(project, paths)
    except PlanError as e:
        say(f"step {k} not committed: `slices.steps.related` is set, but {e}")
        return 2
    if files:
        say(f"– the step's tests: {', '.join(files)}")
    if left:
        say(f"– left to the gate, no falsify runner takes them: {', '.join(left)}")
    if related:
        say(f"– the tests related to {len(sources)} source file{'s' if len(sources) != 1 else ''} (`slices.steps.related`)")
    step_fix_first(project, paths, say)
    said = []
    code = gate(project, fast=True, say=lambda line: (said.append(line), say(line))[1], step_tests=files, related=related)
    if code and step_fix(project, paths, said, say):
        # Only what a `fix` can mend was red, and it changed files: the checks answer for the result.
        said.clear()
        code = gate(project, fast=True, say=lambda line: (said.append(line), say(line))[1], step_tests=files, related=related)
    if code:
        if any(line.startswith("✗ " + STEP_TESTS) for line in said):
            named = (gate_failure(project) or {}).get("files") or files
            say(f"step {k} not committed: its tests are red — {', '.join(named)}")
        elif any(line.startswith("✗ " + STEP_RELATED) for line in said):
            named = (gate_failure(project) or {}).get("files") or []
            say(f"step {k} not committed: tests related to its code are red"
                + (f" — {', '.join(named)}" if named else f" — {GATE_LOG}"))
        else:
            say(f"step {k} not committed: the fast checks are red")
        claim_touch(project)
        return code
    added = git(project.root, "add", "-A", "--", ".")
    made = git(project.root, "commit", "-q", "-m", f"{item.id} step {k}: {step['title']}", "-m", f"Step: {item.id}/{k}") \
        if added.returncode == 0 else added
    if made.returncode != 0:
        say(f"git commit failed — {last_line(made)}")
        return 1
    sha = git(project.root, "rev-parse", "--short", "HEAD").stdout.strip()
    after = f"step {k + 1}: `spry.py step {item.id}`" if k < total else "/spry:slice-close"
    say(f"committed step {k} of {total} as {sha} — next, {after}")
    over = step_size_line(project, k, sha)
    if over:
        say(f"! {over} — split it before the next step (`git reset --soft HEAD^`), or a person accepts it at the merge")
    claim_touch(project)
    stop = context_stop(project, f"/spry:slice-build {item.id}") if k < total else None
    if stop:
        # The step is committed, so nothing is lost: the next session starts at step k + 1 from the commits.
        say(f"! {stop} — `spry.py step {item.id}` there names step {k + 1}")
    return 0


# ---------------------------------------------------------------- commands

def args_publish(p):
    p.add_argument("slice")
    p.add_argument("stage", choices=("open", "review", "ready"))
    p.add_argument("--owner", help="open: who builds it, a team.members name or login (default: nobody yet — `take` sets it)")
    p.add_argument("--build", action="store_true", help="open: you build it next, in this session (`slice-open`)")


def cmd_publish(project, args) -> int:
    return publish(project, args.slice, args.stage, args.owner, build=args.build)


command("publish", "a slice's PR bookkeeping: open (commit, push, draft PR), review (push, body), ready (close, gate, ready)",
        args_publish, cmd_publish)


def args_take(p):
    p.add_argument("slice")
    p.add_argument("--for", dest="part", choices=("build", "close"), default="build")
    p.add_argument("--force", action="store_true", help="take it over from whoever holds it — only on the person's yes")
    p.add_argument("--owner", default="", help="who takes it: a team.members name or login (default: the person git names)")


def cmd_take(project, args) -> int:
    return take(project, args.slice, args.part, args.force, args.owner)


command("take", "hold a slice's next stage: build (owner) or close (closed_by) — commits and pushes the claim",
        args_take, cmd_take)


def args_run(p):
    p.add_argument("slice")
    p.add_argument("--answer", metavar="TEXT", help="your answer to the session that stopped with a question; the run goes on from there")
    p.add_argument("--dry-run", action="store_true", help="say which phase is next and the command it would start")


def cmd_run(project, args) -> int:
    return run_slice(project, args.slice, args.answer, args.dry_run)


command("run", "plan, build and close a slice, each in a fresh headless session; stops when one needs you, and before the merge",
        args_run, cmd_run)


def args_step(p):
    p.add_argument("slice")
    p.add_argument("--commit", action="store_true", help="run `gate --fast` — and, with `slices.steps.tests`, the test files the step touched — then commit the step with its `Step:` trailer")
    p.add_argument("--ranges", action="store_true", help="each committed step's diff, and the whole one, for the review")
    p.add_argument("--squash", action="store_true", help="fold `fixup!` commits into their steps")
    p.add_argument("--base", help="the ref the branch merges into (default origin/<main>)")
    p.add_argument("--head", help="with --ranges: where the slice's commits are (default HEAD on its branch, "
                                  "else origin/<branch>)")


def cmd_step(project, args) -> int:
    return step_command(project, args.slice, args.base, args.commit, args.ranges, args.squash, head=args.head)


command("step", "a slice's next step, or --commit it after the fast checks", args_step, cmd_step)
