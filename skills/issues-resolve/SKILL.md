---
name: issues-resolve
description: >-
  Routes GitHub issues to a cloud agent or a local plan, and hands the
  cloud-route ones to the cloud agent by posting a resolve comment that
  mentions it on each, after checking that they can run side by side. Reads
  the board's Next column, in rank order, when given `next`. Also confirms the
  agent took each issue, and reports how close each resulting pull request is
  to ready. Use
  when the maintainer types /issues-resolve with issue references or `next`,
  or /issues-resolve status.
disable-model-invocation: true
---

# Resolve issues

The maintainer starts this skill by naming issues, as in `/issues-resolve augentic/omnia#500 augentic/omnia-backends#202`, or with `next`, for the open issues in the board's Next column. Naming an issue is the maintainer's go-ahead to post on it: the comment lifts the Git rule in AGENTS.md for that issue, in their name. `next` is not a go-ahead. With it, propose a wave and post only once the maintainer agrees.

A reference is `owner/repo#N`, `repo#N` (owner from this checkout's `origin`), `#N` (this checkout's repo), or an issue URL. Run the script as `python3 scripts/resolve.py` from this skill's folder. It needs `gh`, signed in.

The cloud agent is the GitHub app that starts work when an issue comment mentions it. [agent.json](agent.json) names it; see [The cloud agent](#the-cloud-agent).

## Route issues

1. **Route each issue:** `python3 scripts/resolve.py route <refs>`. `next` reads the board whose short description names this checkout's repo; `--board N` names another. It groups the issues:
   - **Cloud agent:** labelled `agent-ready`, with an Accepted when checklist and no Decisions needed, no label AGENTS.md keeps for a local plan, and at most one `area:` label.
   - **Local plan:** a label AGENTS.md keeps for a local plan, or more than one `area:` label. Post nothing. The script prints a `start:` line for each. Hand them to the maintainer to paste, one per new local chat. Never draft the plans in this chat: each needs its own context, and the maintainer approves each plan.
   - **Not ready:** no `agent-ready` label, no Accepted when checklist, or Decisions needed. It lists each open decision and the route the issue takes once they're settled. Post nothing.
   - **In flight:** an open pull request, or a comment that already mentions the agent. Pass `--retry` only when the maintainer asks to retry an issue.
   - **Parent** and **Closed:** skip.

   The labels decide the route. Never route an issue against them. A `!` line means the Scope's Touches names a crate whose area, by the area labels' descriptions, the issue isn't labelled with. `test-programs` doesn't count, since every host change adds its guest program there. Tell the maintainer, and ask before posting on a cloud-route issue with one: a fixed label may send it to a local plan.
2. **Check the stop rule.** The script prints the stop rule in each cloud-route issue's repo, from AGENTS.md on its default branch. The comment says an agent stops only when a stale claim changes the fix or an Accepted when item. Where a repo's rule says otherwise, tell the maintainer and ask before posting there.
3. **Check the cloud-route issues can run side by side**, from the Scope and Ordering sections of each issue's agent instructions, which the script prints:
   - no two issues touch the same package;
   - at most one touches a conflict file other than the release notes;
   - none names another as one it can't be worked on beside;
   - none waits for an issue, or a release, that hasn't landed.

   Read them as prose: "`Cargo.lock` doesn't change" is not a conflict file. Where named issues clash, say which, and ask the maintainer which to drop. With `next`, build the wave in rank order: take each cloud-route issue that can run beside those already in, and leave the rest for a later wave, saying what each waits for.
4. **Post:** `python3 scripts/resolve.py post <refs>`, with the issues that passed, or with the wave the maintainer agreed to. It refuses `next`, checks each issue again, posts the agent's mention followed by [comment.md](comment.md) verbatim, and prints each comment's link. `--dry-run` shows what it would post.
5. **Confirm the agent took them:** about a minute later, `python3 scripts/resolve.py replies <refs>`. Each issue should have a reply from the agent. A missing reply usually means the agent's GitHub app isn't installed on that repo.
6. **Report** one line per issue: posted, with the comment's link, or its route and why. Then give the local-plan `start:` lines together in one block, in rank order, and the open decisions of each not-ready issue.

## Status

When the maintainer types `/issues-resolve status <refs>`, or asks how the pull requests are doing, run `python3 scripts/resolve.py prs <refs>`. For each open pull request that closes one of the issues, it shows the stale-claims line, the Accepted when items, CI, the review bot's open findings where agent.json names one, draft state, and review. Where an issue has no open pull request, run `replies` for it: the agent may have stopped, and its reply says why.

A pull request is marked ready only when:

- every Accepted when item is ticked in its description, with how it was met;
- the maintainer agrees that each stale claim it lists leaves the fix standing;
- where agent.json names a review bot, its review of the branch has no open findings;
- CI is green on the branch;
- the maintainer has reviewed the diff.

Report what stands between each pull request and ready. A missing stale-claims line means the agent skipped the check. Never mark a pull request ready, approve, merge, or close it.

## The comment

[comment.md](comment.md) is self-contained, because a cloud agent doesn't have this skill. To change the comment, edit that file. Leave the mention out of it: the script adds it from agent.json. Some agents edit their first reply into a summary with a link to the draft pull request, and GitHub sends no notification for the edit, so run `replies` rather than waiting for one.

## The cloud agent

[agent.json](agent.json) holds everything specific to the agent, so switching agents means editing that file alone:

- `name`: what the script calls the agent.
- `mention`: the handle that starts it, such as `@cursor`. The resolve comment opens with it, and a comment that opens with it marks an issue in flight.
- `logins`: the GitHub logins its replies come from.
- `acknowledgement` (optional): how its first reply starts while it works. With it, `replies` reports WORKING or DONE; without it, REPLIED.
- `pr_body_marker` (optional): a marker the agent writes before the description it was asked for. The stale-claims check reads from after it.
- `reviewer` (optional): a review bot whose `name` is shown, whose check run's name contains `check`, and whose unresolved review threads from `logins` count as open findings.

Whichever agent it names must be able to push a branch and open a draft pull request, since comment.md asks for one.
