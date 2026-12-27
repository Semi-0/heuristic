"""Exercise optional dependency plans using scripted replies and fixed local tools."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

import agenda_control as control
from audit_finished import journal
from audit_incremental import continuations
from audit_open import journal_leases
from pilot_metrics import read
from task_adapter import require

PROGRAM = """;; Share both readings. Signal ready when your reading is available.
(define inputs
  (agenda:both (agenda:task "value" "left" (data:vector) "Share the value")
               (agenda:task "unit" "right" (data:vector) "Share the unit")))
(define steps (agenda:after inputs "product" "tool" "Commit the product and submit"))
(define reports
  (network [rows b]
    (define signals (data:supersets rows (data:record :kind "signal-ready")))
    (define peers (allocation:among (data:vector "left" "right") (data:column signals :source)))
    (data:values (data:record "left" "value" "right" "unit") peers)))
(define plan (plan:goals steps reports goals:in-order))"""


def replies(source=PROGRAM):
    def reply(action, **fields):
        return dict(text=json.dumps(dict(action=action, **fields)))
    return dict(architect=[dict(text=source)],
                left=[reply("share", command="measure-value"), reply("signal", name="ready")],
                right=[reply("share", command="measure-unit"), reply("signal", name="ready")],
                tool=[reply("inspect", command="commit-product"), reply("submit")])


def verify(path, source=PROGRAM):
    events = journal(path/"events.jsonl")
    continuations(events)
    journal_leases(path)
    require(read(path/"replies.json") == replies(source), "Changed replies")
    result = read(path/"result.json")
    digest = sha256((path/"model.patch").read_bytes()).hexdigest()
    require(result["patch"] == digest and result["calls"] == 7 and result["product"] == 42 and
            result["revisions"] == 1 and result["support"] == 3, "Changed result")
    orders = [e for e in events if e["kind"] == "order"]
    initial = control.client("ddb", assembly="open").initial
    require([(e["role"], e["source"]) for e in orders if e["source"] is not None] ==
            [("goal", initial), ("architect", source)], "Unexpected program")
    packets = []
    grants = []
    issued, requests, signals = [], [], set()
    for e in events:
        if e["kind"] == "signal":
            require(e["name"] == "ready" and e["role"] in ("left", "right"), "Unknown report")
            signals.add({"left": "value", "right": "unit"}[e["role"]])
        if e["kind"] == "order":
            d = e["decision"]
            require(d["status"] == "scheduled" and "agenda" not in d["offer"], "Invalid lease")
            view = d.get("agenda")
            if view is not None:
                require(set(view["reported"]) == signals, "Reports differ from signals")
            names = [entry["role"] for entry in d["issued"]]
            issued.extend(entry["request"] for entry in d["issued"])
            if names:
                grants.append(names)
        if e["kind"] == "model_request":
            role = e["role"]
            requests.append(e["lease"])
            messages = json.loads((path/(e["id"]+".json")).read_text())
            header = json.loads(messages[2]["content"])
            packet = header.get("board", header)["experiment"]
            require(packet.get("agenda") == view, "Mismatched task feedback")
            if role == "architect":
                require(view is None, "Premature task declaration")
                continue
            tasks = view["tasks"]
            require([v["id"] for v in tasks] == ["value", "unit", "product"] and
                    tasks[-1]["needs"] == ["value", "unit"], "Lost dependencies")
            opened = [v["worker"] for v in tasks if v["id"] in view["open"]]
            require(role in opened, "Unrequested lease")
            require(("tool" in opened) == (set(view["reported"]) == {"value", "unit"}),
                    "Wrong join")
            packets.append(role)
    require(issued == requests and len(issued) == 7 and
            grants[:2] == [["architect"], ["left", "right"]] and
            sorted(packets) == ["left", "left", "right", "right", "tool", "tool"] and
            packets[-2:] == ["tool", "tool"], "Wrong task order")
    proof, = [e for e in events if e["kind"] == "verified"]
    require(proof["proof"]["premise-count"] == 3 and
            [e["digest"] for e in events if e["kind"] == "promoted"] == [digest],
            "Missing proof or different promotion")
    return events, dict(calls=len(requests), wall=round(1000*result["wall"]),
                        proof=round(1000*proof["seconds"]),
                        cost=round(1000*sum(e["elapsed"] for e in orders)))


def replay(events, summary):
    from alongside_replay import document
    from observe_pilot import project

    rows = project([{k: v for k, v in e.items() if k != "usage"} for e in events], 0)
    for row in rows:
        if row["k"] == "order" and row["r"] == "architect":
            row["source"] = PROGRAM
        if "goals" in row:
            for step, name in zip(row["goals"], ["Value", "Unit", "Product"], strict=True):
                step["name"] = name
    return document([dict(pair=1, client="ddb", label="Two readings and a product",
                          events=rows, **summary)])


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    if not args.audit:
        control.exercise(args.folder, assembly="open", responses=replies, revisions=1)
    events, summary = verify(args.folder)
    if args.replay:
        args.replay.write_text(replay(events, summary))
    print(summary)
