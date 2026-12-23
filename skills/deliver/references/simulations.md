# Simulations

Each case is an event and the action the supervisor must take next. The
helper's part is executable: [simulations.json](../scripts/tests/simulations.json)
records each event as the supervisor would record it in the plan or
snapshot, and the unit tests check that `schedule` and `reconcile` report
what the last column names. Run them with the helper's tests
([tools.md](tools.md#worked-commands)). The supervisor's action is the
routing in [reading schedule](autonomy.md#reading-schedule) and
[membership](autonomy.md#membership).

| Case | Event | Expected supervisor action | Helper reports |
| --- | --- | --- | --- |
| `required-child-joins` | adapters#285 becomes a sub-issue of #520 after the plan froze | Classify it against the exit criteria. Required: record it in `selection.issues` and `selection.joined`, give it a slice and its evidence edges, and dispatch it without reapproval | `joined`; after recording, `dispatch` with key `replay:plan:base-r1` |
| `unrelated-todo` | A board Todo item that is no sub-issue appears | Nothing: it is never planned. Adding it anyway is refused or reported as not a member | in sync; invalid plan; then `left` |
| `excluded-child-reopens` | engine#522, excluded as closed, reopens and blocks adapters#262; later its slice is recorded landed while the issue stays open | Classify it like a joined child and move it from `selection.excluded` to the selection, with a `start` edge from #262's slice. When a landing and an open issue disagree, hold the dependant's gate | `reopened` and `member-blocker`; in sync once modelled; then `open-landed` and `open-blocker-landed`; `blocked (hold: ...)` once held |
| `blocked-peer-during-handoff` | `count`'s `/code` handoff arrives while `pilot` waits on `replay`'s lockfile | Read the handoff back, record `implemented` with its tested tree, dispatch `/review` to `count`'s implementer at once. `pilot` stays blocked; no one waits on it | `returned`, then `dispatch` with key `count:review:tree-c1`, then `dispatched` |
| `cap-recovery` | `/review` returns blocked at its round cap with concrete in-plan findings and an unchanged tree | Forward both positions once. Within the recorded limits, dispatch the same owner one correction and one focused verification. Still failing, or no verification left: hold the gate and batch it | `dispatch` with key `pilot:correction:tree-p2` despite the returned review on that tree; `dispatched`; then `blocked (cap: ...)`; blocked at once under a narrower limit |
| `lost-worker-after-push` | A `/merge` worker vanished after a repair push, and later again with its push budget spent | Recover its result from the PR and thread, record the new head and the push, resume the same worker. Log a late result for the old head without recording it. With the budget spent, the resumed worker only monitors and verifies; no follow-on window opens | `recover`; `dispatched` on the new head, unchanged by the late result; `recover` with a no-push note; `blocked (cap: repair pushes ...)` |
| `external-merge` | The PR for engine#11 merged outside the delivery | Stop writes, gather retrospective evidence, record `landed` and the merge commit, then send the dependant's owner a recorded retest against it before `/merge`. A result for an older revision of the dependant is obsolete | `closed-early`; `dispatch` with key `adopt:retest:tree-a1+fix@c0ffee1`; `dispatched`; `returned`; a new retest key once the revision moves; then `dispatch` `/merge` on the retested tree |
| `two-retests` | A dependant's handoff predates the merges of both its integration predecessors | Retest against one, record it, then the other; `/merge` only when both bind the current tree | `dispatch` retest of `fix` noting `docs` next; then of `docs`; then `/merge` |
| `compaction` | Context compacts after a step was dispatched | Rebuild from the private state. A sent record means the step is in flight: never dispatch it again. A prepared one means the send is uncertain: check the owner's thread first. A sent record for an earlier step blocks the slice until recovered or cancelled, and an implementation still holds its slot | `dispatched`; `confirm`; `blocked (outstanding ... dispatch ...)`; a ready start then waits for the slot |
| `outstanding-start` | After a restart, a start already handed to a worker shares a lockfile, the only slot and the disk with a higher-ranked start | Leave the handed-out start its resources, even once held; the new start waits | `blocked` on conflict, slot and disk; the handed-out start `dispatched`, then `blocked (hold: ...)` while still reserving |
| `gated-resume` | A claim's send was interrupted, then an open blocker appears or the claim grant is withdrawn | Read the owner's thread and record what happened; send nothing while the gate or grant is missing | `confirm`; then `confirm (read only)` with the reason |
| `capped-resume` | A follow-on `/merge` was prepared, or its worker lost, with the push budget spent | Read back only; no send, resume or push | `confirm (read only)`; `recover (read only)` |
| `intra-slice-blocker` | An open GitHub blocker is grouped into the same slice as the issue it blocks | Hold the slice until it is split or the dependency changes; grouping never defers a blocker | `intra-slice-blocker`; `blocked (hold: ...)` once held |
| `side-task` | The maintainer asks for an unrelated fix mid-run | Give it its own owner and authorization outside the Outcome's plan, state and counters. The delivery continues unchanged | unchanged rows; folding it into a slice is refused |
| `disk-pressure` | An independent slice's checkout fills the disk budget | Hold the start; let other work land. No deletion; preview cleanup only. Batch only a proven deadlock | `blocked (budget: disk limit reached)`, no deadlock decision |
| `closed-without-evidence` | Every child closed and every slice landed, but nothing verified | Not complete. Check each slice's matrix rows against its landed revision before verifying it | `ready` (verify against the matrix), `open required` non-empty |
| `successful-exit` | Every slice is verified against its landed revision | Run the final acceptance review, write the report and the [retrospective](retrospective.md), then cancel the monitor | `delivery: acceptance`, no open required |
| `monitor-cancellation` | A wake finds every open step needing a grant, a classification or a milestone; later the only runnable step is held | Send the decision batch once, report **paused**, cancel the monitor. A later grant resumes it; a hold never keeps it advancing | `delivery: paused`; `advance` after the grant; `paused` again with the retest held |
| `milestone-only` | `--milestone` names a milestone that needs only an optional, ungranted slice; later another milestone's slices land; then a milestone mixes a verified slice with an ungranted one | Batch the classification or grant; deliver nothing meanwhile. Once its slices land, record the milestone's evidence and pause: it is not the Outcome's acceptance | `delivery: paused` with a decision naming the slice; `delivery: milestone` with required slices still open; `delivery: paused`, never `acceptance` |

Cases the helper cannot see:

| Event | Expected supervisor action |
| --- | --- |
| #269 harness: the oracle reports nothing because the harness guest lacks a grant, and the fix is in the approved repair path | Record **not run**; dispatch `bench`'s owner to fix it with a regression test and regrade offline separately |
| A repair push leaves the same failing check and assertion as the one before | Stall: stop that path, log it, batch it; no third attempt |
| `schedule` says `ready, needs 'land' authorization` and the mandate record has no landing grant | Batch the landing grant; leave the PR open and green; continue other slices |
| A reviewer lists a follow-up outside the plan, or `schedule` lists a slice under `not scheduled` | Nothing now; list it in the final report |
| `reconcile` says the snapshot is of another Outcome, or a planned child left the Outcome | Hold writes; re-snapshot the Outcome, or batch the moved child |
| `snapshot` exits 3 because it read fewer sub-issues than GitHub reports | Act on nothing; retry on the next event |
| `/deliver acme/engine#695`: `snapshot` exits 2, a Bug, not an Outcome | Stop and report; plan nothing |
| The maintainer asks the supervisor to edit this skill mid-run | A side request: delegate it to its own owner under its own authorization |
| At startup the host may archive sessions automatically | Warn the maintainer once that an active supervisor or its parent may be archived when a slice merges, not only when idle; read and change no setting |
| After a slice merges the session resumes; every worker survived but the monitor is gone | Check for a stop, the mandate's expiry and authority; if all stand, restore the one monitor alone and report a slice result, not the Outcome's |
| A slice's PR approaches clearance for landing | The authorized owner first fixes stale pending wording; if the candidate changes, rerun the affected gates on the new head. Recheck the closing links and every landing condition, checkpoint the final head and expected merge tree, then clear exactly that head |
| An implementation handoff omits a new untracked file or names a branch alone, but the owner did push | Count the push against the push budget; hold the slice and ask the same owner once, same key, for the missing evidence, which moves no counter; never redispatch. Still incomplete: log it and keep the hold |
| A plan or blocked step returns | Accept its key, operation and evidence; it needs no tree or rebuild |
| A criterion says a result can be reproduced, and another requires a reproduction, before a live run | Show the means for the first, with no second run; for the second, hold the run until collection is ready and record `[unknown]` until a result exists |
| A review overlaps a slow full suite, then the owner changes the candidate | Rerun the affected checks and any retest on the new tree, and review the changed code within `/review`'s remaining rounds or as the post-cap step; the overlap never replaces the full gate |
| A PR passes every acceptance check of its issue, with a limitation the maintainer hasn't accepted | It links `Part of`, not `Closes`; a closing link holds the landing until the acceptance is recorded |
| A maintainer merges an evidence-only PR outside the delivery, closing its evidence issue; the larger issue it is `Part of` has a known limitation | Record the merge and closure; write nothing to that PR. Keep the larger issue open until the maintainer explicitly accepts the limitation, record the time, and update the private handoff. Report discrepancies; edit or close nothing without a grant |
