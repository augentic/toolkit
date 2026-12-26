#!/usr/bin/env bash
# Read-only issue approval check. Works locally and streamed into bash -s.
set -euo pipefail

python3 -I - "$@" <<'PY'
import json
import re
import subprocess
import sys
from datetime import datetime
from urllib.parse import quote


QUERY = """
query($owner: String!, $name: String!, $number: Int!,
      $labels: String, $timelineItems: String, $userContentEdits: String) {
  viewer { login }
  repository(owner: $owner, name: $name) {
    issue(number: $number) {
      url updatedAt lastEditedAt
      labels(first: 100, after: $labels) {
        totalCount pageInfo { hasNextPage endCursor }
        nodes { id }
      }
      timelineItems(first: 100, after: $timelineItems,
                    itemTypes: [LABELED_EVENT, UNLABELED_EVENT, RENAMED_TITLE_EVENT]) {
        totalCount pageInfo { hasNextPage endCursor }
        nodes {
          __typename
          ... on LabeledEvent { id createdAt actor { __typename login } label { id } }
          ... on UnlabeledEvent { id createdAt label { id } }
          ... on RenamedTitleEvent { id createdAt }
        }
      }
      userContentEdits(first: 100, after: $userContentEdits) {
        totalCount pageInfo { hasNextPage endCursor }
        nodes { id editedAt }
      }
    }
  }
}
"""


def api(endpoint, payload=None):
    command = ["gh", "api", "--hostname", "github.com", endpoint]
    body = None
    if payload is not None:
        command += ["--input", "-"]
        body = json.dumps(payload)
    result = subprocess.run(command, input=body, capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f"cannot read {endpoint} from GitHub")
    response = json.loads(result.stdout)
    if response.get("errors"):
        raise ValueError("incomplete GitHub response")
    return response


def login(user):
    name = user and user["login"]
    if not isinstance(name, str) or not name.strip() or name.lower() == "ghost":
        raise ValueError("unknown GitHub identity")
    return name.lower()


def history(owner, name, number):
    variables = {"owner": owner, "name": name, "number": number}
    url = f"https://github.com/{owner}/{name}/issues/{number}"
    records = {"labels": {}, "timelineItems": {}, "userContentEdits": {}}
    # Each connection has its own cursor. Never combine pages from different
    # revisions, or decide from a partial or overlapping history.
    pending = set(records)
    snapshot = None
    while pending:
        data = api("graphql", {"query": QUERY, "variables": variables})["data"]
        worker = login(data["viewer"])
        issue = data["repository"]["issue"]
        if not issue or issue["url"].lower() != url.lower():
            raise ValueError("cannot verify the requested issue")
        current = (worker, issue["updatedAt"], issue["lastEditedAt"],
                   [issue[key]["totalCount"] for key in records])
        if snapshot and snapshot != current:
            raise ValueError("issue or login changed while reading history")
        snapshot = current

        for key in list(pending):
            page = issue[key]
            seen = records[key]
            for node in page["nodes"]:
                if not node or not node["id"] or node["id"] in seen:
                    raise ValueError(f"incomplete {key} history")
                seen[node["id"]] = node
            info = page["pageInfo"]
            if info["hasNextPage"] is True:
                if not info["endCursor"] or not page["nodes"] or len(seen) >= page["totalCount"]:
                    raise ValueError(f"incomplete {key} history")
                variables[key] = info["endCursor"]
            elif info["hasNextPage"] is False and len(seen) == page["totalCount"]:
                pending.remove(key)
            else:
                raise ValueError(f"incomplete {key} history")
    return worker, issue["lastEditedAt"], records


