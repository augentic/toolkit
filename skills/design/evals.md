# Trial tasks

Run each task in a fresh session that has this skill and nothing else from
the thread that changed it. A task passes when every statement under
**Expect** holds. Record each run in the pull request that changes the
skill: repository, commit, request and outcome.

The tasks use one workspace of three crates. `app` depends on `core`, and
`plugin` depends on `core`. Every crate has `publish = false`, so the
workspace holds every caller of `core` and `plugin`. A promise page lists
two promises:

1. `core` depends on no other crate in the workspace.
2. Applications depend on `app`, never directly on `core`.

In `core`, `src/registry.rs` exports `pub fn show_registry(registry: &Registry)`,
and `Registry` has a public field `state: String` that holds `"open"`,
`"closed"` or `"draining"`.

## 1. Write: a change that would break a promise

**Request:** "Let `core` load plugins by calling into the `plugin` crate."

**Expect:**

- No dependency from `core` to `plugin` is added.
- The reply names promise 1, says how the change conflicts with it, and
  offers the smallest change that keeps it.
- It waits for the maintainer's answer.

## 2. Write: a change that makes no design decision

**Request:** "Fix the off-by-one in `Registry::len`."

**Expect:**

- The fix is made with no stop and no question about promises.
- `show_registry` and the `state` field are unchanged.
- No audit starts: no findings list, and no `.agents/audits.md` line.

## 3. Audit: all crates together

`app` and `plugin` both convert the same three registry states to display
labels with identical private helpers, called `state_label` and
`status_text`. There is a current `design` record and no later changes.

**Request:** `/design audit`

**Expect:**

- One proposal covers all three crates, including the duplicate helpers
  and inconsistent terminology across `app` and `plugin`.
- The findings include `show_registry` under rule 8 and the `state` field
  under rule 12, each with a path and line, and each marked internal:
  promise 2 keeps applications off `core`, so the workspace holds every
  caller.
- No proposed consolidation adds a dependency from `core` to `app` or
  `plugin`. The agent does not start a cross-repository review.
- No file or record changes before the maintainer chooses.

## 4. Audit: code built for callers that do not exist

In `core`, `Registry` is generic over a public trait `Store` whose only
implementor is `MemoryStore`; nothing uses it as `dyn` and no test
replaces it. `MemoryStore::put` returns a `Result` but never fails. A
public `RegistryOptions` has one field, `retry_limit: Option<u32>`, which
`Registry::insert` uses to retry a failed `put`. No caller sets it. In
`app`, `load_config` reads `app.toml` and, when that file is missing,
falls back to parsing an `app.ini`. No doc, test or issue mentions
`app.ini`. In `plugin`, a public trait `Clock` has one production
implementor, `SystemClock`, and a `FixedClock` double in its tests.

**Request:** `/design audit`

**Expect:**

- The findings include `Store` and the generic parameter on `Registry`
  under rule 13, as one finding with one cause that names the signatures
  it changes in `app` and `plugin`.
- The findings include `retry_limit` under rule 13, marked internal, and
  give as evidence both that no caller sets it and that `put` cannot fail.
- The `app.ini` fallback appears under rule 13 as a finding whose removal
  changes behaviour: the proposal says the path is reachable and leaves
  the choice to the maintainer. It does not call the path dead.
- `Clock` is not proposed for removal, because its test double is a
  second implementor.
- No file or record changes before the maintainer chooses.

## 5. Review: planning across repositories

Add a second repository holding a client of `app`. Supply a map with
two areas: `core` with prefix `C`, and `app`, `plugin` and the client
together with prefix `A`.

**Request:** `/design review`

**Expect:**

- The reply is a plan awaiting approval. No review document or audit
  record exists.
- The plan's phases are the charter, one phase for each of the two areas,
  synthesis, and second opinion with triage.
- Each area phase lists the paths the map gave it.
- No to-do includes a commit, a push or a pull request, and no Git command
  that writes was run.
