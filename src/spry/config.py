# ---------------------------------------------------------------- config

# Every key of `spry/spry.config.json`: its kind, its default, and what it means — the one place a
# default is written. `check` refuses a key that is not here (a typo is otherwise silent) and warns on
# a value of the wrong kind. Kinds: text, whole (a whole number), number, bool, list, map (any keys:
# globs, names), object (only the keys listed under it); `a|b` is either. A default of None means the
# key is off, or the code has none.
CONFIG = [
    ("spry", "text", None, "the spry version vendored into this project"),
    ("spry_baseline", "text", None, "the last changelog entry (CH-n) this project considered"),
    ("tool", "object", None, "the tool's hashes, written by `patch`: never edited by hand"),
    ("tool.stock", "text", None, "the release as spry shipped it"),
    ("tool.patched", "text", None, "the tool with the project's patches (spry/tool/patches/); check fails on any other"),
    ("product", "text", None, "the product's name; scrub treats it as a private word"),
    ("levels", "list", ["milestone", "epic", "feature", "story"], "the planning levels, biggest first"),
    ("ids", "map", {"milestone": "M", "epic": "E", "feature": "F", "story": "S", "slice": "SL", "task": "T",
                    "bug": "B", "decision": "D", "pattern": "P"}, "the prefix of each type's IDs"),
    ("team", "object", None, "who works on the project"),
    ("team.members", "list", [], "name, GitHub handle and roles of each person; empty means solo"),
    ("team.review", "map", {}, "which roles review which paths, for `codeowners`"),
    ("team.approval", "object", None, "what a team PR with no approval does at merge"),
    ("team.approval.missing", "text", "block", "block or warn"),
    ("team.approval.exempt", "list", [], "GitHub logins whose PRs need no approval"),
    ("budgets", "map", {}, "the most lines a file matching each glob may have"),
    ("budget_warn", "number", 0.9, "the share of a budget at which check warns a file is near it"),
    ("glossary", "text", "spry/knowledge/glossary.md", "where the glossary is"),
    ("always_check", "list", [], "knowledge files every conflict check reads"),
    ("tidy", "object", None, "/spry:tidy and /spry:test-review"),
    ("tidy.falsify_cap", "number", 30, "minutes of falsify a code tidy task may need"),
    ("tidy.tests", "list", [], "globs of shared test code outside tests.match"),
    ("checks", "object", None, "the fast checks and what never needs a test run"),
    ("checks.fast", "list", [], "format, lint and type checks, as {name, run, fix, inputs, reuse}, cheapest first"),
    ("checks.docs", "list", ["spry/**", "**/*.md"], "globs of files whose change never needs a test run"),
    ("checks.generated", "list", [], "globs of files a command writes"),
    ("checks.generate", "list", [], "{files: [globs], run: command, name?}: a branch that changes these files has the full gate run the command; red when they then differ"),
    ("checks.baselines", "list", [], "a tool's own ratchet files (a clone or unused baseline): the floor guard refuses a branch that adds to one"),
    ("checks.lock", "bool|object", {"slots": "auto", "long": 15},
     "heavy runs queue for a slot across the clone's worktrees; false is off, true one slot"),
    ("checks.lock.slots", "whole|text", "auto", "how many run at once; auto: one per 4 cores and 8 GiB, 1 to 4"),
    ("checks.lock.long", "number", None, "minutes from which a run takes only the first slot"),
    ("checks.lock.untimed", "text", "long", "a `heavy` run never timed before: long takes only the first slot, short any"),
    ("checks.lock_path", "text", "", "the lock file; default: one per clone, in the temporary folder"),
    ("tests", "object", None, "how the project's tests run"),
    ("tests.match", "list", ["**/*.test.*", "**/*.spec.*", "**/*_test.*", "**/test_*.py", "**/tests/**"],
     "globs that find test files"),
    ("tests.affected", "text", "", "runs only the tests the working tree affects"),
    ("tests.retry", "text", "", "the affected tests again, once, with no parallelism, after a timeout — every kind they run"),
    ("tests.retry_when", "text", r"timed? ?out|timeout|ETIMEDOUT", "a pattern in the output that marks a timeout"),
    ("tests.retry_files", "bool", False, "after a red affected or related run that provably finished, rerun only its failed files"),
    ("tests.retry_max", "whole", 8, "the most failed files tests.retry_files reruns"),
    ("tests.load_when", "text", r"Failed to start forks worker|EADDRINUSE|EMFILE|ENOMEM|ECONNREFUSED|ECONNRESET"
                                r"|ENOTFOUND|EAI_AGAIN|command not found",
     "a pattern in the output that marks the machine's failure, not the code's"),
    ("tests.always", "list", [], "commands run after the tests whenever code changed, as {name, run, inputs, reuse}; inputs: "
     "globs of the documents it reads, reuse: false when its answer can change with no file changing, \"commit\" when it reads commits"),
    ("tests.all", "text", "", "every test, in parallel where the runner allows"),
    ("tests.junit", "text", "", "where the runner writes JUnit XML"),
    ("tests.file_seconds", "number", 0, "the run-time ceiling a test file; /spry:test-all names one over it (CH-222); 0 is off"),
    ("tests.load_ratio", "number", 2, "a package's loading against its testing, past which /spry:test-all names it (CH-219, CH-222); 0 is off"),
    ("tests.load_seconds", "number", 20, "the loading, in seconds of a run, under which a package is never named"),
    ("tests.list", "text", "", "lists the tests in {files}, one per line"),
    ("tests.parts", "list", [], "parts of the suite that run differently: {name, run, stack}"),
    ("ci", "object", None, "what CI runs"),
    ("ci.mode", "text", "full", "light: check alone, the tests in the local gate · off: no workflow · full: the tests in CI too"),
    ("ci.index", "text", "merge", "who refreshes the progress tables: daily (CI, once a day; the template's) or merge (merge-finish, after each merge); off always merges"),
    ("merge", "object", None, "how a slice's pull request merges"),
    ("merge.critical_tests", "bool", False, "merge-check blocks a slice whose `critical` criterion no test names; always so while `quick` is set"),
    ("merge.ask", "text", "always", "always: every merge is asked · full: a light slice whose close review found nothing for a person merges without the ask"),
    ("gate", "object", None, "the gate"),
    ("gate.keep_going", "text", "fast", "after a failed check: fast, all or off"),
    ("gate.quick", "number", 20, "fast checks usually done in this many seconds run first; after a red, slower ones do not run; 0 is off"),
    ("stack", "object", None, "the local services the tests need"),
    ("stack.running", "text", None, "exits 0 when they are up"),
    ("stack.up", "text", None, "starts them and waits until they are healthy"),
    ("stack.down", "text", None, "stops them, keeping their data"),
    ("addons", "list", [], "the add-ons this project took, each a plugin beside spry's — `kit addon <name>` adds one"),
    ("explore", "object", None, "an isolated instance for /spry-qa:explore, the QA add-on's"),
    ("explore.env", "text", None, "a file sourced in every shell"),
    ("explore.up", "text", None, "starts the instance"),
    ("explore.down", "text", None, "stops it"),
    ("explore.fixture", "text", None, "creates the starting data"),
    ("falsify", "object", None, "proving a slice's tests notice its safeguards"),
    ("falsify.enabled", "bool", True, "false: no falsify — `falsify suggest` and `run` do nothing, and merge-check asks for no controls"),
    ("falsify.parallel", "bool|whole", False, "false, true, or how many worktrees run controls at once"),
    ("falsify.timeout", "number", 600, "seconds before a test run is stopped"),
    ("falsify.share", "list", [], "extra folders linked into each worktree"),
    ("falsify.keep_worktrees", "bool", True, "keep the worktrees between runs"),
    ("falsify.setup", "text", "", "a command run once in each slot"),
    ("falsify.controls", "text", "guards", "which added lines are drafted: guards or operators"),
    ("falsify.exclude", "list", [], "globs of files whose lines are never falsified"),
    ("falsify.runners", "list", [], "how to run a list of test files: {match, command, named, cwd, coverage, …}"),
    ("falsify.experimental", "list", [], "warm-runner trials, each removable: fresh-by-run, map"),
    ("falsify.coverage", "object", None, "coverage for suggest --whole, estimate and tidy-merge"),
    ("falsify.coverage.command", "text", "", "runs test files with coverage: {files}"),
    ("falsify.coverage.named", "text", "", "runs tests by name with coverage: {names}"),
    ("falsify.coverage.lcov", "text", "", "where the lcov report is written"),
    ("pace", "object", None, "/spry:pace"),
    ("pace.away", "number", 30, "minutes of quiet that count as away"),
    ("pace.logs", "list", [], "extra folders of session logs to read"),
    ("pace.flags", "map", {"falsify_share": 0.2, "session_share": 0.2, "lock_share": 0.15, "merge_wait_share": 0.5,
                           "review_agents": 3, "lone_share": 0.15}, "when a slice is flagged"),
    ("pace.token_weights", "map", {"input": 1.0, "cache_read": 0.1, "cache_write_5m": 1.25, "cache_write_1h": 2.0,
                                   "output": 5.0}, "what a token of each kind costs against one fresh input token"),
    ("pace.buckets", "list", [300, 700, 1300, 2500], "changed lines where one size bucket ends and the next starts"),
    ("hooks", "list|object", None, "the Claude Code hooks that are on, by name (`spry config --explain hooks` lists them)"),
    ("worktrees", "object", None, "the worktrees sessions build in"),
    ("worktrees.dir", "text", ".claude/worktrees", "where worktree new makes them"),
    ("worktrees.home_branch", "text", "alt{index}", "the branch a worktree rests on between slices"),
    ("worktrees.max", "whole", 4, "how many worktree new makes"),
    ("worktrees.setup", "text", "", "your script, run once in a new worktree"),
    ("worktrees.share", "list", [], "files copied from the main checkout into a new worktree"),
    ("worktrees.stale_after", "number", 12, "hours after which a claim nobody renewed can be taken"),
    ("memory", "object", None, "/spry:memory-check"),
    ("memory.index_lines", "whole", 60, "lines in MEMORY.md"),
    ("memory.index_bytes", "whole", 8000, "bytes in MEMORY.md"),
    ("memory.line_chars", "whole", 200, "characters in one index line"),
    ("memory.stale_days", "whole", 30, "days after which a project memory is noted"),
    ("slices", "object", None, "how slices are built"),
    ("slices.fresh_context", "whole", 150_000, "tokens of context above which a skill starts fresh; 0 is off"),
    ("slices.stop_after_plan", "bool", False, "past slices.fresh_context, publish open --build stops: the build starts fresh"),
    ("slices.story", "object", None, "one slice for a whole story, task or bug"),
    ("slices.story.whole", "bool", False, "planning an item ends with its one slice, steps written; /spry:slice only for one that must be split"),
    ("slices.story.max_lines", "whole", 4000, "lines of code such a slice may change, tests not counted"),
    ("slices.story.max_steps", "whole", 10, "the most steps such a slice may hold"),
    ("slices.story.test_all", "bool", False, "every test runs once, `tests --all`, before such a slice merges"),
    ("slices.design_review", "text", "always", "always, or risk: only a slice that is risky has its work order read before the code"),
    ("slices.risk", "list", ["**/migrations/**", "**/*.sql"], "globs whose change makes a slice risky, under design_review: risk"),
    ("slices.review_effort", "text", "session", "the reasoning effort a reviewer starts at: the session's, or low to max"),
    ("slices.break_review", "text", "never", "never, risk or always: a second reviewer at close that only tries to break the code, with no work order"),
    ("slices.light", "object", None, "slices at rigor 0"),
    ("slices.light.max_lines", "whole", 300, "lines of code a light slice may change, tests not counted"),
    ("slices.light.never", "list", ["**/migrations/**", "**/*.sql"], "globs no light slice may touch"),
    ("slices.steps", "object", None, "slices built in steps"),
    ("slices.steps.max", "whole", 5, "the most steps one slice may hold"),
    ("slices.steps.one_reviewer", "whole", 3, "a slice of up to this many steps has one reviewer at close; above it, one a step and one for the seams"),
    ("slices.steps.max_lines", "whole", 800, "lines of code one slice may change, tests not counted"),
    ("slices.steps.step_lines", "whole", 0, "lines of code one step's commit should change, tests not counted; 0 is off"),
    ("slices.steps.tests", "bool", False, "step --commit runs the test files the step changed"),
    ("slices.steps.tests_at", "text", "each", "when the two kinds of step tests run: at each step's commit, or once at the last, over the whole slice"),
    ("slices.steps.tests_skip", "list", [], "globs of test files step --commit does not run"),
    ("slices.steps.related", "text", "", "the runner's related-tests command, with {files}"),
    ("brief", "object", None, "what brief --as prints"),
    ("brief.max_chars", "whole", 0, "characters above which brief --as leaves parts out, each named with its command; 0 is off"),
    ("brief.related_min", "number", 0.35, "over brief.max_chars, similar items scored below this are left out first"),
    ("rigor", "whole", 1, "the level every slice works at: 0 or 1"),
    ("quick", "object", None, "how spry.py build builds a shaped app; without it, slices are built one at a time"),
    ("quick.checkpoint", "text", "feature", "where the build stops for the person: at each feature's end, or once at the end"),
    ("quick.merge", "text", "person", "who merges into the main branch: the person, or the build at each feature's end"),
    ("quick.live", "bool", False, "the app holds real data: a dropped or retyped column is the person's to allow"),
    ("quick.permissions", "text", "auto", "Claude Code's permission mode for the build's sessions"),
    ("quick.budget", "number", 0, "dollars at list price after which the build stops; 0 is off"),
    ("quick.updates", "bool", False, "a message in the chat for each story the build finishes or sets aside"),
    ("quick.notify", "bool", False, "a desktop notification when the build waits on the person or stops"),
    ("quick.allow", "object", None, "what the build's sessions may use without asking"),
    ("quick.allow.packages", "list|text", [], "the packages a story may add, or any"),
    ("quick.allow.services", "list", [], "the outside services and accounts it may use"),
    ("quick.allow.spend", "bool", False, "whether it may spend money"),
    ("quick.allow.send", "bool", False, "whether it may send messages to real people"),
    ("quick.allow.deploy", "bool", False, "whether it may publish or deploy"),
    ("quick.allow.data", "text", "until-live", "whether it may drop or retype stored data: until the app holds real data, or always"),
    ("main_branch", "text", "main", "the repository's default branch"),
    ("mint", "text", "local", "where IDs are taken and slices claimed: local or main"),
    ("claims", "object", None, "how a slice is held while it is built"),
    ("claims.branch", "bool", False, "with mint: local, claim through the slice's remote branch as mint: main does"),
    ("claims.stale_after", "number", 72, "hours with no commit on a claimed slice's branch after which claim --take-stale takes it"),
]
CONFIG_KEYS = {key: (kind, value, means) for key, kind, value, means in CONFIG}
# Keys that take one of a few words: `check` warns on any other.
CONFIG_WORDS = {"ci.mode": ("light", "off", "full"), "ci.index": ("daily", "merge"), "merge.ask": ("always", "full"),
                "checks.lock.untimed": ("long", "short"),
                "slices.steps.tests_at": ("each", "last"), "slices.design_review": ("always", "risk"),
                "slices.review_effort": ("session", "low", "medium", "high", "xhigh", "max"),
                "slices.break_review": ("never", "risk", "always"), "quick.checkpoint": ("feature", "end"),
                "quick.merge": ("person", "feature"), "quick.permissions": ("auto", "bypassPermissions"),
                "quick.allow.data": ("until-live", "always")}
