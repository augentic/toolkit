# Simplifying Rust

What each lens in [SKILL.md](../SKILL.md) finds in Rust, the commands that
find it, and the changes that look equivalent and are not.

Read each manifest first. `rust-version` limits which standard-library
items the code may use. `publish = false`, or a crate with only binary
targets, has no user outside the workspace, so the workspace is the whole
search for a caller. A published library has users you cannot see.

## Finders

These are read-only and find candidates, not verdicts. Confirm each one
against the code. Pass the extra lints on the command line and leave the
repository's lint settings alone.

```sh
cargo clippy --workspace --all-targets --all-features -- \
  -W clippy::redundant_clone -W clippy::needless_pass_by_value \
  -W clippy::unnecessary_wraps -W clippy::unused_async \
  -W clippy::unused_self -W unreachable_pub

cargo tree --workspace --duplicates              # one crate in two versions
cargo machete                                    # unused dependencies, if installed
cargo +nightly udeps --workspace --all-targets   # the same, if installed
```

The review stays read-only, so there the evidence that nothing uses an
item is a search. The compiler confirms it when you apply the finding:
remove the item or narrow it to `pub(crate)`, then build every
configuration CI builds:

```sh
cargo check --workspace --all-targets --all-features
cargo check --workspace --all-targets --no-default-features
```

Narrowing `pub` to `pub(crate)` also lets the `dead_code` lint report what
nothing in the crate uses. Search for the name as text as well. The
compiler does not see a name built by a macro, a path inside an attribute string
such as `#[serde(with = "…")]`, a symbol called from outside Rust, or a
mention in docs, scripts and CI.

## What each lens finds

**Reuse**

- A `match` on an `Option` or `Result` that `?`, `let … else` or one
  combinator states directly.
- `contains_key` then `insert`, where the `entry` API does one lookup.
- A hand-named converter where `From` or `TryFrom` is the one obvious way.
- A manual `impl` that `#[derive]` would produce exactly.
- A dependency kept for what the standard library has within
  `rust-version`: `LazyLock` and `OnceLock`, or `async fn` in a trait
  that is never used as `dyn`.
- One helper in two crates. Move it to a crate both already depend on.
  A new crate for it is more to hold, not less.

**Structure**

- A trait with one implementor, no `dyn` use and no test double.
- A type parameter or associated type that is only ever one type, and a
  `Box<dyn Trait>` through which one type flows.
- A builder for a type with one call site or a few fields.
- A newtype, function or module that only forwards or re-exports.
- `Arc<Mutex<T>>` or `Rc<RefCell<T>>` around a value with one owner.
- An `Option` field that is always `Some` once built, a `bool` beside an
  `Option` that together make an enum, a field derivable from the others.
- Error variants never built, and error types converted through a chain
  that every caller treats alike.
- A `macro_rules!` with one or two uses that a function would express.
- An `async fn` that never awaits, a `Result` that is never `Err`, a
  `&self` never read. Each changes a signature, so it is internal only.
- Nesting that an early return, `?` or `let … else` flattens.

**Dead weight**

- Items under `#[allow(dead_code)]` or `#[allow(unused)]`.
- A `pub` item in a private module that nothing re-exports.
- A cargo feature that nothing enables, or that every user enables.
- Dependencies and dev-dependencies no target uses.

**Efficiency**

- `.clone()`, `.to_owned()` or `.to_string()` where a borrow serves, and
  an owned parameter that is only read.
- `collect()` into a `Vec` that is only iterated again.
- A `Regex`, a client or parsed static data rebuilt on every call.

**Depth**

- `#[allow(clippy::…)]` on code that could satisfy the lint.
- One value parsed from a string in several places. Parse it once at the
  boundary and pass the type.
- A `bool` parameter that selects between two behaviours, and a branch in
  shared code for one caller.

## Looks equivalent, is not

| Change | What it alters |
| --- | --- |
| Renaming or reordering fields or variants of a type that derives `Serialize`, `Deserialize` or another trait that reads names | The wire or stored format. |
| Removing a derive or trait impl from a public type, or adding a field that is not `Send`, `Sync` or `Unpin` | Public API, including auto traits that no signature shows. |
| A manual impl replaced by a derive | The derive bounds every type parameter, and its `Debug` text, equality or ordering may differ. |
| `unwrap`, `expect` or indexing swapped with `?` or `get` | A panic becomes an error, or an error a panic. |
| An error routed through a different `From` | The variant and message the caller sees. |
| Reordered fields or locals, or a guard's scope made shorter or longer | Drop order: when a lock is released and a destructor runs. |
| Awaits in sequence replaced by a join | The order of side effects, which error returns, and whether later work starts after a failure. |
| `HashMap` swapped with `BTreeMap`, or a `Vec` with a set | Iteration order, and so output. |
| `unwrap_or(f())` swapped with `unwrap_or_else(f)`, `&` with `&&`, or a loop that exits early with an iterator chain | Whether and when a side effect runs. |
| `as` swapped with `try_from`, or an integer width changed | Truncation, wrapping and overflow. |
| Code in or around `unsafe` restructured | The invariant its `// SAFETY:` comment states. With no comment, leave it. |
| `pub` narrowed in a published crate | Public API. |

## Prove the public surface

With the two hashes from the snapshots in [SKILL.md](../SKILL.md), list
the declarations the simplification changed:

```sh
git diff <before> <after> -- '*.rs' | grep -E '^[-+][^-+]' | grep -w pub
```

Account for each line it prints: a `pub(crate)` or `pub(super)` item, a
`pub` item no user of the crate can reach, a move that leaves an item's
path and signature as they were, or a change the maintainer approved by
name. Report the lines and how you accounted for each.

An empty result is not a pass. The search sees only a changed line that
holds the word `pub`. It misses a parameter on its own line of a wrapped
signature, a variant of a `pub enum`, a method of a `pub trait`, and a
removed derive or `impl`. So read every hunk of
`git diff <before> <after> -- '*.rs'` for the item that encloses it, and
account for each hunk inside a public item in the same way.

For a library crate, also run `cargo semver-checks`. It compares the
built API, so it sees what no declaration shows, such as a lost auto
trait. A pass exits 0. Its baseline is a commit, so what one run proves
depends on the scope:

- **Path or repo scope.** The base is the tree you started from, so one
  run on the final tree checks the simplification alone.
- **Change scope.** The base lacks the thread's own change, so the run
  reports that change's API differences as well. Run it before the first
  edit and keep the output, then again on the final tree. The second run
  reports what the first did and nothing more.

```sh
cargo semver-checks --baseline-rev <base>
```

If it is not installed, or it skipped a crate in the scope, say in the
report that the crate's built API was not compared.
