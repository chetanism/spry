---
title: Done
summary: Every finished story, task and bug, newest first, with the day its last slice closed.
audience: 3
---
# Done

What is finished, newest first: every story, task and bug whose slices are all closed — and, for a
story, whose criteria are all proven. *Closed* is the day its last slice closed; `—` means a slice
has no `closed:` date. CI on the main branch writes the block below with `spry plan index`; on any
branch, `python3 spry/tool/spry.py plan backlog --section done` prints it. What is still to do is on [Backlog](BACKLOG.md).

<!-- spry:done -->
_Nothing done yet._
<!-- /spry:done -->
