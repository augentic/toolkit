# Agent skills

Shared runbooks for working on Augentic's repositories.

| Skill | What it does |
|---|---|
| `draft` | Drafts or revises a GitHub issue. |
| `implement` | Takes an issue through an agreed plan and verified local changes. |
| `merge` | Opens or updates the thread's pull request and follows its checks. A maintainer still merges the PR. |
| `release` | Releases `emery` then `emery-adapters`, or `omnia` then `omnia-backends`. |

## Use the checked-in wrappers

Toolkit and the Omnia and Emery repositories check in `/draft`, `/implement`,
and `/merge` under `.agents/skills/`. Each wrapper reads its canonical runbook
from toolkit's `main` at invocation time. No separate install is needed.
Repository-specific rules still live in each repository's `AGENTS.md`.

To adopt these skills in another repository, copy toolkit's
[draft](../.agents/skills/draft/SKILL.md),
[implement](../.agents/skills/implement/SKILL.md), and
[merge](../.agents/skills/merge/SKILL.md) wrappers to the same paths, and give
the repository's `AGENTS.md` the rules below.
Update procedures in the canonical runbooks under `skills/`, not the wrappers.

### What a repository's `AGENTS.md` provides

The runbooks leave repository rules to each repository's `AGENTS.md`. A
runbook falls back as shown when a rule is missing, so the first two matter
most: without them every `/merge` stops to ask.

| Rule | Read by | Without it |
|---|---|---|
| That invoking `/merge` or **Merge Changes** authorizes committing the thread's work, pushing its topic branch and opening or updating its PR | `/merge` | Stops for separate authorization. |
| The checks that must pass on a PR head, and the informational ones | `/merge` | Asks which checks gate the PR. |
| The full local suite that verifies an implementation | `/implement` | Says the suite did not run and which checks ran instead. |
| Where to record a blocker when a decision must wait | `/implement` | Records it in the thread. |
| The glossary | `/draft` | Explains each term in the issue. |
| The security policy | `/draft` | Asks before filing a vulnerability. |
| The conflict files | `/draft`, `/implement` | Scope says “none”. |
| The labels a change needs, such as those that keep it for a local plan | `/draft` | Applies no label. |

### Use Merge Changes in Delta

The `/merge` wrapper also makes **Merge Changes** available in Delta.
GitHub access and commit signing are still required.

To verify discovery without publishing, open the **Merge** menu in a fresh
Delta desktop thread whose checkout contains the wrapper and has no other
merge skill. Expect **Merge Changes**, not **Create Merge Skill**.

To test submission, use “submit only” with a small change you intend to
publish. Expect a ready-for-review PR; a second edit and invocation in the
same thread should update the same PR. Neither run should merge it. Test CI
monitoring separately with a change that triggers checks: toolkit's
`actionlint` workflow does not run on README-only or skill-only PRs.

## Install skills separately

For skills not already provided by your project, use the
[skills CLI](https://github.com/vercel-labs/skills), which needs Node.js 22.20 or
later. Run this from the project you want to use them in:

```sh
npx skills add augentic/toolkit
```

It asks which skills you want and which agents to install them for. Pick **Universal** to put them in `.agents/skills/`, which Delta and several other agents read.

To skip the questions, name the skills and agent yourself. Add `-g` to install them for every project instead of just this one:

```sh
npx skills add augentic/toolkit --skill release -a universal -g
```

Run `npx skills update` later to pick up changes.

## Using them

Use `/draft` to draft or revise an issue, `/implement <issue>` to work on
one, and `/merge` to submit the result. Use `/release emery` or
`/release omnia` to release the corresponding pair. The release skill publishes packages, so it never starts by itself.

## Adding a skill

Give each skill its own folder directly under `skills/`, with the same name as the `name` in its `SKILL.md`. Agents only look one level deep, so don't nest them.
