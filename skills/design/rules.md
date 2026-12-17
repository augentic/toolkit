# Design rules

A repository's design is first of all its own promises: the pages that say
what depends on what, what is public, and what must always hold. Those come
first. The rules below hold in any repository. Cite one by its number.

## Across modules, crates and repositories

1. A change that would break a written promise stops and asks. It never
   edits the promise to fit the change. A promise the code quietly stops
   keeping is how a security hole or a broken release begins.
2. A change to a promise that the maintainer approves updates the page
   that states it, in the same change.
3. A new dependency between modules or crates follows the direction the
   repository documents. Where none is documented, say which way the new
   dependency points, and why.
4. Public API grows only where the task asks for it, and no internal type
   appears in a public signature or its docs. Every public item is a
   promise someone has to keep.
5. Every step leaves the main branch releasable. A redesign arrives as a
   run of small changes, never as a rewrite.

## Inside a crate

6. A module holds one concern. Protocol, transport and domain logic sit
   apart, and a layer that only forwards is removed.
7. Visibility is the narrowest that works: private, then crate-wide, then
   public.
8. The path carries the context: `registry::show`, not `show_registry`. A
   private name does not repeat its module or type.
9. One word for one concept, across the crate and the crates beside it.
   Plain words, never invented abbreviations.
10. A caller needs the smallest surface that does the job: sensible
    defaults, one obvious way to construct a value, and errors it can
    match on.
11. Behaviour lives on the type it belongs to. Prefer a method to a free
    function that takes the type first, and a standard conversion trait to
    a hand-named converter.
12. State is typed. Use an enum, not a string with three legal values, and
    give an error the context its caller needs to act. Clone only where
    ownership requires it.
13. Build for the callers and cases that exist. An option, parameter,
    branch, trait or extension point that no current caller or agreed
    requirement needs is not built. It costs reading and upkeep now, and
    the future it guesses at rarely arrives in the shape it guessed.
