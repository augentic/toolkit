#!/usr/bin/env python3
"""Read-only helpers for the /deliver skill.

  snapshot   read one Outcome's sub-issues from GitHub through `gh` (never writes)
  schedule   order an explicit delivery plan offline (never authorizes)
  reconcile  compare a plan with a snapshot for --resume (offline)

Standard library only. See ../references/tools.md.
"""

import argparse
import json
import math
import re
import subprocess
import sys

REF = re.compile(r"^([A-Za-z0-9][A-Za-z0-9-]*)/([A-Za-z0-9._-]+)#([1-9][0-9]*)$")
ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
SHA = re.compile(r"^[0-9a-f]{7,40}$")
LINK = re.compile(r"^https://[^\s\[\]<>]+$")

KINDS = ("start", "integration", "land", "evidence")
ORDERING = ("start", "integration", "land")  # kinds that order landings
PHASES = ("todo", "planned", "implementing", "implemented", "reviewed",
          "submitted", "green", "landed", "verified")
# hold disk and conflict files
ACTIVE = ("implementing", "implemented", "reviewed", "submitted", "green")
WORKING = ("todo", "planned", "implementing")  # own work hours remain
LANDED = ("landed", "verified")
STATES = ("OPEN", "CLOSED")  # GitHub issue states
GRANTS = ("claim", "code", "merge", "land")

# phase -> (operation, next action, owner, grant needed, dependency kinds that
# gate it, evidence that completes the step). Gates accumulate: a start edge
# also orders the landing. references/operating.md#transitions mirrors this.
STEPS = {
    "todo": ("plan", "claim and /code plan", "planner", "claim", ("start",),
             "claim read back; slice plan against the fetched base"),
    "planned": ("implement", "decide plan and implement", "implementer", "code",
                ("start",), "implementation started under the decided plan"),
    "implementing": ("implement", "implement and test", "implementer", None, (),
                     "/code handoff with its tested tree"),
    "implemented": ("review", "/review the tested tree", "implementer", "code", (),
                    "ready post-review handoff, or the capped review's report"),
    "reviewed": ("merge", "/merge", "implementer", "merge", ("start", "integration"),
                 "PR recorded at the handoff's tested head"),
    "submitted": ("merge", "follow checks, repair in the window", "implementer",
                  None, (), "two green snapshots on one head"),
    "green": ("land", "clear head, guarded landing", "implementer", "land",
              ORDERING, "merge commit, issue closure and board read back"),
    "landed": ("verify", "verify against the matrix", "supervisor", None, KINDS,
               "matrix rows checked against the landed revision"),
    "verified": (None, None, None, None, (), None),
}
# steps that replace a phase's own: (operation, action, grant, evidence)
POST_CAP = ("correction", "post-cap correction, then one focused verification",
            "code", "correction tested; verification clear or still failing")
RETEST = ("retest", "retest against {}", "code",
          "fresh handoff tested against that commit")
OPS = {step[0] for step in STEPS.values() if step[0]} | {POST_CAP[0], RETEST[0]}

REVIEW_ROUNDS = 2  # the review runbook's cap; never extended
# Retry bounds when the plan records none: the merge runbook's single window.
# An autonomous mandate records the standard profile (references/autonomy.md).
LIMITS = {"verifications": 0, "windows": 1, "pushes": 3}
COUNTERS = ("review_rounds",) + tuple(LIMITS)
# prepared: written, not yet acknowledged by the owner; sent: acknowledged
DISPATCH = ("prepared", "sent", "returned", "lost", "cancelled")


class Invalid(Exception):
    """The input is malformed; the message lists each problem."""


# ---------------------------------------------------------------- validation

def _keys(obj, where, required, optional, errors):
    """Check an object's keys; False when it can't be read further."""
    if not isinstance(obj, dict):
        errors.append(f"{where}: expected an object")
        return False
    missing = [key for key in required if key not in obj]
    for key in missing:
        errors.append(f"{where}: missing '{key}'")
    for key in obj:
        if key not in required and key not in optional:
            errors.append(f"{where}: unknown key '{key}'")
    return not missing


def _list(value, where, errors):
    """A list, or an error; an explicit null is an error too."""
    if not isinstance(value, list):
        errors.append(f"{where}: expected a list")
        return []
    return value


def _number(value, where, errors):
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or not math.isfinite(value) or value < 0:
        errors.append(f"{where}: expected a finite non-negative number")


def _counts(obj, where, names, errors):
    if _keys(obj, where, (), names, errors):
        for key, value in obj.items():
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                errors.append(f"{where}.{key}: expected a non-negative integer")


def _refs(value, where, errors):
    refs = []
    for ref in _list(value, where, errors):
        if isinstance(ref, str) and REF.match(ref):
            refs.append(ref)
        else:
            errors.append(f"{where}: bad issue ref {ref!r}")
    return refs


