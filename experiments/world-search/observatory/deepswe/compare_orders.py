"""Compare scripted controls, including allocator rebuild and full proof time.

All inputs must pass the independent agenda audit. Model messages keep their
full contents. No provider, lease issuer, shell or evaluation client is opened.
"""
import argparse
import json
from pathlib import Path
from statistics import median

from audit_agenda import verify
from audit_finished import journal
from check_grader import require


def normalized(folder, rows):
    # The IDs come from fresh sessions. Preserve their identity relationships
    # and the order of pending roles, steps, grants, tool results and messages.
    names = {}

    def local(value):
        return names.setdefault(value, len(names))

    logical = []
    for row in rows:
        event = dict(row)
        kind = event["kind"]
        if kind == "model_request":
            event["messages"] = json.loads((folder/(event["id"]+".json")).read_text())
        for key in ("id", "after", "request", "ticket", "head", "submitted"):
            if event.get(key) is not None:
                event[key] = local(event[key])
        if "pending" in event:
            event["pending"] = [(role, local(ticket)) for role, ticket in event["pending"]]
        for clock in ("seconds", "elapsed"):
            event.pop(clock, None)
        if kind == "opening":
            del event["timing"]
        if kind == "preparation":
            event["timing"] = {"reserved": event["timing"]["reserved"]}
        if kind == "context":
            event["projection"] = {k:v for k,v in event["projection"].items()
                                   if k not in ("retrieve-and-count-ns", "base-ns", "select-ns")}
        if kind == "order":
            decision = event["decision"].copy()
            decision.pop("phases-ns", None)
            if "preparation" in decision:
                prep = decision["preparation"]
                decision["preparation"] = {k:v for k,v in prep.items()
                                           if k not in ("startup-ns", "prepared-ns")}
            event["decision"] = decision
        logical.append(event)
    return logical


def read_control(folder):
    result = verify(folder)
    rows = journal(folder/"events.jsonl")
    ledger = [json.loads(line) for line in (folder/"leases.jsonl").read_text().splitlines()]
    for entry in ledger:
        del entry["ms"]
    require(len(ledger)==44 and ledger[-1]["idle"]==4 and ledger[-1]["sealed"],
            "Expected the complete, retired agenda ledger")
    orders = [e for e in rows if e["kind"]=="order"]
    require(len(orders)==14 and [i for i,e in enumerate(orders) if e["decision"].get("reused") is False]==[9],
            "Unexpected evaluator lifetime")
    require([i for i,e in enumerate(orders) if e["decision"].get("reused")]==[2,4,6,8,10,12,13],
            "Unexpected reuse pattern")
    # Disjoint phases. The warm callback at order 2 invites only the planner.
    times = [e["elapsed"] for e in orders]
    reused = [times[i] for i in (4,6,8,10,12,13)]
    result["orders"] = dict(bootstrap=sum(times[:3]), revisions=sum(times[i] for i in (3,5,7,11)),
                            rebuild=times[9], reuse=sum(reused))
    require(abs(sum(result["orders"].values())-result["order_total"])<1e-6,
            "Incomplete order accounting")
    result["solver_wake_median"] = median(reused)
    result["receipts"] = sum(e["elapsed"] for e in rows if e["kind"]=="receipt")
    return result, normalized(folder,rows), ledger


def compare(folders):
    results = []
    for folder in folders:
        result, events, ledger = read_control(folder)
        if results:
            require(result["patch"]==results[0]["patch"], "Different verified diff")
            for label, expected, actual in (("journal", original, events), ("lease", baseline, ledger)):
                require(len(actual)==len(expected), f"Different {label} length")
                for i,(before,after) in enumerate(zip(expected,actual)):
                    changed = [key for key in before.keys() | after.keys() if before.get(key)!=after.get(key)]
                    require(before==after, f"{folder.name} {label} {i} differs in {changed}")
        else:
            original, baseline = events, ledger
        results.append(result)
    return dict(events=len(original), leases=len(baseline), controls=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path)
    args = parser.parse_args()
    require(len(args.folders)>1,"Need a baseline and at least one other control")
    print(json.dumps(compare(args.folders),indent=2))
