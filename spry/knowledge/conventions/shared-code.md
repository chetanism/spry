---
title: Shared code conventions
summary: Where the tool and its tests keep the code their parts share.
applies_to: ["src/spry/**", "tests/**"]
audience: 8
---
# Shared code conventions

- Text helpers live in `src/spry/text.py`, the plan's model in `src/spry/model.py`, git and file helpers in
  `src/spry/head.py` — the modules share one namespace, so a second copy also clashes by name.
- What spry knows of one stack's tools lives in `src/spry/stacks/<name>/` — core names no stack.
- Test helpers and the sample project live in `tests/common.py` — a new test file starts from its classes.
