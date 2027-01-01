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

## Issues

Require independent issue approval before `/code` claims or implements an issue. Approval label: `approved`.

## Commands

The repository is reusable GitHub workflows, composite actions, and the shared mise tasks of [`mise/rust.toml`](mise/rust.toml); there is nothing to build here. There are two checks. `lint.yaml` runs [actionlint](https://github.com/rhysd/actionlint) over `.github/workflows/` and `.github/actions/`: run `actionlint -color` from the repository root before handing over. `skills.yaml` runs [`skills/check.sh`](skills/check.sh) over the agent skills: after a change under `skills/` or `.agents/skills/`, run `bash skills/check.sh`, and `bash skills/check.sh --self-test` if you changed the script. If a check cannot run, say exactly why. The workflows and tasks are exercised by the consuming repositories, not here.

Specification: the runbooks under `skills/`, `skills/README.md`, the descriptions of the skill wrappers under `.agents/skills/`, `README.md`, the declared inputs, secrets and outputs of each workflow and action under `.github/`, and the tasks in `mise/rust.toml`.

## Pull request checks

`/merge` requires [Claude Approvals](.claude/approvals.yml) to pass on the head commit of every pull request before reporting it green, even though GitHub does not require the check on `main`. Report a missing human approval to the maintainer rather than trying to fix it with a push.

Claude Approvals runs in enforce mode. A change normally needs two people. When Claude Code Review passes, one is enough and Claude can submit the approving review. Changes to the policy, the governance and contribution rules, agent instructions, skills or other review, build or publishing rules always need a non-author's approval.

`actionlint` must also pass on the head commit of a pull request that changes `.github/workflows/**` or `.github/actions/**`. `skills` must pass on one that changes `skills/**`, `.agents/skills/**` or `.github/workflows/skills.yaml`. Neither check is required outside its listed paths.

`CodeQL`, `Analyze (actions)` and Claude Code Review are informational. A neutral or skipped result does not block on its own, but only a passing Claude Code Review lowers the approval requirement. Read and triage findings and failures from all checks.
