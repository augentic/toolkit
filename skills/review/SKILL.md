---
name: review
description: >-
  Simplify this thread's change, have a fresh reviewer judge it against its
  issue, approved plan and the repository's rules, fix only what must be
  fixed, and refresh the handoff for /merge. Use when the maintainer invokes
  /review after /code has implemented an issue.
disable-model-invocation: true
---

# Review a change

`/review` runs after `/code` has implemented an issue and before `/merge`.
It answers one question: does this change do what was agreed, by this
repository's rules? It does not ask whether the change could be written
differently. A review that finds nothing to fix is a good result.

Invoking `/review` authorizes the reviewer agent in step 2, edits within
the change's approved scope, and the edit to the issue that step 3 makes
when the maintainer's answer to a decision changes it. It does not
authorize any other edit to the issue, committing or pushing.

## 0. Gather the inputs

Find these in this thread, or in its parent if this is a subthread:

- the issue: its body, its **Accepted when** items and its Scope
- the plan the maintainer approved under `/code`
- the latest `## Handoff to /merge` block, and the base SHA it names

If the change came from `/code` and you cannot find the plan or the
handoff, ask rather than rebuilding them. For work that never went through
`/code`, review against the issue alone and say so in the report. If the
handoff is **blocked** by an in-scope failure, stop: that is `/code`'s to
fix before a review.

## 1. Simplify

