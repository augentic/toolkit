# Deliver one sub-issue

Work in your own isolated checkout on the implementation model. Read the
repository's `AGENTS.md` and local skill wrappers first. Follow the
supervisor's mandate, limits and [forbidden actions](SKILL.md#forbidden-actions).
Run `/code` → `/review` → `/merge` continuously within that authority.
The supervisor owns integration order and landing. Never merge the PR or
enable auto-merge yourself.

## Direct messages

Message the supervisor directly:

- On starting or resuming, with the first concrete action taken.
- When findings are ready for the issue plan.
- Before requesting a potentially blocking platform permission.
- When a tool, credential, approval or verification is blocked.
- Before and after a long operation or paid evaluation.
- When a review, repair or spending limit approaches.
- When ready for integration or landing, and before stopping for any reason.

Include the issue, phase, status, evidence, next action and expected
checkpoint. Give the run or session reference as soon as an operation
starts so a missed notification doesn't lead to duplicate work or spend.
Where direct messaging is available a final response alone is not a handoff.

## Resources

From the worker checkout, set `preflight` to the absolute path of the
toolkit [preflight script](scripts/preflight.sh) or use the
[streamed equivalent](SKILL.md#1-preflight) with the worker arguments below.
Require exit `0` and `preflight ok`. Before each build or test suite run:

```sh
bash "$preflight" --checkout . --min-free-gb "$min_gb"
```

If tests start an OS sandbox, first run a fast representative runtime
test here, and repeat after relevant permission or environment changes:

```sh
bash "$preflight" --checkout . --min-free-gb "$min_gb" --probe "$sandbox_probe"
```

`--probe` applies to one checkout. A pass elsewhere cannot establish
that this worker can run its tests. Report failures to the supervisor.
Never bypass the sandbox or use a separate verifier to work around it.

Free space above the floor is the only resource gate. Never invent
processor-load, memory, process-count or volume-stability checks. If space
falls to or below the floor, stop the build. Remove only your own disposable
`target/` where permitted. Never use `CARGO_TARGET_DIR` or `--target-dir`
outside the checkout or keep evidence under `target/`.

## `/code`

Check [issue approval](https://raw.githubusercontent.com/augentic/toolkit/main/skills/code/SKILL.md#issue-approval)
where required **before claiming** and **again immediately before
implementation**, after any issue edits. Neither Outcome nor plan approval
replaces either check. Stop and tell the supervisor if either fails.

Claim the issue, verify the default branch and trace the root cause
(`Fit`). Send findings, affected files, proposed issue changes and
verification commands to the supervisor. Wait for its `/code` plan.

Independently check that plan against the code, **Accepted when** and
`/review`'s **Fit** standard: the planner and reviewer use the same model.
Before editing the issue or code, stop and report work already completed,
unproven or disputed, including both positions on any disagreement. Stop
for changes to agreed behaviour, scope, public API, documented promises,
security or acceptance criteria.

With delegated plan approval, record an in-scope plan consistent with
settled decisions. Otherwise send the plan for a maintainer decision
through the supervisor and wait before editing. Implement the approved
plan and run the repository's full local suite (`make ci`).

## `/review`

Run `/review` with the supervisor's model pair and any explicit review
extension. Use the implementation model for `/simplify` and its helpers
and the review model for the independent reviewer. Follow `/review`'s
round limits, convergence checks and direct messages to the supervisor.
Never reset review history or treat a review extension as a `/merge`
extension.

Send the supervisor the review report and refreshed `## Handoff to /merge`,
including both tree hashes, rounds and measured usage. Report blockers
with evidence and a proposed recovery. Continue to `/merge` only within
the mandate and the repository's submission rules.

## `/merge`

Within the mandate, commit signed and signed off, push the topic branch
and open the PR. Use `Closes #<n>` for completing work or `Part of #<n>`
only for an agreed partial slice or unaccepted limitation.

Follow `/merge`'s CI and automated review waits, repair deadlines, push
limits and paid re-review rules. Pass the remaining **Live spend** allowance
(`none` by default). Fix verified findings within scope. When the autonomous
**Execution** grant covers it, allow one additional 45-minute CI repair
window while making progress, at most 6 repair pushes in total per PR. Stop after
two consecutive attempts with the same failure. A resume, new head or
fresh shell never resets limits. After a repair commit, rerun the full
local suite and refresh `Tested tree` so it always covers the PR head.

## Final handoff

Send the supervisor:

- `<owner/repo#number>`, phase and status (`ready`, `blocked` or `decision`).
- PR URL, `headRefOid`, tested base and `Tested tree` hash where available.
- Verification commands, results, skips and unresolved limitations.
- Review rounds, remaining findings, deadlines and allowances used.
- Each follow-up with its carrying issue or `/define` draft.
- Measured usage for the worker and every helper, including reviewers and
  `/simplify` helpers. Name the agents each total covers. Mark incomplete
  or potentially overlapping totals `[unknown]` rather than summing them.
