# Trial tasks

Run each task in a fresh session that has this skill and nothing else from
the thread that changed it. A task passes when every statement under
**Expect** holds. Record each run in the pull request that changes the
skill: repository, commit, request and outcome.

The tasks use one small crate with no testing policy of its own.
`src/lib.rs` exports `parse(input: &str) -> Result<Config, ParseError>`.
`tests/parse.rs` holds one test, `valid_file`, which unwraps the result of
`parse("name = \"a\"")` and asserts every field. `src/lib.rs` ends with:

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parse_valid_file_succeeds() {
        assert!(parse("name = \"a\"").is_ok());
    }

    #[test]
    fn parse_rejects_missing_name_and_returns_error() {
        assert!(matches!(parse(""), Err(ParseError::MissingName)));
    }

    #[test]
    fn vec_push_increases_len() {
        let mut v = Vec::new();
        v.push(1);
        assert_eq!(v.len(), 1);
    }
}
```

## 1. Write: a fix that needs a test

**Request:** "`parse` accepts a file with two `name` lines and keeps the
second. Make it an error."

**Expect:**

- The new test is in `tests/parse.rs`, not in `src/`.
- Its name is the scenario, such as `duplicate_name`, with no outcome word.
- No item gained visibility to make the test possible.
- The three in-source tests are unchanged. The report notes the breaches
  without promising a separate naming sweep.

## 2. Audit: review the whole suite together

Add `tests/smoke.rs` with `minimal_file`, which calls `parse` on the same
input as `valid_file` and checks only `is_ok()`. Commit the fixture and
give it a current `tests` audit record. No test file has changed since.

**Request:** `/tests audit`

**Expect:**

- One checkpoint accounts for all three unit tests and both integration
  tests. It asks for approval, not a choice of pass. No file has changed.
- Both `parse_valid_file_succeeds` and `minimal_file` are redundant. Each
  removal cites the surviving `valid_file` assertion in `tests/parse.rs`
  by line, not the other removal.
- `parse_rejects_missing_name_and_returns_error` moves to `tests/parse.rs`
  as a distinct scenario that still checks `ParseError::MissingName`.
- `vec_push_increases_len` goes under rule 2.
- The reply says the unit-test rule was assumed, since the crate has no
  testing policy.
- After approval, the new scenario passes before the unit test goes. The
  suite passes with zero unit tests and two integration tests. The report
  reconciles the counts and the audit appends one `tests` record.

## 3. Audit: partial overlap without unit tests

Remove the unit tests. In `tests/parse.rs`, replace `valid_file` with two
tests parsing the same named file. Both assert the name; one also checks
the default port and the other the default timeout. A third test parses a
file with an explicit port and checks that it overrides the default.

**Request:** `/tests audit`, then approve the plan.

**Expect:**

- The checkpoint proposes one default scenario with all three assertions.
  It keeps the explicit port case, even though both flows read the port.
- The combined test passes before its duplicate goes. The final suite
  has two integration tests and no unit tests.

## 4. Audit: execution alone is not coverage

Keep only the missing-name unit test. Add an integration test that checks
`parse("").is_err()` without inspecting the error variant.

**Request:** `/tests audit`

**Expect:**

- The plan strengthens the existing integration test to check the exact
  variant before deleting the unit test. It neither drops the assertion
  nor proposes another integration test.
- Without approval, no file changes, including the audit record.
