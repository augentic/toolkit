---
name: deliver
description: >-
  Estimate time and inference cost for one GitHub Outcome with --budget,
  or coordinate delivery across repositories and verify its exit criteria.
  Use only when the maintainer invokes /deliver.
disable-model-invocation: true
---

# Deliver an Outcome

Read each participating repository's `AGENTS.md` first; repository rules win
over this runbook. When a repository's verification or landing rule is missing,
hold only the affected step and continue independent work. Resolve relative
links from this file's folder in the toolkit, not from a repository wrapper.

This skill grants no authority. **This thread is the supervisor**: it runs
preflight and plans the work. During execution it keeps one short session
record, dispatches one isolated worker per issue, checks landing gates on
GitHub, and verifies the Outcome's exit criteria. It never edits code,
builds, runs tests, commits, pushes or opens a PR itself, because doing the
work bloats supervisor context and removes the independent check before landing.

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

## Flow

```mermaid
flowchart TD
    A["/deliver Outcome"] --> B["Resolve models, run preflight and inspect scope"]
    B --> C{"--budget?"}
    C -- yes --> P["Report plan, gaps, time and cost, then stop"]
    C -- no --> D["Confirm mandate and upfront decisions once"]
    D --> E["Start one isolated worker per unblocked sub-issue in parallel"]
    E --> R["Worker sends findings; supervisor returns the issue plan"]
    R --> F["Worker: implement -> /review -> /merge in its own checkout"]
    F --> G{"Worker handoff message"}
    G -- "decision or blocked" --> H["Hold only that issue; batch questions when nothing else can advance"]
    G -- "ready (PR green)" --> I["Supervisor checks tree, checks, threads and landing mode"]
    I --> J["Land guarded by head SHA, or send merge order to maintainer"]
    J --> K["Unblock dependent sub-issues; merge main into overlapping peers"]
    K --> E
    K --> L["Verify Outcome exit criteria and integrated diff; report"]
```

## 1. Preflight

Run [`scripts/preflight.sh`](scripts/preflight.sh) in both modes before
claiming work or starting workers. For execution, [start measuring](budget.md#measure-and-compare)
now so the final report excludes earlier thread activity.
For `--budget`, omit `--probe` to keep preflight read-only. Do not build,
test, claim work, change GitHub, write session state or start any helper or
worker.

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
to the maintainer's free-space floor (`10` GiB by default). During execution,
when a repository's tests start an OS sandbox, run a separate per-checkout
probe in its worker environment (`--checkout "$checkout_path" --min-free-gb
"$min_gb" --probe "$sandbox_probe"`, with one fast runtime test); omit
`--probe` when no probe is needed, as it applies to a single checkout and
is skipped if build-dir or disk checks fail. Require exit `0` and the
`preflight ok` line — a pass
prints the Outcome's sub-issues, each repository's `landing` mode
(`agent-merge` or `approval-required`), each checkout's free GiB, and
`preflight ok`.

Stop and report if preflight exits non-zero:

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
grant or decision already given. Inspect the Outcome's `## Exit criteria` (a
count of closed sub-issues is not an exit criterion) and each open sub-issue's
body, blockers and `Decisions needed`. Classify each open sub-issue as
**required** for an exit criterion or **optional** (listed as skipped unless
requested). Track any open `blockedBy` issue outside the Outcome as an external
blocker — never claim or implement it unless the maintainer links it into the
Outcome.

### Budget only

Follow the [shared budget rules](budget.md) with the same scope, models,
parallelism and checks as execution.

1. **Size each required issue.** Trace its **Accepted when** items to the
   affected code, tests and repository rules. Estimate active time and tokens
   by role and phase. Use comparable deliveries, measured suite and CI times
   and available usage records where possible. Find comparable deliveries in
   the `## Delivery report` comments section 5 leaves on Outcomes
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
3. **Price all agents**, including parallel helpers, supervision and
   integrated review.
4. **Vary the assumptions.** Give optimistic, expected and conservative
   scenarios, naming what changes (for example review rounds, CI repairs or
   conflict re-tests). Use the conservative cost as the recommended budget.
   Round to the precision the evidence supports. Check that expected costs
   by role and by schedule each sum to the same total before rounding.

