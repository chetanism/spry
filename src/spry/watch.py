# module: watch.py
# ---------------------------------------------------------------- watching a build (§30)

# While `spry.py build` works, `.spry/build.json` says what it is on (`now`) and what happened (`events`). The status
# line, `build --watch`, the chat and the desktop notification all read those: nothing here loads the plan, so a reader
# may ask every few seconds, whatever branch the build has checked out.

QUICK_EVENTS = 100     # events kept
QUICK_USUAL = 3        # stories built before a time left is said: with fewer it would be a guess
QUICK_PHASES = {"work order": "planning", "design review": "plan review", "summary": "planning", "step": "writing code", "commit": "writing code",
                "wrong": "writing code", "close notes": "writing it up", "review": "review", "rebase": "review", "uncommitted": "review",
                "falsify": "checking the tests", "gate": "final tests", "every test": "final tests"}   # by `next`'s stage
QUICK_SKILLS = {"slice-open": "planning", "slice-build": "writing code", "slice-close": "finishing"}   # before `next` was asked


def quick_plain(text) -> str:
    """A session's or a person's words on one line, with nothing a terminal would act on."""
    text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?", "", str(text))
    return " ".join(re.sub(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff]", " ", text).split())


def quick_counts(project: Project) -> tuple:
    """(built, all) of the ready stories, tasks and bugs."""
    units = [i for i in project.items.values() if i.type in ("story", "task", "bug") and not gone(i) and i.state == "ready"]
    return len(units) - len(quick_units(project)), len(units)


def quick_took(state: dict, sid: str) -> tuple:
    """(seconds, dollars) of a slice's sessions: a wait for a usage limit, or for the person, is in neither."""
    rows = [s for s in state["sessions"] if sid and s.get("slice") == sid]
    return sum(float(s.get("seconds") or 0) for s in rows), sum(float(s.get("cost") or 0) for s in rows)


def quick_mark(project: Project, state: dict, unit: Item) -> None:
    """What the build is on from here, with what its time left is worked out from: how long this app's own stories took,
    and what else its feature holds."""
    usual: dict = {}
    for item in project.items.values():
        if item.type in ("story", "task", "bug") and quick_built(project, item):
            seconds = sum(quick_took(state, s.id)[0] for s in item.children if s.type == "slice")
            if seconds:
                usual.setdefault(item.type, []).append(round(seconds))
    home, there = quick_feature(unit), quick_slice_of(unit)
    state["now"] = {"item": unit.id, "title": unit.title, "type": unit.type, "slice": there.id if there else "", "feature": home.label,
                    "counts": quick_counts(project), "usual": usual,
                    "ahead": [u.type for u in quick_units(project) if u.id != unit.id and quick_feature(u).id == home.id and not quick_held(project, state, u)]}
    quick_save(project, state)


def quick_event(project: Project, state: dict, text: str, call: str = "") -> None:
    """Something the person would want to hear: kept for `--watch` and the chat; `call` is said on the desktop too, where
    `quick.notify` is on."""
    events = state.setdefault("events", [])
    events.append({"n": (events[-1]["n"] if events else 0) + 1, "at": round(time.time()), "text": quick_plain(text)[:300]})
    del events[:-QUICK_EVENTS]
    quick_save(project, state)
    if call and (state.get("conf") or {}).get("notify"):
        quick_notify(f"spry · {project.config.get('product') or os.path.basename(project.root)}", quick_plain(call)[:200])


def quick_notify(title: str, text: str) -> None:
    """A desktop notification, on macOS and on a Linux desktop. Its words are arguments, never script; it never fails a build."""
    if shutil.which("osascript"):
        command = ["osascript", "-e", "on run argv", "-e", 'display notification (item 2 of argv) with title (item 1 of argv) sound name "Glass"',
                   "-e", "end run", title, text]
    elif shutil.which("notify-send"):
        command = ["notify-send", "--", title, text]
    else:
        return
    with contextlib.suppress(OSError, ValueError, subprocess.SubprocessError):
        subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=10)


