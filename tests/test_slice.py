"""Tests of publish and steps; `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403


class Steps(Base):
    """Steps mode (DESIGN.md §15): one slice built in steps, one commit each, made and checked by the tool."""

    def setUp(self):
        text = slice_("SL-1", state="open", covers="[AC-1, AC-2]").replace("pr: 1\n", "pr: 1\nbranch: sl-1-a\n")
        self.text = text.replace("### Plan\n\n\n", STEPS)
        self.t = self.tree(**{f"{S}/README.md".replace("/", "__"): story("S-1", acs=("AC-1", "AC-2")),
                              f"{S}/SL-1-a.md".replace("/", "__"): self.text,
                              "src__b.test.ts": 'test("S-1/AC-2 shows it", () => {})\n', ".gitignore": ".spry/\n"})
        self.doc = os.path.join(self.t.root, S, "SL-1-a.md")

    def write(self, rel, text):
        path = os.path.join(self.t.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def with_steps(self, steps):
        self.write(f"{S}/SL-1-a.md", self.text.replace(STEPS, steps))
        return self.t.problems()

    def say(self, *call, **given):
        lines = []
        code = spry.step_command(self.t.project(), "SL-1", "main", *call, say=lines.append, **given)
        return code, "\n".join(lines)

    def on_branch(self):
        self.run_git = git_repo(self.t.root)
        self.run_git("checkout", "-qb", "sl-1-a")

    def run_git_out(self, *args):
        return subprocess.run(["git", *args], cwd=self.t.root, check=True, capture_output=True, text=True).stdout.strip()

    def test_steps_are_read_from_the_work_order(self):
        steps = spry.slice_steps(self.text)
        self.assertEqual([(s["n"], s["title"], s["covers"]) for s in steps],
                         [(1, "Refuse a fifth book", ["AC-1"]), (2, "Show the limit", ["AC-2"])])
        self.assertEqual(spry.slice_steps(slice_("SL-2")), [], "a slice without Steps is one step")
        self.assertEqual(self.t.problems(), [])

    def test_check_refuses_a_steps_section_that_does_not_add_up(self):
        self.assertProblem(self.with_steps(STEPS.replace("Step 2", "Step 3")), "numbered 1, 2, 3")
        self.assertProblem(self.with_steps(STEPS.replace("Covers: AC-2\n", "")), "step 2 has no `Covers:` line")
        self.assertProblem(self.with_steps(STEPS.replace("Covers: AC-2", "Covers: AC-3")), "covers AC-3, which the slice")
        self.assertProblem(self.with_steps(STEPS.replace("Covers: AC-2", "Covers: —")), "covers AC-2, but no step does")
        many = "### Steps\n\n" + "".join(f"#### Step {k} · s{k}\n\nCovers: AC-1, AC-2\n\n" for k in range(1, 7))
        self.assertProblem(self.with_steps(many), "6 steps, over `slices.steps.max` (5)")

    def test_each_step_is_one_commit_made_by_the_tool(self):
        self.on_branch()
        code, out = self.say(False, False, False)
        self.assertEqual(code, 0)
        self.assertIn("SL-1 · step 1 of 2: Refuse a fifth book", out)
        self.assertEqual(self.say(True, False, False)[0], 1, "nothing changed yet")
        self.write("src/lend.ts", "export const limit = 4\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        log = subprocess.run(["git", "log", "-1", "--format=%s%n%b"], cwd=self.t.root, capture_output=True, text=True).stdout
        self.assertIn("SL-1 step 1: Refuse a fifth book", log)
        self.assertIn("Step: SL-1/1", log)
        self.assertIn("step 2 of 2: Show the limit", self.say(False, False, False)[1])
        self.write("src/page.ts", "export const shown = true\n")
        self.assertEqual(self.say(True, False, False)[0], 0)
        code, out = self.say(False, False, False)
        self.assertIn("all 2 steps committed", out)
        self.one_reviewer(1)
        code, out = self.say(False, True, False)
        self.assertRegex(out, r"step 1 · git diff \w+\^ \w+ · Refuse a fifth book · AC-1")
        self.assertIn("seams · git diff", out)

    def committed(self):
        return self.run_git_out("-c", "core.quotePath=false", "show", "--name-only", "--format=", "HEAD").splitlines()

    def claimed(self, *names):
        """The slice's branch claimed here with these untracked files already in the tree."""
        self.on_branch()
        for name in names:
            self.write(name, "mine\n")
        spry.before_record(self.t.project(), "sl-1-a")

    def test_a_file_there_before_the_claim_stays_out_of_the_step(self):
        """CH-269/AC-2: a file untracked before the claim is not in the step's commit, and is named; so with a
        space, an accent or a glob's characters in its name."""
        mine = ["last_session", "notes/my café.txt", "notes/[a].txt"]
        self.claimed(*mine)
        self.assertEqual(self.say(True, False, False)[1], "nothing changed — build step 1 first\n– left out, here before the slice: "
                         "last_session, notes/[a].txt, notes/my café.txt — git add takes one in", "they are no change of the slice's")
        self.write("src/lend.ts", "export const limit = 4\n")
        self.write("notes/a.txt", "the slice's: only `[a].txt` itself is left out\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.committed(), ["notes/a.txt", "src/lend.ts"])
        self.assertIn("– left out, here before the slice (the checks ran with them there): "
                      "last_session, notes/[a].txt, notes/my café.txt — git add takes one in", out)
        for name in mine:
            self.assertTrue(os.path.isfile(os.path.join(self.t.root, name)), name)

    def test_git_add_takes_a_file_left_out_into_the_step(self):
        """CH-269/AC-3: `git add` of a file left out brings it into the step's commit."""
        self.claimed("last_session", "src/lend.ts")
        self.run_git("add", "src/lend.ts")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.committed(), ["src/lend.ts"])
        self.assertIn("there): last_session — git add", out)

    def test_a_file_made_after_the_claim_is_the_slice_s(self):
        """CH-269/AC-4: a new file made after the claim is committed, and nothing is said of it; the same with no
        record, a broken one, or another branch's."""
        self.claimed()
        before = os.path.join(self.t.root, ".spry", "before.json")
        for k, held in ((1, None), (2, "{broken")):
            if held:
                with open(before, "w", encoding="utf-8") as handle:
                    handle.write(held)
            self.write(f"src/new{k}.ts", "export const n = 1\n")
            code, out = self.say(True, False, False)
            self.assertEqual(code, 0, out)
            self.assertEqual(self.committed(), [f"src/new{k}.ts"])
            self.assertNotIn("left out", out)
        self.write("src/new3.ts", "export const n = 1\n")
        for held in ('{"other": ["src/new3.ts"]}', "[]", '{"sl-1-a": 3}'):
            with open(before, "w", encoding="utf-8") as handle:
                handle.write(held)
            self.assertEqual(spry.step_paths(self.t.project()), ["src/new3.ts"], held)
        os.remove(before)
        self.assertEqual(spry.step_paths(self.t.project()), ["src/new3.ts"])

    def test_a_file_ignored_at_the_claim_stays_out_when_the_slice_stops_ignoring_it(self):
        """CH-269/AC-2: a file git ignored before the claim is left out and named once `.gitignore` lets it through."""
        self.write(".gitignore", "secret.env\nprivate/\n")
        self.on_branch()
        self.write("secret.env", "KEY=1\n")
        self.write("private/a.txt", "mine\n")
        spry.before_record(self.t.project(), "sl-1-a")
        self.write(".gitignore", "\n")
        self.write("private/new.ts", "the slice's\n")
        older = lambda _project, _branch, paths: [p for p in paths if p == "private/a.txt"]
        with unittest.mock.patch.object(spry, "before_guess", older):
            code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.committed(), [".gitignore", "private/new.ts"])
        self.assertIn("there): private/a.txt, secret.env — git add", out)

    def test_a_folder_that_holds_only_an_ignored_file_is_open_to_the_slice(self):
        """CH-269/AC-4: a new file beside an ignored one there before the claim is committed."""
        self.write(".gitignore", ".DS_Store\n__pycache__/\ngen/\n")
        self.on_branch()
        for name in ("docs/.DS_Store", "src/old/__pycache__/x.pyc", "gen/a.txt"):
            self.write(name, "x\n")
        for guess in (False, True):
            with unittest.mock.patch.object(spry, "reached_at", return_value=1 << 40):
                spry.before_record(self.t.project(), "sl-1-a", guess)
            self.assertEqual(sorted(spry.before_all(self.t.project())["sl-1-a"]), ["docs/.DS_Store", "gen/", "src/old/__pycache__/"])
        self.write("docs/guide.ts", "export const g = 1\n")
        self.write("src/old/new.ts", "export const n = 1\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.committed(), ["docs/guide.ts", "src/old/new.ts"])
        self.assertNotIn("left out", out)

    def test_a_branch_come_to_without_a_claim_leaves_out_what_is_older(self):
        """CH-269/AC-2: after `--no-switch`, or in another worktree or clone, a file older than this checkout's first
        visit to the branch stays out; one made since is the slice's (AC-4)."""
        self.on_branch()
        self.write("last_session", "mine\n")
        self.write("src/lend.ts", "export const limit = 4\n")
        made = os.lstat(os.path.join(self.t.root, "src", "lend.ts")).st_ctime
        with unittest.mock.patch.object(spry, "reached_at", return_value=int(made)):
            self.assertEqual(spry.left_out(self.t.project()), [], "made in the second it came, or since: the slice's")
        real = os.lstat

        def older(path, *a, **k):
            found = real(path, *a, **k)
            return unittest.mock.Mock(st_ctime=0) if str(path).endswith("last_session") else found
        with unittest.mock.patch.object(spry.os, "lstat", older):
            self.assertEqual(spry.left_out(self.t.project()), ["last_session"])
            spry.before_meet(self.t.project())
        self.assertEqual(spry.before_all(self.t.project()), {"sl-1-a": ["last_session"]})
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.committed(), ["src/lend.ts"])
        self.assertIn("there): last_session — git add", out)

    def test_a_checkout_knows_when_it_first_came_to_a_branch(self):
        def at(when, *args):
            subprocess.run(["git", *args], cwd=self.t.root, check=True, capture_output=True,
                           env={**os.environ, "GIT_COMMITTER_DATE": f"{when} +0000"})
        self.on_branch()
        at(2000000000, "switch", "-q", "-c", "sl-9-z")
        at(2000000100, "switch", "-q", "sl-1-a")
        at(2000000200, "switch", "-q", "sl-9-z")
        self.assertEqual(spry.reached_at(self.t.project(), "sl-9-z"), 2000000000)
        beside = self.t.root + "-beside"
        self.addCleanup(shutil.rmtree, beside, True)
        at(2000000300, "worktree", "add", "-q", beside, "sl-1-a")
        self.assertEqual(spry.reached_at(spry.Project(beside), "sl-1-a"), 2000000300, "a new worktree: when it was made")

    def test_a_long_list_left_out_is_cut_and_its_file_named(self):
        self.claimed(*[f"n{i:02}.txt" for i in range(12)])
        said = []
        spry.say_left_out(self.t.project(), said.append)
        self.assertIn("n09.txt and 2 more, in .spry/before.json — git add", said[0])
        self.assertNotIn("n10.txt", said[0])
        self.run_git("branch", "gone")
        spry.before_record(self.t.project(), "gone")
        self.run_git("branch", "-D", "gone")
        spry.before_record(self.t.project(), "sl-1-a")
        self.assertEqual(list(spry.before_all(self.t.project())), ["sl-1-a"], "a branch that is gone is dropped")

    def test_a_reviewer_diff_leaves_generated_files_out(self):
        """CH-93: `brief --diff` and `step --ranges` leave `checks.generated` out, and say what they left."""
        path = os.path.join(self.t.root, "spry/spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config.setdefault("checks", {})["generated"] = ["gen/**"]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.on_branch()
        self.run_git("update-ref", "refs/remotes/origin/main", "main")
        self.write("src/lend.ts", "export const limit = 4\n")
        self.write("gen/client.ts", "export const made = 1\nexport const more = 2\n")
        self.assertEqual(self.say(True, False, False)[0], 0)
        out = spry.brief(self.t.project(), "SL-1", diff=True)
        self.assertIn("gen/client.ts", out.split("## Diff")[0], "the stat still names it")
        diff = out.split("## Diff")[1].split("## Procedure")[0]
        self.assertIn("+export const limit = 4", diff)
        self.assertNotIn("export const made", diff)
        self.assertIn("left out of the diff: 1 file, 2 lines", diff)
        self.one_reviewer(1)
        code, out = self.say(False, True, False)
        self.assertIn("step 1 · git diff", out)
        self.assertIn(" -- :/ ':(exclude,glob)gen/**' · Refuse a fifth book", out)
        command = re.search(r"step 1 · (git diff .*?) · Refuse", out).group(1)
        shown = subprocess.run(**spry.shell(command), cwd=self.t.root, capture_output=True, text=True).stdout
        self.assertIn("src/lend.ts", shown)
        self.assertNotIn("gen/client.ts", shown, "the printed command leaves it out too")
        self.assertIn("left out of the diff: 1 file, 2 lines", out)

    def set_rigor(self, level, **light):
        path = os.path.join(self.t.root, "spry/spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["rigor"] = level
        config.setdefault("slices", {})["light"] = light
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)

    def one_reviewer(self, up_to):
        path = os.path.join(self.t.root, "spry/spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config.setdefault("slices", {}).setdefault("steps", {})["one_reviewer"] = up_to
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)

    def test_one_reviewer_names_the_steps_not_committed_yet(self):
        self.on_branch()
        code, out = self.say(False, True, False)
        self.assertIn("2 steps · one reviewer reads the whole diff", out, "no seams line before any step is committed")
        self.assertIn("not committed yet on HEAD: step 1, 2 — review once every step is", out)
        self.assertNotIn("seams", out)
        self.write("src/lend.ts", "export const limit = 4\n")
        self.say(True, False, False)
        self.assertIn("not committed yet on HEAD: step 2", self.say(False, True, False)[1])

    def test_a_slice_of_few_steps_has_one_reviewer(self):
        """CH-192: up to `slices.steps.one_reviewer` steps (3), one reviewer reads the whole diff; each step's
        commit is still named, for a fix's `--fixup`. Above it, one a step and one for the seams."""
        self.on_branch()
        self.write("src/lend.ts", "export const limit = 4\n")
        self.say(True, False, False)
        self.write("src/page.ts", "export const shown = true\n")
        self.say(True, False, False)
        code, out = self.say(False, True, False)
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"^2 steps · one reviewer reads the whole diff \(up to 3: `slices.steps.one_reviewer`\) · git diff \w+ \w+")
        self.assertRegex(out, r"  step 1 is \w{12} · Refuse a fifth book — a fix to it is `git commit --fixup=\w{12}`")
        self.assertNotIn("seams", out)
        self.assertNotIn("not committed yet", out)
        self.one_reviewer(1)
        code, out = self.say(False, True, False)
        self.assertRegex(out, r"step 1 · git diff \w+\^ \w+ · Refuse a fifth book · AC-1")
        self.assertIn("seams · git diff", out)

    def test_a_light_slice_skips_the_design_review_and_is_read_once(self):
        self.on_branch()
        project = self.t.project()
        self.assertIsNone(spry.light(project, project.items["SL-1"], "main", "HEAD"), "level 1 unless asked")
        self.assertNotIn("## Rigor", spry.brief(project, "SL-1", skill="slice-build"))
        self.set_rigor(0, max_lines=3)
        self.assertEqual(self.t.problems(), [])
        project = self.t.project()
        self.assertEqual(spry.rigor_of(project, project.items["SL-1"]), 0)
        said = spry.brief(project, "SL-1", skill="slice-build")
        self.assertIn("**Light (level 0):** no design review — skip *Plan* step 4", said)
        self.assertIn("at most 3 lines of code changed", said)
        self.write("src/lend.ts", "export const limit = 4\n")
        self.say(True, False, False)
        self.write("src/page.ts", "export const shown = true\n")
        self.say(True, False, False)
        project = self.t.project()
        self.assertEqual(spry.light(project, project.items["SL-1"], "main", "HEAD"),
                         (True, "2 lines of code changed (tests not counted), `slices.light.max_lines` is 3"))
        code, out = self.say(False, True, False)
        self.assertRegex(out, r"^light · one reviewer reads the whole diff · git diff \w+ \w+ · 2 lines")
        self.assertNotIn("step 1 ·", out)
        self.assertIn("One reviewer reads the whole diff at step 5", spry.brief(project, "SL-1", skill="slice-close"))
        self.assertIn(("ok", "design review: not asked — light (level 0): 2 lines of code changed (tests not counted), `slices.light.max_lines` is 3"),
                      spry.design_review_lines(project, project.items["SL-1"], "main"))

    def test_a_slice_that_outgrows_light_is_reviewed_in_full(self):
        self.on_branch()
        self.set_rigor(0, max_lines=1)
        self.write("src/lend.ts", "export const limit = 4\nexport const more = 1\n")
        self.say(True, False, False)
        project = self.t.project()
        self.assertEqual(spry.light(project, project.items["SL-1"], "main", "HEAD"),
                         (False, "2 lines of code changed (tests not counted), over `slices.light.max_lines` (1)"))
        code, out = self.say(False, True, False)
        self.assertIn("one reviewer reads the whole diff", out)
        self.assertIn("not light: 2 lines of code changed (tests not counted), over `slices.light.max_lines` (1) — no design review was done, "
                      "so the reviewer also runs", out)
        self.one_reviewer(1)
        code, out = self.say(False, True, False)
        self.assertIn("not light: 2 lines of code changed", out)
        self.assertIn("step 1 · git diff", out)
        self.assertIn("seams · git diff", out)
        self.run_git("update-ref", "refs/remotes/origin/main", "main")   # the brief measures against the remote's main
        self.assertIn("**No longer light:** 2 lines of code changed", spry.brief(project, "SL-1", skill="slice-close"))
        status, line = spry.design_review_lines(project, project.items["SL-1"], "main")[0]
        self.assertEqual(status, "warn")
        self.assertIn("planned light (level 0), and it is not", line)
        self.set_rigor(0, max_lines=300, never=["src/lend.*"])   # the plan names a file light never takes
        project = self.t.project()
        self.assertEqual(spry.light(project, project.items["SL-1"]), (False, "`src/lend.ts` is under `slices.light.never`"))
        self.assertIn("**Level 0 asked, not light:**", spry.brief(project, "SL-1", skill="slice-build"))

    def test_light_never_takes_a_new_dependency_a_dropped_column_or_a_changed_contract(self):
        """CH-186: what a path glob cannot see, read from the diff."""
        self.write("package.json", '{"dependencies": {"a": "1"}}\n')
        self.write("src/api.ts", "export function lend(id: string) {\n  return id\n}\nexport const LIMIT = 3\n")
        self.write("go/api.go", "package api\n\nfunc Lend(id string) string {\n\treturn id\n}\n")
        self.on_branch()
        self.set_rigor(0, max_lines=300)
        self.run_git("add", "-A")
        self.run_git("commit", "-qm", "rigor")
        fork = self.run_git_out("rev-parse", "HEAD")

        def after(files, message):
            for rel, text in files.items():
                self.write(rel, text)
            self.run_git("add", "-A")
            self.run_git("commit", "-qm", message)
            return spry.light_content(self.t.project(), fork, "HEAD")

        self.assertIsNone(after({"src/api.ts": "export function lend(id: string) {\n  return id.trim()\n}\nexport const LIMIT = 4\n",
                                 "package.json": '{"dependencies": {"a": "2"}}\n',
                                 "src/new.ts": "export function more() {}\n"}, "a body, a value, a version, a new export"))
        self.assertEqual(after({"package.json": '{"dependencies": {"a": "2", "left-pad": "1"}}\n'}, "dep"),
                         "a new dependency, `left-pad`, in `package.json`")
        self.run_git("reset", "-q", "--hard", "HEAD~1")
        self.assertEqual(after({"src/api.ts": "export function lend(id: number) {\n  return id\n}\nexport const LIMIT = 4\n"}, "sig"),
                         "a public declaration removed or changed, `export function lend(id: string) {` in `src/api.ts`")
        self.run_git("reset", "-q", "--hard", "HEAD~1")
        self.assertEqual(after({"db/0002.sql": "ALTER TABLE loans DROP COLUMN due;\n"}, "column"),
                         "a dropped column, in `db/0002.sql`")
        self.run_git("reset", "-q", "--hard", "HEAD~1")
        self.assertEqual(after({"api/loans.proto": "syntax = \"proto3\";\n"}, "proto"), "a contract changed: `api/loans.proto`")
        self.run_git("reset", "-q", "--hard", "HEAD~1")
        os.remove(os.path.join(self.t.root, "go/api.go"))
        self.assertEqual(after({}, "gone"), "a public declaration removed or changed, `func Lend(id string) string {` in `go/api.go`")
        project = self.t.project()
        self.assertEqual(spry.light(project, project.items["SL-1"], "main", "HEAD"),
                         (False, "a public declaration removed or changed, `func Lend(id string) string {` in `go/api.go` — "
                                 "never light, whatever the paths"))

    def test_the_nearest_rigor_wins_and_only_built_levels_are_taken(self):
        self.set_rigor(0)
        project = self.t.project()
        self.assertEqual(spry.rigor_of(project, project.items["SL-1"]), 0)
        story_doc = os.path.join(self.t.root, S, "README.md")
        with open(story_doc, encoding="utf-8") as handle:
            text = handle.read()
        self.write(f"{S}/README.md", text.replace("\nstate:", "\nrigor: 1\nstate:", 1))
        project = self.t.project()
        self.assertEqual(spry.rigor_of(project, project.items["SL-1"]), 1, "the story above it says 1")
        self.assertIsNone(spry.light(project, project.items["SL-1"]))
        self.write(f"{S}/SL-1-a.md", self.text.replace("\nstate:", "\nrigor: 0\nstate:", 1))
        project = self.t.project()
        self.assertEqual(spry.rigor_of(project, project.items["SL-1"]), 0, "the slice's own value is nearest")
        self.write(f"{S}/SL-1-a.md", self.text.replace("\nstate:", "\nrigor: 3\nstate:", 1))
        self.assertProblem(self.t.problems(), "`rigor: 3` — 0 (light")
        self.write(f"{S}/SL-1-a.md", self.text)
        self.set_rigor(4)
        self.assertProblem(self.t.problems(), "`rigor` is `4`")
        self.set_rigor(0, max_lines=0)
        self.assertProblem(self.t.problems(), "`slices.light` is")

    def test_merge_check_wants_every_step_once_in_order_and_nothing_left_to_fold(self):
        self.on_branch()
        self.write("src/lend.ts", "export const limit = 4\n")
        self.say(True, False, False)
        blocks = [x for s, x in spry.step_merge_lines(self.t.project(), self.t.project().items["SL-1"], "main") if s == "block"]
        self.assertTrue(any("step 2 \"Show the limit\" has no commit" in b for b in blocks), blocks)
        self.write("src/page.ts", "export const shown = true\n")
        self.say(True, False, False)
        lines = spry.step_merge_lines(self.t.project(), self.t.project().items["SL-1"], "main")
        self.assertIn(("ok", "steps: all 2 committed, one commit each, in order"), lines)
        first = subprocess.run(["git", "log", "--format=%H", "--grep", "Step: SL-1/1"], cwd=self.t.root,
                               capture_output=True, text=True).stdout.strip()
        self.write("src/lend.ts", "export const limit = 3\n")
        self.run_git("commit", "-qam", "fix the limit")
        blocks = [x for s, x in spry.step_merge_lines(self.t.project(), self.t.project().items["SL-1"], "main") if s == "block"]
        self.assertTrue(any("without a `Step:` trailer" in b for b in blocks), blocks)
        self.run_git("reset", "-q", "--soft", "HEAD~1")
        self.run_git("commit", "-q", f"--fixup={first}")
        blocks = [x for s, x in spry.step_merge_lines(self.t.project(), self.t.project().items["SL-1"], "main") if s == "block"]
        self.assertTrue(any("fixup commit not folded in" in b for b in blocks), blocks)
        self.assertEqual(self.say(False, False, True)[0], 0)
        lines = spry.step_merge_lines(self.t.project(), self.t.project().items["SL-1"], "main")
        self.assertIn(("ok", "steps: all 2 committed, one commit each, in order"), lines)
        with open(os.path.join(self.t.root, "src", "lend.ts"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "export const limit = 3\n", "the fix is in step 1 now")

    def step_tests_on(self, **steps):
        runner = {"match": ["src/**"], "cwd": "root", "command": "! grep -l BROKEN {files}"}
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "falsify": {"runners": [runner]},
                                                        "slices": {"steps": {"tests": True, **steps}}}))
        self.run_git("commit", "-qam", "docs: step tests")

    def commits(self):
        return subprocess.run(["git", "rev-list", "--count", "HEAD"], cwd=self.t.root, capture_output=True, text=True).stdout.strip()

    def test_a_step_runs_the_test_files_it_added_or_changed(self):
        self.on_branch()
        self.step_tests_on()
        before = self.commits()
        self.write("src/lend.ts", "export const limit = 4\n")
        self.write("src/lend.test.ts", 'test("S-1/AC-1 refuses a fifth", () => BROKEN)\n')
        code, out = self.say(True, False, False)
        self.assertEqual(code, 1, out)
        self.assertIn("– the step's tests: src/lend.test.ts", out)
        self.assertIn("✗ step tests", out)
        self.assertIn("step 1 not committed: its tests are red — src/lend.test.ts", out)
        self.assertEqual(self.commits(), before, "a red test is found in the step that wrote it")
        self.write("src/lend.test.ts", 'test("S-1/AC-1 refuses a fifth", () => {})\n')
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertIn("✓ step tests", out)
        self.assertIn("fast checks and the step's tests green — the affected tests not run", out)
        self.assertNotIn("b.test.ts", out, "only the files the step touched, not the affected set")
        with open(os.path.join(self.t.root, ".spry", "pace", "steps.jsonl"), encoding="utf-8") as handle:
            line = json.loads(handle.read().strip().split("\n")[-1])
        self.assertTrue(line["fast"] and ["step tests", line["steps"][-1][1], True] == line["steps"][-1], line)
        self.write("src/page.ts", "export const shown = true\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertNotIn("step tests", out, "a step that touched no test file runs none")

    def test_step_tests_are_off_by_default_and_leave_out_what_the_config_skips(self):
        self.on_branch()
        self.write("src/lend.ts", "export const limit = 4\n")
        self.write("src/lend.test.ts", 'test("S-1/AC-1 refuses a fifth", () => BROKEN)\n')
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertNotIn("step tests", out, "off: the fast checks only, as before")
        self.step_tests_on(tests_skip=["**/*.int.test.ts"])
        self.write("src/page.ts", "export const shown = true\n")
        self.write("src/page.int.test.ts", 'test("S-1/AC-2 shows it", () => BROKEN)\n')
        self.write("lib/other.test.ts", 'test("S-1/AC-2 shows it too", () => BROKEN)\n')
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertNotIn("step tests", out, "a skipped file needs the stack: the gate runs it")
        self.assertIn("– left to the gate, no falsify runner takes them: lib/other.test.ts", out)

    def test_the_step_tests_can_wait_for_the_last_step_and_then_cover_the_slice(self):
        """`slices.steps.tests_at: "last"`: one pilot spent 8.9 h in a week on related tests at every step."""
        self.on_branch()
        self.step_tests_on(tests_at="last", related="echo related {files}")
        self.write("src/lend.ts", "export const limit = 4\n")
        self.write("src/lend.test.ts", 'test("S-1/AC-1 refuses a fifth", () => BROKEN)\n')
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertIn("– its tests wait for step 2, the last (`slices.steps.tests_at`)", out)
        self.assertNotIn("→ step tests", out)
        self.assertNotIn("→ related tests", out)
        self.write("src/page.ts", "export const shown = true\n")
        before = self.commits()
        code, out = self.say(True, False, False)
        self.assertEqual((code, self.commits()), (1, before), out)
        self.assertIn("– the slice's tests: src/lend.test.ts", out, "the first step's test, not only this one's")
        self.assertIn("– the tests related to 2 source files", out)
        self.assertIn("a fault in an earlier step is mended here", out)
        self.write("src/lend.test.ts", 'test("S-1/AC-1 refuses a fifth", () => {})\n')
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertIn("✓ related tests", out)

    def test_a_step_is_not_committed_when_files_changed_under_its_checks(self):
        self.on_branch()
        path = os.path.join(self.t.root, "src", "lend.ts").replace(os.sep, "/")
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "checks": {"fast": [{"name": "lint", "run": f"echo more >> {path}"}]}}))
        self.run_git("commit", "-qam", "docs: a check that writes")
        before = self.commits()
        self.write("src/lend.ts", "export const limit = 4\n")
        code, out = self.say(True, False, False)
        self.assertEqual((code, self.commits()), (1, before), out)
        self.assertIn("step 1 not committed: files changed while its checks ran", out)

    def test_step_tests_without_a_runner_refuse_the_commit(self):
        self.on_branch()
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "slices": {"steps": {"tests": True}}}))
        self.run_git("commit", "-qam", "docs: step tests")
        self.write("src/lend.test.ts", 'test("S-1/AC-1 refuses a fifth", () => {})\n')
        code, out = self.say(True, False, False)
        self.assertEqual(code, 2, out)
        self.assertIn("`slices.steps.tests` is on, but spry.config.json has no falsify.runners", out)

    def test_a_step_runs_the_tests_related_to_its_code(self):
        """CH-94: `slices.steps.related` runs the project's related-test command on the step's changed
        source files — not its test files, documents or generated files — and a red one refuses the commit."""
        self.on_branch()
        self.write(".spry/related.py", "import sys\nopen('.spry/asked', 'w').write(' '.join(sys.argv[1:]))\n"
                                       "sys.exit(1 if any('broken' in open(f).read() for f in sys.argv[1:]) else 0)\n")
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "checks": {"generated": ["gen/**"]},
                                                        "slices": {"steps": {"related": "python3 .spry/related.py {files}"}}}))
        self.run_git("commit", "-qam", "docs: related tests")
        self.assertEqual(self.t.problems(), [])
        self.assertIn("the tests related to its code", self.say(False, False, False)[1])
        self.write("src/lend.ts", "export const limit = 4 // broken\n")
        self.write("src/lend.test.ts", 'test("S-1/AC-1 refuses a fifth", () => {})\n')
        self.write("gen/client.ts", "export const made = 1\n")
        self.write("notes.md", "# notes\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 1, out)
        self.assertEqual(self.read(".spry/asked"), "src/lend.ts", "source files only")
        self.assertIn("– the tests related to 1 source file (`slices.steps.related`)", out)
        self.assertIn("✗ related tests", out)
        self.assertIn("step 1 not committed: tests related to its code are red", out)
        code, out = self.say(True, False, False)
        self.assertIn("– not run again", out)
        self.assertIn("step 1 not committed: tests related to its code are red", out, "the same reason on the same code")
        self.write("src/lend.ts", "export const limit = 4\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertIn("✓ related tests", out)
        steps = [row for row in spry.pace_steps(self.t.project()) if row.get("command") == "gate"][-1]["steps"]
        self.assertIn("related tests", [name for name, *_ in steps], "timed apart in the step log")
        self.write("src/page.test.ts", 'test("S-1/AC-2 shows it", () => {})\n')
        code, out = self.say(True, False, False)
        self.assertNotIn("related tests", out, "a step of test files alone has no source to relate")
        bad = {**CONFIG, "slices": {"steps": {"related": "npx vitest related --run"}}}
        self.write("spry/spry.config.json", json.dumps(bad))
        self.assertProblem(self.t.problems(), "`slices.steps.related` is a command with `{files}`")

    def test_a_step_rescued_by_its_rerun_is_not_called_red(self):
        said = ["✗ format · 0.1s", "✗ related tests · 300.0s", "  1 test file failed — once more, only that one: a",
                "✓ related tests, the failed files again · 3.0s"]
        self.assertEqual(spry.gate_red(self.t.project(), said), ["format"], "its fix may run")
        self.assertIn("related tests", spry.gate_red(self.t.project(), said[:2] + ["✗ related tests, the failed files again · 3.0s"]))

    def fast_checks(self, fix="python3 .spry/fmt.py {files}"):
        """A formatter that minds `UGLY` and can take it out, and a linter that minds `LINT` and cannot."""
        self.write(".spry/fmt.py", "import sys\nfor f in sys.argv[1:]:\n    text = open(f).read()\n"
                             "    open(f, 'w').write(text.replace(' UGLY', ''))\n")
        fmt = {"name": "format", "run": "! grep -rl UGLY src", **({"fix": fix} if fix else {})}
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "checks": {"fast": [
            fmt, {"name": "lint", "run": "! grep -rl LINT src"}]}}))
        self.run_git("add", "spry/spry.config.json")
        self.run_git("commit", "-qm", "docs: fast checks")

    def read(self, rel):
        with open(os.path.join(self.t.root, rel), encoding="utf-8") as handle:
            return handle.read()

    def test_past_the_context_limit_a_step_commit_ends_the_session_before_the_next_step(self):
        """CH-83: said after the commit, and never after the last step — the close starts fresh anyway."""
        self.on_branch()
        self.write("src/lend.ts", "export const limit = 4\n")
        with unittest.mock.patch.object(spry, "session_context", return_value=200_000):
            code, out = self.say(True, False, False)
            self.assertEqual(code, 0, out)
            self.assertIn("committed step 1 of 2", out)
            self.assertIn("! this session carries 200k tokens of context, over `slices.fresh_context` (150k)", out)
            self.assertIn("[Run] `/clear`, then `/spry:slice-build SL-1`", out)
            self.assertTrue(out.rstrip().endswith("`spry.py slice step SL-1` there names step 2"), out)
            self.write("src/page.ts", "export const shown = true\n")
            code, out = self.say(True, False, False)
            self.assertIn("committed step 2 of 2", out)
            self.assertNotIn("this session carries", out)
        self.write("src/more.ts", "export const more = 1\n")
        self.run_git("reset", "-q", "--hard", "HEAD~2")
        self.write("src/lend.ts", "export const limit = 4\n")
        with unittest.mock.patch.object(spry, "session_context", return_value=100_000):
            self.assertNotIn("this session carries", self.say(True, False, False)[1])

    def test_a_step_whose_only_fault_is_formatting_is_formatted_and_committed(self):
        self.on_branch()
        self.fast_checks()
        before = self.commits()
        self.write("src/lend.ts", "export const limit = 4 UGLY\n")
        self.write("src/it's new.ts", "export const shown = true UGLY\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertNotIn("✗ format", out, "CH-84: the fix runs first, so the check never goes red")
        self.assertIn("– format: the `fix` ran before the checks — files changed: src/it's new.ts, src/lend.ts", out)
        self.assertIn("committed step 1 of 2", out)
        self.assertEqual(int(self.commits()), int(before) + 1, "one `step --commit`, one commit")
        self.assertEqual(self.read("src/lend.ts"), "export const limit = 4\n")
        show = subprocess.run(["git", "show", "HEAD:src/lend.ts"], cwd=self.t.root, capture_output=True, text=True).stdout
        self.assertEqual(show, "export const limit = 4\n", "the commit holds the formatted file")
        self.assertEqual(subprocess.run(["git", "status", "--porcelain"], cwd=self.t.root, capture_output=True, text=True).stdout, "")
        rows = [json.loads(line) for line in self.read(".spry/pace/steps.jsonl").strip().split("\n")]
        self.assertEqual([(r["command"], r.get("ok")) for r in rows[-2:]], [("fix", None), ("gate", True)], "one gate, not two")
        self.assertEqual((rows[-2]["checks"], rows[-2]["files"], rows[-2]["first"]), (["format"], 2, True))

    def test_a_lint_failure_still_refuses_the_step_but_the_formatting_is_already_done(self):
        self.on_branch()
        self.fast_checks()
        before = self.commits()
        self.write("src/lend.ts", "export const limit = 4 UGLY LINT\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 1, out)
        self.assertIn("✗ lint", out)
        self.assertNotIn("✗ format", out, "CH-84: only what the agent must mend is red")
        self.assertIn("step 1 not committed: the fast checks are red", out)
        self.assertEqual(self.read("src/lend.ts"), "export const limit = 4 LINT\n", "formatted; the lint fault is the agent's")
        self.assertEqual(self.commits(), before)
        self.write("src/lend.ts", "export const limit = 4 UGLY\n")
        self.write("src/page.ts", "export const shown = true\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertTrue(out.split("\n")[0].endswith("files changed: src/lend.ts"), "only the files the formatter changed are named")

    def test_gate_fast_runs_each_fix_first_and_the_full_gate_never_does(self):
        """#96: `gate --fast` mends what a `fix` can on the changed files before its checks."""
        self.on_branch()
        self.fast_checks()
        self.write("src/lend.ts", "export const limit = 4 UGLY\n")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = spry.main(["--root", self.t.root, "gate", "--fast"])
        out = buffer.getvalue()
        self.assertEqual(code, 0, out)
        self.assertIn("– format: the `fix` ran before the checks — files changed: src/lend.ts", out)
        self.assertNotIn("✗ format", out)
        self.assertEqual(self.read("src/lend.ts"), "export const limit = 4\n")
        config = json.loads(self.read("spry/spry.config.json"))
        self.write("spry/spry.config.json", json.dumps({**config, "tests": {"affected": "true"}}))
        self.write("src/lend.ts", "export const limit = 4 UGLY\n")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = spry.main(["--root", self.t.root, "gate"])
        self.assertEqual(code, 1, buffer.getvalue())
        self.assertIn("✗ format", buffer.getvalue())
        self.assertEqual(self.read("src/lend.ts"), "export const limit = 4 UGLY\n", "the full gate changes no file")

    def test_a_gate_shows_its_step_in_a_run_file_while_it_runs_and_takes_it_away_after(self):
        """CH-142: `.spry/runs/<pid>.json` says the step, k of n and the time left, for `runs` and the status line."""
        self.on_branch()
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "checks": {"fast": [
            {"name": "first", "run": "true"}, {"name": "peek", "run": "cat .spry/runs/*.json > .spry/peeked.json"}]}}))
        self.run_git("add", "spry/spry.config.json")
        self.run_git("commit", "-qm", "docs: checks")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = spry.main(["--root", self.t.root, "gate", "--fast"])
        self.assertEqual(code, 0, buffer.getvalue())
        row = json.loads(self.read(".spry/peeked.json"))
        self.assertEqual((row["what"], row["step"], row["k"], row["n"], row["branch"], row["pid"]),
                         ("gate --fast", "peek", 2, 2, "sl-1-a", os.getpid()))
        self.assertIsNone(row["left"], "no green run timed yet: no estimate")
        self.assertEqual(os.listdir(os.path.join(self.t.root, ".spry", "runs")), [], "gone when the gate ends")
        self.assertEqual(spry.runs_report(self.t.project())[0], "no heavy run in this clone")

    def test_a_run_line_says_the_step_the_time_left_and_the_wait(self):
        row = {"what": "gate", "branch": "sl-821-the-full-unit-run", "started": 1000.0, "at": 1300.0,
               "step": "affected tests", "k": 5, "n": 6, "left": 400.0, "after": 100.0}
        self.assertEqual(spry.run_line(row, now=1360.0),
                         "gate SL-821 · affected tests (5 of 6) · 6m00 in · about 5m40s left")
        self.assertEqual(spry.run_line(row, now=1700.0),
                         "gate SL-821 · affected tests (5 of 6) · 11m40 in · about 1m40s left, this step past its usual time")
        self.assertIn("no estimate yet", spry.run_line({**row, "left": None}, now=1360.0))
        self.assertEqual(spry.run_line({**row, "waiting": "falsify run in /x (pid 9) has held it for 2m00",
                                        "waiting_since": 1240.0}, now=1360.0),
                         "gate SL-821 · waiting for the lock 2m00: falsify run in /x (pid 9) has held it for 2m00")
        self.assertEqual(spry.run_line({**row, "step": "controls", "branch": "main", "k": 3, "n": 40, "after": None,
                                        "left": 600.0}, now=1300.0), "gate main · controls (3 of 40) · 5m00 in · about 10m00s left")

    def test_a_waiting_run_says_its_place_in_line_and_when_it_starts(self):
        """CH-178: each run ahead takes, in turn, the slot that frees first among those it may take."""
        rows = [{"pid": 1, "what": "falsify run", "branch": "sl-1-a", "started": 0.0, "at": 1000.0, "left": 300.0,
                 "slot": 1, "slots": 2},
                {"pid": 2, "what": "gate", "branch": "sl-2-b", "started": 0.0, "at": 1000.0, "left": 120.0, "slot": 2,
                 "slots": 2},
                {"pid": 3, "what": "falsify run", "branch": "sl-3-c", "started": 0.0, "at": 1000.0, "left": 600.0,
                 "waiting": "falsify run in /a", "waiting_since": 900.0, "slots": 2, "may_take": 1},
                {"pid": 4, "what": "gate", "branch": "sl-4-d", "started": 0.0, "at": 1000.0, "left": 60.0,
                 "waiting": "falsify run in /a", "waiting_since": 950.0, "slots": 2, "may_take": 2},
                {"pid": 5, "what": "gate", "branch": "sl-5-e", "started": 0.0, "at": 1000.0, "left": 30.0}]
        self.assertEqual(spry.queue_place(rows[3], rows, 1000.0), (2, 120.0),
                         "the long run ahead waits for slot 1; a run holding no slot (pid 5) frees none")
        self.assertEqual(spry.queue_place(rows[2], rows, 1000.0), (1, 300.0))
        self.assertEqual(spry.run_line(rows[3], now=1000.0, rows=rows),
                         "gate SL-4 · waiting for the lock 0m50 · 2nd in line, starts in about 2m00s: falsify run in /a")
        self.assertTrue(spry.run_line(rows[1], now=1000.0, rows=rows).startswith("gate SL-2 · slot 2 of 2 · "))
        rows[1] = {**rows[1], "left": None}
        self.assertEqual(spry.queue_place(rows[3], rows, 1000.0), (2, None), "a time unknown on the way: no start")
        self.assertIn("· 2nd in line: ", spry.run_line(rows[3], now=1000.0, rows=rows))

    def test_runs_drop_a_file_whose_process_is_gone_and_the_status_line_shows_the_rest(self):
        """CH-272/AC-2"""
        self.on_branch()
        folder = os.path.join(self.t.root, ".spry", "runs")
        os.makedirs(folder)
        now = time.time()
        self.write(".spry/runs/1.json", json.dumps({"pid": 2 ** 22 + 7, "what": "gate", "at": now, "started": now}))
        self.write(f".spry/runs/{os.getpid()}.json", json.dumps({
            "pid": os.getpid(), "what": "falsify run", "root": self.t.root, "branch": "sl-1-a", "started": now - 90,
            "at": now, "step": "controls", "k": 2, "n": 10, "left": None}))
        rows = spry.live_runs(self.t.project())
        self.assertEqual([r["what"] for r in rows], ["falsify run"])
        self.assertEqual(sorted(os.listdir(folder)), [f"{os.getpid()}.json"], "the dead run's file is removed")
        given = json.dumps({"workspace": {"current_dir": self.t.root}})
        session = f"{self.folder()} · sl-1-a"
        lines = spry.statusline(given, None, None).split("\n")
        self.assertEqual((len(lines), lines[0]), (2, session))
        self.assertTrue(lines[1].startswith("falsify run SL-1 · controls (2 of 10) · 1m3"), lines[1])
        lines = spry.statusline(given, "echo mine", None).split("\n")
        self.assertEqual((len(lines), lines[0], lines[1][:11]), (2, "mine", "falsify run"), "a status line kept takes the session line's place")
        os.remove(os.path.join(folder, f"{os.getpid()}.json"))
        self.assertEqual(spry.statusline(given, None, None), session, "the session line alone when idle")
        self.assertEqual(spry.statusline("not json", "echo mine", self.t.root), "mine")

    def folder(self):
        return os.path.basename(os.path.realpath(self.t.root))

    def session(self, used=None, **given):
        """What Claude Code hands the status line, `used` tokens split over the three counts it gives."""
        usage = None if used is None else {"input_tokens": 1, "output_tokens": 9999, "cache_creation_input_tokens": 999,
                                           "cache_read_input_tokens": used - 1000}
        return json.dumps({"workspace": {"current_dir": self.t.root}, "model": {"display_name": "Opus"},
                           "context_window": {"current_usage": usage}, **given})

    def limit(self, tokens):
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "slices": {"fresh_context": tokens}}))

    def test_the_status_line_opens_with_the_folder_the_branch_the_model_and_the_context(self):
        """CH-272/AC-1"""
        self.on_branch()
        self.limit(300_000)
        whole = f"{self.folder()} · sl-1-a · Opus · 84k of 300k"
        self.assertEqual(spry.statusline(self.session(84_000), None, None), whole)
        below = os.path.join(self.t.root, "src")
        self.assertEqual(spry.statusline(self.session(84_000, workspace={"current_dir": below}), None, None), whole, "a subfolder names its worktree")
        self.assertEqual(spry.statusline(self.session(), None, None), f"{self.folder()} · sl-1-a · Opus", "no request made yet")
        self.limit(0)
        self.assertEqual(spry.statusline(self.session(840_000), None, None), f"{self.folder()} · sl-1-a · Opus · 840k", "no limit, no color")
        self.run_git("checkout", "-q", "--detach")
        commit = self.run_git_out("rev-parse", "--short", "HEAD")
        self.assertEqual(spry.statusline(self.session(), None, None), f"{self.folder()} · {commit} · Opus")

    def test_the_context_figure_is_yellow_from_80_percent_of_the_limit_and_red_above_it(self):
        """CH-272/AC-3, CH-272/AC-4: at the limit it is yellow still, as `slices.fresh_context` stops only above it."""
        self.on_branch()
        self.limit(300_000)
        for used, said in ((239_999, "240k of 300k"), (240_000, "\x1b[33m240k of 300k\x1b[0m"),
                           (300_000, "\x1b[33m300k of 300k\x1b[0m"), (300_001, "\x1b[31m300k of 300k\x1b[0m")):
            with self.subTest(used=used):
                self.assertEqual(spry.statusline(self.session(used), None, None).split(" · ")[-1], said)

    def test_a_status_line_of_the_persons_own_takes_the_place_of_the_session_line(self):
        """CH-272/AC-5: theirs, then the run's; and no session line when theirs prints nothing."""
        self.on_branch()
        self.assertEqual(spry.statusline(self.session(84_000), "echo mine", None), "mine")
        with spry.run_shown(self.t.project(), "gate", 60):
            lines = spry.statusline(self.session(84_000), "echo mine", None).split("\n")
            alone = spry.statusline(self.session(84_000), "exit 0", None).split("\n")
        self.assertEqual([line[:4] for line in lines], ["mine", "gate"])
        self.assertEqual([line[:4] for line in alone], ["gate"])

    def test_the_command_an_earlier_install_wrote_shows_the_session_line(self):
        """CH-272/AC-6: the command in the settings is the one 0.154.5 wrote, run as it stands."""
        self.on_branch()
        self.limit(300_000)
        done = subprocess.run(**spry.shell(f"python3 {spry.shlex.quote(os.path.abspath(spry.__file__))} statusline"), input=self.session(84_000),
                              cwd=self.t.root, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual((done.returncode, done.stdout), (0, f"{self.folder()} · sl-1-a · Opus · 84k of 300k\n"), done.stderr)

    def test_a_payload_or_a_config_of_the_wrong_shape_leaves_the_parts_that_are_known(self):
        self.on_branch()
        known = f"{self.folder()} · sl-1-a"
        for wrong in ({"model": "x", "context_window": []}, {"model": {"display_name": 3}, "context_window": {"current_usage": {"input_tokens": "9"}}},
                      {"model": None, "context_window": None}, {"workspace": "x", "cwd": self.t.root, "model": {}}):
            with self.subTest(wrong=wrong):
                self.assertEqual(spry.statusline(self.session(**wrong), None, None), known)
        self.assertEqual(spry.statusline(self.session(model={"display_name": "O\x1b[31mp\nus\x07"}), None, None), f"{known} · Op us")
        with unittest.mock.patch.object(spry.os, "getcwd", lambda: self.t.root):
            for given in ("[]", '{"workspace": "x"}', '{"workspace": {"current_dir": 3}, "cwd": 4}', ""):
                with self.subTest(given=given):
                    self.assertEqual(spry.statusline(given, None, None), known)
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "slices": [1]}))
        self.assertEqual(spry.statusline(self.session(84_000), None, None), f"{known} · Opus · 84k")
        self.write("spry/spry.config.json", "{not json")
        self.assertEqual(spry.statusline(self.session(84_000), None, None), f"{known} · Opus · 84k")
        self.assertEqual(spry.statusline(self.session(84_000), "echo mine", None), "mine")

    def test_statusline_install_keeps_the_status_line_you_had_and_remove_puts_it_back(self):
        self.on_branch()
        home = os.path.join(self.t.root, "home")
        with unittest.mock.patch.object(spry.os.path, "expanduser", lambda p: p.replace("~", home)):
            said = spry.statusline_install(self.t.project())
            settings = json.loads(self.read(".claude/settings.local.json"))
            self.assertEqual(settings["statusLine"]["refreshInterval"], 5)
            self.assertTrue(spry.statusline_ours(settings["statusLine"]["command"]))
            self.assertNotIn("--after", settings["statusLine"]["command"])
            self.assertIn("git does not ignore", "\n".join(said))
            self.assertRegex(spry.statusline_install(self.t.project())[0], r"^already on, in .*/\.claude/settings\.local\.json$")
            self.assertRegex(spry.statusline_install(self.t.project(), remove=True)[0], r"^removed from .*/\.claude/settings\.local\.json$")
            self.assertNotIn("statusLine", json.loads(self.read(".claude/settings.local.json")))
            mine = {"type": "command", "command": "echo 'my line'"}
            self.write(".claude/settings.local.json", json.dumps({"statusLine": mine, "model": "x"}))
            self.write(".gitignore", ".spry/\n.claude/settings.local.json\n")
            said = spry.statusline_install(self.t.project())
            self.assertNotIn("git does not ignore", "\n".join(said))
            self.assertIn("yours stays, in place of spry's folder, branch, model and context", said[0])
            settings = json.loads(self.read(".claude/settings.local.json"))
            self.assertIn("--after 'echo '\"'\"'my line'\"'\"''", settings["statusLine"]["command"])
            self.assertEqual(settings["model"], "x", "other settings are kept")
            spry.statusline_install(self.t.project(), remove=True)
            self.assertEqual(json.loads(self.read(".claude/settings.local.json")), {"statusLine": mine, "model": "x"})

    def test_without_a_fix_command_a_format_failure_refuses_the_step_as_before(self):
        self.on_branch()
        self.fast_checks(fix="")
        before = self.commits()
        self.write("src/lend.ts", "export const limit = 4 UGLY\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 1, out)
        self.assertNotIn("fixed by", out)
        self.assertEqual(self.read("src/lend.ts"), "export const limit = 4 UGLY\n")
        for fix, why in (("<formatter in write mode> {files}", "a placeholder is not a command"), ("true", "")):
            self.fast_checks(fix=fix)
            before = self.commits()
            code, out = self.say(True, False, False)
            self.assertEqual(code, 1, out + why)
            self.assertEqual(self.commits(), before)
        self.assertIn("– the `fix` of format changed no file, so the red stands", out)
        self.assertIn("step 1 not committed: the fast checks are red", out)
        self.fast_checks(fix="echo cannot parse >&2; exit 3")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 1, out)
        self.assertIn("✗ format, fix", out)
        self.assertIn("cannot parse", out)
        self.fast_checks()
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertIn("– format: the `fix` ran before the checks — files changed: src/lend.ts", out,
                      "CH-84: a red an earlier gate found is fixed before the checks run again")
        self.assertIn("committed step 1 of 2", out)

    def test_a_slice_over_the_size_cap_is_the_person_s_call(self):
        self.on_branch()
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "slices": {"steps": {"max_lines": 2}}}))
        self.run_git("commit", "-qam", "docs: cap")
        self.write("src/lend.ts", "a\nb\nc\n")
        self.say(True, False, False)
        lines = spry.step_merge_lines(self.t.project(), self.t.project().items["SL-1"], "main")
        self.assertTrue(any(s == "warn" and "3 lines of code changed (tests not counted), over" in x for s, x in lines), lines)

    def test_a_step_over_its_own_cap_is_named_at_its_commit_and_at_the_merge(self):
        self.on_branch()
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "slices": {"steps": {"max_lines": 0, "step_lines": 2}}}))
        self.run_git("commit", "-qam", "docs: cap")
        self.write("src/lend.ts", "a\nb\nc\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertIn("committed step 1 of 2", out)
        self.assertIn("! step 1: 3 lines of code changed (tests not counted), over `slices.steps.step_lines` (2)", out)
        self.write("src/due.ts", "d\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertNotIn("step_lines", out, "a step under the cap says nothing")
        lines = spry.step_merge_lines(self.t.project(), self.t.project().items["SL-1"], "main")
        warns = [x for s, x in lines if s == "warn"]
        self.assertEqual(len(warns), 1, lines)
        self.assertIn("step 1: 3 lines of code changed", warns[0])
        self.assertFalse([x for x in warns if "max_lines" in x], "max_lines 0 turns the slice cap off")

    def test_the_step_cap_is_off_by_default(self):
        self.on_branch()
        self.write("src/lend.ts", "x\n" * 900)
        code, out = self.say(True, False, False)
        self.assertEqual(code, 0, out)
        self.assertNotIn("step_lines", out)
        self.assertEqual(spry.steps_config(self.t.project())["step_lines"], 0)
        lines = spry.step_merge_lines(self.t.project(), self.t.project().items["SL-1"], "main")
        self.assertFalse([x for s, x in lines if s == "warn" and "step_lines" in x], lines)
        self.assertTrue([x for s, x in lines if s == "warn" and "max_lines" in x], "the slice cap still holds")

    def test_test_files_are_left_out_of_the_size_caps(self):
        """CH-202: a cap on every line halves the code a slice may hold and pushes against tests."""
        self.on_branch()
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "slices": {"steps": {"max_lines": 2}}}))
        self.run_git("commit", "-qam", "docs: cap")
        self.write("src/lend.test.ts", 'test("S-1/AC-1 lends", () => {})\n' * 40)
        self.write("src/lend.ts", "a\n")
        self.say(True, False, False)
        project = self.t.project()
        self.assertEqual(spry.code_lines(project, "main"), (1, 0), "40 test lines are not code")
        lines = spry.step_merge_lines(project, project.items["SL-1"], "main")
        self.assertFalse([x for s, x in lines if s == "warn" and "max_lines" in x], lines)
        self.write("src/due.ts", "b\nc\n")
        self.say(True, False, False)
        lines = spry.step_merge_lines(self.t.project(), self.t.project().items["SL-1"], "main")
        self.assertTrue(any(s == "warn" and "3 lines of code changed (tests not counted), over" in x for s, x in lines), lines)

    def test_a_light_slice_s_tests_do_not_count_against_its_limit(self):
        self.on_branch()
        self.set_rigor(0, max_lines=2)
        self.write("src/lend.test.ts", 'test("S-1/AC-1 lends", () => {})\n' * 30)
        self.write("src/lend.ts", "export const limit = 4\n")
        self.say(True, False, False)
        project = self.t.project()
        self.assertEqual(spry.light(project, project.items["SL-1"], "main", "HEAD"),
                         (True, "1 lines of code changed (tests not counted), `slices.light.max_lines` is 2"))

    def test_generated_files_are_counted_beside_the_size_not_in_it(self):
        self.on_branch()
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "checks": {"generated": ["src/client/**"]},
                                                        "slices": {"steps": {"max_lines": 2}}}))
        self.run_git("commit", "-qam", "docs: cap")
        self.write("src/client/api.ts", "x\n" * 50)
        self.say(True, False, False)
        project = self.t.project()
        self.assertEqual(spry.code_lines(project, "main"), (0, 50), "a slice that only regenerates a client")
        lines = spry.step_merge_lines(project, project.items["SL-1"], "main")
        self.assertIn(("ok", "steps: 0 lines of code changed (tests and 50 generated lines not counted)"), lines)
        self.assertFalse([x for s, x in lines if s == "warn"], lines)
        self.write("src/lend.ts", "a\nb\nc\n")
        self.say(True, False, False)
        lines = spry.step_merge_lines(self.t.project(), self.t.project().items["SL-1"], "main")
        self.assertTrue(any(s == "warn" and "3 lines of code changed (tests and 50 generated lines not counted), over" in x
                            for s, x in lines), lines)

    def test_pace_counts_generated_lines_apart(self):
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "checks": {"generated": ["src/client/**"]}}))
        self.run_git = git_repo(self.t.root)
        self.write("src/client/api.ts", "x\n" * 40)
        self.write("src/lend.ts", "a\nb\nc\n")
        self.run_git("add", "-A")
        self.run_git("commit", "-qm", "feat: lend\n\nSlice: SL-1")
        self.write("src/client/api.ts", "y\n" * 40)
        self.run_git("commit", "-qam", "chore: client\n\nSlice: SL-2")
        self.write("src/lend.test.ts", "t\n" * 6)
        self.write("spry/plan/notes.md", "d\n" * 2)
        self.write("src/lend.ts", "a\nb\nc\nd\n")
        self.run_git("add", "-A")
        self.run_git("commit", "-qm", "feat: more\n\nSlice: SL-3")
        self.assertEqual(spry.pace_lines(self.t.project()),
                         {"SL-1": (3, 40, {"source": 3, "generated": 40}), "SL-2": (0, 80, {"generated": 80}),
                          "SL-3": (9, 0, {"test": 6, "document": 2, "source": 1})})
        self.assertEqual(spry.pace_written({"split": {"test": 6, "document": 2, "source": 1}}),
                         {"document lines per 100 code lines": 2 * 100 / 7, "test lines per source line": 6.0})
        self.assertEqual(spry.pace_written({"split": {"generated": 80}}),
                         {"document lines per 100 code lines": None, "test lines per source line": None})
        self.assertEqual(spry.pace_written({}), {"document lines per 100 code lines": None, "test lines per source line": None},
                         "a summary from before the split")
        self.assertEqual(spry.pace_size({"lines": 0, "generated": 80}), ", 0 lines changed and 80 generated")
        self.assertEqual(spry.pace_size({"lines": 3, "generated": 0}), ", 3 lines changed")
        self.assertEqual(spry.pace_size({"lines": None}), "")

    def test_the_pull_request_and_the_squash_list_the_steps(self):
        project = self.t.project()
        self.assertIn("**Built in 2 steps**", spry.pr_body(project, "SL-1"))
        self.assertIn("Steps:\n1. Refuse a fifth book\n2. Show the limit\n\nSlice: SL-1", spry.merge_message(project, "SL-1"))

    def wrong(self):
        return spry.step_state(self.t.project(), self.t.project().items["SL-1"], "main")["wrong"]

    def test_a_step_committed_twice_or_out_of_order_is_wrong(self):
        self.on_branch()
        self.write("src/lend.ts", "a\n")
        self.run_git("add", "-A")
        self.run_git("commit", "-qm", "two first", "-m", "Step: SL-1/2")
        self.assertTrue(any("out of order: 2" in w for w in self.wrong()), self.wrong())
        self.run_git("reset", "-q", "--hard", "main")
        self.write("src/lend.ts", "a\n")
        self.say(True, False, False)
        self.write("src/lend.ts", "b\n")
        self.run_git("commit", "-qam", "again", "-m", "Step: SL-1/1")
        self.assertTrue(any("step 1 committed twice" in w for w in self.wrong()), self.wrong())
        self.assertEqual(self.say(True, False, False)[0], 1, "--commit refuses while the steps are wrong")

    def test_a_squash_fold_is_not_a_fixup(self):
        self.on_branch()
        self.write("src/lend.ts", "a\n")
        self.say(True, False, False)
        self.write("src/lend.ts", "b\n")
        self.run_git("commit", "-qa", "--squash=HEAD", "-m", "more")
        self.assertTrue(any("without a `Step:` trailer" in w for w in self.wrong()), self.wrong())

    def test_check_base_warns_on_the_slice_s_branch(self):
        self.on_branch()
        self.write("src/lend.ts", "a\n")
        self.run_git("add", "-A")
        self.run_git("commit", "-qm", "by hand")
        project = self.t.project()
        spry.step_warnings(project, "main")
        self.assertTrue(any(p.level == "warning" and "without a `Step:` trailer" in p.message for p in project.problems))

    def test_commit_and_squash_only_on_the_slice_s_branch(self):
        self.run_git = git_repo(self.t.root)
        self.write("src/lend.ts", "a\n")
        code, out = self.say(True, False, False)
        self.assertEqual(code, 1)
        self.assertIn("not SL-1's branch", out)
        self.assertIn("not SL-1's branch", self.say(False, False, True)[1])

    def test_ranges_read_the_branch_without_checking_it_out(self):
        self.on_branch()
        self.write("src/lend.ts", "a\n")
        self.say(True, False, False)
        self.run_git("checkout", "-q", "main")
        self.one_reviewer(1)
        code, out = self.say(False, True, False, head="sl-1-a")
        self.assertEqual(code, 0, out)
        self.assertIn("· Refuse a fifth book · AC-1", out)
        self.assertIn("cannot find SL-1's branch", self.say(False, True, False)[1], "no remote to fall back on")

    def test_related_reads_the_steps_plan(self):
        self.assertEqual(spry.plan_paths(self.text), {"src/lend.ts", "src/page.ts"})

    def test_pace_allows_a_reviewer_per_step_only_above_one_reviewer(self):
        """CH-192: up to `slices.steps.one_reviewer` steps one reviewer reads the slice, so its steps add no
        allowance to the review-agent flag; above it, each step's reviewer is expected."""
        project = self.t.project()
        s = {"id": "SL-1", "kinds": {}, "phases": {}, "gates": [], "reviews": [{}] * 3}
        self.assertFalse(any("review agents" in f for f in spry.pace_flags(project, s)))
        s["reviews"] = [{}] * 4
        self.assertTrue(any("4 review agents" in f for f in spry.pace_flags(project, s)), "2 steps, one reviewer: 3 allowed")
        self.one_reviewer(1)
        project = self.t.project()
        s["reviews"] = [{}] * 5
        self.assertFalse(any("review agents" in f for f in spry.pace_flags(project, s)), "3 + 2 steps")
        s["reviews"] = [{}] * 6
        self.assertTrue(any("6 review agents" in f for f in spry.pace_flags(project, s)))

    def test_slices_mode_is_gone_and_no_longer_read(self):
        """CH-88, CH-263: every slice is built in steps. A config that still says `split` is told how to keep
        one step a slice, as a warning; the key itself is not read."""
        def warned():
            return [str(p) for p in spry.check(self.t.project()) if p.level == "warning"]
        self.assertEqual(spry.steps_config(self.t.project())["max"], 5)
        self.assertEqual(warned(), [])
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "slices": {"mode": "split"}}))
        self.assertEqual(spry.steps_config(self.t.project())["max"], 5)
        self.assertProblem(warned(), "`slices.mode` is gone:")
        self.assertProblem(warned(), "set `slices.steps.max` to 1")
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "slices": {"mode": "split", "steps": {"max": 3}}}))
        self.assertEqual(spry.steps_config(self.t.project())["max"], 3, "a value the project set wins")
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "slices": {"mode": "steps"}}))
        self.assertEqual(spry.steps_config(self.t.project())["max"], 5)
        self.assertProblem(warned(), "remove the key")
        self.assertEqual(self.t.problems(), [])

    def test_a_slice_of_one_step_has_one_reviewer(self):
        one = STEPS.split("#### Step 2")[0].replace("Covers: AC-1", "Covers: AC-1, AC-2")
        self.assertEqual(self.with_steps(one), [])
        self.on_branch()
        self.write("src/lend.ts", "export const limit = 4\n")
        self.assertEqual(self.say(True, False, False)[0], 0)
        code, out = self.say(False, True, False)
        self.assertRegex(out, r"^one step · one reviewer reads the whole diff · git diff \w+ \w+ · Refuse a fifth book$")

    def test_the_hook_sends_a_code_commit_to_the_tool(self):
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "main_branch": "main", "hooks": ["step_commit"]}))
        self.on_branch()

        def hook(command):
            code, reply = spry.agent_hook("step_commit", json.dumps({"cwd": self.t.root, "tool_name": "Bash",
                                                                    "tool_input": {"command": command}}))
            return (reply or {}).get("hookSpecificOutput", {}).get("permissionDecision")

        self.write("spry/spry.config.json", json.dumps({**CONFIG, "main_branch": "main",
                                                        "hooks": ["step_commit", "session"]}))
        told = spry.agent_hook("session", json.dumps({"cwd": self.t.root}))[1]
        self.assertIn("SL-1 is built in 2 steps", told["hookSpecificOutput"]["additionalContext"])
        self.write("src/lend.ts", "export const limit = 4\n")
        self.assertEqual(hook("git add -A && git commit -m 'limit'"), "deny")
        self.assertIsNone(hook("git commit --fixup=HEAD"))
        self.assertIsNone(hook("git status"))
        self.run_git("add", "src/lend.ts")
        self.assertIsNone(hook("cat > notes.md <<'X'\nThen git commit -m x\nX"), "B-1: written, not run")
        self.assertIsNone(hook("grep -rn 'then git commit -m x' docs"), "B-1: searched for, not run")
        self.assertEqual(hook("git commit -m 'see --amend'"), "deny", "B-1: a message decides nothing")
        self.run_git("reset", "-q")
        os.remove(os.path.join(self.t.root, "src", "lend.ts"))
        self.write(f"{S}/SL-1-a.md", self.text + "\n")
        self.write("src/lend.ts", "export const limit = 4\n")
        self.run_git("add", f"{S}/SL-1-a.md")
        self.assertIsNone(hook("git commit -m 'docs(slice): SL-1 work order'"), "only documents are staged")
        self.assertEqual(hook("git commit -am 'docs(slice): SL-1 work order'"), "deny", "-a takes the code too")
        os.remove(os.path.join(self.t.root, "src", "lend.ts"))
        self.assertIsNone(hook("git commit -am 'docs(slice): SL-1 work order'"), "documents alone")
        self.run_git("checkout", "-q", "main")
        self.write("src/lend.ts", "export const limit = 4\n")
        self.assertIsNone(hook("git commit -am x"), "not a steps branch")

    def staged_code(self):
        """The branch of a slice in steps with code staged, and `hook(command, cwd)`: what `step_commit` decides."""
        self.write("spry/spry.config.json", json.dumps({**CONFIG, "main_branch": "main", "hooks": ["step_commit"]}))
        self.on_branch()
        self.write("src/lend.ts", "export const limit = 4\n")
        self.run_git("add", "src/lend.ts")

        def hook(command, cwd=None):
            code, reply = spry.agent_hook("step_commit", json.dumps({"cwd": cwd or self.t.root, "tool_name": "Bash",
                                                                    "tool_input": {"command": command}}))
            return (reply or {}).get("hookSpecificOutput", {}).get("permissionDecision")
        return hook

    def outside(self, name):
        """A folder beside the project, its path real and with `/`, as a command names it."""
        top = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(rmtree, top, True)
        folder = os.path.join(top, name)
        os.makedirs(folder)
        return folder.replace(os.sep, "/")

    def test_a_commit_of_code_here_is_refused_from_any_folder_inside(self):
        """B-1/K-2: also when the command first moves to a folder inside the project."""
        hook, here = self.staged_code(), os.path.realpath(self.t.root).replace(os.sep, "/")
        for command in ("git commit -m x", "cd src && git commit -m x", "git -C src commit -m x", "(cd src; git commit -m x)",
                        f"cd {here} && git commit -m x", "cd src\ngit add -A\ngit commit -m x", "cd src && cd .. && git commit -m x"):
            self.assertEqual(hook(command), "deny", command)
        self.assertEqual(hook("git commit -m x", os.path.join(self.t.root, "src")), "deny")

    def test_a_commit_in_another_repository_is_left_alone(self):
        """B-1: another repository's commit passes; one spry cannot place is refused, as before (F-2/R-5)."""
        hook, other, spaced = self.staged_code(), self.outside("other"), self.outside("an other")
        here = os.path.realpath(self.t.root).replace(os.sep, "/")
        for folder in (other, spaced):
            with open(os.path.join(folder, "a.ts"), "w", encoding="utf-8") as handle:
                handle.write("a\n")
            git_repo(folder)
        for command in (f"cd {other} && git commit -m x", f"git -C {other} commit -am x", f"(cd {other}; git commit -m x)",
                        f"cd '{other}' && git add -A && git commit -m x", f'git -C "{other}" commit -m x',
                        f"cd '{spaced}' && git commit -m x", f'git -C "{spaced}" commit -m "a b"',
                        "cd " + spaced.replace(" ", "\\ ") + "; git commit -m x", f"cd {other} >/dev/null 2>&1 && git commit -m x",
                        f"ls && cd {other} && git add a.ts && git commit -m x", f"cd {other}\n\ngit commit -m x",
                        f"cd {other} && git commit -m \"$(cat <<'X'\nit's a) b\nX\n)\"", f"cd {other}/.. && git -C other commit -m x"):
            self.assertIsNone(hook(command), command)
        for command in (f"cd {other} && git commit -m x; cd {here} && git commit -m x", f'X={other}; cd "$X" && git commit -m x',
                        f"(cd {other}); git commit -m x", f"echo $(cd {other}; ls); git commit -m x",
                        f"cat > r <<'X'\ncd {other}\nX\nbash r; git commit -m x",
                        f"cd {other}/none; git commit -m x", f"cd {other}; cd -; git commit -m x", f"cd {other}; cd; git commit -m x",
                        f"true || cd {other}; git commit -m x", f"false && cd {other}; git commit -m x", f"cd {other} | cat; git commit -m x",
                        f"cd {other} & git commit -m x", f"pushd {other}; popd; git commit -m x",
                        f"if false; then cd {other}; fi; git commit -m x", f"if false; then ls; cd {other}; fi; git commit -m x",
                        f"cd {other}; if true; then cd {here}; fi; git commit -m x", f"echo cd {other}; git commit -m x"):
            self.assertEqual(hook(command), "deny", command)

    def test_a_commit_typed_in_a_repository_inside_the_project_is_left_alone(self):
        """B-1: the folder the command is typed in can be another repository's too (F-2/R-5)."""
        hook, inside = self.staged_code(), os.path.join(self.t.root, "vendor", "lib")
        self.write("vendor/lib/a.ts", "a\n")
        git_repo(inside)
        for command in ("git commit -m x", "git -C . commit -m x"):
            self.assertIsNone(hook(command, inside), command)
        self.assertEqual(hook("cd ../.. && git commit -m x", inside), "deny")

    def test_a_commit_that_comes_back_here_is_refused(self):
        """B-1/K-2: by a list run apart, a loop's next turn, `env -C` or git's own variables."""
        hook, other = self.staged_code(), self.outside("other")
        here = os.path.realpath(self.t.root).replace(os.sep, "/")
        with open(os.path.join(other, "a.ts"), "w", encoding="utf-8") as handle:
            handle.write("a\n")
        git_repo(other)
        for command in (f"cd {other} && true & git commit -m x", f"cd {other} && ls || ls & git commit -m x",
                        f"cd {other}; for i in 1 2; do git commit -m x; cd {here}; done",
                        f"cd {other}; while true; do for i in 1; do git commit -m x; done; cd {here}; done",
                        f"cd {other} && {{ true; }} & git commit -m x", f"cd {other} && if true; then true; fi & git commit -m x",
                        f"cd {other} && for i in 1; do true; done & git commit -m x",
                        f"cd {other}; cd {here} && {{ true & git commit -m x; }}",
                        f"cd {other} && env -C {here} git commit -m x", f"cd {other} && /usr/bin/env -C {here} git commit -m x",
                        f"cd {other} && env -iC {here} git commit -m x",
                        f"GIT_DIR={here}/.git GIT_WORK_TREE={here} git -C {other} commit -m x"):
            self.assertEqual(hook(command), "deny", command)
        for command in (f"cd {other}; ls & git commit -m x", f"cd {other}; for i in 1 2; do git commit -m x; done",
                        f"cd {other}; for i in 1; do ls; done; git commit -m x; cd {here}"):
            self.assertIsNone(hook(command), command)

    def test_a_commit_through_a_link_that_leads_here_is_refused(self):
        """B-1/K-2: git and `cd -P` leave a link's own folder by `..`; a plain `cd` does not. Git says where each lands."""
        hook, other = self.staged_code(), self.outside("other")
        with open(os.path.join(other, "a.ts"), "w", encoding="utf-8") as handle:
            handle.write("a\n")
        git_repo(other)
        try:
            os.symlink(os.path.join(os.path.realpath(self.t.root), "src"), os.path.join(other, "link"), target_is_directory=True)
        except OSError:
            self.skipTest("this system makes no links")
        for folders in (["-C", f"{other}/link/.."], ["-C", f"{other}/link", "-C", ".."]):
            top = subprocess.run(["git", *folders, "rev-parse", "--show-toplevel"], capture_output=True, text=True, encoding="utf-8",
                                 check=True).stdout.strip()
            lands_here = os.path.samefile(top, self.t.root)
            if os.name != "nt":  # there git takes `link/..` by its text
                self.assertTrue(lands_here, folders)
            self.assertEqual(hook(f"git {' '.join(folders)} commit -m x"), "deny" if lands_here else None, folders)
        self.assertEqual(hook(f"cd -P {other}/link && cd .. && git commit -m x"), "deny")
        self.assertIsNone(hook(f"cd {other}/link/.. && git commit -m x"))

    def test_a_commit_in_another_worktree_is_judged_by_its_branch(self):
        """B-1: by the branch it lands on, not that of the folder it was typed in (F-2/R-5)."""
        hook, tree = self.staged_code(), self.outside("trees") + "/one"
        self.run_git("reset", "-q", "--hard")
        self.run_git("switch", "-q", "main")
        self.run_git("worktree", "add", "-q", tree, "sl-1-a")
        with open(os.path.join(tree, "src", "lend.ts"), "w", encoding="utf-8") as handle:
            handle.write("export const limit = 4\n")
        self.assertEqual(hook(f"git -C {tree} add -A && git -C {tree} commit -m x"), "deny")
        self.assertEqual(hook(f"cd {tree}/src && git commit -am x"), "deny")
        self.write("src/lend.ts", "export const limit = 5\n")
        self.assertIsNone(hook("git add -A && git commit -m x"), "the main branch")
        here = os.path.realpath(self.t.root).replace(os.sep, "/")
        self.assertIsNone(hook(f"git -C {here} commit -am x", tree), "typed in the slice's worktree, lands on main")
        os.remove(os.path.join(tree, "spry", "spry.config.json"))
        self.assertIsNone(hook(f"git -C {tree} commit -am x"), "a checkout without spry")


