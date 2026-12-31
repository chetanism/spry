---
id: SL-9
title: An assistant can answer questions about spry from one file
state: closed
owner: Chetan Verma
planned_by: chetanism
audience: 8
covers: []
estimate_lines: 150
risk: none
branch: sl-9-an-assistant-can
pr: 216
closed: 2026-12-31
blocked_by: [SL-7, SL-8]
related: []
---
# SL-9 · An assistant can answer questions about spry from one file

## Work order

### Summary

- The site gets `llms.txt`: the common questions about spry answered in at most 3,000 words, and every page of the site linked with what it answers.
- The home page and `README.md` link to it. The site's tests keep its pages, links, skills and size right.
- No release: nothing in the plugin changes, and the merge publishes it.

### Steps

#### Step 1 · The file, and the test that holds it

Covers: —

- `site/llms.txt` — Markdown as llmstxt.org shapes it: `# spry`, one `>` line saying what spry is, then `##` sections. Written from the site's
  pages as they are when this is built, never from memory or from this file:
  - *What it is* and *Who it suits*, with who it does not: `index.html`, `start/why.html`, `start/fit.html`;
  - *What you need and how to install*, the commands copied whole, for Claude Code and for another agent, and what Windows needs: `start/install.html`,
    `guides/other-agents.html`, `reference/faq.html`;
  - *From an idea to a merge*: the skills in the order they are typed, and where a person decides: `start/quick-start.html`,
    `guides/closing.html`, `design/decisions.html`;
  - *How it knows work is done*, *What it costs*, *Changing it*, *Leaving it*: `design/status.html`, `reference/faq.html`, `reference/config.html`,
    `guides/maintaining.html`;
  - *Skills*: one line each, as `` `/spry:plan` ``, `` `/spry-qa:explore` ``, `` `/spry-audit:audit` ``: `reference/skills.html`;
  - *Settings people ask about*, at most ten keys: `reference/config.html`; *Terms*, at most fifteen, in the site's words: `reference/glossary.html`;
  - *Pages*: the navigation's groups and order, each `[title](https://chetanism.github.io/spry/<path>)` and what it answers. An answer above that is
    cut short links its page there too.
- `site/reference/faq.html`, *Can I stop using it?* — brought in line with `guides/maintaining.html`, *Leave*: `/spry:remove` lists everything first and
  works on a branch; the plan, the knowledge pages and the tests stay. Today it says to delete `spry/` by hand, the plan with it.
- `tests/test_site.py` — `llms_faults(text: str) -> list`: one line for each fault, `[]` when there is none. Built on `nav_paths`, `parse` and `anchors`:
  - a path of `nav_paths()` with no link; `index.html` is also met by the site's address alone;
  - a link under `https://chetanism.github.io/spry/` whose file is not in `site/`, or whose `#` part is not in that page's `anchors()`. A link to
    another site is not checked;
  - a folder of `plugins/*/skills/` with a `SKILL.md` whose `` `/<plugin>:<name>` `` is not there; and any `/<plugin>:<name>` of these plugins, anywhere in
    the text, with an argument or in a code block too, that is no skill;
  - more than 3,000 words, by `text.split()`.
- `tests/test_site.py` — `T-2`: the real file has no fault; and a copy with one page's link taken out, one link's path wrong, one heading wrong,
  one skill taken out, one invented, and 3,001 words gives each its own fault. `/spry:slice` taken out is a fault while `/spry:slice-open` stays.

#### Step 2 · What leads to it

Covers: —

- `site/index.html` — in `<head>`, `<link rel="alternate" type="text/plain" href="llms.txt">`; under *Where to next*, one sentence that links it for
  somebody asking an assistant. `test_local_links_resolve` already covers both.
- `README.md` — the *Documentation* paragraph names it, by full address.
- `AGENTS.md`, the rule on the site — "a change to how spry works also updates `site/llms.txt`, when a sentence there is no longer true".

#### Step 3 · Ten questions, asked of the file alone

Covers: —

- `site/llms.txt` — corrected where an answer is wrong, or missing with no page named. The questions stay as they are here:
  1. What is spry, and who should not use it?
  2. I have an existing codebase. What do I need, and how do I install spry and start?
  3. Can I use it with Cursor or Codex, and what differs?
  4. Does it work on Windows?
  5. Which skills do I run, in order, from a story to a merged pull request?
  6. Can the agent merge without asking me?
  7. How does spry decide that a story is done?
  8. What does it cost in tokens and time?
  9. How do I change which checks run before a merge?
  10. How do I stop using spry, and what stays in my project?
- Asked in one new session with no tools, from an empty folder: `claude -p --tools "" --strict-mcp-config --setting-sources "" --no-session-persistence`.
  On stdin: "Answer from the text below alone. Where it does not answer, name the page it links that does, and do not guess.", the file, the questions. Each answer is compared with the page it comes from. After a correction,
  all ten are asked again.
- The questions, the last answers and the page each was checked against go in a comment on the pull request: its body is copied from this file.
- After the merge and the `pages` run, `https://chetanism.github.io/spry/llms.txt` is opened once.

### Must not

- [SEC-1](../../../../knowledge/security.md): no pilot is named, in the file, the answers or the pull request.
- No new claim: `llms.txt` says nothing the site does not. A page found wrong is a bug of its own, or is corrected with it and told under *What changed*.

### Conflict check

- Checked 2026-12-31 against: T-2, checked with these files in view
- Dependency: SL-7 and SL-8 change pages this file sums up → added to blocked_by

### Choices taken

- Written by hand, not built from the pages: a digest is a choice of what matters, and the site has no build step.
- One file, no `llms-full.txt` with the whole site: every page is plain HTML that an assistant can open from the link.
- Only the home page links it, not all 39: the others would each need the line by hand.

## Close summary

### What changed

- Pages the plan did not name were out of date when `llms.txt` was written from them, and are corrected with it:
  - `site/design/hooks.html` and `site/guides/other-agents.html`: spry has nine agent hooks, not six or eight;
  - `site/reference/skills.html`: it lists 32 skills, not 34, and `remove` joins its table; `site/guides/maintaining.html` lists `/spry:remove` too;
  - `site/reference/skills.html` and `site/guides/other-agents.html`: a skill has the same name in every agent;
  - `site/start/quick-start.html`: `/spry:slice-open` with no ID takes the first slice ready, rather than listing them.
- Step 3: the first round left one answer unclear, on whose time the review and the checks take. The sentence was corrected, and all ten were asked again.
- After the review: `/spry:build` needs Claude Code, which `llms.txt` and `site/guides/other-agents.html` now say; the ten questions were asked once more.
  `site/reference/skills.html` names every skill that runs only when typed, and `site/reference/faq.html` both ways to let the agent merge unasked.

### Review

- 0 Blocker, 1 Should — 1 fixed · 4 Nit
- Recommended a · choices taken: all easy to undo
