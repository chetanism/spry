def main(argv=None) -> int:
    # a cp1252 console (Windows PowerShell) cannot print ✓ and ✗: speak UTF-8 whatever the console says.
    # Line by line even into a pipe, so a gate run in the background shows each step as it happens.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    parser = argparse.ArgumentParser(prog="spry", description="spry project tool")
    parser.add_argument("--root", help="project root (default: nearest folder holding spry/spry.config.json)")
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check", help="consistency of the plan, knowledge and links")
    p.add_argument("--base", help="git ref the branch merges into: warns on cited criteria that changed, "
                                  "refuses generated blocks the branch changed")
    p = sub.add_parser("status", help="done vs total at every level")
    p.add_argument("id", nargs="?", help="only this item's branch")
    p.add_argument("--level", help="stop at this level, e.g. feature")
    p.add_argument("--all", action="store_true", help="every level, however long")
    p = sub.add_parser("coverage", help="defined vs done for the whole plan, and what is built but not proven")
    p = sub.add_parser("backlog", help="what is being built, what to build next, and what stands in the way")
    p.add_argument("--section", action="append", metavar="NAME", help="only this section, by its first words (`in progress`, `slices`, `needs slicing`…; `ready` is the slices ready to build alone); repeatable")
    p.add_argument("--rows", type=int, metavar="N", help="at most N rows of each table")
    p.add_argument("--plain", action="store_true", help="links as their text alone, without the paths — for an agent choosing a slice")
    p = sub.add_parser("done", help="finished stories, tasks and bugs, newest first, with the day each closed")
    p = sub.add_parser("work", help="what one person built in a date range: their closed slices under each story, task or bug")
    p.add_argument("owner", help="a slice owner: a team.members name or GitHub login")
    p.add_argument("--since", required=True, help="first day, YYYY-MM-DD")
    p.add_argument("--until", help="last day, YYYY-MM-DD (default: today)")
    p.add_argument("--json", action="store_true", help="for /spry:work-report: with each file's path")
    p = sub.add_parser("view", help="write the backlog, coverage and done pages for this working tree to .spry/view/")
    p.add_argument("--since", help="only when the plan or a test changed since this commit (for git hooks)")
    p = sub.add_parser("serve", help="browse the plan and knowledge in a browser, read-only, on this machine")
    p.add_argument("--port", type=int, help=f"default: the first free one from {SERVE_PORT}")
    p.add_argument("--no-open", action="store_true", help="do not open a browser")
    p = sub.add_parser("runs", help="the heavy runs in this clone — gates, falsify — each with its step and about how long is left")
    p = sub.add_parser("statusline", help="Claude Code's status line: this clone's heavy runs (reads the session's JSON on stdin)")
    p.add_argument("--after", metavar="COMMAND", help="a status line to run first, whose line is kept")
    p.add_argument("--install", action="store_true", help="set Claude Code's status line to this, in .claude/settings.local.json")
    p.add_argument("--remove", action="store_true", help="take it out again, putting back the status line you had")
    p = sub.add_parser("hooks", help="git hooks that refresh .spry/view/ after a checkout or a pull")
    p.add_argument("--remove", action="store_true", help="remove the hooks spry wrote")
    p = sub.add_parser("index", help="regenerate marker blocks and INDEX.md files")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="change nothing; exit 1 if anything is stale")
    g.add_argument("--restore", metavar="BASE", help="on a branch: put back BASE's copy of every generated block it changed")
    p = sub.add_parser("related", help="conflict-check candidates for a document")
    p.add_argument("file")
    p = sub.add_parser("link", help="set a slice's branch, pr or owner, or add a GitHub issue to a plan item's `issues:`")
    p.add_argument("slice", metavar="item")
    p.add_argument("--branch")
    p.add_argument("--pr")
    p.add_argument("--issue", help="a plan item only: the GitHub issue it came from, added to `issues:`")
    p.add_argument("--owner", nargs="?", const="", help="who is building it: a team.members name or login; "
                                                        "bare, the person git says is at this clone")
    p = sub.add_parser("claim", help="take a slice before opening it: on the main branch with `mint: main`, then cut its branch")
    p.add_argument("slice")
    p.add_argument("--owner", help="who will build it, when known: a team.members name or login (the claim names you as its planner)")
    p.add_argument("--no-switch", action="store_true", help="make the branch without switching to it (for a worktree)")
    p = sub.add_parser("release", help="give back a claimed slice nobody is building: planned again, branch cleared")
    p.add_argument("slice")
    p = sub.add_parser("next", help="next free ID for a type")
    p.add_argument("type")
    p = sub.add_parser("new", help="create items from their templates, with the next IDs, in the right folders")
    p.add_argument("type", nargs="?")
    p.add_argument("--parent")
    p.add_argument("--title", action="append", help="repeat for several items of one type under one parent")
    p.add_argument("--batch", metavar="FILE", help="a JSON list of {type, title, parent, owner, key}, or - for stdin; "
                                                   "a parent may be the key of an earlier entry")
    p.add_argument("--owner")
    p.add_argument("--dependency", help="external: the service the behaviour belongs to")
    p = sub.add_parser("issues", help="the GitHub issues plan items came from, and the stage each is at")
    p.add_argument("--sync", action="store_true", help="set each open issue's spry: label, and comment when its stage changes")
    p.add_argument("--dry-run", action="store_true", help="with --sync: say what would change, change nothing")
    p.add_argument("--offline", action="store_true", help="do not ask gh: the stages from the plan alone")
    p.add_argument("--json", action="store_true")
    p.add_argument("--legacy", action="store_true", help="issues spry once made one per slice that are still open")
    p.add_argument("--close", action="store_true", help="with --legacy: close them, each with a comment")
    p = sub.add_parser("brief", help="a slice in one call: work order, criteria in words, files changed — and the diff, for a reviewer")
    p.add_argument("slice")
    p.add_argument("--diff", action="store_true", help="for a reviewer: add the branch's whole diff and its part of reviewing.md, and leave out the context check (a reviewer is a fresh agent)")
    p.add_argument("--as", dest="skill", choices=BRIEF_SKILLS, help="the skill this session runs: the context check names it, and the brief ends with what it reads "
                   "before it starts — its procedure, and for a plan the parent, the feature and `related`; default: by the slice's state, and no procedure")
    p = sub.add_parser("pr-body", help="a slice's work order and close summary, for its pull request")
    p.add_argument("slice")
    p.add_argument("--base", help="git ref the PR merges into, to show criteria the branch changed")
    p = sub.add_parser("vendor", help="copy process/ and the tool into a project (run the plugin's copy)")
    p.add_argument("--force", action="store_true", help="overwrite an existing spry/process/")
    p.add_argument("--root", dest="vendor_root", help="the project to copy into (default: current folder)")
    p.add_argument("--diff", action="store_true", help="change nothing; list what differs from the plugin")
    p = sub.add_parser("scrub", help="private words still in a file meant to leave the project")
    p.add_argument("file")
    p = sub.add_parser("proc", help="a process file, or only the sections a skill needs")
    p.add_argument("file", help="e.g. slicing (spry/process/slicing.md)")
    p.add_argument("section", nargs="*", help="`##` headings to print, by their first words; none prints the whole file")
    p.add_argument("--list", action="store_true", help="the headings and their sizes")
    p.add_argument("--for", dest="skill", action="store_true",
                   help="`file` is a skill: everything it reads before it starts, in one call (" + ", ".join(PROC_FOR) + ")")
    p = sub.add_parser("find", help="search spry/ and AGENTS.md")
    p.add_argument("query", nargs="+")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--rebuild", action="store_true", help="rebuild the local index from scratch")
    p = sub.add_parser("install", help="put the skills in spry/skills/ and list them in AGENTS.md, for another agent (run the plugin's copy)")
    p.add_argument("--agent", default="generic", choices=AGENTS)
    p.add_argument("--root", dest="install_root", help="the project (default: current folder)")
    p = sub.add_parser("codeowners", help="write .github/CODEOWNERS from team.review")
    p.add_argument("--check", action="store_true", help="change nothing; exit 1 if it is stale")
    p = sub.add_parser("tests", help="test-suite reports")
    p.add_argument("--slowest", action="store_true", help="the slowest tests and files")
    p.add_argument("--record", nargs="+", metavar="PART=SECONDS", help="/spry:test-all: the whole suite's time, "
                   "each part's (and total= when the parts overlap), into the step log for the upkeep line")
    p.add_argument("--junit", help="report file, folder or glob (default: tests.junit)")
    p.add_argument("--limit", type=int, default=10)
    p = sub.add_parser("draw", help="a replayable choice for an exploratory walk")
    p.add_argument("seed", nargs="?")
    p.add_argument("counter", nargs="?", help="the step number; add 1 on every draw")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--seed", dest="new_seed", action="store_true", help="print a fresh seed")
    g.add_argument("--pick", action="store_true", help="one line from stdin")
    g.add_argument("--sample", type=int, metavar="K", help="K distinct lines from stdin")
    g.add_argument("--shuffle", action="store_true", help="every line from stdin, reordered")
    g.add_argument("--int", type=int, metavar="N", help="a number from 0 to N-1")
    p = sub.add_parser("merge-check", help="is a closed slice ready to merge? exit 1 if anything blocks it")
    p.add_argument("slice")
    p.add_argument("--base", help="git ref the PR merges into, to catch cited criteria that changed")
    p = sub.add_parser("merge-message", help="the squash commit for a slice: subject, summary, trailers")
    p.add_argument("slice")
    p.add_argument("--ci-local", metavar="REASON", help="CI never ran, for this reason; the gate stood in for it")
    p = sub.add_parser("publish", help="a slice's PR bookkeeping: open (commit, push, draft PR), review (push, body), ready (close, gate, ready)")
    p.add_argument("slice")
    p.add_argument("stage", choices=("open", "review", "ready"))
    p.add_argument("--owner", help="open: who builds it, a team.members name or login (default: nobody yet — `take` sets it)")
    p.add_argument("--build", action="store_true", help="open: you build it next, in this session (`slice-open`)")
    p = sub.add_parser("take", help="hold a slice's next stage: build (owner) or close (closed_by) — commits and pushes the claim")
    p.add_argument("slice")
    p.add_argument("--for", dest="part", choices=("build", "close"), default="build")
    p.add_argument("--force", action="store_true", help="take it over from whoever holds it — only on the person's yes")
    p.add_argument("--owner", default="", help="who takes it: a team.members name or login (default: the person git names)")
    p = sub.add_parser("merge-ready", help="merging.md steps 1–5: checks, merge-check, PR body, approval, base — then the ask")
    p.add_argument("target", nargs="?", help="PR number or slice ID (default: the current branch's slice)")
    p.add_argument("--wait", nargs="?", type=float, const=30.0, metavar="MINUTES",
                   help="wait for pending checks on this machine, up to MINUTES (default 30), instead of stopping")
    p = sub.add_parser("merge-finish", help="on the person's yes: squash, the main branch, CI there, tables, issues, unblocked")
    p.add_argument("target", nargs="?", help="PR number or slice ID (default: the current branch's slice)")
    p.add_argument("--ci-local", metavar="REASON", help="CI never ran, for this reason; merge-ready's gate stood in")
    p = sub.add_parser("run", help="plan, build and close a slice, each in a fresh headless session; stops when one needs you, and before the merge")
    p.add_argument("slice")
    p.add_argument("--answer", metavar="TEXT", help="your answer to the session that stopped with a question; the run goes on from there")
    p.add_argument("--dry-run", action="store_true", help="say which phase is next and the command it would start")
    p = sub.add_parser("step", help="a slice's next step, or --commit it after the fast checks")
    p.add_argument("slice")
    p.add_argument("--commit", action="store_true", help="run `gate --fast` — and, with `slices.steps.tests`, the test files the step touched — then commit the step with its `Step:` trailer")
    p.add_argument("--ranges", action="store_true", help="each committed step's diff, and the whole one, for the review")
    p.add_argument("--squash", action="store_true", help="fold `fixup!` commits into their steps")
    p.add_argument("--base", help="the ref the branch merges into (default origin/<main>)")
    p.add_argument("--head", help="with --ranges: where the slice's commits are (default HEAD on its branch, "
                                  "else origin/<branch>)")
    p = sub.add_parser("gate", help="spry check, fast checks, affected tests — skipped while no code changed since green")
    p.add_argument("--force", action="store_true", help="run everything even if the code is unchanged")
    p.add_argument("--fast", action="store_true", help="spry check and the fast checks only, no tests; stamps nothing")
    p.add_argument("--full", action="store_true", help="the affected tests even when the branch changes only test files")
    p.add_argument("--failed", action="store_true", help="only the test files the last red gate named; stamps nothing")
    p = sub.add_parser("pace", help="where slices' time and tokens went — the agent, checks, waiting on you — from this clone's logs")
    p.add_argument("slice", nargs="?", help="one slice in detail")
    p.add_argument("--since", metavar="YYYY-MM-DD", help="slices active since this day")
    p.add_argument("--last", type=int, metavar="N", help="the last N slices")
    p.add_argument("--compare", metavar="POINT", help="before and after a date, a CH-n or a commit")
    p.add_argument("--summary", action="store_true", help="print the head, the limits loosened, the flags counted, "
                                                            "the size table and before/after — not a row for each slice")
    p = sub.add_parser("memory-check", help="Claude Code's memory for this checkout: index against files, dates gone by, "
                                            "and the IDs, pull requests, commits and paths it names")
    p.add_argument("--dir", help="the memory folder (default: this checkout's, under ~/.claude/projects/)")
    p.add_argument("--offline", action="store_true", help="do not ask gh about pull requests and issues")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("changed", help="for CI: prints code=true when files outside checks.docs changed since --base")
    p.add_argument("--base", required=True, help="git ref to compare with")
    p = sub.add_parser("tidy-signals", help="what /spry:tidy reads to find mess: names defined twice, churn, size, "
                       "the test files the gate picks, and the files slices in progress hold (§28)")
    p.add_argument("scope", nargs="*", help="folders or files (default: what changed since the last tidy in "
                   "spry/knowledge/tidy.md, else the repository)")
    p.add_argument("--since", metavar="DATE", help="the files changed since DATE instead of a scope")
    p.add_argument("--top", type=int, default=15, help="rows in each list (default 15)")
    p = sub.add_parser("tidy-split", help="a split's proof: tests.list names the same tests before and after (§28)")
    p.add_argument("slice")
    p.add_argument("--base", help="branch to diff against (default: main_branch in config)")
    p = sub.add_parser("falsify", help="prove a slice's tests notice its safeguards")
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
    p = sub.add_parser("agent-hook", help="for Claude Code's hooks: one hook call, its payload on stdin (hooks/hooks.json)")
    p.add_argument("name", choices=AGENT_HOOKS)
    p = sub.add_parser("worktree", help="the worktrees sessions build in: list, make, claim, release, home, prune (§24)")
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
    p = sub.add_parser("review-check", help="would GitHub take this review as it stands? exit 1 if not")
    p.add_argument("payload", help="the review's JSON: commit_id, event, body, comments")
    p.add_argument("--diff", required=True, help="the pull request's diff (`gh pr diff <n>`), or - for stdin")
    p.add_argument("--own", action="store_true", help="the reviewer wrote the pull request")
    args = parser.parse_args(argv)

    if args.command == "review-check":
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

    if args.command == "agent-hook":
        # Bytes in, ASCII out: Windows' console code page would garble both.
        code, reply = agent_hook(args.name, sys.stdin.buffer.read().decode("utf-8", "replace"), args.root)
        if reply:
            print(json.dumps(reply))
        return code
    if args.command == "statusline" and not (args.install or args.remove):
        print(statusline(sys.stdin.read() if not sys.stdin.isatty() else "", args.after, args.root))
        return 0
    if args.command == "install":
        for path in install(args.install_root or args.root or os.getcwd(), args.agent):
            print("wrote: " + path)
        return 0
    if args.command == "draw":
        if args.new_seed:
            print(new_seed())
            return 0
        if args.seed is None or args.counter is None:
            print("draw needs <seed> <counter>", file=sys.stderr)
            return 2
        if args.int is not None:
            print("\n".join(draw(args.seed, args.counter, [], "int", args.int)))
            return 0
        choices = [line.strip() for line in sys.stdin.read().split("\n")
                   if line.strip() and not line.strip().startswith("#")]
        mode = "pick" if args.pick else "shuffle" if args.shuffle else "sample"
        print("\n".join(draw(args.seed, args.counter, choices, mode, args.sample or 1)))
        return 0
    if args.command == "vendor" and args.diff:
        lines = vendor_diff(args.vendor_root or args.root or os.getcwd())
        print("\n".join(lines) or "same as the plugin")
        return 0
    if args.command == "vendor":
        for path in vendor(args.vendor_root or args.root or os.getcwd(), args.force):
            print("wrote: " + path)
        return 0

    root = args.root or find_root(os.getcwd())
    if not root:
        print("not inside a spry project — no spry/spry.config.json above here; pass --root", file=sys.stderr)
        return 2
    # `new`, `claim` and `release` open only the files they write (`Names`), `memory-check` only the
    # items a memory names; a document needs the plan.
    light = args.command in ("claim", "release", "memory-check", "worktree", "proc", "runs", "statusline") or (args.command == "new" and args.type not in DOCUMENT_KINDS)
    project = Project(root, load=not light)

    if args.command == "check":
        started = time.time()
        if args.base:
            changed_criteria(project, args.base)
            changed_blocks(project, args.base)
            id_collisions(project, args.base)
            step_warnings(project, args.base)
            loosened_warnings(project, args.base)
            tidy_warnings(project, args.base)
        problems = check(project)
        for p in problems:
            print(p)
        errors = sum(1 for p in problems if p.level == "error")
        print(f"{errors} error{'s' if errors != 1 else ''}, {len(problems) - errors} warning{'s' if len(problems) - errors != 1 else ''}")
        pace_log(project, "check", time.time() - started, errors=errors)
        return 1 if errors else 0
    if args.command == "status":
        if not args.id:
            print(upkeep_line(project) + "\n")
        print(status(project, args.level, args.id, args.all))
        return 0
    if args.command == "worktree":
        return worktree_command(project, args)
    if args.command == "coverage":
        print(coverage_block(project, os.path.join(project.spry, "COVERAGE.md")))
        return 0
    if args.command == "backlog":
        ready = any("ready to build".startswith(w.lower()) for w in args.section or [])
        page = backlog_block(project, os.path.join(project.spry, "BACKLOG.md"), ready_only=ready)
        if args.section or args.rows is not None or args.plain:
            page = page_trim(page, args.section, args.rows, args.plain)
            if not page.strip():
                raise SystemExit("no such section — the backlog's: In progress, Slices (or Ready to build: the ready ones "
                                 "alone), Needs slicing, Needs planning")
        print(page)
        return 0
    if args.command == "done":
        print(done_block(project, os.path.join(project.spry, "DONE.md")))
        return 0
    if args.command == "pace":
        try:
            return pace(project, args.slice, args.since, args.last, args.compare, summary=args.summary)
        except PlanError as e:
            print(str(e), file=sys.stderr)
            return 2
    if args.command == "memory-check":
        report = memory_check(project, args.dir, args.offline)
        print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else memory_text(report))
        return 0
    if args.command == "work":
        report = work(project, args.owner, args.since, args.until or date.today().isoformat())
        print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else work_text(report))
        return 0
    if args.command == "view":
        written = view(project, args.since)
        if written:
            print(("spry: refreshed " if args.since else "wrote: ") + ", ".join(written))
        return 0
    if args.command == "serve":
        serve(project.root, args.port, not args.no_open)
        return 0
    if args.command == "hooks":
        print("\n".join(hooks(project, args.remove)) or "no spry hooks here")
        return 0
    if args.command == "runs":
        print("\n".join(runs_report(project)))
        return 0
    if args.command == "statusline":
        print("\n".join(statusline_install(project, args.remove)))
        return 0
    if args.command == "index" and args.restore:
        for path in restore_blocks(project, args.restore):
            print("restored: " + path)
        return 0
    if args.command == "index":
        changed = index(project, dry=args.check)
        for p in project.problems:
            if p.level == "warning":
                print(p)
        for path in changed:
            print(("stale: " if args.check else "updated: ") + path)
        if args.check and changed:
            return 1
        if not changed:
            print("up to date")
        return 0
    if args.command == "related":
        print(related(project, args.file), end="")
        return 0
    if args.command == "issues":
        return issues_command(project, args)
    if args.command == "link":
        target = project.items.get(args.slice)
        if target is not None and target.type != "slice":
            if args.branch is not None or args.pr is not None or args.owner is not None or args.issue is None:
                print(f"{args.slice} is a {target.type}: only --issue N links one", file=sys.stderr)
                return 2
            print(project.rel(link_issue(project, args.slice, args.issue)))
            return 0
        fields = {k: getattr(args, k) for k in ("branch", "pr", "issue") if getattr(args, k) is not None}
        if args.owner is not None:
            fields["owner"] = resolve_owner(project, args.owner)
        print(project.rel(link_slice(project, args.slice, fields)))
        return 0
    if args.command == "next":
        print(next_id(project, args.type))
        return 0
    if args.command == "new":
        if args.batch:
            if args.type or args.title or args.parent or args.owner:
                print("--batch carries the type, title, parent and owner of each item — give nothing else", file=sys.stderr)
                return 2
            try:
                raw = json.loads(sys.stdin.read() if args.batch == "-" else read(args.batch))
            except (OSError, ValueError) as e:
                print(f"cannot read {args.batch}: {e}", file=sys.stderr)
                return 2
            paths = mint_batch(project, batch_entries(raw))
        elif not args.type or not args.title:
            print("new needs a type and --title, or --batch", file=sys.stderr)
            return 2
        elif args.type in DOCUMENT_KINDS:
            if len(args.title) > 1:
                print(f"a {args.type} is made one at a time — one --title", file=sys.stderr)
                return 2
            paths = [mint(project, args.type, args.parent, args.title[0], args.owner, dependency=args.dependency)]
        else:
            paths = mint_batch(project, [{"type": args.type, "title": t, "parent": args.parent, "owner": args.owner,
                                          "key": None} for t in args.title])
        print("\n".join(project.rel(p) for p in paths))
        return 0
    if args.command == "claim":
        # Only `mint: main` writes the claim. It names who plans (§27) — resolve_owner refuses, before
        # anything is written, when no one resolves — and the builder only when `--owner` names one.
        shared = mint_mode(project) == "main"
        planner = resolve_owner(project, "") if shared else None
        owner = resolve_owner(project, args.owner) if shared and args.owner else None
        branch = claim(project, args.slice, owner, switch=not args.no_switch, planner=planner)
        print(f"{args.slice} claimed" + (f" by {planner}" if planner else "") + (f" for {owner} to build" if owner else "")
              + (f" on {main_branch(project)}" if mint_mode(project) == "main" else "")
              + f"; branch `{branch}`" + ("" if args.no_switch else ", checked out"))
        return 0
    if args.command == "release":
        was = release(project, args.slice)
        print(f"{args.slice} released from `{was}` — planned again" + (
            f" on {main_branch(project)}; the branch is left for its owner to delete" if mint_mode(project) == "main"
            else "; commit it"))
        return 0
    if args.command == "proc":
        print(proc_for(project, args.file) if args.skill else proc(project, args.file, args.section, args.list), end="")
        return 0
    if args.command == "find":
        hits = find(project, " ".join(args.query), args.limit, args.rebuild)
        for path, line, heading, snippet in hits:
            print(f"{path}:{line} · {heading}\n    {snippet}")
        if not hits:
            print("nothing found")
        return 0
    if args.command == "codeowners":
        text = codeowners(project)
        for p in project.problems:
            print(p)
        path = os.path.join(project.root, ".github", "CODEOWNERS")
        current = read(path) if os.path.isfile(native(path)) else None
        if args.check:
            print("up to date" if current == text else "stale: .github/CODEOWNERS")
            return 0 if current == text else 1
        if current != text:
            os.makedirs(native(os.path.dirname(path)), exist_ok=True)
            write(path, text)
            print("wrote: .github/CODEOWNERS")
        else:
            print("up to date")
        return 0
    if args.command == "tests":
        if args.record:
            print(test_all_record(project, args.record))
            return 0
        if not args.slowest:
            raise SystemExit("tests --slowest, or tests --record part=seconds …")
        print(slowest(project, args.junit, args.limit))
        return 0
    if args.command == "merge-check":
        started = time.time()
        lines = merge_check(project, args.slice, args.base)
        mark = {"ok": "✓", "warn": "!", "block": "✗"}
        for level, text in lines:
            print(f"{mark[level]} {text}")
        blocks = sum(1 for s, _ in lines if s == "block")
        pace_log(project, "merge-check", time.time() - started, slice=args.slice, blocks=blocks)
        claim_touch(project)
        if not blocks:
            pace_on_merge_check(project, args.slice)
        print("ready to merge" if not blocks else f"{blocks} thing{'s block' if blocks != 1 else ' blocks'} the merge")
        return 1 if blocks else 0
    if args.command == "run":
        return run_slice(project, args.slice, args.answer, args.dry_run)
    if args.command == "step":
        return step_command(project, args.slice, args.base, args.commit, args.ranges, args.squash, head=args.head)
    if args.command == "gate":
        if args.fast and not args.failed:
            # A fault a `fix` can mend never turns the fast gate red. The full gate stays read-only:
            # it is the record that the code as committed passes.
            step_fix_first(project, step_paths(project), print)
        return gate(project, args.force, fast=args.fast, full=args.full, failed=args.failed)
    if args.command == "changed":
        print(f"code={'true' if code_changed_since(project, args.base) else 'false'}")
        return 0
    if args.command == "publish":
        return publish(project, args.slice, args.stage, args.owner, build=args.build)
    if args.command == "take":
        return take(project, args.slice, args.part, args.force, args.owner)
    if args.command == "merge-ready":
        return merge_ready(project, args.target, wait=args.wait)
    if args.command == "merge-finish":
        return merge_finish(project, args.target, args.ci_local)
    if args.command == "merge-message":
        print(merge_message(project, args.slice, args.ci_local), end="")
        return 0
    if args.command == "tidy-signals":
        print(tidy_signals(project, args.scope, args.since, args.top), end="")
        return 0
    if args.command == "tidy-split":
        try:
            said = split_check(project, args.slice, args.base)
        except PlanError as e:
            print(str(e), file=sys.stderr)
            return 1
        print("\n".join(said))
        return 0 if said[0].startswith("split: the same") else 1
    if args.command == "falsify":
        try:
            if args.action == "estimate":
                print("\n".join(falsify_estimate_tests(project, args.tests)))
                return 0
            if args.action == "suggest":
                base = args.base or project.config.get("main_branch", "main")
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
            started = time.time()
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
                pace_log(project, "falsify", time.time() - started - waited, controls=len(results),
                         **({"waited": waited} if waited >= 0.1 else {}),
                         **({"whole": True} if plan_whole([e for e, _, _ in results]) else {}), **counts)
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
            unreliable = sum(1 for _, r, _ in results if r == "unreliable")
            if unreliable:
                print(f"{unreliable} unreliable — the tests were red, timed out or broke before the control was tried "
                      "(each row's note says which): fix that first, then run those controls again")
        if stopped:
            print("interrupted — every file was restored; no control had finished", file=sys.stderr)
            return 130
        return 0
    if args.command == "scrub":
        hits = scrub(project, args.file)
        for n, word in hits:
            print(f"{args.file}:{n}: {word}")
        print(f"{len(hits)} private word{'s' if len(hits) != 1 else ''}")
        return 1 if hits else 0
    if args.command == "pr-body":
        print(pr_body(project, args.slice, args.base), end="")
        return 0
    if args.command == "brief":
        print(brief(project, args.slice, args.diff, args.skill), end="")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