Report and **stop before the mandate**:

```markdown
## Delivery budget: <Outcome>

- Expected: <elapsed> elapsed, <agent effort>, <inference cost>; recommended budget: <amount>
- Models: implement <model>; planning and review <model>
- Scope: <required count, peak workers, exit criteria covered, optional issues skipped>
- Confidence: <level and reason>; evidence, assumptions and exclusions: <sources, unverified checks and waits>
- Gaps: <external blockers, decisions, landing modes and risks>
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

## 2. Mandate and upfront decisions

If any grant, preflight blocker or upfront design question is open, send **one**
startup message and wait. Ask lasting or high-impact grants **each on its own
line, never bundled inside a paragraph**:

- **Execution:** claim required sub-issues, update board status, update issue
  text under `/code` where a plan needs it, run parallel isolated workers
  through `/code`, `/review` and `/merge` (PR submission and CI repairs), and
  comment the delivery report on the Outcome.
- **Plan approval:** allow each worker to approve its own `/code` plan when the
  fix stays within the issue's **Accepted when** items and the session's
  settled decisions, stopping for any `decision` beyond them.
- **Discussion links:** share the top-level thread on issue-backed PRs, or omit
  discussion links for nested worker threads.
- **Landing:** leave green PRs for the maintainer to merge
  (`approval-required`), squash-merge when rulesets allow (`agent-merge`), or
  — on its own separate line — grant `--admin` squash-merge override on named
  repositories where the maintainer's own `gh` login cannot self-approve.
- **Live spend:** paid inference or external evaluation limits (`none` unless
  granted). Include any permission for paid Claude re-reviews.

Record one short private session file outside every checkout (for example
`~/.agents/deliver/<owner>-<repo>-<number>.md`) holding only: the Outcome ref
and exit criteria, the model pair, the granted mandate lines, the free-disk
floor, and settled maintainer decisions. GitHub holds issue, PR and check
state — do not mirror it into plan files or per-step state files.

**Never ask whether to continue once authorized.** Routine engineering choices,
test repairs, conflict merges and scheduling belong to the supervisor and
workers. If the host pauses background wake-ups until the maintainer sends a
message, report plainly that supervision paused on a platform limit and what
resumes it, and state that no permission is needed. A new request outside the
Outcome is a **side request**: give it its own worker and authorization outside
this delivery.

## 3. Run one worker per issue, in parallel

Start every required open sub-issue whose GitHub `blockedBy` links are all
closed, **in parallel** — including issues that share files or `Cargo.lock`.
Each worker builds in its own isolated checkout, and whichever lands second
merges `main` and re-tests before landing, which costs one re-run instead of
serializing the whole implementation.

Give each issue **one persistent isolated worker** on the implementation model
in its own checkout of that repository. Pass both model choices and the
session's mandate lines (plan approval within **Accepted when**, discussion
links, PR submission, **Live spend** and forbidden actions) in its prompt.
Allocate shared spend limits across workers, not once per worker. Pass the
worker's remaining allowance to `/merge`, including `none` by default.
Never start a second worker for an issue that already has one; resume the same
worker for follow-ups, conflict merges or repairs so changes never compete.

**One continuous pass per worker.** Each worker reads the repository's
`AGENTS.md` and local skill wrappers and runs `/code` → `/review` → `/merge`
end to end without stopping between phases:

1. **Resources.** Run `preflight.sh --checkout . --min-free-gb <floor>` before
   each build or test suite. Free space above the floor is the **only**
   resource gate: never invent processor-load, memory, process-count or
   volume-stability checks. If free space drops to or below the floor during a
   build, stop the build and wait without deleting files outside this checkout
   (a worker may delete `target/` inside its own checkout). Never pass
   `CARGO_TARGET_DIR` or `--target-dir` a path outside the checkout, and never
   store evidence under `target/`.
2. **`/code`.** Before claiming a sub-issue, check its [issue approval](https://raw.githubusercontent.com/augentic/toolkit/main/skills/code/SKILL.md#issue-approval)
   where required. Repeat the check just before implementation, after any
   issue edits. Neither Outcome nor plan approval replaces either check.
   If a check doesn't pass, stop and tell the supervisor why.
   Claim the issue, verify `main`, and trace the root cause
   (`Fit`). Send the supervisor the findings, affected files, proposed issue
   changes and verification commands. The supervisor prepares the `/code`
   plan on the review model and returns it to the worker. The plan's budget
   covers work from approval to a green PR. It neither replaces the Outcome
   preview nor adds to its total. Because the reviewer uses the planner's
   model, the worker independently checks the
   plan against the code, **Accepted when** and `/review`'s **Fit** standard
   before any edits. On disagreement, stop and send both positions to the
   supervisor as a `decision`. When **Plan approval** was granted and the
   fix stays within the checklist and settled decisions, record the plan,
   implement and run the full local suite (`make ci`). Otherwise the supervisor
   puts the plan to the maintainer as a `decision` and the worker waits
   before editing the issue or writing code. Also stop and message
   the supervisor when the work is already done, unproven, or
   hits a maintainer `decision` (changing behaviour, scope, public API, a
   documented promise, security, or an **Accepted when** item).
3. **`/review`.** Run `/simplify` on the implementation model, including
   any lens helpers. Then start one fresh, read-only
   **reviewer** helper agent in its own checkout copy on the selected review
   model (never substitute the author's model). Fix confirmed
   must-fix findings within scope, confirm the fix diff once with the same
   reviewer (at most two rounds), rerun the full local suite on the final tree
   if code changed, and refresh `## Handoff to /merge`. If must-fix findings
   remain after round two, author and reviewer disagree, or a finding is a
   `decision`, stop and message both positions to the supervisor.
