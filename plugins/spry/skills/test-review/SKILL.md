---
name: test-review
description: Find tests that can be merged into fewer, or that retest what a lower layer proves, with nothing they notice lost; each becomes a task proved by `tidy-merge`. Report only. Use when the suite feels too big or slow.
disable-model-invocation: true
argument-hint: "[package, folder, feature or test file]"
---

# spry — test-review

- **Procedure:** `spry/process/testing.md` → *Test review* — print only it: `python3 spry/tool/spry.py kit proc testing "Test review"`,
  and the kinds it looks for: `python3 spry/tool/spry.py kit proc slicing "Test kinds"` (no such section → an older
  slicing.md, and the kinds are listed in *Test review* itself).
  Read `chat.md` beside it.
- **Scope:** `$ARGUMENTS`, else ask. Never the whole repository in one run.
- **Never** edit a test or commit; never offer a merge that drops a criterion ID or an assertion.
- **Coverage kept is `tidy-merge`'s word, not a count of lines:** the task's close compares the old
  tests' coverage and assertions with the new ones'.
