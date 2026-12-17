"""Tests of pace; `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403


class Pace(Base):
    """`spry pace` (DESIGN.md §17): what a session log says, and what the page makes of it."""

    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(rmtree, self.home)
        patcher = unittest.mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": self.home})
        patcher.start()
        self.addCleanup(patcher.stop)

    def log(self, t, name, records):
        folder = os.path.join(self.home, "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(t.root)))
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, name + ".jsonl")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write('{"type":"custom-title","customTitle":"x"}\n')
            handle.write("".join(json.dumps(r) + "\n" for r in records))
        return path

    def session(self):
        return [said(0, "<command-name>/spry:slice-close</command-name>"),
                tool(10, "g", command="python3 spry/tool/spry.py gate"),
                result(70, "g", GATE_OUT),
                tool(75, "q", command="pnpm --filter api exec vitest run src/a.test.ts 2>&1 | tail"),
                result(95, "q"),
                reply(100),
                said(220, "fix lint"),          # 120 s waiting on you
                reply(230),
                said(230 + 3600, "back"),       # an hour away
                reply(3840)]

    def test_shell_lines_take_their_costliest_kind(self):
        kind = spry.pace_bash_kind
        self.assertEqual(kind("cd x && python3 spry/tool/spry.py gate --fast"), "gate")
        self.assertEqual(kind("PATH=a pnpm --filter db exec vitest run x.test.ts | tail"), "tests")
        self.assertEqual(kind("grep vitest package.json"), "tool")
        self.assertEqual(kind("python3 - <<'EOF'\nimport os\nprint('pnpm test')\nEOF"), "tool", "a heredoc body is not a command")
        self.assertEqual(kind("until grep -q done log; do sleep 5; done"), "polling")
        self.assertEqual(kind("git add -A && gh pr create"), "gh")
        self.assertEqual(kind("spry falsify run plan.json"), "falsify")
        self.assertTrue(spry.pace_runs_suite("cd a && turbo run test 2>&1", ["turbo run test"]))
        self.assertFalse(spry.pace_runs_suite("turbo run test --filter=api", ["turbo run test"]))

    def test_a_log_splits_time_into_tools_the_agent_you_and_away(self):
        t = self.tree()
        data = spry.pace_read_log(self.log(t, "a", self.session()), 1800, [])
        d = data["branches"]["sl-1-a"]
        self.assertEqual(d["kinds"], {"agent": 10 + 5 + 5 + 10 + 10, "gate": 60, "tests": 20, "you": 120, "away": 3600})
        self.assertEqual(d["phases"]["close"]["gate"], 60)
        self.assertEqual(d["gates"][0]["steps"], {"spry check": 1.0, "lint": 20.0})
        self.assertFalse(d["gates"][0]["ok"])
        self.assertEqual(d["prompts"], 3)

    def test_a_wait_for_the_check_lock_is_its_own_category(self):
        t = self.tree()
        self.log(t, "a", [said(0, "<command-name>/spry:slice-close</command-name>"),
                          tool(10, "g", command="python3 spry/tool/spry.py gate"), result(1210, "g", GATE_OUT),
                          tool(1215, "f", command="spry falsify run plan.json"), result(1300, "f"),
                          tool(1305, "h", command="python3 spry/tool/spry.py gate"), result(1405, "h", GATE_OUT),
                          reply(1410)])
        # the gate sat 15 minutes behind another worktree's; falsify waited 30 s; the second gate's
        # line was written by another session and ends outside the call, so it stays gate time
        steps = [{"command": "gate", "at": T0 + 1209, "seconds": 300, "waited": 900, "ok": False, "steps": []},
                 {"command": "falsify", "at": T0 + 1299, "seconds": 55, "waited": 30, "controls": 1},
                 {"command": "gate", "at": T0 + 2000, "seconds": 60, "waited": 40, "ok": True, "steps": []}]
        os.makedirs(os.path.join(t.root, ".spry", "pace"))
        with open(os.path.join(t.root, ".spry", "pace", "steps.jsonl"), "w", encoding="utf-8") as handle:
            handle.write("".join(json.dumps({"branch": "sl-1-a", **step}) + "\n" for step in steps))
        p = t.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        self.assertEqual((s["kinds"]["gate"], s["kinds"]["falsify"], s["kinds"]["lock"]), (1200 + 100 - 900, 85 - 30, 930))
        self.assertEqual(s["phases"]["close"]["lock"], 930)
        self.assertIn("waiting for the check lock took 66% (15m30) — other sessions' gates held it", spry.pace_flags(p, s))
        self.assertIn("lock", dict(spry.PACE_GROUPS)["waits"])

    def test_a_wait_while_a_background_task_runs_is_not_on_you(self):
        t = self.tree()
        records = [said(0, "review it"),
                   tool(5, "r", name="Agent", description="review SL-1", run_in_background=True),
                   result(6, "r"), reply(10),
                   said(300, "still there?"),      # you typed, but the review was still running
                   reply(310),
                   said(400, "<task-notification>done</task-notification>", origin="task-notification"),
                   reply(420)]
        d = spry.pace_read_log(self.log(t, "a", records), 1800, [])["branches"]["sl-1-a"]
        self.assertEqual(d["kinds"].get("you", 0), 0)
        self.assertEqual(d["kinds"]["background"], 290 + 90)
        self.assertIn("fixes", d["phases"], "the review agent ending starts the fixes")

    def test_a_rerun_after_a_failure_or_with_full_is_not_a_stamp_miss(self):
        t = self.tree()
        s = {"id": "SL-1", "kinds": {"agent": 100}, "phases": {}, "reviews": [], "limit": 0, "compactions": 0, "suite": 0,
             "gates": [{"at": 0, "ok": False, "tests": True, "code": "x"}, {"at": 1, "ok": True, "tests": True, "code": "x"},
                       {"at": 2, "ok": True, "tests": True, "code": "x", "full": True}]}
        self.assertFalse([f for f in spry.pace_flags(t.project(), s) if "stamp missed" in f])

    def test_a_long_gap_is_away_whatever_ends_it(self):
        t = self.tree()
        records = [said(0, "go"), reply(10),
                   said(10 + 7200, "<cross-session-message>hi</cross-session-message>", origin="peer"), reply(7220),
                   said(7230, "<task-notification>x</task-notification>", origin="task-notification")]
        d = spry.pace_read_log(self.log(t, "a", records), 1800, [])["branches"]["sl-1-a"]
        self.assertEqual(d["kinds"]["away"], 7200)
        self.assertNotIn("session", d["kinds"])

    def test_a_background_task_counts_until_its_own_notice_or_a_clear(self):
        t = self.tree()
        records = [said(0, "go"),
                   tool(5, "b1", command="sleep 100", run_in_background=True), result(6, "b1"),
                   tool(7, "b2", command="sleep 900", run_in_background=True), result(8, "b2"), reply(10),
                   said(100, "<task-notification><tool-use-id>b1</tool-use-id></task-notification>", origin="task-notification"),
                   reply(110),
                   said(200, "anything?"), reply(210),        # b2 still runs: not on you
                   {"type": "system", "subtype": "local_command", "timestamp": at(220), "gitBranch": "sl-1-a"},
                   said(400, "next")]                       # after /clear nothing runs: on you
        d = spry.pace_read_log(self.log(t, "a", records), 1800, [])["branches"]["sl-1-a"]
        self.assertEqual(d["kinds"]["background"], 90 + 90 + 10)
        self.assertEqual(d["kinds"]["you"], 180)

    def test_a_project_in_a_subfolder_keeps_its_own_step_log(self):
        t = self.tree()
        sub = os.path.join(t.root, "app")
        shutil.copytree(os.path.join(t.root, "spry"), os.path.join(sub, "spry"))
        subprocess.run(["git", "init", "-q", t.root], check=True)
        self.assertEqual(os.path.realpath(spry.pace_home(spry.Project(sub))),
                         os.path.realpath(os.path.join(sub, ".spry", "pace")))

    def test_kept_command_heads_drop_secrets(self):
        self.assertEqual(spry.pace_head("GH_TOKEN=abc gh pr merge 3\nmore"), "gh pr merge 3")
        self.assertEqual(spry.pace_head('curl -H "Authorization: Bearer xyz" u'), 'curl -H "Authorization: Bearer … u')

    def test_slice_numbers_come_from_every_log_and_outlive_them(self):
        t = self.tree()
        self.log(t, "a", self.session())
        self.log(t, "b", [said(150, "something else", branch="main"), reply(160, branch="main")])
        p = t.project()
        slices = spry.pace_slices(p, spry.pace_logs(p))
        s = slices["SL-1"]
        self.assertEqual((s["kinds"]["you"], s["kinds"]["elsewhere"]), (0, 120), "you typed in another session meanwhile")
        self.assertEqual(s["sessions"], 1)
        kept = os.path.join(t.root, ".spry", "pace", "slices", "SL-1.json")
        self.assertTrue(os.path.isfile(kept), "a closed slice's numbers are kept")
        rmtree(os.path.join(self.home, "projects"))
        again = spry.pace_slices(p, spry.pace_logs(p))
        self.assertEqual(spry.pace_active(again["SL-1"]), spry.pace_active(s))

    def test_logs_are_read_once_per_size_and_mtime(self):
        t = self.tree()
        self.log(t, "a", self.session())
        p = t.project()
        spry.pace_logs(p)
        with unittest.mock.patch.object(spry, "pace_read_log", side_effect=AssertionError("read again")):
            self.assertEqual(len(spry.pace_logs(p)), 1)

    def test_flags_name_what_stands_out(self):
        t = self.tree()
        s = {"id": "SL-1", "kinds": {"agent": 100, "falsify": 100, "session": 100}, "phases": {}, "reviews": [1] * 4,
             "gates": [{"at": 0, "ok": False, "tests": False, "code": "y"}, {"at": 1, "ok": True, "tests": True, "code": "x"},
                       {"at": 2, "ok": True, "tests": True, "code": "x", "retried": True}],
             "limit": 1, "compactions": 1, "suite": 1}
        flags = " | ".join(spry.pace_flags(t.project(), s))
        for words in ("full gate failed 1×", "through the full gate 2×", "again 1× on code that had passed", "1 quiet retry",
                      "10-minute limit", "another session took 33%", "4 review agents", "1 compaction",
                      "falsify took 33%", "whole suite 1×"):
            self.assertIn(words, flags)

    def test_a_full_gate_after_a_rebase_is_not_a_second_full_gate(self):
        """2a: after the main branch was merged in, the gate runs again on code the slice did not change."""
        t = self.tree()
        gates = [{"at": 0, "ok": True, "tests": True, "code": "x", "base": "a1"},
                 {"at": 1, "ok": True, "tests": True, "code": "y", "base": "b2"}]
        s = {"id": "SL-1", "kinds": {"agent": 100}, "phases": {}, "gates": gates}
        self.assertEqual(spry.pace_reruns(s)["rebased"], 1)
        self.assertFalse(any("through the full gate" in f for f in spry.pace_flags(t.project(), s)))
        self.assertEqual(spry.pace_measures(s)["full gates after a rebase"], 1)
        gates.append({"at": 2, "ok": True, "tests": True, "code": "z", "base": "b2"})
        self.assertIn("tests ran through the full gate 2×, besides 1 after a rebase — §15 expects one full gate",
                      spry.pace_flags(t.project(), s))
        for g in gates:
            del g["base"]
        self.assertIn("tests ran through the full gate 3× — §15 expects one full gate", spry.pace_flags(t.project(), s),
                      "a gate from before the fork point was logged counts as before")
        self.assertIsNone(spry.pace_measures(s)["full gates after a rebase"])

    def test_a_failed_full_gate_names_the_step_that_went_red(self):
        t = self.tree()

        def gate(at, *red):
            return {"at": at, "ok": not red, "steps": [["lint", 1.0, "lint" not in red], ["affected tests", 9.0, "affected tests" not in red]]}

        def flag(*gates):
            s = {"id": "SL-1", "kinds": {"agent": 100}, "phases": {}, "reviews": [], "gates": list(gates)}
            return [f for f in spry.pace_flags(t.project(), s) if "full gate failed" in f][0]
        tests = flag(gate(0, "affected tests"), gate(1, "affected tests"), gate(2, "lint"))
        self.assertIn("the full gate failed 3×: affected tests 2×, lint 1×", tests)
        self.assertIn("`gate --failed` reruns the tests", tests)
        self.assertIn("`slices.steps.tests`", flag(gate(0, "affected tests")))
        self.assertIn("fast checks while building catch most of that earlier", flag(gate(0, "lint")))
        self.assertEqual("the full gate failed 1× — fast checks while building catch most of that earlier",
                         flag({"at": 0, "ok": False, "steps": [["lint", 1.0]]}), "a log line from before steps were marked")
        s = {"id": "SL-1", "kinds": {"agent": 100}, "phases": {}, "gates": [gate(0, "lint", "affected tests"), gate(1, "lint"), gate(2)]}
        measured = spry.pace_measures(s)
        self.assertEqual((measured["full gates failed"], measured["full gates failed in tests"]), (2, 1))

    def test_the_page_compares_before_and_after_a_change(self):
        t = self.tree(**{"spry__knowledge__process-changes.md": "| Date | Change | Kind | Files | Why |\n|---|---|---|---|---|\n"
                         "| 2026-09-01 | Gate once per slice | local | x | y |\n"})
        change = datetime.datetime(2026, 9, 1).timestamp()

        def one(n, offset, agent):
            return {"id": f"SL-{n}", "kinds": {"agent": agent, "you": 60}, "phases": {}, "first": change + offset - 100,
                    "last": change + offset, "sessions": 1, "prompts": 1, "questions": 0, "compactions": 0,
                    "reviews": [], "limit": 0, "slowest": [], "suite": 0, "gates": [], "lines": 100}
        slices = {s["id"]: s for s in [one(n, -1000 * n, 600) for n in range(1, 11)] + [one(n, 1000 * n, 300) for n in range(11, 21)]}
        page = spry.pace_page(t.project(), slices)
        self.assertIn("process change: Gate once per slice", page)
        self.assertIn("| median active time | 11m00 | 6m00 |", page)
        self.assertIn("| median agent share | 91% | 83% |", page)
        few = spry.pace_page(t.project(), {k: v for k, v in slices.items() if int(k[3:]) > 5})
        self.assertIn("too few slices to tell: 5 before, 10 after", few)

    def test_every_spry_update_is_a_change_point_however_many_changes_came_after(self):
        """2a: connect's two update rows fell off a page that showed only the five newest changes."""
        rows = "".join(f"| 2026-09-{d:02d} | Change {d} | local | x | y |\n" for d in range(3, 10))
        t = self.tree(**{"spry__knowledge__process-changes.md": "| Date | Change | Kind | Files | Why |\n|---|---|---|---|---|\n" + rows})
        subprocess.run(["git", "init", "-q", t.root], check=True)
        config = os.path.join(t.root, "spry", "spry.config.json")
        for n, (edit, when) in enumerate([(lambda c: {"spry": "0.200.0", **c}, "2026-09-02T12:00:00"),
                                          (lambda c: {**c, "pace": {"away": 31}}, "2026-09-02T13:00:00")]):
            with open(config, encoding="utf-8") as handle:
                data = json.load(handle)
            with open(config, "w", encoding="utf-8") as handle:
                json.dump(edit(data), handle, indent=2)
            env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
            subprocess.run(["git", "-C", t.root, "add", "-A"], check=True)
            subprocess.run(["git", "-C", t.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm",
                            f"chore(spry): change {n}"], check=True, env=env)
        changes = spry.pace_changes(t.project())
        self.assertEqual([w.split(":")[0] for _t, w in changes][:2], ["spry update", "config"])
        start = datetime.datetime(2026, 9, 1).timestamp()
        slices = {f"SL-{n}": {"id": f"SL-{n}", "kinds": {"agent": 60}, "phases": {}, "first": start + n * 86400 - 50,
                              "last": start + n * 86400 + 43200 + 3600 * (n == 1), "sessions": 1, "prompts": 1, "questions": 0,
                              "compactions": 0, "reviews": [], "limit": 0, "slowest": [], "suite": 0, "gates": []}
                  for n in range(1, 11)}
        page = spry.pace_page(t.project(), slices)
        self.assertIn("spry update: ", page, "an update older than the five newest changes is still listed")
        self.assertNotIn("config: ", page, "an older config commit is not")
        self.assertEqual(page.count("\n### 2026-09-0"), 6)

    def test_compare_takes_a_day_or_refuses_what_it_cannot_read(self):
        t = self.tree()
        self.assertEqual(spry.pace_point(t.project(), "2026-09-01")[1], "the day you named")
        with self.assertRaises(spry.PlanError):
            spry.pace_point(t.project(), "CH-99")
        with self.assertRaises(spry.PlanError):
            spry.pace_point(t.project(), "nonsense")

    def test_the_command_writes_the_page_and_serve_shows_it(self):
        t = self.tree()
        self.log(t, "a", self.session())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(spry.main(["--root", t.root, "pace"]), 0)
            self.assertEqual(spry.main(["--root", t.root, "pace", "SL-1"]), 0)
        self.assertIn("page: .spry/view/pace.md", out.getvalue())
        self.assertIn("| gate | 1m00 |", out.getvalue())
        code, _, body, _ = spry.serve_response(t.project(), "/-/pace")
        self.assertEqual(code, 200)
        self.assertIn("Where the time went", body.decode())
        self.assertIn('href="/-/pace"', body.decode())

    def test_a_passing_merge_check_keeps_the_slice_numbers(self):
        t = self.tree()
        self.log(t, "a", self.session())
        spry.pace_on_merge_check(t.project(), "SL-1")
        self.assertTrue(os.path.isfile(os.path.join(t.root, ".spry", "pace", "slices", "SL-1.json")))

    def spent(self):
        """A session of three requests — the second written as two records — and one subagent."""
        return [said(0, "go"),
                used(reply(10), "r1", input_tokens=1000, output_tokens=100),
                said(20, "<command-name>/spry:slice-close</command-name>"),
                used(tool(30, "g", command="git status"), "r2", input_tokens=10, cache_read_input_tokens=50_000,
                     cache_creation={"ephemeral_1h_input_tokens": 2000, "ephemeral_5m_input_tokens": 400}, output_tokens=200),
                used(tool(31, "h", command="git diff"), "r2", input_tokens=10, cache_read_input_tokens=50_000,
                     cache_creation={"ephemeral_1h_input_tokens": 2000, "ephemeral_5m_input_tokens": 400}, output_tokens=200),
                result(32, "g"), result(33, "h"),
                used(reply(40), "r3", input_tokens=5, cache_read_input_tokens=60_000, cache_creation_input_tokens=1000,
                     output_tokens=10)]

    def test_tokens_are_counted_once_a_request_with_the_subagents_apart(self):
        t = self.tree()
        path = self.log(t, "a", self.spent())
        os.makedirs(os.path.join(path[:-6], "subagents"))
        with open(os.path.join(path[:-6], "subagents", "agent-1.jsonl"), "w", encoding="utf-8") as handle:
            handle.write("".join(json.dumps(r) + "\n" for r in [
                said(34, "build step 1", origin=None), used(reply(36), "s1", input_tokens=3000, output_tokens=400)]))
        d = spry.pace_read_log(path, 1800, [])["branches"]["sl-1-a"]
        self.assertEqual(d["tokens"], {"input": 1015, "cache_read": 110_000, "cache_write_5m": 1400,
                                       "cache_write_1h": 2000, "output": 310})
        self.assertEqual((d["requests"], d["peak"], d["close"][1]), (3, 61_005, 52_410),
                         "a request written as two records counts once; close starts at the request after the skill")
        p = t.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        s["lines"] = 400
        weights = spry.pace_config(p)["weights"]
        n = spry.pace_token_numbers(s, weights)
        self.assertEqual(n["main"], 1015 + 110_000 * 0.1 + 1400 * 1.25 + 2000 * 2 + 310 * 5)
        self.assertEqual((n["sub"], n["agents"], n["requests"]), (3000 + 400 * 5, 1, 3))
        self.assertEqual(n["per100"], (n["main"] + n["sub"]) / 4)
        lines = "\n".join(spry.pace_slice_lines(s, [], spry.pace_config(p)))
        self.assertIn("- tokens: 24k spend, in input-token equivalents — the main session 19k over 3 requests, "
                      "1 subagent 5k (21%); peak context 61k, 52k entering close; 6k per 100 lines", lines)
        self.assertIn("- size: 300–699 lines; ", lines)
        self.assertIn("- spend by phase: close 23k (94%; subagents 5k), other 2k (6%)", lines,
                      "CH-76: each request counted in the phase it fell in; CH-77: a subagent in the phase it started in")
        self.assertIn("- requests that called a tool: 1, 0% of them called one", lines, "r2 made two calls in one request")

    def test_a_step_commit_says_when_the_next_step_belongs_in_a_fresh_session(self):
        """CH-83: a build that outgrew `slices.fresh_context` stops between steps, where nothing is lost."""
        p = self.tree().project()
        with unittest.mock.patch.object(spry, "session_context", return_value=200_000):
            stop = spry.context_stop(p, "/spry:slice-build SL-1")
        self.assertIn("over `slices.fresh_context` (150k)", stop)
        self.assertIn("`/spry:slice-build SL-1`", stop)

    def test_a_build_brief_names_the_rules_that_failed_the_checks_most(self):
        """CH-84: read from the step log's newest gates; a rule that failed fewer than three is not a pattern."""
        t = self.tree()
        p = t.project()
        self.assertNotIn("## Rules that failed", spry.brief(p, "SL-1", skill="slice-build"), "no log yet")
        home = spry.pace_home(p)
        os.makedirs(home, exist_ok=True)
        rows = [{"command": "gate", "ok": False, "red": {"lint": {"eslint(no-shadow)": 2, "eslint(once)": 1}}},
                {"command": "gate", "ok": False, "red": {"lint": {"eslint(no-shadow)": 1}, "types": {"TS2345": 4}}},
                {"command": "falsify"}, {"command": "gate", "ok": True},
                {"command": "gate", "ok": False, "red": {"lint": {"eslint(no-shadow)": 1}, "types": {"TS2345": 1}}},
                {"command": "gate", "ok": False, "red": {"types": {"TS2345": 1}}},
                {"command": "gate", "ok": False, "red": {"types": {"TS2345": 1}}}]
        with open(os.path.join(home, "steps.jsonl"), "w", encoding="utf-8") as handle:
            handle.write("".join(json.dumps(r) + "\n" for r in rows) + "not json\n")
        out = spry.brief(p, "SL-1", skill="slice-build")
        self.assertIn("## Rules that failed the checks most\n\nIn this project's last 6 gates.", out)
        self.assertIn("- types `TS2345` — 4 red gates\n- lint `eslint(no-shadow)` — 3 red gates\n", out)
        self.assertNotIn("eslint(once)", out)
        self.assertNotIn("## Rules that failed", spry.brief(p, "SL-1", skill="slice-close"), "only where code is written")

    def test_brief_says_when_the_session_is_too_big_to_close_in(self):
        """CH-76: past `slices.fresh_context`, the close starts after /clear; a reviewer's --diff never asks."""
        t = self.tree()
        self.log(t, "a", [said(0, "go"), used(reply(10), "r1", input_tokens=10, cache_read_input_tokens=200_000)])
        p = t.project()
        out = spry.brief(p, "SL-1")
        self.assertIn("! this session carries 200k tokens of context, over `slices.fresh_context` (150k)", out)
        self.assertIn("`/spry:slice-close SL-1`", out)
        p.items["SL-1"].fm["state"] = "planned"
        self.assertIn("`/spry:slice-open SL-1`", spry.brief(p, "SL-1"), "CH-77: the open checks too")
        self.assertNotIn("this session carries", spry.brief(p, "SL-1", diff=True))
        p.config.setdefault("slices", {})["fresh_context"] = 0
        self.assertNotIn("this session carries", spry.brief(p, "SL-1"), "0 turns the check off")
        p.config["slices"]["fresh_context"] = 300_000
        self.assertNotIn("this session carries", spry.brief(p, "SL-1"))
        p.config["slices"]["fresh_context"] = "big"
        self.assertTrue(any("slices.fresh_context" in str(e) for e in spry.check(p)))

    def test_plan_and_build_are_sessions_of_their_own(self):
        """CH-78: the context stop restarts the skill that is running; pace counts plan as open, build as build."""
        t = self.tree()
        self.log(t, "a", [said(0, "go"), used(reply(10), "r1", input_tokens=10, cache_read_input_tokens=200_000)])
        p = t.project()
        self.assertIn("`/spry:slice-build SL-1`", spry.brief(p, "SL-1", skill="slice-build"))
        p.items["SL-1"].fm["state"] = "planned"
        self.assertIn("`/spry:slice-plan SL-1`", spry.brief(p, "SL-1", skill="slice-plan"))
        self.assertIn("`/spry:slice-open SL-1`", spry.brief(p, "SL-1"), "no skill named: by the slice's state")
        self.assertEqual([spry.pace_phase_of(s) for s in ("spry:slice-plan", "/spry:slice-build", "slice-open")],
                         ["open", "build", "open"])

    def test_reads_in_a_row_one_call_a_request_are_flagged(self):
        """CH-77, #94: only one read right after another could have gone in one request — a read after an
        edit, or of what a run printed, waits on the call before it."""
        t = self.tree()
        records = [said(0, "<command-name>/spry:slice-open</command-name>")]
        for n in range(25):
            records += [used(tool(10 + 2 * n, f"c{n}", command="sed -n 1,5p a"), f"r{n}", input_tokens=10),
                        result(11 + 2 * n, f"c{n}")]
        self.log(t, "a", records + [reply(80)])
        p = t.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        self.assertEqual((s["tool_requests"], s["lone"], s["batchable"]), (25, 25, 24), "the first read follows nothing")
        self.assertTrue(any(f.startswith("96% of 25 requests that called a tool were one read right after another — "
                                         "alone: Bash read 100% —") for f in spry.pace_flags(p, s)), "the flag names what went alone")
        t = self.tree()
        records = [said(0, "go")]
        for n in range(25):
            given = {"command": "sed -n 1,5p a"} if n % 2 else {"command": "sed -i s/a/b/ a"}
            records += [used(tool(10 + 2 * n, f"c{n}", **given), f"r{n}", input_tokens=10), result(11 + 2 * n, f"c{n}")]
        self.log(t, "a", records + [reply(80)])
        p = t.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        self.assertEqual((s["lone"], s["batchable"]), (25, 0))
        self.assertFalse(any("one read right after another" in f for f in spry.pace_flags(p, s)),
                         "every request one call, but each read follows an edit: nothing to batch")
        del s["batchable"]
        self.assertFalse(any("one read" in f for f in spry.pace_flags(p, s)), "a summary from before the count: no flag")

    def test_the_knowledge_a_slice_read_is_counted_in_lines(self):
        """2a: the baseline for conventions loaded by path — what a slice's sessions read of `spry/knowledge/`."""
        t = self.tree()
        records = [said(0, "go"),
                   tool(10, "k1", name="Read", file_path=os.path.join(t.root, "spry/knowledge/conventions/code.md")),
                   result(11, "k1", "\n".join(f"{n}\trule {n}" for n in range(1, 13)) + "\n"),
                   tool(12, "k2", command="cat spry/knowledge/decisions/index.md spry/knowledge/services.md"),
                   result(13, "k2", "a\nb\nc"),
                   tool(14, "src", name="Read", file_path=os.path.join(t.root, "src/lend.ts")),
                   result(15, "src", "x\n" * 40),
                   tool(16, "w", command="echo x >> spry/knowledge/conventions/code.md"),
                   result(17, "w", ""), reply(20)]
        self.log(t, "a", records)
        p = t.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        self.assertEqual(s["knowledge"], 15, "12 lines and 3 lines; not a source file, not a write")
        self.assertEqual(spry.pace_measures(s)["knowledge lines read"], 15)
        self.assertIn("- knowledge read: 15 lines of `spry/knowledge/`, by the slice's sessions",
                      spry.pace_slice_lines(s, [], spry.pace_config(p)))
        self.assertIsNone(spry.pace_measures({**s, "knowledge": None})["knowledge lines read"])

    def test_a_shell_line_that_only_reads(self):
        for command in ("cat a | grep x", "sed -n 1,5p a; wc -l b", "git log --oneline -3", "git -C x diff --stat",
                        "find . -name '*.py' 2>/dev/null | head", "git branch --show-current", "rg x src 2>&1 | tail"):
            self.assertTrue(spry.pace_bash_reads(command), command)
        for command in ("sed -i s/a/b/ a", "cat > a <<EOF\nx\nEOF", "echo x > a", "git commit -m x", "git branch new",
                        "find . -delete", "python3 x.py", "grep x a | tee b", "npm test", ""):
            self.assertFalse(spry.pace_bash_reads(command), command)

    def test_lone_calls_are_split_by_kind(self):
        """CH-92: a file tool by its name, a shell line by its kind — the largest is the one to batch."""
        t = self.tree()
        records = [said(0, "go")]
        calls = [("Read", {"file_path": "a"})] * 3 + [("Bash", {"command": "git status"})] * 2 + [("Grep", {"pattern": "x"})]
        for n, (name, given) in enumerate(calls):
            records += [used(tool(10 + 2 * n, f"c{n}", name=name, **given), f"r{n}", input_tokens=10), result(11 + 2 * n, f"c{n}")]
        self.log(t, "a", records + [reply(80)])
        p = t.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        self.assertEqual(s["lone_kinds"], {"Read": 3, "Bash read": 2, "Grep": 1}, "#94: a shell line that only reads is named so")
        self.assertEqual(spry.pace_lone_line(s), "alone: Read 50%, Bash read 33%, Grep 17%")

    def test_a_subagent_away_is_not_its_own_work(self):
        """CH-92: a subagent resumed hours later did not work in between — the session's `away` rule holds."""
        t = self.tree()
        path = self.log(t, "a", [said(0, "go")] + self.launched(10, "a", "r1", "Review SL-1") + [reply(20), reply(30_000)])
        self.subagent(path, "r1", "Review SL-1", 11, 611)
        with open(os.path.join(path[:-6], "subagents", "agent-r1.jsonl"), "a", encoding="utf-8") as handle:
            handle.write(json.dumps(reply(20_000)) + "\n" + json.dumps(reply(20_300)) + "\n")
        agents = spry.pace_read_log(path, 1800, [])["agents"]
        self.assertEqual(agents[0][1], 600 + 300, "the five-hour gap is left out")

    def test_what_falsify_returned_is_read_from_the_slice(self):
        """CH-122: a survivor a later run catches is marked, so pace can count what falsify returned."""
        old, new = "| if x: <!-- f:1234abcd --> | never true | S-1/AC-1 | survived |", "| if x: <!-- f:1234abcd --> | never true | S-1/AC-1 | caught |"
        self.assertEqual(spry.turned(old, new), "| if x: <!-- f:1234abcd --> | never true | S-1/AC-1 | caught — once survived; a test now notices it |")
        self.assertEqual(spry.turned(spry.turned(old, new), new), spry.turned(old, new), "kept on a later run")
        self.assertEqual(spry.turned(new, new), new, "caught from the start: nothing to say")
        self.assertEqual(spry.turned(old, old), old)
        table = ("\n### Falsify\n\n| Control | Mutation | Expect | Result |\n|---|---|---|---|\n" + spry.turned(old, new) + "\n"
                 "| a | m | e | survived — a test double |\n| b | m | e | survived |\n"
                 "| c | m | e | survived — caught at abc1234: this branch lost the test that noticed |\n| d | m | e | caught |\n"
                 "| e | m | e | survived — caught at the API layer, not here |\n")
        self.assertEqual(spry.falsify_outcomes(slice_("SL-1") + table),
                         {"controls": 6, "caught": 2, "turned": 1, "lost": 1, "skipped": 0, "unreliable": 0, "accepted": 2, "open": 1},
                         "a reason that says `caught at` is accepted, not a lost test")
        self.assertIsNone(spry.falsify_outcomes(slice_("SL-1")))
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): slice_("SL-1") + table + "\n### Review\n\n- 1 Blocker, 2 Should, 3 Nit — 5 fixed\n"})
        self.log(t, "a", self.session())
        p = t.project()
        slices = spry.pace_slices(p, spry.pace_logs(p))
        self.assertIn("- falsify returned: 1 survivor now caught by a test, 2 accepted, 1 with no reason yet, 1 lost a test — of 6 controls",
                      spry.pace_slice_lines(slices["SL-1"], [], spry.pace_config(p)))
        page = spry.pace_page(p, slices)
        self.assertIn("| review at close | 1 | – | 1 Blockers (in 1 slices), 2 Shoulds, 3 Nits; 5 fixed, 1 rejected |", page)
        self.assertIn("| falsify | 1 | – | 1 survivors now caught by a test (in 1 slices), 2 accepted, 1 tests lost — of 6 controls |", page)
        self.assertIn("## What each step returned", spry.pace_summary(page))

    def test_a_slice_shows_its_design_review(self):
        text = slice_("SL-1") + "\n### Design review\n\n- 1 Blocker, 4 Should — 1 asked\n"
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): text})
        self.log(t, "a", self.session())
        p = t.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        self.assertIn("- design review: 1 Blocker, 4 Should — 1 asked", spry.pace_slice_lines(s, [], spry.pace_config(p)),
                      "with no Blocker's answer, nothing is said of the plan")
        found = spry.design_review(text + "- Blocker: PUT is no route → plan now POST, approved\n"
                                          "- Blocker: one key per tenant → unchanged: the tenant is the key\n- Blocker: asked, no arrow\n")
        self.assertEqual(found["changed"], 1, "an answer that left the plan as it was is not a change")
        self.assertEqual(spry.design_review_said(found), "1 Blocker, 4 Should — 1 asked; 1 Blocker changed the plan")
        t = self.tree()
        self.log(t, "a", self.session())
        p = t.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        self.assertFalse(any("design review" in line for line in spry.pace_slice_lines(s, [], spry.pace_config(p))))

    def launched(self, t, ident, agent, description, branch="sl-1-a"):
        """The two records of a subagent started and left to work: the call and its launch notice."""
        return [tool(t, ident, name="Agent", branch=branch, description=description, prompt="go", subagent_type="general-purpose"),
                result(t + 1, ident, f"Async agent launched successfully.\nagentId: {agent} (internal ID)", branch=branch)]

    def handed_back(self, t, agent, branch="sl-1-a"):
        record = said(t, f"Another Claude session sent a message:\n<agent-message from=\"{agent}\">\n[Subagent hand-back] done", branch=branch)
        record["origin"] = {"kind": "peer", "from": agent, "senderTaskId": agent}
        return record

    def subagent(self, path, agent, description, first, last, **usage):
        folder = os.path.join(path[:-6], "subagents")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, f"agent-{agent}.jsonl"), "w", encoding="utf-8") as handle:
            # A record at least every ten minutes, as a working agent writes: a longer gap is time away.
            handle.write("".join(json.dumps(r) + "\n" for r in [said(first, "your task", origin=None)]
                                 + [reply(at) for at in range(first + 600, last, 600)]
                                 + [used(reply(last), f"u-{agent}", **usage)]))
        if description:
            with open(os.path.join(folder, f"agent-{agent}.meta.json"), "w", encoding="utf-8") as handle:
                json.dump({"agentType": "general-purpose", "description": description}, handle)

    def test_a_wait_for_its_own_subagent_is_not_another_session(self):
        t = self.tree()
        records = ([said(0, "close it")] + self.launched(10, "a", "r1", "Review SL-1 step 1") + self.launched(12, "b", "r2", "Review SL-1 seams")
                   + [reply(20),
                      self.handed_back(2500, "r1"),            # 41 minutes on: longer than `away`, and the slice was not idle
                      reply(2510),
                      self.handed_back(2600, "r2"), reply(2610),
                      said(2700, "<agent-message from=\"zz\">hello</agent-message>", origin="peer"), reply(2710)]
                   + self.launched(2720, "c", "f1", "Fix SL-1 step 1 finding") + [reply(2730), said(2790, "and?"), reply(2800),
                                                                                  said(4000, "still there?"), reply(4010)])
        path = self.log(t, "a", records)
        self.subagent(path, "r1", "Review SL-1 step 1", 11, 2490, input_tokens=1000)
        self.subagent(path, "r2", "Review SL-1 seams", 13, 2590, input_tokens=1000)
        self.subagent(path, "f1", "Fix SL-1 step 1 finding", 2722, 2795, input_tokens=4000)
        self.subagent(path, "old", "", 30, 40, input_tokens=10)
        d = spry.pace_read_log(path, 1800, [])
        kinds = d["branches"]["sl-1-a"]["kinds"]
        self.assertEqual(kinds["subagent"], 3 + (2500 - 20) + (2600 - 2510) + (2790 - 2730),
                         "a second for each launch, the hand-back's wait, and a prompt typed while one still worked")
        self.assertEqual(kinds["session"], 90, "a message from a session it did not start is still another session")
        self.assertEqual(kinds["you"], 1200, "a subagent that stopped without reporting takes no later wait")
        phases = d["branches"]["sl-1-a"]["phases"]
        self.assertEqual(phases["review"]["subagent"], 2 + 2480 + 90, "the review lasts until the last reviewer reports")
        self.assertEqual([a[4] for a in d["agents"]], ["fix", "other", "review", "review"])
        p = t.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        self.assertEqual(len(s["reviews"]), 2)
        lines = "\n".join(spry.pace_slice_lines(s, [], spry.pace_config(p)))
        self.assertIn("- subagents: 4, 1h25 of their own work — review 2 (1h24, 2k), fix 1 (1m13, 4k), other 1 (0m10, 10)", lines)
        self.assertIn("| subagents waited on | 43m53 |", lines)
        self.assertIn("- requests that called a tool: 3, 100% of them called one — alone: Agent 100%", lines)
        page = spry.pace_page(p, {"SL-1": s})
        self.assertIn("| review | 2 | 1 | 1h24 | 42m08 | 2k |", page)
        self.assertIn("| **subagents** | 43m53 |", page)

    def test_a_subagent_s_kind_is_the_first_word_that_says_one(self):
        said_for = {"Review SL-886 step 5": "review", "Fresh-eyes review of SL-489": "review", "Design review of SL-580": "design review",
                    "Fix SL-582 step 2 review findings": "fix", "Build SL-580 step 3": "build", "Implement the limit": "build",
                    "Falsify tests for SL-573 db": "tests", "SL-576 step 2 survivor tests": "tests", "Docs pass: security pages": "other"}
        for words, kind in said_for.items():
            self.assertEqual(spry.pace_agent_kind(words), kind, words)

    def test_a_slice_shows_what_its_reviews_found_and_the_checks_that_went_red(self):
        text = (slice_("SL-1") + "\n### Choices taken\n\n- **A** — because\n  more of it\n- **B** — because\n"
                "\n### Design review\n\n- 1 Blocker, 4 Should — 1 asked\n\n## Close summary\n"
                "\n### Review\n\n- 1 Blocker, 3 Should, 2 Nit — 4 fixed\n- 0 Blocker, 1 Should — 1 fixed\n")
        t = self.tree(**{f"{S}/SL-1-a.md".replace("/", "__"): text})
        self.log(t, "a", self.session())
        steps = [{"command": "gate", "at": 1, "seconds": 9, "ok": False, "fast": True, "tests": False,
                  "steps": [["spry check", 1, True], ["lint", 5, False], ["format", 1, False]], "red": {"lint": {"oxc(no-map-spread)": 6, "TS1": 1}}},
                 {"command": "gate", "at": 2, "seconds": 9, "ok": False, "fast": True, "tests": False,
                  "steps": [["lint", 5, False]], "red": {"lint": {"oxc(no-map-spread)": 1}}},
                 {"command": "gate", "at": 3, "seconds": 90, "ok": False, "fast": False, "tests": True,
                  "steps": [["lint", 5, True], ["affected tests", 80, False]]}]
        os.makedirs(os.path.join(t.root, ".spry", "pace"))
        with open(os.path.join(t.root, ".spry", "pace", "steps.jsonl"), "w", encoding="utf-8") as handle:
            handle.write("".join(json.dumps({"branch": "sl-1-a", **step}) + "\n" for step in steps))
        p = t.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        self.assertEqual(s["review"], {"reviews": 2, "blockers": 1, "shoulds": 4, "nits": 2, "fixed": 5, "rejected": 2})
        lines = spry.pace_slice_lines(s, [], spry.pace_config(p))
        self.assertIn("- review: 1 Blocker, 4 Should — 5 fixed, 2 rejected · 2 Nit, over 2 reviews", lines)
        self.assertIn("- choices taken without asking: 2", lines)
        self.assertIn("- red checks: lint 2× — oxc(no-map-spread) 7, TS1 1; format 1×", lines, "a failed test step is not a red check")
        page = spry.pace_page(p, {"SL-1": s})
        self.assertIn("| SL-1 | 1 | 4 | 1 | 1 | 4 | 2 | 5 | – | – | – | 0 | 2 |", page)
        self.assertIn("| lint | 2 | 1 |", page)
        self.assertIn("| lint | `oxc(no-map-spread)` | 2 | 7 | 1 |", page)
        self.assertIn(("ok", "review: 1 Blocker, 4 Should — 5 fixed, 2 rejected · 2 Nit, over 2 reviews"), spry.merge_check(p, "SL-1"))
        self.assertEqual(spry.pace_measures(s)["fast checks failed"], 3)
        plain = self.tree()
        self.log(plain, "a", self.session())
        p = plain.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        said_of = "\n".join(spry.pace_slice_lines(s, [], spry.pace_config(p))) + spry.pace_page(p, {"SL-1": s})
        for words in ("- review:", "choices taken", "red checks", "## Findings", "## Red checks", "## Subagents"):
            self.assertNotIn(words, said_of)
        self.assertFalse([said for _mark, said in spry.merge_check(p, "SL-1") if said.startswith("review:")])

    def test_nits_kept_apart_are_never_counted_rejected(self):
        """CH-191: `— <n> fixed · <n> Nit` counts the Nits apart: never asked about, so leaving one is no
        rejection. An old line, where `fixed` counted Nits too, reads as before; both may sit in one slice."""
        found = spry.close_review(slice_("SL-1") + "\n### Review\n\n- 1 Blocker, 3 Should — 3 fixed · 7 Nit\n")
        self.assertEqual((found["nits"], found["fixed"], spry.review_rejected(found)), (7, 3, 1))
        found = spry.close_review(slice_("SL-1") + "\n### Review\n\n- 0 Blocker, 2 Should, 2 Nit — 3 fixed\n"
                                  "- 0 Blocker, 1 Should — 1 fixed · 4 Nits\n")
        self.assertEqual((found["reviews"], found["nits"], spry.review_rejected(found)), (2, 6, 1))
        self.assertEqual(spry.review_rejected({"blockers": 1, "shoulds": 1, "nits": 2, "fixed": 3}), 1,
                         "a summary stored before CH-191 still reads")

    def test_a_change_is_judged_within_a_size(self):
        t = self.tree()

        def one(n, at, lines, spend):
            return {"id": f"SL-{n}", "kinds": {"agent": 600}, "phases": {}, "first": T0 + at - 50, "last": T0 + at, "sessions": 1,
                    "prompts": 1, "questions": 0, "compactions": 0, "reviews": [], "limit": 0, "slowest": [], "suite": 0,
                    "gates": [], "lines": lines, "tokens": {"input": spend}}
        slices = [one(n, -1000 * n, 1000, 100_000 * n) for n in range(1, 13)]             # 12 before, of 700–1299 lines
        slices += [one(20, 1000, 1000, 2_000_000), one(21, 2000, 1000, 400_000)]          # 2 after, of that size
        slices += [one(30 + n, -500 * n, 200, 50_000) for n in range(1, 4)] + [one(40, 500, 200, 50_000)]   # too few before
        rows = spry.pace_compare(slices, T0, "a change", spry.PACE_WEIGHTS, [300, 700, 1300, 2500])
        self.assertIn("- too few slices to tell: 3 before, 3 after (10 a side needed)", rows)
        self.assertIn("| 700–1299 | spend per 100 lines | 12 | 40k / 65k / 100k | 2 | 40k / 120k / 200k |", rows)
        self.assertIn("| 700–1299 | active time per 100 lines | 12 | 1m00 / 1m00 / 1m00 | 2 | 1m00 / 1m00 / 1m00 |", rows)
        self.assertFalse([r for r in rows if r.startswith("| under 300")], "a size with fewer than 10 slices before has no row")
        self.assertEqual(spry.pace_compare(slices, T0, "a change", spry.PACE_WEIGHTS)[-1], "", "no buckets, no table")
        conf = spry.pace_config(t.project())
        by_id = {s["id"]: s for s in slices}
        self.assertEqual(spry.pace_against_size(by_id["SL-20"], by_id, conf),
                         "- against the 13 other slices of 700–1299 lines (p25 / median / p75): spend per 100 lines 200k against "
                         "40k / 60k / 90k; active time per 100 lines 1m00 against 1m00 / 1m00 / 1m00")
        self.assertIsNone(spry.pace_against_size(by_id["SL-40"], by_id, conf), "three others are too few to set it against")
        page = spry.pace_page(t.project(), by_id)
        self.assertIn("| 700–1299 | 14 | 10m00 | 1m00 / 1m00 / 1m00 | 650k | 40k / 65k / 100k | – |", page)
        self.assertEqual(spry.pace_quartiles([4, None, 1, 3, 2]), (2, 2.5, 4))
        self.assertIsNone(spry.pace_quartiles([None]))

    def test_a_bug_shows_on_the_slice_that_introduced_it(self):
        def bug(ident, extra, state="ready"):
            return item(ident, state, extra=f"severity: major\n{extra}", check=False)
        bugs = {f"{F}/bugs/B-1-x/README.md": bug("B-1", "introduced_by: SL-1\n"),
                f"{F}/bugs/B-2-y/README.md": bug("B-2", "introduced_by: SL-1\n", state="dropped"),
                f"{F}/bugs/B-3-z/README.md": bug("B-3", "introduced_by:\n"),
                f"{S}/SL-2-b.md": slice_("SL-2")}
        t = self.tree(**{k.replace("/", "__"): v for k, v in bugs.items()})
        self.log(t, "a", self.session())
        self.log(t, "b", [{**r, "gitBranch": "sl-2-b"} for r in self.session()])
        p = t.project()
        slices = spry.pace_slices(p, spry.pace_logs(p))
        self.assertEqual(slices["SL-1"]["bugs"], [["B-1", "major"]], "a dropped bug and a bug that names no slice are not counted")
        self.assertEqual(slices["SL-2"]["bugs"], [])
        self.assertIn("- bugs filed later: 1 — B-1 (major)", spry.pace_slice_lines(slices["SL-1"], [], spry.pace_config(p)))
        self.assertFalse([r for r in spry.pace_slice_lines(slices["SL-2"], [], spry.pace_config(p)) if "bugs filed" in r])
        page = spry.pace_page(p, slices)
        self.assertIn("| SL-1 | – | – | – | – | – | – | – | – | – | – | 0 | – | B-1 (major) |", page)
        self.assertEqual((spry.pace_measures(slices["SL-1"])["bugs filed later"], spry.pace_measures(slices["SL-2"])["bugs filed later"]), (1, 0))
        plain = self.tree()
        self.log(plain, "a", self.session())
        p = plain.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        self.assertIsNone(s["bugs"], "no bug names a slice: the count is unknown, not zero")
        self.assertIsNone(spry.pace_measures(s)["bugs filed later"])
        self.assertNotIn("## Findings", spry.pace_page(p, {"SL-1": s}))

    def test_compare_counts_bugs_per_slice_before_and_after(self):
        def one(n, at, lines, bugs):
            return {"id": f"SL-{n}", "kinds": {"agent": 600}, "phases": {}, "first": T0 + at - 50, "last": T0 + at, "sessions": 1,
                    "prompts": 1, "questions": 0, "compactions": 0, "reviews": [], "limit": 0, "slowest": [], "suite": 0,
                    "gates": [], "lines": lines, "bugs": [[f"B-{n}-{i}", "minor"] for i in range(bugs)]}
        slices = [one(n, -1000 * n, 200, 1 if n <= 3 else 0) for n in range(1, 11)]                # small: 3 bugs in 10; the 10 before mix both sizes
        slices += [one(n, 1000 * (n - 10), 1000, 2 if n <= 15 else 0) for n in range(11, 21)]      # after, larger: 10 bugs in 10
        slices += [one(n, -1000 * (n - 20) - 500, 1000, 1 if n <= 22 else 0) for n in range(21, 31)]   # before, larger: 2 in 10
        rows = spry.pace_compare(slices, T0, "a change", spry.PACE_WEIGHTS, [300, 700, 1300, 2500])
        self.assertIn("| bugs filed later, per slice | 0.50 | 1.00 |", rows)
        self.assertIn("| 700–1299 | 10 | 2 | 0.20 | 10 | 10 | 1.00 |", rows)
        self.assertFalse([r for r in rows if r.startswith("| under 300 | 10 | 3")], "a size with no slice after has no row")
        unknown = [{**s, "bugs": None} for s in slices]
        said_of = "\n".join(spry.pace_compare(unknown, T0, "a change", spry.PACE_WEIGHTS, [300, 700, 1300, 2500]))
        self.assertNotIn("bugs", said_of.lower())
        page = spry.pace_page(self.tree().project(), {s["id"]: s for s in slices})
        self.assertIn("| 700–1299 | 20 | 10m00 | 1m00 / 1m00 / 1m00 | – | – | – | 12 (0.60 a slice) |", page)

    def test_token_weights_and_size_buckets_come_from_the_config(self):
        t = self.tree(**{"spry__spry.config.json": json.dumps({**CONFIG, "pace": {"token_weights": {"output": 4}, "buckets": [100, 50]}})})
        conf = spry.pace_config(t.project())
        self.assertEqual((conf["weights"]["output"], conf["weights"]["cache_read"], conf["buckets"]), (4.0, 0.1, [50, 100]))
        self.assertEqual(spry.pace_spend({"input": 10, "output": 10}, conf["weights"]), 50)
        self.assertEqual([spry.pace_bucket(n, [300, 700]) for n in (0, 1, 299, 300, 699, 700)],
                         [None, "under 300", "under 300", "300–699", "300–699", "700 or more"])
        self.assertEqual([spry.pace_tokens(n) for n in (None, 999, 1500, 999_949, 2_340_000)], ["–", "999", "2k", "1000k", "2.3M"])
        bad = self.tree(**{"spry__spry.config.json": json.dumps({**CONFIG, "pace": {"token_weights": {"output": "dear"}}})})
        with self.assertRaises(SystemExit):
            spry.pace_config(bad.project())

    def test_falsify_runs_and_gate_reruns_come_from_the_step_log(self):
        t = self.tree()
        self.log(t, "a", self.session())
        steps = [{"command": "falsify", "at": 1, "seconds": 300, "controls": 20, "caught": 12, "survived": 6, "unreliable": 2},
                 {"command": "falsify", "at": 2, "seconds": 100, "controls": 6, "caught": 6, "survived": 0, "unreliable": 0, "waited": 30},
                 {"command": "gate", "at": 3, "seconds": 200, "ok": False, "fast": False, "tests": True, "code": "x",
                  "retried": True, "steps": [["spry check", 2, True], ["affected tests", 80, False]]},
                 {"command": "gate", "at": 4, "seconds": 90, "ok": True, "fast": False, "tests": True, "code": "x", "force": True,
                  "retried": True, "retry_lost": 40, "steps": [["affected tests", 80, True]]},
                 {"command": "gate", "at": 5, "seconds": 70, "ok": True, "fast": False, "tests": True, "code": "y", "steps": []},
                 {"command": "gate", "at": 6, "seconds": 9, "ok": True, "fast": True, "tests": False, "steps": []}]
        os.makedirs(os.path.join(t.root, ".spry", "pace"))
        with open(os.path.join(t.root, ".spry", "pace", "steps.jsonl"), "w", encoding="utf-8") as handle:
            handle.write("".join(json.dumps({"branch": "sl-1-a", **step}) + "\n" for step in steps))
        p = t.project()
        s = spry.pace_slices(p, spry.pace_logs(p))["SL-1"]
        f = spry.pace_falsify(s)
        self.assertEqual((f["runs"], f["controls"], f["caught"], f["survived"], f["unreliable"], f["each"]), (2, 26, 18, 6, 2, 400 / 26))
        self.assertEqual(spry.pace_reruns(s), {"tested": 3, "repeats": 2, "same": 1, "rebased": 0, "retries": 2, "lost": 118 + 40},
                         "a line with no retry_lost falls back to the gate's seconds less its steps'")
        lines = "\n".join(spry.pace_slice_lines(s, spry.pace_flags(p, s), spry.pace_config(p)))
        self.assertIn("- falsify: 2 runs, 26 controls — 18 caught, 6 survived, 2 unreliable; 6m40, 15.4s a control; "
                      "the last run: 6 caught, 0 survived, 0 unreliable of 6", lines)
        self.assertIn("- reruns: 3 full gates ran tests, 1 on code a full gate had already tested; "
                      "2 quiet retries lost 2m38 to the first attempt\n", lines)
        self.assertIn("- flag: 2 quiet retries, 2m38 lost to the first attempt", lines)
        self.assertNotIn("- tokens:", lines, "a log with no usage adds no token line")

    def test_the_page_sets_slices_against_their_size_and_shows_tokens_only_where_counted(self):
        t = self.tree()

        def one(n, lines, tokens):
            return {"id": f"SL-{n}", "kinds": {"agent": 600}, "phases": {}, "first": T0 + n, "last": T0 + 100 + n, "sessions": 1,
                    "prompts": 1, "questions": 0, "compactions": 0, "reviews": [], "limit": 0, "slowest": [], "suite": 0,
                    "gates": [], "lines": lines, **tokens}
        plain = {s["id"]: s for s in [one(1, 200, {}), one(2, 400, {})]}   # summaries kept before CH-57, or an agent with no log
        page = spry.pace_page(t.project(), plain)
        self.assertNotIn("tokens", page.lower())
        self.assertIn("| under 300 | 1 | 10m00 | 5m00 | – | – | – |", page)
        counted = {**plain, "SL-3": one(3, 500, {"tokens": {"input": 2_000_000}, "sub_tokens": {"output": 100_000}, "requests": 9,
                                                 "agents": 2, "peak": 250_000, "close": [T0, 180_000],
                                                 "falsify": [{"at": 1, "seconds": 50, "controls": 10, "caught": 7, "survived": 3, "unreliable": 0}]})}
        page = spry.pace_page(t.project(), counted)
        self.assertIn("- tokens, in input-token equivalents: median 2.5M a slice, 500k per 100 lines; median peak context 250k; "
                      "subagents 20% of the spend", page)
        self.assertIn("| 300–699 | 2 | 10m00 | 2m15 | 2.5M | 500k | 250k |", page)
        self.assertIn("| SL-3 | 500 | 2.5M | 500k | 20% | 250k | 180k | 1 | 10 | 7 | 3 | 0 | 5.0s | 0 (0) | 0 |", page)
        self.assertIn("| SL-1 | 200 | – | – | – | – | – | – | – | – | – | – | – | 0 (0) | 0 |", page)

    def test_the_page_names_limits_set_looser_than_spry_ships_them(self):
        def one(n, lines, peak, bugs):
            return {"id": f"SL-{n}", "kinds": {"agent": 600}, "phases": {}, "first": T0 + n, "last": T0 + 100 + n, "sessions": 1,
                    "prompts": 1, "questions": 0, "compactions": 0, "reviews": [], "limit": 0, "slowest": [], "suite": 0,
                    "gates": [], "lines": lines, "tokens": {"input": 1_000_000}, "requests": 9, "peak": peak, "bugs": bugs}
        slices = {s["id"]: s for s in [one(1, 200, 100_000, []), one(2, 900, 300_000, [["B-1", "major"]]), one(3, 2000, 400_000, [])]}
        self.assertNotIn("Limits loosened", spry.pace_page(self.tree().project(), slices), "the defaults are no finding")
        t = self.tree()
        config = json.loads(open(os.path.join(t.root, "spry/spry.config.json"), encoding="utf-8").read())
        config["slices"] = {"fresh_context": 1_000_000, "steps": {"max_lines": 2500}}
        config["hooks"] = {"check_edit": False}
        open(os.path.join(t.root, "spry/spry.config.json"), "w", encoding="utf-8").write(json.dumps(config))
        page = spry.pace_page(t.project(), slices)
        self.assertIn("- `slices.fresh_context` is 1000000 — spry ships 150000: 2 of 3 slices peaked above the default, "
                      "median peak 300k; no session is told to start fresh", page)
        self.assertIn("- `slices.steps.max_lines` is 2500 — spry ships 800: 2 of 3 slices changed more than the default — "
                      "1 bug filed later (0.50 a slice), against 0 bugs filed later (0.00 a slice) in the rest", page)
        self.assertIn("- hooks switched off: `check_edit`", page)
        config["hooks"] = [h for h in spry.AGENT_HOOK_MEANS if h not in ("merge", "session_end")]
        open(os.path.join(t.root, "spry/spry.config.json"), "w", encoding="utf-8").write(json.dumps(config))
        self.assertIn("- hooks switched off: `merge`, `session_end`", spry.pace_page(t.project(), slices), "CH-184's list")
        config["hooks"] = {"check_edit": False}
        config["slices"] = {"fresh_context": 0, "steps": {"max_lines": 0}}
        open(os.path.join(t.root, "spry/spry.config.json"), "w", encoding="utf-8").write(json.dumps(config))
        page = spry.pace_page(t.project(), slices)
        self.assertIn("`slices.fresh_context` is off (0)", page)
        self.assertIn("`slices.steps.max_lines` is off (0)", page)

    def test_light_slices_are_set_against_the_rest_of_their_size(self):
        t = self.tree()

        def one(n, lines, rigor, blockers, bugs):
            return {"id": f"SL-{n}", "kinds": {"agent": 600}, "phases": {}, "first": T0 + n, "last": T0 + 100 + n, "sessions": 1,
                    "prompts": 1, "questions": 0, "compactions": 0, "reviews": [1] * (1 if rigor == 0 else 3), "limit": 0,
                    "slowest": [], "suite": 0, "gates": [], "lines": lines, "tokens": {"input": lines * 5000}, "requests": 9,
                    "peak": 100_000, "bugs": bugs, "rigor": rigor, "review": {"blockers": blockers, "shoulds": 1, "nits": 0, "fixed": 1}}
        slices = {s["id"]: s for s in [one(1, 100, 0, 0, []), one(2, 200, 0, 1, [["B-1", "minor"]]), one(3, 200, 1, 0, []),
                                       one(4, 900, 1, 2, [])]}
        page = spry.pace_page(t.project(), slices)
        self.assertIn("## By level", page)
        self.assertIn("no bigger than the largest of them (200 lines)", page)
        self.assertIn("| 0 · light | 2 | 750k | 500k | 1.00 | 0.50 | 1.00 | 1 (0.50 a slice) |", page)
        self.assertIn("| 1 | 1 | 1.0M | 500k | 3.00 | 0.00 | 1.00 | 0 (0.00 a slice) |", page)
        self.assertIn("## By level", spry.pace_summary(page))
        for s in slices.values():
            s["rigor"] = 1
        self.assertNotIn("## By level", spry.pace_page(t.project(), slices), "absent until a slice is light")

    def test_the_light_split_is_dated_at_the_release_that_counts_code_without_tests(self):
        """CH-202: before the project took 0.130.0 the light limit counted every line; since, code without tests.
        The same limit let different slices through, so the two sides are never one table."""
        t = self.tree()
        subprocess.run(["git", "init", "-q", "-b", "main", t.root], check=True)
        config = os.path.join(t.root, "spry", "spry.config.json")
        for n, (version, when) in enumerate([("0.129.0", "2026-09-02T12:00:00"), ("0.130.0", "2026-09-05T12:00:00"),
                                             ("0.131.0", "2026-09-08T12:00:00")]):
            with open(config, encoding="utf-8") as handle:
                data = json.load(handle)
            with open(config, "w", encoding="utf-8") as handle:
                json.dump({**data, "spry": version}, handle, indent=2)
            env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
            subprocess.run(["git", "-C", t.root, "add", "-A"], check=True)
            subprocess.run(["git", "-C", t.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm",
                            f"chore(spry): update {n}"], check=True, env=env)
        since = spry.pace_code_only_since(t.project())
        self.assertEqual(since, datetime.datetime(2026, 9, 5, 12).timestamp(), "the first update to 0.130.0 or later")
        before, after = {"last": since - 1, "lines": 400, "split": {"source": 100, "test": 300}}, \
            {"last": since + 1, "lines": 400, "split": {"source": 100, "test": 300}}
        self.assertEqual(spry.pace_cap_size(before, since), 400, "counted as the tool counted it then")
        self.assertEqual(spry.pace_cap_size(after, since), 100)
        self.assertEqual(spry.pace_cap_size(after, None), 400, "a project still before the release")
        self.assertEqual(spry.pace_cap_size({"last": since + 1, "lines": 450, "split": {"test": 450}}, since), 0,
                         "a slice of tests alone has no source lines")

        def one(n, last, rigor):
            return {"id": f"SL-{n}", "kinds": {"agent": 600}, "phases": {}, "first": last - 100, "last": last, "sessions": 1,
                    "prompts": 1, "questions": 0, "compactions": 0, "reviews": [1], "limit": 0, "slowest": [], "suite": 0,
                    "gates": [], "lines": 100, "tokens": {"input": 500_000}, "requests": 9, "peak": 100_000, "bugs": [],
                    "rigor": rigor, "review": {"blockers": 0, "shoulds": 0, "nits": 0, "fixed": 0}}
        chosen = [one(1, since - 50, 0), one(2, since - 40, 1), one(3, since + 50, 0), one(4, since + 60, 1)]
        rows = "\n".join(spry.pace_by_level(chosen, {}, since))
        self.assertIn("The light limit counted every line before 2026-09-05 and code without tests since", rows)
        self.assertIn("### Before 2026-09-05", rows)
        self.assertIn("### Since 2026-09-05", rows)
        self.assertEqual(rows.count("| 0 · light | 1 |"), 2, rows)
        rows = "\n".join(spry.pace_by_level(chosen[2:], {}, since))
        self.assertNotIn("###", rows, "all on one side: one table")

    def test_flags_are_counted_and_one_on_a_third_of_the_slices_is_marked(self):
        t = self.tree()

        def one(n, **more):
            return {"id": f"SL-{n}", "kinds": {"agent": 600}, "phases": {}, "first": T0 + n, "last": T0 + 100 + n, "sessions": 1,
                    "prompts": 1, "questions": 0, "compactions": 0, "reviews": [], "limit": 0, "slowest": [], "suite": 0,
                    "gates": [], **more}
        slices = {s["id"]: s for s in [one(1, suite=2, compactions=1), one(2, suite=1), one(3, suite=1)] + [one(n) for n in (4, 5, 6)]}
        page = spry.pace_page(t.project(), slices)
        self.assertIn("| **the agent ran the whole suite** | 3 | 50% | **finding: not being read** |", page)
        self.assertIn("| compactions | 1 | 17% | note |", page, "CH-194: on one slice, a note")
        self.assertIn("not fixed by wording it again", page)
        few = spry.pace_page(t.project(), {k: slices[k] for k in ("SL-1", "SL-2")})
        self.assertIn("| the agent ran the whole suite | 2 | 100% | finding |", few, "two slices are too few to mark")
        self.assertEqual([kind for kind, _ in spry.pace_flag_pairs(t.project(), slices["SL-1"])],
                         ["compactions", "the agent ran the whole suite"])

    def test_the_summary_keeps_what_a_reader_judges_from(self):
        page = ("# Pace\n\n- 2 slices\n\n## Limits loosened or off\n\n- a\n\n## Where the time went\n\n| x |\n\n"
                "## Before and after each change\n\n### 2026-01-01 — c\n\n- b\n\n## Flags, counted\n\n| f |\n\n## Flags\n\n- SL-1: f\n\n"
                "## Slices, newest first\n\n| SL-1 |\n\n## By size\n\n| under 300 |\n\n## Gate steps\n\n| lint |\n")
        short = spry.pace_summary(page)
        self.assertEqual([line for line in short.split("\n") if line.startswith("## ")],
                         ["## Limits loosened or off", "## Before and after each change", "## Flags, counted", "## By size"])
        self.assertIn("- 2 slices", short)
        self.assertIn("### 2026-01-01 — c", short)
        self.assertNotIn("SL-1", short)
        t = self.tree()
        said = []
        with unittest.mock.patch.object(spry, "pace_page", return_value=page):
            self.assertEqual(spry.pace(t.project(), say=said.append, summary=True), 0)
        self.assertIn("## By size", said[0])
        self.assertIn(".spry/view/pace.md", said[1])
        with open(os.path.join(t.root, ".spry/view/pace.md"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), page, "the whole page is still written")



