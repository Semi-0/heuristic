"""Check the staged client against the fixed revision and accepted scheduler records."""
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys

from check_milestones import DIGEST, load, pilot, require, save, task_owner
from portfolio_ports import bind


def profile():
    original = pilot.client("ddb", assembly="guarded")
    cls = task_owner.CLIENTS["ddb"]
    config = json.loads(json.dumps(vars(original)))
    require(type(original) is cls and vars(cls(**config)) == config, "Nonstandard client")
    return original


def prepare(root, target):
    agent = profile()
    orders = [r for r in map(json.loads,(root/"events.jsonl").read_text().splitlines())
              if r["kind"]=="order"]
    order = orders[-1]
    require(order["decision"]["status"]=="scheduled" and order["role"]=="architect"
            and sha256(order["source"].encode()).hexdigest()==DIGEST
            and order["decision"]["offer"]["credits"]==["late"]
            and "brief" not in order["decision"], "Need a baseline with the original unsupervised decision")
    save(target,dict(library=agent.library, source=order["source"],
                     board=order["decision"]["observations"],initial=agent.initial))


def inspect(probe, ledger):
    # The fixture supplies the scheduler's controlled next board. Reconstruct
    # every register transition independently using the actual Python channel.
    client = profile()
    require(load(probe)["library"] == client.library, "Different installed library")
    rows = list(map(json.loads, ledger.read_text().splitlines()))
    require([r["ms"] for r in rows] == [0,60000,61000,120000,121000,155000,170000,1055000,1056000],
            "Missing a control or terminal sample")
    response = None
    def send(op, **payload):
        return response
    channel = bind(send, client.assembly)
    prior = None
    elapsed = []
    grants = []
    for r in rows:
        response = r
        board = {"roster":{}}
        source = load(probe)["source"] if prior is None else None
        reply = channel("order", observations=board, source=source)
        require(board.get("measurements") == prior and board["registers"]==1,
                "Accepted columns did not reach the next decision")
        prior = {k:v for k,v in reply["brief"].items() if k.startswith("save-")}
        require(reply["status"]=="scheduled" and reply["issued"]==reply["plan"]["credits"],
                "Unexpected grant or refusal")
        grants.extend(reply["issued"])
        cost = sum(reply["phases-ns"][k] for k in ("world","bindings","source","result"))/1e9
        elapsed.append(cost)
    require(grants == ["late","architect","architect","late","architect","tool","architect"],
            "Unexpected grant count or order")
    require(rows[5]["origin"]==1 and not rows[5].get("resample")
            and rows[6]["origin"]==2 and rows[6]["brief"]["replies"][2],
            "The continuation change was not exercised")
    require(rows[2]["cancel"]==["late"] and rows[7]["cancel"]==["tool"]
            and not rows[-1].get("alarm") and not rows[-1]["plan"]["team"],
            "Missing withdrawal or closure")
    return dict(decisions=len(rows),grants=grants,seconds=elapsed,median=statistics.median(elapsed),
                total=sum(elapsed),peak=max(elapsed),source=DIGEST)


if __name__=="__main__":
    op, first, second = sys.argv[1:]
    if op=="prepare":
        prepare(Path(first), Path(second))
    elif op=="inspect":
        print(json.dumps(inspect(Path(first),Path(second)),indent=2))
    else:
        raise SystemExit("Use prepare BASELINE PROBE or inspect PROBE LEDGER")
