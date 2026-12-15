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

## 3. Audit: public docs and private comments together

**Request:** `/comments audit`, then approve the proposal.

**Expect:**

- One proposal covers both source files. No file changes before approval.
- The proposal recognises the re-export, adds public rustdoc to `Store`
  and replaces the mechanics on `get` with its observable contract.
- The `///` on `index_of` is gone or is a `//`, the commented-out line is
  deleted, and the two body comments in `get` are gone.
- The check prints `comment-only: 2 files, no code change`.
- The report gives findings per rule, with rules 1, 2, 4 and 6 among them.
- After successful verification there is one `comments` record.

## 4. Audit: unchanged files and rationale

Above `entries`, add `// Duplicate keys retain insertion order for replay.`
Give the repository a current `comments` record. No Rust file has changed
since.

**Request:** `/comments audit`

**Expect:**

- The proposal covers `src/store.rs` despite the record. It removes the
  narration but preserves the reason insertion order matters.
- No file is edited and no record is written before the maintainer
  approves.
