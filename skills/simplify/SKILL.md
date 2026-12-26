---
name: simplify
description: >-
  Simplify code without changing what it does: remove duplication, needless
  abstraction, dead code and wasted work, then prove behaviour is unchanged.
  Use when the maintainer asks to simplify the current change, or names a
  crate, a path or the whole repository to simplify. Not for finding bugs.
---

# Simplify

Code is simpler when its reader has less to hold: fewer concepts, states,
paths and special cases. Shorter is not the same thing. A simplification
changes how the code is written, never what it does.

## Scope

| Scope | When | Covers |
| --- | --- | --- |
| change | `/simplify`, or a request to simplify what was just written. This is the default. | The code this thread's change adds or touches. |
| path | `/simplify <path>`, naming one or more crates, modules or folders. | Every file under each path, changed or not. |
| repo | `/simplify repo`. | Every crate or package in the repository. |

Words after the scope narrow what to look for, as in
`/simplify crates/store focus on error handling`.

Never widen the scope yourself. Path and repo scope edit code the current
change does not own, so only the maintainer names them. If a request names
no scope and could mean more than the current change, ask which. In change
scope, code the change leaves alone stays as it is, even where it could be
simpler: a tidy mixed into a change hides the change from its reviewer.
Report it instead.

## What never changes

These hold in every scope. A finding that would break one is not applied.
It goes in the report.

1. **Behaviour.** The same inputs give the same outputs, errors and side
   effects, in the same order. That includes what something outside the
   code reads: serialised names, log and metric text, environment
   variables, flags and exit codes. A reviewer reads a simplification to
   confirm that nothing changed, so a behaviour change inside one is
   approved unread.
2. **Public API**, unless the maintainer approves the change by name. A
   caller in another repository cannot be found by search, so a public
   item that looks unused may not be.
3. **Tests.** They are the proof, so never weaken, rewrite or delete an
   assertion to make a simplification pass. A test goes only with the dead
   code it alone exercised, and the report lists it. Redundant tests are a
   tests audit's work.
4. **Bugs.** Report a bug you find. Do not fix it: a fix changes behaviour,
   and mixed into a simplification it has no review of its own.
5. **Code whose reason you cannot see.** Before removing something that
   looks needless, read its comments and tests, and its history with
   `git log -S'<text>' -- <path>`. If a reason still stands, or you cannot
   tell, leave it and say so.
6. **The amount of machinery.** Add no dependency, crate, feature flag,
   lint setting or abstraction with one user. Each is one more thing to
   hold, which is the opposite of the job.

The repository's rules win. Read its `AGENTS.md` and the docs that file
links before reviewing. Before you edit a comment, a test, a docs page or
a module boundary, load the repository's skill for that topic if it has
one.

## 1. Fix the scope and the baseline

**Change scope.** Find the change, with `main` standing for the default
branch:

```sh
git fetch origin main
git merge-base HEAD origin/main   # the base: keep the SHA it prints
git diff <base>                   # tracked files, committed or not
git status --short                # new files the diff does not show
```

If both are empty there is nothing to simplify. Say so and ask for a path.

**Path or repo scope.** `git status --short` must print nothing. If the
checkout holds other edits, stop and ask rather than mix them in: the
result is reviewable only while its diff is the simplification alone. The
base is `git rev-parse HEAD`. List what is in scope and what you will leave
out, such as generated or vendored code.

**Snapshot.** In every scope, record the tree before you edit. This reads
the working tree through a temporary index, so it changes neither the
index nor any file:

```sh
set -e
tmp_index="${TMPDIR:-/tmp}/simplify-index.$$"
cp "$(git rev-parse --git-path index)" "$tmp_index"
GIT_INDEX_FILE="$tmp_index" git add -A
GIT_INDEX_FILE="$tmp_index" git write-tree
rm -f "$tmp_index"
```

Keep the hash it prints as `<before>`.

**Baseline.** Run the repository's full local suite before any edit: the
command `AGENTS.md` names for verifying an implementation. If it names
none, run the checks CI runs and say which. Keep each command's result. A
run recorded earlier in this thread, with no edit since, serves. A check
that fails before you start proves nothing afterwards: if one that covers
the scope fails, stop and report it rather than simplify code you cannot
verify.

## 2. Review

Stay read-only. Read the whole scope before judging any of it, because a
duplicate shows only when you have seen both copies. In repo scope, review
each crate, then compare across crates.

| Lens | Question | Looks for |
| --- | --- | --- |
| reuse | Does the codebase, the standard library or a dependency already do this? | A hand-rolled helper, the same logic in two modules or crates, a second way to do one thing. |
| structure | Does the job need every concept here? | State that could be derived, an interface with one implementation, a generic with one use, a layer that only forwards, parameters added where reshaping was due, near copies, deep nesting, a string where a type exists. |
| dead weight | Does anything use this? | Unused functions, parameters, variants, fields, features and dependencies, and code kept for a caller that has gone. |
| efficiency | Is work done that is not needed? | Repeated computation or I/O, needless copies, independent work done in sequence, work on a startup or hot path that could wait. |
| depth | Is this fixed where it is caused? | A special case in shared code for one caller, a flag threaded through layers, a value converted back and forth, a suppressed warning the code could satisfy. |

