---
name: pace
description: Read where slices' time and tokens went and propose what to change, each with its evidence. Report only. Use when slices feel slow.
disable-model-invocation: true
argument-hint: "[SL-n | --since YYYY-MM-DD | --last N | --compare POINT, optional]"
---

# spry — pace

`spry pace` measures and never judges (§17); this skill judges. It changes nothing, commits nothing,
and writes nothing but what `spry pace` keeps under `.spry/`.

1. **The numbers:** `python3 spry/tool/spry.py pace $ARGUMENTS` writes `.spry/view/pace.md`; for one
   slice it prints that slice and stops. No page, or "no slice time found" → say no session or step
   log names a slice yet, and stop.
2. **A fresh agent reads them** — a new agent, never this session or a fork of it (§2). It runs
   `pace --summary $ARGUMENTS` and reads `spry/knowledge/process-changes.md` and `pace` in
   `spry/spry.config.json`. It opens `.spry/view/pace.md` only for a section a finding needs, and
   `spry pace <SL-n>` for a slice it cites — never the session logs. For each finding it returns the
   evidence (slice and number), what it means, and one proposal.
3. **What counts as a finding.** *Flags, counted* says which flags are findings and which notes.
   **One marked *not being read*** is on more than a third of the slices: never propose wording its
   rule again — propose what makes the tool or config do it (a `fix` on a check, a limit, a hook,
   `/spry:contribute`), or a changed `pace.flags` threshold when the flag is wrong. Beyond the flags:
   - **limits loosened:** a finding only when the numbers beside the limit are worse than the
     default's (more bugs filed later, peaks above `slices.fresh_context`); the proposal is the value;
   - **categories:** a share high across the slices, or one that moved after a dated change;
   - **subagents:** one kind holding most of their time or spend with nothing to show in *Findings*
     — reviews that find nothing, fixes longer than the build;
   - **tokens:** spend per 100 lines well above its *By size* row in several slices; a context
     entering close that is most of the peak; subagents holding most of the spend with no fall in
     the main session's. Spend is input-token equivalents: compare slices, never quote a price;
   - **falsify and reruns:** many controls `unreliable` or slow; full gates on code already gated, or
     minutes lost to quiet retries, across slices;
   - **red checks:** a rule red in several slices — teach it (`/spry:record`) or let the linter fix
     it (`fix` on its `checks.fast` entry); red in most with no rule named → the fast gate runs too late;
   - **test files picked:** a file picked often whose tests import different modules → a split
     along its imports, a `/spry:task`; one import side or rarely picked → none;
   - **what each step returned:** over 20 slices or more, a step costing much and returning little
     (reviews with no Blocker, survivors all accepted) → narrow it (`rigor: 0`, a `falsify.exclude`,
     `slices.steps.one_reviewer`) or `/spry:contribute`. Survivors count as caught only from 0.110.0:
     before it, say the column is new, not that falsify returned nothing;
   - **findings:** design-review Blockers that keep coming, a close review still finding Blockers
     after one, findings not fixed. No `### Review` line in most slices → the counts are missing;
   - **bugs filed later** (`introduced_by`): several against one size, or against slices whose
     reviews found nothing. Recent slices have had less time for bugs, so a lower count after a
     change is not yet an improvement; `–` means the field is unused;
   - **size and before/after:** judge within one row of *Slices of one size*, never all-slice
     medians. Under 10 slices a side is a reading, not a difference: name how many are still needed.
4. **One proposal per finding**, one of: a **process change** (`/spry:process-change`); a **config
   change** with its value (`falsify.*`, `checks.lock`, `checks.generated`, `pace.flags`, `hooks`,
   `tests.*`); **a bug in spry** the page names (`/spry:contribute`); **a bug or task in the project**
   (`/spry:bug`, `/spry:task`); or **nothing** — the time is where the work is, and a clean page is a
   result. No proposal without evidence; say how sure it is.
5. **Reply** per `spry/process/chat.md`, at tone 7 unless `.spry/tone` says otherwise:
   - `DONE` — `[Checked]` the slices and range, median active time, and median spend if shown;
   - `[Found]` one bullet per finding: evidence, then the proposal and the skill that carries it out;
   - `FYI` — what had too few slices to tell, and the flags that are notes;
   - `ASK` 1 — which proposals to start: a. all the process and config changes · b. only those you
     name · c. none — recommend *a* when every proposal's evidence stands, *b* naming the ones that
     do when some are thin, *c* when none does; the line says which evidence.
   Nothing starts before the answer; then each proposal starts the skill it names.
6. **Later:** once a process change lands, run this again — *Before and after each change* says
   whether it helped.
