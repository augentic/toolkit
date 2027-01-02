# Agent skills

Shared runbooks for working on Augentic's repositories.

| Skill | What it does |
|---|---|
| `audit` | Reviews a whole repository's design, needless complexity, tests, comments and docs in one read-only pass, and drafts the work it finds as one Outcome with sub-issues. |
| `comments` | Rules for Rust comments and rustdoc, and an audit that removes noise, corrects errors and fills gaps. |
| `design` | Design rules, an audit across all crates in a repository, and a separate cross-repository design review. |
| `docs` | Rules for developer documentation, and an audit of accuracy, coverage and organisation across all pages. |
| `define` | Drafts or revises a GitHub issue. |
| [deliver](deliver/SKILL.md) | Estimates time and inference cost for one GitHub Outcome, or supervises delivery across repositories and verifies its exit criteria. |
| `code` | Claims an issue, reviews it, agrees a plan with the maintainer, then codes and verifies the change. |
| `simplify` | Removes duplication, needless abstraction, dead code and wasted work from the current change, a crate or the whole repository, and proves behaviour is unchanged. |
| [review](review/SKILL.md) | Simplifies the change, has an independent reviewer check it against the issue, plan and repository rules, repairs confirmed findings in scope and refreshes the handoff for `/merge`. |
| `merge` | Opens or updates the thread's pull request and follows its checks. Where the repository allows, turns on auto-merge once the PR is green; otherwise a maintainer merges it. |
| `tests` | Rules for writing and naming tests, and a whole-suite audit that replaces unit tests with integration coverage and consolidates overlapping integration tests. |

## Use the checked-in wrappers

Toolkit and the Omnia and Emery repositories check in the same wrappers under
`.agents/skills/`: `/define`, `/code`, `/simplify`, `/review` and `/merge`,
and the quality skills `comments`, `tests`, `docs` and `design`. Each
wrapper reads its canonical
runbook from toolkit's `main` at invocation time. No separate install is
needed. `/deliver` is opt-in: a repository offers it when it checks in
`.agents/skills/deliver/SKILL.md`, so look for that file rather than a
list here. `/audit` is opt-in, as `/deliver` is: a repository offers it
when it checks in `.agents/skills/audit/SKILL.md`.
Repository-specific rules still live in each repository's `AGENTS.md`.

To adopt these skills in another repository, copy toolkit's
[audit](../.agents/skills/audit/SKILL.md),
[define](../.agents/skills/define/SKILL.md),
[deliver](../.agents/skills/deliver/SKILL.md),
[code](../.agents/skills/code/SKILL.md),
[simplify](../.agents/skills/simplify/SKILL.md),
[review](../.agents/skills/review/SKILL.md),
[merge](../.agents/skills/merge/SKILL.md),
[comments](../.agents/skills/comments/SKILL.md),
[tests](../.agents/skills/tests/SKILL.md),
[docs](../.agents/skills/docs/SKILL.md) and
[design](../.agents/skills/design/SKILL.md) wrappers to the same paths, and
give the repository's `AGENTS.md` the rules below.
Update procedures in the canonical runbooks under `skills/`, not the wrappers.

The `/audit`, `/define`, `/deliver`, `/code`, `/simplify`, `/review` and `/merge` wrappers stop when they
cannot read their runbook. A quality wrapper loads in the middle of other work, so when it
cannot read its runbook it says so and the agent follows the repository's own
rules alone. An audit or design review stops.

### What a repository's `AGENTS.md` provides

The runbooks leave repository rules to each repository's `AGENTS.md`. A
runbook falls back as shown when a rule is missing, so the first two matter
most: without them every `/merge` stops to ask.