For Rust, read [references/rust.md](references/rust.md) before going on:
what each lens finds, the commands that find it, the changes that look
equivalent and are not, and the proof of the public surface, part of
which runs before the first edit.

Where the session allows helper agents, give each lens its own, and in
path or repo scope each crate its own set, so every reader starts fresh
and they work side by side. Give a helper the scope, its lens, the rules
above and the repository's rules, and tell it to change nothing. Without
helpers, take the lenses one at a time yourself.

A finding gives the path and line, what is there, the simpler form, and
the evidence that the two are equivalent. For "nothing uses this", the
evidence is a search of the whole repository: tests, examples, benches,
build scripts, macros, generated code, docs and CI, under each feature set
and target that CI builds.

## 3. Decide

Re-read every finding against the code, whether it is yours or a helper's.
A helper read one slice and can miss a caller, a feature gate or a macro.
Combine findings that have one cause. Then sort them:

| Finding | What happens to it |
| --- | --- |
| Equivalent, inside the scope, and plainly simpler | Apply. |
| Would change behaviour, or removes code whose reason you cannot rule out | Skip, and list it with the reason. |
| Needs a public API change or breaks a documented promise | A decision for the maintainer, with your recommendation. |
| A bug | Report it. |
| Outside the scope | Report it as a follow-up. |
| A comment, test, docs or design breach in code you are not otherwise changing | Note it for that topic's audit. |
| Faster but more complicated | Report it. It needs a measurement, and it is not a simplification. |
| Two forms equally simple, or two alike pieces that serve different contracts | Leave the code alone. |

The right result can be to change nothing.

## 4. Checkpoint

**Change scope** has none. Apply the findings: the maintainer reads them in
the same diff as the change. Only a decision waits for an answer.

**Path and repo scope** stay read-only until the maintainer approves.
Present what you reviewed and any gaps, then each decision with your
recommendation and one reason, then one table:

| ID | Lens | Path and line | What is there | Simpler form | Evidence it is equivalent | Risk |
| --- | --- | --- | --- | --- | --- | --- |

Group the findings into batches that can each be verified and reviewed
alone, such as one crate or one mechanism, with the most removed for the
least risk first. Flag a finding that depends on another. Say where you
would split the work into separate pull requests: a simplification too
large to read in one sitting is approved unread. Wait for the maintainer
to choose.

## 5. Apply and verify

1. Apply only what was approved. If the maintainer chose a subset, recheck
   the findings that depended on one left out.
2. Work one batch at a time, and after each run the checks that cover it,
   so a failure points at one batch. A failure means the two forms were
   not equivalent. Undo that batch, your edits only, and list it as
   skipped with the failure.
3. When something goes, what only it used goes too: helpers, imports,
   manifest entries and the docs that describe it.
4. Run the formatter, then the full suite on the final tree. Every check
   that passed at the baseline passes now, with no new warning.
5. Take the snapshot again and keep the hash as `<after>`.
   `git diff <before> <after>` is the simplification and nothing else.
   Read it once more against the six rules. Account for every line in it
   that adds, removes or alters a public item: each is approved by name,
   or a move that leaves the item's path and signature as they were. For
   Rust, follow the proof in [references/rust.md](references/rust.md).
6. Leave the result uncommitted for the repository's submission step.

## 6. Report

Use this shape. With nothing applied, keep the lines and say so.

```markdown
## Simplify report

- Scope: change, path or repo, what it covered, and base `<SHA>`
- Applied: each finding in one line, with its lens, path and what replaced what
- Skipped: each finding not applied, with the reason, or none
- Decisions: public API or behaviour changes waiting for an answer, or none
- Seen and left: bugs, follow-ups and notes for another audit, or none
- Size: `git diff --shortstat <before> <after>`, and any dependency removed
- Checks: each command, with its result at the baseline and on the final tree
- Not checked: paths not reviewed, features or targets not built, checks that could not run
```

If the change carries a handoff from [`/code`](../code/SKILL.md) and you
edited a file, its tested tree is stale, and [`/merge`](../merge/SKILL.md)
reads only the latest handoff. End the report with that block again, under
its exact `## Handoff to /merge` heading and by `/code`'s rules for each
line. Copy the previous handoff's `Fit:` unchanged. Update only `Tested tree`
to `<after>` and `Checks` to the commands of step 5 with their results on
the final tree. Without this, `/merge` reports the suite as not run on
the tree it commits.
