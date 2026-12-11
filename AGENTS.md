# Agent Instructions

## Git

A maintainer invoking `/merge` or selecting the `merge` skill via Delta's
**Merge Changes** authorizes the skill to commit the thread's in-scope changes,
push its topic branch, and open or update its pull request in this repository.
No separate confirmation is needed for those steps. Follow any narrower request
and the skill's limits. This does not authorize pushing to `main`, merging or
closing a pull request, or deleting a branch.

Otherwise, leave changes uncommitted. Do not commit, push, open or close a pull
request, or delete a branch in this repository or a sibling checkout unless
the maintainer explicitly authorizes the named work for the session. A plan
or an instruction to complete one does not grant that authorization.

## Commands

The repository is reusable GitHub workflows, composite actions, and the shared mise tasks of [`mise/rust.toml`](mise/rust.toml); there is nothing to build here. The one check is `lint.yaml`: [actionlint](https://github.com/rhysd/actionlint) over `.github/workflows/` and `.github/actions/`. Run `actionlint -color` from the repository root before handing over; if it cannot run, say exactly why. The workflows and tasks are exercised by the consuming repositories, not here.

## Pull request checks

`actionlint` must pass on the head commit of a pull request that changes `.github/workflows/**` or `.github/actions/**`. It does not run on any other pull request, and its absence there is not a failure: such a pull request has no required check.

`CodeQL`, `Analyze (actions)` and Claude Code Review are informational. A neutral or skipped result from them doesn't block. Their findings, and any failure, are still read and triaged.
