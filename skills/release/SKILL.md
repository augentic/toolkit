---
name: release
description: >-
  Release an Augentic repository pair: Emery and Emery Adapters, or Omnia
  and Omnia Backends. Cut releases, edit release notes, verify publication, and
  merge the version bump PRs. Use only when the maintainer invokes /release.
disable-model-invocation: true
---

# Release an Augentic repository pair

Use `/release emery` or `/release omnia`. If the target is missing or unclear,
ask which pair to release before taking any release action.

| Target | Release first | Release second |
|---|---|---|
| `emery` | `augentic/emery` | `augentic/emery-adapters` |
| `omnia` | `augentic/omnia` | `augentic/omnia-backends` |

Follow the release instructions in each target repository. The Emery sequence
below covers a host-only release; see `docs/release.md` in `augentic/emery` for
WIT-breaking or adapter-only releases.

## Release sequence

Complete the first release before cutting the second. Use these steps for each
repository:

1. **Prepare.** Before cutting the second release, bump its workspace
   dependencies on the first repository's crates to the new SemVer. Point
   every corresponding `[patch.crates-io]` entry at `tag = "vX.Y.Z"`, not a
   floating branch or local path, and refresh the lockfile.
2. **Cut.** Dispatch **Create Release** on `main`. Verify it creates the
   `release-X.Y.Z` branch and opens the `ci/next-*` version bump PR.
3. **Write notes.** On the release branch, edit `RELEASES.md` to match the
   existing style. Include a compatibility row for the Emery pair.
4. **Publish and verify.** Dispatch **Publish Release** from the release branch.
   Wait for CI and verify the GitHub Release and the target-specific outputs
   below. Stop if a required check or publication fails.
5. **Merge the bump.** Merge the `ci/next-*` bump PR after verifying publication.

### Publication checks

- **Emery:** The crates.io job in `augentic/emery` may fail as expected; that
  failure alone is not a blocker. After **Publish Release**, manually
  `wkg publish` `emery:engine@<version>`. Publish `emery:adapter@<version>` only
  if that WIT package's version changed. For `augentic/emery-adapters`, verify
  the GHCR publication.
- **Omnia:** Verify crates.io publication for both repositories. A failed
  crates.io job blocks the release.
