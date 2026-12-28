---
name: define
description: >-
  Draft or revise an issue the maintainer can read in about a minute. Use to
  file a new GitHub issue or follow-up, or to update an existing issue after
  a review or plan changes it. Keep the problem, cause, fix, a feature's
  specification change and open decisions visible, with implementation
  details in a collapsed Agent instructions section.
  File a new issue with its type, effort, labels, parent, board position and
  blocking links.
---

# Draft a GitHub issue

Choose the target repository before reading or writing an issue. Use the repository the maintainer named (including a qualified issue reference); otherwise use the checkout's GitHub `origin`. A named companion repository may differ from `origin`. If the named repository and issue reference disagree, or the target is unclear, stop and ask. Verify its host and owner/name with `gh repo view "$repo" --json url`, then pass that `HOST/OWNER/REPO` as `--repo "$repo"` to every issue operation.

Read the target repo's AGENTS.md first. It holds what this skill leaves to each repo: the glossary, the security policy, the conflict files, the labels that keep an issue for a local plan, and the specification.

## Check for an existing issue

Before drafting a new issue, search the target repository for one that already covers the problem, open or closed:

```sh
gh issue list --repo "$repo" --state all --search "$terms" --json number,title,state,stateReason,url
```

Search on the symptom and again on the code name, since a title may hold either. If an open issue covers the problem, propose revising it instead of filing another. If a closed one does, say how it was closed and why a new issue is still needed. Show the matches with the draft, or say that nothing matched.

## Two parts

An issue has two readers, and each gets a part of its own.

- **The visible part is for the maintainer.** It answers three questions without the code: does this matter, is the fix right, and what must I decide? It is at most 200 words, plus at most 50 for each open decision, so it reads in about a minute. The entries of a Specification section fall outside that count.
- **The agent instructions are for the implementer.** They sit below it, collapsed, and hold everything else: the scope, the Accepted when checklist, detail, alternatives, code pointers, tests, ordering and provenance. They are as long as the work needs.

A sentence that helps the maintainer decide is visible. A sentence that helps someone do the work is collapsed. When in doubt, collapse it.

## The visible part

Use these `##` headings, in this order, and no others:

1. **Problem.** What goes wrong or is missing, who it affects, and how badly, in at most three sentences and 60 words. Start from what a user sees.
2. **Cause.** Why it happens, as one plain story, in at most three sentences and 60 words. Leave it out when there is no mechanism to explain, as for most features and cleanups.
3. **Fix.** The change and what users will notice, in at most three sentences and 70 words. A change that breaks anything says so in a sentence that starts "Breaking:". Where a reader would ask "why not X?", answer it in one sentence.
4. **Specification**, for a feature and for any issue that breaks something for users. Each statement of the specification the change adds, changes or removes, as [The Specification section](#the-specification-section) describes.
5. **Decisions needed**, only while one is open. One bullet per decision: the question in bold, then "Recommendation:" and one reason, in at most 50 words. A longer case for it goes under Detail.

The caps are ceilings, not targets. The visible part is prose, apart from the decisions. It has no tables, code blocks, case lists, links to code, test names or review IDs. Keep code identifiers out of it. Where a decision needs one, such as the name of a setting, give it in backticks after the plain description. A Specification entry is exempt from these rules, since it quotes a statement as the page will give it.

An agent never settles a design question. It asks, recommends and says why. Once the maintainer answers, fold the answer into Fix and delete the bullet. The section goes with its last bullet.

### The Specification section

The maintainer agrees what the software will promise before anyone writes the code that keeps it, so the issue shows the new statements themselves, not only which pages change. Give the section in a feature's issue and in any issue that breaks something for users. Leave it out of every other issue, parents included: most bug fixes restore what the pages already say.

**Where the specification is.** It is the pages the repository's AGENTS.md names as stating what its software does. Where AGENTS.md names none, search the reference pages, READMEs and interface definitions for the behaviour, as the `docs` skill's write mode searches, and open the section with "Assumed specification:" and the pages you used. An interface definition is a file that declares what callers may use, such as an HTTP schema or the declared inputs of a reusable workflow, and its statement is the declaration with its documentation comment. Where the search finds no page that states the behaviour, ask the maintainer where the repository states it, and wait.

Where AGENTS.md says a tool keeps the specification, and proposes and approves each change itself, leave the section out. Say in one sentence of Fix that the change to the specification is proposed through that tool, so the change has one home and one approval.

**Entries.** Group the statements by page: a line with the page's path, then one bullet per statement. A bullet gives the page's heading, one of `adds`, `changes` or `removes`, and for `adds` and `changes` the statement in the words proposed for the page. A `removes` bullet names the statement in a few words. The wording a statement replaces and the test that proves it go in the agent instructions, under Detail and Tests.

A statement says only what a user can observe. It names no internal function, type or source file, so it stays true through a refactoring. An issue that needs the section but changes no statement has the single entry `none`, with the reason, so the reader sees the question was asked.

**What approval binds.** A statement of the specification is a documented promise, so the rules the skills hold for one apply to it, such as `design` rules 1 and 2. Approving the issue approves its statements. The words are proposed: checking a statement against the finished code often changes its wording, so the merged page may word it differently where it means the same. A change of meaning is a change to the issue.

### A parent

A parent issue's visible part has its own headings:

1. **Outcome.** The result the work delivers, what is done, and what comes next, in at most three sentences.
2. **Exit criteria.** One bullet per criterion: a result anyone can demonstrate without judgement, in plain words. The outcome is complete when every criterion is shown to hold, whether or not every sub-issue is closed.
3. **Sub-issues.** One line each, in reading order: the link, what it does in at most 15 words, and "done" or "blocked on …" where that applies.
4. **Decisions needed**, as above.

The sub-issue lines fall outside the 200-word budget. GitHub's native sub-issue links, in any repository, decide which issues belong to the parent. The Sub-issues list mirrors them and never adds or removes one. How to demonstrate each exit criterion, with its exact commands, goes under Detail. Evidence, the rules the work keeps, set-aside ideas and prior art go under Detail in its agent instructions. A finding that calls for work gets an issue of its own, as `/code` requires of a follow-up, not a line under Detail. A parent needs no Scope or Accepted when, since its sub-issues carry the work.

Each exit criterion not yet shown to hold needs an open sub-issue that carries it. A parent is closed, not worked on, so a criterion no sub-issue carries is never picked up, and the parent can close with it unmet. Check this whenever you draft or edit a parent. Where a criterion has no carrier, say so with the draft and draft the sub-issue that would carry it.

## The agent instructions

The visible part ends where they begin:

```markdown
<details>
<summary>Agent instructions</summary>

**Scope**

- Touches: …

</details>
```

Keep a blank line after `<summary>` and before `</details>`, or GitHub shows the Markdown raw. Inside, each section opens with its bold label on a line of its own, in this order. Scope and Accepted when are required. Leave out any other section with nothing to say.

1. **Scope.** What lets issues run side by side without conflicting:
   - Touches: the packages and files the fix changes.
   - Conflict files: which of the repo's conflict files it touches, as AGENTS.md lists them, or "none".
   - Lands in: the repos, and the issues it depends on or blocks.
   - Checked at: the `main` commit its claims were checked against.
2. **Accepted when.** The checklist the fix is built and reviewed against. See below.
3. **Detail.** What the visible part leaves out: background concepts, the cause case by case, what changes for each kind of user, the full case for a recommendation, and gaps left out of scope. For an issue with a Specification section, one bullet per `changes` or `removes` statement: its page, the opening words of the statement as the section gives it, enough to match one bullet, and the statement quoted as it stands at the Checked at commit.
4. **Alternatives considered.** One line each, with why not.
5. **Where the code is.** Code pointers, as permalinks at the Checked at commit.
6. **Tests.** What to add or change, and the tests to copy. For an issue with a Specification section, first one bullet per `adds` or `changes` statement: its page, the opening words of the statement as the section gives it, enough to match one bullet, and the test that proves it, by suite and name. It is one of the issue's Accepted when tests. Where no test can see the statement, say so and give the check that stands in, as [Accepted when](#accepted-when) allows.
7. **Ordering.** Every issue this one waits for, blocks, or can't be worked on beside.
8. **Source.** Where the finding came from, review IDs such as `R-2` included.

Write these for an agent that has none of your context: full paths, permalinks and exact commands. Tables, code and long lists are fine here. Each fact still has one home.

### Accepted when

Every item can be checked without judgement:

- a named test, in a named suite, that fails without the fix;
- for a change no test can see, such as a removal, searches and counts anyone can run: an `rg` that finds nothing, or a count that falls from one number to another;
- the exact verification commands for what the fix touches;
- for an issue with a Specification section, one item that points to it and stands for every change to a specification page, so no statement is listed twice;
- every other docs line that must change, such as a guide, a glossary, or a README outside the specification.

Do not require a `RELEASES.md` entry for a product change. State the user-visible effect and any migration in the issue. Release workflows generate notes from merged pull requests.

"Works correctly" or "is documented" is not an item. [references/examples.md](references/examples.md) has models.

## Writing rules

These hold everywhere, and in the visible part most of all:

- Short, plain sentences, one idea each.
- Use the glossary's terms, and link each on first use. Never invent one. Where an everyday word means something else in the glossary, use it only in the glossary's sense, or choose another word.
- Explain any other term the maintainer may not know in a short clause, or leave it to the agent instructions.
- A code name is a pointer, not the subject. Write "the retry loop (`fetch_with_retry`)", not "`fetch_with_retry` loops over `attempts`".
- Every issue you mention gets a short gloss, such as "#123 (one retry policy for every client)". An issue in another repository is `owner/repo#123`, since a bare number means this one.
- Name what each version number belongs to, as in "Rust 1.85", never a bare "1.85".
- Call common things by their plain names. A test is a test, never a house nickname such as "row".
- The comment rules in AGENTS.md are for code, not for issue text.
- A vulnerability follows the repo's security policy. Where AGENTS.md states none, ask the maintainer before filing it. No issue adds detail about a finding held in a private advisory.

The drafts this skill replaced were hard to read because they:

- opened with a function, a file or an internal record, before saying what goes wrong;
- used private vocabulary the glossary doesn't define;
- gave the cause as several precise cases rather than one story;
- buried the effect a user sees paragraphs in;
- wrote the fix as implementation steps;
- spent a page on background and alternatives before the maintainer reached the question.

## Titles

At most 70 characters. A bug's title names the symptom. A feature's title starts with a verb. Neither leads with a code name or an internal term.

| Before | After |
|---|---|
| Link signatures: only each function's first boot importer is checked | Link signature mismatches go unchecked for guests that load after boot |
| A dropped HTTP request stops its guest | A guest keeps running after its HTTP client disconnects |
| Invocation lease: one deadline per HTTP invocation | Enforce the deadline an HTTP guest is told |

The first hides the symptom behind internal terms. The second states the fix as if it were already true, so it reads as the bug. The third names a feature after its mechanism.

## Cross-repo work

A change across repos is one issue per repo, each linking the others. A downstream issue is blocked until the upstream release it needs is published.

## Type, labels, parent, board and blockers

A new issue gets an issue type, an effort unless it is a parent, the labels its repository calls for, its parent where it has one, a place on its project board, and its blocking links. Work them out while drafting, and show them with the draft: the type, the effort, the labels, the parent, the board, the status, where it ranks and why, and what it waits for or blocks.

1. **Find the board.** Set `$owner` to the OWNER in `$repo`. Use the open organization project that links the target repository:

   ```sh
   gh api graphql -F owner="$owner" -f query='
     query($owner: String!) {
       organization(login: $owner) {
         projectsV2(first: 50) { nodes { number title closed repositories(first: 50) { nodes { nameWithOwner } } } }
       }
     }' --jq '.data.organization.projectsV2.nodes[] | select(.closed | not) | {number, title, repos: [.repositories.nodes[].nameWithOwner]}'
   ```

   If no board links the target, say so and file without one. If more than one does, ask. Read the board's README with `gh project view "$board" --owner "$owner" --format json --jq .readme`. It defines the board's issue types, statuses, fields and ranking rule. Where it differs from this skill, follow it.
2. **Choose the type** from the organization's issue types, as the README describes them. Use each type's name as the organization lists it, since a README can lag a rename:

   ```sh
   gh api graphql -F owner="$owner" -f query='
     query($owner: String!) {
       organization(login: $owner) { issueTypes(first: 25) { nodes { name description isEnabled } } }
     }' --jq '.data.organization.issueTypes.nodes[] | select(.isEnabled)'
   ```

   A parent is usually an Outcome.

   Choose the effort from the organization's `Effort` issue field, by its options' descriptions, and give one reason with the draft. A parent gets none, since its sub-issues carry the work. An `L` is a prompt to ask whether the issue should be split. Where the organization has no `Effort` field, say so and set none:

   ```sh
   gh api --hostname "${repo%%/*}" "orgs/$owner/issue-fields" --jq '.[] | select(.name == "Effort") | {id, options: [.options[] | {name, description}]}'
   ```
3. **Choose the labels** AGENTS.md calls for, such as those that keep a breaking, cross-repo or security change for a local plan. Use only labels the repository has, as `gh label list --repo "$repo" --limit 1000 --json name,description` lists them. Without `--limit`, it lists only the first 30. Never create one: if AGENTS.md names a label the repository lacks, say so with the draft. Where AGENTS.md calls for none, apply none.
4. **Find the parent.** An issue that delivers part of an open parent's outcome is its sub-issue. Name the parent, and where the new line goes in its Sub-issues list. A follow-up to finished work has no parent unless it carries an open parent's exit criterion; it names that work under Source.
5. **Find the blockers.** An issue is blocked by each open issue that must finish first, in any repository. It blocks each open issue that can't start until it finishes. These match Lands in under Scope and Ordering. A wait on something that isn't an issue, such as a release or a decision, is named in the issue and gets no link. Work that only touches the same files is a conflict file under Scope, not a blocker.
6. **Judge its priority** against the board's other open work, using the README's ranking rule. Read the Todo column in board order:

   ```sh
   gh api graphql --paginate -F owner="$owner" -F number="$board" -f query='
     query($owner: String!, $number: Int!, $endCursor: String) {
       organization(login: $owner) {
         projectV2(number: $number) {
           items(first: 100, after: $endCursor, orderBy: {field: POSITION, direction: ASC}) {
             nodes {
               id
               status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
               content { ... on Issue { number title url repository { nameWithOwner } issueType { name } } }
             }
             pageInfo { hasNextPage endCursor }
           }
         }
       }
     }' --jq '.data.organization.projectV2.items.nodes[] | select(.status.name == "Todo")'
   ```

   Where step 4 found a parent, read its Horizon from the parent's own board item. The parent may be in another repository and on another board, so set `$parent_owner`, `$parent_name` and `$parent_number` from its reference:

   ```sh
   gh api graphql -F owner="$parent_owner" -F name="$parent_name" -F number="$parent_number" -f query='
     query($owner: String!, $name: String!, $number: Int!) {
       repository(owner: $owner, name: $name) {
         issue(number: $number) {
           projectItems(first: 10) { nodes { project { number title } horizon: fieldValueByName(name: "Horizon") { ... on ProjectV2ItemFieldSingleSelectValue { name } } } }
         }
       }
     }' --jq '.data.repository.issue.projectItems.nodes[] | {board: .project.number, title: .project.title, horizon: .horizon.name}'
   ```

   A parent on no board, or with no Horizon set, is not Now. Show the Horizon you read with the draft.

   A sub-issue of an Outcome whose Horizon is Now goes in Todo, even while something blocks it, because Todo shows the order that Outcome's work will be done in. Place it below every issue it waits for and in its parent's sub-issue order, with work that waits on something outside GitHub last. Any other issue goes in Todo only when it is ready to start, with nothing open blocking it and no decision pending, and it ranks high enough to start next. Place it right after the last item that should come before it. For an issue placed in Todo, name the items either side with a one-line reason. An issue that meets neither condition goes in Backlog, where order implies no priority. For an Outcome, recommend a Horizon, and set it only once the maintainer agrees.

## Before you post

1. Check every claim against the target repository's current `main`, and record the commit under Scope. Check a claim about what a library does in the source of the version the lockfile pins.
2. Count the visible words: `awk '{sub(/[[:space:]]+$/, "")} /^<details>/{exit} /^## /{h=$0; subs=(h=="## Sub-issues" || h=="## Specification"); n+=NF; next} !subs{n+=NF; c[h]+=NF} END{for (k in c) if (k != "") print c[k], k; print n+0, "visible total"}' issue.md`. It prints the words under each heading, then the total, which counts the headings but not the sub-issue or Specification entries. Over a section's cap or the budget, cut, or move the detail into the agent instructions.
3. Run the cold-reader check when the title or the visible part is new or changed, and revise until it passes. An edit that changes neither skips it, since the reader sees nothing else.
4. Create with `url=$(gh issue create --repo "$repo" --title "$title" --body-file "$file" --type "$type")`, adding `--label "$label"` for each agreed label. For an edit, use `gh issue edit "$number" --repo "$repo" --body-file "$file"` and add `--title "$title"` only if the reviewed title changed. Read back the saved title and body from the same repository.
5. For a new issue, apply the board placement and links agreed with the draft. If a step here fails, continue from `$url`: never run `gh issue create` again, which files a duplicate. Look up the project ID with `gh project view "$board" --owner "$owner" --format json --jq .id`, the Status field and option IDs with `gh project field-list "$board" --owner "$owner" --format json`, and each issue's node ID with `gh issue view "$number" --repo "$repo" --json id --jq .id`. Set `$new_id` to the new issue's node ID. Then:

   ```sh
   item=$(gh project item-add "$board" --owner "$owner" --url "$url" --format json --jq .id)
   gh project item-edit --id "$item" --project-id "$project_id" \
     --field-id "$status_field" --single-select-option-id "$status_option"
   ```

   For Todo, move the item after the one that should precede it. Leave out `-f after=…` to put it first:

   ```sh
   gh api graphql -f project="$project_id" -f item="$item" -f after="$after_item" -f query='
     mutation($project: ID!, $item: ID!, $after: ID) {
       updateProjectV2ItemPosition(input: {projectId: $project, itemId: $item, afterId: $after}) { clientMutationId }
     }'
   ```

   Add each blocking link, with `$waiting_id` as the issue that waits and `$blocking_id` as the issue it waits for. One of the two is always `$new_id`:

   ```sh
   gh api graphql -f issue="$waiting_id" -f blocking="$blocking_id" -f query='
     mutation($issue: ID!, $blocking: ID!) {
       addBlockedBy(input: {issueId: $issue, blockingIssueId: $blocking}) { issue { number } }
     }'
   ```

   Link the new issue under its parent, with `$parent_id` as the parent's node ID. The child is always the new issue:

   ```sh
   gh api graphql -f parent="$parent_id" -f child="$new_id" -f query='
     mutation($parent: ID!, $child: ID!) {
       addSubIssue(input: {issueId: $parent, subIssueId: $child}) { subIssue { number } }
     }'
   ```

   Then add the issue's line to the parent's Sub-issues list where the draft placed it. That one-line edit to the parent needs no comment and no cold-reader check.

   Set the agreed effort, with `$effort_field` as the `Effort` field's `id` from step 2 and `$effort` as the option's name:

   ```sh
   printf '{"issue_field_values":[{"field_id":%s,"value":"%s"}]}' "$effort_field" "$effort" |
     gh api --hostname "${repo%%/*}" -X POST "repos/${repo#*/}/issues/${url##*/}/issue-field-values" --input -
   ```

   Read back the effort with `gh api --hostname "${repo%%/*}" "repos/${repo#*/}/issues/${url##*/}/issue-field-values"`, the type, labels and status with `gh issue view "$url" --json issueType,labels,projectItems`, and the links with the issue's `parent`, `blockedBy` and `blocking` fields in GraphQL. For a parent, also read its `subIssues` and check that its Sub-issues list names exactly those issues. Rerun the Todo query to confirm the position.

Post only when the maintainer asked you to file or update the issue, directly or through a skill such as `/code`. Otherwise show the draft and stop.

The cold-reader check uses a fresh, read-only subagent. Asking to file or update an issue with this skill, directly or through a skill such as `/code`, is the maintainer's request for that subagent. Where subagents are unavailable, say the check couldn't run and ask the maintainer whether to post without it. Leave the Specification entries out of what it reads, keeping their heading: they quote the page, names and all, by design. Give it the title and the visible part, everything above `<details>`, and the glossary if AGENTS.md names one, with this prompt:

> Read only the issue below and the glossary. Do not open other files or search code. In three sentences, say what the problem is, why it happens and what the fix is. Then list every word, name or issue reference you could not understand.

For a parent, the three sentences say instead what the outcome is, how its exit criteria show it is met, and what its sub-issues do and what is still undecided.

The draft passes when the summary matches what you meant and nothing left on the list is a gap in the draft. A gap is a term used without explanation, a contradiction, or a case left out. A link the reader could not open, or a request for detail the agent instructions hold, needs no change. Revise the draft, never the prompt, and use a new subagent for each re-check. After three rounds that don't pass, stop and show the maintainer the draft with the gaps still on the list.

## Editing an issue

- Rewrite in place, so the body reads as one current statement. Never append an "Update" section.
- An issue in the earlier shape, with a Summary heading and collapsed Implementation notes, is rewritten into this one whenever it is edited.
- A parent in the earlier shape, with a Goal heading, is rewritten whenever it is edited: Goal becomes Outcome, and its finish line becomes Exit criteria. Where the body states no checkable finish line, draft the criteria and show them to the maintainer before posting. Check its Sub-issues list against its native sub-issues, and say where they differ rather than changing the links.
- When a fact changed, say what changed and why in a comment of at most three sentences.
- Leave the issue type, effort, labels, board status and position, and sub-issue links alone. If the edit changes what the issue waits for or blocks, say so and ask before changing its blocking links. If it changes how much work the issue is, propose the new effort with one reason. Once the maintainer agrees, set it and read it back with step 5's effort commands, using the issue's number in place of `${url##*/}`.

## More

- [references/examples.md](references/examples.md): a bug before and after, Accepted when for a fix and for a removal, and a parent.
