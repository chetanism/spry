---
name: audit
description: A security audit or a pre-launch go / no-go that reports and never fixes; each finding is put to a new agent and kept in a ledger.
disable-model-invocation: true
argument-hint: "<security | prelaunch> [scope: product | milestone ID | area | branch]"
---

# spry-audit — audit

- **Taken here?** `audit` not in `addons` in `spry/spry.config.json` → take the add-on first, on a yes:
  `python3 spry/tool/spry.py kit addon audit --from <this plugin>` — two folders above this file's
  folder — then commit. The tool says no `addon`: `/spry:update` first.
- **Procedure:** `spry/process/audits.md` → *Start*, *Security audit* or *Pre-launch review*,
  *Ledger*, *Finish*. Read `chat.md` beside it.
- **Templates:** `spry/process/templates/audit.md`; the ledger's, `spry/process/templates/audit-ledger.md`.
- **Kind and scope:** `$ARGUMENTS`; ask for what is missing.
- **Never fix in passing,** however small; **never deploy**, and never change production
  configuration. A finding becomes a bug or task the person approves.
- Run only commands that read: audits, greps, builds. Ask before anything that sends data out.