def validate(plan):
    """Return the plan if valid, else raise Invalid listing every problem."""
    errors = []
    if not _keys(plan, "plan", ("schema", "outcome", "selection", "slices"),
                 ("budget", "authorizations", "milestones", "deps", "limits"),
                 errors):
        raise Invalid("\n".join(errors))
    if plan["schema"] != "deliver-plan/1":
        errors.append("plan: schema must be 'deliver-plan/1'")
    if not (isinstance(plan["outcome"], str) and REF.match(plan["outcome"])):
        errors.append("plan.outcome: expected the Outcome as owner/repo#N")

    selected, excluded = set(), set()
    sel = plan["selection"]
    if _keys(sel, "selection", ("issues",),
             ("frozen_at", "excluded", "project_items", "joined"), errors):
        for name, bucket in (("issues", selected), ("excluded", excluded)):
            for ref in _refs(sel.get(name, []), f"selection.{name}", errors):
                if ref in selected or ref in excluded:
                    errors.append(f"selection: {ref} listed twice")
                bucket.add(ref)
        items = sel.get("project_items", {})
        if not isinstance(items, dict):
            errors.append("selection.project_items: expected ref -> item ID")
        else:
            for ref, item in items.items():
                if ref not in selected or not (isinstance(item, str) and item):
                    errors.append(f"selection.project_items: bad entry {ref!r}")
        for i, entry in enumerate(_list(sel.get("joined", []),
                                        "selection.joined", errors)):
            where = f"selection.joined[{i}]"
            if not _keys(entry, where, ("ref", "reason", "at"), (), errors):
                continue
            if not isinstance(entry["ref"], str) or entry["ref"] not in selected:
                errors.append(f"{where}: {entry['ref']!r} is not in selection.issues")
            for key in ("reason", "at"):
                if not (isinstance(entry[key], str) and entry[key]):
                    errors.append(f"{where}: {key} must be a non-empty string")

    budget = plan.get("budget", {})
    if _keys(budget, "budget", (), ("parallel", "disk_gb"), errors):
        if "disk_gb" in budget:
            _number(budget["disk_gb"], "budget.disk_gb", errors)
        if "parallel" in budget:
            _counts({"parallel": budget["parallel"]}, "budget", ("parallel",), errors)
    _counts(plan.get("limits", {}), "limits", tuple(LIMITS), errors)

    # every value used as a set member, key or graph node is checked first
    ids, milestones = {}, {}
    for i, m in enumerate(_list(plan.get("milestones", []), "milestones", errors)):
        where = f"milestones[{i}]"
        if not _keys(m, where, ("id", "title", "met"), ("evidence", "requires"),
                     errors):
            continue
        if not (isinstance(m["id"], str) and ID.match(m["id"])):
            errors.append(f"{where}: bad id")
            continue
        if m["id"] in ids:
            errors.append(f"{where}: duplicate id {m['id']}")
            continue
        ids[m["id"]] = "milestone"
        milestones[m["id"]] = m
        where = f"milestone {m['id']}"
        if not isinstance(m["met"], bool):
            errors.append(f"{where}: met must be true or false")
        evidence = _list(m.get("evidence", []), f"{where}.evidence", errors)
        if not all(isinstance(e, str) and (LINK.match(e) or REF.match(e))
                   for e in evidence):
            errors.append(f"{where}: evidence must be https links or owner/repo#N"
                          " references, never placeholders")
        if m["met"] is True and not evidence:
            errors.append(f"{where}: met needs recorded evidence")

    owned, slices = {}, {}
    raw = _list(plan["slices"], "slices", errors)
    if not raw:
        errors.append("slices: expected a non-empty list")
    for i, s in enumerate(raw):
        where = f"slices[{i}]"
        if not _keys(s, where, ("id", "repo", "issues", "required", "phase"),
                     ("title", "priority", "owner", "conflicts", "estimate",
                      "merged", "retested", "revision", "dispatch", "hold",
                      "counters"),
                     errors):
            continue
        sid = s["id"]
        if not (isinstance(sid, str) and ID.match(sid)):
            errors.append(f"{where}: bad id")
            continue
        if sid in ids:
            errors.append(f"{where}: duplicate id {sid}")
            continue
        ids[sid] = "slice"
        slices[sid] = s
        where = f"slice {sid}"
        if s["phase"] not in PHASES:
            errors.append(f"{where}: phase must be one of {', '.join(PHASES)}")
        if not (isinstance(s["required"], bool) or s["required"] == "unknown"):
            errors.append(f"{where}: required must be true, false or 'unknown'")
        issues = _refs(s["issues"], f"{where}.issues", errors)
        if not issues:
            errors.append(f"{where}: issues must be a non-empty list")
        for ref in issues:
            m = REF.match(ref)
            if f"{m[1]}/{m[2]}" != s["repo"]:
                errors.append(f"{where}: {ref} is outside repo {s['repo']};"
                              " split cross-repository work into slices")
            if ref in owned:
                errors.append(f"{where}: {ref} already owned by {owned[ref]}")
            owned[ref] = sid
            if ref not in selected:
                errors.append(f"{where}: {ref} is not in the current Outcome selection")
        if "priority" in s:
            _number(s["priority"], f"{where}.priority", errors)
        conflicts = _list(s.get("conflicts", []), f"{where}.conflicts", errors)
        if not all(isinstance(c, str) and c for c in conflicts):
            errors.append(f"{where}: conflicts must be paths")
        if "merged" in s:
            if not (isinstance(s["merged"], str) and SHA.match(s["merged"])):
                errors.append(f"{where}: merged must be a commit SHA")
            elif s["phase"] not in LANDED:
                errors.append(f"{where}: merged is recorded only once landed")
        retested = s.get("retested", {})
        if not isinstance(retested, dict) or not all(
                isinstance(v, dict) and set(v) == {"commit", "revision"}
                and isinstance(v["commit"], str) and SHA.match(v["commit"])
                and isinstance(v["revision"], str) and v["revision"]
                for v in retested.values()):
            errors.append(f"{where}: retested must map slice IDs to the predecessor"
                          " commit and the revision tested against it")
        est = s.get("estimate", {})
        if _keys(est, f"{where}.estimate", (), ("hours", "disk_gb"), errors):
            for key in est:
                _number(est[key], f"{where}.estimate.{key}", errors)
        for key in ("revision", "hold"):
            if key in s and not (isinstance(s[key], str) and s[key]):
                errors.append(f"{where}: {key} must be a non-empty string")
        _counts(s.get("counters", {}), f"{where}.counters", COUNTERS, errors)
        rec = s.get("dispatch", {})
        if "dispatch" in s and _keys(rec, f"{where}.dispatch",
                                     ("op", "input", "owner", "expected", "status"),
                                     ("at", "ref"), errors):
            if not isinstance(rec["op"], str) or rec["op"] not in OPS:
                errors.append(f"{where}.dispatch: op must be one of {', '.join(sorted(OPS))}")
            if rec["status"] not in DISPATCH:
                errors.append(f"{where}.dispatch: status must be one of {', '.join(DISPATCH)}")
            for key in ("input", "owner", "expected", "at", "ref"):
                if key in rec and not (isinstance(rec[key], str) and rec[key]):
                    errors.append(f"{where}.dispatch: {key} must be a non-empty string")
    for ref in sorted(selected - set(owned)):
        errors.append(f"selection: {ref} has no slice; assign or exclude it")
    for sid, s in slices.items():
        retested = s.get("retested")
        if isinstance(retested, dict):
            for other in retested:
                if other not in slices:
                    errors.append(f"slice {sid}: retested names unknown slice {other!r}")
    for mid, m in milestones.items():
        for sid in _list(m.get("requires", []), f"milestone {mid}.requires", errors):
            if not isinstance(sid, str) or sid not in slices:
                errors.append(f"milestone {mid}: unknown slice {sid!r}")

    auth = plan.get("authorizations", {})
    if _keys(auth, "authorizations", (), GRANTS, errors):
        for grant, granted in auth.items():
            for sid in _list(granted, f"authorizations.{grant}", errors):
                if not isinstance(sid, str) or sid not in slices:
                    errors.append(f"authorizations.{grant}: unknown slice {sid!r}")

    deps = []
    for i, d in enumerate(_list(plan.get("deps", []), "deps", errors)):
        where = f"deps[{i}]"
        if not _keys(d, where, ("slice", "needs", "kind"), ("why",), errors):
            continue
        if not all(isinstance(d[k], str) for k in ("slice", "needs", "kind")):
            errors.append(f"{where}: slice, needs and kind must be strings")
            continue
        deps.append((where, d))
    for where, d in deps:
        if d["slice"] not in slices:
            errors.append(f"{where}: unknown slice {d['slice']!r}")
        if d["needs"] not in ids:
            errors.append(f"{where}: unknown slice or milestone {d['needs']!r}")
        if d["needs"] == d["slice"]:
            errors.append(f"{where}: {d['slice']} depends on itself")
        if d["kind"] not in KINDS:
            errors.append(f"{where}: kind must be one of {', '.join(KINDS)}")
        if d["needs"] in milestones and d["kind"] != "start":
            errors.append(f"{where}: a milestone can gate only a start")

    if not errors:
        cycle = _cycle(plan)
        if cycle:
            errors.append("deps: cycle " + " -> ".join(cycle))
    if errors:
        raise Invalid("\n".join(errors))
    return plan


