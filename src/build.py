"""Build the tool spry ships — `plugins/spry/tool/spry.py`, one file, standard library only — from its
modules in `src/spry/`.

    python3 src/build.py           # write the tool
    python3 src/build.py --check   # exit 1 when the tool is not what the modules build

The modules are parts of one namespace, joined in the order below: none imports another, and a name
one defines is there for every module after it, and for every function's body wherever it runs.
`head.py` comes first, as written; every other module starts with a line `# module: <path>.py`, so a
line of the built tool says which module it came from (a patch a project carries, §3b). Edit the
modules, never the built file: `--check` in the tests and CI fails on a hand edit.

A stack module (`stacks/<name>/stack.py`) names every top-level name with its prefix, `<NAME>_` or
`<name>_`, since all modules share one namespace. Each other file in its folder is embedded right
after its marker, as `<NAME>_FILES = {"<file>": <its text>}`, so the module passes it on itself.
"""
import ast
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "spry")
TOOL = os.path.join(os.path.dirname(HERE), "plugins", "spry", "tool", "spry.py")
STACKS = ["ts", "py", "go", "rust", "ruby"]
MODULES = (["head", "config", "text", "stack"] + [f"stacks/{s}/stack" for s in STACKS] +
           ["joined", "model", "check", "plan", "issues", "falsify", "warm", "kit", "patch", "overlay", "tidy", "serve", "merge",
            "slice", "gate", "pace", "conduct", "quick", "watch", "remove", "trial", "memory", "worktree", "hooks", "rename", "main"])
MARKER = "# module: {}.py\n"


def read_text(path: str) -> str:
    with open(path, encoding="utf-8") as f:  # a CRLF checkout reads as LF
        return f.read()


def embedded(stack: str) -> str:
    """`<NAME>_FILES = {…}`: every file in a stack module's folder but its stack.py, as raw strings."""
    folder = os.path.join(SOURCE, "stacks", stack)
    names = sorted(f for f in os.listdir(folder) if f != "stack.py" and not f.startswith(".") and f != "__pycache__")
    rows = []
    for name in names:
        text = read_text(os.path.join(folder, name))
        literal = 'r"""' + text + '"""'
        try:
            same = ast.literal_eval(literal) == text
        except (SyntaxError, ValueError):
            same = False
        if not same:
            raise SystemExit(f"src/spry/stacks/{stack}/{name} cannot be embedded as a raw string: "
                             'it holds """ or ends in " or \\')
        rows.append(f"    {name!r}: {literal},\n")
    return f"{stack.upper()}_FILES = {{\n" + "".join(rows) + "}\n\n\n"


def stray_names(stack: str, text: str | None = None) -> list:
    """Top-level names a stack module defines without its prefix."""
    tree = ast.parse(text if text is not None else read_text(os.path.join(SOURCE, "stacks", stack, "stack.py")))
    names, scopes = [], (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda, ast.ListComp, ast.SetComp,
                         ast.DictComp, ast.GeneratorExp)

    def visit(node):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.append(child.name)
            elif isinstance(child, (ast.Import, ast.ImportFrom)):
                names.extend((a.asname or a.name).split(".")[0] for a in child.names)
            elif isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                names.append(child.id)
            if not isinstance(child, scopes):
                visit(child)
    visit(tree)
    return [n for n in names if not (n.startswith(stack.upper() + "_") or n.startswith(stack + "_"))]


def built() -> str:
    parts = []
    for n, name in enumerate(MODULES):
        text = read_text(os.path.join(SOURCE, f"{name}.py"))
        if n == 0:
            parts.append(text)
            continue
        stack = name.split("/")[1] if name.startswith("stacks/") else None
        parts.append(MARKER.format(name) + (embedded(stack) if stack else "") + text)
    return "".join(parts)


def main(argv) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # a cp1252 console cannot print ✓
    found = {f[:-3] for f in os.listdir(SOURCE) if f.endswith(".py")}
    found |= {f"stacks/{d}/stack" for d in os.listdir(os.path.join(SOURCE, "stacks"))
              if os.path.isfile(os.path.join(SOURCE, "stacks", d, "stack.py"))}
    extra = sorted(found - set(MODULES))
    if extra:
        print(f"src/spry/ holds modules the build leaves out: {', '.join(extra)} — add them to MODULES")
        return 1
    stray = [f"stacks/{s}/stack.py: {n}" for s in STACKS for n in stray_names(s)]
    if stray:
        print("a stack module's top-level names carry its prefix, since every module shares one namespace: "
              + "; ".join(stray))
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
