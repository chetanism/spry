"""Tests of merge-check and the merge; `python3 tests/test_spry.py` runs every file."""
import argparse
import contextlib
import io

from common import *  # noqa: F401,F403


class Merge(Base):
    def closed_slice(self, falsify_rows, covers="[AC-1]", design=True):
        text = slice_("SL-1", covers=covers).replace("### Plan", "### Summary\n\n- Lends a book.\n\n### Plan")
        text += "\n### Design review\n\n- 0 Blocker, 1 Should — 0 asked\n" if design else ""
        return text + "\n## Close summary\n\n### Falsify\n\n| Control | Mutation | Expect | Result |\n|---|---|---|---|\n" + falsify_rows

    def check(self, rows, **files):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): self.closed_slice(rows)}, **files)
        return spry.merge_check(t.project(), "SL-1")

    def blocks(self, lines):
        return [text for status, text in lines if status == "block"]

    def test_ready(self):
        lines = self.check("| guard | never true | S-1/AC-1 | caught |\n")
        self.assertEqual(self.blocks(lines), [])
        self.assertIn(("ok", "S-1/AC-1 proven — 1 test"), lines)

    def test_a_bare_survivor_blocks_and_a_reasoned_one_waits_for_a_person(self):
        self.assertTrue(self.blocks(self.check("| guard | never true | S-1/AC-1 | survived |\n")))
        lines = self.check("| guard | never true | S-1/AC-1 | survived — logged only |\n")
        self.assertEqual(self.blocks(lines), [])
        self.assertTrue(any(s == "warn" and '"logged only" — a person accepts this' in x for s, x in lines), lines)

    def test_a_bugs_keep_working_lines_are_pinned_by_tests(self):
        """CH-195: each `K-<k>` line of a bug's `What must keep working` is cited by a test named `B-<n>/K-<k>`,
        as a criterion is; one no test names is a warning, for QA to check by hand."""
        B = f"{F}/bugs/B-1-b"
        bug = ("---\nid: B-1\ntitle: Overdue fee doubles\nstate: ready\nowner: A\naudience: 4\nseverity: major\n---\n"
               "# B-1 · Overdue fee doubles\n\n## What happens\n\nx\n\n## What must keep working\n\n"
               "- K-1 · a fee under a day is free\n- K-2 · a returned book clears its fee\n\n## Slices\n")
        sl = self.closed_slice("| g | m | B-1 | caught |\n", covers="[]").replace("id: SL-1", "id: SL-2")
        t = self.tree(**{f"{B}/README.md".replace("/", "__"): bug, f"{B}/SL-2-fix.md".replace("/", "__"): sl,
                         "src__fee.test.ts": 'test("B-1/K-1 a fee under a day is free", () => {})\n'
                                             'test("B-1/K-20 a later line is not K-2", () => {})\n'
                                             'test("B-1 the fee is charged once", () => {})\n'})
        lines = spry.merge_check(t.project(), "SL-2")
        self.assertIn(("ok", "B-1/K-1 pinned — 1 test"), lines)
        self.assertIn(("warn", "B-1/K-2 — what must keep working, and no test names `B-1/K-2`; QA must check it by hand"), lines)
        self.assertEqual(spry.keep_working(bug), ["K-1", "K-2"])

    def test_a_guard_no_test_reaches_blocks_until_a_reason_is_written(self):
        """CH-197: the tool writes `survived — no test reaches it`; only a person's reason after it lets it go
        to the merge's ask."""
        self.assertIn("no test reaches it: write one", " ".join(self.blocks(self.check("| g | m | S-1/AC-1 | survived — no test reaches it |\n"))))
        lines = self.check("| g | m | S-1/AC-1 | survived — no test reaches it; logged only |\n")
        self.assertEqual(self.blocks(lines), [])
        self.assertTrue(any(s == "warn" and "logged only" in x for s, x in lines), lines)

    def test_no_falsify_results_blocks(self):
        self.assertIn("no falsify results", " ".join(self.blocks(self.check(""))))

    def test_falsify_turned_off_asks_for_no_results(self):
        """`falsify.enabled: false`: merge-check passes a slice with no Falsify table, and `falsify` does nothing."""
        off = {**CONFIG, "falsify": {**CONFIG.get("falsify", {}), "enabled": False}}
        lines = self.check("", **{"spry__spry.config.json": json.dumps(off)})
        self.assertEqual(self.blocks(lines), [])
        self.assertIn(("ok", "falsify: off in this project (`falsify.enabled: false`)"), lines)
        project = self.tree(**{"spry__spry.config.json": json.dumps(off)}).project()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = spry.cmd_falsify(project, argparse.Namespace(action="suggest"))
        self.assertEqual(code, 0)
        self.assertIn("falsify is off", out.getvalue())

    def design(self, section):
        """merge-check's design-review lines for a slice whose work order ends with `section`."""
        text = self.closed_slice("| g | m | S-1/AC-1 | caught |\n", design=False).replace("\n## Close summary", section + "\n## Close summary")
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): text, "spry__spry.config.json": json.dumps(CONFIG)})
        lines = spry.merge_check(t.project(), "SL-1")
        self.assertEqual(self.blocks(lines), [], "a design review never blocks")
        return [(status, said) for status, said in lines if said.startswith("design review")]

    def test_a_work_order_nobody_reviewed_warns(self):
        """CH-190: the design review always runs, with no switch to turn it on."""
        (status, said), = self.design("")
        self.assertEqual(status, "warn")
        self.assertIn("none recorded", said)
        (status, said), = self.design("\n### Design review\n\n- It looked fine.\n")
        self.assertEqual(status, "warn", "a section without the counts is not a review")

    def test_a_recorded_design_review_is_shown(self):
        self.assertEqual(self.design("\n### Design review\n\n- 2 Blocker, 5 Should — 2 asked\n- Blocker: tenant on the table — asked\n"),
                         [("ok", "design review: 2 Blocker, 5 Should — 2 asked")])
        self.assertEqual(self.design("\n### Design review\n\n0 Blockers, 1 Should - 0 asked\n"),
                         [("ok", "design review: 0 Blocker, 1 Should — 0 asked")])

    def test_a_blocker_that_was_not_asked_warns(self):
        (status, said), = self.design("\n### Design review\n\n- 3 Blocker, 1 Should — 1 asked\n")
        self.assertEqual(status, "warn")
        self.assertIn("2 went unasked", said)

    def test_planning_review_and_slices_pick_are_gone(self):
        def warned(config):
            t = self.tree(**{"spry__spry.config.json": json.dumps(config)})
            return [str(p) for p in spry.check(t.project()) if p.level == "warning"]
        self.assertFalse([p for p in warned(CONFIG) if "is gone" in p])
        warned = warned({**CONFIG, "planning": {"review": "always"}, "slices": {"pick": "ask"}})
        self.assertProblem(warned, "`planning.review` is gone")
        self.assertProblem(warned, "`slices.pick` is gone")

    def test_open_slice_blocks(self):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): slice_("SL-1", state="open")})
        self.assertIn("state is `open`", " ".join(self.blocks(spry.merge_check(t.project(), "SL-1"))))

    def test_unproven_criterion_warns_but_does_not_block(self):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): self.closed_slice("| g | m | S-1/AC-1 | caught |\n"),
                         "src/a.test.ts": "nothing\n"})
        lines = spry.merge_check(t.project(), "SL-1")
        self.assertEqual(self.blocks(lines), [])
        self.assertTrue(any(s == "warn" and "QA must check it" in x for s, x in lines))

    def test_message_carries_the_trailers(self):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): self.closed_slice("")})
        message = spry.merge_message(t.project(), "SL-1")
        subject, _, body = message.partition("\n\n")
        self.assertEqual(subject, "SL-1 Slice SL-1 (#1)")
        self.assertIn("- Lends a book.", body)
        self.assertTrue(body.rstrip().endswith("Slice: SL-1\nParent: S-1\nCovers: S-1/AC-1"))

    def test_message_says_when_the_gate_stood_in_for_ci(self):
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): self.closed_slice("")})
        message = spry.merge_message(t.project(), "SL-1", "billing  lock")
        self.assertRegex(message.rstrip().split("\n")[-1], r"^CI: did not run \(billing lock\); gate green locally at \S+$")


