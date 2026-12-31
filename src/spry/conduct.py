# ---------------------------------------------------------------- next (§3 *One command conducts*)

# The skills `next --as` starts a session for; the plan's two skills claim a slice first.
NEXT_SKILLS = ("slice-plan", "slice-open", "slice-build", "slice-close")
NEXT_PLANS = ("slice-plan", "slice-open")
NEXT_LOOPS = 8   # acts the tool does itself in one call before it hands an action to the agent
# What `next` printed last for each slice, in this clone: what the agent was told to do, and when.
NEXT_HOME = (".spry", "next")


def next_record_path(project: Project, slice_id: str) -> str:
    return os.path.join(project.root, *NEXT_HOME, f"{slice_id}.json")


def next_record(project: Project, slice_id: str) -> dict:
    try:
        rec = json.loads(read(next_record_path(project, slice_id)))
    except (OSError, ValueError):
        return {}
    return rec if isinstance(rec, dict) else {}


def next_save(project: Project, slice_id: str, rec: dict) -> None:
    path = next_record_path(project, slice_id)
    os.makedirs(native(os.path.dirname(path)), exist_ok=True)
    write(path, json.dumps(rec) + "\n")


def section_body(text: str, heading: str) -> str:
    """What a `### heading` holds, guides left out: its lines up to the next heading of its level or above."""
    m = re.search(r"(?m)^### " + re.escape(heading) + r"\s*$", text)
    if not m:
        return ""
    rest = text[m.end():]
    end = re.search(r"(?m)^#{1,3} ", rest)
    return re.sub(r"<!--.*?-->", "", rest[:end.start()] if end else rest, flags=re.S).strip()


def work_order_missing(project: Project, item: Item) -> list:
    """What the work order still lacks, as `check` and the build will see it — empty once written."""
    if "## Work order" not in item.text:
        return ["no `## Work order`"]
    # A whole story's demo is its criteria, in the item the slice holds.
    out = [f"`### {h}` is empty" for h in (("Summary",) if whole(project, item) else ("Summary", "Demo")) if not section_body(item.text, h)]
    steps = slice_steps(item.text)
    if not steps:
        out.append("no `#### Step <k> · <title>` under `### Steps`")
    else:
        out += [text for _level, text in step_plan_problems(project, item, steps)]
    if not section_body(item.text, "Choices taken"):
        out.append("`### Choices taken` is empty — `None.` when every choice was asked")
    return out


# The share of a slice's line cap its corrected estimate may reach before it is planned in a session of its own.
START_PLAN_SHARE = 0.75


def start_with(project: Project, item: Item, times: float) -> tuple:
    """(skill, why) — open a planned slice, or plan it first. `times` is how far this project's estimates miss."""
    if whole(project, item) and not work_order_missing(project, item):
        return "slice-open", f"its plan came with the {item.parent.type}"
    risky, why = risk_of(project, item)
    if risky:
        return "slice-plan", why
    estimate, cap = estimate_of(item), slice_caps(project, item)[2]
    if estimate is None:
        return "slice-open", "routine, no estimate"
    lines = estimate * times
    if cap and lines > START_PLAN_SHARE * cap:
        return "slice-plan", f"about {lines:.0f} of {cap} lines" + (f", corrected from {estimate}" if times != 1 else "")
    return "slice-open", "routine"


def start_advice(project: Project) -> dict:
    """{slice ID: (skill, why)} for each planned slice nobody holds whose own item is ready. A draft above that
    item does not hide it, though the backlog leaves such a slice out. The correction runs `git log`: read once,
    and only when a slice has an estimate."""
    free = [s for s in project.of_type("slice") if s.state == "planned" and s.parent is not None
            and s.parent.state == "ready" and not gone(s) and not held(project, s)]
    times = 1.0
    if any(estimate_of(s) is not None for s in free):
        times = float(f"{estimate_correction(project).get('median', 1):.1f}")   # as `estimate_line` prints it
    return {s.id: start_with(project, s, times) for s in free}


