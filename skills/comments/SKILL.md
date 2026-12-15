---
name: comments
description: >-
  Rules for Rust comments and rustdoc. Use when adding or changing Rust
  code that carries comments or docs. Review all comments and rustdoc
  only when the maintainer asks for /comments audit.
---

# Comments

The code is the truth. A comment is right when it says what the code shows
and nothing more.

## Rules

Read the repository's own comment rules first: its `AGENTS.md`, the docs
that file links, and the "This repository" section of the file that sent you
here. They win. Where they say nothing, [rules.md](rules.md) is the rule.
Two repositories in one session may differ; apply each one's rules to its
own files.

Cite a rule by its number, as in "rule 3".

## Modes

| Mode | When | Do |
| --- | --- | --- |
| write | You are adding or changing code. This is the default. | Follow [Write](#write). |
| audit | The maintainer asks for `/comments audit`. | Read [audit.md](audit.md) in full and follow it. |

Never start an audit yourself. An audit edits comments the current change
does not own, so only the maintainer decides when one runs.
If the audit command includes arguments, stop and explain that
`/comments audit` now covers the whole repository. Never widen a request
silently.

## Write

1. **Scope.** The items your change adds or touches. Leave every other
   comment as it is, even one that breaks a rule: a tidy mixed into a
   change hides the change from its reviewer. Note the breach in your
   report instead, for the next audit.
2. **Decide what is public.** `///` goes on items a user of the crate can
   reach, including one in a private module that a `pub use` re-exports. A
   `pub` item in a private module that nothing re-exports is private and
   takes `//`.
3. **Write to the rules.** Say what the code cannot show. When you change
   what an item does, bring its comment up to date in the same edit: a
   comment the code contradicts misleads the next reader.
4. **Check.** Re-read each comment you wrote against the rules. If you
   wrote an intra-doc link or a doc example, run the repository's doc
   build and doctests for that crate.
5. **Report.** Only when there is something to say: a rule you could not
   meet and why, or a breach you saw and left. One line each.
