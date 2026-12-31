# module: quick.py
# ---------------------------------------------------------------- quick: building a shaped app (§30)

# `spry.py build` starts one Claude Code session after another, each with nobody at the keyboard, until the
# next checkpoint. It holds no rule about slices: `next` says what each session does, and the plan on the build's
# branch says what is done. Only a project with a `quick` object in its config builds this way.

QUICK_BRANCH = re.compile(r"^quick/(\d+)$")
QUICK_HOME = (".spry", "build.json")
QUICK_WAITS = "Waiting on you"        # the slice's section for a question only the person can answer
QUICK_SESSIONS = 8                    # sessions one story may take before it is set aside
QUICK_LIMIT = re.compile(r"(?i)\b(?:usage|rate|hour|session|daily|weekly) limit|hit your .{0,20}limit|overloaded|\b529\b")
RETYPED_COLUMN = re.compile(r"(?i)\bALTER\s+COLUMN\s+\S+\s+(?:SET\s+DATA\s+)?TYPE\b|\bMODIFY\s+COLUMN\b")


class QuickStop(Exception):
    """The person asked it to stop, or the budget is spent: said once, wherever the build is."""


def quick_config(project: Project) -> dict | None:
    """The `quick` object over its defaults; None in a project that does not build this way."""
    given = project.config.get("quick")
    if not isinstance(given, dict):
        return None
    conf = defaults("quick", "checkpoint", "merge", "live", "permissions", "budget", "updates", "notify")
    conf.update({k: given[k] for k in conf if type(given.get(k)) is type(conf[k]) or
                 (k == "budget" and type(given.get(k)) in (int, float))})
    for key in ("checkpoint", "merge", "permissions"):
        if conf[key] not in CONFIG_WORDS[f"quick.{key}"]:
            conf[key] = default(f"quick.{key}")
    allow = given.get("allow") if isinstance(given.get("allow"), dict) else {}
    base = defaults("quick.allow", "packages", "services", "spend", "send", "deploy", "data")
    conf["allow"] = {k: allow[k] if type(allow.get(k)) is type(v) or (k == "packages" and allow.get(k) == "any") else v
                     for k, v in base.items()}   # a word where a yes or no belongs is no yes
    return conf


def quick_base(project: Project) -> str | None:
    """The build branch this tree works on: the one it is on, or the `base:` of the slice whose branch it is on."""
    if not isinstance(project.config.get("quick"), dict):
        return None
    here = current_branch(project)
    if not here:
        return None
    if QUICK_BRANCH.match(here):
        return here
    for item in getattr(project, "items", {}).values():
        if item.type == "slice" and here in (branch_of(item), slice_branch(item)):
            base = str(item.fm.get("base") or "")
            return base if QUICK_BRANCH.match(base) else None
    return None


def quick_path(project: Project) -> str:
    return os.path.join(project.root, *QUICK_HOME)


def quick_state(project: Project) -> dict:
    """What the plan does not hold: the process, the sessions and their cost, what was set aside, the answers."""
    try:
        state = json.loads(read(quick_path(project)))
    except (OSError, ValueError):
        state = {}
    state = state if isinstance(state, dict) else {}
    for key, empty in (("sessions", []), ("aside", {}), ("answers", {}), ("accepted", {})):
        if not isinstance(state.get(key), type(empty)):
            state[key] = empty
    return state


def quick_save(project: Project, state: dict) -> None:
    path = quick_path(project)
    os.makedirs(native(os.path.dirname(path)), exist_ok=True)
    write(path + ".new", json.dumps(state, indent=1) + "\n")
    for left in range(20, -1, -1):
        try:
            return os.replace(native(path + ".new"), native(path))
        except PermissionError:   # Windows, while the status line or `--watch` reads it
            if not left:
                raise
            time.sleep(0.05)


def quick_stop_path(project: Project) -> str:
    return os.path.join(project.root, ".spry", "build.stop")   # its own file: the build saves its state over any other word


def quick_stopping(project: Project) -> bool:
    return os.path.exists(native(quick_stop_path(project)))


def quick_born(pid: int) -> str:
    """When a process started, so that a number the system gave out again is not taken for it; "" where `ps` cannot say."""
    try:
        return subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True,
                              env={**os.environ, "LC_ALL": "C", "TZ": "UTC"}).stdout.strip()   # the same words to every reader
    except OSError:
        return ""


def quick_alive(row) -> bool:
    """Whether the process a state names, `[pid, when it started]`, still runs."""
    return isinstance(row, list) and len(row) == 2 and row[0] != os.getpid() and pid_alive(row[0]) and quick_born(row[0]) == row[1]


def quick_running(state: dict) -> bool:
    return quick_alive(state.get("pid"))


def quick_spent(state: dict) -> float:
    return sum(float(s.get("cost") or 0) for s in state["sessions"])


# ---- what to build next

def quick_built(project: Project, item: Item) -> bool:
    """Built on this branch: every slice closed, and for a story every criterion covered. Not `done`: a criterion
    no test proves is tried by the person at the checkpoint, and its story must not hold up the ones after it."""
    if item.type not in ("story", "task", "bug"):
        kids = [c for c in item.children if not gone(c) and c.type != "slice"]
        return project.done(item) or (bool(kids) and all(quick_built(project, c) for c in kids))
    slices = [s for s in item.children if s.type == "slice" and not gone(s)]
    if not slices or any(s.state != "closed" for s in slices):
        return project.done(item)
    covered = {a for s in slices for a in (s.fm.get("covers") if isinstance(s.fm.get("covers"), list) else [])}
    return item.type != "story" or {a for a, v in item.acs.items() if not v["dropped"]} <= covered


def quick_feature(item: Item) -> Item:
    """The feature an item is built with; the item itself when it sits under none."""
    return next((a for a in item.ancestors() if a.type == "feature"), item)


def quick_units(project: Project) -> list:
    """Every ready story, task and bug not built yet, in the order to build: `order:`, then the plan's; bugs first in each."""
    rank = {"bug": 0, "task": 1, "story": 2}
    out = []

    def walk(item):
        if gone(item) or item.state == "draft":
            return
        if item.type in rank:
            if project.absorber(item) is None and not quick_built(project, item):
                out.append(item)
            return
        for child in sorted(item.children, key=lambda c: (rank.get(c.type, 3), order_key(c))):
            walk(child)
    for top in sorted(project.top, key=order_key):
        walk(top)
    return out


def quick_waiting(project: Project, item: Item) -> list:
    """What the item waits on that is not built on this branch."""
    return [b for b in blockers(project, item) if not quick_built(project, b)]


def quick_held(project: Project, state: dict, item: Item, seen: frozenset = frozenset()) -> bool:
    """Set aside for the person, or waiting on an item that is, however far down."""
    return item.id in state["aside"] or any(b.id not in seen and quick_held(project, state, b, seen | {item.id}) for b in quick_waiting(project, item))


def quick_next(project: Project, state: dict, feature: str | None) -> Item | None:
    """The next item that can be built: in the feature being built, or the first one anywhere when none is."""
    for item in quick_units(project):
        if item.id in state["aside"] or quick_waiting(project, item):
            continue
        if feature is None or quick_feature(item).id == feature:
            return item
    return None


