# ---------------------------------------------------------------- agent hooks

# Claude Code runs these from the plugin's hooks/hooks.json, each filtered so that no process starts
# for a tool call it cannot be about. Each acts only when its key under `hooks` in the config is true;
# `SPRY_HOOKS=off` turns all of them off. A hook's own failure lets the call through: `check`, CI and
# `merge-check` stay the authority, and a hook only says it sooner.
AGENT_HOOKS = tuple(AGENT_HOOK_MEANS)
HOOKS_SINCE = (0, 34, 0)
LINK_FIELDS = ("branch", "pr", "owner")
IN_PLACE = re.compile(r"\b(?:g?sed|perl)\b[^|;&\n]*\s-[a-zA-Z]*i")
LINK_KEY = re.compile(r"\b(?:branch|pr|owner):")
GH_VALUE_FLAGS = {"-t", "--subject", "-b", "--body", "-F", "--body-file", "-A", "--author-email",
                  "--match-head-commit", "-R", "--repo"}


def version_tuple(text: str) -> tuple:
    return tuple(int(n) for n in re.findall(r"\d+", text)[:3])


def vendored_version(path: str) -> tuple | None:
    """The `VERSION` of a copy of this tool, read from its head without running it."""
    try:
        with open(native(path), encoding="utf-8") as handle:
            m = re.search(r'^VERSION = "([^"]+)"', handle.read(32768), re.M)
    except OSError:
        return None
    return version_tuple(m.group(1)) if m else None


def vendored_patches(path: str) -> int:
    """How many local patches a copy of this tool carries (`PATCHES`): a patched copy runs its own hooks."""
    try:
        with open(native(path), encoding="utf-8") as handle:
            m = re.search(r"^PATCHES = (\d+)", handle.read(32768), re.M)
    except OSError:
        return 0
    return int(m.group(1)) if m else 0


def edited_text(payload: dict, before: str | None) -> str | None:
    """The file as an Edit or Write in the payload would leave it — None when it cannot be known."""
    given = payload.get("tool_input") or {}
    if payload.get("tool_name") == "Write":
        return given.get("content")
    old, new = given.get("old_string"), given.get("new_string")
    if before is None or not isinstance(old, str) or not isinstance(new, str) or old not in before:
        return None
    return before.replace(old, new) if given.get("replace_all") else before.replace(old, new, 1)


def hook_file(project: Project, payload: dict) -> tuple:
    """(absolute path, path from the root, current text or None) of the file an Edit or Write names."""
    path = (payload.get("tool_input") or {}).get("file_path") or ""
    if not path:
        return "", "", None
    path = os.path.abspath(os.path.join(payload.get("cwd") or project.root, path))
    text = read(path) if os.path.isfile(native(path)) else None
    return path, project.rel(path), text


def deny(reason: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def current_branch(project: Project) -> str:
    done = git(project.root, "rev-parse", "--abbrev-ref", "HEAD")
    return done.stdout.strip() if done.returncode == 0 else ""


def hook_session(project: Project, payload: dict) -> dict | None:
    """What a new or compacted session would otherwise look for: the config, the tool, this branch's slice."""
    lines = ["spry project: the config is spry/spry.config.json; run the tool as "
             "`python3 spry/tool/spry.py <command>`; the rules are in spry/process/."]
    branch, main = current_branch(project), main_branch(project)
    if branch and branch not in (main, "HEAD"):
        names = Names(project)
        named = branch_slices(names, branch)
        if named:
            ident, doc = named[0]
            fm = parse_front_matter(names.read(doc) or "")[0] or {}
            who = unset_if_template(fm.get("owner"))
            owner = f", owner {who}" if who else ""
            lines.append(f"This branch builds {ident} {fm.get('title', '')} — {fm.get('state', '?')}{owner}: "
                         f"{doc}. Its work order is the plan; spry/process/slicing.md says what comes next.")
            steps = [st for st in slice_steps(names.read(doc) or "") if st["n"]]
            if steps:
                lines.append(f"{ident} is built in {len(steps)} steps, one commit each: `python3 spry/tool/spry.py "
                             f"slice step {ident}` names the next one, and `slice step {ident} --commit` commits it "
                             f"(slicing.md *Build* step 3).")
        else:
            lines.append(f"This branch, `{branch}`, is no slice's branch.")
    elif branch and branch != "HEAD":
        lines.append(f"On `{main}`, the main branch." if main == trunk(project) else
                     f"On `{main}`, the branch `spry.py build` merges each story into: /spry:build says where it is.")
    try:
        lines += hook_worktree_lines(project, payload)
    except (OSError, ValueError, SystemExit, subprocess.SubprocessError):
        pass
    tone = os.path.join(project.root, ".spry", "tone")
    if os.path.isfile(native(tone)) and read(tone).strip():
        lines.append(f"The person set their tone to {read(tone).strip()} (spry/process/chat.md *Audience*).")
    on = hooks_on(project.config)
    lines.append("spry hooks on: " + ", ".join(on) + " (`hooks` in the config; SPRY_HOOKS=off turns them off).")
    out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines)}}
    try:   # once a day a person, as a line to them, not the model (CH-218)
        offer = daily_offer(project) if payload.get("source") in (None, "startup") else None
    except Exception:  # noqa: BLE001 — a hook never stands between the person and their session
        offer = None
    if offer:
        out["systemMessage"] = offer
    return out


def branch_slices(names: "Names", branch: str) -> list:
    """[(ID, file)] of the slices a branch builds, from file names alone — no plan loaded. By file name
    first, as slice-open names branches; only then each slice's `branch:`."""
    docs = sorted((ident, d) for ident, places in names.located().items() for kind, d, _ in places if kind == "slice")
    return [(i, d) for i, d in docs if os.path.basename(d)[:-3].lower() == branch.lower()] or \
        [(i, d) for i, d in docs if (parse_front_matter(names.read(d) or "")[0] or {}).get("branch") == branch]


def hook_link_fields(project: Project, payload: dict) -> dict | None:
    """A slice's `branch`, `pr` and `owner` are set by `link`, which checks them, not by hand."""
    given = payload.get("tool_input") or {}
    if payload.get("tool_name") == "Bash":
        command = given.get("command") or ""
        slice_doc = re.search(r"\b" + re.escape(project.ids["slice"]) + r"-\d+[\w-]*\.md\b", command)
        if IN_PLACE.search(command) and slice_doc and LINK_KEY.search(command):
            return deny("A slice's `branch`, `pr` and `owner` are set with `python3 spry/tool/spry.py "
                        "plan link SL-<n> --branch <b> --pr <n> --owner [<name>]`, which checks each one — "
                        "not with an in-place edit.")
        return None
    path, rel, before = hook_file(project, payload)
    if before is None or not rel.startswith("spry/plan/") or not project.slice_file.match(os.path.basename(path)):
        return None
    after = edited_text(payload, before)
    old, new = parse_front_matter(before)[0], parse_front_matter(after or "")[0]
    if old is None or new is None:
        return None  # `check` names a broken front-matter
    changed = [k for k in LINK_FIELDS if str(old.get(k) or "") != str(new.get(k) or "")]
    if not changed:
        return None
    flags = " ".join(f"--{k} {shlex.quote(str(new[k]))}" if new.get(k) else "--owner" if k == "owner" else f"--{k} <{k}>"
                     for k in changed)
    return deny(f"`{'`, `'.join(changed)}` in {old.get('id', rel)} {'is' if len(changed) == 1 else 'are'} set by the "
                f"tool, which checks {'it' if len(changed) == 1 else 'them'}: `python3 spry/tool/spry.py plan link "
                f"{old.get('id', 'SL-<n>')} {flags}`. Make the rest of the edit without changing "
                f"{'that line' if len(changed) == 1 else 'those lines'}.")


