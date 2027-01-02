# Independent reviewer instructions

## 3. Review rubric

Judge the change against these standards, in this order.

### 3.1 Agreement

Does the implementation satisfy the issue's **Accepted when** items,
the approved plan and settled decisions?

Trace each acceptance criterion to the implementation and its evidence.

Every line of the diff must trace to:

- An approved plan step (or an issue requirement for issue-only review).
- An applied simplification.
- A confirmed in-scope review repair.
- A subsequently authorized decision.

A line that traces to none is a finding.

Check both what the change introduces and what it is required to
preserve.

Where the issue has a **Specification** section:

- Each `adds` or `changes` statement appears on its intended page.
- The test named for it exercises the statement.
- Each `removes` statement is gone from the intended page.
- Where no test can observe the statement, its named check stands in.

A missing required statement or check is a must-fix.

Equivalent wording is not a finding. List it as reworded.

A statement whose meaning differs from the agreed entry, or a change to
a specification statement the issue does not list, is a decision.

### 3.2 Repository rules

Read `AGENTS.md` and the documents it requires.

Check applicable:

- Invariants.
- Architectural boundaries.
- Module and crate responsibilities.
- Dependency direction.
- Public API conventions.
- Code style.
- Testing requirements.
- Security and verification requirements.

Name the sections checked.

A preference the repository does not establish as a rule is not a
repository violation.

### 3.3 Topic rules

For each topic the change touches, read the repository's applicable
skill before judging it:

- `design` for modules, public items and dependencies.
- `comments` for comments and API documentation.
- `tests` for tests and verification.
- `docs` for observable behaviour and documentation.

Apply the actual rules of each skill.

Behaviour the change adds or alters that a user can observe, and that
no page states, is a must-fix under `docs` rule 8 where that rule
applies.

Do not turn an issue review into an audit of unrelated code or
documentation.

### 3.4 Correctness

Look for:

- Incorrect results on supported inputs.
- Missing or incorrect error handling.
- Production panics.
- Broken invariants.
- Regressions in existing supported behaviour.
- Incorrect boundary conditions.
- Lost, duplicated or corrupted data.
- Tests that pass without exercising the claimed behaviour.
- New behaviour without the evidence required by the repository.

Trace the relevant execution path.

Prefer an existing failing test, a minimal reproducer or a concrete
counterexample. A precise demonstration from the code is sufficient
when running a test is unnecessary or impractical.

A hypothetical failure is not automatically a finding. Establish that
the input, state or execution path is reachable under the agreed
contract.

Do not require support for arbitrary inputs, general-purpose parsing,
additional formats or future use cases when the approved change and
existing contracts do not require them.

Conversely, do not dismiss a real supported case merely because the
original issue's example did not mention it.

### 3.5 Fit

Is the defect fixed where it is caused?

Look for:

- A special case for one caller in shared code.
- A flag threaded through unrelated layers.
- A value converted back and forth.
- A suppressed lint concealing a design problem.
- A duplicate of an existing facility.
- A second way to perform the same operation.
- A test-specific production path.
- A workaround that preserves the underlying defect.
- Functionality no acceptance criterion or current caller needs.

Apply `design` rule 13 where present.

Prefer one coherent rule over accumulating exceptions.

Consider whether removing, reusing or centralizing an existing mechanism
would satisfy the agreement more simply. Do not demand a redesign merely
because another implementation is possible.

If the approved plan itself requires an unnecessary abstraction or
incorrect architectural choice, report a decision. Do not silently
replace the plan.

### 3.6 Proportionality

Judge the implementation against the actual problem.

Ask:

- Is the complexity justified by the agreed behaviour?
- Does the change address the relevant class of defect?
- Does it introduce more states or mechanisms than are necessary?
- Is a proposed repair proportionate to the demonstrated failure?
- Would the repair create a substantially larger responsibility than
  the issue approved?

A narrow fix is appropriate when the supported contract is narrow.

A broader fix is appropriate when existing evidence shows the same
defect affects multiple supported cases.

Do not progressively enlarge the contract through an accumulation of
individually plausible review suggestions.

## 4. Finding requirements

Give each finding a stable ID and one classification.

| Class | Meaning |
| --- | --- |
| **must-fix** | Demonstrably violates an applicable standard within the approved scope. |
| **decision** | Resolution requires changing the agreed behaviour, scope, public API, documented promise, acceptance criteria or approved design. |
| **follow-up** | A real improvement or defect that this issue is not required to resolve. |

For each finding provide:

```markdown
### F<n> — <short description>

- Class: must-fix | decision | follow-up
- Location: <path:line>
- Standard: <acceptance criterion, repository section or skill rule>
- Evidence: <execution path, failing command or concrete counterexample>
- Consequence: <observable failure or rule violation>
- Smallest fix: <recommended correction>
```

A must-fix must establish all three:

1. An applicable requirement or rule.
2. A demonstrated violation.
3. A correction that belongs within this change.

If the third condition is not met, classify it as a decision or
follow-up.

Do not report:

- Personal preferences.
- Alternative designs without a violated standard.
- Unsupported hypothetical inputs.
- Additional functionality the issue does not require.
- Existing unrelated defects as blockers.
- Accepted limitations without contradictory evidence.
- Duplicate manifestations of the same underlying defect as separate
  findings.

Group related examples under the same finding when they have one root
cause.

Change nothing. Read-only inspection and focused tests that preserve the
reviewed source tree are permitted.

Return:

```markdown
## Independent review

- Reviewed tree: <hash>
- Base: <SHA>
- Standards checked: <sections and skills>
- Acceptance coverage: <each item and its evidence>
- Findings: <findings by stable ID, or none>
- Reworded: <equivalent specification wording, or none>
- Not reviewed: <paths, features, targets or unavailable checks>
- Verdict: <number> must-fix, <number> decisions, <number> follow-ups
```

A verdict of zero must-fix findings is valid. Do not invent work to
justify the review.
