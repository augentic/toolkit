# Comments audit

Bring the comments in scope up to the rules. Comments only: no behaviour
change, no renames, no moves. The check script proves it.

`/comments audit [paths] [--refactor | --regenerate] [--plan] [--full] [--workspace]`

## Scope

Resolve the request to one scope before anything else. Name it, and the
option taken, in the first line of the reply.

| Scope | Selected by | Resolves to |
| --- | --- | --- |
| fragment | an attached selection, `path:L1-L2`, or `path::Item` | the enclosing items whole, docs included; nothing outside them changes |
| module | `path/to/m.rs` | that file plus `path/to/m/**` |
| crate | a crate path | every `.rs` beneath it |
| since last audit | no path | every `.rs` changed since the last record; see [Record](#record) |
| repository | `--full`, or no path and no usable record | every `.rs` in the repository |
| workspace | `--workspace` | every repository attached to the session, each handled on its own |

## Option

| Option | Selected by | Authoritative |
| --- | --- | --- |
| refactor (default) | `--refactor`; tidy, restyle, clean up | each existing comment's facts; only form changes |
| regenerate | `--regenerate`; document, write docs, regenerate, add rustdoc | the code; existing comments are evidence of intent, never text to keep |

An explicit flag outranks the verb. When neither decides, refactor.

## Rules

For each repository in scope, read its own comment rules before the shared
ones, as [SKILL.md](SKILL.md) says. Two repositories may differ; apply each
one's rules to its files. Every finding names the rule it breaks: a shared
rule by number, a repository's rule by the file that states it.

## Checkpoint

Plan first, and edit nothing, when any of these holds:

- the scope is since last audit, repository or workspace;
- the scope is past about ten files;
- `--plan` was given.

A smaller scope the maintainer named is its own approval, since they chose
the files.

To plan, audit the scope read-only and partition it by repository, then by
crate or directory. For each partition give:

- its files, each with its findings per rule and one example with its line;
- for regenerate, the items lacking docs and the facts to harvest;
- the checks to run after it.

Then stop for approval. Apply only the partitions the maintainer approves.

## Procedure

1. Snapshot each repository in scope, from its root, so the check has a
   baseline that the working tree's other changes do not disturb:

   ```bash
   bash scripts/comment-only-diff.sh snapshot <path>...
   ```

   It prints the snapshot directory. See [The check script](#the-check-script)
   if you have no local copy of this skill.

2. Decide what is public API. `///` goes on items a user of the crate can
   reach; a `pub` item inside a private module is private and takes `//`.

3. Edit with targeted replacements, never whole-file rewrites, so code
   cannot change by accident. Blank lines may be inserted to set off
   section headers.

   **Refactor**: keep every fact each comment states; change form alone.
   A comment found factually wrong is corrected, still comment-only, and
   noted in the report.

   **Regenerate**, per item in scope:
   - Harvest: list the facts its comments state that the code cannot show
     (a why, a constraint, an invariant, a `HACK`). These survive.
   - Write from the signature, body, tests, and callers. A `pub` item gets
     a `///` in the house shape: `# Errors` from the error paths the body
     returns, `# Panics` from every panic path, `# Examples` only where
     usage is not obvious. A private item gets a `//` only for a harvested
     fact. A body gets section headers only where it is not readable at a
     glance. Every module in scope gets a `//!` saying what it is for.
   - Leave out what the code does not show and no comment stated. Drop a
     claim the code contradicts and report it.

4. Check each snapshot:

   ```bash
   bash scripts/comment-only-diff.sh check <snapshot>
   ```

   A pass prints `comment-only: N files, no code change`. A code change
   prints `CODE DIFF: <file>` with the diff and exits 1: undo that change
   and check again. Exit 2 means a comparison could not run, which is not
   a pass.

5. Run the repository's own gates where present: format check, lints over
   the touched crates, doc build, and any suite that reads the comments.
   In regenerate the doc build runs with
   `RUSTDOCFLAGS='-D rustdoc::broken_intra_doc_links'` and doctests run,
   because new links and examples were written. rustfmt does not rewrap
   prose unless `wrap_comments` is on, so also scan comment lines against
   the repository's `max_width`.

6. Remove each snapshot with `bash scripts/comment-only-diff.sh clean <snapshot>`.
   Then write the record and the report.

## The check script

Run the script; do not read it into context. It sits beside this file as
`scripts/comment-only-diff.sh`. If you reached this runbook through a URL
and have no local copy, pipe the script from the same folder each time you
need it:

```bash
gh api repos/augentic/toolkit/contents/skills/comments/scripts/comment-only-diff.sh \
  -H 'Accept: application/vnd.github.raw' | bash -s -- snapshot <path>...
```

`snapshot` prints a directory. If it prints nothing, the download failed:
stop, because without the check the audit proves nothing.

## Record

An audit whose scope is since last audit, repository or workspace appends
one line to `.agents/audits.md` at the root of each audited repository,
even when it found nothing: the next audit starts from that line. A
narrower audit writes no line, because it did not cover everything since
the last one. Create the file with this heading if it is missing:

```markdown
# Audits

| Date | Skill | Audited at | Rules | Scope | Findings by rule |
| --- | --- | --- | --- | --- | --- |
| 2026-01-31 | comments | 1a2b3c4d | 9f8e7d6c5b4a | repository | 1: 4, 3: 12, 8: 2 |
```

- **Audited at** is `git rev-parse --short HEAD`, taken before any edit.
- **Rules** is the first 12 characters of `git hash-object` over `rules.md`
  as you read it. From a URL, pipe the file through
  `git hash-object --stdin`.
- **Findings by rule** is `none` when there were none.

To resolve since last audit, read the last line whose skill is `comments`:

- If its **Rules** differs from the current value, the rules have changed.
  The scope is the repository.
- Otherwise the scope is the files `git diff --name-only <audited at> -- '*.rs'`
  lists, which includes uncommitted changes.
- If no file changed, write the record, report that, and edit nothing.

## Report

- The scope and option taken.
- Files touched, with one line each, and the findings per rule.
- Facts corrected or dropped.
- The checks that ran, with their results, and any that did not run.
- Anything outside the scope that the pass exposed.
- Rule feedback. In a since-last-audit scope every finding is in code
  written after the last audit, so the rule it breaks is one that write
  mode failed to teach. Name those rules, and any rule that was unclear or
  that a repository's rules contradict, with the change you would make.
- Skill notes, only if this runbook was wrong, lacked a step or had to be
  worked around: what happened, and the change that would have prevented it.

## Non-Rust repositories

Apply the spirit: public docs state the contract, private comments only
when non-obvious, in-body comments are headers. Rules 7 to 9 apply as
written. The check script reads `.rs` files only; verify by hand.
