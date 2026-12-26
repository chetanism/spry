# ---------------------------------------------------------------- pace (§17)

PACE_VERSION = 6
# Every second of active time gets one of these; `away` is left out of every total.
PACE_KINDS = (("agent", "the agent, thinking and writing"), ("gate", "gate"), ("falsify", "falsify"),
              ("tests", "tests outside the gate"), ("fast", "fast checks outside the gate"),
              ("spry", "other spry commands"), ("git", "git"), ("gh", "gh"), ("stack", "local services"),
              ("polling", "polling loops"), ("files", "file tools"), ("subagent", "subagents waited on"),
              ("tool", "other tools"), ("you", "waiting on you"), ("question", "a question to you"),
              ("elsewhere", "you, busy in another session"), ("background", "waiting on a background task"),
              ("session", "waiting on another session"), ("lock", "waiting for the check lock"),
              ("wake", "waiting on a scheduled wake-up"))
PACE_LABEL = dict(PACE_KINDS)
PACE_GROUPS = (("agent", ("agent",)), ("checks", ("gate", "falsify", "tests", "fast")),
               ("other tools", ("spry", "git", "gh", "stack", "polling", "files", "tool")),
               ("subagents", ("subagent",)),
               ("you", ("you", "question")), ("you elsewhere", ("elsewhere",)),
               ("waits", ("background", "session", "lock", "wake")))
PACE_PHASES = ("open", "build", "close", "review", "fixes", "merge", "other")
PACE_FLAGS = default("pace.flags")
PACE_LONE_MIN = 20   # requests that called a tool, before the share of reads in a row is worth a flag
PACE_LIMIT = 590       # a tool call this long ran into the agent's 10-minute limit
PACE_OTHER = re.compile(r'^\{"type":\s*"(?!(?:user|assistant|system)")')  # a record pace never reads, by its first key
PACE_GATE_STEP = re.compile(r"^([✓✗]) (.+?) · ([\d.]+)s", re.M)
PACE_ORDER = ("gate", "falsify", "tests", "fast", "polling", "spry", "stack", "gh", "git")
# Spend is in input-token equivalents: what each kind of token costs against one fresh input token.
# These are the usual price ratios, not looked-up prices — `pace.token_weights` replaces any of them.
PACE_WEIGHTS = default("pace.token_weights")
PACE_BUCKETS = tuple(default("pace.buckets"))   # changed lines: where one size bucket ends and the next starts
PACE_AGENTS = ("build", "design review", "review", "fix", "tests", "other")   # what a subagent was for
PACE_LAUNCHED = re.compile(r"async agent launched.*?\bagentId:\s*([\w-]+)", re.I | re.S)
PACE_HAND_BACK = "[Subagent hand-back]"


def pace_config(project: Project) -> dict:
    conf = project.config.get("pace") or {}
    flags = {**PACE_FLAGS, **(conf.get("flags") or {})}
    try:
        weights = {**PACE_WEIGHTS, **{k: float(v) for k, v in (conf.get("token_weights") or {}).items() if k in PACE_WEIGHTS}}
        buckets = sorted({int(b) for b in conf.get("buckets") or PACE_BUCKETS if int(b) > 0})
    except (TypeError, ValueError, AttributeError):
        raise SystemExit("spry.config.json: pace.token_weights takes a number for each kind of token, "
                         "and pace.buckets a list of line counts")
    return {"away": float(conf.get("away", default("pace.away"))) * 60, "logs": list(conf.get("logs") or []), "flags": flags,
            "weights": weights, "buckets": buckets or list(PACE_BUCKETS)}


def pace_root(project: Project) -> str:
    """The project's folder in the main checkout, so every worktree of one clone shares one step log."""
    done = git(project.root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    common = done.stdout.strip() if done.returncode == 0 else ""
    if os.path.basename(common) != ".git":
        return project.root
    return os.path.join(os.path.dirname(common), git_prefix(project.root))


def pace_home(project: Project) -> str:
    return os.path.join(pace_root(project), ".spry", "pace")


def pace_log(project: Project, command: str, seconds: float, **fields) -> None:
    """One line in `.spry/pace/steps.jsonl` for a step spry ran. Never fails the command it times."""
    try:
        branch = git(project.root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        home = pace_home(project)
        os.makedirs(native(home), exist_ok=True)
        line = json.dumps({"at": round(time.time(), 1), "branch": branch, "command": command,
                           "seconds": round(seconds, 1), **fields})
        with open(native(os.path.join(home, "steps.jsonl")), "a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
    except (OSError, ValueError, subprocess.SubprocessError):
        pass


def pace_segments(command: str):
    """The simple commands in a shell line, each as its words, heredoc bodies and env prefixes dropped."""
    command = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n.*?\n\1\b", " ", command, flags=re.S)
    for part in re.split(r"&&|\|\||;|\||\n|\(|\)|\bdo\b|\bthen\b", command):
        words = part.split()
        while words and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]) or words[0] in ("export", "env", "time", "exec", "sudo", "{")):
            words = words[1:]
        if words:
            yield words


def pace_word_kind(words: list) -> str | None:
    head = words[0].split("/")[-1]
    rest = " ".join(words[1:6])
    spry_tool = re.compile(r"(spry|writ)(\.py)?$")
    if spry_tool.search(head) or (head.startswith("python") and len(words) > 1 and spry_tool.search(words[1])):
        sub = next((w for w in words[1:] if not w.startswith("-") and not spry_tool.search(w) and "/" not in w), "")
        return {"gate": "gate", "falsify": "falsify"}.get(sub, "spry")
    if head in ("until", "while", "sleep") or (head == "for" and "sleep" in words):
        return "polling"
    package = head in PACE_PACKAGE_HEADS
    script_test = "|".join(PACE_PACKAGE_TEST + ("test", r"test:\S+", "e2e", "falsify"))
    script_fast = "|".join(("lint", "typecheck") + PACE_PACKAGE_FAST + ("format", "check-types"))
    if head in PACE_RUNNERS or (package and re.search(r"(^|\s)(" + script_test + r")\b", rest)):
        return "falsify" if "falsify" in rest else "tests"
    if head in PACE_TEST_HEADS and rest.startswith("test"):
        return "tests"
    if head in PACE_FAST_TOOLS or (package and re.search(r"\b(" + script_fast + r")\b", rest)):
        return "fast"
    if head in ("docker", "docker-compose"):
        return "stack"
    if head in ("gh", "git"):
        return head
    return None


def pace_bash_kind(command: str) -> str:
    """A shell line's kind: the costliest kind of any command in it."""
    kinds = {pace_word_kind(w) for w in pace_segments(command)} - {None}
    return next((k for k in PACE_ORDER if k in kinds), "tool")


def pace_runs_suite(command: str, suite: list) -> bool:
    """A simple command in `command` is one of `suite` exactly, give or take a redirection: a run
    filtered to a package or a file is not the whole suite."""
    for words in pace_segments(command):
        words = [w for w in words if not re.match(r"^\d?>", w)]
        if words[:1] and words[0] in PACE_STRIP_HEADS:
            words = words[1:]
        if " ".join(words) in suite:
            return True
    return False


def pace_head(command: str) -> str:
    """A command's first line, short, without `NAME=value` words or a bearer token — what is kept."""
    line = command.strip().split("\n")[0] if command.strip() else ""
    line = " ".join(w for w in line.split() if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w))
    return re.sub(r"(?i)(bearer|token)\s+\S+", r"\1 …", line)[:100]


def pace_tool_kind(block: dict) -> str:
    name, given = block.get("name", ""), block.get("input") or {}
    if name == "Bash":
        return pace_bash_kind(str(given.get("command", "")))
    if name in ("Agent", "Task"):
        return "subagent"
    if name in ("Edit", "Write", "Read", "Grep", "Glob", "NotebookEdit", "MultiEdit"):
        return "files"
    if name == "AskUserQuestion":
        return "question"
    if name in ("Monitor", "TaskOutput", "BashOutput"):
        return "background"
    return "tool"


PACE_READS = {"cat", "head", "tail", "grep", "egrep", "rg", "ls", "find", "wc", "jq", "sed", "awk", "tree", "stat",
              "file", "less", "diff", "sort", "uniq", "cut", "tr", "column", "nl", "echo", "printf", "pwd", "which", "true"}
PACE_GIT_READS = {"log", "show", "diff", "status", "grep", "blame", "ls-files", "ls-tree", "rev-parse", "branch",
                  "merge-base", "cat-file", "describe", "shortlog", "reflog"}


def pace_bash_reads(command: str) -> bool:
    """Does the shell line only read — `cat`, `grep`, `sed -n`, `git log` and the like, writing no file?
    Unsure is no: the count it feeds errs low, never high."""
    if re.search(r"(?<![0-9&])>(?!&|\s*/dev/null)|\btee\b|<<", command):
        return False   # output into a file, or a heredoc (a script, often one that writes)
    found = False
    for words in pace_segments(command):
        head = words[0].split("/")[-1]
        if head == "git":
            rest = words[1:]
            while rest[:1] == ["-C"] or (rest and rest[0].startswith("-")):
                rest = rest[2:] if rest[0] == "-C" else rest[1:]
            sub, args = (rest[0], rest[1:]) if rest else ("", [])
            if sub not in PACE_GIT_READS or (sub == "branch" and any(not a.startswith("-") for a in args)):
                return False   # `git branch <name>` makes one
        elif head not in PACE_READS or (head == "sed" and any(w.startswith("-i") for w in words)) \
                or (head == "find" and any(w in ("-delete", "-exec", "-execdir") for w in words)):
            return False
        found = True
    return found


def pace_lone_kind(block: dict) -> str:
    """What a tool call is, finer than its kind: a file tool by its name (Read, Edit, Grep), a shell
    line by the kind of command in it, or `Bash read` when it only reads — so the lone calls that most
    need batching can be named."""
    name = str(block.get("name", "") or "tool")
    if name == "Bash":
        command = str((block.get("input") or {}).get("command", ""))
        return "Bash read" if pace_bash_reads(command) else "Bash " + pace_bash_kind(command)
    return name


PACE_READ_KINDS = {"Read", "Grep", "Glob", "Bash read", "WebFetch", "WebSearch"}
PACE_KNOWLEDGE = re.compile(r"(?:^|[\s/'\"])spry/knowledge/")   # a read of the project's knowledge files


def pace_is_review(block: dict) -> bool:
    given = block.get("input") or {}
    text = f"{given.get('description', '')} {given.get('subagent_type', '')} {str(given.get('prompt', ''))[:400]}"
    return block.get("name") in ("Agent", "Task") and bool(re.search(r"\breview", text, re.I))


def pace_agent_kind(said: str) -> str:
    """What a subagent was for, from the description it was started with: the first of these words."""
    text = said.lower()
    if re.search(r"\bdesign[- ]review", text):
        return "design review"
    first = re.search(r"\b(review|fix|build|implement|test|falsify|survivor)", text)
    if not first:
        return "other"
    return {"review": "review", "fix": "fix", "build": "build", "implement": "build"}.get(first.group(1), "tests")


def pace_phase_of(skill: str) -> str | None:
    name = skill.split(":")[-1].lstrip("/").strip()
    return {"slice-open": "open", "slice-plan": "open", "slice-build": "build", "slice-close": "close",
            "merge": "merge"}.get(name)


def pace_text(content) -> str:
    if isinstance(content, str):
        return content
    return " ".join(str(c.get("text", "")) for c in content or [] if isinstance(c, dict))


