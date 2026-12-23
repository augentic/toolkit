# Planning a delivery

The supervisor plans read-only. Nothing here claims, writes or spends.
Under `--plan-only` the supervisor drafts the plan itself, labels it
**provisional**, and stops before dispatching any worker.

## Establish the Outcome

1. Accept exactly one Outcome. Resolve a bare number against the current
   repository's verified GitHub remote. Reject lists, board selectors and
   ordinary issues. [Snapshot every page](tools.md) before any claim.
   GitHub's direct sub-issue links define membership across repositories.
   A board can order eligible work, never add it.
2. Read its actual sub-issues, their blockers, the Outcome's and
   each issue's **Ordering**, and the exit criteria: the body's
   `## Exit criteria`, or the criteria under a legacy `## Goal` heading.
   A `## Sub-issues` list in the body is a mirror; the snapshot's native
   links win wherever they differ. Never edit the body to fix a heading.
3. Check that each exit criterion is agreed and demonstrable: an
   observable result a reviewer can check against a landed revision or
   recorded evidence. A count of closed children is never one. Report a
   missing or untestable criterion as a gap under `--plan-only`; in
   execution it blocks the first gate, so it is the startup question.
4. Classify each open issue as **required** (an exit criterion or a
   required predecessor depends on it), **optional** (the Outcome says it is
   not needed), or **unknown**. Batch each unknown for the maintainer;
   `schedule` never dispatches an unknown slice or schedules an optional
   slice nothing needs.
5. Record the selection by repository and number, the optional project
   item IDs and the exclusions: children already closed. An open child
   gets a slice, even an optional one, so a reopened exclusion
   surfaces. Freeze the exit criteria, not the task list.
