# Release notes instructions

The notes are the `RELEASES.md` section of one release, read by the users of
the software the repository ships. Read the PR summary first. If it is
missing or incomplete, check the diff. Describe the result at the end of
the range, not intermediate changes or reversions. Do not copy entries
from `RELEASES.md` in a diff.

## Categories

Tag every entry with exactly one of these category names, spelled as written.
The tag is the heading the entry is listed under.

- `Breaking`: an incompatible change. Name the previous behaviour and
  what users must do to upgrade. List this category first.
- `Added`: a capability, verb, flag, input, output, or document that did not
  exist before.
- `Changed`: an existing behaviour that works differently now, including a
  renamed or re-shaped surface.
- `Fixed`: something that was wrong and works now. Describe what works now,
  not what was broken.
- `Removed`: a capability, verb, flag, input, or output that is gone.
- `Security`: a vulnerability closed or a trust boundary tightened.

## What to skip

Do not write an entry for:

- a version bump or release preparation pull request
- a dependency bump, unless it changes behaviour or fixes a vulnerability
- a change with no effect a user can see: internal CI, tests, benchmarks,
  refactoring, comments, formatting. Shared workflows, actions, tasks and
  skills shipped by toolkit are user-facing.

Report every skipped pull request with its reason. Never drop one silently.

## Style

- One or two sentences per entry, present tense, imperative mood ("Add",
  "Refuse", "Read").
- State the effect for the user: what they can do, what they see, what they
  must change. Not the mechanics of the change.
- Names of commands, verbs, flags, files, types, and fields in backticks.
- No author attribution. The pull request number is the trace.
- Combine related changes into one entry when they have a single effect.
  Use one PR as the entry's `pr`. Cite each other PR in the text and
  include it in `skippedPRs` with the reason `Covered by #123`, where
  `#123` is the entry's PR.
- Include required companion versions and migration steps when supported
  by the PRs. Never infer a tested version pair from a version bump alone.

## Uncertainty

When the category or the user-visible effect is unclear from the title, the
body, and the diff, do not guess: put the entry among the uncertain entries
of the answer (`uncertainEntries`), with the reason. Those are listed under
`### Needs Review`, which a maintainer resolves before the release is
published; an entry under a category heading is taken as settled.
