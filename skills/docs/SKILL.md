---
name: docs
description: >-
  Rules for writing developer documentation. Use when a change adds or
  alters behaviour a user can observe, whether or not a page describes it
  yet, or when writing a new page. Review all pages for accuracy, gaps and
  duplication only when the maintainer asks for /docs audit.
---

# Docs

Documentation is right when a developer can act on it and the code agrees
with it.

## Rules

Read the repository's own rules for its docs first: its `AGENTS.md`, the
docs that file links, its glossary, and the "This repository" section of
the file that sent you here. They win. They also say where each kind of
page lives and which commands build and check the docs. Where they say
nothing, [rules.md](rules.md) is the rule.

Cite a rule by its number, as in "rule 2".

## Modes

| Mode | When | Do |
| --- | --- | --- |
| write | Your change makes a page wrong or incomplete, adds or alters behaviour a user can observe that no page states, or needs a new page. This is the default. | Follow [Write](#write). |
| audit | The maintainer asks for `/docs audit`. | Read [audit.md](audit.md) in full and follow it. |

Never start an audit yourself. An audit edits and moves pages the current
change does not own, so only the maintainer decides when one runs.
If the audit command includes arguments, stop and explain that `/docs audit`
now covers all pages. Never widen a request silently.

## Write

1. **Scope.** The pages your change makes wrong or incomplete, the page
   that should state any behaviour it adds or alters (rule 8), and any new
   page it needs. Leave every other page as it is, even one that breaks a
   rule. Note the breach in your report instead, for the next audit.
2. **Find the pages.** Search the docs, READMEs and examples for what you
   changed: the setting, command, type, default or error text. If the task
   lists the docs lines to change, start there and still search.
3. **Choose the kind.** A new page is one kind (rule 2) and goes where the
   repository keeps that kind.
4. **Write to the rules.** Check each statement against the code you just
   changed (rule 7).
5. **Check.** Run the docs build and doc tests the repository names. If
   they cannot run, say so.
6. **Report.** The pages you changed, each with the code path its new
   statements were checked against, citing rule 8 for a statement no page
   held before. Then, only if there is something to say: a rule you could
   not meet and why, or a breach you saw and left.
