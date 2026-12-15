# Comments audit

`/comments audit` reviews all comments and rustdoc in the repository,
including unchanged files. Remove noise, correct misleading claims and
fill gaps in the public contract. Change comments only, never code.

## Review

Read the repository's comment policy and [rules.md](rules.md) as
[SKILL.md](SKILL.md) directs. Capture `git rev-parse --short HEAD` for
the record. Inventory every Rust source file, including tests and examples.

1. Read the code, not just the comments. Follow re-exports to decide what
   users can reach. Check contracts against signatures, bodies, tests and
   callers. A public item in a private module may still be public API.
2. Check module docs and public items for missing or incorrect contracts.
   Describe purpose, guarantees, errors and panics the code supports.
   Include a tested example where usage is not obvious (rules 1 and 2).
3. Identify private docs, narration, commented-out code and repeated facts
   (rules 3–7). Preserve rationale, constraints, workarounds and invariants
   the code cannot show. When consolidating, name where each useful fact
   will remain. Flag uncertain claims rather than inventing intent.
4. Check the surviving prose for clarity and concision (rules 7–9).
   Leave a good comment alone.

For other languages, apply the same distinction between public contracts
and private rationale. Verify those diffs by hand: the script covers only
Rust files.

## One checkpoint

Report the files reviewed by crate or directory and any gaps. Present
one proposal, citing shared rules by number or repository policy by file:

| File and line | Rule | Evidence | Remove, correct, consolidate or add | Facts to preserve |
| --- | --- | --- | --- | --- |

Wait for approval before editing, even for one file. If there are no
findings, go straight to the record and report.

## Apply and verify

1. Before editing Rust files, snapshot the repository from its root.
   This baseline includes the maintainer's uncommitted changes. Set
   `$script` to this skill's `scripts/comment-only-diff.sh` and keep the
   path it prints as `$snapshot`.

   ```bash
   bash "$script" snapshot .
   ```

   If you have only the runbook URL, use the same arguments with the
   remote script for each command. Stop if the snapshot fails or prints
   no path.

   ```bash
   gh api repos/augentic/toolkit/contents/skills/comments/scripts/comment-only-diff.sh \
     -H 'Accept: application/vnd.github.raw' | bash -s -- snapshot .
   ```

2. Make only approved, targeted comment edits. No renames, file moves or
   behaviour changes. Check the diff and run:

   ```bash
   bash "$script" check "$snapshot"
   ```

   A pass prints `comment-only: N files, no code change`. For `CODE DIFF`
   or `MISSING`, investigate, undo only your own unintended edits and
   check again. Exit 2 means the comparison failed, not a pass. The script
   conservatively retains trailing comments with quotes or backticks to
   avoid stripping strings. If only such a comment differs, verify it by
   hand and report the line.
3. Run the repository's format check, lints, doc build, doctests and any
   checks that read comments. Deny broken links in the Rust doc build
   with `RUSTDOCFLAGS='-D rustdoc::broken_intra_doc_links'`. Check prose
   against `max_width` even when rustfmt does not wrap comments.
4. Clean up with `bash "$script" clean "$snapshot"`.

## Record and report

Append one row to `.agents/audits.md` at the repository root, creating
the table if missing. Use the pre-edit commit, the first 12 characters
of `git hash-object` over `rules.md` (`git hash-object --stdin` from a
URL), and `none` for no findings.

```markdown
# Audits

| Date | Skill | Audited at | Rules | Scope | Findings by rule |
| --- | --- | --- | --- | --- | --- |
| 2026-01-31 | comments | 1a2b3c4d | 9f8e7d6c5b4a | repository | 1: 4, 3: 12, 8: 2 |
```

Records never narrow the review. Skip the record if the review is
incomplete, verification failed, or proposals are undecided or approved
but not applied. A declined change is settled.

Report files reviewed and changed, findings by rule, facts corrected or
removed, checks and results, and anything not verified or applied. Say
whether the record was written and flag unclear rules or missing steps.
