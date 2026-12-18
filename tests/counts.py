"""Principle 6's counts for an as-built record's *Counts* line (docs/v2/review.md §3).

    python3 tests/counts.py                 # the counts now
    python3 tests/counts.py --against <ref> # and each one's change since a commit, tag or branch

Standard library only. Tokens are an estimate: characters ÷ 4. Concepts are the `- ` lines under
each heading of docs/v2/concepts.md.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(root, *parts):
    path = os.path.join(root, *parts)
    return open(path, encoding="utf-8").read() if os.path.exists(path) else None


def lines(text):
    return None if text is None else len(text.split("\n")) - 1


def budgets(root):
    kit = read(root, "tests", "test_kit.py") or ""
    m = re.search(r"PROCESS_BUDGETS\s*=\s*\{(.*?)\}", kit, re.S)
    process = {k: int(v) for k, v in re.findall(r'"([\w.-]+)"\s*:\s*(\d+)', m.group(1))} if m else {}
    design = re.search(r"DESIGN_BUDGET\s*=\s*(\d+)", kit)
    return process, int(design.group(1)) if design else None


def skills(root):
    folder = os.path.join(root, "plugins", "spry", "skills")
    found = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        text = read(folder, name, "SKILL.md")
        if text is None:
            continue
        head = text.split("---")[1] if text.startswith("---") else ""
        described = re.search(r"^description:\s*(.*)$", head, re.M)
        found.append((name, "disable-model-invocation: true" not in head, described.group(1).strip() if described else ""))
    return found


def concepts(root):
    text = read(root, "docs", "v2", "concepts.md")
    if text is None:
        return None
    counts, part = {}, None
    for line in text.split("\n"):
        if line.startswith("## "):
            part = line[3:].strip()
            counts[part] = None
        elif part and line.startswith("- "):
            counts[part] = (counts[part] or 0) + 1
    return counts


def count(root):
    tool = read(root, "plugins", "spry", "tool", "spry.py") or ""
    process, design_budget = budgets(root)
    folder = os.path.join(root, "plugins", "spry", "process")
    process_lines = sum(lines(read(folder, f)) for f in os.listdir(folder) if f.endswith(".md"))
    found = skills(root)
    invoked = [d for _, model, d in found if model]
    chars = sum(len(d) for d in invoked)
    config = re.search(r"\nCONFIG = \[(.*?)\n\]", tool, re.S)
    helped = subprocess.run([sys.executable, os.path.join(root, "plugins", "spry", "tool", "spry.py"), "--help"],
                            capture_output=True, text=True, cwd=root).stdout
    # The names `--help` lists: before the groups, every command in the usage's `{…}`; since, one per line
    # under `<command>`, the old names parsing unlisted.
    usage = None if "<command>" in helped else re.search(r"usage: spry[^{]*\{([^}]*)\}", helped)
    listed = re.findall(r"(?m)^    ([a-z][\w-]*)", helped.split("<command>\n", 1)[1]) if "<command>\n" in helped else []
    c = concepts(root)
    return {
        "skills": len(found),
        "model-invoked skills": len(invoked),
        "their descriptions, characters": chars,
        "their descriptions, tokens (est.)": round(chars / 4),
        "process lines": process_lines,
        "process budget": sum(process.values()) or None,
        "DESIGN lines": lines(read(root, "DESIGN.md")),
        "DESIGN budget": design_budget,
        "config keys (settable)": len([k for k in re.findall(r'^\s*\("[^"]+",\s*"([\w|]+)"', config.group(1), re.M)
                                     if k != "object"]) if config else None,
        "commands": len(usage.group(1).split(",")) if usage else len(listed) or None,
        "spry.py lines": lines(tool),
        "concepts, trial": None if c is None else c.get("Trial"),
        "concepts, full adopter": None if c is None else c.get("Full adopter"),
    }


def at(ref):
    """The counts at a commit: the tree exported to a temporary folder, never checked out."""
    with tempfile.TemporaryDirectory() as tmp:
        archive = os.path.join(tmp, "tree.tar")
        subprocess.run(["git", "-C", REPO, "archive", "--format=tar", "-o", archive, ref], check=True)
        with tarfile.open(archive) as tar:
            tar.extractall(os.path.join(tmp, "tree"), filter="data") if sys.version_info >= (3, 12) else tar.extractall(os.path.join(tmp, "tree"))
        return count(os.path.join(tmp, "tree"))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Principle 6's counts, for an as-built record")
    parser.add_argument("--against", metavar="REF", help="also show each count's change since this commit")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    now = count(REPO)
    before = at(args.against) if args.against else {}
    if args.json:
        print(json.dumps({"now": now, "before": before or None}, indent=1))
        return 0
    for key, value in now.items():
        was = before.get(key)
        change = ""
        if args.against:
            change = "  (new)" if was is None and value is not None else (
                f"  ({value - was:+,})" if isinstance(value, int) and isinstance(was, int) else "")
        print(f"{key:36} {'—' if value is None else f'{value:,}'}{change}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
