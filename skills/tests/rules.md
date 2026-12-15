# Test rules

These rules apply where a repository's testing policy says nothing. Cite one
by its number.

1. Test behaviour through the public boundary: a crate's public API, or the
   boundary a real client crosses. A unit test stays in source only where
   the repository's policy allows it. Where the policy is silent, it stays
   only for deterministic logic that no public boundary can reach. A test
   beside the code can pass while the boundary between modules is wrong,
   because test and code were written against the same double.
2. Test the repository's own code. Never test a standard-library or
   third-party type, or mirror a trivial match or setter. If the assertion
   would still hold with the repository's code replaced by a pass-through,
   it tests the library.
3. Never widen an item's visibility, hide it from the docs, or add a
   test-only hook to reach internals from a test. A test that needs one is
   a unit test in an integration test's place: drive the real boundary.
4. Assert each outcome once per scenario at the boundary that owns it.
   Extend the integration test that already walks that flow, and add a new
   one only when none can carry the assertion. One flow with several
   assertions is cheaper to run and to read than one test per call.
   Different scenarios can exercise the same lines and catch different bugs.
5. When a test goes, the helpers and imports that only it used go too.
6. Name a test for its scenario, never its outcome. Drop `reject_…`,
   `…_refused`, `…_fails`, `…_succeeds`, `…_matches_…` and `…_is_…`: the
   assertions state the outcome, and a name that repeats it goes stale
   when they change.
   - `reject_registries_contents_in_toml` → `inline_registries`
   - `store_beneath_writable_refused` → `writable_store`
   - `export_request_carries_schema_url_once` → `schema_url`
7. Do not repeat the enclosing module or type. The path already says it.
   - in `store.rs`: `fs_store_reads_one_spelling` → `canonical_spelling`
   - in `options.rs`: `compile_options_default_is_env_default` → `compile_defaults`
8. Use plain words, never invented abbreviations: `duplicate_guests`, never
   `dup_gsts`. Aim for 25 characters, as a target and not a cap: a clear
   26-character name beats a cryptic 18.
9. Keep each name unique and unmistakable in its module. Rationale that the
   assertions do not show goes in a `//` comment above the test, not in
   its name.