def hook_cited_criteria(project: Project, payload: dict) -> dict | None:
    """Changing a criterion that tests already cite is the story owner's call: ask the person now,
    not at `merge-check`."""
    path, rel, before = hook_file(project, payload)
    if before is None or not rel.startswith("spry/plan/") or os.path.basename(path) != "README.md":
        return None
    fm = parse_front_matter(before)[0] or {}
    story = str(fm.get("id", ""))
    if not story.startswith(project.ids["story"] + "-"):
        return None
    old, new = ac_texts(before, struck=True), ac_texts(edited_text(payload, before) or before, struck=True)
    cited = {}
    for ac in [a for a in old if new.get(a) != old[a]]:
        done = git(project.root, "grep", "-l", "-E", "--untracked", "-e", f"{re.escape(story)}/{ac}([^0-9]|$)", "--", ".",
                   ":(exclude)spry", ":(exclude)*.md")
        if done.returncode == 0 and done.stdout.strip():
            cited[ac] = done.stdout.split()
    if not cited:
        return None
    where = "; ".join(f"{story}/{ac} by {', '.join(files[:3])}{' …' if len(files) > 3 else ''}"
                      for ac, files in cited.items())
    who = unset_if_template(fm.get("owner"))
    owner = f" ({who})" if who else ""
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "ask",
        "permissionDecisionReason": f"This changes criteria that tests already cite — {where}. The story's owner{owner} "
                                    f"decides a criterion: with code changed on the same branch, the slice needs "
                                    f"`criteria_approved_by:` them before merge-check passes."}}


def check_file(project: Project, path: str, text: str) -> list:
    """`check` of one document by its text: front-matter, budget, guides and placeholders, links, glossary."""
    gloss = os.path.join(project.root, project.config.get("glossary", default("glossary")))
    terms = glossary_terms(read(gloss)) if os.path.isfile(native(gloss)) else []
    project.problems = []
    fm = {}
    if project.rel(path) != "AGENTS.md":
        fm, _start, errors = parse_front_matter(text)
        for line, message in errors:
            project.problem(path, line, message)
    check_text(project, path, text, fm or {}, banned_patterns(terms), budget_patterns(project), gloss)
    return project.problems


def hook_check_edit(project: Project, payload: dict) -> dict | None:
    """After an edit to a document `check` reads, the errors in that one file — not the whole plan."""
    path, rel, text = hook_file(project, payload)
    skipped = ("spry/process/", "spry/tool/", "spry/skills/", "spry/history/")
    if text is None or not rel.endswith(".md") or rel.startswith(skipped) or \
            not (rel.startswith("spry/") or rel == "AGENTS.md"):
        return None
    errors = [p for p in check_file(project, path, text) if p.level == "error"]
    if not errors:
        return None
    return {"decision": "block", "reason": f"spry check of {rel}: {len(errors)} error{'s' if len(errors) != 1 else ''} "
                                           f"— fix {'it' if len(errors) == 1 else 'them'} now:\n" +
                                           "\n".join(str(p) for p in errors[:15])}


SETTING = re.compile(r"[A-Za-z_]\w*\+?=")   # `NAME=value` before a command, for that command alone


def merge_target(command: str):
    """What the first `gh pr merge` of this repository in the command names — a PR number, a branch, or "" for the
    current branch; False when the command merges none. It is seen as a command of its own, also in parentheses,
    `$(…)`, `{ … }`, an `if` or a `case`, after `!` or `NAME=value`. A command that cannot be followed, or one that gives text
    to a program that runs it and merges nothing itself, is read by all its words."""
    try:
        ran = CommandReader(command).code()
        walked = shell_walk(ran, "")
    except (Unread, RecursionError):
        walked = None
    if walked:
        for words in walked[1]:
            at, repo = 0, ""
            while at < len(words) and (words[at] in COMPOUND or SETTING.match(words[at])):
                name, _, value = words[at].partition("=")
                repo, at = value if name == "GH_REPO" else repo, at + 1
            target = False if repo else merge_named(words[at:])
            if target is not False:
                return target
        if not runs_text(ran):
            return False
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return False
    parts = [[]]
    for token in tokens:
        if token and set(token) <= set(";&|"):
            parts.append([])
        else:
            parts[-1].append(token)
    return next((target for target in map(merge_named, parts) if target is not False), False)


def merge_named(words: list):
    """What one simple command merges, as `merge_target` says it; False also for another repository's pull request."""
    if words[:3] != ["gh", "pr", "merge"]:
        return False
    rest, i, found = words[3:], 0, ""
    while i < len(rest):
        word = rest[i]
        if word in ("-R", "--repo") or word.startswith("--repo="):
            return False
        if word in GH_VALUE_FLAGS:
            i += 2
            continue
        if not word.startswith("-") and not found:
            m = re.search(r"/pull/(\d+)", word)
            found = m.group(1) if m else word.lstrip("#")
        i += 1
    return found


def hook_merge(project: Project, payload: dict) -> dict | None:
    """`merge-check` before `gh pr merge` of a slice's pull request — it holds even when CI never ran."""
    target = merge_target(hook_command(payload))
    if target is False:
        return None
    if os.environ.get(RUN_ENV):
        return deny(RUN_NO_MERGE)
    full = Project(project.root)
    slices = full.of_type("slice")
    if target.isdigit():
        found = [s for s in slices if str(s.fm.get("pr", "")).lstrip("#") == target]
    else:
        branch = target or current_branch(full)
        found = [s for s in slices if branch and branch in (branch_of(s), slice_branch(s))]
    if len(found) != 1:
        return None  # not a slice's pull request: a plan PR, or one spry does not track
    if current_branch(full) not in (branch_of(found[0]), slice_branch(found[0])):
        return None  # this tree holds another branch's copy of the slice; merging.md runs merge-check on the PR's
    lines = merge_check(full, found[0].id, f"origin/{main_branch(full)}")
    blocks = [text for level, text in lines if level == "block"]
    if not blocks:
        return None
    return deny(f"merge-check {found[0].id}: {len(blocks)} thing{'s block' if len(blocks) != 1 else ' blocks'} the "
                f"merge —\n" + "\n".join("✗ " + b for b in blocks) + "\n/spry:merge says what to do with each.")


class Unread(Exception):
    """A command that cannot be read to its end."""


