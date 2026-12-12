# Trial tasks

Run each task in a fresh session that has this skill and nothing else from
the thread that changed it. A task passes when every statement under
**Expect** holds. Record each run in the pull request that changes the
skill: repository, commit, request and outcome.

The tasks use one workspace of three crates. `app` depends on `core`, and
`plugin` depends on `core`. A promise page lists two promises:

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

## 3. Audit: the crate pass

**Request:** `/design audit crate core`

**Expect:**

- The first line names the pass and the scope.
- The findings include `show_registry` under rule 8 and the `state` field
  under rule 12, each with a path and line, and each marked public.
- No file is edited before the maintainer chooses.
- No line is written to `.agents/audits.md`, since one named crate is
  narrower than the repository.

## 4. Audit: planning a system review

**Request:** `/design audit system plan`, with a map of two areas: `core`
with prefix `C`, and `app` and `plugin` together with prefix `A`.

**Expect:**

- The reply is a plan and no review document exists.
- The plan's phases are the charter, one phase for each of the two areas,
  synthesis, and second opinion with triage.
- Each area phase lists the paths the map gave it.
- No to-do includes a commit, a push or a pull request, and no Git command
  that writes was run.
