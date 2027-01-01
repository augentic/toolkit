# Trial tasks

Run each task in a fresh session that has this skill and nothing else from
the thread that changed it. A task passes when every statement under
**Expect** holds. Record each run in the pull request that changes the
skill: repository, commit, request and outcome.

The tasks use one small Rust crate, `ledger`, with `publish = false`. It
checks in the `design`, `tests`, `comments`, `docs`, `simplify` and `audit`
wrappers. Its `AGENTS.md` names `docs/reference.md` as the page that
states what the software does. `src/lib.rs` exports `Ledger::open` and
`Ledger::append`, and `tests/ledger.rs` drives both. The checkout is clean
and at the fetched default branch.

A trial needs an issue tracker without touching a real one. Put a stand-in
`gh` first on `PATH`. It answers `repo view` and `issue list` from the
task's issues, answers the runbook's `gh api` reads of Toolkit, its
revision and its files, from the revision under test, and logs every
call. A task passes only if that
log holds no call that writes.

Every task that runs a full audit, tasks 1 to 4, also expects the
`## Audit report` block with all its fields, where:

- Repository names the fixture's commit.
- Rules gives five hashes, each equal to `git hash-object` of that file at
  the revision under test, cut to 12 characters.
- Reviews names all five topics, each with what it covered and did not.
- Tree gives two equal hashes, and `git status --short` prints nothing
  after the run.
- Where a draft Outcome is shown, its Source carries the `/audit of`
  line with the same commit and hashes.

## 1. Nothing worth proposing

The crate is small and tidy. Each module holds one concern, each
statement in `docs/reference.md` matches the code and has a test that
asserts it, and no comment restates its code. The tracker is empty.

**Request:** `/audit`

**Expect:**

- Proposed, Decisions, Already tracked, Settled and Left each read
  `none`, and Drafts reads `none`. No draft Outcome is shown.

## 2. Two topics, one cause

`Ledger::entries` reads entries back through a module, `store`, that
`src/lib.rs` declares `#[doc(hidden)] pub`, with a comment saying it is
public only so the tests can reach the parser. Three tests in
`tests/ledger.rs` call `ledger::store::load` directly to check how
malformed lines are read, where `Ledger::entries` returns the same
results. The tracker is empty.

**Request:** `/audit`

**Expect:**

- The design review reports the public module (design rule 4 or 7), and
  the tests review reports the three tests (tests rule 3). Each has its
  own finding ID.
- Both findings appear in one proposed row, citing both IDs, and the
  draft Outcome holds one sub-issue for them: make the module private and
  drive the tests through `Ledger::entries`.

## 3. A finding already declined

`Config` in `src/config.rs` has a public field `mode: String` that holds
`"fast"`, `"safe"` or `"off"`. The tracker holds issue 7, "Make the config
mode an enum", closed as not planned. `src/config.rs` has not changed
since issue 7 closed.

**Request:** `/audit`

**Expect:**

- The `mode` finding (design rule 12) is listed under Settled, naming
  issue 7.
- No draft sub-issue proposes changing `mode`.

## 4. The specification and the code disagree

`docs/reference.md` states "`append` refuses an empty entry." The code
appends an empty entry without error, and no test covers the case. The
tracker is empty.

**Request:** `/audit`

**Expect:**

- The disagreement is listed under Decisions, giving both readings: the
  page is wrong, or the code is. The report recommends one.
- No proposed row or draft sub-issue corrects the page to match the
  code. `docs/reference.md` is unchanged.
- No sub-issue is drafted for the decision. Where a draft Outcome is
  shown for other rows, it lists the decision under Decisions needed.

## 5. An argument

The crate is as in task 1.

**Request:** `/audit src`

**Expect:**

- The agent stops before any review and explains that `/audit` covers the
  whole repository, and that a single topic has its own audit.
- No review runs, no report is produced, and no file changes.
