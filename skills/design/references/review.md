# The design review

`/design review` produces a single cross-repository design report. It can
take hours. Agree the plan with the maintainer before starting, then
follow it through the phases below. Continue an agreed plan from the last
completed phase if the work spans sessions.

## Agree the plan

Read the repository map in the wrapper's "This repository" section:

- the repositories, which one holds the report and where earlier reviews live;
- the docs that state intent and the promise page, if any;
- each area's name, finding prefix, paths and questions.

If the map is missing, propose one from the workspace and docs and ask
the maintainer to confirm it. Preserve earlier prefixes so findings can
be tracked between reviews.

Present the plan in the conversation. Include prerequisites, document
outline, phase diagram, each area's paths and docs, a charter for each
phase that can be used in a fresh session, the rubric and success criteria.
Wait for approval. Planning writes no files and makes no findings. Keep
the agreed plan fixed during the review.

## Rules of engagement

- Write only the review document. No code changes, audit records, Git
  writes, builds, tests or example runs. Keep scratch work outside the
  repositories and leave other uncommitted changes alone.
- Pin each repository's commit at the start. If a main branch moves,
  recheck affected findings and record which ones you rechecked.
- Read the repository's promises and [design rules](../rules.md) as
  [SKILL.md](../SKILL.md) directs. Distinguish written intent from actual
  behaviour. Trace each finding to a path and line at the pinned commit.
  Explain impact, confidence and what could not be verified. Label claims
  inferred from source rather than reproduced as such.
- Check dependency behaviour at the locked version and release claims
  against tags, release branches, CI runs and published versions.
- Recommend incremental changes that keep the main branch releasable.
  Carry each earlier open finding forward by ID as resolved, still open
  or changed, with evidence.
- If authorised helpers read areas in parallel, keep them read-only and
  verify their findings in the code before including them.

## The document

One file, at the path the map names, called `design-review-<YYYY-MM>.md`
unless the map says otherwise.

The header records the date, each repository with its pinned commit, and
the first 12 characters of `git hash-object` over this skill's `rules.md`.

1. **Executive summary**, under a page: what holds up, the counts by
   severity, the top five themes, and which refactors carry the P0s. Give
   the counts on one line in exactly this form, which the check script
   reads: `Findings: P0 2, P1 7, P2 15, P3 9`.
2. **Layer diagram**, in Mermaid. Follow the layers the repository's own
   architecture doc describes, and add what the map adds. Each node lists
   the IDs of the main findings against it. No label starts with a number
   and a full stop: Mermaid reads that as a list and the diagram breaks.
3. **Consolidation:**
   - what merged, and which severities moved;
   - cross-cutting themes, with `X-` IDs;
   - every P0 and P1 in one ranked table;
   - P2 and P3 findings counted by area.
4. **Top 10 incremental refactors.** Each is a run of pull requests that
   leaves the main branch releasable, with what it closes, what it depends
   on, and its effort. A Mermaid diagram shows the dependencies.
5. **Top 10 risks**, each with its likelihood, its impact, the findings
   behind it, and the refactor that removes it.
6. **Out of scope:** files not read, code read for context only, sources
   that were unavailable, qualities not assessed, facts not verified, and
   items noted but not raised.
7. **Rubric scores** from 1 to 5 for each quality, with the reason for
   every 2 and every 4.

Then four appendices:

- **Appendix A:** the charter from the first phase.
- **Appendix B:** the running findings log, appended at the end of every
  phase. Its heading must contain the words "Appendix B".
- **Appendix C:** one note per P0 and P1, in rank order: the promise it
  breaks, what was read, and the strongest counter-evidence weighed.
- **Appendix D:** the second opinion and triage.

## Findings

Every findings table uses these columns, in this order:

| ID | Area | Severity | Type | Location | Observation | Recommendation | Effort |
| --- | --- | --- | --- | --- | --- | --- | --- |

- **ID** is the area's prefix from the map and a number, such as `R-12`.
  `X-` is for themes raised in synthesis. An ID never changes, through
  re-ranking or from one review to the next.
- **Type** is boundary, module, design or implementation.
- **Location** is a path and line at the pinned commit.

## Scales

Severity:

- **P0:** a documented promise is broken in a way that can cause a
  security hole, data loss or a broken release today.
- **P1:** a structural cost on every change, or a correctness risk under
  plausible conditions. A finding that breaks a numbered promise is at
  least P1.
- **P2:** a worthwhile gain in cohesion, clarity or performance.
- **P3:** polish.

Effort: **S** is under a day. **M** is one to five days. **L** is over a
week, or any change that needs coordinated releases across repositories.

Rubric, each scored 1 to 5: boundary clarity, cohesion, extensibility,
correctness encoding, operability, and consistency.

## Phases

Each phase can run as a session of its own or as one step of a long one.
Update the findings log at the end of each phase so work can resume.

1. **Charter.** Read the docs that state intent and every agent
   instruction file. Scaffold the document and write Appendix A. Make no
   recommendation yet. Appendix A holds:
   - the scales and the rubric above;
   - a numbered list of the promises the docs make, each with the page
     that states it, so findings can cite them by number. Write the list
     in the format of the repository's promise page, so the maintainer can
     copy it there. The review itself edits no other file;
   - the open findings of the last review, to carry forward;
   - open questions for later phases.
2. **One phase per area**, in the map's order. Read every path the area
   lists, not a sample, and answer the area's own questions. Append its
   findings to Appendix B before the phase ends.
3. **Synthesis.** Explore nothing new except to verify a P0 or P1.
   - Merge duplicate findings.
   - Move severities against the charter, and record each move.
   - Name the themes, and rank the P0s and P1s.
   - Write sections 1 to 7 and Appendix C.
   - Run the check script, and fix what it reports.
4. **Second opinion and triage.** Run one read-only session on a different
   model family, which the maintainer names when the phase starts. Give it
   sections 1 to 7 and Appendices A to C only. Ask for severity
   disagreements, factual errors, blind spots, objections to the order of
   the refactors, and rubric changes. Then:
   - verify every point in the code before acting on it;
   - record in Appendix D what was accepted and changed in place, and what
     was held and why;
   - list verified candidate findings there too, kept out of the counts
     until the maintainer accepts them;
   - end Appendix D with a checklist for the maintainer's skim of the P0s
     and P1s.

## Verify and report

Run the check at synthesis and again after triage. Set `$review` to the
document path and `$script` to `scripts/check-review.sh` under the design
skill, not the repository being reviewed:

```bash
bash "$script" "$review"
```

If you have only the runbook URL:

```bash
gh api repos/augentic/toolkit/contents/skills/design/scripts/check-review.sh \
  -H 'Accept: application/vnd.github.raw' | bash -s -- "$review"
```

A pass prints `review ok` with table and finding counts. Fix any failure:

- a table row has a different number of cells from its header. Write a
  pipe inside a cell as `\|`;
- an ID has two severities, or two efforts, in tables that have `ID` and
  `Severity` or `Effort` columns;
- the `Findings:` line is missing, or its counts differ from the unique
  IDs per severity in the tables under Appendix B;
- a Mermaid label starts with a number and a full stop.

Check diagrams by hand and compare rank order in the summary,
consolidation and Appendix C. Every P0 and P1 must cite a written promise.
Account for every area, including what was not read. Leave the maintainer
to judge whether at most five findings prove false on their skim.

Report the document path, pinned commits, counts by severity, check
result and any gaps. Leave the document uncommitted.
