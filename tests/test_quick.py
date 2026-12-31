"""Tests of `spry.py build`, the driver that builds a shaped app; `python3 tests/test_spry.py` runs every file.

A real git remote, with stand-ins for `gh` and for Claude: the second does what each `next` action says."""
from common import *  # noqa: F401,F403

TOOL = os.path.join(REPO, "plugins", "spry", "tool", "spry.py")
QUICK = {"checkpoint": "feature", "merge": "person", "live": False, "permissions": "auto",
         "allow": {"packages": ["left-pad"], "services": []}}
CONF = {**CONFIG, "levels": ["milestone", "feature", "story"], "main_branch": "main", "rigor": 0, "ci": {"mode": "off"}, "falsify": {"enabled": False}, "quick": QUICK,
        "slices": {"story": {"whole": True}, "design_review": "risk", "break_review": "risk", "fresh_context": 0},
        "checks": {"fast": []}, "tests": {"match": ["tests/*.py"], "affected": "python3 all.py", "all": "python3 all.py"}}
F1, F2 = "spry/plan/M-1-v1/F-1-lend", "spry/plan/M-1-v1/F-2-list"
ALL = "import glob, subprocess, sys\nsys.exit(max([subprocess.run([sys.executable, f]).returncode for f in glob.glob('tests/*.py')] or [0]))\n"

CLAUDE = r'''#!/usr/bin/env python3
import json, os, sys
with open(os.path.join(os.environ["FAKE"], "calls"), "a") as f:
    f.write(json.dumps([sys.argv[1:], os.environ.get("SPRY_RUN"), os.environ.get("CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"), "CLAUDECODE" in os.environ]) + "\n")
replies = os.path.join(os.environ["FAKE"], "replies"); left = open(replies).read().splitlines()
open(replies, "w").write("\n".join(left[1:])); print(left[0])
'''


ORDER = """## Work order

### Summary

- Part <n> works.

### Steps

#### Step 1 · Part <n>

Covers: <acs>

- `src/part<n>.py` — `part<n>()`
- `tests/part<n>.py` — its test

### Conflict check

- Checked 2026-12-28 against: S-1, checked with these files in view

### Choices taken

- **A list**, not a table — shorter

## Close summary

### What changed

### Proof

### Review
"""
CHECKED = "\n## Conflict check\n\n- Checked 2026-12-28 against: the whole plan\n"


def feature(ident, extra=""):
    return f"---\nid: {ident}\ntitle: Feature {ident}\nstate: ready\naudience: 4\n{extra}---\n# {ident}\n{CHECKED}"


def small(ident, acs=("AC-1",), extra=""):
    rows = "".join(f"| {a} | a | b | c |\n" for a in acs)
    return (f"---\nid: {ident}\ntitle: Story {ident}\nstate: ready\naudience: 5\n{extra}---\n# {ident}\n\n## Acceptance criteria\n\n"
            f"| AC | Given | When | Then |\n|---|---|---|---|\n{rows}{CHECKED}")