def plan_was_shown(project: Project, item: Item) -> bool:
    """Whether a whole story's work order is the one its planning left on the main branch, where the person
    approved it with the story. One written or changed since, by any session, is shown before it is published."""
    def order(text):
        return "\n".join(line.rstrip() for line in text.partition("\n## Work order")[2].partition("\n## Close summary")[0].strip().split("\n"))
    main = main_branch(project)
    for ref in (f"{REMOTE}/{main}", main):
        found = git(project.root, "show", f"{ref}:./{project.rel(item.doc)}")
        if found.returncode == 0:
            return bool(order(item.text)) and order(found.stdout) == order(item.text)
    return False


def close_notes_published(project: Project, item: Item, rec: dict) -> bool:
    """Whether Close step 5's `publish review` has run on this branch: `next` ran it (kept across sessions,
    since the notes may be committed by hand, or need no commit at all), its commit, or a review line after it."""
    if close_review(item.text) or rec.get("published"):
        return True
    since = fork_point(project, f"{REMOTE}/{main_branch(project)}")
    subjects = git(project.root, "log", "--format=%s", f"{since}..HEAD").stdout.split("\n")
    return f"docs(slice): {item.id} close notes" in subjects


def next_me(project: Project) -> str:
    try:
        return resolve_owner(project, "")
    except SystemExit:
        return ""


def next_stage(project: Project, item: Item, skill: str | None, rec: dict) -> tuple:
    """(stage, detail) — where the slice is, read from its file, its branch and git, never from what a
    session said; `rec` (what `next` printed last) only where nothing else records a step: that the
    summary was shown (Plan step 5) and the close notes written (Close steps 2–4)."""
    if item.state == "dropped":
        return "dropped", ""
    if item.state == "closed":
        return "merge", ""
    here = current_branch(project)
    mine = here in (branch_of(item), slice_branch(item))
    if item.state == "planned":
        if not mine:
            return "claim", ""
        missing = work_order_missing(project, item)
        if missing:
            return "work order", "; ".join(missing)
        if design_due(project, item):
            return "design review", ""
        shown = rec.get("stage") == "summary" or (whole(project, item) and plan_was_shown(project, item))
        return ("publish open" if shown else "summary"), ""
    if skill == "slice-plan":
        return "planned", ""
    if not mine:
        return "branch", branch_of(item) or slice_branch(item)
    base = f"{REMOTE}/{main_branch(project)}"
    steps = slice_steps(item.text)
    if not steps:
        return "no steps", ""
    state = step_state(project, item, base)
    if state["wrong"]:
        return "wrong", "\n".join(state["wrong"])
    me = next_me(project)
    total = len([s for s in steps if s["n"]])
    if state["next"] <= total:
        if not me and not owner_of(item):
            return "who builds", ""
        if me and owner_of(item).lower() != me.lower():
            return "take", ""
        paths = step_paths(project)
        if paths and not documents_only(project, paths):
            return "commit", str(state["next"])
        return "step", str(state["next"])
    if skill in ("slice-build", "slice-open"):
        return "built", ""
    builder, closer = owner_of(item), unset_if_template(item.fm.get("closed_by"))
    if me and not (closer.lower() == me.lower() or (not closer and builder.lower() == me.lower())):
        return "take close", ""
    dirty = tree_changes(project)
    behind = git(project.root, "rev-list", "--count", f"HEAD..{base}").stdout.strip()
    code_dirty = [p for p in tree_changes(project) if not p.startswith("spry/")]
    published = close_notes_published(project, item, rec)
    if behind.isdigit() and int(behind) and not published:
        return "rebase", behind
    if code_dirty:
        return "uncommitted", ""
    if not published:
        return ("publish review" if rec.get("stage") == "close notes" else "close notes"), ""
    if close_review(item.text) is None:
        return "review", ""
    if break_found(item.text) is None and break_due(project, item, base, "HEAD"):
        return "review", "no `- Break review: <n>` line under `### Review`: the reviewer who tries to break it did not run"
    blocks = [line for level, line in merge_check(project, item.id, base)
              if level == "block" and ("falsify" in line or line.startswith("tidy-merge"))]
    if blocks:
        return "falsify", "; ".join(blocks)
    if dirty:
        return "commit documents", ""
    if state["fixups"]:
        return "squash", ""
    head = git(project.root, "rev-parse", "HEAD").stdout.strip()
    if not gate_green_on(project, head):
        return "gate", ""
    if suite_state(project, item)[0] and code_changed(project, base):
        return "every test", ""
    return "publish ready", ""


