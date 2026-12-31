# ---------------------------------------------------------------- text helpers

def scenario_key(name: str) -> str:
    """A scenario's name as a check-log row matches it: case and spacing do not matter."""
    return " ".join(name.lower().split())


def natural_key(name: str):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", name)]


WINDOWS = os.name == "nt"  # a name, so tests can take the Windows paths on any machine


BASH = []  # Windows: the POSIX shell configured commands run in, once found ("" when there is none)


def git_bash() -> str:
    r"""Windows: Git for Windows' bash — beside `git` as `Git\cmd` or, inside Git Bash, `Git\mingw64\bin` gives it,
    in the default install folder, or on the PATH. Never `System32\bash.exe`, WSL's, which runs in another
    file system. "" without one."""
    git_exe = shutil.which("git") or ""
    tops = [os.path.dirname(os.path.dirname(git_exe))] if git_exe else []
    if tops and os.path.basename(tops[0]).lower() in ("mingw64", "mingw32", "clangarm64"):
        tops[0] = os.path.dirname(tops[0])
    if os.environ.get("ProgramFiles"):
        tops.append(os.path.join(os.environ["ProgramFiles"], "Git"))
    for top in tops:
        for candidate in (os.path.join(top, "bin", "bash.exe"), os.path.join(top, "usr", "bin", "bash.exe")):
            if os.path.isfile(candidate):
                return candidate
    which = shutil.which("bash") or ""
    return "" if "system32" in which.lower() or "windowsapps" in which.lower() else which


def windows_bash() -> str:
    r"""Windows: Git for Windows' bash — configured commands are written for a POSIX shell (`a; b`,
    `$VAR`, `$(…)`). `SPRY_SHELL` names another, or `cmd.exe` for commands written for it. "" without one: cmd.exe."""
    if not BASH:
        found = os.environ.get("SPRY_SHELL", "").strip().strip('"')
        if found and os.path.basename(found).lower() in ("cmd", "cmd.exe"):
            BASH.append("")
            return ""
        if found and not os.path.isfile(found):
            raise SystemExit(f"SPRY_SHELL names {found}, which is not a file — name a bash, or cmd.exe")
        BASH.append(found or git_bash())
    return BASH[0]


def shell(command: str) -> dict:
    """How subprocess runs a configured command: `subprocess.run(**shell(command), …)`. sh on POSIX;
    on Windows bash when there is one (`windows_bash`), else cmd.exe as `shell=True` does."""
    if os.name == "nt" and windows_bash():
        return {"args": [windows_bash(), "-c", command], "shell": False}
    return {"args": command, "shell": True}


def shell_quote(arg: str) -> str:
    """One argument for a configured command's shell: POSIX quoting for sh and bash, double quotes
    for cmd.exe, which takes single quotes literally."""
    if not WINDOWS or (os.name == "nt" and windows_bash()):
        return shlex.quote(arg)
    if "%" in arg or '"' in arg:  # cmd expands %…% even inside quotes
        raise PlanError(f"cmd.exe cannot be given {arg} safely — rename it without % or \"")
    return f'"{arg}"' if any(c in arg for c in " \t&|<>^()") else arg


def long_path(path: str) -> str:
    r"""`path` absolute behind `\\?\`, which Windows opens past 260 characters whatever
    LongPathsEnabled says. A plan six folders deep passes 260 easily."""
    full = ntpath.abspath(path)
    return "\\\\?\\UNC\\" + full[2:] if full.startswith("\\\\") else "\\\\?\\" + full


def native(path: str) -> str:
    r"""What every file call takes. The real system, not `WINDOWS`: no other one reads `\\?\`."""
    return long_path(path) if os.name == "nt" and not path.startswith("\\\\?\\") else path


def walk_dir(top: str):
    """`os.walk`, past 260 characters on Windows, its folders named from `top` as given."""
    long = native(top)
    for dirpath, dirnames, filenames in os.walk(long):
        yield top + dirpath[len(long):], dirnames, filenames


def read(path: str) -> str:
    with open(native(path), encoding="utf-8") as handle:
        return handle.read()


def write(path: str, text: str) -> None:
    with open(native(path), "w", encoding="utf-8", newline="\n") as handle:  # LF on Windows too
        handle.write(text)


def replace_file(source: str, target: str) -> None:
    """`source` in `target`'s place. Windows refuses it while someone reads `target`: tried again for a second.
    Elsewhere a refusal is about the folder, and no wait changes it."""
    for left in range(20, -1, -1):
        try:
            return os.replace(native(source), native(target))
        except PermissionError:
            if not WINDOWS or not left:
                raise
            time.sleep(0.05)


def parse_front_matter(text: str):
    """(fields, first body line index, [(line, error)]). Only `key: value` and `key: [a, b]`."""
    lines = text.split("\n")
    if not lines or lines[0].lstrip("\ufeff").strip() != "---":
        return None, 0, [(1, "no front-matter — the file must start with `---`")]
    fields, errors = {}, []
    for i in range(1, len(lines)):
        line = lines[i]
        if line.strip() == "---":
            return fields, i + 1, errors
        if not line.strip():
            continue
        m = re.match(r"^([a-z_][a-z0-9_]*):(?:\s+(.*))?$", line)
        if not m:
            errors.append((i + 1, "front-matter line is not `key: value`: " + line.strip()))
            continue
        key, value = m.group(1), (m.group(2) or "").strip()
        if value.startswith("[") and key not in SCALAR_KEYS:
            if not value.endswith("]"):
                errors.append((i + 1, "front-matter list must close on its line: " + line.strip()))
                continue
            inner = value[1:-1].strip()
            fields[key] = [v.strip() for v in inner.split(",") if v.strip()] if inner else []
        else:
            fields[key] = value
    return None, 0, [(1, "front-matter is never closed with `---`")]


