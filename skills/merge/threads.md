# Reply to and resolve a review thread

These are the commands for step 4 of
[Follow the PR to green](SKILL.md#follow-the-pr-to-green). Step 4 decides
whether to reply, resolve or both. Set `$thread_id` to the thread's `id` from
the review-thread snapshot.

## Reply

Set `$reply` to the reply, starting with the line `<!-- merge-skill-reply -->`.
A pass prints the new comment's URL. Anything else means this reply wasn't
posted: don't resolve the thread on its account.

```sh
gh api --hostname github.com graphql \
  -f thread="${thread_id:?}" -f body="${reply:?}" -f query='
  mutation($thread: ID!, $body: String!) {
    addPullRequestReviewThreadReply(input: {pullRequestReviewThreadId: $thread, body: $body}) { comment { url } }
  }' --jq '.data.addPullRequestReviewThreadReply.comment.url'
```

## Resolve

Run this only when step 4 lets you resolve the thread. A pass prints `true`.

```sh
gh api --hostname github.com graphql -f thread="${thread_id:?}" -f query='
  mutation($thread: ID!) {
    resolveReviewThread(input: {threadId: $thread}) { thread { isResolved } }
  }' --jq '.data.resolveReviewThread.thread.isResolved'
```
