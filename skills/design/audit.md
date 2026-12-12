# Design audit

`/design audit <crate | system> …`

The audit has two passes, at two scales. If the request names neither, ask
which.

| Pass | Covers | How often | Produces |
| --- | --- | --- | --- |
| crate | One crate, or a few, against rules 6 to 12 and the repository's code rules | About monthly, over the crates that changed | Findings, then the fixes the maintainer approves |
| system | A whole set of repositories against its promises | At most quarterly; it is hours of reading | A review document, and no code change |

Name the pass and its scope in the first line of the reply.

## The crate pass

`/design audit crate [crates…] [--full]`

| Scope | Selected by | Resolves to |
| --- | --- | --- |
| crates | one or more crate names or paths | those crates |
| since last audit | no crate | the crates with changes since the last `design:crate` record; see [Record](#record) |
| repository | `--full`, or no crate and no usable record | every crate |

Stand back from each crate and ask: is it structured as well as it could
be? Is the naming as self-evident as it could be? Is it as ergonomic as it
could be? Is the code as idiomatic as it could be? Does it follow the
repository's own rules?

1. Read, for each crate: its manifest, README, source and tests, and its
   callers in the crates and examples beside it. Read the repository's code
   rules before the shared ones, as [SKILL.md](SKILL.md) says.
2. Write numbered findings. Each has its rule, a path and line, and a mark
   for internal or public: a finding that changes public API or docs is a
   breaking change for users, and the maintainer weighs it differently.
3. With several crates in scope, add what differs between them: one
   concept under two names, one pattern done two ways (rule 9).
4. Present the findings grouped by rule and stop. The maintainer chooses
   which to apply. Make no edit before they answer.
5. Apply only the chosen findings. Where public API or configuration
   changed, update the crate's README and its callers in the same change.
6. Run the formatter, lints and tests the repository names for each crate
   you touched.
7. List the findings not applied in the report, so the maintainer can file
   them. A finding they did not choose is theirs to file or drop, so it
   does not hold the [record](#record) back.

Helper agents are worth their cost when several crates are in scope: one
read-only helper per crate keeps that crate in a context of its own. The
parent re-reads every finding before presenting it, and runs every build
and test itself, one at a time, because the build directory is shared.

## The system pass

`/design audit system plan`, then `/design audit system run [phase]`

The pass has two stages, usually in separate sessions. **Plan** writes a
plan and reviews nothing. **Run** carries out one named phase, or all of
them in order, and never edits the plan: a plan revised during the review
stops being the thing the review is measured against.

Read [references/review.md](references/review.md) in full before either
stage. It holds the document's outline, the scales and the phases.

### The map

A set of repositories describes itself in the "This repository" section of
the file that sent you here:

- the repositories, and which one holds the review;
- the docs that state intent, and the promise page if there is one;
- the areas, each with a name, a short prefix for its findings, its paths,
  and any question of its own;
- where the review is written, and where earlier reviews are.

Without a map, propose one from the layout of the workspace and its docs,
and ask the maintainer to correct it before planning. Prefixes must not
change between reviews, since findings are carried forward by ID.

### Rules of engagement

- **Read-only.** The review document is the only repository file the
  review creates or edits. Scratch files go outside the repositories.
- **No builds, tests or example runs.** Trace every claim through the
  source. Argue a race or an escape from the code, and label it "not
  reproduced". Running code disturbs working trees the review does not own.
- **No Git writes.** Never commit, push, branch or open a pull request in
  any of the repositories. Leave the review document uncommitted, and
  leave other uncommitted files alone.
- **Pin the commits.** Record each repository's commit in the header at
  the start. If a main branch moves during the review, re-check the
  findings the new commits touch, and record which were re-checked.
- **Ground every finding.** Each cites a path and line at the pinned
  commit, says why it matters, recommends a change, states its confidence,
  and names what could not be verified.
- **Keep intent and drift apart.** Say what the docs promise separately
  from what the code does.
- **Read dependencies at their locked version** when a finding turns on a
  dependency's behaviour.
- **Check release-process findings against history:** tags, release
  branches, CI runs and published versions.
- **Incremental only.** Recommend refactors that leave the main branch
  releasable (rule 5), never a rewrite.
- **Carry earlier findings forward.** Each open finding of the last review
  keeps its ID and is marked resolved, still open or changed, with
  evidence.

### Helpers

Helper agents add breadth to a phase with several areas or many files.
Each is read-only, gets the full charter for its phase, and writes its
report outside the repositories. The parent re-reads every claim in the
code before it enters the document: a helper's claim is a lead, not a
finding. The maintainer's request for the audit is also their request for
these helpers.

### Plan

Produce the plan only. It holds:

- preconditions: the workspace, and that the strongest reasoning model the
  session offers should run the review;
- the outline of the document;
- a diagram of the phases;
- a table of each phase's primary paths and docs, taken from the map;
- a charter for each phase that can be pasted into a fresh session;
- the rubric and the success criteria.

Its to-dos are setup, the charter phase, one phase per area, synthesis,
and second opinion with triage. No to-do includes a commit, push or pull
request. Ask the maintainer only what the map and the repositories cannot
answer.

### Run

Follow the phases in [references/review.md](references/review.md). Append
to the findings log at the end of every phase, not at the end of the
review, so a session that stops early loses nothing.

Before the review is done, run the check and fix what it reports. Set
`$script` to the path of `scripts/check-review.sh` in this skill's folder,
beside this file. It is not a path in the reviewed repository:

```bash
bash "$script" <review.md>
```

A pass prints `review ok`. The script checks table shape, that a finding
has one severity and one effort everywhere, that the summary's counts match
the findings log, and diagram labels. If you reached this runbook through a
URL and have no local copy:

```bash
gh api repos/augentic/toolkit/contents/skills/design/scripts/check-review.sh \
  -H 'Accept: application/vnd.github.raw' | bash -s -- <review.md>
```

Check by reading what the script cannot: that every diagram parses, and
that rank order agrees between the summary, the consolidation and the
notes on the top findings.

### Success

- Every P0 and P1 is tied to a numbered promise or a named written one.
- Every area on the map was read, or is listed under what was not read.
- Every recommended refactor is incremental.
- At most five findings are false after the maintainer's skim. The skim is
  theirs, not yours.

## Record

A `crate` pass whose scope is since last audit or repository, and every
completed `system` pass, append one line to `.agents/audits.md` at the root
of the audited repository, even when they found nothing. For a system pass
that is the repository holding the review. A narrower pass writes no line,
because it did not cover everything since the last one. Create the file
with this heading if it is missing:

```markdown
# Audits

| Date | Skill | Audited at | Rules | Scope | Findings by rule |
| --- | --- | --- | --- | --- | --- |
| 2026-01-31 | design:crate | 1a2b3c4d | 9f8e7d6c5b4a | repository | 7: 6, 8: 11 |
```

- **Skill** is `design:crate` or `design:system`.
- **Audited at** is `git rev-parse --short HEAD`, taken before any edit.
- **Rules** is the first 12 characters of `git hash-object` over `rules.md`
  as you read it. From a URL, pipe the file through
  `git hash-object --stdin`.
- **Findings by rule** is `none` when there were none. For a system pass,
  give the counts by severity and the review's path.

To resolve since last audit for the crate pass, read the last
`design:crate` line:

- If its **Rules** differs from the current value, the shared rules have
  changed. The scope is the repository.
- If the repository's own code rules have changed since **Audited at**,
  the scope is the repository too. The hash does not cover them, so check
  with `git diff <audited at> -- <file>...` over the files that hold them.
- Otherwise the scope is the crates that still exist and hold the files
  `git diff --name-only <audited at>` lists, uncommitted changes included.
- If no crate changed, write the record, report that, and edit nothing.

## Report

- The pass and scope taken.
- For `crate`: what was applied, the findings per rule, the findings left,
  and the checks that ran or did not run.
- For `system`: the review's path, the pinned commits, the counts by
  severity, and the check's result.
- Rule feedback. A finding in code written since the last audit breaks a
  rule or promise that write mode failed to teach. Name those, and any
  rule that was unclear, with the change you would make.
- Skill notes, only if this runbook was wrong, lacked a step or had to be
  worked around: what happened, and the change that would have prevented it.
