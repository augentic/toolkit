#!/usr/bin/env bash
# Checks an Outcome, its repositories' landing rules, and each worker
# checkout before /deliver dispatches work.
#
# Written for bash 3.2 and Python 3's standard library, without process
# substitution, so it runs on macOS, on a CI runner and inside an agent's
# sandbox.
set -euo pipefail

# Printed from a here-document, not read from $0, so the script also works
# when piped into `bash -s`.
usage() {
  cat >&2 <<'EOF'
preflight.sh [options]
    Check an Outcome, its repositories' landing rules, and each worker
    checkout before /deliver starts or resumes work. Reads only; changes
    nothing. Prints "preflight ok" and exits 0 on a pass, exits 1 on a
    failed check, and exits 2 on bad arguments.

    --outcome <owner/repo#number>
        Verify the issue is an open Outcome, read every page of its native
        sub-issues, their states, assignees and open blockers, and check
        branch rulesets and active gh login on each discovered repository's
        default branch.
    --checkout <path>
        Verify <path>/target is not a symlink, resolves inside <path>, is
        not listed in <path>/.agents/linked, and <path>'s volume has
        strictly more than --min-free-gb GiB free. Repeatable when --probe
        is omitted.
    --min-free-gb <gib>
        Minimum free space in GiB (1024^3 bytes) required on every checked
        volume. Default: 10.
    --probe <command>
        Non-empty shell command run inside a single --checkout (after its
        build-dir and disk checks pass) to confirm the execution sandbox
        permits that repository's tests. Repeatable.
preflight.sh --self-test
    Prove each rule catches a bad sample offline.
EOF
  exit 2
}

