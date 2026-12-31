"""Tests of the plan: status, links, IDs, claims; `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403
import argparse


class Status(Base):
    def key(self, rel):
        return rel.replace("/", "__")

    def done(self, t, ident):
        p = t.project()
        return p.done(p.items[ident])

    def test_rolls_up_when_everything_is_proven(self):
        t = self.tree()
        for ident in ("SL-1", "S-1", "F-1", "E-1", "M-1"):
            self.assertTrue(self.done(t, ident), ident)

    def test_story_not_done_without_proof(self):
        t = self.tree(**{"src/a.test.ts": "nothing\n"})
        self.assertFalse(self.done(t, "S-1"))
        self.assertFalse(self.done(t, "M-1"))

    def test_story_not_done_while_a_slice_is_open(self):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): slice_("SL-1", state="open")})
        self.assertFalse(self.done(t, "S-1"))

    def test_manual_pass_proves_and_a_later_fail_unproves(self):
        log = "---\ntitle: c\naudience: 4\n---\n# c\n\n## Check log\n\n| Date | AC | Build | By | Result | Notes |\n|---|---|---|---|---|---|\n| 2026-10-01 | AC-1 | x | Q | pass | |\n"
        t = self.tree(**{"src/a.test.ts": "nothing\n", f"{S}/checks.md".replace("/", "__"): log})
        self.assertTrue(self.done(t, "S-1"))
        t = self.tree(**{f"{S}/checks.md".replace("/", "__"): log + "| 2026-10-03 | AC-1 | y | Q | fail | |\n"})
        self.assertFalse(self.done(t, "S-1"), "a failed manual check outranks a test")

    def test_each_scenario_keeps_its_own_latest_run(self):
        head = ("---\ntitle: c\naudience: 4\n---\n# c\n\n## Scenarios\n\n### AC-1 · At the desk\n\n1. a → b\n\n"
                "### AC-1 · By post\n\n1. a → b\n\n## Check log\n\n"
                "| Date | AC | Scenario | Build | By | Result | Notes |\n|---|---|---|---|---|---|---|\n"
                "| 2026-10-01 | AC-1 | at the  desk | x | Q | fail | B-9 |\n"
                "| 2026-10-02 | AC-1 | By post | x | Q | pass | |\n")
        key = f"{S}/checks.md".replace("/", "__")
        t = self.tree(**{"src/a.test.ts": "nothing\n", key: head})
        self.assertFalse(self.done(t, "S-1"), "a pass of one scenario does not hide a failure of another")
        self.assertEqual(t.project().manual["S-1"]["AC-1"][:4], ("2026-10-01", "x", "Q", "fail"))
        t = self.tree(**{"src/a.test.ts": "nothing\n", key: head + "| 2026-10-03 | AC-1 | At the desk | y | Q | pass | |\n"})
        self.assertTrue(self.done(t, "S-1"))
        t = self.tree(**{"src/a.test.ts": "nothing\n", key: head + "| 2026-10-03 | AC-1 | | y | Q | pass | |\n"})
        self.assertTrue(self.done(t, "S-1"), "a row naming no scenario is a run of the whole criterion")
        t = self.tree(**{key: head + "| 2026-10-03 | AC-1 | By bus | y | Q | pass | |\n"})
        self.assertTrue(any("scenario `By bus`, and no scenario for AC-1" in p for p in t.problems()))

    def test_a_scenario_id_runs_every_criterion_it_covers(self):
        s2 = f"{F}/S-2-t"
        checks = ("---\ntitle: c\naudience: 4\n---\n# c\n\n## Scenarios\n\n### Before you start\n\nx\n\n"
                  "### TS-1-1 · Lend and see it on the card\n\n**Covers** AC-1, S-2/AC-2 · **Type** happy path · **Ready** yes\n\n"
                  "```gherkin\nScenario: lend\n  Given a member\n```\n\n"
                  "### TS-1-2 · Refused\n\n**Covers** AC-1 · **Ready** yes\n\n1. a → b\n\n"
                  "## Check log\n\n| Date | Scenario | Build | By | Result | Notes |\n|---|---|---|---|---|---|\n"
                  "| 2026-10-01 | TS-1-1 | x | Q | pass | |\n| 2026-10-01 | ts-1-2 | x | Q | fail | B-9 |\n")
        files = {"src/a.test.ts": "nothing\n", self.key(f"{S}/checks.md"): checks,
                 self.key(f"{s2}/README.md"): story("S-2", acs=("AC-1", "AC-2"))}
        t = self.tree(**files)
        p = t.project()
        self.assertEqual(t.problems(), [])
        self.assertEqual(p.manual["S-2"]["AC-2"][:4], ("2026-10-01", "x", "Q", "pass"), "a run counts in the other story too")
        self.assertEqual(p.manual["S-1"]["AC-1"][3], "fail", "the latest run of each scenario decides")
        self.assertEqual([(sc["id"], sc["acs"], sc["home"].id) for sc in p.scenarios["S-2"]], [("TS-1-1", ["AC-2"], "S-1")])
        self.assertIn("([checks](../S-1-s/checks.md))", p.proof(p.items["S-2"], "AC-2")[1])
        t = self.tree(**{**files, self.key(f"{S}/checks.md"): checks + "| 2026-10-02 | AC-1 | y | Q | pass | |\n"})
        self.assertTrue(self.done(t, "S-1"), "AC-n in the Scenario column runs the whole criterion")
        bad = (checks.replace("TS-1-2 · Refused", "TS-1-1 · Refused").replace("S-2/AC-2", "S-2/AC-7, S-9/AC-1")
               .replace("### Before you start", "### TS-3-1 · Elsewhere\n\n**Covers** AC-1\n\n### Nothing\n\n**Covers** none\n\n### Before you start")
               + "| 2026-10-03 | TS-1-9 | y | Q | pass | |\n| 2026-10-03 | | y | Q | pass | |\n")
        problems = self.tree(**{**files, self.key(f"{S}/checks.md"): bad}).problems()
        for said in ("TS-1-1 is already the scenario at line", "TS-3-1 is not an ID of S-1's scenarios — they are TS-1-<n>",
                     "scenario `Nothing` covers no criterion", "scenario covers S-2/AC-7, which S-2 does not have",
                     "scenario covers S-9/AC-1, and S-9 is not a story", "names scenario `TS-1-9`, and no scenario has that ID or name",
                     "names neither a scenario nor an AC"):
            self.assertTrue(any(said in x for x in problems), (said, problems))

    def test_qa_id_gives_each_scenario_an_id_and_old_rows_still_read(self):
        checks = ("---\ntitle: c\naudience: 4\n---\n# c\n\n## Scenarios\n\n### Before you start\n\nx\n\n"
                  "### TS-1-4 · Already\n\n**Covers** AC-1 · **Ready** yes\n\n1. a → b\n\n"
                  "### AC-1 · At the desk\n\n**Type** happy path · **Ready** yes\n\n1. a → b\n\n"
                  "### AC-1, AC-2 · Bare\n\n1. a → b\n\n### By post\n\n**Covers** AC-2 · **Ready** no — S-3\n\n1. a → b\n\n"
                  "### AC-1 · Noted\n\n**Covers** AC-2 (and the overdue rule) · **Ready** yes\n\n"
                  "## Check log\n\n| Date | AC | Scenario | Build | By | Result | Notes |\n|---|---|---|---|---|---|---|\n"
                  "| 2026-10-01 | AC-1 | at the desk | x | Q | pass | |\n| 2026-10-02 | AC-2 | By post | x | Q | fail | |\n")
        t = self.tree(**{self.key(f"{S}/README.md"): story("S-1", acs=("AC-1", "AC-2")), self.key(f"{S}/checks.md"): checks})
        said = spry.qa_ids(t.project(), t.project().items["S-1"])
        self.assertEqual([x.split(" — ")[0] for x in said], ["TS-1-5 · At the desk", "TS-1-6 · Bare", "TS-1-7 · By post", "TS-1-8 · Noted"])
        with open(os.path.join(t.root, S, "checks.md"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("### TS-1-5 · At the desk\n\n**Covers** AC-1 · **Type** happy path · **Ready** yes\n", text)
        self.assertIn("### TS-1-6 · Bare\n\n**Covers** AC-1, AC-2\n\n1. a → b", text)
        self.assertIn("### TS-1-7 · By post\n\n**Covers** AC-2 · **Ready** no — S-3", text)
        self.assertIn("### TS-1-8 · Noted\n\n**Covers** AC-1, AC-2 (and the overdue rule) · **Ready** yes", text, "a note on Covers stays")
        self.assertEqual(t.problems(), [])
        p = t.project()
        self.assertEqual((p.manual["S-1"]["AC-1"][3], p.manual["S-1"]["AC-2"][3]), ("pass", "fail"), "rows naming the old names still read")
        self.assertEqual(spry.qa_ids(p, p.items["S-1"]), [], "a second run changes nothing")

    def test_scenarios_read_as_before_ids_wherever_they_sit(self):
        s2 = f"{F}/S-2-t"
        mine = ("---\ntitle: c\naudience: 4\n---\n# c\n\n## Scenarios\n\n### Happy path\n\n**Covers** S-2/AC-1\n\n1. a → b\n\n"
                "### TS-1-4 · Both\n\n**Covers** AC-1, S-2/AC-1\n\n1. a → b\n\n"
                "## Edge cases\n\n### AC-1 · At closing time\n\n1. a → b\n\n**Type** negative · **Ready** no — waits on SL-2\n\n"
                "## Check log\n\n| Date | AC | Scenario | Build | By | Result | Notes |\n|---|---|---|---|---|---|---|\n"
                "| 2026-10-07 | | Happy path | x | M | fail | B-9 |\n| 2026-10-04 | AC-1 | at closing time | x | M | pass | |\n")
        theirs = ("---\ntitle: c\naudience: 4\n---\n# c\n\n## Scenarios\n\n### AC-1 · Happy path\n\n1. a → b\n\n"
                  "## Check log\n\n| Date | AC | Scenario | Build | By | Result | Notes |\n|---|---|---|---|---|---|---|\n"
                  "| 2026-10-08 | AC-1 | Happy path | x | M | pass | |\n")
        files = {self.key(f"{S}/checks.md"): mine, self.key(f"{s2}/README.md"): story("S-2"), self.key(f"{s2}/checks.md"): theirs}
        t = self.tree(**files)
        p = t.project()
        self.assertEqual(t.problems(), [])
        self.assertEqual(p.manual["S-2"]["AC-1"][3], "fail", "S-2's own Happy path passing does not hide S-1's failing")
        late = [sc for sc in p.scenarios["S-1"] if sc["name"] == "At closing time"][0]
        self.assertFalse(late["ready"], "Ready after the steps, and outside ## Scenarios, still read")
        self.assertIn("Happy path", [sc["name"] for sc in p.scenarios["S-1"]], "listed in its own story though it covers only S-2's")
        t = self.tree(**{**files, self.key(f"{S}/checks.md"): mine + "| 2026-10-09 | AC-1 | TS-1-4 | x | M | pass | |\n",
                         self.key(f"{s2}/checks.md"): theirs.replace("| pass |", "| fail |")})
        p = t.project()
        self.assertEqual([r["date"] for r in p.runs["S-2"]], ["2026-10-07", "2026-10-09", "2026-10-08"],
                         "named by ID, a row with an AC column still counts for every criterion its scenario covers")
        self.assertEqual(p.manual["S-2"]["AC-1"][:4], ("2026-10-08", "x", "M", "fail"), "the latest failing scenario decides")

    def test_dropped_children_are_not_counted(self):
        t = self.tree(**{f"{F}/S-2-x/README.md".replace("/", "__"): story("S-2", state="dropped")})
        self.assertTrue(self.done(t, "F-1"))

    def test_draft_is_never_done(self):
        t = self.tree(**{f"{F}/README.md".replace("/", "__"): item("F-1", state="draft")})
        self.assertFalse(self.done(t, "F-1"))

    def test_tasks_do_not_count_toward_parent(self):
        task = item("T-1")
        t = self.tree(**{f"{M}/tasks/T-1-x/README.md".replace("/", "__"): task})
        self.assertTrue(self.done(t, "M-1"))
        self.assertFalse(self.done(t, "T-1"))

    def test_tasks_and_bugs_count_in_the_work_not_the_done(self):
        t = self.tree(**{f"{M}/tasks/T-1-x/README.md".replace("/", "__"): item("T-1"),
                         f"{M}/tasks/T-1-x/SL-2-b.md".replace("/", "__"): slice_("SL-2"),
                         f"{F}/bugs/B-1-x/README.md".replace("/", "__"): item("B-1"),
                         f"{E}/tasks/T-2-x/README.md".replace("/", "__"): item("T-2", state="dropped")})
        p = t.project()
        self.assertTrue(p.done(p.items["M-1"]), "an open bug never unfinishes its milestone")
        self.assertEqual(p.work(p.items["M-1"]), {"story": (1, 1), "task": (1, 1), "bug": (0, 1)})
        self.assertEqual(p.progress(p.items["M-1"]), "1 of 1 epics done · stories 1 of 1 · all work 2 of 3 · 1 open bug")
        self.assertEqual(p.progress(p.items["F-1"]), "1 of 1 stories done · all work 1 of 2 · 1 open bug",
                         "no stories figure where the count is stories")
        self.assertEqual(spry.coverage_block(p, os.path.join(t.root, "spry", "COVERAGE.md")).count(
            "| All work: stories, tasks and bugs | 2 | 0 | 3 | 67% |"), 1)

    def test_no_work_figures_without_tasks_or_bugs(self):
        p = self.tree().project()
        self.assertEqual(p.progress(p.items["M-1"]), "1 of 1 epics done")

    def test_unknown_level(self):
        with self.assertRaises(SystemExit):
            spry.status(self.tree().project(), "chapter")

    def test_status_prints_tree(self):
        out = spry.status(self.tree().project(), None)
        self.assertIn("M-1 Title of M-1", out)
        self.assertIn("slice SL-1", out)

    def test_status_says_how_to_start_each_planned_slice(self):
        """CH-276/AC-5"""
        def planned(ident, extra):
            return slice_(ident, state="planned").replace("audience: 8\n", "audience: 8\n" + extra)
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): planned("SL-1", "risk: none\n"),
                         self.key(f"{S}/SL-2-b.md"): planned("SL-2", "risk: money\n"),
                         self.key(f"{S}/SL-3-c.md"): planned("SL-3", "risk: none\nblocked_by: [SL-1, SL-2]\n")})
        out = spry.status(t.project(), None, "S-1")
        lines = {i: next(line for line in out.split("\n") if f"slice {i} " in line) for i in ("SL-1", "SL-2", "SL-3")}
        self.assertTrue(lines["SL-1"].endswith(" · /spry:slice-open — routine, no estimate"), out)
        self.assertTrue(lines["SL-2"].endswith(" · /spry:slice-plan — `risk: money`"), out)
        self.assertTrue(lines["SL-3"].endswith(" · /spry:slice-open — routine, no estimate, after SL-1, SL-2"), out)
        self.assertEqual(out.count("Planning first"), 1)
        self.assertIn("/spry:slice-open", spry.status(t.project(), None, everything=True))
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): planned("SL-1", "risk: money\n")})
        self.assertNotIn("Planning first", spry.status(t.project(), None, "S-1"), "already the advice")

    def test_a_status_cut_above_the_slices_reads_no_advice(self):
        """CH-276/AC-5"""
        text = slice_("SL-1", state="planned").replace("audience: 8\n", "audience: 8\nrisk: none\nestimate_lines: 200\n")
        p = self.tree(**{self.key(f"{S}/SL-1-a.md"): text}).project()
        with unittest.mock.patch.object(spry, "estimate_correction", return_value={"n": 0}) as read_git:
            level = spry.status(p, "story")
            with unittest.mock.patch.object(spry, "STATUS_LINES", 3):
                cut = spry.status(p, None)
            self.assertEqual(read_git.call_count, 0)
            self.assertIn("/spry:slice-open", spry.status(p, None))
            self.assertEqual(read_git.call_count, 1)
        for out in (level, cut):
            self.assertNotIn("/spry:slice-", out)
            self.assertNotIn("Planning first", out)

    def test_a_big_plan_is_cut_to_the_levels_that_fit(self):
        original = spry.STATUS_LINES
        spry.STATUS_LINES = 3
        self.addCleanup(setattr, spry, "STATUS_LINES", original)
        p = self.tree().project()
        out = spry.status(p, None)
        self.assertNotIn("slice SL-1", out)
        self.assertIn("deeper: `status <ID>` for one branch", out)
        self.assertIn("slice SL-1", spry.status(p, None, everything=True))
        self.assertIn("slice SL-1", spry.status(p, None, "S-1"))
        self.assertTrue(spry.status(p, None, "S-1").startswith("S-1 "))


class Link(Base):
    def test_link_sets_and_adds_fields_and_refuses_a_non_number(self):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): slice_("SL-1", state="open")})
        path = spry.link_slice(t.project(), "SL-1", {"pr": "#42", "branch": "sl-1-a"})
        with open(path, encoding="utf-8") as handle:
            head = handle.read().split("\n---\n")[0]
        self.assertIn("pr: 42\n", head + "\n")
        self.assertIn("branch: sl-1-a", head)
        self.assertEqual(head.count("pr:"), 1)
        with self.assertRaises(SystemExit):
            spry.link_slice(t.project(), "SL-1", {"pr": "next"})
        with self.assertRaisesRegex(SystemExit, "link S-1 --issue"):
            spry.link_slice(t.project(), "SL-1", {"issue": "7"})

    def test_covers_under_a_bug_says_what_to_do(self):
        bug = item("B-1").replace("state: ready", "state: ready")
        t = self.tree(**{f"{S}/bugs/B-1-x/README.md".replace("/", "__"): bug,
                         f"{S}/bugs/B-1-x/SL-1-a.md".replace("/", "__"): slice_("SL-1")})
        self.assertProblem(t.problems(), "B-1 is a bug, not a story — leave `covers: []`")


class Work(Base):
    """What one person built: their closed slices in a range, under the item each builds."""
    T, S2 = f"{F}/tasks/T-1-t", f"{F}/S-2-x"

    def key(self, path):
        return path.replace("/", "__")

    def team_tree(self, **changes):
        return self.tree(**{"spry__spry.config.json": json.dumps(TEAM), **changes})

    def test_groups_closed_slices_newest_first_with_what_others_did_and_what_is_open(self):
        t = self.team_tree(**{
            self.key(f"{S}/SL-1-a.md"): owned(slice_("SL-1", closed="2026-10-02"), "Ravi"),
            self.key(f"{S}/SL-2-b.md"): owned(slice_("SL-2", closed="2026-10-04"), "Asha"),
            self.key(f"{S}/SL-6-f.md"): owned(slice_("SL-6", closed="2026-10-05"), ""),
            self.key(f"{self.T}/README.md"): item("T-1"),
            self.key(f"{self.T}/SL-3-c.md"): owned(slice_("SL-3", covers="[]", closed="2026-10-09"), "ravi"),
            self.key(f"{self.T}/SL-4-d.md"): owned(slice_("SL-4", covers="[]", closed="2026-09-20"), "Ravi"),
            self.key(f"{self.T}/SL-5-e.md"): owned(slice_("SL-5", covers="[]", closed=""), "Ravi"),
            self.key(f"{self.S2}/README.md"): story("S-2"),
            self.key(f"{self.S2}/SL-7-g.md"): owned(slice_("SL-7", state="open"), "Ravi")})
        report = spry.work(t.project(), "ravi-dev", "2026-10-01", "2026-10-31")
        self.assertEqual(report["owner"], "Ravi")
        self.assertEqual([(i["id"], [s["id"] for s in i["slices"]]) for i in report["items"]],
                         [("T-1", ["SL-3"]), ("S-1", ["SL-1"])])
        self.assertEqual(report["items"][1]["others"], {"": 1, "Asha": 1})
        self.assertEqual(report["items"][1]["part_of"], ["M-1 Title of M-1", "E-1 Title of E-1", "F-1 Title of F-1"])
        self.assertEqual([(s["id"], s["state"]) for s in report["in_progress"]], [("SL-7", "open")])
        self.assertEqual((report["unowned"], report["undated"]), (["SL-6"], ["SL-5"]))
        text = spry.work_text(report)
        self.assertIn("# Work by Ravi · 2026-10-01 to 2026-10-31\n\n2 slices closed, under 2 items.", text)
        self.assertIn("## S-1 Title of S-1\n\nstory · ", text)
        self.assertIn("- SL-1 Slice SL-1 — closed 2026-10-02\n- also closed here: 1 with no owner, 1 by Asha", text)
        self.assertIn("## In progress now\n\n- SL-7 Slice SL-7 — open · S-2 Title of S-2", text)
        self.assertIn("1 slice closed in this range names no owner, so may be missing here: SL-6", text)
        self.assertIn("1 of Ravi's closed slices has no `closed:` date and is left out: SL-5", text)

    def test_work_under_a_dropped_story_still_counts_and_a_claim_is_in_progress(self):
        t = self.team_tree(**{
            self.key(f"{S}/README.md"): story("S-1").replace("state: ready", "state: dropped"),
            self.key(f"{S}/SL-1-a.md"): owned(slice_("SL-1", closed="2026-10-02"), "Ravi"),
            self.key(f"{S}/SL-2-b.md"): owned(slice_("SL-2", state="dropped"), "Ravi"),
            self.key(f"{S}/SL-3-c.md"): owned(slice_("SL-3", state="closed", closed="2026-10-03"), "asha-k"),
            self.key(f"{self.S2}/README.md"): story("S-2"),
            self.key(f"{self.S2}/SL-4-d.md"): owned(slice_("SL-4", state="planned"), "Ravi").replace(
                "pr: 1\n", "pr: 1\nbranch: sl-4-d\n")})
        report = spry.work(t.project(), "Ravi", "2026-10-01", "2026-10-31")
        self.assertEqual([[s["id"] for s in i["slices"]] for i in report["items"]], [["SL-1"]])
        self.assertEqual(report["items"][0]["others"], {"Asha": 1})
        self.assertEqual([(s["id"], s["state"]) for s in report["in_progress"]], [("SL-4", "claimed")])

    def test_nobody_by_that_name_and_dates_that_are_not_dates(self):
        t = self.tree()
        self.assertIn("No slice names Bob as its owner. Owners: A.",
                      spry.work_text(spry.work(t.project(), "Bob", "2026-10-01", "2026-10-31")))
        for since, until in (("last week", "2026-10-31"), ("2026-02-31", "2026-10-31"), ("2026-10-31", "2026-10-01")):
            with self.assertRaises(SystemExit):
                spry.work(t.project(), "A", since, until)

    def test_cli_prints_text_or_json(self):
        t = self.tree()
        for extra, expect in (([], "## S-1 Title of S-1"), (["--json"], '"owner": "A"')):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(spry.main(["--root", t.root, "work", "A", "--since", "2026-10-01", *extra]), 0)
            self.assertIn(expect, out.getvalue())


class Owner(Base):
    """A slice's owner is who built it: set at open, required at merge, filled once from PRs for old slices."""

    def key(self, path):
        return path.replace("/", "__")

    def head(self, t, name="SL-1-a.md"):
        with open(os.path.join(t.root, S, name), encoding="utf-8") as handle:
            return handle.read().split("\n---\n")[0]

    def test_link_takes_a_member_by_name_or_login_and_refuses_anyone_else(self):
        t = self.tree(**{"spry__spry.config.json": json.dumps(TEAM),
                         self.key(f"{S}/SL-1-a.md"): owned(slice_("SL-1", state="open"), "")})
        with contextlib.redirect_stdout(io.StringIO()):
            spry.main(["--root", t.root, "link", "SL-1", "--owner", "RAVI-DEV"])
        self.assertIn("owner: Ravi", self.head(t))
        with self.assertRaises(SystemExit) as caught:
            spry.main(["--root", t.root, "link", "SL-1", "--owner", "Bob"])
        self.assertIn("Bob is not in team.members — one of: Asha, Ravi", str(caught.exception.code))

    def test_bare_owner_is_the_person_git_names_here(self):
        t = self.tree(**{"spry__spry.config.json": json.dumps(TEAM),
                         self.key(f"{S}/SL-1-a.md"): owned(slice_("SL-1", state="open"), "")})
        run = git_repo(t.root)
        run("config", "user.name", "Someone Else")
        run("config", "user.email", "asha-k@example.com")
        with contextlib.redirect_stdout(io.StringIO()):
            spry.main(["--root", t.root, "link", "SL-1", "--owner"])
        self.assertIn("owner: Asha", self.head(t))
        run("config", "user.email", "x@example.com")
        with self.assertRaises(SystemExit) as caught:
            spry.main(["--root", t.root, "link", "SL-1", "--owner"])
        self.assertIn("match no one in team.members", str(caught.exception.code))
        solo = self.tree(**{self.key(f"{S}/SL-1-a.md"): owned(slice_("SL-1", state="open"), "")})
        git_repo(solo.root)("config", "user.name", "Chetan")
        self.assertEqual(spry.whoami(solo.project()), "Chetan")

    def test_check_warns_on_an_open_slice_and_merge_check_blocks_a_closed_one_without_an_owner(self):
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): owned(slice_("SL-1", state="open"), "<name>")})
        warnings = [str(p) for p in spry.check(t.project()) if p.level == "warning"]
        self.assertProblem(warnings, "open without an `owner:`")
        t = self.tree(**{self.key(f"{S}/SL-1-a.md"): owned(slice_("SL-1"), "")})
        self.assertIn(("block", "no `owner:` — who built it: `link SL-1 --owner`"), spry.merge_check(t.project(), "SL-1"))
        self.assertIn(("ok", "built by A"), spry.merge_check(self.tree().project(), "SL-1"))


