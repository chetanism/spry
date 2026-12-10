"""Build the tool spry ships — `plugins/spry/tool/spry.py`, one file, standard library only — from its
modules in `src/spry/`.

    python3 src/build.py           # write the tool
    python3 src/build.py --check   # exit 1 when the tool is not what the modules build

The modules are parts of one namespace, joined in the order below: none imports another, and a name
one defines is there for every module after it, and for every function's body wherever it runs.
`head.py` comes first, as written; every other module starts with a line `# module: <name>.py`, so a
line of the built tool says which module it came from (a patch a project carries, §3b). Edit the
modules, never the built file: `--check` in the tests and CI fails on a hand edit.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "spry")
TOOL = os.path.join(os.path.dirname(HERE), "plugins", "spry", "tool", "spry.py")
MODULES = ["head", "text", "model", "check", "plan", "issues", "vendor", "falsify", "kit", "criteria", "tidy",
           "blocks", "serve", "merge", "slice", "gate", "pace", "memory", "worktree", "hooks", "main"]
MARKER = "# module: {}.py\n"


def built() -> str:
    parts = []
    for n, name in enumerate(MODULES):
        with open(os.path.join(SOURCE, f"{name}.py"), encoding="utf-8") as f:  # a CRLF checkout reads as LF
            text = f.read()
        parts.append(text if n == 0 else MARKER.format(name) + text)
    return "".join(parts)


def main(argv) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # a cp1252 console cannot print ✓
    extra = sorted(set(f[:-3] for f in os.listdir(SOURCE) if f.endswith(".py")) - set(MODULES))
    if extra:
        print(f"src/spry/ holds modules the build leaves out: {', '.join(extra)} — add them to MODULES")
        return 1
    text = built()
    with open(TOOL, encoding="utf-8") as f:
        current = f.read()
    if "--check" in argv:
        if current != text:
            print("plugins/spry/tool/spry.py is not what src/spry/ builds — edit the modules, then "
                  "`python3 src/build.py`")
            return 1
        print("✓ the tool is what src/spry/ builds")
        return 0
    if current != text:
        with open(TOOL, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    print(f"wrote plugins/spry/tool/spry.py from {len(MODULES)} modules")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