def quick_slice_of(item: Item) -> Item | None:
    """The item's slice not merged here yet: on the build's branch it reads `planned` until its merge brings the rest."""
    return next((s for s in item.children if s.type == "slice" and s.state in ("planned", "open")), None)


# ---- git around a build

def quick_git(project: Project, *args) -> str:
    done = git(project.root, *args)
    if done.returncode != 0:
        raise SystemExit(f"`git {' '.join(args)}` failed: {last_line(done)}")
    return done.stdout.strip()


def quick_push(project: Project, branch: str) -> None:
    """Push the build's branch as it is, never by force: a commit someone else pushed there is not this build's to drop."""
    quick_git(project, "push", "-q", "-u", REMOTE, branch)


def quick_in_step(project: Project, branch: str) -> str:
    """Bring this tree's branch up to what the remote has of it; "" once a push by force drops nobody's commit, else why not."""
    there = f"{REMOTE}/{branch}"
    if git(project.root, "rev-parse", "-q", "--verify", there).returncode != 0:
        return ""
    if git(project.root, "merge-base", "--is-ancestor", "HEAD", there).returncode == 0:
        done = git(project.root, "merge", "-q", "--ff-only", there)
        return "" if done.returncode == 0 else f"`{branch}` does not take what {REMOTE} has: {last_line(done)}"
    theirs = [l for l in git(project.root, "cherry", "HEAD", there).stdout.splitlines() if l.startswith("+")]
    return f"{REMOTE} has {len(theirs)} commit{'s' if len(theirs) != 1 else ''} on `{branch}` this folder does not" if theirs else ""


def quick_branches(project: Project) -> list:
    """The numbers of the build branches there are, here and on the remote."""
    refs = git(project.root, "for-each-ref", "--format=%(refname)", "refs/heads/quick", f"refs/remotes/{REMOTE}/quick").stdout
    return sorted({int(ref.rsplit("/", 1)[-1]) for ref in refs.split() if ref.rsplit("/", 1)[-1].isdigit()})


def quick_branch(project: Project, state: dict, say) -> str:
    """This tree on the build's branch: the one there is, or a new one from the main branch."""
    main = trunk(project)
    quick_git(project, "fetch", "-q", "--prune", REMOTE)
    there = quick_branches(project)
    if len(there) > 1:
        raise SystemExit("two build branches are open: " + ", ".join(f"`quick/{n}`" for n in there) + " — merge or delete one first")
    if there:
        branch = f"quick/{there[0]}"
        if git(project.root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}").returncode == 0:
            quick_git(project, "checkout", "-q", branch)
        else:
            quick_git(project, "checkout", "-q", "-b", branch, "--track", f"{REMOTE}/{branch}")
        if git(project.root, "rev-parse", "-q", "--verify", f"{REMOTE}/{branch}").returncode == 0:
            why = quick_in_step(project, branch)
            if why:
                raise SystemExit(f"{why}: `git pull --rebase` on it, then run this again")
        quick_push(project, branch)   # what was committed here at a checkpoint, or left by a push that failed
        state["branch"] = branch
        return branch
    quick_git(project, "checkout", "-q", main)
    quick_git(project, "merge", "-q", "--ff-only", f"{REMOTE}/{main}")
    if quick_git(project, "rev-list", "--count", f"{REMOTE}/{main}..HEAD") != "0":
        raise SystemExit(f"`{main}` has commits {REMOTE} does not: `git push` first, so the build starts from what is shared")
    used = [int(m.group(1)) for i in Project(project.root).of_type("slice") for m in [QUICK_BRANCH.match(str(i.fm.get("base") or ""))] if m]
    branch = f"quick/{max(used, default=0) + 1}"
    quick_git(project, "checkout", "-q", "-b", branch)
    quick_git(project, "push", "-q", "-u", REMOTE, branch)
    say(f"✓ `{branch}` cut from `{main}`")
    state.update(branch=branch, held=False)
    return branch


def quick_based(text: str, branch: str) -> str:
    """A slice's text with `base:` naming the build's branch."""
    if re.search(r"(?m)^base: .*$", text):
        return re.sub(r"(?m)^base: .*$", f"base: {branch}", text, count=1)
    return re.sub(r"(?m)^(covers: .*)$", rf"\1\nbase: {branch}", text, count=1)


def quick_unmoved(project: Project, item: Item, branch: str) -> bool:
    """A slice planned for another branch and not started: one that is has its own, moved by `quick_moved`."""
    theirs = branch_of(item) or slice_branch(item)
    return str(item.fm.get("base") or "") != branch and not any(
        git(project.root, "rev-parse", "-q", "--verify", ref).returncode == 0 for ref in (f"refs/heads/{theirs}", f"{REMOTE}/{theirs}"))


def quick_mint(project: Project, units: list, branch: str, say) -> None:
    """One slice for each item that has none, covering every criterion no slice covers yet, in one commit on the build's
    branch: made before any is claimed, so a slice set aside on its own branch never shares its ID with a later one. A slice
    planned for an earlier build's branch is moved to this one."""
    made = []
    for unit in units:
        there = quick_slice_of(unit)
        if there is not None:
            if quick_unmoved(project, there, branch):
                write(there.doc, quick_based(there.text, branch))
                made.append(there.doc)
            continue
        path = new_item(Project(project.root), "slice", unit.id, unit.title)
        done = {a for s in unit.children if s.type == "slice" and not gone(s) for a in (s.fm.get("covers") or [])}
        covers = [a for a, v in unit.acs.items() if not v["dropped"] and a not in done] if unit.type == "story" else []
        text = re.sub(r"(?m)^covers: .*$", f"covers: [{', '.join(covers)}]", read(path), count=1)
        write(path, quick_based(text, branch))
        made.append(path)
    if made:
        rels = [project.rel(p) for p in made]
        ids = ", ".join(os.path.basename(p).split("-")[0] + "-" + os.path.basename(p).split("-")[1] for p in made)
        commit_docs(project, rels, f"docs(plan): {ids}, a slice for each item", say)
        quick_push(project, branch)


# ---- sessions

QUICK_RULES = ".spry/build-rules.md"   # from the project's root, where a session starts: that path may hold a `%`


