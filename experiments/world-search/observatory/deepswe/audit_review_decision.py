"""Audit the optional second consultation using only saved local receipts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median
from audit_live_review import History, check_supply, confirm_retirement, ledger, load, verify_repair
from audit_meter import read
from audit_provider import leg
from audit_questions import check_trace
from audit_worker import regression_notice
from dialogue import QUESTION as ASK, CONSULT, action_body, parse
from journal_replay import trace
from review_decision import (ARMS, LIMIT, QUESTION, goal, measurements, options, order,
                             program, q, receipts, require, scripts)


def indexed(path,requests,side):
    data=[read(f) for f in (path/"traces").glob(f"*/*.{side}.json.gz")]
    require(sorted(r["requestId"] for r in data)==sorted(r["id"] for r in requests),
            "Missing, duplicate or unassigned provider trace")
    return {r["requestId"]:r for r in data}


def invitation(path,h,get,i,values,req,first,signal,jump):
    uid=req["id"]
    offer,=[o for o in get("order") if any(t["request"]==req["lease"]
            for t in o["decision"].get("issued",[]))]
    dec=offer["decision"]
    ctx,=[e for e in get("context","architect") if e["request"]==uid]
    messages=load(path/(uid+".json"))
    header=json.loads(messages[2]["content"])
    p=ctx["projection"]
    require(req["purpose"]=="consult" and header["purpose"]=="consult" and
            header["worker"]=="architect" and header["policy"]==program(values)
            and header["revisions"]==1 and "guide" not in header and "plan_reference" not in header
            and messages[:2]==[dict(role="system",content=ASK if first else CONSULT),
                               dict(role="user",content=goal(i))] and messages[2]["role"]=="user",
            "Wrong consultation or source")
    issued=["tool","architect"] if not first and signal=="during" else ["architect"]
    timeline=[("open","session"),("refutation","right")]
    if not first:
        timeline.append(("signal-"+signal,"architect"))
    require(header["experiment"]["brief"]==dec["brief"]==(dict(values,question=QUESTION) if first else values)
            and header["clock"]==dec["observations"]["clock"]
            and header["experiment"]["events"]==dec["observations"]["timeline"]
            and [(e["kind"],e["source"]) for e in header["experiment"]["events"]]==timeline
            and header["allocation"]["issued"]==[x["role"] for x in dec["issued"]]==issued
            and header["remaining"]==LIMIT.calls-(2 if first else 3)-len(issued)
            and dec["alarm"] and dec["from-sample"] and dec["wake-ms"]==180000
            and jump["seconds"]<=offer["seconds"]<=req["seconds"]<=ctx["seconds"],"Wrong plan input")
    digest=jump["digest"]
    notice=h.memory.recall("architect",digest)
    require(messages[3:]==[dict(role="user",content=notice)]
            and json.loads(notice)==regression_notice(digest,"right")
            and p["ids"]==[digest] and p["status"]=="ready" and p["reserve"]==LIMIT.output
            and p["limit"]==LIMIT.context
            and header["history"]==dict(count=1,recent=[dict(id=digest,kind="refutation")]),
            "Unexpected planner evidence")
    return messages,ctx


def answers(path,h,get,i,values,requests,jump,proof,fixtures,wires):
    live=fixtures is None
    ids=requests if live else []
    sent,received=[indexed(path,ids,side) for side in ("request","response")]
    out=[]
    signal=""
    for n,req in enumerate(requests):
        uid=req["id"]
        messages,ctx=invitation(path,h,get,i,values,req,n==0,signal,jump)
        if live:
            wire=wires[n]
            require(messages==wire["body"]["messages"] and not wire["tool"] and not wire["body"].get("tools")
                    and ctx["projection"]["tokens"]==wire["usage"]["prompt_tokens"],"Delivery mismatch")
            reply=check_trace(sent[uid],received[uid],req,wire,LIMIT)
        else:
            reply=dict(fixtures[n],**{"truncated?":False,"finish-reason":"stop"})
        raw,_=action_body(reply,True)
        act=parse(raw,["yield","revise","invalid"]+([] if n else ["signal"]))
        receipt,=[e for k in ("model_reply","retired","ignored")
                  for e in get(k,"architect") if e["request"]==uid]
        start,end=req["seconds"],receipt["seconds"]
        require(req["lease"]==receipt["lease"] and ctx["seconds"]<=end,"Invalid receipt")
        until=requests[n+1]["seconds"] if n+1<len(requests) else float("inf")
        intents=[e for e in get("intent","architect") if start<=e["seconds"]<until]
        changes=[e for e in get("order","architect") if start<=e["seconds"]<until]
        result=dict(request=start,response=end,elapsed=end-start,action=receipt["kind"],
                    admitted=False,sourceDigest=None)
        if receipt["kind"]=="model_reply":
            require((not live or reply["usage"]==receipt["usage"]) and intents and
                    intents[0]["action"]==act["action"] and intents[0]["seconds"]>=end
                    and all(e["action"]=="yield" for e in intents[1:]),"Unexpected action")
            result["action"]="truncated" if reply["truncated?"] else act["action"]
            if result["action"]=="signal":
                signal=act["name"]
                result["signal"]=signal
        else:
            require(not intents,"Retired answer acted")
        require(len(changes)==int(result["action"]=="revise"),"Missing or unrequested revision")
        if changes:
            change,=changes
            status=change["decision"]["status"]
            require(change["source"]==act["source"] and status in ("scheduled","invalid")
                    and change["seconds"]>=intents[0]["seconds"],"Changed plan source")
            result.update(admitted=status=="scheduled",sourceDigest=sha256(change["source"].encode()).hexdigest())
        result["retiredByProof"]=confirm_retirement(path,get,result,proof)
        out.append(result)
    return out


def trial(path,i,arm,past,charges,*,dry=False):
    h=History(path)
    def get(kind,role=None):
        return [r for r in h.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    result=load(path/"result.json")
    values=measurements(past,i,arm)
    fixtures=load(path/"replies.json")["architect"][1:3] if dry else None
    require(result["arm"]==arm and result["case"]==i+1 and result["delay"]==0 and
            (path/"second-consultation").is_file() and load(path/"measurements.json")==values and
            load(path/"replies.json")==scripts(i,values,*(fixtures or [None,None])),"Changed fixture")
    ledger(path,h,get,result,LIMIT,program(values),["right"])
    checks,jumps,winner,proof=verify_repair(path,i,get,result)
    require(all(e["operation"]==options(i)[e["role"]] for e in get("launched")) and
            all(e["readers"]==[e["role"]] for e in get("evidence") if e["category"]=="shell"),
            "Unexpected command or reader")
    first,*reviews=get("model_request","architect")
    require(first["purpose"]=="author" and reviews and all(r["purpose"]=="consult"
            and h.owners[first["id"]]==h.owners[r["id"]] for r in reviews),"Planner changed")
    requests=reviews[:2]
    def inspect(folder,wires,record):
        return answers(folder,h,get,i,values,requests,jumps[0],proof,fixtures,wires)
    if dry:
        costs=dict(wall=result["wall"],tokens=0,calls=[],outcome=inspect(path,[],result))
    else:
        costs=leg(path.parent,path.name,charges,False,limits=LIMIT,expected_calls=len(requests),review=inspect)
    replies=costs.pop("outcome")
    initial=replies[0]
    choice=initial.get("signal",initial["action"])
    orders=get("order")
    grants=[o for o in orders if o["decision"].get("issued")]
    groups=[[x["role"] for x in o["decision"]["issued"]] for o in grants]
    require(groups[:3]==[["architect"],["right"],["architect"]] and result["wall"]<=costs["wall"] and
            result["revisions"]==1+sum(e["admitted"] for e in replies),"Grant or revision discrepancy")
    if not initial["admitted"] and initial["action"]!="retired":
        mode=initial.get("signal")
        expected={"during":["tool","architect"],"wait":["architect"]}.get(mode,["tool"])
        require(len(requests)==1+int(mode in ("during","wait")) and groups[3]==expected
                and grants[3]["seconds"]>=initial["response"],"First allocation differs")
        if mode or initial["action"]=="truncated":
            observation=grants[3]["decision"]["observations"]["timeline"][2]
            require(observation["source"]=="architect" and
                    observation["kind"]==("signal-"+mode if mode else "cut-action"),
                    "Planner output differs from Lain observation")
        if not any(r["admitted"] for r in replies):
            tail=([["tool"]] if mode=="wait" else [])+[["late"]]
            require(groups[4:]==tail[:len(groups)-4] and
                    [e["role"] for e in checks]==["right","tool","late"][:len(checks)],"Fallback changed")
    worker=[o["seconds"] for o in grants[3:] if any(e["role"]!="architect" for e in o["decision"]["issued"])]
    if len(replies)==2 and initial.get("signal")=="wait" and worker:
        require(worker[0]>=replies[1]["response"],"Wait started workers prematurely")
    require(len(trace(path,scripts=(program(values),),scripted=True)["journals"])>=2,"Missing lineage")
    return dict(case=i+1,arm=arm,**costs,choice=choice,replies=replies,grants=result["grants"],
                groups=groups,jump=jumps[0]["seconds"],feedbackToGrant=worker[0]-jumps[0]["seconds"] if worker else None,
                checks=[e["role"] for e in checks],backjumps=len(jumps),verified=bool(proof),
                proof=proof,winner=winner,patch=result.get("patch"),solver=result["wall"],
                drain=result["wall"]-proof if proof else None,policy=sum(e["elapsed"] for e in orders),
                decision=initial["elapsed"],inference=sum(r["reservedSeconds"] for r in costs["calls"]))


def compare(pairs,a,b):
    matched=[p for p in pairs if p[a]["verified"] and p[b]["verified"]
             and p[a]["patch"] and p[a]["patch"]==p[b]["patch"]]
    result=dict(matched=len(matched))
    for key in ("proof","wall"):
        vals=[p[a][key]-p[b][key] for p in matched]
        result[key]=dict(mean=mean(vals),median=median(vals),values=vals) if vals else None
    return result


def audit(root,archive):
    past=receipts(archive)
    terminal=load(root/"terminal.json")
    charges,pairs={},[]
    require(len(terminal)==len(q.CASES)==5,"Missing sessions")
    for i,rec in enumerate(terminal):
        require(tuple(rec)==order(i),"Wrong order")
        pair={"skip":past[i]["skip"]}
        for arm in rec:
            path=root/str(i+1)/arm
            require(rec[arm]==load(path/"result.json"),"Changed terminal record")
            pair[arm]=trial(path,i,arm,past,charges)
        pairs.append(pair)
    check_supply(root,charges,owners=10,limits=LIMIT)
    totals={}
    for arm in ARMS:
        sessions=[p[arm] for p in pairs]
        calls=[c for r in sessions for c in r["calls"]]
        totals[arm]=dict(verified=sum(r["verified"] for r in sessions),tokens=sum(r["tokens"] for r in sessions),
                         choices=[r["choice"] for r in sessions],calls=len(calls),
                         cutoffs=sum(c["finish"]=="length" for c in calls),
                         admitted=sum(e["admitted"] for r in sessions for e in r["replies"]))
        for key in ("proof","wall","decision","feedbackToGrant","policy","inference","drain"):
            vals=[r[key] for r in sessions if r[key] is not None]
            totals[arm][key]=mean(vals) if vals else None
    return dict(trials=pairs,totals=totals,differences={a+"Minus"+b.title():compare(pairs,a,b)
                for a,b in (("history","blind"),("history","skip"),("blind","skip"))})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("archive",type=Path)
    opts=parser.parse_args()
    print(json.dumps(audit(opts.root,opts.archive),indent=2))
