#!/usr/bin/env python3
"""Route GitHub issues to a cloud agent or local plans, and follow what comes back.

    resolve.py route [--retry] [--board N] REF...  which route does each issue take?
    resolve.py post [--retry] [--dry-run] REF...   post comment.md on each cloud-route issue
    resolve.py replies REF...                      did the cloud agent take each issue?
    resolve.py prs REF...                          how close is each pull request to ready?

A REF is owner/repo#N, repo#N, #N, or an issue URL. repo#N takes its owner,
and #N its owner and repo, from this checkout's origin remote. For route, the
REF `next` stands for the open issues in the board's Next column, in rank
order. The board is the owner's open project whose short description names
this checkout's repo, unless --board gives its number. Needs the GitHub CLI,
signed in. Exits 1 when any issue can't be read or, for post, is skipped.

The cloud agent is whichever GitHub app starts work when an issue comment
mentions it. agent.json, beside comment.md, names it: its mention, the logins
it replies as, and optionally its acknowledgement, PR body marker and review
bot.
"""

import argparse
import functools
import json
import re
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
COMMENT = SKILL / "comment.md"
AGENT = SKILL / "agent.json"

# used when a repo's AGENTS.md names no labels for a local plan
DEFAULT_HOLDS = ["breaking", "cross-repo", "security"]

# every host change adds its own guest program here, so touching it doesn't widen an issue's areas
SHARED_CRATES = {"test-programs"}

# a bold label in the collapsed agent instructions, or a heading in an issue of the earlier shape
ACCEPTED_WHEN = r"^(?:## Accepted when|\*\*Accepted when\*\*)\s*$"

GH_TIMEOUT = 60

NEXT = "next"
NEXT_STATUS = "Next"

CLOUD = "Cloud agent"
LOCAL = "Local plan"
NOT_READY = "Not ready"
IN_FLIGHT = "In flight"
PARENT = "Parent"
CLOSED = "Closed"
UNREADABLE = "Unreadable"
ROUTES = [CLOUD, LOCAL, NOT_READY, IN_FLIGHT, PARENT, CLOSED, UNREADABLE]

ISSUE_QUERY = """
query($o: String!, $r: String!, $n: Int!) {
  repository(owner: $o, name: $r) {
    issue(number: $n) {
      number title url state body
      labels(first: 50) { nodes { name } }
      comments(last: 100) { nodes { author { login } body createdAt url } }
      closedByPullRequestsReferences(first: 10, includeClosedPrs: false) { nodes { url } }
      subIssues(first: 1) { totalCount }
    }
  }
}
"""

PR_QUERY = """
query($o: String!, $r: String!, $n: Int!) {
  repository(owner: $o, name: $r) {
    pullRequest(number: $n) {
      number url isDraft body reviewDecision
      commits(last: 1) { nodes { commit { statusCheckRollup { contexts(first: 100) { nodes {
        __typename
        ... on CheckRun { name status conclusion }
        ... on StatusContext { context state }
      } } } } } }
      reviewThreads(first: 100) {
        nodes { isResolved comments(first: 1) { nodes { author { login } } } }
      }
    }
  }
}
"""

BOARDS_QUERY = """
query($o: String!) {
  organization(login: $o) {
    projectsV2(first: 50) { nodes { number title shortDescription closed } }
  }
}
"""

