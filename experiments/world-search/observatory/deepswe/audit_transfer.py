"""Reconcile a live rule through its proposal, fresh test and withdrawal."""
import argparse
import json
from pathlib import Path
import re

from audit_provider import check_supply, leg, ranking_trace, require
from transfer_control import BUDGET


def review(path, messages, result):
    get,public,labels,mixed = ranking_trace(path,messages,BUDGET,
        observed=["first","second","first"],
        exits=[("first",7),("noise",0),("second",9),("later",0),("finish",0)])
    obs = get("observation")
    original, fresh = (obs[i]["text"].removeprefix("Decision ") for i in (0,2))
    require(original!=fresh and all(re.fullmatch("[a-z]{10}",m) for m in (original,fresh))
            and not mixed and original not in str(messages[0]["body"]) and fresh not in str(messages[0]["body"])
            and original not in str(messages[1]["body"]) and fresh not in str(messages[2]["body"]),
            "Wrong assignment or answer leak")
    require([e["text"] for e in obs]==["Decision "+original,"Successful packaging","Decision "+fresh,
                                      "Successful build","Successful cleanup"],"Changed evidence")
    def published(kind):
        return [r for r in public if r["action"]==kind]
    withdraw, = get("retraction")
    removal, = published("withdraw")
    replies = get("receipt")
    require(withdraw["receipt"]==dict(withdrawn=["second"]) and removal["ids"]==["E3"]
            and replies[0]["seconds"]<obs[2]["seconds"]<replies[1]["seconds"]
            <withdraw["seconds"]<obs[4]["seconds"]<get("model_request")[2]["seconds"]
            and published("compose")[1]["seq"]<removal["seq"]<published("remember")[-1]["seq"]
            <published("compose")[2]["seq"],"Withdrawal out of order")
    first,second,third = [e["projection"] for e in get("context")]
    require(first["author"] and first["ids"]==["noise"] and first["version"]==0 and not first["trials"]
            and third["author"] is False and "second" not in third["ids"],"Unbound revision")
    offers = [("proposed" if m["finish"]=="stop" and 0<len(m["text"])<=4096 else "incomplete")
              for m,r in zip(messages,replies,strict=True) if r["author"]]
    require([e["status"] for e in published("offer")]==offers,"Changed proposal status")
    for frame in (second,third):
        if frame.get("rescue")=="selected":
            require(frame["observed"]==frame["ids"] and not frame["author"]
                    and frame["review"] not in ("retain","covered"),"Misattributed delivery")
    trials = second["trials"]+third["trials"]
    for row,shown in zip(trials,published("trial"),strict=True):
        require(all(row.get(k)==shown.get(k) for k in ("cursor","version","parent","status","phase",
                                                      "worker-ns","elapsed-ns","error"))
                and row["elapsed-ns"]>0,"Changed trial")
        if "candidate" in row:
            require(shown["targets"]==[labels[k] for k in row["targets"]],"Wrong trial targets")
            for key in ("incumbent","candidate"):
                packet = row[key]
                require(shown[key]["ids"]==[labels[k] for k in packet["ids"]]
                        and packet["status"]==shown[key]["status"]=="ready"
                        and packet["limit"]==shown[key]["limit"]==13888
                        and packet["reserve"]==shown[key]["reserve"]==BUDGET.output
                        and packet["tokens"]==shown[key]["tokens"]<=13888-BUDGET.output,
                        "Wrong comparison")
    retained = second["review"]=="retain"
    if retained:
        require(offers==["proposed"] and not second["author"]
                and second["version"]==1 and second["ids"]==["second"]
                and [(t["phase"],t["status"],t["cursor"],t["targets"],t["incumbent"]["ids"],
                      t["candidate"]["ids"],t["version"]) for t in second["trials"]]==[
                    ("train","validate",2,["first"],["noise"],["first"],0),
                    ("test","retain",4,["second"],["later"],["second"],1)],
                "No transfer to a fresh cursor")
    else:
        require(second["version"]==0 and
                second["ids"]==(["second"] if second.get("rescue")=="selected" else ["later"]),
                "Wrong fallback")
    reused = retained and third["review"]=="covered" and third["version"]==1 and third["ids"]==["first"]
    if reused:
        require(not third["trials"] and third.get("worker-ns",0)>0 and "error" not in third,
                "No independent application")
    answers = [r["text"].strip()==value for r,value in zip(replies[1:],(fresh,original),strict=True)]
    success = reused and all(answers)
    require(result==dict(retained=retained,reused=reused,answers=answers,correct=success,verified=success)
            and public[-1]["action"]==("verified" if success else "closed")
            and len(get("verified"))==len(published("verified"))==int(success), "Wrong transfer verdict")
    if success:
        proof, = get("verified")
        require(proof["remaining"]==0 and proof["proof"]=={"status":"verified","premise-count":2,"cancel":[]}
                and public[-1]["premise-count"]==2,"Invalid public proof")
    return dict(result,offers=offers,trials=[t.get("error",t["status"]) for t in trials],
                reviews=[e["review"] for e in published("compose")],
                selected=[e["packet"]["ids"] for e in published("compose")],
                firstRequest=get("model_request")[0]["seconds"],coldRuntime=get("runtime")[0]["elapsed"],
                allocationSeconds=sum(e["elapsed"] for e in get("order")),
                projectionSeconds=sum(e["elapsed"] for e in get("context")),
                trialSeconds=sum(t["elapsed-ns"] for t in trials)/1e9,
                reuseSeconds=third.get("worker-ns",0)/1e9,
                receiptSeconds=[e["seconds"] for e in replies],
                endSeconds=get("verified")[0]["seconds"] if success else None)


