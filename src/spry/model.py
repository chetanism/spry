# ---------------------------------------------------------------- model

# Kinds whose IDs live in file names under spry/knowledge/<folder>/, not in the plan (CH-204).
FILED_IDS = {"decision": "decisions", "pattern": "patterns"}

@dataclass
class Problem:
    path: str
    line: int
    message: str
    level: str = "error"

    def __str__(self):
        return f"{self.path}:{self.line}: {self.level}: {self.message}"


@dataclass(eq=False)
class Item:
    type: str
    id: str
    num: int
    doc: str                     # absolute path of README.md, or of the slice file
    folder: str | None           # absolute folder, None for a slice
    fm: dict
    text: str
    body_start: int
    parent: "Item | None" = None
    container: str | None = None
    children: list = field(default_factory=list)
    acs: dict = field(default_factory=dict)       # story: "AC-1" → {"dropped": bool, "line": int}

    @property
    def title(self) -> str:
        return self.fm.get("title", "")

    @property
    def state(self) -> str:
        return self.fm.get("state", "")

    @property
    def label(self) -> str:
        return f"{self.id} {self.title}".strip()

    def kids(self, kind: str):
        return [c for c in self.children if c.type == kind]

    def ancestors(self):
        node, out = self.parent, []
        while node:
            out.append(node)
            node = node.parent
        return out


TS_ID = re.compile(r"^TS-(\d+)-(\d+)\b")                      # `### TS-1-2 · …`: scenario 2 of S-1
COVERS_REF = re.compile(r"(?:\b([A-Z]+-\d+)/)?\b(AC-\d+)\b")       # `AC-1`, or another story's `S-2/AC-2`
SCENARIO_META = re.compile(r"\*\*(Covers|Type|Where|Ready)\*\*\s*([^·]*)")


def checks_scenarios(text: str, story_id: str) -> list:
    """Each scenario of a story's checks.md, in order. A scenario is a heading that starts with its ID
    (`### TS-1-2 · …`) or, before IDs, with its criteria (`### AC-1, AC-3 · …`), or one with a
    `**Covers**` line — anywhere but under `## Check log` and `## Runs under writ`. Covers names its
    criteria, another story's as `S-2/AC-2`; `covers` holds (story, AC), the story `""` for this one.
    `key` is what a check-log row runs: the ID, else the name. `text` is what a reader checks: the name
    and the body, without the heading's form or Covers, so giving IDs changes no scenario's text."""
    lines, heads, out = text.split("\n"), sections(text), []
    skip = [(at, end) for _l, title, at, end in heads if title.lower() in ("check log", "runs under writ")]
    fixed = [at for _l, title, at, _e in heads if TS_ID.match(title) or SCENARIO_ACS.match(title)]
    for _level, title, at, end in heads:
        if any(s <= at < e for s, e in skip):
            continue
        ts, legacy = TS_ID.match(title), SCENARIO_ACS.match(title)
        # a scenario runs to the next scenario heading; a heading that is one only by its Covers line,
        # to the next heading of any kind — so `## Scenarios` never takes a Covers line below it
        end = min([end] + [h[2] for h in heads if h[2] > at and (h[2] in fixed or not (ts or legacy))])
        meta, meta_line, fence = {}, None, False
        for i in range(at + 1, end):
            if FENCE.match(lines[i]):
                fence = not fence
            if fence or FENCE.match(lines[i]):
                continue
            for key, value in SCENARIO_META.findall(lines[i]):
                meta.setdefault(key, (value.strip(), i))
                meta_line = i if meta_line is None else meta_line
        if not (ts or legacy or "Covers" in meta):
            continue
        name = (title[(ts or legacy).end():] if ts or legacy else title).strip(" ·-—")
        covers = [("", ac) for ac in re.findall(r"AC-\d+", legacy.group(1))] if legacy and not ts else []
        for story, ac in COVERS_REF.findall(meta.get("Covers", ("", 0))[0]):
            ref = ("" if story in ("", story_id) else story, ac)
            if ref not in covers:
                covers.append(ref)
        ready = meta.get("Ready", ("yes", 0))[0]
        out.append({"id": ts.group(0) if ts else "", "name": name, "title": title, "covers": covers,
                    "key": ts.group(0) if ts else "name:" + scenario_key(name),
                    "type": meta.get("Type", ("", 0))[0], "where": meta.get("Where", ("", 0))[0],
                    "ready": ready.lower().startswith("yes"),
                    "waits": ready[2:].strip(" —-–:,") if ready.lower().startswith("no") else "",
                    "line": at + 1, "start": at, "end": end, "meta_line": meta_line,
                    "covers_line": meta["Covers"][1] if "Covers" in meta else None})
    for n, sc in enumerate(out):
        sc["stop"] = min(out[n + 1]["start"] if n + 1 < len(out) else len(lines), sc.pop("end"))
        body = [re.sub(r"\*\*Covers\*\*\s*[^·]*·?\s*", "", line).rstrip() for line in lines[sc["start"] + 1:sc["stop"]]]
        sc["text"] = "\n".join([sc["name"]] + body).strip()
    return out


