# Docs audit

`/docs audit <update | review> [paths] [--since <ref>] [--full]`

The audit has two passes. Run one per request, and keep each in a change of
its own: `update` corrects what pages say, and `review` moves and reshapes
them, and a reviewer cannot check a correction inside a page that also
moved. If the request names neither pass, ask which.

Resolve the request to one scope before anything else. Name it, and the
pass, in the first line of the reply.

## Rules

Read the repository's own rules for its docs before the shared rules, as
[SKILL.md](SKILL.md) says. Every finding names the rule it breaks: a shared
rule by number, a repository's rule by the file that states it.

## The update pass

Find the pages the code has overtaken, and correct them.

| Scope | Selected by | Covers |
| --- | --- | --- |
| since last audit | no option | the changes merged since this pass's last record; see [Record](#record) |
| since a point | `--since <ref>` | the changes merged since that commit or tag |
| every page | `--full` | each page checked against the code as it is now |

With no record and no option, start from the latest release tag and say
so. If there is no tag either, ask for a starting point.

1. List the changes in range with `git log --first-parent <start>..HEAD`.
   Where the repository keeps release notes, read the section for the
   unreleased version too: it lists what users can see.
2. Map each change to the pages that describe what it changed, by
   searching the docs, READMEs and examples for the setting, command, type,
   default or error text. A change that touches nothing a page describes
   maps to "needs no docs", with the reason.
3. Present the checkpoint and stop for approval:

   | Change | Page | Rule | What is wrong or missing |
   | --- | --- | --- | --- |

   The maintainer checks the "needs no docs" rows as closely as the rest.
4. Correct the approved pages. Check each new statement against the code
   (rule 7), and keep the code path for the report.
5. Run the docs build, doc tests and link check the repository names.

## The review pass

Judge how the set is organised. This pass reports; it moves nothing until
the maintainer approves each move, because moving a page breaks links from
other repositories and from the published site.

The scope is the paths given, or the whole set.

1. Read every page in scope.
2. Present the checkpoint and stop:

   | Page | Kind today | Kind it should be | Rule | Problem | Proposed move |
   | --- | --- | --- | --- | --- | --- |

   Below it, list:
   - each term the docs use but nowhere define. Do not invent a definition;
   - each gap in the path from simple use to comprehensive use (rule 6);
   - anything a proposed move would leave uncovered (rule 5).
3. Apply only the moves the maintainer approves. For each, update every
   link to the old path inside the repository, and list in the report the
   old path, so links from elsewhere can be found.
4. Run the docs build, doc tests and link check the repository names.

## Record

An `update` pass that covered everything since its last record, and a
`review` pass over the whole set, each append one line to
`.agents/audits.md` at the root of the audited repository, even when they
found nothing: the next audit starts from that line. Two passes write no
line, because the next one must not skip what they left:

- a narrower pass, which did not cover everything since the last one;
- a pass that left approved or undecided rows of its checkpoint
  unapplied. Name them in the report, and say that no record was written.
  A row the maintainer declined is settled and does not hold the record
  back.

Create the file with this heading if it is missing:

```markdown
# Audits

| Date | Skill | Audited at | Rules | Scope | Findings by rule |
| --- | --- | --- | --- | --- | --- |
| 2026-01-31 | docs:update | 1a2b3c4d | 9f8e7d6c5b4a | since 0f9e8d7c | 1: 5, 7: 2 |
```

- **Skill** is `docs:update` or `docs:review`.
- **Audited at** is `git rev-parse --short HEAD`, taken before any edit.
- **Rules** is the first 12 characters of `git hash-object` over `rules.md`
  as you read it. From a URL, pipe the file through
  `git hash-object --stdin`.
- **Findings by rule** is `none` when there were none.

The last line for this pass gives the next run its starting commit. Before
using it, check whether the rules have changed since: the shared rules, if
its **Rules** differs from the current value, and the repository's own
rules for its docs, with `git diff <audited at> -- <file>...` over the
files that hold them. If either has changed, say so and recommend a
`--full` run, since pages no change touched may now break a rule.

## Report

- The scope and pass taken.
- The pages changed or moved, each with the code path its statements were
  checked against, and the findings per rule.
- The checks that ran, with their results, and any that did not run.
- Anything outside the scope that the pass exposed.
- Rule feedback. Every page the `update` pass corrects is one that a change
  left behind, so rule 1 failed there. Say which kinds of change were
  missed, and name any rule that was unclear or that the repository's own
  rules contradict, with the change you would make.
- Skill notes, only if this runbook was wrong, lacked a step or had to be
  worked around: what happened, and the change that would have prevented it.