def pace_stamp(text: str) -> float:
    from datetime import datetime
    return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def pace_records(path: str):
    """The user, assistant and system records of a session log, oldest first; others skipped unread."""
    with open(native(path), encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if PACE_OTHER.match(line):
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if not isinstance(record, dict) or record.get("type") not in ("user", "assistant", "system"):
                continue
            try:
                record["_t"] = pace_stamp(str(record.get("timestamp")))
            except ValueError:
                continue
            message = record.get("message") if isinstance(record.get("message"), dict) else {}
            content = message.get("content")
            if not isinstance(content, str):  # a record of an unexpected shape loses its content, not the log
                message["content"] = [c for c in content if isinstance(c, dict)] if isinstance(content, list) else []
            record["message"] = message
            if not isinstance(record.get("origin"), dict):
                record["origin"] = {}
            yield record


def pace_branch_entry() -> dict:
    return {"kinds": {}, "phases": {}, "first": None, "last": None, "prompts": 0, "questions": 0,
            "compactions": 0, "gates": [], "limit": 0, "slowest": [], "suite": 0,
            "tokens": {}, "phase_tokens": {}, "requests": 0, "peak": 0, "close": None, "tool_requests": 0, "lone": 0,
            "lone_kinds": {}, "batchable": 0, "knowledge": 0}


def pace_usage(record: dict, seen: set) -> dict | None:
    """The tokens of one request to the model, counted once: the log holds a record per content
    block, and each repeats the whole request's usage."""
    usage = record["message"].get("usage")
    ident = record.get("requestId") or record["message"].get("id")
    if not isinstance(usage, dict) or (ident is not None and ident in seen):
        return None
    seen.add(ident)

    def count(value):
        return value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0
    made = usage.get("cache_creation") if isinstance(usage.get("cache_creation"), dict) else None
    # A cache write with no lifetime given is counted at the 5-minute rate, the API's default.
    return {"input": count(usage.get("input_tokens")), "cache_read": count(usage.get("cache_read_input_tokens")),
            "cache_write_5m": count(made.get("ephemeral_5m_input_tokens")) if made else count(usage.get("cache_creation_input_tokens")),
            "cache_write_1h": count(made.get("ephemeral_1h_input_tokens")) if made else 0,
            "output": count(usage.get("output_tokens"))}


def pace_context(used: dict) -> float:
    """What the model read for one request: everything sent, cached or not."""
    return sum(v for k, v in used.items() if k != "output")


def pace_read_log(path: str, away: float, suite: list) -> dict:
    """What one Claude Code session log says, per git branch: seconds by kind and by phase, and the
    events pace counts. A gap between two records takes the kind of what filled it: a tool still
    running, the agent writing, or a wait — on you only once the agent's turn has ended."""
    branches, prompts, you_gaps, checks = {}, [], [], []
    pending = {}    # tool_use id → (start, kind, head, gate fast flag or None, review, agent: is it a review, or None)
    background = set()  # background tasks started and not yet reported finished, by tool_use id
    own, started = {}, set()   # subagents this session started: {id: is a review} still working, and every id
    agents = pace_subagents(path, away)
    worked_until = {a[5]: a[6] for a in agents}   # a subagent that never reported stops counting where its own log ends
    prev, branch, ended, phase = None, "", True, "other"
    turn = phase_turn = 0   # a phase set in this turn follows the agent to a new branch; an older one does not
    requests = set()
    calls = {}       # request → [branch, tool calls it made, the first call's kind]
    knowledge = set()   # tool_use ids of reads of `spry/knowledge/`, until their results come
    timeline = []    # [time, phase] each time the phase changed — the phase a subagent started in

    def entry(name):
        return branches.setdefault(name or "", pace_branch_entry())

    for record in pace_records(path):
        t = record["_t"]
        kind_of_record = record["type"]
        origin = record["origin"].get("kind")
        message = record["message"]
        content = message.get("content")
        # A subagent hands its report back as a message from another session, and as a task notice.
        sender = mine = None
        if origin == "peer":
            sender = record["origin"].get("senderTaskId") or record["origin"].get("from")
            mine = sender in started or PACE_HAND_BACK in pace_text(content)[:400]
        elif origin == "task-notification":
            named = re.search(r"<task-id>(.*?)</task-id>", pace_text(content))
            sender = named.group(1) if named else None
            mine = sender in started
        if prev is not None and t > prev:
            gap = t - prev
            if pending:
                kind = min(pending.values(), key=lambda v: v[0])[1]
                kind = "away" if kind == "question" and gap > away else kind
            elif kind_of_record == "assistant":
                kind = "agent"
            elif mine:
                kind = "subagent"   # however long it worked: the slice was not idle
            elif gap > away:
                kind = "away"
            elif record.get("subtype") == "scheduled_task_fire":
                kind = "wake"
            elif origin == "peer":
                kind = "session"
            elif ended and any(worked_until.get(ident, t) > prev for ident in own):
                kind = "subagent"
            elif origin == "task-notification" or (ended and background):
                kind = "background"
            elif not ended:
                kind = "agent"
            else:
                kind = "you"
            spot = entry(branch)
            spot["kinds"][kind] = spot["kinds"].get(kind, 0) + gap
            if kind != "away":
                cell = spot["phases"].setdefault(phase, {})
                cell[kind] = cell.get(kind, 0) + gap
                spot["first"] = prev if spot["first"] is None else min(spot["first"], prev)
                spot["last"] = t if spot["last"] is None else max(spot["last"], t)
            if kind == "you":
                you_gaps.append([prev, t, branch, phase])
        if record.get("gitBranch") and record["gitBranch"] != branch:
            branch = record["gitBranch"]
            phase = phase if phase_turn == turn else "other"
        spot = entry(branch)
        if kind_of_record == "assistant":
            made = sum(1 for b in content if b.get("type") == "tool_use") if isinstance(content, list) else 0
            if made:
                first = next(b for b in content if b.get("type") == "tool_use")
                calls.setdefault(record.get("requestId") or message.get("id") or id(record),
                                 [branch, 0, pace_lone_kind(first)])[1] += made
            for block in content if isinstance(content, list) else []:
                if block.get("type") != "tool_use":
                    continue
                given = block.get("input") or {}
                kind = pace_tool_kind(block)
                command = str(given.get("command", ""))
                if block.get("name") == "Skill" and pace_phase_of(str(given.get("skill", ""))):
                    phase, phase_turn = pace_phase_of(str(given.get("skill", ""))), turn
                elif kind == "question":
                    spot["questions"] += 1
                elif block.get("name") == "Bash":
                    if re.search(r"\blink\b.*--pr\b|\bpublish\s+\S+\s+open\b", command):
                        phase, phase_turn = "build", turn
                    elif re.search(r"\bmerge-(?:check|ready|finish)\b", command):
                        phase, phase_turn = "merge", turn
                    if pace_runs_suite(command, suite):
                        spot["suite"] += 1
                review = pace_is_review(block)
                if review:
                    phase, phase_turn = "review", turn
                if given.get("run_in_background"):
                    background.add(block.get("id"))
                    kind = "tool"
                head = pace_head(command) or block.get("name", "")
                if PACE_KNOWLEDGE.search(str(given.get("file_path", "")).replace("\\", "/") if block.get("name") == "Read" else
                                         command if block.get("name") == "Bash" and pace_bash_reads(command) else ""):
                    knowledge.add(block.get("id"))
                gate_fast = ("--fast" in command or "--failed" in command) if kind == "gate" else None
                pending[block.get("id")] = (t, kind, head, gate_fast, review and not given.get("run_in_background"),
                                            review if block.get("name") in ("Agent", "Task") else None)
            used = pace_usage(record, requests)
            if used:
                pace_add(spot["tokens"], used)
                pace_add(spot["phase_tokens"].setdefault(phase, {}), used)
                spot["requests"] += 1
                spot["peak"] = max(spot["peak"], pace_context(used))
                if phase == "close" and spot["close"] is None:
                    spot["close"] = [t, pace_context(used)]
            ended = message.get("stop_reason") == "end_turn" and not pending
        elif kind_of_record == "user" and isinstance(content, list) and any(c.get("type") == "tool_result" for c in content if isinstance(c, dict)):
            for c in content:
                if isinstance(c, dict) and c.get("tool_use_id") in knowledge:   # what the read gave back, in lines
                    knowledge.discard(c["tool_use_id"])
                    spot["knowledge"] += len(pace_text(c.get("content")).strip().split("\n"))
                if not isinstance(c, dict) or c.get("type") != "tool_result" or c.get("tool_use_id") not in pending:
                    continue
                start, kind, head, gate_fast, review, agent = pending.pop(c["tool_use_id"])
                seconds = t - start
                launched = PACE_LAUNCHED.search(pace_text(c.get("content"))[:600]) if agent is not None else None
                if launched:   # it works on while the session does: the wait for it is counted when it hands back
                    own[launched.group(1)] = agent
                    started.add(launched.group(1))
                    background.discard(c["tool_use_id"])
                    review = False
                if kind in ("gate", "falsify"):   # its wait for the check lock is matched in pace_slices
                    checks.append([start, t, branch, phase, kind])
                if seconds >= PACE_LIMIT and kind not in ("question", "you"):
                    spot["limit"] += 1
                if kind not in ("question",):
                    spot["slowest"] = sorted(spot["slowest"] + [[round(seconds, 1), kind, head]], reverse=True)[:5]
                if gate_fast is not None:
                    out = pace_text(c.get("content"))
                    steps = {m.group(2): float(m.group(3)) for m in PACE_GATE_STEP.finditer(out)}
                    if steps:
                        spot["gates"].append({"at": start, "fast": gate_fast, "ok": "✗" not in out,
                                              "tests": any("test" in s for s in steps) or "tests-only" in out,
                                              "retried": "quiet retry" in out, "steps": steps})
                if review:
                    phase = "fixes"
        elif kind_of_record == "user":
            text = pace_text(content)
            if mine:
                was_review = own.pop(sender, None)
                if (was_review or sender is None) and phase == "review" and not any(own.values()):
                    phase = "fixes"   # the last review agent has reported
            named = re.search(r"<command-name>(.*?)</command-name>", text)
            if origin == "human":
                turn += 1
            if named and pace_phase_of(named.group(1)):
                phase, phase_turn = pace_phase_of(named.group(1)), turn
            if named:
                if named.group(1).strip() == "/compact":
                    spot["compactions"] += 1
            if origin == "human":
                spot["prompts"] += 1
                prompts.append(t)
                pending.clear()
                ended = False
            elif origin == "task-notification":
                finished = re.search(r"<tool-use-id>(.*?)</tool-use-id>", text)
                if finished:
                    background.discard(finished.group(1))
                elif background:
                    background.pop()
                if phase == "review" and not any(own.values()):
                    phase = "fixes"
            if "[Request interrupted" in text:
                pending.clear()
                ended = True
        elif kind_of_record == "system":
            subtype = record.get("subtype")
            if subtype == "local_command":
                ended = True
                background.clear()  # `/clear` stops what the session had running
            elif subtype == "turn_duration":
                ended = ended or not pending
            elif subtype == "compact_boundary":
                spot["compactions"] += 1
        if not timeline or timeline[-1][1] != phase:
            timeline.append([t, phase])
        prev = t if prev is None else max(prev, t)  # a record a few ms out of order is not counted twice
    last_read = {}   # branch → the request before was one call that only read
    for name, made, kind in calls.values():
        entry(name)["tool_requests"] += 1
        entry(name)["lone"] += made == 1
        if made == 1:
            entry(name)["lone_kinds"][kind] = entry(name)["lone_kinds"].get(kind, 0) + 1
        # One read right after another: the two could have gone in one request. A read after an edit or
        # a run may need what it did, so only reads in a row count.
        reads = made == 1 and kind in PACE_READ_KINDS
        entry(name)["batchable"] = entry(name).get("batchable", 0) + (reads and last_read.get(name, False))
        last_read[name] = reads
    import bisect
    starts = [at for at, _ in timeline]
    phases = {a[5]: timeline[bisect.bisect_right(starts, a[7]) - 1][1] if a[7] is not None and starts and a[7] >= starts[0]
              else "other" for a in agents}
    return {"branches": branches, "prompts": prompts, "you": you_gaps, "agents": agents, "checks": checks,
            "agent_phases": phases}


def pace_subagents(path: str, away: float) -> list:
    """[branch, seconds, review, tokens, kind, id, last record's time, first's] for each subagent this session
    started. Its seconds leave out each gap over `away`, as the session's do: a subagent resumed hours
    later did not work in between. Its kind comes from the description in its `.meta.json`; without
    one, a review agent is one whose first prompt says review, and any other is `other`."""
    found = []
    for sub in sorted(glob.glob(os.path.join(glob.escape(path[:-6]), "subagents", "*.jsonl"))):
        first = last = None
        try:
            said = str(json.loads(read(sub[:-6] + ".meta.json")).get("description") or "")
        except (OSError, ValueError, AttributeError):
            said = ""
        branch, review, tokens, requests, worked = "", False, {}, set(), 0.0
        for record in pace_records(sub):
            t = record["_t"]
            if first is None:
                first = t
                review = bool(re.search(r"\breview", pace_text(record["message"]["content"])[:3000], re.I))
            elif away >= t - last > 0:
                worked += t - last
            last = t if last is None else max(last, t)
            branch = branch or record.get("gitBranch") or ""
            used = pace_usage(record, requests) if record["type"] == "assistant" else None
            if used:
                pace_add(tokens, used)
        if first is not None:
            kind = pace_agent_kind(said) if said else "review" if review else "other"
            ident = re.sub(r"^agent-", "", os.path.basename(sub)[:-6])
            found.append([branch, round(worked, 1), kind == "review", tokens, kind, ident, last, first])
    return found


def pace_log_dirs(project: Project) -> list:
    """Claude Code's session-log folders for this clone and its worktrees, plus `pace.logs`."""
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    folder = os.path.join(home, "projects")
    names = {re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(r).rstrip(os.sep)) for r in (project.root, pace_root(project))}
    dirs = []
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if any(name == n or name.startswith(n + "--claude-worktrees-") for n in names):
                dirs.append(os.path.join(folder, name))
    for pattern in pace_config(project)["logs"]:
        dirs += [d for d in sorted(glob.glob(os.path.expanduser(pattern))) if os.path.isdir(d) and d not in dirs]
    return dirs


def pace_suite(project: Project) -> list:
    """The commands that run the whole suite — an agent running one breaks §15."""
    tests = project.config.get("tests") or {}
    found = [tests.get("all")] + [p.get("run") for p in tests.get("parts") or [] if isinstance(p, dict)]
    return [str(c).strip() for c in found if c and not PLACEHOLDER.search(str(c)) and str(c).strip()]


def pace_logs(project: Project, newer_than: float | None = None, say=None) -> dict:
    """{log path: what it says}, read once per size and mtime and kept in `.spry/pace/logs.json`."""
    conf = pace_config(project)
    suite = pace_suite(project)
    key = hashlib.sha256(json.dumps([PACE_VERSION, conf["away"], suite]).encode()).hexdigest()[:12]
    cache_path = os.path.join(pace_home(project), "logs.json")
    try:
        cache = json.loads(read(cache_path))
    except (OSError, ValueError):
        cache = {}
    known = cache.get("logs", {}) if cache.get("key") == key else {}
    found, fresh = {}, 0
    for folder in pace_log_dirs(project):
        for path in sorted(glob.glob(os.path.join(glob.escape(folder), "*.jsonl"))):
            try:  # a log deleted or rotated under us is simply not there
                stat = os.stat(native(path))
                subs = glob.glob(os.path.join(glob.escape(path[:-6]), "subagents", "*.jsonl"))
                subs += glob.glob(os.path.join(glob.escape(path[:-6]), "subagents", "*.meta.json"))
                sign = [stat.st_size, int(stat.st_mtime), sum(os.path.getsize(native(s)) for s in subs)]
            except OSError:
                continue
            old = known.get(path)
            if old and old.get("sign") == sign:
                found[path] = old
                continue
            if newer_than is not None and stat.st_mtime < newer_than:
                if old:
                    found[path] = old
                continue
            try:
                found[path] = {"sign": sign, **pace_read_log(path, conf["away"], suite)}
                fresh += 1
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
                if say:
                    say(f"  skipped {os.path.basename(path)}: {error}")
    if fresh:
        keep = {**known, **found} if newer_than is not None else found
        try:
            os.makedirs(native(os.path.dirname(cache_path)), exist_ok=True)
            write(cache_path, json.dumps({"key": key, "logs": keep}) + "\n")
        except OSError:
            pass
    return found


def pace_steps(project: Project) -> list:
    try:
        lines = read(os.path.join(pace_home(project), "steps.jsonl")).split("\n")
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            out.append(json.loads(line)) if line.strip() else None
        except ValueError:
            continue
    return out


def pace_branch_map(project: Project) -> dict:
    """{branch: slice ID} — a slice's `branch:`, else the branch named after its file."""
    out = {}
    for item in project.items.values():
        if item.type != "slice":
            continue
        out.setdefault(slice_branch(item), item.id)
        if branch_of(item):
            out[branch_of(item)] = item.id
    return out


def file_kinds(project: Project):
    """`kind(path)` → `generated`, `test`, `document` or `source`: one reading of what a changed file is,
    for every count that splits a diff. `checks.generated` first, then `tests.match`, then
    `checks.docs` (by default `spry/**` and `**/*.md` — a slice's own files, and any falsify file
    beside it, among them); the rest is source."""
    generated, tests = generated_globs(project), project._test_globs()
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    seen = {}

    def kind(path: str) -> str:
        if path not in seen:
            seen[path] = ("generated" if any(g.match(path) for g in generated) else
                          "test" if any(g.match(path) for g in tests) else
                          "document" if any(g.match(path) for g in docs) else "source")
        return seen[path]
    return kind


def numstat_kinds(text: str, kind) -> dict:
    """{kind: lines changed} from `git --numstat` output."""
    out = {}
    for row in text.split("\n"):
        parts = row.split("\t")
        if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
            k = kind(parts[2])
            out[k] = out.get(k, 0) + int(parts[0]) + int(parts[1])
    return out


def pace_lines(project: Project) -> dict:
    """{slice ID: (lines changed, generated lines, {kind: lines})}, from the `Slice:` trailer of each
    squash commit on the main branch. Files under `checks.generated` are counted apart; the split
    is by `file_kinds`."""
    done = git(project.root, "log", main_branch(project), "--format=%x1e%B", "--numstat", "--no-renames", "--relative")
    out, generated, kind = {}, generated_globs(project), file_kinds(project)
    for chunk in done.stdout.split("\x1e") if done.returncode == 0 else []:
        named = re.search(r"^Slice:\s*(\S+)\s*$", chunk, re.M)
        lines, made = numstat_lines(chunk, generated)
        if named and (lines or made):
            out[named.group(1)] = (lines, made, numstat_kinds(chunk, kind))
    return out


def pace_written(s: dict) -> dict:
    """What a slice wrote, from its split: document lines per 100 lines of code (tests and source), and
    test lines per source line. Each None where its count is missing or would divide by nothing."""
    split = s.get("split") or {}
    code = split.get("test", 0) + split.get("source", 0)
    return {"document lines per 100 code lines": split.get("document", 0) * 100 / code if split and code else None,
            "test lines per source line": split.get("test", 0) / split["source"] if split.get("source") else None}


def pace_bugs(project: Project) -> dict | None:
    """{slice ID: [[bug ID, severity]]} — the bugs that name the slice in `introduced_by`, dropped ones
    left out. None while no bug in the plan names a slice: the count is then unknown, not zero."""
    out, named = {}, False
    for bug in sorted(project.of_type("bug"), key=lambda b: natural_key(b.id)):
        if gone(bug):
            continue
        for slice_id in introduced_by(bug):
            named = True
            out.setdefault(slice_id, []).append([bug.id, str(bug.fm.get("severity") or "")])
    return out if named else None


