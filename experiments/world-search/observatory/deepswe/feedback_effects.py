"""Private, read-only replay inputs for direct openings and their first review."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

from audit_checkpoint_flash import audit as checkpoint
from audit_concurrent_feedback import audit as concurrent, clients
from concurrent_feedback import History, load, require, save, q
from dialogue import action_body, unique


def inputs(path, assembly, name, retired=False):
    history = History(path)
    events = list(history.events.values())
    def find(kind, **fields):
        return [e for e in events if e["kind"] == kind and
                all(e.get(key) == value for key, value in fields.items())]
    client = q.control.client("ddb", assembly=assembly)
    direct, = find("direct")
    review, = find("model_request", purpose="consult")
    orders = find("order")
    require(orders[0]["source"] == client.initial and review["role"] == "architect" and
            direct["seconds"] < review["seconds"] and
            all(e["library_sha256"] == sha256(client.library.encode()).hexdigest()
                for e in orders if e.get("source")), "Changed program or unexpected opening")
    record = dict(name=name, library=client.library, orders=orders, direct=direct["workers"])
    if retired:
        terminal, = find("retired", request=review["id"])
        verified, = find("verified")
        response = clients(path,"response")[review["id"]]["response"]
        answer = json.loads(action_body(response,True)[0]["text"],object_pairs_hook=unique)
        require(terminal["seconds"] > verified["seconds"] and answer["action"] == "revise" and
                not response["truncated?"] and not find("intent",role="architect") and
                orders[-1]["seconds"] < review["seconds"], "Review was not an unused revision")
        return dict(record,proposal=answer["source"])
    revision, = find("intent", role="architect", action="revise")
    change, = [e for e in orders if e["role"] != "goal"]
    require(not direct.get("proposal") and orders[0]["role"] == "goal" and
            change["role"] == "architect" and change["decision"]["status"] == "scheduled" and
            review["seconds"] <= revision["seconds"] <= change["seconds"],
            "Expected first revision after direct work")
    return dict(record,orders=orders[:orders.index(change)+1])


def collect(checks, saved, joint):
    checked = checkpoint(checks/"flash")
    require(checked == load(checks/"flash-audit.json") and
            concurrent(joint/"live",saved,live=True) == load(joint/"live-audit.json"),
            "Earlier audit changed")
    changes = [inputs(checks/"flash"/str(i)/"checkpoint","checkpoint",f"checkpoint-{i}")
               for i, pair in enumerate(checked["pairs"],1) if pair["checkpoint"]["admitted"]]
    changes.append(inputs(saved/"live"/"recovery","recovery","recovery"))
    changes.append(inputs(checks/"second"/"clock","checkpoint","clock"))
    return dict(changes=changes,retired=inputs(joint/"live"/"recovery","recovery","joint",True))


def effects(record, evaluated):
    """Keep simulated offers, real grants and preserved pending work distinct."""
    summary = []
    for row, diff in zip(record["changes"],evaluated["changes"],strict=True):
        order = row["orders"][-1]
        decision = order["decision"]
        board = decision["observations"]
        ready = board["roster"]["ready"]
        direct = [r for r in ready if r in row["direct"]]
        pending = [r for r,v in board["clock"]["workers"].items() if "tool-ms" in v]
        require(diff["name"] == row["name"] and diff["turn"] == board["turn"] and
                diff["direct-ready"] == direct and diff["revision-ready"] == ready and
                diff["replacement"]["plan"] == decision["offer"], "Wrong decision replay")
        same, widened, selected = [diff[k]["plan"]["credits"]
                                   for k in ("incumbent","expanded","replacement")]
        issued = [r["role"] for r in decision["issued"]]
        require(all(r in selected for r in issued), "Unexpected grant")
        summary.append(dict(name=row["name"],prior=same,expanded=widened,selected=selected,
                            issued=issued,added=[r for r in issued if r not in same],
                            running=board["roster"]["running"],pendingTools=pending))
    control = evaluated.get("retired")
    require(bool(control) == bool(record.get("retired")), "Missing retired review")
    replay = None
    if control:
        def workers(path):
            return [[r for r in step["plan"]["credits"] if r != "architect"] for step in path]
        require(control["handoff"][0]["plan"] == record["retired"]["orders"][-1]["decision"]["offer"],
                "Wrong handoff")
        a,b = workers(control["handoff"]),workers(control["retired"])
        replay = dict(active=a,proposed=b,sameWorkers=a==b)
    return dict(changes=summary,retired=replay)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("checks","saved","joint","output"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    save(args.output,collect(args.checks,args.saved,args.joint))
