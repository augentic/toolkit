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

## Supporting files follow `main`

The server serves only each skill's `SKILL.md`. When bundling, every relative link in
one, such as `references/examples.md` or `../merge/SKILL.md`, is rewritten to that
file on GitHub's `main` branch:

```text
https://raw.githubusercontent.com/augentic/toolkit/main/skills/draft/references/examples.md
```

A Delta thread keeps the `SKILL.md` it first loaded, but reads supporting files when
it needs them. Supporting files can change without a deploy, so an older thread can
read a newer version of a supporting file. Keep linked paths available and make
changes compatible with deployed skill instructions.

The bundle checks that linked paths exist in the local `origin/main` tracking ref.
Only the bundled `SKILL.md` files must match `HEAD`; the reported commit and optional
`SKILLS_REVISION` label identify the bundle, not the versions of linked files.

## What the probes showed

Two throwaway probe skills tested Delta's MCP skills support before any real skill
was served:

- **Names.** The `/` menu shows each skill under its own name, such as `/merge`.
- **Manual-only.** A skill with `disable-model-invocation: true` is hidden from the
  agent; only a person can run it.
- **Updates.** A new thread picks up a deploy. An existing thread keeps the
  `SKILL.md` it first loaded but reads supporting files live.
- **Scope.** Delta treats a connected server's skills like personal skills, so
  they appear in every project. A project skill with the same name wins, so a
  repository must delete its own copies of these skills to use the served ones.

Still to confirm in Delta: whether **Merge Changes** offers `/merge`.

## Run locally

Needs Node.js 22 or later. Fetch `origin` before building so `origin/main` is current.
New supporting paths must be present on `main` before the bundle can link to them.

```sh
git fetch origin
npm ci
npm run dev       # serves http://127.0.0.1:8787/mcp
npm run check -- http://127.0.0.1:8787/mcp
```

`check` connects the way an MCP host does, once with each protocol era. It lists the
skills and verifies every file against its published digest. It also fails on any
relative link and verifies that raw GitHub links into the repository named by `origin`
point to `main` and resolve. Delta can't use a local server, so testing in Delta
needs a deploy.

## Deploy

Deploy production from a clean checkout of up-to-date `main`. `npm run deploy`
fetches `origin/main` and refuses to deploy unless the checkout matches it. This
needs a Cloudflare account; `wrangler login` opens a browser to authorize it.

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

Use a fresh thread after a deploy, and use a project without its own `draft`,
`implement` or `merge` skills, such as toolkit itself. These five discovery
checks do not need a push or a pull request.

1. **Names.** Type `/`. Do `/draft`, `/implement` and `/merge` appear?
2. **Manual-only.** Ask the agent which skills it can load. It should list `draft`,
   but not `implement` or `merge`.
3. **Main-branch links.** Ask for an issue draft without posting it. The agent should
   fetch `references/examples.md` from a `raw.githubusercontent.com` address whose
   ref is `main`, not the commit from `GET /`.
4. **Merge Changes.** Open the menu. Is `merge` offered, or listed under
   **Merge Skills**? Don't run it unless you mean to open a pull request.
5. **Updates.** After a new commit and deploy, a new thread should use it. A thread
   that already loaded a skill keeps that version and its existing links.

### Smoke-test PR submission

Use a non-Rust scratch repository under `github.com/augentic/` with `origin`
pointing to it. The skill rejects other owners. Check `gh` authentication and
commit signing, follow the repository's submission rules, and make a small
README edit in the test thread.

1. Invoke `/merge` with “submit only” to test submission without monitoring.
   Expect one ready-for-review PR from a topic branch, with the intended diff.
   Verify the PR head matches the reported commit. The skill must not push to
   the base branch, merge the PR, or enable auto-merge.
2. Make a second edit in the same thread and run it again. Expect the same PR
   number and branch, a new head commit, and no duplicate PR.

To test **Merge Changes** specifically, tell the test thread to submit only,
then select `merge` from that menu instead of using `/merge`. Test CI monitoring
separately with a change that triggers the repository's checks: toolkit's
`actionlint` workflow does not run on README-only or skill-only PRs.
