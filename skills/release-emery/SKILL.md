---
name: release-emery
description: >-
  Release runbook for augentic/emery, then augentic/emery-adapters: cut the
  release, write RELEASES.md notes, publish, merge the bump PR, wkg publish
  the WIT packages. Use only when the user invokes /release-emery.
disable-model-invocation: true
---

# release-emery

Release `augentic/emery`, then `augentic/emery-adapters` (host-only shape). See `docs/release.md` for WIT-breaking / adapter-only variants.

For each repo:
1. Cut — dispatch **Create Release** on `main` (`release-X.Y.Z` + `ci/next-*` bump PR).
2. On the release branch, write human-readable notes in `RELEASES.md` (match prior style; include a compatibility row).
3. Dispatch **Publish Release** from that branch; wait for CI + GitHub Release (and GHCR for adapters).
4. Merge the `ci/next-*` bump PR.

Emery: the crates.io job may fail — expected; ignore it. After Publish Release, manually `wkg publish` `emery:engine@<version>` (and `emery:adapter@…` only when the WIT package version moved).

Adapters (before cutting): bump workspace emery crate versions to the new SemVer, and point every `[patch.crates-io]` emery entry at a git `tag = "vX.Y.Z"` (not a floating branch or path). Refresh the lockfile.
