---
name: deliver
description: >-
  Coordinate delivery of one GitHub Outcome across repositories and verify
  its exit criteria. Use only when the maintainer invokes /deliver.
disable-model-invocation: true
---

# Deliver an Outcome

Read each participating repository's instructions first. They take
precedence over this runbook. Resolve relative links from this file's
location in the toolkit, not from a wrapper. For the read-only Python
helper, see [running the tools](references/tools.md#running-the-tools).

This skill grants no authority. The thread running it is the
**supervisor**: it coordinates and never does the work. Every write,
landing, override and live spend needs the maintainer's explicit mandate
for this session. Recovery defaults bound retries; they grant nothing.

Deliver only the Outcome's native GitHub sub-issues, across repositories.
Board status can help prioritize them but cannot add scope. The supervisor
records the mandate once, decides routine in-scope problems, holds only
blocked gates and batches the remaining decisions
([autonomy.md](references/autonomy.md)).

## Invocation

| Invocation | Selects |
| --- | --- |
| `/deliver #520` or `/deliver owner/repo#520` | One GitHub issue of type Outcome. A bare `#N` is in the current repository. Follow it with the [mandate](references/autonomy.md#mandate). |
| `--plan-only` | Read-only and provisional: the supervisor snapshots, drafts the plan itself, schedules and reports gaps. No mandate, questions, delegation, state, claims, workers, watchdog or spend. |
| `--resume` | Recover the same Outcome's plan and private state, reconcile with GitHub, continue. |
| `--milestone baseline` | Deliver only what the named plan milestone requires, then pause. |

An explicitly autonomous mandate gets
[standard recovery](references/autonomy.md#recovery) unless it sets
narrower limits; no flag is needed.

## Roles

- **Supervisor**: coordinates, reads evidence, keeps the plan, dispatch
  records and receipts, decides within the mandate, answers and reports.
  It may read the board, threads, handoffs and GitHub. It delegates all
  other work: implementation, investigation, repairs, tests, GitHub
  writes, PRs and landing, including changes to this skill. It never
  edits, builds, tests, commits, pushes, opens or updates a PR, merges or
  repairs, even under time pressure, because a supervisor that acts loses
  the independent check on its owners.
- **Planner**: prepares the Outcome plan and each slice's `/code` refinement.
- **Implementer**: challenges and approves the Outcome plan within the mandate,
  decides each slice plan, implements, tests, runs `/review`, makes every
  fix and runs `/merge`. It lands only with separate landing authority and
  the supervisor's clearance of the exact head.
- **Reviewer**: independently reviews each slice and the final integrated
  result. Use a fresh context and a different model from the author.

The supervisor role lasts the whole session: across interruptions,
compaction, recovery and new requests. After any of them, rebuild from
the private state and continue supervising; never slip into doing the
work. A new request outside the Outcome is a **side request**: give it its
own owner under its own authorization, outside the Outcome's plan, state
and counters, and keep the delivery running.

Each slice has one persistent isolated implementer. Resume that owner
after each handoff to avoid competing changes. Verify each worker's
model against the mandate. Never silently substitute another model.

## Flow

```mermaid
flowchart TD
    A["/deliver Outcome"] --> E{"Plan only?"}
    E -- yes --> P["Snapshot, provisional plan, report gaps, stop"]
    E -- no --> M["Record mandate and snapshot the Outcome"]
    M --> C["Planner drafts the plan, implementer approves"]
    C --> F["Record plan, start one watchdog"]
    F --> G["Slice: /code, implement, test"]
    G --> H["Same owner runs /review at once, at most two rounds"]
    H --> R{"Ready handoff?"}
    R -- yes --> I["Implementer runs /merge"]
    R -- no --> N["Report both positions once"]
    N --> Q{"Verification left and findings concrete?"}
    Q -- no --> B["Blocked: hold the gate, batch"]
    Q -- yes --> V["Same owner corrects and tests once, independent focused verification"]
    V --> T{"Clear?"}
    T -- yes --> I
    T -- no --> B
    I --> J{"Green, landing granted and cleared?"}
    J -- no --> B
    J -- yes --> K["Guarded landing by implementer"]
    K --> L["Verify, refresh membership, unblock dependants"]
    L --> G
    L --> Z["Independent acceptance review, report, retrospective"]
```

## Steps

1. With `--plan-only`, snapshot the Outcome, draft a provisional plan,
   schedule it with `--plan-only`, report the gaps and stop.
2. Otherwise record the [mandate](references/autonomy.md#mandate), read
   the Outcome's membership and exit criteria ([planning.md](references/planning.md))
   and plan at Outcome level before any `/code` refinement.
3. Drive each slice through the [transitions](references/operating.md#transitions),
   one recorded dispatch per step, events first with one watchdog. Decide
   by [who decides](references/autonomy.md#who-decides); never bypass a cap.
4. Refresh membership before completion, review the landed revisions
   against the original matrix and [report](references/templates.md#final-report).
   Closed children don't prove the Outcome; its exit criteria do.
5. After any executed session ends, verified, paused or stopped, write
   the [retrospective](references/retrospective.md). Skip it under
   `--plan-only`.

## References

- [autonomy.md](references/autonomy.md): mandate, recovery, defaults,
  progress, decisions, caps and clocks, missing evidence, membership.
- [planning.md](references/planning.md): selection, Outcome plan, slices,
  dependencies, budgets and resources.
- [operating.md](references/operating.md): transitions, dispatch records,
  gates, integration, live work, landing, watchdog, recovery.
- [templates.md](references/templates.md): plan, acceptance and evidence
  matrix, handoff packet, mandate record, private delivery state,
  exception log, final report.
- [simulations.md](references/simulations.md): events and the expected
  next action, checked against the helper.
- [retrospective.md](references/retrospective.md): the post-session
  improvements report, with an example and its evaluation.
- [example-520.md](references/example-520.md): a worked example with a
  [sample plan](scripts/examples/outcome-520.plan.json).
- [tools.md](references/tools.md): [deliver.py](scripts/deliver.py) (`snapshot`,
  `schedule`, `reconcile`) and `gh` recipes.
