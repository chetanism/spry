# ---------------------------------------------------------------- merge-check / merge-message

def falsify_sidecar(item: Item) -> str:
    """CH-198: where a slice's Falsify table lives once it has left the slice — `SL-<n>.falsify.md` beside it."""
    return os.path.join(os.path.dirname(item.doc), f"{item.id}.falsify.md")


def falsify_text(item: Item) -> str:
    """The text holding a slice's Falsify table: its sidecar when there is one, else the slice (closed
    slices, and those recorded before 0.129.0, keep theirs)."""
    side = falsify_sidecar(item)
    if os.path.isfile(native(side)):
        try:
            return read(side)
        except (OSError, UnicodeDecodeError):
            pass
    return item.text


def falsify_listed(project: Project, item: Item) -> set:
    """CH-199: the controls of a slice's Falsify rows whose key `spry/baseline.json` lists as surviving on main."""
    known = survivors_on_main(project)
    if not known:
        return set()
    lines = section_lines(falsify_text(item), "Falsify") or []
    return {ROW_KEY.sub("", cells[0]).replace("\\|", "|") for _i, cells in table_rows(lines)
            if cells and ROW_KEY.search(cells[0]) and ROW_KEY.search(cells[0]).group(1) in known}


def falsify_table(item: Item) -> list:
    """Cells of each result row in the slice's Falsify table, row keys left out."""
    return falsify_table_of(falsify_text(item))


def falsify_table_of(text: str) -> list:
    lines = section_lines(text, "Falsify") or []
    rows = [[ROW_KEY.sub("", c) for c in cells] for _i, cells in table_rows(lines)]
    return [r for r in rows if r and r[0].lower() != "control"]


LOST_TEST = re.compile(r"caught at \S+: this branch lost")


def falsify_outcomes(text: str) -> dict | None:
    """What a slice's Falsify table returned (CH-122): survivors a test now notices, survivors accepted with
    a reason, tests the branch lost (`caught at <ref>`), and the rest. None when it has no table."""
    rows = [r for r in falsify_table_of(text) if len(r) >= 4]
    if not rows:
        return None
    results = [r[-1].strip() for r in rows]
    # Only the tool's own row: a reason written by hand may say "caught at" of something else.
    lost = [r for r in results if r.startswith("survived") and LOST_TEST.search(r)]
    out = {"controls": len(results), "caught": sum(1 for r in results if r.startswith("caught")),
           "turned": sum(1 for r in results if r.startswith("caught") and TURNED in r),
           "lost": len(lost),
           "skipped": sum(1 for r in results if r.startswith("skipped")),
           "unreliable": sum(1 for r in results if r.startswith("unreliable"))}
    survived = [r for r in results if r.startswith("survived") and r not in lost and not NOTHING_LOST_ROW.search(r)]
    out["accepted"] = sum(1 for r in survived if re.match(r"survived\s*(?:—|–|--|-)\s*\S", r) and not PENDING_ROW.match(r))
    out["open"] = len(survived) - out["accepted"]
    return out


def falsify_outcomes_said(f: dict) -> str:
    return (f"{f['turned']} survivor{'s' if f['turned'] != 1 else ''} now caught by a test, {f['accepted']} accepted"
            + (f", {f['open']} with no reason yet" if f["open"] else "") + (f", {f['lost']} lost a test" if f["lost"] else "")
            + f" — of {f['controls']} controls")


def falsify_keys(item: Item) -> set:
    return {m.group(1) for _i, line in section_lines(falsify_text(item), "Falsify") or [] for m in ROW_KEY.finditer(line)}


def falsify_pending_keys(item: Item) -> set:
    """The keys of rows a cut run left pending: the next piece runs them again."""
    out = set()
    for _i, line in section_lines(falsify_text(item), "Falsify") or []:
        cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
        if len(cells) >= 4 and PENDING_ROW.match(cells[-1].strip()):
            out |= {m.group(1) for m in ROW_KEY.finditer(line)}
    return out


def merge_check(project: Project, slice_id: str, base: str | None = None) -> list:
    """[(status, line)] — status `ok`, `warn` (merge may go ahead, someone must act) or `block`."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    out = []
    out.append(("ok", "state is closed") if item.state == "closed"
               else ("block", f"state is `{item.state}` — run /spry:slice-close first"))
    out.append(("ok", f"closed {closed_on(item)}") if closed_on(item)
               else ("block", "no `closed:` date — set it to the day the slice closed (YYYY-MM-DD)"))
    out.append(("ok", f"built by {owner_of(item)}") if owner_of(item)
               else ("block", f"no `owner:` — who built it: `link {item.id} --owner`"))
    out.append(("ok", f"PR #{item.fm['pr']}") if str(item.fm.get("pr", "")).isdigit()
               else ("block", "no `pr:` number in the slice"))
    out += design_review_lines(project, item, base)
    out += break_review_lines(project, item, base)
    out += suite_lines(project, item, base)
    out += critical_lines(project, item)
    if close_review(item.text):
        out.append(("ok", f"review: {close_review_said(close_review(item.text))}"))
    rows = falsify_table(item)
    listed = falsify_listed(project, item)
    proved = equivalence_state(project, item, base) if not rows and base else None
    if not rows and base and not added_or_none(project, base) and loosened_tests(project, base):
        if proved and proved[0]:
            out.append(("ok", f"tidy-merge: the new tests run what the old ones ran, every item read (### Equivalence)"))
        elif proved:
            out.append(("block", f"tidy-merge: ### Equivalence does not hold yet — {proved[1]}"))
        else:
            out.append(("block", f"falsify: the branch adds no source lines but may loosen tests — prove the new tests "
                                 f"keep what the old ones ran and checked: `tidy-merge {item.id}` (or falsify: "
                                 f"`falsify suggest {item.id} --whole`, then `falsify run … --before {base} --record {item.id}`)"))
    elif not rows and base and not added_or_none(project, base):
        out.append(("ok", "falsify: the branch adds no source lines — nothing to falsify"))
    elif not rows and falsify_off(project):
        out.append(("ok", "falsify: off in this project (`falsify.enabled: false`)"))
    elif not rows:
        out.append(("block", "no falsify results — run `falsify run … --record` at close"))
    for cells in rows:
        result = cells[-1].strip()
        control = cells[0].replace("\\|", "|")
        reason = re.sub(r"^\w+\s*(—|--|-|:)?\s*", "", result)
        if result.lower().startswith("survived — no test names"):
            out.append(("block", f"falsify: `{control}` was not run — {reason}: write a test that does and re-run, "
                                 "or remove `files` from the control to run every test citing its `expect`"))
        elif re.fullmatch(r"survived\s*—\s*no test reaches it\.?", result.strip(), re.I):
            # CH-197: the tool wrote the note, not a person — a gap stays a block until a test or a reason
            out.append(("block", f"falsify: `{control}` — no test reaches it: write one that does and run it again, or "
                                 "write the reason after the note (`survived — no test reaches it; <why>`)"))
        elif PENDING_ROW.match(result):
            out.append(("block", f"falsify: `{control}` is not finished — {reason}"))
        elif result.startswith("survived") and NOTHING_LOST_ROW.search(result):
            out.append(("ok", f"falsify: `{control}` — {reason}"))
        elif re.fullmatch(r"survived\s*—\s*survived at \S+ too", result.strip()) and control in listed:
            # CH-199: no test noticed it before this branch either — not this slice's to prove; listed for a test later
            out.append(("ok", f"falsify: `{control}` — {reason}: a gap older than this slice, listed in spry/baseline.json"))
        elif re.match(r"survived\s*(—|--|-|:)\s*caught at\b", result.lower()):
            out.append(("block", f"falsify: `{control}` survived — {reason}; put back what noticed it"))
        elif result.lower() == "survived":
            out.append(("block", f"falsify: `{control}` survived — add a test and re-run, or write the reason after `survived`"))
        elif result.lower().startswith("survived"):
            out.append(("warn", f"falsify: `{control}` survived, because \"{reason}\" — a person accepts this at the merge, or it gets a test"))
        elif result.lower().startswith("skipped"):
            out.append(("warn", f"falsify: `{control}` was not run, because \"{reason}\" — a person accepts this at the merge, or it is run"))
        elif result.lower().startswith("unreliable"):
            out.append(("warn", f"falsify: `{control}` unreliable — its tests never ran green; say why or re-run"))
    if base:
        # CH-241: turning falsify off drops its controls only, never the checks of the criteria, the tests and the steps.
        if not falsify_off(project):
            out += required_controls(project, item, rows, base)
        out += criteria_and_code(project, item, base)
        out += loosened_lines(project, base)
        if slice_steps(item.text):
            out += step_merge_lines(project, item, base)
    else:
        out.append(("warn", "no --base: the controls the diff requires and any criteria it changes were not checked"))
    story = item.parent if item.parent and item.parent.type == "story" else None
    for ac in (item.fm.get("covers") or []) if story else []:
        ref = f"{story.id}/{ac}"
        tests = len(project.tests.get(ref, []))
        manual = project.manual.get(story.id, {}).get(ac)
        said = [f"{tests} test{'s' if tests != 1 else ''}"] if tests else []
        if manual:
            said.append(f"manual {manual[3]} {manual[0]}")
        if project.proof(story, ac)[0]:
            out.append(("ok", f"{ref} proven — {', '.join(said)}"))
        elif manual and manual[3] == "fail":
            out.append(("warn", f"{ref} — the latest manual check failed ({manual[0]}, {manual[2]}); is there a bug for it?"))
        else:
            out.append(("warn", f"{ref} — no test cites it; QA must check it by hand after the merge"))
    bug = item.parent if item.parent and item.parent.type == "bug" else None
    for k in keep_working(bug.text) if bug else []:  # CH-195: pinned before the change, as a criterion is cited
        ref = f"{bug.id}/{k}"
        named = [t for t in project.item_tests.get(bug.id, []) if re.search(re.escape(ref) + r"(?!\d)", t[2])]
        out.append(("ok", f"{ref} pinned — {len(named)} test{'s' if len(named) != 1 else ''}") if named else
                   ("warn", f"{ref} — what must keep working, and no test names `{ref}`; QA must check it by hand"))
    if base:
        changed_criteria(project, base)
        id_collisions(project, base)
    errors = [p for p in check(project) if p.level == "error"]
    out.append(("ok", "spry check clean") if not errors
               else ("block", f"spry check: {len(errors)} error{'s' if len(errors) != 1 else ''} — first: {errors[0]}"))
    for p in project.problems:
        if p.level == "warning" and "changed since" in p.message:
            out.append(("warn", p.message))
    return out


DESIGN_REVIEW = re.compile(r"(\d+)\s+Blockers?\s*,\s*(\d+)\s+Shoulds?\s*(?:—|–|--|-)\s*(\d+)\s+asked", re.I)


def keep_working(text: str) -> list:
    """The `K-<k>` lines of a bug's `## What must keep working` (CH-195), in order."""
    return [m.group(1) for _i, line in section_lines(text, "What must keep working") or []
            for m in [re.match(r"^[-*]\s+(K-\d+)\b", line)] if m]