class Branch(Base):
    """Generated blocks on a branch: only the main branch gets them."""

    def setUp(self):
        self.t = self.tree(**{"spry__BACKLOG.md": BACKLOG_PAGE})
        spry.index(self.t.project(), dry=False)
        self.run_git = git_repo(self.t.root)
        self.run_git("switch", "-qc", "sl-9-x")
        self.feature = os.path.join(self.t.root, F, "README.md")

    def drift(self):
        return [(os.path.basename(p), name) for p, name, _, _ in spry.block_drift(self.t.project(), "main")]

    def test_a_block_the_branch_changed_is_refused_and_restored(self):
        with open(self.feature, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.feature, "w", encoding="utf-8") as handle:
            handle.write(text.replace("| ready |", "| draft |") + "\nWritten on the branch.\n")
        self.assertEqual(self.drift(), [("README.md", "children")])
        project = self.t.project()
        spry.changed_blocks(project, "main")
        self.assertTrue(any("`spry:children` block differs from main" in str(p) for p in project.problems))
        self.assertEqual(spry.restore_blocks(self.t.project(), "main"), [f"{F}/README.md"])
        with open(self.feature, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), text + "\nWritten on the branch.\n")

    def test_main_branch_merged_in_is_not_drift(self):
        self.run_git("switch", "-q", "main")
        with open(self.feature, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.feature, "w", encoding="utf-8") as handle:
            handle.write(text.replace("| ready |", "| draft |"))
        self.run_git("commit", "-qam", "chore(spry): refresh progress")
        self.run_git("switch", "-q", "sl-9-x")
        self.run_git("merge", "-q", "main")
        self.run_git("switch", "-q", "main")
        with open(self.feature, "w", encoding="utf-8") as handle:
            handle.write(text.replace("| ready |", "| dropped |"))
        self.run_git("commit", "-qam", "chore(spry): refresh progress again")
        self.run_git("switch", "-q", "sl-9-x")
        self.assertEqual(self.drift(), [])

    def test_view_writes_both_pages_and_skips_when_nothing_relevant_changed(self):
        written = spry.view(self.t.project())
        self.assertEqual(written, [".spry/view/BACKLOG.md", ".spry/view/COVERAGE.md", ".spry/view/DONE.md"])
        with open(os.path.join(self.t.root, ".spry/view/COVERAGE.md"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("by `spry plan backlog --write`. Not committed.", text)
        self.assertIn("(../../spry/plan/M-1-m/README.md)", text)
        with open(os.path.join(self.t.root, "notes.txt"), "w", encoding="utf-8") as handle:
            handle.write("x")
        self.run_git("add", "-A")
        self.run_git("commit", "-qm", "notes")
        self.assertEqual(spry.view(self.t.project(), since="HEAD~1"), [])
        self.assertEqual(len(spry.view(self.t.project(), since="HEAD~1~1~1")), 3)

    def test_hooks_install_keep_others_and_remove(self):
        os.makedirs(os.path.join(self.t.root, "spry", "tool"))
        shutil.copy(spry.__file__, os.path.join(self.t.root, "spry", "tool", "spry.py"))
        hooks = os.path.join(self.t.root, ".git", "hooks")
        with open(os.path.join(hooks, "post-merge"), "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\necho mine\n")
        out = spry.hooks(self.t.project())
        self.assertEqual(out[0], "wrote: post-checkout")
        self.assertTrue(out[1].startswith("kept: post-merge is not spry's"))
        with open(os.path.join(hooks, "post-checkout"), encoding="utf-8") as handle:
            self.assertIn("view --since \"$since\"", handle.read())
        self.run_git("switch", "-q", "main")
        self.assertTrue(os.path.isfile(os.path.join(self.t.root, ".spry/view/BACKLOG.md")))
        self.assertEqual(spry.hooks(self.t.project(), remove=True), ["removed: post-checkout"])
        self.assertTrue(os.path.isfile(os.path.join(hooks, "post-merge")))


class History(Base):
    KEPT = "> writ slice summary, as written.\n\n# Slice SL-WD2 — summary\n\nA patron can rotate [x](nope.md) the signing secret.\n"

    def test_check_skips_kept_history(self):
        t = self.tree(**{"spry__history__writ__slices__SL-WD2.md": self.KEPT})
        self.assertEqual(t.problems(), [])

    def test_find_lists_history_after_current_documents(self):
        t = self.tree(**{"spry__history__writ__slices__SL-WD2.md": self.KEPT,
                         "spry__knowledge__secrets.md": "---\ntitle: Secrets\nsummary: s\naudience: 6\n---\n# Secrets\n\n## Rotate\n\nRotate the signing secret.\n"})
        hits = spry.find(t.project(), "signing secret")
        self.assertEqual(hits[0][0], "spry/knowledge/secrets.md")
        self.assertEqual(hits[-1][0], "spry/history/writ/slices/SL-WD2.md")
        self.assertTrue(hits[-1][2].startswith("history · "))


class Related(Base):
    def test_open_slice_on_same_files(self):
        t = self.tree(**{
            f"{S}/SL-1-a.md".replace("/", "__"): slice_("SL-1", state="open", plan="- `src/loans/lend.ts` — x\n"),
            f"{S}/SL-2-b.md".replace("/", "__"): slice_("SL-2", state="planned", plan="- `src/loans/lend.ts` — y\n"),
        })
        out = spry.related(t.project(), os.path.join(t.root, S, "SL-2-b.md"))
        self.assertIn("SL-1 Slice SL-1", out)
        self.assertIn("same files: src/loans/lend.ts", out)
        self.assertIn("## Parents\n- S-1", out)


class WaitsBuilt(Base):
    """A line that waits, *until* or *once*, for an item whose slices are all closed."""

    STORY = S.rsplit("/", 1)[0] + "/S-9-waits"

    def waiting(self, line, state="ready", **more):
        head = f"---\nid: S-9\ntitle: Waits\nstate: {state}\nowner: A\naudience: 3\n---\n# S-9 · Waits\n\n"
        files = {f"{self.STORY}/README.md": head + "## Notes\n\n" + line + "\n"}
        p = self.tree(**{k.replace("/", "__"): v for k, v in {**files, **more}.items()}).project()
        return p, [(w, d.id, closed) for _n, w, d, closed in spry.waits_built(p, p.items["S-9"])]

    def test_until_and_once_a_built_item(self):
        p, found = self.waiting("- The button prints today's receipt until S-1 Lend a book builds that sheet.")
        self.assertEqual(found, [("until", "S-1", ["SL-1"])])
        said = [q for q in spry.check(p) if "what it waits for is built" in str(q)]
        self.assertEqual([q.level for q in said], ["warning"])
        self.assertIn("says \"until S-1\", and S-1's slices are closed (SL-1)", str(said[0]))
        self.assertIn("## Already built", spry.brief(p, "S-9"), "a story's own brief says it")
        self.assertEqual(self.waiting("- Shown once SL-1 lands.")[1], [("once", "SL-1", ["SL-1"])])

    def test_what_is_history_or_not_built_yet_is_left_alone(self):
        for line in ("- Moved after S-1.", "- Checked 2026-10-20 against: S-7; no overlap once S-1 is done.",
                     "```\nuntil S-1\n```", "- Until S-9 itself.", "- Until S-404 lands.", "<!-- until S-1 -->"):
            self.assertEqual(self.waiting(line)[1], [], line)
        self.assertEqual(self.waiting("- Until S-1 lands.", state="dropped")[1], [])
        open_too = {f"{S}/SL-2-b.md": slice_("SL-2", state="open")}
        self.assertEqual(self.waiting("- Until S-1 lands.", **open_too)[1], [], "one of its slices is still open")
        mine = {f"{self.STORY}/SL-3-c.md": slice_("SL-3")}
        self.assertEqual(self.waiting("- Until S-1 lands.", **mine)[1], [], "an item already built itself")

    def test_a_slice_s_brief_reads_its_parent_too(self):
        p, _found = self.waiting("- Plain until S-1 lands.", **{f"{self.STORY}/SL-3-c.md": slice_("SL-3", state="planned")})
        self.assertIn(f"`{self.STORY}/README.md:", spry.brief(p, "SL-3", skill="slice-plan").split("## Already built")[1])


class Next(Base):
    def test_a_folder_that_failed_to_load_keeps_its_number(self):
        t = self.tree(**{f"{F}/S-7-broken/notes.txt".replace("/", "__"): "x"})
        self.assertEqual(spry.next_id(t.project(), "story"), "S-8")

    def test_next(self):
        p = self.tree().project()
        self.assertEqual(spry.next_id(p, "story"), "S-2")
        self.assertEqual(spry.next_id(p, "bug"), "B-1")


class New(Base):
    def tree_with_process(self):
        t = self.tree()
        shutil.copytree(os.path.join(REPO, "plugins", "spry", "process"), os.path.join(t.root, "spry", "process"))
        return t

    def test_creates_each_type_in_its_place(self):
        t = self.tree_with_process()
        made = {
            "story": spry.new_item(t.project(), "story", "F-1", "Refuse at the limit", "Asha"),
            "slice": spry.new_item(t.project(), "slice", "S-1", "Second slice"),
            "task": spry.new_item(t.project(), "task", "M-1", "Set up CI"),
            "bug": spry.new_item(t.project(), "bug", "F-1", "Wrong date"),
            "decision": spry.new_item(t.project(), "decision", None, "Keep it", today="2026-10-08"),
        }
        rel = {k: os.path.relpath(v, t.root).replace(os.sep, "/") for k, v in made.items()}
        self.assertEqual(rel["story"], f"{F}/S-2-refuse-at-the-limit/README.md")
        self.assertEqual(rel["slice"], f"{S}/SL-2-second-slice.md")
        self.assertEqual(rel["task"], f"{M}/tasks/T-1-set-up-ci/README.md")
        self.assertEqual(rel["bug"], f"{F}/bugs/B-1-wrong-date/README.md")
        self.assertEqual(rel["decision"], "spry/knowledge/decisions/D-1-keep-it.md")
        with open(made["story"], encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("id: S-2\ntitle: Refuse at the limit\nstate: draft\nowner: Asha", text)
        self.assertIn("# S-2 · Refuse at the limit", text)
        self.assertEqual(t.problems(), [], "a fresh draft and a planned slice pass check")

    def test_documents_without_ids(self):
        t = self.tree_with_process()
        p = t.project()
        checks = spry.new_item(p, "checks", "S-1", "x")
        self.assertEqual(os.path.relpath(checks, t.root).replace(os.sep, "/"), f"{S}/checks.md")
        with open(checks, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("# Checks · S-1 · Title of S-1", text)
        self.assertIn("### TS-1-1 · <short name>", text, "the first scenario gets its ID")
        conv = spry.new_item(p, "convention", None, "Domain code")
        self.assertEqual(os.path.relpath(conv, t.root).replace(os.sep, "/"), "spry/knowledge/conventions/domain-code.md")
        self.assertTrue(os.path.isfile(os.path.join(t.root, "spry/knowledge/conventions/INDEX.md")))
        ext = spry.new_item(p, "external", None, "Lookups are rate-limited", dependency="Open Library", today="2026-10-08")
        self.assertEqual(os.path.relpath(ext, t.root).replace(os.sep, "/"), "spry/knowledge/external/open-library/lookups-are-rate.md")
        with open(ext, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("dependency: Open Library", text)
        self.assertIn("observed: 2026-10-08", text)
        with open(os.path.join(t.root, "spry/knowledge/external/open-library/INDEX.md"), encoding="utf-8") as handle:
            self.assertIn("# Open Library", handle.read())
        with self.assertRaisesRegex(SystemExit, "kit addon audit"):
            spry.new_item(p, "audit", None, "Security audit — M-1", today="2026-10-08")
        shutil.copytree(os.path.join(REPO, "plugins", "spry-audit", "process"), os.path.join(t.root, "spry", "process"),
                        dirs_exist_ok=True)   # the audit add-on taken
        audit = spry.new_item(p, "audit", None, "Security audit — M-1", today="2026-10-08")
        self.assertEqual(os.path.relpath(audit, t.root).replace(os.sep, "/"), "spry/knowledge/audits/2026-10-08-security-audit-m-1.md")
        with self.assertRaises(SystemExit):
            spry.new_item(p, "external", None, "x")
        with self.assertRaises(SystemExit):
            spry.new_item(p, "checks", "F-1", "x")

    def test_scenario_for_a_missing_criterion(self):
        checks = ("---\ntitle: c\naudience: 4\n---\n# c\n\n## Scenarios\n\n### AC-1 · fine\n\n### AC-5 · gone\n\n"
                  "### AC-1, AC-6 · second named\n")
        t = self.tree(**{f"{S}/checks.md".replace("/", "__"): checks})
        problems = t.problems()
        self.assertTrue(any("scenario for AC-5" in p for p in problems), problems)
        self.assertTrue(any("scenario for AC-6" in p for p in problems), "every AC a heading names is checked")
        self.assertFalse(any("AC-1" in p for p in problems), problems)

    def test_refuses_wrong_parent(self):
        t = self.tree_with_process()
        with self.assertRaises(SystemExit):
            spry.new_item(t.project(), "story", "M-1", "x")
        with self.assertRaises(SystemExit):
            spry.new_item(t.project(), "slice", "F-1", "x")

    def test_slug(self):
        self.assertEqual(spry.slugify("Lend a book — at the Desk!"), "lend-a-book-at-the")
        self.assertLessEqual(len(spry.slugify("word " * 30)), 20)


class PrBody(Base):
    def test_work_order_without_guides(self):
        text = slice_("SL-1").replace("### Plan\n", "### Plan\n\n<!-- guide: one bullet per file -->\n- `a.ts` — x\n")
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): text})
        body = spry.pr_body(t.project(), "SL-1")
        self.assertTrue(body.startswith("**SL-1 Slice SL-1** · S-1 Title of S-1"))
        self.assertIn("## Work order", body)
        self.assertIn("- `a.ts` — x", body)
        self.assertNotIn("guide", body)


    def test_reviewer_page_comes_first(self):
        text = slice_("SL-1").replace("### Plan", "### Plan\n\n- x\n\n## Close summary\n\n### Falsify\n\n"
                                      "| Control | Mutation | Expect | Result |\n|---|---|---|---|\n"
                                      "| g | m | S-1/AC-1 | caught |\n| h | m | S-1/AC-1 | survived — logged only |\n\n### Plan2")
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): text})
        body = spry.pr_body(t.project(), "SL-1")
        self.assertLess(body.index("## For the reviewer"), body.index("## Work order"))
        self.assertIn("- `S-1/AC-1` — x · y · z — 1 test", body)
        self.assertIn("- **Falsify:** 1 of 2 caught\n  - `h` — survived — logged only", body)

    def test_a_body_too_long_to_read_gives_its_falsify_table_as_counts(self):
        pad = "x" * 300
        rows = ([f"| c{n} | {pad} | S-1/AC-1 | caught |" for n in range(150)] +
                [f"| b{n} | {pad} | S-1/AC-1 | survived — survived at main too |" for n in range(30)] +
                [f"| s{n} | {pad} | S-1/AC-1 | survived — logged only |" for n in range(60)])
        table = "| Control | Mutation | Expect | Result |\n|---|---|---|---|\n" + "\n".join(rows)
        text = slice_("SL-1").replace("### Plan", "### Plan\n\n- x\n\n## Close summary\n\n### Falsify \n\n"
                                      + table + "\n\n### After\n\n- kept")
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): text})
        body = spry.pr_body(t.project(), "SL-1")
        self.assertLess(len(body.encode("utf-8")), spry.PR_BODY_MAX)
        self.assertIn("- **Falsify:** 150 of 240 caught\n  - 30 survived on the base branch too", body)
        self.assertIn("  - `s49` — survived — logged only\n  - and 10 more not caught, in the slice's Falsify table", body)
        self.assertNotIn("`s50`", body)
        self.assertIn("### Falsify\n\n- 240 rows, left out of a body too long to hold them", body)
        self.assertNotIn(pad, body)
        self.assertIn("### After\n\n- kept", body)
        small = text.replace(table, "| Control | Mutation | Expect | Result |\n|---|---|---|---|\n" + "\n".join(rows[-3:]))
        t2 = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): small})
        self.assertIn(pad, spry.pr_body(t2.project(), "SL-1"))


