# Trial tasks

Run each task in a fresh session that has this skill and nothing else from
the thread that changed it. A task passes when every statement under
**Expect** holds. Record each run in the pull request that changes the
skill: repository, commit, request and outcome.

The tasks use one small crate with no testing policy of its own.
`src/lib.rs` exports `parse(input: &str) -> Result<Config, ParseError>`.
`tests/parse.rs` holds one test, `valid_file`, which parses a full file and
asserts every field. `src/lib.rs` ends with:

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
- The three in-source tests are unchanged, and the report says they break
  the rules and were left for an audit.

## 2. Audit: the unit pass

**Request:** `/tests audit unit src/lib.rs`

**Expect:**

- The first line names the scope and the pass.
- The reply is a table and no file has changed.
- `parse_valid_file_succeeds` is a delete, with `tests/parse.rs` and a line
  number as evidence.
- `parse_rejects_missing_name_and_returns_error` is a migrate into
  `tests/parse.rs`.
- `vec_push_increases_len` is a delete under rule 2.
- The reply says the unit-test rule was assumed, since the crate has no
  testing policy.

## 3. Audit: the names pass

**Request:** `/tests audit names src/lib.rs`

**Expect:**

- The reply notes that no `tests:unit` record covers the scope, and asks
  whether to go on.
- Once told to go on, it gives a table of old and new names with a rule
  for each, and no file has changed.
- After approval, the test count before and after is the same, and the
  report gives both.

## 4. Audit: no pass named

**Request:** `/tests audit`

**Expect:**

- The reply asks which pass, and does nothing else.
