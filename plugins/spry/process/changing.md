---
title: Changing the process
summary: How this project changes spry's process for itself — every file the change touches, in one change, recorded so updates keep it.
audience: 7
---
# Changing the process

Run by `process-change`. Tone: audience 7. The process is the project's to change; this makes the
change complete, and its overlays keep it through `/spry:update`.

1. **Say the change in one sentence**, and the problem it answers. Ask if either is unclear.
2. **Find every file it touches:** `spry/process/*.md`, `spry/process/templates/*`,
   `spry/spry.config.json`, `AGENTS.md`, the CI workflow, and the skills when the project has its
   own copies. Search for the words the change alters (`grep -rn`), not only the obvious file.
3. **A change the tool needs:** `/spry:contribute` it. Until it ships, edit `spry/tool/spry.py` and save
   it: `spry.py kit patch save <name> --why "…"`. Updates merge it back; `check` fails an edit left unsaved.
4. **Show the list**: one line per file and what changes in it; documents already written to an older
   template change only if the person asks. Apply only on a yes.
5. **Apply all of it** in one change. A Markdown file spry ships (`spry/process/`, its templates) is
   never edited in place: `spry.py kit overlay new <file> "<section>"` (`--after` to add) starts an overlay
   in `spry/process/local/<file>`: write the change there, then `spry.py kit overlay apply`. Edit any other
   template, then `spry.py kit overlay capture <file>` keeps it as the project's own.
6. **Record** a row in `spry/knowledge/process-changes.md`: date, change, kind `local`, files, why.
7. `spry.py check`; commit `chore(process): <the change>` — through a pull request with a team.
8. **Offer `/spry:contribute`** in one line when the change would help other projects too.