run_preflight() {
  python3 -I - "$@" <<'PY'
import json, math, os, re, subprocess, sys

ISSUE_REF = re.compile(r"^([A-Za-z0-9][A-Za-z0-9-]*)/([A-Za-z0-9._-]+)#([1-9][0-9]*)$")
GIB = 1024 ** 3

QUERY = """
query($owner: String!, $name: String!, $number: Int!, $after: String) {
  repository(owner: $owner, name: $name) {
    issue(number: $number) {
      state
      issueType { name }
      subIssues(first: 100, after: $after) {
        totalCount
        pageInfo { hasNextPage endCursor }
        nodes {
          number
          state
          repository { nameWithOwner }
          assignees(first: 10) { nodes { login } }
          blockedBy(first: 50) {
            totalCount
            nodes { number state repository { nameWithOwner } }
          }
        }
      }
    }
  }
}
""".strip()


def is_int(val):
    return isinstance(val, int) and not isinstance(val, bool)


def parse_args(argv):
    outcome, checkouts, probes, min_gb = None, [], [], 10.0
    i = 0
    while i < len(argv):
        if i + 1 >= len(argv):
            return None
        flag, val = argv[i], argv[i + 1]
        i += 2
        if flag == "--outcome" and outcome is None and val.strip():
            outcome = val
        elif flag == "--checkout" and val.strip():
            checkouts.append(val)
        elif flag == "--probe" and val.strip():
            probes.append(val)
        elif flag == "--min-free-gb":
            try:
                min_gb = float(val)
            except ValueError:
                return None
            if not math.isfinite(min_gb) or min_gb <= 0:
                return None
        else:
            return None
    if (not outcome and not checkouts) or (probes and len(checkouts) != 1):
        return None
    return outcome, checkouts, probes, min_gb


def run_cmd(cmd, cwd=None):
    try:
        return subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    except OSError as exc:
        return subprocess.CompletedProcess(cmd, 127, "", str(exc))


def first_line(text):
    for line in text.splitlines():
        if line.strip():
            return line.strip()[:140]
    return "command failed with no output"


def gh_json(gh_bin, args):
    res = run_cmd([gh_bin, "api"] + args)
    raw = res.stderr or res.stdout
    if res.returncode != 0:
        return None, first_line(raw), raw
    try:
        return json.loads(res.stdout), None, res.stdout
    except ValueError:
        return None, "invalid JSON from gh api", res.stdout


def gh_json_pages(gh_bin, args):
    res = run_cmd([gh_bin, "api", "--paginate"] + args)
    raw = res.stderr or res.stdout
    if res.returncode != 0:
        return None, first_line(raw)
    decoder = json.JSONDecoder()
    text = res.stdout
    idx, end = 0, len(text)
    items = []
    pages = 0
    while idx < end:
        while idx < end and text[idx].isspace():
            idx += 1
        if idx >= end:
            break
        try:
            page, idx = decoder.raw_decode(text, idx)
        except ValueError:
            return None, "invalid JSON from gh api --paginate"
        if not isinstance(page, list):
            return None, "expected JSON list page from gh api --paginate"
        items.extend(page)
        pages += 1
    if pages == 0:
        return None, "empty JSON from gh api --paginate"
    return items, None


def check_outcome(gh_bin, outcome_arg, notes, failures):
    match = ISSUE_REF.match(outcome_arg)
    if not match:
        failures.append((outcome_arg, "outcome", "expected owner/repo#number"))
        return []
    owner, name, num_s = match.groups()
    discovered = [f"{owner}/{name}"]
    cursor, seen_cursors, seen_refs, children, expected_total = None, set(), set(), [], None

    while True:
        cmd = ["graphql", "-f", f"owner={owner}", "-f", f"name={name}", "-F", f"number={int(num_s)}", "-f", f"query={QUERY}"]
        if cursor is not None:
            cmd.extend(["-f", f"after={cursor}"])
        payload, err, _ = gh_json(gh_bin, cmd)
        if err or not isinstance(payload, dict) or payload.get("errors"):
            failures.append((outcome_arg, "gh", err or "GraphQL returned errors"))
            return []
        issue = ((payload.get("data") or {}).get("repository") or {}).get("issue")
        if not isinstance(issue, dict):
            failures.append((outcome_arg, "gh", "issue missing from GraphQL reply"))
            return []
        kind = ((issue.get("issueType") or {}).get("name")) or "none"
        if kind != "Outcome":
            failures.append((outcome_arg, "outcome", f"issue type is '{kind}', expected 'Outcome'"))
            return []
        if issue.get("state") != "OPEN":
            failures.append((outcome_arg, "outcome", f"Outcome is {issue.get('state')}, expected OPEN"))
            return []

        subs = issue.get("subIssues") or {}
        total, nodes, page = subs.get("totalCount"), subs.get("nodes"), subs.get("pageInfo")
        if not is_int(total) or not isinstance(nodes, list) or not isinstance(page, dict):
            failures.append((outcome_arg, "gh", "malformed subIssues payload"))
            return []
        if expected_total is None:
            expected_total = total
        elif total != expected_total:
            failures.append((outcome_arg, "gh", "sub-issue total changed during pagination"))
            return []

        for node in nodes:
            if not isinstance(node, dict):
                failures.append((outcome_arg, "gh", "malformed sub-issue entry"))
                return []
            repo_name = (node.get("repository") or {}).get("nameWithOwner")
            num, state = node.get("number"), node.get("state")
            assignees = (node.get("assignees") or {}).get("nodes")
            blocked = node.get("blockedBy") or {}
            b_nodes, b_total = blocked.get("nodes"), blocked.get("totalCount")
            if (not repo_name or not is_int(num) or state not in ("OPEN", "CLOSED")
                    or not isinstance(assignees, list) or not isinstance(b_nodes, list)
                    or not is_int(b_total) or b_total > len(b_nodes)):
                failures.append((outcome_arg, "gh", "incomplete sub-issue fields or truncated blockers"))
                return []
            ref = f"{repo_name}#{num}"
            if ref in seen_refs:
                failures.append((outcome_arg, "gh", f"duplicate sub-issue {ref}"))
                return []
            seen_refs.add(ref)

            who = []
            for acct in assignees:
                if not isinstance(acct, dict) or not isinstance(acct.get("login"), str) or not acct["login"]:
                    failures.append((outcome_arg, "gh", f"incomplete assignee entry on {ref}"))
                    return []
                who.append(acct["login"])

            open_b = []
            for b in b_nodes:
                b_repo = (b.get("repository") or {}).get("nameWithOwner") if isinstance(b, dict) else None
                b_num = b.get("number") if isinstance(b, dict) else None
                b_state = b.get("state") if isinstance(b, dict) else None
                if not b_repo or not is_int(b_num) or b_state not in ("OPEN", "CLOSED"):
                    failures.append((outcome_arg, "gh", f"incomplete blocker entry on {ref}"))
                    return []
                if b_state == "OPEN":
                    open_b.append(f"{b_repo}#{b_num}")

            children.append((ref, state, who, open_b))
            if state == "OPEN" and repo_name not in discovered:
                discovered.append(repo_name)

        if page.get("hasNextPage"):
            nxt = page.get("endCursor")
            if not nxt or nxt in seen_cursors:
                failures.append((outcome_arg, "gh", "pagination cursor did not advance"))
                return []
            seen_cursors.add(nxt)
            cursor = nxt
        else:
            break

    if len(children) != expected_total:
        failures.append((outcome_arg, "gh", f"read {len(children)} sub-issues, GitHub reported {expected_total}"))
        return []

    open_n = sum(1 for c in children if c[1] == "OPEN")
    notes.append(f"outcome {outcome_arg}: OPEN ({open_n} open, {len(children) - open_n} closed of {len(children)} sub-issues)")
    for ref, state, who, open_b in children:
        notes.append(f"sub-issue {ref}: {state} assignee={','.join(who) or '-'} blocked_by={','.join(open_b) or '-'}")
    return discovered


def check_repos(gh_bin, slugs, notes, failures):
    user, err, _ = gh_json(gh_bin, ["user"])
    if err or not isinstance(user, dict) or not user.get("login"):
        failures.append(("github", "gh", err or "could not read active gh login"))
        return
    login = user["login"]

    for slug in slugs:
        meta, err, _ = gh_json(gh_bin, [f"repos/{slug}"])
        if err or not isinstance(meta, dict):
            failures.append((slug, "gh", err or "could not read repository metadata"))
            continue
        branch = meta.get("default_branch")
        if not branch:
            failures.append((slug, "gh", "repository has no default branch"))
            continue
        vis = meta.get("visibility") or ("private" if meta.get("private") else "public")

        rules, err = gh_json_pages(gh_bin, [f"repos/{slug}/rules/branches/{branch}?per_page=100"])
        if err or not isinstance(rules, list):
            failures.append((f"{slug}@{branch}", "gh", err or "could not read branch rules"))
            continue

        req = 0
        last_push = False
        code_owners = False
        unreadable_prot = False
        for r in rules:
            if isinstance(r, dict) and r.get("type") == "pull_request":
                params = r.get("parameters") or {}
                cnt = params.get("required_approving_review_count", 0)
                if is_int(cnt) and cnt > req:
                    req = cnt
                if params.get("require_last_push_approval") is True:
                    last_push = True
                if params.get("require_code_owner_review") is True:
                    code_owners = True

        if req == 0 and not last_push and not code_owners:
            branch_meta, b_err, _ = gh_json(gh_bin, [f"repos/{slug}/branches/{branch}"])
            if b_err or not isinstance(branch_meta, dict) or not isinstance(branch_meta.get("protected"), bool):
                failures.append((f"{slug}@{branch}", "gh", b_err or "could not read branch metadata"))
                continue
            if branch_meta["protected"]:
                prot, p_err, raw = gh_json(gh_bin, [f"repos/{slug}/branches/{branch}/protection"])
                if p_err is None and isinstance(prot, dict):
                    rev = prot.get("required_pull_request_reviews")
                    if isinstance(rev, dict):
                        cnt = rev.get("required_approving_review_count", 1)
                        if is_int(cnt) and cnt > req:
                            req = cnt
                        if rev.get("require_last_push_approval") is True:
                            last_push = True
                        if rev.get("require_code_owner_reviews") is True:
                            code_owners = True
                elif p_err and "Branch not protected" not in raw:
                    if any(tok in raw for tok in ("HTTP 403", "HTTP 404", "Must have admin rights", "Resource not accessible")):
                        unreadable_prot = True
                    else:
                        failures.append((f"{slug}@{branch}", "gh", p_err))
                        continue

        if req > 0 or last_push or code_owners or unreadable_prot:
            reasons = []
            if req > 0:
                reasons.append(f"requires {req} approving review(s)")
            if last_push:
                reasons.append("requires last-push approval")
            if code_owners:
                reasons.append("requires code-owner review")
            if unreadable_prot:
                reasons.append("classic protection unreadable without admin access")
            notes.append(
                f"landing {slug}@{branch} ({vis}): approval-required "
                f"({', '.join(reasons)}; author {login} cannot self-approve)"
            )
        else:
            notes.append(f"landing {slug}@{branch} ({vis}): agent-merge (login {login})")


def linked_target(checkout):
    path = os.path.join(checkout, ".agents", "linked")
    if not os.path.isfile(path):
        return False
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for raw in fh:
                entry = raw.split("#", 1)[0].strip().rstrip("/")
                if entry == "target" or entry.startswith("target/"):
                    return True
        return False
    except OSError:
        return True


def check_checkouts(df_bin, checkouts, probes, min_gb, notes, failures):
    for checkout in checkouts:
        before = len(failures)
        if not os.path.isdir(checkout):
            failures.append((checkout, "build-dir", "checkout directory does not exist"))
            continue
        real_root = os.path.realpath(checkout)
        if linked_target(checkout):
            failures.append((checkout, "build-dir", ".agents/linked lists target; each checkout must own its target/ directory"))
        target = os.path.join(checkout, "target")
        if os.path.islink(target):
            failures.append((checkout, "build-dir", "target is a symlink (check .agents/linked); each checkout must own its target/ directory"))
        elif os.path.exists(target):
            if not os.path.isdir(target):
                failures.append((checkout, "build-dir", "target exists and is not a directory"))
            else:
                real_target = os.path.realpath(target)
                try:
                    inside = os.path.commonpath([real_root, real_target]) == real_root and real_target != real_root
                except ValueError:
                    inside = False
                if not inside:
                    failures.append((checkout, "build-dir", f"target resolves outside checkout ({real_target}); check .agents/linked"))

        df_res = run_cmd([df_bin, "-Pk", checkout])
        avail_kib = None
        if df_res.returncode == 0:
            rows = [ln.split() for ln in df_res.stdout.splitlines() if ln.strip()]
            if len(rows) >= 2 and len(rows[-1]) >= 6 and rows[-1][3].isdigit():
                avail_kib = int(rows[-1][3])
        if avail_kib is None:
            failures.append((checkout, "disk", "could not read free space from df -Pk"))
        else:
            avail_bytes = avail_kib * 1024
            avail_gib = avail_bytes / GIB
            if avail_bytes <= min_gb * GIB:
                failures.append((checkout, "disk", f"{avail_gib:.2f} GiB free, minimum above {min_gb:g} GiB required"))
            else:
                notes.append(f"checkout {checkout}: {avail_gib:.2f} GiB free (minimum above {min_gb:g} GiB)")

        if len(failures) == before:
            for probe in probes:
                p_res = run_cmd(["sh", "-c", probe], cwd=checkout)
                if p_res.returncode != 0:
                    failures.append((checkout, "sandbox", f"probe '{probe}' exited {p_res.returncode}: {first_line(p_res.stderr or p_res.stdout)}"))


def main():
    parsed = parse_args(sys.argv[1:])
    if parsed is None:
        sys.exit(2)
    outcome, checkouts, probes, min_gb = parsed
    gh_bin, df_bin = os.environ.get("GH_BIN", "gh"), os.environ.get("DF_BIN", "df")
    notes, failures, slugs = [], [], []

    if outcome is not None:
        slugs = check_outcome(gh_bin, outcome, notes, failures)
    if slugs:
        check_repos(gh_bin, slugs, notes, failures)
    if checkouts:
        check_checkouts(df_bin, checkouts, probes, min_gb, notes, failures)

    for line in notes:
        print(line)
    if failures:
        for where, rule, detail in failures:
            print(f"FAIL {where}: [{rule}] {detail}")
        sys.exit(1)
    print("preflight ok")


main()
PY
}

