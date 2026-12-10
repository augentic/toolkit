# Skills

Agent skills for working on Augentic's repositories. A skill is a folder with a `SKILL.md` that teaches a coding agent how to do one job. Most agents pick them up automatically, including Delta, Claude Code, Codex and Cursor.

| Skill | What it does |
|---|---|
| `release` | Releases `emery` then `emery-adapters`, or `omnia` then `omnia-backends`. |

## Installing

Install them with the [skills CLI](https://github.com/vercel-labs/skills), which needs Node.js 22.20 or later. Run this from the project you want to use them in:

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

Use `/release emery` or `/release omnia` to release the corresponding pair.
The skill publishes packages, so it never starts by itself.

## Adding a skill

Give each skill its own folder directly under `skills/`, with the same name as the `name` in its `SKILL.md`. Agents only look one level deep, so don't nest them.
