# Estimate and measure time and inference cost

Use the same scope for the estimate and the result. For one issue, count
work from the first step after plan approval through a green PR. For an
Outcome, count startup through final verification, excluding the preview.
An estimate is not permission to work or spend, or a spending limit.

## Estimate

- Use the planned changes and checks, comparable runs and available usage
  records. State the main assumption and what could make the conservative
  case cost more, such as another review round or a CI repair.
- Elapsed time follows the longest dependent path. Include local checks,
  CI and automated reviews. Exclude waits for people and external blockers,
  such as waiting for someone to invoke the next skill. Count parallel time
  once, but sum active time across agents for effort.
- Estimate tokens by model and phase for all agents, including helpers.
  Multiply uncached input, separately priced cache reads and writes, and
  output by their rates in matching units. Count each token once.
- Use rates the maintainer supplied. Otherwise read each model's current
  rates from its provider's published price list; a remembered price is
  not current. Cite the rates, currency, units, source and date. Keep
  API-equivalent cost separate from billed charges. Only if no published
  rate can be found for a model, show its token estimates and mark
  affected costs, total cost and recommended spend `[unknown]` rather
  than guessing.

## Measure and compare

At the start and end of each run, note the time (`date +%s`) and available
usage counters. Time any waits for people or external blockers inside a run.
Report those waits separately and subtract only the time they held up the
work, not time spent running checks or doing other work in parallel.

Record elapsed time and counter differences by model, naming the agents
covered. Include helpers, but never add their usage to a parent
total that already includes them. On resuming, carry forward the previous
measurements and add only new work.

Compare measured elapsed time and inference cost with the expected figures
using the same exclusions and rates. Show **expected, actual, difference**
(actual minus expected) and explain material differences. If work stopped
early, label measurements **so far** and omit the comparison to completion.
Mark only missing or incomparable figures `[unknown]` with the reason.
For example, incomplete or overlapping usage leaves total cost unknown,
not measured time. Never infer actuals from estimates.