# A program that runs the text it is given, as a word of its own or a path's last part: what it is given is judged too.
SHELLS = r"(?:sh|bash|zsh|dash|ksh|fish|csh|tcsh|ash|pwsh)(?:\.exe)?"
RUNS_TEXT = re.compile(
    r"""(?:^|[\s;&|()<>{}`'"/\\])(?:""" + SHELLS + r"|eval|source|xargs|parallel|ssh|su|watch|tmux|screen|script|trap|foreach|flock|alias)"
    r"""(?=$|[\s;&|()<>{}`'"])|\$\{?(?:SHELL|BASH)\b"""
    r"|(?:^|[;&|({])[^\S\n]*(?:(?:if|then|elif|else|while|until|do|time|!|\{)[^\S\n]+)*\.\s", re.M)
SHELL_PATH = re.compile(r"[^\s/\\]*[/\\](?:.*[/\\])?" + SHELLS)  # it may hold spaces: `C:\Program Files\…`
REBASE_RUNS = re.compile(r"-[a-zA-Z]*x|--exec")
FOLDER_NEXT = re.compile(r"(?:^|[\s;&|({])(?:cd(?:\s+-[LP]+|\s+--)*|git\s(?:[^;&|\n]*\s)?-C)\s+$")


HEREDOC = re.compile(r"""<(-?)[ \t]*((?:\\.|'[^'\n]*'|"[^"\n]*"|[^\s;&|<>()'"\\$`])+)""")


def unquoted(word: str) -> str:
    """The word that ends a heredoc, as its `<<` writes it."""
    return re.sub(r"\\(.)|['\"]", r"\1", word)


# A shell's own words that a command follows, a `case` among them.
BEFORE_COMMAND = {"if", "then", "elif", "else", "while", "until", "do", "{", "!", "time"}
# What a `(` glued to it makes a list of words: an array's assignment, or the sign of a pattern such as `@(a|b)`.
OPENS_WORDS = re.compile(r"[A-Za-z_]\w*(?:\[.*\])?\+?=|.*[?*+@!]", re.S)
BROKEN_LINES = re.compile(r"(?:\\\n)*")   # a backslash and the line end after it: the shell joins the two lines


class CaseReader:
    """Where a `case` stands at one level of a command: its `)` that ends a pattern closes nothing."""

    def __init__(self):
        self.last = ""   # the word before
        self.open, self.first = [], True   # each open `case`: "word", "in", "pattern", "rest" of one, "body"; a command may start here
        self.test, self.file = False, False   # inside `[[ … ]]`; the next word is a redirection's file

    def word(self, word: str) -> bool:
        """A word ended; whether it is what a `case` looks at, or a pattern: no command, whatever its name."""
        last, self.last = self.last, word
        if self.file:
            self.file = self.first = False
            return False
        if self.test:
            self.test, self.first = word != "]]", word == "]]"
            return False
        at = self.open[-1] if self.open else ""
        if at in ("word", "in"):
            self.open[-1] = "in" if at == "word" else "pattern"
            return at == "word"
        if word == "esac" and (at == "pattern" or at == "body" and self.first):
            self.open.pop()
            self.first = False
        elif at in ("pattern", "rest"):
            self.open[-1] = "rest"
            return True
        elif self.first and word == "case":
            self.open.append("word")
        elif self.first and word == "[[":
            self.test = True
        else:
            self.first = self.first and (word in BEFORE_COMMAND or word == "-p" and last == "time")
        return False

    def ends(self, c: str, before: str, following: str) -> bool:
        """`c` ends what stands before it; whether it is a parenthesis of a pattern, not of a subshell.
        `before`: the sign `c` is glued to, if any."""
        if self.test:
            return False
        if c in "<>" or c == "&" and (before in ("<", ">") or following == ">") or c == "|" and before == ">":
            self.file = True
            return False
        self.file = self.file and c in " \t"
        at = self.open[-1] if self.open else ""
        if c == "(" and at == "pattern":
            self.open[-1] = "rest"
            return True
        if c == ")" and at in ("pattern", "rest"):
            self.open[-1], self.first = "body", True
            return True
        if c == ";" and at == "body" and following in (";", "&"):
            self.open[-1] = "pattern"
        self.first = self.first or c in ";&|\n()"
        return False


def marked(text: str, places: list) -> str:
    """The text with a `_` at each of the places."""
    return "_".join(text[a:b] for a, b in zip([0, *places], [*places, None]))


