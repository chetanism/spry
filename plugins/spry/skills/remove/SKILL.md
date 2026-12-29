---
name: remove
description: Take spry out of a project: list what it put there, then delete it on a branch of its own, keeping the plan, the knowledge and what the project changed. Use to leave spry.
argument-hint: "[nothing]"
disable-model-invocation: true
---

# spry — remove

- **Plugin root:** two folders above this file's folder (`…/plugins/spry`). Run its `tool/spry.py`, never the project's copy,
  which this deletes. Replies: `<plugin root>/process/chat.md`.

**A trial** (`.spry-trial/`): `… --root . trial remove` lists its folder. One ask; on the yes, the same with `--yes`. With no
`spry/spry.config.json`, nothing else of spry is in the project, so stop there: no branch, no commit. With one, ask which they are leaving: the
old trial's folder, or spry itself, and then both.

1. **List.** `python3 <plugin root>/tool/spry.py --root . kit remove` changes nothing. Show it short: what goes, by folder, and which of it
   holds the project's words; what the
   project changed, each with what it is; what stays; how many files would break, by what they do; the GitHub check, if one is
   required. Offer the diff of a changed file. A document that mentions spry is a line in the list, never a reason to stop.
2. **Ask once:** *a.* remove it · *b.* remove it, and what you name from the changed files or the record · *c.* stop here.
   Recommend *a*. Say that the plan and the knowledge stay as plain documents, and that nothing reaches the main branch.
3. **On the yes:** the same command with `--yes`, and `--also <path>` for each one named. It makes `remove-spry` from the main branch,
   deletes there, and takes this clone's git hooks and status line out.
4. **Mend, on that branch:**
   - Each `!` line: a job or a script that only ran spry goes; one that did more keeps the rest; a test of spry's own files goes
     with them. A file that reads `spry/plan/` or `spry/knowledge/` is left alone: both are still there.
   - `AGENTS.md`: the lines about spry's process, commands and slices go; every rule and pointer of the project's own stays. An
     `AGENTS.md` from before spry is in git's history (`git log --diff-filter=AM -- AGENTS.md CLAUDE.md`): offer it.
   - `CLAUDE.md` keeps `@AGENTS.md` while that file is worth reading. `.gitignore` keeps `.spry/` while the folder is there.
5. **Prove it:** run the project's own checks and tests, by its own commands, without spry. Red because of this → mend it.
   Then `git grep -n "spry"` outside `spry/`: say what is left and why.
6. **Show the diff by file, and commit once** on their yes: `chore: remove spry`. Offer to push it and open the pull request. The merge
   is theirs; say first which required check to lift on GitHub. **To undo it:** before the commit, `git reset --hard` on `remove-spry`
   first, since a switch carries what is staged; then switch back and delete the branch. `spry.py hook git` and `statusline --install` put
   this clone's back.