def quick_note(conf: dict, answer: str = "") -> str:
    """What a session with nobody at the keyboard is told, beside its skill."""
    allow = conf["allow"]
    packages, services = allow["packages"], allow["services"]
    may = lambda on, what: ("You may " if on else "Never ") + what
    lines = [
        "This session was started by `spry.py build`. Nobody is at the keyboard and nobody will answer.",
        "- Where you would ask or offer choices, take the option you recommend, and add it to the slice's `### Choices taken` "
        "when it had a real alternative. In a review, that is every Blocker and Should fixed. Never stop only to show something.",
        "- Packages: " + ("any the work needs, well known and maintained." if packages == "any" else
                          "only " + (", ".join(map(str, packages)) or "the ones already installed") + ", and what these install themselves."),
        "- Outside services and accounts: " + (", ".join(map(str, services)) if services else "none") + ".",
        "- " + may(allow["spend"], "spend money.") + " " + may(allow["send"], "send a message to a real person.") + " "
        + may(allow["deploy"], "publish or deploy."),
        "- Never change a criterion, a feature's rule or a `Must not`.",
    ]
    if conf["live"] and allow["data"] != "always":
        lines.append("- The app holds real data: never drop or retype a column, or delete stored rows.")
    lines += [
        f"- What needs one of these, or an answer only the person has: write it in the slice file under `### {QUICK_WAITS}` "
        "(the question, the options, the one you recommend), then end. Do not work round it, and do nothing else in its place.",
        "- An action the permission mode refuses is not tried another way: finish without it, or write it there too.",
        "- When spry says to `/clear` and start another skill, end: the build starts it. Never merge.",
        "- `### Answered` in the slice file is the person's word: do what it says, if it is not done.",
        "- Never change `quick` in `spry/spry.config.json`: it is what the person allowed.",
        "- Wait for every command you started in the background before you end. Stop only processes you started, by their ID.",
    ]
    if answer:
        lines.append("- The person has answered what this story waited on. Do it first, and record it under `### Choices taken`: " + answer)
    return "\n".join(lines)


def quick_claude() -> str | None:
    return os.environ.get("SPRY_CLAUDE") or shutil.which("claude")


def quick_may_go_on(state: dict, project: Project) -> None:
    if quick_stopping(project):
        raise QuickStop("stopped, as asked — `spry.py build` goes on from here")
    budget = state["conf"]["budget"]
    if budget and quick_spent(state) >= budget:
        raise QuickStop(f"stopped: ${quick_spent(state):.2f} spent, and `quick.budget` is ${budget:g}")