def _edges(plan):
    """needs -> dependants, including slices a milestone requires."""
    edges = {}
    for d in plan.get("deps") or []:
        edges.setdefault(d["needs"], []).append(d["slice"])
    for m in plan.get("milestones") or []:
        for sid in m.get("requires") or []:
            edges.setdefault(sid, []).append(m["id"])
    return edges


def _cycle(plan):
    edges, state, stack = _edges(plan), {}, []

    def visit(node):
        state[node] = 1
        stack.append(node)
        for nxt in edges.get(node, []):
            if state.get(nxt) == 1:
                return stack[stack.index(nxt):] + [nxt]
            if nxt not in state:
                found = visit(nxt)
                if found:
                    return found
        stack.pop()
        state[node] = 2
        return None

    for node in sorted(edges):
        if node not in state:
            found = visit(node)
            if found:
                return found
    return None


# ------------------------------------------------------------------ schedule

class Plan:
    """Lookups over a validated plan."""

    def __init__(self, plan):
        self.raw = plan
        self.slices = {s["id"]: s for s in plan["slices"]}
        self.milestones = {m["id"]: m for m in plan.get("milestones") or []}
        self.deps = plan.get("deps") or []

    def needs(self, sid, kinds):
        return [d for d in self.deps if d["slice"] == sid and d["kind"] in kinds]

    def unmet(self, dep):
        """Why a dependency is unmet, or None.

        An integration edge needs the predecessor's merged revision and a
        retest of the dependant's current revision against exactly that one.
        """
        needs, kind = dep["needs"], dep["kind"]
        missing = f"{kind} needs {needs}"
        if needs in self.milestones:
            return None if self.milestones[needs]["met"] else missing
        other = self.slices[needs]
        if kind == "evidence":
            return None if other["phase"] == "verified" else missing
        if other["phase"] not in LANDED:
            return missing
        if kind != "integration":
            return None
        merged = other.get("merged")
        if not merged:
            return f"integration needs {needs}'s merged revision recorded"
        dependant = self.slices[dep["slice"]]
        tested = dependant.get("retested", {}).get(needs)
        if tested == {"commit": merged, "revision": dependant.get("revision")}:
            return None
        return f"integration needs a retest against {needs}@{merged[:12]}"

    def prerequisites(self, sid):
        """Slices sid waits on to start and land, through unmet milestones."""
        found, todo = set(), [sid]
        while todo:
            node = todo.pop()
            for d in self.needs(node, ORDERING):
                for nxt in self._through(d["needs"]):
                    if nxt not in found:
                        found.add(nxt)
                        todo.append(nxt)
        return found

    def _through(self, needs):
        if needs in self.slices:
            return [needs]
        m = self.milestones[needs]
        return [] if m["met"] else list(m.get("requires") or [])


def scope(plan, milestone):
    """Slices a milestone requires plus what they need to start and land."""
    p = Plan(plan)
    found = p.milestones.get(milestone)
    if found is None or not found.get("requires"):
        raise Invalid(f"milestone {milestone!r} not found or requires no slices")
    keep = set(found["requires"])
    for sid in list(keep):
        keep |= p.prerequisites(sid)
    return keep


