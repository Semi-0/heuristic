"""Audit one authored review per solve using stored receipts. No inference."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median
from author_context import ARMS, LIMIT, goal, options, participants, program, q, require
from audit_arrival import verify_repair
from audit_questions import trace as provider_trace
from audit_review import account
from audit_worker import History, check_supply, ledger, load, regression_notice
from dialogue import CONSULT, action_body, parse
from journal_replay import trace
from portfolio_source import installed


def inputs(path,h,get,i,arm,*,source=None,together=False):
    first,req,*later=get("model_request","architect")
    require(first["purpose"]=="author" and req["purpose"]=="consult"
            and h.owners[first["id"]]==h.owners[req["id"]] and not get("launched","architect")
            and all(r["purpose"]=="consult" for r in later),"Planner changed identity")
    jump=get("backjump")[0]
    split,=[e["instruction"]["plan"] for e in get("effect") if e["instruction"]["op"]=="split"]
    order,=[o for o in get("order") if any(r["request"]==req["lease"]
            for r in o["decision"].get("issued",[]))]
    dec=order["decision"]
    messages=load(path/(req["id"]+".json"))
    header=json.loads(messages[2]["content"])
    manuals=["worker","planner"] if arm=="full" else []
    issued=["tool","architect"] if together else ["architect"]
    require(messages[:2]==[dict(role="system",content=CONSULT),dict(role="user",content=goal(i))]
            and messages[2]["role"]=="user" and header["worker"]=="architect"
            and header["purpose"]=="consult" and header["policy"]==(program(arm) if source is None else source)
            and header["remaining"]==LIMIT.calls-2-len(issued) and header["revisions"]==1
            and header["experiment"]["brief"]==dec["brief"]==dict(manuals=manuals)
            and header["clock"]==dec["observations"]["clock"]
            and header["experiment"]["events"]==dec["observations"]["timeline"]
            and [(e["kind"],e["source"]) for e in header["experiment"]["events"]]==
                [("open","session"),("refutation","right")]
            and header["allocation"]["issued"]==[x["role"] for x in dec["issued"]]==issued
            and dec["alarm"] and dec["from-sample"] and dec["wake-ms"]==180000
            and jump["seconds"]<=order["seconds"]<=req["seconds"],"Review context changed")
    if arm=="full":
        require(header["guide"]==split["guide"] and header["plan_reference"]==installed("delegated")["author"],
                "Missing manual")
    else:
        require("guide" not in header and "plan_reference" not in header,"Extra manual")
    digest=jump["digest"]
    context,=[e for e in get("context","architect") if e["request"]==req["id"]]
    p=context["projection"]
    notice=h.memory.recall("architect",digest)
    require(messages[3:]==[dict(role="user",content=notice)]
            and json.loads(notice)==regression_notice(digest,"right")
            and p["ids"]==[digest] and p["status"]=="ready" and p["reserve"]==LIMIT.output
            and p["limit"]==LIMIT.context and req["seconds"]<=context["seconds"]
            and header["history"]==dict(count=1,recent=[dict(id=digest,kind="refutation")])
            and all(e["readers"]==[e["role"]] for e in get("evidence") if e["category"]=="shell"),
            "Missing, changed or extraneous evidence")
    return req,context,messages


def consultation(path,h,get,result,i,arm,owners,charges,fixture,*,allow_withdrawal=False,**policy):
    req,ctx,messages=inputs(path,h,get,i,arm,**policy)
    if fixture is None:
        cost,wire=account(path,True,owners,charges,limits=LIMIT,allow_withdrawal=allow_withdrawal)
        reply=provider_trace(path,req,wire,limits=LIMIT)
        require(messages==wire["body"]["messages"] and result["wall"]<=cost["total"]
                and ctx["projection"]["tokens"]==cost["prompt"],"Delivery mismatch")
        cost.update(reasoning=wire["usage"]["completion_tokens_details"]["reasoning_tokens"],
                    finish=wire["finish"])
    else:
        cost=dict(total=result["wall"],calls=0)
        reply=dict(fixture,**{"truncated?":False,"finish-reason":"stop"})
    raw,_=action_body(reply,True)
    action=parse(raw,["yield","revise","invalid"])
    receipts=[r for k in ("model_reply","retired","ignored") for r in get(k,"architect")
              if r["request"]==req["id"]]
    receipt,=receipts
    if "abortStatus" in cost:
        require(receipt["kind"]=="retired","Withdrawn model output reached the planner")
    intent=get("intent","architect")
    require(receipt["lease"]==req["lease"] and ctx["seconds"]<=receipt["seconds"],
            "Review receipt mismatch")
    revisions=get("order","architect")[1:]
    if receipt["kind"]=="model_reply":
        require((fixture is not None or receipt["usage"]==reply["usage"])
                and intent[0]["action"]==action["action"] and receipt["seconds"]<=intent[0]["seconds"]
                and all(r["action"]=="yield" for r in intent[1:]),"Unexpected action")
        decision="truncated" if reply["truncated?"] else action["action"]
    else:
        require(not intent,"Retired response acted")
        decision=receipt["kind"]
    require(len(revisions)==int(decision=="revise"),"Missing or unrequested revision")
    admitted=False
    digest=None
    if revisions:
        order,=revisions
        require(order["source"]==action["source"] and order["seconds"]>=intent[0]["seconds"]
                and order["decision"]["status"] in ("scheduled","invalid"),"Changed author source")
        admitted=order["decision"]["status"]=="scheduled"
        digest=sha256(order["source"].encode()).hexdigest()
    return dict(action=decision,admitted=admitted,sourceDigest=digest,request=req["seconds"],
                context=ctx["seconds"],response=receipt["seconds"],wall=cost.pop("total"),**cost)


def trial(path,i,arm,*,owners=None,charges=None,fixture=None):
    h=History(path)
    def get(kind,role=None):
        return [r for r in h.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    result=load(path/"result.json")
    require(result["arm"]==arm and result["case"]==i+1 and result["delay"]==0 and
            load(path/"replies.json")==participants(i,arm,fixture),"Wrong fixture")
    ledger(path,h,get,result,LIMIT,program(arm),["right"])
    review=consultation(path,h,get,result,i,arm,owners,charges,fixture)
    admitted=review["admitted"]
    checks,jumps,winner,proof=verify_repair(path,i,get,result)
    require(all(e["operation"]==options(i)[e["role"]] for e in get("launched"))
            and (not proof or result["revisions"]==1+int(admitted)),"Wrong candidate or revision count")
    subsequent=[r for r in get("order") if r["seconds"]>review["request"] and r["decision"].get("issued")]
    groups=[[g["role"] for g in r["decision"]["issued"]] for r in subsequent]
    if not admitted:
        require(groups and groups[0]==["tool"] and groups in ([["tool"]],[["tool"],["late"]]),
                "Incumbent plan changed")
    first=groups[0] if groups else []
    jump=jumps[0]["seconds"]
    start=subsequent[0]["seconds"] if subsequent else None
    if start is not None:
        require(start>=review["response"] and (not admitted or start>=get("order","architect")[1]["seconds"]),
                "Premature grant")
    view=trace(path,scripts=(program(arm),),scripted=True)
    require(len(view["journals"])>=2,"Missing worker lineage")
    return dict(case=i+1,arm=arm,**review,
                groups=groups,changedFirst=admitted and first!=["tool"],parallel=len(first)>1,
                authorGrants=bool(admitted and groups),grants=result["grants"],jump=jump,
                nextGrant=start,feedbackToGrant=None if start is None else start-jump,
                checks=[e["role"] for e in checks],backjumps=len(jumps),verified=bool(proof),
                proof=proof,winner=winner,patch=result.get("patch"),
                solver=result["wall"],policy=sum(e["elapsed"] for e in get("order")))


def summarize(pairs):
    def spread(vals):
        return dict(mean=mean(vals),median=median(vals),low=min(vals),high=max(vals)) if vals else None
    totals={}
    for arm in ARMS:
        sessions=[p[arm] for p in pairs]
        totals[arm]={k:sum(r[k] for r in sessions) for k in
            ("verified","calls","admitted","changedFirst","parallel","authorGrants","grants","tokens")}
        totals[arm]["truncated"]=sum(r["action"]=="truncated" for r in sessions)
        for k in ("wall","prompt","completion","reasoning","inference","policy"):
            totals[arm][k]=spread([r[k] for r in sessions])
    matched=[p for p in pairs if p["compact"]["verified"] and p["compact"]["patch"]==p["full"]["patch"]]
    gains={k:spread([p["full"][k]-p["compact"][k] for p in matched]) for k in ("proof","wall")}
    return dict(pairs=pairs,totals=totals,matched=len(matched),compactGains=gains)


def audit(root):
    terminal=load(root/"terminal.json")
    require(len(terminal)==len(q.CASES)==5,"Missing trials")
    charges,owners,pairs={},set(),[]
    for i,rec in enumerate(terminal):
        require(tuple(rec)==(ARMS if i%2==0 else ARMS[::-1]),"Incorrect trial order")
        pair={}
        for arm in rec:
            path=root/str(i+1)/arm
            require(rec[arm]==load(path/"result.json"),"Changed terminal record")
            pair[arm]=trial(path,i,arm,owners=owners,charges=charges)
        pairs.append(pair)
    check_supply(root,charges,owners=10,limits=LIMIT)
    return summarize(pairs)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--case",type=int,choices=range(1,6))
    parser.add_argument("--arm",choices=ARMS)
    opts=parser.parse_args()
    require(bool(opts.arm)==bool(opts.case),"Specify both case and arm for a single session")
    data=trial(opts.root/str(opts.case)/opts.arm,opts.case-1,opts.arm,owners=set(),charges={}) if opts.case else audit(opts.root)
    print(json.dumps(data,indent=2))
