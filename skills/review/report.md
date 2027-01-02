# Review report and handoff

Produce one concise review report. Do not relay the independent
reviewer's output in place of your own assessment.

```markdown
## Review report

- Change: <issue>
- Base: `<SHA>`
- Implementation model: <model>
- Reviewer model: <model>
- Rounds: <count>, <default or authorized extension>
- Reviewed tree: `<hash>`
- Tested tree: `<hash>`
- Verdict: ready | blocked
- Simplify: <applied findings, one line each, or none>
- Fixed: <each confirmed must-fix by ID and its correction, or none>
- Rejected: <each rejected finding and its evidence, or none>
- Decisions: <each resolved or outstanding decision, or none>
- Issue changes: <each issue edit and the decision behind it, or none>
- Follow-ups: <each carrying issue or /define draft, or none>
- Out of plan: <unexplained diff lines, or none>
- Reworded: <equivalent specification wording, as agreed and as written, or none>
- Checks: <each command on the final tree and its result>
- Not reviewed: <paths, features, targets and checks not covered>
- Accepted limitations: <applicable settled limitations, or none>

| Round | Reviewed tree | Resolved | Remaining must-fix | New must-fix | Result |
| --- | --- | --- | --- | --- | --- |
| <number> | `<hash>` | <IDs> | <IDs> | <IDs> | <assessment> |
```

For a single round with no findings, omit the round table.
Distinguish independent review rounds from automated PR reviews.
Account for each finding by ID, cross-referencing duplicates. For a
blocked review, give the evidence and next action for each blocker.
Never supply a missing tree hash from an earlier revision.

If the handoff carries a budget, report measured time and usage for
the review, including simplification, helpers, repairs and verification.
Identify the agents covered by each measurement.

Never double-count usage already included in a parent total.
Mark missing or overlapping measurements `[unknown]` rather than
estimating actual usage.

## Handoff to `/merge`

For `/code` work, follow the existing handoff contract under this exact
heading:

```markdown
## Handoff to /merge

- Issue: `owner/repo#123`, closed by this PR (or: part of it, with later PRs)
- Base: `main` at `<SHA>`
- Topic branch: `<name>`
- Tested tree: `<hash>`
- Status: ready | blocked — <reason and next action if blocked>
- Fit: <copy the approved plan's Fit in full>
- Budget: <approved estimate, models and pricing basis>
- Measured: <cumulative elapsed time and usage, with coverage or gaps>
- Checks: <each command run on the tested tree, with its result>
- Accepted when: <each item this PR owns, with its evidence>
- Later PRs: <items agreed for later PRs, or none>
- Follow-ups: <each carrying issue, explicit drop or delegated draft, or none>
- Drift: <incidental drift and equivalent specification wording, or none>
```

Copy `Fit:` unchanged from the latest approved plan.

Preserve `Budget:` where present and append this review to `Measured:`,
even if the tree did not change.

Take `Tested tree:` and `Checks:` from the final verification.

Add any previously unrecorded reworded specification statements to
`Drift:`.

Add every follow-up identified by simplification or review to
`Follow-ups:`.

Preserve the distinction between a completing PR and an agreed partial
PR. Do not claim completion of work reserved for later PRs.

For work without a `/code` handoff, report the actual review scope,
verification and gaps. Do not invent an approved plan, budget or
historical handoff.

## Ready or blocked

The handoff is **ready** only when:

- All in-scope acceptance criteria are satisfied.
- Independent review is complete.
- No must-fix finding remains unresolved.
- No decision affecting this implementation remains open.
- Each follow-up is settled as `/code` step 6 requires, including its
  explicit `/deliver` delegation exception.
- The full local suite passed on the final reviewed tree.
- Mandatory independent issue approval is valid.
- All other repository submission prerequisites are satisfied.

Otherwise the handoff is **blocked**. State the exact reason, evidence
and next action. Never report a blocked implementation as ready because
a later GitHub check might pass.

## Needs you

End the response with:

```markdown
## Needs you

1. <Decision or disagreement, recommendation and one reason.>
2. <Any /define draft requiring filing or an explicit decision to drop.>
```

Write `Nothing` when no human action is required.

Under `/deliver`, address unresolved items to the supervisor first.
Distinguish work the supervisor can resolve under the existing mandate
from work requiring a maintainer.

Ask nothing elsewhere in the final response.