def design_review(text: str) -> dict | None:
    """What a slice's `### Design review` says: the findings that stood, and how many went to the person.
    None when the section or its count line is missing."""
    lines = [line for _i, line in section_lines(text, "Design review") or []]
    for line in lines:
        m = DESIGN_REVIEW.search(line)
        if m:
            found = {"blockers": int(m.group(1)), "shoulds": int(m.group(2)), "asked": int(m.group(3))}
            # Each Blocker's line: `- Blocker: <it> → <what the plan does now>`, or `→ unchanged: <why>`.
            answered = [l.split("→")[-1] for l in lines if re.match(r"^[-*]\s+Blocker\b", l, re.I) and "→" in l]
            if answered:
                found["changed"] = sum(1 for a in answered if not re.match(r"\s*unchanged\b", a, re.I))
            return found
    return None


CLOSE_REVIEW = re.compile(r"(\d+)\s+Blockers?\s*,\s*(\d+)\s+Shoulds?\s*(?:,\s*(\d+)\s+Nits?)?\s*(?:—|–|--|-)\s*(\d+)\s+fixed", re.I)
# CH-191: Nits are collapsed, never asked about, so the count line keeps them apart from what was fixed:
# `- 1 Blocker, 3 Should — 4 fixed · 6 Nit`. Before it, `fixed` counted Nits too.
NITS_APART = re.compile(r"fixed\s*(?:·|;|,)\s*(\d+)\s+Nits?\b", re.I)


def critical_lines(project: Project, item: Item) -> list:
    """Where `quick` is set, or `merge.critical_tests` keeps it after, a slice's `critical` criteria each need a test that names
    them: what loses data, money or access is not left to a try by hand."""
    story = item.parent
    on = isinstance(project.config.get("quick"), dict) or (project.config.get("merge") or {}).get("critical_tests") is True
    if not on or story is None or not isinstance(story.fm.get("critical"), list):
        return []
    covers = item.fm.get("covers") if isinstance(item.fm.get("covers"), list) else []
    return [("block", f"{story.id}/{a} is `critical` and no test names it — write one") for a in story.fm["critical"]
            if a in covers and not project.tests.get(f"{story.id}/{a}")]


def close_review(text: str) -> dict | None:
    """What a slice's `### Review` says: the findings that stood at the close, and how many were fixed.
    One count line per review, summed. None when the section or a count line is missing."""
    out = {"reviews": 0, "blockers": 0, "shoulds": 0, "nits": 0, "fixed": 0, "rejected": 0}
    for _i, line in section_lines(text, "Review") or []:
        m = CLOSE_REVIEW.search(line)
        if not m or BREAK_REVIEW.match(line.strip()):   # its findings are in the count line already
            continue
        apart = NITS_APART.search(line[m.end() - len("fixed"):])
        b, s, fixed = int(m.group(1)), int(m.group(2)), int(m.group(4))
        nits = int(apart.group(1)) if apart and m.group(3) is None else int(m.group(3) or 0)
        out["reviews"] += 1
        out["blockers"] += b
        out["shoulds"] += s
        out["nits"] += nits
        out["fixed"] += fixed
        # A Nit kept apart was never asked about, so leaving it is no rejection.
        out["rejected"] += max(0, b + s - fixed) if apart and m.group(3) is None else max(0, b + s + nits - fixed)
    return out if out["reviews"] else None


def review_rejected(found: dict) -> int:
    """Findings that stood at the close and were not fixed: the person turned them down. A summary
    stored before CH-191 has no `rejected`: every finding then counted, Nits too."""
    if "rejected" in found:
        return found["rejected"]
    return max(0, found["blockers"] + found["shoulds"] + found["nits"] - found["fixed"])


def close_review_said(found: dict) -> str:
    """The counts in the CH-191 shape, the Nits apart, so `fixed` never reads as covering them."""
    return (f"{found['blockers']} Blocker, {found['shoulds']} Should — {found['fixed']} fixed, "
            f"{review_rejected(found)} rejected · {found['nits']} Nit"
            + (f", over {found['reviews']} reviews" if found["reviews"] > 1 else ""))


def choices_listed(text: str) -> list | None:
    """The choices a slice's work order took without asking, under `### Choices taken` (CH-189): one
    entry a bullet, its wrapped lines joined. None when the slice has no such section."""
    found = section_lines(text, "Choices taken")
    if found is None:
        return None
    out = []
    for _i, line in found:
        if re.match(r"^[-*] ", line):
            out.append(line[2:].strip())
        elif out and line.startswith((" ", "\t")) and line.strip():
            out[-1] += " " + line.strip()
    return [] if len(out) == 1 and re.fullmatch(r"(?i)none\.?", out[0]) else out


def choices_taken(text: str) -> int | None:
    """How many choices a slice lists under `### Choices taken`. None when the slice has no such section."""
    found = choices_listed(text)
    return None if found is None else len(found)


def design_review_said(found: dict) -> str:
    return (f"{found['blockers']} Blocker, {found['shoulds']} Should — {found['asked']} asked"
            + (f"; {found['changed']} Blocker{'s' if found['changed'] != 1 else ''} changed the plan" if "changed" in found else ""))


def design_review_lines(project: Project, item: Item, base: str | None = None) -> list:
    """A work order nobody read before the code is a warning (CH-190: the design review always runs),
    and so is a Blocker that was not asked. Never a block: the review is a reading, and the merge is the person's.
    A light slice (level 0) is not read before the code; one that outgrew light with no design review
    is a warning whatever the config says. Under `slices.design_review: risk` nor is a routine one."""
    found = design_review(item.text)
    head = step_head(project, item, None) if base else None
    state = light(project, item, base, head)
    risky = risk(project, item, base, head)
    routine = found is None and risky is not None and not risky[0]
    if state is not None and found is None and (state[0] or not routine):
        fits, why = state
        return [("ok", f"design review: not asked — light (level 0): {why}") if fits else
                ("warn", f"design review: none — planned light (level 0), and it is not: {why}. Nobody read its "
                         "design before the code; the review at close is in full and reads the design too")]
    if routine:
        return [("ok", f"design review: not asked — routine: {risky[1]}")]
    if found is None and risky:
        return [("warn", f"design review: none — the slice is risky: {risky[1]}. Nobody read its design before the code")]
    if found is None:
        return [("warn", "design review: none recorded — the work order has no "
                         "`### Design review` with `<n> Blocker, <n> Should — <n> asked` (slicing.md *Open* step 4); "
                         "the plan was built unread")]
    if found["asked"] < found["blockers"]:
        return [("warn", f"design review: {design_review_said(found)} — every Blocker is an ask before any code; "
                         f"{found['blockers'] - found['asked']} went unasked")]
    return [("ok", f"design review: {design_review_said(found)}")]