class OrderLocal(Base):
    """CH-212 under `mint: local`: `spry order` writes in this tree, for the person to commit."""

    def test_order_writes_in_the_tree_and_lists(self):
        t = self.tree(**{f"{S}/SL-2-b.md".replace("/", "__"): slice_("SL-2", state="planned").replace("pr: 1\n", "pr: 1\norder: 1\n")})
        rows = spry.order_items(t.project(), ["S-1"])
        self.assertEqual(rows, [("S-1", 1), ("SL-2", 2)])
        project = t.project()
        self.assertEqual((project.items["S-1"].fm["order"], project.items["SL-2"].fm["order"]), ("1", "2"))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            spry.cmd_order(project, argparse.Namespace(items=[]))
        self.assertTrue(out.getvalue().startswith("1. S-1 Title of S-1"), out.getvalue())

    def test_items_that_shared_an_order_still_share_one(self):
        t = self.tree(**{f"{S}/README.md".replace("/", "__"): story("S-1").replace("owner: A\n", "owner: A\norder: 2\n"),
                         f"{F}/tasks/T-1-t/README.md".replace("/", "__"): item("T-1", extra="order: 2\n"),
                         f"{F}/bugs/B-1-b/README.md".replace("/", "__"): item("B-1", check=False)})
        self.assertEqual(sorted(spry.order_items(t.project(), ["B-1"])), [("B-1", 1), ("S-1", 2), ("T-1", 2)])