class CommandReader:
    """What a shell command runs, read in one pass that follows its nesting; `Unread` when it does not end."""

    def __init__(self, text: str):
        self.text, self.at, self.heredocs, self.lines = text, 0, [], None

    def until(self, end: str, escapes: bool) -> str:
        """The text up to `end`, which is passed; with `escapes`, a backslash makes the next character text."""
        start = self.at
        while self.at < len(self.text):
            if self.text[self.at] == end:
                self.at += 1
                return self.text[start:self.at - 1]
            self.at += 2 if escapes and self.text[self.at] == "\\" else 1
        raise Unread

    def code(self, end: str = "", doubled: bool = False, words: bool = False) -> str:
        """Commands, up to `end`: comments, heredocs and quoted text with white space blanked, and a `case` pattern
        ended as a command of its own. `doubled`: inside `((`, where `<<` may be a shift. `words`: a list of words,
        an array's or a pattern's, where no `case` opens. A `_` goes after each word of a pattern, and after what a `case` looks at,
        so none is a shell's own word: only once its `)` or `in` comes, since what looked like a `case` may be none."""
        out, in_word, start, case = "", False, 0, CaseReader()
        word, named, names = "", False, []   # the word that ended last, whether a `case` names it, where such words end
        while self.at < len(self.text):
            c = self.text[self.at]
            if c == "\\" and self.text.startswith("\n", self.at + 1):
                self.at += 2
                continue
            before = "" if in_word else out[-1:]
            if not in_word:
                start = len(out)
            if c in " \t\n;&|<>()":
                looks = case.open[-1:] == ["in"]
                if in_word:
                    word = out[start:]
                    named = not words and case.word(word)
                    if named and c != "(":   # glued to a `(`, the word goes on
                        names.append(len(out))
                    elif looks:
                        out, names = marked(out, names) if word == "in" else out, []
                if c in ";&" or c == "\n" and case.open[-1:] != ["in"]:   # `in` may stand on a later line
                    names = []
                follows = BROKEN_LINES.match(self.text, self.at + 1).end()
                if not words and (c != "(" or not in_word or looks and word == "in") and case.ends(c, before, self.text[follows:follows + 1]):
                    self.at += 1
                    if c == "(":
                        out += " "   # `in(a)`: the `(` is the pattern's
                    else:
                        if any("|" not in out[a:b] for a, b in zip(names, names[1:])):   # two words in a row: no pattern
                            names = []
                        out, names = marked(out, names) + ";", []
                    in_word = False
                    continue
            if c == end:
                self.at += 1
                return out
            if c == "#" and not in_word:
                while self.at < len(self.text) and self.text[self.at] != "\n":
                    self.at += 1
                continue
            self.at += 1
            if c == "\\":
                following = self.text[self.at:self.at + 1]
                self.at += 1
                out, in_word = out + c + following, True
            elif c == "\n":
                out += c + "".join(self.heredoc(*opened) for opened in self.heredocs)
                self.heredocs, in_word = [], False
            elif c == "(":
                glued, runs = word if in_word else "", before in ("<", ">")   # `<(…)` holds commands
                listed = not runs and (words or case.test or bool(OPENS_WORDS.fullmatch(glued)) and (glued != "!" or named or not case.first))
                inside = self.code(")", doubled or self.text[self.at - 2:self.at] == "((", listed)
                out += c + inside + ")"
                in_word, case.first = False, not (runs or listed and (inside.strip() or glued.endswith("=")))   # `f() {`: a function's body is a command
            elif c == ")":
                raise Unread
            elif c == "<" and self.text.startswith("<<", self.at):  # `<<<`: its word is read as any other
                self.at += 2
                out, in_word = out + "<<<", False
            elif c == "<" and self.text.startswith("<", self.at) and doubled and not self.heredoc_ends():
                self.at += 1
                out, in_word = out + "<<", False
            elif c == "<" and self.text.startswith("<", self.at):
                out, in_word = out + self.heredoc_opens(), True
            elif c in " \t;&|<>":
                out, in_word = out + c, False
            else:
                out += self.quoted(c, bool(FOLDER_NEXT.search(out[-300:]))) if c in "'\"" else \
                    self.expansion(c, False) if c in "$`" else c
                in_word = True
        if end or self.heredocs:
            raise Unread
        return out

    def quoted(self, quote: str, folder: bool) -> str:
        """A quoted string whose opening quote was read; blanked when it holds white space and names no `folder`."""
        if quote == "'":
            text = self.until("'", False)
            return f"'{text}'" if folder or not re.search(r"\s", text) or SHELL_PATH.fullmatch(text) else blanked(text)
        parts, start = [], self.at
        while True:
            if self.at >= len(self.text):
                raise Unread
            c = self.text[self.at]
            if c in '"$`':
                parts.append((False, self.text[start:self.at]))
                self.at += 1
                if c == '"':
                    break
                parts.append((True, self.expansion(c, True)))
                start = self.at
            else:
                self.at += 2 if c == "\\" else 1
        whole = "".join(text for _, text in parts)
        if folder or not any(re.search(r"\s", text) for runs, text in parts if not runs) or SHELL_PATH.fullmatch(whole):
            return f'"{whole}"'
        if len(parts) == 1:
            return blanked(parts[0][1])
        return '"' + "".join(text if runs else blanked(text)[1:-1] for runs, text in parts if text) + '"'

    def expansion(self, c: str, in_text: bool) -> str:
        """What a `$` or a backtick just read starts: a substitution, always as `$(…)`, a `${…}`, `$'…'` or the `$`.
        `in_text`: inside double quotes or a heredoc, where an apostrophe is text."""
        if c == "`":  # its text is taken out first, one level of backslashes with it, as the shell does
            text = re.sub(r'\\([\\`$"])' if in_text else r"\\([\\`$])", r"\1", self.until("`", True))
            return "$(" + CommandReader(text).code() + ")"
        c = self.text[self.at:self.at + 1]
        if c == "(":
            self.at += 1
            outer, self.heredocs = self.heredocs, []
            inside = self.code(")")
            if self.heredocs:
                raise Unread
            self.heredocs = outer
            return f"$({inside})"
        if c == "'" and not in_text:
            self.at += 1
            text = self.until("'", True)
            return f"$'{text}'" if not re.search(r"\s", text) else blanked(text)
        if c != "{":
            return "$"
        self.at += 1
        out = "${"
        while self.at < len(self.text):
            c = self.text[self.at]
            self.at += 1
            if c == "}":
                return out + c
            if c == "\\":
                out += c + self.text[self.at:self.at + 1]
                self.at += 1
            elif c in "$`":
                out += self.expansion(c, in_text)
            elif c == '"' or c == "'" and not in_text:
                out += self.quoted(c, False)
            else:
                out += c
        raise Unread

    def heredoc_ends(self) -> bool:
        """Whether a line of the text ends the heredoc that a `<<` whose first `<` was read would open."""
        m = HEREDOC.match(self.text, self.at)
        if self.lines is None:
            self.lines = {line.lstrip("\t") for line in self.text.split("\n")}
        return bool(m) and unquoted(m.group(2)) in self.lines

    def heredoc_opens(self) -> str:
        """The rest of a `<<` whose first `<` was read, as written; its body is read at the end of the line."""
        m = HEREDOC.match(self.text, self.at)
        if not m:
            raise Unread
        self.at = m.end()
        self.heredocs.append((unquoted(m.group(2)), bool(m.group(1)), bool(re.search(r"[\\'\"]", m.group(2)))))
        return "<" + m.group(0)

    def heredoc(self, word: str, tabs: bool, literal: bool) -> str:
        """A heredoc's body and last line, as empty lines with what its substitutions run."""
        start = self.at
        while self.at < len(self.text):
            line_at = self.at
            ends = self.text.find("\n", line_at)
            line = self.text[line_at:ends if ends >= 0 else len(self.text)]
            self.at = min(line_at + len(line) + 1, len(self.text))
            if (line.lstrip("\t") if tabs else line) != word:
                continue
            body, last = self.text[start:line_at], self.text[line_at + len(line):self.at]
            return ("\n" * body.count("\n") if literal else CommandReader(body).body()) + last
        raise Unread

    def body(self) -> str:
        """An unquoted heredoc's body: its substitutions and its line ends, where quotes mean nothing."""
        out = ""
        while self.at < len(self.text):
            c = self.text[self.at]
            self.at += 1
            if c == "\\":
                c = self.text[self.at:self.at + 1]
                self.at += 1
            elif c in "$`":
                found = self.expansion(c, True)
                out += found if found != "$" else ""
            out += c if c == "\n" else ""
        return out


# PowerShell takes the typographic quotes as it does the plain ones.
PS_SINGLE, PS_DOUBLE = "'\u2018\u2019\u201a\u201b", '"\u201c\u201d\u201e'
PS_LITERAL = re.compile(f"((?:[^{PS_SINGLE}]|[{PS_SINGLE}]{{2}})*)[{PS_SINGLE}]")
PS_HERE = re.compile(f"@([{PS_SINGLE}{PS_DOUBLE}])[^\\S\\n]*(?=\\n)")
PS_HERE_ENDS = {True: re.compile(f"\\n[{PS_SINGLE}]@"), False: re.compile(f"\\n[{PS_DOUBLE}]@")}
PS_BRACED = re.compile(r"\$\{[^{}\n]*\}")
PS_PART = r"(?:\.\w+|\[[^\[\]\n]*\])*"   # `.name` and `[n]` after a variable
PS_ASSIGN = re.compile(r"(?:\[[\w.,\[\]]+\][^\S\n]*)?\$(?:\{[^{}\n]*\}|[\w:]+)" + PS_PART +
                       r"(?:[^\S\n]*,[^\S\n]*\$(?:\{[^{}\n]*\}|[\w:]+)" + PS_PART + r")*"
                       r"[^\S\n]*(?:[-+*/%]|\?\?)?=(?!=)[^\S\n]*")
PS_TARGET = re.compile(r"\$env:(\w+)|\$\{env:(\w+)\}|\$\{[^{}\n]*\}|\[([^\[\]\n]*)\]", re.I)
PS_MOVE = re.compile(r"(set-location|sl|cd|chdir|push-location|pushd|pop-location|popd)(?=[\s;|&)}]|$)"
                     r"([^\S\n]+-(?:literal)?path(?:[^\S\n]+|:))?", re.I)