def quick_story_event(project: Project, state: dict, unit: Item, sid: str) -> None:
    """One story merged: how long it took, how far the build is, and what comes next."""
    seconds, cost = quick_took(state, sid)
    built, total = quick_counts(project)
    then = quick_next(project, state, state.get("feature"))
    quick_event(project, state, f"✓ {unit.id} {unit.title} · {duration(seconds)}, ${cost:.2f} · {built} of {total} built, ${quick_spent(state):.2f} so far"
                + (f" · next: {then.id} {then.title}" if then else ""))


# ---- time left

def quick_range(low: float, high: float) -> str:
    """`20–40 min`, `1.5–3 h`: rounded as coarsely as it is known."""
    if high < 90 * 60:
        step = 5 if high > 600 else 1
        a, b = (max(1, round(v / 60 / step) * step) for v in (low, high))
        return f"{a}–{b} min" if a < b else f"{b} min"
    a, b = (f"{round(v / 1800) / 2:g}" for v in (max(low, 1800), high))
    return f"{a}–{b} h" if a != b else f"{b} h"


def quick_quarters(values: list) -> tuple:
    """The first and the third quarter of sorted numbers."""
    at = lambda q: values[int(q)] + (values[min(int(q) + 1, len(values) - 1)] - values[int(q)]) * (q % 1)
    return at((len(values) - 1) * 0.25), at((len(values) - 1) * 0.75)


def quick_spent_on(state: dict, now: float) -> float:
    """Seconds of work on the current item: its ended sessions and the one that runs."""
    on = state["now"]
    return quick_took(state, on.get("slice") or "")[0] + (max(0.0, now - on["since"]) if on.get("since") else 0)


def quick_left(state: dict, now: float) -> tuple | None:
    """(low, high) seconds the current item still needs: what the stories that took longer than it has so far still needed
    from there, the middle half of them. None before enough are built; () when it outlasts all but one of them."""
    on = state["now"]
    took = [float(s) for s in (on.get("usual") or {}).get(on.get("type")) or []]
    if len(took) < QUICK_USUAL:
        return None
    spent = quick_spent_on(state, now)
    rest = sorted(s - spent for s in took if s > spent)
    return quick_quarters(rest) if len(rest) > 1 else ()


def quick_feature_left(state: dict, now: float) -> tuple | None:
    """(low, high) seconds the current feature still needs, or None where a kind it holds has too few built to say."""
    on, mine = state["now"], quick_left(state, now)
    usual, low, high, spread = on.get("usual") or {}, 0.0, 0.0, 0.0
    if not mine or any(len(usual.get(kind) or []) < QUICK_USUAL for kind in on.get("ahead") or []):
        return None
    low, high = mine
    for kind in on.get("ahead") or []:
        took = usual[kind]
        mean = sum(took) / len(took)
        low, high, spread = low + mean, high + mean, spread + sum((t - mean) ** 2 for t in took) / (len(took) - 1)
    return max(0.0, low - spread ** 0.5), high + spread ** 0.5


# ---- what it is on, in one line

def quick_phase(project: Project, on: dict) -> str:
    if not on.get("since"):
        return "merging" if on.get("skill") else "starting"
    if on.get("skill") == "fix":
        return "fixing what failed"
    rec = next_record(project, on.get("slice") or "")
    stage = rec.get("stage") if float(rec.get("asked") or rec.get("at") or 0) >= on["since"] else None
    return QUICK_PHASES.get(stage) or QUICK_SKILLS.get(on.get("skill"), "working")


