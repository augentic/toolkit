---
name: review
description: >-
  Simplify this thread's change, have an independent reviewer judge it
  against its issue, approved plan and repository rules, resolve confirmed
  findings and refresh the handoff for /merge. Use when the maintainer
  invokes /review after /code or under an authorized /deliver mandate.
disable-model-invocation: true
---

# Review a change

`/review` runs after `/code` has implemented an issue and before `/merge`.
It answers one question:

**Does this change do what was agreed, correctly, in the simplest form
that fits this repository?**

It does not ask whether the change could be written differently, whether
the reviewer would have designed it another way, or whether the issue
could have addressed a larger problem. A review that finds nothing to
fix is a good result.

The implementation agent owns the change and its verification. The
independent reviewer owns the assessment. Neither substitutes for the
other.

Read the repository's `AGENTS.md` first. Repository rules win over this
runbook. Read [the reviewer instructions](rubric.md) and [the report and
handoff](report.md) in full before starting. Resolve relative links from
this file's folder in the toolkit, not from a repository wrapper.

Invoking `/review` authorizes:

- Simplification within the approved change.
- An independent reviewer agent.
- Repairs to confirmed findings within the approved scope.
- Verification of the resulting change.
- An issue edit through `/define` when a maintainer's decision changes
  the specification or acceptance criteria.

It does not authorize unrelated issue edits, scope expansion, committing,
pushing, opening a pull request, merging or additional paid evaluation.

Under `/deliver`, inherit the supervisor's mandate, selected models,
settled decisions, spending allowances and applicable limits. Never infer
additional authority from the review itself.

## Non-negotiable rules

1. Review against the agreed change, not an imagined larger solution.
2. Require evidence for every finding.
3. Fix the underlying defect, not just the example that exposed it.
4. Preserve independent review throughout the repair cycle.
5. Do not weaken tests or verification to obtain a passing result.
6. Do not introduce speculative functionality through review repairs.
7. Do not dismiss an unresolved must-fix to satisfy a round limit.
8. Do not declare a tree reviewed or tested without evidence.

## 0. Gather the inputs

Find these in this thread, or in its parent if this is a subthread:

- The issue, its current body, Scope and **Accepted when** items.
- Its **Specification** section, where present.
- The plan approved under `/code`, including its **Fit** assessment.
- The latest `## Handoff to /merge` block and the base SHA it names.
- The repository's applicable instructions and topic skills.
- Existing maintainer decisions and explicitly accepted limitations.
- The selected implementation and review models.
- Any applicable delivery mandate, review extensions and budget.

Use the current issue and the approved plan together. Identify substantive
differences before proceeding. If the change came from `/code` and the
approved plan or handoff cannot be found, ask for the missing input
rather than reconstructing it.

For work that never went through `/code`, review against the issue alone
and say so in the report. Establish the verified base and intended scope
before reviewing.

If the handoff is blocked by an in-scope implementation failure, stop.
That is `/code`'s responsibility to resolve before review.

Do not treat a missing human approval, an unrelated baseline failure or
an unavailable local check as evidence that the implementation is wrong.
Preserve the distinction and apply the repository's submission rules.

### Establish the review boundary

Identify what behaviour must change and what must remain unchanged,
which acceptance criteria this change owns, cases the plan excludes,
applicable public contracts and documented promises, settled decisions
and what constitutes sufficient evidence of correctness.

Use these boundaries throughout the review. A finding does not become
in scope merely because a reviewer discovered it while reading the change.
An explicitly accepted limitation is not a finding unless the evidence
shows it violates a mandatory repository rule, an acceptance criterion
or another commitment that was not explicitly superseded.

## 1. Simplify

