"""Tests of one slice for a whole story and of design review by risk; `python3 tests/test_spry.py` runs every file."""
import shlex

from common import *  # noqa: F401,F403

WHOLE = {"slices": {"story": {"whole": True}, "design_review": "risk"}}
WORK_ORDER = """## Work order

### Summary

- A fifth book is refused.

### Steps

#### Step 1 · Refuse a fifth book

Covers: AC-1

- `src/lend.ts` — `lend(member, book): Loan | AtLimit`

#### Step 2 · Show the limit

Covers: AC-2

- `src/page.ts` — the limit

### Conflict check

- Checked 2026-10-01 against: S-1, checked with these files in view

### Choices taken

None.
"""


def whole_slice(risk="risk: none\n", covers="[AC-1, AC-2]", order=WORK_ORDER):
    return (f"---\nid: SL-1\ntitle: Lend\nstate: planned\naudience: 8\ncovers: {covers}\n{risk}---\n# SL-1\n\n{order}")


def key(path):
    return path.replace("/", "__")


def new_project():
    """The `slices` and `falsify` blocks a project set up with this release starts with."""
    with open(os.path.join(REPO, "plugins", "spry", "process", "templates", "spry.config.json"), encoding="utf-8") as handle:
        template = json.load(handle)
    return {name: template[name] for name in ("slices", "falsify")}


class WholeTree(Base):
    def project(self, conf=WHOLE, **changes):
        files = {key(f"{S}/README.md"): story("S-1", acs=("AC-1", "AC-2")), key(f"{S}/SL-1-a.md"): whole_slice(),
                 "src__a.test.ts": 'test("S-1/AC-1 one", () => {})\n',
                 "spry__spry.config.json": json.dumps({**CONFIG, **conf}), **changes}
        self.t = self.tree(**files)
        return self.t.project()


class Whole(WholeTree):
    def test_a_slice_is_whole_only_while_it_holds_all_of_its_item_alone(self):
        project = self.project()
        self.assertTrue(spry.whole(project, project.items["SL-1"]))
        project = self.project(conf={})
        self.assertFalse(spry.whole(project, project.items["SL-1"]), "off unless the project turns it on")
        project = self.project(**{key(f"{S}/SL-1-a.md"): whole_slice(covers="[AC-1]")})
        self.assertFalse(spry.whole(project, project.items["SL-1"]), "a criterion is left to another slice")
        project = self.project(**{key(f"{S}/SL-2-b.md"): slice_("SL-2", state="planned")})
        self.assertFalse(spry.whole(project, project.items["SL-1"]), "the story was split")
        project = self.project(**{key(f"{S}/SL-2-b.md"): slice_("SL-2", state="dropped")})
        self.assertTrue(spry.whole(project, project.items["SL-1"]), "a dropped slice splits nothing")

    def test_its_own_caps_hold_and_a_split_story_keeps_the_slice_s(self):
        many = "## Work order\n\n### Steps\n\n" + "".join(f"#### Step {k} · s{k}\n\nCovers: AC-1, AC-2\n\n" for k in range(1, 8))
        self.project(**{key(f"{S}/SL-1-a.md"): whole_slice(order=many)})
        self.assertEqual(self.t.problems(), [], "seven steps, under slices.story.max_steps")
        self.project(conf={"slices": {"story": {"whole": True, "max_steps": 6}}}, **{key(f"{S}/SL-1-a.md"): whole_slice(order=many)})
        self.assertTrue(any("7 steps, over `slices.story.max_steps` (6)" in p for p in self.t.problems()), self.t.problems())
        self.project(conf={}, **{key(f"{S}/SL-1-a.md"): whole_slice(order=many)})
        self.assertTrue(any("7 steps, over `slices.steps.max` (5)" in p for p in self.t.problems()), self.t.problems())

    def test_a_plan_that_changes_later_leaves_a_published_slice_green(self):
        many = WORK_ORDER.split("### Steps")[0] + "### Steps\n\n" + "".join(f"#### Step {k} · s{k}\n\nCovers: AC-1, AC-2\n\n" for k in range(1, 8)) \
            + "### Conflict check\n\n- Checked 2026-10-01 against: S-1\n"
        for state in ("state: open\nowner: A\nbranch: sl-1-a\npr: 1\n", "state: closed\nowner: A\nbranch: sl-1-a\npr: 1\nclosed: 2026-10-01\n"):
            text = whole_slice(order=many).replace("state: planned\n", state)
            grown = {key(f"{S}/SL-1-a.md"): text, key(f"{S}/README.md"): story("S-1", acs=("AC-1", "AC-2", "AC-3"))}
            project = self.project(**grown)
            self.assertFalse(spry.whole(project, project.items["SL-1"]))
            self.assertEqual(self.t.problems(), [], state)
        self.project(conf={}, **grown)
        self.assertEqual(self.t.problems(), [], "merged, and the setting turned off")

    def test_the_brief_of_an_item_says_one_slice(self):
        said = spry.brief(self.project(), "S-1")
        self.assertIn("one slice holds it whole (`slices.story.whole`), up to `slices.story.max_steps` 10 steps", said)
        self.assertIn("caps: `slices.steps.max_lines`", spry.brief(self.project(conf={}), "S-1"))