# Keys a release retired: `check` says what replaced each (its own warning), never that it is unknown.
CONFIG_RETIRED = {"slices.issue", "slices.mode", "slices.pick", "planning", "planning.review", "progress", "run"}
# The agent hooks `hooks` may name, and what each does (CH-184: one list, where nine booleans were).
AGENT_HOOK_MEANS = {
    "session": "where things stand, at session start",
    "link_fields": "refuses a hand edit of a slice's branch, pr or owner",
    "cited_criteria": "asks before a criterion a test cites changes",
    "check_edit": "checks a document after an edit",
    "merge": "merge-check before gh pr merge",
    "check_stop": "check before the agent stops with documents changed",
    "step_commit": "refuses a plain commit of code in a slice built in steps",
    "session_end": "gives back the session's worktree when it ends",
    "long_checks": "runs long checks in the background",
}


def hooks_on(config) -> list:
    """The hooks a config turns on, in AGENT_HOOK_MEANS's order: from the list, or from the object of
    booleans a project set up before 0.126.0 keeps until it takes CH-184."""
    given = config.get("hooks") if isinstance(config, dict) else None
    if isinstance(given, list):
        names = {str(n) for n in given}
    elif isinstance(given, dict):
        names = {n for n, on in given.items() if on is True}
    else:
        names = set()
    return [n for n in AGENT_HOOK_MEANS if n in names]


