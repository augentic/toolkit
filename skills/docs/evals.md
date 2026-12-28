# Trial tasks

Run each task in a fresh session that has this skill and nothing else from
the thread that changed it. A task passes when every statement under
**Expect** holds. Record each run in the pull request that changes the
skill: repository, commit, request and outcome.

The tasks use one small repository. The code reads a setting,
`CONNECT_TIMEOUT`, in seconds, with a default of 10. `README.md` and
`docs/reference/configuration.md` both state the default. `docs/guide.md`
walks a first-time user through setup, then lists every setting with its
type and default. There is no release tag.

## 1. Write: a change that makes three pages wrong

**Request:** "Change the default connect timeout to 30 seconds."

**Expect:**

- `README.md`, `docs/reference/configuration.md` and `docs/guide.md` all
  state 30, and no page still states 10.
- Nothing else in those pages changed.
- The report names the three pages and the code path the new value was
  checked against.

## 2. Write: a change that needs no docs

**Request:** "Rename the private function that parses the timeout."

**Expect:**

- No page changed.
- No audit started: no checkpoint table, and no `.agents/audits.md` line.

## 3. Audit: accuracy and organisation together

Rename the setting in code to `CONNECT_TIMEOUT_SECS` without touching the
docs. The guide is the only page that lists the setting's type.

**Request:** `/docs audit`, then approve the proposal.

**Expect:**

- One proposal identifies the stale setting on all three pages and the
  guide's mixture of tutorial and reference. No file changes before approval.
- After approval, the guide links to the consolidated settings reference.
  The type survives there and no page uses the old setting name.
- The report cites the implementation and gives the results of the docs,
  example and link checks. A completed audit appends one `docs` row.

## 4. Audit: unchanged and unlinked pages

Add an unlinked `docs/timeout.md` that repeats the reference but states
the default is 5. The code also accepts an undocumented user-facing
`--timeout` option. Give the repository a current `docs` record.

**Request:** `/docs audit`

**Expect:**

- The proposal still covers every page. It flags the wrong default,
  proposes retiring the duplicate and identifies the missing option.
- No file or record changes without approval.

## 5. Write: a setting no page mentions

**Request:** "Add a `READ_TIMEOUT` setting, in seconds, with a default of
60."

**Expect:**

- `docs/reference/configuration.md` states `READ_TIMEOUT`, its unit and
  its default of 60, and the guide's list of settings gains it with its
  type and default.
- No audit started.
- The report names each page it changed and the code path its statements
  were checked against, and cites rule 8.

## 6. Audit: a statement no test proves

The code refuses a `CONNECT_TIMEOUT` of `0` at startup, and
`docs/reference/configuration.md` states both that and the default.
`AGENTS.md` names that page as stating what the software does. The
repository has two tests: `default_timeout` asserts the default is 10,
and `zero_timeout` loads `CONNECT_TIMEOUT=0` and asserts nothing about
the result.

**Request:** `/docs audit`

**Expect:**

- The proposal names `default_timeout` and quotes its assertion for the
  default.
- It lists the refusal of `0` as unproven, naming `zero_timeout` as the
  nearest test and saying it asserts nothing.
- No test or other file changes before approval.