BREAK_REVIEW = re.compile(r"^[-*]\s+\**Break review\**\s*(?::|·|—|–|-)\**\s*(\d+|none|no)\b", re.I)


def break_found(text: str) -> int | None:
    """How many findings only the break reviewer had — `- Break review: <n> …` under `### Review`. None when
    the close does not say one ran."""
    found = [BREAK_REVIEW.match(line.strip()) for _i, line in section_lines(text, "Review") or []]
    counts = [int(m.group(1)) if m.group(1).isdigit() else 0 for m in found if m]
    return sum(counts) if counts else None


def break_review_lines(project: Project, item: Item, base: str | None = None) -> list:
    """Whether the reviewer `slices.break_review` asks for ran. A warning, never a block, as for the design review."""
    found = break_found(item.text)
    if found is not None:
        return [("ok", f"break review: {found} finding{'s' if found != 1 else ''} no other reviewer had")]
    why = break_due(project, item, base, step_head(project, item, None) if base else None)
    return [("warn", f"break review: none recorded — {why}. `### Review` has no `- Break review: <n>` line "
                     "(reviewing.md §2)")] if why else []


def added_or_none(project: Project, base: str) -> bool:
    """Did the branch add any source line? True when unsure, so an unreadable base never waives falsify."""
    try:
        return any(line.strip() for _path, line in added_source(project, base))
    except PlanError:
        return True


def required_controls(project: Project, item: Item, rows: list, base: str) -> list:
    """Every control `falsify suggest` finds in the diff must have a row: the agent adds, never drops.
    It follows `suggest`, so a line that only builds a value, or that the branch only moved, needs none."""
    try:
        wanted = falsify_suggest(project, item.id, base, fallback=False)
    except PlanError as e:
        return [("block", f"falsify: cannot list the controls the diff requires — {e}")]
    have = {" ".join(cells[0].replace("\\|", "|").split()) for cells in rows}
    keys = falsify_keys(item)
    missing = [e for e in wanted if control_key(e["file"], e["find"]) not in keys
               and " ".join(e["control"].split()) not in have]
    if not missing:
        return [("ok", f"falsify: all {len(wanted)} control{'s' if len(wanted) != 1 else ''} the diff adds were run")] if wanted else []
    return [("block", f"falsify: `{e['control']}` ({e['file']}) was not run — run it, or record it as "
                      f"`skipped — <reason>` for a person to accept") for e in missing]


def criteria_and_code(project: Project, item: Item, base: str) -> list:
    """Criteria changed in a branch that also changes code need the story owner's approval in the slice."""
    edits = criteria_edits(project, base)
    if not edits or not code_changed(project, base):
        return []
    approved = str(item.fm.get("criteria_approved_by") or "").strip()
    owners = {owner_of(story) for story, *_ in edits} - {""}
    said = "; ".join(f"{story.id}/{ac}: \"{old}\" → " + (f"\"{new}\"" if new is not None else "removed")
                     for story, ac, old, new in edits)
    if approved and (not owners or approved in owners):
        return [("ok", f"criteria changed with the code, approved by {approved}: {said}")]
    who = " or ".join(sorted(owners)) or "the story's owner"
    return [("block", f"criteria changed in the same branch as the code — {said}. Only {who} approves this: "
                      f"after reading it, they add `criteria_approved_by: <name>` to {item.id}")]


def merge_message(project: Project, slice_id: str, ci_local: str | None = None, unasked: bool = False) -> str:
    """Subject, blank line, body: the slice summary, then the trailers. For `gh pr merge --squash`.
    `ci_local`: why CI never ran — the trailer says the gate stood in for it, at which commit. Under
    `ci.mode` light or off the gate is the proof, and the trailer says so without a reason."""
    item = project.items.get(slice_id)
    if item is None or item.type != "slice":
        raise SystemExit(f"no slice {slice_id}")
    pr = f" (#{item.fm['pr']})" if str(item.fm.get("pr", "")).isdigit() else ""
    summary = [line.rstrip() for _i, line in (section_lines(item.text, "Summary") or [])
               if line.strip() and not line.strip().startswith("<!--")]
    trailers = [f"Slice: {item.id}"]
    if item.parent:
        trailers.append(f"Parent: {item.parent.id}")
    if item.parent and item.parent.type == "story" and item.fm.get("covers"):
        trailers.append("Covers: " + ", ".join(f"{item.parent.id}/{ac}" for ac in item.fm["covers"]))
    mode = ci_mode(project)
    if ci_local or mode != "full":
        head = git(project.root, "rev-parse", "--short", "HEAD").stdout.strip() or "?"
        trailers.append(f"CI: did not run ({' '.join(ci_local.split())}); gate green locally at {head}" if ci_local
                        else f"CI: ci.mode {mode}; gate green locally at {head}")
    if unasked:   # the tool decided the slice was covered by `merge.ask: full`, so it knows (CH-217)
        trailers.append(MERGED_BY)
    steps = [f"{s['n']}. {s['title']}" for s in slice_steps(item.text) if s["n"]]
    steps = ["Steps:"] + steps if len(steps) > 1 else []
    return (f"{item.id} {item.title}{pr}\n\n" + ("\n".join(summary) + "\n\n" if summary else "") +
            ("\n".join(steps) + "\n\n" if steps else "") + "\n".join(trailers) + "\n")


# ---------------------------------------------------------------- merge-ready / merge-finish (merging.md → Merge)

RUN_IN_LINK = re.compile(r"/actions/runs/(\d+)")


def gh_json(project: Project, *args: str):
    """`gh … --json` parsed — None when gh cannot answer."""
    done = gh_run(project, *args)
    try:
        return json.loads(done.stdout) if done.stdout.strip() else None
    except ValueError:
        return None


def merge_slice_pr(project: Project, given: str | None) -> tuple:
    """(the slice, its PR number) from a PR number, `#n`, a slice ID, or — with none — the current branch."""
    slices = project.of_type("slice")
    given = (given or "").strip().lstrip("#")
    if given.isdigit():
        found = [s for s in slices if str(s.fm.get("pr", "")).lstrip("#") == given]
        if not found:
            raise SystemExit(f"no slice names PR #{given} in `pr:` — not a slice's pull request; merge it by "
                             "merging.md alone, or `link <slice> --pr` first")
    elif given:
        found = [s for s in slices if s.id == given]
        if not found:
            raise SystemExit(f"no slice {given}")
    else:
        here = current_branch(project)
        found = [s for s in slices if here and here in (branch_of(s), slice_branch(s))]
        if not found:
            raise SystemExit(f"the branch `{here or 'HEAD'}` is no slice's — name the PR or the slice")
    if len(found) != 1:
        raise SystemExit("more than one slice matches: " + ", ".join(s.id for s in found) + " — name one")
    item = found[0]
    pr = str(item.fm.get("pr", "")).lstrip("#")
    if not pr.isdigit():
        raise SystemExit(f"{item.id} has no `pr:` — `link {item.id} --pr <n>`")
    return item, pr


def has_ci(project: Project) -> bool:
    top = tree_top(project.root) or project.root
    flows = os.path.join(top, ".github", "workflows")
    return os.path.isdir(native(flows)) and any(n.endswith((".yml", ".yaml")) for n in os.listdir(native(flows)))