def timestamp(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def application(target, last_edit, records):
    changes = []
    edits = []
    for event in records["timelineItems"].values():
        when = timestamp(event["createdAt"])
        if event["__typename"] == "RenamedTitleEvent":
            edits.append(when)
        elif event["__typename"] not in ("LabeledEvent", "UnlabeledEvent") or not event["label"]["id"]:
            raise ValueError("incomplete label history")
        elif event["label"]["id"] == target:
            changes.append((when, event))
    if not changes:
        raise ValueError("missing label application history")
    changes.sort(key=lambda pair: pair[0])
    applied, event = changes[-1]
    if len(changes) > 1 and changes[-2][0] == applied:
        raise ValueError("ambiguous label order")
    if event["__typename"] != "LabeledEvent":
        raise ValueError("label was removed")

    # GitHub retains the edit time even when a revision's contents are deleted.
    edits.extend(timestamp(edit["editedAt"]) for edit in records["userContentEdits"].values())
    if last_edit is not None:
        edits.append(timestamp(last_edit))
    if edits and max(edits) >= applied:
        raise ValueError("label must be applied after the last title or body edit")
    if not event["actor"] or event["actor"]["__typename"] != "User":
        raise ValueError("unknown label author")
    return login(event["actor"]), event["id"]


def main(args):
    if len(args) != 3 or args[1] != "--label" or not args[2].strip():
        print("usage: approval.sh OWNER/REPO#NUMBER --label NAME | --self-test", file=sys.stderr)
        return 2
    ref, _, label = args
    match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9-]*)/([A-Za-z0-9._-]+)#([1-9][0-9]*)", ref)
    if not match:
        print(f"{ref}: refused: invalid issue reference")
        return 2
    owner, name, number = match.groups()
    try:
        # Let GitHub resolve case differences. Match the same label ID on the
        # issue and its timeline, not a locally normalised spelling.
        target = api(f"repos/{owner}/{name}/labels/{quote(label, safe='')}")["node_id"]
        worker, last_edit, records = history(owner, name, int(number))
        if target not in records["labels"]:
            raise ValueError(f"missing label {label!r}")
        author, event = application(target, last_edit, records)
        if author != worker:
            print(f"{ref}: approved by @{author} for @{worker}")
            return 0
        membership = api(f"user/memberships/orgs/{owner}")
        if (login(membership["user"]) != worker
                or login(membership["organization"]) != owner.lower()
                or membership["state"] != "active"
                or membership["role"] != "admin"):
            raise ValueError("self-approval requires an active organisation administrator")
        # Any edit requires a new label application, hence a different event ID.
        print(f"{ref}: confirmation required for @{worker}, label {label!r}, application {event}")
        return 3
    except (KeyError, TypeError, AttributeError, OSError, json.JSONDecodeError):
        print(f"{ref}: refused: cannot verify GitHub data")
    except ValueError as error:
        print(f"{ref}: refused: {error}")
    return 1