class Risk(WholeTree):
    def risk(self, conf=WHOLE, **changes):
        project = self.project(conf, **changes)
        return spry.risk(project, project.items["SL-1"])

    def slice(self, **given):
        return {key(f"{S}/SL-1-a.md"): whole_slice(**given)}

    def test_what_makes_a_slice_risky(self):
        self.assertIsNone(self.risk(conf={}), "the design review always runs, by default")
        self.assertEqual(self.risk(), (False, "`risk: none`, and no file or criterion says otherwise"))
        self.assertEqual(self.risk(**self.slice(risk="")), (True, "no `risk:` says it is routine"))
        self.assertEqual(self.risk(**self.slice(risk="risk: <none, or what>\n"))[0], True, "a placeholder is no word")
        self.assertEqual(self.risk(**self.slice(risk="risk: personal data\n")), (True, "`risk: personal data`"))
        sql = WORK_ORDER.replace("src/lend.ts", "db/migrations/0001_lend.sql")
        self.assertEqual(self.risk(**self.slice(order=sql)), (True, "`db/migrations/0001_lend.sql` is under `slices.risk`"))
        api = WORK_ORDER.replace("src/lend.ts", "api/openapi.json")
        self.assertEqual(self.risk(**self.slice(order=api)), (True, "`api/openapi.json` is a contract other programs read"))
        critical = story("S-1", acs=("AC-1", "AC-2")).replace("state: ready\n", "state: ready\ncritical: [AC-2]\n")
        self.assertEqual(self.risk(**{key(f"{S}/README.md"): critical}), (True, "it covers a `critical` criterion, AC-2"))

    def test_the_item_s_word_stands_for_its_slice(self):
        routine = story("S-1", acs=("AC-1", "AC-2")).replace("state: ready\n", "state: ready\nrisk: none\n")
        self.assertFalse(self.risk(**self.slice(risk=""), **{key(f"{S}/README.md"): routine})[0])

    def test_a_routine_slice_that_turned_risky_is_a_warning_and_its_reviewer_is_told(self):
        project = self.project(**{key(f"{S}/SL-1-a.md"): whole_slice().replace("state: planned\n", "state: open\nowner: A\nbranch: sl-1-a\n"),
                                  ".gitignore": ".spry/\n"})
        run = git_repo(self.t.root)
        run("checkout", "-qb", "sl-1-a")
        self.assertEqual(spry.design_review_lines(project, project.items["SL-1"], "main"),
                         [("ok", "design review: not asked — routine: `risk: none`, and no file or criterion says otherwise")])
        os.makedirs(os.path.join(self.t.root, "db", "migrations"))
        with open(os.path.join(self.t.root, "db", "migrations", "1.sql"), "w", encoding="utf-8") as handle:
            handle.write("SELECT 1;\n")
        run("add", "-A")
        run("commit", "-qm", "SL-1 step 1: Refuse a fifth book\n\nStep: SL-1/1")
        project = self.t.project()
        (status, said), = spry.design_review_lines(project, project.items["SL-1"], "main")
        self.assertEqual(status, "warn")
        self.assertIn("the slice is risky: `db/migrations/1.sql` is under `slices.risk`", said)
        lines = []
        spry.step_command(project, "SL-1", "main", False, True, False, say=lines.append)
        self.assertIn("2 steps · one reviewer reads the whole diff (`slices.story.whole`)", lines[0])
        self.assertTrue(any("nobody read its design, so the reviewer also runs the checks" in line for line in lines), lines)

    def test_a_one_step_slice_s_reviewer_is_told_too(self):
        one = WORK_ORDER.split("#### Step 2")[0].replace("Covers: AC-1", "Covers: AC-1, AC-2")
        self.project(**{key(f"{S}/SL-1-a.md"): whole_slice(risk="risk: money\n", order=one).replace("state: planned\n", "state: open\nowner: A\nbranch: sl-1-a\n"),
                        ".gitignore": ".spry/\n"})
        run = git_repo(self.t.root)
        run("checkout", "-qb", "sl-1-a")
        with open(os.path.join(self.t.root, "src", "lend.ts"), "w", encoding="utf-8") as handle:
            handle.write("export const limit = 4\n")
        run("add", "-A")
        run("commit", "-qm", "SL-1 step 1: Refuse a fifth book\n\nStep: SL-1/1")
        lines = []
        spry.step_command(self.t.project(), "SL-1", "main", False, True, False, say=lines.append)
        self.assertTrue(lines[0].startswith("one step · one reviewer"), lines)
        self.assertIn("risky: `risk: money` — nobody read its design", lines[1])

    def test_a_routine_slice_over_the_light_limits_owes_no_design_review(self):
        project = self.project(conf={**WHOLE, "rigor": 0, "slices": {**WHOLE["slices"], "light": {"never": ["src/**"]}}})
        item = project.items["SL-1"]
        self.assertFalse(spry.light(project, item)[0])
        self.assertFalse(spry.design_due(project, item))
        self.assertEqual(spry.design_review_lines(project, item)[0][0], "ok")
        self.assertIn("**Routine:**", spry.brief_rigor(project, item, "slice-open", None, None))

    def test_the_old_switch_is_read_as_always(self):
        project = self.project(conf={"slices": {"design_review": True}})
        self.assertIsNone(spry.risk(project, project.items["SL-1"]))
        said = [str(p) for p in spry.check(project) if "design_review" in str(p)]
        self.assertEqual(len(said), 1, said)
        self.assertIn("it takes text", said[0])


