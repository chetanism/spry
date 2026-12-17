# ---------------------------------------------------------------- GitHub issues: requests from outside the repository

# Anyone may ask for work in a GitHub issue; once it is agreed there, a plan item is written from it and
# names it in `issues:`. The issue then shows the stage the plan says — one `spry:` label, and a plain
# comment when the stage changes. spry never closes one: a person does, once it is tested.
ISSUE_STAGES = {
    "accepted": ("c5def5", "Taken into the plan; the details are being agreed"),
    "ready": ("1d76db", "Planned and ready to be built"),
    "in-progress": ("fbca04", "Being built"),
    "done": ("0e8a16", "Built and merged; tested before the issue is closed"),
    "declined": ("cfd3d7", "Not going ahead; the plan dropped it"),
}
ISSUE_LEAD = {
    "accepted": "**Taken into the plan.** The details are agreed next, before anything is built.",
    "ready": "**Ready to be built.** The details are agreed; it waits its turn.",
    "in-progress": "**Being built.**",
    "done": "**Built.** It is merged and reaches the test environment with the next deploy. "
            "Close this issue once it has been tested there.",
    "declined": "**Not going ahead.** The plan dropped it; the item says why. "
                "Close this issue once everyone has seen this.",
}
ISSUE_ROW = {"accepted": "being planned", "ready": "ready to be built", "in-progress": "being built",
             "done": "built", "declined": "dropped"}


def item_issues(item: Item) -> list:
    """The issue numbers a plan item names in `issues:`; anything that is not a number is left to `check`."""
    value = item.fm.get("issues")
    if item.type == "slice" or not isinstance(value, list):
        return []
    return [int(v.lstrip("#")) for v in value if v.lstrip("#").isdigit()]


def issues_problems(item: Item) -> list:
    value = item.fm["issues"]
    if item.type == "slice":
        return [(1, "a slice names no issue: put `issues:` on the story, bug or task it builds")]
    if not isinstance(value, list):
        return [(1, "`issues` must be a list of issue numbers: `issues: [42]`")]
    return [(1, f"`issues` names {v!r}, which is not an issue number") for v in value if not v.lstrip("#").isdigit()]


def item_stage(project: Project, item: Item) -> str:
    """Where one plan item stands, in the words an issue uses — derived, like everything else (§6)."""
    if gone(item):
        return "declined"
    if project.done(item):
        return "done"
    task = project.absorber(item) if item.type in ("task", "bug") else None
    slices = project.descendants(task or item, "slice")   # CH-213: an absorbed item is built by its task's slices
    if any((s.state in ("open", "closed") or held(project, s)) and not gone(s) for s in slices):
        return "in-progress"
    return "ready" if item.state == "ready" else "accepted"


def issue_stages(project: Project) -> dict:
    """{42: {"stage": "in-progress", "items": [(item, stage), …]}} for every issue a plan item names.
    Several items may name one issue: it is done when all of them are, and dropped ones do not count."""
    named = {}
    for item in project.items.values():
        for n in item_issues(item):
            named.setdefault(n, []).append(item)
    out = {}
    for n, items in sorted(named.items()):
        rows = [(i, item_stage(project, i)) for i in sorted(items, key=lambda i: natural_key(i.id))]
        live = [s for _, s in rows if s != "declined"]
        if not live:
            stage = "declined"
        elif all(s == "done" for s in live):
            stage = "done"
        elif any(s in ("in-progress", "done") for s in live):
            stage = "in-progress"
        elif all(s == "ready" for s in live):
            stage = "ready"
        else:
            stage = "accepted"
        out[n] = {"stage": stage, "items": rows}
    return out


def issue_comment(project: Project, entry: dict, repo: str | None) -> str:
    """The comment posted when an issue's stage changes: plain words, every item with its title and a link."""
    prefix, main = git_prefix(project.root), main_branch(project)
    lines = [ISSUE_LEAD[entry["stage"]], ""]
    for item, stage in entry["items"]:
        name = f"{item.id} {item.title}".strip()
        path = urllib.parse.quote(prefix + project.rel(item.doc))
        lines.append(f"- [{name}]({repo}/blob/{main}/{path}) — {ISSUE_ROW[stage]}" if repo
                     else f"- {name} — {ISSUE_ROW[stage]}")
    lines += ["", f"<sub>From spry: the label `spry:{entry['stage']}` shows where this stands. "
                  f"The plan is the record; a change asked for here is agreed with the team first.</sub>"]
    return "\n".join(lines) + "\n"


