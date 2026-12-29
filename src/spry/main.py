# The order `spry --help` lists the commands in; each registers itself beside its code (`command`).
COMMAND_ORDER = ["check", "config", "status", "coverage", "backlog", "done", "work", "view", "serve", "runs", "heavy",
                 "statusline", "hooks", "index", "related", "link", "order", "claim", "release", "next",
                 "new", "qa-id", "issues", "brief", "pr-body", "vendor", "addon", "patch", "overlay", "scrub", "proc", "find", "install",
                 "codeowners", "remove", "rename", "trial", "tests", "draw", "merge-check", "merge-message", "publish", "take",
                 "merge-ready", "merge-finish", "step", "gate", "build", "pace", "memory-check",
                 "changed", "tidy-signals", "tidy-split", "tidy-merge", "falsify", "agent-hook", "worktree",
                 "review-check"]


# The names `spry --help` lists (DESIGN §3): a command, or a group of them, `spry <group> <name>`. Each group
# lists its names and the command each runs. Every name in `COMMAND_ORDER` parses, unlisted, for good:
# an open branch, a workflow or a project not yet updated may name one (`kit rename` moves a project's text).
TOP = ["check", "status", "config", "plan", "slice", "next", "build", "gate", "falsify", "pace", "runs", "heavy", "worktree",
       "serve", "tests", "tidy", "memory-check", "hook", "kit", "draw", "trial"]
GROUPS = {
    "plan": ("the plan's items: create, link and order them; the backlog, coverage, issues and who built what",
             [("new", "new"), ("link", "link"), ("order", "order"), ("backlog", "backlog"), ("coverage", "coverage"),
              ("issues", "issues"), ("work", "work"), ("related", "related"), ("find", "find"), ("index", "index"),
              ("qa-id", "qa-id")]),
    "slice": ("one slice's bookkeeping, from its claim to its merge — `next` runs most of it",
              [("claim", "claim"), ("release", "release"), ("brief", "brief"), ("take", "take"), ("step", "step"),
               ("publish", "publish"), ("pr-body", "pr-body"), ("review-check", "review-check"),
               ("merge-check", "merge-check"), ("merge-message", "merge-message"), ("merge-ready", "merge-ready"),
               ("merge-finish", "merge-finish")]),
    "tidy": ("what /spry:tidy reads, and the proofs a split or a test-only merge keeps the tests",
             [("signals", "tidy-signals"), ("split", "tidy-split"), ("merge", "tidy-merge")]),
    "hook": ("the hooks: Claude Code's agent hooks and status line, and the git hooks that refresh .spry/view/",
             [("agent", "agent-hook"), ("statusline", "statusline"), ("git", "hooks")]),
    "kit": ("spry's own files in a project: the vendored process and tool, its patches and overlays, the skills",
            [("vendor", "vendor"), ("addon", "addon"), ("patch", "patch"), ("overlay", "overlay"), ("install", "install"),
             ("proc", "proc"),
             ("scrub", "scrub"), ("codeowners", "codeowners"), ("changed", "changed"), ("remove", "remove"),
             ("rename", "rename")]),
}
# Old names folded into another command's flags: `backlog --section done`, `backlog --write`.
FOLDED = {"done": "plan backlog --section done", "view": "plan backlog --write"}


def command_parser():
    """The parser: the names in `TOP`, each group's names under it, and every old name, unlisted."""
    parser = argparse.ArgumentParser(prog="spry", description="spry project tool — `spry <command> --help` for one; "
                                     "a group's commands: `spry <group> --help`")
    parser.add_argument("--root", help="project root (default: nearest folder holding spry/spry.config.json)")
    parser.add_argument("--version", action="version", version=version_said())
    sub = parser.add_subparsers(dest="command", required=True, metavar="<command>")

    def add(into, name, key, listed=True):
        c = COMMANDS[key]
        p = into.add_parser(name, help=c.help) if listed else into.add_parser(name)
        if c.args:
            c.args(p)
    for name in TOP:
        if name in GROUPS:
            text, names = GROUPS[name]
            g = sub.add_parser(name, help=text, description=text)
            gsub = g.add_subparsers(dest="grouped", required=True, metavar="<command>")
            for new, key in names:
                add(gsub, new, key)
        else:
            add(sub, name, name)
    for name in COMMAND_ORDER:
        if name not in TOP:
            add(sub, name, name, listed=False)
    return parser


def command_key(args) -> str:
    """The command a parse names: a group's name resolved to the command it runs."""
    if args.command in GROUPS:
        return dict(GROUPS[args.command][1])[args.grouped]
    return args.command


def main(argv=None) -> int:
    # a cp1252 console (Windows PowerShell) cannot print ✓ and ✗: speak UTF-8 whatever the console says.
    # Line by line even into a pipe, so a gate run in the background shows each step as it happens.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    args = command_parser().parse_args(argv)
    args.command = command_key(args)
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
