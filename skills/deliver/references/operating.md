# Operating a delivery

The supervisor coordinates; owners act ([roles](../SKILL.md#roles)). A
step the supervisor dispatches is never done by the supervisor, however
slow the owner or close the deadline.

## Mandate

Use the maintainer's explicit instructions for this delivery in this
session. Record them once and ask only about gaps blocking the first gate
([autonomy.md](autonomy.md#mandate)). The mandate names:

- The Outcome, its exit criteria, participating repositories, bases and exclusions,
  and whether filing new prerequisites as sub-issues is granted.
- Claims and other GitHub writes, delegation (including nested review),
  the models for each role, and the intent within which the implementer
  may approve plans.
- Topic commits, pushes, one PR per repository change and repairs, all by
  the slice's implementer. It verifies the base repository's
  visibility just before creating a PR and follows the session's sharing
  rules.
- **Separately**, permission to merge the selected changes once gated.
  `/merge` submits and monitors; it never lands.
- Whether an administrative override for a missing approving review is
  authorized for named PRs. Permission to merge does not grant it.
- Live evaluations, their inputs and spend limits.
- The retry and resumption policy. `/merge` is one bounded attempt with
  its own deadline and repair budget. An autonomous mandate gets
  [standard recovery](autonomy.md#recovery) unless it sets narrower
  limits; the rules are in [caps and clocks](autonomy.md#caps-and-clocks).
- Which routine in-scope decisions the supervisor may take
  ([who decides](autonomy.md#who-decides)).

Read each repository's instructions, its local `/code`, `/review` and
`/merge` wrappers and their linked shared runbooks in full to check gates.
Each owner reads them before acting. If a required runbook, check or
landing rule is missing, hold that step and continue independent work.
Never infer approval from a plan, a bot, a receipt or a completed child.

Before scheduling, check each base branch's review rules and the GitHub
identity that will author the PRs. If another person's approval is
required, find the review path early: a maintainer authorizing in chat
cannot approve their own PR on GitHub.

## Transitions

Each slice moves through these phases in order. A step's evidence is
what the supervisor reads back before it records the next phase; until
then the phase stands. `deliver.py` holds the same table, and its tests
check the two agree.

| Phase | Operation | Step | Owner | Grant | Gates | Evidence that completes it |
| --- | --- | --- | --- | --- | --- | --- |
| `todo` | plan | claim and /code plan | planner | claim | start | claim read back; slice plan against the fetched base |
| `planned` | implement | decide plan and implement | implementer | code | start | implementation started under the decided plan |
| `implementing` | implement | implement and test | implementer | none | none | /code handoff with its tested tree |
| `implemented` | review | /review the tested tree | implementer | code | none | ready post-review handoff, or the capped review's report |
| `reviewed` | merge | /merge | implementer | merge | start, integration | PR recorded at the handoff's tested head |
| `submitted` | merge | follow checks, repair in the window | implementer | none | none | two green snapshots on one head |
| `green` | land | clear head, guarded landing | implementer | land | start, integration, land | merge commit, issue closure and board read back |
| `landed` | verify | verify against the matrix | supervisor | none | every kind | matrix rows checked against the landed revision |
| `verified` | none | none | none | none | none | none |

Two operations replace a phase's own step:

- **retest** (grant `code`): in `reviewed` or `green`, once a predecessor
  on an `integration` edge has landed with its merge commit recorded,
  the same owner retests its current revision against exactly that
  commit. Its input is `<revision>+<predecessor>@<merge commit>`, so it
  needs the slice's `revision`, and a moved revision makes an earlier
  result obsolete. Its fresh handoff is recorded as the slice's new
  `revision` and a `retested` entry binding that revision to the commit.
  Several pending retests run one at a time; only when every one matches
  the current revision does `/merge` or landing follow.
- **correction** (grant `code`): in `implemented`, at the `/review` cap
  with a focused verification left, the same owner makes the one
  post-cap correction and a fresh reviewer verifies it.

- **No idle hand-off.** A verified `/code` handoff is recorded as
  `implemented` and `/review` goes to the same owner in the same pass,
  whatever other slices are doing. A blocked peer never delays it.
- **Claims and GitHub writes.** The `todo` step needs the mandate's
  claim grant, separate from `code`. Without it, the planner plans
  read-only and the dispatch tells the owner not to claim: `/code`
  otherwise treats its invocation as permission to claim. No delivery
  grant authorizes editing an issue or filing a follow-up; those need
  their own grant.
- **Holds.** A maintainer decision, a stall, a capped review the limits
  cannot recover, or a reconcile discrepancy is recorded as the slice's
  `hold` and batched. A held slice offers no step at all, so it never
  keeps the delivery advancing. An implementation handed to a worker
  holds its slot, disk and lockfiles until its record is resolved or
  cancelled, whatever phase or hold the slice now records.
- **Retry budgets.** The plan's `counters` move only on a completed
  corrective attempt ([counting](autonomy.md#counting-and-progress)) and
  never reset; its `limits` record the mandate's
  [recovery](autonomy.md#recovery). At the `/review` cap with no
  verification left, at the window cap, or when a follow-on window
  starts with the push budget spent, the step is held. A worker resumed
  with the push budget spent only monitors and verifies its last push; a
  failure that needs another push is held.

## Dispatch records

Every step sent to an owner has one durable record on its slice: its
operation, its input (the slice's `revision`, or the retest's
predecessor commit), the owner and its thread, the expected evidence
and a status. `schedule` prints the step's key,
`<slice>:<operation>:<input>`; one key is one dispatch. A review and its
post-cap correction on the same tree have different keys.

1. Record the step's input as the slice's `revision` first: `schedule`
   dispatches nothing without one.
2. Write the record as `prepared`, then send the step. Its expected
   evidence is the [handoff packet](templates.md#handoff-packet) the
   operation owes, and the step asks for it.
3. Once the owner's thread shows it received the step, mark it `sent`.
4. On the owner's result, mark it `returned`, read its
   [handoff packet](templates.md#handoff-packet) back, and record the
   next phase or a hold.

- **Idempotent.** A `sent` record for the current key means the owner has
  the step: never send it again, even after compaction or a restart.
- **Uncertain sends.** A `prepared` record means the send may or may not
  have happened (`confirm`). Read the owner's thread first: mark it
  `sent` if the step arrived, otherwise send it then. Sending, like
  resuming a lost worker, needs every gate, grant and cap the step
  needs now; when one fails `schedule` says `read only`: read back,
  record, and send or resume nothing.
- **Lost results.** If an owner ends without a handoff, mark the record
  `lost`. Recover the result from its branch, PR, checks and thread, and
  resume the same owner. A push it made counts; never start a duplicate
  worker or open a second PR.
- **Incomplete packets.** A packet missing what its
  [kind](templates.md#handoff-packet) requires, whose candidate doesn't
  rebuild, or whose results name another revision advances nothing
  automatically. Read back what the owner did regardless: a push, PR or
  check run counts, as for a lost result. Hold the slice and ask the
  same owner, under the same key and within current authority and
  time, for one clarification of the evidence only. Never redispatch
  the operation. If the clarified packet still fails, log it and keep
  the hold for a decision. The clarification moves and resets no
  counter; a push, review round or verification read back still moves
  its own.
- **Obsolete events.** A result applies only to the record whose
  operation and input it names. A late result for an earlier step or
  head is logged, never written over the current record, and advances
  nothing. A record still `prepared` or `sent` for another step blocks
  the slice until it is recovered or cancelled.
- When a push is read back during a window, record the new head as the
  slice's `revision` and the record's input; the window continues.
- Read live GitHub state before re-sending any write, so a push or PR that
  already happened is found, not repeated.

## Drive each slice

1. **Plan.** The planner refines the slice's `/code` plan from the approved
   Outcome plan against the fetched base. The supervisor sends it to the
   slice's implementer, who accepts or adjusts it within delegated
   intent, records the decision and implements. For a delegated decision
   it diagnoses the discrepancy, states the recommendation and proceeds.
   The supervisor forwards that authority to the worker and reviewer.
   Claim only under the claim grant, and never while an open GitHub
   blocker remains: `/code` neither claims nor implements against one.
   Recheck Outcome membership, ownership, dependencies and PR overlap just
   before claiming. Read back the assignee and, when the issue is on a
   board, the new status on the exact item.
   Report partial or contested claims.
2. **Test.** The implementer runs tests; the supervisor checks the evidence.
   Report actual scope (packages, features, filters and tests executed).
   Run the cheap checks first: fixtures, lint and the affected tests,
   then the full gate, then any expensive proof such as a live run.
   Cheap runs never replace the repository's full suite. Any change to
   the candidate invalidates the results it affects: rerun them and any
   retest of the old tree. A change to reviewed code is reviewed within
   `/review`'s remaining rounds, or else as the post-cap step in
   [caps and clocks](autonomy.md#caps-and-clocks), never in a third
   round. A `/merge` repair or a wording-only fix follows its runbook and
   needs only the checks it affects. See [Live work](#live-work).
3. **Review.** As soon as the handoff is verified, the implementer runs
   `/review`, which starts a fresh, isolated, read-only reviewer on the
   exact tested tree, using a model different from the author's. Verify
   model identities; don't silently substitute. Pass the approved plan
   and latest handoff intact. Where the runbooks permit, an optional
   review may overlap a slow gate, but only on the immutable tested
   candidate the gate runs on. `/review` fixes confirmed must-fix
   findings and re-reviews once: two rounds at most.
   Must-fix findings left at the cap, and disagreements, come back to the
   supervisor with both positions, which follows
   [caps and clocks](autonomy.md#caps-and-clocks). If corrections recur,
   agree the acceptance matrix with the reviewer, including refusals and
   unchanged state, before further fixes.
4. **Submit.** Dispatch `/merge` to the worker only on a ready post-review
   handoff. It submits from its own worktree. A child may inherit another
   issue's uncommitted files: the worker compares the staged tree with the
   final tested tree on the same base, excluding other issues, drafts and
   run output, inspects the PR diff against the actual destination and
   labels checks honestly if the tree moves. It keeps `/merge`'s deadline
   and repair budget and makes every repair. If a window ends with in-scope
   work left, open the next preauthorized window only on its verified
   repaired handoff, recording the cumulative pushes. Waiting on a
   dependency opens no window. Never silently reset a deadline or waive a
   gate. Require two complete green snapshots on the
   same head: required checks passed, reviews finished, no outstanding bot
   findings. Don't relabel a blocked handoff to submit it. A separately
   agreed evidence-only PR closes only its evidence issue.
5. **Land.** Outside `/merge`, with separate landing authority, the
   supervisor rechecks PR identity, base, head, mergeability, approvals,
   findings and `closingIssuesReferences`. It writes a durable checkpoint
   of the private state (cleared head, expected merge tree, dependants
   to retest), then clears the head SHA. The
   implementer merges guarded by it. A changed head invalidates green; for a moved
   base, send the affected gates back to their owners. If approval alone is
   missing, leave the PR open unless an override was authorized; then
   verify the admin role, all checks and reviews, the live base tip and
   the expected merge tree, and use `--admin --match-head-commit <sha>`
   only on the named PRs. Never override a requested change, a pending or
   failed check or another blocker. Never change rules or enable
   auto-merge. The worker fetches the base and verifies the merged tree,
   issue closure and board status where applicable (partial issues stay open). The
   supervisor checks that evidence, records the merge commit as the
   slice's `merged`, reports discrepancies rather than forcing closure, and
   dispatches newly unblocked work. Dependants on an `integration` edge
   retest against that commit first. A slice landing is intermediate:
   report it as that slice's result, never as the Outcome's, and run
   [recovery](#watchdog)'s checks before yielding.

**Already merged.** If a PR merged before clearance, stop writes to it.
Report retrospective evidence apart from premerge clearance: merge actor
and time, tested versus landed tree, when checks, reviews and threads
completed on the actual head, issue closure and board. Surface missing
checks and discrepancies. Never claim the agent merged from the account
alone. Reconcile before unblocking dependants.

## Issue links

Use `Closes #N` (or `Closes owner/repo#N`) only for an issue the PR
resolves: every acceptance check shown, and no known limitation the
maintainer hasn't accepted. Otherwise use `Part of #N`, which is only a
mention. An agreed evidence-only PR closes its evidence issue and names
the larger issue it partly addresses with `Part of`. After creating or editing a PR,
check `closingIssuesReferences` against the expected repository and
number, and stop before landing on a missing or unintended link.

- **Reconcile.** Before and after landing, and on any event, read back
  links, issue state, edits, closures, PR text and any maintainer
  acceptance with its time. A manual edit, close or reopen and an
  external merge are facts to record, never to undo. Preserve links
  others added.
- **Before landing.** The owner checks the candidate's docs and PR text
  for claims still marked pending, or contradicting the evidence, that
  landing would leave stale. It updates the wording and links it may
  edit. The supervisor then rechecks `closingIssuesReferences`, and holds
  the landing on a closing link to an issue with an unaccepted limitation.
- **Limitations.** An issue whose checks pass with a known limitation is
  complete only on the maintainer's explicit acceptance of it, recorded
  with its time. Acceptance is a decision, not write authority: closing
  or editing the issue still needs its grant.
- **After landing or a late acceptance.** Check that unfinished parents
  stayed open, and update the private handoff and state. Never write to
  a PR merged outside the delivery. Report discrepancies; never edit or
  close an issue automatically.

## Engine and adapters without a release

The consumer slice's worker does this; the supervisor checks the evidence.
Distinguish **merge to main** from **publish a release**. When a consumer
uses a Git dependency, pin the **merged** commit, not the PR head. For a
Cargo workspace, set `package` to the dependency's package name and check:

```sh
cargo update -p "$package" --precise "$merged_sha"
git diff -- Cargo.toml Cargo.lock
cargo tree --locked -i "$package"
```

- Every crate from that Git source, host-only test dependencies
  included, resolves to that commit. Restore only incidental churn Cargo
  reselects, preserve others' edits and repeat the locked check.
- Keep the Git declaration and commit the lockfile pin. Never ship a
  sibling path, local override or PR-only commit.
- If a constraint blocks resolution or WIT changed, plan and test the
  consumer migration; never hide it with a version bump.
- Rebuild the components, run the consumer's full suite and exercise the
  changed boundary with the matching engine: metadata loading alone
  doesn't prove a build or verdict works. Record both revisions and which
  calls succeeded in the PR. Matching versions prove nothing about
  unreleased builds.
- With a shared lockfile, the chosen commit must contain every adopted
  fix. Never move a pin backwards; retest both consumers if their shared
  interface changed. Sequence compatible source fixes before a breaking
  target migration.
- Keep engine and component digests fixed for a whole evaluation round.
- Require a release only when acceptance or distribution needs published
  artifacts. Never publish or cut a release on delivery authority alone.

## Live work

- Freeze inputs, checks and the stop rule before inference, and keep them
  frozen when main advances. Tie each result to the exact inputs,
  including prompt and probe versions.
- Preflight the toolchain where the worker runs. Before an authenticated
  run, review the invocation and helpers with a dummy value. Inherit
  credentials only into the intended process. Never put a secret in
  arguments (including `env` assignments and `grep` patterns), traces,
  logs or fixtures, or give credentials to reviewers or build scripts. If
  exposure is suspected, pause live runs, alert the owner privately and
  recommend rotation; never repeat the value.
- Decide before a turn what must survive the checkout. A scratch
  directory, ignored state or shared `target/` isn't a handoff. Save
  sanitized evidence in the card. Keep a multi-step experiment's target
  repository and change store together in an approved private location.
  Verify the result ref and saved proposal before resuming; if either is
  lost, start a new round. Never splice an amendment onto another run.

**Grading.** Record failures as well as passes. A published candidate that
fails the independent check is not a baseline. Report **no candidate** or
**not run**, never zero. Distinguish a harness failure from a product
failure: preserve the raw output, fix and test the equipment against the
unchanged rubric, and regrade the identical candidates offline as a
separate result. A grade needs every expected scenario ID exactly once;
never hide a live retry in grading. Never tune an oracle to a candidate;
recheck a changed probe offline against passing and failing fixtures and
the original candidates. An authorized repeat changes only the diagnosed
confounder and keeps both rounds.

**Repair path.** A failed experiment keeps its card. Reproduce each
independent refusal offline, add a regression test that fails before the
fix, and resolve the cause through the same plan, review and landing
gates. Never discard conflicting evidence or relax a gate. After landing,
rebuild the pinned pair and return to the original experiment within its
stop rule and budget, or batch the missing permission. Continue offline
work while live runs are paused. Close only on the original evidence,
including any amendment and negative control.

## Watchdog

The supervisor owns the plan and receipts until every original exit criterion is
verified. Events drive progress: an owner's handoff, a completion
notification or a GitHub result starts the next pass at once. One
recurring supervisor monitor (every five minutes, bounded by the mandate)
is only the backstop for a lost event. Its reason names the delivery and
tells the supervisor to reconcile and dispatch owners, never to do the
work. Verify the next
wake, record its ID and expiry, and renew it while work remains
authorized. A wake never renews a deadline or grants authority.

At startup, if the host may archive sessions automatically (an
auto-archive setting, say), warn the maintainer once that archiving
stops supervision, and that it may archive an active supervisor or its
parent when a slice merges, not only when idle. Never read or change a
setting unless asked.

At startup, on every event or wake, after interruptions and **before
yielding**:

1. Refresh [membership](autonomy.md#membership) with `deliver.py snapshot`
   and `reconcile`. Check the private state against the latest handoffs,
   jobs and PRs. Check live state before dispatching a
   retried write. A failed watch is not a CI failure; read GitHub.
2. Advance every ready slice by dispatching its owner, reading `deliver.py
   schedule` as input ([reading schedule](autonomy.md#reading-schedule)).
   A reviewed change with no PR gets `/merge`; a failing check or
   actionable finding goes to the worker; a green PR gets landing checks
   and, if authorized, clearance; a landed prerequisite unblocks its
   dependants. Count only completed corrective attempts and check
   [progress](autonomy.md#counting-and-progress).
   Resolve in-scope problems proactively; never make the maintainer
   dispatch work or manage timers. Log each exception and add decisions the
   mandate leaves open to the batch.
3. Name each wait's owner, expected result and next wake in its
   [dispatch record](#dispatch-records). A board label is not an owner.
   Never dispatch `/merge` on an intermediate diff. If a job ended
   without a handoff, recover its result or resume the same worker;
   never start a duplicate. If a wait persists across two checks, verify
   the job is alive and restore a lost wake.
4. Compact the private state: the plan with its dispatch records,
   counters and holds, the ledger, the open exceptions and the monitor.
   Move resolved detail to the exception log. After compaction or a
   restart, this state alone must resume the delivery without repeating
   a step. It never replaces the fresh checks in step 1.
5. Yield silently only with a verified wake. If the monitor fails, arrange
   a bounded replacement or a confirmed completion wake, or report a loss
   of supervision.

Report by exception: a decision batch, a held gate, a cap, a loss of
supervision, paused or the final report. Routine progress stays in the
state, not in messages to the maintainer.

**Recovery.** On every resume and after each landing, first check for an
actual stop (a maintainer stop or cancelled session), the mandate's
expiry and that its authority still stands. If one fails, report it and
restart nothing. An archived or interrupted session is no stop by
itself. Otherwise, if the monitor is missing, restore it alone, even
when every worker survived; never create a second one. If workers
vanished too, rebuild state from the private file, GitHub and threads,
and resume each in its own thread. Substitute only with consent.

Cancel the monitor when all exit criteria are verified, the maintainer stops
the delivery, or every remaining path needs external action. In the last
case report **paused**, not complete, with the evidence, who must act and
where to resume. Never pause independent work for one blocker. Send the
decision batch once, when nothing else can advance, and again only with
new decisions; never repeat an answered question. Whichever way the
session ends, write the [retrospective](retrospective.md) after the
report.

## Final acceptance

When every required slice has landed, a fresh reviewer runs one final
independent acceptance review of the integrated landed revisions against
the original acceptance matrix, including each negative control. It names
evidence only a human can supply, such as a second engineer's
reproduction. The supervisor then writes the
[final report](templates.md#final-report) and the
[retrospective](retrospective.md).