If the handoff carries a budget, [measure this review](https://raw.githubusercontent.com/augentic/toolkit/main/skills/deliver/budget.md#measure-and-compare)
from here, including `/simplify`, its helpers, the reviewer and any fixes.

Load the `simplify` skill and run it in **change** scope. Its rules hold
in full. Behaviour does not change, tests are not weakened, and bugs are
reported, not fixed. Its baseline is the repository's full local suite:
the command `AGENTS.md` names for verifying an implementation, which is
`make ci` in repositories that use the toolkit's shared tasks. If it names
none, run the checks CI runs and say which. A run recorded in the handoff,
with no edit since, serves. A failure the handoff records as **also fails
on base**, or a suite it records as **not run locally**, carries into the
report and handoff as `/code` reported it. Any other baseline failure
stops the review: the change is not ready for one.

Keep its report. Pass the bugs it lists under "Seen and left" to the
reviewer as leads, and its skipped findings so the reviewer does not raise
them again.

## 2. Independent review

Start one helper agent as the reviewer. It must be read-only and work in
its own copy of the checkout, so it can neither change the work under
review nor see edits made after it starts. `/code` leaves the change
uncommitted, so the copy must hold this working tree exactly, staged,
unstaged and untracked files included. Use the session's reviewer
profile where it has one. Run it on the model the maintainer names, or
else the one the session configures for review. That model must not be
the one that wrote the code, because a reviewer on the author's model
shares the author's blind spots. If it would be, say so and ask which
model to use. If the session cannot start such a reviewer, say so and ask
the maintainer how to proceed. Do not review the change yourself in its
place.

The reviewer does not inherit this conversation. Give it a self-contained
prompt with:

- the repository, the base SHA, and the commands that show the change
  (`git diff <base>` and `git status --short`), with their output in this
  checkout, so the reviewer can confirm its copy holds the same change
  before judging it, and stop and say so if it does not
- the issue link, its **Accepted when** items, and the approved plan,
  pasted in full
- the issue's **Specification** section, where it has one, pasted in full,
  with the replaced wording and the test its agent instructions give for
  each statement
- the simplify report's applied findings, its leads and its skipped
  findings
- the rubric below, pasted in full

### Rubric

Judge the change against these standards, in this order:

1. **Agreement.** The issue's **Accepted when** items and the plan's
   steps and decisions. Every line of the diff must trace to a plan step,
   or to a finding the simplify report lists as applied. A line that
   traces to neither is a finding.
   Where the issue has a **Specification** section, each `adds` or
   `changes` statement is on its page and the test the issue names for it
   exercises it, and each `removes` statement is gone from its page. Where
   the issue says no test can see the statement, the check it names stands
   in. A miss is must-fix. A statement on its page in other words that
   mean the same is no finding, and is listed as reworded. A statement
   whose meaning differs from its entry, or a change to a statement of the
   specification that the section does not list, is a decision.
2. **Repository rules.** `AGENTS.md` and the docs it links: its
   invariants, code style and testing rules, and its map of modules or
   crates with their dependency direction, wherever the repository states
   them. Name the sections you checked. A rule the repository does not
   state is not a standard, so its absence is not a finding.
3. **Topic rules.** For each topic the diff touches, read the repository's
   skill before judging it: `design` for modules, public items and
   dependencies, `comments`, `tests`, and `docs`. Behaviour the diff adds
   or alters that a user can observe, and that no page states, is must-fix
   under `docs` rule 8.
4. **Correctness.** Wrong results, missed error paths, panics in
   production code, broken invariants, behaviour with no test.
5. **Fit.** Is the defect fixed where it is caused? Look for a special
   case for one caller in shared code, a flag threaded through layers, a
   value converted back and forth, a suppressed lint, a duplicate of an
   existing facility, or a second way to do one thing. Look too for
   anything built for a case that no **Accepted when** item or current
   caller needs (`design` rule 13). If the plan approved it, it is a
   decision, because the plan itself looks wrong.

Report each finding as: ID, class, path and line, what is there, the
standard it breaks (cite the **Accepted when** item, the `AGENTS.md`
section, or the skill and rule number), the evidence (code, a failing
command, a search), and the smallest fix.

Classes:

- **must-fix**: breaks one of the standards above, with evidence.
- **decision**: fixing it would change behaviour, scope, public API, a
  documented promise or an **Accepted when** item, or the plan itself
  looks wrong.
- **follow-up**: a real improvement the standards do not require for this
  issue, or a problem in code the change does not touch.

Do not report preferences. An alternative that no standard requires is not
a finding. Change nothing. Read-only commands and focused tests are fine.
Return the findings, the standards you checked, what you did not review,
and a verdict: "no must-fix findings", or the number of must-fix findings.

## 3. Decide and fix

Check every finding against the code yourself. The reviewer read the
change cold and can be wrong. Give each finding a verdict:

| Finding | What happens to it |
| --- | --- |
| must-fix, confirmed | Fix it with the smallest change inside the plan. If the fix would go beyond the plan, it is a decision. |
| decision | Do not fix it. Finish the other findings, then ask it under **Needs you** with your recommendation. If the maintainer's answer changes what a statement of the specification means, or an **Accepted when** item, update the issue with `/define` before you fix it, as `/code` does when a plan changes the issue. Then have the same reviewer check that fix diff in one extra round, as step 4 does, and repeat step 5. |
| follow-up | List it and give it a carrying issue as `/code` step 6 does: an open issue, or a `/define` draft for the maintainer to file or drop. Do not apply it. |
| rejected | List it with the evidence that contradicts it. |

Before changing a test, a comment, docs or a module boundary, load that
topic's skill.

## 4. Re-review the fixes, once

If step 3 changed code, send the same reviewer the fix diff. Ask
it to confirm that each must-fix is resolved and that the fix diff, and
only the fix diff, adds no new must-fix. There are at most two review
rounds. If must-fix findings remain after the second round, or you and the
reviewer disagree, stop and give both positions under **Needs you**. Do
not loop.

## 5. Verify and hand off

If steps 3 and 4 changed nothing, simplify's final suite run and handoff
stand. Otherwise run the full local suite from step 1 on the final tree
and record the tree hash the way `/code` does. Report:

```markdown
## Review report

- Change: issue, base `<SHA>`, reviewer model, rounds used
- Simplify: what it applied, in one line each, or none
- Fixed: each must-fix by ID, and how
- Rejected: each finding with its evidence, or none
- Issue changes: each edit this review made to the issue, with the decision behind it, or none
- Follow-ups: each one, with any `/define` draft, or none
- Out of plan: diff lines no plan step or applied simplification explains, or none
- Reworded: each statement of the specification that merged in other words, quoted as agreed and as written, or none
- Checks: each command run on the final tree, with its result
- Not reviewed: paths, features or targets not covered
```

Follow it with a `## Handoff to /merge` block, following `/code`'s rules for
each line. Copy `Fit:` unchanged. If there is a `Budget:`, preserve it and
append this review to `Measured:` even if the tree did not change.
`Tested tree` and `Checks` come from this step. Add to its
`Drift:` line each reworded statement the previous handoff missed, and to
its `Follow-ups:` line each follow-up this review or its simplify run lists,
held to the same rule. The status is **ready** only when no decision is open,
no must-fix is unresolved, each follow-up is settled as `/code` step 6
requires, and the suite passed on the final tree. Where the repository
requires independent issue approval, it is ready only once `/code`'s
approval check passes on the issue as it now reads, even if this review
did not edit it. Otherwise it is **blocked**, with the reason. Leave the
change uncommitted.

After the handoff, end with `## Needs you`, numbered: each decision, each
disagreement from step 4 and each `/define` draft to file or drop, with
your recommendation and one reason; or "Nothing". Ask nothing anywhere else
in the response, and do not relay the reviewer's report in place of this one.