4. **`/merge`.** Immediately commit (signed and signed off), push the topic
   branch, open the PR (`Closes #<n>`, or `Part of #<n>` only when an agreed
   partial slice or unaccepted limitation leaves items open), and wait on CI
   and automated reviews with `gh pr checks --watch` in the worker's terminal.
   Under an autonomous mandate, a worker may take at most one follow-on
   45-minute repair window (at most 6 repair pushes in all on the PR) while
   repairs make progress; after any repair commit, rerun the repository's full
   local suite (`make ci`) and refresh `Tested tree` so the PR head tree is
   always locally verified, stopping on 2 consecutive attempts with the same
   failure. Never merge the PR until the supervisor clears the exact head SHA.

**Direct handoffs, no polling loop.** Every worker finishes by sending an
explicit message to the supervisor naming `<owner/repo#number>`, `<step>`,
`<status: ready | blocked | decision>`, the PR URL, `headRefOid`, `Tested
tree` hash, and each follow-up with its carrying issue or its `/define` draft.
Batch waiting drafts with the open questions for the maintainer to file or
drop; a waiting draft holds no issue's PR. Include review rounds and measured usage for the worker and every
helper, including `/simplify` helpers and the reviewer. Identify which agents
each total includes. If coverage is incomplete or overlaps cannot be ruled
out, mark the affected total `[unknown]` rather than reporting a partial sum.

Do not run a 5-minute polling timer in the supervisor: worker completion
wakes and direct messages drive progress without re-reading supervisor
context on idle waits. An empty worker completion is not a handoff —
read that worker's thread and GitHub PR before acting. If a coarse backstop
timer is used and wakes late, read every active worker's latest message and
open PR state first before acting.

## 4. Guarded landing and integration

