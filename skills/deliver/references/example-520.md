# Worked example: Outcome #520

This example uses fictional repositories and a fixed snapshot. Outcome
`acme/engine#520` asks a second engineer to reproduce a service, change
it and verify both versions independently. The issue numbers illustrate
the dependencies, not the current state of a live project.

## Read

For a real Outcome, [snapshot it](tools.md) before planning. Here the
snapshot lists 19 sub-issues: 10 closed (one not planned) and 9 open. The
closed ones are excluded from the plan. GitHub records three
blockers among the open ones: #269 and #263 on adapters #262, and #521 on
#645.

## Classify

The exit criteria and **Ordering** decide what is required.

| Exit criterion | Needs | Slice |
| --- | --- | --- |
| Review the change: request the JSON count once | engine#695 | `count` |
| Observe both commits, with the negative control | adapters#262 | `pilot` |
| Measure the whole service against 57 scenarios | adapters#269 | `bench` |
| Repeat with independent replay | adapters#285 | `replay` |
| Reproduce the result | a second engineer | human evidence, not a slice |

Ordering says the terminal check (#645, #521) and adopting an
engineer's commit (#513) are not required, and nothing requires the
duplicate-delivery consumer (#263): they are optional. No criterion names
#289 (unrequested settings and headers), so it is `unknown` and goes to
the maintainer.

## Dependencies and milestones

Milestones are drawn apart from slices. Solid edges are dependencies,
labelled by kind; dotted edges touch a milestone.

```mermaid
flowchart TD
    subgraph required["Required"]
        count["count: engine#695"]
        pilot["pilot: adapters#262"]
        bench["bench: adapters#269"]
        replay["replay: adapters#285"]
    end
    subgraph optional["Optional or unknown"]
        settings["settings: adapters#289, unknown"]
        consumer["consumer: adapters#263"]
        sandbox["sandbox: engine#645"]
        terminal["terminal: engine#521"]
        adoptc["adopt-commit: engine#513"]
    end
    MB{{"Milestone: baseline"}}
    count -- integration --> pilot
    pilot -- start --> bench
    replay -- evidence --> pilot
    replay -- evidence --> bench
    pilot -- start --> consumer
    sandbox -- start --> terminal
    pilot -. requires .-> MB
    bench -. requires .-> MB
```

- **Blocker.** GitHub blocks #269 on #262, so `bench` waits for `pilot`
  to land before anyone claims or implements it (`start`). #269's
  Ordering hopes to start after #262's first accepted build, but an
  Ordering note can't defer an open GitHub blocker: the link would have
  to change on GitHub first, by its owner.
- **Integration.** The pilot's amendment review needs the count requested
  once, so `pilot` submits only against the merged engine fix, pinned as
  in [operating.md](operating.md#engine-and-adapters-without-a-release).
  `count` and `pilot` still work in parallel.
- **Evidence.** Ordering runs the external comparisons without waiting for
  #285 and uses it for the repeat. `pilot` and `bench` can land first; the
  repeat criterion is verified only once `replay` is.
- **Baseline.** `--milestone baseline` delivers `pilot` and `bench` and
  what they need to start and land (`count`), then pauses. Evidence edges
  don't pull `replay` in.
- **Conflicts.** `pilot` and `replay` both pin the adapters repository's
  `Cargo.lock`, so they don't implement concurrently.

The plan is [outcome-520.plan.json](../scripts/examples/outcome-520.plan.json).

## Plan-only versus authorized

```sh
python3 deliver.py schedule examples/outcome-520.plan.json --plan-only --milestone baseline
```

```text
mode: plan-only (provisional)
delivery: advance
count req  todo         ready (provisional: not dispatched) -> claim and /code plan [planner]
pilot req  todo         ready (provisional: not dispatched) -> claim and /code plan [planner]
bench req  todo         blocked -> claim and /code plan [planner] (start needs pilot); may plan read-only without a claim
critical path: pilot -> bench = 14h
open required: count, pilot, bench
not scheduled (optional, not needed): consumer, sandbox, terminal, adopt-commit
milestone baseline: recorded met=false, unlanded: pilot, bench (milestone only, not the Outcome's acceptance)
```

With `--plan-only` the supervisor reports this provisional plan and its
gaps, then stops. The optional slices nothing needs are listed, never held
or prompted for. If the maintainer grants `claim` for `count` and `pilot`,
and each records its base as `revision`, the same command without
`--plan-only` marks both `dispatch`. Without a grant a ready step says
`ready, needs 'claim' authorization` and its planner may only plan
read-only. `bench` waits on its GitHub blocker. The critical path is the
pilot's six hours then the benchmark's eight, while `count` runs alongside
the pilot. The hours are illustrative. The milestone line is the
milestone's alone: landing `pilot` and `bench` is not the Outcome's
acceptance.

Later, a state of `count` planned, `pilot` reviewed and `bench` green
fills the 40 GB budget: the pilot's and benchmark's checkouts hold 35 GB
and `count` needs 6. Both holders wait on `count`, so `schedule` reports a
proven resource deadlock (`count needs disk held by bench, pilot, which
wait on count`) rather than leaving all three silently blocked. Had the
20 GB belonged to an independent slice such as `sandbox`, `count` would
simply wait for it to land. The maintainer frees disk or raises the budget;
no gate is skipped.

## Finish

After every required slice lands, a fresh reviewer checks the landed revisions
against the matrix: both commits, the wrong candidate still serving CSV
rejected, all 57 scenario IDs graded exactly once per attempt, and a
wrong count and a permission regression each stopping publication. The
second engineer's reproduction, hands-on minutes and metered watt-hours
are human evidence; unmetered inference is `[unknown]`.
