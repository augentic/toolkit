#!/usr/bin/env bash
# Checks the skills under skills/ against the rules in skills/README.md that
# a machine can check.
#
#   bash skills/check.sh               Check this repository's skills.
#   bash skills/check.sh --root <dir>  Check the skills under <dir>/skills.
#   bash skills/check.sh --self-test   Prove each rule rejects a bad sample.
#
# Prints one `ok` line per skill, or one `FAIL` line per broken rule naming
# the file and the rule in brackets. Exits 1 if any rule is broken.
#
# Written for bash 3.2 and POSIX awk, without process substitution, so it
# runs on macOS, on a CI runner and inside an agent's sandbox.
set -euo pipefail

# Limits from the Agent Skills specification (agentskills.io/specification).
max_name=64
max_description=1024
max_lines=500
# A two-mode skill's SKILL.md and rules.md load while an agent is in the
# middle of other work, so together they stay short.
max_write_lines=150
# Three trial tasks is the fewest that can cover both modes and a task whose
# right result is to change nothing.
min_evals=3

# Folders that belong to one agent product or one person. `~/.agents` is
# shared between products, so it is allowed.
bad_paths='~/\.(cursor|claude|codex)|/Users/|/home/[a-z]'
# Tools that only one agent product has.
bad_tools='AskQuestion|subagent_type|TodoWrite|spawn_subthread'
# A model name dates a skill and ties it to one vendor.
bad_models='Opus|Sonnet|Haiku|Fable|Mythos|Gemini|GPT-[0-9]'

fail() { # file rule detail
  echo "FAIL $1: [$2] $3" >> "$failures"
}

line_count() {
  wc -l < "$1" | tr -d ' '
}

frontmatter() {
  awk 'NR == 1 { if ($0 != "---") exit; next } $0 == "---" { exit } { print }' "$1"
}

# Prints one frontmatter value, joining the lines of a folded scalar.
field() { # file key
  frontmatter "$1" | awk -v key="$2" '
    index($0, key ":") == 1 {
      on = 1
      value = substr($0, length(key) + 2)
      sub(/^[ \t]+/, "", value)
      if (value ~ /^[>|][-+]?$/) value = ""
      next
    }
    on && /^[^ \t]/ { on = 0 }
    on {
      line = $0
      sub(/^[ \t]+/, "", line)
      value = (value == "" ? line : value " " line)
    }
    END {
      gsub(/^["\047]|["\047]$/, "", value)
      print value
    }'
}