def critical_path(plan, within=None, among=None):
    """Remaining hours to land (within a milestone scope) or verify.

    ``among`` limits the candidate endpoints without changing the metric.

    Own hours remain only before review. Integration and land edges wait for
    a landing without adding the dependant's work after it; evidence edges
    only delay verification.
    """
    p = Plan(plan)
    if within is not None:
        names = set(within)
    else:
        names = set(among) if among is not None else set(p.slices)
    memo, unknown = {}, set()

    def own(sid):
        s = p.slices[sid]
        if s["phase"] not in WORKING:
            return 0.0
        hours = s.get("estimate", {}).get("hours")
        if hours is None:
            unknown.add(sid)
        return float(hours or 0)

    def start(sid):
        best = (0.0, None)
        for d in p.needs(sid, ("start",)):
            for nxt in p._through(d["needs"]):
                best = max(best, (land(nxt), nxt), key=lambda x: x[0])
        return best

    def land(sid):
        key = ("land", sid)
        if key not in memo:
            begin, pred = start(sid)
            best = (begin + own(sid), pred)
            for d in p.needs(sid, ("integration", "land")):
                best = max(best, (land(d["needs"]), d["needs"]), key=lambda x: x[0])
            memo[key] = best
        return memo[key][0]

    def finish(sid):
        key = ("finish", sid)
        if key not in memo:
            best = (land(sid), ("land", sid))
            for d in p.needs(sid, ("evidence",)):
                best = max(best, (finish(d["needs"]), ("finish", d["needs"])),
                           key=lambda x: x[0])
            memo[key] = best
        return memo[key][0]

    stage = land if within is not None else finish
    if not names:
        return {"path": [], "hours": 0.0, "unestimated": []}
    end = max(sorted(names), key=stage)
    path, key = [], ("land" if within is not None else "finish", end)
    while key:
        kind, sid = key
        if sid not in path:
            path.append(sid)
        value = memo[key][1]
        if kind == "finish":
            key = value
        else:
            key = ("land", value) if value else None
    path.reverse()
    return {"path": path, "hours": stage(end),
            "unestimated": sorted(u for u in unknown if u in path)}


def in_scope(plan):
    """Slices the delivery works on; the rest are optional and unneeded.

    Kept: required and unclassified slices, work already started, slices a
    grant names, and everything those need, through every dependency kind.
    """
    p = Plan(plan)
    granted = set()
    for sids in (plan.get("authorizations") or {}).values():
        granted |= set(sids)
    keep = {sid for sid, s in p.slices.items()
            if s["required"] is not False or s["phase"] not in ("todo", "planned")
            or sid in granted}
    todo = list(keep)
    while todo:
        sid = todo.pop()
        for d in p.needs(sid, KINDS):
            for nxt in ([d["needs"]] if d["needs"] in p.slices
                        else p.milestones[d["needs"]].get("requires") or []):
                if nxt not in keep:
                    keep.add(nxt)
                    todo.append(nxt)
    return keep


def schedule(plan, plan_only=False, milestone=None):
    """Classify each slice's next step; dispatch nothing in plan-only mode.

    Order: required work and its prerequisites, then prerequisites by how
    much unfinished work waits on them, then the critical path, then board
    priority and order. Only implementation holds a parallel slot; every
    active slice, and every start a worker may already be acting on, holds
    its disk and conflict files.
    """
    validate(plan)
    p = Plan(plan)
    keep = in_scope(plan)
    within = scope(plan, milestone) & keep if milestone else None
    names = [s["id"] for s in plan["slices"]
             if s["id"] in keep and (within is None or s["id"] in within)]
    auth = {g: set((plan.get("authorizations") or {}).get(g) or []) for g in GRANTS}
    budget = plan.get("budget") or {}
    limits = dict(LIMITS, **(plan.get("limits") or {}))
    cp = critical_path(plan, within, among=keep)

    waiting = {sid: 0 for sid in p.slices}  # unfinished slices that wait on each
    needed = set()  # required slices and their prerequisites
    for sid in keep:
        if p.slices[sid]["phase"] not in LANDED:
            pres = p.prerequisites(sid)
            for pre in pres:
                waiting[pre] += 1
            if p.slices[sid]["required"] is True:
                needed |= pres | {sid}

    # reserve for active slices and for every start already handed to a
    # worker, whatever its order, scope or hold, before any new start
    held, disk_of, disk_unknown, started = {}, {}, [], set()
    slots = 0
    for sid, s in p.slices.items():
        rec = s.get("dispatch")
        if rec and rec["op"] == "implement" and (
                rec["status"] in ("prepared", "sent", "lost")
                or rec["status"] == "returned" and s["phase"] == "planned"):
            started.add(sid)  # a worker may be acting, whatever the phase says
        if s["phase"] in ACTIVE or sid in started:
            slots += s["phase"] == "implementing" or sid in started
            if s.get("estimate", {}).get("disk_gb") is None:
                disk_unknown.append(sid)
            _reserve(sid, s, held, disk_of)

    index = {s["id"]: i for i, s in enumerate(plan["slices"])}
    order = sorted(names, key=lambda sid: (
        sid not in needed, -waiting[sid], sid not in cp["path"],
        p.slices[sid].get("priority", float("inf")), index[sid]))

    rows, deadlocks = [], []
    for sid in order:
        row = _step(p, sid, limits)
        rows.append(row)
        grant = row.pop("grant", None)
        s, phase = p.slices[sid], row["phase"]
        if row["status"]:  # done, held or in flight
            continue
        pending = row.pop("pending", None)
        if pending:
            # read back an uncertain or lost step; send or resume it only
            # while its gates, grant and caps still allow the step
            if grant and not plan_only and sid not in auth[grant]:
                row["reasons"].append(f"needs '{grant}' authorization")
            if grant and s["required"] == "unknown":
                row["reasons"].append("needs classification")
            row["status"] = pending + (" (read only)" if row["reasons"] else "")
            continue
        starting = phase == "planned" and sid not in started
        if starting and not row["reasons"]:
            for path in s.get("conflicts", []):
                if path in held and held[path] != sid:
                    row["reasons"].append(f"conflict: {path} held by {held[path]}")
                    if sid in p.prerequisites(held[path]):
                        deadlocks.append((sid, path, [held[path]]))
            if "parallel" in budget and slots >= budget["parallel"]:
                row["reasons"].append("budget: parallel limit reached")
            if "disk_gb" in budget:
                need = s.get("estimate", {}).get("disk_gb")
                if need is None:
                    row["reasons"].append("budget: disk estimate unknown")
                elif disk_unknown:
                    row["reasons"].append("budget: disk in use unknown for "
                                          + ", ".join(disk_unknown))
                elif sum(disk_of.values()) + need > budget["disk_gb"]:
                    row["reasons"].append("budget: disk limit reached")
                    # proven only if the holders that wait on this slice
                    # keep too much disk even after every other one lands
                    forced = sorted(a for a in disk_of if sid in p.prerequisites(a))
                    if sum(disk_of[a] for a in forced) + need > budget["disk_gb"]:
                        deadlocks.append((sid, "disk", forced))
        if row["reasons"]:
            row["status"] = "blocked"
            if phase == "todo":
                row["note"] = "may plan read-only without a claim"
        elif grant is None:
            row["status"] = "waiting on owner" if phase in ACTIVE else "ready"
        elif s["required"] == "unknown":
            row["status"] = "ready, needs classification"
        elif not plan_only and sid not in auth[grant]:
            row["status"] = f"ready, needs '{grant}' authorization"
            if phase == "todo":
                row["note"] = "may plan read-only without a claim"
        elif not plan_only and row["input"] is None:
            row["status"] = "blocked"
            row["reasons"].append("record the step's input revision before dispatch")
            row["act"] = True
        else:
            row["status"] = ("ready (provisional: not dispatched)" if plan_only
                             else "dispatch")
            if starting:
                slots += 1
                _reserve(sid, s, held, disk_of)

    decisions = [f"resource deadlock: {sid} needs {what} held by {', '.join(holders)},"
                 f" which wait on {sid}" for sid, what, holders in deadlocks]
    decisions += [f"{sid}: classify required or optional" for sid in names
                  if p.slices[sid]["required"] == "unknown"]
    decisions += [f"milestone {m['id']} unmet: {m['title']}"
                  for m in p.milestones.values() if not m["met"]
                  and any(d["needs"] == m["id"] for d in p.deps)]
    open_required = [sid for sid in names if p.slices[sid]["required"] is True
                     and p.slices[sid]["phase"] != "verified"]
    result = {"mode": "plan-only (provisional)" if plan_only else "authorized",
              "state": _state(rows), "rows": rows, "critical_path": cp,
              "open_required": open_required, "decisions": decisions,
              "not_scheduled": [s["id"] for s in plan["slices"] if s["id"] not in keep]}
    if milestone:
        m = p.milestones[milestone]
        outside = sorted(set(m["requires"]) - set(names))
        result["milestone"] = {
            "id": milestone, "met": m["met"], "outside": outside,
            "unlanded": [sid for sid in m["requires"]
                         if p.slices[sid]["phase"] not in LANDED]}
        if outside:
            decisions.append(f"milestone {milestone} requires {', '.join(outside)},"
                             " outside the delivery: classify or grant them first")
        # a milestone is never the Outcome's acceptance
        if not names:
            result["state"] = "paused"
        elif not result["milestone"]["unlanded"] and result["state"] != "waiting":
            result["state"] = "milestone"
        elif result["state"] == "acceptance":
            result["state"] = "paused"
    return result


