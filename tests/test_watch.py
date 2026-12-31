"""Tests of what a build shows while it works: the status line, `build --watch`, the events and the notification."""
import argparse

from common import *  # noqa: F401,F403

HOUR = 3600


class Watch(unittest.TestCase):
    """Everything here reads `.spry/build.json` alone: no plan is loaded, and only the status line asks git."""

    def setUp(self):
        self.t = Tree(base())
        self.addCleanup(self.t.close)
        self.project = spry.Project(self.t.root, load=False)
        self.now = time.time()

    def state(self, **on):
        """A build this process runs, 28 minutes into the first session of S-4."""
        state = spry.quick_state(self.project)
        state.update(pid=[os.getppid(), spry.quick_born(os.getppid())], branch="quick/1", conf={"notify": False}, sessions=[
            {"slice": "SL-9", "seconds": 600, "cost": 2, "prompt": "/spry:slice-open SL-9"}])
        state["now"] = {"item": "S-4", "title": "Change my email", "type": "story", "slice": "SL-4", "feature": "F-1 Sign in", "counts": [22, 47],
                        "skill": "slice-open", "since": self.now - 28 * 60, "ahead": ["story", "story"],
                        "usual": {"story": [20 * 60, 40 * 60, 50 * 60, 60 * 60, 80 * 60]}, **on}
        spry.quick_save(self.project, state)
        return state

    def line(self, **on):
        return spry.quick_line(self.project, self.state(**on), self.now)

    def test_the_line_says_what_it_is_on_how_long_and_about_how_long_still(self):
        self.assertEqual(self.line(), "▶ S-4 Change my email · planning · 28 min in · about 20–35 min left · 22 of 47 built")
        self.assertIn("longer than usual", self.line(since=self.now - 75 * 60))
        for few in ({}, {"story": [60, 60]}, {"bug": [60, 60, 60]}):   # nothing to go by: nothing is said
            self.assertNotIn("left", self.line(usual=few))
        self.assertIn("· merging ·", self.line(since=None))
        self.assertIn("usage limit, again at", self.line(until=self.now + 60, why="usage limit"))
        self.assertEqual(self.line(item=None, skill=None, title="every test, after F-1"), "▶ every test, after F-1 · 22 of 47 built")
        self.assertLess(len(self.line(title="A very long title " * 9)), 140)

    def test_the_phase_is_what_next_said_in_this_session(self):
        state = self.state()
        for stage, word in (("work order", "planning"), ("step", "writing code"), ("review", "review"), ("gate", "final tests"), ("new one", "planning")):
            spry.next_save(self.project, "SL-4", {"stage": stage, "at": self.now})
            self.assertIn(f" · {word} · ", spry.quick_line(self.project, state, self.now))
        spry.next_save(self.project, "SL-4", {"stage": "gate", "at": self.now - HOUR})   # an earlier session's
        self.assertIn(" · planning · ", spry.quick_line(self.project, state, self.now))
        self.assertIn("fixing what failed", self.line(skill="fix"))

    def test_the_time_counts_every_session_of_the_story_and_no_wait(self):
        state = self.state()
        state["sessions"].append({"slice": "SL-4", "seconds": 600, "cost": 1})
        self.assertIn("38 min in", spry.quick_line(self.project, state, self.now))
        state["now"]["since"] = None
        self.assertIn("10 min in", spry.quick_line(self.project, state, self.now + 5 * HOUR))

    def test_a_range_never_runs_backwards_or_below_a_minute(self):
        self.assertEqual([spry.quick_range(*pair) for pair in ((0, 20), (1200, 2400), (1200, 1201), (0, 8 * HOUR), (HOUR, 2 * HOUR))],
                         ["1 min", "20–40 min", "20 min", "0.5–8 h", "1–2 h"])
        low, high = spry.quick_feature_left(self.state(), self.now)
        self.assertLess(low, high)
        self.assertTrue(HOUR < low and high < 4 * HOUR, (low, high))
        self.assertIsNone(spry.quick_feature_left(self.state(ahead=["bug"]), self.now), "no bug was built yet, so no time is said")

    def test_the_status_line_shows_the_build_and_the_run_under_the_session_until_they_end(self):
        """CH-272/AC-2"""
        self.state()
        session = os.path.basename(os.path.realpath(self.t.root))   # no repository, model or usage: the folder alone
        given = json.dumps({"cwd": self.t.root})
        lines = spry.statusline(given, None, None).split("\n")
        self.assertEqual((len(lines), lines[0]), (2, session))
        self.assertRegex(lines[1], r"^▶ S-4 Change my email · planning · 28 min in .*built$")
        with spry.run_shown(self.project, "gate", 60):
            lines = spry.statusline(given, None, None).split("\n")
        self.assertEqual([lines[0], lines[1][:5], lines[2][:4]], [session, "▶ S-4", "gate"])
        state = self.state()
        state["pid"] = None
        spry.quick_save(self.project, state)
        self.assertEqual(spry.statusline(given, None, None), session)
        with open(spry.quick_path(self.project), "w", encoding="utf-8") as handle:
            handle.write('{"now": 3, "pid": "x"}')
        with spry.run_shown(self.project, "gate", 60):
            state.update(pid=[os.getppid(), spry.quick_born(os.getppid())], now={**state["now"], "counts": [1]})
            spry.quick_save(self.project, state)
            self.assertEqual(spry.statusline(given, None, None).split("\n")[1][:4], "gate", "nor does it hide the gate")
            state["pid"] = None
        with open(spry.quick_path(self.project), "w", encoding="utf-8") as handle:
            handle.write('{"now": 3, "pid": "x"}')
        self.assertEqual(spry.statusline(given, None, None), session, "a file it cannot read never breaks the line")

    def test_events_are_kept_in_order_and_said_on_the_desktop_only_where_asked(self):
        state = self.state()
        with unittest.mock.patch.object(spry, "quick_notify") as told:
            for n in range(120):
                spry.quick_event(self.project, state, f"event\n{n}", "it waits")
            told.assert_not_called()
            state["conf"]["notify"] = True
            spry.quick_event(self.project, state, "no call")
            told.assert_not_called()
            spry.quick_event(self.project, state, "a call", "it waits")
            told.assert_called_once()
        self.assertEqual((len(state["events"]), state["events"][-1]["n"], state["events"][-3]["text"]), (100, 122, "event 119"))

    def test_a_notification_passes_its_words_as_arguments_and_never_fails(self):
        words = 'S-1 "quoted" $(rm x)'
        for tool in ("osascript", "notify-send"):
            with unittest.mock.patch.object(spry.shutil, "which", side_effect=lambda name, t=tool: name if name == t else None), \
                    unittest.mock.patch.object(spry.subprocess, "run", side_effect=OSError) as ran:
                spry.quick_notify("spry", words)
            command = ran.call_args[0][0]
            self.assertEqual((command[0], command[-2:]), (tool, ["spry", words]))
            self.assertNotIn("shell", ran.call_args[1])
        with unittest.mock.patch.object(spry.shutil, "which", return_value=None):
            spry.quick_notify("spry", words)

    def test_watch_prints_each_event_once_and_ends_with_the_build(self):
        state, said = self.state(), []
        spry.quick_event(self.project, state, "before it was watched")

        def later(_seconds):
            step = len(said)
            spry.quick_event(self.project, state, f"event {step}")
            if step == 2:
                state["pid"] = None
                spry.quick_save(self.project, state)
        with unittest.mock.patch.object(spry.time, "sleep", side_effect=later):
            self.assertEqual(spry.quick_watch(self.project, live=False, show=said.append), 0)
        self.assertEqual(said, ["event 0", "event 1", "event 2"])
        said.clear()
        spry.quick_watch(self.project, live=False, once=True, after=2, show=said.append)
        self.assertEqual(said, ["event 1", "event 2"], "what happened between two waits is not lost")
        state = self.state()
        spry.quick_event(self.project, state, "one")
        said.clear()
        spry.quick_watch(self.project, once=True, after=state["events"][-1]["n"] - 1, show=said.append)
        self.assertEqual(said, ["one", f"wait for the next: build --watch --next {state['events'][-1]['n']}"])
        state["pid"] = None
        spry.quick_save(self.project, state)
        said.clear()
        spry.quick_watch(self.project, live=False, wait=0, show=said.append)
        self.assertEqual(said, ["no build is running here"])

    def test_the_last_word_is_read_when_the_build_ends_between_two_reads(self):
        """The build writes its last event and exits after its state was read, before its process is looked for."""
        for once in (False, True):
            for at in (1, 2, 3):   # in the first look, or a later one
                state, said, real, asked = self.state(), [], spry.quick_running, []

                def running(given):
                    asked.append(1)
                    if len(asked) == at * 2 - 1 and state["pid"]:
                        spry.quick_event(self.project, state, "■ The build stopped")
                        state["pid"] = None
                        spry.quick_save(self.project, state)
                        return False
                    return real(given)
                with unittest.mock.patch.object(spry, "quick_running", side_effect=running):
                    spry.quick_watch(self.project, after=len(state.get("events") or []), live=False, once=once, every=0, wait=0, show=said.append)
                self.assertEqual(said, ["■ The build stopped"], (once, at))
                os.remove(spry.quick_path(self.project))

    def test_a_sessions_words_never_reach_the_terminal_raw(self):
        state = self.state()
        spry.quick_event(self.project, state, "failed: \x1b[31mError\x1b[0m\x07: boom\n  at \x00foo\x1b[2J\x1b]0;title\x07 end")
        self.assertEqual(state["events"][-1]["text"], "failed: Error : boom at foo end")
        with unittest.mock.patch.object(spry.shutil, "which", side_effect=lambda name: name if name == "notify-send" else None), \
                unittest.mock.patch.object(spry.subprocess, "run", side_effect=ValueError("embedded null byte")):
            spry.quick_notify("spry", "a\0b")

    def test_the_build_is_found_whatever_the_readers_language_and_clock(self):
        state = self.state()
        with unittest.mock.patch.dict(os.environ, {"LC_ALL": "de_DE.UTF-8", "TZ": "Asia/Tokyo"}):
            self.assertTrue(spry.quick_running(state))

    def test_following_never_starts_a_build_or_reads_the_plan(self):
        with unittest.mock.patch.object(spry, "quick_watch", return_value=0) as watched, unittest.mock.patch.object(spry, "quick_build") as built:
            run = lambda *args: spry.main(["--root", self.t.root, "build", *args])
            self.assertEqual((run("--next", "5"), run("--watch", "--next"), run("--watch")), (0, 0, 0))
        built.assert_not_called()
        self.assertEqual([c[0][1:] for c in watched.call_args_list], [(5, True), (None, True), (None, False)])
        needs = spry.COMMANDS["build"].needs
        for flag, value in (("watch", True), ("next", 5), ("stop", True)):
            self.assertEqual(needs(argparse.Namespace(**{"watch": False, "next": None, "stop": False, flag: value})), "light")
        self.assertEqual(needs(argparse.Namespace(watch=False, next=None, stop=False)), "plan")

    def test_a_save_waits_for_a_reader_to_let_go(self):
        state, real, tries = self.state(), os.replace, []

        def busy(*paths):
            tries.append(1)
            if len(tries) < 3:
                raise PermissionError(13, "in use")
            return real(*paths)
        with unittest.mock.patch.object(spry, "WINDOWS", True), unittest.mock.patch.object(spry.time, "sleep"), \
                unittest.mock.patch.object(spry.os, "replace", side_effect=busy):
            spry.quick_save(self.project, state)
        self.assertEqual(len(tries), 3)

    def test_the_page_shows_the_build_what_waits_and_what_happened(self):
        state = self.state()
        state["aside"]["S-3"] = {"slice": "SL-3", "why": "Which currency?\nEuros or dollars"}
        spry.quick_event(self.project, state, "✓ S-2 Sign out")
        page = "\n".join(spry.quick_screen(self.project, state))
        for part in ("quick/1 · F-1 Sign in · 1 session, $2.00", "▶ S-4", "2 more after it, about", "S-3: Which currency? Euros or dollars", "✓ S-2 Sign out"):
            self.assertIn(part, page)


if __name__ == "__main__":
    unittest.main()
