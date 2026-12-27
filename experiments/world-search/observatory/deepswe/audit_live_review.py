"""Reconcile each review, overlapping work, proof, drain and provider charge. Read only."""
import argparse
import json
from pathlib import Path
from statistics import mean, median
from audit_author_context import consultation, verify_repair, options
from audit_meter import rows
from audit_review import account
from audit_worker import History, check_supply, ledger, load
from journal_replay import trace
from live_review import ARMS, ORDERS, LIMIT, program, q, require, scripts


def confirm_retirement(path,get,review,proof):
    """Match the physical receipt with the exact logical author lease."""
    book=rows(path,"leases.jsonl")
    requests=get("model_request")
    turns=[t for e in book for t in e["issued"]]
    author=turns[0][1]
    lease,=[t for r,t in zip(requests,turns,strict=True) if r["seconds"]==review["request"]
            and r["purpose"]=="consult" and t[1]==author]
    cancel=[e for e in book if lease in e["cancel"]]
    end,=[e for e in book if e.get("receipt")==lease]
    require((end["action"]=="retired")==bool(cancel)==(review["action"]=="retired")
            and len(cancel)<=1,"Retirement mismatch")
    if cancel:
        stop,=cancel
        require(stop["seq"]<end["seq"] and lease in stop["draining"]
                and lease not in end["busy"] and
                not any(review["request"]<=e["seconds"]<=review["response"]
                        for e in get("intent","architect")),"Invalid drain")
        if stop["action"]=="verified":
            require(proof and review["response"]>=proof and stop["sealed"],"Invalid proof cancellation")
            return True
    return False


def trial(path,i,arm,owners,charges,*,dry=False):
    h=History(path)
    def get(kind,role=None):
        return [r for r in h.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    result=load(path/"result.json")
    fixture=dict(q.action("yield"),delay_ms=18000 if arm=="during" else 0) if dry else None
    require(result["arm"]==arm and result["case"]==i+1 and result["delay"]==0 and
            load(path/"replies.json")==scripts(i,arm,fixture),"Unexpected assignment")
    ledger(path,h,get,result,LIMIT,program(arm),["right"])
    checks,jumps,winner,proof=verify_repair(path,i,get,result)
    jump=jumps[0]["seconds"]
    retired=False
    if arm=="skip":
        require(len(get("model_request","architect"))==len(get("order","architect"))==1
                and not get("intent","architect") and not any((path/"traces").glob("*/*.gz")),
                "Unexpected consultation")
        cost=dict(calls=0,tokens=0,total=result["wall"]) if dry else account(
            path,False,owners,charges,limits=LIMIT)[0]
        review=dict(wall=cost["total"],calls=0,tokens=0,action="skipped",admitted=False,
                    sourceDigest=None,request=None,context=None,response=None)
    else:
        review=consultation(path,h,get,result,i,"compact",owners,charges,fixture,
                            allow_withdrawal=True,
                            source=program(arm),together=arm=="during")
        if dry:
            review["tokens"]=0
        retired=confirm_retirement(path,get,review,proof)
    require(result["wall"]<=review["wall"] and
            all(e["operation"]==options(i)[e["role"]] for e in get("launched")) and
            (not proof or result["revisions"]==1+int(review["admitted"])),"Changed patch or plan")
    orders=get("order")
    grants=[o for o in orders if o["decision"].get("issued")]
    groups=[[r["role"] for r in o["decision"]["issued"]] for o in grants]
    initial={"skip":["tool"],"during":["tool","architect"],"wait":["architect"]}[arm]
    require(groups[:3]==[["architect"],["right"],initial] and grants[2]["seconds"]>=jump,
            "Unexpected first action")
    work=[e for e in grants[2:] if any(x["role"]!="architect" for x in e["decision"]["issued"])]
    start=work[0]["seconds"] if work else None
    if arm=="wait" and start is not None:
        require(start>=review["response"],"Worker started before blocking review returned")
    if not review["admitted"]:
        fallback=[["tool"]] if arm=="wait" else []
        expected=fallback+[["late"]]
        roles=["right","tool","late"]
        require(groups[3:]==expected[:len(groups)-3] and
                [e["role"] for e in checks]==roles[:len(checks)],"Fallback changed")
    if retired:
        require(all(e["seconds"]<proof for e in orders) and
                not get("model_reply","architect")[1:],"Retired author influenced allocation")
    attempts=[o for o in orders if o["role"]=="architect"][1:]
    effective=bool(review["admitted"] and any(o["seconds"]>=attempts[0]["seconds"] for o in work))
    proof_pending=bool(proof and review["response"] and proof<review["response"])
    view=trace(path,scripts=(program(arm),),scripted=True)
    require(len(view["journals"])>=2,"Missing worker lineage")
    return dict(case=i+1,arm=arm,**review,authorGrants=effective,
                groups=groups,grants=result["grants"],jump=jump,nextGrant=start,
                feedbackToGrant=None if start is None else start-jump,
                checks=[e["role"] for e in checks],backjumps=len(jumps),verified=bool(proof),
                proof=proof,winner=winner,patch=result.get("patch"),solver=result["wall"],
                proofPending=proof_pending,retiredByProof=retired,
                drain=result["wall"]-proof if proof else None,
                policy=sum(e["elapsed"] for e in orders))


def summarize(sets):
    def spread(vals):
        return dict(mean=mean(vals),median=median(vals),low=min(vals),high=max(vals)) if vals else None
    totals={}
    for arm in ARMS:
        sessions=[s[arm] for s in sets]
        totals[arm]={k:sum(r[k] for r in sessions) for k in
            ("verified","calls","admitted","authorGrants","grants","tokens","proofPending","retiredByProof")}
        totals[arm]["cutoffs"]=sum(r.get("finish")=="length" for r in sessions)
        for k in ("wall","proof","feedbackToGrant","drain","prompt","completion","reasoning","inference","policy"):
            totals[arm][k]=spread([r[k] for r in sessions if r.get(k) is not None])
    diffs={}
    for a,b in (("wait","during"),("during","skip"),("wait","skip")):
        matched=[s for s in sets if s[a]["verified"] and s[b]["verified"]
                 and s[a]["patch"] and s[a]["patch"]==s[b]["patch"]]
        diffs[a+"Minus"+b.title()]=dict(matched=len(matched),
            **{k:spread([s[a][k]-s[b][k] for s in matched]) for k in ("proof","wall")})
    return dict(trials=sets,totals=totals,differences=diffs)


def audit(root,*,dry=False):
    if dry:
        return summarize([{a:trial(root/a,2,a,set(),{},dry=True) for a in ARMS}])
    terminal=load(root/"terminal.json")
    require(len(terminal)==len(ORDERS)==len(q.CASES)==5,"Missing trials")
    charges,owners,sets={},set(),[]
    for i,rec in enumerate(terminal):
        require(tuple(rec)==ORDERS[i],"Wrong trial order")
        group={}
        for arm in rec:
            path=root/str(i+1)/arm
            require(rec[arm]==load(path/"result.json"),"Changed terminal record")
            group[arm]=trial(path,i,arm,owners,charges)
        sets.append(group)
    require(len(charges)==10,"Unexpected number of consultations")
    check_supply(root,charges,owners=15,limits=LIMIT,accounts=owners)
    return summarize(sets)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--dry",action="store_true",help="Three scripted case 3 controls only")
    opts=parser.parse_args()
    print(json.dumps(audit(opts.root,dry=opts.dry),indent=2))
