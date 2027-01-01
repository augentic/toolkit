---
name: audit
description: >-
  Review a whole repository's design, needless complexity, tests, comments
  and docs in one read-only pass, merge findings that share a cause, and
  propose the work as one draft Outcome with sub-issues. Use only when the
  maintainer invokes /audit.
disable-model-invocation: true
---

# Audit a repository

`/audit` runs the review step of five existing methods over the whole
repository, reads their findings together, and proposes what is worth
doing as one draft parent issue (an Outcome) with a sub-issue per piece of
work. It changes no file and files nothing. Each proposed fix is later
planned and reviewed alone, through the normal issue workflow.

The five methods stay where they are. This runbook links to each and
copies none of them, so a change to a topic's method reaches the audit
without an edit here:

| Topic | Method | Review steps it runs |
| --- | --- | --- |
| design | [design audit](../design/audit.md) | Review |
| tests | [tests audit](../tests/audit.md) | Inventory, then Decide what survives |
| comments | [comments audit](../comments/audit.md) | Review |
| docs | [docs audit](../docs/audit.md) | Review |
| complexity | [simplify](../simplify/SKILL.md), in repo scope | 2. Review, then 3. Decide |

Read each linked file, and each file it sends you to, from the same
Toolkit revision as this runbook. If one cannot be read in full, stop and
report which: an audit that silently drops a topic reads as a clean bill
of health for it.

The repository's rules win. Read its `AGENTS.md` and the docs that file
links before reviewing.

## What never changes

1. **No file.** The audit is read-only from start to finish. It never
   applies a fix, even one a topic's method would apply after approval:
   one diff across five topics cannot be reviewed, and each topic proves
   its edits its own way.
2. **No issue, board item or comment.** The proposal is a draft. Filing
   waits for the maintainer, who ranks the work first.
3. **No audit record.** `/audit` writes nothing to `.agents/audits.md`.
   A run that produces issues has no pull request to carry a row, so the
   draft Outcome's Source records the run instead, and a later audit finds
   it by searching issues for that line.
4. **No settled design question.** A finding that needs a choice about
   behaviour, public API or a documented promise is put to the maintainer
   with a recommendation, never decided here.

`/audit` is the maintainer's explicit request for the review steps of the
five methods, so their "never start an audit yourself" rule is met. It is
not a request for their checkpoints, edits or records.

## 1. Scope and baseline

`/audit` takes no argument and reviews the whole repository at the
fetched default branch. If the invocation carries any argument, such as
a path, a topic or a flag, stop and explain that `/audit` covers the
whole repository, and that a single topic has its own audit. Never widen
or narrow a request silently.

Check the checkout, so every finding cites code that has landed:

```sh
set -e
branch=$(gh repo view --json defaultBranchRef --jq .defaultBranchRef.name)
test -n "$branch"
git fetch origin "$branch"
changes=$(git status --short)
test -z "$changes"
head=$(git rev-parse HEAD)
fetched=$(git rev-parse FETCH_HEAD)
test "$head" = "$fetched"
```

A pass exits 0. Stop on any failure: the default branch could not be
found or fetched, the checkout has changes, or `HEAD` is not the fetched
commit. Say which, and leave the checkout as it is: the audit is not the
place to clean it, and a check that failed to run proves nothing.

Record the tree before reviewing. This reads the working tree through a
temporary index, so it changes neither the index nor any file:

```sh
set -e
tmp_index="${TMPDIR:-/tmp}/audit-index.$$"
cp "$(git rev-parse --git-path index)" "$tmp_index"
GIT_INDEX_FILE="$tmp_index" git add -A
GIT_INDEX_FILE="$tmp_index" git write-tree
rm -f "$tmp_index"
```

Keep the hash it prints as `<before>`, and the audited commit from
`git rev-parse HEAD`.

Find which topics the repository offers. A topic is offered when its
wrapper is checked in at `.agents/skills/<skill>/SKILL.md`, for the
`design`, `tests`, `comments`, `docs` and `simplify` skills. A topic that
is not offered is skipped, and the report says so: the repository has not
adopted that topic's rules, so reviewing against them would hold it to
rules it never took on.

Record the Toolkit revision, and the rule set of each offered topic by
the first 12 characters of its Git object hash: the topic's `rules.md`,
or for `/simplify` its `SKILL.md`, which holds its rules. List those
files in the `for` line for the offered topics only, and give a skipped
topic's hash as `skipped`. The names in these blocks avoid variables zsh
reserves, such as `status` and `path`, so they run in bash, zsh or sh:

```sh
set -e
ref=$(gh api repos/augentic/toolkit/commits/main --jq .sha)
test -n "$ref"
echo "toolkit $ref"
for file in design/rules.md tests/rules.md comments/rules.md docs/rules.md simplify/SKILL.md; do
  digest=$(set -o pipefail; gh api "repos/augentic/toolkit/contents/skills/$file?ref=$ref" \
    -H 'Accept: application/vnd.github.raw' | git hash-object --stdin)
  printf '%s %.12s\n' "$file" "$digest"
done
```

A pass exits 0 and prints the revision, then one line per file. Stop if
it fails: a read that failed would otherwise hash to the empty file, a
plausible hash for rules nobody read. Read every file this audit uses
from Toolkit at the revision it printed, so the hashes describe the rules
the reviews applied even if `main` moves during the audit.

## 2. Review

