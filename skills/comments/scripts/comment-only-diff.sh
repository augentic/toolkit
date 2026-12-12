#!/usr/bin/env bash
# Guards a comment-only change to Rust sources.
#
# A snapshot must outlive the command that takes it, and some agent terminals
# delete $TMPDIR after every command. Inside a Git repository a snapshot
# therefore goes under the repository's Git directory, which Git never
# tracks. Elsewhere it goes under $TMPDIR.
set -euo pipefail

# Printed from a here-document, not read from $0, so the script also works
# when piped into `bash -s`.
usage() {
  cat >&2 <<'EOF'
comment-only-diff.sh snapshot <path>...
    Copy the .rs files under each path into a new snapshot directory, record
    the directory it was run from, and print the snapshot's path.
comment-only-diff.sh check <snapshot>
    Return to the directory the snapshot was taken from and compare every
    snapshotted file with its current counterpart, line comments and blank
    lines stripped. Exit 1 on a difference, 2 if a comparison could not run.
comment-only-diff.sh clean <snapshot>
    Remove the snapshot.

Paths are relative to the directory `snapshot` runs from; `check` and `clean`
may run from anywhere. Cargo build output, a `target` folder that holds a
`CACHEDIR.TAG`, is skipped. A trailing `//` whose text holds a quote or a
backtick is kept, so a `//` inside a string literal is never stripped; a
change to such a comment therefore shows as a difference. Block comments are
not handled.
EOF
  exit 2
}

strip() {
  perl -lne 's{^\s*//.*$}{}; s{\s+//[^"`]*$}{}; print unless /^\s*$/' "$1"
}

snapshot_home() {
  local home
  if home=$(git rev-parse --git-path comments-snapshots 2>/dev/null); then
    mkdir -p "$home"
    (cd "$home" && pwd)
  else
    echo "${TMPDIR:-/tmp}"
  fi
}

# A snapshot is a directory this script made: it holds a `.root` file.
require_snapshot() {
  [ -n "${1:-}" ] && [ -d "$1" ] && [ -f "$1/.root" ] || usage
}

case "${1:-}" in
  snapshot)
    shift
    [ $# -gt 0 ] || usage
    for path in "$@"; do
      if [ ! -e "$path" ]; then
        echo "no such path: $path" >&2
        exit 2
      fi
    done
    dir=$(mktemp -d "$(snapshot_home)/snap.XXXXXX")
    # A snapshot that fails part-way must not be left behind to look whole.
    trap 'rm -rf "$dir"' EXIT
    pwd > "$dir/.root"
    # Only Cargo's build output is skipped. Cargo marks it with CACHEDIR.TAG,
    # which tells it apart from a source module that is also named `target`.
    find "$@" \( -name .git -o \( -name target -type d \
        -exec sh -c 'test -f "$1/CACHEDIR.TAG"' sh {} \; \) \) -prune \
      -o -name '*.rs' -type f -print > "$dir/.files"
    if [ ! -s "$dir/.files" ]; then
      echo "no .rs files under: $*" >&2
      exit 2
    fi
    while IFS= read -r file; do
      mkdir -p "$dir/$(dirname "$file")"
      cp "$file" "$dir/$file"
    done < "$dir/.files"
    trap - EXIT
    echo "$dir"
    ;;
  check)
    require_snapshot "${2:-}"
    snapshot=$(cd "$2" && pwd)
    cd "$(cat "$snapshot/.root")"
    work=$(mktemp -d "${TMPDIR:-/tmp}/comments-check.XXXXXX")
    trap 'rm -rf "$work"' EXIT
    status=0
    count=0
    while IFS= read -r file; do
      count=$((count + 1))
      if [ ! -f "$file" ]; then
        echo "MISSING: $file"
        status=1
        continue
      fi
      strip "$snapshot/$file" > "$work/before"
      strip "$file" > "$work/after"
      # diff exits 1 for a difference and 2 when it could not compare. Only
      # the first is a code change; the second must never pass as one.
      result=0
      diff "$work/before" "$work/after" > "$work/diff" 2>&1 || result=$?
      if [ "$result" -eq 1 ]; then
        echo "CODE DIFF: $file"
        cat "$work/diff"
        status=1
      elif [ "$result" -ne 0 ]; then
        echo "ERROR: could not compare $file" >&2
        cat "$work/diff" >&2
        exit 2
      fi
    done < "$snapshot/.files"
    [ $status -eq 0 ] && echo "comment-only: $count files, no code change"
    exit $status
    ;;
  clean)
    require_snapshot "${2:-}"
    rm -rf "$2"
    ;;
  *)
    usage
    ;;
esac