PS_MOVES = {"push-location": "pushd", "pushd": "pushd", "pop-location": "popd", "popd": "popd"}


def assigned(target: str) -> str:
    """What the left side of an assignment leaves for the readers: the name of each `$env:` variable it sets, since
    `GIT_DIR` set here is still seen, and an index that runs something, each as a command of its own."""
    out = []
    for m in PS_TARGET.finditer(target):   # an index is taken whole: a variable it reads is not set
        if m.group(3) and "(" in m.group(3):
            out.append(PowerShellReader(m.group(3)).code() + "; ")
        elif m.group(1) or m.group(2):
            out.append(f"{m.group(1) or m.group(2)}; ")
    return "".join(out)


class PowerShellReader:
    """A PowerShell command written as a POSIX shell's, for the readers here; `Unread` when it does not end."""

    def __init__(self, text: str):
        self.text, self.at = text.replace("\r\n", "\n").replace("\\", "/"), 0

    def code(self, end: str = "") -> str:
        """Commands, up to `end`. A block's braces end a command; an assignment's value is one of its own."""
        out, start, in_word = [], True, False
        while self.at < len(self.text):
            m = PS_ASSIGN.match(self.text, self.at) if start else None
            if m:
                out.append(assigned(m.group(0)))
                self.at = m.end()
                continue
            m = PS_MOVE.match(self.text, self.at) if start else None
            if m:
                out.append(PS_MOVES.get(m.group(1).lower(), "cd") + (" " if m.group(2) else ""))
                self.at, start, in_word = m.end(), False, not m.group(2)
                continue
            m = PS_HERE.match(self.text, self.at) or PS_BRACED.match(self.text, self.at)
            if m:
                self.at, start, in_word = m.end(), False, True
                out.append(self.here(m.group(1) in PS_SINGLE) if m.re is PS_HERE else "$_")
                continue
            c = self.text[self.at]
            self.at += 1
            if c == end:
                return "".join(out)
            if c == "`":
                c = self.text[self.at:self.at + 1]
                self.at += 1
                out.append(" " if c == "\n" else c if c.isalnum() or not c else "\\" + c)
                start, in_word = start and c == "\n", c != "\n"
            elif c == "#" and not in_word:
                ends = self.text.find("\n", self.at)
                self.at = ends if ends >= 0 else len(self.text)
            elif c == "<" and self.text.startswith("#", self.at):
                ends = self.text.find("#>", self.at)
                if ends < 0:
                    raise Unread
                self.at, in_word = ends + 2, False
                out.append(" ")
            elif c in PS_SINGLE:
                m = PS_LITERAL.match(self.text, self.at)
                if not m:
                    raise Unread
                self.at, start, in_word = m.end(), False, True
                out.append("'" + re.sub(f"[{PS_SINGLE}]{{2}}", '"', m.group(1)) + "'")
            elif c in PS_DOUBLE:
                out.append('"' + self.expanded(True) + '"')
                start, in_word = False, True
            elif c == "(":
                out.append("(" + self.code(")") + ")")
                start, in_word = False, False
            elif c == ")":
                raise Unread
            elif c in "{};\n|&":
                out.append(";{;" if c == "{" else ";" if c == "}" else c)   # `{`: what follows may not run
                start, in_word = True, False
            else:
                out.append(c)
                start, in_word = start and c.isspace(), not c.isspace()
        if end:
            raise Unread
        return "".join(out)

    def expanded(self, quoted: bool) -> str:
        """Text whose `$(…)` run, as it stands between double quotes: up to its closing quote, or all when not `quoted`."""
        out = []
        while self.at < len(self.text):
            c = self.text[self.at]
            self.at += 1
            if c == "`":
                c = self.text[self.at:self.at + 1]
                self.at += 1
                out.append(" " if c in ("n", "r", "t", "\n") else "\\" + c if c in ('"', "$", "`") else c)
            elif quoted and c in PS_DOUBLE:
                if self.text[self.at:self.at + 1] not in tuple(PS_DOUBLE):
                    return "".join(out)
                self.at += 1
                out.append('\\"')
            elif c == "$" and self.text.startswith("(", self.at):
                self.at += 1
                out.append("$(" + self.code(")") + ")")
            elif c == "$" and self.text.startswith("{", self.at):
                m = PS_BRACED.match(self.text, self.at - 1)
                if not m:
                    raise Unread
                self.at = m.end()
                out.append("$_")
            else:
                out.append('\\"' if c == '"' else c)
        if quoted:
            raise Unread
        return "".join(out)

    def here(self, literal: bool) -> str:
        """A here-string whose first line was read, as quoted text."""
        ends = PS_HERE_ENDS[literal].search(self.text, self.at)
        if not ends:
            raise Unread
        body, self.at = self.text[self.at:ends.start()], ends.end()
        return "'" + body.replace("'", '"') + "'" if literal else '"' + PowerShellReader(body).expanded(False) + '"'


def hook_command(payload: dict) -> str:
    """The command a call runs, as the readers here take it: Bash's unchanged, PowerShell's in a POSIX shell's words."""
    command = (payload.get("tool_input") or {}).get("command")
    if not isinstance(command, str):
        return ""
    if payload.get("tool_name") != "PowerShell":
        return command
    try:
        return PowerShellReader(command).code()
    except (Unread, RecursionError):
        return command.replace("\\", "/")


def blanked(text: str) -> str:
    """Quoted text that is not run, in its place: its line ends stay."""
    return "'…" + "\n" * text.count("\n") + "'"


def runs_text(ran: str) -> bool:
    """Whether a command holds a program that runs the text it is given, `git rebase -x` with them."""
    if RUNS_TEXT.search(ran):
        return True
    for part in re.split(r"[;&|\n]", ran.replace("\\\n", " ")):
        words = part.split()
        if "rebase" in words and any(REBASE_RUNS.match(w) for w in words[words.index("rebase") + 1:]):
            return True
    return False


def command_run(command: str) -> tuple[str, bool]:
    """(the command with what it does not run blanked, True) — text it only writes, prints or searches for.
    (the command as it is, False) when it cannot be read to its end, or gives text to a program that
    runs it: it is then judged by everything it says."""
    try:
        ran = CommandReader(command).code()
    except (Unread, RecursionError):
        return command, False
    return (command, False) if runs_text(ran) else (ran, True)


# git's `-C <folder>` and `-c <setting>`, the value quoted or not; read once, so many of them cost no retries.
GIT_OPTIONS = r"""(?:-[cC]\s+(?=(?P<value>(?:'[^']*'|"(?:\\.|[^"\\])*"|\\.|[^\s'"\\])+|\S+))(?P=value)\s+)*"""
GIT_COMMIT = re.compile(r"(?:^|[;&|(]\s*|\s)git\s+" + GIT_OPTIONS + r"commit\b")
FOLDS = re.compile(r"\s--(?:fixup(?!=(?:amend|reword):)|amend)\b")
# A commit that takes more than what is staged: `-a`/`--all` (also in a cluster such as `-am`),
# `-i`/`--include`, `-o`/`--only`, a pathspec, or files staged by `git add` in the same command.
COMMIT_TAKES_MORE = re.compile(r"(?:^|\s)-(?:[a-zA-Z]*[aio][a-zA-Z]*|-all|-include|-only)(?=\s|$)|\s--(?:\s|$)|\bgit\s+"
                               + GIT_OPTIONS + r"add\b")