def _step(p, sid, limits):
    """A slice's next step before resources and grants are checked.

    Returns a row whose `status` is already set when the slice is done,
    held, or has a dispatch record that decides it; otherwise `status` is
    None and `grant` names what the step needs.
    """
    s = p.slices[sid]
    phase = s["phase"]
    op, action, owner, grant, kinds, expect = STEPS[phase]
    row = {"slice": sid, "phase": phase, "required": s["required"], "op": op,
           "action": action, "owner": owner, "expect": expect, "grant": grant,
           "input": s.get("revision"), "reasons": [], "status": None}
    if op is None:
        row["status"] = "done"
        return row
    used = dict.fromkeys(COUNTERS, 0)
    used.update(s.get("counters") or {})

    # gates; a landed predecessor's retest is this slice's own next step, one
    # at a time, and never blocks on the next pending retest
    retests = []
    for d in p.needs(sid, kinds):
        reason = p.unmet(d)
        if not reason:
            continue
        other = p.slices.get(d["needs"])
        if d["kind"] == "integration" and other["phase"] in LANDED \
                and phase in ("reviewed", "green"):
            if other.get("merged"):
                retests.append(f"{d['needs']}@{other['merged']}")
                continue
            row["act"] = True  # the supervisor reads the merge commit
        row["reasons"].append(reason)

    # the step this phase runs now, and its retry bounds
    if retests:
        op, action, grant, expect = RETEST
        revision = s.get("revision")
        row.update(op=op, action=action.format(retests[0]), grant=grant, expect=expect,
                   input=f"{revision}+{retests[0]}" if revision else None)
        if len(retests) > 1:
            row["note"] = "then retest against " + ", ".join(retests[1:])
    elif phase == "implemented" and used["review_rounds"] >= REVIEW_ROUNDS:
        if used["verifications"] < limits["verifications"]:
            op, action, grant, expect = POST_CAP
            row.update(op=op, action=action, grant=grant, expect=expect)
        else:
            row["reasons"].append(
                f"cap: /review {used['review_rounds']}/{REVIEW_ROUNDS} rounds,"
                f" focused verifications {used['verifications']}/{limits['verifications']}")
    elif op == "merge":
        if phase == "reviewed" and used["windows"] >= limits["windows"]:
            row["reasons"].append(f"cap: /merge windows {used['windows']}/{limits['windows']}")
        elif phase == "reviewed" and used["windows"] and used["pushes"] >= limits["pushes"]:
            row["reasons"].append(f"cap: repair pushes {used['pushes']}/{limits['pushes']}")
        elif used["pushes"] >= limits["pushes"]:
            row["note"] = (f"repair pushes {used['pushes']}/{limits['pushes']}: monitor"
                           " and verify only; hold a failure that needs a push")
    row["key"] = f"{sid}:{row['op']}:{row['input'] or '-'}"

    if s.get("hold"):
        row["reasons"].insert(0, f"hold: {s['hold']}")
        row.pop("act", None)
        row["status"] = "blocked"
        return row
    recorded = _recorded(s, row["op"], row["input"])
    if recorded == "outstanding":
        rec = s["dispatch"]
        row["reasons"].append(f"outstanding {rec['op']} dispatch for {rec['input']};"
                              " recover or cancel it first")
        row["act"] = True
    elif recorded in ("confirm", "recover"):
        row["pending"] = recorded  # sending or resuming still needs every gate
    elif recorded:
        row["status"] = recorded
    return row