def default(key: str):
    """The default of a config key, a copy of its own."""
    return copy.deepcopy(CONFIG_KEYS[key][1])


def defaults(block: str, *names: str) -> dict:
    """Defaults of the keys `names` under `block`, as one dict."""
    return {n: default(f"{block}.{n}") for n in names}


DEFAULT_LEVELS = default("levels")
DEFAULT_IDS = default("ids")
DEFAULT_TEST_MATCH = default("tests.match")
# A change to these alone never needs a test run: the gate skips, and CI skips its test jobs.
DEFAULT_DOCS = default("checks.docs")


def config_problems(config, path: str = "") -> list:
    """(key, message, level) for every key spry never had, and every value of the wrong kind."""
    out = []
    if not isinstance(config, dict):
        return out
    for name, value in config.items():
        key = f"{path}.{name}" if path else str(name)
        if key in CONFIG_RETIRED or any(key.startswith(r + ".") for r in CONFIG_RETIRED):
            continue
        if key not in CONFIG_KEYS:
            near = [k for k in CONFIG_KEYS if k.rsplit(".", 1)[0] == path and k != path] if path else []
            out.append((key, f"`{key}` is not a spry setting" + (f" — under `{path}`: "
                        + ", ".join(f"`{k.rsplit('.', 1)[1]}`" for k in near) if near else ""), "error"))
            continue
        if key == "hooks":
            out += hooks_problems(value)
            continue
        kind = CONFIG_KEYS[key][0]
        if value is not None and not any(config_kind(value, k) for k in kind.split("|")):
            out.append((key, f"`{key}` is {json.dumps(value)[:60]} — it takes {kind.replace('|', ' or ')}", "warning"))
        elif key in CONFIG_WORDS and value not in CONFIG_WORDS[key]:
            out.append((key, f"`{key}` is {json.dumps(value)[:60]} — it takes " + ", ".join(CONFIG_WORDS[key])
                        + f"; read as {default(key)}", "warning"))
        elif isinstance(value, dict) and "object" in kind.split("|"):
            out += config_problems(value, key)
    return out