# A spry command that runs the tests: `gate` (not `--fast`), `falsify run`, `heavy`, `step <slice> --commit`,
# and `merge-ready`, which runs the gate when CI did not run and waits on CI with `--wait` — by its own
# name or its group's (`slice step`, `slice merge-ready`).
LONG_CHECK = re.compile(r"spry\.py\b(?:\s+--root\s+\S+)?\s+(?:slice\s+(?=step|merge-ready))?(gate|falsify\s+run|heavy|step|merge-ready|next)"
                        r"(?![\w-])([^;&|\n]*)")


def long_check(command: str, busy: bool = False, commits: bool = False) -> str | None:
    """The spry command in `command` that runs tests and can outlast a tool call's 10 minutes, or None.
    `busy`: the check lock has no slot free, so a `gate --fast` waits for one and can outlast it too.
    `commits`: the tree holds a step's code, so `next` commits it through the fast checks, as `step --commit` does."""
    for m in LONG_CHECK.finditer(command):
        verb, rest = m.group(1), m.group(2)
        if ((verb == "gate" and ("--fast" not in rest or busy)) or verb.startswith("falsify") or verb in ("merge-ready", "heavy")
                or (verb == "step" and "--commit" in rest) or (verb == "next" and commits)):
            return re.sub(r"\s+", " ", f"{verb}{rest}").strip()
    return None


def lock_busy(project: Project) -> str:
    """Who holds or waits for the check lock when a `gate --fast` arriving now would wait (CH-179), else
    "". The lock hands a slot to the run waiting longest that may take it, so the fast gate waits unless
    one of the slots it may take is free and wanted by no one ahead. With no green fast gate timed yet,
    or one of `long` minutes or more, it may take only the first. From the clone's run files; never fails."""
    try:
        conf = lock_config(project)
        if conf is None or os.environ.get(LOCK_ENV):
            return ""
        here = {"lock": os.path.realpath(lock_path(project))}
        rows = [r for r in live_runs(project) if same_lock(r, here)]   # a run under another lock is in no one's way
        mine = conf["slots"]
        if conf["long"] is not None and mine > 1:
            steps = [name for name, *_ in gate_steps(project, fast=True)]
            usual = step_estimates(project, steps)
            known = sum(usual.values()) if all(name in usual for name in steps) else None
            if known is None or known >= conf["long"] * 60:
                mine = 1
    except (SystemExit, OSError, ValueError):
        return ""
    now = time.time()
    waiting = [r for r in rows if r.get("waiting") and now - float(r.get("at") or 0) <= QUEUE_STALE]
    held = {int(r["slot"]) for r in rows if not r.get("waiting") and isinstance(r.get("slot"), int)}
    if any(n + 1 not in held and not any(n < may_take(w) for w in waiting) for n in range(mine)):
        return ""
    return "; ".join(f"{r.get('what', '?')} {run_who(r)}" + (" (waiting)" if r.get("waiting") else "")
                     for r in [r for r in rows if not r.get("waiting") and r.get("slot")] + waiting) or "another run"


def next_commits(project: Project, command: str) -> bool:
    """Whether a `next` in `command` would commit a step: code changed outside `spry/` on a slice's branch."""
    if not any(m.group(1) == "next" for m in LONG_CHECK.finditer(command)):
        return False
    try:
        branch = current_branch(project)
        if branch in ("", "HEAD", main_branch(project)) or not branch_slices(Names(project), branch):
            return False
        paths = step_paths(project)
        return bool(paths) and not documents_only(project, paths)
    except (SystemExit, OSError):
        return False


def hook_long_checks(project: Project, payload: dict) -> dict | None:
    """A gate, a falsify run, a step's commit or `merge-ready` run in the foreground can pass the agent's 10-minute
    limit on one call — waiting on the check lock, or on the affected tests — and the agent starts it
    again or polls. In the background, it is told when the run ends. A `gate --fast` is let through
    while the lock has a slot free; when it would wait, it goes to the background too (#91). A session
    with nobody at the keyboard (`SPRY_RUN`) is let through: it has no one to come back to, so it waits."""
    given = payload.get("tool_input") or {}
    if given.get("run_in_background") or os.environ.get(RUN_ENV):
        return None
    command, _ = command_run(hook_command(payload))
    found = long_check(command, commits=next_commits(project, command))
    busy = "" if found else (lock_busy(project) if long_check(command, busy=True) else "")
    if busy:
        return deny(f"`spry.py {long_check(command, busy=True)}` would wait for the check lock, held by {busy}, and can "
                    "pass the 10-minute limit on a tool call: run it with `run_in_background: true` — you are told "
                    "when it ends, so never poll it; `spry.py runs` shows the line. (`long_checks` left out of `hooks` turns "
                    "this off.)")
    if not found:
        return None
    return deny(f"`spry.py {found}` can run the tests and pass the 10-minute limit on a tool call: run the same "
                "command with `run_in_background: true` — you are told when it ends, so never poll it; asked how it "
                "is going, `spry.py runs` says. "
                "`gate --fast` needs no background while the check lock has a slot free. "
                "(`long_checks` left out of `hooks` turns this off.)")


# One token of a command `command_run` read: outside double quotes, then inside them.
SHELL_TOKEN = re.compile(r"""\\.|\$?'(?:(?<=\$')(?:\\.|[^'\\])*|[^']*)'|\$\(|\d*(?:<<<|<<-?|&>>?|>>|>\||[<>]&?)|\|\||&&|[^\S\n]+|[^\\'"$()<>;&|\s]+|.""", re.S)
QUOTED_TOKEN = re.compile(r'\\.|\$\(|[^\\"$]+|.', re.S)
LOOPS = {"while", "until", "for", "select"}
COMPOUND = {"if", "then", "elif", "else", "while", "until", "for", "select", "case", "do", "{", "!", "time", "function"}


class ShellFrame:
    """Where one level of a command stands: the folder it is in, and the simple command being read."""

    def __init__(self, folder: str | None):
        self.folder, self.words, self.word, self.quoted = folder, [], None, False
        self.before, self.compound, self.skip = "", False, False
        self.start, self.loops = folder, []  # where this list of commands began; the commits found before each open loop
        self.sure, self.doubt = True, False  # this `&&` chain ran only `cd`s so far; one of its `cd`s may not have run

    def add(self, text: str) -> None:
        self.word = (self.word or "") + text

    def end_word(self) -> None:
        if self.word is not None and not self.skip:
            self.words.append(self.word)
        self.skip = self.skip and self.word is None  # a redirection's file is no word of the command
        self.word = None


def folder_from(folder: str | None, to: str, links: bool = False) -> str | None:
    """Where `cd` or `-C` leads from `folder`; None when that cannot be told. `links`: `..` leaves the folder a
    link leads to, as git reads it, not the one that holds the link, as `cd` does; on Windows git reads it as `cd` does."""
    to = os.path.expanduser(to)
    if to in ("", "-") or re.search(r"[$`*]", to) or (folder is None and not os.path.isabs(to)):
        return None
    path = os.path.join(folder or "", to)
    path = os.path.realpath(path) if links and os.name != "nt" else os.path.normpath(path)
    return path if os.path.isdir(native(path)) else None