def _reserve(sid, s, held, disk_of):
    disk_of[sid] = s.get("estimate", {}).get("disk_gb", 0)
    for path in s.get("conflicts", []):
        held[path] = sid


def _recorded(s, op, current):
    """The status a slice's dispatch record decides, or None.

    A record applies to the step it names: the same operation on the same
    input revision. A returned result for another step is obsolete and
    advances nothing. A record still prepared or sent for another step, or
    lost, means a worker may still act, so nothing new is dispatched until
    its result is recovered or it is cancelled.
    """
    rec = s.get("dispatch")
    if not rec or rec["status"] == "cancelled":
        return None
    if rec["status"] == "lost":
        return "recover"
    if rec["op"] != op or rec["input"] != current:
        return "outstanding" if rec["status"] in ("prepared", "sent") else None
    return {"prepared": "confirm", "sent": "dispatched", "returned": "returned"}[rec["status"]]


def _state(rows):
    """What the supervisor does next across all rows.

    advance: a step to dispatch, confirm, recover, read back, record or
    verify; waiting: only owners' results are awaited; paused: every open
    step needs external action; acceptance: every scheduled slice is
    verified.
    """
    statuses = {r["status"] for r in rows}
    if statuses & {"dispatch", "ready (provisional: not dispatched)", "confirm",
                   "confirm (read only)", "recover", "recover (read only)", "returned",
                   "ready"} or any(r.get("act") for r in rows):
        return "advance"
    if statuses & {"dispatched", "waiting on owner"}:
        return "waiting"
    return "acceptance" if statuses <= {"done"} else "paused"


def render_schedule(result):
    lines = [f"mode: {result['mode']}", f"delivery: {result['state']}"]
    width = max([len(r["slice"]) for r in result["rows"]] or [1])
    for r in result["rows"]:
        req = {True: "req", False: "opt", "unknown": "req?"}[r["required"]]
        line = f"{r['slice']:<{width}} {req:<4} {r['phase']:<12} {r['status']}"
        if r["action"] and r["status"] != "done":
            line += f" -> {r['action']} [{r['owner']}]"
        if r["status"] in ("dispatch", "dispatched", "confirm", "confirm (read only)",
                           "returned"):
            line += f" key {r['key']}"
        if r["reasons"]:
            line += " (" + "; ".join(r["reasons"]) + ")"
        if r.get("note"):
            line += f"; {r['note']}"
        lines.append(line)
    cp = result["critical_path"]
    tail = f" (unestimated: {', '.join(cp['unestimated'])})" if cp["unestimated"] else ""
    lines.append(f"critical path: {' -> '.join(cp['path'])} = {cp['hours']:g}h{tail}")
    lines.append("open required: " + (", ".join(result["open_required"]) or "none"))
    if result["not_scheduled"]:
        lines.append("not scheduled (optional, not needed): "
                     + ", ".join(result["not_scheduled"]))
    if "milestone" in result:
        m = result["milestone"]
        lines.append(f"milestone {m['id']}: recorded met={str(m['met']).lower()},"
                     f" unlanded: {', '.join(m['unlanded']) or 'none'}"
                     " (milestone only, not the Outcome's acceptance)")
    for d in result["decisions"]:
        lines.append(f"decision: {d}")
    return "\n".join(lines)


# ----------------------------------------------------------------- reconcile

def validate_snapshot(snap):
    errors = []
    if _keys(snap, "snapshot", ("schema", "source", "issues"), (), errors):
        if snap["schema"] != "deliver-snapshot/1":
            errors.append("snapshot: schema must be 'deliver-snapshot/1'")
        source = snap["source"]
        if _keys(source, "snapshot.source", ("kind", "ref", "state"), ("title",), errors):
            if not isinstance(source["kind"], str):
                errors.append("snapshot.source: kind must be a string")
            _known(source, "snapshot.source", errors)
        seen = set()
        for i, issue in enumerate(_list(snap["issues"], "snapshot.issues", errors)):
            where = f"snapshot.issues[{i}]"
            if not _keys(issue, where, ("ref", "state"),
                         ("title", "state_reason", "url", "blocked_by", "project"),
                         errors):
                continue
            if _known(issue, where, errors):
                if issue["ref"] in seen:
                    errors.append(f"{where}: {issue['ref']} listed twice")
                seen.add(issue["ref"])
            if issue.get("state_reason") is not None \
                    and not isinstance(issue["state_reason"], str):
                errors.append(f"{where}: state_reason must be a string or null")
            _list(issue.get("project", []), f"{where}.project", errors)
            for j, b in enumerate(_list(issue.get("blocked_by", []),
                                        f"{where}.blocked_by", errors)):
                if _keys(b, f"{where}.blocked_by[{j}]", ("ref", "state"), (), errors):
                    _known(b, f"{where}.blocked_by[{j}]", errors)
    if errors:
        raise Invalid("\n".join(errors))
    return snap


def _known(obj, where, errors):
    """Check an issue-like object's ref and state; True when both are good."""
    good = isinstance(obj["ref"], str) and bool(REF.match(obj["ref"]))
    if not good:
        errors.append(f"{where}: bad ref")
    if obj["state"] not in STATES:
        errors.append(f"{where}: state must be one of {', '.join(STATES)}")
        good = False
    return good


