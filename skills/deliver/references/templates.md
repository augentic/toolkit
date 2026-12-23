# Templates

Copy and fill these. Write `[unknown]` for anything not observed.

## Plan

The durable plan is a `deliver-plan/1` JSON file ([tools.md](tools.md#plan)),
with [minimal.plan.json](../scripts/examples/minimal.plan.json) as a
starting point. Summarize it for approval as:

```markdown
## Delivery plan: <Outcome> (<provisional | approved>)

Mandate: <grants by slice: claim, code, merge, land; override; live spend; windows and hard limits>
Membership: <date> at <bases>; sub-issues <refs with project item IDs>; excluded <refs and why>; joined <refs, reason, time>

| Slice | Repo | Issues | Required | Owner | Conflicts | Estimate |
| --- | --- | --- | --- | --- | --- | --- |
| <id> | <repo> | <refs> | yes/no/unknown | <thread, verified model> | <files> | <hours, disk> |

Dependencies: <slice> needs <slice or milestone> (<kind>): <why>
Milestones: <id>: <condition>; met by <evidence links> or unmet; requires <slices>
Critical path: <slices> = <hours>
Budgets: parallel <n>, disk <GB>, inference <limit or [unknown]>
Decisions for the maintainer: <only what the mandate leaves open>
Approved by the implementer: <decisions and challenges, or "provisional: not approved" under --plan-only>
```

## Acceptance and evidence matrix

One row per exit criterion or acceptance check, fixed before work starts.
Include each refusal, unchanged state and negative control. **Collection**
is filled before any experiment or spend ([readiness](autonomy.md#missing-evidence)).

```markdown
| Criterion | Slice | Expected (fixed before build) | Collection (method, owner, available, when) | Evidence (link, revision) | Result | Gap |
| --- | --- | --- | --- | --- | --- | --- |
| <criterion> | <id> | <observable result> | <how measured; who; ready/missing; before, during or after the run> | <run, PR, commit> | pass/fail/not run/no candidate | <human evidence needed, or none> |
```

## Handoff packet

Every owner's result and every review request carries one, under its
dispatch key. The supervisor holds an incomplete or stale one
([dispatch records](operating.md#dispatch-records)).

A packet that bears a candidate (an implementation, correction, retest,
review request or `/merge` handoff) must let anyone rebuild it and bind
every result to it:

```markdown
## Handoff: <slice> <operation>, key <dispatch key>

Base: <full SHA it was fetched at>
Candidate: <tree SHA over the in-scope paths, untracked files included>
Changed files: <every in-scope path: added (including untracked), modified, deleted>
Rebuild: <a commit SHA, or a binary diff against the base with its hash; never a branch name alone>
Results: <each check and the exact tree or head it ran on: pass, fail, not run>
Pending and limits: <what is not yet shown, and why>
```

A `## Handoff to /merge` block from `/code` or `/review` supplies Base,
Candidate (its Tested tree) and Results (its Checks). For uncommitted
work, the owner adds the changed files and a hashed binary diff as the
rebuild.

Any other return (a plan, a blocked step, a step that produced no
candidate) names its key and operation and the evidence that operation
owes: the plan or its link, the blocker and what shows it, or why no
candidate exists. It needs no tree or rebuild.

## Mandate record

Written once at startup from the invocation and the maintainer's earlier
messages ([autonomy.md](autonomy.md#mandate)). Each line cites its source.

```markdown
## Mandate: <Outcome>, <session>, until <time>

| Grant or budget | Value | Source |
| --- | --- | --- |
| Outcome and exit criteria in scope | <Outcome ref; required exit criteria; filing prerequisites as sub-issues: yes/no> | <message link or quote> |
| Claims and board moves | <slice IDs, or none: plan read-only> | <source> |
| Other GitHub writes | <each named, such as issue edits or follow-up filing, or none> | <source> |
| Delegation and nested /review | yes/no | <source> |
| Roles | <planner, implementer, independent reviewer and their models> | <source> |
| Plan approval by the implementer | <the intent it may approve within> | <source> |
| code / merge / land | <slice IDs each> | <source> |
| Admin override | <PRs, or none> | <source> |
| Recovery | <standard (autonomous default), narrower limits, or the runbooks' single attempt> | <source or default> |
| Live runs and spend | <inputs, limit, or none> | <source> |
| Private state location | <approved path outside every repository> | <source> |
| Routine decisions by the supervisor | <what is delegated> | <source> |
| Human evidence | <only what the exit criteria require: who supplies it, where> | <source or [unknown]> |
| Maintainer decisions | <each, including any changed agreed fix or criterion, with time> | <message link> |
```

## Private delivery state

Keep the state outside every repository, in a private location the
maintainer approved, and never commit or paste it into an issue. It holds
the plan file plus this ledger, one line per slice, updated after each
event:

```text
<slice> · <repo#issues/project item IDs> · priority/deps · claim · owner thread/verified model · phase · base SHA/tested tree · review handoff (exact) · PR@head · checks/bots · window n/pushes/deadline/first green at · merge SHA/issue/board · dispatch key/status/expected · next action/owner/wake or blocker
```

The plan carries each slice's `revision`, `dispatch` record, `hold` and
`counters` (review rounds and verifications per slice, windows and pushes
per PR, each moved only by a completed corrective attempt), and the
mandate's `limits` ([tools.md](tools.md#plan)). Also record the monitor
ID and expiry, the checkpoint before each landing, the mandate record,
attempts per path, the membership
refreshes with `selection.joined`, each maintainer decision with its time,
and the times and costs the [retrospective](retrospective.md) needs.
Secrets never go here. Compact it after each change
([watchdog](operating.md#watchdog)).

## Exception log

One line per cap reached, stall, gate held, rule applied against
progress, retrospective finding or decision batched. Nothing is waived
silently.

```text
<time> · <slice/PR> · <rule or cap> · <what happened, with evidence> · <positions, if disputed> · <decided by, under which grant, or batched> · <action> · <counters after> · <open/closed>
```

For example:

```text
14:05 · pilot/#262 · /review cap (round 2 of 2) · R1a amendment mapping allows the combined routes decision ADR-001 that its CSV-only stop rule forbids; R1b run() masks exit statuses; D1 hands-on minutes missing · reviewer must-fix R1a, R1b; D1 a decision · both positions sent to the maintainer once; R1a, R1b to the pilot owner as one /code correction, one focused verification (standard recovery); D1 batched · verifications 1/1 · open
16:40 · bench/adapters#296 · merged outside the delivery · merged by a maintainer before clearance, after 1 repair push · - · supervisor · writes stopped, retrospective evidence, bench reconciled to landed with its merge commit · pushes 1 · closed
```

## Decision batch

Sent once when nothing else can advance, and again only with new items.

```markdown
## Decisions needed: <Outcome>

| # | Slice | Question | Options and recommendation | Holds | Unaffected work continuing |
| --- | --- | --- | --- | --- | --- |
| 1 | <id> | <one question> | <options; recommended> | <the one gate it holds> | <slices> |
```

## Final report

```markdown
## Delivery report: <Outcome>

Result: <verified / paused / stopped>, against the Outcome's exit criteria (closed children alone don't prove it).
Final acceptance: <reviewer, model, landed revisions> — <matrix summary, negative controls>

| Exit criterion | Slices and PRs | Merge SHA | Verified by |
| --- | --- | --- | --- |
| <criterion> | <ids, PRs> | <sha> | <evidence> |

Unknowns and human evidence gaps: <list>
Resume from: <only if paused or stopped: who acts, evidence, next step>
```

The [retrospective](retrospective.md) follows it as a separate report:
cost, time, waits, rework and what to change next time.