CONTEXT_STOP = "! this session carries "   # `context_stop`'s line, as an act prints it


def next_quiet(say, stops: list):
    """The acts' own `next:` lines name the old commands: `next` says what comes next itself. A line that
    stops the session (`slices.fresh_context`) is kept, so nothing is printed after it."""
    def out(line):
        line = str(line)
        if line.startswith("next: "):
            return
        line = line.split(" — next, ")[0]
        if line.startswith(CONTEXT_STOP):
            stops.append(line)
        say(line)
    return out


def next_act(project: Project, item: Item, stage: str, skill: str | None, owner: str | None,
             say, stops: list) -> int | None:
    """Do a stage the tool can do itself — the bookkeeping `publish`, `take` and `step` did — and return its
    exit code; None for a stage that is the agent's to do."""
    quiet = next_quiet(say, stops)
    if stage == "publish open":
        return publish(project, item.id, "open", owner, quiet, build=skill == "slice-open")
    if stage == "take":
        return take(project, item.id, "build", say=quiet)
    if stage == "take close":
        return take(project, item.id, "close", say=quiet)
    if stage == "commit":
        return step_command(project, item.id, None, True, False, False, say=quiet)
    if stage == "publish review":
        return publish(project, item.id, "review", None, quiet)
    if stage == "commit documents":
        commit_docs(project, tree_changes(project), f"docs(slice): {item.id} review and falsify", quiet)
        say_left_out(project, quiet)
        return 0
    if stage == "squash":
        return step_command(project, item.id, None, False, False, True, say=quiet)
    if stage == "publish ready":
        return publish(project, item.id, "ready", None, quiet)
    return None


