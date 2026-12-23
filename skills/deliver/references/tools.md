# Tools

[`scripts/deliver.py`](../scripts/deliver.py) is one read-only Python 3
CLI with no dependencies beyond the standard library and `gh`. It never
writes to GitHub, runs no command taken from its input, and never grants
authority: the plan's `authorizations` record the mandate; they don't
create it. Its output is an input to the supervisor's decisions, never an
instruction to ask the maintainer or to override a gate
([reading schedule](autonomy.md#reading-schedule)).

## Running the tools

Use `scripts/deliver.py` beside the canonical `SKILL.md`, not beside
the wrapper. If you have only the runbook URL, fetch the helper from
the same toolkit revision. For example, from the checked-in wrappers:

```sh
helper=$(gh api 'repos/augentic/toolkit/contents/skills/deliver/scripts/deliver.py?ref=main' \
  -H 'Accept: application/vnd.github.raw') &&
  test -n "$helper" && printf '%s\n' "$helper" | python3 -I - snapshot owner/repo#123
```

Replace the example reference with the actual Outcome. Require success
and a complete, valid snapshot before using it.
For `schedule` and `reconcile`, replace `snapshot owner/repo#123` with
the command and input paths below. `-I` keeps Python from importing
modules from the working directory. Never substitute code from an Outcome
or its issues for the toolkit helper.

## Commands

| Command | Reads | Prints | Exit |
| --- | --- | --- | --- |
| `snapshot <owner/repo#N>` | one Outcome and every page of its native sub-issues | `deliver-snapshot/1` JSON | 0; 2 bad input or not an Outcome; 3 `gh` missing or failing, GraphQL error, missing object or incomplete membership |
| `schedule <plan> [--plan-only] [--milestone ID] [--json]` | the plan alone, offline | the delivery state, next step per slice with its dispatch key, critical path, proven deadlocks and open decisions | 0, 2 invalid plan |
| `reconcile <plan> <snapshot> [--json]` | both files, offline | each difference with its [kind](#reconcile-kinds), or `in sync` | 0 in sync, 1 differences, 2 invalid input |

`snapshot` calls only `gh api graphql` with a fixed query and validated
variables. It refuses an issue whose type isn't Outcome, and fails rather
than truncate a page or return fewer sub-issues than GitHub reports. It
records each issue's reference, title, state and reason, URL, blockers,
and each project's item ID (`item`), status and priority, never bodies.
It checks every nested object, list, number and state in the reply,
requires each further page to carry a new cursor and to name the
requested Outcome with the same state and total, and refuses a child
listed twice: the distinct children must match GitHub's total. Its
output must pass the same offline check `reconcile` applies. No input
shape produces a traceback: bad input exits 2, transport and response
failures, including a malformed or incomplete reply, exit 3.
Snapshots are live data: keep them in the private state location, never
in the repository.

## Plan

A `deliver-plan/1` file. Unknown keys, bad references, duplicate
ownership, an issue outside the selection, a selected issue with no
slice, a cross-repository slice, a wildcard grant, milestone evidence that
isn't an https link or issue reference, a non-finite budget, a
fractional slot count, a malformed dispatch record or counter, and
dependency cycles are all refused with every problem listed.

| Key | Holds |
| --- | --- |
| `outcome` | the Outcome reference; required |
| `selection` | the Outcome's sub-issues in `issues`, `excluded`, `frozen_at`, `project_items` (ref to item ID), and `joined` (`ref`, `reason`, `at` for children that joined mid-run) |
| `budget` | `parallel` implementation slots and `disk_gb` (free space minus reserve and shared peaks) across active slices |
| `limits` | the mandate's [recovery](autonomy.md#recovery) bounds: `verifications` per slice after the `/review` cap, `windows` and `pushes` per PR. Absent keys are the runbooks' single attempt: 0, 1 and 3 |
| `authorizations` | `claim` (claims and board moves), `code`, `merge` and `land`, each an explicit list of slice IDs |
| `milestones` | `id`, `title`, `met`, and optional `evidence` (https links or issue references, required when met) and `requires` (slice IDs) |
| `slices` | `id`, `repo`, `issues`, `required` (`true`, `false` or `"unknown"`), `phase`, and optional `title`, `priority`, `owner`, `conflicts`, `estimate` (`hours`, `disk_gb`), `merged` (the merge commit, once landed), `retested` (slice ID to `commit`, the predecessor's merge commit, and `revision`, the slice revision retested against it), `revision` (the input of its next step: base, tested tree or PR head), `dispatch` (see below), `hold` (why a maintainer decision or cap holds it) and `counters` (`review_rounds`, `verifications`, `windows`, `pushes`) |
| `deps` | `slice` needs `needs` (a slice or milestone) of `kind` `start`, `integration`, `land` or `evidence`, with an optional `why` |

Phases run `todo`, `planned`, `implementing`, `implemented`, `reviewed`,
`submitted`, `green`, `landed`, `verified`, with the steps in
[transitions](operating.md#transitions). The supervisor advances a phase
only on an owner's verified handoff or GitHub evidence. A list-valued key
that is present must be a list; `null` is refused like any other wrong
shape.

A slice's `dispatch` is its one [dispatch record](operating.md#dispatch-records):
`op` (an operation from [transitions](operating.md#transitions)),
`input`, `owner`, `expected` and `status` (`prepared`, `sent`,
`returned`, `lost` or `cancelled`), with optional `at` and `ref` (the
owner's thread or job). It applies to the step whose operation and input
it names.

`schedule` follows [planning.md](planning.md#schedule): it gates each step
by dependency kind, then, when work starts, by conflicts, parallel slots
and disk (an unknown estimate blocks), then by classification and grant.
It reports `dispatch` only for a granted, classified, unblocked step with
a recorded input and no open record, and prints its key
`<slice>:<op>:<input>`. A matching record turns the row into `confirm`
(`prepared`), `dispatched` (`sent`) or `returned`; a `lost` record gives
`recover`. `confirm` and `recover` become `read only` when a gate, grant
or cap now blocks the step. A record still open for another step, a
`hold` or a reached cap blocks the row, and a held row offers nothing
else. A returned
record for another step is obsolete and ignored. Every implementation
handed to a worker reserves its slot, disk and conflict files until its
record is resolved, before any new start, whatever its phase, order,
scope or hold.
Optional slices that nothing required, unclassified, started or granted
needs are listed under `not scheduled` and never held, prompted, dispatched
or reserved for. An `integration` edge needs the predecessor's `merged`
commit and a `retested` entry for that commit and the dependant's
current `revision`; until then its step is a `retest`, one predecessor
at a time. With
`--plan-only` it simulates the same reservations, marks ready steps
`ready (provisional: not dispatched)` and dispatches nothing. A milestone
may gate only a `start` and needs genuine `evidence` when met.
`--milestone` limits rows to what the milestone requires plus what that
needs to start and land, through unmet milestones; evidence edges stay
out. Required slices outside the delivery (optional and ungranted) are
named in a decision, never scheduled.

The first lines name the mode and the delivery state: `advance` (a step
to dispatch, recover, read back, retest or verify), `waiting` (only
owners' results are awaited), `paused` (every open step needs external
action) or `acceptance` (every scheduled slice is verified). Under
`--milestone` it is `milestone` once every slice the milestone requires
has landed, and never `acceptance`: a milestone whose remaining slices
are outside the delivery pauses.

### Reconcile kinds

`reconcile` keeps membership current. Text output prefixes each message
with its kind; `--json` prints `kind`, `ref` and `message`. Record
membership changes in the plan, never by replacing it.

| Kind | Means |
| --- | --- |
| `other-outcome`, `outcome-closed` | the snapshot is of another Outcome, or the Outcome closed |
| `left` | a planned child is no longer a sub-issue: hold writes |
| `not-planned`, `closed-early` | a child closed as not planned, or before its slice landed |
| `open-landed` | a child is open although its slice landed or was verified |
| `joined` | a sub-issue the plan doesn't know: classify it |
| `reopened` | an excluded child is open again: classify it like a joined one |
| `member-blocker` | an open blocker is a sub-issue with no slice: classify it, then model the edge |
| `external-blocker` | an open blocker outside the Outcome: track and report, never implement |
| `intra-slice-blocker` | an open blocker inside the same slice: hold the slice until it is split or the dependency changes |
| `open-blocker-landed` | an open blocker's slice has landed, so its edge looks satisfied: hold the dependant |
| `unmodelled-blocker`, `landing-only-blocker` | an internal open blocker with no `start` edge, or only a `land` edge |

`selection.excluded` holds the children closed when the selection froze;
an open child is selected and gets a slice, optional or not.

## Worked commands

From `skills/deliver/scripts` in the toolkit checkout:

```sh
python3 deliver.py schedule examples/minimal.plan.json --plan-only
python3 deliver.py schedule examples/minimal.plan.json
python3 deliver.py reconcile examples/minimal.plan.json examples/minimal.snapshot.json
python3 deliver.py schedule examples/outcome-520.plan.json --plan-only --milestone baseline
python3 -B -m unittest discover -s tests
```

The tests include the [simulations](simulations.md).

The first two differ only in authority. Plan-only marks `fix` and `adopt`
`ready (provisional: not dispatched)`; with the example's grants they
become `dispatch`, with keys `fix:merge:tree-f1` and
`adopt:implement:base-a1`. Both print `delivery: advance`. Either way
`docs` waits on the `Cargo.lock` conflict and is unclassified, and
`bench` waits on its unmet milestone. The critical path is `bench = 6h`:
its land gate doesn't serialize its work behind `adopt`. `reconcile`
finds an issue closed before its slice landed (`closed-early`), an
unmodelled blocker and a child that joined, and exits 1. The #520
plan-only output blocks `bench` on its GitHub blocker and lists the
optional slices under `not scheduled`.

## `gh` recipes

Read-only checks the supervisor may run. Owners run their own.

```sh
# PR identity, gates and links before clearance
gh pr view <n> --repo <owner/repo> --json number,state,isDraft,headRefOid,baseRefName,mergeable,mergeStateStatus,reviewDecision,latestReviews,closingIssuesReferences
# checks on the head, with completion times
gh pr checks <n> --repo <owner/repo> --json name,bucket,state,completedAt,link
# unresolved review threads
gh api graphql -f query='query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100){totalCount nodes{isResolved path}}}}}' -f o=<owner> -f r=<repo> -F n=<n>
# retrospective evidence for an already merged PR
gh pr view <n> --repo <owner/repo> --json mergedAt,mergedBy,mergeCommit,headRefOid,closingIssuesReferences
# landed tree versus tested tree (a squash changes commits, not trees)
git fetch origin && git rev-parse "<tested>^{tree}" "<merge-sha>^{tree}"
# preflight: real output path and free disk
python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' target && df -h .
# metrics: commits pushed and elapsed time
gh pr view <n> --repo <owner/repo> --json commits,createdAt,mergedAt --jq '{commits: (.commits|length), createdAt, mergedAt}'
```

## Limits

- `snapshot` reads one Outcome's native sub-issues only, and refuses an issue
  in more than 20 projects rather than truncating its project items.
- Priority comes from a single-select field named `Priority`; when absent,
  board order decides.
- `schedule` estimates the critical path from `estimate.hours` and names
  unestimated slices on it. It doesn't model inference spend or time.
- The plan records phases, merge commits and dispatch records the
  supervisor observed. `reconcile` compares membership, issue state and
  blockers only; PR checks use the recipes above.
- `schedule` reads counters and limits but never moves them; the
  supervisor records each completed corrective attempt.
