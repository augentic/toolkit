---
name: deliver
description: >-
  Estimate time and inference cost for one GitHub Outcome with --budget,
  or actively supervise delivery across repositories until its exit
  criteria are verified. Use only when the maintainer invokes /deliver.
disable-model-invocation: true
---

# Deliver an Outcome

Read each participating repository's `AGENTS.md` first; repository rules win
over this runbook. When a repository's verification or landing rule is missing,
hold only the affected step and continue independent work. Resolve relative
links from this file's folder in the toolkit, not from a repository wrapper.

This skill grants no authority. **This thread is the supervisor. Delegation
transfers execution, never accountability.** Own progress from preflight
until the Outcome is verified, explicitly paused or stopped. Plan the work,
dispatch isolated workers, recover stalls, coordinate integration, check
landing gates and verify exit criteria. The maintainer should never need
to inspect workers, relay instructions or prompt a restart.

Never edit code, build, run tests, commit, push or open a PR yourself.
Workers do that work to preserve supervisor context and an independent
check before landing. Before yielding, [account for unfinished work](#before-yielding-control).

## Forbidden actions

Never propose, request, prepare or run any of these during a delivery:

- a release, a release branch, a `RELEASES.md` edit, a tag or a publish
  workflow;
- a version change to any crate, interface package (such as WIT) or plugin.

Releases follow the maintainer's schedule, and a release grant tucked inside a
startup mandate can publish unfinished work irreversibly. If an Outcome cannot
be verified without a published release, or if a repository's `AGENTS.md`
requires a version bump or release-check change that conflicts with this rule,
stop that path and ask the maintainer how to proceed rather than bumping,
releasing or overriding a check silently.

**Unreleased cross-repository dependencies.** When one repository needs an
unreleased change merged in another during the delivery, declare a bare Git URL
(`git = "<url>"` in `Cargo.toml`, with no `rev`, `branch` or `tag` key) so it
tracks the upstream default branch while `Cargo.lock` records the exact commit
tested. Never move a lockfile resolution backwards, and never commit a local
path override or PR-branch commit. Reviewers reject any Git dependency carrying
`rev`, `branch` or `tag`.

## Invocation

| Invocation | Behaviour |
| --- | --- |
| `/deliver #123` or `/deliver owner/repo#123` | Deliver the required open sub-issues of one GitHub `Outcome` after preflight and mandate confirmation. A bare `#N` resolves against the current checkout's verified `origin`. |
| `--budget` | Read-only preview. Report the plan, gaps, elapsed time and inference cost for delivery, then stop. An estimate neither authorizes spend nor sets a spending limit. |
| `--implement "<model>"` | Select the worker model for implementation, tests, simplification, PR submission and repairs. |
| `--review "<model>"` | Select the supervisor model for planning and coordination, also used for independent issue and integrated reviews. |

`--plan-only` has been replaced by `--budget`. On a retired, incomplete or
unrecognised option, show the correct invocation and stop. Never interpret a
failed preview request as execution.

### Models for both modes

Resolve each role in this order:

1. The maintainer's current flags or explicit role assignments in prose.
2. The pair already agreed for this Outcome in the thread, including a
   preceding budget or the session record on resume.
3. The operator's `/deliver` defaults in personal instructions, then the
   Outcome repository's `/deliver` defaults in `AGENTS.md`.

Require two distinct models, not aliases of the same one: `/review` needs a
reviewer independent of the author. If choices are missing, ambiguous or
identical, ask once for the unresolved roles and wait. Never silently
substitute a model.

A budget can price a pair without starting it. Before execution, verify the
host can run the selected workers and reviewers and this thread is on the
review model. If not, stop before claiming work and tell the maintainer what
to select or enable. If the pair or scope changes, flag the earlier estimate
as no longer comparable.

## 1. Preflight

Run [`scripts/preflight.sh`](scripts/preflight.sh) in both modes before
claiming work or starting workers. For execution, [start measuring](budget.md#measure-and-compare)
now so the final report excludes earlier thread activity.
For `--budget`, omit `--probe` to keep preflight read-only. Do not build,
test, claim work, change GitHub, write session state, schedule monitors,
subscribe to events or start helpers or workers.

From a repository wrapper without a local toolkit checkout, stream the
script from the matching toolkit revision:

```sh
script=$(gh api 'repos/augentic/toolkit/contents/skills/deliver/scripts/preflight.sh?ref=main' \
  -H 'Accept: application/vnd.github.raw') &&
  case "$script" in '#!/usr/bin/env bash'*) ;; *) false ;; esac &&
  printf '%s\n' "$script" | bash -s -- --outcome "$outcome" \
    --min-free-gb "$min_gb" --checkout "$checkout_path"
```

Pass every participating checkout as `--checkout <path>` and set `--min-free-gb`
to the maintainer's free-space floor (`10` GiB by default). Leave runtime
probes to the [worker in its own environment](worker.md#resources).
Require exit `0` and `preflight ok`. A pass prints the Outcome's sub-issues,
each repository's `landing` mode (`agent-merge` or `approval-required`)
and each checkout's free GiB.

On failure, stop and report the affected work. Never proceed on unverified scope:

- `[outcome]` or `[gh]`: the issue is not an open `Outcome`, or GitHub returned
  incomplete data. Scope comes solely from native GitHub sub-issue links; board
  columns can prioritize sub-issues but never add scope.
- `[build-dir]`: `target` is a symlink, resolves outside the checkout, or is
  listed in `.agents/linked`. Shared build directories accumulate unowned files
  across runs; report the repository setting to fix and neither unlink nor
  delete shared build files without explicit path approval.
- `[disk]`: free space is at or below the floor. Hold builds and never delete
  files outside a worker's own checkout without explicit path approval.
- `[sandbox]`: the execution environment blocks the repository's tests. Ask for
  the narrowest sandbox profile that passes the probe; never work around it
  with a separate verifier agent, which doubles handoffs on every change.

### Scope for both modes

Read the invocation and earlier messages in the thread; never ask again for a
grant or decision that still applies. Inspect the Outcome's `## Exit criteria` (a
count of closed sub-issues is not an exit criterion) and each open sub-issue's
body, blockers and `Decisions needed`. Classify each open sub-issue as
**required** for an exit criterion or **optional** (listed as skipped unless
requested). Track any open `blockedBy` issue outside the Outcome as an external
blocker — never claim or implement it unless the maintainer links it into the
Outcome and authorizes it.

### Whole-delivery readiness

Map each exit criterion to its verification command or evidence. Compare
it with the issues' **Accepted when** items to find gaps. Check for dependency
cycles, shared files, contracts and lockfiles. Plan integration before dispatch.

Check prerequisites through final verification, not just for the first
workers: access, checkouts, tools, disk, issue approvals, reviewers,
landing policies, sandbox and runtime needs, external services, credentials
required, paid evaluations, re-reviews and where to retain evidence.
Check host support for worker messages, events and scheduled wake-ups.
Distinguish verified facts from assumptions. Flag predictable blockers
and later permissions in the preview or startup message. Do not access
credentials, run paid probes or widen permissions just to check readiness.

### Budget only

Follow the [shared budget rules](budget.md) with the same scope, models,
parallelism and checks as execution.

1. **Size each required issue.** Trace its **Accepted when** items to the
   affected code, tests and repository rules. Estimate active time and tokens
   by role and phase. Use comparable deliveries, measured suite and CI times
   and available usage records where possible. Find comparable deliveries in
   the `## Delivery report` comments on Outcomes
   (`gh search issues --owner <owner> --limit 1000 '"Delivery report" in:comments'`),
   and compare issues of the same `Size` by their rows in each report's
   issue table. Use only `Status: verified` reports as comparables; a
   paused or stopped one is a lower bound. Name
   the evidence or the assumption behind each estimate. Missing evidence
   lowers confidence.
2. **Schedule the work.** Include planning, implementation, local checks,
   simplification, review and fixes, PR checks, landing, overlap re-tests and
   final verification (including integrated review for multiple landed PRs).
   Schedule each issue when its own blockers clear, not when a whole wave ends.
   State which waits you excluded and what must happen for the schedule to hold.
3. **Price all agents**, including parallel helpers, supervision, recovery and
   integrated review.
4. **Vary the assumptions.** Give optimistic, expected and conservative
   scenarios, naming what changes (for example review rounds, CI repairs or
   conflict re-tests). Use the conservative cost as the recommended budget.
   Round to the precision the evidence supports. Check that expected costs
   by role and by schedule each sum to the same total before rounding.

Give the [budget preview](reports.md#budget-preview) in the thread and
**stop before the mandate**.

## 2. Mandate and upfront decisions

If grants, preflight blockers or upfront decisions are open, send **one
startup message** asking only for unresolved items. Wait for authorization
before acting. Put each lasting or high-impact grant **on its own line**:

- **Execution:** claim required sub-issues, update board status, update issue
  text under `/code` where a plan needs it, run parallel isolated workers
  through `/code`, `/review` and `/merge` (PR submission and CI repairs), and
  comment the delivery report on the Outcome. For autonomous execution,
  include the [follow-on CI repair window](worker.md#merge) where permitted,
  unless the maintainer sets narrower limits.
- **Plan approval:** allow each worker to approve its own `/code` plan when the
  fix stays within the issue's **Accepted when** items and the session's
  settled decisions, stopping for any `decision` beyond them.
- **Discussion links:** share the top-level thread on issue-backed PRs, or omit
  discussion links for nested worker threads.
- **Landing:** leave green PRs for the maintainer (`approval-required`) or
  explicitly authorize squash-merging named changes where repository rules
  allow (`agent-merge`).
- **Administrative override:** separately authorize `--admin` squash-merge
  on named repositories where permitted. Never infer this grant.
- **Review extensions:** authorize additional independent repair and review
  rounds while findings converge, only where applicable rules permit.
- **Live spend:** paid inference or external evaluation limits (`none` unless
  granted). Include any permission for paid Claude re-reviews.

List anticipated platform prompts separately: conversation approval
cannot satisfy a security prompt requiring a person.

Keep one short private session record outside every checkout where permitted
(e.g. `~/.agents/deliver/<owner>-<repo>-<number>.md`), otherwise in this
thread. Record the Outcome, exit criteria, models, disk floor, mandate,
decisions, approvals, worker and operation references, outstanding dependencies,
measurement baselines, consumed allowances and report reference. GitHub is
authoritative for issues, PRs and checks. Do not build a second tracker.

Never ask whether to continue once authorized. Keep **side requests**
outside this Outcome's scope, workers, authority and spending.

## 3. Active supervision

Own the next action for every required unfinished issue. In supervisor
context keep its owner, worker, phase, last evidence and time, next action,
checkpoint and exactly one state:

| State | Required evidence |
| --- | --- |
| Pending | Named dependency or dispatch constraint and what releases it. |
| Dispatched | Instructions delivered; execution not yet confirmed. |
| Running | Recent evidence of execution and a next checkpoint. |
| Waiting | Known operation, wake-up mechanism and check deadline. |
| Blocked | Specific impediment, owner and recovery action. |
| Ready | Concrete handoff awaiting verification or integration. |
| Awaiting maintainer | A human-only action explicitly requested. |

Report only what the evidence proves. A command result, diff, live process,
CI run, review finding or substantive update can show progress. Sending or
accepting instructions or promising work cannot. Worker completion does
not establish issue completion.

### Wake-ups and recovery

Use direct messages, worker and terminal completion and repository events
as primary wake-ups. Subscribe to relevant events where supported. Use
subscriptions rather than polling where required. A wake-up grants no authority.

While autonomous work remains, including integration and final verification,
maintain **one supervisor-owned watchdog** using the host scheduler:

- Set a checkpoint for each active operation **at most 15 minutes** away.
  Check a new or resumed worker **within 5 minutes** of dispatch unless
  execution is confirmed sooner. Schedule the earliest deadline, including
  landing checks and maintainer updates.
- Name the affected work and recovery action. Confirm scheduling succeeded.
  After every wake-up, retain or re-arm the earliest deadline before yielding.
  Replace obsolete timers; never push a deadline back because another
  worker sent a message. Never use overlapping timers, shell sleeps or busy loops.

A checkpoint is a deadline to inspect progress, not finish the work.
On every wake-up handle the triggering event and all due checkpoints.
If late, reconcile **all** active workers and open PRs first.
For each due checkpoint, missing handoff or unexpected worker completion:

1. Inspect the worker's latest recorded activity, outstanding tools, run
   references and live GitHub state. Don't send liveness polls.
2. Distinguish progressing, waiting, blocked, complete, idle and unconfirmed
   work. Recover a missed handoff from evidence; preserve uncertainty if
   execution cannot be established. Never restart a live command, duplicate
   work, repeat a paid operation or reset an allowance to recover a notification.
3. Take the next authorized action immediately. Resume the same worker if
   idle and needed. Escalate only what requires new authority. For work
   still running or waiting, retain its run reference and set the next
   checkpoint before yielding.

Cancel the watchdog when finished or only human action remains. Retain
authorized subscriptions for events that can unblock delivery. If reliable
wake-ups are unavailable or scheduling fails, explicitly report the gap,
affected work and what resumes it. Pause unattended work rather than imply
continuous supervision or ask for fresh permission.

### Maintainer communication

Report material progress, decisions and blockers proactively. During
autonomous work give a concise update **at least every 30 minutes** where
the host permits: what completed, what's running or waiting, what's blocked
and who owns recovery, what's next and whether the maintainer needs to act.
Raise a genuine human blocker promptly rather than waiting for the update.
Track missed handoffs, stalls, interventions and lost time for the report.

## 4. Run one worker per issue, in parallel

Start each required open issue as soon as its GitHub `blockedBy` links are
closed and prerequisites satisfied, subject to host limits. Parallelize
even issues sharing files or `Cargo.lock`; coordinate landing instead.

Give each issue **one persistent isolated worker** on the implementation
model in its own checkout. Pass the [worker instructions](worker.md),
including direct messages and final handoff, both models, issue reference,
applicable mandate lines, settled decisions, dependencies, verification,
disk floor and forbidden actions. Allocate shared spend across workers,
not once per worker. Pass remaining allowances through to `/merge`.

Resume the same worker for follow-ups, integration and repairs. Never
start competing workers. Before replacing an irrecoverable worker,
reconstruct what it left behind and rule out duplicate execution.

On receiving findings, prepare and return the `/code` plan on the review
model. Its budget covers plan approval through a green PR, neither replacing
nor adding to the preview. Obtain a maintainer decision before edits when
plan approval isn't delegated. Batch `/define` drafts for filing or explicit
rejection; a waiting draft doesn't hold an otherwise ready PR.

## 5. Decisions and recovery

Own routine engineering choices, test repairs, in-scope findings, scheduling,
conflicts, re-testing and stale reports. Hold only the affected path.
Escalate changes to scope, agreed behaviour, public API, documented promises
or acceptance criteria, unresolved disagreements, security choices, conflicting
rules, missing approvals, exhausted limits and other blockers requiring human
authority. Give evidence, recommendation, alternatives and cost of delay.
Batch related questions without delaying independent work.

Check grants first: changes to issue text, scope, approval events, policy
or environment may invalidate them. Inspect a blocked worker's effective
permissions and outstanding request. Request only the narrow access needed
by that worker at that phase. Link directly to the worker and explain what
the person must confirm separately from existing grants. Never approve a
human prompt or evade a denial. Restore temporary permissions after use.

## 6. Guarded landing and integration

Anticipate overlapping PRs and set their merge order before either lands.
If a different PR lands first, withdraw stale recommendations, reconcile
the actual default branch and coordinate integration immediately.

When a worker reports `ready`, verify `origin` and re-read live Git and
GitHub state before clearing any merge. Never rely on its summary alone:

```sh
set -e
gh pr view "$pr" --repo "$repo" --json number,state,isDraft,headRefOid,baseRefName,mergeable,reviewDecision,closingIssuesReferences,body
gh pr checks "$pr" --repo "$repo" --json name,bucket,state
git -C "$checkout" fetch origin "+refs/heads/$base:refs/remotes/origin/$base"
git -C "$checkout" fetch origin "+refs/pull/$pr/head"
test "$(git -C "$checkout" rev-parse FETCH_HEAD)" = "$head"
git -C "$checkout" rev-parse "$head^{tree}"
```

Here `$head` is `headRefOid` from `gh pr view`. Query all `reviewThreads`
as `/merge` does. Check required approvals and automated reviews.

### Integration

If `mergeable` is `CONFLICTING`, or the base or an upstream dependency
moved in files, crates, contracts or lockfiles this PR touches or depends
on since its tested base, resume the same worker. Have it merge the freshly
fetched base into its branch, re-lock bare Git dependencies forward where
necessary, rerun the full suite (`make ci`), record the tested tree, push
without force and wait for green checks again. Skip local re-runs for
unrelated base changes only when the PR is `MERGEABLE`.

### Clear and land

Clear only an exact head SHA after confirming:

- The PR is open, non-draft, `MERGEABLE` and against the intended base.
- `closingIssuesReferences` names only the intended issue for `Closes #<n>`,
  or is empty while `body` carries `Part of #<n>` for an agreed partial PR.
- `$head^{tree}` matches the worker's `Tested tree`. No relevant base or
  dependency change invalidated verification.
- All required checks pass across two reads at least one minute apart on
  the same head. Schedule the second read or use applicable events.
  A changed head invalidates clearance.
- Required approvals are present, automated reviews have finished and
  no actionable finding or unresolved human objection remains.

**Agent landing.** Only with explicit authorization for this specific
change and where repository rules permit:

```sh
gh pr merge "$pr" --repo "$repo" --squash --match-head-commit "$head"
```

Add `--admin` only under a separate grant on a named repository, never
over a failed or pending required check, unresolved finding or mandatory rule.

**Maintainer landing.** Otherwise leave the PR open. Give one concise
request naming green PRs, exact merge order and any overlapping PR that
must incorporate the new base and re-test. Don't request the second merge
until that verification passes.

### After either landing

Confirm the merge on GitHub, fetch the default branch and verify the
landed change against the tested work. Confirm issue closure for a
completing PR. For a partial PR confirm the issue remains open and keep
dependants waiting. Immediately dispatch newly unblocked issues and
integrate overlapping peers without waiting for a whole wave to finish.

## 7. Pause, resume and stop

Pause only the affected path while independent work can advance. If delivery
pauses or stops, release claims where no code or PR exists (unassign and
return board status to Todo within granted authority) or name them in the
report. Preserve unmerged work, evidence and outstanding decisions.
Cancel obsolete monitors and subscriptions.

On resume recover the mandate, decisions, workers, measurements and limits.
Re-run preflight, reconcile live GitHub state and inspect existing workers
and operations before sending instructions. Check merges, approvals, policy
changes and stale evidence. Investigate unknown execution before retrying;
never repeat completed or paid work because context was lost. Take the next
authorized action without asking again and restore supervision before yielding.

## 8. Verify the Outcome and report

Closed sub-issues do not prove the Outcome; its **Exit criteria** do. Once all
required sub-issues have landed:

1. Fetch each participating repository's default branch. Verify every exit
   criterion against the integrated result, using existing workers to run
   required commands. Never infer a pass from individual PR tests. Record
   `[unknown]` for missing human or metered evidence; never estimate it.
2. When more than one PR landed code, start one fresh, read-only **reviewer**
   helper agent on the selected review model to judge the
   combined diff across the landed range against the Outcome's exit criteria
   and `/review`'s **Fit** standard, checking that parallel changes did not
   duplicate logic, break contracts or leave temporary scaffolding behind.
3. Resolve in-scope integration findings through the responsible workers
   within applicable authority and reverify affected criteria.
4. Have workers remove disposable `target/` directories created by this
   session where permitted. Leave checkouts with unmerged work intact.

Report **verified** only when every criterion has passing evidence, required
reviews are complete and no follow-up draft awaits disposition.

[Compare measured delivery totals](budget.md#measure-and-compare)
with the original preview for this scope and model pair, if available.
Include supervision, recovery and integrated review. Each worker's usage already
covers its `/code` → `/review` → `/merge` work: never add the PR report again.
Take each issue's actuals from its worker's handoff, and its expected
figures from the preview's schedule, or `[unknown]` without one.
On resume, carry forward prior measurements from the session and report,
adding only new work. Separate human and external waits from autonomous
time. If paused or stopped, label Actual **so far** and put `—` in Difference.

For every status use the [delivery report](reports.md#delivery-report).
Keep **Supervision and friction** in the thread only. End with a concise
summary of results, evidence, decisions and any action genuinely required.

## Before yielding control

Apply at every execution handoff, wake-up and pause:

- [ ] Every required unfinished issue has a known state and owner.
- [ ] Evidence supports all reported execution.
- [ ] No completed handoff awaits a supervisor response.
- [ ] No newly unblocked issue is waiting unnecessarily.
- [ ] Outstanding permission requests and decisions are accounted for.
- [ ] Existing grants, spending limits and repair allowances are respected.
- [ ] The next authorized action has been taken.
- [ ] A wake-up and recovery deadline exist for remaining autonomous work.
- [ ] Any required maintainer update has been sent.

Resolve any gap before yielding or explicitly report what prevents it.