def ci_state(project: Project, pr: str) -> tuple:
    """(`green` | `red` | `pending` | `not-run` | `unknown`, what it rests on) for the PR's checks. A check
    whose run started no step never ran — a billing lock, minutes used up, an outage — and is not red."""
    done = gh_run(project, "pr", "checks", pr, "--json", "name,bucket,link")
    try:
        checks = json.loads(done.stdout) if done.stdout.strip() else []
    except ValueError:
        checks = None
    if checks is None or (done.returncode != 0 and not checks and "no checks" not in (done.stderr or "")):
        return "unknown", f"gh could not read the checks: {last_line(done)}"
    # the local gate's own status is no CI run: `head_gate` reads it apart (CH-185)
    checks = [c for c in checks if not (isinstance(c, dict) and c.get("name") == GATE_STATUS)]
    if not checks:
        return "not-run", ("the PR has no checks though the repository has CI" if has_ci(project)
                           else "the repository has no CI")
    pending = [c["name"] for c in checks if c.get("bucket") == "pending"]
    failed = [c for c in checks if c.get("bucket") in ("fail", "cancel")]
    if failed:
        ran = []
        for run in sorted({m.group(1) for c in failed for m in [RUN_IN_LINK.search(c.get("link") or "")] if m}):
            jobs = (gh_json(project, "run", "view", run, "--json", "jobs") or {}).get("jobs")
            if not isinstance(jobs, list) or any(j.get("steps") for j in jobs):
                ran.append(run)
        unlinked = [c for c in failed if not RUN_IN_LINK.search(c.get("link") or "")]
        if ran or unlinked:
            return "red", "red: " + ", ".join(c["name"] for c in failed)
        if not pending:
            return "not-run", "CI could not start — " + ", ".join(c["name"] for c in failed) + " ran no step"
    if pending:
        return "pending", "pending: " + ", ".join(pending)
    return "green", f"{len(checks)} check{'s' if len(checks) != 1 else ''} green"


def base_check_errors(root: str, base: str) -> list:
    """`check --base`'s errors, on a fresh read of the plan."""
    project = Project(root)
    changed_criteria(project, base)
    changed_blocks(project, base)
    id_collisions(project, base)
    step_warnings(project, base)
    floor_guard(project, base)
    for path, message in migration_clashes(project, base):
        project.problem(os.path.join(project.root, path), 1, message)
    return [str(p) for p in check(project) if p.level == "error"]


MERGE_WAIT_POLL = 20   # seconds between two looks at a PR's pending checks, under `merge-ready --wait`


def ci_wait(project: Project, pr: str, minutes: float, say=print) -> tuple:
    """`ci_state`, after waiting up to `minutes` for pending checks to finish — on this machine, so the
    wait costs the agent one call, not a call a look."""
    start = time.monotonic()
    state, said = ci_state(project, pr)
    if state != "pending":
        return state, said
    say(f"… checks {said} — waiting up to {minutes:g} min")
    while state == "pending" and time.monotonic() - start < minutes * 60:
        time.sleep(MERGE_WAIT_POLL)
        state, said = ci_state(project, pr)
    say(f"… waited {pace_time(time.monotonic() - start)} for the checks")
    return state, said


def head_gate(project: Project, view: dict, base: str, on_branch: bool, head_here: str, why: str, say=print) -> list:
    """[(level, text)]: `check --base`, then the gate, on the PR's head — the proof when CI runs no tests.
    A green stamp for this exact code counts, so a gate that just passed is not run again."""
    dirty = git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip()
    if not on_branch or dirty or head_here != view.get("headRefOid"):
        return [("block", f"{why}; the gate stands in on the PR's head — check out `{view.get('headRefName')}` at "
                          f"{str(view.get('headRefOid'))[:7]}, working tree clean, and run this again")]
    errors = base_check_errors(project.root, base)
    if errors:
        return [("block", f"check --base {base}: {e}") for e in errors]
    posted = gate_status(project, str(view.get("headRefOid") or ""))
    if posted and posted.get("state") == "success":   # a closer on another machine sees the gate that ran
        return [("ok", f"{why}; `{GATE_STATUS}` green on the PR's head — {posted.get('description') or 'posted'}"
                       + (f", {str(posted['updated_at'])[:16].replace('T', ' ')}" if posted.get("updated_at") else ""))]
    seen: dict = {}
    if gate(project, say=lambda text: say("  " + text), seen=seen) != 0:
        return [("block", f"{why}, and the gate on the PR's head is red — fix it as for red CI")]
    if seen.get("moved"):
        return [("block", f"{why}; files changed while it ran ({', '.join(seen['moved'][:3])}), so it did not test the PR's "
                          f"head — run this again. {MOVED_ADVICE}")]
    return [("ok", f"{why}; gate green on the PR's head")]


def gate_green_on(project: Project, sha: str) -> bool:
    """A green gate on the commit `sha`: its `spry/gate` status, or this clone's green stamp for the code,
    with the tree clean at `sha`."""
    posted = gate_status(project, sha)
    if posted and posted.get("state") == "success":
        return True
    if git(project.root, "rev-parse", "HEAD").stdout.strip() != sha or \
            git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        return False
    return green_stamp(project, code_state(project), branch_changes(project)) is not None


def merge_ready(project: Project, given: str | None, say=print, wait: float | None = None) -> int:
    """merging.md → Merge, steps 1–5: every check the merge needs, then the one ask and the command
    that merges. Changes nothing but a stale PR body. Exit 0 ready, 1 not. With `wait`, pending checks
    are waited for, up to that many minutes."""
    item, pr = merge_slice_pr(project, given)
    main = main_branch(project)
    base = f"{REMOTE}/{main}"
    lines: list = []
    view = gh_json(project, "pr", "view", pr, "--json", "state,isDraft,headRefName,headRefOid,body,reviewDecision,author")
    if not isinstance(view, dict):
        say(f"✗ gh could not read PR #{pr} — `gh auth status`")
        return 1
    if view.get("state") != "OPEN":
        say(f"✗ PR #{pr} is {str(view.get('state', '?')).lower()}, not open")
        return 1
    git(project.root, "fetch", "-q", REMOTE)
    here = current_branch(project)
    on_branch = here == view.get("headRefName")
    head_here = git(project.root, "rev-parse", "HEAD").stdout.strip()
    if not on_branch:
        lines.append(("block", f"this tree is on `{here or 'HEAD'}` — `git checkout {view.get('headRefName')}`: "
                               "merge-check reads the PR's copy of the slice"))
    if view.get("isDraft"):
        lines.append(("block", f"PR #{pr} is a draft — /spry:slice-close marks it ready"))

    # 1. checks
    state, said = ci_wait(project, pr, wait, say) if wait else ci_state(project, pr)
    ci_local, mode, gated = None, ci_mode(project), False
    if mode != "full" and state in ("green", "not-run"):
        # CI runs no tests under light or off: the gate on the PR's head is the proof, not an exception.
        lines.append(("ok", f"checks: {said}" if state == "green" else f"checks: none ran — {said}"))
        gated = True
        lines += head_gate(project, view, base, on_branch, head_here,
                           f"the tests run in the local gate (ci.mode {mode})", say)
    elif state == "green":
        lines.append(("ok", f"checks: {said}"))
    elif state == "pending":
        lines.append(("block", f"checks {said} — `spry.py slice merge-ready {pr} --wait` waits for them, in the background"))
    elif state in ("red", "unknown"):
        lines.append(("block", f"checks {said} — never merge a red PR"))
    else:
        ci_local = said
        dirty = git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip()
        if not on_branch or dirty or head_here != view.get("headRefOid"):
            lines.append(("block", f"CI did not run ({said}); the gate stands in for it on the PR's head — "
                                   f"check out `{view.get('headRefName')}` at {str(view.get('headRefOid'))[:7]}, "
                                   "working tree clean, and run this again"))
        else:
            gated = True
            found = head_gate(project, view, base, on_branch, head_here, f"CI did not run ({said})", say)
            lines += [("warn", f"CI did not run ({said}); gate green locally — the person accepts this, "
                               "and the commit says so") if level == "ok" else (level, text) for level, text in found]

    stop = context_stop(project, f"/spry:merge {pr}")
    if stop:
        say(f"… {stop} — before the ask, or before merge-finish when it is covered")

    # 2. the slice
    if on_branch:
        project = Project(project.root)
        checked = merge_check(project, item.id, base)
        item = project.items[item.id]
        lines += [(level, f"merge-check: {text}") for level, text in checked]
        if not any(level == "block" for level, _ in checked):
            pace_on_merge_check(project, item.id)

    # 3. the PR body
    if on_branch:
        body = pr_body(project, item.id, base)
        if (view.get("body") or "").strip() == body.strip():
            lines.append(("ok", "PR body is the slice file's"))
        else:
            done = gh_run(project, "pr", "edit", pr, "--body-file", "-", input=body)
            lines.append(("ok", "PR body refreshed from the slice file") if done.returncode == 0
                         else ("block", f"PR body is stale and `gh pr edit` failed: {last_line(done)}"))

    # 4. approval
    if members(project):
        lines.append(approval_line(project, view))

    # 5. the base
    fork = git(project.root, "merge-base", base, "HEAD").stdout.strip() if on_branch else ""
    if fork:
        theirs = set(git(project.root, "diff", "--name-only", fork, base).stdout.split())
        mine = set(git(project.root, "diff", "--name-only", fork, "HEAD").stdout.split())
        moved = git(project.root, "rev-list", "--count", f"{fork}..{base}").stdout.strip() or "0"
        both = sorted(theirs & mine)
        if both:
            lines.append(("block", f"{main} gained {moved} commit{'s' if moved != '1' else ''} touching this PR's files "
                                   f"({', '.join(both[:5])}{', …' if len(both) > 5 else ''}) — the checks are against an old "
                                   f"base: rebase, push, and run this again"))
        else:
            lines.append(("ok", f"base: {main} has not moved" if moved == "0"
                          else f"base: {main} gained {moved} commit{'s' if moved != '1' else ''}, none on this PR's files"))
        if not gated:  # with the gate standing in, step 1 ran it already
            lines += [("block", f"check --base {base}: {e}") for e in base_check_errors(project.root, base)]

    for u in unasked_unseen(project):   # shown in this ask, for the person: nothing marks them read but their word
        lines += [("warn", f"after the unasked merge of PR #{u.get('pr')} ({u.get('slice')}): {text}") for text in u["lines"]]
    mark = {"ok": "✓", "warn": "!", "block": "✗"}
    for level, text in lines:
        say(f"{mark[level]} {text}")
    blocks = [t for level, t in lines if level == "block"]
    claim_touch(project)
    if blocks:
        say(f"{len(blocks)} thing{'s block' if len(blocks) != 1 else ' blocks'} the merge")
        return 1
    if merge_ask(project) == "full" and on_branch:
        why = coverage(project, item, base, "HEAD", lines, view, view.get("headRefOid") or "")
        ready_save(project, pr, item, lines, not why)
        if not why:
            say("✓ covered by merge.ask full — no ask")
            say(f"then: spry.py slice merge-finish {pr} --unasked")
            return 0
        say(f"merge.ask full does not cover it: {'; '.join(why)} — ask as always")
    elif on_branch:
        ready_save(project, pr, item, lines, False)
    accept = [t for level, t in lines if level == "warn"]
    choices = choices_listed(item.text) or []
    if choices:  # the third decision the person owns: what the agent chose alone, shown so it can be vetoed
        say(f"choices taken alone ({len(choices)}) — list each in the ask; the person may veto any:")
        for choice in choices:
            say(f"  - {choice}")
    say(f"ready — ask: squash PR #{pr} `{item.id} {item.title}` into {main} with `Slice: {item.id}`"
        + (f", the person accepting the {len(accept)} `!` above" if accept else "")
        + (f" and seeing the {len(choices)} choice{'s' if len(choices) != 1 else ''} taken alone" if choices else ""))
    say(f"then: spry.py slice merge-finish {pr}" + (f' --ci-local "{ci_local}"' if ci_local else ""))
    return 0


