# Agent skills

Shared runbooks for working on Augentic's repositories.

| Skill | What it does |
|---|---|
| `comments` | Rules for Rust comments while writing, and an audit that corrects existing ones. |
| `design` | Rules for module boundaries, public API and naming while writing, an audit of a crate, and a design review of a set of repositories. |
| `docs` | Rules for developer documentation while writing, and an audit that finds stale pages and reviews how the set is organised. |
| `define` | Drafts or revises a GitHub issue. |
| `code` | Reviews an issue, agrees a plan with the maintainer, then codes and verifies the change. |
| `merge` | Opens or updates the thread's pull request and follows its checks. A maintainer still merges the PR. |
| `release` | Releases `emery` then `emery-adapters`, or `omnia` then `omnia-backends`. |
| `tests` | Rules for writing and naming tests, and an audit that retires redundant unit tests and shortens test names. |

## Use the checked-in wrappers

Toolkit and the Omnia and Emery repositories check in the same wrappers under
`.agents/skills/`: `/define`, `/code` and `/merge`, and the quality skills
`comments`, `tests`, `docs` and `design`. Each wrapper reads its canonical
runbook from toolkit's `main` at invocation time. No separate install is
needed. Repository-specific rules still live in each repository's `AGENTS.md`.

To adopt these skills in another repository, copy toolkit's
[define](../.agents/skills/define/SKILL.md),
[code](../.agents/skills/code/SKILL.md),
[merge](../.agents/skills/merge/SKILL.md),
[comments](../.agents/skills/comments/SKILL.md),
[tests](../.agents/skills/tests/SKILL.md),
[docs](../.agents/skills/docs/SKILL.md) and
[design](../.agents/skills/design/SKILL.md) wrappers to the same paths, and
give the repository's `AGENTS.md` the rules below.
Update procedures in the canonical runbooks under `skills/`, not the wrappers.

`skills/draft` and `skills/implement` only send older `/draft` and
`/implement` wrappers, and copies installed before the rename, on to
`define` and `code`. The skills CLI hides them from its picker. Remove them
once no repository checks in those wrappers.

The `/define`, `/code` and `/merge` wrappers stop when they cannot read
their runbook. A quality wrapper loads in the middle of other work, so when it
cannot read its runbook it says so and the agent follows the repository's own
rules alone; only an audit stops.

### What a repository's `AGENTS.md` provides

The runbooks leave repository rules to each repository's `AGENTS.md`. A
runbook falls back as shown when a rule is missing, so the first two matter
most: without them every `/merge` stops to ask.

| Rule | Read by | Without it |
|---|---|---|
| That invoking `/merge` or **Merge Changes** authorizes committing the thread's work, pushing its topic branch and opening or updating its PR | `/merge` | Stops for separate authorization. |
| The checks that must pass on a PR head, and the informational ones | `/merge` | Asks which checks gate the PR. |
| The full local suite that verifies an implementation | `/code` | Says the suite did not run and which checks ran instead. |
| Where to record a blocker when a decision must wait | `/code` | Records it in the thread. |
| The glossary | `/define`, `/docs` | Explains each term where it uses it. |
| The security policy | `/define` | Asks before filing a vulnerability. |
| The conflict files | `/define`, `/code` | Scope says “none”. |
| The labels a change needs, such as those that keep it for a local plan | `/define` | Applies no label. |
| The comment rules | `/comments` | Uses its own rules alone. |
| The testing policy: which boundaries tests drive, and which unit tests may stay | `/tests` | Keeps a unit test only where no public boundary reaches the behaviour, and says it assumed so. |
| The names another file must match, such as tests a macro pairs with fixtures | `/tests` | Finds them by search and lists what it assumed. |
| The commands that build the docs and check their links | `/docs` | Says they did not run. |
| The promises the design makes, as a numbered page or the docs that state intent | `/design` | Checks a change against the docs it can find, and says it checked against prose. |
| The map for a design review: the repositories, the areas with their paths and finding prefixes, and where reviews live | `/design` | Proposes a map and asks the maintainer to correct it before planning. |