def gh_run(project: Project, *args: str, input: str | None = None) -> subprocess.CompletedProcess:
    try:
        # UTF-8 both ways, as `git` has: in a Windows code page a `→` in a body sent on stdin stops the
        # writer, and `gh … --body-file -` waits forever.
        return subprocess.run(["gh", *args], cwd=project.root, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", input=input, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(["gh", *args], 1, "", str(error))


def issue_states(project: Project, numbers: list) -> dict | None:
    """{n: {"state": "open", "title": …, "labels": [...]}} from one `gh api graphql` call per hundred numbers;
    a number the repository does not have maps to None, and None for the whole when gh cannot answer."""
    if not numbers:
        return {}
    if not shutil.which("gh"):
        return None
    found = {}
    for i in range(0, len(numbers), 100):
        fields = " ".join(f"n{n}: issue(number: {n}) {{ state title labels(first: 50) {{ nodes {{ name }} }} }}"
                          for n in numbers[i:i + 100])
        query = f"query($owner: String!, $name: String!) {{ repository(owner: $owner, name: $name) {{ {fields} }} }}"
        done = gh_run(project, "api", "graphql", "-F", "owner={owner}", "-F", "name={repo}", "-f", f"query={query}")
        try:  # a number it cannot find fails the call, with the rest of the answer still on stdout
            repo = (json.loads(done.stdout or "null") or {}).get("data", {}).get("repository")
        except (ValueError, AttributeError):
            repo = None
        if repo is None:
            return None
        for n in numbers[i:i + 100]:
            said = repo.get(f"n{n}")
            found[n] = said and {"state": str(said.get("state", "")).lower(), "title": said.get("title", ""),
                                 "labels": [x["name"] for x in (said.get("labels") or {}).get("nodes") or []]}
    return found


def issue_actions(stages: dict, current: dict) -> list:
    """What `--sync` does, worked out without touching GitHub: per open issue whose `spry:` label is not
    its stage, the label to add, the old ones to remove, and whether to comment (the stage changed).
    A closed issue is left alone — a person closed it; reopening it hands it back to spry."""
    out = []
    for n, entry in stages.items():
        said = current.get(n)
        want = f"spry:{entry['stage']}"
        if said is None:
            out.append({"n": n, "stage": entry["stage"], "skip": "no such issue in this repository"})
            continue
        if said["state"] != "open":
            continue
        have = [x for x in said["labels"] if x.startswith("spry:") and x[5:] in ISSUE_STAGES]
        if have == [want]:
            continue
        out.append({"n": n, "stage": entry["stage"], "add": want, "remove": [x for x in have if x != want],
                    "comment": want not in have, "was": ", ".join(have) or "no spry label"})
    return out


def ensure_issue_labels(project: Project) -> str | None:
    """Create the `spry:` stage labels the repository lacks. An error message, or None."""
    done = gh_run(project, "label", "list", "--limit", "500", "--json", "name")
    if done.returncode != 0:
        return done.stderr.strip() or "gh label list failed"
    have = {x["name"] for x in json.loads(done.stdout or "[]")}
    for stage, (color, description) in ISSUE_STAGES.items():
        if f"spry:{stage}" not in have:
            made = gh_run(project, "label", "create", f"spry:{stage}", "--color", color, "--description", description)
            if made.returncode != 0:
                return made.stderr.strip() or f"gh label create spry:{stage} failed"
    return None


def legacy_issues(project: Project, open_titles: dict | None = None) -> list:
    """[(slice, n)] — the issues made per slice before CH-52: each slice's own `issue:`, and an open issue
    titled `SL-<n> …` for a slice in the plan (`open_titles`, {n: title}) — a slice still on its branch
    has its `issue:` there, not here."""
    found = {int(str(s.fm["issue"]).lstrip("#")): s for s in project.of_type("slice")
             if str(s.fm.get("issue", "")).lstrip("#").isdigit()}
    for n, title in (open_titles or {}).items():
        m = re.match(re.escape(project.ids["slice"]) + r"-(\d+)\b", title)
        target = project.items.get(f"{project.ids['slice']}-{m.group(1)}") if m else None
        if target is not None and target.type == "slice":
            found.setdefault(n, target)
    return sorted(((s, n) for n, s in found.items()), key=lambda r: r[1])


def legacy_comment(item: Item) -> str:
    pr = f" Its pull request, #{item.fm['pr']}, has the details." if str(item.fm.get("pr", "")).isdigit() else ""
    state = {"closed": "is built and merged", "dropped": "was dropped"}.get(item.state, f"is {item.state or 'planned'}")
    return (f"spry no longer keeps an issue per slice; issues are now for requests, linked to the plan items they "
            f"asked for. {item.id} {item.title} {state}.{pr}\n")


def issues_command(project: Project, args) -> int:
    repo = github_url(project.root)
    if args.legacy:
        listed = gh_run(project, "issue", "list", "--state", "open", "--limit", "5000", "--json", "number,title")
        titles = {x["number"]: x["title"] for x in json.loads(listed.stdout or "[]")} if listed.returncode == 0 else {}
        rows = legacy_issues(project, titles)
        states = issue_states(project, [n for _, n in rows])
        if states is None:
            print("gh could not answer — run `gh auth status`", file=sys.stderr)
            return 1
        still = [(s, n) for s, n in rows if (states.get(n) or {}).get("state") == "open"]
        for s, n in still:
            if args.close:
                reason = "completed" if s.state == "closed" else "not planned"
                done = gh_run(project, "issue", "close", str(n), "--reason", reason, "--comment", legacy_comment(s))
                if done.returncode != 0:
                    print(f"#{n}: {done.stderr.strip() or 'gh issue close failed'}", file=sys.stderr)
                    return 1
                print(f"closed #{n} ({reason}) — {s.label} is {s.state}")
            else:
                print(f"#{n} open — {s.label} is {s.state}")
        print(f"{len(still)} of {len(rows)} slice issue{'s' if len(rows) != 1 else ''} "
              f"{'closed now' if args.close else 'still open'}")
        return 0

    stages = issue_stages(project)
    current = {} if args.offline else issue_states(project, list(stages))
    if current is None:
        print("gh could not answer — run `gh auth status`, or pass --offline", file=sys.stderr)
        return 1
    actions = [] if args.offline else issue_actions(stages, current)
    if args.sync and not args.dry_run and any("add" in a for a in actions):
        error = ensure_issue_labels(project)
        if error:
            print(error, file=sys.stderr)
            return 1
        for a in [a for a in actions if "add" in a]:
            edit = ["issue", "edit", str(a["n"]), "--add-label", a["add"]]
            edit += ["--remove-label", ",".join(a["remove"])] if a["remove"] else []
            done = gh_run(project, *edit)
            if done.returncode == 0 and a["comment"]:
                done = gh_run(project, "issue", "comment", str(a["n"]), "--body-file", "-",
                              input=issue_comment(project, stages[a["n"]], repo))
            if done.returncode != 0:
                print(f"#{a['n']}: {done.stderr.strip() or 'gh failed'}", file=sys.stderr)
                return 1
    if args.json:
        by_n = {a["n"]: a for a in actions}
        print(json.dumps([{"issue": n, "stage": e["stage"], "state": (current.get(n) or {}).get("state"),
                           "items": [{"id": i.id, "title": i.title, "stage": st, "path": project.rel(i.doc)}
                                     for i, st in e["items"]],
                           "change": by_n.get(n)} for n, e in stages.items()], indent=2))
        return 0
    by_n = {a["n"]: a for a in actions}
    for n, entry in stages.items():
        items = ", ".join(f"{i.label} ({st})" if len(entry["items"]) > 1 else i.label for i, st in entry["items"])
        said = current.get(n) if current else None
        a = by_n.get(n)
        if args.offline:
            note = ""
        elif a and "skip" in a:
            note = f" — {a['skip']}"
        elif said and said["state"] != "open":
            note = f" — {said['state']}, left alone"
        elif a:
            verb = "would set" if args.dry_run or not args.sync else "set"
            note = f" — {verb} spry:{a['stage']} (was {a['was']}){'; comment' if a['comment'] else ''}"
        else:
            note = ""
        print(f"#{n} {entry['stage']}: {items}{note}")
    if not stages:
        print("no plan item names an issue — `link <item> --issue N` names one")
    elif not args.offline and not args.sync:
        late = sum(1 for a in actions if "add" in a)
        print(f"{late} issue{'s' if late != 1 else ''} out of step" + (" — `issues --sync` brings them up to date" if late else ""))
    return 0


def folded_falsify(rows: list) -> list:
    """The rows not caught, for a body too long to name each: those the base branch misses too as one
    count, then the others, up to FOLDED_ROWS_MAX."""
    same = re.compile(r"survived — (?:survived at \S+ too|" + NOTHING_LOST_ROW.pattern + r")")
    results = [(r[0], r[-1].strip()) for r in rows if r[-1].strip().lower() != "caught"]
    judge = [(control, result) for control, result in results if not same.fullmatch(result)]
    out = []
    if len(results) > len(judge):
        out.append(f"  - {len(results) - len(judge)} survived on the base branch too: this branch lost nothing there")
    out += [f"  - `{control}` — {result}" for control, result in judge[:FOLDED_ROWS_MAX]]
    if len(judge) > FOLDED_ROWS_MAX:
        out.append(f"  - and {len(judge) - FOLDED_ROWS_MAX} more not caught, in the slice's Falsify table")
    return out


def reviewer_page(project: Project, item: Item, base: str | None, fold: bool = False) -> str:
    """What a person must judge, on one screen: the criteria in words, what changed in them, what
    falsify could not show, and what QA checks by hand. Everything else is the work order below."""
    story = item.parent if item.parent and item.parent.type == "story" else None
    out = []
    if story:
        texts = ac_texts(story.text)
        for ac in item.fm.get("covers") or []:
            ref = f"{story.id}/{ac}"
            proven = len(project.tests.get(ref, []))
            state = f"{proven} test{'s' if proven != 1 else ''}" if proven else "**no test yet**"
            out.append(f"- `{ref}` — {texts.get(ac, '?').replace(' | ', ' · ')} — {state}")
    if base and git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode == 0:
        for st, ac, old, new in criteria_edits(project, base):
            out.append(f"- **Changed:** `{st.id}/{ac}` \"{old}\" → " + (f"\"{new}\"" if new is not None else "removed"))
    steps = [st for st in slice_steps(item.text) if st["n"]]
    if len(steps) > 1:
        shas = {}
        if base and git(project.root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode == 0:
            try:
                shas = {n: sha for n, sha, *_ in step_ranges(project, item, base)}
            except PlanError:
                shas = {}
        out.append(f"- **Built in {len(steps)} steps**, one commit each — review them commit by commit:")
        out += [f"  {st['n']}. " + (f"`{shas[st['n']][:7]}` " if st["n"] in shas else "") + st["title"] +
                " — " + (", ".join(st["covers"] or []) or "prepares") for st in steps]
    rows = falsify_table(item)
    if rows:
        caught = sum(1 for r in rows if r[-1].strip().lower() == "caught")
        out.append(f"- **Falsify:** {caught} of {len(rows)} caught")
        out += folded_falsify(rows) if fold else [
            f"  - `{r[0]}` — {r[-1].strip()}" for r in rows if r[-1].strip().lower() != "caught"]
    if story:
        manual = [f"`{story.id}/{ac}`" for ac in item.fm.get("covers") or []
                  if not project.tests.get(f"{story.id}/{ac}")]
        if manual and rows:
            out.append("- **QA checks by hand:** " + ", ".join(manual))
    return "## For the reviewer\n\n" + "\n".join(out) + "\n\n" if out else ""


# ---------------------------------------------------------------- commands

def args_issues(p):
    p.add_argument("--sync", action="store_true", help="set each open issue's spry: label, and comment when its stage changes")
    p.add_argument("--dry-run", action="store_true", help="with --sync: say what would change, change nothing")
    p.add_argument("--offline", action="store_true", help="do not ask gh: the stages from the plan alone")
    p.add_argument("--json", action="store_true")
    p.add_argument("--legacy", action="store_true", help="issues spry once made one per slice that are still open")
    p.add_argument("--close", action="store_true", help="with --legacy: close them, each with a comment")


def cmd_issues(project, args) -> int:
    return issues_command(project, args)


command("issues", "the GitHub issues plan items came from, and the stage each is at", args_issues, cmd_issues)