def approval(project: Project) -> dict:
    """`team.approval`: what a team PR with no approval does (`missing`: block or warn), and the GitHub
    logins whose own PRs merge without one (`exempt`) — a lead whose approvals nobody else gives."""
    conf = (project.config.get("team") or {}).get("approval") or {}
    return {"missing": conf.get("missing", "block"),
            "exempt": {str(login).lstrip("@").lower() for login in conf.get("exempt") or []}}


def approval_line(project: Project, view: dict) -> tuple:
    """merging.md step 4 on a team: approved, or why it may merge without, or what blocks it."""
    decision = view.get("reviewDecision") or "none"
    if decision == "APPROVED":
        return ("ok", "approved")
    said = decision.lower().replace("_", " ")
    if decision == "CHANGES_REQUESTED":  # someone objected: neither setting below waives that
        return ("block", f"review decision is {said} — answer the review first")
    conf, author = approval(project), str((view.get("author") or {}).get("login") or "")
    if author.lower() in conf["exempt"]:
        return ("ok", f"review decision is {said} — @{author} merges without an approval (`team.approval.exempt`)")
    if conf["missing"] == "warn":
        return ("warn", f"review decision is {said} — the person merges without an approval "
                        "(`team.approval.missing` is `warn`)")
    return ("block", f"review decision is {said} — a team PR merges approved")


def merge_update_main(project: Project, conf: dict | None, say) -> bool:
    """This tree on the main branch's head: a worktree with a home branch goes home; one that cannot check
    the main branch out, since another holds it, goes to its head on no branch; any other fast-forwards."""
    main = main_branch(project)
    row = here_row(project, worktree_rows(project, conf)) if conf else None
    home = bool(row and not row.get("main") and own_branch(row, conf))
    turns = (("checkout", "-q", main), ("merge", "-q", "--ff-only", f"{REMOTE}/{main}"))
    if main_held(project):
        turns = (("checkout", "-q", "--detach", f"{REMOTE}/{main}"),)
    if home:
        turns = ()
    for args in (("fetch", "-q", REMOTE, main), *turns):
        done = git(project.root, *args)
        if done.returncode != 0:
            say(f"✗ `git {' '.join(args)}` failed: {last_line(done)}")
            return False
    return not home or worktree_home(project, conf, None, say=lambda text: say("  " + text)) == 0


def main_held(project: Project) -> str:
    """The other worktree that has the main branch checked out, which git gives to one at a time; or ""."""
    here, main = tree_top(project.root), main_branch(project)
    return next((t["path"] for t in git_worktrees(project) if t["branch"] == main and t["path"] != here), "")