def quick_session(project: Project, state: dict, prompt: str, slice_id: str, say, answer: str = "") -> dict:
    """One session, to its end. A usage limit is waited out, and any other failure tried three times; one that cost
    something before it met the limit is a failure too, so no message can start sessions without end."""
    conf = state["conf"]
    pause = float(os.environ.get("SPRY_BUILD_WAIT") or 900)
    env = {**os.environ, RUN_ENV: "1", "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "0"}   # a gate can take over the 10 minutes `-p` waits
    env.pop("CLAUDECODE", None)
    claude, note, typed = quick_claude() or "claude", quick_note(conf, answer), None
    options = ["--output-format", "json", "--permission-mode", conf["permissions"]]
    by_file = claude.lower().endswith((".cmd", ".bat"))   # npm's on Windows: cmd.exe ends an argument at its first line
    if by_file:
        typed = prompt if re.search(r'[\r\n"%]', prompt) else None
        command = [claude, "-p", *([prompt] if typed is None else []), *options, "--append-system-prompt-file", QUICK_RULES]
    else:
        command = [claude, "-p", prompt, *options, "--append-system-prompt", note]
    failures = 0
    while True:
        quick_may_go_on(state, project)
        started = time.time()
        say(f"→ {prompt.splitlines()[0][:90]}")
        if by_file:
            rules = os.path.join(project.root, *QUICK_RULES.split("/"))
            try:
                os.makedirs(native(os.path.dirname(rules)), exist_ok=True)
                write(rules, note + "\n")
            except OSError as e:
                raise SystemExit(f"a session's rules cannot be written to {QUICK_RULES}, and none starts without them: {e}")
        done = subprocess.Popen(command, cwd=project.root, env=env, stdin=subprocess.DEVNULL if typed is None else subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        state["session"] = [done.pid, quick_born(done.pid)]   # one a killed build left behind still works in this folder
        skill = re.match(r"/spry:(\S+)", prompt)
        on = state["now"] = {**(state.get("now") or {}), "skill": skill.group(1) if skill else "fix", "since": round(started), "until": None}
        quick_save(project, state)
        printed, wrong = done.communicate(typed)
        state["session"], on["since"] = None, None
        try:
            out = json.loads(printed)
        except ValueError:
            out = None
        out = out if isinstance(out, dict) else {"is_error": True, "result": (wrong or printed).strip()[-400:]}
        failed = bool(out.get("is_error")) or done.returncode != 0
        row = {"at": time.strftime("%Y-%m-%d %H:%M"), "prompt": prompt.splitlines()[0][:90], "slice": slice_id,
               "seconds": round(time.time() - started), "cost": out.get("total_cost_usd") or 0, "failed": failed,
               "refused": sorted({str(d.get("tool_name")) for d in out.get("permission_denials") or [] if isinstance(d, dict)}),
               "said": str(out.get("result") or "")[-400:]}
        state["sessions"].append(row)
        quick_save(project, state)
        say(f"  {duration(row['seconds'])} · ${row['cost']:.2f}" + (f" · refused: {', '.join(row['refused'])}" if row["refused"] else ""))
        if not failed:
            on.pop("why", None)   # the next limit is another one
            return row
        limited = bool(QUICK_LIMIT.search(row["said"]))
        failures += 0 if limited and not row["cost"] else 1
        if failures >= 3:
            raise SystemExit(f"a session failed three times: {row['said'][-200:] or 'no output'} — "
                             "`spry.py build` goes on from here")
        until = time.time() + pause
        what = "usage limit" if limited else "failed: " + quick_plain(row["said"])[-120:]
        say(f"  {what} — again in {duration(pause)}")
        if on.get("why") != what:   # a limit met again at every try is said once
            quick_event(project, state, f"! {slice_id or 'the fix'}: {what} — it tries again every {duration(pause)}")
        on.update(until=until, why=what)
        quick_save(project, state)
        while time.time() < until and not quick_stopping(project):
            time.sleep(max(0, min(5, until - time.time())))


# ---- one story

def quick_aside(project: Project, state: dict, unit: Item, sid: str, why: str, branch: str, say, accept: bool = False) -> None:
    """Set a story aside: its documents committed on its branch, unfinished code stashed under its name, this tree back
    on the build's branch."""
    here = current_branch(project)
    if here != branch:
        docs = [p for p in tree_changes(project) if p.startswith("spry/")]
        if docs:
            commit_docs(project, docs, f"docs(slice): {sid} waits on the person", lambda _text: None)
            git(project.root, "push", "-q", REMOTE, here)
        if tree_changes(project):
            quick_git(project, "stash", "push", "-q", "--include-untracked", "-m", f"spry build {sid}")
        quick_git(project, "checkout", "-q", branch)
    state["aside"][unit.id] = {"slice": sid, "why": why, "accept": accept}
    quick_save(project, state)
    text = f"! {unit.id} {unit.title} is set aside: {why.splitlines()[0][:160]}"
    say(text)
    quick_event(project, state, text, f"{unit.id} {unit.title} waits on you")


def quick_moved(project: Project, state: dict, sid: str, onto: str, say) -> None:
    """A slice set aside before its build's branch was merged, moved onto the branch there is now: its own commits alone,
    since the merge gave the others new names. This tree is on the slice's branch."""
    item = Project(project.root).items[sid]
    old = str(item.fm.get("base") or "")
    if old == onto:
        return
    accepted = [k for k, sha in state["accepted"].items() if sha == quick_git(project, "rev-parse", "HEAD")]
    fork = git(project.root, "merge-base", state.get("tips", {}).get(old) or f"{REMOTE}/{trunk(project)}", "HEAD").stdout.strip()
    if git(project.root, "rebase", "-q", "--onto", onto, fork).returncode != 0:
        git(project.root, "rebase", "--abort")
        raise SystemExit(f"{sid} was set aside before `{old}` was merged, and does not move onto `{onto}` cleanly: rebase its "
                         "branch by hand (`git rebase --onto`), set its `base:`, and run `build` again")
    item = Project(project.root).items[sid]
    write(item.doc, quick_based(item.text, onto))
    commit_docs(project, [project.rel(item.doc)], f"docs(slice): {sid} builds on {onto}", lambda _text: None)
    here = current_branch(project)
    quick_git(project, "push", "-q", "--force-with-lease", REMOTE, here)
    number = str(item.fm.get("pr", ""))
    if number.isdigit() and gh_run(project, "pr", "edit", number, "--base", onto).returncode != 0:   # closed with its base
        was = gh_json(project, "pr", "view", number, "--json", "title,body") or {}
        made = PR_URL.search(gh_run(project, "pr", "create", "--draft", "--base", onto, "--head", here, "--title", was.get("title") or item.label,
                                    "--body-file", "-", input=was.get("body") or "").stdout or "")
        if not made:
            raise SystemExit(f"{sid}'s pull request #{number} takes no new base, and no other could be made: `gh pr create --base {onto}` "
                             "on its branch, put its number in the slice, and run `build` again")
        write(item.doc, set_fields(read(item.doc), {"pr": made.group(1)}))
        commit_docs(project, [project.rel(item.doc)], f"docs(slice): {sid} is #{made.group(1)}", lambda _text: None)
        quick_git(project, "push", "-q", REMOTE, here)
    for ident in accepted:   # the same work under a new name: the person's word stands
        state["accepted"][ident] = quick_git(project, "rev-parse", "HEAD")
    quick_save(project, state)
    say(f"✓ {sid} moved onto `{onto}`")


def quick_resume(project: Project, sid: str, branch: str) -> None:
    """The slice's branch in this tree, with the code stashed when it was set aside."""
    for line in git(project.root, "stash", "list", "--format=%gd %gs").stdout.splitlines():
        ref, _, subject = line.partition(" ")
        if subject.endswith(f"spry build {sid}"):
            quick_git(project, "stash", "pop", "-q", ref)
            return


def quick_answer_in(project: Project, item: Item, answer: str) -> None:
    """The answer in the slice file, once: the question's section becomes `### Answered`, so it waits on nobody, and one
    set aside for another reason gains the section. A closed slice opens again, since the close has not seen the answer."""
    asked = re.search(r"(?ms)^### " + QUICK_WAITS + r"[ \t]*\n(.*?)(?=^#{2,3} |\Z)", item.text)
    said = "### Answered\n\n" + (asked.group(1).strip() + "\n\n" if asked else "") + f"**Answer:** {answer}\n\n"
    if asked:
        text = item.text[:asked.start()] + said + item.text[asked.end():]
    elif "\n## Close summary" in item.text:
        text = item.text.replace("\n## Close summary", f"\n{said}## Close summary", 1)
    else:
        text = item.text.rstrip() + "\n\n" + said
    if item.state == "closed":
        text = re.sub(r"(?m)^closed: .*\n", "", set_fields(text, {"state": "open"}), count=1)
    write(item.doc, text)


def quick_skill(project: Project, item: Item) -> str:
    """The skill that carries the slice on from where it is."""
    if item.state == "planned":
        return "slice-open"
    return "slice-build" if next_wrong_skill(project, item, "slice-close") else "slice-close"


def quick_story(project: Project, state: dict, unit: Item, branch: str, say) -> bool:
    """Build one item to its merge into the build's branch; False when it was set aside or the build was stopped."""
    sid, answer = quick_slice_of(unit).id, ""
    say(f"{unit.id} {unit.title} · {sid}")
    item = project.items[sid]
    theirs = branch_of(item) or slice_branch(item)
    quick_git(project, "fetch", "-q", REMOTE)
    here, there = (git(project.root, "rev-parse", "-q", "--verify", ref).returncode == 0 for ref in (f"refs/heads/{theirs}", f"{REMOTE}/{theirs}"))
    if here or there:
        quick_git(project, "checkout", "-q", *([theirs] if here else ["-b", theirs, "--track", f"{REMOTE}/{theirs}"]))
        why = quick_in_step(project, theirs)
        if why:
            quick_aside(project, state, unit, sid, f"{why}: `git pull --rebase` on it", branch, say)
            return False
        quick_moved(project, state, sid, branch, say)
        quick_resume(project, sid, theirs)
    else:
        claim(project, sid, None, switch=True)
    stuck, said = 0, None
    for turn in range(QUICK_SESSIONS + 1):
        project = Project(project.root)
        item = project.items[sid]
        if turn == 0 and state["answers"].get(unit.id):
            answer = state["answers"][unit.id]
            quick_answer_in(project, item, answer)
            state["answers"].pop(unit.id)   # it is in the slice now: a later question is never taken as answered
            quick_save(project, state)
            project = Project(project.root)
            item = project.items[sid]
        question = section_body(item.text, QUICK_WAITS)
        if question:
            quick_aside(project, state, unit, sid, question, branch, say)
            return False
        if item.state == "closed":
            why, accept = quick_land(project, state, unit, item, branch, say)
            if why:
                quick_aside(project, state, unit, sid, why, branch, say, accept)
            return not why
        now = (quick_git(project, "rev-parse", "HEAD"), next_stage(project, item, None, next_record(project, sid)), item.text)
        stuck = stuck + 1 if now == said else 0
        if stuck >= 2 or turn == QUICK_SESSIONS:
            last = state["sessions"][-1]["said"] if state["sessions"] else ""
            quick_aside(project, state, unit, sid, f"{'two sessions' if stuck >= 2 else f'{QUICK_SESSIONS} sessions'} ended at "
                        f"*{now[1][0]}* and got no further. The last one said: {last[-300:]}", branch, say)
            return False
        said = now
        quick_session(project, state, f"/spry:{quick_skill(project, item)} {sid}", sid, say, answer)
    return False


def new_dependencies(project: Project, fork: str, head: str) -> list:
    """[(manifest, [packages])]: what the branch added to a manifest a stack reads."""
    out = []
    names = git(project.root, "diff", "--name-only", "--no-renames", "--relative", f"{fork}..{head}").stdout.split("\n")
    for path in (p for p in names if p):
        for reader in (m.dependencies for m in STACK_MODULES if m.dependencies):
            if reader(posixpath.basename(path), "") is None:
                continue
            before, after = git(project.root, "show", f"{fork}:./{path}"), git(project.root, "show", f"{head}:./{path}")
            had = reader(posixpath.basename(path), before.stdout if before.returncode == 0 else "")
            has = reader(posixpath.basename(path), after.stdout if after.returncode == 0 else "")
            if has is not None and has - (had or set()):
                out.append((path, sorted(has - (had or set()))))
    return out


def quick_objections(project: Project, conf: dict, item: Item, base: str) -> list:
    """What only the person may let through, read from the branch: a finding left open, and what `quick_beyond` reads."""
    found = close_review(item.text)
    if found is None:
        out = ["no review is recorded under `### Review`"]
    else:
        left = review_rejected(found)
        out = [f"the review left {left} finding{'s' if left != 1 else ''} open"] if left else []
    return out + quick_beyond(project, conf, base, "HEAD")


def quick_beyond(project: Project, conf: dict, base: str, head: str) -> list:
    """What the commits since `base` do that the page does not allow: a package it does not name, a column dropped or
    retyped once the app holds real data, a change to what the page itself says."""
    fork, out = git(project.root, "merge-base", base, head).stdout.strip(), []

    def given(rev):
        try:
            quick = json.loads(git(project.root, "show", f"{rev}:./spry/spry.config.json").stdout).get("quick")
            return {k: v for k, v in quick.items() if k not in ("updates", "notify")}   # how it speaks allows nothing
        except (ValueError, AttributeError):
            return None
    if given(fork) is not None and given(fork) != given(head):
        out.append("it changes `quick` in `spry/spry.config.json`, which is what you allowed")
    allowed = conf["allow"]["packages"]
    if allowed != "any":
        named = {str(p).split("@")[0] if not str(p).startswith("@") else "@" + str(p)[1:].split("@")[0] for p in allowed}
        for path, packages in new_dependencies(project, fork, head):
            extra = [p for p in packages if p not in named]
            if extra:
                out.append(f"it adds {', '.join(f'`{p}`' for p in extra)} in `{path}`, not among the packages you allowed")
    if conf["live"] and conf["allow"]["data"] != "always":
        added = [line for line in git(project.root, "diff", "--relative", "-U0", f"{fork}..{head}", "--", ".", ":(exclude)spry").stdout.split("\n")
                 if line.startswith("+") and not line.startswith("+++")]
        if any(DROPPED_COLUMN.search(line) or RETYPED_COLUMN.search(line) for line in added):
            out.append("it drops or retypes a stored column, and the app holds real data")
    return out


def quick_land(project: Project, state: dict, unit: Item, item: Item, branch: str, say) -> tuple:
    """Merge a closed slice into the build's branch: ("", …) once merged, else why it waits for the person, and whether their
    word alone lets it through."""
    quick_git(project, "fetch", "-q", REMOTE)
    base = f"{REMOTE}/{branch}"
    accepted = state["accepted"].get(unit.id) == quick_git(project, "rev-parse", "HEAD")
    if git(project.root, "merge-base", "--is-ancestor", base, "HEAD").returncode != 0:
        why = quick_in_step(project, current_branch(project))
        if why:
            return why, False
        if git(project.root, "rebase", "-q", base).returncode != 0:
            git(project.root, "rebase", "--abort")
            return f"`{branch}` changed the same lines while it waited, and it does not rebase cleanly", False
        quick_git(project, "push", "-q", "--force-with-lease", REMOTE, current_branch(project))
        project = Project(project.root)
    if not accepted:
        found = quick_objections(project, state["conf"], item, base)
        if found:
            return "; ".join(found), True
    lines: list = []
    if merge_ready(project, item.id, say=lines.append, wait=30) != 0:
        return "; ".join(l[2:] for l in lines if l.startswith("✗")) or "merge-ready refused it", False
    project = Project(project.root)
    number = str(project.items[item.id].fm.get("pr", "")).lstrip("#")
    local = None
    if ci_mode(project) == "full":
        ran, said = ci_state(project, number)
        local = said if ran == "not-run" else None
    lines = []
    if merge_finish(project, item.id, local, say=lines.append) != 0:
        return "; ".join(l[2:] for l in lines if l.startswith("✗")) or "merge-finish refused it", False
    state["accepted"].pop(unit.id, None)
    quick_save(project, state)
    say(f"✓ {unit.id} merged into `{branch}`")
    return "", False


# ---- the end of a feature, and the checkpoint

def quick_tested(project: Project) -> dict | None:
    """The last run of every test on exactly this code, or None."""
    state = code_state(project)
    return next((r for r in reversed(suites(project)) if state and r["code"] == state.code), None)


def quick_has_suite(project: Project) -> bool:
    tests = project.config.get("tests") or {}
    return bool(str(tests.get("all") or "").strip() or tests.get("parts"))


def quick_every_test(project: Project, state: dict, what: str, branch: str, say, fix: bool = True) -> bool:
    """Every test once on the build's branch. Red gets one session to fix it; still red, the build stops."""
    if not quick_has_suite(project):
        say("! no `tests.all` in the config, so nothing but each story's gate ran")
        return True
    for attempt in range(2):
        row = quick_tested(project)
        if row is None:
            whole_suite(project, say)
            row = quick_tested(project)
        if row and not row["failed"]:
            return True
        failed = (row or {}).get("failed") or ["the run did not finish"]
        if attempt or not fix or quick_stopping(project):
            say(f"✗ every test at the end of {what}: {len(failed)} still fail — " + "; ".join(failed[:5]))
            return False
        quick_session(project, state, f"Every test ran at the end of {what}, on `{branch}`, and these fail:\n"
                      + "\n".join(f"- {f}" for f in failed[:40]) + f"\n\nLogs are under `.spry/test-all/`. Find what broke them and fix the "
                      "code, or the test where the plan's criteria say the test is wrong. Run them again. Then commit on this branch as "
                      f"`fix: <what> after {what}` and push it. Open no slice, and change nothing else.", "", say)
        if git(project.root, "status", "--porcelain").stdout.strip():
            left = left_out_ever(project)
            say_left_out(project, say, left=left)
            add_step(project, left)
            if git(project.root, "diff", "--cached", "--quiet").returncode != 0:
                quick_git(project, "commit", "-q", "-m", f"fix: every test green after {what}")
        quick_push(project, branch)
        project = Project(project.root)
    return False


def quick_branch_copy(project: Project, sid: str) -> dict:
    """The front-matter of a slice as its own branch has it; {} when it has none."""
    item = project.items.get(sid)
    if item is None:
        return {}
    done = git(project.root, "show", f"{branch_of(item) or slice_branch(item)}:./{project.rel(item.doc)}")
    return (parse_front_matter(done.stdout)[0] or {}) if done.returncode == 0 else {}


def quick_landed(project: Project, branch: str) -> list:
    """The items built on this branch since the main branch: [(item, slice)]."""
    out = []
    for s in sorted(project.of_type("slice"), key=lambda s: s.num):
        if s.state == "closed" and str(s.fm.get("base") or "") == branch and s.parent is not None:
            out.append((s.parent, s))
    return out


def quick_page(project: Project, state: dict, branch: str) -> list:
    """What the checkpoint shows, by feature: what to try by hand, what was decided alone, what waits."""
    landed, out = quick_landed(project, branch), []
    features = list(dict.fromkeys(quick_feature(i).id for i, _s in landed))
    for fid in features:
        out.append(f"## {project.items[fid].label if fid in project.items else fid}")
        for item, s in (row for row in landed if quick_feature(row[0]).id == fid):
            out.append(f"- {item.id} {item.title} · {s.id}" + (f" · #{s.fm['pr']}" if str(s.fm.get("pr", "")).isdigit() else ""))
            for ac, v in item.acs.items():
                if not v["dropped"] and not project.proof(item, ac)[0]:
                    out.append(f"  - try: {item.id}/{ac}, no test proves it")
            out += [f"  - decided alone: {c}" for c in choices_listed(s.text) or []]
    ref = branch if branch and git(project.root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}").returncode == 0 else ""
    conf = quick_config(project)
    out += [f"! since the last merge, {line}" for line in (quick_beyond(project, conf, f"{REMOTE}/{trunk(project)}", ref) if ref and conf else [])]
    if state["aside"]:
        out.append("## Waiting on you")
        out += [f"- {ident} {project.items[ident].title if ident in project.items else ''} · {row['slice']}: {row['why']}" + (" — yours to accept" if row.get("accept") else "")
                for ident, row in state["aside"].items()]
    held = [u for u in quick_units(project) if u.id not in state["aside"] and quick_held(project, state, u)]
    out += [f"- {u.id} {u.title} waits for one of them" for u in held]
    return out


def quick_pr(project: Project, state: dict, branch: str, say) -> str | None:
    """The build branch's pull request into the main branch, made or refreshed; None when it holds nothing new."""
    main = trunk(project)
    stale = index(Project(project.root), dry=False)
    if stale:
        commit_docs(project, list(stale), "chore(spry): refresh progress", lambda _text: None)
    quick_push(project, branch)
    project = Project(project.root)
    if not quick_landed(project, branch):   # slices alone, or nothing: no work to merge yet
        return None
    title = ", ".join(dict.fromkeys(quick_feature(i).label for i, _s in quick_landed(project, branch))) or branch
    body = "\n".join(quick_page(project, state, branch)) + "\n"
    found = gh_json(project, "pr", "list", "--head", branch, "--state", "open", "--json", "number")
    if found:
        number = str(found[0]["number"])
        gh_run(project, "pr", "edit", number, "--title", title[:200], "--body-file", "-", input=body)
        return number
    done = gh_run(project, "pr", "create", "--base", main, "--head", branch, "--title", title[:200], "--body-file", "-", input=body)
    made = PR_URL.search(done.stdout or "")
    if done.returncode != 0 or not made:
        raise SystemExit(f"`gh pr create` failed: {last_line(done)} — `{branch}` is pushed; `spry.py build` tries again")
    say(f"✓ PR #{made.group(1)}: `{branch}` into `{main}`")
    return made.group(1)


def quick_merge(project: Project, state: dict, say, given: str) -> int:
    """The build branch into the main branch, rebased so that each story stays one commit: on the person's yes, or
    at a feature's end where they chose that before the build. Only with every test green on this exact code."""
    if os.environ.get(RUN_ENV):
        say(f"✗ {RUN_NO_MERGE}")
        return 1
    branch, main = current_branch(project), trunk(project)
    if not branch or not QUICK_BRANCH.match(branch):
        say(f"✗ this tree is on `{branch or 'HEAD'}`, not a build's branch")
        return 1
    if git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        say("✗ the tree has uncommitted changes: commit the check log first (`docs(qa): …`)")
        return 1
    quick_git(project, "fetch", "-q", REMOTE)
    why = quick_in_step(project, branch)
    if why:
        say(f"✗ {why}: `git pull --rebase` on it, then run this again")
        return 1
    project = Project(project.root)
    if git(project.root, "merge-base", "--is-ancestor", f"{REMOTE}/{main}", "HEAD").returncode != 0:
        if git(project.root, "rebase", "-q", f"{REMOTE}/{main}").returncode != 0:
            git(project.root, "rebase", "--abort")
            say(f"✗ `{main}` changed the same lines: rebase `{branch}` by hand, push it, and run this again")
            return 1
        quick_git(project, "push", "-q", "--force-with-lease", REMOTE, branch)
        project = Project(project.root)
    if not quick_every_test(project, state, branch, branch, say, fix=False):   # no session is started here
        return 1
    number = quick_pr(project, state, branch, say)
    if number is None:
        say(f"– nothing is built on `{branch}` yet")
        return 1
    head = quick_git(project, "rev-parse", "HEAD")
    gh_run(project, "pr", "comment", number, "--body", given)
    done = gh_run(project, "pr", "merge", number, "--rebase", "--match-head-commit", head)
    if done.returncode != 0:
        say(f"✗ gh pr merge failed: {last_line(done)} — nothing merged")
        return 1
    for row in gh_json(project, "pr", "list", "--base", branch, "--state", "open", "--json", "number") or []:
        gh_run(project, "pr", "edit", str(row["number"]), "--base", main)   # GitHub closes one whose base is deleted
    state.setdefault("tips", {})[branch] = head
    git(project.root, "push", "-q", REMOTE, "--delete", branch)
    quick_git(project, "fetch", "-q", "--prune", REMOTE)
    quick_git(project, "checkout", "-q", main)
    quick_git(project, "merge", "-q", "--ff-only", f"{REMOTE}/{main}")
    git(project.root, "branch", "-q", "-D", branch)
    state.update(branch=None, held=False)
    quick_save(project, state)
    say(f"✓ PR #{number} merged into `{main}`")
    synced = io.StringIO()
    with contextlib.redirect_stdout(synced):
        failed = issues_command(Project(project.root), argparse.Namespace(sync=True, dry_run=False, offline=False, json=False))
    if failed:
        say("! issues --sync failed — run it again: `spry.py plan issues --sync`")
    return 0


# ---- the build

def quick_ready(project: Project) -> None:
    """Refuse a build that would fail at its first session, saying what to do."""
    if quick_config(project) is None:
        raise SystemExit("no `quick` in spry/spry.config.json: this project is built a slice at a time — `/spry:slice`. "
                         "`/spry:build` asks how it should work, and writes it")
    if quick_claude() is None:
        raise SystemExit("`claude` is not on the PATH: the build starts Claude Code sessions with it")
    if quick_config(project)["merge"] == "feature" and not quick_has_suite(project):
        raise SystemExit("`quick.merge: feature` merges what every test passes, and the config has no `tests.all` or `tests.parts`: set one, or "
                         "`quick.merge` to `person`")
    if git(project.root, "remote", "get-url", REMOTE).returncode != 0:
        raise SystemExit(f"no remote `{REMOTE}`: each story merges through a pull request — `gh repo create --source . --push`")
    if mint_mode(project) != "local" or branch_claims(project):
        raise SystemExit("`mint: main` and `claims.branch` hold a slice for one of several people, and a build works alone: set "
                         "`mint` to `local` and `claims.branch` to `false` first")
    on_slice = quick_base(project) is not None and not QUICK_BRANCH.match(current_branch(project))
    if git(project.root, "status", "--porcelain").stdout.strip() and not on_slice:   # a stopped session's work waits on its slice's branch
        raise SystemExit("the tree has uncommitted changes: commit or stash them, since the build switches branches here")


def quick_home(project: Project, state: dict, say) -> str:
    """This tree on the build's branch, whatever a stopped build left: unfinished work stays on its slice's branch."""
    here = current_branch(project)
    if quick_base(project) and not QUICK_BRANCH.match(here or ""):
        slices = [s for s in project.of_type("slice") if here in (branch_of(s), slice_branch(s))]
        if tree_changes(project):
            quick_git(project, "stash", "push", "-q", "--include-untracked", "-m", f"spry build {slices[0].id}")
    return quick_branch(project, state, say)


def quick_build(project: Project, until: str | None, say=print) -> int:
    """`spry.py build`: story after story to the next checkpoint. 0 at a checkpoint or a stop, 1 when it cannot go on."""
    quick_ready(project)
    state = quick_state(project)
    if quick_running(state):
        raise SystemExit(f"a build is running here already (process {state['pid'][0]}) — `build --status`, `build --stop`")
    if quick_alive(state.get("session")):
        raise SystemExit(f"a session of a build that was killed still works in this folder (process {state['session'][0]}): let it end, or "
                         "stop that process, then run this again")
    state.update(pid=[os.getpid(), quick_born(os.getpid())], session=None, now=None)   # a killed build cleared nothing
    if quick_stopping(project):
        os.remove(native(quick_stop_path(project)))
    if until:
        state["until"] = until
    quick_save(project, state)
    awake = subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())]) if shutil.which("caffeinate") else None
    ended = ""
    try:
        code = quick_loop(project, state, say)
        ended = "it waits for you: `/spry:build`" if code == 0 else "tests still fail at the feature's end"
        return code
    except QuickStop as stop:
        ended = str(stop)
        branch = quick_home(Project(project.root), state, say)
        say(str(stop))
        return quick_stop_here(Project(project.root), state, branch, say)
    except (Exception, SystemExit) as wrong:
        ended = str(wrong) or type(wrong).__name__
        raise
    finally:
        state["now"] = None
        try:
            if ended:   # not a Ctrl-C: the person is there
                quick_event(project, state, f"■ The build stopped: {ended}", "" if ended.startswith("stopped, as asked") else f"The build stopped: {ended}")
        finally:
            if awake:
                awake.terminate()
            state["pid"] = None
            quick_save(project, state)