def self_test():
    from contextlib import redirect_stdout
    from io import StringIO
    from unittest.mock import patch

    ref = "acme/engine#42"
    worker = {"login": "builder", "__typename": "User"}
    other = {"login": "reviewer", "__typename": "User"}
    label = {"id": "L"}

    def page(nodes, more=False):
        return {"nodes": nodes, "totalCount": len(nodes),
                "pageInfo": {"hasNextPage": more, "endCursor": "next" if more else None}}

    def date(day):
        return f"2026-01-0{day}T12:00:00Z"

    def apply(day, actor):
        return {"id": f"add{day}", "createdAt": date(day), "__typename": "LabeledEvent",
                "actor": actor, "label": label}

    first = apply(1, other)
    remove = {"id": "remove", "createdAt": date(2), "__typename": "UnlabeledEvent", "label": label}
    title = {"id": "title", "createdAt": date(3), "__typename": "RenamedTitleEvent"}
    body = {"id": "body", "editedAt": date(3)}
    deleted = dict(body, deletedAt=date(5))
    admin = {"state": "active", "role": "admin", "user": worker, "organization": {"login": "acme"}}

    def check(scenario, status, reason, *, events=None, membership=None, viewer=worker,
              next_updated=None, spelling="approved", **fields):
        issue = {"url": "https://github.com/acme/engine/issues/42", "updatedAt": date(5),
                 "lastEditedAt": None, "labels": page([label]), "userContentEdits": page([]),
                 "timelineItems": page([first] if events is None else events), **fields}

        def github(command, *, input, **kwargs):
            assert command[:4] == ["gh", "api", "--hostname", "github.com"]
            if command[4] == "graphql":
                request = json.loads(input)
                assert request["query"].strip().startswith("query(")
                variables = request["variables"]
                if "timelineItems" in variables:
                    assert variables["timelineItems"] == "next"
                    issue["timelineItems"] = dict(page([apply(4, worker)]), totalCount=3)
                    if next_updated:
                        issue["updatedAt"] = next_updated
                response = {"data": {"viewer": viewer, "repository": {"issue": issue}}}
            elif command[4].startswith("repos/acme/engine/labels/"):
                assert command[4:] == [f"repos/acme/engine/labels/{spelling}"] and input is None
                response = {"name": "approved", "node_id": label["id"]}
            else:
                assert command[4:] == ["user/memberships/orgs/acme"] and membership is not None
                assert input is None
                if not membership:
                    return subprocess.CompletedProcess(command, 1, "")
                response = membership
            return subprocess.CompletedProcess(command, 0, json.dumps(response))

        output = StringIO()
        with patch.object(subprocess, "run", github), redirect_stdout(output):
            actual = main([ref, "--label", spelling])
        line = output.getvalue()
        if actual != status or not line.startswith(ref + ": ") or reason not in line:
            sys.exit(f"{scenario}: expected {status} / {reason}, got {actual} / {line}")
        print(f"ok: {scenario}")

    check("independent reviewer", 0, "approved by @reviewer for @builder")
    check("different label case", 0, "approved by @reviewer", spelling="Approved")
    check("different label ID", 1, "missing label", labels=page([{"id": "other"}]))
    check("different issue", 1, "cannot verify the requested issue",
          url="https://github.com/acme/engine/issues/43")
    check("missing label", 1, "missing label", labels=page([]))
    check("removed label", 1, "label was removed", events=[first, remove])
    check("simultaneous label changes", 1, "ambiguous label order",
          events=[first, remove, apply(2, other)])
    check("missing application", 1, "missing label application", events=[])
    check("unknown worker", 1, "unknown GitHub identity", viewer=None)
    check("unknown approver", 1, "unknown label author", events=[apply(1, None)])
    check("bot approver", 1, "unknown label author",
          events=[apply(1, {"login": "robot", "__typename": "Bot"})])
    check("partial timeline", 1, "incomplete timeline", timelineItems=dict(page([first]), totalCount=2))
    check("partial edits", 1, "incomplete userContentEdits", userContentEdits=dict(page([]), totalCount=1))
    check("title edit", 1, "last title or body edit", events=[first, title])
    check("body edit", 1, "last title or body edit", userContentEdits=page([body]))
    check("label reapplied after deleted edit", 0, "approved by @reviewer",
          events=[first, remove, apply(4, other)], userContentEdits=page([deleted]))
    check("deleted edit after label", 1, "last title or body edit", userContentEdits=page([deleted]))
    check("missing edit timestamp", 1, "cannot verify GitHub data",
          userContentEdits=page([dict(deleted, editedAt=None)]))
    check("simultaneous edit", 1, "last title or body edit", lastEditedAt=date(1))
    check("fresh independent label", 0, "approved by @reviewer",
          events=[apply(1, worker), remove, title, apply(4, other)], userContentEdits=page([body]))
    check("self-approval", 1, "requires an active", events=[apply(1, worker)],
          membership=dict(admin, role="member"))
    check("pending admin", 1, "requires an active", events=[apply(1, worker)],
          membership=dict(admin, state="pending"))
    check("another admin", 1, "requires an active", events=[apply(1, worker)],
          membership=dict(admin, user=other))
    check("different organisation", 1, "requires an active", events=[apply(1, worker)],
          membership=dict(admin, organization={"login": "elsewhere"}))
    check("unavailable membership", 1, "cannot read user/memberships/orgs/acme",
          events=[apply(1, worker)], membership={})
    check("admin before edit", 1, "last title or body edit", events=[apply(1, worker), title])
    first_page = dict(page([first, remove], more=True), totalCount=3)
    check("issue changed between pages", 1, "changed while reading history",
          timelineItems=first_page, next_updated=date(6), membership=admin)
    check("admin reapplication on next page", 3,
          "confirmation required for @builder, label 'approved', application add4",
          timelineItems=first_page, membership=admin)
    return 0


sys.exit(self_test() if sys.argv[1:] == ["--self-test"] else main(sys.argv[1:]))
PY