If the handoff carries a budget, [measure this review](https://raw.githubusercontent.com/augentic/toolkit/main/skills/deliver/budget.md#measure-and-compare)
from here, including `/simplify`, its helpers, independent review,
repairs and verification.

Load the `simplify` skill and run it in **change** scope. Under `/deliver`,
use the implementation model for simplification and its lens helpers.
The independent reviewer is a separate agent on the review model.

The simplification rules apply in full:

- Behaviour does not change.
- Tests and assertions are not weakened.
- Bugs are reported, not fixed during simplification.
- Unrelated code is left alone.
- Existing repository facilities are preferred over new abstractions.

### Baseline

Use the repository's full local implementation verification suite.
Run the command `AGENTS.md` names, normally `make ci` in repositories
using the toolkit's shared tasks. If the repository names no command,
run the checks CI runs and report which ones.

A passing run recorded in the handoff serves as the baseline when the
working tree still matches its tested tree. A failure recorded as
**also fails on base**, or a suite recorded as **not run locally**,
carries into the review report and handoff exactly as `/code` reported it.
Any other baseline failure stops the review. The implementation is not
ready for independent review.

### Simplification output

Keep the simplification report. Pass the following to the reviewer:

- Applied findings and their reasons.
- Bugs under **Seen and left** as leads to investigate.
- Skipped findings and their reasons.
- Decisions and accepted limitations.
- Verification results.

Do not reopen a skipped preference without new evidence of a violated
standard. Record the resulting tree hash before independent review,
using the temporary index procedure in
[`/code` step 6](https://raw.githubusercontent.com/augentic/toolkit/main/skills/code/SKILL.md#6-hand-off-to-review-and-merge).

## 2. Independent review

Start one fresh, read-only reviewer agent in its own isolated copy of
the checkout. The reviewer must not be able to modify the implementation
or observe subsequent edits inadvertently.

Use the session's reviewer profile where it has one. Run it on the model
the maintainer names, the model selected by the `/deliver` supervisor,
or otherwise the model configured for review.

The reviewer model must be distinct from the model that wrote the code,
not an alias of it. If the configured model is unsuitable or unavailable,
report the limitation. Do not silently substitute another model or review
the change yourself in place of the independent reviewer. Under `/deliver`,
send the limitation to the supervisor.

### Verify the review copy

`/code` leaves the change uncommitted. The review copy must therefore
contain the intended working tree, including staged, unstaged and
untracked files belonging to the change.

Give the reviewer:

- The repository and verified base SHA.
- The tree hash under review.
- The commands that show the change, including `git diff <base>` and
  `git status --short`, and their relevant output.
- The contents or equivalent diff of intended untracked files.

Have the reviewer confirm that its copy represents the same change
before judging it. If the copies differ, stop and reconcile the
discrepancy. A review of a stale or incomplete tree is not a review
of the implementation.

Do not change the implementation while a review of that tree is
outstanding. If an external edit occurs, reconcile it explicitly before
relying on the review.

### Reviewer instructions

The reviewer does not inherit this conversation. Give it a self-contained
prompt containing:

- The issue link, Scope and **Accepted when** items in full.
- The approved plan and its **Fit** assessment in full, or the explicit
  issue-only review boundary if there was no `/code` plan.
- The issue's **Specification** section, where present, including
  replaced wording and the test or check named for each statement.
- Relevant maintainer decisions and accepted limitations.
- The simplification report.
- The repository's applicable instructions and topic skills.
- The review boundary established in step 0.
- [Steps 3 and 4: review rubric and finding requirements](rubric.md)
  in full, including the independent review return format.

Do not tell the reviewer what verdict is expected or ask for a minimum
number of findings.

## 5. Decide and fix

The implementation agent checks every finding against the actual code,
issue, approved plan and evidence. The reviewer read the change
independently and can be wrong. Give every finding a disposition:

| Disposition | Action |
| --- | --- |
| Confirmed must-fix | Apply the smallest correct change within the approved scope. |
| Decision | Do not implement without the required authority. |
| Follow-up | Record it with its carrying issue or a `/define` draft. Do not implement it here. |
| Rejected | Record the evidence that contradicts the finding. |
| Duplicate | Refer to the finding that resolves the same underlying defect. |

Never accept a finding solely because the reviewer raised it. Never
reject one solely because it is inconvenient, expensive or absent from
the original example.

### Confirmed must-fix

Fix the underlying rule rather than adding a special case for each
counterexample. Group repairs with a common cause in one coherent change.
If the smallest correct repair would exceed the approved scope, stop
that repair and classify it as a decision.

Before editing a test, comment, documentation page, public item or module
boundary, load the applicable topic skill. Add or strengthen regression
evidence where the repository requires it. Preserve existing passing
behaviour and tests. Do not remove assertions, narrow coverage or weaken
a contract to make a finding disappear.

### Decisions

Complete independent, authorized repairs before escalating decisions.
For each unresolved decision provide the original agreement, the evidence
that challenges it, the alternatives, your recommendation and its consequence.

Under `/deliver`, send this directly to the supervisor. The supervisor
checks existing authority and settled decisions before involving the
maintainer. Outside `/deliver`, present the decision under **Needs you**.

If the maintainer's answer changes the meaning of a specification
statement or an **Accepted when** item, update the issue through `/define`
before implementing it, as `/code` requires when a plan changes the issue.
Recheck any mandatory independent issue approval after the edit and
before resuming implementation. Do not infer that a design decision
also authorizes a previously unapproved issue revision.

### Follow-ups

Use `/code` step 6 to identify a carrying issue. A follow-up needs an
appropriate open issue that remains open when this change lands, or an
explicit decision to drop it. Where no issue carries it, prepare a
`/define` draft for the maintainer to file or drop. Do not file it
without authority or implement it as an incidental review repair.

Under `/deliver`, send waiting drafts to the supervisor with the
handoff. They do not independently block the issue's PR where `/code`
permits the supervisor to carry them.

### Rejected findings

Give the reviewer the contradictory evidence. Where the reviewer accepts
the evidence, record the rejection and move on. Where a substantive
disagreement remains about an applicable requirement or demonstrated
failure, preserve both positions and escalate it. Do not repeatedly
debate preferences or replace a reviewer to obtain a more favourable verdict.

## 6. Re-review and convergence

A review round is one independent assessment of the original change or
a subsequent repair diff. The first round reviews the entire approved
change. Each subsequent round reviews:

- The repairs since the preceding reviewed tree.
- Whether previously confirmed findings are resolved.
- Whether the repair introduces a new violation.
- Any previously disputed finding for which new evidence was supplied.

Do not restart a full review of unchanged code in every round.

### Preserve the reviewer

Use the same independent reviewer throughout the repair cycle.
After a repair, provide:

- The previous reviewed tree hash.
- The new tree hash.
- The exact incremental diff, including new files.
- The disposition of each previous finding.
- Any new evidence or authorized decision.
- Relevant verification results.

An isolated reviewer does not automatically see subsequent edits. Supply
the complete repair diff or an independently verifiable updated snapshot.
Have the reviewer confirm it has enough current information to assess
the repairs. Never treat an assessment of stale code as confirmation.

If the reviewer becomes unavailable, report the problem. Where an
equivalent replacement is authorized, provide it the complete review
history and current change. Preserve all previous findings and round
counts.

### Default review allowance

By default, allow two rounds:

1. Independent review of the implementation.
2. Independent confirmation of repairs.

If no repair is needed, finish independent review after the first round
once the completion conditions below hold. If the second round identifies
unresolved must-fix findings and no extension applies, stop with the
findings and a recommendation for the next action.

Repairs after a maintainer decision or a defect found by the final suite
still need independent review. Neither grants another round. If no round
remains, request an explicit extension before repairing, alongside the
decision when possible. Under `/deliver`, check the mandate first and
route any outstanding request through the supervisor.

### Authorized review extensions

When the maintainer explicitly authorizes additional rounds, directly
or through a `/deliver` mandate, continue without repeatedly asking for
permission while all of the following hold:

- The findings are supported by evidence.
- The repairs remain within the approved scope.
- Previously identified defects are being resolved.
- The change is converging towards the agreed result.
- The applicable time, spending and review allowances permit another round.
- No unresolved decision prevents the repair.

Authorization for additional rounds removes the default numerical limit
only. It does not authorize additional scope, paid re-reviews, expanded
live evaluation, weaker verification or changes to `/merge` limits.

### Assess convergence

After each repair round, compare the findings with the previous round.
Record:

- Findings resolved.
- Findings remaining.
- New findings introduced by the repair.
- Any repeated underlying failure.
- Whether the repair simplified or complicated the solution.

Continue when the evidence shows meaningful progress. A new demonstrated
failure within the supported contract can justify another authorized
round even if the raw finding count has not decreased.

Stop and escalate when:

- The same material failure persists through two consecutive repair
  attempts without meaningful progress.
- A repair repeatedly reintroduces a previously resolved failure.
- Author and reviewer maintain a substantive disagreement.
- A proposed repair requires a new architectural or product decision.
- Review suggestions progressively expand the supported contract.
- The implementation is accumulating exceptions instead of resolving
  the underlying defect.
- An applicable allowance is exhausted.
- Independent review can no longer be established.

Do not confuse additional examples of an unsupported case with new
must-fix findings. When convergence fails, reconsider the underlying
rule and recommend a direction. Do not continue applying increasingly
narrow patches. Never declare unresolved must-fix findings acceptable
simply because a review limit was reached.

### Completion condition

Independent review is complete when:

- Every confirmed must-fix has been resolved and independently checked.
- The repair diff introduces no new must-fix.
- Every substantive disagreement is settled.
- Every decision affecting the implementation is resolved.
- The final reviewed tree is identified.

A follow-up outside the approved scope is not a reason to continue the
repair cycle.

## 7. Verification

Verify the final implementation, not an earlier version of it.
If simplification's final suite passed and no subsequent edit changed the
tree, reuse that result. Otherwise run the full local suite established
in step 1 on the final tree. Record the tree hash using `/code`'s procedure.
Focused tests during repairs do not replace the required final suite.

Confirm:

- The tested tree matches the reviewed tree.
- Every acceptance criterion this change owns has evidence.
- Required regression tests pass.
- Existing required checks have not been weakened.
- Each remaining limitation is recorded accurately.
- No unresolved must-fix or implementation decision remains.

An edit after verification invalidates the previous tested tree.
Reverify the changed tree and independently review any substantive
unreviewed diff. If the final suite exposes an in-scope defect, return
to step 5. Preserve the review history, round count and remaining allowances.

If an unrelated failure is demonstrably present on the base, report it
as **also fails on base** with evidence. If a check cannot run, report
it as **not run locally** with the exact reason and any checks run instead.
Neither is a pass. Apply the repository's verification and submission
rules without silently substituting a weaker check.

### Independent issue approval

Where the repository requires independent issue approval, follow
[`/code`'s issue approval rules](https://raw.githubusercontent.com/augentic/toolkit/main/skills/code/SKILL.md#issue-approval)
against the issue as it currently reads, even if this review did not
edit it. Never apply or renew an independent approval label on behalf
of a human.

Reuse a previous self-approval confirmation only where `/code` permits
it for the identical approval record. A changed or invalidated approval
requires the applicable fresh check and authorization. Neither a passing
review nor an existing delivery mandate replaces this requirement.

## 8. Supervision under `/deliver`

During an active `/deliver` session, the implementation worker owns
completion of the review. The supervisor owns forward progress.
Send the supervisor a direct message:

- When independent review starts.
- When a reviewer or required verification cannot run.
- Before entering a potentially blocking permission request.
- When the default review allowance is approaching exhaustion.
- When additional authorized rounds are needed.
- When convergence fails.
- When a decision or substantive disagreement remains.
- When review and final verification finish.

For each additional round, summarize resolved, remaining and new must-fix
findings and the next action. Never send the maintainer to a reviewer
thread or ask them to relay instructions. Continue an already authorized
in-scope action without waiting for another acknowledgement.

A reviewer finishing its turn is not evidence that review passed. Read
its findings and verdict before advancing. If a handoff is missing,
inspect the existing review evidence before requesting another assessment.
Never repeat a paid operation or create a duplicate reviewer merely to
recover a missed notification.

When blocked, send the supervisor the specific cause, evidence,
recommended recovery action and authority required. When ready, send
the review report, refreshed handoff, reviewed and tested tree hashes,
round count and measured usage. Proceed to `/merge` only where the
existing mandate authorizes it. Review grants no additional Git authority.

## 9. Report and hand off

Apply the [ready or blocked criteria](report.md#ready-or-blocked).
Use the [review report, handoff and Needs you templates](report.md).
Leave the issue open and the change uncommitted. Publishing belongs to
`/merge` under its own authorization.

## Before finishing

- [ ] The review assessed the actual approved change.
- [ ] The reviewer was independent of the implementation model.
- [ ] Every must-fix had evidence and an applicable standard.
- [ ] Every finding has a disposition.
- [ ] Repairs stayed within the agreed scope.
- [ ] Every substantive repair received independent review.
- [ ] Review extensions were authorized and made measurable progress.
- [ ] No unsupported case silently expanded the contract.
- [ ] The final tested tree matches the reviewed implementation.
- [ ] Approval and submission prerequisites have been checked.
- [ ] The handoff and outstanding decisions are accurate.
- [ ] The supervisor has received the handoff where applicable.

If an applicable item cannot be confirmed, explain the gap rather than
claiming completion.

**The purpose of review is confidence in the agreed change, not the
maximum number of findings or the maximum number of review rounds.**