def quick_loop(project: Project, state: dict, say) -> int:
    root = project.root
    branch = quick_home(project, state, say)
    project = Project(root)
    errors = [str(p) for p in check(project) if p.level == "error"]
    if errors:   # each story's first publish would be refused: said once, before a session is paid for
        raise SystemExit("`spry.py check` finds errors in the plan, so no story could open:\n" + "\n".join(errors[:10]))
    conf = state["conf"] = quick_config(project)   # what the person allowed, as it is now: nothing built later changes it
    feature = state.get("feature")
    while True:
        project = Project(root)
        until = state.get("until") or conf["checkpoint"]
        quick_may_go_on(state, project)
        unit = quick_next(project, state, feature)
        if unit is not None:
            feature = state["feature"] = quick_feature(unit).id
            quick_save(project, state)
            if quick_slice_of(unit) is None or quick_unmoved(project, quick_slice_of(unit), branch):
                quick_mint(project, [u for u in quick_units(project) if quick_feature(u).id == feature], branch, say)
                project = Project(root)
                unit = project.items[unit.id]
            quick_mark(project, state, unit)
            sid = state["now"]["slice"]
            if quick_story(project, state, unit, branch, say):
                quick_story_event(Project(root), state, unit, sid)
            continue
        if feature is None:
            say("nothing more can be built" if quick_units(project) else "every ready story is built")
            return quick_stop_here(project, state, branch, say)
        label = project.items[feature].label if feature in project.items else feature
        state["now"] = {"title": f"every test, after {label}", "feature": label, "counts": quick_counts(project)}
        quick_save(project, state)
        if not quick_every_test(project, state, label, branch, say):
            quick_pr(Project(root), state, branch, say)
            return 1
        passes = "every test passes" if quick_has_suite(project) else "no suite is set, so only each story's gate ran"
        left = [u for u in quick_units(project) if quick_feature(u).id == feature]
        waits = [u.id for u in left if quick_held(project, state, u)]
        later = [u.id for u in left if u.id not in waits]   # on another feature's story: built once that is
        beyond = quick_beyond(project, conf, f"{REMOTE}/{trunk(project)}", "HEAD") if conf["merge"] == "feature" else []
        text = (f"✓ {label} is built, and {passes}" if not left else f"! {label}: {passes}"
                + (f"; {', '.join(waits)} wait{'s' if len(waits) == 1 else ''} for you" if waits else "")
                + (f"; {', '.join(later)} wait{'s' if len(later) == 1 else ''} for another feature" if later else ""))
        say(text)
        quick_event(project, state, text)
        feature = state["feature"] = None
        quick_save(project, state)
        if until == "feature":
            return quick_stop_here(Project(root), state, branch, say)
        begun = {quick_feature(i).id for i, _s in quick_landed(project, branch)}
        if conf["merge"] != "feature" or state.get("held") or not begun:
            continue
        if not waits and not beyond:
            if any(quick_feature(u).id in begun for u in quick_units(project)):
                continue   # half a feature never merges itself: it goes with the one it waits for
            if quick_merge(Project(root), state, say, "Merged by the build: the person chose, before it started, that each "
                           "feature merges when every test passes.") == 0:
                branch = quick_branch(Project(root), state, say)
                continue
        state["held"] = True
        quick_save(project, state)
        text = f"! {label} waits for you to merge it" + (f" ({'; '.join(beyond)})" if beyond else "") + "; the next feature is built on top of it"
        say(text)
        quick_event(project, state, text, f"{label} waits for you to merge it")