6. Keep [membership](autonomy.md#membership) current. Missing or
   incomplete data is not proof of removal or completion.

When a selected issue exposes a defect, the slice's owner confirms which
repository owns the cause and searches for an existing fix or issue
before using the repository's `/define` skill under its own
authorization. Track unlinked blockers as
external dependencies. Never claim or implement them merely because they
block a sub-issue.

For each experiment finding, read its stop rule. Distinguish **file before
retry** from **fix before retry**: link both, but add a blocking edge only
for a required fix. Link every experiment sharing a cause to the same fix,
with any downstream adoption issue between. Check links both ways.

## Outcome plan before `/code`

The **planner** drafts one Outcome-level plan against the fetched bases: the
slices, dependencies, milestones, acceptance matrix
([template](templates.md#acceptance-and-evidence-matrix)) and budgets.
The **implementer** challenges it and approves or adjusts it within the mandate,
recording each decision. Batch only decisions beyond the mandate. Only
then do slices get `/code` refinements. Never weaken acceptance to fit a
plan.

## Slices

A slice is the unit of ownership: one persistent isolated implementer,
one checkout, and one reviewed PR per repository change.

- Each slice is independently testable and can be reverted on its own.
- Group issues into one slice only when they are inseparable, the runbooks
  allow it and the mandate's scope says so. Never mix unrelated work.
- Cross-repository work is one slice per repository, linked by an
  `integration` dependency.
- Map each PR to an issue it resolves. To split an issue, reuse an issue
  or use `/define` for each intermediate result, keeping the original
  checks and dependencies on the parent. Don't invent work for a number.
- Each slice gets an independent review in a fresh context.
- The slice's worker thread, not the supervisor, is `/merge`'s unit of PR
  ownership. Record its base, branch and PR before submission. Repairs go
  to that PR; never append the next slice to it.

## Dependencies

Record every edge as one of four kinds. A milestone is a recorded
condition, not a slice. It can gate only a `start`, and `--milestone`
delivers what it `requires` plus what those slices need to start and land.
Delivering a milestone is never the Outcome's acceptance.

| Kind | Blocks | Satisfied when |
| --- | --- | --- |
| `start` | claim, plan decision and implementation, and orders the landing | the needed slice has landed, or the milestone is met with recorded evidence |
| `integration` | `/merge` submission | the needed slice has landed with its merge commit recorded (`merged`), and the dependant's fresh handoff retested against exactly that commit (`retested`) |
| `land` | the guarded landing | the needed slice has landed |
| `evidence` | verifying the slice | the needed slice is verified |

An open GitHub blocker always gates the start, because `/code` neither
claims nor implements against one: model it as `start`, never as `land`
alone. A `land` edge only sequences landings where GitHub records no
blocker. If an Outcome wants a slice to start before its blocker lands,
the blocker link itself must change first, by its owner under its own
authorization; a plan, milestone or Ordering note never defers it.
`reconcile` reports any open GitHub blocker not covered by a `start`
edge.

"Lands after" allows testing against a pinned predecessor if permitted;
record the base, and hold a tested tree containing an unmerged predecessor
in its slice. Never submit the predecessor twice. After a squash, compare
trees, replay only the dependent delta and retest integration. "Do not
work beside" means wait: plan blocked slices read-only, without a claim.

## Schedule

Dispatch ready slices in this order: required work and its prerequisites;
prerequisites that more unfinished work waits on; the critical path; then
board priority and board order. Run independent slices concurrently and
serialize shared conflict files such as `Cargo.lock`.
`deliver.py schedule` applies this order, the typed gates, conflicts and
budgets; it never grants authority.

- Only implementation holds a parallel slot. A slice waiting on review,
  checks or a gate releases its slot but keeps its disk and conflict files.
- A slice short of disk normally waits for other work to land. It is a
  **resource deadlock** only when proven: a conflict file it needs is held
  by a slice waiting on it, or the slices waiting on it alone hold too much
  disk for it to fit even after every other slice lands. `schedule`
  reports only proven deadlocks; batch freeing the resource or reordering,
  never break a gate.
- The critical path counts own hours only before review. `start` edges
  are serial; `integration` and `land` edges wait for a landing without
  serializing the dependant's work; `evidence` edges delay only
  verification.

Follow each board's rules for status changes. When a prerequisite lands,
revisit its dependants even if none is in Todo. Board status is not a
delivery boundary.

## Budgets and preflight

- Estimate hours, disk and inference for each slice. A slice with no disk
  estimate can't start under a disk budget.
- Preflight only the [human or metered evidence](autonomy.md#missing-evidence)
  the selected exit criteria require. Ask only when the gap blocks a gate.
- Preflight each worker's toolchain in its actual environment before work.

### Resources

- **Measure peaks.** Base a slice's `estimate.disk_gb` on a measured
  peak of comparable work on the same machine: checkout, build outputs,
  caches and live-run artefacts at their largest. Record how it was
  measured. An unmeasured guess is `[unknown]`, which blocks a start
  under a disk budget.
- **Budget.** Set `budget.disk_gb` to free space now, minus a reserve for
  the machine and the peaks shared work needs: live runs, shared caches
  and builds running together. Keep heavy builds off a disk a live run is
  using.
- **Reserve and release.** A slice reserves its estimate and conflict
  files from dispatch until it lands or is cancelled, while it waits on
  review or checks too. `schedule` counts reservations; record the
  release in the plan by advancing or cancelling the slice.
- **Physical cache compatibility.** Share a cache only where the resolved
  real paths, filesystem, toolchain, target and features match, and
  outputs stay isolated per base or candidate, so a switch can't reuse a
  stale embedded test binary. Check where `target/` symlinks and build
  outputs really point; otherwise isolate or serialize builds. The skill
  doesn't manage cache lifecycles.
- **Separate evidence.** Keep evidence (cards, logs, candidates, measured
  peaks) outside build outputs and caches, so cleanup can never remove it.
- **No automated deletion.** Cleanup is a preview (resolved real paths
  and sizes) unless the maintainer expressly authorized those paths.
  Never delete outside the worktrees, even generated files, without that
  permission; under disk pressure, hold the start instead.