BOARD_QUERY = """
query($o: String!, $n: Int!, $c: String) {
  organization(login: $o) {
    projectV2(number: $n) {
      items(first: 100, after: $c) {
        nodes {
          status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
          content { ... on Issue { number state repository { name owner { login } } } }
        }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""


class GhError(Exception):
    pass


def gh(*args, input=None):
    try:
        done = subprocess.run(["gh", *args], input=input, capture_output=True, text=True, timeout=GH_TIMEOUT)
    except FileNotFoundError:
        sys.exit("resolve.py: the GitHub CLI, gh, is not installed")
    except subprocess.TimeoutExpired:
        raise GhError(f"gh {args[0]} timed out after {GH_TIMEOUT}s")
    if done.returncode != 0:
        raise GhError(done.stderr.strip() or f"gh {args[0]} failed")
    return done.stdout


@functools.cache
def agent():
    try:
        found = json.loads(AGENT.read_text())
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"resolve.py: can't read {AGENT.name}: {e}")
    missing = [key for key in ("name", "mention", "logins") if not found.get(key)]
    if missing:
        sys.exit(f"resolve.py: {AGENT.name} has no {', '.join(missing)}")
    reviewer = found.get("reviewer")
    if reviewer and not all(reviewer.get(key) for key in ("name", "check", "logins")):
        sys.exit(f"resolve.py: {AGENT.name}'s reviewer needs a name, check and logins")
    return found


def comment_body():
    return f"{agent()['mention']} {COMMENT.read_text()}"


def graphql(query, owner, repo, number):
    out = gh("api", "graphql", "-f", f"query={query}", "-f", f"o={owner}", "-f", f"r={repo}", "-F", f"n={number}")
    return json.loads(out)["data"]["repository"]


# --- References ---------------------------------------------------------------


def origin():
    try:
        url = subprocess.run(
            ["git", "remote", "get-url", "origin"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", url)
    return (m.group(1), m.group(2)) if m else None


def parse(ref):
    m = re.fullmatch(r"https://github\.com/([^/]+)/([^/]+)/issues/(\d+)/?", ref)
    if m:
        return m.group(1), m.group(2), int(m.group(3))
    m = re.fullmatch(r"([\w.-]+)/([\w.-]+)#(\d+)", ref)
    if m:
        return m.group(1), m.group(2), int(m.group(3))
    here = origin()
    m = re.fullmatch(r"([\w.-]+)#(\d+)", ref)
    if m and here:
        return here[0], m.group(1), int(m.group(2))
    m = re.fullmatch(r"#?(\d+)", ref)
    if m and here:
        return here[0], here[1], int(m.group(1))
    sys.exit(f"resolve.py: can't read {ref!r}; write it as owner/repo#N")


class Issue:
    def __init__(self, ref):
        self.owner, self.repo, self.number = parse(ref)
        self.name = f"{self.owner}/{self.repo}#{self.number}"
        self.data, self.error = None, None
        try:
            found = graphql(ISSUE_QUERY, self.owner, self.repo, self.number)
            self.data = found and found["issue"]
        except GhError as e:
            self.error = str(e)
        if not self.data and not self.error:
            self.error = "not found"

    @property
    def title(self):
        return self.data["title"]

    @property
    def body(self):
        return self.data["body"] or ""

    @property
    def comments(self):
        return self.data["comments"]["nodes"]

    @property
    def pull_requests(self):
        return [node["url"] for node in self.data["closedByPullRequestsReferences"]["nodes"]]

    @property
    def labels(self):
        return {node["name"] for node in self.data["labels"]["nodes"]}

    @property
    def areas(self):
        return sorted(label for label in self.labels if label.startswith("area:"))

    def route(self, retry):
        if self.error:
            return UNREADABLE, [self.error]
        if self.data["state"] != "OPEN":
            return CLOSED, ["it is closed"]
        children = self.data["subIssues"]["totalCount"]
        if children:
            return PARENT, [f"it has {children} sub-issue{'' if children == 1 else 's'}, which carry its work"]

        started = [f"it already has an open pull request, {url}" for url in self.pull_requests]
        earlier = self.last_mention()
        if earlier is not None and not retry:
            started.append(
                f"it already has an {agent()['mention']} comment, {self.comments[earlier]['url']}; pass --retry to post again"
            )
        if started:
            return IN_FLIGHT, started

        unready = []
        if "agent-ready" not in self.labels:
            unready.append("it isn't labelled agent-ready")
        if not re.search(ACCEPTED_WHEN, self.body, re.M):
            unready.append("it has no Accepted when checklist")
        decisions = self.decisions()
        if decisions is not None:
            unready += [f"decision needed: {decision}" for decision in decisions]
        if unready:
            holds = self.holds()
            then = f"{LOCAL.lower()} ({'; '.join(holds)})" if holds else CLOUD.lower()
            return NOT_READY, unready + [f"then: {then}"]

        holds = self.holds()
        if holds:
            return LOCAL, holds
        return CLOUD, []

    def holds(self):
        rules = Rules.of(self.owner, self.repo)
        found = [f"labelled {label}" for label in rules.holds if label in self.labels]
        if len(self.areas) > 1:
            found.append(f"spans {len(self.areas)} areas ({', '.join(self.areas)})")
        return found

    def problems(self, retry):
        route, reasons = self.route(retry)
        if route == CLOUD:
            return []
        return reasons if route in (CLOSED, UNREADABLE) else [f"its route is {route.lower()}"] + reasons

    def decisions(self):
        m = re.search(r"^## Decisions needed\s*$(.*?)(?=^## |^<details>|\Z)", self.body, re.M | re.S)
        if not m:
            return None
        found = re.findall(r"^(?:[-*]|\d+\.)\s+\*\*(.+?)\*\*", m.group(1), re.M)
        return found or ["read the section, since its items aren't bold questions"]

    def last_mention(self):
        for i in range(len(self.comments) - 1, -1, -1):
            if (self.comments[i]["body"] or "").lstrip().startswith(agent()["mention"]):
                return i
        return None

    def notes(self):
        m = re.search(
            r"<summary>(?:Agent instructions|Implementation notes)</summary>(.*?)(?:</details>|\Z)", self.body, re.S
        )
        if not m:
            return {}
        parts = re.split(r"^\*\*([^*\n]+)\*\*\s*$", m.group(1), flags=re.M)
        return {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}

    def touched(self):
        m = re.search(r"^- Touches:(.*?)(?=^- |^\s*$|\Z)", self.body, re.M | re.S)
        if not m:
            return []
        return list(dict.fromkeys(re.findall(r"`([a-z][a-z0-9]*(?:-[a-z0-9]+)*)`", m.group(1))))

    def label_warnings(self):
        areas = Areas.of(self.owner, self.repo)
        labelled = set(self.areas)
        uncovered = []
        for crate in self.touched():
            if crate in SHARED_CRATES:
                continue
            owners = areas.owning(crate)
            if owners and not labelled & set(owners):
                uncovered.append(f"{crate} ({' or '.join(owners)})")
        if not uncovered:
            return []
        return [f"its Scope touches {', '.join(uncovered)}, which its area labels don't cover"]


# --- Repository rules ---------------------------------------------------------


class Rules:
    cache = {}

    def __init__(self, owner, repo):
        try:
            text = gh("api", "-H", "Accept: application/vnd.github.raw", f"repos/{owner}/{repo}/contents/AGENTS.md")
        except GhError:
            text = ""
        m = re.search(r"^## Issues\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
        self.section = m.group(1).strip() if m else ""
        self.holds = self.local_plan_labels()
        self.stop = self.stop_rule()

    @classmethod
    def of(cls, owner, repo):
        if (owner, repo) not in cls.cache:
            cls.cache[(owner, repo)] = cls(owner, repo)
        return cls.cache[(owner, repo)]

    def local_plan_labels(self):
        for line in self.section.splitlines():
            if "planned locally" in line:
                found = re.findall(r"`([^`]+)`", line)
                if found:
                    return found
        return DEFAULT_HOLDS

    def stop_rule(self):
        for paragraph in re.split(r"\n\s*\n", self.section):
            if re.search(r"\bdrift\b", paragraph, re.I):
                return " ".join(paragraph.split())
        return ""


# the crates each `area:` label's description names, for one repository
class Areas:
    cache = {}

    def __init__(self, owner, repo):
        try:
            labels = json.loads(gh("label", "list", "--repo", f"{owner}/{repo}", "--limit", "200", "--json", "name,description"))
        except GhError:
            labels = []
        self.tokens = {
            label["name"]: re.findall(r"[\w*-]+", label["description"] or "")
            for label in labels
            if label["name"].startswith("area:")
        }

    @classmethod
    def of(cls, owner, repo):
        if (owner, repo) not in cls.cache:
            cls.cache[(owner, repo)] = cls(owner, repo)
        return cls.cache[(owner, repo)]

    def owning(self, crate):
        return sorted(area for area, tokens in self.tokens.items() if any(names(token, crate) for token in tokens))


# a description names a crate outright, by a `prefix-*` wildcard, or by a `-suffix` shorthand after a full name
def names(token, crate):
    if len(token) > 2 and token.endswith("-*"):
        return crate.startswith(token[:-1])
    if len(token) > 2 and token.startswith("-"):
        return crate.endswith(token)
    return token == crate


# --- Board --------------------------------------------------------------------


def next_column(board):
    here = origin()
    if not here:
        sys.exit("resolve.py: `next` needs this checkout's origin remote on GitHub")
    owner, repo = here
    try:
        number = board or find_board(owner, repo)
        refs, cursor = [], None
        while True:
            args = ["api", "graphql", "-f", f"query={BOARD_QUERY}", "-f", f"o={owner}", "-F", f"n={number}"]
            if cursor:
                args += ["-f", f"c={cursor}"]
            items = json.loads(gh(*args))["data"]["organization"]["projectV2"]["items"]
            for item in items["nodes"]:
                content = item["content"] or {}
                if (item["status"] or {}).get("name") == NEXT_STATUS and content.get("state") == "OPEN":
                    source = content["repository"]
                    refs.append(f"{source['owner']['login']}/{source['name']}#{content['number']}")
            if not items["pageInfo"]["hasNextPage"]:
                return number, refs
            cursor = items["pageInfo"]["endCursor"]
    except GhError as e:
        sys.exit(f"resolve.py: can't read the board: {e}")


def find_board(owner, repo):
    boards = json.loads(gh("api", "graphql", "-f", f"query={BOARDS_QUERY}", "-f", f"o={owner}"))
    found = [
        board
        for board in boards["data"]["organization"]["projectsV2"]["nodes"]
        if not board["closed"] and re.search(rf"(?<![\w-]){re.escape(repo)}(?![\w-])", board["shortDescription"] or "")
    ]
    if len(found) != 1:
        titles = ", ".join(f"{board['number']} {board['title']}" for board in found) or "none"
        sys.exit(f"resolve.py: {len(found)} open boards name {repo} ({titles}); pass --board N")
    return found[0]["number"]


# --- Commands -----------------------------------------------------------------


def route(refs, retry, board):
    ranks = {}
    expanded = []
    for ref in refs:
        if ref == NEXT:
            number, column = next_column(board)
            print(f"Board {number}, {NEXT_STATUS} column: {len(column)} open issue{'' if len(column) == 1 else 's'}\n")
            for rank, name in enumerate(column, 1):
                ranks[name] = rank
            expanded += column
        else:
            expanded.append(ref)

    issues = [Issue(ref) for ref in dict.fromkeys(expanded)]
    routed = {name: [] for name in ROUTES}
    for issue in issues:
        found, reasons = issue.route(retry)
        routed[found].append((issue, reasons))

    for name in ROUTES:
        if not routed[name]:
            continue
        print(f"{name.upper()} ({len(routed[name])})")
        for issue, reasons in routed[name]:
            rank = f"{ranks[issue.name]}. " if issue.name in ranks else ""
            title = "" if issue.error else f"  {issue.title}"
            print(f"  {rank}{issue.name}{title}")
            for reason in reasons:
                print(f"      - {reason}")
            if name in (CLOUD, LOCAL, NOT_READY):
                for warning in issue.label_warnings():
                    print(f"      ! {warning}")
            if name == LOCAL:
                print(
                    f"      start: Draft a plan for {issue.name}. Once I approve it, the Git rule in AGENTS.md "
                    "is lifted for this issue, so say so in the plan."
                )
        print()

    cloud = [issue for issue, _ in routed[CLOUD]]
    for owner, repo in dict.fromkeys((issue.owner, issue.repo) for issue in cloud):
        rules = Rules.of(owner, repo)
        print(f"Stop rule in {owner}/{repo}'s AGENTS.md, on its default branch:")
        print(f"  {rules.stop or 'none found: AGENTS.md has no Issues section saying when an agent stops'}")
        print(f"  Labels it keeps for a local plan: {', '.join(rules.holds)}\n")

    for issue in cloud:
        notes = issue.notes()
        for heading in ("Scope", "Ordering"):
            if heading in notes:
                print(f"=== {issue.name}: {heading}\n{notes[heading]}\n")
        if "Scope" not in notes:
            print(f"=== {issue.name}: no Scope section, so read its body\n")
    return 1 if routed[UNREADABLE] else 0


def post(refs, retry, dry_run):
    if NEXT in refs:
        sys.exit("resolve.py: post takes only the issues the maintainer named, never `next`")
    skipped = 0
    for ref in refs:
        issue = Issue(ref)
        found = issue.problems(retry)
        if found:
            skipped += 1
            print(f"SKIPPED  {issue.name}")
            for problem in found:
                print(f"      - {problem}")
            continue
        if dry_run:
            print(f"WOULD POST  {issue.name}  {issue.title}")
            continue
        try:
            url = gh(
                "issue", "comment", str(issue.number), "--repo", f"{issue.owner}/{issue.repo}",
                "--body-file", "-", input=comment_body(),
            ).strip()
            print(f"POSTED  {issue.name}  {url}")
        except GhError as e:
            skipped += 1
            print(f"FAILED  {issue.name}  {e}")
    if dry_run:
        print(f"\n{comment_body()}")
    return 1 if skipped else 0


def replies(refs):
    waiting = 0
    for ref in refs:
        issue = Issue(ref)
        if issue.error:
            waiting += 1
            print(f"FAIL  {issue.name}  {issue.error}")
            continue
        mention = issue.last_mention()
        if mention is None:
            waiting += 1
            print(f"NONE  {issue.name}  no {agent()['mention']} comment")
            continue
        answers = [
            c for c in issue.comments[mention + 1 :]
            if c["author"] and c["author"]["login"] in agent()["logins"]
        ]
        if not answers:
            waiting += 1
            print(f"WAITING  {issue.name}  no reply from {agent()['name']} yet to {issue.comments[mention]['url']}")
            continue
        body = answers[0]["body"] or ""
        first = next((line.strip() for line in body.splitlines() if line.strip()), "")
        # without a known acknowledgement, a first reply can't be told apart from a finished one
        ack = agent().get("acknowledgement")
        state = "REPLIED" if not ack else "WORKING" if first.startswith(ack) else "DONE"
        print(f"{state}  {issue.name}  {first[:160]}")
        for url in sorted(set(re.findall(r"https://github\.com/[\w.-]+/[\w.-]+/pull/\d+", body))):
            print(f"      pull request: {url}")
    return 1 if waiting else 0


def prs(refs):
    for ref in refs:
        issue = Issue(ref)
        if issue.error:
            print(f"FAIL  {issue.name}  {issue.error}")
            continue
        if not issue.pull_requests:
            print(f"{issue.name}  no open pull request")
            continue
        for url in issue.pull_requests:
            owner, repo, number = re.search(r"github\.com/([^/]+)/([^/]+)/pull/(\d+)", url).groups()
            pr = graphql(PR_QUERY, owner, repo, int(number))["pullRequest"]
            ci, review = checks(pr)
            print(f"{issue.name}  pull request #{number}, {'draft' if pr['isDraft'] else 'ready for review'}")
            print(f"      {pr['url']}")
            print(f"      stale claims: {stale_claims(pr['body'])}")
            print(f"      Accepted when: {accepted_when(pr['body'])}")
            print(f"      CI: {ci}")
            reviewer = agent().get("reviewer")
            if reviewer:
                findings = sum(
                    1 for thread in pr["reviewThreads"]["nodes"]
                    if not thread["isResolved"] and author(thread["comments"]["nodes"]) in reviewer["logins"]
                )
                print(f"      {reviewer['name']}: {review}, {findings} open finding{'' if findings == 1 else 's'}")
            print(f"      review: {(pr['reviewDecision'] or 'none yet').lower().replace('_', ' ')}")
    return 0


def author(comments):
    return comments[0]["author"]["login"] if comments and comments[0]["author"] else ""


def checks(pr):
    commits = pr["commits"]["nodes"]
    rollup = commits[0]["commit"]["statusCheckRollup"] if commits else None
    counts = {"passed": 0, "failed": 0, "pending": 0, "skipped": 0}
    review_check = (agent().get("reviewer") or {}).get("check", "").lower()
    review = "not run"
    for context in rollup["contexts"]["nodes"] if rollup else []:
        if context["__typename"] == "CheckRun":
            name = context["name"]
            if context["status"] != "COMPLETED":
                result = "pending"
            elif context["conclusion"] == "SUCCESS":
                result = "passed"
            elif context["conclusion"] in ("NEUTRAL", "SKIPPED"):
                result = "skipped"
            else:
                result = "failed"
        else:
            name = context["context"]
            result = {"SUCCESS": "passed", "PENDING": "pending", "EXPECTED": "pending"}.get(context["state"], "failed")
        if review_check and review_check in name.lower():
            review = result
        else:
            counts[result] += 1
    ci = ", ".join(f"{n} {result}" for result, n in counts.items() if n) or "no checks"
    return ci, review


def stale_claims(body):
    # some agents put their own preamble before the description they were asked to write
    marker = agent().get("pr_body_marker")
    text = (body or "").split(marker, 1)[-1] if marker else (body or "")
    lines = [re.sub(r"[*`]", "", line).strip() for line in text.splitlines() if line.strip()]
    m = re.search(r"Stale claims:\s*(none|\d+)", " ".join(lines[:3]), re.I)
    if not m:
        return "MISSING, so the description doesn't open with a stale-claims line"
    if m.group(1).lower() in ("none", "0"):
        return "none"
    alert = []
    for line in lines:
        if not line.startswith(">"):
            break
        alert.append(line.lstrip(">").strip())
    bullets = [line[1:].strip() for line in alert if line.startswith("-")]
    return f"{m.group(1)}, read each one\n" + "\n".join(f"        - {bullet}" for bullet in bullets)


def accepted_when(body):
    m = re.search(r"^## Accepted when\s*$(.*?)(?=^## |\Z)", body or "", re.M | re.S)
    if not m:
        return "MISSING from the description"
    items = len(re.findall(r"^\s*[-*] ", m.group(1), re.M))
    return f"{items} item{'' if items == 1 else 's'} in the description"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("route", "post", "replies", "prs"):
        command = commands.add_parser(name)
        command.add_argument("refs", nargs="+", metavar="REF")
        if name in ("route", "post"):
            command.add_argument("--retry", action="store_true", help="post even where the agent was already mentioned")
        if name == "route":
            command.add_argument("--board", type=int, help="the board `next` reads, by project number")
        if name == "post":
            command.add_argument("--dry-run", action="store_true", help="show what would be posted, and post nothing")
    args = parser.parse_args()
    if args.command == "route":
        return route(args.refs, args.retry, args.board)
    if args.command == "post":
        return post(args.refs, args.retry, args.dry_run)
    if args.command == "replies":
        return replies(args.refs)
    return prs(args.refs)


if __name__ == "__main__":
    sys.exit(main())
