# Autonomous execution

`/deliver` executes by default. The maintainer grants a mandate once per
session; the supervisor then runs the delivery end to end without asking
per action, decides routine in-scope problems itself, and brings the
maintainer only the decisions that block a gate. Autonomy never widens a
grant, bypasses a runbook rule or resets a counter.

`--plan-only` branches before any of this: the supervisor snapshots the
Outcome, drafts a provisional plan itself and reports the gaps it found. It
collects no mandate, asks nothing, delegates nothing, writes no state and
starts no worker or watchdog.

## Mandate

At startup the supervisor reads the invocation and the maintainer's
earlier messages in the thread, and writes the
[mandate record](templates.md#mandate-record), each grant quoted or linked.
An earlier instruction that grants the same thing counts; it is never asked
for again. A grant covers what it names and nothing more; silence grants
nothing, and no grant is inferred from a bot, a plan or a completed child.

The record names, as granted or not granted:

- the Outcome, the exit criteria in scope and the repositories;
- claims and board moves, by slice, and any other GitHub writes such as
  editing issues or filing follow-ups, each named separately;
- delegation, including nested `/review`, and the model for each role;
- plan approval: the intent within which the implementer may approve plans;
- `code`, `merge` and `land` grants by slice, and any admin override;
- the [recovery](#recovery) limits and hard limits;
- live runs and spend;
- the approved private location for delivery state;
- who supplies required human evidence.

Ask **one** question at startup, and only for gaps that block the first
gate. Defer every other decision until a gate needs it. Never ask about
optional follow-ups or evidence the selected exit criteria don't require.

A compact invocation that authorizes an autonomous run:

```text
/deliver #520
Mandate: autonomous for this session, until 18:00 UTC. State in ~/delivery-state/520/.
Scope: required sub-issues of #520 in acme/engine and acme/adapters, including later links.
Grants: claims and board moves; delegation and nested /review; the implementer approves plans
within #520's exit criteria; code, /merge and repairs for each required slice; landing
for required slices after supervisor clearance; no admin override; no live runs.
```

## Recovery

An explicitly autonomous mandate gets **standard recovery** by default,
within the session deadline:

- one independent focused verification per slice after the `/review` cap,
  where the runbooks allow it;
- at most two follow-on `/merge` windows per PR (three in all);
- at most 8 cumulative repair pushes per PR.

These bound how often the same owner retries work the mandate already
grants. They never grant writes, landing, overrides, live runs or spend.
A narrower limit in the mandate, a runbook cap or a missing grant wins.
Without an autonomous mandate, recovery is the runbooks' single attempt.
Record the limits in the plan's `limits`
([tools.md](tools.md#plan)); `schedule` holds a step at its cap.

## Defaults

| Budget | Default | Source |
| --- | --- | --- |
| `/merge` window | 45 minutes and 3 repair pushes from the verified handoff | merge runbook |
| Follow-on `/merge` windows | 2 under an autonomous mandate, else none | [recovery](#recovery) |
| Repair pushes per PR | 8 under an autonomous mandate, else the window budget | [recovery](#recovery) |
| `/review` rounds | at most 2, never extended | review runbook |
| Post-cap focused verification | 1 per slice under an autonomous mandate, else none | [recovery](#recovery) |
| Stall | 2 consecutive completed attempts on one path without progress | this skill |
| Live runs and spend | none unless granted | mandate |

Permissions never default.

## Counting and progress

A counter moves only when a **corrective attempt completes**: a `/code`
correction handed off, a repair push read back, a review round or focused
verification returned. Watchdog checks, waits, wakes, notifications and
ordinary events move nothing. Counters are cumulative for the session and
live in the private state: review rounds and verifications per slice,
windows and pushes per PR, attempts per path. Nothing resets them.

A completed attempt makes **progress** when evidence moved: a must-fix
confirmed resolved, a failing required check passing on the new head, an
actionable bot finding settled, or a gate cleared. The same failure
signature (check and failing assertion, or finding ID) on the new head is
no progress. Two consecutive completed attempts on one path without
progress is a **stall**: stop that path, log it and batch it.

## Who decides

| Situation | Decides | Action |
| --- | --- | --- |
| A confirmed must-fix, a failure the change causes, a verified bot finding, a test-scope gap, a moved base, conflict ordering, an approved repair-path fix, a retest after a predecessor lands | supervisor | dispatch the slice's owner |
| `/review` capped, the remaining fix concrete and inside the plan | supervisor, if a focused verification is left | see [caps and clocks](#caps-and-clocks) |
| A `decision` finding (scope, behaviour, public API, documented promise, acceptance item, wrong plan); evidence that changes the agreed fix or an acceptance criterion (`AGENTS.md` **Issues**); security; a cap or budget increase; an override; release or publication; unbudgeted spend; model substitution; work outside the delegated scope | maintainer | log it, hold only that gate, batch it, continue other work |

When an owner's runbook says to stop and ask the maintainer, the child
stops and reports to the supervisor, which answers within the mandate or
batches the question. The review runbook's report of both positions at
its cap is the one exception: the supervisor forwards it to the maintainer
once, as a notification, and carries on with other work.

```mermaid
flowchart TD
    E["Owner handoff or GitHub result"] --> K{"Completed corrective attempt?"}
    K -- no --> R["Record it; no counter moves"]
    K -- yes --> P{"Progress?"}
    P -- no --> S{"Second attempt without progress?"}
    S -- yes --> X["Stall: log, hold the path, batch"]
    S -- no --> C
    P -- yes --> C{"Inside the mandate and routine?"}
    C -- no --> D["Maintainer decision: log, hold the gate, batch"]
    C -- yes --> B{"Budget left?"}
    B -- no --> Y["Cap reached: log, hold the gate, batch"]
    B -- yes --> O["Dispatch the same owner"]
    R --> U["Continue unaffected slices"]
    D --> U
    X --> U
    Y --> U
    O --> U
```

## Reading `schedule`

`deliver.py schedule` output is an input to the table above, never a
command. Recheck live state before acting on any line.

| Output | Next action |
| --- | --- |
| `dispatch` | write the [dispatch record](operating.md#dispatch-records) under the row's key as `prepared`, send the step to the slice's owner, mark it `sent` once received |
| `dispatched` | nothing; the recorded owner has the step |
| `confirm` | the send was interrupted: read the owner's thread, then mark the record `sent` or send the step |
| `confirm (read only)` or `recover (read only)` | a gate, grant or cap now blocks the step: read the owner's thread, branch and PR and record what happened, but send or resume nothing; cancel or hold the step until the reasons clear |
| `returned` | read the result back against the record's expected evidence; record the next phase, or a hold |
| `recover` | recover the lost result from the branch, PR and thread; resume the same owner, within any no-push note; never start a duplicate |
| `ready (provisional: not dispatched)` | nothing; plan-only reports it |
| `ready, needs '<grant>' authorization` | look the grant up in the mandate record; if recorded, add it to the plan and reschedule; if not, batch it when that gate is next |
| `ready, needs classification` | batch the classification; continue other slices |
| `waiting on owner` | wait for the owner's event |
| `ready` (verify against the matrix) | check the landed slice's evidence against the matrix |
| `done` | nothing |
| `blocked (...)` | hold that step; the reasons name what must change |
| `blocked (outstanding ... dispatch ...)` | recover that step's result or cancel its worker before dispatching anything else |
| `blocked (hold: ...)` or `blocked (cap: ...)` | log it once and batch it; never raise a cap. A held slice offers nothing else |
| `blocked (integration needs <slice>'s merged revision recorded)` | read the merge commit from GitHub and record it as `merged`; the retest then follows as a `retest` step |
| `blocked (record the step's input revision before dispatch)` | record the base, tested tree or PR head as the slice's `revision` |
| `not scheduled (optional, not needed)` | nothing; never prompt, hold or reserve for it |
| `decision: resource deadlock ...` | batch it; never break the gate |
| `decision: ... classify` or `milestone ... unmet` | batch it, or record the milestone's evidence once verified |
| `decision: milestone ... outside the delivery` | the milestone needs slices nothing classifies or grants: batch that question; deliver nothing for it meanwhile |
| `delivery: advance` | act on the rows above |
| `delivery: waiting` | yield with a verified wake |
| `delivery: paused` | send the decision batch, report **paused**, cancel the monitor |
| `delivery: acceptance` | run the [final acceptance](operating.md#final-acceptance) |
| `delivery: milestone` | every slice the milestone requires has landed: verify and record its evidence, then pause. This is not the Outcome's acceptance, which `--milestone` never reports |

## Caps and clocks

- **`/review`** runs at most two rounds. If must-fix findings remain or the
  author and reviewer disagree, the review stops **blocked** and reports
  both positions, which the supervisor forwards to the maintainer once.
  Then, only if a focused verification is left within the recorded
  limits and every remaining finding is concrete and inside the plan:
  the same implementer makes
  that one correction under `/code` and tests it, and one fresh reviewer
  verifies exactly those corrections. That is not a third review, and it
  happens once per slice. Otherwise the slice stays blocked and its
  decisions stay open; none is cleared by default.
- **A fresh ready handoff** needs all of: each correction confirmed by the
  verification, no new must-fix in the correction diff, no open decision,
  and the full local suite passed on the final tree with its tested tree
  recorded. Anything less is **blocked**.
- **`/merge`** keeps the runbook's clock and push budget per window, from
  its verified handoff. An active window never pauses while it waits; its
  deadline runs on. Waiting alone never opens a follow-on window: only a
  fresh ready handoff, or a PR update a landed prerequisite requires after
  the retest, does. Each window carries the cumulative push count, and the
  run stops at the hard caps. The push cap binds a resumed worker and a
  follow-on window too: with the budget spent, the worker only monitors
  and verifies its last push, a failure that needs another push is held,
  and no follow-on window opens.
- **Integration.** When a predecessor lands, by this delivery or outside
  it, record its merge commit. The dependant's earlier handoff is then
  stale: its next step is a recorded `retest` against that exact
  revision, before `/merge` or landing.
- No silent waiver. Every cap reached, gate held or rule applied against
  progress goes in the [exception log](templates.md#exception-log).

## Missing evidence

Preflight only the human or metered evidence the selected exit criteria
require, such as hands-on minutes, watt-hours or a second engineer's
reproduction. Never fabricate, estimate or weaken it; record `[unknown]`
until a genuine record arrives. A milestone is marked met only after its
evidence links are read and confirmed; placeholders never unlock work.

Before any experiment or spend, fill each matrix row's collection: the
method, who collects it, whether it is available now and when it must be
taken. A measurement taken only during a run (a meter, a timer, a trace)
must be ready before that run starts. Close a gap before the spend, not
after. Read each criterion's verb. One that says a result *can* be
reproduced is met by showing the means against the landed revision:
steps, inputs and tools checked to be available, with no second run. One
that requires a reproduction needs its recorded result; the means alone
are not one.

- An issue completes on its own acceptance checks; the Outcome completes on
  its exit criteria.
- Evidence isn't completion: a recorded run without its required
  independent check is not a pass.
- Hold only the gate the missing evidence blocks; continue other work.

## Membership

One verified Outcome per run: `deliver.py snapshot` refuses an issue whose
type isn't Outcome and fails on incomplete data. Its native sub-issues, in
any repository, are the membership. A board column, a label or a textual
reference confers no scope; an unlinked blocker is tracked and reported,
never implemented. Milestones and their permissions belong to this Outcome.

Refresh membership with `snapshot` and `reconcile` before each dispatch,
on every wake, resume and landing, and before declaring completion. Keep
existing owners and receipts. For each change `reconcile` reports a
kind ([tools.md](tools.md#reconcile-kinds)):

| Change | Action |
| --- | --- |
| A child joined (`joined`), or an excluded child reopened (`reopened`) | Classify it against the Outcome's exit criteria. A required, in-scope child is planned and dispatched without reapproval: move a reopened one out of `selection.excluded`, record it in `selection.issues` and `selection.joined` with the reason and time, and give it a slice. Optional or scope-expanding work is never added silently: list it, or batch it if a gate needs it |
| A blocker is a sub-issue with no slice (`member-blocker`) | Classify that child first, then model the edge as `start`. It is Outcome work, not an external dependency |
| An open blocker sits inside the same slice (`intra-slice-blocker`) | Record a `hold` on the slice until it is split or the GitHub dependency changes under its owner's authority; grouping never defers a blocker |
| A child is open although its slice landed (`open-landed`), or a blocker is open although its slice landed (`open-blocker-landed`) | Don't trust the landing: confirm closure and the merged revision from GitHub. Record a `hold` on each dependant whose gate that slice satisfies until the discrepancy is resolved, and batch it if it needs a decision |
| An open blocker is modelled only as `land` (`landing-only-blocker`) or not at all (`unmodelled-blocker`) | Add a `start` edge: no claim or implementation while a GitHub blocker is open |
| A child left or moved (`left`) | Hold writes to its slice and batch the question |
| A child closed early (`closed-early`, `not-planned`) | Stop writes; gather retrospective evidence; reconcile its slice |
| The snapshot is of another Outcome, or the Outcome closed (`other-outcome`, `outcome-closed`) | Act on nothing; re-snapshot, or stop and ask |

Closing every child doesn't prove the Outcome; its exit criteria do.

## Simulations

[simulations.md](simulations.md) lists events with the next action the
supervisor must take, and checks the helper's part of each.
