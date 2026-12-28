# Docs audit

`/docs audit` reviews the entire documentation set against the current
implementation. Decide what readers need and where it belongs before
rewriting a page that might be merged or removed.

## Review

Read the repository's documentation policy and [rules.md](rules.md) as
[SKILL.md](SKILL.md) directs. Capture `git rev-parse --short HEAD` for
the record. Start from the whole repository, not a release or a diff.

1. Inventory every page, including READMEs, examples and pages not linked
   from the navigation. Identify its audience, topic, kind and place in
   the path from first use to reference (rules 2, 3 and 6).
2. Check each page against the code. Trace commands, defaults, settings,
   API behaviour and examples to their implementation. Look the other
   way too: compare user-facing entry points and workflows with the
   inventory to find missing instructions and unstated behaviour (rules 1,
   7 and 8).
3. Find the test behind each statement on the pages the repository
   names as stating what its software does. Name the test, by suite and
   name, whose assertion fails when the statement is false, and
   quote that assertion for each part of the statement. A test that runs
   the code without asserting the outcome, or asserts only part of it,
   does not prove the statement. A statement no assertion proves is
   unproven (rule 7). Where the repository names no such pages, use its
   reference pages, READMEs and interface definitions: the files that
   declare what callers may use, such as an HTTP schema.
4. Compare pages by topic. Identify obsolete pages, duplication, mixed
   purposes, undefined terms, broken links and gaps between steps. Use the
   glossary; flag unknown terms rather than inventing definitions.
5. Choose a home for each useful fact (rules 4–6). For example, keep the
   first working configuration in the tutorial and link to the settings
   reference rather than maintaining two complete lists. Preserve unique
   guidance when combining pages. Check inbound links and anchors before
   proposing a move or removal.

## One checkpoint

Summarise the pages reviewed and any gaps. Present one proposal covering
both content and structure. Cite shared rules by number or repository
policy by file.

| Page or missing topic | Rule | Evidence in code or docs | Correction or addition | Move, merge or removal |
| --- | --- | --- | --- | --- |

List each unproven statement once, after the table: its page, its
heading, the statement quoted, and the nearest test with what it leaves
unasserted. The audit writes no tests, so a statement listed here needs
no approval and does not hold back the record, where it counts under
rule 7.

For each structural change show the destination of unique material, old
paths and affected links. Explain why anything with no destination is
obsolete. Flag external links that may break. Wait for approval before
editing. If nothing needs changing, go straight to the record and report.

## Apply and verify

1. Apply only approved changes. Keep moves distinguishable from factual
   corrections in the diff. If only part of the plan was approved, check
   that no deletion depends on a declined addition or move.
2. Update navigation, links and anchors throughout the repository. Check
   that a reader can still reach each retained topic and that old claims
   have not survived elsewhere.
3. Verify new statements against the code. Run the repository's docs
   build, doctests, examples and link checks. If a check is unavailable,
   say so and describe what you verified by hand.

## Record and report

Append one row to `.agents/audits.md` at the repository root, creating
the table if missing. Use the pre-edit commit, the first 12 characters
of `git hash-object` over `rules.md` (`git hash-object --stdin` from a
URL), and `none` for no findings.

```markdown
# Audits

| Date | Skill | Audited at | Rules | Scope | Findings by rule |
| --- | --- | --- | --- | --- | --- |
| 2026-01-31 | docs | 1a2b3c4d | 9f8e7d6c5b4a | repository | 1: 5, 7: 2 |
```

Records never narrow the review. Skip the record if the review is
incomplete, verification failed, or proposals are undecided or approved
but not applied. A declined change is settled.

Report findings by rule, pages changed with supporting code paths, old
and new locations, checks and results, and anything not verified or
applied. Say whether the record was written and flag unclear rules or
missing steps.