When a worker reports `ready`, re-read live Git and GitHub state before
clearing any merge (never rely on the worker's summary alone):

```sh
set -e
gh pr view "$pr" --repo "$repo" --json number,state,isDraft,headRefOid,baseRefName,mergeable,reviewDecision,closingIssuesReferences,body
gh pr checks "$pr" --repo "$repo" --json name,bucket,state
git -C "$checkout" fetch origin "+refs/heads/$base:refs/remotes/origin/$base"
git -C "$checkout" fetch origin "+refs/pull/$pr/head"
test "$(git -C "$checkout" rev-parse FETCH_HEAD)" = "$head"
git -C "$checkout" rev-parse "$head^{tree}"
```

Here `$head` is `headRefOid` from `gh pr view`. Also query `reviewThreads` (as
in `/merge`) to confirm no inline thread with an actionable finding or human
comment remains unresolved.

- **Conflicts and shared-file merges.** If `mergeable` is `CONFLICTING`, or if
  `origin/$base` (or an upstream repository tracked via a bare Git URL) moved
  in files, crates or lockfiles this PR touches or depends on since the
  worker's tested base: resume the same worker to merge `origin/$base` into its
  PR branch (re-locking any bare-URL Git dependency forward, never backwards),
  rerun the full local suite (`make ci`), record the new tested tree, push once
  without force-pushing, and wait for green checks again. Skip local re-runs
  when `origin/$base` moved only in unrelated files and `mergeable` is
  `MERGEABLE`.
- **Clear and land.** Clear `headRefOid` only when the PR is open and non-draft
  against the intended base, its issue link matches the submission kind
  (`closingIssuesReferences` names the issue and no unintended issue for a
  completing `Closes #<n>` PR, or closes nothing while `body` carries `Part of
  #<n>` for an agreed partial PR), `$head^{tree}` matches the worker's `Tested
  tree`, all required checks passed across two reads at least a minute apart,
  and no actionable review finding remains open:
  - **`agent-merge` (or granted `--admin`):** merge guarded by the exact commit
    (`gh pr merge "$pr" --repo "$repo" --squash --match-head-commit "$head"`,
    adding `--admin` only on repositories named in the separate override grant,
    never over a failing or pending required check or open review finding).
    Fetch `origin/$base` and confirm the landed tree; for a completing PR,
    confirm issue closure and dispatch any sub-issues whose `blockedBy` links
    are now all closed; for a partial PR, confirm the issue stays open and keep
    its dependants waiting.
  - **`approval-required` without override:** leave the PR open. Once no other
    independent work can advance, send the maintainer one concise merge request
    naming each green PR, the **exact merge order**, and which overlapping PR
    must merge `main` and re-test after the first lands. Run that re-test
    before asking for the second merge.
- **Exceptions and clean stops.** Hold only the issue affected by a `decision`,
  security question, conflicting repository rule, or reached retry cap; keep
  independent issues moving and batch open questions once nothing else can
  advance. If the session stops or pauses before completion, release claims on
  any sub-issues where no code or PR exists (unassign and return board status
  to Todo, within granted authority) or name them explicitly in the report so
  no unstarted work is left **In progress**.

## 5. Verify the Outcome and report

Closed sub-issues do not prove the Outcome; its **Exit criteria** do. Once all
required sub-issues have landed:

1. Fetch `origin/main` in every participating repository and verify each exit
   criterion with its concrete command or evidence. Write `[unknown]` for human
   or metered evidence not yet supplied; never fabricate or estimate it.
2. When more than one PR landed code, start one fresh, read-only **reviewer**
   helper agent on the selected review model to judge the
   combined diff across the landed range against the Outcome's exit criteria
   and `/review`'s **Fit** standard, checking that parallel changes did not
   duplicate logic or leave temporary scaffolding behind.
3. Remove `target/` inside disposable worker checkouts this session created,
   leaving checkouts that hold unmerged work untouched.

End with one concise report. [Compare measured delivery totals](budget.md#measure-and-compare)
with the original preview for this scope and model pair, if available.
Include the supervisor and integrated reviewer. Each worker's usage already
covers its `/code` → `/review` → `/merge` work: never add the PR report again.
Take each issue's actuals from its worker's handoff, and its expected
figures from the preview's schedule, or `[unknown]` without one.
On resume, start with the prior report comment's totals and add only this
session's time, cost and review rounds. If paused or stopped, label Actual
**so far** and put `—` in Difference.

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
- Work follow-ups: <each with its carrying issue or the maintainer's drop; status is verified only when no draft still waits>
- Friction and follow-ups: <wall-clock time, maintainer interventions, and at most 3 concrete repo or skill fixes>
```

Then post the same report on the Outcome as one comment, whatever the
status, without the **Friction and follow-ups** line: it is about the
skill and the session, not the Outcome. The comment is where a reader of
the Outcome finds what was delivered and how it was verified, and where
later budgets find comparables. Update this delivery's existing comment
if present, retaining its start date and Expected figures. Comment
nowhere else: each issue's closing PR already records its own work.

