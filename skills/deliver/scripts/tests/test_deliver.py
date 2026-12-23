"""Offline tests for deliver.py: python3 -B -m unittest discover -s tests"""

import contextlib
import io
import json
import pathlib
import re
import sys
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
EXAMPLES = HERE.parent / "examples"
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True

import deliver  # noqa: E402


def load(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = deliver.main(list(argv))
    return code, out.getvalue(), err.getvalue()


def rows(result):
    return {r["slice"]: r for r in result["rows"]}


def kinds(findings):
    return [(f["kind"], f["ref"]) for f in findings]


def slice_of(plan, sid):
    return next(s for s in plan["slices"] if s["id"] == sid)


def phases(plan, **phase):
    for sid, value in phase.items():
        slice_of(plan, sid.replace("_", "-"))["phase"] = value
    return plan


class Schedule(unittest.TestCase):
    def test_plan_only_dispatches_nothing(self):
        result = deliver.schedule(load("minimal.plan.json"), plan_only=True)
        statuses = [r["status"] for r in result["rows"]]
        self.assertEqual(result["mode"], "plan-only (provisional)")
        self.assertNotIn("dispatch", statuses)
        self.assertIn("ready (provisional: not dispatched)", statuses)

    def test_authorized_dispatch(self):
        by = rows(deliver.schedule(load("minimal.plan.json")))
        self.assertEqual(by["fix"]["status"], "dispatch")
        self.assertEqual(by["adopt"]["status"], "dispatch")
        self.assertIn("start needs first-build", by["bench"]["reasons"])
        self.assertIn("conflict: engine:Cargo.lock held by fix", by["docs"]["reasons"])

    def test_no_implicit_authorization(self):
        plan = load("minimal.plan.json")
        plan["authorizations"] = {}
        by = rows(deliver.schedule(plan))
        self.assertEqual(by["fix"]["status"], "ready, needs 'merge' authorization")

    def test_unknown_classification_never_dispatches(self):
        plan = load("minimal.plan.json")
        slice_of(plan, "docs")["conflicts"] = []
        by = rows(deliver.schedule(plan))
        self.assertEqual(by["docs"]["status"], "ready, needs classification")

    def test_land_gate(self):
        plan = phases(load("minimal.plan.json"), bench="green")
        plan["milestones"][0].update(met=True, evidence=["https://example.invalid/1"])
        self.assertEqual(rows(deliver.schedule(plan))["bench"]["reasons"],
                         ["land needs adopt"])

    def test_evidence_needs_verified(self):
        plan = phases(load("minimal.plan.json"), adopt="landed", bench="landed")
        plan["milestones"][0].update(met=True, evidence=["https://example.invalid/1"])
        self.assertEqual(rows(deliver.schedule(plan))["bench"]["reasons"],
                         ["evidence needs adopt"])

    def test_disk_budget(self):
        plan = load("minimal.plan.json")
        plan["budget"] = {"disk_gb": 12}
        by = rows(deliver.schedule(plan))
        self.assertIn("budget: disk limit reached", by["adopt"]["reasons"])

    def test_outcome_520_example(self):
        result = deliver.schedule(load("outcome-520.plan.json"), plan_only=True)
        self.assertEqual(rows(result)["bench"]["reasons"], ["start needs pilot"])
        self.assertEqual(result["not_scheduled"],
                         ["consumer", "sandbox", "terminal", "adopt-commit"])
        self.assertEqual(result["open_required"], ["count", "pilot", "bench", "replay"])


class Milestones(unittest.TestCase):
    # R1: milestones gate only a start, need evidence when met, and need
    # permission from both the Outcome and the issue.
    def assertInvalid(self, plan, fragment):
        with self.assertRaises(deliver.Invalid) as caught:
            deliver.validate(plan)
        self.assertIn(fragment, str(caught.exception))

    def test_milestone_cannot_gate_landing(self):
        plan = load("minimal.plan.json")
        plan["deps"][2]["needs"] = "first-build"
        self.assertInvalid(plan, "a milestone can gate only a start")

    def test_met_needs_evidence(self):
        plan = load("minimal.plan.json")
        plan["milestones"][0]["met"] = True
        self.assertInvalid(plan, "met needs recorded evidence")

    def test_evidenced_start(self):
        plan = load("minimal.plan.json")
        plan["milestones"][0].update(met=True, evidence=["https://example.invalid/1"])
        slice_of(plan, "bench")["revision"] = "base-b1"
        self.assertEqual(rows(deliver.schedule(plan))["bench"]["status"], "dispatch")

    # R4: unmet milestone requirements are in scope and in cycle checks.
    def test_scope_follows_unmet_milestone(self):
        plan = load("minimal.plan.json")
        plan["milestones"][0]["requires"] = ["fix"]
        plan["milestones"].append({"id": "outcome", "title": "g", "met": False,
                                   "requires": ["bench"]})
        self.assertEqual(deliver.scope(plan, "outcome"), {"bench", "fix", "adopt"})
        result = deliver.schedule(plan, milestone="outcome")
        self.assertEqual(rows(result)["fix"]["status"], "dispatch")

    def test_milestone_requirement_cycle(self):
        plan = load("minimal.plan.json")
        plan["milestones"][0]["requires"] = ["bench"]
        self.assertInvalid(plan, "cycle")

    def test_milestone_scope_excludes_evidence(self):
        result = deliver.schedule(load("outcome-520.plan.json"), plan_only=True,
                                  milestone="baseline")
        self.assertEqual(sorted(rows(result)), ["bench", "count", "pilot"])
        self.assertEqual(result["milestone"]["unlanded"], ["pilot", "bench"])
        with self.assertRaises(deliver.Invalid):
            deliver.schedule(load("outcome-520.plan.json"), milestone="no-such-milestone")


class Resources(unittest.TestCase):
    # R2: waiting work holds no slot; prerequisites go first; deadlocks surface.
    def test_prerequisite_first_with_one_slot(self):
        plan = load("minimal.plan.json")
        plan["budget"] = {"parallel": 1, "disk_gb": 30}
        phases(plan, fix="planned")
        slice_of(plan, "fix")["priority"] = 9
        by = rows(deliver.schedule(plan))
        self.assertEqual(by["fix"]["status"], "dispatch")
        self.assertIn("budget: parallel limit reached", by["adopt"]["reasons"])

    def test_waiting_frees_slot(self):
        plan = load("minimal.plan.json")
        plan["budget"] = {"parallel": 1, "disk_gb": 30}
        phases(plan, fix="planned", adopt="reviewed")
        self.assertEqual(rows(deliver.schedule(plan))["fix"]["status"], "dispatch")

    def test_outcome_520_resource_deadlock(self):
        plan = load("outcome-520.plan.json")
        phases(plan, count="planned", pilot="reviewed", bench="green")
        plan["authorizations"] = {"code": ["count"], "merge": ["pilot"], "land": ["bench"]}
        result = deliver.schedule(plan)
        self.assertIn("budget: disk limit reached", rows(result)["count"]["reasons"])
        self.assertEqual(rows(result)["bench"]["reasons"], ["start needs pilot"])
        self.assertIn("resource deadlock: count needs disk held by bench, pilot,"
                      " which wait on count", result["decisions"])
        plan["budget"]["disk_gb"] = 50
        slice_of(plan, "count")["revision"] = "base-c1"
        self.assertEqual(rows(deliver.schedule(plan))["count"]["status"], "dispatch")

    # R6: unknown disk blocks under a limit; plan-only reserves.
    def test_unknown_disk_blocks(self):
        plan = load("minimal.plan.json")
        del slice_of(plan, "adopt")["estimate"]["disk_gb"]
        self.assertIn("budget: disk estimate unknown",
                      rows(deliver.schedule(plan))["adopt"]["reasons"])
        plan = load("minimal.plan.json")
        del slice_of(plan, "fix")["estimate"]["disk_gb"]
        self.assertIn("budget: disk in use unknown for fix",
                      rows(deliver.schedule(plan))["adopt"]["reasons"])

    def test_plan_only_reserves(self):
        plan = load("minimal.plan.json")
        plan["budget"] = {"parallel": 1}
        phases(plan, fix="landed")
        slice_of(plan, "docs")["required"] = True
        by = rows(deliver.schedule(plan, plan_only=True))
        ready = [sid for sid in ("adopt", "docs")
                 if by[sid]["status"].startswith("ready (provisional")]
        self.assertEqual(len(ready), 1)


class CriticalPath(unittest.TestCase):
    # R5: gates don't add the dependant's hours serially; critical work first.
    def test_minimal(self):
        self.assertEqual(deliver.critical_path(load("minimal.plan.json")),
                         {"path": ["bench"], "hours": 6.0, "unestimated": []})

    def test_nothing_in_scope(self):
        # optional slices nothing needs are never on the critical path
        plan = load("minimal.plan.json")
        plan.update(authorizations={}, milestones=[], deps=[])
        for s in plan["slices"]:
            s.update(required=False, phase="todo")
        result = deliver.schedule(plan)
        self.assertEqual(result["not_scheduled"], ["fix", "adopt", "bench", "docs"])
        self.assertEqual(result["critical_path"],
                         {"path": [], "hours": 0.0, "unestimated": []})

    def test_start_edge_serializes(self):
        # bench may not start before pilot lands; count overlaps pilot
        plan = load("outcome-520.plan.json")
        cp = deliver.critical_path(plan, deliver.scope(plan, "baseline"))
        self.assertEqual((cp["path"], cp["hours"]), (["pilot", "bench"], 14.0))

    def test_waiting_phases_have_no_own_hours(self):
        plan = phases(load("outcome-520.plan.json"), count="planned", pilot="reviewed",
                      bench="green")
        cp = deliver.critical_path(plan, deliver.scope(plan, "baseline"))
        self.assertEqual((cp["path"], cp["hours"]), (["count", "pilot", "bench"], 4.0))

    def test_critical_before_priority(self):
        plan = load("minimal.plan.json")
        plan["budget"] = {"parallel": 1}
        phases(plan, fix="landed", adopt="landed", bench="planned")
        docs = slice_of(plan, "docs")
        docs.update(required=True, priority=0, conflicts=[])
        plan["milestones"][0].update(met=True, evidence=["https://example.invalid/1"])
        plan["authorizations"]["code"].append("bench")
        slice_of(plan, "bench")["revision"] = "base-b1"
        by = rows(deliver.schedule(plan))
        self.assertEqual(by["bench"]["status"], "dispatch")
        self.assertIn("budget: parallel limit reached", by["docs"]["reasons"])


class Invalid(unittest.TestCase):
    def assertInvalid(self, mutate, fragment):
        plan = load("minimal.plan.json")
        mutate(plan)
        with self.assertRaises(deliver.Invalid) as caught:
            deliver.validate(plan)
        self.assertIn(fragment, str(caught.exception))

    def test_cycle(self):
        self.assertInvalid(lambda p: p["deps"].append(
            {"slice": "fix", "needs": "bench", "kind": "land"}), "cycle")

    def test_unknown_kind(self):
        self.assertInvalid(lambda p: p["deps"][0].update(kind="soft"), "kind must be")

    def test_unknown_key(self):
        self.assertInvalid(lambda p: p["slices"][0].update(run="rm -rf /"), "unknown key 'run'")

    def test_duplicate_owner(self):
        self.assertInvalid(lambda p: p["slices"][1]["issues"].append("acme/engine#11"),
                           "already owned")

    def test_cross_repo_slice(self):
        self.assertInvalid(lambda p: p["slices"][0]["issues"].append("acme/adapters#22"),
                           "outside repo")

    def test_unselected_issue(self):
        self.assertInvalid(lambda p: p["slices"][0]["issues"].append("acme/engine#99"),
                           "not in the current Outcome selection")

    def test_unassigned_selection(self):
        self.assertInvalid(lambda p: p["selection"]["issues"].append("acme/engine#98"),
                           "has no slice")

    def test_wildcard_authorization(self):
        self.assertInvalid(lambda p: p["authorizations"].update(land=["*"]), "unknown slice")

    def test_bad_phase_and_required(self):
        def mutate(p):
            p["slices"][0]["phase"] = "merged"
            p["slices"][0]["required"] = 1
        self.assertInvalid(mutate, "phase must be")
        self.assertInvalid(mutate, "required must be")

    # R7: bad shapes are input errors, never tracebacks.
    def test_bad_shapes_exit_2(self):
        mutations = [
            lambda p: p["slices"][0].pop("phase"),
            lambda p: p.update(milestones=3),
            lambda p: p.update(slices={"id": "x"}),
            lambda p: p["slices"][0].update(issues="acme/engine#11"),
            lambda p: p["slices"][0].update(id=["x"]),
            lambda p: p["deps"].append({"slice": ["x"], "needs": {}, "kind": 1}),
            lambda p: p["selection"].update(project_items=["x"]),
            lambda p: p.update(selection=None),
            lambda p: p["slices"][0].update(conflicts=None),
            lambda p: p.update(deps=None),
            lambda p: p["slices"][0].update(dispatch=None),
            lambda p: p["slices"][0].update(counters={"pushes": 1.5}),
            lambda p: p["authorizations"].update(code=None),
        ]
        for mutate in mutations:
            plan = load("minimal.plan.json")
            mutate(plan)
            path = HERE / "_bad.json"
            try:
                path.write_text(json.dumps(plan), encoding="utf-8")
                code, _, err = run("schedule", str(path))
            finally:
                path.unlink()
            self.assertEqual(code, 2, err)
            self.assertNotIn("Traceback", err)

    def test_budget_numbers(self):
        # a non-finite budget would disable its limit; slots are whole
        for budget in ({"disk_gb": float("nan")}, {"disk_gb": float("inf")},
                       {"parallel": 1.5}, {"parallel": -1}):
            self.assertInvalid(lambda p: p.update(budget=budget), "budget")

    def test_cli_rejects_missing_file(self):
        code, _, err = run("schedule", str(HERE / "missing.json"))
        self.assertEqual(code, 2)
        self.assertIn("invalid input", err)


class Reconcile(unittest.TestCase):
    def test_findings(self):
        findings = deliver.reconcile(load("minimal.plan.json"), load("minimal.snapshot.json"))
        self.assertEqual(kinds(findings), [
            ("unmodelled-blocker", "acme/adapters#22"),
            ("closed-early", "acme/engine#11"),
            ("joined", "acme/engine#14"),
        ])

    def test_cli_exit_code(self):
        code, out, _ = run("reconcile", str(EXAMPLES / "minimal.plan.json"),
                           str(EXAMPLES / "minimal.snapshot.json"))
        self.assertEqual(code, 1)
        self.assertIn("[joined] acme/engine#14", out)

    # R3: identity, Outcome state and blocker coverage.
    def snap(self, **source):
        snap = load("minimal.snapshot.json")
        snap["source"].update(source)
        return snap

    def test_other_or_closed_outcome(self):
        plan = load("minimal.plan.json")
        found = kinds(deliver.reconcile(plan, self.snap(ref="acme/engine#99")))
        self.assertIn(("other-outcome", None), found)
        found = kinds(deliver.reconcile(plan, self.snap(state="CLOSED")))
        self.assertIn(("outcome-closed", None), found)

    def test_evidence_edge_does_not_cover_blocker(self):
        plan = load("minimal.plan.json")
        plan["deps"].append({"slice": "bench", "needs": "docs", "kind": "evidence"})
        found = kinds(deliver.reconcile(plan, load("minimal.snapshot.json")))
        self.assertIn(("unmodelled-blocker", "acme/adapters#22"), found)

    def test_landing_only_blocker(self):
        # an open GitHub blocker gates the claim, so a land edge never covers it
        plan = load("minimal.plan.json")
        plan["deps"].append({"slice": "bench", "needs": "docs", "kind": "land"})
        landing_only = ("landing-only-blocker", "acme/adapters#22")
        self.assertIn(landing_only, kinds(deliver.reconcile(plan, load("minimal.snapshot.json"))))
        plan["deps"].append({"slice": "bench", "needs": "docs", "kind": "start"})
        found = kinds(deliver.reconcile(plan, load("minimal.snapshot.json")))
        self.assertNotIn(landing_only, found)
        self.assertNotIn(("unmodelled-blocker", "acme/adapters#22"), found)

    def test_bad_snapshot_shapes(self):
        mutations = [
            lambda s: s.update(issues=None),
            lambda s: s.update(source=[]),
            lambda s: s["issues"][1].update(blocked_by=None),
            lambda s: s["issues"][1].update(blocked_by=[{"ref": 5}]),
            lambda s: s["issues"][1].update(project={}),
            lambda s: s["issues"][1].update(state=None),
            lambda s: s["issues"][1]["blocked_by"][0].update(state="open"),
            lambda s: s["issues"].append(dict(s["issues"][0], state="OPEN")),
            lambda s: s["source"].pop("ref"),
            lambda s: s["source"].update(state="closed"),
        ]
        for mutate in mutations:
            snap = load("minimal.snapshot.json")
            mutate(snap)
            path = HERE / "_bad.json"
            try:
                path.write_text(json.dumps(snap), encoding="utf-8")
                code, _, err = run("reconcile", str(EXAMPLES / "minimal.plan.json"), str(path))
            finally:
                path.unlink()
            self.assertEqual(code, 2, err)
            self.assertNotIn("Traceback", err)


def node(repo, number, state="OPEN", blockers=(), more=False):
    return {"number": number, "title": f"t{number}", "state": state, "stateReason": None,
            "url": f"https://example.invalid/{number}",
            "repository": {"nameWithOwner": repo},
            "blockedBy": {"pageInfo": {"hasNextPage": more, "endCursor": "b1"},
                          "nodes": [{"number": n, "state": "OPEN",
                                     "repository": {"nameWithOwner": repo}} for n in blockers]},
            "projectItems": {"pageInfo": {"hasNextPage": False}, "nodes": [
                {"id": f"PVTI_{number}", "project": {"number": 3, "owner": {"login": "acme"}},
                 "status": {"name": "Todo"}, "priority": None}]}}


class Snapshot(unittest.TestCase):
    def test_paginates_sub_issues_and_blockers(self):
        calls = []

        def fake(query, variables):
            calls.append(variables)
            if "subIssues" in query:
                first = variables["after"] is None
                return {"repository": {"issue": {
                    "number": 10, "title": "outcome", "state": "OPEN", "url": "u",
                    "issueType": {"name": "Outcome"}, "subIssuesSummary": {"total": 2},
                    "subIssues": {"pageInfo": {"hasNextPage": first, "endCursor": "p1"},
                                  "nodes": [node("acme/engine", 11, blockers=[1], more=True)]
                                  if first else [node("acme/engine", 12)]}}}}
            return {"repository": {"issue": {"blockedBy": {
                "pageInfo": {"hasNextPage": False, "endCursor": None},
                "nodes": [{"number": 2, "state": "CLOSED",
                           "repository": {"nameWithOwner": "acme/engine"}}]}}}}

        snap = deliver.snapshot_outcome("acme/engine#10", run=fake)
        self.assertEqual([i["ref"] for i in snap["issues"]], ["acme/engine#11", "acme/engine#12"])
        self.assertEqual(snap["issues"][0]["blocked_by"],
                         [{"ref": "acme/engine#1", "state": "OPEN"},
                          {"ref": "acme/engine#2", "state": "CLOSED"}])
        self.assertEqual(snap["issues"][0]["project"][0]["item"], "PVTI_11")
        self.assertEqual(len(calls), 3)
        self.assertNotIn("body", json.dumps(snap))
        deliver.validate_snapshot(snap)

    def test_bad_ref_never_calls_gh(self):
        def fail(*_):
            raise AssertionError("gh called")
        with self.assertRaises(deliver.Invalid):
            deliver.snapshot_outcome("acme/engine#1; rm -rf ~", run=fail)

    def test_non_outcome_refused(self):
        reply = {"repository": {"issue": {
            "number": 695, "title": "t", "state": "OPEN", "url": "u",
            "issueType": {"name": "Bug"}, "subIssuesSummary": {"total": 0},
            "subIssues": {"pageInfo": {"hasNextPage": False}, "nodes": []}}}}
        with self.assertRaises(deliver.Invalid):
            deliver.snapshot_outcome("acme/engine#695", run=lambda q, v: reply)

    def test_incomplete_membership(self):
        reply = {"repository": {"issue": {
            "number": 10, "title": "t", "state": "OPEN", "url": "u",
            "issueType": {"name": "Outcome"}, "subIssuesSummary": {"total": 3},
            "subIssues": {"pageInfo": {"hasNextPage": False},
                          "nodes": [node("acme/engine", 11)]}}}}
        with self.assertRaises(RuntimeError) as caught:
            deliver.snapshot_outcome("acme/engine#10", run=lambda q, v: reply)
        self.assertIn("read 1 sub-issues, GitHub reports 3", str(caught.exception))

    def test_duplicate_child(self):
        # two entries for one child must not satisfy a total of two
        reply = {"repository": {"issue": {
            "number": 10, "title": "t", "state": "OPEN", "url": "u",
            "issueType": {"name": "Outcome"}, "subIssuesSummary": {"total": 2},
            "subIssues": {"pageInfo": {"hasNextPage": False},
                          "nodes": [node("acme/engine", 11), node("acme/engine", 11)]}}}}
        with self.assertRaises(RuntimeError) as caught:
            deliver.snapshot_outcome("acme/engine#10", run=lambda q, v: reply)
        self.assertIn("listed a sub-issue twice", str(caught.exception))

    def test_stalled_cursor(self):
        reply = {"repository": {"issue": {
            "number": 10, "title": "t", "state": "OPEN", "url": "u",
            "issueType": {"name": "Outcome"}, "subIssuesSummary": {"total": 9},
            "subIssues": {"pageInfo": {"hasNextPage": True, "endCursor": "p1"},
                          "nodes": [node("acme/engine", 11)]}}}}
        with self.assertRaises(RuntimeError) as caught:
            deliver.snapshot_outcome("acme/engine#10", run=lambda q, v: reply)
        self.assertIn("did not advance", str(caught.exception))

    def test_malformed_nested_shapes(self):
        good = {"repository": {"issue": {
            "number": 10, "title": "t", "state": "OPEN", "url": "u",
            "issueType": {"name": "Outcome"}, "subIssuesSummary": {"total": 1},
            "subIssues": {"pageInfo": {"hasNextPage": False},
                          "nodes": [node("acme/engine", 11)]}}}}
        for path, value in ((("repository", "issue"), []),
                            (("repository", "issue", "subIssues", "nodes"), {}),
                            (("repository", "issue", "subIssues", "nodes", 0), "x"),
                            (("repository", "issue", "subIssues", "nodes", 0, "state"), "open"),
                            (("repository", "issue", "subIssuesSummary", "total"), "1"),
                            (("repository", "issue", "subIssues", "nodes", 0,
                              "projectItems", "nodes", 0, "status"), ["Todo"])):
            reply = replaced(good, path, value)
            with self.subTest(path=path):
                with self.assertRaises(RuntimeError):
                    deliver.snapshot_outcome("acme/engine#10", run=lambda q, v: reply)

    def test_changing_pages(self):
        # every page must name the requested Outcome in one state and total
        def page(after, state="OPEN", total=2, number=10):
            first = after is None
            return {"repository": {"issue": {
                "number": number, "title": "t", "state": state, "url": "u",
                "issueType": {"name": "Outcome"}, "subIssuesSummary": {"total": total},
                "subIssues": {"pageInfo": {"hasNextPage": first, "endCursor": "p1"},
                              "nodes": [node("acme/engine", 11 if first else 12)]}}}}
        for changed in ({"state": "CLOSED"}, {"total": 3}, {"number": 11}):
            with self.subTest(changed=changed):
                with self.assertRaises(RuntimeError):
                    deliver.snapshot_outcome("acme/engine#10", run=lambda q, v: page(
                        v["after"], **(changed if v["after"] else {})))
        single = page(None, total=1, number=11)
        single["repository"]["issue"]["subIssues"]["pageInfo"]["hasNextPage"] = False
        with self.assertRaises(RuntimeError) as caught:
            deliver.snapshot_outcome("acme/engine#10", run=lambda q, v: single)
        self.assertIn("returned issue #11", str(caught.exception))
        self.assertEqual(len(deliver.snapshot_outcome(
            "acme/engine#10", run=lambda q, v: page(v["after"]))["issues"]), 2)

    def test_emitted_refs(self):
        # a reply the offline validator would refuse never leaves snapshot
        numbered_zero = node("acme/engine", 0)
        odd_reason = dict(node("acme/engine", 11), stateReason=5)
        for child in (numbered_zero, odd_reason):
            reply = {"repository": {"issue": {
                "number": 10, "title": "t", "state": "OPEN", "url": "u",
                "issueType": {"name": "Outcome"}, "subIssuesSummary": {"total": 1},
                "subIssues": {"pageInfo": {"hasNextPage": False}, "nodes": [child]}}}}
            done = mock.Mock(returncode=0, stdout=json.dumps({"data": reply}), stderr="")
            with mock.patch.object(deliver.subprocess, "run", return_value=done):
                code, out, err = run("snapshot", "acme/engine#10")
            self.assertEqual((code, out), (3, ""), err)
            self.assertNotIn("Traceback", err)

    def test_reply_sweep(self):
        # every nested field of a reply, replaced by each malformed value,
        # is read or refused as exit 2 or 3; nothing else escapes
        good = {"repository": {"issue": {
            "number": 10, "title": "t", "state": "OPEN", "url": "u",
            "issueType": {"name": "Outcome"}, "subIssuesSummary": {"total": 1},
            "subIssues": {"pageInfo": {"hasNextPage": False},
                          "nodes": [node("acme/engine", 11, blockers=[3])]}}}}
        for path in paths(good):
            for value in BAD_VALUES:
                reply = replaced(good, path, value)
                try:
                    deliver.snapshot_outcome("acme/engine#10", run=lambda q, v: reply)
                except (RuntimeError, deliver.Invalid):
                    pass
                except Exception as err:  # noqa: BLE001
                    self.fail(f"{list(path)} = {value!r}: {type(err).__name__}: {err}")

    def test_missing_objects_are_runtime_errors(self):
        with self.assertRaises(RuntimeError):
            deliver.snapshot_outcome("acme/engine#10", run=lambda q, v: {"repository": None})

    def test_cli_exit_3_without_gh(self):
        with mock.patch.object(deliver.subprocess, "run", side_effect=FileNotFoundError(2, "No such file")):
            code, _, err = run("snapshot", "acme/engine#10")
        self.assertEqual(code, 3)
        self.assertIn("cannot run gh", err)
        self.assertNotIn("Traceback", err)

    def test_cli_exit_3_on_non_object_json(self):
        done = mock.Mock(returncode=0, stdout='[1, 2]', stderr="")
        with mock.patch.object(deliver.subprocess, "run", return_value=done):
            code, _, err = run("snapshot", "acme/engine#10")
        self.assertEqual(code, 3)
        self.assertIn("not an object", err)
        self.assertNotIn("Traceback", err)

    def test_cli_exit_3_on_null_issue(self):
        done = mock.Mock(returncode=0, stdout='{"data": {"repository": null}}', stderr="")
        with mock.patch.object(deliver.subprocess, "run", return_value=done):
            code, _, err = run("snapshot", "acme/engine#10")
        self.assertEqual(code, 3)
        self.assertNotIn("Traceback", err)

    def test_cli_exit_2_on_non_outcome(self):
        reply = json.dumps({"data": {"repository": {"issue": {
            "number": 695, "title": "t", "state": "OPEN", "url": "u",
            "issueType": {"name": "Bug"}, "subIssuesSummary": {"total": 0},
            "subIssues": {"pageInfo": {"hasNextPage": False}, "nodes": []}}}}})
        done = mock.Mock(returncode=0, stdout=reply, stderr="")
        with mock.patch.object(deliver.subprocess, "run", return_value=done):
            code, _, err = run("snapshot", "acme/engine#695")
        self.assertEqual(code, 2)
        self.assertIn("not an Outcome", err)


BAD_VALUES = (None, {}, [], [{}], [None], "x", 1, -1, True)


def paths(value, prefix=()):
    """Every nested path in a JSON value, containers included."""
    yield prefix
    if isinstance(value, dict):
        for key, child in value.items():
            yield from paths(child, prefix + (key,))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from paths(child, prefix + (i,))


def replaced(doc, path, value):
    doc = json.loads(json.dumps(doc))
    if not path:
        return value
    target = doc
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return doc


class Sweep(unittest.TestCase):
    # R7: every nested field of the examples, replaced by each malformed
    # value, is either still valid or refused as input; nothing else escapes.
    def sweep(self, doc, check):
        for path in paths(doc):
            for value in BAD_VALUES:
                try:
                    check(replaced(doc, path, value))
                except deliver.Invalid:
                    pass
                except Exception as err:  # noqa: BLE001
                    self.fail(f"{list(path)} = {value!r}: {type(err).__name__}: {err}")

    def test_plans(self):
        for name in ("minimal.plan.json", "outcome-520.plan.json"):
            with self.subTest(name):
                self.sweep(load(name), deliver.schedule)
                self.sweep(load(name), lambda p: deliver.schedule(
                    p, plan_only=True, milestone="baseline" if "520" in name else None))
        recorded = load("minimal.plan.json")
        recorded["limits"] = {"pushes": 8}
        slice_of(recorded, "fix").update(
            revision="tree-a", hold="decision D1", counters={"review_rounds": 2},
            dispatch={"op": "merge", "input": "tree-a", "owner": "o",
                      "expected": "e", "status": "sent", "at": "t", "ref": "r"})
        deliver.validate(recorded)
        self.sweep(recorded, deliver.schedule)

    def test_snapshot(self):
        plan = load("minimal.plan.json")
        self.sweep(load("minimal.snapshot.json"), lambda s: deliver.reconcile(plan, s))
        self.sweep(plan, lambda p: deliver.reconcile(p, load("minimal.snapshot.json")))

    def test_reported_shapes(self):
        for mutate in (
            lambda p: slice_of(p, "bench").update(dispatch={"op": ["merge"], "input": "x",
                                                            "owner": "o", "expected": "e",
                                                            "status": "sent"}),
            lambda p: slice_of(p, "bench").update(issues=None),
            lambda p: p["deps"][-1].update(needs={}),
        ):
            plan = load("outcome-520.plan.json")
            mutate(plan)
            path = HERE / "_bad.json"
            try:
                path.write_text(json.dumps(plan), encoding="utf-8")
                code, _, err = run("schedule", str(path))
            finally:
                path.unlink()
            self.assertEqual(code, 2, err)


class Scope(unittest.TestCase):
    # optional slices nothing needs are neither held, prompted, dispatched
    # nor reserved; unknown, granted, started and prerequisite ones stay
    def test_required_only_grants(self):
        plan = load("outcome-520.plan.json")
        plan["authorizations"] = {"claim": ["count", "pilot", "bench", "replay"]}
        for plan_only in (True, False):
            result = deliver.schedule(plan, plan_only=plan_only)
            self.assertNotIn("sandbox", rows(result))
            self.assertFalse([r for r in result["rows"] if "authorization" in r["status"]])
            self.assertEqual(rows(result)["settings"]["status"], "ready, needs classification")

    def test_kept_optional_slices(self):
        plan = load("outcome-520.plan.json")
        plan["authorizations"] = {"code": ["adopt-commit"]}
        phases(plan, sandbox="implementing")
        slice_of(plan, "sandbox")["estimate"] = {"hours": 1, "disk_gb": 2}
        plan["deps"].append({"slice": "bench", "needs": "terminal", "kind": "land"})
        deliver.validate(plan)
        kept = deliver.in_scope(plan)
        self.assertTrue({"adopt-commit", "sandbox", "terminal"} <= kept)
        self.assertNotIn("consumer", kept)
        self.assertNotIn("consumer", rows(deliver.schedule(plan)))


class Integration(unittest.TestCase):
    # a landed predecessor alone never clears an integration edge
    def plan(self, **adopt):
        plan = phases(load("minimal.plan.json"), fix="landed", adopt="reviewed")
        plan["authorizations"]["merge"] = ["adopt"]
        slice_of(plan, "adopt").update(adopt)
        return plan

    def test_needs_merged_revision(self):
        self.assertEqual(rows(deliver.schedule(self.plan()))["adopt"]["reasons"],
                         ["integration needs fix's merged revision recorded"])

    def test_needs_retest_of_that_revision(self):
        plan = self.plan()
        slice_of(plan, "fix")["merged"] = "a" * 40
        # evidence binds the predecessor commit and the dependant's revision
        for stale in ({}, {"fix": {"commit": "b" * 40, "revision": "base-a1"}},
                      {"fix": {"commit": "a" * 40, "revision": "tree-old"}}):
            slice_of(plan, "adopt")["retested"] = stale
            row = rows(deliver.schedule(plan))["adopt"]
            self.assertEqual((row["status"], row["op"], row["key"]),
                             ("dispatch", "retest", "adopt:retest:base-a1+fix@" + "a" * 40))
        slice_of(plan, "adopt")["retested"] = {"fix": {"commit": "a" * 40,
                                                       "revision": "base-a1"}}
        row = rows(deliver.schedule(plan))["adopt"]
        self.assertEqual((row["status"], row["op"]), ("dispatch", "merge"))
        # a retest needs the dependant's revision before it can be sent
        del slice_of(plan, "adopt")["revision"]
        del slice_of(plan, "adopt")["retested"]
        row = rows(deliver.schedule(plan))["adopt"]
        self.assertEqual((row["status"], row["op"]), ("blocked", "retest"))

    def test_retest_is_the_next_action(self):
        # a blocked retest is the supervisor's to dispatch, not a pause
        plan = self.plan()
        phases(plan, bench="verified", docs="verified")
        slice_of(plan, "fix").update(phase="verified", merged="a" * 40)
        plan["milestones"][0].update(met=True, evidence=["acme/adapters#22"])
        self.assertEqual(deliver.schedule(plan)["state"], "advance")
        slice_of(plan, "fix")["phase"] = "submitted"
        del slice_of(plan, "fix")["merged"]
        self.assertEqual(deliver.schedule(plan)["state"], "waiting")

    def test_merged_only_once_landed(self):
        plan = load("minimal.plan.json")
        slice_of(plan, "fix")["merged"] = "a" * 40
        with self.assertRaises(deliver.Invalid):
            deliver.validate(plan)


class Evidence(unittest.TestCase):
    # placeholders never unlock work
    def test_placeholders_refused(self):
        for evidence in (["[unknown]"], ["TBD"], ["see above"], ["http://x"]):
            plan = load("minimal.plan.json")
            plan["milestones"][0].update(met=True, evidence=evidence)
            with self.assertRaises(deliver.Invalid, msg=evidence):
                deliver.validate(plan)
        plan = load("minimal.plan.json")
        plan["milestones"][0].update(met=True, evidence=["acme/engine#11"])
        slice_of(plan, "bench")["revision"] = "base-b1"
        self.assertEqual(rows(deliver.schedule(plan))["bench"]["reasons"], [])


class Membership(unittest.TestCase):
    # membership is the Outcome's native sub-issues: nothing else joins
    def test_plan_needs_an_outcome(self):
        plan = load("minimal.plan.json")
        del plan["outcome"]
        with self.assertRaises(deliver.Invalid):
            deliver.validate(plan)

    def test_removed_member_holds_writes(self):
        plan = load("outcome-520.plan.json")
        snap = {"schema": "deliver-snapshot/1",
                "source": {"kind": "outcome", "ref": "acme/engine#520", "state": "OPEN"},
                "issues": [{"ref": ref, "state": "OPEN"} for ref in plan["selection"]["issues"]
                           if ref != "acme/engine#695"]}
        self.assertEqual(kinds(deliver.reconcile(plan, snap)), [("left", "acme/engine#695")])

    def test_stale_resume(self):
        plan = load("outcome-520.plan.json")
        snap = {"schema": "deliver-snapshot/1",
                "source": {"kind": "outcome", "ref": "acme/engine#432", "state": "OPEN"},
                "issues": []}
        self.assertEqual(kinds(deliver.reconcile(plan, snap))[0], ("other-outcome", None))



def table(name, heading):
    """The rows of the first table under a heading, as lists of cells."""
    text = (HERE.parents[1] / "references" / name).read_text(encoding="utf-8")
    section = text.split(f"\n{heading}\n", 1)[1]
    found = []
    for line in section.splitlines():
        if line.startswith("| ") and not line.startswith("| ---"):
            found.append([c.strip() for c in line.strip("|").split(" | ")])
        elif found and not line.startswith("|"):
            break
    return found[1:]


class Routing(unittest.TestCase):
    # every status and delivery state schedule emits, over the examples and
    # the simulations, has a row in the supervisor's routing table
    def test_statuses_are_routed(self):
        routed = {code for row in table("autonomy.md", "## Reading `schedule`")
                  for code in re.findall(r"`([^`]+)`", row[0])}
        emitted = set()
        plans = [(load(n), None) for n in ("minimal.plan.json", "outcome-520.plan.json")]
        for case in SIMULATIONS["cases"]:
            plan = load(case["base"])
            for step in case["steps"]:
                apply(plan, step.get("plan", []))
                if not step["expect"].get("invalid"):
                    plans.append((json.loads(json.dumps(plan)), step.get("milestone")))
        for plan, milestone in plans:
            for plan_only in (True, False):
                result = deliver.schedule(plan, plan_only=plan_only, milestone=milestone)
                emitted.add(f"delivery: {result['state']}")
                emitted |= {re.sub(r"'\w+'", "'<grant>'", r["status"])
                            .replace("blocked", "blocked (...)") for r in result["rows"]}
        self.assertEqual(emitted - routed, set())

    def test_transitions_match(self):
        # the documented transitions are the helper's own table
        def cell(value):
            return None if value == "none" else value
        documented = {}
        for phase, op, step, owner, grant, gates, expect in table(
                "operating.md", "## Transitions"):
            kinds = (() if gates == "none" else deliver.KINDS if gates == "every kind"
                     else tuple(gates.split(", ")))
            documented[phase.strip("`")] = (cell(op), cell(step), cell(owner),
                                            cell(grant), kinds, cell(expect))
        self.assertEqual(documented, deliver.STEPS)


def resolve(doc, path):
    """Follow a dotted path; a list of objects with IDs is indexed by ID."""
    *parents, last = path.split(".")
    for key in parents:
        doc = by_id(doc, key)
    return doc, last


def by_id(doc, key):
    if isinstance(doc, list):
        return next(item for item in doc if item.get("id") == key)
    return doc.setdefault(key, {})


def apply(plan, ops):
    for op, path, *value in ops:
        if op == "drop-slice":
            gone = slice_of(plan, path)
            plan["slices"].remove(gone)
            plan["selection"]["issues"] = [r for r in plan["selection"]["issues"]
                                           if r not in gone["issues"]]
            plan["deps"] = [d for d in plan["deps"] if path not in (d["slice"], d["needs"])]
            continue
        parent, key = resolve(plan, path)
        value = json.loads(json.dumps(value))  # never share the fixture's objects
        if op == "set":
            parent[key] = value[0]
        elif op == "del":
            del parent[key]
        elif op == "append":
            by_id(parent, key).append(value[0])
        elif op == "remove":
            by_id(parent, key).remove(value[0])
        else:
            raise AssertionError(f"unknown op {op}")


def members(plan):
    """A snapshot of the plan's Outcome: selected issues open, excluded closed."""
    sel = plan["selection"]
    return {"schema": "deliver-snapshot/1",
            "source": {"kind": "outcome", "ref": plan["outcome"], "state": "OPEN"},
            "issues": [{"ref": r, "state": "OPEN"} for r in sel["issues"]]
            + [{"ref": r, "state": "CLOSED"} for r in sel.get("excluded", [])]}


SIMULATIONS = json.loads((HERE / "simulations.json").read_text(encoding="utf-8"))


class Simulations(unittest.TestCase):
    # each event, recorded as the supervisor would, yields the helper output
    # references/simulations.md routes to the expected action
    def test_cases(self):
        for case in SIMULATIONS["cases"]:
            plan = load(case["base"])
            snap = members(plan)
            issues = {i["ref"]: i for i in snap["issues"]}
            for n, step in enumerate(case["steps"]):
                with self.subTest(case=case["id"], step=n, event=step["event"]):
                    apply(plan, step.get("plan", []))
                    for ref, fields in step.get("snapshot", {}).items():
                        if ref not in issues:
                            issues[ref] = {"ref": ref}
                            snap["issues"].append(issues[ref])
                        issues[ref].update(fields)
                    self.check(plan, snap, step["expect"], step.get("milestone"))

    def check(self, plan, snap, expect, milestone=None):
        if expect.get("invalid"):
            with self.assertRaises(deliver.Invalid):
                deliver.validate(plan)
            return
        if "reconcile" in expect:
            self.assertEqual(kinds(deliver.reconcile(plan, snap)),
                             [tuple(k) for k in expect["reconcile"]])
        result = deliver.schedule(plan, milestone=milestone)
        by = rows(result)
        for field, key in (("rows", "status"), ("actions", "action"), ("keys", "key"),
                           ("reasons", "reasons"), ("notes", "note")):
            for sid, want in expect.get(field, {}).items():
                self.assertEqual(by[sid][key], want, f"{sid} {key}")
        for key in ("state", "open_required", "decisions"):
            if key in expect:
                self.assertEqual(result[key], expect[key], key)

    def test_documented(self):
        # every simulation has a row in references/simulations.md, and back
        text = (HERE.parents[1] / "references" / "simulations.md").read_text(encoding="utf-8")
        documented = set(re.findall(r"^\| `([a-z-]+)` \|", text, re.M))
        self.assertEqual(documented, {c["id"] for c in SIMULATIONS["cases"]})


class Fixtures(unittest.TestCase):
    SECRET = re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_|-----BEGIN|Bearer ")

    def test_examples_hold_no_secrets_or_bodies(self):
        for path in EXAMPLES.glob("*.json"):
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(self.SECRET.search(text), path.name)
            self.assertNotIn('"body"', text, path.name)


if __name__ == "__main__":
    unittest.main()
