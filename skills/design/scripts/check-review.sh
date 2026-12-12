#!/usr/bin/env bash
# Checks a design review document for the slips a reader misses.
#
# Written for bash 3.2 and POSIX awk, without process substitution, so it
# runs on macOS, on a CI runner and inside an agent's sandbox.
set -euo pipefail

# Printed from a here-document, not read from $0, so the script also works
# when piped into `bash -s`.
usage() {
  cat >&2 <<'EOF'
check-review.sh <review.md>
    Fail when a table row and its header differ in width, when a finding ID
    has two severities or two efforts, when the summary's "Findings:" line
    is missing or disagrees with the findings log under Appendix B, or when
    a Mermaid label starts with a number and a full stop.
    Prints "review ok" and exits 0 on a pass. Exits 1 on a failure.
check-review.sh --self-test
    Prove each rule rejects a bad sample.
EOF
  exit 2
}

check() { # file
  awk '
    function fail(rule, detail) {
      printf "FAIL line %d: [%s] %s\n", NR, rule, detail
      failed = 1
    }
    # Splits a table row into trimmed cells and returns how many it has.
    function cells(line, out,    n, i) {
      gsub(/\\\|/, "\001", line)
      sub(/^[ \t]*\|/, "", line)
      sub(/\|[ \t]*$/, "", line)
      n = split(line, out, "|")
      for (i = 1; i <= n; i++) gsub(/^[ \t]+|[ \t]+$/, "", out[i])
      return n
    }
    /^[ \t]*```/ {
      if (!fence) { fence = 1; mermaid = ($0 ~ /mermaid/) }
      else { fence = 0; mermaid = 0 }
      row = 0
      next
    }
    fence {
      if (mermaid && $0 ~ /[[({>|]"?[0-9]+\. /) {
        fail("diagram", "a label starts with a number and a full stop, which Mermaid reads as a list")
      }
      next
    }
    /^#+ / {
      level = index($0, " ") - 1
      if ($0 ~ /Appendix B/) { in_log = 1; log_level = level }
      else if (in_log && level <= log_level) in_log = 0
      row = 0
      next
    }
    /^Findings:/ {
      have_summary = 1
      for (p = 0; p <= 3; p++) {
        claimed[p] = 0
        if (match($0, "P" p " [0-9]+")) claimed[p] = substr($0, RSTART + 3, RLENGTH - 3) + 0
      }
      row = 0
      next
    }
    /^[ \t]*\|/ {
      row++
      n = cells($0, cell)
      if (row == 1) {
        tables++
        width = n
        id_col = 0; severity_col = 0; effort_col = 0
        for (i = 1; i <= n; i++) {
          if (cell[i] == "ID") id_col = i
          if (cell[i] == "Severity") severity_col = i
          if (cell[i] == "Effort") effort_col = i
        }
        next
      }
      if (row == 2) next # the separator row
      if (n != width) {
        fail("table", "row has " n " cells, its header has " width)
        next
      }
      if (!id_col) next
      id = cell[id_col]
      if (severity_col) {
        value = cell[severity_col]
        if ((id in severity) && severity[id] != value) {
          fail("severity", id " is " value " here and " severity[id] " earlier")
        } else {
          severity[id] = value
        }
        if (in_log && !(id in logged)) { logged[id] = 1; count[value]++; findings++ }
      }
      if (effort_col) {
        value = cell[effort_col]
        if ((id in effort) && effort[id] != value) {
          fail("effort", id " is " value " here and " effort[id] " earlier")
        } else {
          effort[id] = value
        }
      }
      next
    }
    { row = 0 }
    END {
      if (!have_summary) {
        print "FAIL: [counts] no line starting \"Findings:\""
        failed = 1
      } else {
        for (p = 0; p <= 3; p++) {
          logged_count = count["P" p] + 0
          if (claimed[p] != logged_count) {
            printf "FAIL: [counts] the summary says P%d %d, the findings log has %d\n", p, claimed[p], logged_count
            failed = 1
          }
        }
      }
      if (failed) exit 1
      printf "review ok: %d tables, %d findings in the log\n", tables, findings
    }' "$1"
}

# Writes a small review that passes every rule.
sample() { # file
  cat > "$1" <<'EOF'
# Design review

## 1. Executive summary

Findings: P0 1, P1 1, P2 0, P3 0

## 2. Layer diagram

```mermaid
graph TD
  A["Core: R-1"] --> B["Hosts: W-1"]
```

## 3. Consolidation

| ID | Area | Severity | Effort |
| --- | --- | --- | --- |
| R-1 | Runtime | P0 | M |
| W-1 | Hosts | P1 | S |

## Appendix B: findings log

### Runtime

| ID | Area | Severity | Type | Location | Observation | Recommendation | Effort |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R-1 | Runtime | P0 | boundary | a.rs:1 | reads `a \| b` | split it | M |

### Hosts

| ID | Area | Severity | Type | Location | Observation | Recommendation | Effort |
| --- | --- | --- | --- | --- | --- | --- | --- |
| W-1 | Hosts | P1 | design | b.rs:2 | leaks a type | hide it | S |

## Appendix C: notes

| ID | Severity | Note |
| --- | --- | --- |
| R-1 | P0 | breaks promise 3 |
EOF
}

# Requires the checker to fail a broken sample and name the rule.
expect() { # rule what
  local output
  if output=$(check "$doc" 2>&1); then
    echo "MISSED [$1] $2: the sample passed"
    missed=1
  elif printf '%s\n' "$output" | grep -q -F "[$1]"; then
    echo "caught [$1] $2"
  else
    echo "MISSED [$1] $2: failed for another reason"
    printf '%s\n' "$output"
    missed=1
  fi
}

# Starts a case from a fresh passing sample, then applies one sed edit.
broken() { # expression
  sample "$doc"
  sed "$1" "$doc" > "$doc.new"
  mv "$doc.new" "$doc"
}

self_test() {
  # Not local: the exit trap reads it after this function has returned.
  work=$(mktemp -d "${TMPDIR:-/tmp}/check-review.XXXXXX")
  trap 'rm -rf "$work"' EXIT
  doc="$work/review.md"
  missed=0

  sample "$doc"
  if check "$doc" > /dev/null 2>&1; then
    echo "passed the good sample"
  else
    echo "MISSED: the good sample fails"
    check "$doc" || true
    missed=1
  fi

  broken 's/^| W-1 | Hosts | P1 | S |$/| W-1 | Hosts | P1 |/'
  expect table "a row narrower than its header"
  broken 's/^| R-1 | Runtime | P0 | M |$/| R-1 | Runtime | P1 | M |/'
  expect severity "a finding with two severities"
  broken 's/^| R-1 | Runtime | P0 | M |$/| R-1 | Runtime | P0 | L |/'
  expect effort "a finding with two efforts"
  broken 's/^Findings: P0 1,/Findings: P0 2,/'
  expect counts "a summary that disagrees with the findings log"
  broken '/^Findings:/d'
  expect counts "a summary with no Findings line"
  broken 's/"Core: R-1"/"1. Core: R-1"/'
  expect diagram "a label that starts with a number and a full stop"

  if [ "$missed" -ne 0 ]; then
    echo "self-test failed"
    return 1
  fi
  echo "self-test passed"
}

case "${1:-}" in
  --self-test)
    self_test
    ;;
  "" | -*)
    usage
    ;;
  *)
    [ -f "$1" ] || { echo "no such file: $1" >&2; exit 2; }
    check "$1"
    ;;
esac