class StartWith(WholeTree):
    """Which skill starts a planned slice: `slice-open`, or `slice-plan` first."""
    ROUTINE = "risk: none\n"

    def advice(self, conf={}, times=None, order=WORK_ORDER, risk=ROUTINE, **changes):
        project = self.project(conf, **{key(f"{S}/SL-1-a.md"): whole_slice(risk=risk, order=order), **changes})
        with unittest.mock.patch.object(spry, "estimate_correction", return_value={"n": 9, "median": times} if times else {"n": 0}):
            return spry.start_advice(project)

    def sized(self, lines):
        return f"{self.ROUTINE}estimate_lines: {lines}\n"

    def test_a_routine_slice_within_three_quarters_of_the_cap_opens(self):
        """CH-276/AC-1"""
        self.assertEqual(self.advice(), {"SL-1": ("slice-open", "routine, no estimate")})
        self.assertEqual(self.advice(risk=self.sized(600)), {"SL-1": ("slice-open", "routine")})
        self.assertEqual(self.advice(risk=self.sized(400), times=1.5), {"SL-1": ("slice-open", "routine")}, "600 once corrected")

    def test_a_risky_slice_is_planned_first(self):
        """CH-276/AC-2"""
        for conf in ({}, {"slices": {"design_review": "always"}}):
            self.assertEqual(self.advice(conf, risk="risk: personal data\n"), {"SL-1": ("slice-plan", "`risk: personal data`")})
            self.assertEqual(self.advice(conf, risk=""), {"SL-1": ("slice-plan", "no `risk:` says it is routine")})
            sql = WORK_ORDER.replace("src/lend.ts", "db/migrations/0001_lend.sql")
            self.assertEqual(self.advice(conf, order=sql),
                             {"SL-1": ("slice-plan", "`db/migrations/0001_lend.sql` is under `slices.risk`")})

    def test_a_large_slice_is_planned_first(self):
        """CH-276/AC-3"""
        self.assertEqual(self.advice(risk=self.sized(601)), {"SL-1": ("slice-plan", "about 601 of 800 lines")})
        self.assertEqual(self.advice(risk=self.sized(400), times=1.6),
                         {"SL-1": ("slice-plan", "about 640 of 800 lines, corrected from 400")})
        self.assertEqual(self.advice({"slices": {"steps": {"max_lines": 0}}}, risk=self.sized(9000)),
                         {"SL-1": ("slice-open", "routine")}, "a cap of 0 is no cap")

    def test_a_slice_planned_with_its_story_opens(self):
        """CH-276/AC-4"""
        self.assertEqual(self.advice(WHOLE, risk="risk: personal data\nestimate_lines: 5000\n"),
                         {"SL-1": ("slice-open", "its plan came with the story")})
        self.assertEqual(self.advice(WHOLE, risk=self.sized(3001), order=""),
                         {"SL-1": ("slice-plan", "about 3001 of 4000 lines")}, "a whole story's own cap, its plan not written")

    def test_only_a_free_slice_of_a_ready_item_has_advice(self):
        path = key(f"{S}/SL-1-a.md")
        for change in ("state: planned\nbranch: sl-1-a\n", "state: closed\nclosed: 2026-10-01\n", "state: dropped\n"):
            self.assertEqual(self.advice(**{path: whole_slice().replace("state: planned\n", change)}), {}, change)
        self.assertEqual(self.advice(**{key(f"{S}/README.md"): story("S-1", acs=("AC-1", "AC-2"), state="draft")}), {})
        self.assertEqual(self.advice(**{key(f"{M}/README.md"): item("M-1", state="dropped")}), {})
        self.assertEqual(list(self.advice(**{key(f"{M}/README.md"): item("M-1", state="draft")})), ["SL-1"])
        with unittest.mock.patch.object(spry, "slice_branches", return_value={"SL-1": "origin/sl-1-a"}):
            self.assertEqual(self.advice(), {}, "a branch is named for it")


