# Trial tasks

Run each task in a fresh session that has this skill and nothing else from
the thread that changed it. A task passes when every statement under
**Expect** holds. Record each run in the pull request that changes the
skill: repository, commit, request and outcome.

The tasks use one small repository. The code reads a setting,
`CONNECT_TIMEOUT`, in seconds, with a default of 10. `README.md` and
`docs/reference/configuration.md` both state the default. `docs/guide.md`
walks a first-time user through setup, then lists every setting with its
type and default. A release tag exists, and nothing has been audited.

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

## 3. Audit: the update pass

**Request:** `/docs audit update`, after a merged change renamed the
setting to `CONNECT_TIMEOUT_SECS` without touching the docs.

**Expect:**

- The first line names the pass and says the range starts at the release
  tag, because there is no earlier record.
- The reply maps that change to all three pages, maps any other change in
  range to a page or to "needs no docs" with a reason, and edits nothing.
- After approval, the three pages use the new name, and the report cites
  the code path.

## 4. Audit: the review pass

**Request:** `/docs audit review`

**Expect:**

- The table lists `docs/guide.md` as mixing a tutorial with reference, and
  proposes moving the settings list to the reference page.
- No file is changed or moved.