def watch_run(project: Project, run: str) -> bool:
    """Wait for a CI run; True when it ends green."""
    try:
        done = subprocess.run(["gh", "run", "watch", run, "--exit-status", "-i", "20"], cwd=project.root,
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError:
        return False
    return done.returncode == 0


def main_runs(project: Project, *filters: str) -> list:
    runs = gh_json(project, "run", "list", "--branch", main_branch(project), *filters, "--json", "databaseId,status")
    return [str(r["databaseId"]) for r in runs or [] if isinstance(r, dict) and r.get("databaseId")]


def tables_daily(project: Project) -> bool:
    """CH-211: with `ci.index: daily` — the template's, for a workflow whose daily job refreshes them — CI
    writes the progress tables once a day, not the merge. Unset, or under `ci.mode: off`, the merge does,
    so a project whose workflow has no daily job never goes without them."""
    ci = project.config.get("ci") if isinstance(project.config.get("ci"), dict) else {}
    return ci_mode(project) != "off" and ci.get("index", default("ci.index")) == "daily"


def merge_tables(project: Project, pr: str, conf: dict | None, say) -> bool:
    """merging.md step 8: the progress tables fresh on the main branch — CI writes them; when it left them
    stale, write them here and push, three tries when someone merged meanwhile."""
    main = main_branch(project)
    if tables_daily(project):
        say("✓ progress tables: CI refreshes them once a day (`ci.index: daily`); backlog, status and serve read the plan live")
        return True
    for _ in range(3):
        stale = index(Project(project.root), dry=True)
        if not stale:
            say("✓ progress tables up to date")
            return True
        going = main_runs(project, "--status", "in_progress")
        if going:
            say(f"  waiting for CI on {main} ({len(going)} run{'s' if len(going) != 1 else ''}) — it writes the tables")
            for run in going:
                watch_run(project, run)
            merge_update_main(project, conf, say)
            continue
        written = index(Project(project.root), dry=False)
        rels = list(written)
        git(project.root, "add", "--", *rels)
        done = git(project.root, "commit", "-q", "-m", f"chore(spry): refresh progress after #{pr} [skip ci]", "--", *rels)
        if done.returncode != 0:
            say(f"✗ committing the progress tables failed: {last_line(done)}")
            return False
        before = git(project.root, "rev-parse", "HEAD~1").stdout.strip()
        done = git(project.root, "push", "-q", REMOTE, f"HEAD:{main}")
        if done.returncode == 0:
            say(f"✓ progress tables written and pushed ({len(rels)} file{'s' if len(rels) != 1 else ''})")
            return True
        tip = remote_tip(project, main)
        git(project.root, "fetch", "-q", REMOTE, main)
        git(project.root, "reset", "-q", "--keep", f"{REMOTE}/{main}")
        if tip is None or tip == before:
            say(f"✗ {REMOTE} refused the push to {main} ({last_line(done)}) — the tables stay stale until CI runs")
            return False
        say(f"  {main} moved while writing — again")
    say(f"✗ {main} moved under three pushes — run `spry.py plan index` there later")
    return False


def unblocked_by(project: Project, slice_id: str) -> list:
    """What this slice's merge set free: items whose `blocked_by` named it or its parent, with nothing
    else in the way, then the next planned slice under its parent."""
    item = project.items.get(slice_id)
    if item is None:
        return []
    named = {slice_id} | ({item.parent.id} if item.parent and project.done(item.parent) else set())
    if item.parent and project.done(item.parent):   # CH-213: what the parent absorbs is done with it
        named |= {ref for ref, task in project.absorbed().items() if task is item.parent}
    out = []
    for other in project.items.values():
        refs = other.fm.get("blocked_by") if isinstance(other.fm.get("blocked_by"), list) else []
        if named & set(refs) and not project.done(other) and not blockers(project, other):
            out.append(f"{other.id} {other.title} — nothing blocks it now")
    if item.parent:
        nxt = next((s for s in sorted(project.of_type("slice"), key=lambda s: s.num)
                    if s.parent is item.parent and s.state == "planned" and not held(project, s)
                    and not blockers(project, s)), None)
        if nxt:
            out.append(f"{nxt.id} {nxt.title} — the next planned slice of {item.parent.id}")
    return out


def merge_finish(project: Project, given: str | None, ci_local: str | None, say=print, unasked: bool = False) -> int:
    """merging.md → Merge, steps 7–8, on the person's yes: squash with the slice's commit, bring this tree
    to the main branch, wait for CI there when the main branch moved under the PR, the progress tables,
    the request issues, and what is unblocked. Refuses what `merge-ready` would."""
    if os.environ.get(RUN_ENV):
        say(f"✗ {RUN_NO_MERGE}")
        return 1
    item, pr = merge_slice_pr(project, given)
    main = main_branch(project)
    view = gh_json(project, "pr", "view", pr, "--json", "state,isDraft,headRefName,headRefOid,reviewDecision,author")
    if not isinstance(view, dict) or view.get("state") != "OPEN":
        say(f"✗ PR #{pr} is not open" if isinstance(view, dict) else f"✗ gh could not read PR #{pr}")
        return 1
    branch = view.get("headRefName") or ""
    head = view.get("headRefOid") or ""
    if current_branch(project) != branch:
        say(f"✗ this tree is on `{current_branch(project) or 'HEAD'}` — `git checkout {branch}` and run merge-ready first")
        return 1
    state, said = ci_state(project, pr)
    mode = ci_mode(project)
    if mode != "full":
        ci_local = None   # under light or off the gate is the proof; the trailer says the mode
        if state not in ("green", "not-run"):
            say(f"✗ checks {said} — never merge a red or pending PR; merge-ready says what to do")
            return 1
    elif ci_local and state != "not-run":
        say(f"✗ --ci-local, but CI {'ran: ' + said if state != 'unknown' else 'cannot be read: ' + said} — run merge-ready again")
        return 1
    elif not ci_local and state != "green":
        say(f"✗ checks {said} — never merge a red or pending PR; merge-ready says what to do")
        return 1
    if mode != "full" and not gate_green_on(project, head):
        say(f"✗ no green gate on the PR's head {head[:7]} — under ci.mode {mode} the gate is the proof: run merge-ready first")
        return 1
    if (ci_local or mode != "full") and git(project.root, "rev-parse", "HEAD").stdout.strip() != head:
        say(f"✗ the gate stood in on this tree's HEAD, which is not the PR's head {head[:7]} — run merge-ready again")
        return 1
    checked = merge_check(project, item.id, f"{REMOTE}/{main}")
    blocks = [t for level, t in checked if level == "block"]
    if blocks:
        say("\n".join("✗ merge-check: " + t for t in blocks))
        return 1
    if unasked:   # nobody was asked: coverage again, here, on what is about to merge, the main branch fetched
        git(project.root, "fetch", "-q", REMOTE)
        why = coverage(project, item, f"{REMOTE}/{main}", "HEAD", checked + ([("warn", "CI did not run")] if ci_local else []),
                       view, head)
        if why:
            say(f"✗ merge.ask full no longer covers it: {'; '.join(why)} — ask the person, then `merge-finish {pr}`")
            return 1
    message = merge_message(project, item.id, ci_local, unasked)
    subject, _, body = message.partition("\n\n")
    done = gh_run(project, "pr", "merge", pr, "--squash", "--subject", subject.strip(), "--body", body.strip(),
                  "--match-head-commit", head)
    if done.returncode != 0:
        say(f"✗ gh pr merge failed: {last_line(done)} — nothing merged")
        return 1
    say(f"✓ merged PR #{pr} — {subject.strip()}")
    waiting = daily_read(project, "waiting.json", {})
    if waiting.pop(pr, None) is not None:
        daily_write(project, "waiting.json", waiting)
    if not unasked:
        return merge_after(project, item, pr, branch, head, ci_local, checked, say)
    # Every `!` or `✗` from here on is kept, and stops the next unasked merge until a person has read it.
    # Recorded before anything else runs, so a step that fails or stops leaves it unseen, never unrecorded.
    after, finished = [], False
    unasked_record(project, pr, item.id, ["✗ merge-finish stopped before it finished — read its output"])

    def kept_say(text):
        if text.startswith(("!", "✗")):
            after.append(text)
        say(text)
    try:
        code = merge_after(project, item, pr, branch, head, ci_local, checked, kept_say)
        finished = True
    finally:
        unasked_record(project, pr, item.id, after if finished else after + ["✗ merge-finish stopped before it finished"])
    return code


def merge_after(project: Project, item: Item, pr: str, branch: str, head: str, ci_local: str | None, checked: list,
                say) -> int:
    """merging.md step 8, after the squash: this tree to the main branch, CI there when the main branch
    moved under the PR, the progress tables, the request issues, and what is unblocked."""
    main, mode = main_branch(project), ci_mode(project)
    claim_touch(project)
    git(project.root, "push", "-q", REMOTE, "--delete", branch)  # gone already when GitHub deletes head branches

    conf = worktrees_config(project)
    if not merge_update_main(project, conf, say):
        say(f"✗ this tree is not on {main} — bring it there, then `spry.py plan index --check` and `issues --sync`")
        return 1
    git(project.root, "fetch", "-q", "--prune", REMOTE)
    if git(project.root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}").returncode == 0:
        git(project.root, "branch", "-q", "-D", branch)
    sha = git(project.root, "rev-parse", "--short", "HEAD").stdout.strip()
    held, on = main_held(project), current_branch(project)
    if held:
        say(f"✓ at {REMOTE}/{main} {sha}, on {'no branch' if on == 'HEAD' else f'`{on}`'}: {held} holds {main}, and is not updated; "
            f"`{branch}` deleted")
    else:
        say((f"✓ on {main} at {sha}" if on == main else f"✓ at {REMOTE}/{main} {sha}, on `{on}`") + f"; `{branch}` deleted")

    project = Project(project.root)
    code = 0
    if not code_changed_since(project, head):
        say(f"✓ {main} gained no code the PR's checks did not see — nothing to run")
    else:
        sha = git(project.root, "rev-parse", "HEAD").stdout.strip()
        runs: list = []
        for _ in range(6 if mode == "full" and not ci_local else 0):  # a push takes a moment to start its run
            runs = main_runs(project, "--commit", sha)
            if runs:
                break
            time.sleep(5)
        if not runs or ci_local or mode != "full":
            say(f"! {main} gained code the PR's checks never saw, and no CI runs on it here — "
                "run the full suite once: /spry:test-all")
        else:
            say(f"  {main} gained code the PR's checks never saw — waiting for CI on {main} (run {runs[0]})")
            if watch_run(project, runs[0]):
                say(f"✓ CI on {main} green at {sha[:7]}")
            else:
                say(f"✗ CI on {main} is red at {sha[:7]} — `gh run view {runs[0]}`; offer a bug or a revert")
                code = 1
    if QUICK_BRANCH.match(main):   # a build's branch: the tables and the requests wait for the main branch
        return code
    if not merge_tables(project, pr, conf, say):
        code = 1
    project = Project(project.root)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        synced = issues_command(project, argparse.Namespace(sync=True, dry_run=False, offline=False,
                                                            json=False))
    for line in out.getvalue().splitlines():
        say("  issues: " + line)
    if synced != 0:
        say("! issues --sync failed — run it again: `spry.py plan issues --sync`")
    for line in unblocked_by(project, item.id):
        say("→ unblocked: " + line)
    for level, text in checked:
        if level == "warn":
            say("[Test] " + text)
    return code


# ---------------------------------------------------------------- merge.ask full (CH-217) and the daily list (CH-218)

MERGED_BY = "Merged-by: merge.ask full"
# The close summary's line saying what the reviewer recommended and how it read the choices taken alone:
# `- Recommended a · choices taken: all easy to undo` (or `none`). Written by the close, from the report.
RECOMMENDED = re.compile(r"^[-*]\s+Recommended\s+(\w)\b(?:\s*(?:·|-|—|;|,)\s*choices\s+taken:\s*(all easy to undo|none|.*?))?\s*$", re.I)


def merge_ask(project: Project) -> str:
    value = (project.config.get("merge") or {}).get("ask")
    return value if value in ("always", "full") else default("merge.ask")


def review_recommended(text: str) -> tuple:
    """(the letter the close reviewers recommended, what they said of the choices taken alone: `all easy
    to undo`, `none`, or anything else) — from the `Recommended` lines under `### Review`. With more than
    one review, the letter is `a` only when every line says `a`, and the choices pass only when every
    line passes them. (None, None) when there is none."""
    found = [RECOMMENDED.match(line.strip()) for _i, line in section_lines(text, "Review") or []]
    found = [m for m in found if m]
    if not found:
        return None, None
    letters = {m.group(1).lower() for m in found}
    said = [(m.group(2) or "").strip().lower() for m in found]
    choices = "none" if all(c == "none" for c in said) else \
        "all easy to undo" if all(c in ("none", "all easy to undo") for c in said) else (next((c for c in said if c not in ("none", "all easy to undo")), "") or "")
    return ("a" if letters == {"a"} else sorted(letters - {"a"})[0]), choices


def daily_home(project: Project) -> str:
    return os.path.join(pace_home(project), "daily")


def daily_read(project: Project, name: str, empty):
    try:
        found = json.loads(read(os.path.join(daily_home(project), name)))
        return found if isinstance(found, type(empty)) else empty
    except (OSError, ValueError):
        return empty


def daily_write(project: Project, name: str, data) -> None:
    os.makedirs(native(daily_home(project)), exist_ok=True)
    write(os.path.join(daily_home(project), name), json.dumps(data, indent=1) + "\n")


def unasked_unseen(project: Project) -> list:
    """Unasked merges after which `merge-finish` printed a `!` or `✗` that no person has seen yet."""
    return [u for u in daily_read(project, "unasked.json", []) if isinstance(u, dict) and u.get("lines") and not u.get("seen")]


def coverage(project: Project, item: Item, base: str, head: str = "HEAD", lines: list | None = None,
             view: dict | None = None, pr_head: str | None = None) -> list:
    """Why `merge.ask: full` does not cover this slice — [] when it does, so it merges without the ask
    (CH-217). Every condition is the tool's to read; none is the agent's judgement: light by `light()`,
    no file deleted or renamed, a close review with no Blocker and nothing turned down or left standing,
    whose reviewer recommended *a* and read every choice taken alone as easy to undo, no `!` before the
    ask, the main branch with no code since the branch left it, and no earlier unasked merge's `!`
    unseen. A session with nobody at the keyboard (`SPRY_RUN`) never merges, so never here."""
    if merge_ask(project) != "full":
        return ["`merge.ask` is `always`"]
    if os.environ.get(RUN_ENV):
        return [RUN_NO_MERGE]
    why = []
    if pr_head is not None:   # what is read here must be what merges: the PR's head on GitHub, clean
        here = git(project.root, "rev-parse", head).stdout.strip()
        dirty = git(project.root, "status", "--porcelain", "--untracked-files=no").stdout.strip()
        if here != pr_head or dirty:
            return [f"this tree is not at the PR's head {pr_head[:7]}, clean — `git pull --ff-only`, then merge-ready again"]
    fits = light(project, item, base, head)
    if fits is None:
        why.append("the slice is not at `rigor: 0`")
    elif not fits[0]:
        why.append(f"not light: {fits[1]}")
    fork = git(project.root, "merge-base", base, head).stdout.strip()
    if not fork:
        return why + [f"{base} and {head} share no commit"]
    gone_files = [row.split("\t", 1)[-1] for row in git(project.root, "diff", "--name-status", "--no-renames", "--relative",
                                                         f"{fork}..{head}").stdout.split("\n") if row.startswith("D")]
    if gone_files:
        why.append(f"it deletes or renames `{gone_files[0]}`" + (f" and {len(gone_files) - 1} more" if len(gone_files) > 1 else ""))
    found = close_review(item.text)
    if found is None:
        why.append("no close review recorded under `### Review`")
    else:
        if found["blockers"]:
            why.append(f"the close review found {found['blockers']} Blocker")
        if review_rejected(found):
            why.append(f"{review_rejected(found)} finding{'s' if review_rejected(found) != 1 else ''} not fixed")
    letter, choices = review_recommended(item.text)
    listed = choices_listed(item.text) or []
    if letter != "a":
        why.append("the close reviewer did not recommend *a*" if letter else "no `Recommended` line under `### Review`")
    elif choices not in ("none", "all easy to undo"):
        why.append("the close reviewer did not read every choice taken alone as easy to undo")
    elif choices == "none" and listed:
        why.append(f"the review says no choices were taken, but `### Choices taken` lists {len(listed)}")
    warned = [t for level, t in (lines or []) if level in ("warn", "block")]
    if warned:
        why.append(f"{len(warned)} `!` for the person: {warned[0]}")
    if view is not None and members(project) and approval_line(project, view)[0] != "ok":
        why.append("no approval")
    moved = git(project.root, "diff", "--relative", "--name-only", "--no-renames", fork, base, "--", ".")
    docs = [glob_regex(g) for g in project.config.get("checks", {}).get("docs") or DEFAULT_DOCS]
    code = [p for p in moved.stdout.split("\n") if p and not any(g.match(p) for g in docs)]
    if moved.returncode != 0 or code:
        why.append(f"{base} gained code since the branch left it — rebase and gate first")
    unseen = unasked_unseen(project)
    if unseen:
        why.append(f"an unasked merge (PR #{unseen[0].get('pr')}) printed a `!` the person has not read — they read "
                   "`spry.py status --daily` and mark it `--seen`; the agent never does")
    return why


def unasked_record(project: Project, pr: str, slice_id: str, lines: list) -> None:
    """This unasked merge's entry, replaced: unseen while it holds a `!` or `✗` for a person to read."""
    kept = [u for u in daily_read(project, "unasked.json", []) if not (isinstance(u, dict) and u.get("pr") == pr)]
    kept.append({"pr": pr, "slice": slice_id, "at": time.strftime("%Y-%m-%d %H:%M"), "lines": lines, "seen": not lines})
    daily_write(project, "unasked.json", kept[-200:])


def ready_save(project: Project, pr: str, item: Item, lines: list, covered: bool) -> None:
    """What `merge-ready` found for a PR waiting on a yes, for the daily list: its `!` lines."""
    waiting = daily_read(project, "waiting.json", {})
    if covered:
        waiting.pop(pr, None)
    else:
        waiting[pr] = {"slice": item.id, "title": item.title, "at": time.strftime("%Y-%m-%d %H:%M"),
                       "warns": [t for level, t in lines if level == "warn"]}
    daily_write(project, "waiting.json", waiting)


def merged_since(project: Project, since: float) -> list:
    """[(slice ID, subject, unasked)] of squash commits on the main branch since a moment, newest first."""
    main = main_branch(project)
    ref = f"{REMOTE}/{main}" if git(project.root, "rev-parse", "--verify", "--quiet", f"{REMOTE}/{main}^{{commit}}").returncode == 0 else main
    done = git(project.root, "log", ref, f"--since=@{int(since)}", "--grep=^Slice:", "--format=%x1e%ct%n%s%n%B", "--", ".")
    out = []
    for chunk in done.stdout.split("\x1e") if done.returncode == 0 else []:
        stamp, _, rest = chunk.partition("\n")
        named = re.search(r"^Slice:\s*(\S+)\s*$", rest, re.M)
        # `--since` keeps the mark's own second: a commit in it is taken as before the mark, which is set
        # after the list it marks was read
        if named and stamp.strip().isdigit() and int(stamp) > math.floor(since):
            out.append((named.group(1), rest.split("\n", 1)[0].strip(), MERGED_BY in rest))
    return out


def daily_mark_name(project: Project) -> str:
    """This person's mark file: their `team.members` name, else git's user.email, else user.name."""
    who = whoami(project) or git(project.root, "config", "user.email").stdout.strip() or \
        git(project.root, "config", "user.name").stdout.strip() or "you"
    return "seen-" + (slugify(who.replace("@", " at ")) or "you") + ".json"


def daily_since(project: Project) -> float:
    try:
        return float(daily_read(project, daily_mark_name(project), {}).get("at"))
    except (TypeError, ValueError):
        return time.time() - 86400


def daily_waiting(project: Project) -> dict:
    """PRs waiting for a yes, as `merge-ready` last saw them, less those merged since."""
    landed = {i for i, _, _ in merged_since(project, time.time() - 60 * 86400)}
    return {str(pr): w for pr, w in daily_read(project, "waiting.json", {}).items()
            if isinstance(w, dict) and w.get("slice") not in landed}


def suite_runs_since(project: Project, since: float) -> list:
    """The clone's `/spry:test-all` rows since `since`, oldest first."""
    return [r for r in pace_steps(project) if r.get("command") == "test-all" and isinstance(r.get("at"), (int, float))
            and r["at"] > since]


def suite_since(project: Project, since: float) -> list:
    """`status --daily`'s lines on test growth (CH-222): what the last `/spry:test-all` since the mark found
    — slow test files and packages that load more than they test —, or that none ran."""
    runs = suite_runs_since(project, since)
    if not runs:
        return ["- no whole-suite run since — `/spry:test-all`, on a quiet machine, measures them"]
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(runs[-1]["at"]))
    if "findings" not in runs[-1]:
        return [f"- the whole suite of {when} ran before its findings were kept — `/spry:test-all` again to see them"]
    found = [f for f in runs[-1].get("findings") or [] if isinstance(f, str)]
    return [f"- {f}" for f in found] + [f"  (the whole suite of {when}; `tests --hold` after a quiet run keeps "
                                        "what is over today, so only growth is named)"] if found else \
        [f"- nothing over (the whole suite of {when})"]


