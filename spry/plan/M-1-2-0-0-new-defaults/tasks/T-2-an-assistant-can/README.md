---
id: T-2
title: An assistant can answer questions about spry from one file
state: ready
owner: chetanism
audience: 7
blocked_by: []
related: []
---
# T-2 · An assistant can answer questions about spry from one file

## Why

- Somebody who asks an assistant about spry gets an answer from its memory, or from the one page it opened. The site is about 40 pages and about 81,000 words, too much to read for one question.
- The site's list of pages is built by a script in the browser, so an assistant that reads the plain page does not see it.

## What changes

- The site has `llms.txt`, the file name assistants look for: plain Markdown, written by hand, short enough to read whole.
- It answers the common questions itself: what spry is and who it suits, what it needs, how to install and start, how work goes from plan to merge, each skill of spry and its add-ons in a line, the settings people ask about, other agents, and the main terms.
- For the rest it links every page of the site, by full address, each with a line on what that page answers.
- `README.md` and the site's home page link to it: the site is not at the root of its domain, where an assistant would look by itself.
- `AGENTS.md`, the rule on the site: a change to how spry works also updates `llms.txt`, when a sentence there is no longer true.
- Nothing in the plugin changes, so there is no changelog entry and no version: the merge publishes it.

## Done when

- `https://chetanism.github.io/spry/llms.txt` opens, and is at most 3,000 words.
- `python3 tests/test_site.py` fails when a page in the navigation is missing from `llms.txt`, a link in it to the site has no page or heading in `site/`, a skill of spry or its add-ons (`plugins/*/skills/`) is not named, or it is over its size.
- A new session given only `llms.txt` is asked ten questions a newcomer would ask, chosen before the file is written. Each answer agrees with the site, or names the page that answers it; the questions, the answers and the page each was checked against are in the pull request.

## Risks

- It can go out of date without anyone seeing: the test catches a missing page or skill, not a sentence that is no longer true.

## Conflict check

- Checked 2026-12-31 against: M-1, F-2, F-3, F-4, T-1, B-1, B-4, CH-269, CH-276, SL-2, SL-4, SL-5, SL-7, SL-8, glossary, security, constraints, decisions
- Overlap: SL-7 and SL-8 change pages of the site that `llms.txt` sums up → SL-9, this task's slice, waits for both

## Slices

<!-- spry:children -->
| Slice | State |
|---|---|
| [SL-9 An assistant can answer questions about spry from one file](SL-9-an-assistant-can.md) | done · PR #216 |
<!-- /spry:children -->
