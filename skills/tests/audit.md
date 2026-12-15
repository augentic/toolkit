# Tests audit

`/tests audit` is one review of every test in the repository. Prefer
integration tests, remove unit tests they already cover, and consolidate
integration tests that check the same behaviour. Preserve every distinct
behaviour, not a particular test count.

Always start from the whole suite. A duplicate can be in an unchanged file
or another crate. Neither paths nor previous audit records limit the review.
Read the repository's testing policy and [rules.md](rules.md) as
[SKILL.md](SKILL.md) directs.

## Inventory

1. Capture `git rev-parse --short HEAD` for the record. List tests with
   the repository's runners and keep the names and counts by crate and
   kind. For Rust, `cargo test --workspace -- --list` lists tests without
   running them.
2. Check the lists against the source, manifests and CI configurations.
   Include ignored and gated cases, generated or parameterised cases,
   doctests and custom suites. Account for tests the default runner misses.
   Record both the test kind and the boundary it drives. A Rust unit
   test in `src/` can call the same public API as an integration test.
3. Read the tests, including their fixtures and assertion helpers. Group
   them across files and crates by behaviour. Compare each unit test with
   the integration flows that could expose the same outcome. Compare
   integration tests with each other even where there are no unit tests.

## Decide what survives

For each scenario, prefer the integration test that most directly exercises
the intended contract. Compare assertions, not names or lines executed.
For example, `is_err()` does not prove which error was returned. A test
behind a feature gate cannot replace coverage required without that feature.

| Decision | When |
| --- | --- |
| Remove a unit test | Surviving integration assertions already prove all its outcomes, or it tests nothing of the repository's own (rule 2). |
| Migrate a unit test | An integration test can reach the behaviour but some outcomes are missing. Move just those checks into the existing flow, adding a scenario only if needed (rules 1, 3 and 4). |
| Keep a unit test | It protects distinct behaviour and the testing policy or rule 1 justifies testing it in isolation. Explain why integration coverage is unsuitable. |
| Consolidate integration tests | Remove a fully duplicated test. For partial overlap in the same flow, fold the unique assertions into the survivor before removing the redundant test (rule 4). |
| Keep distinct tests | Different inputs, boundaries, configurations or failure modes catch different regressions, even if they share setup or exercise the same code. |

Trace every claim of duplicate coverage to the **final** assertions, not to
another test marked for removal. If you cannot establish equivalence or
find a permitted way to preserve a check, flag it and leave it in place.

## One checkpoint

Stay read-only until the maintainer approves the plan. Present the whole
inventory by crate and kind, then one table grouped by behaviour:

| Scenario and tests | Decision | Rule | Evidence and surviving test |
| --- | --- | --- | --- |

Account for every test. Group unchanged integration cases with the same
reason; justify each remaining unit test individually. Cite a shared rule
by number or repository policy by file. For duplicates, give the path and
line of the covering assertion. For moves, name the destination test and
the missing assertions. Show why a rule 2 removal needs no replacement.
If nothing needs changing, go straight to the record and report.

## Apply and verify

1. Apply only approved changes. If the maintainer approved part of the
   plan, recheck that each removal still has its replacement. Add or
   strengthen integration tests first. Run the covering tests, including
   existing ones, and confirm they passed rather than being skipped before
   removing the originals.
2. Remove the redundant tests and their unused helpers and imports (rule 5).
   Use rules 6–9 for new or changed tests, not a separate naming sweep.
   Preserve names required by fixtures, macros, filters or snapshots.
   Where the repository lists no such names, search for references and
   report what you assumed.
3. Run the repository's formatter, lints and full test suite. Repeat the
   inventory with the same configurations. Reconcile every added, removed
   or renamed case with the plan. A passing suite alone cannot tell you
   that a test silently disappeared.

## Record

Append one `tests` row to `.agents/audits.md` at the repository root,
even when there were no findings. Create the file with this heading if
missing. Records are history, never a filter for the next review.

```markdown
# Audits

| Date | Skill | Audited at | Rules | Scope | Findings by rule |
| --- | --- | --- | --- | --- | --- |
| 2026-01-31 | tests | 1a2b3c4d | 9f8e7d6c5b4a | repository | 1: 14, 2: 3, 4: 2 |
```

Use the pre-edit commit and the first 12 characters of `git hash-object`
over the `rules.md` you read (from a URL, use `git hash-object --stdin`).
Use `none` for no findings.

Skip the record if the review is incomplete, verification failed, or any
proposal is undecided or approved but not applied. Report what remains
and why. A change the maintainer declined is settled.

## Report

- Tests reviewed and before/after counts by crate and kind. Summarise
  units removed, migrated and kept, integration tests consolidated and
  findings by rule.
- Checks run and results, checks skipped, any gaps in the review and
  whether the record was written. Distinguish coverage inferred from
  assertions from coverage measured with a named command.
- Any unclear or conflicting rule or missing step, and the change that
  would have helped.