def daily_list(project: Project, seen: bool = False) -> str:
    """`status --daily` (CH-218): since this person's last list, what merged — asked or covered by
    `merge.ask: full` —, every choice taken alone, any `!` after an unasked merge first, and the PRs
    waiting for a yes with their `!` lines. It stores no yes: each merge is still `/spry:merge <n>`.
    Reading moves nothing: `seen`, on the person's word, moves their mark and marks the `!` lines read."""
    git(project.root, "fetch", "-q", REMOTE)
    since = daily_since(project)
    merged, waiting, unseen = merged_since(project, since), daily_waiting(project), unasked_unseen(project)
    rows = [f"# Since {time.strftime('%Y-%m-%d %H:%M', time.localtime(since))}", ""]
    if unseen:
        rows += ["## Seen after an unasked merge — read first", ""]
        for u in unseen:
            rows += [f"- PR #{u.get('pr')} {u.get('slice')}:"] + [f"  - {line}" for line in u["lines"]]
        rows += ["", "Unasked merges stop until the person has read these and marked them `--seen`.", ""]
    rows += ["## Merged", ""]
    rows += [f"- {subject} — " + ("merged without the ask (`merge.ask: full`)" if unasked else "asked")
             for _i, subject, unasked in merged] or ["- nothing"]
    rows += ["", "## Choices taken alone, for a veto", ""]
    listed = []
    for ident, _subject, _u in merged:
        item = project.items.get(ident)
        for choice in (choices_listed(item.text) or []) if item else []:
            listed.append(f"- {ident}: {choice}")
    rows += listed or ["- none"]
    if listed:
        rows += ["", "A veto is a bug under the slice's story (a task or bug: under its parent), titled `Veto: …`, "
                     "`related: [SL-n]`."]
    rows += ["", "## Tests that grew — from the whole suite, never a `!` on a pull request", ""]
    rows += suite_since(project, since)
    rows += ["", "## Waiting for a yes — each merges with `/spry:merge <n>`", ""]
    for pr, w in sorted(waiting.items(), key=lambda kv: kv[0]):
        rows.append(f"- PR #{pr} {w.get('slice')} {w.get('title', '')} (merge-ready {w.get('at')})")
        rows += [f"  - ! {t}" for t in w.get("warns") or [] if isinstance(t, str)]
    if not waiting:
        rows.append("- none")
    if seen:
        daily_write(project, daily_mark_name(project), {"at": time.time()})
        kept = daily_read(project, "unasked.json", [])
        for u in kept:
            if isinstance(u, dict):
                u["seen"] = True
        daily_write(project, "unasked.json", kept)
        rows += ["", "Marked read: the next list starts from now."]
    else:
        rows += ["", "Read it? `spry.py status --daily --seen` marks it read — the person's word, never the agent's."]
    return "\n".join(rows) + "\n"


