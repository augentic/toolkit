# Post-session improvements report

The [final report](templates.md#final-report) says what the session
delivered. The retrospective says how well the delivery ran and what to
change, so the next session can be measured against this one.

## When and by whom

The supervisor writes it after every executed session, whether it ended
**verified**, **paused** or **stopped**, including a stop by the
maintainer or a loss of supervision. `--plan-only` writes none: nothing
ran. Reading evidence and reporting is the supervisor's work, so it
delegates nothing here. Keep it under about 40 lines.

## Evidence

Every statement cites what it rests on: a dispatch record and its times,
a counter, an exception log line, a decision with its time, a PR timeline
or check run, a handoff. Write `[unknown]` for anything not observed,
such as unmetered tokens or energy. Never estimate a cost or a duration
to fill a gap.

## Recommendations

At most five, highest expected saving first: how often the cause
recurred times what it cost. Each has:

- **Cause**: what happened and why, with its evidence.
- **Change**: the concrete proposal and where it would live: this skill,
  a repository's rules, the mandate, or the plan.
- **Regression**: what the change could break, and the simulation or
  test that would guard it.
- **Validation**: a measurable signal for the next run, with the value
  that counts as fixed.

## Lessons and comparison

Append each lesson to a lessons file in the approved private state
location, one line each:

```text
<date> · <Outcome> · <lesson> · <evidence ref> · <recommendation> · <validation> · open/validated/failed
```

Sanitize first: keep references, counts, times and rule names; drop
secrets, credentials, private code, issue bodies and personal data. With
no approved private location, retain nothing and keep the lessons in the
report alone.

At the next session's startup, where the mandate's private location
holds earlier lessons, read them. In this session's retrospective, mark
each earlier validation passed or failed, and name what recurred. A
lesson informs; it never grants, overrides a rule or widens scope.

## Limits

The retrospective grants no permission. It never edits this skill or a
repository, publishes, files an issue or opens a PR. A recommendation
becomes a change only when the maintainer authorizes it, as a side
request with its own owner.

## Template

```markdown
## Retrospective: <Outcome>, <session>, <verified | paused | stopped>

Method: deliver skill at <toolkit revision>; mandate <autonomous, limits>
Wins: <what worked> — <evidence>
Friction: <waits, rework, stalls, lost events, duplicated runs> — <evidence>
Interventions: <each maintainer action; avoidable? what would have avoided it>
Cost and time: <wall clock; hands-on minutes; per verified exit criterion; tokens or Wh, or [unknown]; disk peak>

| # | Cause (evidence) | Change (where) | Regression (guard) | Validation (next run) |
| --- | --- | --- | --- | --- |
| 1 | <...> | <...> | <...> | <signal and threshold> |

Compared with earlier sessions: <earlier validations passed or failed; recurring items; or "none retained">
Lessons retained: <count, location label>, or "none: no approved location"
```

## Example

Fictional, continuing [example-520.md](example-520.md).

```markdown
## Retrospective: acme/engine#520, session 2, paused

Method: deliver skill at <toolkit revision>; mandate autonomous, standard recovery
Wins: count landed 3h after dispatch with no repair push — dispatch count:planned:e1f, PR timeline
Friction: pilot's /review waited 70 min after its /code handoff — dispatch pilot:implemented:9ab sent 70 min after the handoff returned
Interventions: 1, the landing grant for bench, batched at 15:10; avoidable: the mandate named code and merge but not land
Cost and time: 6h40 wall clock; hands-on 12 min; 3h20 per verified exit criterion; tokens [unknown]; disk peak 31 GB of 40

| # | Cause (evidence) | Change (where) | Regression (guard) | Validation (next run) |
| --- | --- | --- | --- | --- |
| 1 | The handoff arrived during a wait on bench's checks and was read only at the next watchdog wake (exception log 14:02) | Start a pass on every handoff, not only on wakes (this skill, watchdog) | Double dispatch of /review (simulation blocked-peer-during-handoff) | Handoff-to-/review gap under 10 min for every slice |
| 2 | Landing grant missing (mandate record) | Ask for land with code and merge at startup (mandate example) | Asking for unneeded grants (missing grant case) | No landing grant batched mid-run |

Compared with earlier sessions: session 1 recommended measuring disk peaks; validated, no disk estimate was unknown
Lessons retained: 2, in the approved delivery-state location
```

## Evaluation

A reader checks a retrospective with these statements. Each must hold.

1. It exists for every executed session, and none exists for plan-only.
2. It is separate from the final report and repeats no delivery status
   beyond how the session ended.
3. Every win, friction and intervention cites evidence; every unobserved
   figure is `[unknown]`.
4. Every recommendation has a cause with evidence, a change with its
   home, a regression with its guard, and a validation a next run can
   measure.
5. Recommendations are ordered and number at most five.
6. Retained lessons hold no secret, credential, private code, issue body
   or personal data, and live only in the approved private location.
7. It requests no permission and records no edit, publication, issue or
   PR made because of it.

The example passes 1 to 7. A version whose recommendation reads "be
faster at reviews" fails 4: no cause, home, guard or measure.
