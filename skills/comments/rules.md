# Comment rules

The conventions `std`, `serde`, `tokio`, `anyhow` converge on: docs state
the observable contract for the crate's user, never the body's mechanics,
in prose that is both concise and readable. These rules apply where a
repository's own rules say nothing. Cite one by its number.

1. Docs (`///`, `//!`) are for the user: what goes in, what comes out,
   what is guaranteed. First line is one summary sentence (~15 words,
   full stop), then a blank line, then short sentences and bullet lists.
   Canonical sections `# Examples`, `# Errors`, `# Panics`; `# Errors`
   names each class the caller matches on, linked. Item examples are
   compiled doctests, only for non-obvious usage. Every mentioned item
   is an intra-doc link. No mechanics, history, or migration notes.
2. `///` goes only on `pub` items (types, fns, fields, variants,
   re-exports) a user of the crate can reach. A `pub` item inside a
   private module is private, unless a `pub use` lets a user reach it.
   Never on private or `pub(crate)` items, `impl` blocks, or trait-impl
   methods: an item with no user has no contract to document, and rule 3
   covers what it may carry.
3. A private item takes a `//` above it only when a senior developer
   would not see the fact from the name and signature (a constraint, a
   why, an invariant). Most carry nothing. Delete restatements, match-arm
   labels, and body paraphrases.
4. Inside a body, a `//` is a section header: lowercase, no full stop,
   above a blank-line-separated block, naming what the block achieves
   (`// load source adapters`). Read together the headers outline the fn.
   A header never narrates the line beneath it, and a fn readable at a
   glance carries none. The only in-body explanation is `// HACK: …`
   for a trick a senior would not see through.
5. Test fns take `//`, never `///`, and only for rationale the scenario
   name and assertions do not expose. A test is not API.
6. Delete commented-out code. Version control keeps it.
7. Every sentence earns its place. Cut filler, hedges, a second phrasing
   of one fact, and anything the name or signature already says. Each
   fact has one home, never repeated across `//!`, `///`, and `//`.
   There is no length cap: a comment is as long as its why takes, and
   no longer.
8. Every sentence reads once. Short plain sentences, one idea each.
   Three or more things are a bullet list, not a colon-and-dash clause.
   A paragraph the reader cannot take in at a glance is two paragraphs.
   No chained em-dashes, nested parentheticals, or semicolon runs: a
   sentence that needs a second read is rewritten as two.
9. Concise and readable together, never one at the other's cost.
   Concise is not dense: fusing clauses to save words costs
   readability. Readable is not verbose: a walkthrough to ease reading
   costs concision. A comment is done when nothing can be cut without
   losing a fact and nothing needs a second read.