def prose(text: str, start: int = 0):
    """(1-based line number, line) outside code fences and HTML comments, inline code removed."""
    in_fence = in_comment = False
    for i, line in enumerate(text.split("\n")):
        if i < start:
            continue
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        out, rest = "", line
        while rest:
            if in_comment:
                end = rest.find("-->")
                if end < 0:
                    rest = ""
                else:
                    in_comment, rest = False, rest[end + 3:]
            else:
                begin = rest.find("<!--")
                if begin < 0:
                    out, rest = out + rest, ""
                else:
                    out, rest, in_comment = out + rest[:begin], rest[begin + 4:], True
        yield i + 1, re.sub(r"`[^`]*`", "", out)


def sections(text: str):
    """[(level, title, first line index, end line index exclusive)], ignoring code fences."""
    heads, in_fence = [], False
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        m = None if in_fence else HEADING.match(line)
        if m:
            heads.append((len(m.group(1)), m.group(2).strip(), i))
    out = []
    for n, (level, title, at) in enumerate(heads):
        end = len(lines)
        for later in heads[n + 1:]:
            if later[0] <= level:
                end = later[2]
                break
        out.append((level, title, at, end))
    return out


def section_lines(text: str, title: str):
    """Lines (index, line) of the first section with this title, or None."""
    lines = text.split("\n")
    for _level, name, at, end in sections(text):
        if name.lower() == title.lower():
            return [(i, lines[i]) for i in range(at + 1, end)]
    return None


def falsify_record_lines(text: str) -> int:
    """How many lines of a slice's `### Falsify` section are its table, and of its `### Equivalence` the lines
    `tidy-merge` writes (CH-209) — the lines a line budget leaves out. Prose written under a heading still counts."""
    found = section_lines(text, "Falsify")
    table = sum(1 for _i, line in found if line.lstrip().startswith("|")) if found else 0
    proof = section_lines(text, "Equivalence") or []
    return table + sum(1 for _i, line in proof if line.lstrip().startswith(("- ", "* ", "<!-- equivalence:")))


def generated_block_lines(text: str) -> int:
    """How many lines the tool wrote between `<!-- spry:<name> -->` and `<!-- /spry:<name> -->` — an index,
    a README's children table, any block `index` fills — the lines a line budget leaves out. The markers
    themselves still count, as does everything outside them."""
    return sum(m.group(2).count("\n") for m in re.finditer(r"<!-- spry:(\w+) -->\n(.*?)<!-- /spry:\1 -->", text, re.S))


def table_rows(lines):
    """Cells of each markdown table row, skipping separator rows."""
    for i, line in lines:
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", s.strip("|"))]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        yield i, cells


def glob_regex(pattern: str):
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        elif pattern[i] == "{" and "}" in pattern[i:]:   # `{ts,tsx}`: one of
            end = pattern.index("}", i)
            out, i = out + "(?:" + "|".join(glob_regex(a).pattern[1:-1] for a in pattern[i + 1:end].split(",")) + ")", end + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile("^" + out + "$")


def replace_block(text: str, name: str, content: str):
    """Replace the body of `<!-- spry:name -->` … `<!-- /spry:name -->`. None if absent."""
    pattern = re.compile(r"(<!-- spry:" + re.escape(name) + r" -->\n)(.*?)(<!-- /spry:"
                         + re.escape(name) + r" -->)", re.S)
    if not pattern.search(text):
        return None
    return pattern.sub(lambda m: m.group(1) + content.rstrip("\n") + "\n" + m.group(3), text, count=1)


def string_spans(line: str, triple: str | None):
    """([(start, end)] of the string contents on one source line, the triple quote still open after it).

    `triple` is the `\"\"\"` or `'''` left open by an earlier line, as in a Python docstring. A trailing
    `#` or `//` comment ends the scan, so a quoted citation inside one is not a string."""
    spans, i = [], 0
    if triple:
        close = line.find(triple)
        if close < 0:
            return [(0, len(line))], triple
        spans.append((0, close))
        i = close + 3
    while i < len(line):
        c = line[i]
        if line.startswith('"""', i) or line.startswith("'''", i):
            delim = line[i:i + 3]
            close = line.find(delim, i + 3)
            if close < 0:
                spans.append((i + 3, len(line)))
                return spans, delim
            spans.append((i + 3, close))
            i = close + 3
            continue
        if c in "\"'`":
            j = i + 1
            while j < len(line) and line[j] != c:
                j += 2 if line[j] == "\\" else 1
            spans.append((i + 1, min(j, len(line))))
            i = j + 1
            continue
        if (c == "#" or line.startswith("//", i)) and (i == 0 or line[i - 1].isspace()):
            break
        i += 1
    return spans, None


def strip_blocks(text: str) -> str:
    """The text without generated blocks; each block's lines stay as blank lines, so line numbers hold."""
    return re.sub(r"<!-- spry:(\w+) -->\n.*?<!-- /spry:\1 -->", lambda m: "\n" * m.group(0).count("\n"),
                  text, flags=re.S)


def tokens(text: str):
    return [w for w in re.findall(r"[a-z][a-z'-]{3,}", text.lower()) if w not in STOPWORDS]