def reconcile(plan, snap):
    """List differences between the durable plan and fresh GitHub metadata.

    Each finding is a dict with a `kind` (see references/tools.md), the
    issue `ref` it concerns, or None for the Outcome, and a `message`.
    """
    validate(plan)
    validate_snapshot(snap)
    p = Plan(plan)
    issues = {i["ref"]: i for i in snap["issues"]}
    owner = {ref: s for s in plan["slices"] for ref in s["issues"]}
    sel = plan["selection"]
    excluded = set(sel.get("excluded") or [])
    source = snap["source"]
    outcome_source = source.get("kind") == "outcome"
    findings = []

    def found(kind, ref, message):
        findings.append({"kind": kind, "ref": ref,
                         "message": f"{ref}: {message}" if ref else message})

    if not outcome_source or source.get("ref") != plan["outcome"]:
        found("other-outcome", None, "snapshot is not of the plan's Outcome"
              f" {plan['outcome']}; re-snapshot before resuming")
    if outcome_source and source.get("state") == "CLOSED":
        found("outcome-closed", None, f"Outcome {source.get('ref')} is closed; stop and ask")

    for ref, s in sorted(owner.items()):
        issue = issues.get(ref)
        if issue is None:
            found("left", ref, f"no longer a sub-issue of the Outcome; hold writes"
                  f" to {s['id']} and ask")
            continue
        closed = issue["state"] == "CLOSED"
        if closed and issue.get("state_reason") == "NOT_PLANNED":
            found("not-planned", ref, f"closed as not planned; decide its slice {s['id']}")
        elif closed and s["phase"] not in LANDED:
            found("closed-early", ref, f"closed while {s['id']} is {s['phase']};"
                  " stop writes, gather retrospective evidence")
        elif not closed and s["phase"] in LANDED:
            found("open-landed", ref, f"open although {s['id']} is {s['phase']};"
                  " confirm its closure and hold its dependants' gates until resolved")
        for b in issue.get("blocked_by") or []:
            if b["state"] != "OPEN":
                continue
            other = owner.get(b["ref"])
            if other is None and b["ref"] in issues:
                found("member-blocker", ref, f"open blocker {b['ref']} is a sub-issue of"
                      " the Outcome with no slice; classify it, then model the edge")
                continue
            if other is None:
                found("external-blocker", ref, f"open blocker {b['ref']} is outside the"
                      " Outcome; track and report it, never implement it")
                continue
            if other["id"] == s["id"]:
                found("intra-slice-blocker", ref, f"open blocker {b['ref']} is in the"
                      f" same slice {s['id']}; hold it until the slice is split or the"
                      " GitHub dependency changes")
                continue
            if other["phase"] in LANDED:
                found("open-blocker-landed", ref, f"blocker {b['ref']} is open although"
                      f" {other['id']} is {other['phase']}; hold {s['id']}'s gated"
                      " steps until it is resolved")
                continue
            kinds = {d["kind"] for d in p.needs(s["id"], KINDS)
                     if d["needs"] == other["id"]}
            if "start" in kinds:
                continue
            if "land" in kinds:
                found("landing-only-blocker", ref, f"open blocker {b['ref']} gates"
                      f" landing only; an open blocker gates the claim: add start on"
                      f" {other['id']}")
            else:
                found("unmodelled-blocker", ref, f"open blocker {b['ref']} not modelled:"
                      f" add start on {other['id']}")
    for ref in sorted(set(issues) - set(owner)):
        if ref not in excluded:
            found("joined", ref, "joined the Outcome; classify it against the"
                  " Outcome's exit criteria before planning it")
        elif issues[ref]["state"] == "OPEN":
            found("reopened", ref, "excluded but open again; classify it against the"
                  " Outcome's exit criteria before planning it")
    return findings


# ------------------------------------------------------------------ snapshot

ISSUE_FIELDS = """number title state stateReason url repository { nameWithOwner }
blockedBy(first: 50) { pageInfo { hasNextPage endCursor }
  nodes { number state repository { nameWithOwner } } }
projectItems(first: 20) { pageInfo { hasNextPage }
  nodes { id project { number owner { ... on Organization { login } ... on User { login } } }
    status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
    priority: fieldValueByName(name: "Priority") { ... on ProjectV2ItemFieldSingleSelectValue { name } } } }"""

OUTCOME_QUERY = """query($owner: String!, $name: String!, $number: Int!, $after: String) {
  repository(owner: $owner, name: $name) { issue(number: $number) {
    number title state url issueType { name } subIssuesSummary { total }
    subIssues(first: 50, after: $after) { pageInfo { hasNextPage endCursor }
      nodes { %s } } } } }""" % ISSUE_FIELDS

BLOCKERS_QUERY = """query($owner: String!, $name: String!, $number: Int!, $after: String) {
  repository(owner: $owner, name: $name) { issue(number: $number) {
    blockedBy(first: 100, after: $after) { pageInfo { hasNextPage endCursor }
      nodes { number state repository { nameWithOwner } } } } } }"""

def gh_graphql(query, variables):
    """Run one read-only GraphQL query through gh with a fixed argv."""
    argv = ["gh", "api", "graphql", "-f", f"query={query}"]
    for key, value in variables.items():
        if value is None:
            continue
        argv += ["-F" if isinstance(value, int) else "-f", f"{key}={value}"]
    try:
        done = subprocess.run(argv, capture_output=True, text=True, check=False)
    except OSError as err:
        raise RuntimeError(f"cannot run gh: {err.strerror or err}") from err
    if done.returncode != 0:
        raise RuntimeError(f"gh api graphql failed: {done.stderr.strip()[:300]}")
    try:
        data = json.loads(done.stdout)
    except json.JSONDecodeError as err:
        raise RuntimeError("gh returned no JSON") from err
    if not isinstance(data, dict):
        raise RuntimeError("gh returned JSON that is not an object")
    errors = data.get("errors")
    if errors:
        messages = [e.get("message", "?") if isinstance(e, dict) else e
                    for e in (errors if isinstance(errors, list) else [errors])]
        raise RuntimeError(("GraphQL: " + "; ".join(map(str, messages)))[:300])
    return data.get("data") or {}


def _get(data, *path, kind=dict):
    """Follow keys through a response to a value of `kind`, or fail clearly."""
    for key in path:
        if not isinstance(data, dict) or data.get(key) is None:
            raise RuntimeError(f"GitHub returned no {key}")
        data = data[key]
    if not isinstance(data, kind) or isinstance(data, bool) and kind is not bool:
        raise RuntimeError(f"GitHub returned a malformed {path[-1]}")
    return data


def _issue_state(node):
    state = _get(node, "state", kind=str)
    if state not in STATES:
        raise RuntimeError(f"GitHub returned an unknown state {state!r}")
    return state