def pace_bugs_said(bugs: list) -> str:
    return ", ".join(f"{ident} ({severity})" if severity else ident for ident, severity in bugs)


def pace_add(into: dict, more: dict) -> None:
    for key, value in more.items():
        into[key] = into.get(key, 0) + value


def pace_lone_line(s: dict, top: int = 4) -> str:
    """The calls that went alone, by what they were, the most first: `Read 41%, Bash git 22%, …`."""
    kinds, lone = s.get("lone_kinds") or {}, s.get("lone", 0)
    if not kinds or not lone:
        return "by kind: not recorded"
    ranked = sorted(kinds.items(), key=lambda kv: (-kv[1], kv[0]))
    return "alone: " + ", ".join(f"{k} {pace_share(n, lone)}" for k, n in ranked[:top]) + (", …" if len(ranked) > top else "")


def pace_lock_wait(s: dict, waits: list, start: float, end: float, phase: str, kind: str) -> None:
    """Move a gate or falsify call's wait for the check lock from its kind to `lock`. The call is
    matched to the first unmatched step-log line of its slice that ended inside it; a call with no
    match keeps its time, so the lock can be under-counted, never over."""
    for line in waits:
        if not line[2] and start - 1 <= line[0] <= end + 5:
            line[2] = True
            cell = s["phases"].setdefault(phase, {})
            moved = min(line[1], end - start, s["kinds"].get(kind, 0), cell.get(kind, 0))
            for kinds in (s["kinds"], cell):
                kinds[kind] = kinds.get(kind, 0) - moved
                kinds["lock"] = kinds.get("lock", 0) + moved
            return


def pace_slices(project: Project, logs: dict, only: str | None = None) -> dict:
    """{slice ID: its numbers} from the session logs, the step log and the summaries kept in
    `.spry/pace/slices/` — a summary outlives the logs it came from."""
    by_branch = pace_branch_map(project)
    slices = {}

    def spot(slice_id):
        return slices.setdefault(slice_id, {"id": slice_id, "kinds": {}, "phases": {}, "first": None, "last": None,
                                            "sessions": 0, "prompts": 0, "questions": 0, "compactions": 0,
                                            "reviews": [], "limit": 0, "slowest": [], "suite": 0, "gates": [],
                                            "log_gates": [], "tokens": {}, "phase_tokens": {}, "sub_phase_tokens": {}, "sub_tokens": {},
                                            "tool_requests": 0, "lone": 0, "lone_kinds": {}, "batchable": 0, "knowledge": 0, "requests": 0,
                                            "peak": 0, "close": None, "agents": 0, "falsify": [], "subs": {}})
    steps = pace_steps(project)
    waits = {}   # (slice ID, command) → [[at, seconds waited for the lock, matched]]
    for step in steps:
        slice_id = by_branch.get(step.get("branch", ""))
        if slice_id and step.get("command") in ("gate", "falsify") and step.get("waited"):
            waits.setdefault((slice_id, step["command"]), []).append([step.get("at", 0), step["waited"], False])
    prompts = sorted((t, path) for path, data in logs.items() for t in data.get("prompts", []))
    times = [p[0] for p in prompts]
    import bisect
    for path, data in logs.items():
        for branch, d in data["branches"].items():
            slice_id = by_branch.get(branch)
            if not slice_id or (only and slice_id != only) or d["first"] is None:
                continue
            s = spot(slice_id)
            pace_add(s["kinds"], d["kinds"])
            for phase, kinds in d["phases"].items():
                pace_add(s["phases"].setdefault(phase, {}), kinds)
            s["first"] = d["first"] if s["first"] is None else min(s["first"], d["first"])
            s["last"] = d["last"] if s["last"] is None else max(s["last"], d["last"])
            s["sessions"] += 1
            for key in ("prompts", "questions", "compactions", "limit", "suite", "tool_requests", "lone", "batchable", "knowledge"):
                s[key] += d.get(key, 0)
            pace_add(s["lone_kinds"], d.get("lone_kinds") or {})
            s["slowest"] = sorted(s["slowest"] + d["slowest"], reverse=True)[:5]
            s["log_gates"] += d["gates"]
            pace_add(s["tokens"], d.get("tokens") or {})
            for phase, used in (d.get("phase_tokens") or {}).items():
                pace_add(s["phase_tokens"].setdefault(phase, {}), used)
            s["requests"] += d.get("requests", 0)
            s["peak"] = max(s["peak"], d.get("peak", 0))
            if d.get("close") and (s["close"] is None or d["close"][0] < s["close"][0]):
                s["close"] = d["close"]   # the first time the slice entered its close, across sessions
        for start, end, branch, phase in data.get("you", []):
            slice_id = by_branch.get(branch)
            if slice_id not in slices:
                continue
            i, j = bisect.bisect_right(times, start), bisect.bisect_left(times, end)
            if any(prompts[x][1] != path for x in range(i, j)):
                s, gap = slices[slice_id], end - start
                for kinds in (s["kinds"], s["phases"].setdefault(phase, {})):
                    kinds["you"] = kinds.get("you", 0) - gap
                    kinds["elsewhere"] = kinds.get("elsewhere", 0) + gap
        for start, end, branch, phase, kind in data.get("checks", []):
            slice_id = by_branch.get(branch)
            if slice_id in slices:
                pace_lock_wait(slices[slice_id], waits.get((slice_id, kind), []), start, end, phase, kind)
        for branch, seconds, review, *more in data.get("agents", []):
            if by_branch.get(branch) not in slices:
                continue
            s = slices[by_branch[branch]]
            s["agents"] += 1
            pace_add(s["sub_tokens"], more[0] if more else {})
            if more and len(more) > 2:
                phase = (data.get("agent_phases") or {}).get(more[2], "other")
                pace_add(s["sub_phase_tokens"].setdefault(phase, {}), more[0])
            cell = s["subs"].setdefault(more[1] if len(more) > 1 else "review" if review else "other",
                                        {"n": 0, "seconds": 0, "tokens": {}})
            cell["n"] += 1
            cell["seconds"] += seconds
            pace_add(cell["tokens"], more[0] if more else {})
            if review:
                s["reviews"].append(seconds)
    for step in steps:
        slice_id = by_branch.get(step.get("branch", ""))
        if not slice_id or (only and slice_id != only):
            continue
        if step.get("command") == "gate":
            spot(slice_id)["gates"].append(step)
        elif step.get("command") == "falsify":
            spot(slice_id)["falsify"].append({k: step[k] for k in ("at", "seconds", "controls", "caught", "survived",
                                                                  "unreliable", "load") if k in step})
    lines = {} if only else pace_lines(project)  # a slice at merge-check has no squash commit yet
    folder = os.path.join(pace_home(project), "slices")
    for slice_id, s in slices.items():
        if not s["gates"]:  # no step log (before CH-44, or another clone): the gate's own output
            s["gates"] = [{"fast": g["fast"], "ok": g["ok"], "tests": g["tests"], "retried": g["retried"],
                           "steps": [[n, v, True] for n, v in g["steps"].items()], "at": g["at"]} for g in s["log_gates"]]
        del s["log_gates"]
        s["lines"], s["generated"], s["split"] = lines.get(slice_id) or (None, None, None)
    kept = glob.glob(os.path.join(glob.escape(folder), "*.json"))
    for path in kept:
        slice_id = os.path.basename(path)[:-5]
        if only and slice_id != only:
            continue
        try:
            stored = json.loads(read(path))
        except (OSError, ValueError):
            continue
        if slice_id not in slices or pace_active(stored) > pace_active(slices[slice_id]):
            if slice_id in lines:
                stored["lines"], stored["generated"], stored["split"] = lines[slice_id]
            slices[slice_id] = stored
    bugs, code_only = pace_bugs(project), pace_code_only_since(project)
    for slice_id, s in slices.items():
        item = project.items.get(slice_id)
        if item is not None:   # what the plan records: read on every run, so a kept summary follows the files
            s["bugs"] = None if bugs is None else bugs.get(slice_id, [])
            # light as planned and as built: level 0, and no more code than the light limit, counted as
            # the tool counted it then — every line before the project took CODE_ONLY, code without tests since
            size = pace_cap_size(s, code_only)
            s["rigor"] = 0 if (item.type == "slice" and rigor_of(project, item) == 0
                               and (size or 0) <= light_config(project)["max_lines"]) else 1
            for key, read_it in (("design", design_review), ("review", close_review), ("choices", choices_taken),
                                 ("returned", falsify_outcomes)):
                found = read_it(falsify_text(item) if key == "returned" else item.text)
                if found is not None:
                    s[key] = found
            if project.patterns:   # CH-204: the patterns its work order cites
                s["patterns"] = patterns_cited(project, item.text)
        if item is not None and item.state == "closed" and s["first"] is not None:
            try:
                os.makedirs(native(folder), exist_ok=True)
                write(os.path.join(folder, f"{slice_id}.json"), json.dumps(s) + "\n")
            except OSError:
                pass
    return slices


def pace_active(s: dict) -> float:
    return sum(v for k, v in s["kinds"].items() if k != "away")


def pace_group(s: dict, kinds) -> float:
    return sum(s["kinds"].get(k, 0) for k in kinds)


def pace_time(seconds: float) -> str:
    seconds = int(round(seconds))
    if seconds >= 3600:
        return f"{seconds // 3600}h{seconds % 3600 // 60:02d}"
    return f"{seconds // 60}m{seconds % 60:02d}"


def pace_share(part: float, whole: float) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "–"


def pace_median(values: list):
    values = sorted(v for v in values if v is not None)
    if not values:
        return None
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2


