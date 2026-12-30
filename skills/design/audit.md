# Design audit

`/design audit` reviews the design of the whole repository. Compare all
crates and their callers, including unchanged code. Stay within this
repository: the separate `/design review` produces a cross-repository
report and does not apply fixes.

## Review

Read the repository's promises and code rules before [rules.md](rules.md),
as [SKILL.md](SKILL.md) directs. Capture `git rev-parse --short HEAD` for
the record.

1. Map every crate, module boundary, public entry point and dependency
   direction. Read manifests, READMEs, source, tests, examples and callers.
   Compare the documented design with what the code actually exposes and
   depends on. Cite each promise by number or page (rules 1–5).
2. Within each crate, check cohesion, forwarding layers, visibility, naming,
   API ergonomics, ownership, error handling, how state is represented, and
   anything built for a caller that does not exist (rules 6–13). Show the cost to a caller or maintainer, not just a
   preference for a different shape.
3. Compare implementations across crates. Look for duplicate behaviour,
   inconsistent terms, unnecessary dependencies and abstractions with no
   purpose. Check whether similar implementations serve different contracts
   before recommending consolidation. Sharing code is not a win if it
   breaks a boundary or adds more complexity than it removes.
4. Combine findings that have the same cause. Recommend the smallest
   correction that keeps the promises and leaves each step releasable.
   Never rewrite a promise to excuse a mismatch.

## One checkpoint

List the crates reviewed and any gaps. Present one numbered proposal
across the repository. Cite a rule or promise and the source location for
each finding.

| ID | Rule or promise | Path and line | Problem and impact | Proposed change | Internal or public |
| --- | --- | --- | --- | --- | --- |

A change is public when it could break a caller this repository cannot
see: the API of a published crate, or an interface the promises say
others use, such as a wire format, a command line or the crate
applications depend on. Otherwise it is internal, because the same change
can update every caller. A `pub` item is not public on that account
alone: the repository holds every caller of an unpublished crate that no
promise offers to outside users, or of a crate a promise keeps them away
from. A promise wins over the manifest, so a change to the crate
applications depend on is public even when that crate is unpublished. The
maintainer needs to know which changes can break someone they cannot fix.

Flag breaking changes, affected callers and dependencies between fixes.
Wait for the maintainer to choose what to apply. A change to a documented
promise requires explicit agreement on the new promise (rules 1 and 2).
If nothing needs changing, go straight to the record and report.

## Apply and verify

1. Apply only approved changes. Recheck dependencies between them if the
   maintainer chose a subset. Keep changes incremental, not a rewrite.
2. Update affected callers, examples, tests, READMEs and any explicitly
   revised promises in the same change.
3. Recheck dependency direction and public contracts across crates. Run
   the repository's formatter, lints and tests, including dependent crates.

## Record and report

Append one row to `.agents/audits.md` at the repository root, creating
the table if missing. Use the pre-edit commit, the first 12 characters
of `git hash-object` over `rules.md` (`git hash-object --stdin` from a
URL), and `none` for no findings.

```markdown
# Audits

| Date | Skill | Audited at | Rules | Scope | Findings by rule |
| --- | --- | --- | --- | --- | --- |
| 2026-01-31 | design | 1a2b3c4d | 9f8e7d6c5b4a | repository | 7: 6, 8: 11 |
```

Records never narrow the review. Skip the record if the review is
incomplete, verification failed, or proposals are undecided or approved
but not applied. A declined change is settled.

Report findings by rule, changes by crate, public impact, checks and
results, and anything not verified or applied. Say whether the record
was written and flag unclear rules or missing steps.
