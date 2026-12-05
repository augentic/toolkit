# Skills

Agent skills for working on Augentic's repositories. A skill is a folder with a `SKILL.md` that teaches a coding agent how to do one job. Most agents pick them up automatically, including Delta, Claude Code, Codex and Cursor.

| Skill | What it does |
|---|---|
| `issues-create` | Writes GitHub issues that a maintainer can read in about a minute. |
| `issues-resolve` | Hands ready issues to a cloud agent and tracks the pull requests that come back. |
| `release-emery` | Releases `emery`, then `emery-adapters`. |
| `release-omnia` | Releases `omnia`, then `omnia-backends`. |

## Installing

Install them with the [skills CLI](https://github.com/vercel-labs/skills), which needs Node.js 22.20 or later. Run this from the project you want to use them in:

```sh
npx skills add augentic/toolkit
```

It asks which skills you want and which agents to install them for. Pick **Universal** to put them in `.agents/skills/`, which Delta and several other agents read.

To skip the questions, name the skills and agent yourself. Add `-g` to install them for every project instead of just this one:

```sh
npx skills add augentic/toolkit --skill issues-create --skill issues-resolve -a universal -g
```

Run `npx skills update` later to pick up changes.

## Using them

Your agent uses `issues-create` on its own whenever you ask it to write or edit an issue.

The other three only run when you ask for them by name, such as `/release-omnia` or `/issues-resolve next`. They post comments, cut releases and publish packages, so they never start by themselves.

`issues-resolve` needs Python 3 and the GitHub CLI, signed in. It works with any cloud agent that starts when an issue comment mentions it, and `agent.json` in its folder says which one. It is set up for Cursor today.

## Adding a skill

Give each skill its own folder directly under `skills/`, with the same name as the `name` in its `SKILL.md`. Agents only look one level deep, so don't nest them.