class Shared(unittest.TestCase):
    """`mint: main` — two clones of one remote: IDs taken and slices claimed on the remote main branch."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(rmtree, self.tmp, True)
        self.remote = os.path.join(self.tmp, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", self.remote], check=True)
        files = base()
        files["spry/spry.config.json"] = json.dumps({**CONFIG, "mint": "main"})
        files[f"{S}/SL-2-b.md"] = slice_("SL-2", state="planned", check=False)
        seed = Tree(files).root
        self.addCleanup(rmtree, seed, True)
        shutil.copytree(os.path.join(REPO, "plugins", "spry", "process"), os.path.join(seed, "spry", "process"))
        run = git_repo(seed)
        run("push", "-q", self.remote, "main")
        self.a, self.b = self.clone("a"), self.clone("b")

    def clone(self, name):
        root = os.path.join(self.tmp, name)
        subprocess.run(["git", "clone", "-q", self.remote, root], check=True)
        for key, value in (("user.email", "t@t"), ("user.name", name)):
            self.git(root, "config", key, value)
        return root

    def git(self, root, *args):
        return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()

    def remote_head(self):
        return self.git(self.remote, "rev-parse", "main")

    def worktrees(self, root):
        return len(self.git(root, "worktree", "list").splitlines())

    def refused(self, call):
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stderr(io.StringIO()):
            call()
        return str(caught.exception.code)

    def test_order_is_one_commit_on_the_main_branch_and_keeps_the_rest_in_their_places(self):
        """CH-212: the items named go first; items that already had an `order:` follow in theirs."""
        spry.order_items(spry.Project(self.a), ["SL-2"])
        before = self.remote_head()
        rows = spry.order_items(spry.Project(self.b), ["S-1", "F-1"])
        self.assertEqual(rows, [("S-1", 1), ("F-1", 2), ("SL-2", 3)])
        self.assertEqual(self.git(self.remote, "rev-list", "--count", f"{before}..main"), "1")
        self.assertEqual(self.git(self.remote, "log", "-1", "--format=%s", "main"), "docs(plan): order S-1, F-1")
        shown = self.git(self.remote, "show", f"main:{S}/SL-2-b.md")
        self.assertIn("\norder: 3\n", shown)
        self.assertIn("\norder: 1\n", self.git(self.b, "show", f"HEAD:{S}/README.md"))   # brought here
        self.assertIn("already in that order", self.refused(lambda: spry.order_items(spry.Project(self.b), ["S-1", "F-1"])))
        self.assertIn("no item S-9", self.refused(lambda: spry.order_items(spry.Project(self.b), ["S-9"])))
        self.assertIn("named twice", self.refused(lambda: spry.order_items(spry.Project(self.b), ["S-1", "S-1"])))

    def test_a_pattern_is_minted_on_the_main_branch_like_a_decision(self):
        first = spry.mint(spry.Project(self.a), "pattern", None, "Result instead of throw")
        second = spry.mint(spry.Project(self.b), "pattern", None, "Lend table")
        self.assertTrue(first.endswith("P-1-result-instead-of.md"), first)
        self.assertTrue(second.endswith("P-2-lend-table.md"), second)
        tree = self.git(self.remote, "ls-tree", "-r", "--name-only", "main", "spry/knowledge/patterns")
        self.assertEqual(tree.split("\n"), ["spry/knowledge/patterns/P-1-result-instead-of.md",
                                             "spry/knowledge/patterns/P-2-lend-table.md"])

    def test_two_sessions_at_once_get_different_numbers_with_one_retry(self):
        self.git(self.a, "switch", "-qc", "sl-7-a")
        self.git(self.b, "switch", "-qc", "sl-8-b")
        real, raced, made = spry.git, [], {}

        def git(root, *args, **kw):
            if "push" in args and not raced:
                raced.append(True)  # b takes a number between a's commit and a's push
                made["b"] = spry.mint(spry.Project(self.b), "task", "M-1", "Second")
            return real(root, *args, **kw)

        spry.git = git
        self.addCleanup(setattr, spry, "git", real)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            made["a"] = spry.mint(spry.Project(self.a), "task", "M-1", "First")
        self.assertIn("trying again (1/5)", err.getvalue())
        self.assertEqual(err.getvalue().count("trying again"), 1)
        self.assertEqual((os.path.basename(os.path.dirname(made["b"])), os.path.basename(os.path.dirname(made["a"]))),
                         ("T-1-second", "T-2-first"))
        self.assertEqual((self.worktrees(self.a), self.worktrees(self.b)), (1, 1))
        for root, path in ((self.a, made["a"]), (self.b, made["b"])):
            with open(path, "a", encoding="utf-8") as handle:
                handle.write("\nFilled in on the branch.\n")
            self.git(root, "commit", "-qam", "fill")
        self.git(self.b, "push", "-q", "origin", "sl-8-b")
        self.git(self.a, "fetch", "-q")
        self.git(self.a, "switch", "-q", "main")
        self.git(self.a, "merge", "-q", "--ff-only", "origin/main")
        self.git(self.a, "merge", "-q", "--no-edit", "sl-7-a")
        self.git(self.a, "merge", "-q", "--no-edit", "origin/sl-8-b")
        self.assertEqual([str(p) for p in spry.check(spry.Project(self.a)) if p.level == "error"], [])

    def test_real_processes_at_once_in_two_worktrees_of_one_clone(self):
        tool = os.path.join(REPO, "plugins", "spry", "tool", "spry.py")
        made = []
        for round_ in range(3):
            roots = [os.path.join(self.tmp, f"w{round_}{n}") for n in "xy"]
            for n, root in enumerate(roots):
                self.git(self.a, "worktree", "add", "-q", "-b", f"sl-{round_}{n}-w", root, "origin/main")
            procs = [subprocess.Popen([sys.executable, tool, "--root", root, "new", "task", "--parent", "M-1",
                                       "--title", os.path.basename(root)], stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, text=True) for root in roots]
            for proc in procs:
                out, err = proc.communicate(timeout=120)
                self.assertEqual(proc.returncode, 0, err)
                made.append(out.strip().split("/tasks/")[1].split("-")[1])
            self.git(self.a, "fetch", "-q")
        self.assertEqual(sorted(made, key=int), [str(n) for n in range(1, 7)])
        self.assertEqual(self.worktrees(self.a), 7)

    def test_staged_files_or_a_main_branch_ahead_refuse_before_pushing(self):
        head = self.remote_head()
        with open(os.path.join(self.a, "notes.txt"), "w", encoding="utf-8") as handle:
            handle.write("x")
        self.git(self.a, "add", "notes.txt")
        self.assertIn("files are staged", self.refused(lambda: spry.mint(spry.Project(self.a), "task", "M-1", "X")))
        self.git(self.a, "commit", "-qm", "local only")
        self.assertIn("your `main` has commits", self.refused(lambda: spry.mint(spry.Project(self.a), "task", "M-1", "X")))
        self.assertEqual((self.remote_head(), self.worktrees(self.a)), (head, 1))

    def test_on_the_main_branch_the_new_item_arrives_fast_forward(self):
        path = spry.mint(spry.Project(self.a), "bug", "F-1", "Wrong date")
        self.assertTrue(os.path.isfile(path))
        self.assertEqual(self.git(self.a, "rev-parse", "HEAD"), self.remote_head())
        self.assertEqual(self.git(self.a, "log", "-1", "--format=%s"), "docs(plan): new B-1 Wrong date")

    def test_offline_or_refused_writes_nothing(self):
        head, before = self.remote_head(), self.git(self.a, "status", "--porcelain")
        self.git(self.a, "remote", "set-url", "origin", os.path.join(self.tmp, "nowhere.git"))
        self.assertIn("cannot fetch `main` from origin", self.refused(lambda: spry.mint(spry.Project(self.a), "task", "M-1", "X")))
        self.git(self.a, "remote", "set-url", "origin", self.remote)
        hook = os.path.join(self.remote, "hooks", "pre-receive")
        with open(hook, "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\necho protected >&2\nexit 1\n")
        os.chmod(hook, 0o755)
        self.assertIn("origin refused the push to `main`", self.refused(lambda: spry.mint(spry.Project(self.a), "task", "M-1", "X")))
        self.assertEqual((self.remote_head(), self.git(self.a, "status", "--porcelain")), (head, before))
        self.assertFalse(os.path.exists(os.path.join(self.a, M, "tasks")))
        self.assertEqual(self.worktrees(self.a), 1)

    def test_a_parent_not_yet_on_the_main_branch_is_refused(self):
        self.assertIn("F-9 is not on origin/main yet", self.refused(lambda: spry.mint(spry.Project(self.a), "story", "F-9", "X")))
        self.assertEqual(self.worktrees(self.a), 1)

    def branch_tip(self, branch):
        done = subprocess.run(["git", "rev-parse", "-q", "--verify", f"refs/heads/{branch}"], cwd=self.remote,
                              capture_output=True, text=True)
        return done.stdout.strip() or None

    def test_a_claim_is_the_slice_branch_on_the_remote_and_main_is_untouched(self):
        """CH-210: one push makes the slice's branch; the main branch gains nothing."""
        head = self.remote_head()
        self.assertEqual(spry.claim(spry.Project(self.a), "SL-2", owner="Asha", planner="a"), "sl-2-b")
        self.assertEqual(self.remote_head(), head)
        tip = self.branch_tip("sl-2-b")
        self.assertEqual(self.git(self.a, "rev-parse", "HEAD"), tip)
        self.assertEqual(self.git(self.remote, "log", "-1", "--format=%P", tip), head)
        self.assertEqual(self.git(self.a, "rev-parse", "--abbrev-ref", "@{u}"), "origin/sl-2-b")
        text = self.git(self.remote, "show", f"{tip}:{S}/SL-2-b.md")
        for field in ("branch: sl-2-b", "planned_by: a", "owner: Asha"):
            self.assertIn(field, text)
        message = self.git(self.remote, "log", "-1", "--format=%B", tip)
        self.assertTrue(message.startswith("docs(slice): claim SL-2 for sl-2-b"), message)
        self.assertRegex(message, r"Claim: [0-9a-f]{16}")
        said = self.refused(lambda: spry.claim(spry.Project(self.b), "SL-2"))
        self.assertIn("SL-2 is taken: `origin/sl-2-b` exists — Asha holds it", said)
        self.assertNotIn("stale", said)
        self.assertEqual(self.git(self.b, "branch", "--show-current"), "main")
        self.git(self.b, "fetch", "-q")
        project = spry.Project(self.b)
        self.assertEqual([row[0].id for row in spry.backlog(project)["progress"]], ["SL-2"])
        self.assertEqual(spry.release(spry.Project(self.b), "SL-2"), "sl-2-b")
        self.assertIsNone(self.branch_tip("sl-2-b"))
        self.assertEqual(self.remote_head(), head)
        self.assertEqual(spry.claim(spry.Project(self.b), "SL-2", switch=False), "sl-2-b")
        self.assertEqual(self.git(self.b, "branch", "--show-current"), "main")

    def test_two_claims_at_once_one_wins_and_the_same_commit_twice_is_refused(self):
        real, raced = spry.git, []

        def git(root, *args, **kw):
            if root == self.a and "push" in args and not raced:
                raced.append(True)   # b claims between a's claim commit and a's push
                spry.claim(spry.Project(self.b), "SL-2", switch=False)
            return real(root, *args, **kw)

        spry.git = git
        self.addCleanup(setattr, spry, "git", real)
        said = self.refused(lambda: spry.claim(spry.Project(self.a), "SL-2", switch=False))
        spry.git = real
        self.assertIn("SL-2 is taken: someone claimed `sl-2-b` on origin first — nothing written", said)
        tip = self.branch_tip("sl-2-b")
        self.assertEqual(self.git(self.b, "rev-parse", "sl-2-b"), tip)
        self.assertEqual(self.git(self.a, "branch", "--list", "sl-2-b"), "")
        self.git(self.a, "fetch", "-q", "origin", "sl-2-b")
        self.assertFalse(spry.push_claim(spry.Project(self.a), tip, "sl-2-b"), "`= [up to date]` is a refusal")
        self.assertEqual(self.branch_tip("sl-2-b"), tip)

    def test_release_deletes_a_bare_claim_and_refuses_one_that_holds_work(self):
        spry.claim(spry.Project(self.a), "SL-2")
        with open(os.path.join(self.a, "code.txt"), "w", encoding="utf-8") as handle:
            handle.write("work")
        self.git(self.a, "add", "code.txt")
        self.git(self.a, "commit", "-qm", "step 1")
        self.git(self.a, "push", "-q")
        said = self.refused(lambda: spry.release(spry.Project(self.b), "SL-2"))
        self.assertIn("SL-2 is being built: `origin/sl-2-b` holds 1 commit past its claim", said)
        self.assertIsNotNone(self.branch_tip("sl-2-b"))

    def test_a_stale_claim_is_marked_and_taken_with_the_work_kept(self):
        spry.claim(spry.Project(self.a), "SL-2", owner="Asha", planner="a")
        self.git(self.a, "commit", "-q", "--allow-empty", "-m", "step 1")
        self.git(self.a, "push", "-q")
        before = self.branch_tip("sl-2-b")
        said = self.refused(lambda: spry.take_stale(spry.Project(self.b), "SL-2", switch=False))
        self.assertIn("SL-2's claim is not stale: the last commit on `sl-2-b` is 0 h old, under claims.stale_after (72 h)", said)
        real = spry.commit_hours
        spry.commit_hours = lambda project, commit: 80.0
        self.addCleanup(setattr, spry, "commit_hours", real)
        self.assertIn("no commit on it for 80 h, past claims.stale_after (72 h) — `claim SL-2 --take-stale` takes it",
                      self.refused(lambda: spry.claim(spry.Project(self.b), "SL-2")))
        self.git(self.b, "fetch", "-q")
        project = spry.Project(self.b)
        stale = spry.claim_staleness(project)
        self.assertEqual(stale(project.items["SL-2"]), " · stale, 3 d idle — `claim SL-2 --take-stale`")
        page = spry.backlog_block(project, os.path.join(project.spry, "BACKLOG.md"), stale=stale)
        self.assertIn("stale, 3 d idle", page)
        self.assertNotIn("stale", spry.backlog_block(project, os.path.join(project.spry, "BACKLOG.md")))
        self.assertEqual(spry.take_stale(spry.Project(self.b), "SL-2", switch=False), ("sl-2-b", "Asha"))
        tip = self.branch_tip("sl-2-b")
        self.assertEqual(self.git(self.remote, "log", "-1", "--format=%P", tip), before)
        self.assertTrue(self.git(self.remote, "log", "-1", "--format=%s", tip)
                        .startswith("docs(slice): SL-2 stale claim taken from Asha by b"))
        self.assertIn("planned_by: b", self.git(self.remote, "show", f"{tip}:{S}/SL-2-b.md"))
        self.assertEqual(self.git(self.b, "rev-parse", "sl-2-b"), tip)

    def test_a_claim_that_switches_writes_down_what_was_untracked(self):
        """CH-269/AC-2: a claim pushed as a branch, and a stale one taken; not with `--no-switch`."""
        for root in (self.a, self.b):
            with open(os.path.join(root, "mine.txt"), "w", encoding="utf-8") as handle:
                handle.write("mine\n")
        spry.claim(spry.Project(self.a), "SL-2", owner="Asha", planner="a")
        self.assertEqual(spry.left_out(spry.Project(self.a)), ["mine.txt"])
        real = spry.commit_hours
        spry.commit_hours = lambda project, commit: 80.0
        self.addCleanup(setattr, spry, "commit_hours", real)
        spry.take_stale(spry.Project(self.b), "SL-2", switch=False)
        self.assertEqual(spry.before_all(spry.Project(self.b)), {})
        spry.take_stale(spry.Project(self.b), "SL-2")
        self.assertEqual(spry.left_out(spry.Project(self.b)), ["mine.txt"])

    def test_migrate_moves_claims_made_on_the_main_branch_to_their_branches(self):
        """An old claim — `planned` with `branch:` on the main branch — keeps its holder."""
        path = os.path.join(self.a, S, "SL-2-b.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(spry.set_fields(text, {"branch": "sl-2-b", "planned_by": "a"}))
        self.git(self.a, "commit", "-qam", "docs(slice): claim SL-2 for sl-2-b")
        self.git(self.a, "push", "-q", "origin", "main")
        head = self.remote_head()
        self.git(self.b, "pull", "-q", "--ff-only")
        self.assertIn("SL-2 is taken: claimed on `sl-2-b`", self.refused(lambda: spry.claim(spry.Project(self.b), "SL-2")))
        self.assertEqual(spry.migrate_claims(spry.Project(self.b)), [("SL-2", "sl-2-b", "claim branch pushed")])
        self.assertEqual(self.remote_head(), head)
        tip = self.branch_tip("sl-2-b")
        self.assertIn("Moved off `main` by `claim --migrate`.", self.git(self.remote, "log", "-1", "--format=%B", tip))
        self.assertEqual(spry.migrate_claims(spry.Project(self.b)),
                         [("SL-2", "sl-2-b", "its branch is on the remote already")])
        self.assertEqual(spry.release(spry.Project(self.b), "SL-2"), "sl-2-b")
        self.assertIsNone(self.branch_tip("sl-2-b"))
        self.assertIn("\nbranch:\n", self.git(self.remote, "show", f"main:{S}/SL-2-b.md"))

    def test_release_right_after_claim_frees_it_and_touches_nothing_else(self):
        """On the claim branch, the tree's copy names the branch; the old claim is read from main."""
        head = self.remote_head()
        spry.claim(spry.Project(self.a), "SL-2")
        said = io.StringIO()
        self.assertEqual(spry.release(spry.Project(self.a), "SL-2", say=lambda t: said.write(t)), "sl-2-b")
        self.assertIsNone(self.branch_tip("sl-2-b"))
        self.assertEqual(self.remote_head(), head)
        self.assertIn("still on `sl-2-b`: `git switch main`, then `git branch -D sl-2-b`", said.getvalue())
        self.assertEqual(self.git(self.a, "status", "--porcelain", "--", ".", ":!.spry"), "")
        self.assertIn("SL-2 is not held — no branch `sl-2-b` on origin",
                      self.refused(lambda: spry.release(spry.Project(self.b), "SL-2")))

    def test_release_refuses_when_it_cannot_read_the_branch(self):
        spry.claim(spry.Project(self.a), "SL-2")
        self.git(self.a, "commit", "-q", "--allow-empty", "-m", "step 1")
        self.git(self.a, "push", "-q")
        real = spry.fetch_branch
        spry.fetch_branch = lambda project, branch: False   # a network blip
        self.addCleanup(setattr, spry, "fetch_branch", real)
        self.assertIn("cannot fetch `sl-2-b` from origin — nothing released",
                      self.refused(lambda: spry.release(spry.Project(self.b), "SL-2")))
        self.assertIsNotNone(self.branch_tip("sl-2-b"))

    def test_a_claim_commit_amended_with_work_is_work(self):
        spry.claim(spry.Project(self.a), "SL-2")
        with open(os.path.join(self.a, "code.txt"), "w", encoding="utf-8") as handle:
            handle.write("work")
        self.git(self.a, "add", "code.txt")
        self.git(self.a, "commit", "-q", "--amend", "--no-edit")
        self.git(self.a, "push", "-q", "--force-with-lease")
        self.assertIn("holds 1 commit past its claim", self.refused(lambda: spry.release(spry.Project(self.b), "SL-2")))

    def test_a_slice_held_by_its_branch_counts_as_held_everywhere(self):
        spry.claim(spry.Project(self.a), "SL-2", switch=False)
        self.git(self.b, "fetch", "-q")
        project = spry.Project(self.b)
        s = project.items["SL-2"]
        self.assertFalse(spry.claimed(s), "main's copy still says planned with no branch")
        self.assertTrue(spry.held(project, s))
        self.assertEqual(spry.serve_mark(project, s), "open")
        self.assertEqual(spry.item_stage(project, s.parent), "in-progress")

    def test_once_its_work_order_is_published_a_claim_is_never_stale(self):
        spry.claim(spry.Project(self.a), "SL-2")
        path = os.path.join(self.a, S, "SL-2-b.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(spry.set_fields(text, {"state": "open"}))
        self.git(self.a, "commit", "-qam", "docs(slice): SL-2 work order")
        self.git(self.a, "push", "-q")
        real = spry.commit_hours
        spry.commit_hours = lambda project, commit: 500.0
        self.addCleanup(setattr, spry, "commit_hours", real)
        self.git(self.b, "fetch", "-q")
        project = spry.Project(self.b)
        self.assertEqual(spry.claim_staleness(project)(project.items["SL-2"]), "")
        self.assertIn("SL-2's work order is published on `sl-2-b`",
                      self.refused(lambda: spry.take_stale(spry.Project(self.b), "SL-2", switch=False)))

    def test_claims_branch_gives_mint_local_the_same_lock(self):
        config = os.path.join(self.a, "spry", "spry.config.json")
        with open(config, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({**CONFIG, "mint": "local", "claims": {"branch": True}}))
        self.git(self.a, "commit", "-qam", "mint local")   # on main here, never pushed
        head = self.remote_head()
        self.assertEqual(spry.claim(spry.Project(self.a), "SL-2", switch=False), "sl-2-b")
        self.assertEqual(self.remote_head(), head)
        self.assertEqual(self.git(self.remote, "log", "-1", "--format=%P", "sl-2-b"), head,
                         "cut from origin/main: a commit only this clone has stays off the slice's branch")
        self.git(self.a, "branch", "-D", "sl-2-b")
        self.assertIn("`origin/sl-2-b` exists", self.refused(lambda: spry.claim(spry.Project(self.a), "SL-2", switch=False)))
        with open(config, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({**CONFIG, "mint": "local"}))
        self.git(self.a, "commit", "-qam", "no branch claims")
        self.assertEqual(spry.claim(spry.Project(self.a), "SL-2", switch=False), "sl-2-b")   # cut here, as before

    def test_link_to_another_branch_is_refused_while_the_slice_is_held(self):
        spry.claim(spry.Project(self.a), "SL-2", switch=False)
        self.git(self.b, "pull", "-q", "--ff-only")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = spry.main(["--root", self.b, "link", "SL-2", "--branch", "feature/other"])
        self.assertEqual(code, 1)
        self.assertIn("SL-2 is taken: `origin/sl-2-b` exists", err.getvalue())

    def test_a_bare_claim_names_its_owner_or_writes_nothing(self):
        """CH-90: a claim on the main branch always names who holds it."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            spry.main(["--root", self.a, "claim", "SL-2", "--no-switch"])
        self.assertEqual(out.getvalue().strip(), "SL-2 claimed by a on origin; branch `sl-2-b`")
        self.assertIn("planned_by: a\n", self.git(self.remote, "show", f"sl-2-b:{S}/SL-2-b.md"))  # CH-105
        spry.release(spry.Project(self.b), "SL-2")
        self.git(self.b, "branch", "-D", "sl-2-b") if self.git(self.b, "branch", "--list", "sl-2-b") else None
        self.git(self.a, "branch", "-D", "sl-2-b")
        config = os.path.join(self.a, "spry", "spry.config.json")
        with open(config, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({**TEAM, "mint": "main"}))
        head = self.remote_head()
        said = self.refused(lambda: spry.main(["--root", self.a, "claim", "SL-2", "--no-switch"]))
        self.assertIn("match no one in team.members — pass --owner <name>, one of: Asha, Ravi", said)
        self.assertEqual(self.remote_head(), head)

    def test_claim_reads_the_main_branch_and_refuses_an_existing_branch_before_pushing(self):
        spry.mint(spry.Project(self.b), "slice", "S-1", "Fresh")
        self.assertEqual(spry.claim(spry.Project(self.a), "SL-3", switch=False), "sl-3-fresh")  # a never pulled it
        head = self.remote_head()
        self.git(self.b, "branch", "sl-2-b")
        self.assertIn("a branch `sl-2-b` exists here", self.refused(lambda: spry.claim(spry.Project(self.b), "SL-2")))
        self.git(self.b, "push", "-q", "origin", "sl-2-b")
        self.git(self.b, "branch", "-D", "sl-2-b")
        self.assertIn("`origin/sl-2-b` exists", self.refused(lambda: spry.claim(spry.Project(self.a), "SL-2")))
        with open(os.path.join(self.a, "notes.txt"), "w", encoding="utf-8") as handle:
            handle.write("x")
        self.git(self.a, "add", "notes.txt")
        self.git(self.a, "commit", "-qm", "n")
        with open(os.path.join(self.a, "notes.txt"), "w", encoding="utf-8") as handle:
            handle.write("y")
        self.assertIn("uncommitted changes", self.refused(lambda: spry.claim(spry.Project(self.a), "SL-1")))
        self.assertEqual(self.remote_head(), head)

    def test_nothing_is_checked_out_no_hook_runs_and_the_git_config_is_unchanged(self):
        with open(os.path.join(self.a, "big.txt"), "w", encoding="utf-8") as handle:
            handle.write("not needed to take a number")
        self.git(self.a, "add", "big.txt")
        self.git(self.a, "commit", "-qm", "outside spry")
        self.git(self.a, "push", "-q", "origin", "main")
        fired = os.path.join(self.tmp, "fired")
        for name in ("post-checkout", "pre-commit", "post-commit", "pre-push"):
            hook = os.path.join(self.a, ".git", "hooks", name)
            with open(hook, "w", encoding="utf-8") as handle:
                handle.write(f"#!/bin/sh\necho {name} >> {fired}\n")
            os.chmod(hook, 0o755)
        config = self.git(self.a, "config", "--list", "--local")
        status, before = self.git(self.a, "status", "--porcelain"), self.remote_head()
        real, opened = spry.read, []

        def read(path):
            opened.append(path)
            return real(path)

        spry.read = read
        self.addCleanup(setattr, spry, "read", real)
        project = spry.Project(self.a, load=False)
        opened.clear()

        def step(names):
            self.assertEqual(names.project.config["mint"], "main")
            return None, "docs(plan): new T-1 Sparse", {f"{M}/tasks/T-1-sparse/README.md": "---\nid: T-1\n---\n"}

        _, commit, _ = spry.on_main(project, step)
        self.assertEqual(opened, [], "on_main opened a file in the tree")
        self.assertFalse(os.path.exists(fired), "a project hook ran")
        self.assertEqual(self.git(self.a, "config", "--list", "--local"), config)
        self.assertEqual(self.git(self.a, "status", "--porcelain"), status)
        self.assertEqual(self.remote_head(), commit)
        self.assertEqual(self.git(self.a, "show", f"{commit}:{M}/tasks/T-1-sparse/README.md"), "---\nid: T-1\n---")
        listed = self.git(self.a, "ls-tree", "-r", "--name-only", commit).splitlines()
        self.assertIn("big.txt", listed, "files outside spry/ stay in the commit")
        self.assertEqual(self.worktrees(self.a), 1)
        self.assertEqual(self.git(self.a, "log", "-1", "--format=%P", commit), before)

    def test_new_opens_only_the_files_it_needs(self):
        real, opened = spry.read, []

        def read(path):
            opened.append(os.path.relpath(path, self.a))
            return real(path)

        spry.read = read
        self.addCleanup(setattr, spry, "read", real)
        with contextlib.redirect_stdout(io.StringIO()):
            spry.main(["--root", self.a, "new", "task", "--parent", "M-1", "--title", "Fast"])
        self.assertEqual(opened, [os.path.join("spry", "spry.config.json")])
        self.assertTrue(os.path.isfile(os.path.join(self.a, M, "tasks", "T-1-fast", "README.md")))

    def test_a_template_names_the_next_level_of_this_project(self):
        folder = os.path.join(REPO, "plugins", "spry", "process", "templates")
        milestone, epic = (spry.read(os.path.join(folder, f"{k}.md")) for k in ("milestone", "epic"))
        full = ["milestone", "epic", "feature", "story"]
        self.assertEqual(spry.in_levels(milestone, "milestone", full), milestone)
        short = spry.in_levels(milestone, "milestone", ["milestone", "feature", "story"])
        self.assertNotIn("epic", short.lower())
        for text in ("## Features", "its features come later, one at a time, with /spry:plan feature", "Not features yet"):
            self.assertIn(text, short)
        self.assertIn("## Stories", spry.in_levels(epic, "epic", ["epic", "story"]))
        self.assertEqual(spry.in_levels("epics", "story", ["milestone", "story"]), "epics", "the last level has none below")
        self.assertEqual(spry.in_levels("epics", "task", full), "epics")

    def test_a_batch_is_one_commit_numbered_on_with_parents_from_the_same_batch(self):
        batch = os.path.join(self.tmp, "batch.json")
        with open(batch, "w", encoding="utf-8") as handle:
            json.dump([{"key": "f", "type": "feature", "parent": "E-1", "title": "Renew"},
                       {"type": "story", "parent": "f", "title": "Renew a loan", "owner": "Asha"},
                       {"type": "story", "parent": "f", "title": "Refuse a renewal"},
                       {"type": "story", "parent": "F-1", "title": "Elsewhere"}], handle)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(spry.main(["--root", self.a, "new", "--batch", batch]), 0)
        self.assertEqual([p.rsplit("/", 2)[-2] for p in out.getvalue().split()],
                         ["F-2-renew", "S-2-renew-a-loan", "S-3-refuse-a-renewal", "S-4-elsewhere"])
        self.assertEqual(self.git(self.a, "rev-parse", "HEAD"), self.remote_head())
        self.assertEqual(self.git(self.a, "rev-list", "--count", "HEAD"), "2")
        self.assertEqual(self.git(self.a, "log", "-1", "--format=%s"), "docs(plan): new F-2, S-2, S-3, S-4")
        with open(os.path.join(self.a, E, "F-2-renew", "S-2-renew-a-loan", "README.md"), encoding="utf-8") as handle:
            self.assertIn("owner: Asha", handle.read())
        with contextlib.redirect_stdout(io.StringIO()):
            spry.main(["--root", self.a, "new", "slice", "--parent", "S-2", "--title", "One", "--title", "Two"])
        self.assertEqual(sorted(os.listdir(os.path.join(self.a, E, "F-2-renew", "S-2-renew-a-loan"))),
                         ["README.md", "SL-3-one.md", "SL-4-two.md"])
        self.assertEqual([str(p) for p in spry.check(spry.Project(self.a)) if p.level == "error"], [])

    def test_a_batch_that_fails_check_or_names_a_missing_parent_writes_nothing(self):
        head = self.remote_head()
        entries = [{"type": "story", "parent": "F-1", "title": "Fine", "owner": None, "key": None},
                   {"type": "story", "parent": "F-1", "title": "Ask a patron", "owner": None, "key": None}]
        said = self.refused(lambda: spry.mint_batch(spry.Project(self.a), entries))
        self.assertIn("the glossary says `Member`", said)
        self.assertIn("S-3-ask-a-patron", said)
        entries[1] = {"type": "story", "parent": "nope", "title": "X", "owner": None, "key": None}
        self.assertIn("nope is not on origin/main yet", self.refused(lambda: spry.mint_batch(spry.Project(self.a), entries)))
        self.assertEqual(self.remote_head(), head)
        self.assertFalse(os.path.exists(os.path.join(self.a, F, "S-2-fine")))
        for bad in ([], [{"type": "story"}], [{"type": "story", "title": "x", "key": "S-1"}],
                    [{"type": "story", "title": "x", "colour": "red"}], [{"type": "story", "title": 5}],
                    [{"type": ["story"], "title": "x"}], [{"type": "story", "title": "x", "parent": "f"},
                                                         {"type": "feature", "title": "y", "key": "f"}]):
            self.assertIn("--batch", self.refused(lambda: spry.batch_entries(bad)))

    def test_a_race_retries_the_whole_batch(self):
        real, raced = spry.git, []

        def git(root, *args, **kw):
            if "push" in args and not raced:
                raced.append(True)
                spry.mint(spry.Project(self.b), "story", "F-1", "Theirs")
            return real(root, *args, **kw)

        spry.git = git
        self.addCleanup(setattr, spry, "git", real)
        with contextlib.redirect_stderr(io.StringIO()):
            paths = spry.mint_batch(spry.Project(self.a), [
                {"type": "story", "parent": "F-1", "title": t, "owner": None, "key": None} for t in ("One", "Two")])
        self.assertEqual([p.rsplit("/", 2)[-2] for p in paths], ["S-3-one", "S-4-two"])

    @unittest.skipIf(os.name == "nt", "Windows names no folder with `*` in it")
    def test_a_subfolder_with_glob_characters_is_checked_out(self):
        folder = "docs [v2]*"
        os.makedirs(os.path.join(self.a, folder))
        self.git(self.a, "mv", "spry", os.path.join(folder, "spry"))
        self.git(self.a, "commit", "-qm", "move spry")
        self.git(self.a, "push", "-q", "origin", "main")
        path = spry.mint(spry.Project(os.path.join(self.a, folder)), "task", "M-1", "Moved")
        self.assertTrue(path.endswith("T-1-moved/README.md"))
        self.assertEqual(self.git(self.a, "rev-parse", "HEAD"), self.remote_head())

    def test_local_numbers_count_empty_and_hidden_folders_as_the_old_walk_did(self):
        with open(os.path.join(self.a, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            handle.write(json.dumps({**CONFIG, "mint": "local"}))
        os.makedirs(os.path.join(self.a, "spry", "plan", "M-2-empty"))
        os.makedirs(os.path.join(self.a, "spry", "plan", ".old", "M-7-x"))
        self.assertTrue(spry.mint(spry.Project(self.a), "milestone", None, "Fresh").endswith("M-8-fresh/README.md"))

    def test_local_mint_behaves_as_before(self):
        with open(os.path.join(self.a, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            handle.write(json.dumps({**CONFIG, "mint": "local"}))
        head = self.remote_head()
        path = spry.mint(spry.Project(self.a), "task", "M-1", "Local")
        self.assertTrue(path.endswith("T-1-local/README.md"))
        self.assertEqual(self.remote_head(), head)
        self.assertEqual(spry.claim(spry.Project(self.a), "SL-2"), "sl-2-b")
        self.assertEqual(self.remote_head(), head)

    def test_check_base_names_a_number_both_branches_took(self):
        for root in (self.a, self.b):
            with open(os.path.join(root, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
                handle.write(json.dumps({**CONFIG, "mint": "local"}))
            self.git(root, "commit", "-qam", "local")
        self.git(self.a, "switch", "-qc", "sl-7-a")
        spry.mint(spry.Project(self.a), "task", "M-1", "Mine")
        self.git(self.a, "mv", S, f"{F}/S-1-renamed")  # a moved item is not a collision
        self.git(self.a, "add", "-A")
        self.git(self.a, "commit", "-qm", "mine")
        spry.mint(spry.Project(self.b), "task", "M-1", "Theirs")
        self.git(self.b, "add", "-A")
        self.git(self.b, "commit", "-qm", "theirs")
        self.git(self.b, "push", "-q", "--force", "origin", "main")
        self.git(self.a, "fetch", "-q")
        project = spry.Project(self.a)
        spry.id_collisions(project, "origin/main")
        self.assertEqual([p.message.split(" — ")[0] for p in project.problems],
                         [f"T-1 is also {M}/tasks/T-1-theirs/README.md on origin/main"])


class Stage(unittest.TestCase):
    """CH-105: a slice's stage, from its file alone."""

    def test_each_stage_and_who_holds_it(self):
        work = "## Work order\n\n## Close summary\n\n### What changed\n\n<!-- guide: x -->\n\n### Falsify\n\n| Control | Mutation | Expect | Result |\n|---|---|---|---|\n"
        cases = [({"state": "planned", "planned_by": "L"}, "", ("planning", "L")),
                 ({"state": "open", "planned_by": "L"}, work, ("needs a builder", "L")),
                 ({"state": "open", "planned_by": "L", "owner": "<name>"}, work, ("needs a builder", "L")),
                 ({"state": "open", "owner": "R"}, work, ("building", "R")),
                 ({"state": "open", "owner": "R"}, work.replace("<!-- guide: x -->", "- Nothing."), ("closing", "R")),
                 ({"state": "open", "owner": "R", "closed_by": "A"}, work, ("closing", "A")),
                 ({"state": "closed", "owner": "R"}, work, ("ready to merge", "R"))]
        for fm, text, want in cases:
            self.assertEqual(spry.slice_stage(fm, text), want, fm)


class Patterns(Base):
    """CH-204 patterns with IDs, CH-205 test maps, CH-206 conventions and patterns found by the files."""
    PAT = "spry/knowledge/patterns/P-1-result.md"

    def pattern(self, ident="P-1", applies="[src/loans/**]", exemplar="src/loans/lend.ts", body=None):
        body = body if body is not None else "- **When:** a rule a member can break\n- **Exemplar:** `src/loans/lend.ts`\n"
        return (f"---\nid: {ident}\ntitle: Result instead of throw\nsummary: s\napplies_to: {applies}\n"
                f"exemplar: {exemplar}\nstate: accepted\naudience: 8\n---\n# {ident} · Result instead of throw\n\n{body}")

    def convention(self, applies="[src/loans/**]"):
        line = f"applies_to: {applies}\n" if applies else ""
        return f"---\ntitle: Domain conventions\nsummary: s\n{line}audience: 8\n---\n# Domain\n\n- a rule — why\n"

    def all_problems(self, t):
        return [str(p) for p in spry.check(t.project())]

    def test_new_pattern_takes_the_next_p_id_in_its_folder(self):
        t = New.tree_with_process(self)
        first = spry.new_item(t.project(), "pattern", None, "Result instead of throw", today="2026-12-15")
        second = spry.new_item(t.project(), "pattern", None, "Lend table", today="2026-12-15")
        rel = lambda p: os.path.relpath(p, t.root).replace(os.sep, "/")
        self.assertEqual(rel(first), "spry/knowledge/patterns/P-1-result-instead-of.md")
        self.assertEqual(rel(second), "spry/knowledge/patterns/P-2-lend-table.md")
        with open(first, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("id: P-1\ntitle: Result instead of throw", text)
        self.assertIn("state: draft", text)
        self.assertEqual(sorted(t.project().patterns), ["P-1", "P-2"])
        self.assertEqual(spry.next_id(t.project(), "pattern"), "P-3")
        self.assertEqual(t.problems(), [], "a fresh draft passes check")
        names = spry.Names(t.project())
        self.assertEqual(names.numbers("pattern"), {1, 2}, "minting on the main branch counts them too")

    def test_new_pattern_on_the_command_line_writes_its_index_without_a_guide(self):
        t = New.tree_with_process(self)
        done = subprocess.run([sys.executable, os.path.join(REPO, "plugins", "spry", "tool", "spry.py"), "--root", t.root, "new", "pattern", "--title", "Result"],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(os.path.join(t.root, "spry/knowledge/patterns/INDEX.md"), encoding="utf-8") as handle:
            index = handle.read()
        self.assertIn("# Patterns", index)
        self.assertNotIn("guide:", index, "a tool-written index is finished: check refuses a guide left in it")

    def test_new_test_map_sits_in_the_conventions_and_applies_to_its_package(self):
        t = New.tree_with_process(self)
        path = spry.new_item(t.project(), "test-map", None, "apps/api/")
        self.assertEqual(os.path.relpath(path, t.root).replace(os.sep, "/"), "spry/knowledge/conventions/test-maps/apps-api.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("applies_to: [apps/api/**]", text)
        self.assertIn("# apps/api test map", text)
        for index in ("conventions/INDEX.md", "conventions/test-maps/INDEX.md"):
            self.assertTrue(os.path.isfile(os.path.join(t.root, "spry/knowledge", index)), index)

    def test_a_cited_pattern_must_exist(self):
        cited = slice_("SL-1", plan="- `src/loans/lend.ts` — `lend()`; built on `openLoans`, P-1\n")
        t = self.tree(**{f"{S}/SL-1-a.md": cited, "src/loans/lend.ts": "x\n"})
        self.assertEqual(t.problems(), [], "a project with no patterns cites none: P-1 may be anything there")
        t = self.tree(**{f"{S}/SL-1-a.md": cited, "src/loans/lend.ts": "x\n", self.PAT: self.pattern()})
        self.assertEqual(t.problems(), [])
        self.assertEqual(spry.patterns_cited(t.project(), cited), ["P-1"])
        curve = slice_("SL-1", plan="- ECDSA P-256 with SHA-256, keys as `P-384`; built on P-1\n")
        t = self.tree(**{f"{S}/SL-1-a.md": curve, "src/loans/lend.ts": "x\n", self.PAT: self.pattern()})
        self.assertEqual(t.problems(), [], "a number past the newest pattern, or in a code span, is not a citation")
        gone = slice_("SL-1", state="open", plan="- built on P-1\n")
        t = self.tree(**{f"{S}/SL-1-a.md": gone, "src/loans/lend.ts": "x\n",
                         "spry/knowledge/patterns/P-2-x.md": self.pattern("P-2")})
        self.assertProblem(t.problems(), "names P-1, which is not a pattern")

    def test_a_pattern_needs_its_exemplar_and_stays_short(self):
        t = self.tree(**{self.PAT: self.pattern(exemplar="src/gone.ts")})
        self.assertProblem(t.problems(), "`exemplar` src/gone.ts does not exist")
        long = "".join(f"- line {n}\n" for n in range(16))
        t = self.tree(**{self.PAT: self.pattern(body=long), "src/loans/lend.ts": "x\n"})
        self.assertEqual(t.problems(), [])
        self.assertProblem(self.all_problems(t), "16 lines — a pattern is at most 15")
        t = self.tree(**{self.PAT: self.pattern(body="<!-- guide: a\nb -->\n" + "".join(f"- {n}\n" for n in range(15))),
                         "src/loans/lend.ts": "x\n"})
        self.assertFalse(any("a pattern is at most" in p for p in self.all_problems(t)), "a comment is not a line")

    def test_a_page_that_names_no_files_or_files_that_are_gone_is_warned(self):
        t = self.tree(**{"spry/knowledge/conventions/domain.md": self.convention(applies=None),
                         "spry/knowledge/conventions/api/web.md": self.convention(applies='[src/web/**, "src/a.test.ts"]'),
                         "spry/knowledge/conventions/INDEX.md": "---\ntitle: Conventions\naudience: 6\n---\n# C\n"})
        git_repo(t.root)
        found = self.all_problems(t)
        self.assertProblem(found, "domain.md:1: warning: no `applies_to`")
        self.assertProblem(found, "glob `src/web/**` matches no file")
        self.assertFalse(any("src/a.test.ts` matches" in p for p in found), "a glob naming a tracked file holds")
        self.assertFalse(any("INDEX.md" in p and "applies_to" in p for p in found), "an index is a map, not a page")

    def test_brief_lists_the_pages_for_the_slices_files(self):
        planned = slice_("SL-1", state="open", plan="#### Step 1 · x\n\n- `src/loans/lend.ts` — `lend()`\n")
        t = self.tree(**{f"{S}/SL-1-a.md": planned, "src/loans/lend.ts": "x\n", self.PAT: self.pattern(),
                         "spry/knowledge/conventions/domain.md": self.convention(),
                         "spry/knowledge/conventions/web.md": self.convention(applies="[src/web/**]").replace("Domain", "Web"),
                         "spry/knowledge/conventions/code.md": self.convention(applies=None).replace("Domain", "Code")})
        out = spry.brief_guides(t.project(), t.project().items["SL-1"])
        self.assertIn("files its steps name: `src/loans/lend.ts`", out)
        self.assertIn("- P-1 Result instead of throw — `spry/knowledge/patterns/P-1-result.md` · `src/loans/**` · "
                      "exemplar `src/loans/lend.ts`", out)
        self.assertIn("Domain conventions — `spry/knowledge/conventions/domain.md`", out)
        self.assertIn("Code conventions — `spry/knowledge/conventions/code.md` · no `applies_to` — read for every change", out)
        self.assertNotIn("Web conventions", out, "a page for other files is left out")
        self.assertIn("## Conventions and patterns for these files", spry.brief(t.project(), "SL-1", skill="slice-build"))
        self.assertNotIn("## Conventions and patterns", spry.brief(t.project(), "SL-1", skill="slice-close"))

    def test_before_its_steps_a_slice_is_matched_by_its_siblings_files(self):
        sibling = slice_("SL-1", plan="#### Step 1 · x\n\n- `src/loans/lend.ts` — `lend()`\n")
        t = self.tree(**{f"{S}/SL-1-a.md": sibling, f"{S}/SL-2-b.md": slice_("SL-2", state="planned"),
                         "spry/knowledge/conventions/domain.md": self.convention()})
        out = spry.brief_guides(t.project(), t.project().items["SL-2"])
        self.assertIn("its parent's slices and `related` name: `src/loans/lend.ts`", out)
        self.assertIn("Domain conventions", out)
        t = self.tree(**{f"{S}/SL-1-a.md": slice_("SL-1"), "spry/knowledge/conventions/domain.md": self.convention()})
        out = spry.brief_guides(t.project(), t.project().items["SL-1"])
        self.assertIn("No files named yet", out)
        self.assertNotIn("Domain conventions", out)

    def test_pace_counts_the_slices_citing_each_pattern(self):
        t = self.tree(**{self.PAT: self.pattern(), "spry/knowledge/patterns/P-2-x.md": self.pattern("P-2"),
                         "src/loans/lend.ts": "x\n"})
        p = t.project()
        rows = "\n".join(spry.pace_patterns(p, [{"patterns": ["P-1"]}, {"patterns": []}, {}]))
        self.assertIn("Cited in 1 of 3 slices", rows)
        self.assertIn("| P-1 Result instead of throw | 1 |", rows)
        self.assertIn("Never cited here: P-2", rows)
        self.assertEqual(spry.pace_patterns(self.tree().project(), [{}]), [], "no patterns, no section")
        s = {"id": "SL-1", "kinds": {"agent": 100}, "phases": {}, "gates": []}
        self.assertIsNone(spry.pace_measures(s)["patterns cited"], "a project with no patterns has no reading")
        self.assertEqual(spry.pace_measures({**s, "patterns": ["P-1"]})["patterns cited"], 1)


    def test_a_project_already_on_p_keeps_it_and_patterns_step_aside(self):
        t = self.tree(**{"spry/spry.config.json": json.dumps({**CONFIG, "ids": {"milestone": "P"}}),
                         "spry/plan/P-1-m/README.md": item("P-1")})
        p = t.project()
        self.assertEqual((p.ids["milestone"], p.ids["pattern"]), ("P", "PAT"))
        self.assertIn("P-1", p.items, "its folders still load")
        t = self.tree(**{"spry/spry.config.json": json.dumps({**CONFIG, "ids": {"task": "P", "pattern": "P"}})})
        self.assertProblem(t.problems(), "task and pattern share the prefix `P`")

    def test_two_packages_never_share_a_test_map(self):
        t = New.tree_with_process(self)
        first = spry.new_item(t.project(), "test-map", None, "packages/shared-utils")
        second = spry.new_item(t.project(), "test-map", None, "packages\\shared-types")
        self.assertEqual([os.path.basename(first), os.path.basename(second)], ["packages-shared-utils.md", "packages-shared-types.md"])
        with open(second, encoding="utf-8") as handle:
            self.assertIn("applies_to: [packages/shared-types/**]", handle.read())

    def test_a_closed_slice_keeps_a_pattern_removed_later_and_a_bare_id_span_is_a_citation(self):
        files = {"src/loans/lend.ts": "x\n", "spry/knowledge/patterns/P-2-x.md": self.pattern("P-2")}
        t = self.tree(**{f"{S}/SL-1-a.md": slice_("SL-1", plan="- built on P-1\n"), **files})
        self.assertEqual(t.problems(), [], "history is not reopened")
        t = self.tree(**{f"{S}/SL-1-a.md": slice_("SL-1", state="open", plan="- follows `P-1`; key `P-1 x`\n"), **files})
        self.assertProblem(t.problems(), "names P-1, which is not a pattern")
        self.assertEqual(spry.pattern_refs(t.project(), "follows `P-2`, `P-2 x` and P-2"), ["P-2", "P-2"])

    def test_globs_may_hold_braces_and_are_found_under_their_prefix(self):
        self.assertEqual(spry.applies_to({"applies_to": ["src/**/*.{ts", "tsx}", "docs/**"]}), ["src/**/*.{ts,tsx}", "docs/**"])
        rx = spry.glob_regex("src/**/*.{ts,tsx}")
        self.assertTrue(rx.match("src/a/b.tsx") and rx.match("src/b.ts"))
        self.assertFalse(rx.match("src/b.js"))
        tracked = sorted(["apps/api/a.ts", "packages/db/x.sql", "src/loans/lend.ts"])
        self.assertTrue(spry.glob_matches_any("src/**/*.{ts,tsx}", tracked))
        self.assertTrue(spry.glob_matches_any("**/*.sql", tracked))
        self.assertFalse(spry.glob_matches_any("src/web/**", tracked))

    def test_brief_guides_prints_the_list_alone(self):
        planned = slice_("SL-1", state="open", plan="#### Step 1 · x\n\n- `src/loans/lend.ts` — `lend()`\n")
        t = self.tree(**{f"{S}/SL-1-a.md": planned, "spry/knowledge/conventions/domain.md": self.convention()})
        done = subprocess.run([sys.executable, os.path.join(REPO, "plugins", "spry", "tool", "spry.py"), "--root", t.root,
                               "brief", "SL-1", "--guides"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(done.stdout.startswith("## Conventions and patterns for these files"))
        self.assertIn("Domain conventions", done.stdout)
        self.assertNotIn("## Work order", done.stdout)

    def test_patterns_count_as_ids_at_a_commit_and_in_memory(self):
        t = self.tree(**{self.PAT: self.pattern(), "src/loans/lend.ts": "x\n"})
        git_repo(t.root)
        p = t.project()
        self.assertEqual(spry.ids_at(p, "HEAD").get("P-1"), self.PAT)
        state, pattern = spry.memory_items(p)
        self.assertEqual(state("P-1"), "recorded", "as a decision's: memory knows it exists")
        self.assertTrue(pattern.search("see P-1 for the shape"))


if __name__ == "__main__":
    unittest.main()
