---
name: release-omnia
description: >-
  Release runbook for augentic/omnia, then augentic/omnia-backends: cut the
  release, write RELEASES.md notes, publish to crates.io, merge the bump PR.
  Use only when the user invokes /release-omnia.
disable-model-invocation: true
---

# release-omnia

Release `augentic/omnia`, then `augentic/omnia-backends`.

For each repo:
1. Cut — dispatch **Create Release** on `main` (`release-X.Y.Z` + `ci/next-*` bump PR).
2. On the release branch, write human-readable notes in `RELEASES.md` (match prior style).
3. Dispatch **Publish Release** from that branch; wait for CI + publish + crates.io.
4. Merge the `ci/next-*` bump PR.

Backends (before cutting): bump workspace omnia crate versions to the new SemVer, and point every `[patch.crates-io]` omnia entry at a git `tag = "vX.Y.Z"` (not a floating branch or path). Refresh the lockfile. Omnia crates.io success is required — do not ignore a failed crates job.