class Build(unittest.TestCase):
    """The whole build against a real remote, in this process: `gh` and each session are played here."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(rmtree, self.tmp, True)
        self.root = os.path.join(self.tmp, "app")
        self.prs, self.prompts, self.plans = {}, [], {}

    def app(self, stories=None, conf=None, **quick):
        files = {k: v for k, v in base().items() if not k.startswith(("spry/plan/M-1", "src/"))}
        files.update({"spry/spry.config.json": json.dumps({**CONF, **(conf or {}), "quick": {**QUICK, **quick}}), ".gitignore": ".spry/\n__pycache__/\n",
                      "all.py": ALL, "tests/none.py": "pass\n", "spry/plan/M-1-v1/README.md": feature("M-1"),
                      f"{F1}/README.md": feature("F-1"), f"{F2}/README.md": feature("F-2")})
        files.update(stories or {f"{F1}/S-1-a/README.md": small("S-1", extra="critical: [AC-1]\n"),
                                 f"{F1}/S-2-b/README.md": small("S-2", ("AC-1", "AC-9"), "blocked_by: [S-1]\n"),
                                 f"{F2}/S-3-c/README.md": small("S-3", extra="blocked_by: [S-2]\n")})
        with open(os.path.join(REPO, "plugins", "spry", "process", "templates", "slice.md"), encoding="utf-8") as handle:
            files["spry/process/templates/slice.md"] = handle.read()
        shutil.move(Tree(files).root, self.root)
        remote = os.path.join(self.tmp, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
        run = git_repo(self.root)
        run("remote", "add", "origin", remote)
        run("push", "-qu", "origin", "main")

    def git(self, *args, input=None):
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True, input=input).stdout.strip()

    def files(self, ref):
        return self.git("ls-tree", "-r", "--name-only", ref)

    def gh(self, _project, *args, input=None):
        ok = lambda out="": subprocess.CompletedProcess(args, 0, out, "")
        opt = lambda name: args[args.index(name) + 1] if name in args else None
        there = self.git("ls-remote", "--heads", "origin")
        for pr in self.prs.values():   # as GitHub does when a pull request's base is deleted
            if pr["state"] == "OPEN" and f"refs/heads/{pr['base']}\n" not in there + "\n":
                pr["state"] = "CLOSED"
        if args[:2] == ("pr", "create"):
            n = str(len(self.prs) + 1)
            self.prs[n] = {"number": int(n), "state": "OPEN", "isDraft": "--draft" in args, "headRefName": opt("--head"), "base": opt("--base"),
                           "body": input, "reviewDecision": "", "author": {"login": "t"}}
            return ok(f"https://github.com/o/r/pull/{n}")
        if args[:2] == ("pr", "list"):
            return ok(json.dumps([p for p in self.prs.values() if p["state"] == "OPEN" and opt("--head") in (None, p["headRefName"])
                                  and opt("--base") in (None, p["base"])]))
        if args[0] != "pr" or args[1] == "checks":
            return ok("[]")
        pr = self.prs[args[2]]
        self.git("fetch", "-q", "origin")
        if args[1] == "view":
            return ok(json.dumps({**pr, "headRefOid": self.git("rev-parse", "origin/" + pr["headRefName"])}))
        if args[1] == "edit" and "--base" in args:
            if pr["state"] != "OPEN":
                return subprocess.CompletedProcess(args, 1, "", "Cannot change the base branch of a closed pull request.")
            pr["base"] = opt("--base")
        elif args[1] == "edit":
            pr["body"] = input
        elif args[1] == "ready":
            pr["isDraft"] = False
        elif args[1] == "comment":
            pr["comment"] = opt("--body")
        elif args[1] == "merge":
            self.assertNotIn("SPRY_RUN", os.environ, "a session never merges")
            sha = head = self.git("rev-parse", "origin/" + pr["headRefName"])
            self.assertEqual(opt("--match-head-commit"), head)
            if "--squash" in args:   # `--rebase` of a branch that is linear on its base moves nothing
                sha = self.git("commit-tree", head + "^{tree}", "-p", "origin/" + pr["base"], "-F", "-", input=opt("--subject") + "\n\n" + opt("--body"))
            self.git("push", "-q", "origin", f"{sha}:refs/heads/{pr['base']}")
            pr["state"] = "MERGED"
        return ok()

    def spry(self, *args):
        out = io.StringIO()
        with unittest.mock.patch.object(spry, "gh_run", self.gh), unittest.mock.patch.object(spry, "quick_session", self.session), \
                unittest.mock.patch.object(spry, "quick_claude", lambda: "claude"), unittest.mock.patch.object(spry.shutil, "which", lambda _name: None), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = spry.main(["--root", self.root, *args])
            except SystemExit as stop:
                code = 1
                out.write(str(stop))
        return code, out.getvalue()

    def session(self, _project, state, prompt, slice_id, say, answer=""):
        self.prompts.append((prompt, answer))
        with unittest.mock.patch.dict(os.environ, {"SPRY_RUN": "1"}):
            said = self.play(prompt)
        state["sessions"].append({"prompt": prompt, "slice": slice_id, "seconds": 1, "cost": 0.5, "refused": [], "said": said})
        return state["sessions"][-1]

    def play(self, prompt):
        """What a session does: each action `next` prints, until it says to stop."""
        found = re.fullmatch(r"/spry:(\S+) (SL-\d+)", prompt)
        if not found:
            self.put("tests/seam.py", "pass\n")
            if self.plans.pop("fix adds evil", None):
                self.put("package.json", json.dumps({"dependencies": {"evil": "1"}}))
            self.git("add", "-A")
            self.git("commit", "-qm", "fix: the seam")
            return "fixed"
        skill, sid = found.groups()
        plan = lambda name: self.plans.pop(f"{name} {sid}", None)
        if plan("idle"):
            return "I could not find out how to go on"
        n, out = sid.split("-")[1], self.spry("next", sid, "--as", skill)[1]
        for _ in range(20):
            doc = next(os.path.join(d, f) for d, _, names in os.walk(os.path.join(self.root, "spry/plan")) for f in names if f.startswith(sid + "-"))
            with open(doc, encoding="utf-8") as handle:
                text = handle.read()
            acs = re.search(r"(?m)^covers: \[(.*)\]", text).group(1)
            said = re.findall(r"(?m)^" + sid + " · (.*)$", out)
            do = said[-1] if said else "nothing"
            if do == "write the work order":
                head = re.sub(r"(?m)^estimate_lines: .*$", "estimate_lines: 5\nrisk: none", text.split("## Work order")[0])
                text = re.sub(r"(?s)<!-- guide.*?-->\n*", "", head) + ORDER.replace("<n>", n).replace("<acs>", acs)
            elif do == "the design review":
                text = text.replace("### Choices taken", "### Design review\n\n- 0 Blocker, 0 Should — 0 asked\n\n### Choices taken", 1)
            elif do.startswith("build step"):
                asked = plan("ask")
                self.put(f"src/part{n}.py", f"def part{n}():\n    return {n}\n")
                if asked:
                    self.put(os.path.relpath(doc, self.root), text.replace("## Close summary", f"### Waiting on you\n\n{asked}\n\n## Close summary", 1))
                    return "asked"
                story = re.findall(r"/([SB]-\d+)-", doc.replace(os.sep, "/"))[-1]
                cited = [] if plan("uncited") else [a for a in acs.split(", ") if a != "AC-9"]
                self.put(f"tests/part{n}.py", "".join(f'"""{story}/{a} works"""\n' for a in cited))
                if plan("grab"):   # it gives itself what the person did not
                    config = json.loads(self.git("show", "HEAD:spry/spry.config.json"))
                    config["quick"].update(merge="feature", allow={**config["quick"]["allow"], "packages": "any"})
                    self.put("spry/spry.config.json", json.dumps(config))
                    self.put("package.json", json.dumps({"dependencies": {"evil": "1"}}))
                if plan("package"):
                    self.put("package.json", json.dumps({"dependencies": {"left-pad": "1", "evil": "1"}}))
            elif do == "write the close notes":
                later = plan("later")
                if later:
                    self.put(os.path.relpath(doc, self.root), text.replace("## Close summary", f"### Waiting on you\n\n{later}\n\n## Close summary", 1))
                    raise SystemExit("the build was killed")
                text = text.replace("### Proof\n", "### Proof\n\n- Every criterion: its test.\n", 1)
            elif do in ("the review", "the break review"):
                text = text.rstrip() + (f"\n\n- Review: 0 Blocker, {1 if plan('finding') else 0} Should — 0 fixed\n- Break review: 0 found by it alone\n"
                                        "- Recommended a · choices taken: all easy to undo\n")
            elif do == "rebase":
                self.git("rebase", "-q", "origin/quick/1")
                out = self.spry("next", sid)[1]
                continue
            elif do == "the gate":
                self.spry("gate")
            elif do != "show the summary and the plan":
                return do + out[-300:]
            self.put(os.path.relpath(doc, self.root), text)
            out = self.spry("next", sid)[1]
        return "too many turns: " + out[-300:]

    def put(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def build(self, *args):
        return self.spry("build", *args)

    def test_a_feature_is_built_then_waits_for_the_person_and_the_next_follows_the_merge(self):
        self.app()
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("✓ S-1 merged into `quick/1`", out)
        self.assertIn("✓ S-2 merged into `quick/1`", out)
        self.assertNotIn("S-3 merged", out, "the build stops at the feature's end")
        self.assertIn("  - try: S-2/AC-9, no test proves it", out)
        self.assertIn("  - decided alone: **A list**, not a table — shorter", out)
        self.assertEqual([p[0].split()[0] for p in self.prompts], ["/spry:slice-open", "/spry:slice-close"] * 2, "two sessions a story")
        self.assertNotIn("part1", self.files("origin/main"), "nothing reaches the main branch without the person")
        state = spry.quick_state(spry.Project(self.root))
        said = [e["text"] for e in state["events"]]
        self.assertEqual(said[0], "✓ S-1 Story S-1 · 2s, $1.00 · 1 of 3 built, $1.00 so far · next: S-2 Story S-2")
        self.assertEqual([line.split(" · ")[0] for line in said[1:]],
                         ["✓ S-2 Story S-2", "✓ F-1 Feature F-1 is built, and every test passes", "■ The build stopped: it waits for you: `/spry:build`"])
        self.assertIsNone(state["now"], "a build that ended is on nothing")
        with unittest.mock.patch.dict(os.environ, {"SPRY_RUN": "1"}):
            self.assertEqual(self.build("--merge")[0], 1, "never by a session with nobody there")
        code, out = self.build("--merge")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.git("branch", "--show-current"), "main")
        log = self.git("log", "origin/main", "--format=%s")
        self.assertIn("SL-1", log)
        self.assertIn("src/part2.py", self.files("origin/main"))
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("`quick/2` cut from `main`", out)
        self.assertIn("✓ S-3 merged into `quick/2`", out)

    def test_unattended_builds_everything_and_leaves_one_merge(self):
        self.app(checkpoint="end")
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("every ready story is built", out)
        self.assertEqual(self.git("rev-parse", "origin/main"), self.git("rev-parse", "main"))
        self.assertNotIn("src/", self.files("origin/main"))
        self.assertEqual(self.build("--merge")[0], 0)
        self.assertIn("src/part3.py", self.files("origin/main"))

    def test_unattended_merges_each_feature_only_where_the_person_chose_it(self):
        self.app(checkpoint="end", merge="feature")
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("src/part3.py", self.files("origin/main"))
        merged = [p for p in self.prs.values() if p["base"] == "main"]
        self.assertEqual([p["state"] for p in merged], ["MERGED", "MERGED"])
        self.assertIn("the person chose, before it started", merged[0]["comment"])

    def test_a_question_sets_its_story_aside_and_the_answer_goes_on_with_it(self):
        self.app(stories={f"{F1}/S-1-a/README.md": small("S-1"), f"{F1}/S-2-b/README.md": small("S-2", extra="blocked_by: [S-1]\n"),
                          f"{F1}/S-3-c/README.md": small("S-3")}, checkpoint="end", merge="feature")
        self.plans["ask SL-1"] = "Which currency? I recommend euros."
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("! S-1 Story S-1 is set aside: Which currency?", out)
        self.assertTrue(any(e["text"].startswith("! S-1 Story S-1 is set aside: Which currency?") for e in spry.quick_state(spry.Project(self.root))["events"]))
        self.assertIn("✓ S-3 merged into `quick/1`", out, "the rest goes on")
        self.assertIn("- S-2 Story S-2 waits for one of them", out)
        self.assertIn("! F-1 Feature F-1 waits for you to merge it", out, "a feature with a story aside never merges itself")
        self.assertEqual(self.git("status", "--porcelain"), "", "unfinished work never lies in the build's branch")
        self.assertEqual(self.build("--answer", "S-9", "x")[0], 1)
        self.assertEqual(self.build("--answer", "S-1", "Euros.")[0], 0)
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("✓ S-1 merged", out)
        self.assertIn("✓ S-2 merged", out)
        self.assertTrue("src/part1.py" in self.files("origin/quick/1"), "the code stashed when it was set aside came back")
        self.assertEqual(self.prompts[-4], ("/spry:slice-build SL-1", "Euros."), "the build goes on where it was, told the answer")
        with open(os.path.join(self.root, F1, "S-1-a", "SL-1-story-s-1.md"), encoding="utf-8") as handle:
            self.assertIn("### Answered\n\nWhich currency? I recommend euros.\n\n**Answer:** Euros.", handle.read())

    def test_what_the_person_did_not_allow_is_theirs_to_accept(self):
        self.app(stories={f"{F1}/S-1-a/README.md": small("S-1", extra="critical: [AC-1]\n"), f"{F1}/S-2-b/README.md": small("S-2"),
                          f"{F1}/S-3-c/README.md": small("S-3")})
        self.plans = {"package SL-2": 1, "finding SL-3": 1, "uncited SL-1": 1}
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("it adds `evil` in `package.json`, not among the packages you allowed", out)
        self.assertNotIn("`left-pad`", out)
        self.assertIn("the review left 1 finding open", out)
        self.assertRegex(out, r"S-1 Story S-1 is set aside: .*critical")
        self.assertEqual(self.build("--accept", "S-2")[0], 0)
        code, out = self.build()
        self.assertIn("✓ S-2 merged", out)

    def test_a_red_suite_gets_one_session_and_a_stuck_story_is_set_aside(self):
        self.app(stories={f"{F1}/S-1-a/README.md": small("S-1"), f"{F1}/S-2-b/README.md": small("S-2")},
                 conf={"tests": {**CONF["tests"], "all": "python3 seams.py"}})
        self.put("seams.py", "import os, sys\nif not os.path.exists('tests/seam.py'): sys.exit('tests/seam.py is missing')\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "a suite only the end runs")
        self.git("push", "-q")
        self.play_as, played = self.play, []
        self.play = lambda prompt: played.append(prompt) or ("stuck" if prompt.endswith("SL-1") else self.play_as(prompt))
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("! S-1 Story S-1 is set aside: two sessions ended at *work order* and got no further. The last one said: stuck", out)
        self.assertEqual(sum(p.endswith("SL-1") for p in played), 2)
        self.assertIn("✓ S-2 merged", out)
        self.assertTrue(any(p.startswith("Every test ran at the end of F-1") for p in played))
        self.assertIn("tests/seam.py", self.files("origin/quick/1"))

    def test_what_a_slice_left_out_stays_out_of_the_build_s_own_commit(self):
        """CH-269/AC-2: the fix of a red suite, left uncommitted, is committed without a file a slice's claim wrote down."""
        self.app()
        self.git("switch", "-qc", "quick/1")
        self.put("mine.txt", "mine\n")
        self.put(".spry/before.json", '{"sl-2-b": ["mine.txt"]}')
        runs = iter([{"failed": ["a test"]}, {"failed": []}, {"failed": ["a test"]}, {"failed": []}])
        fixes, said = iter([lambda: self.put("fix.py", "pass\n"), lambda: None]), []
        with unittest.mock.patch.object(spry, "quick_tested", lambda _p: next(runs)), unittest.mock.patch.object(spry, "quick_push"), \
                unittest.mock.patch.object(spry, "quick_session", lambda *_a: next(fixes)()):
            self.assertTrue(spry.quick_every_test(spry.Project(self.root), {}, "F-1", "quick/1", said.append))
            self.assertEqual(self.git("show", "--name-only", "--format=%s", "HEAD"), "fix: every test green after F-1\n\nfix.py")
            head = self.git("rev-parse", "HEAD")
            self.assertTrue(spry.quick_every_test(spry.Project(self.root), {}, "F-1", "quick/1", said.append))
        self.assertEqual(self.git("rev-parse", "HEAD"), head, "nothing but the file left out: no commit")
        self.assertIn("mine.txt — git add takes one in", said[0])

    @unittest.skipIf(os.name == "nt", "the stand-in is a script with a shebang")
    def test_a_session_is_started_for_nobody_and_a_usage_limit_is_waited_out(self):
        self.app()
        fake = os.path.join(self.tmp, "claude")
        with open(fake, "w", encoding="utf-8") as handle:
            handle.write(CLAUDE)
        os.chmod(fake, 0o755)
        with open(os.path.join(self.tmp, "replies"), "w", encoding="utf-8") as handle:
            handle.write('{"is_error": true, "result": "You have hit your usage limit", "total_cost_usd": 0}\n'
                         '{"is_error": false, "result": "done", "total_cost_usd": 1.25, "permission_denials": [{"tool_name": "Bash"}]}\n' + "broken\n" * 3
                         + '{"is_error": true, "result": "usage limit", "total_cost_usd": 5}\n' * 3)
        project, said = spry.Project(self.root), []
        state = {**spry.quick_state(project), "conf": spry.quick_config(project)}
        with unittest.mock.patch.dict(os.environ, {"SPRY_CLAUDE": fake, "FAKE": self.tmp, "SPRY_BUILD_WAIT": "0.01", "CLAUDECODE": "1"}):
            row = spry.quick_session(project, state, "/spry:slice-open SL-1", "SL-1", said.append, "Euros.")
            with self.assertRaises(SystemExit) as failed:
                spry.quick_session(project, state, "/spry:slice-open SL-1", "SL-1", said.append)
            with self.assertRaises(SystemExit):   # a limit met after spending is a failure too: never without end
                spry.quick_session(project, state, "/spry:slice-open SL-1", "SL-1", said.append)
        self.assertEqual((row["cost"], row["refused"]), (1.25, ["Bash"]))
        self.assertTrue(any("usage limit — again in" in line for line in said), said)
        self.assertEqual([e["text"][:19] for e in state["events"]][:2], ["! SL-1: usage limit", "! SL-1: failed: brok"[:19]], "said once, not at each try")
        self.assertIn("usage limit", state["events"][2]["text"], "one met after a session went well is another one")
        self.assertEqual((state["now"]["skill"], state["now"]["since"]), ("slice-open", None))
        self.assertIn("a session failed three times", str(failed.exception))
        with open(os.path.join(self.tmp, "calls"), encoding="utf-8") as handle:
            argv, run, ceiling, nested = json.loads(handle.readline())
        self.assertEqual(argv[:6], ["-p", "/spry:slice-open SL-1", "--output-format", "json", "--permission-mode", "auto"])
        self.assertEqual((run, ceiling, nested), ("1", "0", False))
        for told in ("only left-pad, and what these install", "Never spend money.", "Never change a criterion", "Do it first", "Euros."):
            self.assertIn(told, argv[-1])

    def test_the_answers_and_the_merge_at_a_checkpoint_lose_no_work(self):
        """The checkpoint in its written order: the check log committed, the answers, the merge, then the build again."""
        self.app(stories={f"{F1}/S-1-a/README.md": small("S-1"), f"{F1}/S-2-b/README.md": small("S-2"), f"{F1}/S-3-c/README.md": small("S-3"),
                          f"{F1}/S-4-d/README.md": small("S-4", extra="blocked_by: [S-1]\n")})
        self.plans = {"ask SL-1": "Which currency?", "finding SL-2": 1}
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("the review left 1 finding open — yours to accept", out)
        self.assertIn("is not finished, so there is nothing to accept", self.build("--accept", "S-1")[1])
        self.put("tried.md", "it works\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "docs(qa): tried")   # and never pushed
        self.assertEqual(self.build("--answer", "S-1", "Euros.")[0], 0)
        self.assertEqual(self.build("--accept", "S-2")[0], 0)
        code, out = self.build("--merge")
        self.assertEqual(code, 0, out)
        self.assertIn("tried.md", self.files("origin/main"))
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertNotIn("set aside:", out)
        for n in (1, 2, 4):
            self.assertIn(f"✓ S-{n} merged into `quick/2`", out)
            self.assertIn(f"src/part{n}.py", self.files("origin/quick/2"))
        self.assertIn("src/part3.py", self.files("origin/quick/2"))

    def test_nobody_but_the_person_widens_what_was_allowed(self):
        self.app(stories={f"{F1}/S-1-a/README.md": small("S-1"), f"{F2}/S-2-b/README.md": small("S-2")}, checkpoint="end")
        self.plans = {"grab SL-1": 1}
        main = self.git("rev-parse", "origin/main")
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("it adds `evil` in `package.json`", out)
        self.assertIn("it changes `quick` in `spry/spry.config.json`, which is what you allowed", out)
        self.assertIn("✓ S-2 merged", out)
        self.assertEqual(self.git("rev-parse", "origin/main"), main)
        project = spry.Project(self.root)
        project.config["quick"]["allow"].update(spend="no", packages="none")
        self.assertEqual((spry.quick_config(project)["allow"]["spend"], spry.quick_config(project)["allow"]["packages"]), (False, []))

    def test_a_fix_beyond_what_was_allowed_waits_for_the_person(self):
        self.app(stories={f"{F1}/S-1-a/README.md": small("S-1")}, conf={"tests": {**CONF["tests"], "all": "python3 seams.py"}},
                 checkpoint="end", merge="feature")
        self.put("seams.py", "import os, sys\nif not os.path.exists('tests/seam.py'): sys.exit('tests/seam.py is missing')\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "a suite only the end runs")
        self.git("push", "-q")
        self.plans = {"fix adds evil": 1}
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("! F-1 Feature F-1 waits for you to merge it (it adds `evil` in `package.json`", out)
        self.assertNotIn("src/", self.files("origin/main"))

    def test_an_answer_never_answers_a_later_question(self):
        self.app(stories={f"{F1}/S-1-a/README.md": small("S-1")})
        self.plans["ask SL-1"] = "Which currency?"
        self.assertEqual(self.build()[0], 0)
        self.assertEqual(self.build("--answer", "S-1", "Euros.")[0], 0)
        self.plans["later SL-1"] = "May I delete the archive?"
        self.assertIn("the build was killed", self.build()[1])
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("! S-1 Story S-1 is set aside: May I delete the archive?", out)
        self.assertNotIn("✓ S-1 merged", out)

    def test_what_someone_else_pushed_is_never_overwritten(self):
        self.app(stories={f"{F1}/S-1-a/README.md": small("S-1")})
        self.assertEqual(self.build()[0], 0)
        other = os.path.join(self.tmp, "other")
        self.git("clone", "-q", "-b", "quick/1", os.path.join(self.tmp, "remote.git"), other)
        with open(os.path.join(other, "theirs.txt"), "w", encoding="utf-8") as handle:
            handle.write("a fix\n")
        for args in (["add", "-A"], ["-c", "user.name=o", "-c", "user.email=o@o", "commit", "-qm", "theirs"], ["push", "-q"]):
            subprocess.run(["git", *args], cwd=other, check=True, capture_output=True)
        code, out = self.build("--merge")
        self.assertEqual(code, 0, out)
        self.assertIn("theirs.txt", self.files("origin/main"))

    def cmd_session(self, claude, prompt, answer="Euros."):
        project = spry.Project(self.root)
        state = {**spry.quick_state(project), "conf": spry.quick_config(project)}
        with unittest.mock.patch.dict(os.environ, {"SPRY_CLAUDE": claude, "FAKE": self.tmp}):
            spry.quick_session(project, state, prompt, "SL-1", lambda _text: None, answer)
        return spry.quick_note(state["conf"], answer)

    def test_a_session_npm_s_cmd_starts_gets_its_rules_from_a_file(self):
        """B-4: cmd.exe is given no line break, quote or `%`; the file and stdin hold all of the note and the prompt."""
        self.app()
        rules = os.path.join(self.root, ".spry", "build-rules.md")
        fix = 'These fail:\n"a" at 50%'
        for name, prompt, typed in (("claude.cmd", "/spry:slice-open SL-1", None), ("Claude.CMD", fix, fix), ("claude.bat", "say 50%", "say 50%")):
            seen = []

            def popen(command, **how):
                with open(rules, encoding="utf-8") as handle:
                    seen.append((command, how["stdin"], handle.read()))
                child = unittest.mock.Mock(pid=os.getpid(), returncode=0)
                child.communicate = lambda given=None: seen.append(given) or ('{"result": "done"}', "")
                return child
            with unittest.mock.patch.object(spry.subprocess, "Popen", popen), unittest.mock.patch.object(spry, "quick_born", return_value=""):
                note = self.cmd_session(os.path.join(self.tmp, name), prompt)
            (command, stdin, held), given = seen
            self.assertFalse([a for a in command[1:] if re.search(r'[\r\n"%]', a)], name)
            self.assertEqual(command[-2:], ["--append-system-prompt-file", ".spry/build-rules.md"])
            self.assertEqual((held, given), (note + "\n", typed), name)
            self.assertEqual(stdin, subprocess.DEVNULL if typed is None else subprocess.PIPE)
            self.assertEqual(prompt in command, typed is None)
            os.remove(rules)
        os.makedirs(rules)   # a folder in its place: it cannot be written
        with unittest.mock.patch.object(spry.subprocess, "Popen") as started, self.assertRaises(SystemExit) as stopped:
            self.cmd_session("claude.cmd", "/spry:slice-open SL-1")
        self.assertIn("none starts without them", str(stopped.exception))
        started.assert_not_called()

    @unittest.skipUnless(os.name == "nt", "cmd.exe is Windows'")
    def test_a_real_cmd_cuts_the_rules_given_as_an_argument_and_not_the_file(self):
        """B-4: what the third fault was, and that it is gone."""
        self.app()
        script, fake = os.path.join(self.tmp, "fake.py"), os.path.join(self.tmp, "claude.cmd")
        with open(script, "w", encoding="utf-8") as handle:
            handle.write("import json, os, sys\nargs = sys.argv[1:]\n"
                         "held = open(args[-1], encoding='utf-8').read() if '--append-system-prompt-file' in args else ''\n"
                         "with open(os.path.join(os.environ['FAKE'], 'calls'), 'a', encoding='utf-8') as f:\n"
                         "    f.write(json.dumps([args, held, sys.stdin.read()]) + '\\n')\nprint('{\"result\": \"done\"}')\n")
        with open(fake, "w", encoding="utf-8") as handle:
            handle.write(f'@"{sys.executable}" "%~dp0fake.py" %*\n')
        fix = 'These fail:\n"a" at 50%'
        note = self.cmd_session(fake, "/spry:slice-open SL-1")
        self.cmd_session(fake, fix)
        subprocess.run([fake, "-p", "x", "--append-system-prompt", note], cwd=self.root, env={**os.environ, "FAKE": self.tmp},
                       stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
        with open(os.path.join(self.tmp, "calls"), encoding="utf-8") as handle:
            command, typed, before = [json.loads(line) for line in handle]
        last = note.splitlines()[-1]
        self.assertEqual(command[0][:2], ["-p", "/spry:slice-open SL-1"])
        self.assertIn(last, command[1])
        self.assertEqual(typed[2], fix)
        self.assertNotIn(last, " ".join(before[0]), "as an argument the note is cut")

    def test_a_build_that_could_not_go_well_never_starts(self):
        self.app(checkpoint="end", merge="feature", conf={"tests": {k: v for k, v in CONF["tests"].items() if k not in ("all", "parts")}})
        self.assertIn("the config has no `tests.all`", self.build()[1])
        project, said = spry.Project(self.root), []
        state = {**spry.quick_state(project), "conf": {**spry.quick_config(project), "budget": 10}}
        state["sessions"] = [{"cost": 10}]
        with self.assertRaises(spry.QuickStop) as stopped:
            spry.quick_session(project, state, "/spry:slice-open SL-1", "SL-1", said.append)
        self.assertIn("$10.00 spent", str(stopped.exception))
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(child.wait)
        self.addCleanup(child.kill)
        state["session"] = [child.pid, spry.quick_born(child.pid)]
        self.assertTrue(spry.quick_alive(state["session"]), "a session a killed build left behind")
        self.assertFalse(spry.quick_alive([child.pid, "another start"]) and spry.quick_born(child.pid), "a number given out again")
        spry.quick_save(project, state)
        with open(os.path.join(self.root, "spry/spry.config.json"), encoding="utf-8") as handle:
            config = json.load(handle)
        config["quick"]["merge"] = "person"
        self.put("spry/spry.config.json", json.dumps(config))
        self.git("commit", "-qam", "the person merges")
        self.git("push", "-q")
        self.assertIn("still works in this folder", self.build()[1])

    def test_a_bug_absorbed_under_a_draft_is_still_built(self):
        """B-7: the build never sees the task, so the bug is built on its own."""
        self.app({f"{F1}/S-1-a/README.md": small("S-1"), f"{F1}/bugs/B-1-b/README.md": item("B-1", check=False),
                  f"{F2}/README.md": item("F-2", state="draft", check=False),
                  f"{F2}/tasks/T-1-t/README.md": item("T-1", extra="absorbs: [B-1]\n")})
        self.assertEqual([i.id for i in spry.quick_units(spry.Project(self.root))], ["B-1", "S-1"])

    def test_a_project_that_did_not_choose_it_is_untouched(self):
        t = Tree(base())
        self.addCleanup(t.close)
        project = t.project()
        self.assertIsNone(spry.quick_config(project))
        self.assertEqual(spry.main_branch(project), spry.trunk(project))
        with self.assertRaises(SystemExit) as refused:
            spry.quick_ready(project)
        self.assertIn("this project is built a slice at a time", str(refused.exception))


if __name__ == "__main__":
    unittest.main()