A repository can instead hold the last six in a "This repository" section of
its quality skill's wrapper, so `AGENTS.md` need not; see
[Writing a skill](#writing-a-skill).

### Use Merge Changes in Delta

The `/merge` wrapper also makes **Merge Changes** available in Delta.
GitHub access and commit signing are still required.

To verify discovery without publishing, open the **Merge** menu in a fresh
Delta desktop thread whose checkout contains the wrapper and has no other
merge skill. Expect **Merge Changes**, not **Create Merge Skill**.

To test submission, use “submit only” with a small change you intend to
publish. Expect a ready-for-review PR; a second edit and invocation in the
same thread should update the same PR. Neither run should merge it. Test CI
monitoring separately with a change that triggers checks: toolkit runs none
on a PR that touches only files outside `skills/`, `.agents/skills/` and
`.github/`.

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

Use `/define` to draft or revise an issue, `/code <issue>` to work on
one, and `/merge` to submit the result. Use `/release emery` or
`/release omnia` to release the corresponding pair. The release skill publishes packages, so it never starts by itself.

The quality skills, `comments`, `tests`, `docs` and `design`, load by
themselves when an agent writes, and `/code` tells the agent to load
them. Ask for an audit by name, about once a month: `/comments audit`,
`/tests audit unit`, `/tests audit names`, `/docs audit update`,
`/docs audit review` or `/design audit crate`. With no path, an audit covers
what changed since the last one. `/design audit system` is the full design
review, at most once a quarter.

## Writing a skill

Give each skill its own folder directly under `skills/`, with the same name as the `name` in its `SKILL.md`. Agents only look one level deep, so don't nest them. Run `bash skills/check.sh` before handing over. It checks the rules below that a machine can check, and the `skills` job runs it on every pull request that touches a skill.

Every skill:

- **Holds method, not a consumer's facts.** It names no consuming repository, crate or person, no path on one machine, no model, and no tool that only one agent product has. Write "ask the maintainer and wait", not the name of one product's question tool.
- **Lets the repository's rules win.** It reads them first, and says what it does when one is missing, as a row in the table under [What a repository's `AGENTS.md` provides](#what-a-repositorys-agentsmd-provides).
- **Gives the reason with each hard rule**, so an agent can apply it to a case the rule didn't list.
- **Proves its result** with a bundled script or exact commands, and says what a pass prints. A script must run in an agent's sandbox: no process substitution, and nothing kept in `$TMPDIR` between commands. Where it has a `--self-test`, the check runs it.
- **Describes helper agents by purpose**, never by number, and re-reads a helper's claim before using it.
- **Fixes the shape of its report**, including what was not checked.
- **Stays under 500 lines**, with supporting files linked directly from `SKILL.md`.

### Quality skills

A quality skill keeps one topic, such as comments or tests, to one numbered rule set. An agent follows the rules while it writes, and an audit later finds and corrects what slipped through.

| File | Holds |
|---|---|
| `SKILL.md` | When to use the skill, how the mode is chosen, and write mode |
| `rules.md` | The shared rules as one numbered list, each with its reason |
| `audit.md` | The audit method |
| `scripts/` | Checks that need no judgement |
| `evals.md` | At least three trial tasks, with at least one per mode |

- **Rules.** A rule keeps its number for good. A retired rule keeps its line and says "retired". The repository's own rules come first, then `rules.md` for anything they leave unsaid.
- **Write mode.** The agent loads it itself, so the skill has no `disable-model-invocation`. It covers only what the current change adds or touches, and reports a breach it saw elsewhere without fixing it. `SKILL.md` and `rules.md` together stay under 150 lines, so loading them in the middle of other work is cheap.
- **Audit mode.** It runs only when the maintainer asks for it by name. With no path it covers what changed since the last audit, or the whole repository when there is no earlier audit or the rules, shared or the repository's own, have changed. Before a broad edit it stops at a checkpoint: the findings by rule, then the maintainer's approval. Corrections land one kind of change per pull request.
- **Audit record.** An audit of everything since the last one appends a line to `.agents/audits.md` in the audited repository, even when it finds nothing: the date, the skill, the audited commit, a hash of the rules it read, the scope, and the findings per rule. A narrower audit writes no line, and neither does one that left planned corrections unapplied, so the next audit can't skip what it left.
- **Improving a rule.** A rule broken in code written since the last audit is one that write mode failed to teach. Reword it, give it an example, or turn it into a lint in the repository.
- **Trial tasks.** Each task in `evals.md` gives a starting state, the request, and statements a reader can check in the result. At least one task's right result is to change nothing. A pull request that changes the method records a run of each.

A repository adopts a quality skill with toolkit's checked-in wrapper, as
under [Use the checked-in wrappers](#use-the-checked-in-wrappers). Where the
skill needs to know something its `AGENTS.md` does not say, the wrapper gains
a section for it:

```markdown
---
name: comments
description: >-
  Rules for Rust comments and rustdoc in this repository. Use when adding or
  changing Rust code that carries comments or docs. Run its audit only when
  the maintainer asks for it by name, as in /comments audit.
---

# Comments

Read the [Augentic comments runbook](https://raw.githubusercontent.com/augentic/toolkit/main/skills/comments/SKILL.md)
and each file it sends you to, from the same folder. If you cannot read
them while writing, say so and follow this repository's rules alone. An
audit stops and reports why.

## This repository

- Rules: links to the docs that hold this repository's rules for the topic.
- Facts: only what no doc holds.
```

Rules stay in the docs that already hold them. The wrapper is read only when the skill runs, so `AGENTS.md` gains no lines.
