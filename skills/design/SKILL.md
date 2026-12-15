---
name: design
description: >-
  Rules for software design: module boundaries, public API, dependencies
  and naming, checked against the promises a repository has written down.
  Use before adding a module, a public item, a new abstraction or a
  dependency between crates, or changing a documented promise. Not for
  visual or interface design. Only on explicit request, use /design audit
  for the whole repository or /design review for a cross-repository report.
---

# Design

A design is the set of promises the code keeps. A change is well designed
when it keeps them, or changes one on purpose and says so.

## Rules

Read the repository's promises first. The "This repository" section of the
file that sent you here names them: a page of numbered promises, or the
docs that state intent. Without that section, use the repository's
`AGENTS.md` and the architecture and security docs it links. They win.
Where they say nothing, [rules.md](rules.md) is the rule.

Cite a shared rule by its number, as in "rule 4", and a promise by its own
number or by the page that states it.

## Modes

| Mode | When | Do |
| --- | --- | --- |
| write | Your change makes a design decision: a module, a public item, an abstraction, a dependency. This is the default. | Follow [Write](#write). |
| audit | The maintainer asks for `/design audit`. | Read [audit.md](audit.md) and review the whole repository. |
| review | The maintainer asks for `/design review`. | Follow [references/review.md](references/review.md) to produce the cross-repository report, without changing code. |

Never start an audit or review yourself. An audit can change unrelated
code, and a cross-repository review can take hours.
If the audit command includes arguments, stop rather than widen the
request. Direct users of the former `/design audit system` commands to
`/design review`, not to the edit-capable `/design audit`. For other
arguments, explain that `/design audit` now covers every crate.

## Write

1. **Scope.** The design decisions your change makes. Leave the existing
   design as it is, even where it breaks a rule: a redesign mixed into a
   change hides the change from its reviewer. Note the breach in your
   report instead, for the next audit.
2. **Find the promises your change touches.** Read the promise page, or
   the docs that state intent, for the area you are changing.
3. **Stop if one would break** (rule 1). Tell the maintainer the promise,
   how the change conflicts with it, and the smallest change that would
   keep it. Wait for their answer.
4. **Apply the rules** to what you add.
5. **Report.** The promises your change touched and how it keeps them, and
   what you checked them against: a promise page, or prose. Then, only if
   there is something to say: a rule you could not meet and why, or a
   breach you saw and left.