# Writes fake gh and df executables into $1 so --self-test runs offline.
write_fakes() { # bin_dir
  cat > "$1/gh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
python3 -I - "$@" <<'PYGH'
import json, sys

rest = sys.argv[2:] if len(sys.argv) > 1 and sys.argv[1] == "api" else []
if not rest:
    sys.exit(1)
if rest == ["user"]:
    print(json.dumps({"login": "maintainer"}))
    sys.exit(0)
if rest[0] == "graphql":
    str_kv = {}
    int_kv = {}
    for i in range(1, len(rest) - 1, 2):
        k, v = rest[i + 1].split("=", 1)
        if rest[i] == "-f":
            str_kv[k] = v
        elif rest[i] == "-F":
            int_kv[k] = v
    if "owner" not in str_kv or "name" not in str_kv or "query" not in str_kv or "number" not in int_kv:
        sys.stderr.write("graphql string args must use -f and number must use -F\n")
        sys.exit(1)
    if "after" in int_kv:
        sys.stderr.write("after cursor must use -f\n")
        sys.exit(1)
    num, after = int(int_kv["number"]), str_kv.get("after")
    child = lambda r, n, who=(), blk=(): {
        "number": n, "state": "OPEN", "repository": {"nameWithOwner": r},
        "assignees": {"nodes": [{"login": u} for u in who]},
        "blockedBy": {"totalCount": len(blk), "nodes": [{"number": bn, "state": "OPEN", "repository": {"nameWithOwner": br}} for br, bn in blk]},
    }
    bad_blk = {
        "number": 1, "state": "OPEN", "repository": {"nameWithOwner": "acme/engine"},
        "assignees": {"nodes": []},
        "blockedBy": {"totalCount": 1, "nodes": [None]},
    }
    cases = {
        (520, None): ("OPEN", "Outcome", 2, True, "p2", [child("acme/engine", 651)]),
        (520, "p2"): ("OPEN", "Outcome", 2, False, None, [child("acme/adapters", 287, ("maintainer",), (("acme/engine", 651),))]),
        (521, None): ("OPEN", "Outcome", 2, False, None, [child("acme/strict", 10), child("acme/paginated", 11)]),
        (522, None): ("OPEN", "Outcome", 0, False, None, []),
        (523, None): ("OPEN", "Outcome", 1, False, None, [child("acme/nonadmin", 12)]),
        (99, None): ("OPEN", "Bug", 0, False, None, []),
        (98, None): ("CLOSED", "Outcome", 0, False, None, []),
        (97, None): ("OPEN", "Outcome", 2, False, None, [child("acme/engine", 1)]),
        (96, None): ("OPEN", "Outcome", 1, False, None, [bad_blk]),
    }
    owner = str_kv["owner"]
    repo_name = str_kv["name"]
    if (owner, repo_name, num) == ("acme", "missing", 522):
        entry = cases[(522, None)]
    elif (owner, repo_name, num) == ("acme", "2048", 523):
        entry = cases[(523, None)]
    else:
        entry = cases.get((num, after))
    issue = None if not entry else {
        "state": entry[0], "issueType": {"name": entry[1]},
        "subIssues": {"totalCount": entry[2], "pageInfo": {"hasNextPage": entry[3], "endCursor": entry[4]}, "nodes": entry[5]},
    }
    print(json.dumps({"data": {"repository": {"issue": issue}}}))
    sys.exit(0)

paginated = rest[0] == "--paginate"
ep = rest[1] if paginated and len(rest) > 1 else rest[0]
if paginated and ep == "repos/acme/paginated/rules/branches/main?per_page=100":
    print(json.dumps([{"type": "deletion"}]))
    print(json.dumps([{"type": "pull_request", "parameters": {"required_approving_review_count": 0, "require_code_owner_review": True}}]))
    sys.exit(0)
canned = {
    "repos/acme/engine": {"default_branch": "main", "visibility": "public"},
    "repos/acme/adapters": {"default_branch": "main", "visibility": "private"},
    "repos/acme/legacy": {"default_branch": "main", "visibility": "public"},
    "repos/acme/strict": {"default_branch": "main", "visibility": "public"},
    "repos/acme/paginated": {"default_branch": "main", "visibility": "public"},
    "repos/acme/2048": {"default_branch": "main", "visibility": "public"},
    "repos/acme/nonadmin": {"default_branch": "main", "visibility": "private"},
    "repos/acme/missing": {"default_branch": "main", "visibility": "public"},
    "repos/acme/engine/rules/branches/main?per_page=100": [{"type": "pull_request", "parameters": {"required_approving_review_count": 1}}],
    "repos/acme/adapters/rules/branches/main?per_page=100": [],
    "repos/acme/legacy/rules/branches/main?per_page=100": [],
    "repos/acme/strict/rules/branches/main?per_page=100": [{"type": "pull_request", "parameters": {"required_approving_review_count": 0, "require_last_push_approval": True}}],
    "repos/acme/2048/rules/branches/main?per_page=100": [],
    "repos/acme/nonadmin/rules/branches/main?per_page=100": [],
    "repos/acme/missing/rules/branches/main?per_page=100": [],
    "repos/acme/adapters/branches/main": {"protected": False},
    "repos/acme/2048/branches/main": {"protected": False},
    "repos/acme/legacy/branches/main": {"protected": True},
    "repos/acme/nonadmin/branches/main": {"protected": True},
    "repos/acme/missing/branches/main": {"protected": True},
    "repos/acme/legacy/branches/main/protection": {"required_pull_request_reviews": {"required_approving_review_count": 1}},
}
if ep in canned:
    if ep.endswith("?per_page=100") and not paginated:
        sys.exit(1)
    print(json.dumps(canned[ep]))
    sys.exit(0)
if ep == "repos/acme/nonadmin/branches/main/protection":
    sys.stderr.write("gh: Not Found (HTTP 404)\n")
    sys.exit(1)
if ep == "repos/acme/missing/branches/main/protection":
    sys.stderr.write("gh: Internal Server Error (HTTP 500)\n")
    sys.exit(1)
sys.exit(1)
PYGH
EOF
  chmod +x "$1/gh"

  cat > "$1/df" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
[ "${FAKE_DF_MODE:-ok}" = "broken" ] && { echo "Filesystem"; exit 0; }
printf 'Filesystem 1024-blocks Used Available Capacity Mounted\n/dev/disk1s1 104857600 52428800 %s 50%% /\n' "${FAKE_DF_KIB:-11534336}"
EOF
  chmod +x "$1/df"
}