| Rule | Read by | Without it |
|---|---|---|
| That invoking `/merge` or **Merge Changes** authorizes committing the thread's work, pushing its topic branch and opening or updating its PR | `/merge` | Stops for separate authorization. |
| The checks that must pass on a PR head, and the informational ones | `/merge` | Asks which checks gate the PR. |
| The label that records the maintainer's approval of an issue | `/code`, `/merge` | `/code` applies no label, and `/merge` checks for none. |
| [Independent issue approval](code/SKILL.md#issue-approval) before claiming and implementing an issue, with the label name | `/code` | Naming a label alone keeps the existing plan approval rule. |
| That `/merge` may turn on auto-merge once a PR is green, and the merge method to use | `/merge` | Never turns on auto-merge. |
| The verification and landing rules in each participating repository | `/deliver` | Holds the affected step and continues independent work. |
| The full local suite that verifies an implementation | `/code`, `/simplify`, `/review` | Says the suite did not run and which checks ran instead. |
| The quality skill wrappers and `/simplify` the repository checks in | `/audit` | Skips each review whose skill is missing, and says so. |
| Where to record a blocker when a decision must wait | `/code` | Records it in the thread. |
| The glossary | `/define`, `/docs` | Explains each term where it uses it. |
| The security policy | `/define` | Asks before filing a vulnerability. |
| The conflict files | `/define`, `/code` | Scope says “none”. |
| The labels a change needs, such as those that keep it for a local plan | `/define` | Applies no label. |
| The specification: the pages that state what the software does, or the tool that keeps it | `/define` | Uses the reference pages, READMEs and interface definitions it finds, and says it assumed so. |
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
npx skills add augentic/toolkit --skill simplify -a universal -g
```

Run `npx skills update` later to pick up changes.

## Using them

Use `/define` to draft or revise an issue, `/code <issue>` to work on
one, `/review` to check the result, and `/merge` to submit it.

Each `/code` plan estimates elapsed time and inference cost from approval
to a green PR, with expected and conservative totals. `/review` carries
the estimate forward. `/merge` compares it with measured results in the
thread, not on GitHub. An early stop shows work so far. Missing measurements
are `[unknown]`, not zero. The [budget rules](deliver/budget.md) exclude
human waits and count each helper once. Estimates don't authorize spending
or change the time or repair limits for `/merge`.

Use `/deliver owner/repo#123 --budget` to preview the plan, elapsed time
and inference cost without claiming work or starting workers. This replaces
`--plan-only`. The [budget](deliver/SKILL.md#budget-only) shows three
scenarios and recommends a budget, not a spending limit or authorization.
If rates are missing, it shows token estimates instead of guessing a price.

Choose two different models for both estimates and delivery:

```text
/deliver owner/repo#123 --budget --implement "<worker model>" --review "<planning and review model>"
```

You can also name the roles in prose. To set defaults across repositories,
add this to your personal instructions:

> For `/deliver`, use `<worker model>` for implementation and
> `<review model>` for planning and review.

For each role, the skill uses your explicit choice, then the model agreed
for this Outcome in the thread, then personal defaults, then the Outcome
repository's `AGENTS.md` defaults. It asks for any missing choices.

To deliver, run `/deliver owner/repo#123` on the planning and review model
and include the [session mandate](deliver/SKILL.md#2-mandate-and-upfront-decisions).
The same model options apply. If a selected model cannot run, delivery
stops rather than substituting another. The Outcome defines scope. A board
can help prioritize its issues but cannot add work to the delivery.

The [supervisor](deliver/SKILL.md#3-active-supervision) checks for evidence
that workers start or resume within 5 minutes. It sets checkpoints at most
15 minutes apart to catch missed handoffs and coordinates overlapping PRs.
Where the host allows, expect an update at least every 30 minutes during
autonomous work and a prompt when only you can unblock it. If background
supervision is unavailable, the supervisor tells you what it cannot monitor
and how to resume. `--budget` schedules no monitoring.

The [final report](deliver/reports.md#delivery-report) compares measured
time, cost and review rounds with the estimate where available. Supervision
delays and interventions appear in the thread, not in the report on GitHub.

If your repository requires [independent issue approval](code/SKILL.md#issue-approval),
`/code` checks the individual issue before claiming it and again before
implementation. Another person must apply the label after the last title
or body edit. If you applied it yourself, you must be an active GitHub
organisation administrator and explicitly confirm self-approval in the
conversation for that issue as written. `/code` never applies the label
in this mode. The same checks apply to each `/deliver` sub-issue, even
if you let workers approve their own plans.

To claim an issue, `/code` assigns it to you and moves it to
In progress on its board, leaving alone whichever you have already done. It
stops if the issue is assigned to someone else, unless you asked only for a
review, which claims nothing.

If you don't require independent issue approval, `/code` records a plan
you approve yourself with the label your repository's `AGENTS.md` names.
A plan approved under a standing or delivery grant gets no label.

In either mode, if `AGENTS.md` lets `/merge` turn on auto-merge, it does
so once the PR is green and every issue the PR closes or is part of
carries the label, if one is configured. `/merge` checks only that the
label is present, not who applied it or whether the issue has changed
since. GitHub then lands the change under the repository's own rules,
with no override. Otherwise you merge the PR.

When Claude Approvals prevents `/merge` from resolving a disputed Claude
finding, `/merge` replies with evidence and lets any automatic review finish.
It can [request one more Claude review per PR](merge/threads.md#one-claude-re-review)
before asking a non-author to settle a persistent disagreement. This can
incur a review charge. A `/deliver` worker needs explicit **Live spend**
permission for that review. “Submit only” and “monitor only” never request it.

Use `/simplify` to simplify the thread's own change before `/merge`. It
edits straight away, since the result is read in the same diff. Name a
crate or folder, as in `/simplify crates/store`, or use `/simplify repo`,
to simplify code the thread has not touched. Those start from a clean
checkout and present one proposal for approval before editing. Every
scope runs the full local suite before and after. None changes
behaviour, or public API without approval.

Use `/review` after `/code` and before `/merge`, or authorize it as part
of `/deliver`. After `/simplify`, a read-only reviewer on a different
model checks an isolated copy of the change against the issue, approved
plan and repository rules. The implementation agent checks each finding
against the evidence and fixes only confirmed defects in scope.

By default, the reviewer gets one round for the change and one to check
repairs. You can [authorize additional rounds](review/SKILL.md#authorized-review-extensions)
directly or in the delivery mandate while repairs make progress. This
doesn't increase spending or `/merge` limits. Unresolved must-fix findings
block the handoff even when the review runs out of rounds.

The [review report](review/report.md) identifies the reviewed and tested
trees, records findings and follow-ups, and refreshes the handoff for
`/merge`. It ends with **Needs you**. Under `/deliver` the worker takes
blockers to the supervisor first. `/review` commits nothing.

The quality skills, `comments`, `tests`, `docs` and `design`, load by
themselves when an agent writes, and `/code` tells the agent to load
them. About once a month, ask for `/comments audit`, `/tests audit`,
`/docs audit` or `/design audit`. Each reviews the whole repository,
including unchanged files, and presents one proposal for approval before
editing. To run several, finish each before starting the next, in this
order: `/design audit`, `/tests audit`, `/comments audit`, then
`/docs audit`. An earlier audit can remove or move what a later one
reviews, so this way no audit judges code another is about to change. Older wrappers may still suggest a pass, path or flag. The
runbook stops and explains the current command rather than widening the
request.

Use `/audit` to review the whole repository across all five topics,
design, needless complexity, tests, comments and docs, without changing
it. It merges findings that share a cause, leaves out work an issue
already tracks, and proposes one draft Outcome for you to rank. It files
nothing: file the sub-issues you want with `/define`, and each is then
planned and reviewed alone. The four topic audits remain for correcting
one topic. `mise run audit` and `audit.yaml` are unrelated: they check
dependencies for security advisories, and `audit.yaml` also for outdated
versions.

Use `/design review` separately, at most once a quarter. It produces a
cross-repository review document, not code changes.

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
- **Audit mode.** Only an explicit `/<skill> audit` starts one review of the whole repository. Present one proposal with evidence and rules, wait for approval, apply only approved changes, verify and report.
- **Audit record.** A completed audit appends one line to `.agents/audits.md`, even with no findings: date, skill, audited commit, rules hash, scope and findings per rule. Records are history, never a scope filter. Skip the record if the review is incomplete, verification failed, or proposals are undecided or approved but not applied.
- **Improving a rule.** If the same mistake keeps recurring, reword the rule, give it an example, or turn it into a lint in the repository.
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
  changing Rust code that carries comments or docs. Review all comments and
  rustdoc only when the maintainer asks for /comments audit.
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
