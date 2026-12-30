"""Tests of `next`, the conductor; `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403

WORK_ORDER = """## Work order

### Summary

- A fifth book is refused.

### Steps

#### Step 1 · Refuse a fifth book

Covers: AC-1

- `src/lend.ts` — `lend(member, book): Loan | AtLimit`

### Demo

- `npm test`

### Conflict check

- Checked 2026-10-01 against: S-1

### Choices taken

None.
"""
DESIGN = "\n### Design review\n\n- 0 Blocker, 0 Should — 0 asked\n"


class Next(Conducted):
    """`next` (§3 *One command conducts*): a slice's next action, checked and recorded when run again,
    with the bookkeeping `publish`, `take` and `step` did done on the way."""

    def test_a_slice_from_its_claim_to_its_merge(self):
        code, out = self.next("SL-2")
        self.assertEqual(code, 0, out)
        self.assertIn("SL-2 · claim it", out)
        self.assertIn("then: `spry.py next SL-2 --claim`", out)
        code, out = self.next("SL-2", "--claim")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ SL-2 claimed; branch `sl-2-b` — named", out)
        self.assertEqual(self.git("branch", "--show-current"), "sl-2-b")
        self.assertIn("SL-2 · write the work order", out)
        self.assertNotIn("! not written yet", out, "told once; checked when run again")
        code, out = self.next()
        self.assertIn("! not written yet: `### Summary` is empty", out, "no ID: the slice this branch claims")
        self.edit("## Work order\n\n### Plan\n\n\n### Conflict check\n\n- Checked 2026-10-01 against: S-1\n", WORK_ORDER)
        self.assertIn("SL-2 · the design review", self.next("SL-2")[1])
        self.edit("None.\n", "None.\n" + DESIGN)
        code, out = self.next("SL-2")
        self.assertIn("SL-2 · show the summary and the plan", out)
        self.assertFalse(self.calls, "nothing published before the person saw it")
        code, out = self.next("SL-2")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ draft PR #12 opened", out)
        self.assertIn("is Tess's to build", out, "the build taken on the way")
        self.assertIn("SL-2 · build step 1", out)
        self.assertIn("`src/lend.ts` — `lend(member, book): Loan | AtLimit`", out)
        self.assertNotIn("next: ", out, "the acts' own pointers to the old commands are left out")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "origin/sl-2-b"))
        with open(os.path.join(self.root, "src", "lend.ts"), "w", encoding="utf-8") as handle:
            handle.write("export const limit = 4\n")
        code, out = self.next("SL-2")
        self.assertEqual(code, 0, out)
        self.assertIn("committed step 1 of 1", out)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "SL-2 step 1: Refuse a fifth book")
        self.assertIn("SL-2 · write the close notes", out)
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("\n## Close summary\n\n### What changed\n\n- Nothing.\n")
        code, out = self.next("SL-2")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "docs(slice): SL-2 close notes")
        self.assertIn("SL-2 · the review", out)
        self.assertIn("one step · one reviewer reads the whole diff", out)
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("\n### Review\n\n- 0 Blocker, 0 Should — 0 fixed · 0 Nit\n")
        self.blocks = ["no falsify results — run `falsify run … --record` at close"]
        code, out = self.next("SL-2")
        self.assertIn("SL-2 · falsify", out)
        self.assertIn("! no falsify results", out)
        self.blocks = []
        code, out = self.next("SL-2")
        self.assertNotIn("commit first", out, "the review's line is a document: committed, never sent back")
        self.assertEqual(self.git("log", "-1", "--format=%s"), "docs(slice): SL-2 review and falsify")
        self.assertIn("SL-2 · the gate", out)
        self.green = True
        code, out = self.next("SL-2")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ PR #12 ready for review", out)
        self.assertIn("SL-2 · closed — the merge", out)
        self.assertNotIn("then:", out.split("SL-2 · closed")[1], "the session stops: nothing to run after")
        self.assertEqual(spry.Project(self.root).items["SL-2"].fm["state"], "closed")
        actions = [row["action"] for row in self.steps_logged()]
        for done in ("claim", "work order", "design review", "summary", "step", "close notes", "review", "falsify", "gate"):
            self.assertIn(done, actions, "each action the agent was given is logged once it is done")
        self.assertFalse(os.path.isfile(spry.next_record_path(spry.Project(self.root), "SL-2")), "nothing left to check")

    def opened(self, *more):
        """SL-2 claimed, its work order written and published: open, its build taken."""
        self.next("SL-2", "--claim")
        self.edit("## Work order\n\n### Plan\n\n\n### Conflict check\n\n- Checked 2026-10-01 against: S-1\n", WORK_ORDER + DESIGN)
        self.next("SL-2", *more)
        return self.next("SL-2")

    def build(self):
        with open(os.path.join(self.root, "src", "lend.ts"), "w", encoding="utf-8") as handle:
            handle.write("export const limit = 4\n")

    def test_a_file_there_before_the_claim_is_left_out_all_the_way(self):
        """CH-269/AC-2: from the claim to the documents committed after the review, `next` leaves it out and names it."""
        with open(os.path.join(self.root, "last_session"), "w", encoding="utf-8") as handle:
            handle.write("mine\n")
        named = "– left out, here before the slice (the checks ran with them there): last_session — git add takes one in"
        self.assertIn("SL-2 · build step 1", self.opened()[1])
        self.assertIn("SL-2 · build step 1", self.next("SL-2")[1], "no step to commit")
        self.build()
        self.assertIn(named, self.next("SL-2")[1])
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("\n## Close summary\n\n### What changed\n\n- Nothing.\n")
        self.assertIn("SL-2 · the review", self.next("SL-2")[1])
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("\n### Review\n\n- 0 Blocker, 0 Should — 0 fixed · 0 Nit\n")
        code, out = self.next("SL-2")
        self.assertEqual(self.git("log", "-1", "--format=%s"), "docs(slice): SL-2 review and falsify")
        self.assertIn(named, out)
        self.assertIn("SL-2 · the gate", out)
        self.assertNotIn("last_session", self.git("ls-tree", "-r", "--name-only", "HEAD"))

    def test_a_phase_never_does_another_s_work(self):
        code, out = self.next("SL-2", "--as", "slice-build")
        self.assertEqual(code, 1)
        self.assertIn("! SL-2 is still planned — `/spry:slice-plan SL-2` comes first", out)
        self.opened()
        code, out = self.next("SL-2", "--as", "slice-close")
        self.assertEqual(code, 1)
        self.assertIn("step 1 of 1 is not committed — `/spry:slice-build SL-2` first", out)
        code, out = self.next("SL-2", "--as", "slice-plan")
        self.assertIn("SL-2's work order is published — `/spry:slice-build SL-2` builds it", out)

    def test_a_build_keeps_its_phase_through_wrong_commits(self):
        self.opened()
        self.next("--as", "slice-build")
        self.build()
        self.git("add", "-A")
        self.git("commit", "-qm", "limit")
        code, out = self.next()
        self.assertIn("SL-2 · the steps' commits are wrong", out)
        self.git("reset", "-q", "--soft", "HEAD^")
        code, out = self.next()
        self.assertIn("committed step 1 of 1", out)
        self.assertIn("SL-2 · stop — every step is committed", out, "the build session never goes on to the close")
        self.assertNotIn("— next, ", out, "the step's own pointer to the old command is left out")

    def test_a_red_step_is_not_logged_done(self):
        self.opened()
        self.build()
        self.red = 1
        self.assertIn("not committed: the fast checks are red", self.next("SL-2")[1])
        self.assertIn("not committed", self.next("SL-2")[1])
        self.assertEqual([r["action"] for r in self.steps_logged()].count("step"), 0)
        self.red = 0
        self.next("SL-2")
        self.assertEqual([r["action"] for r in self.steps_logged()].count("step"), 1)

    def test_close_notes_committed_by_hand_are_published_once(self):
        self.opened()
        self.build()
        self.assertIn("write the close notes", self.next("SL-2")[1])
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("\n## Close summary\n\n### What changed\n\n- Nothing.\n")
        self.git("commit", "-qam", "docs: SL-2 close summary")
        self.assertIn("SL-2 · the review", self.next("SL-2")[1])
        self.assertIn("SL-2 · the review", self.next("SL-2", "--as", "slice-close")[1], "a new session too")
        self.assertEqual(sum(1 for c in self.calls if c[:2] == ("pr", "edit")), 1, "the body replaced once, at close")

    def test_claim_with_no_id_on_a_slice_s_branch_keeps_that_slice(self):
        self.next("--claim", "--as", "slice-plan")
        self.assertEqual(self.git("branch", "--show-current"), "sl-2-b")
        code, out = self.next("--claim", "--as", "slice-plan")
        self.assertIn("✓ SL-2 is claimed already", out)
        self.assertEqual(self.git("branch", "--show-current"), "sl-2-b")

    def test_a_claim_refused_for_another_reason_is_said(self):
        def refused(*_a, **_k):
            raise SystemExit("cannot make the claim commit: no network — nothing written")
        with unittest.mock.patch.object(spry, "claim", refused), self.assertRaises(SystemExit) as caught:
            self.next("--claim")
        self.assertIn("no network", str(caught.exception))

    def test_a_builder_git_cannot_name_is_asked_for(self):
        with unittest.mock.patch.object(spry, "next_me", lambda _p: ""):
            code, out = self.opened("--as", "slice-plan")
            code, out = self.next("SL-2")
        self.assertIn("SL-2 · who builds it", out)
        self.assertIn("`spry.py slice take SL-2 --owner <name>`", out)

    def test_each_skill_stops_at_its_phase(self):
        self.next("SL-2", "--claim")
        self.edit("## Work order\n\n### Plan\n\n\n### Conflict check\n\n- Checked 2026-10-01 against: S-1\n", WORK_ORDER + DESIGN)
        code, out = self.next("SL-2", "--as", "slice-plan")
        self.assertIn("## Procedure", out, "--as starts a session: the brief and its procedure first")
        self.assertIn("SL-2 · show the summary and the plan", out)
        code, out = self.next("SL-2")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ draft PR #12 opened", out)
        self.assertIn("SL-2 · stop — the work order is published", out)
        self.assertIn("[Run] /clear, then /spry:slice-build SL-2", out)
        self.assertNotIn("Tess's to build", out, "slice-plan names no builder")
        code, out = self.next("--as", "slice-build")
        self.assertIn("is Tess's to build", out)
        self.assertIn("SL-2 · build step 1", out)
        with open(os.path.join(self.root, "src", "lend.ts"), "w", encoding="utf-8") as handle:
            handle.write("export const limit = 4\n")
        code, out = self.next()
        self.assertIn("committed step 1 of 1", out)
        self.assertIn("SL-2 · stop — every step is committed", out)
        self.assertIn("/spry:slice-close SL-2", out)

    def test_an_open_past_the_context_limit_stops_once_the_work_order_is_out(self):
        self.assertEqual(self.next("SL-2", "--as", "slice-open", "--claim")[0], 0)
        with open(self.doc, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.doc, "w", encoding="utf-8") as handle:
            handle.write(text.split("## Work order")[0] + WORK_ORDER + DESIGN)
        self.assertIn("show the summary", self.next("SL-2")[1])
        config = os.path.join(self.root, "spry", "spry.config.json")
        with open(config, encoding="utf-8") as handle:
            conf = json.load(handle)
        with open(config, "w", encoding="utf-8") as handle:
            json.dump({**conf, "slices": {"stop_after_plan": True}}, handle)
        with unittest.mock.patch.object(spry, "session_context", return_value=200_000):
            code, out = self.next("SL-2")
        self.assertEqual(code, 0, out)
        self.assertIn("then `/spry:slice-build SL-2`", out.rstrip().splitlines()[-1], "nothing is printed after the stop")
        self.assertNotIn("step 1", out)

    def test_a_summary_shown_in_an_earlier_session_is_shown_again(self):
        """`--as` starts a session: what an earlier one was told holds nothing, so nothing is published
        before this session's person has seen the plan."""
        self.next("SL-2", "--claim")
        self.edit("## Work order\n\n### Plan\n\n\n### Conflict check\n\n- Checked 2026-10-01 against: S-1\n", WORK_ORDER + DESIGN)
        self.assertIn("show the summary", self.next("SL-2")[1])
        code, out = self.next("SL-2", "--as", "slice-open")
        self.assertIn("show the summary", out)
        self.assertFalse(self.calls)

    def test_claim_takes_the_first_ready_by_order_and_says_why(self):
        code, out = self.next("--claim")
        self.assertIn("✓ SL-2 claimed; branch `sl-2-b` — the first ready slice in plan order; nothing blocks it", out)
        self.git("switch", "-q", "main")
        self.git("branch", "-qD", "sl-2-b")
        with open(os.path.join(self.root, S, "SL-3-c.md"), encoding="utf-8") as handle:
            text = handle.read()
        with open(os.path.join(self.root, S, "SL-3-c.md"), "w", encoding="utf-8") as handle:
            handle.write(text.replace("state: planned\n", "state: planned\norder: 1\n"))
        self.git("commit", "-qam", "order")
        code, out = self.next("--claim")
        self.assertIn("✓ SL-3 claimed; branch `sl-3-c` — it is 1st in `order:`; nothing blocks it", out)

    def test_claim_passes_over_a_slice_claimed_first(self):
        real = spry.claim

        def raced(project, slice_id, *a, **k):   # another session claimed it between the backlog and the claim
            if slice_id == "SL-2":
                raise SystemExit("SL-2 is taken: someone claimed `sl-2-b` on origin first — nothing written")
            return real(project, slice_id, *a, **k)
        with unittest.mock.patch.object(spry, "claim", raced):
            code, out = self.next("--claim")
        self.assertEqual(code, 0, out)
        self.assertIn("– SL-2 was claimed first: SL-2 is taken", out)
        self.assertIn("✓ SL-3 claimed", out)
        self.assertEqual(self.git("branch", "--show-current"), "sl-3-c")

    def test_a_type_still_gives_its_next_free_id(self):
        code, out = self.next("slice")
        self.assertEqual((code, out.strip()), (0, "SL-4"))

    def test_run_is_gone_and_its_keys_warn(self):
        with open(os.path.join(self.root, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            handle.write(json.dumps({**CONFIG, "run": {"review": "b"}}))
        warned = [str(p) for p in spry.check(spry.Project(self.root)) if p.level == "warning"]
        self.assertTrue(any("`run` is gone with `spry.py run`" in w for w in warned), warned)
        self.assertNotIn("run", spry.COMMANDS)


class NextWithTheRealGate(Conducted):
    """`next` with nothing stood in for but GitHub and the merge check."""

    def files(self):
        config = {**CONFIG, "main_branch": "main", "checks": {"fast": [{"name": "lint", "run": "exit 1"}]}}
        config["tests"] = {**CONFIG["tests"], "affected": "exit 1"}
        return {**super().files(), "spry/spry.config.json": json.dumps(config)}

    def run_spry(self, *args):
        out = io.StringIO()
        with unittest.mock.patch.object(spry, "gh_run", self.gh), \
                unittest.mock.patch.object(spry, "merge_check", lambda *a, **k: []), contextlib.redirect_stdout(out):
            code = spry.main(["--root", self.root, *args])
        return code, out.getvalue()

    def next(self, *args):
        return self.run_spry("next", *args)

    def test_a_slice_of_documents_only_gets_past_the_gate(self):
        """B-2: its green gate is remembered with the last commit not pushed, so `next` makes the pull request ready."""
        self.next("SL-2", "--claim")
        order = WORK_ORDER.replace("`src/lend.ts` — `lend(member, book): Loan | AtLimit`", "`spry/knowledge/glossary.md` — a loan")
        self.edit("## Work order\n\n### Plan\n\n\n### Conflict check\n\n- Checked 2026-10-01 against: S-1\n", order + DESIGN)
        self.next("SL-2")
        self.assertIn("SL-2 · build step 1", self.next("SL-2")[1])
        with open(os.path.join(self.root, "spry", "knowledge", "glossary.md"), "a", encoding="utf-8") as handle:
            handle.write("| Loan | a book lent to a member | rental |\n")
        self.git("commit", "-qam", "SL-2 step 1: Refuse a fifth book\n\nStep: SL-2/1")   # documents are committed by hand
        self.assertIn("SL-2 · write the close notes", self.next("SL-2")[1])
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("\n## Close summary\n\n### What changed\n\n- Nothing.\n")
        self.assertIn("SL-2 · the review", self.next("SL-2")[1])
        with open(self.doc, "a", encoding="utf-8") as handle:
            handle.write("\n### Review\n\n- 0 Blocker, 0 Should — 0 fixed · 0 Nit\n")
        self.assertIn("SL-2 · the gate", self.next("SL-2")[1])
        self.assertNotEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "origin/sl-2-b"), "the last commit is not pushed")
        code, out = self.run_spry("gate")
        self.assertEqual(code, 0, out)
        code, out = self.next("SL-2")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ PR #12 ready for review", out)


if __name__ == "__main__":
    unittest.main()
