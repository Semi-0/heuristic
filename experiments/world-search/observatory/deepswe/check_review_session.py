"""Check actual grants, feedback, strategy retention and proof without inference."""
import argparse
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import time
from unittest.mock import patch

from audit_arrival import verify_repair
from audit_checkpoint_flash import grants_and_leases, roles
from concurrent_feedback import (ARM, CASE, History, LIMIT, choice, goal, interpreter,
                                 load, participants, q, require, save, worker)
from pilot import LOG_BYTES
from solve_session import measurement_columns
from task_adapter import portfolio


def fixture(record):
    return partial(participants,source=record["source"],live=False)


def session(path,record):
    path.mkdir(mode=0o700)
    agent=portfolio(log_bytes=LOG_BYTES,assembly=ARM,measurements=record["measurements"])
    with patch.object(q.control,"fixture_bridge",interpreter):
        result=q.solve(path,q.dry_meter(LIMIT),time.time()+180,CASE,ARM,delay=0,
                       goal=goal,choice=choice,reporter=None,agent=agent,
                       participants=fixture(record),transport="participant_transport.clj")
    save(path/"result.json",result)


def audit(path,record):
    result=load(path/"result.json")
    history=History(path)
    def get(kind,role=None):
        return [r for r in history.events.values() if r["kind"]==kind and
                (role is None or r["role"]==role)]
    require(result["arm"]==ARM and result["case"]==CASE+1 and result["verified"] and
            load(path/"replies.json")==fixture(record)(CASE,ARM,None) and
            not list((path/"model-traces").glob("*/*.gz")),"Unexpected session")
    grants_and_leases(path,history,get,result,LIMIT)
    client=q.control.client("ddb",assembly=ARM)
    checks,jumps,winner,proof=verify_repair(path,CASE,get,result)
    earlier,opening,first,selection=get("order")
    orders=[earlier,opening,first,selection]
    decision=selection["decision"]
    require(earlier["source"]==client.initial and opening["source"]==record["source"]
            and all(o["library_sha256"]==sha256(client.library.encode()).hexdigest()
                    for o in orders if o.get("source")) and
            all(o["decision"]["observations"]["measurements"]==record["measurements"] for o in orders)
            and [roles(o) for o in orders]==[["architect"],[],["right"],["late"]]
            and not any(o["decision"].get("trials") for o in orders[:3])
            and decision["trials"]==[[],["architect"]] and
            [r["op"] for r in decision["retained"]]==["load"] and
            len(get("model_request","architect"))==1 and winner=="late" and len(jumps)==1,
            "Unexpected evidence or allocation")
    req,=get("model_request","late")
    ctx,=get("context","late")
    messages=load(path/(req["id"]+".json"))
    header=json.loads(messages[2]["content"])
    require(ctx["request"]==req["id"] and header["policy"]==record["source"] and
            ctx["projection"]["ids"]==[jumps[0]["digest"]] and
            history.memory.recall("late",jumps[0]["digest"])==messages[3]["content"] and
            header["experiment"]["trials"]==decision["trials"] and
            header["experiment"]["retained"]==[{"op":"load"}],"Worker feedback differs")
    action,=get("launched","late")
    return dict(orders=[roles(o) for o in orders],trials=decision["trials"],
                retained=decision["retained"],decision=selection["elapsed"],
                jump=jumps[0]["seconds"],context=ctx["seconds"],action=action["seconds"],
                checkToAction=action["seconds"]-checks[0]["seconds"],proof=proof,
                wall=result["wall"],patch=result["patch"],grants=result["grants"])


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs",type=Path)
    parser.add_argument("path",type=Path)
    parser.add_argument("--check-only",action="store_true")
    args=parser.parse_args()
    record=load(args.inputs)
    require(measurement_columns(record["measurements"])==record["measurements"],"Unexpected columns")
    worker.check()
    if not args.check_only:
        session(args.path.resolve(),record)
    print(json.dumps(audit(args.path.resolve(),record),indent=2))
