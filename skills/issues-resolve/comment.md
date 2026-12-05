Resolve this issue as its "Accepted when" checklist describes. The
checklist is in the issue's collapsed "Agent instructions", beside the scope,
detail, code pointers and tests to work from. In an older issue, the checklist
is a section of its own and the rest sits under "Implementation notes".
For this issue only, I lift the Git rule in AGENTS.md: commit to your own branch,
push it, and open a draft pull request that closes this issue.
Do not merge, close, or delete anything, and do not edit the issue.

First check the issue's claims against current main. A claim is stale when
main no longer bears it out, even if the fix still stands. A moved line or a
renamed private item is not a claim. If the fix or an "Accepted when" item
would change, or the proposal is not the right fix, say why in your reply and
stop, without opening a pull request. Otherwise carry on.

Open your reply and the PR description with `Stale claims: none`, or with a
GitHub `[!WARNING]` alert headed `Stale claims: N`. Give it one bullet per
stale claim: the issue's words, what main shows instead, and what that means
for the fix. List nothing that still holds.

In the PR description, under an `## Accepted when` heading, list each item and
how you met it, and say which verification commands ran and which could not.
