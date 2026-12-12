# Tests audit

`/tests audit <unit | names> [paths] [--full]`

The audit has two passes. Run one per request, and keep each in a change of
its own. `unit` changes the set of tests and `names` must leave it
identical, and in one diff a renamed test cannot be told from a deleted
test plus a new one. If the request names neither pass, ask which.

Run `unit` before `names` on the same code. `unit` deletes and re-homes
tests, so names tidied first are work thrown away. Before a `names` pass,
check `.agents/audits.md`: if no `tests:unit` line covers the scope, say so
and ask whether to go on.

## Scope

Resolve the request to one scope before anything else. Name it, and the
pass, in the first line of the reply.

| Scope | Selected by | Resolves to |
| --- | --- | --- |
| paths | a crate, directory or file | the tests beneath it |
| since last audit | no path | the tests in files changed since this pass's last record; see [Record](#record) |
| repository | `--full`, or no path and no usable record | every test |

## Rules

Read the repository's testing policy before the shared rules, as
[SKILL.md](SKILL.md) says. Every finding names the rule it breaks: a shared
rule by number, a repository's rule by the file that states it.

## Checkpoint

Both passes are read-only until the maintainer approves a table of what
would change. Deleting or renaming a test is easy to do and hard to review
afterwards, so the review comes first. Apply only what is approved.

## The unit pass

Sort every in-source unit test in scope into one of three buckets. For
Rust, these are the functions in `#[cfg(test)]` modules under `src/`.

| Bucket | When |
| --- | --- |
| delete | A test at the boundary already asserts the same outcome, or the test breaks rule 2. |
| migrate | It exercises real behaviour that a public boundary can reach, and no test there asserts it yet. |
| keep | The repository's policy lets it stay (rule 1). Every survivor needs its reason. |

1. Read both sides before classifying: the unit test, and the tests at the
   boundary that could cover it. A claim of coverage made from the unit
   test alone is a guess.
2. Present the checkpoint, one table per crate:

   | Test | Bucket | Rule | Evidence |
   | --- | --- | --- | --- |

   Evidence is the path and line of the covering assertion for a delete,
   the test file a migrate lands in for a migrate, and a one-line reason
   for a keep. Name the existing test a migrate extends, where there is one
   (rule 4).
3. After approval, apply one crate at a time. Migrate first and see the
   new assertion pass, then delete. Rules 3 and 5 apply to every edit.
4. Run the formatter, lints and tests the repository names for each crate
   you touched.
5. Say in the report whether coverage was measured, with a command the
   repository names, or argued from reading. Do not claim more.

## The names pass

Never rename:

- a public item, field, variant, trait method or exported macro, since it
  is published API;
- generated code, or a name a generator produces;
- any name that another file, macro or snapshot must match. The repository
  lists these. Where it does not, search for each name outside its
  definition, and list what you assumed;
- anything under an examples folder.

1. List the tests with the repository's test runner and keep the count.
   For Rust this is `cargo nextest list` or `cargo test -- --list`.
2. Present the checkpoint, one table per crate:

   | File | Old name | New name | Rule |
   | --- | --- | --- | --- |

   Where an old name carried rationale that the assertions do not show,
   give the `//` comment that will hold it (rule 9).
3. After approval, apply one crate at a time.
4. Run the formatter, lints and tests the repository names for each crate
   you touched.
5. List the tests again. The count must equal the count from step 1. If it
   differs, a test was lost or added: find it before anything else.

## Helpers

Helper agents are worth their cost when the scope spans several crates:
one per crate keeps that crate's tests in a context of its own.

- A helper reads and classifies, or edits source files. It never builds or
  runs tests. The build directory is shared, so the parent runs every
  command, one at a time.
- The parent re-reads every delete before it reaches the checkpoint. A
  helper that reports coverage which is not there deletes a test for good.

The maintainer's request for an audit is also their request for these
helpers. Where the session has none, do the work in one context, crate by
crate.

## Record

A pass whose scope is since last audit or repository appends one line to
`.agents/audits.md` at the root of the audited repository, even when it
found nothing: the next audit starts from that line. Two passes write no
line, because the next one must not skip what they left:

- a narrower pass, which did not cover everything since the last one;
- a pass that left approved or undecided changes from its checkpoint
  unapplied. Name them in the report, and say that no record was written.
  A change the maintainer declined is settled and does not hold the
  record back.

Create the file with this heading if it is missing:

```markdown
# Audits

| Date | Skill | Audited at | Rules | Scope | Findings by rule |
| --- | --- | --- | --- | --- | --- |
| 2026-01-31 | tests:unit | 1a2b3c4d | 9f8e7d6c5b4a | repository | 1: 14, 2: 3 |
```

- **Skill** is `tests:unit` or `tests:names`.
- **Audited at** is `git rev-parse --short HEAD`, taken before any edit.
- **Rules** is the first 12 characters of `git hash-object` over `rules.md`
  as you read it. From a URL, pipe the file through
  `git hash-object --stdin`.
- **Findings by rule** is `none` when there were none.

To resolve since last audit, read the last line for this pass:

- If its **Rules** differs from the current value, the shared rules have
  changed. The scope is the repository.
- If the repository's own testing policy has changed since **Audited at**,
  the scope is the repository too. The hash does not cover it, so check
  with `git diff <audited at> -- <file>...` over the files that hold it.
- Otherwise the scope is the files
  `git diff --name-only --diff-filter=d <audited at>` lists: every changed
  file that still exists, uncommitted changes included.
- If no file with tests changed, write the record, report that, and edit
  nothing.

## Report

- The scope and pass taken.
- What changed, per crate, and the findings per rule.
- The checks that ran, with their results, and any that did not run.
- For `unit`, how coverage was judged. For `names`, the two test counts.
- Anything outside the scope that the pass exposed.
- Rule feedback. In a since-last-audit scope every finding is in code
  written after the last audit, so the rule it breaks is one that write
  mode failed to teach. Name those rules, and any rule that was unclear or
  that the repository's policy contradicts, with the change you would make.
- Skill notes, only if this runbook was wrong, lacked a step or had to be
  worked around: what happened, and the change that would have prevented it.