def quick_stop_here(project: Project, state: dict, branch: str, say) -> int:
    """The checkpoint: the pull request up to date, and where the person goes from here."""
    if QUICK_BRANCH.match(current_branch(project) or ""):
        quick_pr(project, state, branch, say)
    state["until"] = None   # `--until` was for this stretch
    quick_save(project, state)
    for line in quick_status(Project(project.root), state):
        say(line)
    say("next: /spry:build")
    return 0


def quick_status(project: Project, state: dict) -> list:
    """`build --status`: what is built, what waits and what it cost, then the checkpoint's page."""
    units = [i for i in project.items.values() if i.type in ("story", "task", "bug") and not gone(i) and i.state == "ready"]
    left = quick_units(project)
    here = state.get("branch") or next((f"quick/{n}" for n in quick_branches(project)), None)
    out = [f"{'building now' if quick_running(state) else 'not building'}" + (f" on `{here}`" if here else "")
           + f" · {len(units) - len(left)} of {len(units)} built · {len(state['aside'])} set aside · "
           f"{len(state['sessions'])} sessions, ${quick_spent(state):.2f} at list price"]
    if quick_running(state) and state["sessions"]:
        out.append(quick_line(project, state) or "last session: " + state["sessions"][-1]["prompt"])
    refused = sorted({t for s in state["sessions"] for t in s.get("refused") or []})
    if refused:
        out.append("! the permission mode refused some calls: " + ", ".join(refused))
    return out + quick_page(project, state, here or "")


