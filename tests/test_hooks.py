"""Tests of the agent hooks; `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403


class AgentHooks(Base):
    """Claude Code's hooks: each acts only when the config turns it on, and says what the checks would say later."""

    ON = {**CONFIG, "main_branch": "main", "hooks": list(spry.AGENT_HOOKS)}

    def setUp(self):
        self.t = self.tree(**{"spry__spry.config.json": json.dumps(self.ON)})
        self.run_git = git_repo(self.t.root)
        self.slice = os.path.join(self.t.root, S, "SL-1-a.md")
        self.story = os.path.join(self.t.root, S, "README.md")

    def hook(self, name, **payload):
        code, reply = spry.agent_hook(name, json.dumps({"cwd": self.t.root, **payload}))
        self.assertEqual(code, 0)
        return reply

    def edit(self, name, path, old, new, tool="Edit"):
        given = {"file_path": path, "old_string": old, "new_string": new}
        return self.hook(name, tool_name=tool, tool_input=given)

    def decision(self, reply):
        return (reply or {}).get("hookSpecificOutput", {}).get("permissionDecision")

    def test_off_unless_the_config_turns_it_on(self):
        self.t = self.tree()
        git_repo(self.t.root)
        self.assertIsNone(self.edit("link_fields", os.path.join(self.t.root, S, "SL-1-a.md"), "pr: 1", "pr: 7"))
        self.assertIsNone(spry.agent_hook("session", json.dumps({"cwd": tempfile.gettempdir()}))[1])

    def test_spry_hooks_off_turns_every_one_off(self):
        with unittest.mock.patch.dict(os.environ, {"SPRY_HOOKS": "off"}):
            self.assertIsNone(self.edit("link_fields", self.slice, "pr: 1", "pr: 7"))

    def test_link_fields_are_set_by_the_tool(self):
        reply = self.edit("link_fields", self.slice, "pr: 1", "pr: 7")
        self.assertEqual(self.decision(reply), "deny")
        self.assertIn("link SL-1 --pr 7", reply["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIsNone(self.edit("link_fields", self.slice, "### Plan", "### Plan\n\n- More."))
        self.assertIsNone(self.edit("link_fields", self.story, "owner: A", "owner: B"), "only a slice's fields")
        sed = {"command": f"sed -i '' 's/^pr: 1/pr: 7/' {S}/SL-1-a.md"}
        self.assertEqual(self.decision(self.hook("link_fields", tool_name="Bash", tool_input=sed)), "deny")
        grep = {"command": f"grep -n 'pr:' {S}/SL-1-a.md"}
        self.assertIsNone(self.hook("link_fields", tool_name="Bash", tool_input=grep))

    def test_a_cited_criterion_asks_the_person(self):
        reply = self.edit("cited_criteria", self.story, "| AC-1 | x | y | z |", "| AC-1 | x | y | w |")
        self.assertEqual(self.decision(reply), "ask")
        self.assertIn("S-1/AC-1 by src/a.test.ts", reply["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIsNone(self.edit("cited_criteria", self.story, "| AC-1 | x | y | z |",
                                    "| AC-1 | x | y | z |\n| AC-2 | a | b | c |"), "a new criterion no test cites")
        with open(os.path.join(self.t.root, "src", "a.test.ts"), "w", encoding="utf-8") as handle:
            handle.write('test("S-1/AC-10 another", () => {})\n')
        self.assertIsNone(self.edit("cited_criteria", self.story, "| AC-1 | x | y | z |", "| AC-1 | x | y | w |"),
                          "AC-10 is not AC-1")

    def test_check_edit_names_the_errors_in_that_file(self):
        doc = os.path.join(self.t.root, F, "README.md")
        with open(doc, encoding="utf-8") as handle:
            text = handle.read()
        with open(doc, "w", encoding="utf-8") as handle:
            handle.write(text + "\nA patron borrows. See [x](nowhere.md).\n")
        reply = self.hook("check_edit", tool_name="Edit", tool_input={"file_path": doc})
        self.assertEqual(reply["decision"], "block")
        self.assertIn("the glossary says `Member`", reply["reason"])
        self.assertIn("`nowhere.md` does not resolve", reply["reason"])
        self.assertIsNone(self.hook("check_edit", tool_name="Edit", tool_input={"file_path": self.story}))

    def test_merge_runs_merge_check_for_a_slices_pr(self):
        self.run_git("switch", "-qc", "sl-1-a")
        with open(self.slice, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.slice, "w", encoding="utf-8") as handle:
            handle.write(text.replace("state: closed", "state: open"))
        reply = self.hook("merge", tool_name="Bash", tool_input={"command": "gh pr merge 1 --squash --subject 'x y'"})
        self.assertEqual(self.decision(reply), "deny")
        self.assertIn("state is `open`", reply["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIsNone(self.hook("merge", tool_name="Bash", tool_input={"command": "gh pr merge 99 --squash"}),
                          "a pull request no slice names")
        self.assertIsNone(self.hook("merge", tool_name="Bash", tool_input={"command": "gh pr view 1"}))
        self.run_git("switch", "-qc", "elsewhere")
        self.assertIsNone(self.hook("merge", tool_name="Bash", tool_input={"command": "gh pr merge 1"}),
                          "this tree holds another branch's copy of the slice")

    def test_utf8_in_and_out_whatever_the_console(self):
        with open(self.slice, encoding="utf-8") as handle:
            edited = handle.read().replace("pr: 1", "pr: 7") + "\nLends — at the desk.\n"
        payload = {"cwd": self.t.root, "tool_name": "Write", "tool_input": {"file_path": self.slice, "content": edited}}
        tool = os.path.join(REPO, "plugins", "spry", "tool", "spry.py")
        done = subprocess.run([sys.executable, tool, "agent-hook", "link_fields"], capture_output=True,
                              input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                              env={**os.environ, "PYTHONIOENCODING": "cp1252"})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_merge_target(self):
        self.assertEqual(spry.merge_target("gh pr merge 12 --squash -t 'a b'"), "12")
        self.assertEqual(spry.merge_target("git fetch && gh pr merge --subject 9 --squash"), "")
        self.assertEqual(spry.merge_target("gh pr merge https://github.com/o/r/pull/34"), "34")
        self.assertEqual(spry.merge_target("gh pr merge sl-3-x"), "sl-3-x")
        self.assertIs(spry.merge_target("gh pr list"), False)
        body = 'gh pr merge 12 --squash --subject "feat: a; b" --body "Lends.\n\nSlice: SL-3 | x" --delete-branch'
        self.assertEqual(spry.merge_target(body), "12", "merging.md step 7, a body over several lines")
        self.assertEqual(spry.merge_target('gh pr merge 5 --body "$(spry merge-message SL-1 | tail -n +3)"'), "5")
        self.assertIs(spry.merge_target("gh pr merge 12 --repo other/repo"), False)

    def test_a_merge_is_seen_wherever_a_command_holds_it(self):
        """B-5: in parentheses, a substitution, a group, an `if`, after `!` and after `NAME=value`.
        B-8: after an array whose words look like a `case` (B-9/K-3). B-8/K-1, B-9/K-1: beside a real `case`, and in an arm of one.
        B-9: on a line broken with a backslash, after a list of words in `[[ … ]]` or a pattern, and after a file named `case`."""
        after = "; ls a; (case $x in (a) gh pr merge 5;; esac)"
        for command in ("(gh pr merge 5)", "o=$(gh pr merge 5)", 'echo "$(gh pr merge 5)"', "echo `gh pr merge 5`",
                        'echo "`gh pr merge 5`"', "{ gh pr merge 5; }", "if true; then gh pr merge 5; fi", "! gh pr merge 5",
                        "GH_TOKEN=x gh pr merge 5", 'T="$(cat t)" gh pr merge 5', "if ! GH_TOKEN=x gh pr merge 5; then ls; fi",
                        "(cd a && (gh pr merge 5 --squash))", "# it's time\ngh pr merge 5", "GH_REPO= gh pr merge 5",
                        "gh pr merge 3 --repo o/r; gh pr merge 5", "GH_REPO=o/r gh pr merge 3; gh pr merge 5",
                        "bash <<EOF\ngh pr merge 5\nEOF", "case $x in a) ls;; esac; gh pr merge 5",
                        "case $x in a) ls;; esac; (gh pr merge 5)", "case $x in a) (gh pr merge 5);; esac", "case $x in (a) gh pr merge 5;; esac",
                        "case $x in\n  a | b) ls ;;\n  @(c|d)) x=1 ;;&\n  *) ls\nesac\n(gh pr merge 5)", "case in in in) ls;; esac; (gh pr merge 5)",
                        "case a in a) case b in b) ls;; esac;; c) ls;; esac; (gh pr merge 5)", "(case $x in a) ls;; esac); (gh pr merge 5)",
                        "case a in esac; (gh pr merge 5)", "f() { case $1 in a) ls;; esac; }; (gh pr merge 5)",
                        "echo $((1<<2)); if a; then gh pr merge 5; fi", "((n <<= 2)); (gh pr merge 5)", "x=$(( (1<<n) << 3 )); (gh pr merge 5)",
                        "((cat <<X\nit's\nX\n) ); (gh pr merge 5)",
                        "x=(case do done); (gh pr merge 5)", "x=(a\n  case do done\n); (gh pr merge 5)", "x+=(case do done); (gh pr merge 5)",
                        "x[1]=(case do done); (gh pr merge 5)", "ls @(case|a|b); (gh pr merge 5)", "case $x in !(case|a|b)) ls;; esac; (gh pr merge 5)",
                        "case $x in a) y=(case do done);; esac; (gh pr merge 5)", "!(case a in a) gh pr merge 5;; esac)",
                        "if(case a in a) ls;; esac); then ls; fi; (gh pr merge 5)", "if\\\n(case a in a) gh pr merge 5;; esac); then ls; fi",
                        "x=(<(case a in a) gh pr merge 5;; esac))", "x=($(case a in a) gh pr merge 5;; esac))",
                        "case $x in(a) ls;; esac; gh pr merge 5", "case $x { a) ls;; }; gh pr merge 5", "diff <(ls) case; gh pr merge 5",
                        "case $y in(a) ls;; esac; gh pr merge 5 || case $? in 1) ls;; esac",
                        "[[ $a == b || case == b ]]; gh pr merge 5 | case $? in 1) ls;; esac",
                        "diff <(ls) case; cd spry; (gh pr merge 5 --squash)", "time -p !(case a in a) gh pr merge 5;; esac)",
                        "(case $x in(a) gh pr merge 5;; esac)", "(case $x in(a) ls;; esac); (gh pr merge 5)",
                        "([[ -e a && -p case ]] && gh pr merge 5)", "[[ -e a && -p case ]] && case $x in (a|b) gh pr merge 5;; esac",
                        "diff <(ls) case; cd spry; (gh pr merge 5)", "case a in(b) diff <(ls) case; ls a; (gh pr merge 5);; esac",
                        "(case\\\n $x in a) gh pr merge 5;; esac)", "[[ $x =~ ^(case|a|b)$ ]]; (gh pr merge 5)",
                        "rm -- !(case|a|b) !(case|c|d); (gh pr merge 5)", "(x=(a) case c d e); (gh pr merge 5)", "diff <(ls) case" + after,
                        "(x=() case c d e); (gh pr merge 5)", "(x+=() case c d e); (gh pr merge 5)", "x=() [[ a" + after,
                        "gh pr mer\\\nge 5", "gh pr \\\n merge \\\n 5", "(case $x in a) ls;\\\n; b) gh pr merge 5;; esac)",
                        "[[ ( case == b ) ]]; (gh pr merge 5)", "(if [[ a ]] then case $x in a) gh pr merge 5;; esac fi)",
                        "> case" + after, "ls &> case" + after, "ls >& case" + after, "ls >| case" + after, "ls &> [[" + after,
                        "[[ $x =~ ^((case|a)|b)$ ]]; (gh pr merge 5)", "[[ -e <(case $x in (a) gh pr merge 5;; esac) ]]",
                        "(case $x in [[) gh pr merge 5;; esac)", "(if (true) then case $x in a) gh pr merge 5;; esac; fi)",
                        "(for ((i=0;i<3;i++)) do case $x in a) gh pr merge 5;; esac; done)",
                        "(f!() { case $x in a) gh pr merge 5;; esac; }; f!)", "(ls 2>&1 | case $x in (a) gh pr merge 5;; esac)"):
            self.assertEqual(spry.merge_target(command), "5", command)
        for command in ("GH_REPO=o/r gh pr merge 5", "(gh pr merge 5 --repo o/r)"):
            self.assertIs(spry.merge_target(command), False, command)
        began = time.process_time()   # its own work: a busy machine's queue is not the reader's
        self.assertIs(spry.merge_target("(" * 20000 + "gh pr merge 5"), False)
        self.assertEqual(spry.merge_target("case x in " + "a) ls;; " * 10000 + "esac; (gh pr merge 5)"), "5")
        self.assertEqual(spry.merge_target("((1<<2)); " * 10000 + "(gh pr merge 5)"), "5")
        self.assertLess(time.process_time() - began, 3)

    def test_a_merge_a_command_only_mentions_goes_through(self):
        """B-5/K-1: written, searched for or in a comment, in both shells, also beside a shell that runs a file."""
        comment, heredoc = "ls # (gh pr merge 5)", "git commit -F - <<'EOF'\nThen (gh pr merge 5)\n(gh pr merge 5)\nEOF"
        here = "git commit -m @'\nThen\n(gh pr merge 5)\n'@"
        for tool, commands in (("Bash", (comment, heredoc, f"bash x.sh; {comment}", f"bash x.sh; {heredoc}")),
                               ("PowerShell", (comment, here, f"bash x.sh; {comment}", f"bash x.sh; {here}"))):
            for command in (*commands, "echo '(gh pr merge 5)'", 'grep "(gh pr merge 5)" f'):
                read = spry.hook_command({"tool_name": tool, "tool_input": {"command": command}})
                self.assertIs(spry.merge_target(read), False, f"{tool}: {command}")

    def test_a_merge_mentioned_beside_a_case_or_a_shift_goes_through(self):
        """B-5/K-1: what the reader follows, it blanks as anywhere else."""
        for command in ("case $x in a) echo '(gh pr merge 5)';; esac", "case $x in '(gh pr merge 5)') ls;; esac",
                        "echo $((1<<2)) # (gh pr merge 5)", "((cat <<X\n(gh pr merge 5)\nX\n) )"):
            self.assertIs(spry.merge_target(command), False, command)

    def test_a_commit_beside_a_case_or_a_shift_is_judged_where_it_lands(self):
        """B-5: the commit guard reads by the same reader; a `cd` in a `case` may not have run (B-8/K-2, B-9/K-2).
        B-8: a pattern, or what a `case` looks at, is no `cd` and no `done`. B-9: nor on a line broken with a backslash."""
        here, sub = self.t.root, os.path.join(self.t.root, "spry")
        for command, folders in (("case $x in a) git commit -m x;; esac", [here]), ("echo $((1<<2)); cd spry; git commit -m x", [sub]),
                                 ("case $x in a) cd spry;; esac; git commit -m x", [None]), ("case $x in cd) ls;; esac; git commit -m x", [here]),
                                 ("case $x in a|b) cd spry;; esac; git commit -m x", [None]),
                                 ("for i in 1 2; do git commit -m x; case $x in a|done|b) ls;; esac; cd spry; done", [None]),
                                 ("case $x in (cd | a) ls;; esac; git commit -m x", [here]), ("case $x in cd ) ls;; esac; git commit -m x", [here]),
                                 ('case $x in "cd"|a) ls;; esac; git commit -m x', [here]), ("case $x in a) ls;; cd|b) ls;; esac; git commit -m x", [here]),
                                 ("case cd in a) ls;; esac; git commit -m x", [here]), ("case cd\nin a) ls;; esac; git commit -m x", [here]),
                                 ("case $x in(a) ls;; esac; git commit -m x", [here]),
                                 ("diff <(ls) case; cd spry; (git commit -m x)", [None]),
                                 ("diff <(ls) case; cd spry; (git commit)", [None]), ("([[ -e a && -p case ]] && git commit -m x)", [here]),
                                 ("case $y in(a) ls;; esac; git commit -m x || case $? in 1) ls;; esac", [here]),
                                 ("case $y in(a) ls;; esac; cd spry || case $? in 1) exit;; esac; git commit -m x", [None]),
                                 ("case $x in cd\\\n|b) ls;; esac; git commit -m x", [here]), ("git \\\ncommit -m x", [here]),
                                 ("for i in 1 2; do git commit -m x; case $x in a|done\\\n|b) ls;; esac; cd spry; done", [None])):
            ran, read = spry.command_run(command)
            self.assertEqual((read, spry.commit_folders(ran, read, here)), (True, folders), command)

    def test_check_stop_once_for_each_state_of_the_documents(self):
        self.assertIsNone(self.hook("check_stop"), "nothing changed")
        doc = os.path.join(self.t.root, F, "README.md")
        with open(doc, "a", encoding="utf-8") as handle:
            handle.write("\nSee [x](nowhere.md).\n")
        reply = self.hook("check_stop")
        self.assertEqual(reply["decision"], "block")
        self.assertIn("nowhere.md", reply["reason"])
        self.assertIsNone(self.hook("check_stop", stop_hook_active=True), "it went back once already")
        self.assertIsNone(self.hook("check_stop"), "once for this state, not at every turn")
        with open(doc, "w", encoding="utf-8") as handle:
            handle.write(item("F-1") + "\nFixed.\n")
        self.assertIsNone(self.hook("check_stop"))
        with unittest.mock.patch.object(spry, "check", side_effect=AssertionError("ran again")):
            self.assertIsNone(self.hook("check_stop"), "the same state passed already")
        new = os.path.join(self.t.root, F, "S-9-new", "README.md")
        os.makedirs(os.path.dirname(new))
        with open(new, "w", encoding="utf-8") as handle:
            handle.write(story("S-9"))
        self.assertIsNone(self.hook("check_stop"))
        with open(new, "a", encoding="utf-8") as handle:
            handle.write("\nSee [x](nowhere.md).\n")
        self.assertEqual(self.hook("check_stop")["decision"], "block", "a file inside a new folder")

    def test_session_names_this_branchs_slice(self):
        self.run_git("switch", "-qc", "sl-1-a")
        os.makedirs(os.path.join(self.t.root, ".spry"), exist_ok=True)
        with open(os.path.join(self.t.root, ".spry", "tone"), "w", encoding="utf-8") as handle:
            handle.write("3\n")
        text = self.hook("session", source="startup")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("spry/spry.config.json", text)
        self.assertIn(f"This branch builds SL-1 Slice SL-1 — closed, owner A: {S}/SL-1-a.md", text)
        self.assertIn("tone to 3", text)
        self.assertIn("spry hooks on: session, link_fields", text)
        self.run_git("switch", "-qc", "custom-name")
        with open(self.slice, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.slice, "w", encoding="utf-8") as handle:
            handle.write(text.replace("pr: 1", "pr: 1\nbranch: custom-name"))
        self.assertIn("This branch builds SL-1", self.hook("session")["hookSpecificOutput"]["additionalContext"])

    def test_another_version_of_the_tool_runs_the_hook_itself(self):
        own = os.path.join(self.t.root, "spry", "tool", "spry.py")
        os.makedirs(os.path.dirname(own))
        with open(own, "w", encoding="utf-8") as handle:
            handle.write('VERSION = "0.33.0"\n')
        self.assertIsNone(self.edit("link_fields", self.slice, "pr: 1", "pr: 7"), "a copy from before hooks")
        with open(own, "w", encoding="utf-8") as handle:
            handle.write('import json, sys\nVERSION = "9.0.0"\nprint(json.dumps({"from": sys.argv[1:]}))\n')
        self.assertEqual(self.edit("link_fields", self.slice, "pr: 1", "pr: 7"), {"from": ["agent-hook", "link_fields"]})
        with open(own, "w", encoding="utf-8") as handle:
            handle.write(f'import json, sys\nVERSION = "{spry.VERSION}"\nPATCHES = 1\nprint(json.dumps({{"patched": 1}}))\n')
        self.assertEqual(self.edit("link_fields", self.slice, "pr: 1", "pr: 7"), {"patched": 1},
                         "the same version with local patches runs its own hooks")

    def test_a_project_not_updated_yet_keeps_the_hooks_its_object_turns_on(self):
        """CH-264: this tool reads no object of booleans, but the plugin's hooks reach projects before their update does."""
        own = os.path.join(self.t.root, "spry", "tool", "spry.py")
        os.makedirs(os.path.dirname(own))
        with open(os.path.join(self.t.root, "spry", "spry.config.json"), "w", encoding="utf-8") as handle:
            json.dump({**self.ON, "hooks": {"link_fields": True, "check_edit": False}}, handle)
        self.assertIsNone(self.edit("link_fields", self.slice, "pr: 1", "pr: 7"), "this version's own project: check says so")
        with open(own, "w", encoding="utf-8") as handle:
            handle.write('import json, sys\nVERSION = "0.153.0"\nprint(json.dumps({"from": sys.argv[1:]}))\n')
        self.assertEqual(self.edit("link_fields", self.slice, "pr: 1", "pr: 7"), {"from": ["agent-hook", "link_fields"]})
        self.assertIsNone(self.edit("check_edit", self.slice, "pr: 1", "pr: 7"), "off there")

    def test_a_long_check_runs_in_the_background(self):
        """CH-95, #91: a gate, a falsify run, a step's commit or `merge-ready` in the foreground is refused; fast ones and
        background ones go through, and so does a session `run` started, which has no one to come back to."""
        def bash(command, **more):
            return self.decision(self.hook("long_checks", tool_name="Bash", tool_input={"command": command, **more}))
        for command in ("python3 spry/tool/spry.py gate 2>&1 | tail -5", "python3 spry/tool/spry.py gate --failed",
                        "cd app && python3 spry/tool/spry.py --root .. falsify run SL-1",
                        "python3 spry/tool/spry.py step SL-1 --commit", "python3 spry/tool/spry.py merge-ready 12",
                        "git checkout x || git checkout y; python3 spry/tool/spry.py merge-ready 12 --wait"):
            self.assertEqual(bash(command), "deny", command)
        reason = self.hook("long_checks", tool_name="Bash", tool_input={"command": "python3 spry/tool/spry.py gate"})
        self.assertIn("run_in_background: true", reason["hookSpecificOutput"]["permissionDecisionReason"])
        for command in ("python3 spry/tool/spry.py gate --fast", "python3 spry/tool/spry.py step SL-1",
                        "python3 spry/tool/spry.py step SL-1 --ranges", "python3 spry/tool/spry.py falsify plan SL-1",
                        "python3 spry/tool/spry.py check", "python3 spry/tool/spry.py merge-readyness"):
            self.assertIsNone(bash(command), command)
        self.assertIsNone(bash("python3 spry/tool/spry.py gate", run_in_background=True))
        with unittest.mock.patch.dict(os.environ, {spry.RUN_ENV: "1"}):
            self.assertIsNone(bash("python3 spry/tool/spry.py gate"))

    GATE = "python3 spry/tool/spry.py gate --full"

    def long_checks(self, command):
        return self.decision(self.hook("long_checks", tool_name="Bash", tool_input={"command": command}))

    def test_a_check_a_command_runs_is_refused_wherever_it_stands(self):
        """B-1/K-1: after another command, nested in one, in an array, or in text a shell is given to run. B-9: on a broken line."""
        for command in (
                "GATE", "cd app && GATE", "git status; GATE", "git status\nGATE", "yes | GATE", "GATE | tail -5", "timeout 900 GATE",
                "cat > n.md <<'X'\nit's a note\nX\nGATE", "cat > n.md <<'X' && GATE\nit's a note\nX", "cat <<-X\n\ta\n\tX\nGATE",
                "cat <<A <<'B'\none\nA\ntwo\nB\nGATE", "cat <<< 'a b'\nGATE", "(cat <<X)\nit's\nX\nGATE",
                "out=$(GATE)", "out=`GATE`", "(GATE)", "if GATE; then echo ok; fi", "for i in 1 2; do GATE; done",
                'echo "the answer: $(GATE)"', 'echo "the answer: `GATE`"', 'echo "a b ${x:-$(GATE)}"', "cat <<X\nsaid: $(GATE)\nX",
                "cat <<X\nsaid: `GATE`\nX", "cat <<X\nit's $(GATE) and it's\nX",
                'echo "`echo \\"it\'s\\"; GATE; echo \\"it\'s\\"`"',
                "bash -c 'GATE'", "/bin/bash -c 'GATE'", "env bash -c 'GATE'", '"bash" -c "GATE"', "bash <<'X'\nGATE\nX",
                "cat <<'X' | bash\nGATE\nX", "echo 'GATE' | bash", "bash <<< 'GATE'", "eval 'GATE'", "cat > r <<'X'\nGATE\nX\n. ./r",
                "$SHELL -c 'GATE'", '"${SHELL}" -c "GATE"', "\\bash -c 'GATE'", "bash.exe -c 'GATE'", "tcsh -c 'GATE'", "ash -c 'GATE'",
                "'/c/Program Files/Git/bin/bash.exe' -c 'GATE'", '"C:\\Program Files\\Git\\bin\\bash.exe" -c "GATE"',
                "flock .lock -c 'GATE'", "alias g='GATE'\ng", "ls\n\n  . ./r 'GATE'",
                "if true; then . <(echo 'GATE'); fi", "git rebase -x 'GATE' main", "git -C . rebase main \\\n  --exec 'GATE'",
                "echo it\\'s; GATE; echo it\\'s", "echo $'it\\'s'; GATE; echo $'it\\'s'", "echo 'a\\'; GATE; echo 'a b'",
                "echo ${x#y}; GATE", "echo ${#x} a#b; GATE", "echo a \\# b; GATE", "case $x in a) GATE;; esac",
                'x=(GATE); "${x[@]}"', "case $x in(a|b) ls;; esac; GATE", "case $x in sh|a) bash -c 'GATE';; esac",
                "diff <(ls) case; cd spry; (GATE)", "case $y in(a) ls;; esac; GATE || case $? in 1) ls;; esac",
                'echo "it; GATE', "echo 'GATE", "cat <<X\nGATE", "echo $(GATE",
                self.GATE.replace(" gate", " \\\n gate")):
            command = command.replace("GATE", self.GATE)
            self.assertEqual(self.long_checks(command), "deny", command)

    def test_a_check_a_command_only_mentions_runs_at_once(self):
        """B-1: text that is written, searched for or printed is not run (F-2/R-4). B-8: also beside an array whose
        words look like a `case`, and in a `case` with a pattern that names a shell. B-9: a `--fast` on the next, joined line counts."""
        for command in (
                "cat > notes.md <<'X'\nThen run GATE\nX", "cat > check.sh <<'X'\nGATE\nX", "python3 - <<'X'\nprint('GATE')\nX",
                "cat > n.md <<\\X\nGATE\nX", 'cat > n.md <<"X"\nGATE\nX', "cat > n.md <<X\nit's GATE\nX", "cat <<-'X'\n\tGATE\n\tX\n",
                "cat <<X\nin \\`GATE\\` and \\$(GATE)\nX",
                "git commit -m \"$(cat <<'EOF'\ndocs: it's how GATE runs\nEOF\n)\"",
                "grep -rn 'GATE' docs", 'grep -rn "GATE" docs | head', "echo 'GATE'", "echo $'it\\'s GATE'", "git commit -m 'run GATE'",
                'git commit -m "run \\`GATE\\` first"', 'git commit -m "one\n\nGATE\n"', "ls # GATE", "# GATE\nls",
                'echo "$(date) GATE"', "x=(case do done); echo 'GATE'", "case $x in sh|a) echo 'x GATE';; esac",
                "python3 spry/tool/spry.py gate \\\n --fast"):
            command = command.replace("GATE", self.GATE)
            self.assertIsNone(self.long_checks(command), command)

    def test_a_long_file_a_command_writes_is_read_in_time(self):
        """B-1: past the hook's 10 seconds a command goes through unjudged, so its time must not grow with the square."""
        command = "cat > notes.md <<'X'\n" + "a line of notes\n" * 20000 + "X\n"
        started = time.monotonic()
        self.assertIsNone(self.long_checks(command))
        self.assertEqual(self.long_checks(command + self.GATE), "deny")
        self.assertLess(time.monotonic() - started, 5)

    def test_what_a_command_runs(self):
        """B-1: what is not run is blanked, its lines kept; a command that cannot be read comes back as it was."""
        for command, ran in (
                ("echo 'a b' \"c d\" 'e' \"f\"", "echo '…' '…' 'e' \"f\""),
                ("echo \"a $(ls 'b c') d\"", "echo \"…$(ls '…')…\""),
                ("echo `ls 'b c'`", "echo $(ls '…')"),
                ("cat <<'X' > f\na\nb\nX\nls", "cat <<'X' > f\n\n\n\nls"),
                ("cat <<X\na $(ls) b\nX", "cat <<X\n$(ls)\n"),
                ("cd 'a b' && git -C \"c d\" log 'e f'", "cd 'a b' && git -C \"c d\" log '…'"),
                ("ls # a\nls", "ls \nls"), ("./check.sh 'a b'", "./check.sh '…'"), ("", "")):
            self.assertEqual(spry.command_run(command), (ran, True), command)
        for command in ("echo 'a b", 'echo "a b', "echo `a b", "(ls 'a b'", "ls 'a b')", "cat <<X\na b", "echo ${x 'a b'",
                        "cat << ; ls 'a b'", "zsh -c 'a b'", "ls | xargs -I% echo 'a b'", "(" * 5000 + ")" * 5000):
            self.assertEqual(spry.command_run(command), (command, False), command[:40])

    def test_next_goes_to_the_background_only_with_code_to_commit(self):
        """CH-269/AC-5: `next` runs at once on the main branch, and on a slice's with nothing of its own to commit."""
        def said(**more):
            return self.decision(self.hook("long_checks", tool_name="Bash",
                                           tool_input={"command": "python3 spry/tool/spry.py next SL-1", **more}))

        def write(name):
            with open(os.path.join(self.t.root, name), "w", encoding="utf-8") as handle:
                handle.write("x\n")
        with open(os.path.join(self.t.root, ".git", "info", "exclude"), "a", encoding="utf-8") as handle:
            handle.write(".spry/\n")
        write("last_session.ts")
        self.assertIsNone(said(), "the main branch: it claims, and commits nothing")
        self.run_git("switch", "-qc", "something-else")
        self.assertIsNone(said(), "no slice's branch")
        self.run_git("switch", "-qc", "sl-1-a")
        with unittest.mock.patch.object(spry, "reached_at", return_value=0):
            self.assertEqual(said(), "deny", "code in the tree: it commits the step")
        self.assertIsNone(said(run_in_background=True))
        spry.before_record(self.t.project(), "sl-1-a")
        self.assertIsNone(said(), "there before the claim: not the slice's")
        write("new.ts")
        self.assertEqual(said(), "deny")

    def test_a_fast_gate_goes_to_the_background_when_it_would_wait_for_the_lock(self):
        """CH-179, #91: `gate --fast` runs in the foreground while a slot it may take is free and wanted by no
        run ahead of it; when it would wait — and could pass the 10-minute limit — it is refused. A fast
        gate never timed green may take only the first slot, as the lock would give it."""
        config = os.path.join(self.t.root, "spry", "spry.config.json")

        def configure(**checks):
            with open(config, "w", encoding="utf-8") as handle:
                json.dump({**self.ON, "checks": {"lock": {"slots": 2, "long": 15}, **checks}}, handle)

        configure()
        fast = {"command": "python3 spry/tool/spry.py gate --fast 2>&1 | tail -3"}
        decide = lambda **more: self.decision(self.hook("long_checks", tool_name="Bash", tool_input={**fast, **more}))  # noqa: E731
        folder = os.path.join(self.t.root, ".spry", "runs")
        os.makedirs(folder)

        def run(name, **row):
            now = time.time()
            with open(os.path.join(folder, f"{name}.json"), "w", encoding="utf-8") as handle:
                json.dump({"pid": os.getpid(), "what": "gate", "branch": "sl-7-x", "started": now, "at": now, **row}, handle)

        run("1", what="falsify run", slot=1)
        self.assertIsNone(decide(), "the second slot is free")
        run("2", slot=2)
        reply = self.hook("long_checks", tool_name="Bash", tool_input=fast)
        self.assertEqual(self.decision(reply), "deny")
        self.assertIn("would wait for the check lock, held by falsify run SL-7; gate SL-7",
                      reply["hookSpecificOutput"]["permissionDecisionReason"])
        os.remove(os.path.join(folder, "2.json"))
        run("3", waiting="falsify run in /x", waiting_since=time.time(), may_take=2)
        self.assertEqual(decide(), "deny", "a short run in line takes the free slot first")
        run("3", waiting="falsify run in /x", waiting_since=time.time(), may_take=1)
        self.assertIsNone(decide(), "a long run in line waits for the first slot: the second is the fast gate's")
        run("3", waiting="falsify run in /x", waiting_since=time.time() - 60, at=time.time() - 60, may_take=2)
        self.assertIsNone(decide(), "a waiter that stopped polling holds back nothing")
        configure(fast=[{"name": "lint", "run": "true"}])
        self.assertEqual(decide(), "deny", "lint never timed green: the fast gate may take only the held first slot")
        self.assertIsNone(decide(run_in_background=True))
        os.remove(os.path.join(folder, "3.json"))
        run("1", what="falsify run", slot=1, lock="/another.lock")
        self.assertIsNone(decide(), "CH-236: a run under another lock holds nothing of this project's")
        run("1", what="falsify run", slot=1, lock=os.path.realpath(spry.lock_path(self.t.project())))
        self.assertEqual(decide(), "deny", "the same lock, named")
        with open(config, "w", encoding="utf-8") as handle:
            json.dump({**self.ON, "checks": {"lock": False}}, handle)
        self.assertIsNone(decide(), "no lock, no wait")

    def test_hooks_file_names_only_hooks_the_tool_has(self):
        with open(os.path.join(REPO, "plugins", "spry", "hooks", "hooks.json"), encoding="utf-8") as handle:
            text = handle.read()
        named = set(re.findall(r"agent-hook (\w+)", text))
        self.assertEqual(named, set(spry.AGENT_HOOKS))
        groups = {g["matcher"]: g["hooks"] for g in json.loads(text)["hooks"]["PreToolUse"]}

        def rules(tool):
            return {h["if"]: (h["command"].split()[-1], h["timeout"]) for h in groups[tool]}
        bash = {"Bash(gh pr merge *)": ("merge", 120), "Bash(git commit *)": ("step_commit", 20),
                "Bash(git -C *)": ("step_commit", 20), "Bash(python3 *)": ("long_checks", 10),
                "Bash(python *)": ("long_checks", 10), "Bash(py *)": ("long_checks", 10),
                "Bash(sed *)": ("link_fields", 10), "Bash(perl *)": ("link_fields", 10)}
        self.assertEqual(rules("Bash"), bash, "B-4/K-3, B-1: matched by a command's first words")
        self.assertEqual(rules("PowerShell"), {rule.replace("Bash(", "PowerShell("): does for rule, does in bash.items()
                                               if does[0] != "link_fields"}, "B-4: each hook has its Bash twin's")
        with open(os.path.join(REPO, "plugins", "spry", "process", "templates", "spry.config.json"), encoding="utf-8") as handle:
            self.assertEqual(set(json.load(handle)["hooks"]), set(spry.AGENT_HOOKS))

    def powershell(self, name, command, **more):
        return self.decision(self.hook(name, tool_name="PowerShell", tool_input={"command": command, **more}))

    def test_a_merge_in_powershell_is_looked_at_as_in_bash(self):
        """B-4 and B-5: the merge guard reads PowerShell's own ways to chain, join lines, assign, quote and nest.
        B-6/K-1: a merge assigned to a typed variable, to several, or to an index is one of them."""
        self.run_git("switch", "-qc", "sl-1-a")
        with open(self.slice, encoding="utf-8") as handle:
            text = handle.read()
        with open(self.slice, "w", encoding="utf-8") as handle:
            handle.write(text.replace("state: closed", "state: open"))
        for command in ("gh pr merge 1 --squash", "git push; if ($?) { gh pr merge 1 }", "$o = gh pr merge 1",
                        "[string]$o = gh pr merge 1", "$a, $b = gh pr merge 1", "$x.y = gh pr merge 1", "$a[0] = gh pr merge 1",
                        "$a[$i] = gh pr merge 1",
                        "gh pr merge `\n  1 --squash", "gh pr merge `\r\n  1", "& gh pr merge 1",
                        "gh pr merge 1 --body @'\nit's \"done\"\n'@", "# it's time\ngh pr merge 1",
                        "cd C:\\work\\app; gh pr merge 1", "(gh pr merge 1)", "$o = (gh pr merge 1)",
                        "echo \"$(gh pr merge 1)\""):
            self.assertEqual(self.powershell("merge", command), "deny", command)
        for command in ("gh pr view 1", "git commit -m @'\nThen gh pr merge 1\n'@", "echo 'gh pr merge 1'",
                        "<# it's\ngh pr merge 1 #> ls"):
            self.assertIsNone(self.powershell("merge", command), command)

    def test_a_long_check_in_powershell_is_looked_at_as_in_bash(self):
        """B-4: a gate PowerShell runs is refused in the foreground; one it only mentions is not."""
        for command in ("GATE", "python3 spry\\tool\\spry.py gate", "py spry\\tool\\spry.py gate --full", "git push; if ($?) { GATE }",
                        "$o = GATE", "$env:X = 'a b'; GATE", "python3 spry/tool/spry.py `\n gate", "echo \"a b $(GATE)\"",
                        "echo @\"\nit's $(GATE)\n\"@", "echo 'it''s'; GATE", "echo \"a \"\"b\"; GATE", "echo ${a b}; GATE",
                        "echo 'C:\\a b\\'; GATE", "echo \"it; GATE"):
            command = command.replace("GATE", self.GATE)
            self.assertEqual(self.powershell("long_checks", command), "deny", command)
        for command in ("echo 'run GATE'", "git commit -m @'\nit's how GATE runs\n'@", "echo @\"\nsay \"GATE\"\n\"@", "ls # GATE",
                        "echo \"say \"\"GATE\"\" now\"", "echo \"in `$(GATE)\"", "<# GATE #> ls",
                        "python3 spry\\tool\\spry.py gate --fast"):
            command = command.replace("GATE", self.GATE)
            self.assertIsNone(self.powershell("long_checks", command), command)
        self.assertIsNone(self.powershell("long_checks", self.GATE, run_in_background=True))

    def test_a_commit_in_powershell_is_looked_at_as_in_bash(self):
        """B-4: judged by the folder `Set-Location` or `-C` leads to, or here when that cannot be told."""
        other = tempfile.mkdtemp()
        self.addCleanup(rmtree, other)
        with open(os.path.join(other, "a.txt"), "w", encoding="utf-8") as handle:
            handle.write("a\n")
        git_repo(other)
        refused = {"hookSpecificOutput": {"permissionDecision": "deny"}}
        judged = []
        with unittest.mock.patch.object(spry, "step_commit_refused", lambda at, more: judged.append(at.root) or refused):
            for command in ("git commit -m x", "git -C C:\\work\\app commit -m x", "git `\n commit -m x",
                            "git add a; if ($?) { git commit -m 'a b' }", "$o = git commit -m x",
                            f"$env:GIT_DIR = '{other}'; git commit -m x", f"cd '{other}'; cd '{self.t.root}'; git commit -m x"):
                self.assertEqual(self.powershell("step_commit", command), "deny", command)
            for move in ("Set-Location", "set-location -Path", "Set-Location -LiteralPath", "sl", "cd", "CD"):
                self.assertIsNone(self.powershell("step_commit", f"{move} '{other}'; git commit -m x"), move)
            self.assertEqual(self.powershell("step_commit", f"Push-Location '{other}'; git commit -m x"), "deny",
                             "as `pushd`: the folder is not told")
            for block in ("If ($a) { MOVE }", "try { ls } catch { MOVE }", "Start-Job { MOVE; ls }", "1..0 | % { MOVE }",
                          "switch (1) { 2 { MOVE } }", "$s = { MOVE }"):
                command = block.replace("MOVE", f"cd '{other}'") + "; git commit -m x"
                self.assertEqual(self.powershell("step_commit", command), "deny", f"{command}: the block may not run")
            self.assertIsNone(self.powershell("step_commit", f"cd '{other}'; if ($?) {{ git commit -m x }}"))
            self.assertIsNone(self.powershell("step_commit", "echo 'git commit'"))
        self.assertEqual({os.path.realpath(root) for root in judged}, {os.path.realpath(self.t.root)})

    def test_a_commit_in_a_powershell_assignment_is_judged_where_it_lands(self):
        """B-6: inside an index it is seen; `GIT_DIR` set beside another name says it may land here."""
        other = tempfile.mkdtemp()
        self.addCleanup(rmtree, other)
        with open(os.path.join(other, "a.txt"), "w", encoding="utf-8") as handle:
            handle.write("a\n")
        git_repo(other)
        refused = {"hookSpecificOutput": {"permissionDecision": "deny"}}
        with unittest.mock.patch.object(spry, "step_commit_refused", lambda at, more: refused):
            for command in ("$a[$(git commit -m x)] = 1", "$a[(git commit -m x)] = 1", "$a[0], $b[(git commit -m x)] = 1, 2",
                            f"cd '{other}'; $a, $env:GIT_DIR = 1, 'p/.git'; git commit -m x",
                            f"cd '{other}'; $env:X, $env:GIT_DIR = 1, 'p/.git'; git commit -m x",
                            f"cd '{other}'; ${{env:GIT_DIR}} = 'p/.git'; git commit -m x"):
                self.assertEqual(self.powershell("step_commit", command), "deny", command)
            for command in ("$a[$env:GIT_DIR] = 1", "$a[0] = 1", "${a b} = 1"):
                self.assertIsNone(self.powershell("step_commit", f"cd '{other}'; {command}; git commit -m x"), command)

    def test_a_call_with_no_command_goes_through(self):
        """B-4: nothing to judge, in either shell."""
        for tool in ("PowerShell", "Bash"):
            for name in ("merge", "long_checks", "step_commit"):
                for given in ({}, {"command": None}, {"command": 7}, {"command": ""}):
                    self.assertIsNone(self.hook(name, tool_name=tool, tool_input=given), f"{tool} {name} {given}")

    def test_what_powershell_text_becomes(self):
        """B-4: PowerShell in a POSIX shell's words; Bash's text is never touched."""
        for command, reads in (
                ("cd C:\\a; ls", "cd C:/a; ls"), ("Push-Location x\nPop-Location", "pushd x\npopd"), ("a `\n b", "a   b"),
                ("a `; b", "a \\; b"), ("{a}", ";{;a;"), ("$x += a", "a"), ("$a[(b)] = c", "(b); c"), ("$a, $Env:X = c", "X; c"), ("$x -eq a", "$x -eq a"),
                ("a 'b''c'", "a 'b\"c'"), ("a \"b`\"c\"", "a \"b\\\"c\""), ("a @'\nit's\n'@ b", "a '\nit\"s' b"),
                ("a \u2018b c\u2019", "a 'b c'"), ("a 'b", "a 'b"), ("a\\b (", "a/b (")):
            payload = {"tool_name": "PowerShell", "tool_input": {"command": command}}
            self.assertEqual(spry.hook_command(payload), reads, command)
            self.assertEqual(spry.hook_command({**payload, "tool_name": "Bash"}), command)
        for odd in ("${", "$a[(", "$a[(1)],", "$a[;", ";$a[", ";[a", "$a, "):   # each opens what never closes: read once, not once for each
            began = time.monotonic()
            spry.hook_command({"tool_name": "PowerShell", "tool_input": {"command": odd * 20000}})
            self.assertLess(time.monotonic() - began, 3, odd)
        deep = "(" * 5000 + ")" * 5000
        self.assertEqual(spry.hook_command({"tool_name": "PowerShell", "tool_input": {"command": deep}}), deep)

    def starts(self):
        with open(os.path.join(REPO, "plugins", "spry", "hooks", "hooks.json"), encoding="utf-8") as handle:
            return [h for groups in json.load(handle)["hooks"].values() for g in groups for h in g["hooks"]]

    @unittest.skipIf(os.name == "nt", "stands in for Windows' programs with shell scripts")
    def test_a_hook_starts_with_a_python_that_works(self):
        """B-4 and B-4/K-2: the Store's `python3` is passed over for `py`, then `python`; with none, nothing is blocked."""
        top = tempfile.mkdtemp()
        self.addCleanup(rmtree, top)

        def program(folder, name, body):
            path = os.path.join(top, folder, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("#!/bin/sh\n" + body + "\n")
            os.chmod(path, 0o755)
        program("WindowsApps", "python3", "exit 49")
        program("good", "python3", "echo python3 $2 $3")
        program("launcher", "py", "echo py $2 $3")
        program("plain", "python", "echo python $2 $3")
        os.makedirs(os.path.join(top, "empty"))
        for hook in self.starts():
            name = hook["command"].split()[-1]
            self.assertEqual(hook["onFailure"], "continue", name)
            for folders, found in ((("WindowsApps", "launcher", "plain"), "py"), (("WindowsApps", "plain"), "python"),
                                   (("plain",), "python"), (("good", "launcher", "plain"), "python3"),
                                   (("WindowsApps",), None), (("empty",), None)):
                done = subprocess.run(["/bin/sh", "-c", hook["command"]], capture_output=True, text=True,
                                      env={"PATH": os.pathsep.join(os.path.join(top, f) for f in folders),
                                           "CLAUDE_PLUGIN_ROOT": "/a b"})
                if found:
                    self.assertEqual(done.stdout, f"{found} agent-hook {name}\n", folders)
                else:
                    self.assertNotIn(done.returncode, (0, 2), folders)

    def test_windows_without_git_bash_is_told_that_no_hook_runs(self):
        """B-4: `status` and `next` say it on stderr; with a Git Bash, no hook on, or off Windows, nothing is said."""
        top = tempfile.mkdtemp()
        self.addCleanup(rmtree, top)

        def file(*parts):
            path = os.path.join(top, *parts)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "w", encoding="utf-8").close()
            return path
        which = {}
        for patcher in (unittest.mock.patch.object(spry, "WINDOWS", True),
                        unittest.mock.patch.object(spry.shutil, "which", lambda name, **_: which.get(name)),
                        unittest.mock.patch.dict(os.environ, {"CLAUDE_CODE_GIT_BASH_PATH": "", "SPRY_HOOKS": "",
                                                              "ProgramFiles": os.path.join(top, "Program Files")})):
            patcher.start()
            self.addCleanup(patcher.stop)
        project = self.t.project()
        self.assertIn("install it", spry.hooks_silent(project))
        for run in (spry.cmd_status, spry.cmd_next):
            with unittest.mock.patch.multiple(spry, status=lambda *a: "", upkeep_line=lambda *a: "", conduct=lambda *a: 0), \
                    contextlib.redirect_stderr(io.StringIO()) as err, contextlib.redirect_stdout(io.StringIO()) as out:
                run(project, unittest.mock.Mock(daily=False, id=None, slice=None))
            self.assertIn("Git for Windows", err.getvalue())
            self.assertNotIn("Git for Windows", out.getvalue())
        which["bash"] = file("Windows", "System32", "bash.exe")
        self.assertIn("install it", spry.hooks_silent(project), "WSL's runs no hook")
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_CODE_GIT_BASH_PATH": os.path.join(top, "nope.exe")}):
            self.assertIn("install it", spry.hooks_silent(project), "it names no file")
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_CODE_GIT_BASH_PATH": file("mine", "bash.exe")}):
            self.assertEqual(spry.hooks_silent(project), "")
        with unittest.mock.patch.dict(os.environ, {"SPRY_HOOKS": "off"}):
            self.assertEqual(spry.hooks_silent(project), "")
        with unittest.mock.patch.object(project, "config", {**project.config, "hooks": []}):
            self.assertEqual(spry.hooks_silent(project), "")
        with unittest.mock.patch.object(spry, "WINDOWS", False):
            self.assertEqual(spry.hooks_silent(project), "")
        file("Git", "bin", "bash.exe")
        which["git"] = file("Git", "mingw64", "bin", "git.exe")
        self.assertEqual(spry.hooks_silent(project), "")


if __name__ == "__main__":
    unittest.main()