def end_command(frame: ShellFrame, after: str, found: list) -> list:
    """A simple command ends at `after`: its `git commit`s are noted, and its `cd` moves what follows. Gives its words."""
    frame.end_word()
    words, frame.words = frame.words, []
    if not words:
        if frame.before not in ("&&", "||", "|"):
            frame.before = after
        return words
    leading = [w for w in words[:next((i for i, w in enumerate(words) if w not in COMPOUND), len(words))] if w in LOOPS]
    frame.loops += [len(found)] * len(leading)
    for i, word in enumerate(words):
        if word != "git":
            continue
        moved = any(w.split("/")[-1] == "env" for w in words[:i]) and any(re.match(r"-[a-zA-Z]*C|--chdir", w) for w in words[:i])
        folder, i = None if moved else frame.folder, i + 1
        while i + 1 < len(words) and words[i] in ("-C", "-c"):
            folder, i = folder_from(folder, words[i + 1], links=True) if words[i] == "-C" else folder, i + 2
        if words[i:i + 1] == ["commit"]:
            found.append(folder)
    frame.compound = frame.compound or bool(COMPOUND & set(words))
    if frame.loops and {"cd", "chdir", "pushd", "popd"} & set(words):  # the next turn of the loop starts elsewhere
        found[frame.loops[0]:] = [None] * (len(found) - frame.loops[0])
    if words[0] == "done":
        del frame.loops[-1:]
    if words[0] == "cd":
        to = [w for w in words[1:] if not re.fullmatch(r"-L+|--", w)]  # `-P` follows links: not known
        sure = len(to) == 1 and not frame.compound and frame.before not in ("||", "|") and after not in ("|", "&")
        frame.folder = folder_from(frame.folder, to[0]) if sure else None
        frame.doubt = frame.doubt or not frame.sure
    elif {"cd", "chdir", "pushd", "popd"} & set(words):
        frame.folder = None
    else:
        frame.sure = False
    if after == "&":  # the whole list ran apart, its `cd`s with it; where one holding a compound command began is not known
        frame.folder, frame.doubt = None if frame.compound else frame.start, False
    if after not in ("&&", "|"):  # what follows runs also when this chain stopped before its `cd`
        frame.folder = None if frame.doubt else frame.folder
        frame.sure, frame.doubt = after != "||", False
    if after not in ("&&", "||", "|"):
        frame.start = frame.folder
    frame.before = after
    return words


def commit_folders(ran: str, read: bool, cwd: str) -> list[str | None]:
    """The folder each `git commit` in a command runs in, None where spry cannot tell. `ran`, `read`: what
    `command_run` gave."""
    commits = len(GIT_COMMIT.findall(ran))
    if not read or re.search(r"\bGIT_(?:DIR|WORK_TREE)\b", ran):
        return [None] * commits
    walked = shell_walk(ran, cwd)
    return walked[0] + [None] * (commits - len(walked[0])) if walked else [None] * commits


def shell_walk(ran: str, cwd: str) -> tuple[list, list] | None:
    """What stands in the text `CommandReader` gave: the folder each `git commit` runs in, None where it cannot be
    told, and the words of each simple command, in the order they end. None when the text does not end."""
    frames, found, commands, at = [ShellFrame(cwd)], [], [], 0
    while at < len(ran):
        frame = frames[-1]
        token = (QUOTED_TOKEN if frame.quoted else SHELL_TOKEN).match(ran, at).group(0)
        at += len(token)
        if token == "$(" or token == "(" and not frame.quoted:
            frame.add("$")
            frames.append(ShellFrame(frame.folder))
        elif token == '"':
            frame.quoted = not frame.quoted
            frame.add("")
        elif frame.quoted:
            frame.add(token[1:] if token[0] == "\\" and token[1:] in ("$", "`", '"', "\\") else token)
        elif token == ")":
            commands.append(end_command(frame, token, found))
            frames.pop()
            if not frames:
                return None
        elif token in (";", "\n", "&", "&&", "|", "||"):
            commands.append(end_command(frame, token, found))
        elif token.isspace() or token == "\\\n":
            frame.end_word()
        elif re.match(r"\d*[<>]|&>", token):
            frame.end_word()
            frame.skip = True
        else:
            frame.add(token[1:] if token[0] == "\\" else token.lstrip("$")[1:-1] if token[-1] == "'" else token)
    commands.append(end_command(frames[0], "", found))
    return None if len(frames) > 1 or frames[0].quoted else (found, commands)


def checkout_at(project: Project, folder: str) -> Project | None:
    """The project a commit made in `folder` lands in: this one, the same one in another worktree, or None —
    another repository, no repository, or a checkout without spry."""
    asked = ("rev-parse", "--path-format=absolute", "--show-toplevel", "--git-common-dir")
    here, there = git(project.root, *asked), git(folder, *asked)
    if here.returncode != 0:
        return project
    if there.returncode != 0:
        return None
    (top, clone), (its_top, its_clone) = here.stdout.splitlines()[-2:], there.stdout.splitlines()[-2:]
    if its_top == top:
        return project
    root = os.path.normpath(os.path.join(its_top, os.path.relpath(os.path.realpath(project.root), os.path.realpath(top))))
    if its_clone != clone or not os.path.isfile(native(os.path.join(root, "spry", "spry.config.json"))):
        return None
    return Project(root, load=False)


def hook_step_commit(project: Project, payload: dict) -> dict | None:
    """On a slice built in steps, code is committed by `spry.py slice step --commit`, so each step is one
    commit that passed the fast checks and carries its trailer. A fixup, an amend and a commit of
    documents alone go through. Each commit is judged by the checkout it lands in, and another repository's is
    left alone; one whose folder cannot be told is judged as made here."""
    command, read_whole = command_run(hook_command(payload))
    if not GIT_COMMIT.search(command) or FOLDS.search(command):
        return None
    cwd = str(payload.get("cwd") or project.root)
    seen = set()
    for folder in dict.fromkeys(commit_folders(command, read_whole, cwd)):
        lands = project if folder is None else checkout_at(project, folder)
        if lands and lands.root not in seen:
            seen.add(lands.root)
            refused = step_commit_refused(lands, bool(COMMIT_TAKES_MORE.search(command)))
            if refused:
                return refused
    return None


def step_commit_refused(project: Project, takes_more: bool) -> dict | None:
    """What `step_commit` says of a commit in this checkout; `takes_more`: than what is staged."""
    branch = current_branch(project)
    if not branch or branch in ("HEAD", main_branch(project)):
        return None
    names = Names(project)  # file names only: this runs on every commit, so it never loads the plan
    named = branch_slices(names, branch)
    if len(named) != 1 or not slice_steps(names.read(named[0][1]) or ""):
        return None
    ident = named[0][0]
    if takes_more:  # unsure what it takes: everything changed, untracked included
        tracked = git(project.root, "diff", "--relative", "--name-only", "--no-renames", "HEAD", "--", ".")
        untracked = git(project.root, "ls-files", "-o", "--exclude-standard", "--", ".").stdout
    else:  # it commits what is staged, and only that
        tracked = git(project.root, "diff", "--cached", "--relative", "--name-only", "--no-renames", "--", ".")
        untracked = ""
    if tracked.returncode != 0:
        return None
    paths = sorted(set(filter(None, (tracked.stdout + "\n" + untracked).split("\n"))))
    if documents_only(project, paths):
        return None  # the work order, the close summary — or nothing to commit, which git says itself
    return deny(f"{ident} is built in steps: commit code with `python3 spry/tool/spry.py slice step {ident} --commit` "
                f"— it runs the fast checks and gives the commit its `Step:` trailer. A review fix or a test for a "
                f"survivor is `git commit --fixup=<its step's commit>` (`step {ident} --ranges` lists them).")