def check_log_rows(text: str):
    """(line index, {column: cell}) for each dated row of `## Check log`, its columns read from the
    header row: `Date | AC | Scenario | Build | By | Result | Notes`, the AC and Scenario columns
    each optional. A log with no header reads as `Date | AC | Build | By | Result | Notes`."""
    cols = ["date", "ac", "build", "by", "result", "notes"]
    for i, cells in table_rows(section_lines(text, "Check log") or []):
        if cells and cells[0].lower() == "date":
            cols = [c.lower() for c in cells]
            continue
        if "result" in cols and cells and DATE.match(cells[0]) and len(cells) > cols.index("result"):
            yield i, {c: (cells[n] if n < len(cells) else "") for n, c in enumerate(cols)}


def find_scenario(scenarios: list, named: str, ac: str = "") -> list:
    """The scenarios a check-log row names, by ID or by name (case and spacing do not matter) —
    only those covering `ac` of their own story when the row names one."""
    want = named.strip().upper() if TS_ID.match(named.strip().upper()) else None
    found = [sc for sc in scenarios if (sc["id"] == want if want else scenario_key(sc["name"]) == scenario_key(named))]
    return [sc for sc in found if ("", ac) in sc["covers"]] if ac else found


class Project:
    def __init__(self, root: str, load: bool = True, config: dict | None = None):
        """`load=False` reads the config alone — or takes `config`, read from another commit — for
        `new`, `claim` and `release`, which open only the files they write (`Names`)."""
        self.root = os.path.abspath(root)
        self.spry = os.path.join(self.root, "spry")
        self.plan_dir = os.path.join(self.spry, "plan")
        self.problems: list[Problem] = []
        config_path = os.path.join(self.spry, "spry.config.json")
        try:
            self.config = config if config is not None else json.loads(read(config_path))
        except FileNotFoundError:
            raise SystemExit(f"no spry/spry.config.json under {self.root}")
        except json.JSONDecodeError as e:
            raise SystemExit(f"spry/spry.config.json is not valid JSON: {e}")
        self.ids = {**DEFAULT_IDS, **self.config.get("ids", {})}
        if "pattern" not in (self.config.get("ids") or {}) and \
                self.ids["pattern"] in {v for k, v in self.ids.items() if k != "pattern"}:
            self.ids["pattern"] = "PAT"   # CH-204: a project already on `P` keeps it; patterns step aside
        self.levels = self.config.get("levels") or DEFAULT_LEVELS
        self.type_of_prefix = {v: k for k, v in self.ids.items()}
        self.item_dir = re.compile(r"^([A-Z]+)-(\d+)(?:-[a-z0-9][a-z0-9-]*)?$")
        self.slice_file = re.compile(r"^" + re.escape(self.ids["slice"]) + r"-(\d+)(?:-[a-z0-9][a-z0-9-]*)?\.md$")
        self.sidecar_file = re.compile(r"^(" + re.escape(self.ids["slice"]) + r"-\d+)\.falsify\.md$")
        self.sidecars: list = []   # CH-198: (path, slice ID) of each `SL-<n>.falsify.md`
        self.items: dict[str, Item] = {}
        self.top: list[Item] = []
        self.decisions: dict[str, str] = {}
        self.patterns: dict[str, str] = {}   # CH-204: P-n → its file
        self._memo: dict = {}
        self.scenarios: dict = {}   # story ID → [scenario in its checks.md], for the QA page
        self.runs: dict = {}        # story ID → [check-log row]
        if not load:
            self.tests, self.manual = {}, {}
            return
        self._load_plan()
        for path, ident in self.sidecars:
            owner = self.items.get(ident)
            if owner is None or os.path.dirname(owner.doc) != os.path.dirname(path):
                self.problem(path, 0, f"a Falsify table with no {ident} beside it — move it to its slice's folder")
        self._load_decisions()
        self.tests = self._scan_tests()
        self.manual = self._load_checks()

    # -- paths

    def rel(self, path: str) -> str:
        return os.path.relpath(path, self.root).replace(os.sep, "/")

    def problem(self, path: str, line: int, message: str, level: str = "error"):
        self.problems.append(Problem(self.rel(path), line, message, level))

    def readable(self, path: str) -> str | None:
        """The file's text, or None and a problem named once: one file the system refuses must not
        stop every command."""
        try:
            return read(path)
        except OSError as e:
            message = f"cannot be read: {e.strerror or e}"
            if Problem(self.rel(path), 0, message) not in self.problems:
                self.problem(path, 0, message)
            return None

    def of_type(self, kind: str):
        return [i for i in self.items.values() if i.type == kind]

    # -- loading

    def _load_plan(self):
        if not os.path.isdir(native(self.plan_dir)):
            self.problem(self.spry, 0, "no spry/plan/ folder")
            return
        self._walk(self.plan_dir, None)

    def _walk(self, folder: str, parent: Item | None):
        for name in sorted(os.listdir(native(folder)), key=natural_key):
            path = os.path.join(folder, name)
            if name.startswith(".") or name in ("__pycache__",):
                continue
            if os.path.isdir(native(path)):
                if name in CONTAINERS and parent is not None:
                    for sub in sorted(os.listdir(native(path)), key=natural_key):
                        sub_path = os.path.join(path, sub)
                        if sub.startswith("."):
                            continue
                        if os.path.isdir(native(sub_path)):
                            self._add_folder(sub_path, parent, name)
                        else:
                            self.problem(sub_path, 0, f"only {CONTAINERS[name]} folders belong in {name}/")
                    continue
                self._add_folder(path, parent, None)
            elif name == "README.md":
                continue
            elif name == "checks.md" and parent is not None and parent.type == "story":
                continue
            elif self.slice_file.match(name):
                self._add_slice(path, parent)
            elif self.sidecar_file.match(name):
                self.sidecars.append((path, self.sidecar_file.match(name).group(1)))
            else:
                self.problem(path, 0, "not part of the plan — expected an item folder, a slice, README.md or checks.md")

    def _make(self, kind: str, ident: str, num: int, doc: str, folder: str | None,
              parent: Item | None, container: str | None):
        text = self.readable(doc)
        if text is None:
            return None
        fm, body_start, errors = parse_front_matter(text)
        for line, message in errors:
            self.problem(doc, line, message)
        item = Item(kind, ident, num, doc, folder, fm or {}, text, body_start, parent, container)
        if ident in self.items:
            self.problem(doc, 1, f"{ident} is also {self.rel(self.items[ident].doc)} — rename the newer one (`next {kind}`)")
        else:
            self.items[ident] = item
        if fm is not None:
            if fm.get("id") != ident:
                self.problem(doc, 2, f"front-matter id `{fm.get('id', '')}` does not match the name `{ident}`")
            for key in ("title", "state"):
                if not fm.get(key):
                    self.problem(doc, 1, f"front-matter has no `{key}`")
            states = SLICE_STATES if kind == "slice" else PLAN_STATES
            if fm.get("state") and fm["state"] not in states:
                self.problem(doc, 1, f"state `{fm['state']}` is not one of {', '.join(sorted(states))}")
        if parent is None:
            self.top.append(item)
        else:
            parent.children.append(item)
        return item

    def _add_folder(self, path: str, parent: Item | None, container: str | None):
        m = self.item_dir.match(os.path.basename(path))
        kind = self.type_of_prefix.get(m.group(1)) if m else None
        if not m or kind in (None, "slice", *FILED_IDS):
            self.problem(path, 0, "folder name is not `<PREFIX>-<n>-<slug>` for a plan item")
            return
        readme = os.path.join(path, "README.md")
        if not os.path.isfile(native(readme)):
            self.problem(path, 0, f"{m.group(1)}-{m.group(2)} has no README.md")
            return
        if not self._placed_well(kind, parent, container):
            where = f"{parent.type} {parent.id}" if parent else "the top of the plan"
            self.problem(readme, 1, f"a {kind} cannot sit under {where}" + (f"/{container}" if container else ""))
        item = self._make(kind, f"{m.group(1)}-{m.group(2)}", int(m.group(2)), readme, path, parent, container)
        if item is None:
            return
        if kind == "story":
            item.acs = self._acceptance_criteria(item)
        self._walk(path, item)

    def _add_slice(self, path: str, parent: Item | None):
        m = self.slice_file.match(os.path.basename(path))
        if parent is None or parent.type not in ("story", "task", "bug"):
            self.problem(path, 1, "a slice must sit in a story, task or bug folder")
        item = self._make("slice", f"{self.ids['slice']}-{m.group(1)}", int(m.group(1)), path, None, parent, None)
        if item and "covers" in item.fm and not isinstance(item.fm["covers"], list):
            self.problem(path, 1, "`covers` must be a list: `covers: [AC-1]`")

    def _placed_well(self, kind: str, parent: Item | None, container: str | None) -> bool:
        if container:
            if CONTAINERS[container] != kind or parent is None:
                return False
            if kind == "task":
                return parent.type in self.levels[:-1]
            return parent.type in self.levels[-2:]
        if kind in ("task", "bug"):
            return False
        if parent is None:
            return kind == self.levels[0]
        if parent.type not in self.levels:
            return False
        at = self.levels.index(parent.type)
        return at + 1 < len(self.levels) and self.levels[at + 1] == kind

    def _acceptance_criteria(self, story: Item):
        found = {}
        lines = section_lines(story.text, "Acceptance criteria") or []
        for i, cells in table_rows(lines):
            m = re.fullmatch(r"(~~)?(AC-\d+)(~~)?", cells[0]) if cells else None
            if m:
                if m.group(2) in found:
                    self.problem(story.doc, i + 1, f"{m.group(2)} appears twice")
                found[m.group(2)] = {"dropped": bool(m.group(1)), "line": i + 1}
        return found

    def filed(self, kind: str) -> dict:
        """{ID: file} of a kind whose IDs are file names (FILED_IDS)."""
        return self.decisions if kind == "decision" else self.patterns

    def _load_decisions(self):
        for kind, sub in FILED_IDS.items():
            folder, found = os.path.join(self.spry, "knowledge", sub), self.filed(kind)
            if not os.path.isdir(native(folder)):
                continue
            prefix = self.ids[kind]
            for name in sorted(os.listdir(native(folder)), key=natural_key):
                m = re.match(r"^(" + re.escape(prefix) + r"-\d+)\b", name)
                if m and name.endswith(".md"):
                    if m.group(1) in found:
                        self.problem(os.path.join(folder, name), 1, f"{m.group(1)} is used twice")
                    found[m.group(1)] = os.path.join(folder, name)

    def _test_globs(self):
        patterns = self.config.get("tests", {}).get("match") or DEFAULT_TEST_MATCH
        real = [g for g in patterns if not re.search(r"<[^>]*>", g)]
        if len(real) < len(patterns) and not getattr(self, "_warned_match", False):
            self._warned_match = True
            self.problem(os.path.join(self.spry, "spry.config.json"), 0,
                         "tests.match is still the template's placeholder — using the defaults until it is set")
        return [glob_regex(g) for g in (real or DEFAULT_TEST_MATCH)]

    def _scan_tests(self):
        """{"S-1/AC-1": [(rel path, line, test name)]} from every test file outside spry/.

        Only a citation inside a string — a test's title, a docstring, a parametrize id — counts.
        One in a comment or in code is listed in `self.unproving`, so `check` can say why.
        A bug's or a task's ID in a test's name (`B-4 …`, `T-7 …`) goes to `self.item_tests`, the same
        way: neither has criteria, so falsify of its slice expects the bug or the task itself."""
        story = re.escape(self.ids["story"])
        ref = re.compile(r"(?<![A-Za-z0-9])(" + story + r"-\d+)/(AC-\d+)(?!\d)")
        marks = tuple(self.ids[k] + "-" for k in ("bug", "task"))
        # not inside another word, a path or a file name: `SUB-2`, `fixtures/B-4.json`, `B-7.json`
        bug = re.compile(r"(?<![A-Za-z0-9_/-])((?:" + "|".join(re.escape(self.ids[k]) for k in ("bug", "task"))
                         + r")-\d+)(?!\d|\.\w|/\w+\.)")
        globs, found = self._test_globs(), {}
        self.unproving, self.item_tests, self.item_unproving = [], {}, []
        for dirpath, dirnames, filenames in walk_dir(self.root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
            if os.path.abspath(dirpath) == self.root and "spry" in dirnames:
                dirnames.remove("spry")
            for name in filenames:
                path = os.path.join(dirpath, name)
                rel = self.rel(path)
                if not any(g.match(rel) for g in globs):
                    continue
                try:
                    if os.path.getsize(native(path)) > 2_000_000:
                        continue
                    text = read(path)
                except (UnicodeDecodeError, OSError):
                    continue
                triple = None
                for n, line in enumerate(text.split("\n"), 1):
                    hits = list(ref.finditer(line)) if "/AC-" in line else []
                    bugs = list(bug.finditer(line)) if any(m in line for m in marks) else []
                    if not hits and not bugs and '""' not in line and "''" not in line:
                        continue  # no citation, and no triple quote to open or close: nothing to track
                    spans, triple_after = string_spans(line, triple)
                    if bugs and not NOT_RUN.search(line):
                        comment = COMMENT_LINE.match(line) and triple is None
                        for m in bugs:
                            span = None if comment else next((s for s in spans if s[0] <= m.start() < s[1]), None)
                            if span is None:
                                self.item_unproving.append((rel, n, m.group(1)))
                            else:
                                self.item_tests.setdefault(m.group(1), []).append(
                                    (rel, n, line[span[0]:span[1]].strip()))
                    if hits and not NOT_RUN.search(line):
                        comment = COMMENT_LINE.match(line) and triple is None
                        for m in hits:
                            span = None if comment else next(
                                (s for s in spans if s[0] <= m.start() < s[1]), None)
                            key = f"{m.group(1)}/{m.group(2)}"
                            if span is None:
                                self.unproving.append((rel, n, key))
                            else:
                                found.setdefault(key, []).append((rel, n, line[span[0]:span[1]].strip()))
                    triple = triple_after
        # a folder is walked in the file system's order, which differs between machines; `index` writes
        # these lists into READMEs, so they are sorted here or a clean tree is rewritten on another machine
        for tests in (*found.values(), *self.item_tests.values()):
            tests.sort(key=lambda t: (t[0], t[1]))
        self.unproving.sort(key=lambda t: (t[0], t[1]))
        self.item_unproving.sort(key=lambda t: (t[0], t[1]))
        return found

    def _load_checks(self) -> dict:
        """{story ID: {"AC-1": (date, build, by, result, line, checks.md path)}} — the row that decides
        each criterion. Every story's checks.md is read first, since a scenario may cover another
        story's criterion (`S-2/AC-2`) and its runs count there too. A run is kept per scenario, a row
        naming none being a run of the whole criterion: `fail` while the latest run of any scenario
        failed, and that row; else the latest row. Fills `self.scenarios` and `self.runs`, filed under
        each story they cover, for the QA page."""
        stories = self.of_type("story")
        for story in stories:
            self.scenarios[story.id], self.runs[story.id] = [], []
        for story in stories:
            self._read_checks(story)
        manual = {}
        for story in stories:
            decided = manual[story.id] = {}
            for ac in dict.fromkeys(r["ac"] for r in self.runs[story.id]):
                rows = sorted((r for r in self.runs[story.id] if r["ac"] == ac), key=lambda r: (r["date"], r["path"], r["line"]))
                latest = {}
                for r in rows:
                    if not r["key"]:
                        latest = {}
                    latest[r["key"]] = r
                failed = [r for r in latest.values() if r["result"] == "fail"]
                r = max(failed, key=lambda r: (r["date"], r["path"], r["line"])) if failed else rows[-1]
                decided[ac] = (r["date"], r["build"], r["by"], "fail" if failed else r["result"], r["line"], r["path"])
        return manual

    def _read_checks(self, story: Item) -> None:
        """One story's checks.md: its scenarios, checked — an ID of this story and unique, criteria
        that exist — and its check-log rows, each filed under every criterion it runs."""
        path = os.path.join(story.folder, "checks.md")
        if not os.path.isfile(native(path)):
            return
        text = read(path)
        scenarios, number, seen = checks_scenarios(text, story.id), story.id.split("-", 1)[-1], {}
        for sc in scenarios:
            if sc["id"]:
                if sc["id"].split("-")[1] != number:
                    self.problem(path, sc["line"], f"{sc['id']} is not an ID of {story.id}'s scenarios — they are TS-{number}-<n>")
                if sc["id"] in seen:
                    self.problem(path, sc["line"], f"{sc['id']} is already the scenario at line {seen[sc['id']]}")
                seen.setdefault(sc["id"], sc["line"])
            if not sc["covers"]:
                self.problem(path, sc["line"], f"scenario `{sc['title']}` covers no criterion — add `**Covers** AC-n`")
            filed = {story.id: []}   # a scenario is listed in its own story even when it covers only another's
            for other, ac in sc["covers"]:
                target = self.items.get(other) if other else story
                if target is None or target.type != "story":
                    self.problem(path, sc["line"], f"scenario covers {other}/{ac}, and {other} is not a story")
                elif ac not in target.acs:
                    self.problem(path, sc["line"], f"scenario for {ac}, which {target.id} does not have"
                                 if target is story else f"scenario covers {other}/{ac}, which {other} does not have")
                else:
                    filed.setdefault(target.id, []).append(ac)
            for target_id, acs in filed.items():
                self.scenarios[target_id].append({**sc, "acs": acs, "home": story})
        for i, row in check_log_rows(text):
            ac, named = row.get("ac", ""), row.get("scenario", "")
            if "ac" in row and ac and not re.fullmatch(r"AC-\d+", ac):
                self.problem(path, i + 1, f"check log row names `{ac}`, not an AC")
                continue
            if not ac and re.fullmatch(r"AC-\d+", named):
                ac, named = named, ""   # a log with no AC column runs a whole criterion by naming it
            if ac and ac not in story.acs:
                self.problem(path, i + 1, f"{story.id} has no {ac}")
            if row["result"].lower() not in ("pass", "fail"):
                self.problem(path, i + 1, f"result `{row['result']}` is not pass or fail")
            found = find_scenario(scenarios, named, ac) if named else []
            if named and not found:
                self.problem(path, i + 1, f"check log row names scenario `{named}`, and no scenario for {ac} has that name"
                             if ac else f"check log row names scenario `{named}`, and no scenario has that ID or name")
            elif named and not ac and len(found) > 1:
                self.problem(path, i + 1, f"check log row names `{named}`, the name of {len(found)} scenarios — name it by ID")
            if not ac and not found:
                if not named:
                    self.problem(path, i + 1, "check log row names neither a scenario nor an AC")
                continue
            # named by ID, a run counts for every criterion its scenario covers, an AC column or not;
            # by name, as before IDs: for the row's criterion
            by_id = bool(found) and found[0]["id"] == named.strip().upper()
            runs = [(story, ac)] if ac and not by_id else [
                (t, a) for o, a in found[0]["covers"] if (t := self.items.get(o) if o else story) and t.type == "story" and a in t.acs]
            key = found[0]["key"] if found else ("name:" + scenario_key(named) if named else "")
            if key.startswith("name:"):
                key = f"{story.id}:{key}"   # names are a story's own: another checks.md may use the same one
            for target, run_ac in runs:
                self.runs[target.id].append({"date": row["date"], "ac": run_ac, "scenario": named, "key": key,
                                             "build": row.get("build", ""), "by": row.get("by", ""),
                                             "result": row["result"].lower(), "notes": row.get("notes", ""),
                                             "line": i + 1, "path": path, "home": story})

    # -- derived status

    def proof(self, story: Item, ac: str):
        """(proven, description)."""
        ref = f"{story.id}/{ac}"
        tests = self.tests.get(ref, [])
        manual = self.manual.get(story.id, {}).get(ac)
        parts = [f"test `{path}`" + (f' — "{name}"' if name else "") for path, _, name in tests]
        if manual:
            date, _build, by, result, _line, path = manual
            link = os.path.relpath(path, story.folder).replace(os.sep, "/")
            parts.append(f"manual check {date} · {by} · {result} ([checks]({link}))")
        if manual and manual[3] == "fail":
            return False, " · ".join(parts)
        return bool(tests or manual), " · ".join(parts) or "not yet"

    def done(self, item: Item) -> bool:
        if item.id in self._memo:
            return self._memo[item.id]
        self._memo[item.id] = False
        if item.state in ("dropped", "draft"):
            result = False
        elif item.type == "slice":
            result = item.state == "closed"
        elif item.type == "story":
            slices = self.counted(item, "slice")
            acs = [a for a, v in item.acs.items() if not v["dropped"]]
            result = bool(slices) and all(self.done(s) for s in slices) and bool(acs) \
                and all(self.proof(item, a)[0] for a in acs)
        elif item.type in ("task", "bug") and self.absorber(item) is not None:
            result = self.done(self.absorber(item))   # CH-213: done when the task that absorbs it is
            if not result and self.listed_under(item) is None:   # on its own while a draft stands above that task
                slices = self.counted(item, "slice")
                result = bool(slices) and all(self.done(s) for s in slices)
        elif item.type in ("task", "bug"):
            slices = self.counted(item, "slice")
            result = bool(slices) and all(self.done(s) for s in slices)
        else:
            kind = self.child_level(item.type)
            kids = self.counted(item, kind) if kind else []
            result = bool(kids) and all(self.done(k) for k in kids)
        self._memo[item.id] = result
        return result

    def absorbed(self) -> dict:
        """CH-213: {absorbed item's ID: the live task whose `absorbs:` names it} — the first, in plan
        order, when two do (`check` refuses that). Only a task absorbs, and only tasks and bugs; a task
        that is a draft, dropped, or under something dropped absorbs nothing. A draft above the task does
        not stop it absorbing."""
        found = getattr(self, "_absorbed", None)
        if found is None:
            found = {}
            for item in self.items.values():
                refs = item.fm.get("absorbs")
                if item.type != "task" or not isinstance(refs, list) or gone(item) or item.state == "draft":
                    continue   # a task that will not be built absorbs nothing: the items stand alone
                for ref in refs:
                    kept = self.items.get(ref)
                    if kept is not None and kept is not item and kept.type in ("task", "bug"):
                        found.setdefault(ref, item)
            self._absorbed = found
        return found

    def absorber(self, item: Item):
        """The task that absorbs this item, or None (`absorbed`); never one it absorbs in turn."""
        task = self.absorbed().get(item.id)
        seen = {item.id}
        node = task
        while node is not None and node.id not in seen:   # a cycle absorbs nothing: `check` names it
            seen.add(node.id)
            node = self.absorbed().get(node.id)
        return None if node is not None else task

    def listed_under(self, item: Item):
        """The task an absorbed item is listed and built under; None when a draft stands above that task: it is on no
        list yet, so the item stands on its own until the task is done."""
        task = self.absorber(item)
        return None if task is None or any(a.state == "draft" for a in task.ancestors()) else task

    def child_level(self, kind: str):
        if kind in self.levels and self.levels.index(kind) + 1 < len(self.levels):
            return self.levels[self.levels.index(kind) + 1]
        return "slice" if kind in ("story", "task", "bug") else None

    def counted(self, item: Item, kind: str):
        return [c for c in item.kids(kind) if c.state != "dropped"]

    def descendants(self, item: Item, kind: str):
        out = []
        for c in item.children:
            if c.type == kind and c.state != "dropped":
                out.append(c)
            out += self.descendants(c, kind)
        return out

    def open_bugs(self, item: Item):
        return [b for b in self.descendants(item, "bug") if not self.done(b)]

    def work(self, item: Item) -> dict:
        """{kind: (done, total)} of the stories, tasks and bugs under an item, none under something
        dropped: the two figures beside its own count — stories alone, and all the work (§6)."""
        found = {"story": [], "task": [], "bug": []}

        def walk(node: Item):
            for c in node.children:
                if c.state == "dropped":
                    continue
                if c.type in found:
                    found[c.type].append(c)
                walk(c)

        walk(item)
        return {kind: (sum(map(self.done, items)), len(items)) for kind, items in found.items()}

    def work_note(self, item: Item) -> str:
        """` · stories 1 of 3 · all work 2 of 6` — only where tasks or bugs sit under the item, so
        all the work differs from the stories; the stories figure only where it is not the count."""
        if item.type in ("story", "task", "bug", "slice"):
            return ""
        work = self.work(item)
        if not (work["task"][1] or work["bug"][1]):
            return ""
        done, total = (sum(d for d, _ in work.values()), sum(t for _, t in work.values()))
        stories = f" · stories {work['story'][0]} of {work['story'][1]}" if self.child_level(item.type) != "story" else ""
        return f"{stories} · all work {done} of {total}"

    def slice_state(self, s: Item) -> str:
        pr = s.fm.get("pr", "")
        pr = f" · PR #{pr}" if isinstance(pr, str) and pr.isdigit() else ""
        return ("done" if self.done(s) else s.state) + (pr if s.state in ("open", "closed") else "")

    def progress(self, item: Item) -> str:
        if item.type == "slice":
            return self.slice_state(item)
        if item.state == "dropped":
            return "dropped"
        bugs = self.open_bugs(item)
        bug_note = f" · {len(bugs)} open bug{'s' if len(bugs) != 1 else ''}" if bugs else ""
        if item.type == "story":
            slices = self.counted(item, "slice")
            acs = [a for a, v in item.acs.items() if not v["dropped"]]
            proven = sum(1 for a in acs if self.proof(item, a)[0])
            if self.done(item):
                word = "done"
            elif item.state == "draft":
                word = "draft"
            elif slices and all(self.done(s) for s in slices):
                word = "not proven"
            elif any(s.state in ("open", "closed") for s in slices):
                word = "in progress"
            else:
                word = "not started"
            return (f"{word} · {sum(map(self.done, slices))} of {len(slices)} slices · "
                    f"{proven} of {len(acs)} criteria proven{bug_note}")
        kind = self.child_level(item.type)
        kids = self.counted(item, kind) if kind else []
        task = self.absorber(item) if item.type in ("task", "bug") else None
        if task is not None and not kids:
            return f"{'done' if self.done(item) else 'not done'} · absorbed by {task.id}{bug_note}"
        if not kids:
            return f"no {PLURAL[kind]} yet{self.work_note(item)}{bug_note}"
        if item.type in ("task", "bug") and self.done(item):
            return "done"
        return f"{sum(map(self.done, kids))} of {len(kids)} {PLURAL[kind]} done{self.work_note(item)}{bug_note}"


