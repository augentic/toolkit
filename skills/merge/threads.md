# Handle automated review threads

These are the commands for step 4 of
[Follow the PR to green](SKILL.md#follow-the-pr-to-green). Step 4 decides
when to reply, resolve or request review. Set `$thread_id` to the thread's `id` from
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

## One Claude re-review

Use this only for disputed Claude Code Review threads under `SKILL.md` step 4. Never
request a review in submit-only or monitor-only mode, for a human discussion,
an outstanding decision, an unfixed issue or a missing approval.

1. Batch the disputes. Confirm the marked evidence reply in each thread.
   Finish repairs and wait for automatic review. Take a fresh snapshot
   (`SKILL.md` step 1). Stop if the head moved or the disputes are settled.
2. Allow **one request per PR**, across pushes and resumed sessions. Check
   prior reports and top-level comments. Recognise your request only from
   the authenticated `gh` login (`gh api user --jq .login`) with the exact
   two-line body below: `@claude review` then the marker with a full commit
   SHA and numeric run ID. Ignore quoted markers. If already requested, go
   to step 4 below. If another login posted the same command and marker,
   history is incomplete or a write is uncertain, report the blocker
   rather than risk a second request.
3. **Check spend before posting.** A direct maintainer invocation of `/merge`
   allows one paid request unless restricted. A `/deliver` worker instead
   needs a **Live spend** allowance explicitly covering this Claude review.
   If absent, `none`, exhausted or uncertain, leave the evidence replies and
   report the disputes under **Needs you** without posting.

   Record the latest Claude Code Review run on the verified head. Use the
   same read to follow the request:

   ```sh
   gh api --hostname github.com --paginate \
     "repos/$slug/commits/$candidate/check-runs?filter=latest&per_page=100" \
     --jq '.check_runs[] | select(.app.slug == "claude" and .name == "Claude Code Review") |
       {id, status, conclusion, title: .output.title, html_url}'
   ```

   If a review is running, wait and repeat step 1 above. Otherwise set
   `$run_id` to the completed run's numeric ID. If you can't establish
   that baseline, report the blocker.
   Immediately before posting, recheck the PR is open on that head and
   step 2 still permits this **top-level** comment, not an inline reply:

   ```sh
   gh pr comment "$number" --repo "$repo" --body "$(printf '@claude review\n<!-- merge-skill-review %s %s -->' "${candidate:?}" "${run_id:?}")"
   ```

4. Link the request in the report. The marker records the SHA and old run ID.
   Within the original deadline, wait for a **new** Claude run on that SHA,
   then for its completion under `SKILL.md` step 5. The previous check can show
   as finished before the new one queues. A comment URL isn't a review.
   If a later push superseded the request, check the automatic review of the
   new head instead. Never reset the request limit.
5. Read the threads, replies and checks again. A neutral check alone doesn't
   settle a dispute. Confirm `isResolved`, fix any verified in-scope issues
   under `SKILL.md` step 3, and refer persistent disputes to a non-author.
   If no fresh review finishes, it fails or is skipped, report the blocker
   under **Needs you** rather than retrying or declaring the PR green.