class MergeFlowBase(unittest.TestCase):
    """A slice's PR against a real remote, with gh faked: what `merge-ready` and `merge-finish` run on."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(rmtree, self.tmp, True)
        self.remote = os.path.join(self.tmp, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", self.remote], check=True)
        files = base()
        files[f"{S}/SL-1-a.md"] = Merge().closed_slice("| guard | never true | S-1/AC-1 | caught |\n")
        files[f"{S}/SL-2-b.md"] = slice_("SL-2", state="planned", check=False).replace("pr: 1\n", "")
        files[f"{S}/SL-1-a.md"] = files[f"{S}/SL-1-a.md"].replace("state: closed", "state: open")
        seed = Tree(files).root
        self.addCleanup(rmtree, seed, True)
        git_repo(seed)("push", "-q", self.remote, "main")
        self.root = os.path.join(self.tmp, "clone")
        subprocess.run(["git", "clone", "-q", self.remote, self.root], check=True)
        for key, value in (("user.email", "t@t"), ("user.name", "t")):
            self.git("config", key, value)
        self.git("switch", "-qc", "sl-1-a")
        self.edit(f"{S}/SL-1-a.md", "state: open", "state: closed")
        self.git("commit", "-qam", "docs(slice): SL-1 close summary")
        self.git("push", "-q", "origin", "sl-1-a")
        self.checks = [{"name": "test", "bucket": "pass", "link": "https://x/actions/runs/7/job/1"}]
        self.jobs = [{"name": "test", "steps": [{"name": "run"}]}]
        self.body, self.calls, self.decision, self.author = "old body", [], "", "t"

    def git(self, *args, root=None):
        return subprocess.run(["git", *args], cwd=root or self.root, check=True, capture_output=True, text=True).stdout.strip()

    def edit(self, rel, old, new):
        path = os.path.join(self.root, rel)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new))

    def gh(self, _project, *args, input=None):
        self.calls.append(args)
        ok = lambda out="": subprocess.CompletedProcess(args, 0, out, "")
        if args[:2] == ("pr", "view"):
            head = self.git("rev-parse", "origin/sl-1-a")
            return ok(json.dumps({"state": "OPEN", "isDraft": False, "headRefName": "sl-1-a", "headRefOid": head,
                                  "body": self.body, "reviewDecision": self.decision,
                                  "author": {"login": self.author}}))
        if args[:2] == ("pr", "checks"):
            return ok(json.dumps(self.checks))
        if args[:2] == ("run", "view"):
            return ok(json.dumps({"jobs": self.jobs}))
        if args[:2] == ("pr", "edit"):
            self.body = input
            return ok()
        if args[:2] == ("pr", "merge"):  # squash, as GitHub would: one commit on main with the PR's tree
            work = os.path.join(self.tmp, "github")
            subprocess.run(["git", "clone", "-q", self.remote, work], check=True)
            self.git("config", "user.email", "g@g", root=work)
            self.git("config", "user.name", "g", root=work)
            self.git("merge", "-q", "--squash", "origin/sl-1-a", root=work)
            subprocess.run(["git", "commit", "-qF", "-"], cwd=work, input=args[args.index("--subject") + 1] + "\n\n"
                           + args[args.index("--body") + 1], text=True, check=True)
            self.git("push", "-q", "origin", "main", root=work)
            rmtree(work)
            return ok()
        return ok("[]")

    def run_tool(self, *args):
        out = io.StringIO()
        with unittest.mock.patch.object(spry, "gh_run", self.gh), contextlib.redirect_stdout(out):
            code = spry.main(["--root", self.root, *args])
        return code, out.getvalue()



class MergeFlow(MergeFlowBase):
    """`merge-ready` and `merge-finish` (CH-70): merging.md's steps, run by the tool against a real remote,
    with gh faked."""

    def test_ready_refreshes_the_body_and_names_the_command_that_merges(self):
        code, out = self.run_tool("merge-ready", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ checks: 1 check green", out)
        self.assertIn("✓ PR body refreshed from the slice file", out)
        self.assertIn("SL-1", self.body)
        self.assertIn("ready — ask: squash PR #1 `SL-1 Slice SL-1` into main with `Slice: SL-1`", out)
        self.assertTrue(out.rstrip().endswith("then: spry.py slice merge-finish 1"), out)
        code, out = self.run_tool("merge-ready")
        self.assertIn("✓ PR body is the slice file's", out, "the current branch's slice, with no target")

    def test_the_ask_lists_the_choices_taken_alone(self):
        """CH-189: the third decision the person owns — what the work order chose without asking — is
        listed in the ask, one line each, wrapped lines joined; "None." lists nothing."""
        path = os.path.join(self.root, f"{S}/SL-1-a.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace("## Close summary", "### Choices taken\n\n- **A queue table**, not Redis — it\n"
                                      "  needs no new service\n- **Soft delete** — the audit reads old rows\n\n## Close summary", 1))
        self.git("commit", "-qam", "choices")
        self.git("push", "-q", "origin", "sl-1-a")
        code, out = self.run_tool("merge-ready", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("choices taken alone (2) — list each in the ask; the person may veto any:", out)
        self.assertIn("  - **A queue table**, not Redis — it needs no new service", out)
        self.assertIn("and seeing the 2 choices taken alone", out)
        self.assertLess(out.index("choices taken alone (2)"), out.index("ready — ask"))
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        start = text.index("### Choices taken")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text[:start] + "### Choices taken\n\nNone.\n\n" + text[text.index("## Close summary"):])
        self.git("commit", "-qam", "none")
        self.git("push", "-q", "origin", "sl-1-a")
        code, out = self.run_tool("merge-ready", "1")
        self.assertNotIn("choices taken alone", out)
        self.assertEqual(spry.choices_listed("### Choices taken\n\n- None.\n"), [], "a bulleted None lists nothing")
        self.assertEqual(spry.choices_taken("### Choices taken\n\n- none\n"), 0)

    def test_red_and_pending_checks_block(self):
        self.checks[0]["bucket"] = "fail"
        code, out = self.run_tool("merge-ready", "SL-1")
        self.assertEqual(code, 1)
        self.assertIn("✗ checks red: test — never merge a red PR", out)
        self.checks[0]["bucket"] = "pending"
        self.assertIn("✗ checks pending: test — `spry.py slice merge-ready 1 --wait`", self.run_tool("merge-ready", "1")[1])

    def test_wait_waits_for_pending_checks_on_this_machine(self):
        """CH-76: one call waits for CI, rather than a look by the agent each time."""
        self.checks[0]["bucket"] = "pending"
        looks = []

        def nap(_seconds):
            looks.append(1)
            if len(looks) == 2:
                self.checks[0]["bucket"] = "pass"
        with unittest.mock.patch.object(spry.time, "sleep", nap):
            code, out = self.run_tool("merge-ready", "1", "--wait", "5")
        self.assertEqual((code, len(looks)), (0, 2), out)
        self.assertIn("… checks pending: test — waiting up to 5 min", out)
        self.assertIn("✓ checks: 1 check green", out)
        self.checks[0]["bucket"] = "pending"
        with unittest.mock.patch.object(spry.time, "sleep", lambda _s: None), \
                unittest.mock.patch.object(spry.time, "monotonic", side_effect=[0, 0, 400, 400]):
            code, out = self.run_tool("merge-ready", "1", "--wait", "5")
        self.assertEqual(code, 1, "still pending when the wait runs out: blocked, as without --wait")
        self.assertIn("✗ checks pending: test", out)

    def test_a_session_too_big_is_told_to_clear_before_the_ask(self):
        """CH-77: the context check before a merge's ask."""
        with unittest.mock.patch.object(spry, "session_context", lambda _p: 400_000):
            out = self.run_tool("merge-ready", "1")[1]
        self.assertIn("… this session carries 400k tokens of context", out)
        self.assertIn("then `/spry:merge 1`", out)
        self.assertNotIn("this session carries", self.run_tool("merge-ready", "1")[1])

    def test_brief_gives_the_slice_and_its_changes_in_one_call(self):
        """CH-76: the work order, the criteria in words and the files changed; --diff adds the diff."""
        with open(os.path.join(self.root, "lend.py"), "w", encoding="utf-8") as handle:
            handle.write("def lend():\n    return 1\n")
        self.git("add", "lend.py")
        self.git("commit", "-qm", "lend")
        code, out = self.run_tool("brief", "SL-1")
        self.assertEqual(code, 0)
        self.assertIn("**SL-1", out)
        self.assertIn("## Work order", out)
        self.assertIn("## Changed since origin/main", out)
        self.assertIn("lend.py", out)
        self.assertNotIn("## Diff", out)
        self.assertIn("+    return 1", self.run_tool("brief", "SL-1", "--diff")[1])

    def test_a_close_brief_says_whether_a_rebase_is_due(self):
        """CH-82: the close's first facts come with the brief — the tree, and how far the main branch moved."""
        code, out = self.run_tool("brief", "SL-1", "--as", "slice-close")
        self.assertEqual(code, 0, out)
        self.assertIn("## Before the close\n\n- working tree: committed\n- `origin/main` has not moved: no rebase", out)
        self.assertIn("## Close — `/spry:slice-close [SL-n]`", out)
        other = os.path.join(self.tmp, "other")
        subprocess.run(["git", "clone", "-q", self.remote, other], check=True)
        for key, value in (("user.email", "t@t"), ("user.name", "t")):
            self.git("config", key, value, root=other)
        self.git("commit", "-q", "--allow-empty", "-m", "moved", root=other)
        self.git("push", "-q", "origin", "main", root=other)
        with open(os.path.join(self.root, "new.py"), "w", encoding="utf-8") as handle:
            handle.write("x = 1\n")
        out = self.run_tool("brief", "SL-1", "--as", "slice-close")[1]
        self.assertIn("- working tree: 1 uncommitted file — commit first", out)
        self.assertIn("- `origin/main` has 1 commit this branch lacks — `git rebase origin/main`", out, "it fetched")
        self.assertNotIn("## Before the close", self.run_tool("brief", "SL-1")[1])

    def test_ci_that_never_started_is_stood_in_for_by_the_gate(self):
        self.checks[0]["bucket"], self.jobs[0]["steps"] = "fail", []
        with unittest.mock.patch.object(spry, "gate", lambda *a, **k: 0) as _:
            code, out = self.run_tool("merge-ready", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("! CI did not run (CI could not start — test ran no step); gate green locally", out)
        self.assertIn('then: spry.py slice merge-finish 1 --ci-local "CI could not start — test ran no step"', out)
        with unittest.mock.patch.object(spry, "gate", lambda *a, **k: 1):
            self.assertIn("the gate on the PR's head is red", self.run_tool("merge-ready", "1")[1])

    def ci_mode(self, mode):
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            conf = json.load(handle)
        conf["ci"] = {"mode": mode}
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(conf, handle)
        self.git("commit", "-qam", "ci mode")
        self.git("push", "-q", "origin", "sl-1-a")

    def test_under_ci_mode_light_the_gate_on_the_head_is_the_proof_and_nobody_accepts_an_exception(self):
        """CH-182: CI runs no tests under light, so the local gate is the proof — no reason asked, no `!`."""
        self.ci_mode("light")
        with unittest.mock.patch.object(spry, "gate", lambda *a, **k: 0):
            code, out = self.run_tool("merge-ready", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ the tests run in the local gate (ci.mode light); gate green on the PR's head", out)
        self.assertNotIn("!", out.split("ready — ask")[0])
        self.assertIn("then: spry.py slice merge-finish 1\n", out + "\n")
        with unittest.mock.patch.object(spry, "gate", lambda *a, **k: 1):
            self.assertIn("the gate on the PR's head is red", self.run_tool("merge-ready", "1")[1])
        self.checks[0]["bucket"] = "fail"
        self.assertIn("✗ checks red", self.run_tool("merge-ready", "1")[1], "light's own check still counts")
        self.checks.clear()
        self.ci_mode("off")
        with unittest.mock.patch.object(spry, "gate", lambda *a, **k: 0):
            code, out = self.run_tool("merge-ready", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ the tests run in the local gate (ci.mode off)", out)

    def test_a_green_spry_gate_status_on_the_head_stands_for_the_gate(self):
        """CH-185: a closer on another machine sees the gate that ran — no gate here."""
        self.ci_mode("light")
        status = {"statuses": [{"context": "spry/gate", "state": "success", "description": "local gate green in 4m",
                                "updated_at": "2026-12-15T10:20:00Z"}]}
        plain = self.gh
        def gh(project, *args, input=None):
            if args[:1] == ("api",) and args[1].endswith("/status"):
                self.calls.append(args)
                return subprocess.CompletedProcess(args, 0, json.dumps(status), "")
            return plain(project, *args, input=input)
        def no_gate(*a, **k):
            raise AssertionError("the gate ran")
        with unittest.mock.patch.object(self, "gh", gh), unittest.mock.patch.object(spry, "gate", no_gate):
            code, out = self.run_tool("merge-ready", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("`spry/gate` green on the PR's head — local gate green in 4m, 2026-12-15 10:20", out)
        status["statuses"][0]["state"] = "failure"
        with unittest.mock.patch.object(self, "gh", gh), unittest.mock.patch.object(spry, "gate", lambda *a, **k: 0):
            self.assertIn("gate green on the PR's head", self.run_tool("merge-ready", "1")[1], "a red one runs the gate")

    def test_a_full_gate_posts_its_result_on_a_clean_pushed_head(self):
        posted = []
        def gh(_project, *args, input=None):
            posted.append(args)
            return subprocess.CompletedProcess(args, 0, "{}", "")
        project = spry.Project(self.root)
        with unittest.mock.patch.object(spry, "gh_run", gh), \
                unittest.mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "", "SPRY_GATE_STATUS": ""}):
            self.assertFalse(spry.post_gate_status(project, 0, {}, 60), "the remote is not GitHub")
            self.git("remote", "set-url", "origin", "https://github.com/o/r.git")
            self.git("config", "remote.origin.pushurl", self.remote)
            self.assertTrue(spry.post_gate_status(project, 0, {"mode": "tests-only"}, 61, say=lambda _t: None))
            self.assertEqual(posted[-1][:4], ("api", "-X", "POST", "repos/{owner}/{repo}/statuses/" + self.git("rev-parse", "HEAD")))
            self.assertIn("description=local gate green (tests-only) in 1m01s", posted[-1])
            self.assertIn("state=success", posted[-1])
            self.edit(f"{S}/SL-1-a.md", "state: closed", "state: open")
            self.assertFalse(spry.post_gate_status(project, 1, {}, 5), "a dirty tree is not the commit")
            self.git("commit", "-qam", "unpushed")
            self.assertFalse(spry.post_gate_status(project, 1, {}, 5), "GitHub does not know the commit")
        self.assertEqual(len(posted), 1)

    def test_under_ci_mode_light_finish_merges_with_the_mode_in_the_trailer(self):
        self.ci_mode("light")
        code, out = self.run_tool("merge-finish", "1")
        self.assertEqual(code, 1, out)
        self.assertIn("✗ no green gate on the PR's head", out, "nothing shows the gate ran")
        self.assertFalse([c for c in self.calls if c[:2] == ("pr", "merge")])
        self.checks.append({"name": "spry/gate", "bucket": "fail", "link": ""})
        status = {"statuses": [{"context": "spry/gate", "state": "success"}]}
        plain = self.gh
        def gh(project, *args, input=None):
            if args[:1] == ("api",) and args[1].endswith("/status"):
                return subprocess.CompletedProcess(args, 0, json.dumps(status), "")
            return plain(project, *args, input=input)
        with unittest.mock.patch.object(self, "gh", gh):
            code, out = self.run_tool("merge-finish", "1")
        self.assertEqual(code, 0, out)
        merge = [c for c in self.calls if c[:2] == ("pr", "merge")][0]
        self.assertIn("CI: ci.mode light; gate green locally at", merge[merge.index("--body") + 1])

    def test_another_branch_a_team_without_approval_and_a_moved_base_block(self):
        self.git("switch", "-q", "main")
        self.assertIn("✗ this tree is on `main` — `git checkout sl-1-a`", self.run_tool("merge-ready", "1")[1])
        self.git("switch", "-q", "sl-1-a")
        work = os.path.join(self.tmp, "other")
        subprocess.run(["git", "clone", "-q", self.remote, work], check=True)
        with open(os.path.join(work, S, "SL-1-a.md"), "a", encoding="utf-8") as handle:
            handle.write("\nmoved\n")
        self.git("-c", "user.name=o", "-c", "user.email=o@o", "commit", "-qam", "touch", root=work)
        self.git("push", "-q", "origin", "main", root=work)
        code, out = self.run_tool("merge-ready", "1")
        self.assertEqual(code, 1)
        self.assertIn(f"✗ main gained 1 commit touching this PR's files ({S}/SL-1-a.md) — the checks are against "
                      "an old base: rebase, push, and run this again", out)

    def team(self, approval=None):
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            conf = json.load(handle)
        conf["team"] = {"members": [{"name": "A", "github": "lead"}, {"name": "B", "github": "dev"}]}
        if approval is not None:
            conf["team"]["approval"] = approval
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(conf, handle)

    def test_a_team_pr_merges_approved_unless_its_author_is_exempt_or_a_missing_approval_only_warns(self):
        self.author = "dev"
        self.team()
        code, out = self.run_tool("merge-ready", "1")
        self.assertEqual(code, 1, out)
        self.assertIn("✗ review decision is none — a team PR merges approved", out)
        self.decision = "APPROVED"
        self.assertIn("✓ approved", self.run_tool("merge-ready", "1")[1])
        self.decision = "REVIEW_REQUIRED"
        self.team({"exempt": ["@Lead"]})
        self.assertIn("✗ review decision is review required — a team PR merges approved",
                      self.run_tool("merge-ready", "1")[1], "only the exempt login's own PRs")
        self.author = "lead"
        code, out = self.run_tool("merge-ready", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ review decision is review required — @lead merges without an approval", out)
        self.author = "dev"
        self.team({"missing": "warn"})
        code, out = self.run_tool("merge-ready", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("! review decision is review required — the person merges without an approval", out)
        self.assertIn("the person accepting the 1 `!` above", out)
        self.decision = "CHANGES_REQUESTED"
        self.team({"missing": "warn", "exempt": ["dev"]})
        self.assertIn("✗ review decision is changes requested — answer the review first",
                      self.run_tool("merge-ready", "1")[1], "neither setting waives an objection")

    def test_a_malformed_team_approval_is_a_check_error(self):
        self.team({"missing": "maybe"})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            spry.main(["--root", self.root, "check"])
        self.assertIn("`team.approval` is", out.getvalue())

    def ci_index(self, index):
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            conf = json.load(handle)
        conf["ci"] = {**(conf.get("ci") or {}), "index": index}
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(conf, handle)

    def test_under_the_daily_index_finish_leaves_the_tables_to_ci(self):
        """CH-211: CI refreshes the tables once a day; the merge writes no refresh commit."""
        self.ci_index("daily")
        code, out = self.run_tool("merge-finish", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ progress tables: CI refreshes them once a day (`ci.index: daily`)", out)
        self.assertNotIn("refresh progress", self.git("log", "-1", "--format=%s", "main", root=self.remote))

    def test_finish_squashes_comes_home_writes_the_tables_and_names_what_is_unblocked(self):
        """`ci.index` unset is `merge`: a workflow with no daily job never goes without the tables."""
        head = self.git("rev-parse", "HEAD")
        code, out = self.run_tool("merge-finish", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ merged PR #1 — SL-1 Slice SL-1 (#1)", out)
        merge = [c for c in self.calls if c[:2] == ("pr", "merge")][0]
        self.assertIn("--match-head-commit", merge)
        self.assertIn(head, merge)
        self.assertIn("Slice: SL-1", merge[merge.index("--body") + 1])
        self.assertEqual(self.git("branch", "--show-current"), "main")
        self.assertEqual(self.git("branch", "--list", "sl-1-a"), "", "the local branch is deleted")
        self.assertIn("✓ main gained no code the PR's checks did not see — nothing to run", out)
        self.assertIn("✓ progress tables written and pushed", out)
        self.assertEqual(self.git("log", "-1", "--format=%s", "main", root=self.remote),
                         "chore(spry): refresh progress after #1 [skip ci]")
        self.assertIn("→ unblocked: SL-2 Slice SL-2 — the next planned slice of S-1", out)

    def finish_beside_main(self, on="", **config):
        """`merge-finish` in this tree while another worktree has the main branch checked out; it ends `on` its home branch, or on none."""
        if config:
            path = os.path.join(self.root, "spry", "spry.config.json")
            with open(path, encoding="utf-8") as handle:
                conf = json.load(handle)
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({**conf, **config}, handle)
            self.git("commit", "-qam", "docs(slice): settings")
            self.git("push", "-q", "origin", "sl-1-a")
        other = os.path.join(self.tmp, "beside")
        self.git("worktree", "add", "-q", other, "main")
        if on:
            self.assertEqual(self.run_tool("worktree", "claim", os.path.basename(self.root))[0], 0)
        with open(os.path.join(other, "wip.txt"), "w", encoding="utf-8") as handle:
            handle.write("someone's work\n")
        was = self.git("rev-parse", "HEAD", root=other)
        code, out = self.run_tool("merge-finish", "1")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.git("rev-parse", "HEAD", root=other), was, "the other worktree is left as it was")
        self.assertEqual(self.git("branch", "--show-current", root=other), "main")
        self.assertEqual(self.git("status", "--porcelain", root=other), "?? wip.txt")
        self.assertEqual(self.git("branch", "--list", "sl-1-a"), "")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "main", root=self.remote))
        self.assertEqual(self.git("branch", "--show-current"), on)
        self.assertRegex(out, rf"✓ at origin/main \w+, on {f'`{on}`' if on else 'no branch'}: {re.escape(other)} holds main, and is not updated; `sl-1-a` deleted")
        self.assertNotIn("! at origin", out)
        self.assertIn("✓ progress tables written and pushed", out)
        self.assertIn("→ unblocked: SL-2", out)
        return other

    def test_finish_completes_where_another_worktree_holds_the_main_branch(self):
        """CH-269/AC-6: this tree ends on the newest main branch's files, and the next slice starts from them."""
        self.finish_beside_main()
        merged = self.git("rev-parse", "HEAD")
        self.assertNotEqual(self.git("rev-parse", "main"), merged, "the local main branch is behind")
        self.assertEqual(spry.claim(spry.Project(self.root), "SL-2"), "sl-2-b")
        self.assertEqual(self.git("rev-parse", "HEAD"), merged)

    def test_finish_completes_in_a_worktree_spry_did_not_make(self):
        """CH-269/AC-6: with a `worktrees` block too, a worktree with no home branch ends at the main branch's head."""
        self.git("switch", "-q", "--detach")
        mine = os.path.join(self.tmp, "mine")
        self.git("worktree", "add", "-q", mine, "sl-1-a")
        self.root = mine
        self.finish_beside_main(worktrees={"max": 2})

    def test_finish_in_a_worktree_spry_made_names_the_folder_that_holds_the_main_branch(self):
        """CH-269/AC-6: the worktree goes to its home branch, and the merge says where the main branch is."""
        self.git("switch", "-q", "--detach")
        mine = os.path.join(self.tmp, "mine-1")
        self.git("worktree", "add", "-q", mine, "sl-1-a")
        self.root = mine
        self.finish_beside_main(on="alt1", worktrees={"max": 2, "home_branch": "alt{index}"})

    def test_finish_says_the_home_branch_when_no_folder_holds_the_main_branch(self):
        self.git("switch", "-q", "--detach")
        mine = os.path.join(self.tmp, "mine-1")
        self.git("worktree", "add", "-q", mine, "sl-1-a")
        self.root = mine
        path = os.path.join(mine, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            conf = json.load(handle)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({**conf, "worktrees": {"max": 2, "home_branch": "alt{index}"}}, handle)
        self.git("commit", "-qam", "docs(slice): settings")
        self.git("push", "-q", "origin", "sl-1-a")
        self.assertEqual(self.run_tool("worktree", "claim", "mine-1")[0], 0)
        code, out = self.run_tool("merge-finish", "1")
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"✓ at origin/main \w+, on `alt1`; `sl-1-a` deleted")

    def test_a_claim_leaves_alone_what_another_worktree_has_not_pushed(self):
        """CH-269/AC-6: the main branch another worktree holds has a commit of its own and lacks the merged one: the next
        slice starts from the merged code, and says so."""
        other = self.finish_beside_main()
        self.git("commit", "-q", "--allow-empty", "-m", "someone's, not pushed", root=other)
        merged, out = self.git("rev-parse", "HEAD"), io.StringIO()
        with contextlib.redirect_stdout(out):
            spry.claim(spry.Project(self.root), "SL-2")
        self.assertEqual(self.git("rev-parse", "HEAD"), merged)
        self.assertIn(f"– `sl-2-b` starts from origin/main: main in {other} has commits not pushed", out.getvalue())

    def test_a_fetch_that_fails_stops_the_merge_s_last_part(self):
        """In a worktree with a home branch too: the slice's branch is kept, and nothing says it is done."""
        real = spry.git
        failed = lambda root, *args, **k: (subprocess.CompletedProcess(args, 1, "", "no network") if args[:3] == ("fetch", "-q", "origin")
                                           else real(root, *args, **k))
        project, said = spry.Project(self.root), []
        for row in (None, {"main": False, "name": "x", "record": {"home": "alt1"}}):
            with unittest.mock.patch.object(spry, "git", failed), unittest.mock.patch.object(spry, "here_row", return_value=row), \
                    unittest.mock.patch.object(spry, "worktree_rows", return_value=[]):
                self.assertFalse(spry.merge_update_main(project, {"home_branch": "alt{index}"}, said.append))
            self.assertIn("✗ `git fetch -q origin main` failed: no network", said.pop())

    def test_a_claim_starts_from_a_main_branch_ahead_of_the_remote_s(self):
        self.git("switch", "-q", "main")
        self.git("commit", "-q", "--allow-empty", "-m", "not pushed")
        ahead = self.git("rev-parse", "HEAD")
        spry.claim(spry.Project(self.root), "SL-2")
        self.assertEqual(self.git("rev-parse", "HEAD"), ahead)

    def test_the_gate_s_own_status_is_no_ci_check(self):
        """Under full, a PR whose CI never started is still not-run when the gate posted `spry/gate`."""
        self.checks[:] = [{"name": "spry/gate", "bucket": "pass", "link": ""}]
        with unittest.mock.patch.object(spry, "gh_run", self.gh):
            self.assertEqual(spry.ci_state(spry.Project(self.root), "1")[0], "not-run")
            self.checks.append({"name": "test", "bucket": "pass", "link": "https://x/actions/runs/7/job/1"})
            self.checks[0]["bucket"] = "fail"
            self.assertEqual(spry.ci_state(spry.Project(self.root), "1"), ("green", "1 check green"),
                             "a red local gate is not red CI")

    def test_finish_refuses_what_ready_would(self):
        self.checks[0]["bucket"] = "fail"
        code, out = self.run_tool("merge-finish", "1")
        self.assertEqual(code, 1)
        self.assertIn("never merge a red or pending PR", out)
        self.checks[0]["bucket"] = "pass"
        self.assertIn("✗ --ci-local, but CI ran", self.run_tool("merge-finish", "1", "--ci-local", "x")[1])
        self.assertFalse([c for c in self.calls if c[:2] == ("pr", "merge")], "nothing merged")



class MergeAskFull(MergeFlowBase):
    """CH-217: under `merge.ask: "full"`, a light slice whose close review left nothing for a person merges
    without the ask — every condition the tool's to read, checked at `merge-ready` and again at
    `merge-finish --unasked`. CH-218: the daily list shows what merged, asked or not."""

    REVIEW = "\n### Review\n\n- 0 Blocker, 1 Should — 1 fixed · 2 Nit\n- Recommended a · choices taken: none\n"

    def setUp(self):
        super().setUp()
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({**config, "merge": {"ask": "full"}}, handle)
        self.edit(f"{S}/SL-1-a.md", "audience: 8\n", "audience: 8\nrigor: 0\n")
        self.edit(f"{S}/SL-1-a.md", "\n### Design review\n\n- 0 Blocker, 1 Should — 0 asked\n", "")
        self.edit(f"{S}/SL-1-a.md", "## Close summary\n", "## Close summary\n" + self.REVIEW)
        self.commit("covered")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        self.git("push", "-q", "origin", "sl-1-a")

    def why(self, lines=None):
        p = spry.Project(self.root)
        self.git("fetch", "-q", "origin")
        return spry.coverage(p, p.items["SL-1"], "origin/main", "HEAD", lines)

    def test_a_covered_slice_merges_without_the_ask_and_says_so_in_its_commit(self):
        self.assertEqual(self.why(), [])
        code, out = self.run_tool("merge-ready", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ covered by merge.ask full — no ask", out)
        self.assertNotIn("ready — ask", out)
        self.assertTrue(out.rstrip().endswith("then: spry.py slice merge-finish 1 --unasked"), out)
        code, out = self.run_tool("merge-finish", "1", "--unasked")
        self.assertEqual(code, 0, out)
        self.assertIn("Merged-by: merge.ask full", self.git("log", "--format=%B", "--grep=^Slice: SL-1", "origin/main"))
        daily = self.run_tool("status", "--daily")[1]
        self.assertIn("SL-1 Slice SL-1 (#1) — merged without the ask (`merge.ask: full`)", daily)
        self.assertIn("## Waiting for a yes — each merges with `/spry:merge <n>`\n\n- none", daily)

    def test_each_condition_failing_alone_asks_again(self):
        self.assertEqual(self.why([("warn", "a test may have loosened")]), ["1 `!` for the person: a test may have loosened"])
        with unittest.mock.patch.dict(os.environ, {spry.RUN_ENV: "1"}):
            self.assertEqual(self.why(), [spry.RUN_NO_MERGE], "spry run never merges")
        cases = [
            ("level 1", lambda: self.edit(f"{S}/SL-1-a.md", "rigor: 0\n", ""), "not at `rigor: 0`"),
            ("a Should turned down", lambda: self.edit(f"{S}/SL-1-a.md", "1 Should — 1 fixed", "1 Should — 0 fixed"),
             "1 finding not fixed"),
            ("a Blocker", lambda: self.edit(f"{S}/SL-1-a.md", "- 0 Blocker, 1 Should — 1 fixed", "- 1 Blocker, 1 Should — 2 fixed"),
             "found 1 Blocker"),
            ("a choice hard to undo", lambda: self.edit(f"{S}/SL-1-a.md", "choices taken: none", "choices taken: not all"),
             "did not read every choice taken alone as easy to undo"),
            ("b recommended", lambda: self.edit(f"{S}/SL-1-a.md", "Recommended a", "Recommended c"), "did not recommend *a*"),
            ("a file deleted", lambda: os.remove(os.path.join(self.root, "src", "a.test.ts")), "deletes or renames `src/a.test.ts`"),
            ("a file renamed", lambda: os.rename(os.path.join(self.root, "src", "a.test.ts"), os.path.join(self.root, "src", "b.test.ts")),
             "deletes or renames `src/a.test.ts`"),
        ]
        start = self.git("rev-parse", "HEAD")
        for name, change, said in cases:
            with self.subTest(name):
                change()
                self.commit(name)
                why = self.why()
                self.assertEqual(len(why), 1, why)
                self.assertIn(said, why[0])
                self.git("reset", "-q", "--hard", start)
                self.git("push", "-qf", "origin", "sl-1-a")

    def test_a_main_branch_with_new_code_asks_and_finish_refuses_what_lost_its_cover(self):
        work = os.path.join(self.tmp, "other")
        subprocess.run(["git", "clone", "-q", self.remote, work], check=True)
        with open(os.path.join(work, "src", "lend.ts"), "w", encoding="utf-8") as handle:
            handle.write("export const lend = 1\n")
        self.git("add", "-A", root=work)
        self.git("-c", "user.email=o@o", "-c", "user.name=o", "commit", "-qm", "code on main", root=work)
        self.git("push", "-q", "origin", "main", root=work)
        self.assertIn("origin/main gained code since the branch left it", " ".join(self.why()))
        code, out = self.run_tool("merge-finish", "1", "--unasked")
        self.assertEqual(code, 1, out)
        self.assertIn("✗ merge.ask full no longer covers it", out)
        self.assertNotIn(("pr", "merge"), [c[:2] for c in self.calls], "nothing merged")

    def test_a_warning_after_an_unasked_merge_stops_the_next_until_the_daily_list_shows_it(self):
        home = os.path.join(self.root, ".spry", "pace", "daily")
        os.makedirs(home, exist_ok=True)
        with open(os.path.join(home, "unasked.json"), "w", encoding="utf-8") as handle:
            json.dump([{"pr": "9", "slice": "SL-9", "at": "x", "lines": ["! main gained code"], "seen": False}], handle)
        self.assertIn("an unasked merge (PR #9) printed a `!` the person has not read", " ".join(self.why()))
        code, out = self.run_tool("merge-ready", "1")
        self.assertIn("! after the unasked merge of PR #9 (SL-9): ! main gained code", out, "shown in the ask, for the person")
        self.assertIn("ready — ask", out)
        daily = self.run_tool("status", "--daily")[1]
        self.assertLess(daily.index("Seen after an unasked merge"), daily.index("## Merged"))
        self.assertIn("! main gained code", daily)
        self.assertNotEqual(self.why(), [], "reading the list is not marking it read: an agent may run it")
        self.assertIn("Marked read", self.run_tool("status", "--daily", "--seen")[1])
        self.assertEqual(self.why(), [], "the person's --seen clears it")

    def test_the_session_line_is_offered_once_a_day_and_never_under_run(self):
        self.run_tool("merge-ready", "1")
        self.edit(f"{S}/SL-1-a.md", "rigor: 0\n", "")   # not covered now: it waits for a yes
        self.commit("level 1")
        self.run_tool("merge-ready", "1")
        p = spry.Project(self.root)
        with unittest.mock.patch.dict(os.environ, {spry.RUN_ENV: "1"}):
            self.assertIsNone(spry.daily_offer(p))
        said = spry.daily_offer(p)
        self.assertEqual(said, "daily list: 0 merged, 0 choices taken, 1 PR waiting — `python3 spry/tool/spry.py status --daily`")
        self.assertIsNone(spry.daily_offer(p), "once a day")
        self.assertIn("- PR #1 SL-1 Slice SL-1", self.run_tool("status", "--daily")[1])

    def test_coverage_reads_the_prs_head_not_this_tree(self):
        """A push to the PR's branch from elsewhere is what GitHub merges: coverage read on an older tree
        would let it in unasked."""
        work = os.path.join(self.tmp, "elsewhere")
        subprocess.run(["git", "clone", "-q", "-b", "sl-1-a", self.remote, work], check=True)
        with open(os.path.join(work, "src", "big.ts"), "w", encoding="utf-8") as handle:
            handle.write("export const x = 1\n" * 600)
        self.git("add", "-A", root=work)
        self.git("-c", "user.email=o@o", "-c", "user.name=o", "commit", "-qm", "more", root=work)
        self.git("push", "-q", "origin", "sl-1-a", root=work)
        self.git("fetch", "-q", "origin")   # GitHub now names the new head; this tree is still at the old one
        code, out = self.run_tool("merge-ready", "1")
        self.assertNotIn("✓ covered by merge.ask full", out)
        self.assertIn("this tree is not at the PR's head", out)
        code, out = self.run_tool("merge-finish", "1", "--unasked")
        self.assertEqual(code, 1, out)
        self.assertNotIn(("pr", "merge"), [c[:2] for c in self.calls], "nothing merged")

    def test_the_recommended_line_says_a_and_passes_every_choice_or_there_is_no_cover(self):
        read = lambda line: spry.review_recommended("### Review\n\n- 0 Blocker, 0 Should — 0 fixed\n" + line)  # noqa: E731
        self.assertEqual(read("- Recommended a · choices taken: all easy to undo\n"), ("a", "all easy to undo"))
        for line in ("- Recommended a · choices taken: none easy to undo\n", "- Recommended a · choices taken: all easy to undo except one\n",
                     "- Recommended a · choices taken: not all\n", "- Recommended a\n"):
            self.assertNotIn(read(line)[1], ("none", "all easy to undo"), line)
        self.assertEqual(read("- Recommended a · choices taken: none\n- Recommended c · choices taken: none\n")[0], "c",
                         "a later review that did not say a is read")
        self.edit(f"{S}/SL-1-a.md", "## Close summary", "### Choices taken\n\n- Dropped the loans index\n\n## Close summary")
        self.commit("a choice")
        self.assertIn("the review says no choices were taken, but `### Choices taken` lists 1", " ".join(self.why()))

    def test_a_failure_after_an_unasked_merge_is_recorded_and_stops_the_next(self):
        self.run_tool("merge-ready", "1")
        with unittest.mock.patch.object(spry, "merge_update_main", lambda *_a: False):
            code, out = self.run_tool("merge-finish", "1", "--unasked")
        self.assertEqual(code, 1, out)
        self.assertIn(("pr", "merge"), [c[:2] for c in self.calls], "it merged, then failed")
        unseen = spry.unasked_unseen(spry.Project(self.root))
        self.assertEqual([u["pr"] for u in unseen], ["1"])
        self.assertIn("this tree is not on main", unseen[0]["lines"][0])

    def test_the_daily_list_starts_at_the_persons_mark(self):
        p = spry.Project(self.root)
        self.run_tool("merge-ready", "1")
        self.run_tool("merge-finish", "1", "--unasked")
        self.assertIn("SL-1 Slice SL-1", self.run_tool("status", "--daily")[1])
        self.run_tool("status", "--daily", "--seen")
        self.assertIn("## Merged\n\n- nothing", self.run_tool("status", "--daily")[1], "a merge before the mark is left out")
        self.assertIsNone(spry.daily_offer(p), "nothing since the mark: no line")

    def test_a_whole_suite_finding_alone_is_listed_and_offered(self):
        """CH-222: test growth comes from `/spry:test-all`, into the daily list and its line."""
        p = spry.Project(self.root)
        self.run_tool("status", "--daily", "--seen")
        self.assertIn("no whole-suite run since", self.run_tool("status", "--daily")[1])
        spry.pace_log(p, "test-all", 300, findings=["`src/a.test.ts` took 90s, over `tests.file_seconds` (60s)"])
        self.assertIn("## Tests that grew", self.run_tool("status", "--daily")[1])
        self.assertIn("- `src/a.test.ts` took 90s", self.run_tool("status", "--daily")[1])
        said = spry.daily_offer(spry.Project(self.root))
        self.assertIn("1 test finding from the whole suite", said or "")

    def test_the_session_start_hook_offers_the_line_once_and_never_under_run(self):
        self.run_tool("merge-ready", "1")
        self.edit(f"{S}/SL-1-a.md", "rigor: 0\n", "")
        self.commit("level 1")
        self.run_tool("merge-ready", "1")
        light = spry.Project(self.root, load=False)
        with unittest.mock.patch.dict(os.environ, {spry.RUN_ENV: "1"}):
            self.assertNotIn("systemMessage", spry.hook_session(light, {"source": "startup"}))
        self.assertNotIn("systemMessage", spry.hook_session(light, {"source": "compact"}), "a compaction is no new day")
        said = spry.hook_session(light, {"source": "startup"})
        self.assertIn("daily list: 0 merged, 0 choices taken, 1 PR waiting", said["systemMessage"])
        self.assertNotIn("systemMessage", spry.hook_session(light, {"source": "startup"}), "once a day")

if __name__ == "__main__":
    unittest.main()