For each offered topic, read its wrapper first, including any "This
repository" section, then the canonical `SKILL.md` it points to, at the
recorded revision, then the method in the table above. Run the method's
review steps as written, up to its checkpoint and no further. That
includes steps added to a method after this runbook was written, such as
the docs review's search for the test behind each statement. Classify each finding as the method's checkpoint
does, such as the design audit's internal or public, but present no
checkpoint and wait for no approval.

Run `/simplify` in repo scope, reviewing every crate or package. Skip its
baseline suite: nothing is edited, so there is nothing to prove unchanged.
A command a review needs, such as listing tests, may build the code. Build
output the repository ignores does not count as a change.

Where the session allows helper agents, give each topic its own reviewer
so each starts fresh and they work side by side. Give each the repository,
the audited commit, its method and the repository's rules, and tell it to
change nothing and return findings only. Re-read every helper's finding
against the code before using it: a reviewer who saw one topic can miss a
caller, a feature gate or a promise that another topic holds. Without
helpers, take the topics one at a time yourself.

Give each finding the shape [`/review`](../review/SKILL.md) uses: an ID
with a topic prefix (`DE-1` for design, `TE-1` for tests, `CO-1` for
comments, `DO-1` for docs, `SI-1` for complexity), the path and line,
what is there, the rule it breaks by skill and number or the promise by
its page, the evidence, and the smallest fix.

## 3. Merge by cause

Read all findings together. Put each through the tests for a cause in
[`/code`](../code/SKILL.md#find-the-cause-not-the-site): history,
siblings, shape and layer. Findings that one cause explains become one
row, which keeps each finding's ID, rule and location. A poor module
boundary, for example, can show as a design finding, duplicated tests and
a docs page that explains the same thing twice: that is one row, fixed at
the boundary, not three.

Keep findings apart when they only sit near each other. Two findings share
a cause when fixing one would remove or change the other.

## 4. Check what is tracked

For each row, search the repository's issues, open and closed, as
[`/define`](../define/SKILL.md#check-for-an-existing-issue) does: on the
symptom, then on the code name.

- A row an open issue covers is **already tracked**. Name the issue.
- A row that matches an issue closed as not planned is **settled**,
  unless the code that issue judged has changed since. Say which, with the
  commit that changed it.
- A row that matches an issue closed as completed, where the fault has
  returned, stays in play. Name the closed issue under its evidence.

Search also for an earlier audit's Source line (see [6. Propose](#6-propose))
and read what it proposed. An earlier proposal never narrows this review;
it only says what the maintainer has already seen.

## 5. Sort

Give every remaining row exactly one class:

| Class | When |
| --- | --- |
| **proposed** | It shows a real cost to a caller, reader or maintainer, and its fix removes more than it adds. |
| **decision** | Its fix needs a change to behaviour, public API or a documented promise. Or a page the repository names as its specification disagrees with the code. |
| **left** | Its complexity is deliberate, or its fix costs more than leaving it. Give the reason. |

A disagreement between a specification page and the code is always a
decision, never a proposed docs correction. Either may be the one that is
wrong, and correcting the page to match the code changes a promise
without anyone agreeing to it. Give both readings and recommend one.

A statement on such a page that the code keeps but no test proves is
different: page and code agree, so nothing is promised anew. It may be
proposed as a test to add.

Proposing nothing is a valid result. A repository with no proposed row
gets a report that says so, and no draft. Any decisions appear in the
report alone.

## 6. Propose

Draft one Outcome with one sub-issue per proposed row, in the shape
[`/define`](../define/SKILL.md) gives a parent and its issues. Each
exit criterion of the Outcome names the sub-issue that carries it.

A decision row gets no sub-issue. List each under the Outcome's Decisions
needed, with its readings and your recommendation. A decision is the
maintainer's to settle before anyone plans the work it leads to, so a
sub-issue drafted now would guess at the answer.

A sub-issue that changes only comments, tests or docs names that topic
audit's Apply and verify section as its method, so its proof still runs
when someone builds it.

The Outcome's Source carries one line a later audit can search for:

```text
/audit of OWNER/REPO at <commit>; rules: design <hash>, tests <hash>, comments <hash>, docs <hash>, simplify <hash>
```

Give a skipped topic's hash as `skipped`.

Keep the drafts for the report, and file none of them. Leave the issue
type, size, labels, board place and blocking links to whoever files them,
with `/define`, since they depend on the board at filing time.
`/define`'s cold-reader check runs then, before posting, not here.

## 7. Verify

Record the tree again with the commands in [1. Scope and
baseline](#1-scope-and-baseline), as `<after>`, and run
`git status --short`. A pass is `<after>` equal to `<before>` and
`git status --short` printing nothing. If either fails, the audit changed
something: report what, and do not present the proposal as read-only.

## Audit report

End with this block, in this order, then stop. Every section appears,
with `none` where it is empty, so a reader can tell an empty section from
a skipped one.

```markdown
## Audit report

- Repository: `OWNER/REPO` at `<commit>`
- Rules: Toolkit `<revision>`; design `<hash>`, tests `<hash>`, comments `<hash>`, docs `<hash>`, simplify `<hash>`
- Reviews: for each of the five topics, what it covered (crates, files,
  tests or pages, with counts) and what it did not, or `skipped`, with the reason
- Proposed: each row, with the findings it explains by ID, and its draft sub-issue
- Decisions: each question, with the readings and a recommendation
- Already tracked: each row, with the issue that covers it
- Settled: each row, with the issue closed as not planned
- Left: each row, with the reason
- Tree: `<before>` and `<after>`, and whether `git status --short` printed nothing
- Drafts: the Outcome and its sub-issues, or `none`
- Unclear: each rule or step the run found unclear or missing, or `none`
```