def _name(item, key):
    """A single-select field's value name, or None when unset."""
    if item.get(key) is None:
        return None
    name = _get(item, key).get("name")
    if name is not None and not isinstance(name, str):
        raise RuntimeError(f"GitHub returned a malformed {key}")
    return name


def _pages(first, more):
    """Every node across a connection's pages; `more(cursor)` reads the next.

    Fails unless each further page has a new cursor, so a reply that never
    advances can't loop or repeat nodes.
    """
    nodes, page, seen = [], first, set()
    while True:
        nodes += [_get({"node": n}, "node") for n in _get(page, "nodes", kind=list)]
        info = _get(page, "pageInfo")
        if not _get(info, "hasNextPage", kind=bool):
            return nodes
        cursor = info.get("endCursor")
        if not isinstance(cursor, str) or cursor in seen:
            raise RuntimeError("GitHub pagination did not advance")
        seen.add(cursor)
        page = more(cursor)


def _ref(node):
    ref = (f"{_get(node, 'repository', 'nameWithOwner', kind=str)}"
           f"#{_get(node, 'number', kind=int)}")
    if not REF.match(ref):
        raise RuntimeError(f"GitHub returned a malformed reference {ref!r}")
    return ref


def _parts(ref):
    m = REF.match(ref) if isinstance(ref, str) else None
    if not m:
        raise Invalid(f"bad issue ref {ref!r}; expected owner/repo#N")
    return {"owner": m[1], "name": m[2], "number": int(m[3])}


def _issue(node, run):
    found = _pages(_get(node, "blockedBy"), lambda cursor: _get(
        run(BLOCKERS_QUERY, dict(_parts(_ref(node)), after=cursor)),
        "repository", "issue", "blockedBy"))
    items = _get(node, "projectItems")
    if _get(items, "pageInfo", "hasNextPage", kind=bool):
        raise RuntimeError(f"{_ref(node)}: more than 20 project items")
    project = [{"project": f"{_get(p, 'project', 'owner', 'login', kind=str)}"
                           f"/{_get(p, 'project', 'number', kind=int)}",
                "item": p.get("id"), "status": _name(p, "status"),
                "priority": _name(p, "priority")}
               for p in (_get({"item": i}, "item") for i in _get(items, "nodes", kind=list))]
    return {"ref": _ref(node), "title": node.get("title"), "state": _issue_state(node),
            "state_reason": node.get("stateReason"), "url": node.get("url"),
            "blocked_by": [{"ref": _ref(b), "state": _issue_state(b)} for b in found],
            "project": project}


def snapshot_outcome(ref, run=gh_graphql):
    """Read an Outcome and every page of its native sub-issues.

    Refuses an issue whose type isn't Outcome, and fails rather than return a
    membership whose distinct count disagrees with GitHub's own total.
    """
    parts = _parts(ref)
    first = {}

    def read(after):
        try:
            outcome = _get(run(OUTCOME_QUERY, dict(parts, after=after)), "repository", "issue")
            # every page must describe the same Outcome in the same state
            seen = {"number": _get(outcome, "number", kind=int),
                    "state": _issue_state(outcome),
                    "total": _get(outcome, "subIssuesSummary", "total", kind=int)}
        except RuntimeError as err:
            raise RuntimeError(f"{ref}: {err}") from err
        if seen["number"] != parts["number"]:
            raise RuntimeError(f"{ref}: GitHub returned issue #{seen['number']}")
        if first.setdefault("page", seen) != seen:
            raise RuntimeError(f"{ref}: the Outcome changed while it was read; retry")
        kind = _name(outcome, "issueType")
        if kind != "Outcome":
            raise Invalid(f"{ref} is a {kind or 'untyped issue'}, not an Outcome")
        return outcome

    outcome = read(None)
    nodes = _pages(_get(outcome, "subIssues"), lambda cursor: _get(read(cursor), "subIssues"))
    issues = [_issue(n, run) for n in nodes]
    refs = {i["ref"] for i in issues}
    total = _get(outcome, "subIssuesSummary", "total", kind=int)
    if len(refs) != len(issues):
        raise RuntimeError(f"{ref}: GitHub listed a sub-issue twice")
    if total != len(refs):
        raise RuntimeError(f"{ref}: read {len(refs)} sub-issues, GitHub reports {total}")
    snap = {"schema": "deliver-snapshot/1",
            "source": {"kind": "outcome", "ref": ref, "title": outcome.get("title"),
                       "state": _issue_state(outcome)},
            "issues": issues}
    try:
        return validate_snapshot(snap)
    except Invalid as err:
        raise RuntimeError(f"{ref}: GitHub's reply makes an invalid snapshot: {err}") from err


# ----------------------------------------------------------------------- cli

def _load(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError) as err:
        raise Invalid(f"{path}: {err}") from err


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deliver.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    snap = sub.add_parser("snapshot", help="read one Outcome's sub-issues (read-only)")
    snap.add_argument("outcome", help="the Outcome as owner/repo#N")
    sched = sub.add_parser("schedule", help="order a plan offline")
    sched.add_argument("plan")
    sched.add_argument("--plan-only", action="store_true",
                       help="provisional: simulate, dispatch nothing")
    sched.add_argument("--milestone", help="limit to what a plan milestone requires")
    sched.add_argument("--json", action="store_true")
    rec = sub.add_parser("reconcile", help="compare a plan with a snapshot")
    rec.add_argument("plan")
    rec.add_argument("snapshot")
    rec.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.command == "snapshot":
            result = snapshot_outcome(args.outcome)
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "schedule":
            result = schedule(_load(args.plan), plan_only=args.plan_only,
                              milestone=args.milestone)
            print(json.dumps(result, indent=2) if args.json else render_schedule(result))
            return 0
        findings = reconcile(_load(args.plan), _load(args.snapshot))
        if args.json:
            print(json.dumps({"findings": findings}, indent=2))
        else:
            print("\n".join(f"[{f['kind']}] {f['message']}" for f in findings)
                  if findings else "in sync")
        return 1 if findings else 0
    except Invalid as err:
        print(f"invalid input:\n{err}", file=sys.stderr)
        return 2
    except RuntimeError as err:
        print(f"error: {err}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
