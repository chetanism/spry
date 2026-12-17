# The order `spry --help` lists the commands in; each registers itself beside its code (`command`).
COMMAND_ORDER = ["check", "config", "status", "coverage", "backlog", "done", "work", "view", "serve", "runs",
                 "statusline", "hooks", "index", "related", "link", "order", "claim", "release", "next",
                 "new", "qa-id", "issues", "brief", "pr-body", "vendor", "patch", "overlay", "scrub", "proc", "find", "install",
                 "codeowners", "tests", "draw", "merge-check", "merge-message", "publish", "take",
                 "merge-ready", "merge-finish", "run", "step", "gate", "pace", "memory-check",
                 "changed", "tidy-signals", "tidy-split", "tidy-merge", "falsify", "agent-hook", "worktree",
                 "review-check"]


def main(argv=None) -> int:
    # a cp1252 console (Windows PowerShell) cannot print ✓ and ✗: speak UTF-8 whatever the console says.
    # Line by line even into a pipe, so a gate run in the background shows each step as it happens.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    parser = argparse.ArgumentParser(prog="spry", description="spry project tool")
    parser.add_argument("--root", help="project root (default: nearest folder holding spry/spry.config.json)")
    parser.add_argument("--version", action="version", version=version_said())
    sub = parser.add_subparsers(dest="command", required=True)
    for name in COMMAND_ORDER:
        c = COMMANDS[name]
        p = sub.add_parser(name, help=c.help)
        if c.args:
            c.args(p)
    args = parser.parse_args(argv)
    c = COMMANDS[args.command]
    needs = c.needs(args) if callable(c.needs) else c.needs
    if needs == "none":
        return c.run(None, args)
    root = args.root or find_root(os.getcwd())
    if not root:
        print("not inside a spry project — no spry/spry.config.json above here; pass --root", file=sys.stderr)
        return 2
    # A "light" command opens only the files it reads or writes (`new` of a slice, task or bug, `claim`,
    # `release` — `Names`; `memory-check` only the items a memory names); the rest load the plan.
    return c.run(Project(root, load=needs == "plan"), args)


if __name__ == "__main__":
    sys.exit(main())