def quick_line(project: Project, state: dict, now: float | None = None) -> str:
    """`▶ S-31 Change my email · writing code · 28 min in · about 20–40 min left · 22 of 47 built`; "" when nothing builds."""
    on, now = state.get("now"), time.time() if now is None else now
    if not isinstance(on, dict) or not quick_running(state):
        return ""
    title = str(on.get("title") or "")
    out = [f"▶ {on.get('item') or ''} {title if len(title) <= 44 else title[:43].rstrip() + '…'}".replace("▶  ", "▶ ")]
    if on.get("until"):
        out.append(f"{on.get('why') or 'waiting'}, again at {time.strftime('%H:%M', time.localtime(on['until']))}")
    elif on.get("item"):
        out.append(quick_phase(project, on))
        spent = int(quick_spent_on(state, now) // 60)
        out.append(f"{spent} min in" if spent < 60 else f"{spent // 60}h{spent % 60:02d}m in")
        left = quick_left(state, now)
        if left is not None:
            out.append(f"about {quick_range(*left)} left" if left else "longer than usual")
    elif on.get("skill") == "fix" and on.get("since"):
        out.append("fixing what failed")
    if on.get("counts"):
        out.append("{} of {} built".format(*on["counts"]))
    return " · ".join(out)


# ---- watching

def quick_screen(project: Project, state: dict) -> list:
    """The live page: where the build is, what it is on, what waits on the person and what happened last."""
    on, now = state.get("now") or {}, time.time()
    out = [f"{state.get('branch') or 'the build'}" + (f" · {on['feature']}" if on.get("feature") else "")
           + f" · {len(state['sessions'])} session{'s' if len(state['sessions']) != 1 else ''}, ${quick_spent(state):.2f} at list price", "", quick_line(project, state, now) or "not building"]
    rows = [r for r in live_runs(project) if os.path.realpath(r.get("root") or "") == os.path.realpath(project.root)]
    out += ["  " + run_line(r) for r in rows[:2]]
    if on.get("item") and quick_running(state):
        left, more = quick_feature_left(state, now), len(on.get("ahead") or [])
        out.append(("  the last of its feature" if not more else f"  this feature: {more} more after it") + (f", about {quick_range(*left)} in all" if left and more else ""))
    if state["aside"]:
        out += ["", "Waiting on you"] + [f"  {ident}: {quick_plain(row.get('why'))[:150]}" for ident, row in state["aside"].items()]
    if state.get("events"):
        out += ["", "Lately"] + [f"  {time.strftime('%H:%M', time.localtime(e['at']))}  {e['text']}" for e in state["events"][-8:]]
    return out + ["", "Ctrl-C closes this page, not the build."]


def quick_watch(project: Project, after: int | None = None, once: bool = False, live: bool | None = None, every: float = 2, wait: float = 60, show=None) -> int:
    """`build --watch`: in a terminal, the page, drawn again every two seconds; anywhere else, a line for each event. Ends when the
    build does; a build being started is waited for. `once` ends at the first event past `after` and says how to wait for the
    one after it: a chat is told when a background command ends, and one that ends at each event needs no time limit."""
    live = not once and (sys.stdout.isatty() if live is None else live)
    show = show or (lambda line: print(line, flush=True))

    def look() -> tuple:
        """The state, whether it runs, its last event's number; read again when it ended, whose last word may just have come."""
        state = quick_state(project)
        if not quick_running(state):
            state = quick_state(project)
        return state, quick_running(state), (state.get("events") or [{"n": 0}])[-1]["n"]
    state, running, last = look()
    seen, until = last if after is None else after, time.time() + wait
    while not running and last <= seen and time.time() < until:
        time.sleep(min(every, 0.5))
        state, running, last = look()
    if not running and last <= seen:
        show("no build is running here")
        return 0
    while True:
        if live:
            width = shutil.get_terminal_size().columns
            show("\x1b[H\x1b[2J" + "\n".join(line[:width - 1] for line in quick_screen(project, state)))
        else:
            new = [e for e in state.get("events") or [] if e["n"] > seen]
            for event in new:
                show(event["text"])
                seen = event["n"]
            if once and new:
                if running and not new[-1]["text"].startswith("■"):
                    show(f"wait for the next: build --watch --next {seen}")
                return 0
        if not running:
            if once:
                show("the build ended without a word: build --status")
            return 0
        time.sleep(every)
        state, running, last = look()
