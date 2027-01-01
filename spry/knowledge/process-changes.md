---
title: Process changes
summary: Every change this project made to spry's process, and every spry update taken or skipped.
audience: 7
---
# Process changes

| Date | Change | Kind | Files | Why |
|---|---|---|---|---|
| 2026-12-30 | CH-268: the daily commit is by GitHub's own bot, and a pull request's check only reads | taken CH-268 | `spry/process/templates/ci-light.yml`, `spry/process/templates/ci-github.yml` | 0.154.2; `.github/workflows/spry.yml` had it with the release |
| 2026-12-30 | CH-269: files there before a slice stay out of it, and a merge finishes when another folder has the main branch | taken CH-269 | `spry/process/merging.md` | 0.154.3; nothing to adapt |
| 2026-12-30 | CH-270: a command is judged by what it runs, and a commit by the branch it lands on | taken CH-270 | `spry/tool/spry.py` | 0.154.4, tool only; nothing to adapt |
| 2026-12-30 | CH-271: the backlog page filters by owner and type | taken CH-271 | `spry/tool/spry.py` | 0.154.5, tool only; nothing to adapt |
| 2026-12-30 | CH-272: the status line shows the folder, branch, model and context used | taken CH-272 | `spry/process/setup.md`, `spry/tool/spry.py` | 0.154.6; nothing to adapt |
| 2026-12-31 | CH-273: a green gate on documents only is remembered | taken CH-273 | `spry/tool/spry.py` | 0.154.7, tool only; nothing to adapt |
| 2026-12-31 | CH-274: spry's guards and rules hold on Windows | taken CH-274 | `spry/tool/spry.py` | 0.154.8, tool only; nothing to adapt |
| 2026-12-31 | CH-275: a green forced gate on documents only counts | taken CH-275 | `spry/tool/spry.py` | 0.154.8, tool only; nothing to adapt |
| 2026-12-31 | CH-276: spry says whether to open a slice or plan it first | taken CH-276 | `spry/process/slicing.md`, `spry/tool/spry.py` | 0.154.9; nothing to adapt |
| 2026-12-31 | CH-277: the guards see merges and commits they missed | taken CH-277 | `spry/tool/spry.py` | 0.154.10, tool only; nothing to adapt |
| 2026-12-31 | CH-278: an absorbed bug is done with its task under a draft | taken CH-278 | `spry/tool/spry.py` | 0.154.10, tool only; nothing to adapt |
| 2027-01-01 | CH-279: the guards take an array that starts with the word case for a case statement | taken CH-279 | `spry/tool/spry.py` | 0.154.11, tool only; nothing to adapt |
| 2027-01-01 | CH-280: the guards read a broken line as Bash does, and a word that only looks like a case as a word | taken CH-280 | `spry/tool/spry.py` | 0.154.12, tool only; nothing to adapt |
| 2027-01-01 | CH-281: a new project starts with the lighter way of working | taken CH-281 | `spry/process/quick.md`, `spry/process/setup.md`, `spry/process/slicing.md`, `spry/process/templates/spry.config.json`, `spry/tool/spry.py` | 2.0.0; this project keeps its settings, nothing to adapt |