class PaceFloor(unittest.TestCase):
    def test_the_floor_guard_s_refusals_are_counted_in_the_slices_window(self):
        """CH-183: what `check --base` refused, from the step log, while the chosen slices were built."""
        rows = [{"at": 100, "command": "floor", "refused": 2, "allowed": 1, "kinds": ["new suppression", "test file deleted"]},
                {"at": 150, "command": "floor", "refused": 1, "allowed": 0, "kinds": ["new suppression"]},
                {"at": 10 ** 9, "command": "floor", "refused": 5, "allowed": 0, "kinds": ["x"]},
                {"at": 120, "command": "gate", "seconds": 3}]
        with unittest.mock.patch.object(spry, "pace_steps", lambda _p: rows):
            said = spry.pace_floor(None, [{"first": 90, "last": 200}])
        self.assertEqual(said[1], "## Floor guard")
        self.assertIn("3 refused and 1 let through, in 2 `check --base` runs: new suppression 2, test file deleted 1", said[3])
        with unittest.mock.patch.object(spry, "pace_steps", lambda _p: rows[3:]):
            self.assertEqual(spry.pace_floor(None, [{"first": 90, "last": 200}]), [])


class SizedSlices(Base):
    """CH-215 and CH-216: estimates recorded at /spry:slice and corrected by how far this project's miss;
    the size where a slice's fixed cost stops dominating, read from pace."""

    def project_with_squashes(self, ratios):
        """A repository whose main branch holds one squash commit for each ratio: a slice estimated at
        100 lines (or less, for those under it) that built `100 × ratio` lines of source."""
        files = {}
        for n, (estimate, _) in enumerate(ratios, start=2):
            files[f"{S}/SL-{n}-x.md"] = slice_(f"SL-{n}").replace("covers: [AC-1]\n", f"covers: [AC-1]\nestimate_lines: {estimate}\n")
        t = self.tree(**{k.replace("/", "__"): v for k, v in files.items()})
        run = git_repo(t.root)
        for n, (estimate, ratio) in enumerate(ratios, start=2):
            with open(os.path.join(t.root, "src", f"f{n}.ts"), "w", encoding="utf-8") as handle:
                handle.write("x\n" * int(100 * ratio))
            run("add", "-A")
            run("commit", "-qm", f"SL-{n} built\n\nSlice: SL-{n}")
        return t

    def test_the_correction_waits_for_ten_estimated_slices_and_takes_the_median(self):
        nine = self.project_with_squashes([(100, 1.5)] * 9 + [(90, 9.0)])
        self.assertEqual(spry.estimate_correction(nine.project()), {"n": 9}, "an estimate under 100 lines is left out")
        self.assertIn("estimates: not enough slices yet (9 of 10", spry.estimate_line(nine.project()))
        ten = self.project_with_squashes([(100, 1.2)] * 3 + [(100, 1.6)] * 4 + [(200, 4.0)] * 3)
        c = spry.estimate_correction(ten.project())
        self.assertEqual((c["n"], c["median"], c["low"], c["high"]), (10, 1.6, 1.2, 2.0))
        self.assertEqual(spry.estimate_line(ten.project()),
                         "estimates here run 1.6× low (median, middle half 1.2–2.0×, 10 slices): multiply each step's estimate by 1.6")

    def test_brief_on_a_story_gives_the_caps_and_the_correction(self):
        def brief(t):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(spry.main(["--root", t.root, "brief", "S-1"]), 0)
            return out.getvalue()
        said = brief(self.tree())
        self.assertIn("estimates: not enough slices yet (0 of 10", said)
        self.assertIn("`slices.steps.max_lines` 800 code lines, `slices.steps.max` 5 steps", said)
        self.assertIn("multiply each step's estimate by 2.0", brief(self.project_with_squashes([(100, 2.0)] * 10)))

    def test_a_new_slice_starts_with_an_empty_estimate(self):
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "..", "plugins", "spry", "process", "templates", "slice.md"), encoding="utf-8") as handle:
            made = spry.fill_template(handle.read(), "slice", "SL-2", "More", "A", "2026-12-17")
        self.assertIn("\nestimate_lines:\n", made, "the template's placeholder is cleared, for /spry:slice to fill")

    @staticmethod
    def coded(n, lines, seconds, last, bugs=None, you=0):
        return {"id": f"SL-{n}", "kinds": {"agent": seconds, "you": you}, "last": last, "split": {"source": lines, "test": 50},
                "bugs": bugs}

    def test_the_break_even_needs_eighty_slices_and_leaves_the_person_out(self):
        t = self.tree()
        p = t.project()
        sizes = [100 + 37 * (k % 40) for k in range(80)]
        noise = [((k * 7919) % 13 - 6) * 20 for k in range(80)]
        slices = {f"SL-{k}": self.coded(k, x, 2520 + 5.1 * x + e, T0 + k * 3600, you=900 * (k % 3))
                  for k, (x, e) in enumerate(zip(sizes, noise))}
        few = dict(list(slices.items())[:79])
        self.assertEqual(spry.pace_break_even(p, few, now=T0),
                         ["- break-even: not enough slices yet (79 with code in 60 days, 80 needed) — the cap is 800"])
        rows = spry.pace_break_even(p, slices, now=T0)
        self.assertRegex(rows[0], r"^- break-even: about 4[89]0 code lines \(middle half 4\d0–[45]\d0; fixed 42 min a slice, "
                                  r"8\.5 min a 100 lines, 80 slices, your time left out\) — the cap is 800$")
        self.assertEqual(rows[1], "- bugs: not enough slices yet (0 below, 0 above, 20 a side, merged 14 days ago or more)")
        flat = {k: {**s, "kinds": {"agent": 3000}} for k, s in slices.items()}
        self.assertEqual(spry.pace_break_even(p, flat, now=T0),
                         ["- no break-even: time does not grow with size here (80 slices, your time left out) — the cap is 800"])
        one = {k: {**s, "split": {"source": 400}} for k, s in slices.items()}
        self.assertEqual(spry.pace_break_even(p, one, now=T0),
                         ["- no break-even: every slice here is one size (80 slices) — the cap is 800"])

    def test_bugs_show_beside_the_break_even_once_twenty_aged_slices_sit_on_each_side(self):
        p = self.tree().project()
        slices = {f"SL-{k}": self.coded(k, 200 if k < 40 else 1000, 2520 + 5.1 * (200 if k < 40 else 1000) + k,
                                        T0 + k * 60, bugs=[["B-1", "major"]] if k % 10 == 0 else [])
                  for k in range(80)}
        rows = spry.pace_break_even(p, slices, now=T0 + 30 * 86400)
        self.assertEqual(rows[1], "- bugs filed later a 100 code lines: 0.05 below the break-even (40 slices), 0.01 above (40)")
        page = spry.pace_page(p, {k: {**s, "phases": {}, "first": s["last"] - 10, "sessions": 1, "prompts": 1, "questions": 0,
                                       "compactions": 0, "reviews": [], "limit": 0, "slowest": [], "suite": 0, "gates": [],
                                       "lines": s["split"]["source"]} for k, s in slices.items()})
        self.assertIn("\n- break-even: about ", page.split("## By size")[1])


if __name__ == "__main__":
    unittest.main()
