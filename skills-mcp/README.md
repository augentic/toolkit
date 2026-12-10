# Skills MCP server

A Cloudflare Worker that serves toolkit's shared skills over MCP with the official
Skills extension ([SEP-2640](https://modelcontextprotocol.io/extensions/skills/overview)).
It is read-only and needs no auth. The skills are bundled into the Worker at build
time, so each deploy serves exactly one revision.

It serves these skills from [`../skills/`](../skills/):

| Skill | Runs when |
|---|---|
| `draft` | The agent writes or edits a GitHub issue, or you invoke `/draft` |
| `implement` | Only when you invoke `/implement` |
| `merge` | Only when you invoke `/merge` or choose **Merge Changes** |

`SKILLS` changes the set, for example `SKILLS="draft implement merge release"`.

## Supporting files are pinned to a commit

The server serves only each skill's `SKILL.md`. When bundling, every relative link in
one, such as `references/examples.md` or `../merge/SKILL.md`, is rewritten to that
file on GitHub at the commit being bundled:

```text
https://raw.githubusercontent.com/augentic/toolkit/<commit>/skills/draft/references/examples.md
```

A Delta thread keeps the `SKILL.md` it first loaded, but reads supporting files when
it needs them. If those came from the live server, a deploy during the thread would
mix two revisions: a probe skill showed exactly that. A file at a commit can't
change, so a thread's instructions and their files always match.

Links use the commit, not a tag, because a tag can be moved or deleted. Use a tag as
the human-readable `SKILLS_REVISION` if you like.

So the bundle refuses to build unless the served skills, and every file they link
to, match `HEAD`, and `HEAD` is on `origin`. Deploy production from a commit on
`main`: GitHub can eventually discard commits that only a deleted branch held.

## What the probes showed

Two throwaway probe skills tested Delta's MCP skills support before any real skill
was served:

- **Names.** The `/` menu shows each skill under its own name, such as `/merge`.
- **Manual-only.** A skill with `disable-model-invocation: true` is hidden from the
  agent; only a person can run it.
- **Updates.** A new thread picks up a deploy. An existing thread keeps the
  `SKILL.md` it first loaded but read supporting files live, which is why links
  are now pinned.
- **Scope.** Delta treats a connected server's skills like personal skills, so
  they appear in every project. A project skill with the same name wins, so a
  repository must delete its own copies of these skills to use the served ones.

Still to confirm with the real skills: the pinned links, and whether **Merge
Changes** offers `/merge`.

## Run locally

Needs Node.js 22 or later. Commit the skills and push the commit to any branch on
`origin` first; the bundle needs a pushed commit to pin links to.

```sh
npm ci
npm run dev       # serves http://127.0.0.1:8787/mcp
npm run check -- http://127.0.0.1:8787/mcp
```

`check` connects the way an MCP host does, once with each protocol era. It lists the
skills and verifies every file against its published digest. It also fails on any
relative link, fetches every pinned link, and requires them all to name the commit
the server reports. Delta can't use a local server, so testing in Delta needs a
deploy.

## Deploy

This needs a Cloudflare account. `wrangler login` opens a browser to authorize it.

```sh
npm ci
npx wrangler login
SKILLS_REVISION=skills-1.0.0 npm run deploy
npm run check -- https://skills.augentic.workers.dev/mcp skills-1.0.0
```

The Worker is named `skills`, so on Augentic's account it serves
`https://skills.augentic.workers.dev`. On another account the deploy prints the
URL to use instead. `GET /` returns the revision and commit it serves.

## Use it in Delta

Each person adds the server once in **Settings > MCP**: choose **Add Custom Server**,
enter `https://skills.augentic.workers.dev/mcp`, leave **Authentication** on
**Automatic Detection**, and wait for **Connected**. MCP servers are account settings,
so a repository can't add it for you.

## Test in Delta

`/implement` and `/merge` are real workflows: they edit code, commit, push and open
pull requests. Test them in a scratch repository, or stop at the checks below. Use a
project without its own `draft`, `implement` or `merge` skills, such as toolkit
itself.

1. **Names.** Type `/`. Do `/draft`, `/implement` and `/merge` appear?
2. **Manual-only.** Ask the agent which skills it can load. It should list `draft`,
   but not `implement` or `merge`.
3. **Pinned links.** Ask for an issue draft without posting it. The agent should
   fetch `references/examples.md` from a `raw.githubusercontent.com` address whose
   commit matches `GET /`.
4. **Merge Changes.** Open the menu. Is `merge` offered, or listed under
   **Merge Skills**? Don't run it unless you mean to open a pull request.
5. **Updates.** After a new commit and deploy, a new thread should use it. A thread
   that already loaded a skill keeps that version, with links to its own commit.
