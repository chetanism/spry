---
title: Audit ledger
summary: One row per finding an audit has ever raised — its status decides whether a later audit skips it.
audience: 6
---
# Audit ledger

<!-- guide: Written by /spry-audit:audit, one row a finding, never deleted. A row whose status is not `open` is skipped by later audits; a `rejected` one is raised again only when the code at its anchor changed since its date. -->

| ID | Kind | Claim | Anchor | Rule | Status | Date |
|---|---|---|---|---|---|---|

<!-- guide: ID: AU-n, the next number. Anchor: `path:line`. Status: open · filed <B-n or T-n> · accepted — <name> · rejected — <the refutation, in one line> · fixed. -->
