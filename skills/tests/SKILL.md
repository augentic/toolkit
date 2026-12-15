---
name: tests
description: >-
  Rules for writing and naming tests. Use before adding or changing a test.
  Only when the maintainer asks for /tests audit, review the whole suite
  to replace unit tests with integration coverage and consolidate
  overlapping integration tests.
---

# Tests

A test earns its place by pinning behaviour that a user of the code can
observe.

## Rules

Read the repository's testing policy first: its `AGENTS.md`, the docs that
file links, and the "This repository" section of the file that sent you
here. They win. They also say which boundaries tests drive and which
commands run them. Where they say nothing, [rules.md](rules.md) is the rule.
If the repository has no testing policy at all, rule 1 decides which unit
tests may stay: say that you assumed it, so the maintainer can see the gap.

Cite a rule by its number, as in "rule 4".

## Modes

| Mode | When | Do |
| --- | --- | --- |
| write | You are adding or changing a test. This is the default. | Follow [Write](#write). |
| audit | The maintainer asks for `/tests audit`. | Read [audit.md](audit.md) in full and follow it. |

Never start an audit yourself. An audit moves and deletes tests the
current change does not own, so only the maintainer decides when one runs.
If the audit command includes arguments, stop and explain that `/tests audit`
now covers the whole suite. Never turn a naming request into a removal plan.

## Write

1. **Scope.** The tests your change adds or touches. Leave every other test
   as it is, even one that breaks a rule: a tidy mixed into a change hides
   the change from its reviewer. Report the breach instead. The audit
   addresses coverage, not standalone renames.
2. **Choose the boundary.** Find where the repository tests this kind of
   behaviour, and the existing test that walks the nearest flow. Extend it
   if it can carry the assertion (rule 4). Reach for a unit test only where
   rule 1 allows one.
3. **Write to the rules.** Assert each outcome once, and name the test for
   its scenario.
4. **Check.** Run the tests the repository names for what you changed. For
   a fix, confirm the new test fails without it: a test that passes either
   way pins nothing.
5. **Report.** Only when there is something to say: a rule you could not
   meet and why, or a breach you saw and left. One line each.
