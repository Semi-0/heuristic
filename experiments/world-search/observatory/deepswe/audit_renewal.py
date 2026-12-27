"""Audit the two paired scan controls and optionally render a private replay."""
import argparse
import json
from pathlib import Path

from alongside_replay import document
from audit_finished import journal
from audit_scan import verify
from check_grader import require
from observe_pilot import project

LABELS = {
    "old1": "7 s delay · On demand",
    "old2": "Immediate · On demand",
    "new2": "Immediate · Reserved",
    "new1": "7 s delay · Reserved",
}


def measure(folder, case):
    path = folder/case
    result = verify(path, "scan", 7)
    result.pop("at_limit")
    rows = journal(path/"events.jsonl")
    orders = [e for e in rows if e["kind"] == "order"]
    decisions = [e["decision"] for e in orders]
    reserved = case.startswith("new")
    require([(i, d["renewed"]) for i, d in enumerate(decisions) if "renewed" in d]
            == ([(7, True)] if reserved else []), "Unexpected renewal")
    require([i for i, d in enumerate(decisions) if "preparation" in d] == [0, 8]
            and decisions[0]["preparation"]["reserved"] is True, "Unexpected evaluator lifetime")
    prep = decisions[8]["preparation"]
    grant, following = orders[7:9]
    call = [e for e in rows if e["kind"] == "model_request"][7]
    reply, = [e for e in rows if e["kind"] == "model_reply" and e["request"] == call["id"]]
    begin = following["seconds"] - following["elapsed"]
    lag = reply["seconds"] - call["seconds"]
    require(grant["seconds"] <= call["seconds"] < reply["seconds"] <= begin
            and (lag >= 7 if case.endswith("1") else lag < 7), "Wrong feedback interval")
    require(prep.get("reserved", False) is reserved and
            (prep["prepared-ns"] > 0 if reserved else prep["prepared-ns"] == 0),
            "Wrong preparation")
    phases = decisions[8]["phases-ns"]
    work = {k:phases[k]/1e9 for k in ("world", "bindings", "source", "result")}
    wait = prep["startup-ns"]/1e9
    other = following["elapsed"] - wait - sum(work.values())
    require(min(*work.values(), wait, other) >= 0 and result["cold"] == following["elapsed"],
            "Unreconciled evaluator time")
    result.update(wait=wait, library=prep["prepared-ns"]/1e9, grant=grant["elapsed"],
                  gap=begin-grant["seconds"], reply=lag, other=other, **work)
    return rows, result


def compare(folder):
    results, arms, patches = {}, [], set()
    for case, label in LABELS.items():
        rows, result = measure(folder, case)
        patches.add((folder/case/"model.patch").read_bytes())
        # Only the two scripts already checked by verify() may be displayed.
        for event in rows:
            event.pop("usage", None)
        events = project(rows, 0)
        orders = [(i, e) for i, e in enumerate(events, 1) if e["k"] == "order"]
        for (_, order), raw in zip(orders, (r for r in rows if r["kind"] == "order"), strict=True):
            if raw["source"] is not None:
                order["source"] = raw["source"]
        result.update(grant_event=orders[7][0], next_event=orders[8][0])
        results[case] = result
        arms.append(dict(pair=len(arms)+1, label=label, client="ddb", events=events,
                         calls=result["calls"], proof=round(1000*result["proof"]),
                         wall=round(1000*result["wall"]), cost=round(1000*result["policy"])))
    require(len(patches) == 1, "Different patches")
    return results, arms


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    results, arms = compare(args.folder)
    if args.replay:
        args.replay.write_text(document(arms))
    print(json.dumps(results, indent=2))
