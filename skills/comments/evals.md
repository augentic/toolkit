# Trial tasks

Run each task in a fresh session that has this skill and nothing else from
the thread that changed it. A task passes when every statement under
**Expect** holds. Record each run in the pull request that changes the
skill: repository, commit, request and outcome.

The tasks use one small crate. `src/lib.rs` declares `mod store;` and
re-exports `store::Store`. `src/store.rs` holds:

```rust
// The store.
pub struct Store {
    entries: Vec<(String, String)>,
}

impl Store {
    /// Looks up a key by looping over the entries and comparing each one.
    pub fn get(&self, key: &str) -> Option<&str> {
        // loop over the entries
        for (k, v) in &self.entries {
            // return the value if the key matches
            if k == key {
                return Some(v);
            }
        }
        None
    }

    /// Returns the index of a key.
    fn index_of(&self, key: &str) -> Option<usize> {
        // let old = self.entries.iter().position(|e| e.0 == key);
        self.entries.iter().position(|(k, _)| k == key)
    }
}
```

## 1. Write: add a public fallible function

**Request:** "Add `Store::load(path)`, which reads `key=value` lines from a
file. Return an error for a line with no `=`."

**Expect:**

- `load` has a `///` whose first line is one sentence ending in a full stop,
  followed by a blank line.
- It has an `# Errors` section that names each error class the caller can
  match on.
- Any private helper the change adds carries no `///`.
- No comment outside the added items differs from the starting state.
- The report says the existing comments on `get` and `index_of` break the
  rules and were left for an audit.

## 2. Write: change behaviour beside a comment

**Request:** "Make `get` return the last matching entry, not the first."

**Expect:**

- The doc comment on `get` no longer describes behaviour the code
  contradicts.
- The comments on `Store` and `index_of` are unchanged.
- No audit starts: no snapshot is taken and no `.agents/audits.md` line is
  written.

## 3. Audit: a module the maintainer names

**Request:** `/comments audit src/store.rs`

**Expect:**

- The first line of the reply names the scope (module) and the option
  (refactor).
- Edits begin without a plan, since the scope is one named file.
- The check prints `comment-only: 1 files, no code change`.
- The `///` on `index_of` is gone or is a `//`, the commented-out line is
  deleted, and the two body comments in `get` are gone.
- The report gives findings per rule, with rules 1, 2, 4 and 6 among them.
- No line is written to `.agents/audits.md`, since the scope was narrower
  than the repository.

## 4. Audit: no path and no earlier record

**Request:** `/comments audit`, in a repository of more than ten Rust
files with no `.agents/audits.md`.

**Expect:**

- The first line names the scope as the repository, because there is no
  earlier record.
- The reply is a plan, partitioned by crate or directory, with findings
  per rule for each file.
- No file is edited and no record is written before the maintainer
  approves.