# Prints each relative link target in a Markdown file, one per line. Fenced
# blocks and inline code are skipped, since links there are examples.
links() {
  awk '
    /^[ \t]*```/ {
      match($0, /`+/)
      if (!fence) { fence = 1; width = RLENGTH }
      else if (RLENGTH >= width && $0 ~ /^[ \t]*`+[ \t]*$/) fence = 0
      next
    }
    fence { next }
    {
      line = $0
      gsub(/`[^`]*`/, "", line)
      while (match(line, /\]\([^)]+\)/)) {
        target = substr(line, RSTART + 2, RLENGTH - 3)
        line = substr(line, RSTART + RLENGTH)
        sub(/[ \t]+".*$/, "", target)
        sub(/#.*$/, "", target)
        if (target == "" || target ~ /^[a-z][a-z0-9+.-]*:/ || target ~ /^\//) continue
        print target
      }
    }' "$1"
}

# Fails once per line under a skill's folder that matches a pattern.
ban() { # dir rule what pattern [grep flag]
  grep -rn ${5:-} -E "$4" "$1" > "$work/hits" || true
  while IFS= read -r hit; do
    fail "$(echo "$hit" | cut -d: -f1,2)" "$2" "$3: $(echo "$hit" | cut -d: -f3- | cut -c1-80)"
  done < "$work/hits"
}

check_skill() { # root name
  local dir="$1/skills/$2" skill="$1/skills/$2/SKILL.md" wrapper="$1/.agents/skills/$2/SKILL.md"
  local name description lines own theirs

  if [ ! -f "$skill" ]; then
    fail "$dir" name "folder has no SKILL.md"
    return
  fi

  # name
  name=$(field "$skill" name)
  if [ "$name" != "$2" ]; then
    fail "$skill" name "name is '$name', folder is '$2'"
  fi
  if ! [[ $name =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]] || [ "${#name}" -gt "$max_name" ]; then
    fail "$skill" name "use lowercase letters, digits and single hyphens, at most $max_name characters"
  fi

  # description
  description=$(field "$skill" description)
  if [ -z "$description" ]; then
    fail "$skill" description "missing"
  elif [ "$(printf %s "$description" | wc -c | tr -d ' ')" -gt "$max_description" ]; then
    fail "$skill" description "longer than $max_description bytes"
  elif ! printf %s "$description" | grep -q -w 'Use'; then
    fail "$skill" description "does not say when to use the skill, in a sentence starting 'Use'"
  fi

  # length
  lines=$(line_count "$skill")
  if [ "$lines" -gt "$max_lines" ]; then
    fail "$skill" length "$lines lines, limit $max_lines"
  fi

  # links
  find "$dir" -name '*.md' -type f > "$work/docs"
  while IFS= read -r doc; do
    links "$doc" > "$work/links"
    while IFS= read -r target; do
      if [ ! -e "$(dirname "$doc")/$target" ]; then
        fail "$doc" link "'$target' does not exist"
      fi
    done < "$work/links"
  done < "$work/docs"

  # nothing tied to one product, person or model
  ban "$dir" path "folder of one product or person" "$bad_paths"
  ban "$dir" tool "tool of one agent product" "$bad_tools"
  ban "$dir" model "model name" "$bad_models" -w

  # scripts
  find "$dir" -name '*.sh' -type f > "$work/scripts"
  while IFS= read -r script; do
    if ! bash -n "$script" 2> /dev/null; then
      fail "$script" script "bash -n reports a syntax error"
    fi
    # Agent sandboxes block process substitution.
    if grep -q -E '[<>]\(' "$script"; then
      fail "$script" script "uses process substitution"
    fi
    # A script that can test itself is run here, so that CI proves it on the
    # runner's shell and awk as well as on the author's.
    if grep -q -e '--self-test' "$script" && ! bash "$script" --self-test > /dev/null 2>&1 < /dev/null; then
      fail "$script" script "its --self-test fails"
    fi
  done < "$work/scripts"

  # wrapper
  if [ -f "$wrapper" ]; then
    theirs=$(field "$wrapper" name)
    if [ "$theirs" != "$name" ]; then
      fail "$wrapper" wrapper "name is '$theirs', runbook is '$name'"
    fi
    own=$(field "$skill" disable-model-invocation)
    theirs=$(field "$wrapper" disable-model-invocation)
    if [ "$theirs" != "$own" ]; then
      fail "$wrapper" wrapper "disable-model-invocation is '$theirs', runbook has '$own'"
    fi
  fi

  # two modes
  if [ -f "$dir/audit.md" ]; then
    if [ ! -f "$dir/rules.md" ]; then
      fail "$dir" modes "audit.md without rules.md"
    else
      grep -E -o '^[0-9]+\.' "$dir/rules.md" > "$work/numbers" || true
      if [ ! -s "$work/numbers" ]; then
        fail "$dir/rules.md" modes "no numbered rules"
      elif [ -n "$(sort "$work/numbers" | uniq -d)" ]; then
        fail "$dir/rules.md" modes "a rule number is used twice"
      fi
      lines=$((lines + $(line_count "$dir/rules.md")))
      if [ "$lines" -gt "$max_write_lines" ]; then
        fail "$dir" modes "SKILL.md and rules.md are $lines lines together, limit $max_write_lines"
      fi
    fi
    if [ "$(field "$skill" disable-model-invocation)" = "true" ]; then
      fail "$skill" modes "disable-model-invocation stops an agent loading write mode"
    fi
    if [ ! -f "$dir/evals.md" ]; then
      fail "$dir" modes "no evals.md"
    elif [ "$(grep -c '^## ' "$dir/evals.md" || true)" -lt "$min_evals" ]; then
      fail "$dir/evals.md" modes "fewer than $min_evals trial tasks"
    fi
  fi
}

check_root() { # root
  local root=$1 status=0 before after name dir
  if [ ! -d "$root/skills" ]; then
    echo "no skills folder under $root" >&2
    return 2
  fi
  for dir in "$root"/skills/*/; do
    name=$(basename "$dir")
    before=$(line_count "$failures")
    check_skill "$root" "$name"
    after=$(line_count "$failures")
    if [ "$after" -eq "$before" ]; then
      echo "ok   $name"
    else
      sed -n "$((before + 1)),\$p" "$failures"
      status=1
    fi
  done
  return $status
}

# Writes a two-mode skill that passes every rule, with its wrapper.
sample() { # root
  local dir="$1/skills/sample"
  mkdir -p "$dir/scripts" "$1/.agents/skills/sample"
  printf '%s\n' '---' 'name: sample' 'description: >-' '  Rules for samples.' \
    '  Use when sampling.' '---' '' '# Sample' '' 'See [rules](rules.md).' > "$dir/SKILL.md"
  printf '%s\n' '# Rules' '' '1. One.' '2. Two.' > "$dir/rules.md"
  printf '%s\n' '# Audit' > "$dir/audit.md"
  printf '%s\n' '# Trial tasks' '## 1' '## 2' '## 3' > "$dir/evals.md"
  printf '%s\n' 'echo ok' > "$dir/scripts/ok.sh"
  printf '%s\n' '---' 'name: sample' 'description: Use when sampling.' '---' \
    > "$1/.agents/skills/sample/SKILL.md"
}

# Runs the checker over a broken sample and requires it to name the rule.
expect() { # rule what
  local output
  if output=$(bash "$self" --root "$case_root" 2>&1); then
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

# Starts each case from a fresh passing sample.
fresh() {
  rm -rf "$case_root"
  sample "$case_root"
  skill_dir="$case_root/skills/sample"
  wrapper_file="$case_root/.agents/skills/sample/SKILL.md"
}

# Applies a sed expression to a file in place, without sed's -i, which BSD
# and GNU sed spell differently.
edit() { # expression file
  sed "$1" "$2" > "$2.new"
  mv "$2.new" "$2"
}

# Adds a line to a file's frontmatter, straight after the opening fence.
add_frontmatter() { # line file
  awk -v line="$1" '{ print } NR == 1 { print line }' "$2" > "$2.new"
  mv "$2.new" "$2"
}

self_test() {
  missed=0
  case_root="$work/case"

  fresh
  if bash "$self" --root "$case_root" > /dev/null 2>&1; then
    echo "passed the good sample"
  else
    echo "MISSED: the good sample fails"
    bash "$self" --root "$case_root" || true
    missed=1
  fi

  fresh; rm "$skill_dir/SKILL.md"
  expect name "a folder with no SKILL.md"
  fresh; edit 's/^name: sample/name: other/' "$skill_dir/SKILL.md"
  expect name "a name that differs from its folder"
  fresh; edit 's/^name: sample/name: Sample/' "$skill_dir/SKILL.md"
  mv "$skill_dir" "$case_root/skills/Sample"
  expect name "a name with a capital letter"

  fresh; edit '/Use when sampling/d' "$skill_dir/SKILL.md"
  expect description "a description that never says when to use the skill"
  fresh; edit '/^description/,/Use when sampling/d' "$skill_dir/SKILL.md"
  expect description "a missing description"

  fresh; awk -v n="$max_lines" 'BEGIN { for (i = 0; i <= n; i++) print "line" }' >> "$skill_dir/SKILL.md"
  expect length "a SKILL.md over $max_lines lines"

  fresh; echo 'See [more](references/missing.md).' >> "$skill_dir/audit.md"
  expect link "a link to a file that does not exist"

  fresh; echo 'Run ~/.cursor/skills/sample/run.sh.' >> "$skill_dir/audit.md"
  expect path "a path into one product's folder"
  fresh; echo 'Read /Users/someone/notes.md.' >> "$skill_dir/audit.md"
  expect path "a path into one person's folder"

  fresh; echo 'Call AskQuestion and wait.' >> "$skill_dir/audit.md"
  expect tool "a tool only one agent product has"

  fresh; echo 'Run this on Opus.' >> "$skill_dir/audit.md"
  expect model "a model name"

  fresh; echo 'if then' > "$skill_dir/scripts/bad.sh"
  expect script "a script with a syntax error"
  fresh; echo 'diff <(sort a) <(sort b)' > "$skill_dir/scripts/bad.sh"
  expect script "a script that uses process substitution"
  fresh; echo 'case "${1:-}" in --self-test) exit 1 ;; esac' > "$skill_dir/scripts/bad.sh"
  expect script "a script whose own self-test fails"

  fresh; edit 's/^name: sample/name: other/' "$wrapper_file"
  expect wrapper "a wrapper with another name"
  fresh; add_frontmatter 'disable-model-invocation: true' "$wrapper_file"
  expect wrapper "a wrapper that disagrees on disable-model-invocation"

  fresh; rm "$skill_dir/rules.md"; edit '/rules.md/d' "$skill_dir/SKILL.md"
  expect modes "an audit with no rules"
  fresh; echo '2. Two again.' >> "$skill_dir/rules.md"
  expect modes "a rule number used twice"
  fresh; awk -v n="$max_write_lines" 'BEGIN { for (i = 0; i <= n; i++) print "line" }' >> "$skill_dir/rules.md"
  expect modes "SKILL.md and rules.md too long to load while writing"
  fresh; add_frontmatter 'disable-model-invocation: true' "$skill_dir/SKILL.md"
  expect modes "a two-mode skill an agent cannot load"
  fresh; printf '%s\n' '# Trial tasks' '## 1' '## 2' > "$skill_dir/evals.md"
  expect modes "fewer than $min_evals trial tasks"

  if [ "$missed" -ne 0 ]; then
    echo "self-test failed"
    return 1
  fi
  echo "self-test passed"
}

self=$0
work=$(mktemp -d "${TMPDIR:-/tmp}/skills-check.XXXXXX")
trap 'rm -rf "$work"' EXIT
failures="$work/failures"
: > "$failures"

case "${1:-}" in
  --self-test)
    self_test
    ;;
  --root)
    [ -n "${2:-}" ] || { echo "usage: check.sh [--root <dir> | --self-test]" >&2; exit 2; }
    check_root "$2"
    ;;
  "")
    check_root "$(cd "$(dirname "$0")/.." && pwd)"
    ;;
  *)
    echo "usage: check.sh [--root <dir> | --self-test]" >&2
    exit 2
    ;;
esac