def next_action(project: Project, item: Item, stage: str, detail: str, rec: dict) -> tuple:
    """(headline, lines, then) for a stage that is the agent's: what to do, what to read for it, and what
    to run after — `None` for then when the session stops here."""
    sid, again = item.id, f"`spry.py next {item.id}`"
    main = f"{REMOTE}/{main_branch(project)}"
    if stage == "claim":
        return ("claim it", [f"Plan step 0: nobody plans {sid} until it is claimed."], f"`spry.py next {sid} --claim`")
    if stage == "work order":
        lines = ["Plan steps 1–3: read what the brief names, write every `###` under `## Work order`, then the "
                 "conflict check (`spry.py plan related <slice file>`, `brief " + sid + " --guides`)."]
        if rec.get("stage") == "work order":
            lines.append(f"! not written yet: {detail}")
        return "write the work order", lines, again
    if stage == "design review":
        effort = slices_word(project, "review_effort")
        return ("the design review", ["Plan step 4: one new `spry:reviewer` agent reads the work order, given only "
                                      "what the step names; verify each finding, then record `### Design review`."]
                + ([f"Start it at effort `{effort}` (`slices.review_effort`)."] if effort != "session" else []), again)
    if stage == "summary":
        return ("show the summary and the plan",
                ["Plan step 5: show them; ask to approve only when the plan does something hard to undo, departs "
                 "from the story, or the design review left a Blocker. A document it adds near its budget is "
                 "compacted first (`spry.py kit proc --for compact`).",
                 f"When nothing waits on the person, {again} publishes it: the work order committed and pushed, "
                 "a draft PR."], again)
    if stage == "branch":
        return ("switch to its branch", [f"`git fetch`, `git switch {detail}` — in another worktree, work there (the "
                                         "person's `/spry:worktree`); never a new branch."], again)
    if stage == "who builds":
        return ("who builds it", ["Build step 1: git names no team member at this clone — ask who builds it, then "
                                  f"`spry.py slice take {sid} --owner <name>`."], again)
    if stage == "step":
        steps = [s for s in slice_steps(item.text) if s["n"]]
        k = int(detail)
        step = steps[k - 1]
        lines = [f"Build step 3 · step {k} of {len(steps)}: {step['title']}",
                 "Covers: " + (", ".join(step["covers"] or []) or "—")] + list(step["plan"])
        lines.append(f"Build this step only, as *While building* says. Then {again} commits it: the formatter, "
                     "the fast checks" + (", the step's test files" if step_tests_on(project) else "")
                     + (", the tests of the code it changed" if step_related_on(project) else "")
                     + ", then `" + f"{sid} step {k}: <title>`. Never `git commit` code by hand.")
        return f"build step {k}", lines, again
    if stage == "rebase":
        return ("rebase", [f"Close step 1: `{main}` has {detail} commit{'s' if detail != '1' else ''} this branch "
                           f"lacks — `git rebase {main}`, then `spry.py gate --fast`."], again)
    if stage == "uncommitted":
        return ("commit first", ["The tree has uncommitted changes outside `spry/`: a fix is `git commit "
                                 "--fixup=<its step's commit>` (`spry.py slice step " + sid + " --ranges` names each)."], again)
    if stage == "close notes":
        return ("write the close notes",
                ["Close steps 2–4: `What changed` (only where the diff differs from the plan), the proof of every "
                 "criterion in `covers`, and the follow-ups — `spry.py plan new …`; a decision or pattern: `spry.py kit proc "
                 "--for record`.", f"Then {again} publishes them for the review: committed, pushed, the PR body "
                 "replaced; the PR stays a draft."], again)
    if stage == "review":
        said = []
        if detail:   # the others are done and recorded: this one alone is left
            said = reviewer_lines(project, item, main, "HEAD")
            return ("the break review", ["! " + detail + ".", "The other reviewers are done: start none of them again. One new `spry:reviewer` "
                                         "agent, given only its line below; verify each finding on its line, fix the accepted ones with `git "
                                         "commit --fixup=<its step's commit>`, and add `- Break review: <n> found by it alone` under "
                                         "`### Review`."] + said, again)
        step_command(project, sid, None, False, True, False, say=said.append)
        return ("the review", ["Close step 5: a new `spry:reviewer` agent for each line below — never this session "
                               "or a fork of it — given only its target. Verify every finding on its line, show them, "
                               "and record `### Review` in the close summary. Each fix is `git commit --fixup=<its "
                               "step's commit>`."] + said
                + (["Record the one who breaks it under `### Review` too: `- Break review: <n> found by it alone`."]
                   if any(line.startswith("break it") for line in said) else [])
                + ["The review's own steps: `spry.py kit proc --for review`."], again)
    if stage == "falsify":
        lines = ["Close step 6: `spry.py falsify suggest " + sid + "`, keep every control it drafts and narrow each "
                 "`expect`; then `falsify run .spry/falsify/" + sid + ".json --dry-run`, and again with `--record "
                 + sid + "`. Commit the table."]
        if detail:
            lines.append("! " + detail)
        return "falsify", lines, again
    if stage == "gate":
        return ("the gate", ["Close step 7: `spry.py gate` — red → fix it (a fixup of its step), and run it again: "
                             "it repeats only what the fix could change."], again)
    if stage == "every test":
        usual = suite_usual(project)
        return ("every test, once", ["`spry.py tests --all`, in the background" + (f", about {duration(usual)}" if usual else "")
                                     + ": the gate runs only the tests the change affects. A test this change broke → fix it (a "
                                     "fixup of its step). One that failed before the change → a line under `What changed`, and "
                                     "the bug it is."], again)
    if stage == "wrong":
        return "the steps' commits are wrong", [f"✗ {line}" for line in detail.split("\n")], again
    if stage == "no steps":
        return ("no steps", [f"{sid} has no `### Steps` — a work order written before slices had steps: "
                             "run its skills by hand"], None)
    if stage == "planned":
        return ("stop — the work order is published",
                [f"[Run] /clear, then /spry:slice-build {sid} — anyone's, on any model."], None)
    if stage == "built":
        return ("stop — every step is committed",
                [f"[Run] /clear, then /spry:slice-close {sid} (`/model` first to close on a larger one)."], None)
    if stage == "merge":
        return ("closed — the merge",
                [f"Close step 9: on the review's answer *a* (or *a* taken under `merge.ask`), /spry:merge {sid} now; "
                 "otherwise tell the person the PR is ready for it."], None)
    if stage == "dropped":
        return "dropped", [f"{sid} is dropped: nothing to do"], None
    raise SystemExit(f"next: no action for `{stage}`")


