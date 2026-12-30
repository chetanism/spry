"""Tests of serve; `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403


class Serve(Base):
    def get(self, t, path):
        return spry.serve_response(t.project(), path, "https://github.com/o/r")

    def test_a_dropped_item_is_green_and_struck_in_the_tree(self):
        t = self.tree(**{f"{F}/S-2-x/README.md".replace("/", "__"): story("S-2", state="dropped")})
        page = self.get(t, f"/{F}/README.md")[2].decode()
        self.assertRegex(page, r'<a href="[^"]*S-2-x/README.md" class="dropped"[^>]*><i class="mark dropped">')
        self.assertIn(".mark.dropped{background:var(--accent)", page)
        self.assertIn("aside a.dropped span", page)

    def test_the_tree_hides_dropped_and_can_hide_done(self):
        """CH-104: two boxes over the tree — done shown, dropped hidden — kept in the browser."""
        page = self.get(self.tree(), f"/{F}/README.md")[2].decode()
        self.assertIn('<input type="checkbox" id="show-done" checked>', page)
        self.assertIn('<input type="checkbox" id="show-dropped">', page)
        self.assertIn("aside:has(#show-dropped:not(:checked)) li:is(", page)
        self.assertIn("localStorage", page)

    def test_the_backlog_picks_which_milestones_show(self):
        """CH-104: a box per top-level item on the backlog; unticked, its rows go."""
        t = self.tree(**{"spry__BACKLOG.md": BACKLOG_PAGE, self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned"),
                         "spry__plan__M-2-n__README.md": item("M-2"),
                         "spry__plan__M-2-n__tasks__T-2-u__README.md": item("T-2"),
                         "spry__plan__M-2-n__tasks__T-2-u__SL-2-b.md": slice_("SL-2", state="planned", covers="[]")})
        page = self.get(t, "/spry/BACKLOG.md")[2].decode()
        self.assertIn('name="show" value="M-1" checked>', page)
        self.assertIn(">SL-1 Slice SL-1</a>", page)
        page = self.get(t, "/spry/BACKLOG.md?pick=1&show=M-2")[2].decode()
        self.assertIn('name="show" value="M-1">', page)
        self.assertIn('name="show" value="M-2" checked>', page)
        self.assertNotIn(">SL-1 Slice SL-1</a>", page)
        self.assertIn(">SL-2 Slice SL-2</a>", page)
        for kind in ("story", "task", "bug"):   # a link from before the types had boxes shows them all
            self.assertIn(f'name="type" value="{kind}" checked>', page)
        self.assertNotIn('class="pick"', self.get(t, f"/{F}/README.md")[2].decode())

    def test_the_backlog_s_link_keeps_its_owner_and_types(self):
        """CH-271/AC-6: the choices in a link are shown as picked, and applied."""
        files = {"spry__BACKLOG.md": BACKLOG_PAGE, "spry__spry.config.json": json.dumps(TEAM),
                 self.key(f"{S}/SL-1-a.md"): owned(slice_("SL-1", state="planned"), "Asha"),
                 self.key(f"{F}/tasks/T-1-t/README.md"): item("T-1"),
                 self.key(f"{F}/tasks/T-1-t/SL-3-c.md"): owned(slice_("SL-3", state="planned", covers="[]"), "asha-k")}
        two = {"spry__plan__M-2-n__README.md": item("M-2"),
               "spry__plan__M-2-n__tasks__T-2-u__README.md": owned(item("T-2"), "Ravi"),
               "spry__plan__M-2-n__tasks__T-2-u__SL-2-b.md": owned(slice_("SL-2", state="planned", covers="[]"), "")}
        t = self.tree(**files, **two)

        def page(query=""):
            text = self.get(t, "/spry/BACKLOG.md" + query)[2].decode()
            form = re.search(r'<form class="pick".*?</form>', text, re.S).group(0)
            return (re.findall(r'value="([^"]*)" checked>', form), re.findall(r'<option value="([^"]*)" selected>', form),
                    set(re.findall(r">(SL-\d+) Slice", text.split(form)[1])), form)

        every = ["M-1", "M-2", "story", "task", "bug", "milestone"]
        ticked, chosen, slices, form = page()
        self.assertEqual((ticked, chosen, slices), (every, [""], {"SL-1", "SL-2", "SL-3"}))
        self.assertEqual(re.findall(r"<option[^>]*>([^<]*)<", form), ["Everyone", "A", "Asha", "Ravi"])
        self.assertEqual(page("?pick=1&show=M-1&types=1&type=task&type=nonsense&owner=Asha")[:3],
                         (["M-1", "task"], ["Asha"], {"SL-3"}))
        self.assertEqual(page("?types=1")[:3], (["M-1", "M-2"], [""], set()))
        self.assertEqual(page("?owner=Ravi")[:3], (every, ["Ravi"], {"SL-2"}))
        for said in ("ASHA", "asha-k", "+Asha+", "Asha&owner=Ravi"):
            self.assertEqual(page(f"?owner={said}")[1:3], (["Asha"], {"SL-1", "SL-3"}), said)
        self.assertEqual(page("?owner=Zoe")[1:3], (["Zoe"], set()))
        chosen, slices, form = page("?owner=%E2%80%94")[1:]
        self.assertEqual((chosen, slices), (["—"], set()))
        self.assertIn(">No owner</option>", form)
        form = page("?owner=%22%3E%3Cscript%3E")[3]
        self.assertIn('value="&quot;&gt;&lt;script&gt;" selected', form)
        self.assertNotIn("<script", form)
        t = self.tree(**files)
        ticked, _, slices, form = page("?pick=1")
        self.assertEqual((ticked, slices), (["story", "task", "bug"], {"SL-1", "SL-3"}))
        self.assertNotIn('name="show"', form)
        self.assertNotIn('name="pick"', form)

    def test_the_owner_list_names_who_each_row_counts_under(self):
        """CH-271/AC-1, CH-271/AC-2: someone known by *Who* alone is offered, and "No owner" when a row has nobody."""
        tasks = self.key(f"{F}/tasks")
        nobody = owned(slice_("SL-5", state="open", covers="[]"), "")
        t = self.tree(**{
            "spry__BACKLOG.md": BACKLOG_PAGE, "spry__spry.config.json": json.dumps(TEAM),
            f"{tasks}__T-1-t__README.md": owned(item("T-1"), "Asha"),
            f"{tasks}__T-1-t__SL-4-d.md": slice_("SL-4", state="open", covers="[]").replace("owner: A\n", "planned_by: Ravi\n"),
            f"{tasks}__T-1-t__SL-5-e.md": nobody,
            f"{tasks}__T-2-u__README.md": owned(item("T-2"), ""),
            f"{tasks}__T-2-u__SL-6-f.md": owned(slice_("SL-6", state="planned", covers="[]"), "")})

        def page(query=""):
            text = self.get(t, "/spry/BACKLOG.md" + query)[2].decode()
            form = re.search(r'<form class="pick".*?</form>', text, re.S).group(0)
            return re.findall(r"<option[^>]*>([^<]*)<", form), set(re.findall(r">(SL-\d+) Slice", text.split(form)[1]))

        names, slices = page()
        self.assertEqual((names[0], names[-2:], slices), ("Everyone", ["Ravi", "No owner"], {"SL-4", "SL-5", "SL-6"}))
        self.assertNotIn("Asha", names)   # she owns the task alone: no row counts under her
        self.assertEqual(page("?owner=Ravi")[1], {"SL-4"})
        self.assertEqual(page("?owner=%E2%80%94")[1], {"SL-5", "SL-6"})

    def estimated_tree(self, measured=40):
        """`measured` closed slices whose active time is a minute a word of their work order, kept by pace;
        SL-90 planned with a work order of 50 words, SL-91 planned with none."""
        files = {"spry__BACKLOG.md": BACKLOG_PAGE}
        for n in range(1, measured + 1):
            files[self.key(f"{S}/SL-{n}-a.md")] = slice_(f"SL-{n}", plan=" ".join(["word"] * (10 + 5 * n)))
            files[f".spry__pace__slices__SL-{n}.json"] = json.dumps({"kinds": {"agent": 60.0 * (14 + 5 * n), "away": 9999}})
        files[self.key(f"{S}/SL-90-a.md")] = slice_("SL-90", state="planned", plan=" ".join(["word"] * 46))
        files[self.key(f"{S}/SL-91-a.md")] = slice_("SL-91", state="planned").split("## Work order")[0]
        return self.tree(**files)

    def test_a_time_range_shows_where_a_person_picks_work_and_nowhere_else(self):
        """#112: from the slices pace keeps, a range on each slice row of the backlog in `serve` and the local
        view, and on the item's page; never in the committed block, `backlog` or `status`, which the agent
        reads. Below 30 measured slices: no estimate yet. The estimate made at `publish open` is kept once,
        and pace says how often the real time fell inside it."""
        t = self.estimated_tree()
        p = t.project()
        about, low, high = spry.pace_estimate(p, p.items["SL-90"])
        self.assertAlmostEqual(about / 60, 50, delta=5, msg="a minute a word, its four heading words counted")
        self.assertTrue(low <= about <= high)
        typical = spry.pace_estimator(p)["rigor"][1]
        self.assertEqual(spry.pace_estimate(p, p.items["SL-91"]), (typical[1], typical[0], typical[2]),
                         "no work order: the typical slice of its rigor")
        self.assertIsNone(spry.pace_estimate(p, p.items["SL-3"]), "closed")
        self.assertIsNone(spry.pace_estimate(p, p.items["S-1"]), "SL-91 has no work order yet")
        self.assertEqual([spry.rough_time(s) for s in (100, 3599, 5400, 36000)], ["5m", "1h", "1h30", "10h"])
        rendered = spry.backlog_times(p, spry.backlog_block(p, os.path.join(p.spry, "BACKLOG.md")))
        self.assertIn("| Unblocks | Time |", rendered)
        self.assertIn(spry.estimate_text((about, low, high)), rendered)
        self.assertIn("40 slices", rendered)
        if os.name != "nt":  # serve builds no generated block on Windows yet (test_item_page_has_fresh_blocks_and_links)
            page = self.get(t, "/spry/BACKLOG.md")[2].decode()
            self.assertIn("<th>Time</th>", page)
            self.assertIn(spry.estimate_text((about, low, high)), page)
            self.assertIn("Time: about", self.get(t, f"/{S}/SL-90-a.md")[2].decode())
        spry.view(p)
        with open(os.path.join(t.root, ".spry", "view", "BACKLOG.md"), encoding="utf-8") as handle:
            self.assertIn(spry.estimate_text((about, low, high)), handle.read())
        for text in (spry.backlog_block(p, os.path.join(p.spry, "BACKLOG.md")), spry.status(p, None)):
            self.assertNotIn("about ", text)
        spry.index(p, dry=False)
        with open(os.path.join(t.root, "spry", "BACKLOG.md"), encoding="utf-8") as handle:
            self.assertNotIn("Time", handle.read(), "the committed block stays as it is")
        spry.pace_record_estimate(p, "SL-90")
        path = os.path.join(t.root, ".spry", "pace", "estimates.json")
        with open(path, encoding="utf-8") as handle:
            kept = json.load(handle)["SL-90"]
        self.assertEqual(kept["about"], round(about))
        with open(os.path.join(t.root, f"{S}/SL-90-a.md"), "a", encoding="utf-8") as handle:
            handle.write("\n" + " ".join(["more"] * 200) + "\n")
        spry.pace_record_estimate(t.project(), "SL-90")
        with open(path, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["SL-90"], kept, "the first estimate is kept")
        held = spry.pace_estimates_held(p, [{"id": "SL-90", "kinds": {"agent": about}}])
        self.assertIn("1 slices; the real time inside the range in 100%", held[0])
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("[]")
        self.assertEqual(spry.pace_estimates_held(p, [{"id": "SL-90", "kinds": {"agent": about}}]), [], "not an object")
        few = self.estimated_tree(measured=29)
        self.assertIsNone(spry.pace_estimate(few.project(), few.project().items["SL-90"]))
        rendered = spry.backlog_times(few.project(), spry.backlog_block(few.project(), os.path.join(few.project().spry, "BACKLOG.md")))
        self.assertNotIn("| Time |", rendered)
        self.assertIn("no estimate yet", rendered)
        self.assertNotIn("Time:", self.get(few, f"/{S}/README.md")[2].decode(), "no range below 30 measured slices")

    def test_the_backlog_in_serve_says_when_each_row_was_added_and_since_when_at_its_stage(self):
        """From this clone's git history, in `serve` alone: *Added* is the first commit of the row's file, kept
        across a folder rename and read again only for new commits; *Stage* says since when, from the author
        dates of the slice's branch, so a rebase keeps them; a stage the tree has not committed says so."""
        t = self.tree(**{"spry__BACKLOG.md": BACKLOG_PAGE,
                         self.key(f"{S}/SL-2-a.md"): slice_("SL-2", state="planned", covers="[]"),
                         self.key(f"{S}/SL-4-a.md"): slice_("SL-4", state="planned", covers="[]")})

        def run(*args, at=None):
            env = dict(os.environ, GIT_AUTHOR_DATE=at, GIT_COMMITTER_DATE="2026-12-01T00:00:00") if at else None
            done = subprocess.run(["git", *args], cwd=t.root, capture_output=True, text=True, env=env)
            self.assertEqual(done.returncode, 0, done.stderr)
            return done.stdout

        def stamp(when):
            return int(time.mktime(time.strptime(when, "%Y-%m-%dT%H:%M:%S")))

        with open(os.path.join(t.root, ".gitignore"), "w", encoding="utf-8") as handle:
            handle.write(".spry/\n")
        run("init", "-q", "-b", "main")
        run("config", "user.email", "t@t")
        run("config", "user.name", "t")
        run("add", "-A")
        run("commit", "-qm", "plan", at="2026-10-01T10:00:00")
        run("mv", S, S[:-1] + "t")
        run("commit", "-qm", "rename", at="2026-10-02T10:00:00")
        p = t.project()
        added = spry.backlog_added(p)
        self.assertEqual(added["SL-2"], stamp("2026-10-01T10:00:00"), "a renamed folder keeps the first date")
        self.assertEqual(added["S-1"], stamp("2026-10-01T10:00:00"))
        moved = S[:-1] + "t"
        slice_path = os.path.join(t.root, moved, "SL-2-a.md")
        run("checkout", "-q", "-b", "sl-2-a")
        text = slice_("SL-2", state="open", covers="[]").replace("owner: A\n", "")
        with open(slice_path, "w", encoding="utf-8") as handle:
            handle.write(text)
        run("commit", "-qam", "open", at="2026-10-03T10:00:00")
        with open(slice_path, "w", encoding="utf-8") as handle:
            handle.write(text.replace("state: open\n", "state: open\nowner: A\n"))
        run("commit", "-qam", "taken", at="2026-10-04T10:00:00")
        with open(slice_path, "a", encoding="utf-8") as handle:
            handle.write("more\n")
        run("commit", "-qam", "built", at="2026-10-05T10:00:00")
        run("checkout", "-q", "main")
        run("checkout", "-q", "-b", "sl-4-a")
        with open(os.path.join(t.root, moved, "SL-4-a.md"), "a", encoding="utf-8") as handle:
            handle.write("planned more\n")
        run("commit", "-qam", "plan", at="2026-10-03T12:00:00")
        run("checkout", "-q", "main")
        p = t.project()
        rendered = spry.backlog_block(p, os.path.join(p.spry, "BACKLOG.md"), local=spry.backlog_local(p))
        self.assertIn(f"| planning · since {spry.local_time(stamp('2026-10-02T10:00:00'))} |", rendered,
                      "every commit on the branch at its stage, as at the fork: the fork's time")
        with open(os.path.join(t.root, "notes.md"), "w", encoding="utf-8") as handle:
            handle.write("main moves on\n")
        run("add", "notes.md")
        run("commit", "-qm", "main moves", at="2026-10-08T10:00:00")
        for branch in ("sl-2-a", "sl-4-a"):
            run("checkout", "-q", branch)
            run("rebase", "-q", "main")
        calls = []
        real = spry.git
        spry.git = lambda root, *args, **kw: calls.append(args) or real(root, *args, **kw)
        try:
            run("checkout", "-q", "main")
            spry.ADDED_CACHE.clear()
            spry.backlog_added(t.project())
        finally:
            spry.git = real
        walked = [a for a in calls if "log" in a]
        self.assertTrue(walked and any(".." in x for x in walked[0]), f"back on main: only what it lacks — {walked}")
        with open(os.path.join(t.root, moved, "SL-3-a.md"), "w", encoding="utf-8") as handle:
            handle.write(slice_("SL-3", state="planned", covers="[]"))
        p = t.project()
        rendered = spry.backlog_block(p, os.path.join(p.spry, "BACKLOG.md"), local=spry.backlog_local(p))
        rows = {re.search(r"\[(SL-\d+) ", line).group(1): line for line in rendered.split("\n") if re.match(r"\| \d+ \| \[SL-", line)}
        self.assertIn(f"| building · since {spry.local_time(stamp('2026-10-04T10:00:00'))} |", rows["SL-2"],
                      "the commit that began the run at this stage, not the later one")
        self.assertIn(f"| planning · since {spry.local_time(stamp('2026-10-03T12:00:00'))} |", rows["SL-4"],
                      "rebased onto a later main: its own first commit, never the new fork's time")
        self.assertTrue(rows["SL-2"].endswith(f"| {spry.local_time(stamp('2026-10-01T10:00:00'))} |"))
        self.assertTrue(rows["SL-3"].endswith("| not committed |"))
        self.assertIn("| Unblocks | Added |", rendered)
        with open(os.path.join(t.root, ".spry", "view", "added.json"), encoding="utf-8") as handle:
            kept = json.load(handle)
        self.assertEqual(kept["added"]["SL-2"], stamp("2026-10-01T10:00:00"))
        run("add", "-A")
        run("commit", "-qm", "SL-3", at="2026-10-06T10:00:00")
        spry.ADDED_CACHE.clear()
        self.assertEqual(spry.backlog_added(t.project())["SL-3"], stamp("2026-10-06T10:00:00"), "only the new commit read")
        for page in (spry.backlog_block(p, os.path.join(p.spry, "BACKLOG.md")), spry.status(p, None)):
            self.assertNotIn("Added", page)
            self.assertNotIn("since 2026", page)
        spry.view(p)
        with open(os.path.join(t.root, ".spry", "view", "BACKLOG.md"), encoding="utf-8") as handle:
            self.assertNotIn("Added", handle.read(), "the local view stays as it is")
        bare = self.tree(**{"spry__BACKLOG.md": BACKLOG_PAGE, self.key(f"{S}/SL-2-a.md"): slice_("SL-2", state="planned")})
        self.assertIn("| — |", spry.backlog_block(bare.project(), os.path.join(bare.project().spry, "BACKLOG.md"),
                                                  local=spry.backlog_local(bare.project())), "no history to read")
        if os.name != "nt":  # serve builds no generated block on Windows yet
            page = self.get(t, "/spry/BACKLOG.md")[2].decode()
            self.assertIn("<th>Added</th>", page)
            self.assertIn("building · since", page)
        run("checkout", "-q", "sl-2-a")
        with open(slice_path, "w", encoding="utf-8") as handle:
            handle.write(text.replace("state: open\n", "state: open\nowner: A\nclosed_by: A\n"))
        p = t.project()
        rendered = spry.backlog_block(p, os.path.join(p.spry, "BACKLOG.md"), local=spry.backlog_local(p))
        self.assertIn("| closing · since not committed |", rendered)

    def test_the_patches_page_shows_each_patch_and_what_check_says_of_the_tool(self):
        tool = 'VERSION = "0.120.0"\nPATCHES = 1\nx = 3\n'
        patch = ("Why: our words\nUpstream: not yet\nModules: falsify.py\n\n--- a/spry/tool/spry.py\n"
                 "+++ b/spry/tool/spry.py\n@@ -1,3 +1,3 @@\n VERSION = \"0.120.0\"\n PATCHES = 0\n-x = 2\n+x = 3\n")
        config = dict(CONFIG, tool={"stock": "0" * 16, "patched": spry.tool_hash(tool)})
        t = self.tree(**{"spry__spry.config.json": json.dumps(config), "spry__tool__spry.py": tool,
                         "spry__tool__patches__01-three.patch": patch})
        page = self.get(t, "/-/patches")[2].decode()
        self.assertIn("Tool: <strong>0.120.0 +1 local patch</strong>", page)
        self.assertIn('<h2 id="three">01 · three <span class="badge open">changes a check</span> '
                      '<span class="badge open">not contributed yet</span></h2>', page)
        self.assertIn("<dt>Why</dt><dd>our words</dd>", page)
        self.assertIn('<span class="ddel">-x = 2</span>\n<span class="dadd">+x = 3</span>', page)
        self.assertIn('<a href="/-/patches">Patches</a>', page)
        self.assertNotIn('class="warn"', page)
        with open(os.path.join(t.root, "spry", "tool", "spry.py"), "a", encoding="utf-8") as handle:
            handle.write("y = 1\n")
        self.assertIn('<p class="warn">spry/tool/spry.py: edited and not saved as a patch', self.get(t, "/-/patches")[2].decode())
        self.assertNotIn("/-/patches", self.get(self.tree(), f"/{F}/README.md")[2].decode(), "no patches: no link")

    def test_the_qa_page_says_what_to_test_next(self):
        checks = ("---\ntitle: c\naudience: 4\n---\n# c\n\n## Scenarios\n\n"
                  "### AC-1 · One\n\n**Type** happy path · **Where** desk · **Ready** yes\n\n1. a → b\n\n"
                  "### AC-2 · Two\n\n**Type** negative · **Where** desk · **Ready** yes\n\n1. a → b\n\n"
                  "### AC-3 · Three\n\n**Type** negative · **Where** desk · **Ready** yes\n\n1. a → b\n\n"
                  "### AC-5 · Later\n\n**Type** boundary · **Where** desk · **Ready** no — waits for S-1\n\n1. a → b\n\n"
                  "## Check log\n\n| Date | AC | Scenario | Build | By | Result | Notes |\n|---|---|---|---|---|---|---|\n"
                  "| 2026-09-20 | AC-2 | Two | b1 | Q | pass | |\n"
                  "| 2026-10-05 | AC-3 | Three | b2 | Q | fail | see S-1 |\n")
        t = self.tree(**{self.key(f"{S}/README.md"): story("S-1", acs=("AC-1", "AC-2", "AC-3", "AC-4", "AC-5")),
                         self.key(f"{S}/SL-1-a.md"): slice_("SL-1", covers="[AC-1, AC-2, AC-3, AC-4]"),
                         self.key(f"{S}/checks.md"): checks, "src/a.test.ts": "nothing\n"})
        page = self.get(t, "/-/qa")[2].decode()
        self.assertIn('<a href="/-/qa">QA</a>', page)
        lists = {h: page.split(f"<h2>{h}</h2>")[1].split("<h2>")[0]
                 for h in ("Ready to test", "Failing", "Run again", "Needs scenarios", "Waiting")}
        self.assertIn("AC-1</td>", lists["Ready to test"])
        self.assertIn("AC-2</td>", lists["Run again"], "passed 2026-09-20, built again 2026-10-01")
        self.assertIn("AC-3</td>", lists["Failing"])
        self.assertIn('title="Title of S-1">S-1</a>', lists["Failing"].split("<td>")[4], "IDs in the notes link")
        self.assertIn("AC-4</td>", lists["Needs scenarios"])
        self.assertIn("Later", lists["Waiting"])
        for h, body in lists.items():
            self.assertEqual(body.count("<tr>") - 1, 1, h)

    def qa_tree(self, checks, s2_checks=None):
        s2 = f"{F}/S-2-t"
        return self.tree(**{self.key(f"{S}/README.md"): story("S-1", acs=("AC-1", "AC-2", "AC-3")),
                            self.key(f"{S}/SL-1-a.md"): slice_("SL-1", covers="[AC-1, AC-2, AC-3]"),
                            self.key(f"{S}/checks.md"): "---\ntitle: c\naudience: 4\n---\n# c\n\n## Scenarios\n\n" + checks,
                            self.key(f"{s2}/README.md"): story("S-2", acs=("AC-1",)),
                            self.key(f"{s2}/checks.md"): s2_checks, "src/a.test.ts": 'test("S-1/AC-2", () => {})\n'})

    def lists(self, page, *heads):
        return {h: page.split(f"<h2>{h}</h2>")[1].split("<h2>")[0] for h in heads}

    def test_a_scenario_shows_by_id_in_every_story_it_covers(self):
        t = self.qa_tree("### TS-1-1 · Lend and see it\n\n**Covers** AC-1, S-2/AC-1 · **Ready** yes\n\n1. a → b\n")
        page = self.get(t, "/-/qa")[2].decode()
        self.assertIn('checks.md#ts-1-1--lend-and-see-it">TS-1-1 · Lend and see it</a></td>', self.lists(page, "Ready to test")["Ready to test"])
        s2_box = self.lists(page, "By story")["By story"].split("<b>S-2</b>")[1]
        self.assertIn('checks.md#ts-1-1--lend-and-see-it">TS-1-1 · Lend and see it</a> <small>in S-1</small>', s2_box,
                      "a scenario of S-1 that covers S-2's criterion shows there, linked")
        self.assertEqual(self.get(t, "/-/item/TS-1-1")[3], {"Location": f"/{S}/checks.md#ts-1-1--lend-and-see-it"})
        self.assertEqual(self.get(t, "/-/item/TS-1-9")[0], 404)

    def test_a_scenario_covering_only_another_story_is_found_in_its_own(self):
        t = self.qa_tree("### TS-1-4 · Limit at the desk\n\n**Covers** S-2/AC-1 · **Ready** no — waits on SL-2\n\n1. a → b\n")
        self.assertEqual(self.get(t, "/-/item/TS-1-4")[3], {"Location": f"/{S}/checks.md#ts-1-4--limit-at-the-desk"})
        waiting = self.lists(self.get(t, "/-/qa")[2].decode(), "Waiting")["Waiting"]
        self.assertIn("TS-1-4 · Limit at the desk</a></td><td>S-2/AC-1</td>", waiting)

    def test_a_gherkin_block_is_highlighted(self):
        t = self.qa_tree("### TS-1-1 · Lend\n\n**Covers** AC-1\n\n```gherkin\n# a note\r\nScenario: lend\r\n  Given \"Kiran\" | 2 |\n```\n")
        doc = self.get(t, f"/{S}/checks.md")[2].decode()
        self.assertIn('<span class="gc"># a note</span>\n<span class="gk">Scenario:</span> lend\n  <span class="gk">Given</span> '
                      '<span class="gs">&quot;Kiran&quot;</span> <span class="gp">|</span> 2 <span class="gp">|</span>', doc)

    def test_the_qa_page_tells_a_test_from_nothing(self):
        page = self.get(self.qa_tree("### TS-1-1 · Lend\n\n**Covers** AC-1\n"), "/-/qa")[2].decode()
        lists = self.lists(page, "Needs scenarios", "No scenario, a test proves it")
        self.assertIn("AC-3</td>", lists["Needs scenarios"])
        self.assertNotIn("AC-2</td>", lists["Needs scenarios"], "a test proves it")
        self.assertIn("AC-2</td>", lists["No scenario, a test proves it"])
        self.assertIn("<code>src/a.test.ts</code>", lists["No scenario, a test proves it"])
        self.assertIn("<strong>2</strong> need scenarios, <strong>1</strong> more a test proves", page, "S-1/AC-3 and S-2/AC-1")

    def test_an_empty_checks_file_is_still_a_checks_file(self):
        page = self.get(self.qa_tree("", s2_checks="---\ntitle: c\naudience: 4\n---\n# c\n"), "/-/qa")[2].decode()
        self.assertIn('S-2-t/checks.md">checks.md</a>', self.lists(page, "By story")["By story"].split("<b>S-2</b>")[1])

    def key(self, rel):
        return rel.replace("/", "__")

    def test_item_page_has_fresh_blocks_and_links(self):
        t = self.tree()
        self.assertEqual(self.get(t, "/")[3], {"Location": "/spry/plan/README.md"})
        code, ctype, body, _ = self.get(t, f"/{F}/README.md")
        page = body.decode()
        self.assertEqual((code, ctype), (200, "text/html; charset=utf-8"))
        self.assertIn('href="S-1-s/README.md">S-1 Title of S-1</a>', page)  # the children block, built now
        self.assertIn('aria-current="page"', page)
        code, _, body, _ = self.get(t, f"/{S}/SL-1-a.md")
        self.assertIn('<a class="badge" href="https://github.com/o/r/pull/1">PR #1</a>', body.decode())
        self.assertIn(f'<a href="/{S}/README.md" title="Title of S-1">S-1/AC-1</a>', body.decode())

    def test_work_bar_on_items_and_the_home_page(self):
        home = "---\ntitle: Home\naudience: 2\n---\n# Home\n"
        t = self.tree(**{f"{F}/bugs/B-1-x/README.md".replace("/", "__"): item("B-1"), "spry__README.md": home})
        page = self.get(t, f"/{E}/README.md")[2].decode()
        self.assertIn('<i class="story" style="width:50.00%"></i>', page)
        self.assertNotIn('<i class="bug"', page, "an open bug leaves its part empty")
        self.assertIn('<b style="left:100%" title="stories 1 of 1"></b>', page)
        self.assertIn('aria-label="all work 1 of 2 (50%) · stories alone 1 of 1 (100%)"', page)
        self.assertNotIn('class="bar"', self.get(t, f"/{S}/README.md")[2].decode(), "no bar on a story")
        self.assertIn('aria-label="M-1 Title of M-1: all work 1 of 2', self.get(t, "/spry/README.md")[2].decode())

    def test_folders_items_and_search(self):
        t = self.tree()
        self.assertEqual(self.get(t, f"/{M}")[3], {"Location": f"/{M}/README.md"})
        self.assertEqual(self.get(t, "/-/item/S-1")[3], {"Location": f"/{S}/README.md"})
        self.assertEqual(self.get(t, "/-/item/S-9")[0], 404)
        self.assertIn("Member", self.get(t, "/-/search?q=borrows")[2].decode())
        self.assertIn("<pre><code>test(&quot;S-1/AC-1", self.get(t, "/src/a.test.ts")[2].decode())

    def test_nothing_outside_the_project_or_hidden(self):
        t = self.tree(**{".env": "SECRET=1"})
        os.makedirs(os.path.join(t.root, ".git"))
        with open(os.path.join(t.root, ".git", "config"), "w", encoding="utf-8") as handle:
            handle.write("x")
        os.symlink(os.path.join(t.root, ".git"), os.path.join(t.root, "gitlink"))
        os.symlink(os.path.join(t.root, ".env"), os.path.join(t.root, "envlink"))
        for path in ("/../etc/passwd", "/%2e%2e/x", "/.env", "/.git/config", "/spry/../../x", "/gitlink/config", "/envlink"):
            self.assertEqual(self.get(t, path)[0], 404, path)

    def test_listings_redirects_and_raw_files_run_no_script(self):
        t = self.tree(**{"docs__javascript:alert(1)": "x", "docs__evil.html": "<script>x</script>\xe9",
                         "docs__pic.svg": "<svg/>"})
        with open(os.path.join(t.root, "docs", "latin.html"), "wb") as handle:
            handle.write(b"<script>x</script>\xe9")
        page = self.get(t, "/docs/")[2].decode()
        if os.name != "nt":  # Windows takes `name:x` as a stream of the file `name`: no such file
            self.assertIn('href="./javascript%3Aalert%281%29"', page)
        self.assertEqual(self.get(t, "/%2Fdocs")[3], {"Location": "/docs/"})
        code, ctype, _, headers = self.get(t, "/docs/latin.html")
        self.assertEqual((ctype, headers), ("application/octet-stream", {"Content-Security-Policy": "sandbox; script-src 'none'"}))
        self.assertIn("&lt;script&gt;", self.get(t, "/docs/evil.html")[2].decode())
        self.assertEqual(self.get(t, "/docs/pic.svg")[1:4:2], ("image/svg+xml", {"Content-Security-Policy": "sandbox; script-src 'none'"}))

    def test_answers_only_on_localhost(self):
        import socket
        import urllib.error
        import urllib.request
        t = self.tree()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        import threading
        threading.Thread(target=spry.serve, args=(t.root, port, False, lambda *a: None), daemon=True).start()
        for _ in range(100):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/spry/plan/README.md") as response:
                    self.assertEqual(response.status, 200)
                break
            except (ConnectionError, urllib.error.URLError):
                import time
                time.sleep(0.05)
        request = urllib.request.Request(f"http://127.0.0.1:{port}/", headers={"Host": "evil.example"})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request)
        self.assertEqual(caught.exception.code, 403)
        caught.exception.close()


if __name__ == "__main__":
    unittest.main()
