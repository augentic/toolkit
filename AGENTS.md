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

Leave `RELEASES.md` to release preparation. Describe user-visible changes, breaking changes and migration steps in the PR summary. Review generated notes in the release PR.

## Commands

The repository is reusable GitHub workflows, composite actions, and the shared mise tasks of [`mise/rust.toml`](mise/rust.toml); there is nothing to build here. There are two checks. `lint.yaml` runs [actionlint](https://github.com/rhysd/actionlint) over `.github/workflows/` and `.github/actions/`: run `actionlint -color` from the repository root before handing over. `skills.yaml` runs [`skills/check.sh`](skills/check.sh) over the agent skills: after a change under `skills/` or `.agents/skills/`, run `bash skills/check.sh`, and `bash skills/check.sh --self-test` if you changed the script. If a check cannot run, say exactly why. The workflows and tasks are exercised by the consuming repositories, not here.

## Pull request checks

`actionlint` must pass on the head commit of a pull request that changes `.github/workflows/**` or `.github/actions/**`. `skills` must pass on one that changes `skills/**`, `.agents/skills/**` or `.github/workflows/skills.yaml`. Neither runs on any other pull request, and its absence there is not a failure: a pull request that changes none of these paths has no required check.

`CodeQL`, `Analyze (actions)`, Claude Code Review and `Claude Approvals` are informational. A neutral or skipped result from them doesn't block. Their findings, and any failure, are still read and triaged.

[`.claude/approvals.yml`](.claude/approvals.yml) is the Claude Approvals organisation policy for omnia, omnia-backends, omnia-exemplar, emery, emery-adapters and toolkit. A change to it takes effect in all six repositories when it merges, not at a Toolkit release. A repository's own root policy file replaces an organisation rule for the files it covers, except a rule marked `nested: inherit`. Claude Approvals judges a pull request by the policy on `main`, so one that changes the policy is not judged by its own copy. Read Claude's validity comment on that copy before landing it: an invalid policy fails the check in every covered repository.