expect_fail() { # rule scenario args...
  local rule=$1 scenario=$2 output
  shift 2
  if output=$(run_preflight "$@" 2>&1); then
    echo "MISSED [$rule] $scenario: passed unexpectedly"
    missed=1
  elif printf '%s\n' "$output" | grep -q -F "[$rule]"; then
    echo "caught [$rule] $scenario"
  else
    echo "MISSED [$rule] $scenario: failed for another reason"
    printf '%s\n' "$output"
    missed=1
  fi
}

expect_usage() { # scenario args...
  local scenario=$1 rc=0
  shift
  run_preflight "$@" >/dev/null 2>&1 || rc=$?
  if [ "$rc" -eq 2 ]; then
    echo "caught [usage] $scenario"
  else
    echo "MISSED [usage] $scenario: exited $rc, expected 2"
    missed=1
  fi
}

self_test() {
  # Not local: the exit trap removes $work after self_test returns.
  work=$(mktemp -d "${TMPDIR:-/tmp}/deliver-preflight.XXXXXX")
  trap 'rm -rf "$work"' EXIT
  missed=0

  mkdir -p "$work/bin" "$work/clean/target" "$work/fresh" "$work/shared" \
    "$work/linked-cfg/.agents" "$work/symlinked"
  write_fakes "$work/bin"
  printf 'target\n' > "$work/linked-cfg/.agents/linked"
  ln -s "$work/shared" "$work/symlinked/target"

  export GH_BIN="$work/bin/gh" DF_BIN="$work/bin/df" FAKE_DF_KIB=$(( 11 * 1048576 ))

  # clean_delivery: paginated Outcome, rulesets + Branch-not-protected fallback, owned target + fresh checkout.
  if clean_out=$(run_preflight --outcome acme/engine#520 --checkout "$work/clean" \
      --checkout "$work/fresh" --min-free-gb 10 2>&1) \
    && printf '%s\n' "$clean_out" | grep -q -F "outcome acme/engine#520: OPEN (2 open, 0 closed of 2 sub-issues)" \
    && printf '%s\n' "$clean_out" | grep -q -F "blocked_by=acme/engine#651" \
    && printf '%s\n' "$clean_out" | grep -q -F "landing acme/engine@main (public): approval-required" \
    && printf '%s\n' "$clean_out" | grep -q -F "landing acme/adapters@main (private): agent-merge" \
    && printf '%s\n' "$clean_out" | grep -q -F "preflight ok"; then
    echo "passed clean_delivery"
  else
    echo "MISSED: clean_delivery"
    printf '%s\n' "${clean_out:-}"
    missed=1
  fi

  # checkout_probe: single checkout with passing probe.
  if probe_out=$(run_preflight --checkout "$work/clean" --min-free-gb 10 --probe "pwd >/dev/null" 2>&1) \
    && printf '%s\n' "$probe_out" | grep -q -F "preflight ok"; then
    echo "passed checkout_probe"
  else
    echo "MISSED: checkout_probe"
    printf '%s\n' "${probe_out:-}"
    missed=1
  fi

  # classic_and_last_push_rules: classic protection, last-push approval, and paginated code-owner ruleset.
  if rules_out=$(run_preflight --outcome acme/legacy#521 2>&1) \
    && printf '%s\n' "$rules_out" | grep -q -F "landing acme/legacy@main (public): approval-required" \
    && printf '%s\n' "$rules_out" | grep -q -F "landing acme/strict@main (public): approval-required (requires last-push approval;" \
    && printf '%s\n' "$rules_out" | grep -q -F "landing acme/paginated@main (public): approval-required (requires code-owner review;"; then
    echo "passed classic_and_last_push_rules"
  else
    echo "MISSED: classic_and_last_push_rules"
    printf '%s\n' "${rules_out:-}"
    missed=1
  fi

  # nonadmin_and_numeric_repo: numeric repo name via -f and unreadable classic protection on protected branch.
  if nonadmin_out=$(run_preflight --outcome acme/2048#523 2>&1) \
    && printf '%s\n' "$nonadmin_out" | grep -q -F "landing acme/2048@main (public): agent-merge" \
    && printf '%s\n' "$nonadmin_out" | grep -q -F "landing acme/nonadmin@main (private): approval-required (classic protection unreadable without admin access;"; then
    echo "passed nonadmin_and_numeric_repo"
  else
    echo "MISSED: nonadmin_and_numeric_repo"
    printf '%s\n' "${nonadmin_out:-}"
    missed=1
  fi

  expect_fail outcome "ordinary_issue" --outcome acme/engine#99
  expect_fail outcome "closed_outcome" --outcome acme/engine#98
  expect_fail gh "truncated_sub_issues" --outcome acme/engine#97
  expect_fail gh "malformed_blocker" --outcome acme/engine#96
  expect_fail gh "protection_server_error" --outcome acme/missing#522
  expect_fail build-dir "linked_target_config" --checkout "$work/linked-cfg" --min-free-gb 10 \
    --probe "touch '$work/probe-ran'"
  expect_fail build-dir "symlinked_target_dir" --checkout "$work/symlinked" --min-free-gb 10

  FAKE_DF_KIB=$(( 10 * 1048576 ))
  expect_fail disk "disk_at_minimum" --checkout "$work/clean" --min-free-gb 10 \
    --probe "touch '$work/probe-ran'"
  if [ -e "$work/probe-ran" ]; then
    echo "MISSED [probe-skip] probe ran after build-dir or disk failure"
    missed=1
  fi
  FAKE_DF_KIB=$(( 9 * 1048576 ))
  expect_fail disk "disk_below_minimum" --checkout "$work/clean" --min-free-gb 10
  FAKE_DF_KIB=$(( 11 * 1048576 ))
  export FAKE_DF_MODE=broken
  if broken_out=$(run_preflight --checkout "$work/clean" --min-free-gb 10 2>&1); then
    echo "MISSED [disk] unreadable_disk: passed unexpectedly"
    missed=1
  elif printf '%s\n' "$broken_out" | grep -q -F "[disk] could not read free space from df -Pk"; then
    echo "caught [disk] unreadable_disk"
  else
    echo "MISSED [disk] unreadable_disk: wrong failure message"
    printf '%s\n' "$broken_out"
    missed=1
  fi
  unset FAKE_DF_MODE

  expect_fail sandbox "sandbox_probe" --checkout "$work/clean" --min-free-gb 10 \
    --probe "echo nested sandbox denied >&2; exit 1"

  expect_usage "empty_probe" --checkout "$work/clean" --probe "   "
  expect_usage "probe_with_multiple_checkouts" --checkout "$work/clean" --checkout "$work/fresh" --probe "true"

  [ "$missed" -eq 0 ] || { echo "self-test failed"; return 1; }
  echo "self-test passed"
}

case "${1:-}" in
  --self-test)
    [ $# -eq 1 ] || usage
    self_test
    ;;
  "")
    usage
    ;;
  *)
    rc=0
    run_preflight "$@" || rc=$?
    [ "$rc" -ne 2 ] || usage
    exit "$rc"
    ;;
esac