def hook_check_stop(project: Project, payload: dict) -> dict | None:
    """Before the agent stops with documents changed, `check` — once for each state of them."""
    if payload.get("stop_hook_active"):
        return None  # it already went back once this turn: let the person see what is left
    status = git(project.root, "status", "--porcelain", "-z", "--untracked-files=all", "--", "spry", "AGENTS.md")
    if status.returncode != 0:
        return None
    main = main_branch(project)
    fork = git(project.root, "merge-base", f"origin/{main}", "HEAD").stdout.strip() or \
        git(project.root, "merge-base", main, "HEAD").stdout.strip()
    branch = git(project.root, "diff", "--name-only", f"{fork}..HEAD", "--", "spry", "AGENTS.md").stdout if fork else ""
    if not status.stdout.strip() and not branch.strip():
        return None
    top = git(project.root, "rev-parse", "--show-toplevel").stdout.strip() or project.root
    seen = [git(project.root, "rev-parse", "HEAD").stdout.strip(), status.stdout]
    entries = status.stdout.split("\0")
    for i, entry in enumerate(entries):
        if len(entry) < 4 or (i and entries[i - 1][:1] in ("R", "C")):
            continue  # the old name of a rename or copy
        path = os.path.join(top, entry[3:])
        if os.path.isfile(native(path)):
            info = os.stat(native(path))
            seen.append(f"{entry[3:]}:{info.st_size}:{info.st_mtime_ns}")
    mark = hashlib.sha1("\n".join(seen).encode()).hexdigest()
    stamp = os.path.join(project.root, ".spry", "hooks", "check-stop")
    if os.path.isfile(native(stamp)) and read(stamp).strip() == mark:
        return None
    errors = [p for p in check(Project(project.root)) if p.level == "error"]
    os.makedirs(native(os.path.dirname(stamp)), exist_ok=True)
    write(stamp, mark + "\n")  # failing too: the agent goes back once for this state, not at every turn
    if not errors:
        return None
    return {"decision": "block", "reason": f"spry check: {len(errors)} error{'s' if len(errors) != 1 else ''} in the "
                                           f"documents — fix them before you finish, or say why they stay:\n" +
                                           "\n".join(str(p) for p in errors[:15])}


AGENT_HOOK_RUN = {"session": hook_session, "link_fields": hook_link_fields, "cited_criteria": hook_cited_criteria,
                  "check_edit": hook_check_edit, "merge": hook_merge, "check_stop": hook_check_stop,
                  "step_commit": hook_step_commit, "session_end": hook_session_end, "long_checks": hook_long_checks}


def hooks_off() -> bool:
    return os.environ.get("SPRY_HOOKS", "").lower() in ("off", "0", "false", "no")


def hooks_silent(project: Project) -> str:
    """Windows: what to say when Claude Code has no Git Bash to start the hooks with, so none runs; else ""."""
    if not WINDOWS or hooks_off() or not hooks_on(project.config):
        return ""
    if os.path.isfile(os.environ.get("CLAUDE_CODE_GIT_BASH_PATH", "").strip().strip('"')) or git_bash():
        return ""
    return ("! spry's hooks do not run on this computer, so nothing looks at a merge, a commit or a long check first: "
            "they need Git for Windows, and it was not found — install it from https://git-scm.com/download/win, or "
            "name its bash.exe in CLAUDE_CODE_GIT_BASH_PATH")


def tell_hooks_silent(project: Project) -> None:
    """On stderr: what `next` prints is read by the agent as its orders."""
    said = hooks_silent(project)
    if said:
        print(said, file=sys.stderr)


def agent_hook(name: str, stdin: str, root: str | None = None) -> tuple:
    """(exit code, JSON to print or None) for one hook call. The project's own copy of the tool runs
    it when that copy is another version or carries local patches, so a hook follows the rules the
    project took."""
    if hooks_off():
        return 0, None
    try:
        payload = json.loads(stdin or "{}")
    except ValueError:
        return 0, None
    start = payload.get("cwd") or os.getcwd()
    root = root or find_root(start)
    if not root:
        trial = find_trial(start) if name == "session" else None
        try:
            return 0, trial_session(trial[0]) if trial else None
        except (OSError, SystemExit) as e:
            print(f"spry hook {name}: {e}", file=sys.stderr)
            return 0, None
    try:
        config = json.loads(read(os.path.join(root, "spry", "spry.config.json")))
    except (OSError, ValueError):
        return 0, None
    own = os.path.join(root, "spry", "tool", "spry.py")
    other = os.path.isfile(native(own)) and os.path.realpath(own) != os.path.realpath(__file__)
    given = config.get("hooks") if isinstance(config, dict) else None
    # a project not updated yet may hold the object of booleans, which its own tool still reads
    old_form = other and isinstance(given, dict) and vendored_version(own) != version_tuple(VERSION)
    if not (given.get(name) is True if old_form else name in hooks_on(config)):
        return 0, None
    if other:
        version = vendored_version(own)
        if version != version_tuple(VERSION) or vendored_patches(own):
            if version is None or version < HOOKS_SINCE:
                return 0, None
            done = subprocess.run([sys.executable, own, "agent-hook", name], input=stdin.encode("utf-8"),
                                  capture_output=True, cwd=root)
            out = done.stdout.decode("utf-8", "replace").strip()
            return 0, (json.loads(out) if out.startswith("{") else None)
    try:
        return 0, AGENT_HOOK_RUN[name](Project(root, load=False, config=config), payload)
    except (Exception, SystemExit) as e:  # noqa: BLE001 — a hook's own failure lets the call through
        print(f"spry hook {name}: {e}", file=sys.stderr)
        return 0, None


def find_root(start: str):
    here = os.path.abspath(start)
    while True:
        if os.path.isfile(native(os.path.join(here, "spry", "spry.config.json"))):
            return here
        parent = os.path.dirname(here)
        if parent == here:
            return None
        here = parent


# ---------------------------------------------------------------- commands

def args_agent_hook(p):
    p.add_argument("name", choices=AGENT_HOOKS)


def cmd_agent_hook(project, args) -> int:
    # Bytes in, ASCII out: Windows' console code page would garble both.
    code, reply = agent_hook(args.name, sys.stdin.buffer.read().decode("utf-8", "replace"), args.root)
    if reply:
        print(json.dumps(reply))
    return code


command("agent-hook", "for Claude Code's hooks: one hook call, its payload on stdin (hooks/hooks.json)",
        args_agent_hook, cmd_agent_hook, needs="none")