def next_pick(project: Project, skill: str | None) -> Item | None:
    """The slice this session works on when none is named: the open one this branch builds."""
    here = current_branch(project)
    for item in project.items.values():
        if item.type == "slice" and item.state in ("planned", "open", "closed") and here and here in (branch_of(item), slice_branch(item)):
            return item
    if skill == "slice-build":
        for row in backlog(project)["progress"]:
            if row[2] == "needs a builder":
                return row[0]
    return None


def next_claim(project: Project, slice_id: str | None, say=print) -> str | None:
    """`next --claim`: the slice named, or the first ready one by `order:` and then the plan order,
    claimed in one call. One someone else claimed first is passed over for the next, saying so; the
    tie-break is the tool's, so two sessions never weigh the same rows."""
    if slice_id:
        rows = [(project.items[slice_id], [])] if slice_id in project.items else []
        if not rows:
            raise SystemExit(f"no slice {slice_id}")
    else:
        listed = backlog(project)
        rows = listed["ready"]
        for row in listed["progress"]:
            if row[2] == "needs a builder":
                say(f"– {row[0].id} is planned and waits for a builder: `/spry:slice-build {row[0].id}`")
        if not rows:
            say("nothing is ready to claim — `spry.py plan backlog` says what waits")
            return None
    if slice_id and current_branch(project) in (branch_of(rows[0][0]), slice_branch(rows[0][0])):
        say(f"✓ {slice_id} is claimed already: this tree is on its branch")
        return slice_id
    shared = branch_claims(project)
    planner = resolve_owner(project, "") if shared else None
    for item, _late in rows:
        try:
            branch = claim(project, item.id, None, switch=True, planner=planner)
        except SystemExit as e:
            if slice_id or f"{item.id} is taken" not in str(e):
                raise
            say(f"– {item.id} was claimed first: {e}")
            project = Project(project.root)
            continue
        said = order_said(item) if not slice_id else "named"
        say(f"✓ {item.id} claimed" + (f" by {planner}" if planner else "") + f"; branch `{branch}` — {said}")
        return item.id
    say("✗ every ready slice was claimed first — `spry.py plan backlog` says what is left")
    return None


def order_said(item: Item) -> str:
    """Why `next --claim` chose a slice, in one line."""
    for node in [item] + item.ancestors():
        if order_of(node) is not None:
            who = "it" if node is item else f"its {node.type} {node.id}"
            return f"{who} is {ordinal(order_of(node))} in `order:`; nothing blocks it"
    return "the first ready slice in plan order; nothing blocks it"


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def conduct(project: Project, slice_id: str | None, skill: str | None = None, claim_it: bool = False,
            owner: str | None = None, say=print) -> int:
    """`spry.py next [SL-n]`: the slice's next action and what to read for it. Run again after the action,
    it checks the action was done, records how long it took, and does the bookkeeping that follows —
    the claim, the work order published, the build taken, each step committed, the close notes, the
    fixups folded, the PR made ready — until the next thing is the agent's, or the session stops.
    0 an action or a stop printed · 1 refused or red."""
    if claim_it:
        here = None if slice_id else next_pick(project, None)
        slice_id = next_claim(project, slice_id or (here.id if here else None), say)
        if slice_id is None:
            return 1
        project = Project(project.root)
    item = project.items.get(slice_id) if slice_id else next_pick(project, skill)
    if item is None or item.type != "slice":
        if slice_id:
            raise SystemExit(f"no slice {slice_id}")
        say("no slice named, and none open on this branch — `spry.py next SL-<n>`, or `next --claim` for the "
            "first ready one")
        return 1
    sid = item.id
    wrong = next_wrong_skill(project, item, skill)
    if wrong:
        say(f"! {wrong}")
        return 1
    before_meet(project)
    rec = next_record(project, sid)
    if skill:   # `--as` starts a session: nothing it was told before holds, only what the tool did
        rec = {"skill": skill, **({"published": True} if rec.get("published") else {})}
    if skill:
        told = brief(project, sid, False, skill)
        say(told.rstrip("\n"))
        if told.startswith("! "):   # past `slices.fresh_context`: the brief said to stop
            return 0
        say("")
        next_save(project, sid, rec)   # an act refused below leaves the session's skill for the next call
    stops: list = []
    for _ in range(NEXT_LOOPS):
        item = project.items[sid]
        stage, detail = next_stage(project, item, skill or rec.get("skill"), rec)
        code = next_act(project, item, stage, skill or rec.get("skill"), owner, say, stops)
        if code:
            return code   # refused or red: the action stands, and is logged once it is done
        if rec.get("stage") and rec["stage"] != stage and rec.get("at"):
            pace_log(project, "next", time.time() - float(rec["at"]), slice=sid, action=rec["stage"])
            rec = {k: rec[k] for k in ("skill", "published") if k in rec}
        if stage == "publish review":
            rec["published"] = True
            next_save(project, sid, rec)
        if code is None:
            break
        if stops:
            return 0
        project = Project(project.root)
    else:
        raise SystemExit(f"next: {sid} did not settle after {NEXT_LOOPS} acts — `spry.py next {sid}` again")
    headline, lines, then = next_action(project, item, stage, detail, rec)
    say(f"{sid} · {headline}")
    for line in lines:
        say(line)
    if then:
        say(f"then: {then}")
    if stage == "wrong":
        next_save(project, sid, rec)   # the session's skill and what was told stand, for after the fix
    elif then:
        same = rec.get("stage") == stage
        next_save(project, sid, {**rec, "stage": stage, "at": rec["at"] if same and rec.get("at") else time.time(), "asked": time.time(),
                                 "skill": skill or rec.get("skill")})
    else:
        try:
            os.remove(native(next_record_path(project, sid)))
        except OSError:
            pass
    return 0