class Publish(unittest.TestCase):
    """`publish` (CH-71): a slice's commits, pushes and pull request at open, before the review and at close."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(rmtree, self.tmp, True)
        self.remote = os.path.join(self.tmp, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", self.remote], check=True)
        files = base()
        files[f"{S}/SL-2-b.md"] = slice_("SL-2", state="planned").replace("pr: 1\n", "").replace("owner: A\n", "")
        seed = Tree(files).root
        self.addCleanup(rmtree, seed, True)
        git_repo(seed)("push", "-q", self.remote, "main")
        self.root = os.path.join(self.tmp, "clone")
        subprocess.run(["git", "clone", "-q", self.remote, self.root], check=True)
        for key, value in (("user.email", "t@t"), ("user.name", "Tess")):
            self.git("config", key, value)
        self.git("switch", "-qc", "sl-2-b")
        self.doc = os.path.join(self.root, S, "SL-2-b.md")
        self.calls, self.inputs = [], []

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()

    def gh(self, _project, *args, input=None):
        self.calls.append(args)
        self.inputs.append(input)
        out = "https://github.com/o/r/pull/12\n" if args[:2] == ("pr", "create") else ""
        return subprocess.CompletedProcess(args, 0, out, "")

    def run_tool(self, *args, gate=0):
        out = io.StringIO()
        with unittest.mock.patch.object(spry, "gh_run", self.gh), \
                unittest.mock.patch.object(spry, "gate", lambda *a, **k: gate), contextlib.redirect_stdout(out):
            code = spry.main(["--root", self.root, *args])
        return code, out.getvalue()

    def fm(self):
        return spry.Project(self.root).items["SL-2"].fm

    def test_open_commits_the_work_order_pushes_and_opens_a_draft(self):
        code, out = self.run_tool("publish", "SL-2", "open")
        self.assertEqual(code, 0, out)
        fm = self.fm()
        self.assertEqual((fm["state"], fm["branch"], fm["planned_by"], str(fm["pr"])), ("open", "sl-2-b", "Tess", "12"))
        self.assertNotIn("owner", fm, "CH-105: planning does not make you its builder")
        self.assertIn("it needs a builder: `/spry:slice-build SL-2` takes it", out)
        self.assertEqual(self.git("log", "--format=%s", "main..HEAD").splitlines(),
                         ["docs(slice): SL-2 PR #12", "docs(slice): SL-2 work order"])
        self.assertEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "origin/sl-2-b"), "pushed")
        create = [c for c in self.calls if c[:2] == ("pr", "create")][0]
        self.assertIn("--draft", create)
        self.assertEqual(create[create.index("--title") + 1], "SL-2 Slice SL-2")
        self.assertIn("✓ draft PR #12 opened", out)
        self.assertEqual(self.git("status", "--porcelain", "--", ".", ":!.spry"), "")

    def test_past_the_context_limit_open_build_stops_when_the_project_says_so(self):
        """`slices.stop_after_plan`: the work order is out, so step 1 starts in a fresh session."""
        config = os.path.join(self.root, "spry", "spry.config.json")
        with open(config, encoding="utf-8") as handle:
            conf = json.load(handle)
        conf["slices"] = {**conf.get("slices", {}), "stop_after_plan": True}
        with open(config, "w", encoding="utf-8") as handle:
            json.dump(conf, handle)
        with unittest.mock.patch.object(spry, "session_context", return_value=200_000):
            code, out = self.run_tool("publish", "SL-2", "open", "--build")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.fm()["owner"], "Tess", "the builder is named: the next session takes nothing over")
        self.assertIn("! this session carries 200k tokens of context", out)
        self.assertIn("then `/spry:slice-build SL-2`", out.splitlines()[-1])
        self.assertNotIn("next: build", out)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "origin/sl-2-b"), "pushed first")

    def test_open_build_goes_on_by_default_and_under_the_limit(self):
        with unittest.mock.patch.object(spry, "session_context", return_value=200_000):
            code, out = self.run_tool("publish", "SL-2", "open", "--build")
        self.assertEqual(code, 0, out)
        self.assertNotIn("this session carries", out, "off unless set")
        self.assertIn("next: build SL-2", out)

    def test_a_file_there_before_the_claim_stays_out_of_the_pull_request(self):
        """CH-269/AC-1: `publish` goes on past a file untracked before the claim, leaves it out and names it."""
        self.git("switch", "-q", "main")
        self.git("branch", "-D", "sl-2-b")
        with open(os.path.join(self.root, "last_session"), "w", encoding="utf-8") as handle:
            handle.write("mine\n")
        self.assertEqual(spry.claim(spry.Project(self.root), "SL-2"), "sl-2-b")
        code, out = self.run_tool("publish", "SL-2", "open")
        self.assertEqual(code, 0, out)
        self.assertIn("– left out, here before the slice (the checks ran with them there): last_session — git add takes one in", out)
        self.assertNotIn("last_session", self.git("ls-tree", "-r", "--name-only", "origin/sl-2-b"))
        self.assertIn("- working tree: committed", spry.brief_close(spry.Project(self.root), "origin/main"))
        self.assertTrue(os.path.isfile(os.path.join(self.root, "last_session")))

    def test_open_refuses_code_and_a_work_order_check_refuses(self):
        with open(os.path.join(self.root, "src", "a.test.ts"), "a", encoding="utf-8") as handle:
            handle.write("// more\n")
        with self.assertRaises(SystemExit) as caught:
            self.run_tool("publish", "SL-2", "open")
        self.assertIn("outside spry/ not committed (src/a.test.ts)", str(caught.exception))
        self.git("checkout", "--", "src")
        with open(self.doc, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.doc, "w", encoding="utf-8") as handle:
            handle.write(text.split("### Conflict check")[0])
        code, out = self.run_tool("publish", "SL-2", "open")
        self.assertEqual(code, 1)
        self.assertIn("nothing committed; finish the work order", out)
        self.assertEqual(self.fm()["state"], "planned", "the file is put back")
        self.assertEqual(self.git("log", "--format=%s", "main..HEAD"), "")
        self.assertFalse(self.calls)

    def test_review_then_ready(self):
        self.assertEqual(self.run_tool("publish", "SL-2", "open")[0], 0)
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("\n## Close summary\n\n### What changed\n\n- Nothing.\n")
        code, out = self.run_tool("publish", "SL-2", "review")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "docs(slice): SL-2 close notes")
        self.assertIn(("pr", "edit", "12", "--body-file", "-"), self.calls)
        self.assertIn("What changed", self.inputs[-1])
        code, out = self.run_tool("publish", "SL-2", "ready", gate=1)
        self.assertEqual(code, 1)
        self.assertIn("the gate is red — SL-2 left open", out)
        self.assertEqual(self.fm()["state"], "open")
        code, out = self.run_tool("publish", "SL-2", "ready")
        self.assertEqual(code, 0, out)
        fm = self.fm()
        self.assertEqual((fm["state"], fm["closed"]), ("closed", datetime.date.today().isoformat()))
        self.assertEqual(self.git("log", "-1", "--format=%B").strip(), "docs(slice): SL-2 close summary\n\nSlice: SL-2")
        self.assertEqual(self.calls[-1], ("pr", "ready", "12"))
        self.assertEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "origin/sl-2-b"))

    def test_ready_posts_no_green_on_a_commit_a_check_of_commits_has_not_read(self):
        self.assertEqual(self.run_tool("publish", "SL-2", "open")[0], 0)
        path = os.path.join(self.root, "spry", "spry.config.json")
        for checks, posts in (([{"name": "messages", "run": "true", "reuse": "commit"}], 0), ([{"name": "lint", "run": "true"}], 1)):
            with open(path, encoding="utf-8") as handle:
                config = json.load(handle)
            config.setdefault("checks", {})["fast"] = checks
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(config, handle)
            with unittest.mock.patch.object(spry, "post_gate_status") as post:
                code, out = self.run_tool("publish", "SL-2", "ready")
            self.assertEqual((code, post.call_count), (0, posts), out)
            self.assertEqual("`spry/gate` not posted" in out, not posts)

    def test_ready_leaves_the_slice_open_when_files_changed_under_the_gate(self):
        self.assertEqual(self.run_tool("publish", "SL-2", "open")[0], 0)

        def moved(*_args, seen=None, **_kwargs):
            seen["moved"] = ["src/a.py"]
            return 0
        out = io.StringIO()
        with unittest.mock.patch.object(spry, "gh_run", self.gh), unittest.mock.patch.object(spry, "gate", moved), \
                contextlib.redirect_stdout(out):
            self.assertEqual(spry.main(["--root", self.root, "publish", "SL-2", "ready"]), 1)
        self.assertIn("files changed while the gate ran — SL-2 left open", out.getvalue())
        self.assertEqual(self.fm()["state"], "open")

    def clone(self, name):
        """Another person's clone of the same remote, on the slice's branch."""
        root = os.path.join(self.tmp, name.lower())
        subprocess.run(["git", "clone", "-q", self.remote, root], check=True)
        for key, value in (("user.email", "x@x"), ("user.name", name)):
            subprocess.run(["git", "-C", root, "config", key, value], check=True)
        subprocess.run(["git", "-C", root, "switch", "-q", "sl-2-b"], check=True, capture_output=True)
        return root

    def at(self, root, *args):
        out = io.StringIO()
        with unittest.mock.patch.object(spry, "gh_run", self.gh), contextlib.redirect_stdout(out):
            code = spry.main(["--root", root, *args])
        return code, out.getvalue()

    def test_open_with_build_makes_you_the_builder(self):
        """CH-105: `slice-open` builds next, so it opens with `--build` and no take is needed."""
        self.assertEqual(self.run_tool("publish", "SL-2", "open", "--build")[0], 0)
        self.assertEqual((self.fm()["owner"], self.fm()["planned_by"]), ("Tess", "Tess"))
        code, out = self.run_tool("take", "SL-2")
        self.assertEqual(code, 0, out)
        self.assertIn("SL-2 is yours to build — nothing to take", out)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "docs(slice): SL-2 PR #12")

    def test_the_stage_moves_as_each_person_takes_the_slice(self):
        """CH-105: a lead plans, another builds, a third closes — each push is the claim, and every
        clone's backlog reads the stage from the branch's tip."""
        self.assertEqual(self.run_tool("publish", "SL-2", "open")[0], 0)
        ravi, asha = self.clone("Ravi"), self.clone("Asha")
        subprocess.run(["git", "-C", asha, "switch", "-q", "main"], check=True)

        def row(root):
            subprocess.run(["git", "-C", root, "fetch", "-q"], check=True)
            [(s, _, stage, who)] = spry.backlog(spry.Project(root))["progress"]
            return stage, who

        self.assertEqual(row(asha), ("needs a builder", "Tess"))
        self.assertIn("| needs a builder | Tess (planned) |", spry.backlog_block(spry.Project(asha), os.path.join(asha, "spry", "BACKLOG.md")))
        code, out = self.at(ravi, "take", "SL-2")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ pushed `sl-2-b` — SL-2 is Ravi's to build", out)
        self.assertEqual(row(asha), ("building", "Ravi"))
        code, out = self.at(self.root, "take", "SL-2")
        self.assertEqual(code, 1, "Tess's clone is behind; take reads the remote first and refuses")
        self.assertIn("SL-2 is being built by Ravi — taking it over is the person's call", out)
        self.assertEqual(self.fm()["owner"], "Ravi", "brought up to the remote, nothing written")
        subprocess.run(["git", "-C", asha, "switch", "-q", "sl-2-b"], check=True)
        code, out = self.at(asha, "take", "SL-2", "--for", "close")
        self.assertEqual(code, 0, "closing another's build is the handover, asked of nobody")
        subprocess.run(["git", "-C", self.root, "switch", "-q", "main"], check=True)
        self.assertEqual(row(self.root), ("closing", "Asha"))
        code, out = self.at(ravi, "take", "SL-2", "--for", "close")
        self.assertEqual(code, 1, "a closer already named holds the close")
        self.assertIn("SL-2 is being closed by Asha", out)
        code, out = self.at(ravi, "take", "SL-2", "--for", "close", "--force")
        self.assertEqual(code, 0, out)
        self.assertEqual(spry.Project(ravi).items["SL-2"].fm["closed_by"], "", "the builder closing needs no closed_by")
        self.assertEqual(subprocess.run(["git", "-C", ravi, "log", "-1", "--format=%s"], capture_output=True, text=True)
                         .stdout.strip(), "docs(slice): SL-2 closing taken over from Asha by Ravi")
        self.assertEqual(row(self.root), ("building", "Ravi"), "its own builder's close shows once the close notes are pushed")

    def test_a_builder_elsewhere_keeps_their_own_files_too(self):
        """CH-269/AC-2: `take` in a second clone writes down what was untracked there, once."""
        self.assertEqual(self.run_tool("publish", "SL-2", "open")[0], 0)
        ravi = self.clone("Ravi")
        with open(os.path.join(ravi, "mine.txt"), "w", encoding="utf-8") as handle:
            handle.write("mine\n")
        with unittest.mock.patch.object(spry, "reached_at", return_value=1 << 40):
            self.assertEqual(self.at(ravi, "take", "SL-2")[0], 0)
        self.assertEqual(spry.left_out(spry.Project(ravi)), ["mine.txt"])
        with open(os.path.join(ravi, "new.txt"), "w", encoding="utf-8") as handle:
            handle.write("the slice's\n")
        self.assertEqual(self.at(ravi, "take", "SL-2", "--owner", "Asha", "--force")[0], 0)
        self.assertEqual(spry.left_out(spry.Project(ravi)), ["mine.txt"], "a record once made is kept")
        os.remove(os.path.join(ravi, ".spry", "before.json"))
        with unittest.mock.patch.object(spry, "reached_at", return_value=1 << 40):
            self.assertIn("nothing to take", self.at(ravi, "take", "SL-2", "--owner", "Asha")[1])
        self.assertEqual(spry.left_out(spry.Project(ravi)), ["mine.txt", "new.txt"], "a stage already theirs is met too")

    def test_take_names_its_owner_when_git_names_no_member(self):
        """CH-116: a clone whose git identity matches no one in team.members takes with `--owner`."""
        self.assertEqual(self.run_tool("publish", "SL-2", "open")[0], 0)
        path = os.path.join(self.root, "spry", "spry.config.json")
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        config["team"] = {"members": [{"name": "Tess"}, {"name": "Ravi", "github": "ravi-dev"}]}
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle)
        self.git("commit", "-qam", "a team")
        self.git("push", "-q")
        stranger = self.clone("Ravi Kumar")
        with self.assertRaises(SystemExit) as caught:
            self.at(stranger, "take", "SL-2")
        self.assertIn("pass --owner <name>", str(caught.exception))
        code, out = self.at(stranger, "take", "SL-2", "--owner", "ravi")
        self.assertEqual(code, 0, out)
        self.assertEqual(spry.Project(stranger).items["SL-2"].fm["owner"], "Ravi")

    def test_take_needs_a_published_work_order(self):
        with self.assertRaises(SystemExit) as caught:
            self.run_tool("take", "SL-2")
        self.assertIn("no published work order — `/spry:slice-plan SL-2` first", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