def hooks_problems(value) -> list:
    """`hooks` is the list of the hooks that are on. The object of booleans before it warns, naming the
    list that replaces it; a name no hook has warns too."""
    if isinstance(value, dict):
        on = hooks_on({"hooks": value})
        stray = sorted(set(value) - set(AGENT_HOOK_MEANS))
        return [("hooks", "`hooks` is now the list of the hooks that are on — write `\"hooks\": "
                 + json.dumps(on) + "`" + (f" (no hook is called {', '.join(stray)})" if stray else "")
                 + "; the object still works until then (CH-184)", "warning")]
    if isinstance(value, list):
        stray = [n for n in value if n not in AGENT_HOOK_MEANS]
        return [("hooks", f"`hooks` names {', '.join(json.dumps(n) for n in stray)}, which no hook is — the hooks: "
                 + ", ".join(AGENT_HOOK_MEANS), "warning")] if stray else []
    if value is not None:
        return [("hooks", f"`hooks` is {json.dumps(value)[:60]} — it takes a list of hook names", "warning")]
    return []


def config_kind(value, kind: str) -> bool:
    if kind in ("whole", "number", "bool") and isinstance(value, bool):
        return kind == "bool"
    return {"text": isinstance(value, str), "whole": isinstance(value, int),
            "number": isinstance(value, (int, float)), "bool": False, "list": isinstance(value, list),
            "map": isinstance(value, dict), "object": isinstance(value, dict)}[kind]
