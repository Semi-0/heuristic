"""Reconcile each scripted brief with the exact workers that received it."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alongside_replay import document
from brief_control import PLANS
from goal_tree_control import verify
from observe_pilot import project
from portfolio_source import installed
from task_adapter import require


def compare(root):
    labels = {"direct":"Direct assignment", "brief":"Reading updates", "search":"Search and reading updates"}
    digest = sha256(installed("open")["library"].encode()).hexdigest()
    metrics, arms, patches, schedules = {}, [], set(), []
    for case, source in PLANS.items():
        path = root/case
        rows, times = verify(path, source)
        patches.add((path/"model.patch").read_bytes())
        orders = [e for e in rows if e["kind"] == "order"]
        requests = [e for e in rows if e["kind"] == "model_request"]
        first = min(e["seconds"] for e in rows if e["kind"] == "model_reply" and e["role"] != "architect")
        require(requests[2]["seconds"] < first, "Expected concurrent readers")
        schedules.append([(e["decision"]["offer"], e["decision"].get("agenda"),
                           e["decision"]["issued"]) for e in orders])
        packets = {}
        for i, event in enumerate(orders):
            d = event["decision"]
            require((event.get("library_sha256") == digest if event["source"]
                     else "library_sha256" not in event), "Library mismatch")
            require("brief" not in d["offer"] and "brief" not in d["observations"], "Crossed ports")
            expected = None
            if i and case != "direct":
                expected = dict(turn=d["observations"]["turn"], reported=d["agenda"]["reported"])
                if case == "search":
                    expected.update({"assignments-tried":[5,4], "changed-order":True,
                                     "readers":["left","right"], "writer":"tool"})
            require(("brief" not in d if expected is None else d.get("brief") == expected),
                    "Unexpected brief")
            for grant in d["issued"]:
                token = tuple(grant["request"])
                require(token not in packets, "Duplicate token")
                packets[token] = expected
        for request in requests:
            messages = json.loads((path/(request["id"]+".json")).read_text())
            header = json.loads(messages[2]["content"])
            packet = header.get("board",header)["experiment"]
            expected = packets.pop(tuple(request["lease"]))
            require(("brief" not in packet if expected is None else packet.get("brief") == expected),
                    "Worker received stale or altered data")
            if request["role"] != "architect":
                require(header["policy"] == source, "Worker saw another policy")
                require(packet["retained"] == ([{"op":"load"},{"op":"rewrite","name":"priority"}]
                                               if case == "search" else []), "Wrong retained strategy")
        require(not packets, "Unaccounted briefing")
        view = project([{k:v for k,v in e.items() if k != "usage"} for e in rows], 0)
        require(all("brief" not in r and "source" not in r for r in view), "Public data leak")
        decisions = [(i,r) for i,r in enumerate(view) if r["k"] == "order"]
        for (i, event), receipt in zip(decisions, orders, strict=True):
            decision = receipt["decision"]
            require(("brief" in decision) == bool(event.get("briefed")), "Missing briefing")
            if "brief" in decision:
                event["brief"] = decision["brief"]
            if receipt["role"] == "architect":
                event["source"] = source
            for task, name in zip(event.get("goals", []), ("Value","Unit","Product")):
                task["name"] = name
        change = decisions[1][0]
        require([i for i,e in decisions if "strategySize" in e] ==
                ([change] if case == "search" else []), "Missing strategy change")
        if case == "search":
            require(all(e.get("priorStrategy") == change for _,e in decisions[2:]), "Wrong strategy link")
        metrics[case] = dict(**times, choice=round(1000*orders[1]["elapsed"]), event=change+1,
                             last=decisions[-1][0]+1, orders=len(orders),
                             leases=len((path/"leases.jsonl").read_text().splitlines()))
        arms.append(dict(pair=len(arms)+1, label=labels[case], client="ddb", events=view, **times))
    require(len(patches) == 1 and schedules[0] == schedules[1] == schedules[2],
            "Assignment, application or scheduling diverged")
    return metrics, document(arms)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    summary, page = compare(args.folder)
    if args.replay:
        args.replay.write_text(page)
    print(json.dumps(summary, indent=2))
