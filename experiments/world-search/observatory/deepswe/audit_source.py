"""Reconcile private scripted source, worker packets, agenda, proof and replay."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alongside_replay import document
from goal_tree_control import verify
from observe_pilot import project
from portfolio_source import installed
from source_control import SOURCES
from task_adapter import require


def compare(root):
    arms, metrics, patches = [], {}, set()
    config = installed("open")
    library = config["library"]
    digest = sha256(library.encode()).hexdigest()
    for name, source in SOURCES.items():
        path = root/name
        events, times = verify(path, source)
        patches.add((path/"model.patch").read_bytes())
        orders = [e for e in events if e["kind"] == "order"]
        requests = [e for e in events if e["kind"] == "model_request"]
        first = min(e["seconds"] for e in events if e["kind"] == "model_reply" and e["role"] != "architect")
        require(requests[2]["seconds"] < first, "Expected both reader requests before the first reply")
        for order in orders:
            require((order.get("library_sha256") == digest if order["source"]
                     else "library_sha256" not in order), "Changed file boundaries or library")
        actions = [
            dict(op="load", source="(define priority (strategy:instrument (network [n] (range 0 (- n 1)))))"),
            dict(op="rewrite", name="priority",
                 source="(define priority (strategy:instrument (network [n] (data:vector 1 0)))\n)"),
        ] if name == "search" else []
        expected = [{k:v for k,v in row.items() if k != "source"} for row in actions]
        require(orders[1]["decision"].get("retained", []) == actions, "Unexpected strategy adoption")
        require(not any(e["decision"].get("retained") for e in orders if e is not orders[1]),
                "Unexpected second adoption")
        for request in requests[1:]:
            messages = json.loads((path/(request["id"]+".json")).read_text())
            header = json.loads(messages[2]["content"])
            require(header["policy"] == source and header["experiment"]["retained"] == expected
                    and library not in messages[2]["content"], "Wrong source or strategy feedback")

        view = project([{k:v for k,v in e.items() if k != "usage"} for e in events], 0)
        position, = [i for i, row in enumerate(view, 1) if row["k"] == "order" and row["r"] == "architect"]
        for row in view:
            if row["k"] == "order" and row["r"] == "architect":
                row["source"] = source
            if "goals" in row:
                for step, label in zip(row["goals"], ["Value","Unit","Product"], strict=True):
                    step["name"] = label
        label = "Compare two search orders" if name == "search" else "Direct assignment"
        arms.append(dict(pair=len(arms)+1, label=label, client="ddb", events=view, **times))
        metrics[name] = dict(**times, orders=len(orders), leases=len((path/"leases.jsonl").read_text().splitlines()),
                             event=position, units=len(source.encode("utf-16-le"))//2,
                             choice=round(1000*orders[1]["elapsed"]))
    require(len(patches) == 1, "Different products")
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