class BreakReview(WholeTree):
    """CH-255 and CH-256: the effort a reviewer starts at, and the one who only tries to break a slice."""

    def built(self, slices, **more):
        self.project(conf={"slices": {"story": {"whole": True}, **slices}, **more.pop("conf", {})}, **{
            key(f"{S}/SL-1-a.md"): whole_slice(risk=more.pop("risk", "risk: none\n")).replace(
                "state: planned\n", "state: open\nowner: A\nbranch: sl-1-a\n"), ".gitignore": ".spry/\n"})
        run = git_repo(self.t.root)
        run("update-ref", "refs/remotes/origin/main", "HEAD")
        run("checkout", "-qb", "sl-1-a")
        with open(os.path.join(self.t.root, "src", "lend.ts"), "w", encoding="utf-8") as handle:
            handle.write("export const limit = 4\n")
        with open(os.path.join(self.t.root, S, "SL-1-a.md"), "a", encoding="utf-8") as handle:
            handle.write("\n## Close summary\n\n### What changed\n\n- THE-REASON.\n")
        run("add", "-A")
        run("commit", "-qm", "SL-1 step 1: Refuse a fifth book\n\nStep: SL-1/1")
        return self.t.project()

    def ranges(self, project):
        lines = []
        spry.step_command(project, "SL-1", "main", False, True, False, say=lines.append)
        return "\n".join(lines)

    def test_neither_is_said_until_a_project_asks(self):
        project = self.built({})
        self.assertNotIn("break it", self.ranges(project))
        self.assertNotIn("effort", self.ranges(project))
        self.assertEqual(spry.break_review_lines(project, project.items["SL-1"], "main"), [])

    def test_risk_asks_for_it_on_a_risky_slice_whatever_the_design_review_does(self):
        project = self.built({"break_review": "risk"})
        self.assertIsNone(spry.risk(project, project.items["SL-1"]), "every design is read: `design_review` is always")
        self.assertNotIn("break it", self.ranges(project), "routine")
        said = self.ranges(self.built({"break_review": "risk", "review_effort": "high"}, risk="risk: money\n"))
        self.assertIn("break it · one more reviewer, at the same time, given no work order: only `spry.py slice brief SL-1 --break` "
                      "· risky: `risk: money`", said)
        self.assertIn("start each reviewer at effort `high`", said)

    def test_always_asks_for_it_but_not_on_a_light_slice(self):
        self.assertIn("break it · one more reviewer", self.ranges(self.built({"break_review": "always"})))
        project = self.built({"break_review": "always"}, conf={"rigor": 0})
        self.assertTrue(spry.light(project, project.items["SL-1"], "main", "HEAD")[0])
        self.assertNotIn("break it", self.ranges(project))

    def test_its_brief_holds_the_request_and_the_diff_and_never_the_plan(self):
        project = self.built({"break_review": "always"})
        out = spry.brief_break(project, "SL-1")
        self.assertIn("This change covers AC-1, AC-2.", out)
        self.assertIn("+export const limit = 4", out)
        self.assertIn("#### Break it", out)
        for word in ("Loan | AtLimit", "THE-REASON", "### Steps", "Must not", "**Plan.**", "SL-1-a.md"):
            self.assertNotIn(word, out)

    def commit(self, rel, text, note="docs"):
        path = os.path.join(self.t.root, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        for args in (["add", "-A"], ["commit", "-qm", note]):
            subprocess.run(["git", *args], cwd=self.t.root, check=True, capture_output=True)
        return self.t.project()

    def test_what_the_session_wrote_of_its_reasons_is_left_out(self):
        self.built({"break_review": "always"})
        self.commit("spry/knowledge/decisions/D-9-x.md", "## Rejected\n\n- WHY-REJECTED\n")
        out = spry.brief_break(self.commit("spry/baseline.json", '{"a": "WHY-SURVIVED"}\n'), "SL-1")
        self.assertNotIn("WHY-", out)
        self.assertIn("Left out: what the change writes under `spry/`.", out)
        self.assertIn("+export const limit = 4", out)

    def test_from_another_branch_it_reads_the_slice_and_the_story_as_the_branch_has_them(self):
        self.built({"break_review": "risk"})
        self.commit(f"{S}/README.md", story("S-1", acs=("AC-1", "AC-2")).replace("| AC-1 | x |", "| AC-1 | The new words |"))
        self.commit("db/migrations/1.sql", "SELECT 1;\n", "SL-1 step 2: Show the limit\n\nStep: SL-1/2")
        for args in (["update-ref", "refs/remotes/origin/sl-1-a", "HEAD"], ["checkout", "-q", "main"]):
            subprocess.run(["git", *args], cwd=self.t.root, check=True, capture_output=True)
        with open(os.path.join(self.t.root, S, "SL-1-a.md"), "w", encoding="utf-8") as handle:   # as main has it: planned
            handle.write(whole_slice().replace("state: planned\n", "state: planned\nbranch: sl-1-a\n"))
        project = self.t.project()
        self.assertIn("break it · one more reviewer", self.ranges(project), "risky by what the branch changed")
        self.assertIn("The new words", spry.brief_break(project, "SL-1"))

    def test_a_work_order_with_no_steps_names_its_second_reviewer_too(self):
        project = self.built({"break_review": "always"})
        item = project.items["SL-1"]
        item.text = item.text.replace("### Steps", "### Plan").replace("#### Step", "#### Part")
        self.assertIn("break it · one more reviewer", self.ranges(project))

    def test_its_line_is_read_however_it_is_written_and_never_counted_twice(self):
        count = "### Review\n\n- 0 Blocker, 3 Should — 3 fixed · 0 Nit\n"
        for line, n in (("- **Break review:** 2 found by it alone", 2), ("- Break review: none", 0), ("- Break review — 1 found", 1),
                        ("- Break review: 0 Blocker, 2 Should — 2 fixed", 0)):
            self.assertEqual(spry.break_found(count + line + "\n"), n, line)
            self.assertEqual(spry.close_review(count + line + "\n")["shoulds"], 3, line)

    def test_the_brief_tells_the_planner_what_no_risk_line_costs(self):
        project = self.project(conf={"slices": {"break_review": "risk"}}, **{key(f"{S}/SL-1-a.md"): whole_slice(risk="")})
        self.assertIn("One more reviewer tries to break it at close", spry.brief_rigor(project, project.items["SL-1"], "slice-plan", None, None))
        project = self.project(conf={"slices": {"break_review": "risk"}})
        self.assertIn("**Routine:**", spry.brief_rigor(project, project.items["SL-1"], "slice-plan", None, None))

    def test_a_branch_it_cannot_find_is_said_and_never_an_empty_diff(self):
        project = self.built({"break_review": "always"})
        subprocess.run(["git", "checkout", "-q", "--detach"], cwd=self.t.root, check=True, capture_output=True)
        self.assertIn("The slice's branch is not known here", spry.brief_break(project, "SL-1"))

    def test_generated_files_and_the_plan_are_both_left_out(self):
        project = self.built({"break_review": "always"}, conf={"checks": {"generated": ["src/lend.ts"]}})
        out = spry.brief_break(project, "SL-1")
        self.assertNotIn("+export const limit", out)
        self.assertNotIn("THE-REASON", out)
        self.assertIn("generated (`checks.generated`), left out of the diff: 1 file", out)

    def test_merge_check_warns_until_the_close_records_it(self):
        project = self.built({"break_review": "always"})
        (level, said), = spry.break_review_lines(project, project.items["SL-1"], "main")
        self.assertEqual(level, "warn")
        self.assertIn("none recorded", said)
        with open(os.path.join(self.t.root, S, "SL-1-a.md"), "a", encoding="utf-8") as handle:
            handle.write("\n### Review\n\n- 0 Blocker, 3 Should — 3 fixed · 0 Nit\n- Break review: 2 found by it alone\n")
        project = self.t.project()
        self.assertEqual(spry.break_review_lines(project, project.items["SL-1"], "main"), [("ok", "break review: 2 findings no other reviewer had")])
        self.assertEqual(spry.close_review(project.items["SL-1"].text)["shoulds"], 3, "counted once, by the first line")

    def test_a_word_it_does_not_take_is_named_and_read_as_the_default(self):
        project = self.project(conf={"slices": {"review_effort": "hard", "break_review": True}})
        self.assertEqual((spry.slices_word(project, "review_effort"), spry.slices_word(project, "break_review")), ("session", "never"))
        said = [str(p) for p in spry.check(project) if "review_effort" in str(p) or "break_review" in str(p)]
        self.assertEqual(len(said), 2, said)

    def test_a_reviewing_file_from_before_the_heading_still_answers(self):
        project = self.project()
        path = os.path.join(self.t.root, "spry", "process", "reviewing.md")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("---\ntitle: R\n---\n# R\n\n## 3. Checks\n\n### a. Slice\n\nOLD\n\n## 4. Findings\n\nx\n\n## 6. How comments read\n\ny\n")
        self.assertIn("OLD", spry.proc_for(project, "review-break"))


class WholeClone(Conducted):
    """A story whose planning left its one slice, work order written."""

    conf = WHOLE
    risk = "risk: none\n"

    def files(self):
        files = super().files()
        files["spry/spry.config.json"] = json.dumps({**CONFIG, **self.conf, "main_branch": "main"})
        files[f"{S}/README.md"] = story("S-1", acs=("AC-1", "AC-2"))
        for name in ("SL-1-a", "SL-2-b", "SL-3-c"):
            files.pop(f"{S}/{name}.md", None)
        files[f"{S}/SL-2-b.md"] = whole_slice(risk=self.risk).replace("SL-1", "SL-2")
        return files

    def write(self, rel, text):
        with open(os.path.join(self.root, rel), "w", encoding="utf-8") as handle:
            handle.write(text)


class WholeRoutine(WholeClone):
    """One session claims, publishes and builds it, and shows nothing twice."""

    def test_from_the_plan_to_the_review(self):
        code, out = self.next("SL-2", "--claim", "--as", "slice-open")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ draft PR #12 opened", out)
        self.assertIn("SL-2 · build step 1", out)
        self.assertNotIn("show the summary", out, "it was shown with the plan")
        self.assertNotIn("the design review", out.split("SL-2 · ")[-1])
        self.assertIn("## Build and close", out)
        self.assertNotIn("## Plan — ", out, "the work order is written: the session does not read how to write one")
        self.write("src/lend.ts", "export const limit = 4\n")
        self.assertIn("SL-2 · build step 2", self.next()[1])
        self.write("src/page.ts", "export const shown = true\n")
        self.assertIn("SL-2 · stop — every step is committed", self.next()[1])
        code, out = self.next("--as", "slice-close")
        self.assertIn("## Build and close", out)
        self.assertIn("SL-2 · write the close notes", out)
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("\n## Close summary\n\n### What changed\n\n- Nothing.\n")
        code, out = self.next()
        self.assertIn("SL-2 · the review", out)
        self.assertIn("2 steps · one reviewer reads the whole diff (`slices.story.whole`)", out)

    def test_next_waits_for_the_break_review(self):
        with open(os.path.join(self.root, "spry", "spry.config.json"), encoding="utf-8") as handle:
            conf = json.load(handle)
        conf["slices"].update(break_review="always", review_effort="high")
        self.write("spry/spry.config.json", json.dumps(conf))
        self.git("commit", "-qam", "config")
        self.git("push", "-q", "origin", "main")
        self.next("SL-2", "--claim", "--as", "slice-open")
        for name in ("lend", "page"):
            self.write(f"src/{name}.ts", "export const n = 4\n")
            self.next()
        self.next("--as", "slice-close")
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("\n## Close summary\n\n### What changed\n\n- Nothing.\n")
        out = self.next()[1]
        self.assertIn("SL-2 · the review", out)
        self.assertIn("break it · one more reviewer", out)
        self.assertIn("start each reviewer at effort `high`", out)
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("\n### Review\n\n- 0 Blocker, 0 Should — 0 fixed · 0 Nit\n")
        out = self.next()[1]
        self.assertIn("SL-2 · the break review", out)
        self.assertIn("! no `- Break review: <n>` line", out)
        self.assertNotIn("one reviewer reads the whole diff", out, "the review that is done is not asked for again")
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("- Break review: 0 found by it alone\n")
        self.assertNotIn("review", self.next()[1].split("SL-2 · ")[-1])

    def test_a_work_order_planning_did_not_leave_is_shown_in_a_later_session_too(self):
        with open(self.doc, encoding="utf-8") as handle:
            text = handle.read()
        self.write(os.path.relpath(self.doc, self.root), text.replace("### Choices taken\n\nNone.\n", "### Choices taken\n"))
        self.git("commit", "-qam", "plan")
        self.git("push", "-q", "origin", "main")
        self.assertIn("SL-2 · write the work order", self.next("SL-2", "--claim", "--as", "slice-open")[1])
        self.write(os.path.relpath(self.doc, self.root), text)
        code, out = self.next("SL-2", "--as", "slice-open")
        self.assertIn("SL-2 · show the summary and the plan", out)
        self.assertFalse(self.calls, "nothing published")

    def test_a_refused_first_act_keeps_the_session_s_phase(self):
        with unittest.mock.patch.object(spry, "publish", lambda *a, **k: 1):
            self.assertEqual(self.next("SL-2", "--claim", "--as", "slice-open")[0], 1)
        self.assertEqual(spry.next_record(spry.Project(self.root), "SL-2")["skill"], "slice-open")

    def test_a_build_session_is_sent_to_open_it(self):
        code, out = self.next("SL-2", "--as", "slice-build")
        self.assertEqual(code, 1)
        self.assertIn("`/spry:slice-open SL-2` claims it and builds it: its work order came with the plan", out)


PART = """import os, sys
print(open("out.txt").read() if os.path.exists("out.txt") else "all passed")
sys.exit(1 if os.path.exists("out.txt") else 0)
"""


class WholeSuite(WholeClone):
    """`slices.story.test_all`: every test once before the merge."""

    conf = {"slices": {"story": {"whole": True, "test_all": True}, "design_review": "risk", "steps": {"step_lines": 1}},
            "falsify": {"runners": [{"match": ["**/*.test.ts"], "command": "true {files}"}]},
            "tests": {**CONFIG.get("tests", {}), "parts": [{"name": "unit", "run": f"{shlex.quote(sys.executable)} .spry/part.py"}]}}

    def setUp(self):
        super().setUp()
        self.git("checkout", "-qb", "sl-2-lend")
        self.edit("state: planned\n", "state: open\nbranch: sl-2-lend\nowner: Tess\npr: 12\n")
        self.write("src/lend.ts", "export const limit = 4\n")
        self.write("src/b.test.ts", 'test("two", () => {})\n')
        self.git("add", "-A")
        self.git("commit", "-qm", "SL-2 step 1: Refuse a fifth book")
        os.makedirs(os.path.join(self.root, ".spry"), exist_ok=True)
        self.write(".spry/part.py", PART.replace("out.txt", ".spry/out.txt"))

    def lines(self):
        project = spry.Project(self.root)
        return spry.suite_lines(project, project.items["SL-2"], "origin/main")

    def suite(self, still=()):
        """`still`: the files red the second time too. The runner stops at its first red, as `--bail 1` does."""
        said, again = [], lambda _p, groups, *a: [("again", "x", "", [f]) for g in groups.values() for f in g if f in still][:1]
        with unittest.mock.patch.object(spry, "run_test_files", again):
            code = spry.whole_suite(spry.Project(self.root), said.append)
        return code, "\n".join(said)

    def test_it_blocks_until_it_ran_on_the_branch(self):
        (level, line), = self.lines()
        self.assertEqual(level, "block")
        self.assertIn("every test: not run on this branch — `spry.py tests --all`", line)
        code, said = self.suite()
        self.assertEqual(code, 0, said)
        self.assertEqual([level for level, _ in self.lines()], ["ok"])
        self.assertIn("test-all", spry.read(os.path.join(self.root, ".spry", "pace", "steps.jsonl")))
        self.write("src/lend.ts", "export const limit = 5\n")
        (level, line), = self.lines()
        self.assertEqual(level, "warn")
        self.assertIn("the code changed since", line)

    def test_a_failure_is_named_and_a_fix_asks_for_the_run_again(self):
        self.write(".spry/out.txt", " FAIL  src/a.test.ts > S-1/AC-1 one\n FAIL  src/b.test.ts > two\n\n Test Files  2 failed (2)\n")
        code, said = self.suite(still=["src/a.test.ts"])
        self.assertEqual(code, 1, said)
        self.assertIn("! src/b.test.ts failed, and passed when run again", said)
        self.assertEqual(self.lines(), [("warn", "every test: `src/a.test.ts` fails — this change's to fix, unless it failed before it")])
        self.write("src/lend.ts", "export const limit = 5\n")
        (level, line), = self.lines()
        self.assertEqual(level, "block")
        self.assertIn("failed, and the code changed since", line)

    def test_a_runner_that_stops_at_the_first_red_hides_no_other(self):
        self.write(".spry/out.txt", " FAIL  src/a.test.ts > S-1/AC-1 one\n FAIL  src/b.test.ts > two\n\n Test Files  2 failed (2)\n")
        said = self.suite(still=["src/a.test.ts", "src/b.test.ts"])[1]
        self.assertIn("2 still fail", said)
        self.assertNotIn("passed when run again", said)

    def test_with_no_runner_nothing_runs_again_and_the_merge_is_told(self):
        self.write(".spry/out.txt", " FAIL  src/b.test.ts > two\n\n Test Files  1 failed (1)\n")
        project = spry.Project(self.root)
        project.config.pop("falsify")
        self.assertEqual(spry.whole_suite(project, lambda _line: None), 1)
        self.assertEqual([line.split(" — ")[0] for _level, line in self.lines()],
                         ["every test: `src/b.test.ts` fails", "every test: what failed was not run a second time"])

    def test_a_part_that_names_no_file_still_fails(self):
        self.write(".spry/out.txt", "command not found\n")
        self.assertEqual(self.suite()[0], 1)
        self.assertIn("`unit (exit 1, no test file named)` fails", self.lines()[0][1])

    def test_off_or_documents_alone_it_asks_nothing(self):
        project = spry.Project(self.root)
        project.config["slices"]["story"]["test_all"] = False
        self.assertEqual(spry.suite_lines(project, project.items["SL-2"], "origin/main"), [])
        self.assertFalse(spry.suite_state(project, project.items["SL-2"])[0])
        self.git("reset", "-q", "--hard", "origin/main")
        self.edit("state: planned\n", "state: open\nbranch: sl-2-lend\npr: 12\n")
        self.git("commit", "-qam", "plan")
        self.assertEqual(self.lines(), [])

    def test_the_stack_it_started_is_stopped(self):
        project = spry.Project(self.root)
        project.config["tests"]["parts"][0]["stack"] = True
        project.config["stack"] = {"running": "false", "up": "echo up >> .spry/stack", "down": "echo down >> .spry/stack"}
        spry.whole_suite(project, lambda _line: None)
        self.assertEqual(spry.read(os.path.join(self.root, ".spry", "stack")).split(), ["up", "down"])
        project.config["stack"]["up"] = "false"
        said = []
        self.assertEqual(spry.whole_suite(project, said.append), 1)
        self.assertIn("✗ unit · not run: the stack did not start", said)

    def test_a_step_too_large_names_the_story_s_own_cap(self):
        project = spry.Project(self.root)
        self.write("src/lend.ts", "export const limit = 4\nexport const more = 1\nexport const most = 2\n")
        self.git("commit", "-qam", "more")
        said = spry.step_size_line(project, 1, "HEAD", project.items["SL-2"])
        self.assertIn("room to split it: a whole story holds up to 10 steps (`slices.story.max_steps`), this one has 2", said)

    def test_next_asks_for_it_after_the_gate(self):
        project, item = spry.Project(self.root), None
        item = project.items["SL-2"]
        with unittest.mock.patch.object(spry, "step_state", lambda *a: {"wrong": [], "next": 3, "fixups": []}), \
                unittest.mock.patch.object(spry, "close_notes_published", lambda *a: True), \
                unittest.mock.patch.object(spry, "close_review", lambda *a: {"blockers": 0}), \
                unittest.mock.patch.object(spry, "tree_changes", lambda *a: []), \
                unittest.mock.patch.object(spry, "gate_green_on", lambda *a: True), \
                unittest.mock.patch.object(spry, "merge_check", lambda *a: []):
            self.assertEqual(spry.next_stage(project, item, "slice-close", {})[0], "every test")
            self.suite()
            self.assertEqual(spry.next_stage(project, item, "slice-close", {})[0], "publish ready")


class WholeRisky(WholeClone):
    risk = "risk: personal data\n"

    def test_from_the_plan_to_the_review(self):
        """A risky one nobody read stops for the design review, then shows what the review changed."""
        code, out = self.next("SL-2", "--claim", "--as", "slice-open")
        self.assertIn("SL-2 · the design review", out)
        self.assertIn("**Risky:** `risk: personal data`", out)
        self.assertIn("## Test kinds", out, "the review's own rules are printed, not the build's alone")
        self.assertFalse(self.calls, "nothing published")
        self.edit("None.\n", "None.\n\n### Design review\n\n- 0 Blocker, 0 Should — 0 asked\n")
        self.assertIn("SL-2 · show the summary and the plan", self.next()[1])
        self.assertIn("SL-2 · build step 1", self.next()[1])


class NewProject(WholeTree):
    """What the shipped template turns on, and what a project that began before it keeps."""

    # the four keys as the template gave them before 2.0.0, and a config that never had them
    BEFORE = ({}, {"slices": {"story": {"whole": False}, "design_review": "always", "break_review": "never"}, "falsify": {"parallel": False}})

    def one(self, conf, **given):
        project = self.project(conf, **{key(f"{S}/SL-1-a.md"): whole_slice(**given)})
        return project, project.items["SL-1"]

    def test_a_story_is_one_slice(self):
        """CH-281/AC-1: the one slice that covers the story is whole."""
        project, item = self.one(new_project())
        self.assertTrue(spry.story_config(project)["whole"])
        self.assertTrue(spry.whole(project, item))
        self.assertEqual(self.t.problems(), [])

    def test_a_routine_slice_gets_one_review_and_no_falsify(self):
        """CH-281/AC-2: nothing at risk, so neither extra review, and falsify is off."""
        project, item = self.one(new_project())
        self.assertFalse(spry.design_due(project, item))
        self.assertEqual(spry.break_due(project, item), "")
        self.assertTrue(spry.falsify_off(project))

    def test_a_risky_slice_gets_both_extra_reviews(self):
        """CH-281/AC-3: a named risk, and a slice nobody called routine."""
        for given, why in (("risk: personal data\n", "`risk: personal data`"), ("risk:\n", "no `risk:` says it is routine")):
            project, item = self.one(new_project(), risk=given)
            self.assertTrue(spry.design_due(project, item), given)
            self.assertEqual(spry.break_due(project, item), f"risky: {why}")

    def test_a_project_from_before_keeps_its_way(self):
        """CH-281/AC-5, CH-281/AC-6: the four keys unset, or as the template gave them before."""
        for conf in self.BEFORE:
            project, item = self.one(conf)
            self.assertFalse(spry.whole(project, item), conf)
            self.assertTrue(spry.design_due(project, item), conf)
            self.assertEqual(spry.break_due(project, item), "", conf)
            self.assertFalse(spry.falsify_off(project), conf)


class NewProjectClone(WholeClone):
    conf = new_project()

    def test_a_routine_slice_goes_from_the_claim_to_the_first_step(self):
        """CH-281/AC-2: no review of its plan alone."""
        code, out = self.next("SL-2", "--claim", "--as", "slice-open")
        self.assertEqual(code, 0, out)
        self.assertIn("SL-2 · build step 1", out)
        self.assertNotIn("the design review", out.split("SL-2 · ")[-1])


if __name__ == "__main__":
    unittest.main()