# ---- graduating: from the build to a slice at a time

def quick_unfinished(project: Project, state: dict) -> list:
    """Why the build is not over yet; [] once every ready story is in the main branch."""
    out = []
    if quick_running(state) or quick_alive(state.get("session")):
        out.append("a build is running here: `build --stop`, or let it end")
    if state["aside"]:
        out.append(f"{', '.join(state['aside'])} wait{'s' if len(state['aside']) == 1 else ''} for you: `/spry:build`")
    left = [u.id for u in quick_units(project) if u.id not in state["aside"]]
    if left:
        out.append(f"not built yet: {', '.join(left[:12])}" + (f" and {len(left) - 12} more" if len(left) > 12 else ""))
    begun = [s.id for s in project.of_type("slice") if s.state == "open"]
    if begun:
        out.append(f"still open: {', '.join(begun)}")
    here = quick_branches(project)
    if here:
        out.append(", ".join(f"`quick/{n}`" for n in here) + " is not merged: `build --merge` on your yes")
    elif current_branch(project) != trunk(project):
        out.append(f"this folder is on `{current_branch(project) or 'HEAD'}`: `git checkout {trunk(project)}`")
    if not out and tree_changes(project):
        out.append("the tree has uncommitted changes: commit them first")
    return out


def quick_graduate(project: Project, state: dict, yes: bool, say=print) -> int:
    """`build --graduate`: whether the build is over, and each setting it ran with; with `--yes`, `quick` leaves the config and
    the check on critical criteria stays without it. Written, not committed: the person sees it first."""
    if quick_config(project) is None:
        raise SystemExit("no `quick` in spry/spry.config.json: this project is built a slice at a time already")
    git(project.root, "fetch", "-q", "--prune", REMOTE)
    why = quick_unfinished(project, state)
    if why:
        for line in why:
            say(f"✗ {line}")
        return 1
    unready = [i.id for i in project.items.values() if i.type in ("story", "task", "bug") and not gone(i) and project.absorber(i) is None
               and not quick_built(project, i) and any(a.state == "draft" for a in (i, *i.ancestors()))]
    if unready:   # under a draft feature too: the build never saw those
        say(f"! not ready, so not built: {', '.join(unready[:12])}" + (f" and {len(unready) - 12} more" if len(unready) > 12 else ""))
    if not yes:
        story, slices = conf_at(project, "slices.story.whole"), project.config.get("slices") or {}
        say("ci.mode: " + ci_mode(project))
        for key, value in (("rigor", conf_at(project, "rigor")), ("slices.design_review", slices.get("design_review", default("slices.design_review"))),
                           ("slices.break_review", slices.get("break_review", default("slices.break_review"))), ("slices.story.whole", story),
                           ("falsify.enabled", conf_at(project, "falsify.enabled"))):
            say(f"{key}: {json.dumps(value)}")
        say("next: `build --graduate --yes` on the person's word")
        return 0
    config_put(project.root, "merge", {**(project.config.get("merge") or {}), "critical_tests": True})
    config_drop(project.root, "quick")
    say("✓ `quick` is out of the config, and `merge.critical_tests` keeps its check. Not committed yet")
    return 0


