"""Audit one opening per local solve. No model access or evaluation of source."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean

from audit_arrival import verify_repair
from audit_provider import leg
from audit_questions import trace as provider_trace
from audit_worker import History, check_supply, grants_and_leases, load
from journal_replay import trace
from measured_opening import LIMIT, costs, goal, options, previous, require, scripts
from portfolio_source import installed


def inputs(path,i,values,get):
    config=installed("delegated")
    first=get("order")[0]
    req=get("model_request")[0]
    uid=req["id"]
    context,=[e for e in get("context","architect") if e["request"]==uid]
    receipt,=[e for e in get("model_reply","architect") if e["request"]==uid]
    p=context["projection"]
    messages=load(path/(uid+".json"))
    system,user,packet=messages
    header=json.loads(packet["content"])
    board=header["board"]
    require(req["role"]=="architect" and req["purpose"]=="author"
            and receipt["lease"]==req["lease"] and receipt["status"]=="accepted"
            and first["seconds"]<=req["seconds"]<=context["seconds"]<=receipt["seconds"]
            and p["status"]=="ready" and p["reserve"]==LIMIT.output
            and p["limit"]==LIMIT.context and not p["ids"],"Unexpected opening")
    require(system["role"]=="system" and system["content"].startswith(config["author"]+"\n\n")
            and user==dict(role="user",content=goal(i)) and packet["role"]=="user"
            and header["active"]==first["source"]==config["initial"]
            and board["measurements"]==values and board["allocation"]["issued"]==["architect"]
            and board["remaining"]==LIMIT.calls-1 and board["revisions"]==board["rejected"]==0
            and board["clock"]==first["observations"]["clock"]
            and board["timeline"]==first["observations"]["timeline"]
            and board["roster"]["authors"]==["left","right","tool","late"],"Unexpected planner input")
    return req,p,receipt,messages


def trial(path,i,arm,values,charges,*,fixture=None):
    history=History(path)
    def get(kind,role=None):
        return [r for r in history.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    result=load(path/"result.json")
    require(result["arm"]==arm and result["case"]==i+1 and result["delay"]==0 and
            (path/"opening-only").is_file() and not (path/"second-consultation").exists()
            and load(path/"measurements.json")==values and load(path/"replies.json")==scripts(i,fixture),
            "Fixture or measurements changed")
    grants_and_leases(path,history,get,result,LIMIT)
    req,p,receipt,messages=inputs(path,i,values,get)
    def check(folder,wires,record):
        wire,=wires
        reply=provider_trace(folder,req,wire,limits=LIMIT)
        require(not wire["tool"] and not wire["body"].get("tools")
                and wire["body"]["messages"]==messages and p["tokens"]==wire["usage"]["prompt_tokens"]
                and receipt["usage"]==wire["usage"],"Mismatched delivery")
        return reply
    if fixture is None:
        cost=leg(path.parent,path.name,charges,False,limits=LIMIT,expected_calls=1,review=check)
        reply=cost.pop("outcome")
        source="" if reply["truncated?"] else reply["text"]
    else:
        require(not any((path/"traces").glob("*/*.gz")),"Unexpected inference")
        source=fixture
        cost=dict(wall=result["wall"],tokens=0,calls=[])
    orders=get("order")
    attempts=get("order","architect")
    require(cost["wall"]>=result["wall"] and not get("direct")
            and attempts and attempts[0]["source"]==source and attempts[0]["seconds"]>=receipt["seconds"]
            and all(o["observations"]["measurements"]==values and
                    o["decision"].get("observations",{}).get("measurements",values)==values
                    for o in orders),"Different source or observations")
    admitted=attempts[0]["decision"]["status"]=="scheduled"
    require(all(o["decision"]["status"]=="invalid" for o in attempts[1:])
            and all(e["operation"]==options(i)[e["role"]] for e in get("launched"))
            and all(e["readers"]==[e["role"]] for e in get("evidence") if e["category"]=="shell")
            and (not result["verified"] or admitted and result["revisions"]==1),"Unexpected replacement or worker")
    checks,jumps,winner,proof=verify_repair(path,i,get,result,fixed_first=False)
    groups=[[x["role"] for x in o["decision"]["issued"]] for o in orders if o["decision"].get("issued")]
    require(groups[0]==["architect"] and (not proof or groups[1:]),"Missing dispatch")
    view=trace(path,scripts=(),scripted=True)
    require(not any("source" in e for e in view["events"]),"Exposed model source")
    return dict(case=i+1,arm=arm,**cost,groups=groups,grants=result["grants"],admitted=admitted,
                formulation=receipt["seconds"]-req["seconds"],admission=attempts[0]["seconds"],
                sourceDigest=sha256(source.encode()).hexdigest(),policy=sum(o["elapsed"] for o in orders),
                checks=[e["role"] for e in checks],backjumps=len(jumps),verified=bool(proof),
                proof=proof,winner=winner,patch=result.get("patch"),solver=result["wall"])


def audit(root,decisions,reviews):
    past=previous(decisions,reviews)["trials"]
    terminal=load(root/"terminal.json")
    require(len(terminal)==5,"Missing openings")
    charges,trials={},[]
    for i,rec in enumerate(terminal):
        path=root/str(i+1)
        require(rec==load(path/"result.json"),"Changed terminal record")
        row=trial(path,i,"opening",costs(past,i),charges)
        if row["verified"]:
            require(row["patch"]==past[i]["skip"]["patch"],"Unmatched patch")
        trials.append(row)
    check_supply(root,charges,owners=5,limits=LIMIT)
    verified=[r for r in trials if r["verified"]]
    return dict(trials=trials,verified=len(verified),admitted=sum(r["admitted"] for r in trials),
                meanProof=mean(r["proof"] for r in verified) if verified else None,
                meanWall=mean(r["wall"] for r in trials),meanPlanning=mean(r["formulation"] for r in trials),
                tokens=sum(r["tokens"] for r in trials),calls=len(charges))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("decisions",type=Path)
    parser.add_argument("reviews",type=Path)
    opts=parser.parse_args()
    print(json.dumps(audit(opts.root,opts.decisions,opts.reviews),indent=2))
