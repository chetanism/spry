---
id: B-4
title: On Windows, spry's guards and rules can be missing without a word
state: ready
owner: chetanism
audience: 4
severity: major
breaks: []
introduced_by:
blocked_by: []
related: [B-3]
issues: [213]
---
# B-4 · On Windows, spry's guards and rules can be missing without a word

## What happens

On Windows, and nowhere else:

1. **PowerShell passes the guards.** Claude Code has a PowerShell tool there, beside Bash. spry looks only at commands run in Bash, so a
   merge, a commit or a long check run in PowerShell is not looked at.
2. **The guards can all be off.** On a computer where `python3` is only the shortcut to Microsoft's Store, or where Git for Windows is not
   installed, spry's hooks fail each time they start. Nothing is blocked, and spry does not say it.
3. **`/spry:build` can start a session without its rules.** Where `claude` was installed with npm, only the first line of the rules may
   arrive. "Never deploy", "never spend money" and "never merge" are in the lines after it.
4. **A stopped heavy command may run on.** `spry.py heavy` says a stop reaches all it started. On Windows a stop from outside the console
   does not, and the command runs on without its place in line.
5. **Titles from GitHub can be garbled.** The memory check reads them in the wrong encoding, or cannot read them.
6. **A command can fail when two run at once.** spry replaces a file that another spry command is reading, and Windows refuses it.

## What should happen

- The guards on a merge, a commit and a long check look at a command the same way, in Bash or in PowerShell.
- The hooks start with whichever Python works. Where Git for Windows is missing, spry says that they do not run, and to install it.
- Every session `/spry:build` starts gets all of its rules, however `claude` was installed. Where it cannot, the build does not start.
- `spry.py heavy` says what a stop does on Windows. A stop that comes while the command starts ends all it started.
- Titles from GitHub read as they were written.
- A file another command is reading is tried again for a moment, before spry gives up.

## What must keep working

- K-1 · On macOS and Linux, a stop still reaches every process `spry.py heavy` started.
- K-2 · A hook that fails never blocks what the person or the agent was doing.
- K-3 · In Bash, each guard refuses and lets through what it does today.

## Steps to reproduce

On Windows, by the numbers above:

1. In a project with spry, have Claude run `gh pr merge` with the PowerShell tool. The merge guard says nothing.
2. Turn on the Store's `python3` shortcut, with Python installed from python.org, and start a session. It opens without spry's own lines.
3. With `claude` installed by npm, start `/spry:build`, and look at the rules its first session was given.
4. Run `spry.py heavy -- <a long command>`, and end spry from the Task Manager. The command runs on.
5. Run the memory check on a memory that names a pull request with an accent or a dash in its title.
6. Run `spry.py worktree list` again and again while a gate runs in a claimed worktree.

## Where

spry 0.154.7 and earlier, on Windows.

## Impact

Anyone who uses spry on Windows. 1 to 3 matter most: a guard the person counts on is not there. 4 to 6 are small, and 6 is rare.

## Notes

- Found by reading the code and Claude Code's documentation. None was seen to fail: no Windows computer was at hand.
- 1 rests on Claude Code's documentation. 2 and 3 rest on how Windows behaves; for 3, the fix's own test shows it on Windows in CI.

## Conflict check

- Checked 2026-12-31 against: F-2, CH-269, CH-276, B-1, B-2, B-3, glossary, security, constraints, decisions

## Slices

<!-- spry:children -->
_No slices yet._
<!-- /spry:children -->
