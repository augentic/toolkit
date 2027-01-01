# Toolkit

The shared engineering toolkit of Augentic's Rust repositories: reusable
GitHub workflows, composite actions, mise tasks, and agent skills. Consumers
pin workflows and mise tasks to one release tag (`@vX.Y.Z`) rather than
`@main`; see [Versioning](#versioning).

Formerly `augentic/.github`, which now holds the organisation profile and
default community health files alone. Tags up to `v0.2.0` resolve from both
repositories.

## Agent skills

The [`skills/`](skills/) folder holds runbooks for delivering a GitHub Outcome,
drafting and implementing issues, simplifying and reviewing a change,
submitting pull requests, keeping comments, tests, docs and design each to
one rule set, and auditing a whole repository in one read-only pass. The
checked-in `/deliver`, `/define`, `/code`, `/simplify`, `/review`, `/merge`,
`/audit`, `comments`, `tests`, `docs` and `design` wrappers load
those runbooks without a separate install. In Delta, `/merge` also powers
**Merge Changes**. See [Agent skills](skills/README.md) for setup in other
repositories and agents.

## Versioning

This repository is released as `vX.Y.Z` tags with a matching GitHub release.
While on `0.x`, a **minor** bump signals a breaking change (renamed inputs,
changed behaviour, removed workflows, a convention a consumer must act on) and
a **patch** bump is a fix. Release notes live in [RELEASES.md](RELEASES.md).

A consumer carries the tag in two places, every `uses:` and the mise `?ref=`,
and bumps them together:

```yaml
jobs:
  ci:
    uses: augentic/toolkit/.github/workflows/ci.yaml@v0.7.0
```

```toml
# mise.toml
[task_config]
includes = ["git::https://github.com/augentic/toolkit.git//mise/rust.toml?ref=v0.7.0"]
```

Because `release.yaml`, `publish.yaml` and `patch.yaml` resolve their
composite actions at their own commit (see
[Composite actions in reusable workflows](#composite-actions-in-reusable-workflows)),
pinning the tag pins everything it runs.

`@main` still works for trying unreleased changes but is not the supported
reference: it can change under a consumer at any time.

## Consumer configuration

A Rust repository adopts the shared tasks and CI with its `mise.toml`, a
`Makefile` forwarding to mise, and its own caller workflows:

```toml
# mise.toml — the one pin, plus the knobs the shared tasks read and any
# repository-specific tasks (a local task shadows a shared one of the same name)
[task_config]
includes = ["git::https://github.com/augentic/toolkit.git//mise/rust.toml?ref=v0.7.0"]

[env]
# Space-separated workspace members `lint-wasm` clippies for wasm32-wasip3.
# Unset = whole workspace. The value `ci.yaml` passes as `wasm-packages`.
WASM32_PACKAGES = "guest-crate examples"
# Comma-separated crates `outdated` ignores. The value `audit.yaml` passes as
# `outdated`.
OUTDATED_IGNORE = "cap-std,cap-primitives"
```

```makefile
# Makefile — forwards `make <task> [args]` to `mise run <task> -- [args]`;
# mise is never installed implicitly, see https://mise.jdx.dev/getting-started.html
MISE := $(shell command -v mise 2>/dev/null)

.PHONY: %
%:
	@if [ "$@" = "$(firstword $(MAKECMDGOALS))" ]; then \
		if [ -z "$(MISE)" ]; then \
			echo "mise not found on PATH; install it first: https://mise.jdx.dev/getting-started.html" >&2; \
			exit 1; \
		fi; \
		"$(MISE)" run "$@" -- $(wordlist 2,$(words $(MAKECMDGOALS)),$(MAKECMDGOALS)); \
	fi
```

```yaml
# .github/workflows/ci.yaml — the repository's own caller; the toolkit
# rewrites the pin and nothing else
name: CI
on:
  push:
    branches: [main]
  pull_request:
jobs:
  ci:
    uses: augentic/toolkit/.github/workflows/ci.yaml@v0.7.0
    secrets: inherit
    with:
      targets: wasm32-wasip3
      wasm-packages: guest-crate examples
```

`audit.yaml`, `patch.yaml`, `release.yaml` and `publish.yaml` take the same
shape, each calling its reusable workflow with the inputs the repository
chooses. `make ci` runs the same checks as the workflow, apart from the
full build of example programs (see the [mirror](#mirror-ciyaml-jobs-and-miserusttoml-tasks));
`make check` adds the local-only advisories (`audit`, `outdated`, `deps`) and
rewrites formatting in place.

### Build settings

Each consumer commits these development-profile settings in its root
`Cargo.toml`:

```toml
[profile.dev]
incremental = false
debug = false
```

They keep each build small: no incremental caches and no debugging
information, for people and agents alike. A person restores either for one
command with `CARGO_INCREMENTAL=1` or `CARGO_PROFILE_DEV_DEBUG=2`. Never set
a `debug` key under `[profile.dev.package]`: it outranks both the profile and
those variables. The settings live in the manifest rather than in the shared
tasks because the manifest reaches every build: direct `cargo` commands, the
shared tasks, editor builds, and nested builds that strip `CARGO_*`
variables. [Limit disk use (#46)](https://github.com/augentic/toolkit/issues/46)
records the measurements behind them.

Cargo's built-in `debug` profile, which `cargo build --profile debug` and
`build.profile = "debug"` select, inherits `[profile.dev]`, so it builds lean
here too. No repository defines `[profile.debug]`. With debugging information
on there, `build.profile = "debug"` in a Cargo configuration file would
become a permanent opt-out that agents sharing that configuration inherit.

Each consumer also trims build paths from its release builds:

```toml
[profile.release]
trim-paths = "object"
```

The setting replaces the build machine's directories in compiled programs and
libraries with fixed prefixes, such as `/cargo/registry/…` for registry
crates, `/rustc/<commit>/…` for the standard library and `.` for the
workspace. Compiler messages keep real paths. Cargo before 1.101 refuses the
key, so a repository that adopts it sets `rust-version = "1.101"`. It lives
in the manifest for the reason above, and because a variable in the shared
deploy workflow would fail every consumer pinned to an older Rust.

A build that a build script starts passes `--profile dev` or `--release`.
Cargo 1.101 reads a default profile from `build.profile` in a Cargo
configuration file, and that setting reaches the nested build even when the
script clears `CARGO_*` variables. Without a named profile, a person who sets
it to `release` moves the nested build's output away from where the script
looks for it.

The shared tasks and the workflow reject warnings with Cargo's own setting,
`CARGO_BUILD_WARNINGS=deny`, not `RUSTFLAGS`. Cargo keys every compiled unit
on `RUSTFLAGS`, so a check run with the compiler flag shares nothing with a
plain `cargo` command and compiles every dependency a second time. Cargo's
setting also rejects Cargo's own manifest warnings, such as an unused field
under `[workspace.package]`, which the compiler flag never saw.

### The wasm32 lint pass

The host clippy passes never compile code behind
`cfg(target_arch = "wasm32")`, so when `targets` includes `wasm32-wasip3`
(workflow) or `lint-wasm` runs (mise) clippy runs again for that target.
The pass has one shape everywhere:

- **Scope** is the whole workspace, or only the packages listed in
  `wasm-packages` / `WASM32_PACKAGES`. Use the include list when host-only
  crates (wasmtime, tokio, ...) share the workspace with guest components.
- **Targets** are `--lib --bins --examples` with `--all-features`, then
  `cargo hack clippy --each-feature --exclude-all-features` over cargo's
  default targets (lib + bins) for the members in scope that declare a
  feature. **Tests and benches are never built for wasm32**: integration
  tests and their dev-dependencies are host-only in most workspaces, and
  cargo-hack forwards `--lib`/`--examples` verbatim, which errors on packages
  without those targets.
- **Convention**: any bin or example in the wasm32 scope that is host-only
  must be cfg-gated to an empty `main` on wasm32, e.g.

  ```rust
  cfg_select! {
      not(target_arch = "wasm32") => {
          // host-only imports and `main`
      }
      _ => {
          fn main() {}
      }
  }
  ```

  Libraries in scope must build for wasm32 with every single feature and with
  all features at once. Integration tests may stay ungated, though workspaces
  that already gate them with `#![cfg(not(target_arch = "wasm32"))]` lose
  nothing.

A workspace with no wasm32 target shadows `lint-wasm` with a local no-op task:

```toml
[tasks.lint-wasm]
description = "Nothing to lint for wasm32-wasip3 in this workspace"
run = "true"
```

### Mirror: `ci.yaml` jobs and `mise/rust.toml` tasks

The workflow keeps explicit cargo steps and `mise/rust.toml` mirrors them by
hand. When you change one, change the other in the same PR.

| `ci.yaml` job | `mise/rust.toml` task | Command |
|---|---|---|
| Format | `fmt-check` | `cargo +nightly fmt --all --check` |
| Clippy (host steps) | `lint-host` | `cargo clippy --locked --workspace --all-targets --all-features`, `cargo hack clippy --locked -p <members with features> --each-feature --exclude-all-features` |
| Clippy (per-target step) | `lint-wasm` | `cargo clippy --locked <scope> --lib --bins --examples --all-features --target wasm32-wasip3`, `cargo hack clippy --locked -p <members in scope with features> --each-feature --exclude-all-features --target wasm32-wasip3` |
| Test (nextest step) | `test` | `cargo nextest run --locked --workspace --all-features --tests --no-tests=pass` |
| Test (doc step) | `test-docs` | `cargo test --doc --locked --all-features --workspace`, when the workspace has a library target |
| Test (examples step) | `examples` | `cargo build --locked --workspace --all-features --example <name>` for each binary example, skipped when there are none |
| Docs | `docs` | `cargo doc --no-deps --workspace --all-features --locked` with `RUSTDOCFLAGS=-Dwarnings` |
| Vet | `vet` | `cargo vet --locked` |
| Deny | `deny` | `cargo deny --workspace check` |

All clippy/test/doc/examples steps run with `CARGO_BUILD_WARNINGS=deny`
(workflow-global `env`; per-task `env` in mise), and the docs step also with
`RUSTDOCFLAGS=-Dwarnings`. The workflow also sets `CARGO_PROFILE_DEV_DEBUG=0`
and `CARGO_PROFILE_TEST_DEBUG=0` globally, so no job builds or caches
debugging information even before a consumer adopts the
[build settings](#build-settings), unless its manifest sets a per-package
`debug` key, which outranks them. Locally, the manifest decides.

`mise run ci` runs the tasks in the table order, with one difference from
the workflow: it leaves out `examples`, so a local run never writes the
example programs. Clippy already checks every example; only the full build
catches code-generation and link errors, and `mise run examples` runs it on
demand. It names each binary example under `--workspace`, so it reuses the
dependencies the test step built, and skips `cdylib` examples (WebAssembly
guests). `lint` runs `lint-host` then `lint-wasm`, and `test-docs` follows
`test` so the doc tests reuse its build, as the `Test` job does. The test
step selects `--tests`: every target with `test = true` (libraries, binaries
and integration tests by default), never examples, since no test runs one.

Tasks with no CI job (`audit`, `outdated`, `deps`, `fmt`, `vet-regen`, `cov`,
`publish`, `miri`, `clean`) are local helpers; `audit` and `outdated`
correspond to the scheduled `audit.yaml` workflow instead. `clean` removes
the checkout's build directory. A checkout's own build directory may be
deleted at any time. Keep it to that one checkout, as
[#46](https://github.com/augentic/toolkit/issues/46) requires, and nothing
here removes files another checkout uses.

The `cargo hack clippy --each-feature` passes lint single-feature
configurations, so both run over the members that declare a feature, read
from `cargo metadata`, and a workspace without one skips them. That each
member also builds on its own dependency declarations is `cargo publish`'s
check: `crates.yaml` at release time, `make publish` as a dry run before it.

## Supply chain

Every consumer imports one audit set from this repository, beside the
upstream ones:

```toml
[imports.augentic]
url = "https://raw.githubusercontent.com/augentic/toolkit/main/supply-chain/augentic/audits.toml"
```

[`supply-chain/augentic/sources.list`](supply-chain/augentic/sources.list)
names the `audits.toml` of every consumer and of this repository; the
scheduled `vet-aggregate.yaml` runs `cargo vet aggregate` over
it and opens a pull request with the result at
`supply-chain/augentic/audits.toml`, the pattern cargo-vet documents for
multiple repositories. An audit certified in one repository
(`cargo vet certify`, a wildcard audit) reaches every other through the
aggregate.

`[[trusted.*]]` publisher entries do not travel: cargo-vet imports audits and
wildcard audits, never another store's trust decisions, so each repository
keeps its own. This repository's
[`supply-chain/audits.toml`](supply-chain/audits.toml) carries the union of
the organisation's trusted publishers as the reference a repository copies an
entry from when it adds a dependency, and the aggregate shows them beside the
audits; renew expiring entries in each repository (`end` a year on) rather
than here.

## Required secrets

Some reusable workflows require secrets to be provisioned by the calling
repository.

### `release.yaml`

Creates a release branch from `main` and opens a "bump version" PR back into
`main`. The PR is opened using a GitHub App installation token so that branch
protection / required-status-checks fire on the PR.

| Secret | Required | Used for |
|---|---|---|
| `APP_ID` | yes | App ID of a GitHub App installed on the repository with `contents: write` and `pull_requests: write` permissions. Passed to `actions/create-github-app-token` as `client-id` (see below). |
| `APP_PRIVATE_KEY` | yes | PEM-encoded private key for the same GitHub App. |
| `CARGO_REGISTRY_TOKEN` | yes | Token used by `cargo update --workspace` when private-registry dependencies are present. |

These secrets are validated before any job runs: a calling repository that
inherits the workflow without `APP_ID` / `APP_PRIVATE_KEY` available fails
immediately with `Secret APP_ID is required, but not provided while calling.`

#### Why a GitHub App token

The "bump version" PR cannot be opened with the default `GITHUB_TOKEN`,
because PRs created by it do not trigger other workflows — so branch
protection and required status checks would never fire and the PR could not be
merged. The workflow instead mints a short-lived installation token from a
GitHub App (`actions/create-github-app-token`), which is treated as a real
actor and lets CI run on the PR. `vet-aggregate.yaml` in this repository opens
its pull request the same way.

#### Setting up the GitHub App

1. Create a GitHub App in the `augentic` org (Settings → Developer settings →
   GitHub Apps → New GitHub App).
2. Grant it the repository permissions **Contents: Read and write** and
   **Pull requests: Read and write**. No webhook is required.
3. Note the **App ID** and generate a **private key** (a `.pem` file).
4. **Install** the App on the org and grant it access to every repository that
   calls `release.yaml`, and to this one.
5. Provision the secrets. Prefer **organization** Actions secrets shared with
   the consuming repositories — the same pattern as `CARGO_REGISTRY_TOKEN` —
   so every release-capable repo inherits them:
   - `APP_ID` — the numeric App ID.
   - `APP_PRIVATE_KEY` — the full PEM key, including the `BEGIN`/`END` lines.

`actions/create-github-app-token` deprecated its `app-id` input in favour of
`client-id`. The workflow passes `APP_ID` as `client-id`: GitHub accepts either
the App ID or the Client ID as the JWT issuer, so the existing secret keeps
working and nothing needs to be re-provisioned. If you would rather store the
App's Client ID (`Iv1...`) in `APP_ID`, that works too.

#### Drafted release notes

Leave the `Unreleased` section of `RELEASES.md` empty on `main`. Describe
user-visible changes and migration steps in the PR summary. At the cut,
`release.yaml` writes the version from Cargo and replaces everything above
the archive (`---` followed by the `<!-- ARCHIVE_START -->` marker and
links). The version-bump PR leaves a fresh empty section and adds the
release branch to the archive. `patch.yaml` prepends a section without
rewriting previous notes.

The shared `draft-release-notes` action sends the PRs merged since the
previous tag to the Copilot CLI through
[`github/copilot-release-notes`](https://github.com/github/copilot-release-notes),
pinned by commit, under the shared style guide
[`.github/release-notes-instructions.md`](.github/release-notes-instructions.md):
entries under `Breaking`, `Added`, `Changed`, `Fixed`, `Removed`, or
`Security`. It skips version bumps and behaviour-free dependency bumps.
`### Needs Review` lists uncertain entries, merged PRs missing from both
the draft and the skip list, and first-parent commits without a PR number.
A repository's own `.github/release-notes-instructions.md` takes the
shared guide's place when it carries one.

Prerequisites:

- The organisation's Copilot plan allows the CLI under a workflow's token
  ("Allow use of Copilot CLI billed to the organization"). The requests are
  billed to the organisation; no personal token is involved.
- The caller's `permissions` carry `copilot-requests: write`. A reusable
  workflow cannot exceed its caller, so each repository's `release.yaml` and
  `patch.yaml` grant it beside `contents: write` and `pull-requests: write`
  for the release or `pull-requests: read` for the patch.

The `notes` job holds no secret and writes nothing: `contents: read`,
`pull-requests: read`, `copilot-requests: write`, a checkout without
credentials, and the CLI pinned by `npm install -g @github/copilot@<version>`
before the action runs (Dependabot proposes the action's commit bump; the CLI
pin is bumped by hand beside it). A draft is accepted when it carries at least
one entry and no `## ` heading or `---` rule, and reaches the `create` or
`patch` job as an artifact. When the job fails, the action's five-minute bound
is exceeded, or nothing is drafted (the first release has no previous tag; a
very large range may not finish), the run warns and the section is the list
GitHub generates. If that list is also empty, preparation stops.

Review the generated notes on the release branch. The version-bump PR
links to them. Check breaking changes, compatibility requirements and
fixes backported after the cut. Resolve and remove `### Needs Review`:
`publish.yaml` refuses to date and tag a file with that heading. It
publishes the reviewed notes without drafting them again.

### `publish.yaml`

No secrets beyond `GITHUB_TOKEN`. The workflow is safe to re-run after a
partial failure (for example when the downstream `crates.yaml` job is rate
limited): the `Release <version>` commit is only made when `RELEASES.md` still
says `Unreleased`, the `v<version>` tag is only pushed when it does not already
exist, and the GitHub release is skipped when one already exists for the tag.
The tag job checks out the head of the release branch rather than the
triggering commit so that a re-run sees the commit pushed by the earlier
attempt.

### `crates.yaml`

| Secret | Required | Used for |
|---|---|---|
| `CARGO_REGISTRY_TOKEN` | yes | Authenticates `cargo publish --workspace --locked`. |

Re-runnable: workspace members already on crates.io at the current version are
passed to `cargo publish` as `--exclude`, and when crates.io answers `429 Too
Many Requests` (new crates are admitted slowly, see
[crates.io rate limits](https://crates.io/docs/rate-limits)) the job sleeps
until the time crates.io names and retries, up to 12 attempts. Any other
publish failure fails the job immediately.

### `patch.yaml`

| Secret | Required | Used for |
|---|---|---|
| `CARGO_REGISTRY_TOKEN` | yes | Token used by `cargo update --workspace` when private-registry dependencies are present. |

### `wasm.yaml`

| Secret | Required | Used for |
|---|---|---|
| `AZURE_CLIENT_ID` | yes | OIDC federated identity for the Azure CLI. |
| `AZURE_TENANT_ID` | yes | Azure tenant for the federated identity. |
| `AZURE_SUBSCRIPTION_ID` | yes | Azure subscription containing the storage account and container app. |

### `prepare-self-release.yaml` and `self-release.yaml`

These workflows [release toolkit](#releasing-this-repository) itself.
Preparation uses the same `APP_ID` and `APP_PRIVATE_KEY` as `release.yaml`
to open the PR. Publication needs only `GITHUB_TOKEN`.

## Releasing this repository

Toolkit has no Cargo version or release branches. It uses the same
[drafting action](#drafted-release-notes), but reviews notes in a PR
because `main` requires review and signed commits.

1. Run **Prepare toolkit release** on `main` with a new `MAJOR.MINOR.PATCH`
   version. The workflow drafts the changes since the tag at the top of
   [RELEASES.md](RELEASES.md). The GitHub App opens a signed release PR
   that prepends the new section.
2. Review the notes, account for changes since preparation, resolve and
   remove `### Needs Review`, and squash-merge the PR.
3. Run **Release** on `main`. It reads `## X.Y.Z` from line 1, refuses
   empty or unresolved notes, tags `main` as `vX.Y.Z` and publishes only
   the reviewed section. The date lives on the GitHub release.

After a partial failure, **Release** reuses an existing tag without a
release. It refuses a version that is already published.

After tagging, each consumer bumps the `?ref=` and every `uses:` to the new
tag.

## Composite actions in reusable workflows

A reusable workflow must never reference this repository's composite actions
as `augentic/toolkit/.github/actions/<name>@main`: a consumer pinned to
`@v0.1.0` would still run the actions from `main`. `uses:` cannot take an
expression, so the tag cannot be substituted at release time either.

Instead, each job that needs a composite action checks out this repository at
the commit the reusable workflow itself is running from, using the `job`
context, and references the actions by local path:

```yaml
      - uses: actions/checkout@v7            # consumer repository

      - name: Check out shared actions
        uses: actions/checkout@v7
        with:
          repository: ${{ job.workflow_repository }}
          ref: ${{ job.workflow_sha }}
          path: .augentic
          persist-credentials: false
      - run: echo '/.augentic/' >> .git/info/exclude

      - uses: ./.augentic/.github/actions/git-identity
```

Local `uses:` paths must live inside the workspace, so the checkout lands in
`.augentic/` next to the consumer's code. The `.git/info/exclude` line hides
it from git without touching tracked files, so neither `git commit -am` nor
`peter-evans/create-pull-request` (which stages untracked files by default)
can carry it into a consumer branch. The composite actions run with the
workspace root as their working directory, so `cargo` and `git` still act on
the consumer repository.

`job.workflow_repository` / `job.workflow_sha` are newer than the `job`
context type bundled with the pinned actionlint, so
[.github/actionlint.yaml](.github/actionlint.yaml) ignores those two reports
per workflow; add an entry there when a new workflow adopts the pattern.