def next_wrong_skill(project: Project, item: Item, skill: str | None) -> str | None:
    """A session started for one phase never does another's work: a build never plans, a close never builds."""
    if skill == "slice-build" and item.state == "planned":
        return (f"{item.id} is still planned — " + (f"`/spry:slice-open {item.id}` claims it and builds it: its work order came with the plan"
                if whole(project, item) and not work_order_missing(project, item) else f"`/spry:slice-plan {item.id}` comes first"))
    if skill == "slice-build" and item.state in ("closed", "dropped"):
        return f"{item.id} is {item.state}"
    if skill in ("slice-plan", "slice-open") and item.state != "planned":
        return (f"{item.id}'s work order is published — `/spry:slice-build {item.id}` builds it" if item.state == "open"
                else f"{item.id} is {item.state}")
    if skill == "slice-close":
        if item.state == "planned":
            return f"{item.id} is still planned — `/spry:slice-plan {item.id}` comes first"
        steps = [s for s in slice_steps(item.text) if s["n"]]
        if item.state == "open" and steps and current_branch(project) in (branch_of(item), slice_branch(item)):
            state = step_state(project, item, f"{REMOTE}/{main_branch(project)}")
            if state["next"] and state["next"] <= len(steps):
                return f"step {state['next']} of {len(steps)} is not committed — `/spry:slice-build {item.id}` first"
    return None


def args_next(p):
    p.add_argument("slice", nargs="?", help="the slice; none → the open one on this branch, or with --claim the first "
                                            "ready one. A type (story, slice, …) prints its next free ID, as before")
    p.add_argument("--as", dest="skill", choices=NEXT_SKILLS, help="the skill this session runs: its brief and "
                   "procedure first, and the phase it stops at")
    p.add_argument("--claim", action="store_true", help="claim the slice first: the one named, or the first ready "
                   "by `order:`, then the plan order — saying why")
    p.add_argument("--owner", help="who builds it, when known, as the work order is published")


def cmd_next(project, args) -> int:
    tell_hooks_silent(project)
    if args.slice and args.slice in project.ids and not args.skill and not args.claim:
        print(next_id(project, args.slice))   # `next <type>`: the next free ID, until 2.0 moves it
        return 0
    return conduct(project, args.slice, args.skill, args.claim, args.owner)


command("next", "a slice's next action and what to read for it; run again after it, it checks and records it "
                "(`next <type>`: the next free ID)", args_next, cmd_next)