def pace_quartiles(values) -> tuple | None:
    """(p25, median, p75) of the values there are; None when there are none."""
    values = sorted(v for v in values if v is not None)
    if not values:
        return None
    return values[len(values) // 4], pace_median(values), values[3 * len(values) // 4]


def pace_full_gates(s: dict) -> list:
    return [g for g in s["gates"] if not g.get("fast") and g.get("skipped") != "failed"]


def pace_spend(tokens: dict, weights: dict) -> float:
    """Tokens as input-token equivalents (`pace.token_weights`)."""
    return sum((tokens or {}).get(kind, 0) * weight for kind, weight in weights.items())


def pace_tokens(count) -> str:
    if count is None:
        return "–"
    if count >= 999_950:
        return f"{count / 1e6:.1f}M"
    return f"{count / 1e3:.0f}k" if count >= 1000 else f"{count:.0f}"


def pace_bucket(lines, buckets) -> str | None:
    """The size bucket a slice of `lines` changed lines falls in (`pace.buckets`), as its label."""
    if not lines:
        return None
    edges = [0] + list(buckets)
    for low, high in zip(edges, edges[1:]):
        if lines < high:
            return f"under {high}" if not low else f"{low}–{high - 1}"
    return f"{edges[-1]} or more"


def pace_token_numbers(s: dict, weights: dict) -> dict | None:
    """A slice's spend, the main session and its subagents apart; None when no log gave a count."""
    main, sub = pace_spend(s.get("tokens"), weights), pace_spend(s.get("sub_tokens"), weights)
    if not main and not sub:
        return None
    return {"spend": main + sub, "main": main, "sub": sub, "requests": s.get("requests", 0), "agents": s.get("agents", 0),
            "peak": s.get("peak") or None, "close": s["close"][1] if s.get("close") else None,
            "per100": (main + sub) / s["lines"] * 100 if s.get("lines") else None}


def pace_falsify(s: dict) -> dict | None:
    """Every `falsify run` of a slice, summed, and its last run alone."""
    runs = sorted(s.get("falsify") or [], key=lambda r: r.get("at", 0))
    if not runs:
        return None
    out = {k: sum(r.get(k, 0) for r in runs) for k in ("controls", "caught", "survived", "unreliable", "seconds")}
    return {**out, "runs": len(runs), "last": runs[-1],
            "each": out["seconds"] / out["controls"] if out["controls"] else None}


def pace_retry_lost(gate: dict) -> float:
    """Seconds a gate's first attempt took before its quiet retry. A line from before CH-57 did not
    record it: there, the gate's seconds less its steps' — the retried step holds only its second run."""
    if not gate.get("retried"):
        return 0.0
    if "retry_lost" in gate:
        return float(gate["retry_lost"])
    if "seconds" not in gate:
        return 0.0
    return max(0.0, float(gate["seconds"]) - sum(seconds for _name, seconds, *_ in gate.get("steps", [])))


def pace_reruns(s: dict) -> dict:
    """Gates run more than once: full gates that ran tests, how many of those ran on code a full
    gate had already tested, quiet retries and the time their first attempts took, and lock waits."""
    tested = sorted((g for g in pace_full_gates(s) if g.get("tests")), key=lambda g: g.get("at", 0))
    codes, same, rebased = set(), 0, 0
    for before, g in zip([None] + tested, tested):
        if g.get("code") in codes:
            same += 1
        if g.get("code"):
            codes.add(g["code"])
        # The branch moved onto a newer main branch since the last full gate: the code changed under it,
        # not by the slice's work. Only a gate that logs its fork point (0.112.0) can say so.
        if before and before.get("base") and g.get("base") and g["base"] != before["base"]:
            rebased += 1
    retried = [g for g in s.get("gates", []) if g.get("retried")]
    return {"tested": len(tested), "repeats": max(0, len(tested) - 1 - rebased), "same": same, "rebased": rebased,
            "retries": len(retried), "lost": sum(pace_retry_lost(g) for g in retried)}


def pace_test_step(name: str) -> bool:
    """A gate step that runs tests, not a check."""
    return "test" in name or name.startswith("failed files")


def pace_red_steps(g: dict) -> list:
    """The steps that went red in one gate; empty in a log line from before steps were marked."""
    return [name for name, _seconds, *ok in g.get("steps", []) if ok and not ok[0]]


def pace_failed_full(s: dict) -> dict:
    """{step: red full gates} for a slice — the step a failed full gate went red in, a test step
    or a check; `None` counts a failed full gate whose step was not recorded."""
    out = {}
    for g in pace_full_gates(s):
        if not g.get("ok", True):
            pace_add(out, dict.fromkeys(pace_red_steps(g) or [None], 1))
    return out


def pace_red_checks(s: dict) -> dict:
    """{check: {runs, rules: {rule: times}, rule_runs: {rule: red runs}}} — each check that failed a
    gate of this slice, fast or full, and the rules its output named (recorded from CH-61 on). A
    test step is not a check."""
    out = {}
    for g in s.get("gates", []):
        for name in pace_red_steps(g):
            if pace_test_step(name):
                continue
            cell = out.setdefault(name, {"runs": 0, "rules": {}, "rule_runs": {}})
            cell["runs"] += 1
            rules = (g.get("red") or {}).get(name) or {}
            pace_add(cell["rules"], rules)
            pace_add(cell["rule_runs"], dict.fromkeys(rules, 1))
    return out


def pace_subs(s: dict, weights: dict) -> list:
    """[(kind, agents, seconds of their own work, spend)] for a slice's subagents, in PACE_AGENTS' order."""
    subs = s.get("subs") or {}
    return [(kind, subs[kind]["n"], subs[kind]["seconds"], pace_spend(subs[kind].get("tokens"), weights))
            for kind in PACE_AGENTS if kind in subs]


def pace_flag_pairs(project: Project, s: dict) -> list:
    """What stands out in one slice — (the kind of flag, the line with its number). Flags describe; they never judge."""
    conf = pace_config(project)["flags"]
    active = pace_active(s) or 1
    full = pace_full_gates(s)
    out = []
    add = lambda kind, line: out.append((kind, line))
    failed = sum(1 for g in full if not g.get("ok", True))
    if failed:
        red = pace_failed_full(s)
        named = sorted(((n, k) for k, n in red.items() if k), key=lambda x: (-x[0], x[1]))
        tests = any(pace_test_step(k) for _n, k in named)
        checks = any(not pace_test_step(k) for _n, k in named)
        hint = ("the step's tests while building (`slices.steps.tests`) and `gate --failed` catch that earlier"
                if tests and not checks else
                "fast checks while building catch the checks earlier; `gate --failed` reruns the tests" if tests else
                "fast checks while building catch most of that earlier")
        add("the full gate failed", f"the full gate failed {failed}×" + (": " + ", ".join(f"{k} {n}×" for n, k in named) if named else "")
                   + " — " + hint)
    r = pace_reruns(s)
    if r["repeats"]:
        add("tests ran through the full gate more than once", f"tests ran through the full gate {r['repeats'] + 1}×"
                   + (f", besides {r['rebased']} after a rebase" if r["rebased"] else "") + " — §15 expects one full gate")
    passed, again = set(), 0
    for g in sorted(full, key=lambda g: g.get("at", 0)):
        code = g.get("code")
        if code and g.get("tests") and code in passed and not (g.get("force") or g.get("full")):
            again += 1
        if code and g.get("ok", True):
            passed.add(code)
    if again:
        add("tests ran again on code that had passed", f"tests ran again {again}× on code that had passed — the stamp missed: a spry bug, worth /spry:contribute")
    retried = sum(1 for g in s["gates"] if g.get("retried"))
    if retried:
        lost = sum(pace_retry_lost(g) for g in s["gates"])
        add("quiet retries", f"{retried} quiet retr{'y' if retried == 1 else 'ies'}" + (f", {pace_time(lost)} lost to the first attempt" if lost >= 1 else "")
                   + " — the machine was loaded, or a test is flaky")
    reran = [g for g in s["gates"] if "rerun" in g]
    if reran:
        rescued = sum(1 for g in reran if g.get("rescued"))
        add("reruns of the failed files", f"{len(reran)} rerun{'s' if len(reran) != 1 else ''} of only the failed files, "
                                          f"{rescued} rescued, {pace_time(sum(float(g['rerun']) for g in reran))} in all"
                                          + (" — a flaky test" if rescued else ""))
    if s.get("limit"):
        add("calls ran to the 10-minute limit", f"{s['limit']} call{'s' if s['limit'] != 1 else ''} ran to the agent's 10-minute limit — a wait that belonged in the background, or a hung test")
    asked = s.get("tool_requests", 0)
    # Only one read right after another could have gone in one request: an edit after a read, or a
    # read of what a run printed, waits on the call before it. A summary from before 0.112.0 has no count.
    if asked >= PACE_LONE_MIN and "batchable" in s and s["batchable"] / asked > conf["lone_share"]:
        add("one tool call a request", f"{pace_share(s['batchable'], asked)} of {asked} requests that called a tool were one read "
                   "right after another — " + pace_lone_line(s) + " — each re-reads the whole session: independent reads "
                   "go in one call (slicing.md *While building*)")
    session = s["kinds"].get("session", 0)
    if session / active > conf["session_share"]:
        add("waiting on another session", f"waiting on another session took {pace_share(session, active)} ({pace_time(session)})")
    lock = s["kinds"].get("lock", 0)
    if lock / active > conf["lock_share"]:
        add("waiting for the check lock", f"waiting for the check lock took {pace_share(lock, active)} ({pace_time(lock)}) — other sessions' gates held it")
    merge = s["phases"].get("merge", {})
    merge_all = sum(merge.values())
    merge_you = merge.get("you", 0) + merge.get("question", 0)
    if merge_all >= 600 and merge_you / merge_all > conf["merge_wait_share"]:
        add("the merge waited on you", f"the merge waited on you for {pace_share(merge_you, merge_all)} of its {pace_time(merge_all)}")
    item = getattr(project, "items", {}).get(s.get("id"))
    steps = len(slice_steps(item.text)) if item is not None and item.type == "slice" else 0
    # Above `slices.steps.one_reviewer` steps, a slice has one review agent per step and one for the seams
    # between them; up to it, one reviewer reads the whole diff (CH-192).
    extra = 1 if item is not None and item.type == "slice" and break_due(project, item) else 0
    if len(s.get("reviews", [])) > conf["review_agents"] + extra + (steps if steps > one_reviewer_steps(project) else 0):
        add("more review agents than expected", f"{len(s['reviews'])} review agents — the slice may be too big, or its work order unclear")
    if s.get("compactions"):
        add("compactions", f"{s['compactions']} compaction{'s' if s['compactions'] != 1 else ''} — the slice outgrew one context")
    falsify = s["kinds"].get("falsify", 0)
    if falsify / active > conf["falsify_share"]:
        add("falsify took long", f"falsify took {pace_share(falsify, active)} ({pace_time(falsify)}) — `falsify.parallel` or `falsify.setup`")
    if s.get("suite"):
        add("the agent ran the whole suite", f"the agent ran the whole suite {s['suite']}× — §15 leaves that to CI and /spry:test-all")
    return out


def pace_flags(project: Project, s: dict) -> list:
    return [line for _kind, line in pace_flag_pairs(project, s)]


CODE_ONLY = (0, 130, 0)   # from this release the size caps leave tests out (CH-202)


def pace_code_only_since(project: Project) -> float | None:
    """When this project took the release whose size caps count code without tests: the time of the
    first commit to its config with `spry` at `CODE_ONLY` or later, on the main branch, whatever branch
    pace runs on. None before it took that release. Read once a run."""
    if hasattr(project, "_code_only_since"):
        return project._code_only_since
    project._code_only_since = None
    config = os.path.relpath(os.path.join(project.spry, "spry.config.json"), project.root)
    done = git(project.root, "log", "--reverse", "--format=%H %ct", "-G", '"spry"[[:space:]]*:', main_branch(project), "--", config)
    for line in done.stdout.split("\n") if done.returncode == 0 else []:
        if " " not in line:
            continue
        sha, stamp = line.split(" ", 1)
        shown = git(project.root, "show", f"{sha}:{config.replace(os.sep, '/')}")
        m = re.search(r'"spry"\s*:\s*"([^"]+)"', shown.stdout) if shown.returncode == 0 else None
        if m and version_tuple(m.group(1)) >= CODE_ONLY:
            project._code_only_since = float(stamp)
            break
    return project._code_only_since


def pace_cap_size(s: dict, code_only: float | None) -> int | None:
    """A slice's size as the size caps counted it when it was built: every line it changed before
    the project took `CODE_ONLY`, its source lines without tests since."""
    if code_only is not None and (s.get("last") or 0) >= code_only:
        split = s.get("split")   # only the kinds present are written: a slice of tests alone has no `source`
        return split.get("source", 0) if split else s.get("lines")
    return s.get("lines")


def pace_by_level(chosen: list, numbers: dict, code_only: float | None = None) -> list:
    """Light slices against the rest of their size (§25): what skipping the design review and reading
    the diff once saved, and what it let through. Absent until a slice is light. Once the project took
    the release whose light limit counts code without tests, slices before and after it are two
    tables, never one: the same limit let different slices through."""
    if not any(s.get("rigor") == 0 for s in chosen):
        return []
    if code_only is None or all((s.get("last") or 0) >= code_only for s in chosen):
        return ["", "## By level", ""] + pace_level_table(chosen, numbers)
    from datetime import datetime
    day = datetime.fromtimestamp(code_only).strftime("%Y-%m-%d")
    rows = ["", "## By level", "", f"The light limit counted every line before {day} and code without tests "
            "since, so each side has its own table."]
    for title, group in ((f"Before {day}", [s for s in chosen if (s.get("last") or 0) < code_only]),
                         (f"Since {day}", [s for s in chosen if (s.get("last") or 0) >= code_only])):
        if any(s.get("rigor") == 0 for s in group):
            rows += ["", f"### {title}", ""] + pace_level_table(group, numbers)
    return rows


def pace_level_table(chosen: list, numbers: dict) -> list:
    cap = max((s.get("lines") or 0) for s in chosen if s.get("rigor") == 0)
    rows = [f"Light slices (level 0) against the level 1 slices no bigger than the largest of them "
            f"({cap} lines). Fewer than 10 on a side is a reading, not a difference.", "",
            "| level | slices | spend | spend per 100 lines | review agents | review at close: Blocker | Should | bugs filed later |",
            "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for level, name in ((0, "0 · light"), (1, "1")):
        group = [s for s in chosen if s.get("rigor", 1) == level and s.get("lines") and s["lines"] <= cap]
        if not group:
            continue
        tokens = [numbers.get(s["id"]) or {} for s in group]
        reviews = [s["review"] for s in group if s.get("review")]
        later = [len(s["bugs"]) for s in group if s.get("bugs") is not None]
        def mean(values):
            return f"{sum(values) / len(values):.2f}" if values else "–"
        rows.append(f"| {name} | {len(group)} | {pace_tokens(pace_median([t.get('spend') for t in tokens]))} | "
                    f"{pace_tokens(pace_median([t.get('per100') for t in tokens]))} | {mean([len(s.get('reviews', [])) for s in group])} | "
                    f"{mean([r.get('blockers', 0) for r in reviews])} | {mean([r.get('shoulds', 0) for r in reviews])} | "
                    + (f"{sum(later)} ({sum(later) / len(later):.2f} a slice)" if later else "–") + " |")
    return rows


PACE_OFTEN = (6, 1 / 3)   # with this many slices, a flag in more than this share of them is marked


def pace_flags_counted(project: Project, chosen: list) -> list:
    """The flags by kind, with the slices each is on, and what each reads as (CH-194): on one slice a
    note, on several a finding. One in more than a third of the slices is marked: a rule broken that
    often is not being read, and wording it again has not helped."""
    counts = {}
    for s in chosen:
        for kind in {kind for kind, _line in pace_flag_pairs(project, s)}:
            counts[kind] = counts.get(kind, 0) + 1
    if not counts:
        return []
    least, share = PACE_OFTEN
    rows = ["## Flags, counted", "", "| flag | slices | share | reads as |", "|---|---:|---:|---|"]
    often = []
    for kind, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        marked = len(chosen) >= least and n / len(chosen) > share
        often += [kind] if marked else []
        reads = "**finding: not being read**" if marked else "finding" if n > 1 else "note"
        rows.append(f"| {'**' + kind + '**' if marked else kind} | {n} | {pace_share(n, len(chosen))} | {reads} |")
    if often:
        rows += ["", f"In bold: on more than a third of the {len(chosen)} slices. A rule broken that often is not fixed by "
                 "wording it again — the tool or the config has to do it, or the flag's threshold (`pace.flags`) is wrong."]
    return rows + [""]


PACE_HOOKS_ON = tuple(AGENT_HOOK_MEANS)


def pace_guards(project: Project, chosen: list, numbers: dict) -> list:
    """Config values that turn one of spry's limits off, or set it looser than spry ships it — each beside
    what the slices in range did. It describes; whether the value is right is the reader's call."""
    conf = project.config.get("slices") or {}
    out = []
    def was(value, default):
        return "is off (0)" if not value else f"is {value}"
    given = conf.get("fresh_context", FRESH_CONTEXT)
    limit = fresh_context(project)
    if not limit or limit > FRESH_CONTEXT:
        peaks = [t["peak"] for t in numbers.values() if t and t.get("peak")]
        over = sum(1 for v in peaks if v > FRESH_CONTEXT)
        seen = (f"{over} of {len(peaks)} slices peaked above the default, median peak {pace_tokens(pace_median(peaks))}"
                if peaks else "no slice in range has a measured context")
        out.append(f"- `slices.fresh_context` {was(limit and given, FRESH_CONTEXT)} — spry ships {FRESH_CONTEXT}: {seen}; "
                   + ("no session is told to start fresh" if not limit or (peaks and max(peaks) <= limit) else
                      "a session is told to start fresh only above it"))
    steps = steps_config(project)
    cap = steps["max_lines"]
    if not cap or cap > STEP_DEFAULTS["max_lines"]:
        code_only = pace_code_only_since(project)
        sized = [s for s in chosen if s.get("lines")]
        big = [s for s in sized if (pace_cap_size(s, code_only) or 0) > STEP_DEFAULTS["max_lines"]]
        def later(group):
            known = [len(s["bugs"]) for s in group if s.get("bugs") is not None]
            return f"{sum(known)} bug{'' if sum(known) == 1 else 's'} filed later ({sum(known) / len(known):.2f} a slice)" if known else "bugs filed later unknown"
        seen = (f"{len(big)} of {len(sized)} slices changed more than the default — {later(big)}, against "
                f"{later([s for s in sized if s not in big])} in the rest" if big else
                f"none of {len(sized)} slices changed more than the default")
        out.append(f"- `slices.steps.max_lines` {was(cap, 0)} — spry ships {STEP_DEFAULTS['max_lines']}: {seen}")
    if steps["max"] > STEP_DEFAULTS["max"]:
        counts = [len(slice_steps(i.text)) for i in (project.items.get(s["id"]) for s in chosen) if i is not None and i.type == "slice"]
        over = sum(1 for n in counts if n > STEP_DEFAULTS["max"])
        out.append(f"- `slices.steps.max` is {steps['max']} — spry ships {STEP_DEFAULTS['max']}: {over} of {len(counts)} slices have more steps than the default")
    given = project.config.get("hooks")
    on = hooks_on(project.config)
    off = ([k for k in PACE_HOOKS_ON if k not in on] if isinstance(given, list) else
           [k for k in PACE_HOOKS_ON if isinstance(given, dict) and given.get(k) is False])
    if off:
        out.append("- hooks switched off: " + ", ".join(f"`{k}`" for k in off) + " — what each one checked is no longer checked as the agent works")
    if not out:
        return []
    return ["## Limits loosened or off", "", "Each is this project's choice, set beside what its slices did.", ""] + out + [""]


PACE_UPDATE = "spry update"
PACE_CHANGES_SHOWN = 5   # the newest change points on the page; every spry update is shown besides


def pace_changes(project: Project) -> list:
    """[(time, what)] — each dated change to how the project runs spry: a process-changes row, a
    commit that changed the config (a new `spry_baseline` among them)."""
    from datetime import datetime
    out = []
    log = os.path.join(project.spry, "knowledge", "process-changes.md")
    try:
        text = read(log)
    except OSError:
        text = ""
    for line in text.split("\n"):
        cells = table_cells(line) if line.lstrip().startswith("|") else []
        if len(cells) > 1 and DATE.match(cells[0].strip()):
            out.append((datetime.strptime(cells[0].strip(), "%Y-%m-%d").timestamp(), f"process change: {cells[1].strip()}"))
    config = os.path.relpath(os.path.join(project.spry, "spry.config.json"), project.root)
    done = git(project.root, "log", "--format=%ct%x09%h %s", "--", config)
    # A commit that changed the `spry` version is an update: the page always lists it (`pace_page`).
    updates = git(project.root, "log", "--format=%h", "-G", '"spry"[[:space:]]*:', "--", config)
    updated = set(updates.stdout.split()) if updates.returncode == 0 else set()
    for line in done.stdout.split("\n") if done.returncode == 0 else []:
        if "\t" in line:
            stamp, what = line.split("\t", 1)
            out.append((float(stamp), f"{PACE_UPDATE if what.split(' ', 1)[0] in updated else 'config'}: {what}"))
    return sorted(out)


def pace_point(project: Project, point: str) -> tuple:
    """(time, label) for `--compare`: a date, a CH-n taken (its process-changes row) or a commit."""
    from datetime import datetime
    if DATE.match(point):
        return datetime.strptime(point, "%Y-%m-%d").timestamp(), "the day you named"
    if re.match(r"^CH-\d+$", point):
        for t, what in pace_changes(project):
            if re.search(rf"\b{point}\b", what):
                return t, what
        raise PlanError(f"no process-changes row or config commit names {point}")
    done = git(project.root, "show", "-s", "--format=%ct%x09%h %s", point)
    if done.returncode != 0 or "\t" not in done.stdout:
        raise PlanError(f"{point} is not a date (YYYY-MM-DD), a CH-n or a commit")
    stamp, what = done.stdout.strip().split("\t", 1)
    return float(stamp), what


def pace_merged(slices: list, changes: list) -> list:
    """Changes with no slice ending between them become one: their before and after are the same."""
    out = []
    for at, label in changes:
        label = label if len(label) <= 100 else label[:99] + "…"
        if out and not any(out[-1][0] < s["last"] <= at for s in slices):
            out[-1] = (at, out[-1][1] + "; " + label)
        else:
            out.append((at, label))
    return out


PACE_COUNTED = ("full gates failed", "full gates failed in tests", "quiet retries", "time lost to quiet retries",
                "reruns of the failed files", "time in reruns of the failed files",
                "full gates repeated on unchanged code", "full gates after a rebase",
                "falsify controls", "falsify controls survived", "fast checks failed", "questions asked",
                "design-review Blockers", "design-review Blockers that changed the plan", "review Blockers", "review Shoulds",
                "review findings rejected",
                "choices taken without asking", "bugs filed later")   # a mean per slice that has the number; every other measure is a median
# What a slice is set against slices of its own size by, each as p25 / median / p75.
PACE_SIZED = ("spend per 100 lines", "active time per 100 lines", "context entering close")


def pace_measures(s: dict, weights: dict | None = None) -> dict:
    active = pace_active(s)
    full = pace_full_gates(s)
    out = {"active time": active}
    for name, kinds in PACE_GROUPS:
        out[f"{name} share"] = pace_group(s, kinds) / active if active else None
    reruns, falsify = pace_reruns(s), pace_falsify(s) or {}
    tokens = pace_token_numbers(s, weights or PACE_WEIGHTS) or {}
    out["full gates failed"] = sum(1 for g in full if not g.get("ok", True))
    out["full gates failed in tests"] = sum(1 for g in full if not g.get("ok", True)
                                            and any(pace_test_step(k) for k in pace_red_steps(g)))
    out["quiet retries"] = reruns["retries"]
    out["time lost to quiet retries"] = reruns["lost"]
    reran = [g for g in s.get("gates", []) if "rerun" in g]   # tests.retry_files (CH-174)
    out["reruns of the failed files"] = len(reran)
    out["time in reruns of the failed files"] = sum(float(g["rerun"]) for g in reran)
    out["full gates repeated on unchanged code"] = reruns["same"]
    out["full gates after a rebase"] = reruns["rebased"] if any(g.get("base") for g in full) else None
    out["falsify controls"] = falsify.get("controls", 0)
    out["falsify controls survived"] = falsify.get("survived", 0)
    out["active time per 100 lines"] = active / s["lines"] * 100 if s.get("lines") else None
    out["spend"] = tokens.get("spend")
    out["spend per 100 lines"] = tokens.get("per100")
    out["peak context"] = tokens.get("peak")
    out["context entering close"] = tokens.get("close")
    out["fast checks failed"] = sum(c["runs"] for c in pace_red_checks(s).values())
    out["questions asked"] = s.get("questions", 0)
    out["design-review Blockers"] = s["design"]["blockers"] if s.get("design") else None
    out["review Blockers"] = s["review"]["blockers"] if s.get("review") else None
    out["review Shoulds"] = s["review"]["shoulds"] if s.get("review") else None
    out["review findings rejected"] = review_rejected(s["review"]) if s.get("review") else None
    out["design-review Blockers that changed the plan"] = (s.get("design") or {}).get("changed")
    out["choices taken without asking"] = s.get("choices")
    out["bugs filed later"] = None if s.get("bugs") is None else len(s["bugs"])
    out.update(pace_written(s))
    out["knowledge lines read"] = s.get("knowledge")   # None in a summary from before 0.112.0
    out["patterns cited"] = len(s["patterns"]) if "patterns" in s else None   # None before the project had any
    return out


def patterns_cited(project: Project, text: str) -> list:
    """The P-n IDs a work order names that are patterns of the project, in order (CH-204)."""
    cited = {p for line in text.split("\n") for p in pattern_refs(project, line)}
    return sorted((p for p in cited if p in project.patterns), key=natural_key)


def pace_patterns(project: Project, chosen: list) -> list:
    """How often each pattern is cited in the slices shown, and the ones never cited — each a pointer
    nobody follows, to rewrite or remove (CH-204)."""
    if not project.patterns:
        return []
    counts = {p: 0 for p in project.patterns}
    for s in chosen:
        for p in s.get("patterns") or []:
            if p in counts:
                counts[p] += 1
    rows = ["", "## Patterns", "", f"Each pattern, by the slices shown whose work order cites it. Cited in "
            f"{sum(1 for s in chosen if s.get('patterns'))} of {len(chosen)} slices.", "",
            "| pattern | slices citing it |", "|---|---:|"]
    rows += [f"| {p} {pattern_title(project, p)} | {n} |"
             for p, n in sorted(counts.items(), key=lambda kv: (-kv[1], natural_key(kv[0])))]
    never = [p for p, n in counts.items() if not n]
    if never and chosen:
        rows += ["", f"Never cited here: {', '.join(sorted(never, key=natural_key))} — rewrite each so a step can "
                     f"follow it, or remove it."]
    return rows


def pattern_title(project: Project, ident: str) -> str:
    fm, _, _ = parse_front_matter(project.readable(project.patterns[ident]) or "")
    return str((fm or {}).get("title") or "")


def pace_shown(key: str, value) -> str:
    if value is None:
        return "–"
    if key.endswith("share"):
        return f"{100 * value:.0f}%"
    if key.startswith(("active", "time lost")):
        return pace_time(value)
    if key.startswith(("spend", "peak", "context")):
        return pace_tokens(value)
    return f"{value:.2f}"


def pace_spread(key: str, quartiles: tuple) -> str:
    return " / ".join(pace_shown(key, v) for v in quartiles)


def pace_compare_sizes(slices: list, at: float, weights: dict | None, buckets) -> list:
    """Markdown: within each size bucket, the slices ended after `at` against the 20 before it, as
    p25 / median / p75 — then the bugs later filed against them, per slice. A bucket needs 10 slices
    before; one slice after is already a reading."""
    rows, bugs = [], []
    for label in [pace_bucket(n, buckets) for n in [1] + list(buckets)]:
        group = sorted((s for s in slices if pace_bucket(s.get("lines"), buckets) == label), key=lambda s: s["last"])
        before = [pace_measures(s, weights) for s in group if s["last"] <= at][-20:]
        after = [pace_measures(s, weights) for s in group if s["last"] > at][:20]
        for key in PACE_SIZED:
            was, now = [m[key] for m in before if m[key] is not None], [m[key] for m in after if m[key] is not None]
            if len(was) >= 10 and now:
                rows.append(f"| {label} | {key} | {len(was)} | {pace_spread(key, pace_quartiles(was))} | "
                            f"{len(now)} | {pace_spread(key, pace_quartiles(now))} |")
        was, now = ([m["bugs filed later"] for m in side if m["bugs filed later"] is not None] for side in (before, after))
        if len(was) >= 10 and now:
            bugs.append(f"| {label} | {len(was)} | {sum(was)} | {sum(was) / len(was):.2f} | "
                        f"{len(now)} | {sum(now)} | {sum(now) / len(now):.2f} |")
    out = []
    if rows:
        out += ["Slices of one size, as p25 / median / p75 (`pace.buckets`). With fewer than 10 after the change, the "
                "row shows where they fall against the earlier slices; it is not yet a difference.", "",
                "| lines changed | | before | p25 / median / p75 | after | p25 / median / p75 |", "|---|---|---:|---:|---:|---:|"] + rows + [""]
    if bugs:
        out += ["Bugs filed later against slices of one size (`introduced_by`). A slice merged lately has had less "
                "time for its bugs to be found, so the later side reads low until it has aged as long.", "",
                "| lines changed | before | bugs | per slice | after | bugs | per slice |", "|---|---:|---:|---:|---:|---:|---:|"] + bugs + [""]
    return out


def pace_compare(slices: list, at: float, label: str, weights: dict | None = None, buckets=None) -> list:
    """Markdown: the slices ended after `at` against as many ended before it, by median — then, with
    `buckets`, each size bucket by itself."""
    after = sorted((s for s in slices if s["last"] > at), key=lambda s: s["last"])[:20]
    before = sorted((s for s in slices if s["last"] <= at), key=lambda s: s["last"])[-max(len(after), 1):]
    head = f"### {time.strftime('%Y-%m-%d', time.localtime(at))} — {label}"
    sized = pace_compare_sizes(slices, at, weights, buckets) if buckets else []
    if len(after) < 10 or len(before) < 10:
        return [head, "", f"- too few slices to tell: {len(before)} before, {len(after)} after (10 a side needed)", ""] + sized
    rows = [head, "", f"| {len(before)} slices a side | before | after |", "|---|---:|---:|"]
    measured = [pace_measures(s, weights) for s in before], [pace_measures(s, weights) for s in after]
    for key in measured[0][0]:
        counted = key in PACE_COUNTED
        values = []
        for side in measured:
            got = [m[key] for m in side if m[key] is not None]
            values.append((sum(got) / len(got) if got else None) if counted else pace_median(got))
        if values == [None, None]:
            continue   # no log or slice file on either side gave this number
        rows.append(f"| {key + ', per slice' if counted else 'median ' + key} | {pace_shown(key, values[0])} | {pace_shown(key, values[1])} |")
    return rows + [""] + sized


def pace_against_size(s: dict, slices: dict, conf: dict) -> str | None:
    """One slice against the others of its size bucket; None with fewer than four of them."""
    label = pace_bucket(s.get("lines"), conf["buckets"])
    others = [pace_measures(o, conf["weights"]) for o in slices.values()
              if o["id"] != s["id"] and label and pace_bucket(o.get("lines"), conf["buckets"]) == label]
    mine, parts = pace_measures(s, conf["weights"]), []
    for key in PACE_SIZED:
        spread = pace_quartiles(m[key] for m in others)
        if mine[key] is not None and spread and len([m for m in others if m[key] is not None]) >= 4:
            parts.append(f"{key} {pace_shown(key, mine[key])} against {pace_spread(key, spread)}")
    if not parts:
        return None
    return f"- against the {len(others)} other slices of {label} lines (p25 / median / p75): " + "; ".join(parts)


def pace_size(s: dict) -> str:
    """The slice's size, with its generated lines beside it and never inside it."""
    made = s.get("generated") or 0
    if not s.get("lines") and not made:
        return ""
    return f", {s.get('lines') or 0} lines changed" + (f" and {made} generated" if made else "")


def pace_check_lines(s: dict, conf: dict) -> list:
    """A slice's tokens, falsify runs and gate reruns, one line each, only where there is one to show."""
    rows = []
    t = pace_token_numbers(s, conf["weights"])
    if t:
        row = (f"- tokens: {pace_tokens(t['spend'])} spend, in input-token equivalents — the main session "
               f"{pace_tokens(t['main'])} over {t['requests']} request{'s' if t['requests'] != 1 else ''}")
        if t["agents"]:
            row += f", {t['agents']} subagent{'s' if t['agents'] != 1 else ''} {pace_tokens(t['sub'])} ({pace_share(t['sub'], t['spend'])})"
        if t["peak"]:
            row += f"; peak context {pace_tokens(t['peak'])}" + (f", {pace_tokens(t['close'])} entering close" if t["close"] else "")
        if t["per100"] is not None:
            row += f"; {pace_tokens(t['per100'])} per 100 lines"
        rows.append(row)
        main_by, sub_by = s.get("phase_tokens") or {}, s.get("sub_phase_tokens") or {}
        phases = [(p, pace_spend(main_by.get(p), conf["weights"]), pace_spend(sub_by.get(p), conf["weights"]))
                  for p in PACE_PHASES if main_by.get(p) or sub_by.get(p)]
        if len(phases) > 1:
            rows.append("- spend by phase: " + ", ".join(
                f"{p} {pace_tokens(m + u)} ({pace_share(m + u, t['spend'])}" + (f"; subagents {pace_tokens(u)}" if u else "") + ")"
                for p, m, u in phases if m + u))
        if s.get("tool_requests"):
            rows.append(f"- requests that called a tool: {s['tool_requests']}, {pace_share(s.get('lone', 0), s['tool_requests'])} "
                        "of them called one" + (f" — {pace_lone_line(s)}" if s.get("lone_kinds") else "")
                        + (f"; {pace_share(s['batchable'], s['tool_requests'])} one read right after another" if "batchable" in s else ""))
    if s.get("lines"):
        written = pace_written(s)
        rows.append(f"- size: {pace_bucket(s['lines'], conf['buckets'])} lines; {pace_time(pace_active(s) / s['lines'] * 100)} active per 100 lines"
                    + "".join(f"; {value:.{0 if key.startswith('document') else 2}f} {key}" for key, value in written.items() if value is not None))
    subs = pace_subs(s, conf["weights"])
    if subs:
        rows.append(f"- subagents: {sum(n for _k, n, _t, _c in subs)}, {pace_time(sum(t for _k, _n, t, _c in subs))} of their own work — "
                    + ", ".join(f"{kind} {n} ({pace_time(seconds)}" + (f", {pace_tokens(spend)}" if spend else "") + ")"
                                for kind, n, seconds, spend in subs))
    if s.get("knowledge"):
        rows.append(f"- knowledge read: {s['knowledge']} lines of `spry/knowledge/`, by the slice's sessions")
    if s.get("rigor") == 0:
        rows.append("- rigor: light (level 0) — no design review, one reviewer at close")
    if s.get("design"):
        rows.append(f"- design review: {design_review_said(s['design'])}")
    if s.get("review"):
        rows.append(f"- review: {close_review_said(s['review'])}")
    if s.get("choices") is not None:
        rows.append(f"- choices taken without asking: {s['choices']}")
    if s.get("bugs"):
        rows.append(f"- bugs filed later: {len(s['bugs'])} — {pace_bugs_said(s['bugs'])}")
    red = pace_red_checks(s)
    if red:
        def named(cell):
            top = sorted(cell["rules"].items(), key=lambda kv: (-kv[1], kv[0]))[:3]
            return " — " + ", ".join(f"{rule} {times}" for rule, times in top) if top else ""
        rows.append("- red checks: " + "; ".join(f"{name} {cell['runs']}×{named(cell)}"
                                                  for name, cell in sorted(red.items(), key=lambda kv: -kv[1]["runs"])))
    f = pace_falsify(s)
    if f:
        row = (f"- falsify: {f['runs']} run{'s' if f['runs'] != 1 else ''}, {f['controls']} control{'s' if f['controls'] != 1 else ''} — "
               f"{f['caught']} caught, {f['survived']} survived, {f['unreliable']} unreliable; {pace_time(f['seconds'])}"
               + (f", {f['each']:.1f}s a control" if f["each"] else ""))
        if f["runs"] > 1:
            last = f["last"]
            row += (f"; the last run: {last.get('caught', 0)} caught, {last.get('survived', 0)} survived, "
                    f"{last.get('unreliable', 0)} unreliable of {last.get('controls', 0)}")
        rows.append(row)
    if s.get("returned"):
        rows.append(f"- falsify returned: {falsify_outcomes_said(s['returned'])}")
    r = pace_reruns(s)
    parts = []
    if r["tested"] > 1:
        parts.append(f"{r['tested']} full gates ran tests, {r['same']} on code a full gate had already tested"
                     + (f", {r['rebased']} after a rebase" if r["rebased"] else ""))
    if r["retries"]:
        parts.append(f"{r['retries']} quiet retr{'y' if r['retries'] == 1 else 'ies'} lost {pace_time(r['lost'])} to the first attempt")
    if parts:
        rows.append("- reruns: " + "; ".join(parts))
    return rows


def pace_slice_lines(s: dict, flags: list, conf: dict | None = None) -> list:
    """Markdown for one slice."""
    active = pace_active(s)
    rows = [f"## {s['id']}", "",
            f"- {pace_time(active)} active over {s['sessions']} session{'s' if s['sessions'] != 1 else ''}, "
            f"{s['prompts']} prompt{'s' if s['prompts'] != 1 else ''}, {s['questions']} question{'s' if s['questions'] != 1 else ''}"
            + pace_size(s), ""]
    rows += ["| | time | share |", "|---|---:|---:|"]
    for kind, label in PACE_KINDS:
        if s["kinds"].get(kind, 0) >= 1:
            rows.append(f"| {label} | {pace_time(s['kinds'][kind])} | {pace_share(s['kinds'][kind], active)} |")
    rows += ["", "| phase | time | most of it |", "|---|---:|---|"]
    for phase in PACE_PHASES:
        cell = s["phases"].get(phase) or {}
        total = sum(cell.values())
        if total >= 1:
            top = sorted(((v, k) for k, v in cell.items() if v > 0), reverse=True)[:3]
            rows.append(f"| {phase} | {pace_time(total)} | " + ", ".join(f"{PACE_LABEL.get(k, k)} {pace_share(v, total)}" for v, k in top) + " |")
    full = pace_full_gates(s)
    rows += ["", f"- gate: {len(full)} full ({sum(1 for g in full if not g.get('ok', True))} failed, "
             f"{sum(1 for g in full if g.get('tests'))} ran tests), {len(s['gates']) - len(full)} fast"
             + (f"; {len(s['reviews'])} review agent{'s' if len(s['reviews']) != 1 else ''}, {pace_time(sum(s['reviews']))}" if s.get("reviews") else "")]
    rows += pace_check_lines(s, conf or {"weights": PACE_WEIGHTS, "buckets": PACE_BUCKETS})
    if s.get("slowest"):
        rows.append("- slowest calls: " + "; ".join(f"{pace_time(v)} {PACE_LABEL.get(k, k)} `{h[:60]}`" for v, k, h in s["slowest"][:3]))
    rows += [f"- flag: {f}" for f in flags]
    return rows + [""]


def pace_page(project: Project, slices: dict, since: str | None = None, last: int | None = None,
              compare: tuple | None = None) -> str:
    """The page, `.spry/view/pace.md`: where the slices' time went, before and after each change."""
    from datetime import datetime
    chosen = sorted((s for s in slices.values() if s["first"] is not None), key=lambda s: s["last"])
    if since:
        if not DATE.match(since):
            raise PlanError(f"--since takes a day, YYYY-MM-DD, not {since}")
        cut = datetime.strptime(since, "%Y-%m-%d").timestamp()
        chosen = [s for s in chosen if s["last"] >= cut]
    if last:
        chosen = chosen[-last:]
    rows = ["# Pace", "",
            f"> Local to this clone, written {time.strftime('%Y-%m-%d %H:%M')} by `spry pace`. Not committed. "
            "Away time (a gap over `pace.away`) is left out of every number.", ""]
    if not chosen:
        return "\n".join(rows + ["No slice time found yet: none of this clone's session logs or step logs name a slice's branch.", ""])
    actives = sorted(pace_active(s) for s in chosen)
    total = sum(actives)
    kinds = {}
    for s in chosen:
        pace_add(kinds, {k: v for k, v in s["kinds"].items() if k != "away"})
    conf = pace_config(project)
    numbers = {s["id"]: pace_token_numbers(s, conf["weights"]) for s in chosen}
    counted = [t for t in numbers.values() if t]
    rows += [f"- {len(chosen)} slices, {time.strftime('%Y-%m-%d', time.localtime(chosen[0]['first']))} to "
             f"{time.strftime('%Y-%m-%d', time.localtime(chosen[-1]['last']))}; median {pace_time(pace_median(actives))} "
             f"active, the slowest quarter from {pace_time(actives[3 * len(actives) // 4])}"]
    if counted:
        per100 = pace_median([t["per100"] for t in counted])
        rows.append(f"- tokens, in input-token equivalents: median {pace_tokens(pace_median([t['spend'] for t in counted]))} a slice"
                    + (f", {pace_tokens(per100)} per 100 lines" if per100 is not None else "")
                    + f"; median peak context {pace_tokens(pace_median([t['peak'] for t in counted]))}"
                    + f"; subagents {pace_share(sum(t['sub'] for t in counted), sum(t['spend'] for t in counted))} of the spend")
    rows += pace_estimates_held(project, chosen)
    rows.append("")
    rows += pace_guards(project, chosen, numbers)
    rows += ["## Where the time went", "", "| | time | share |", "|---|---:|---:|"]
    for name, group in PACE_GROUPS:
        part = sum(kinds.get(k, 0) for k in group)
        if part >= 1:
            rows.append(f"| **{name}** | {pace_time(part)} | {pace_share(part, total)} |")
            if len(group) > 1:
                for k in group:
                    if kinds.get(k, 0) >= 1:
                        rows.append(f"| {PACE_LABEL[k]} | {pace_time(kinds[k])} | {pace_share(kinds[k], total)} |")
    rows += pace_returned(chosen, conf["weights"])
    rows += pace_floor(project, chosen)
    rows += pace_by_hand(project, chosen)
    changes = [compare] if compare else pace_merged(chosen, [c for c in pace_changes(project) if chosen[0]["first"] < c[0] < chosen[-1]["last"]])
    if not compare:   # the newest few, and every spry update however busy the day around it
        changes = [c for n, c in enumerate(changes) if n >= len(changes) - PACE_CHANGES_SHOWN or PACE_UPDATE + ":" in c[1]]
    rows += ["", "## Before and after each change", ""]
    if not changes:
        rows += ["- no dated change in this range: a process-changes row or a config commit marks one", ""]
    for at, label in reversed(changes):
        rows += pace_compare(chosen, at, label, conf["weights"], conf["buckets"])
    flagged = [(s, pace_flags(project, s)) for s in reversed(chosen)]
    rows += pace_flags_counted(project, chosen)
    rows += ["## Flags", ""]
    listed = [f"- {s['id']}: {f}" for s, flags in flagged for f in flags]
    rows += (listed[:40] or ["- none"]) + [""]
    rows += ["## Slices, newest first", "",
             "| slice | active | " + " | ".join(name for name, _ in PACE_GROUPS) + " | full gates (failed) | review agents | sessions |",
             "|---|---:|" + "---:|" * len(PACE_GROUPS) + "---:|---:|---:|"]
    for s, _ in flagged[:60]:
        active = pace_active(s)
        shares = [pace_share(pace_group(s, group), active) for _, group in PACE_GROUPS]
        full = pace_full_gates(s)
        rows.append(f"| {s['id']} | {pace_time(active)} | " + " | ".join(shares)
                    + f" | {len(full)} ({sum(1 for g in full if not g.get('ok', True))}) | {len(s.get('reviews', []))} | {s['sessions']} |")
    sized = {}
    for s in chosen:
        if s.get("lines"):
            sized.setdefault(pace_bucket(s["lines"], conf["buckets"]), []).append(s)
    if sized:
        def spread(key, values):   # the quartiles once four slices give them, else the median alone
            values = [v for v in values if v is not None]
            return pace_spread(key, pace_quartiles(values)) if len(values) >= 4 else pace_shown(key, pace_median(values))
        rows += ["", "## By size", "", "Medians; each *per 100 lines* is p25 / median / p75 once a size has four slices. "
                 "A slice is set against slices of its own size (`pace.buckets`, in changed lines).", "",
                 "| lines changed | slices | active | active per 100 lines | spend | spend per 100 lines | peak context | bugs filed later |",
                 "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for label in [pace_bucket(n, conf["buckets"]) for n in [1] + conf["buckets"]]:
            group = sized.get(label)
            if group:
                tokens = [numbers[s["id"]] or {} for s in group]
                later = [len(s["bugs"]) for s in group if s.get("bugs") is not None]
                rows.append(f"| {label} | {len(group)} | {pace_time(pace_median([pace_active(s) for s in group]))} | "
                            f"{spread('active time per 100 lines', [pace_active(s) / s['lines'] * 100 for s in group])} | "
                            f"{pace_tokens(pace_median([t.get('spend') for t in tokens]))} | "
                            f"{spread('spend per 100 lines', [t.get('per100') for t in tokens])} | "
                            f"{pace_tokens(pace_median([t.get('peak') for t in tokens]))} | "
                            + (f"{sum(later)} ({sum(later) / len(later):.2f} a slice)" if later else "–") + " |")
        rows += [""] + pace_break_even(project, slices)
    rows += pace_by_level(chosen, numbers, pace_code_only_since(project))
    if counted or any(s.get("falsify") or pace_reruns(s)["retries"] for s in chosen):
        rows += ["", "## Tokens, falsify and reruns, newest first", "",
                 "Spend is in input-token equivalents (`pace.token_weights`). *Same code*: full gates that ran tests "
                 "on code a full gate had already tested.", "",
                 "| slice | lines | spend | per 100 lines | subagents | peak context | entering close | falsify runs | controls "
                 "| caught | survived | unreliable | a control | full gates with tests (same code) | quiet retries (lost) |",
                 "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for s, _ in flagged[:60]:
            t, f, r = numbers[s["id"]] or {}, pace_falsify(s) or {}, pace_reruns(s)
            cells = [str(s.get("lines") or "–"), pace_tokens(t.get("spend")), pace_tokens(t.get("per100")),
                     pace_share(t["sub"], t["spend"]) if t else "–", pace_tokens(t.get("peak")), pace_tokens(t.get("close"))]
            cells += [str(f.get(k, "–")) for k in ("runs", "controls", "caught", "survived", "unreliable")]
            cells += [f"{f['each']:.1f}s" if f.get("each") else "–", f"{r['tested']} ({r['same']})",
                      f"{r['retries']} ({pace_time(r['lost'])})" if r["retries"] else "0"]
            rows.append(f"| {s['id']} | " + " | ".join(cells) + " |")
    subs = {}
    for s in chosen:
        for kind, n, seconds, spend in pace_subs(s, conf["weights"]):
            cell = subs.setdefault(kind, {"n": 0, "slices": 0, "seconds": 0, "spend": 0, "each": []})
            cell["n"], cell["slices"], cell["seconds"], cell["spend"] = cell["n"] + n, cell["slices"] + 1, cell["seconds"] + seconds, cell["spend"] + spend
            cell["each"].append(seconds / n)
    if subs:
        rows += ["", "## Subagents", "", "By what each was started for, from its description. The time is the subagent's own "
                 "work, beside the session's; the session's wait for it is *subagents waited on*.", "",
                 "| started for | subagents | slices | their time | median a subagent | spend |", "|---|---:|---:|---:|---:|---:|"]
        for kind in PACE_AGENTS:
            if kind in subs:
                c = subs[kind]
                rows.append(f"| {kind} | {c['n']} | {c['slices']} | {pace_time(c['seconds'])} | {pace_time(pace_median(c['each']))} | "
                            f"{pace_tokens(c['spend']) if c['spend'] else '–'} |")
    rows += pace_patterns(project, chosen)
    found = [s for s, _ in flagged[:60] if s.get("design") or s.get("review") or s.get("returned") or s.get("choices") is not None
             or s.get("bugs")]
    if found:
        rows += ["", "## Findings, newest first", "", "What each slice file records: the design review before any code, the "
                 "review at close, what falsify returned — survivors a test now catches, survivors accepted with a reason, tests the "
                 "branch lost — and, where the project's process lists them, the choices taken without asking. "
                 "*Questions* are the ones the agent put to you, from the session log. *Bugs filed later* are the bugs whose "
                 "`introduced_by` names the slice — what got past both reviews.", "",
                 "| slice | design review: Blocker | Should | asked | review: Blocker | Should | Nit | fixed "
                 "| falsify: now caught | accepted | lost | questions | choices taken | bugs filed later |",
                 "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
        for s in found:
            d, r, f = s.get("design") or {}, s.get("review") or {}, s.get("returned") or {}
            cells = [d.get(k, "–") for k in ("blockers", "shoulds", "asked")] + [r.get(k, "–") for k in ("blockers", "shoulds", "nits", "fixed")]
            cells += [f.get(k, "–") for k in ("turned", "accepted", "lost")]
            later = "–" if s.get("bugs") is None else pace_bugs_said(s["bugs"]) or "0"
            rows.append(f"| {s['id']} | " + " | ".join(str(c) for c in cells + [s.get("questions", 0), "–" if s.get("choices") is None else s["choices"], later]) + " |")
    red = {}
    for s in chosen:
        for name, cell in pace_red_checks(s).items():
            into = red.setdefault(name, {"runs": 0, "slices": 0, "rules": {}})
            into["runs"], into["slices"] = into["runs"] + cell["runs"], into["slices"] + 1
            for rule, times in cell["rules"].items():
                r = into["rules"].setdefault(rule, [0, 0, 0])   # times named, red runs, slices
                r[0], r[1], r[2] = r[0] + times, r[1] + cell["rule_runs"][rule], r[2] + 1
    if red:
        rows += ["", "## Red checks", "", "Each check that failed a gate, fast or full. A test step is not a check.", "",
                 "| check | red runs | slices |", "|---|---:|---:|"]
        rows += [f"| {name} | {c['runs']} | {c['slices']} |" for name, c in sorted(red.items(), key=lambda kv: -kv[1]["runs"])]
        ruled = sorted(((r[1], r[0], name, rule, r[2]) for name, c in red.items() for rule, r in c["rules"].items()), reverse=True)[:20]
        if ruled:
            rows += ["", "The rules their output named, by red runs — each one a convention to teach or a rule to fix "
                     "automatically. Recorded since spry 0.50.0.", "",
                     "| check | rule | red runs | times named | slices |", "|---|---|---:|---:|---:|"]
            rows += [f"| {name} | `{rule}` | {runs} | {times} | {slices} |" for runs, times, name, rule, slices in ruled]
    steps = {}
    for s in chosen:
        for g in s["gates"]:
            for name, seconds, *_ in g.get("steps", []):
                steps.setdefault(name, []).append(seconds)
    if steps:
        rows += ["", "## Gate steps", "", "| step | runs | total | median | longest |", "|---|---:|---:|---:|---:|"]
        for name, values in sorted(steps.items(), key=lambda kv: -sum(kv[1])):
            rows.append(f"| {name} | {len(values)} | {pace_time(sum(values))} | {pace_median(values):.1f}s | {max(values):.1f}s |")
    rows += pace_loading(chosen)
    rows += pace_picked(chosen)
    rows += pace_rescued(chosen)
    calls =sorted(([v, k, h, s["id"]] for s in chosen for v, k, h in s.get("slowest", [])), reverse=True)[:15]
    if calls:
        rows += ["", "## Slowest single calls", "", "| time | slice | kind | command |", "|---:|---|---|---|"]
        for v, k, h, slice_id in calls:
            rows.append(f"| {pace_time(v)} | {slice_id} | {PACE_LABEL.get(k, k)} | `{h[:80].replace('|', '¦').replace('`', '')}` |")
    return "\n".join(rows) + "\n"


PACE_LOAD_RUNS = 30   # the newest gates and falsify runs whose loading pace sets beside their testing


def pace_loading(chosen: list) -> list:
    """CH-219: the median of loading over testing in the newest gates and falsify runs that recorded both."""
    said = []
    for kind, runs in (("gate", [g for s in chosen for g in s["gates"]]),
                       ("falsify", [f for s in chosen for f in s.get("falsify", [])])):
        runs = [r.get("load") for r in sorted((r for r in runs if r.get("load")), key=lambda r: r.get("at") or 0)]
        sums = [[sum(v[0] for v in r.values()), sum(v[1] for v in r.values())] if isinstance(r, dict) else r
                for r in runs]
        ratios = [load / max(tests, 0.1) for load, tests in sums[-PACE_LOAD_RUNS:]]
        if ratios:
            said.append(f"{kind} {pace_median(ratios):.1f}× over {len(ratios)} run{'s' if len(ratios) != 1 else ''}")
    return ["", "## Loading", "", "Loading code against testing it, the median of the newest runs: " + " · ".join(said)
            + " — `/spry:test-all` names a package past `tests.load_ratio`."] if said else []


def pace_picked(chosen: list, top: int = 15) -> list:
    """The section *Test files picked*: the files the affected and related tests ran most, by the time
    they took across the slices' gates (CH-103). A file the runner picks often and slowly is where
    splitting it — when its tests import different code — keeps a change from picking all of it."""
    files, runs = {}, 0
    for s in chosen:
        for g in s["gates"]:
            for record in (g.get("picked") or {}).values():
                runs += 1
                for name, seconds in record.get("top") or []:
                    cell = files.setdefault(name, {"picked": 0, "times": [], "slices": set()})
                    cell["picked"] += 1
                    cell["slices"].add(s["id"])
                    if seconds is not None:
                        cell["times"].append(seconds)
    if not files:
        return []
    ranked = sorted(files.items(), key=lambda kv: (-sum(kv[1]["times"]), -kv[1]["picked"], kv[0]))[:top]
    rows = ["", "## Test files picked", "",
            f"The files the affected and related tests ran, across {runs} test steps, by their time in all of them — "
            f"each run keeps its {PICKED_KEPT} slowest. A file picked often and slowly, whose tests import different "
            "code, may split into files a change picks apart; read its imports first. Recorded since spry 0.92.0.", "",
            "| file | picked | slices | total | median |", "|---|---:|---:|---:|---:|"]
    for name, c in ranked:
        timed = c["times"]
        rows.append(f"| `{name}` | {c['picked']} | {len(c['slices'])} | "
                    + (f"{pace_time(sum(timed))} | {pace_median(timed):.1f}s |" if timed else "– | – |"))
    return rows


def pace_rescued(chosen: list) -> list:
    """The section *Rescued by a retry*: the test files that failed, then passed when only the failed
    files ran again (`tests.retry_files`), at least twice in the period — the flaky files to fix."""
    files, reruns = {}, 0
    for s in chosen:
        for g in s["gates"]:
            reruns += "rerun" in g
            for name in g.get("rescued") or []:
                cell = files.setdefault(name, {"times": 0, "slices": set()})
                cell["times"] += 1
                cell["slices"].add(s["id"])
    flaky = sorted(((n, c) for n, c in files.items() if c["times"] >= 2), key=lambda kv: (-kv[1]["times"], kv[0]))
    if not flaky:
        return []
    rows = ["", "## Rescued by a retry", "",
            f"Test files that failed, then passed when only the failed files ran again, at least twice — of {reruns} "
            "such reruns. A file here is flaky: it passes or fails on the same code. Fix it or record why it waits.", "",
            "| file | rescued | slices |", "|---|---:|---:|"]
    rows += [f"| `{name}` | {c['times']} | {len(c['slices'])} |" for name, c in flaky]
    return rows


PACE_SUMMARY = ("Limits loosened or off", "Flags, counted", "What each step returned", "Floor guard", "By size", "By level",
                "Before and after each change", "Loading", "Runs by hand")


def pace_floor(project: Project, chosen: list) -> list:
    """What the floor guard (CH-183) refused and let through while the chosen slices were built, from
    each `check --base` that found something — what falsify cannot see: suppressions, tests deleted or
    emptied, thresholds lowered, patches."""
    if not chosen:
        return []
    start, end = min(s["first"] for s in chosen), max(s["last"] for s in chosen)
    rows = [r for r in pace_steps(project) if r.get("command") == "floor" and start <= (r.get("at") or 0) <= end + DAY]
    if not rows:
        return []
    kinds = collections.Counter(k for r in rows for k in r.get("kinds") or [])
    return ["", "## Floor guard", "",
            f"{sum(r.get('refused', 0) for r in rows)} refused and {sum(r.get('allowed', 0) for r in rows)} let through, "
            f"in {len(rows)} `check --base` runs" + (": " + ", ".join(f"{k} {n}" for k, n in kinds.most_common()) if kinds else "")
            + ". A refusal counts again each time `check --base` finds it.", ""]


def pace_by_hand(project: Project, chosen: list) -> list:
    """The section *Runs by hand*: what `heavy` ran while the chosen slices were built — the tests after a merge,
    a test file, a typecheck — by name, the most time first."""
    if not chosen:
        return []
    start, end = min(s["first"] for s in chosen), max(s["last"] for s in chosen)
    names = {}
    for r in pace_steps(project):
        if r.get("command") == "heavy" and start <= (r.get("at") or 0) <= end + DAY:
            cell = names.setdefault(str(r.get("name")), [0, 0.0, 0, 0.0])
            cell[0], cell[1], cell[2] = cell[0] + 1, cell[1] + (r.get("seconds") or 0), cell[2] + (not r.get("ok"))
            cell[3] += r.get("waited") or 0
    if not names:
        return []
    ranked = sorted(names.items(), key=lambda kv: (-kv[1][1], kv[0]))
    return ["", "## Runs by hand", "", "Heavy commands run through `spry.py heavy`, outside every gate.", "",
            "| run | times | red | time | waited |", "|---|---:|---:|---:|---:|"] + [
            f"| {n.replace('|', '¦')} | {c[0]} | {c[2]} | {pace_time(c[1])} | {pace_time(c[3])} |" for n, c in ranked[:15]]


def pace_returned(chosen: list, weights: dict) -> list:
    """`## What each step returned` (CH-122): each reading step's cost beside what the slice files say it
    found, so a step that costs and returns nothing can be named — the page never judges which."""
    def subs(kind):
        cells = [c for s in chosen for c in pace_subs(s, weights) if c[0] == kind]
        if not cells:
            return "–"
        spend = sum(c[3] for c in cells)
        return f"{sum(c[1] for c in cells)} agents, {pace_time(sum(c[2] for c in cells))}" + (f", {pace_tokens(spend)}" if spend else "")
    def some(key, field):
        return sum(1 for s in chosen if (s.get(key) or {}).get(field))
    rows = []
    design = [s["design"] for s in chosen if s.get("design")]
    if design:
        rows.append(f"| design review | {len(design)} | {subs('design review')} | {sum(d['blockers'] for d in design)} Blockers "
                    f"(in {some('design', 'blockers')} slices), {sum(d['shoulds'] for d in design)} Shoulds; "
                    f"{sum(d['asked'] for d in design)} asked"
                    + (f"; {sum(d['changed'] for d in design if 'changed' in d)} of the "
                       f"{sum(d['blockers'] for d in design if 'changed' in d)} Blockers answered changed the plan"
                       if any("changed" in d for d in design) else "") + " |")
    review = [s["review"] for s in chosen if s.get("review")]
    if review:
        rows.append(f"| review at close | {len(review)} | {subs('review')} | {sum(r['blockers'] for r in review)} Blockers "
                    f"(in {some('review', 'blockers')} slices), {sum(r['shoulds'] for r in review)} Shoulds, "
                    f"{sum(r['nits'] for r in review)} Nits; {sum(r['fixed'] for r in review)} fixed, "
                    f"{sum(review_rejected(r) for r in review)} rejected |")
    proof = [s["returned"] for s in chosen if s.get("returned")]
    if proof:
        ran = [pace_falsify(s) for s in chosen if s.get("returned")]
        seconds = sum(f["seconds"] for f in ran if f)
        rows.append(f"| falsify | {len(proof)} | " + (f"{pace_time(seconds)} of runs" if seconds else "–") + " | "
                    f"{sum(f['turned'] for f in proof)} survivors now caught by a test (in {some('returned', 'turned')} slices), "
                    f"{sum(f['accepted'] for f in proof)} accepted, {sum(f['lost'] for f in proof)} tests lost — "
                    f"of {sum(f['controls'] for f in proof)} controls |")
    bugs = [s["bugs"] for s in chosen if s.get("bugs") is not None]
    if bugs:
        rows.append(f"| what got past them | {len(bugs)} | – | {sum(len(b) for b in bugs)} bugs filed later "
                    f"(in {sum(1 for b in bugs if b)} slices) |")
    if not rows:
        return []
    return ["", "## What each step returned", "",
            "Each reading step's cost beside what the slice files say it found. A survivor counts as caught by a test only "
            "once a run on spry 0.110.0 or later records it; a slice with no record of a step is left out of its row.", "",
            "| step | slices with a record | cost | returned |", "|---|---:|---|---|"] + rows


def pace_summary(page: str) -> str:
    """The part of the page a reader judges from: its head and the sections in PACE_SUMMARY — a tenth
    of the page, with no row for each slice."""
    head, *sections = page.split("\n## ")
    kept = [head.rstrip()] + ["## " + s.rstrip() for s in sections if s.split("\n", 1)[0].strip() in PACE_SUMMARY]
    return "\n\n".join(kept) + "\n"


def pace(project: Project, slice_id: str | None = None, since: str | None = None, last: int | None = None,
         compare: str | None = None, say=print, summary: bool = False) -> int:
    """`spry pace`: read what changed, keep each closed slice's numbers, write the page."""
    if slice_id and slice_id not in project.items:
        raise PlanError(f"no slice {slice_id}")
    if since and not DATE.match(since):
        raise PlanError(f"--since takes a day, YYYY-MM-DD, not {since}")
    point = pace_point(project, compare) if compare else None
    logs = pace_logs(project, say=say)
    slices = pace_slices(project, logs)
    if slice_id:
        s = slices.get(slice_id)
        if not s:
            say(f"no time found for {slice_id}: no session or step log names its branch")
            return 1
        conf = pace_config(project)
        say("\n".join(pace_slice_lines(s, pace_flags(project, s), conf)).rstrip())
        against = pace_against_size(s, slices, conf)
        if against:
            say(against)
        return 0
    page = pace_page(project, slices, since, last, point)
    target = os.path.join(project.root, ".spry", "view", "pace.md")
    os.makedirs(native(os.path.dirname(target)), exist_ok=True)
    write(target, page)
    if summary:
        say(pace_summary(page).rstrip())
        say(f"\nthe whole page, a row for each slice: {project.rel(target)}; one slice: `spry.py pace SL-n`")
        return 0
    head = page.split("## Flags")[0].split("\n")
    say("\n".join(line for line in head if line.startswith("- ")))
    say(f"page: {project.rel(target)} — `spry serve` shows it at /-/pace; `pace --summary` prints what a reader judges from")
    return 0


# ---------------------------------------------------------------- a time range for picking work up (§17)
# A hint for the person choosing what to pick up — never part of development. Only `serve` and the local
# `view` show it; no command a skill or process file runs prints it, and it is written into no plan file.

ESTIMATE_MIN = 30        # measured slices with a work order before any estimate
ESTIMATE_KIND_MIN = 10   # finished items of a kind before its typical range is given
ESTIMATES = "estimates.json"


def order_size(item: Item) -> tuple | None:
    """(words in its `## Work order`, its steps — one without `### Steps`) for a slice whose work order
    is written; else None."""
    lines = item.text.split("\n")
    found = next(((at, end) for level, title, at, end in sections(item.text) if level == 2 and title == "Work order"), None)
    if found is None:
        return None
    return len(" ".join(lines[found[0] + 1:found[1]]).split()), max(1, len(slice_steps(item.text)))


def estimate_kind(item: Item) -> str:
    return item.parent.type if item.parent and item.parent.type in ("task", "bug") else "story"


def estimate_row(size: tuple, rigor: int, kind: str) -> list:
    return [1.0, math.log(max(size[0], 1)), float(size[1]), float(rigor), float(kind == "task"), float(kind == "bug")]


def solve(a: list, b: list) -> list | None:
    """x with a·x = b, by elimination with partial pivoting; None when `a` is singular."""
    k = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(k):
        pivot = max(range(c, k), key=lambda r: abs(m[r][c]))
        if abs(m[pivot][c]) < 1e-12:
            return None
        m[c], m[pivot] = m[pivot], m[c]
        for r in range(k):
            if r != c:
                factor = m[r][c] / m[c][c]
                m[r] = [x - factor * y for x, y in zip(m[r], m[c])]
    return [m[i][k] / m[i][i] for i in range(k)]


def pace_estimator(project: Project) -> dict:
    """What `pace_estimate` reads, made once a project: from the closed slices pace keeps
    (`.spry/pace/slices/`), a log-linear fit of active time on the work order's words, its steps, its
    rigor and its item's kind, with the middle half of actual ÷ estimate — each slice estimated from the
    others only; the typical time of a slice of each rigor, and of a finished story, task and bug.
    `fit` is None below `ESTIMATE_MIN` measured slices."""
    if getattr(project, "_estimator", None) is not None:
        return project._estimator
    kept = {}
    for path in glob.glob(os.path.join(glob.escape(os.path.join(pace_home(project), "slices")), "*.json")):
        try:
            kept[os.path.basename(path)[:-5]] = pace_active(json.loads(read(path)))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    rows, ys, by_rigor = [], [], {0: [], 1: []}
    for slice_id, active in kept.items():
        item = project.items.get(slice_id)
        if item is None or item.type != "slice" or item.state != "closed" or active < 60:
            continue
        rigor = rigor_of(project, item)
        by_rigor[rigor].append(active)
        size = order_size(item)
        if size:
            rows.append(estimate_row(size, rigor, estimate_kind(item)))
            ys.append(math.log(active))
    out = {"measured": len(rows), "fit": None, "rigor": {r: pace_quartiles(v) for r, v in by_rigor.items() if len(v) >= ESTIMATE_KIND_MIN}}
    kinds = {}
    for item in project.items.values():
        if item.type in ("story", "task", "bug") and project.done(item) and not gone(item):
            parts = [kept.get(s.id) for s in project.counted(item, "slice")]
            if parts and all(parts):
                kinds.setdefault(item.type, []).append(sum(parts))
    out["kinds"] = {k: pace_quartiles(v) for k, v in kinds.items() if len(v) >= ESTIMATE_KIND_MIN}
    if len(rows) >= ESTIMATE_MIN:
        k = len(rows[0])
        ridge = [[1e-3 if i == j and i else 0.0 for j in range(k)] for i in range(k)]
        xtx = [[sum(r[i] * r[j] for r in rows) + ridge[i][j] for j in range(k)] for i in range(k)]
        xty = [sum(r[i] * y for r, y in zip(rows, ys)) for i in range(k)]
        coef = solve(xtx, xty)
        ratios = []
        for r, y in zip(rows, ys):   # each slice from the others only
            own = solve([[xtx[i][j] - r[i] * r[j] for j in range(k)] for i in range(k)], [xty[i] - r[i] * y for i in range(k)])
            if own:
                ratios.append(math.exp(y - sum(c * x for c, x in zip(own, r))))
        middle = pace_quartiles(ratios)
        if coef and middle:
            out["fit"] = (coef, middle[0], middle[2])
    project._estimator = out
    return out


def pace_estimate(project: Project, item: Item) -> tuple | None:
    """(about, low, high) in seconds for a slice, story, task or bug not yet done; None when there is
    none. A slice with its work order: the fit; without one, the typical slice of its rigor. A story, task
    or bug: the sum of its unfinished slices once every one has its work order — else None, and its
    kind's typical range is given once, in the backlog's legend (`estimate_legend`)."""
    if item is None or project.done(item) or gone(item):
        return None
    est = pace_estimator(project)
    if est["fit"] is None:
        return None
    if item.type == "slice":
        size = order_size(item)
        if size is None:
            typical = est["rigor"].get(rigor_of(project, item))
            return (typical[1], typical[0], typical[2]) if typical else None
        coef, low, high = est["fit"]
        about = math.exp(sum(c * x for c, x in zip(coef, estimate_row(size, rigor_of(project, item), estimate_kind(item)))))
        return about, about * low, about * high
    if item.type not in ("story", "task", "bug"):
        return None
    left = [s for s in project.counted(item, "slice") if not project.done(s) and not gone(s)]
    if not left or any(order_size(s) is None for s in left):
        return None
    parts = [pace_estimate(project, s) for s in left]
    return None if None in parts else tuple(sum(p[i] for p in parts) for i in range(3))


def rough_time(seconds: float) -> str:
    """5m steps under an hour, 15m steps under ten hours, whole hours after: 45m, 1h30, 12h."""
    minutes, quarters = int(round(seconds / 300)) * 5, int(round(seconds / 900))
    if minutes < 60:
        return f"{max(5, minutes)}m"
    if quarters < 40:
        return f"{quarters // 4}h" + (f"{quarters % 4 * 15:02d}" if quarters % 4 else "")
    return f"{int(round(seconds / 3600))}h"


def estimate_text(found: tuple) -> str:
    return f"about {rough_time(found[0])}, likely {rough_time(found[1])}–{rough_time(found[2])}"


def estimate_legend(project: Project) -> str:
    est = pace_estimator(project)
    if est["fit"] is None:
        return (f"*Time*: no estimate yet — this clone's pace history holds {est['measured']} measured slice"
                f"{'s' if est['measured'] != 1 else ''} with a work order; estimates start at {ESTIMATE_MIN}.")
    kinds = [f"a {kind} {rough_time(q[0])}–{rough_time(q[2])} (median {rough_time(q[1])})"
             for kind in ("story", "task", "bug") for q in [est["kinds"].get(kind)] if q]
    return (f"*Time*: a rough range of active time from this clone's pace history ({est['measured']} slices) — a hint "
            "for picking work up, never a target; half of past slices landed inside their range."
            + (f" Typically, {', '.join(kinds)}." if kinds else ""))


def backlog_times(project: Project, text: str) -> str:
    """The backlog block with a *Time* column on each slice table and the legend after it — added when a
    page is rendered (`serve`, `view`), never to the committed block."""
    est = pace_estimator(project)
    out, table = [], False
    for line in text.split("\n"):
        if est["fit"] is not None and line.startswith("| # | Slice |"):
            table = True
            out.append(line + " Time |")
        elif table and line.startswith("|--:|"):
            out.append(line + "---|")
        elif table and line.startswith("| "):
            found = re.match(r"\| \d+ \| \[([A-Z]+-\d+) ", line)
            got = pace_estimate(project, project.items.get(found.group(1))) if found else None
            out.append(line + f" {estimate_text(got) if got else '—'} |")
        else:
            table = False
            out.append(line)
    return "\n".join(out) + "\n\n" + estimate_legend(project)


def pace_record_estimate(project: Project, slice_id: str) -> None:
    """Keep the estimate made when a slice's work order is first published, in `.spry/pace/estimates.json`
    (never committed), so `pace` can show whether estimates hold. Never fails, never prints."""
    try:
        got = pace_estimate(project, project.items.get(slice_id))
        if got is None:
            return
        path = os.path.join(pace_home(project), ESTIMATES)
        kept = json.loads(read(path)) if os.path.isfile(native(path)) else {}
        if slice_id in kept:
            return
        kept[slice_id] = {"at": round(time.time()), "about": round(got[0]), "low": round(got[1]), "high": round(got[2])}
        os.makedirs(native(os.path.dirname(path)), exist_ok=True)
        write(path, json.dumps(kept, indent=1, sort_keys=True) + "\n")
    except Exception:  # noqa: BLE001 — an estimate never stands in a slice's way
        pass


def pace_estimates_held(project: Project, chosen: list) -> list:
    """The page's line on the estimates recorded for these slices: how often the real time fell inside
    the range, and within twice the estimate either way."""
    try:
        kept = json.loads(read(os.path.join(pace_home(project), ESTIMATES)))
    except (OSError, ValueError):
        return []
    if not isinstance(kept, dict):
        return []
    pairs = [(kept[s["id"]], pace_active(s)) for s in chosen if isinstance(kept.get(s["id"]), dict) and pace_active(s) > 0]
    pairs = [(e, real) for e, real in pairs if all(isinstance(e.get(k), (int, float)) and e[k] > 0 for k in ("about", "low", "high"))]
    if not pairs:
        return []
    inside = sum(1 for e, real in pairs if e["low"] <= real <= e["high"])
    within = sum(1 for e, real in pairs if e["about"] / 2 <= real <= e["about"] * 2)
    return [f"- time estimates, recorded when a work order was first published: {len(pairs)} slices; the real time inside "
            f"the range in {pace_share(inside, len(pairs))}, within 2× of the estimate in {pace_share(within, len(pairs))}"]


# ---------------------------------------------------------------- sized slices (CH-215, CH-216)

ESTIMATE_WINDOW = 30      # the closed slices whose estimates set the correction
ESTIMATE_LEAST = 10       # fewer than this, no correction
ESTIMATE_SMALLEST = 100   # an estimate under this many lines says little about a miss
BREAK_EVEN_LEAST = 80     # slices with code, fewer than this and the break-even is not read
BREAK_EVEN_DAYS = 60
BREAK_EVEN_MOST = 200     # the newest this many: the fit is over every pair
BREAK_EVEN_RESAMPLES = 200
BUGS_AGED_DAYS = 14
BUGS_A_SIDE = 20


def estimate_of(item) -> int | None:
    """A slice's `estimate_lines:` — the code lines its steps summed to at /spry:slice; None when unset."""
    value = item.fm.get("estimate_lines")
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    text = str(value if value is not None else "").strip()
    return int(text) if text.isdecimal() else None


def estimate_correction(project: Project) -> dict:
    """{"n", and once there are enough: "median", "low", "high"} — code lines built (the squash commit's
    source lines) over `estimate_lines`, for the newest closed slices with an estimate of 100 or more and
    code built. Read from git and the committed slice files, so every clone gets the same number."""
    estimates = {i.id: estimate_of(i) for i in project.of_type("slice")}
    estimates = {k: v for k, v in estimates.items() if v and v >= ESTIMATE_SMALLEST}
    ratios = []
    if estimates:   # the squash commits' messages first, cheap; their numstat only for slices with an estimate
        main = main_branch(project)   # the remote's, where it is known: every clone then reads the same commits
        ref = f"{REMOTE}/{main}" if git(project.root, "rev-parse", "--verify", "--quiet", f"{REMOTE}/{main}^{{commit}}").returncode == 0 else main
        done = git(project.root, "log", ref, "--grep=^Slice:", "--format=%x1e%H%n%B", "--", ".")
        wanted, seen = [], set()
        for chunk in done.stdout.split("\x1e") if done.returncode == 0 else []:
            named = re.search(r"^Slice:\s*(\S+)\s*$", chunk, re.M)
            if named and named.group(1) in estimates and named.group(1) not in seen:
                seen.add(named.group(1))
                wanted.append((chunk.split("\n", 1)[0].strip(), named.group(1)))
        wanted, kind = wanted[:2 * ESTIMATE_WINDOW], file_kinds(project)
        shown = git(project.root, "show", "--format=%x1e%H", "--numstat", "--no-renames", "--relative",
                    *[sha for sha, _ in wanted]) if wanted else None
        built = {}
        for chunk in shown.stdout.split("\x1e") if shown is not None and shown.returncode == 0 else []:
            sha, _, rest = chunk.partition("\n")
            built[sha.strip()] = numstat_kinds(rest, kind).get("source", 0)
        for sha, slice_id in wanted:   # newest first, as `git log` gives them
            if built.get(sha):
                ratios.append(built[sha] / estimates[slice_id])
                if len(ratios) == ESTIMATE_WINDOW:
                    break
    if len(ratios) < ESTIMATE_LEAST:
        return {"n": len(ratios)}
    low, median, high = pace_quartiles(ratios)
    return {"n": len(ratios), "median": median, "low": low, "high": high}


def estimate_line(project: Project) -> str:
    """The line `brief <parent>` prints for /spry:slice: how far this project's estimates usually miss."""
    c = estimate_correction(project)
    if "median" not in c:
        return f"estimates: not enough slices yet ({c['n']} of {ESTIMATE_LEAST} closed with `estimate_lines` of " \
               f"{ESTIMATE_SMALLEST} or more) — no multiplier"
    m = c["median"]
    how = f"run {m:.1f}× low" if m >= 1.05 else f"run high: {m:.1f}× of the estimate was built" if m <= 0.95 else "hold"
    return (f"estimates here {how} (median, middle half {c['low']:.1f}–{c['high']:.1f}×, {c['n']} slices): "
            f"multiply each step's estimate by {m:.1f}")


def theil_sen(points: list) -> tuple | None:
    """(intercept, slope) — the median of every pair's slope, then the median intercept: one slice far
    off the line moves it little, where least squares swings."""
    slopes = sorted((y2 - y1) / (x2 - x1) for i, (x1, y1) in enumerate(points) for x2, y2 in points[i + 1:] if x2 != x1)
    if not slopes:
        return None
    n = len(slopes)
    slope = slopes[n // 2] if n % 2 else (slopes[n // 2 - 1] + slopes[n // 2]) / 2
    return pace_median([y - slope * x for x, y in points]), slope


def pace_person(s: dict) -> float:
    """The person's own time in a slice: waiting on them, a question to them, them busy elsewhere."""
    return sum(s["kinds"].get(k, 0) for k in ("you", "question", "elsewhere"))


def pace_break_even(project: Project, slices: dict, now: float | None = None) -> list:
    """`pace --summary`'s break-even line (CH-216): the size where a slice's fixed cost equals what its
    lines cost — a Theil–Sen line of active time, the person's left out, against code lines, over the
    60 days before the newest slice; its middle half from 200 seeded resamples. Advice: the cap is the project's to set."""
    cap = steps_config(project)["max_lines"]
    cap_said = f" — the cap is {cap}" if cap else " — no cap"
    coded = sorted((s for s in slices.values() if s.get("last") and (s.get("split") or {}).get("source")), key=lambda s: s["last"])
    if coded:
        coded = [s for s in coded if s["last"] >= coded[-1]["last"] - BREAK_EVEN_DAYS * 86400]
    if len(coded) < BREAK_EVEN_LEAST:
        return [f"- break-even: not enough slices yet ({len(coded)} with code in {BREAK_EVEN_DAYS} days, "
                f"{BREAK_EVEN_LEAST} needed){cap_said}"]
    coded = coded[-BREAK_EVEN_MOST:]
    points = [(s["split"]["source"], max(pace_active(s) - pace_person(s), 0)) for s in coded]
    fit = theil_sen(points)
    rng, found = random.Random(0), []
    for _ in range(BREAK_EVEN_RESAMPLES):
        again = theil_sen([points[rng.randrange(len(points))] for _ in points])
        if again:
            found.append(again)
    slopes = pace_quartiles([m for _, m in found])
    if len({x for x, _ in points}) == 1:
        return [f"- no break-even: every slice here is one size ({len(coded)} slices){cap_said}"]
    if not fit or fit[1] <= 0 or not slopes or slopes[0] <= 0:
        return [f"- no break-even: time does not grow with size here ({len(coded)} slices, your time left out){cap_said}"]
    intercept, slope = fit
    if intercept <= 0:
        return [f"- no break-even: a slice here has no fixed cost to spread ({len(coded)} slices, your time left out){cap_said}"]
    low, _, high = pace_quartiles([max(b, 0) / m for b, m in found if m > 0]) or (None, None, None)
    tens = lambda v: int(round(v / 10.0)) * 10   # noqa: E731
    middle = f"middle half {tens(low)}–{tens(high)}; " if low is not None else ""
    rows = [f"- break-even: about {tens(intercept / slope)} code lines ({middle}fixed {intercept / 60:.0f} min a slice, "
            f"{slope * 100 / 60:.1f} min a 100 lines, {len(coded)} slices, your time left out){cap_said}"]
    now = time.time() if now is None else now
    aged = [s for s in coded if s.get("bugs") is not None and s["last"] <= now - BUGS_AGED_DAYS * 86400]
    line = intercept / slope
    below = [s for s in aged if s["split"]["source"] <= line]
    above = [s for s in aged if s["split"]["source"] > line]
    if len(below) < BUGS_A_SIDE or len(above) < BUGS_A_SIDE:
        rows.append(f"- bugs: not enough slices yet ({len(below)} below, {len(above)} above, {BUGS_A_SIDE} a side, "
                    f"merged {BUGS_AGED_DAYS} days ago or more)")
    else:
        def rate(group):
            return sum(len(s["bugs"]) for s in group) * 100 / sum(s["split"]["source"] for s in group)
        rows.append(f"- bugs filed later a 100 code lines: {rate(below):.2f} below the break-even ({len(below)} slices), "
                    f"{rate(above):.2f} above ({len(above)})")
    return rows


def pace_on_merge_check(project: Project, slice_id: str) -> None:
    """Keep a passing slice's numbers, reading only logs touched since its file was made."""
    try:
        item = project.items[slice_id]
        made = git(project.root, "log", "-1", "--diff-filter=A", "--format=%ct", "--", project.rel(item.doc)).stdout.strip()
        newer = float(made) - 86400 if made else time.time() - 30 * 86400
        pace_slices(project, pace_logs(project, newer_than=newer), only=slice_id)
    except Exception:  # noqa: BLE001 — pace never stands between a slice and its merge
        pass


# ---------------------------------------------------------------- commands

def args_pace(p):
    p.add_argument("slice", nargs="?", help="one slice in detail")
    p.add_argument("--since", metavar="YYYY-MM-DD", help="slices active since this day")
    p.add_argument("--last", type=int, metavar="N", help="the last N slices")
    p.add_argument("--compare", metavar="POINT", help="before and after a date, a CH-n or a commit")
    p.add_argument("--summary", action="store_true", help="print the head, the limits loosened, the flags counted, "
                                                            "the size table and before/after — not a row for each slice")


def cmd_pace(project, args) -> int:
    try:
        return pace(project, args.slice, args.since, args.last, args.compare, summary=args.summary)
    except PlanError as e:
        print(str(e), file=sys.stderr)
        return 2


command("pace", "where slices' time and tokens went — the agent, checks, waiting on you — from this clone's logs",
        args_pace, cmd_pace)
