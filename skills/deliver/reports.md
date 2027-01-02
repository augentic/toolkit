# Outcome reports

Use the [shared budget rules](budget.md). Mark unavailable measurements
`[unknown]` with the reason, not zero.

## Budget preview

```markdown
## Delivery budget: <Outcome>

- Expected: <elapsed> elapsed, <agent effort>, <inference cost>; recommended budget: <amount>
- Models: implement <model>; planning and review <model>
- Scope: <required count, peak workers, exit criteria covered, optional issues skipped>
- Confidence: <level and reason>; evidence, assumptions and exclusions: <sources, unverified checks and waits>
- Gaps: <external blockers, decisions, permissions, landing modes and risks>
- Pricing: <basis, dated rates and sources>

| Scenario | Elapsed | Inference cost | Review rounds and other assumptions |
| --- | --- | --- | --- |
| <optimistic / expected / conservative> | <duration> | <amount> | <assumptions> |

| Expected schedule | Issues and dependencies | Start → finish | Cost |
| --- | --- | --- | --- |
| <planning, each issue, verification> | <refs and work> | <offsets> | <amount> |

| Role and phase | Model | Active time | Input / cache / output tokens | Cost |
| --- | --- | --- | --- | --- |
| <phase> | <model> | <duration> | <counts> | <amount> |

This preview claimed no work, started no workers and authorized no spend.
```

## Delivery report

Give the full report in the supervisor thread. Within the mandate, post
one comment on the Outcome for any status, **omitting the entire
Supervision and friction section**. That section concerns the session,
not the Outcome. Update this delivery's existing comment if present,
retaining its start date and Expected figures. Comment nowhere else as
supervisor: each issue's closing PR already records its work.

```markdown
## Delivery report: <Outcome>

- Status: verified | paused | stopped, <start date> to <end date>
- Models: implement <model>; planning and review <model>
- Outcome checks: <integrated reviewer model, or single-PR check; what was not checked and why>

| Metric | Expected | Actual | Difference |
| --- | --- | --- | --- |
| Elapsed time | <duration> | <duration> | <delta> |
| Inference cost (<basis>) | <amount> | <amount> | <delta> |
| Issue review rounds | <count> | <count> | <delta> |

| Issue | Size | PR @ merge SHA | Elapsed (expected / actual) | Cost (expected / actual) | Review rounds |
| --- | --- | --- | --- | --- | --- |
| <repo#issue> | <Size or `unset`> | <repo#PR @ sha, or open PR state> | <duration / duration> | <amount / amount> | <count> |

| Exit criterion | Landed PRs | Evidence |
| --- | --- | --- |
| <criterion> | <repo#PR> | <command or check result, or [unknown]> |

- Unstarted claims or open PRs: <none, or exact refs and state>
- Work follow-ups: <each with its carrying issue or the maintainer's drop>
- Outstanding decisions: <none, or owner and required action>
- Next action: <none, or precise recovery step>

### Supervision and friction

| Metric | Target | Actual |
| --- | --- | --- |
| Maintainer prompts needed to restore progress | 0 | <count> |
| Unnoticed worker stalls exceeding 15 minutes | 0 | <count> |
| Missed handoffs recovered automatically | All | <recovered / total> |
| Repeated requests for valid existing grants | 0 | <count> |
| Routine coordination returned to the maintainer | 0 | <count> |
| Time awaiting genuine human action | Separate | <duration> |
| Time lost to supervision or platform failures | Separate | <duration> |

- Wall-clock duration: <duration>
- Material deviations: <cause and effect>
- Recommended improvements: <at most three concrete repository or skill fixes>
```