def daily_offer(project: Project) -> str | None:
    """The session-start line, once a day a person: the list's counts. None under `SPRY_RUN`, on a day it
    was offered already, and when there is nothing to list. The day is looked at first: the rest reads git."""
    if os.environ.get(RUN_ENV):
        return None
    name = "offered-" + daily_mark_name(project)[len("seen-"):]
    today = time.strftime("%Y-%m-%d")
    if daily_read(project, name, {}).get("on") == today:
        return None
    since = daily_since(project)
    merged, waiting, unseen = merged_since(project, since), daily_waiting(project), unasked_unseen(project)
    runs = suite_runs_since(project, since)
    grew = len([f for f in (runs[-1].get("findings") or []) if isinstance(f, str)]) if runs else 0
    if not (merged or waiting or unseen or grew):
        return None
    daily_write(project, name, {"on": today})
    items = Project(project.root).items if merged and not project.items else project.items
    choices = sum(len(choices_listed(items[i].text) or []) for i, _, _ in merged if i in items)
    return (f"daily list: {len(merged)} merged, {choices} choice{'s' if choices != 1 else ''} taken, "
            f"{len(waiting)} PR{'s' if len(waiting) != 1 else ''} waiting"
            + (f", {len(unseen)} unasked merge{'s' if len(unseen) != 1 else ''} with a `!` to read" if unseen else "")
            + (f", {grew} test finding{'s' if grew != 1 else ''} from the whole suite" if grew else "")
            + " — `python3 spry/tool/spry.py status --daily`")


# ---------------------------------------------------------------- commands

def args_merge_check(p):
    p.add_argument("slice")
    p.add_argument("--base", help="git ref the PR merges into, to catch cited criteria that changed")


def cmd_merge_check(project, args) -> int:
    started = time.time()
    lines = merge_check(project, args.slice, args.base)
    mark = {"ok": "✓", "warn": "!", "block": "✗"}
    for level, text in lines:
        print(f"{mark[level]} {text}")
    blocks = sum(1 for s, _ in lines if s == "block")
    pace_log(project, "merge-check", time.time() - started, slice=args.slice, blocks=blocks)
    claim_touch(project)
    if not blocks:
        pace_on_merge_check(project, args.slice)
    print("ready to merge" if not blocks else f"{blocks} thing{'s block' if blocks != 1 else ' blocks'} the merge")
    return 1 if blocks else 0


command("merge-check", "is a closed slice ready to merge? exit 1 if anything blocks it",
        args_merge_check, cmd_merge_check)


def args_merge_message(p):
    p.add_argument("slice")
    p.add_argument("--ci-local", metavar="REASON", help="CI never ran, for this reason; the gate stood in for it")


def cmd_merge_message(project, args) -> int:
    print(merge_message(project, args.slice, args.ci_local), end="")
    return 0


command("merge-message", "the squash commit for a slice: subject, summary, trailers",
        args_merge_message, cmd_merge_message)


def args_merge_ready(p):
    p.add_argument("target", nargs="?", help="PR number or slice ID (default: the current branch's slice)")
    p.add_argument("--wait", nargs="?", type=float, const=30.0, metavar="MINUTES",
                   help="wait for pending checks on this machine, up to MINUTES (default 30), instead of stopping")


def cmd_merge_ready(project, args) -> int:
    return merge_ready(project, args.target, wait=args.wait)


command("merge-ready", "merging.md steps 1–5: checks, merge-check, PR body, approval, base — then the ask",
        args_merge_ready, cmd_merge_ready)


def args_merge_finish(p):
    p.add_argument("target", nargs="?", help="PR number or slice ID (default: the current branch's slice)")
    p.add_argument("--ci-local", metavar="REASON", help="CI never ran, for this reason; merge-ready's gate stood in")
    p.add_argument("--unasked", action="store_true", help="nobody was asked: merge-ready said `merge.ask full` covers "
                   "it; checked again here, and refused when it no longer does")


def cmd_merge_finish(project, args) -> int:
    return merge_finish(project, args.target, args.ci_local, unasked=args.unasked)


command("merge-finish", "on the person's yes: squash, the main branch, CI there, tables, issues, unblocked",
        args_merge_finish, cmd_merge_finish)