def phases(report):
    """The reservation clock is nested inside the wall clock for this single reader."""
    outcome = report["outcome"]
    stages = []
    elapsed = held = 0
    for i,(label,end) in enumerate(zip(
            ["Open and propose","New evidence","Withdrawal","Close session"],
            [*outcome["receiptSeconds"],report["wall"]],strict=True)):
        if i<len(report["calls"]):
            call = report["calls"][i]
            detail = (f'{outcome["reviews"][i].capitalize()} · {call["prompt"]:,} prompt and '
                      f'{call["completion"]:,} completion tokens · {call["finish"]}.')
            held += call["reservedSeconds"]
        else:
            detail = ("Two answers verified. " if outcome["verified"] else "No verification. ") + (
                "The supervisor closed the session and accounted for all three calls.")
        at,inside = round(end*1000),round(held*1000)
        prior = inside-(stages[-1]["baseline"] if stages else 0)
        require(0<=prior<=at-elapsed,"Invalid reservation interval")
        stages.append(dict(type="phase",seq=i,label=label,detail=detail,ms=at,baseline=inside,
                           duration=at-elapsed,prior=prior))
        elapsed = at
    stages[0].update(title="Live transfer",mode="Local Flash",series=["Reserved","Full wall"],
        note="One worker · Reservations are included in wall time. The gap covers all other work.")
    return stages


def audit(root,recount=False):
    charges = {}
    report = leg(root,"ddb",charges,recount,limits=BUDGET,review=review)
    check_supply(root,charges,owners=1,limits=BUDGET)
    require(report["wall"]>=report["outcome"]["receiptSeconds"][-1]
            and len(charges)==BUDGET.calls, "Incomplete session")
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--recount",action="store_true",help="verify sizes using only the local tokenizer")
    parser.add_argument("--timing",type=Path,help="write a new redacted phase stream")
    args = parser.parse_args()
    report = audit(args.directory,args.recount)
    if args.timing:
        with args.timing.open("x") as out:
            for stage in phases(report):
                print(json.dumps(stage,ensure_ascii=False),file=out)
    print(json.dumps(report,indent=2))
