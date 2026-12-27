"""Attribute a supervised transfer and separate overlapping wall time.

Read private receipts only. Keep the fixture validator separate from the
public state projection. The classification applies to the fixed plan.
"""
from pathlib import Path
import json
import sys

from audit_arrival import interval_time
from audit_supervised_transfer import ARM, audit, load, require
from audit_meter import rows
from supervision_trace import snapshot


def coverage(*windows):
    return interval_time(pair for group in windows for pair in group)


def inspect(root, original=None):
    live = (root / "supply").exists()
    checked = audit(root, live=live, original=original)
    path = root / ARM
    events = snapshot(path)
    journal = rows(path, "events.jsonl")
    orders = [e for e in journal if e["kind"] == "order"]
    policy = [(e["seconds"] - e["elapsed"], e["seconds"]) for e in orders]
    real = [t for t in checked["turns"] if t["live"]]
    model = [(t["start"], t["settled"]) for t in real]
    total = checked["provider"]["wall"]
    shared = coverage(model) + coverage(policy) - coverage(model, policy)
    require(min(shared, total - coverage(model, policy)) > -1e-6,
            "Inconsistent call and session clocks")
    times = dict(modelOnly=coverage(model)-shared, simultaneous=max(0, shared),
                 policyOnly=coverage(policy)-shared, other=max(0, total-coverage(model, policy)),
                 wall=total, slotSeconds=sum(end-start for start,end in model))
    first = checked["turns"][0]
    by_role = {role: next((t for t in checked["turns"] if t["role"] == role), None)
               for role in ("tool","late")}
    standby = by_role["late"]
    require(first["role"] == "architect" and by_role["tool"], "No initial review")
    result = dict(checked=checked, seconds=times, trigger="no standby grant")
    if not standby:
        return result

    # Match the first actual grant to the preceding checkpoint and to
    # the returned order, never infer a trigger from the eventual winner.
    order, = [e for e in orders if any(g["request"] == standby["lease"]
                                      for g in e["decision"].get("issued", []))]
    d = order["decision"]
    b = d["observations"]
    grant, = [e for e in events if e["k"] == "order" and "late" in e["granted"]
              and abs(e["t"]/1000-order["seconds"]) < .000501]
    if "supervision" not in grant or load(path/"result.json").get("revisions", 1) != 1:
        result["trigger"] = "replacement plan"
        return result

    state = grant["supervision"]
    alt, = [t for t in state["tasks"] if t["role"] == "late"]
    require(alt["state"] == "active" and order["seconds"] == standby["grant"],
            "Standby grant without an active milestone")
    tool_failed = any(e["role"] == "tool" and e["kind"] == "backjump"
                      and e["seconds"] <= standby["grant"] for e in journal)
    if tool_failed:
        result["trigger"] = "refuted incumbent"
    elif checked["directed"]:
        result["trigger"] = "planner signal"
    elif state["reviewExpired"] and alt.get("was") == "idle":
        # No tool refutation or accepted answer explains the switch.
        prev = b["measurements"]
        cutoff = prev["save-clock"][3]
        require(first["lease"] in d["cancel"] and d["offer"]["team"] == ["tool","late"]
                and d["offer"]["credits"] == ["late"]
                and first["terminal"] == "retired" and checked["signal"] is None
                and prev["save-due-ms"][:2] == d["brief"]["save-due-ms"][:2]
                and alt["deadline"] == state["sample"] + min(300000,b["clock"]["remaining-ms"])
                and state["sample"] >= cutoff and b["timeline"][-1]["kind"] == "timer",
                "Timeout offer does not match pending work and deadlines")
        result["trigger"] = "review timeout"
        result["review"] = dict(deadline=cutoff/1000, sample=state["sample"]/1000,
                                toGrant=order["seconds"]-cutoff/1000,
                                toContext=standby["context"]-cutoff/1000,
                                incumbentDeadline=prev["save-due-ms"][1]/1000,
                                standbyDeadline=alt["deadline"]/1000)
    else:
        result["trigger"] = "unattributed"

    actions = [e["seconds"] for e in journal if e["kind"] == "launched" and e["role"] == "late"]
    require(not actions or min(actions) > standby["context"], "Action preceded standby context")
    result["transfer"] = dict(grant=standby["grant"], context=standby["context"],
                              firstCommand=min(actions, default=None), verified=checked["winner"] == "late")
    if standby["live"]:
        start = standby["start"]
        overlapping = [t["role"] for t in real if t["start"] < start < t["settled"]]
        result["transfer"].update(inference=start, overlapping=overlapping)
    return result


if __name__ == "__main__":
    original = load(Path(sys.argv[2])) if len(sys.argv)>2 else None
    print(json.dumps(inspect(Path(sys.argv[1]), original), indent=2, allow_nan=False))
