"""Audit the two response-window paths from actual grants and ticket lifetimes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_arrival import verify_repair
from audit_checkpoint_flash import roles
from audit_worker import History, grants_and_leases, load, regression_notice
from window_feedback import (ARM, CASE, DELAY, LIMIT, SOURCE, TIMES, options, participants,
                             q, require, response)


def audit(path, reply, ms):
    history = History(path)
    def get(kind,role=None):
        return [r for r in history.events.values() if r["kind"] == kind and
                (role is None or r["role"] == role)]
    result = load(path/"result.json")
    require(result["arm"] == ARM and result["case"] == CASE+1 and result["delay"] == DELAY and
            result["verified"] and load(path/"replies.json") == participants(CASE,ARM,reply,ms=ms)
            and not list((path/"traces").glob("*/*.gz")), "Unexpected run")
    grants_and_leases(path,history,get,result,LIMIT)
    client = q.control.client("ddb",assembly=ARM)
    checks,jumps,winner,proof = verify_repair(path,CASE,get,result)
    orders = get("order")
    start,installed,first,window,*rest = orders
    opening,consult = get("model_request","architect")
    accepted = [e for e in get("order","architect") if e != installed]
    require(start["source"] == client.initial and installed["source"] == SOURCE and
            all(e["decision"]["status"]=="scheduled" for e in orders) and
            all(e["library_sha256"] == sha256(client.library.encode()).hexdigest()
                for e in orders if e.get("source")) and
            [roles(o) for o in orders[:4]] == [["architect"],[],["right"],["architect"]] and
            opening["purpose"]=="author" and consult["purpose"]=="consult"
            and consult["lease"]==window["decision"]["issued"][0]["request"]
            and history.owners[consult["id"]] == history.owners[opening["id"]],
            "Incorrect start or invitation")
    grant = window["decision"]
    due = (grant["observations"]["clock"]["elapsed-ms"]+10000)/1000
    require(grant["alarm"] and grant["from-sample"] and grant["await-idle"] and
            grant["offer"]["wake-ms"]==10000 and jumps[0]["seconds"] <= window["seconds"] < due,
            "Missing reaction window")
    started, = get("launched","left")
    stop, = get("withdraw","left")
    effect, = [e for e in get("effect","left") if e["instruction"]["op"]=="shell"]
    require(effect["ticket"] == stop["ticket"] and started["operation"]=="rest"
            and not get("output","left") and started["seconds"] <= checks[0]["seconds"]
            and stop["seconds"] <= get("released","left")[0]["seconds"] <= proof,
            "Sibling was not pending or its result was used")
    def delivered(req,policy):
        role = req["role"]
        ctx, = [e for e in get("context",role) if e["request"] == req["id"]]
        msgs = load(path/(req["id"]+".json"))
        header = json.loads(msgs[2]["content"])
        require(ctx["lease"] == req["lease"] and header["worker"] == role and
                header["policy"] == policy and header["clock"]["workers"]["left"]["tool-ms"] >= 0,
                "Incorrect effective policy or sibling clock")
        for jump in jumps:
            if jump["seconds"] > req["seconds"]:
                continue
            key = jump["digest"]
            notice = history.memory.recall(role,key)
            require(key in ctx["projection"]["ids"] and notice in [m["content"] for m in msgs[3:]]
                    and json.loads(notice) == regression_notice(key,jump["role"]), "Missing feedback")
        return ctx["seconds"]
    planner = delivered(consult,SOURCE)
    terminal, = [e for e in get("model_reply","architect")+get("retired","architect")
                 if e["request"]==consult["id"]]
    require(terminal["lease"] == consult["lease"] and terminal["seconds"]>=planner,
            "Unmatched reviewer reply")
    if ms:
        alarm, = get("timer")
        require(not accepted and not get("intent","architect") and
                terminal["kind"]=="retired" and terminal["seconds"] >= proof and
                due <= alarm["seconds"]+.001 and alarm["seconds"] <= rest[0]["seconds"]
                and [roles(o) for o in rest] == [["tool"],["late"]] and
                all("architect" in o["decision"]["offer"]["team"] for o in rest),
                "Late reply bypassed the fallback or the running review was lost")
    else:
        require(not get("timer") and accepted == rest and len(rest)==1 and
                terminal["kind"]=="model_reply" and terminal["seconds"] <= rest[0]["seconds"] < due
                and rest[0]["source"] == reply["source"] and roles(rest[0])==["late"],
                "Timely revision did not supersede the fallback")
    actions = []
    for order in rest:
        item, = order["decision"]["issued"]
        role = item["role"]
        req, = get("model_request",role)
        command, = get("launched",role)
        ctx = delivered(req,SOURCE if ms else reply["source"])
        require(item["request"] == req["lease"] and command["operation"] == options(CASE)[role]
                and order["seconds"] <= req["seconds"] <= ctx <= command["seconds"] < stop["seconds"],
                "Wrong worker command or delayed tool returned first")
        actions.append(dict(role=role,grant=order["seconds"],context=ctx,command=command["seconds"]))
    require([c["role"] for c in checks]==["right"]+[a["role"] for a in actions]
            and winner=="late" and result["revisions"]==1+len(accepted),"Unexpected candidate path")
    return dict(delayMs=ms,firstCheck=checks[0]["seconds"],jump=jumps[0]["seconds"],
                pendingStart=started["seconds"],pendingEnd=stop["seconds"],planner=planner,due=due,
                alarm=get("timer")[0]["seconds"] if ms else None,terminal=terminal["kind"],
                returned=terminal["seconds"],adopted=bool(accepted),actions=actions,
                checkToAction=actions[0]["command"]-checks[0]["seconds"],grants=result["grants"],
                decisions=sum(e["elapsed"] for e in orders),proof=proof,wall=result["wall"],
                patch=result["patch"],backjumps=len(jumps))


def compare(root,archive):
    reply = response(archive)
    results = {name:audit(root/name,reply,ms) for name,ms in TIMES.items()}
    require(len({row["patch"] for row in results.values()})==1,"Patch mismatch")
    return results


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("root",type=Path)
    args=parser.parse_args()
    print(json.dumps(compare(args.root,args.archive),indent=2))