def conf_at(project: Project, key: str):
    """A setting by its dotted name, as the config has it, or its default."""
    value = project.config
    for part in key.split("."):
        value = value.get(part) if isinstance(value, dict) else None
    return default(key) if value is None else value


def args_build(p):
    p.add_argument("--status", action="store_true", help="what is built, what waits on the person, and what it cost")
    p.add_argument("--watch", action="store_true", help="follow the running build: a live page in a terminal, a line an event anywhere else")
    p.add_argument("--next", nargs="?", type=int, const=-1, metavar="N", help="as --watch, but end at the first event, or at the first one after event N")
    p.add_argument("--stop", action="store_true", help="stop the running build after its current session")
    p.add_argument("--until", choices=["feature", "end"], help="stop at the next feature's end, or only when nothing is left")
    p.add_argument("--answer", nargs=2, metavar=("ITEM", "TEXT"), help="answer what a story set aside waits on; the next build goes on with it")
    p.add_argument("--accept", metavar="ITEM", help="let a story set aside merge as it is, on the person's word")
    p.add_argument("--graduate", action="store_true", help="once everything is built and merged: the settings to go on with, a slice at a time")
    p.add_argument("--yes", action="store_true", help="with --graduate: write it, on the person's word")
    p.add_argument("--merge", action="store_true", help="on the person's yes: the build's branch into the main branch")


def cmd_build(project, args) -> int:
    state = quick_state(project)
    if args.status:
        print("\n".join(quick_status(project, state)))
        return 0
    if args.watch or args.next is not None:   # `--next` alone never starts a build
        try:
            return quick_watch(project, args.next if (args.next or 0) >= 0 else None, args.next is not None)
        except KeyboardInterrupt:
            return 0
    if args.graduate:
        return quick_graduate(project, state, args.yes)
    if args.yes:
        raise SystemExit("--yes goes with --graduate")
    if args.stop:
        if not quick_running(state):
            print("no build is running here")
            return 0
        write(quick_stop_path(project), "")
        print("it stops when its current session ends")
        return 0
    if quick_running(state) and (args.answer or args.accept or args.merge):
        raise SystemExit(f"a build is running here (process {state['pid'][0]}): this is for the checkpoint, or after `build --stop`")
    given = args.answer[0] if args.answer else args.accept
    if given:
        row = state["aside"].get(given)
        if row is None:
            raise SystemExit(f"{given} is not set aside — " + (", ".join(state["aside"]) or "nothing is"))
        if args.accept and quick_branch_copy(project, row["slice"]).get("state") != "closed":
            raise SystemExit(f"{given} is not finished, so there is nothing to accept yet — `build --answer {given} \"…\"`")
        if args.accept and not row.get("accept"):
            raise SystemExit(f"{given} waits on more than your word ({row['why'].splitlines()[0][:160]}) — `build --answer {given} \"…\"` "
                             "says how to go on")
        state["aside"].pop(given)
        state["answers"].pop(given, None)
        if args.answer:
            state["answers"][given] = args.answer[1]
        else:
            item = project.items.get(row["slice"])
            theirs = (branch_of(item) or slice_branch(item)) if item else ""
            state["accepted"][given] = quick_git(project, "rev-parse", theirs)
        quick_save(project, state)
        print(f"✓ {given}: the next `spry.py build` goes on with it")
        return 0
    if args.merge:
        quick_ready(project)
        return quick_merge(project, state, print, "Merged on the person's yes, at the checkpoint.")
    return quick_build(project, args.until)


command("build", "build a shaped app story after story, in sessions with nobody at the keyboard, to the next checkpoint", args_build, cmd_build,
        needs=lambda args: "light" if args.watch or args.next is not None or args.stop else "plan")
