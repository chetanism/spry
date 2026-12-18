"""What the tool shows the world, for a refactor to keep: every command's arguments, and what the
read-only commands print for the worked example. `python3 tests/snapshot.py --update` rewrites it."""
import argparse
import contextlib
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SNAPSHOT = os.path.join(HERE, "snapshots", "cli.json")
EXAMPLE = os.path.join(REPO, "docs", "example")
# Commands that read the example and change nothing: their output is part of the interface.
READS = [["check"], ["status"], ["status", "--all"], ["status", "S-1"], ["coverage"], ["backlog"],
         ["backlog", "--plain"], ["done"], ["plan", "backlog", "--section", "done", "--plain"], ["index", "--check"], ["next", "story"], ["next", "slice"],
         ["find", "acceptance criteria"], ["codeowners", "--check"], ["issues", "--offline"],
         ["work", "Ravi", "--since", "2026-01-01", "--until", "2026-12-01"],
         ["related", "docs/example/spry/plan/M-1-members-borrow-books/E-1-lending/F-1-lend-at-the-desk/README.md"]]


def tool():
    sys.path.insert(0, os.path.join(REPO, "plugins", "spry", "tool"))
    import spry
    return spry


def actions(parser):
    out = []
    for a in parser._actions:
        if isinstance(a, argparse._HelpAction):
            continue
        if isinstance(a, argparse._SubParsersAction):
            out.append({"commands": {name: {"help": next((c.help for c in a._choices_actions if c.dest == name), None),
                                             "args": actions(sub)} for name, sub in a.choices.items()},
                        "required": a.required, "dest": a.dest})
            continue
        out.append({"flags": a.option_strings, "dest": a.dest, "nargs": a.nargs, "default": repr(a.default),
                    "const": repr(a.const), "choices": list(a.choices) if a.choices else None, "required": a.required,
                    "help": a.help, "metavar": a.metavar, "kind": type(a).__name__})
    return out


def cli(spry):
    seen = {}
    real = argparse.ArgumentParser.parse_args

    def stop(self, *a, **k):
        seen["parser"] = self
        raise SystemExit(0)
    argparse.ArgumentParser.parse_args = stop
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            spry.main(["check"])
    except SystemExit:
        pass
    finally:
        argparse.ArgumentParser.parse_args = real
    return actions(seen["parser"])


def outputs(spry):
    out = {}
    for argv in READS:
        buf, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            try:
                code = spry.main(["--root", EXAMPLE, *(os.path.join(REPO, x) if x.startswith("docs/") else x for x in argv)])
            except SystemExit as e:
                code = e.code
        out[" ".join(argv)] = {"exit": code, "stdout": buf.getvalue(), "stderr": err.getvalue()}
    return out


def current():
    spry = tool()
    return {"cli": cli(spry), "example": outputs(spry)}


if __name__ == "__main__":
    if "--update" in sys.argv:
        with open(SNAPSHOT, "w", encoding="utf-8") as f:
            json.dump(current(), f, indent=1, ensure_ascii=False, sort_keys=True)
            f.write("\n")
        print(f"wrote {os.path.relpath(SNAPSHOT, REPO)}")
