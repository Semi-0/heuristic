"""Replay a verified author turn locally at fixed latency, without inference."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import time

from audit_author_context import trial, verify_repair
from audit_meter import read
from audit_worker import History, ledger, load
from author_context import LIMIT, goal, participants, q, require, save, worker
from journal_replay import document, ms, trace
from render_author_context import known_attempt

DELAY_MS=18000
START={"concurrent":"fallback","serial":"after-answer"}
SOURCE=Path(__file__).with_suffix(".lain").read_text()


def program(arm,*,invite=True):
    return SOURCE.replace("START",START[arm]).replace("INVITE","trigger" if invite else "(plan:always false)")


def scripts(i,arm,answer):
    team=participants(i,"compact",dict(text=answer,delay_ms=DELAY_MS))
    team["architect"][0]=dict(text=program(arm))
    return team


def recorded(path):
    item=trial(path,2,"compact",owners=set(),charges={})
    require(item["admitted"] and item["groups"]==[["late"]] and item["verified"],
            "Expected the verified single-worker revision")
    response,=(read(p)["response"] for p in (path/"traces").glob("*/*.response.json.gz"))
    return response["text"],item


def audit(path,arm,answer,item):
    h=History(path)
    def get(kind,role=None):
        return [r for r in h.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    result=load(path/"result.json")
    ledger(path,h,get,result,LIMIT,program(arm),["right"])
    checks,jumps,winner,proof=verify_repair(path,2,get,result)
    _,review=get("model_request","architect")
    context,=[e for e in get("context","architect") if e["request"]==review["id"]]
    require(context["projection"]["ids"]==[jumps[0]["digest"]] and
            review["purpose"]=="consult" and result["patch"]==item["patch"] and
            load(path/"replies.json")==scripts(2,arm,answer) and winner=="late",
            "Different review, feedback or patch")
    grants=[e["decision"]["issued"] for e in get("order") if e["decision"].get("issued")]
    groups=[[x["role"] for x in g] for g in grants]
    concurrent=arm=="concurrent"
    expected=["right","tool","late"] if concurrent else ["right","late"]
    require([e["role"] for e in checks]==expected and
            groups==[["architect"],["right"],["tool","architect"] if concurrent else ["architect"],["late"]]
            and result["revisions"]==(1 if concurrent else 2),"Unexpected search")
    if concurrent:
        end,=get("retired","architect")
        require(end["request"]==review["id"] and end["seconds"]>proof and
                not get("intent","architect") and len(get("order","architect"))==1
                and any("architect" in e["decision"]["observations"]["roster"]["running"]
                        for e in get("order") if e["decision"].get("issued")==grants[-1]),
                "Planner blocked verification or acted after proof")
    else:
        _,end=get("model_reply","architect")
        _,edit=get("order","architect")
        require(end["request"]==review["id"] and end["seconds"]<edit["seconds"]<proof and
                sha256(edit["source"].encode()).hexdigest()==item["sourceDigest"],
                "Wrong replacement")
    trace(path,scripts=(program(arm),),scripted=True)
    return dict(arm=arm,groups=groups,review=review["seconds"],receipt=end["seconds"],
                backjumps=len(jumps),firstJump=jumps[0]["seconds"],proof=proof,
                wall=result["wall"],afterProof=result["wall"]-proof,
                overlap=concurrent,patch=result["patch"],providerCalls=0)


def control(archive,root):
    answer,item=recorded(archive)
    root.mkdir(mode=0o700)
    outcomes=[]
    for arm in START:
        path=root/arm
        path.mkdir()
        result=q.solve(path,q.dry_meter(LIMIT),time.time()+240,2,arm,delay=0,
                       participants=scripts,goal=goal,answer=answer,choice=worker.choice)
        save(path/"result.json",result)
        record=audit(path,arm,answer,item)
        print(record,flush=True)
        outcomes.append(record)
    save(root/"verified.json",outcomes)


def render(archive,root):
    answer,item=recorded(archive)
    records=load(root/"verified.json")
    arms=[]
    for arm,record in zip(START,records,strict=True):
        require(record==audit(root/arm,arm,answer,item),"Changed control receipt")
        view=trace(root/arm,scripts=(program(arm),),scripted=True)
        events=view["events"]
        invitation,=[i for i,e in enumerate(events) if e.get("consult")]
        context,=[e for e in events if e["k"]=="context" and e.get("request")==invitation]
        context.update(reviewInput=True)
        other=records[1-len(arms)]
        profile=dict(case=3,mode=arm,delay=DELAY_MS,
                     proofGap=round(1000*(other["proof"]-record["proof"])),
                     difference=round(1000*(other["wall"]-record["wall"])),
                     after=ms(record["afterProof"]))
        if record["overlap"]:
            events[events[invitation]["grant"]]["together"]=True
            retired,=[e for e in events if e["k"]=="retired" and e["request"]==invitation]
            retired.update(reviewReply="retired")
        else:
            response,=[e for e in events if e["k"]=="model_reply" and e.get("request")==invitation]
            response.update(reviewReply="revise")
            edit,=[e for e in events if e["k"]=="order" and e.get("intent") is not None]
            edit.update(choice="revision",attempt=known_attempt(item["sourceDigest"]))
        label="Start work during review" if record["overlap"] else "Wait for the recorded answer"
        arms.append(dict(view,fixture=True,pair=len(arms)+1,label=label,calls=0,
                         authorReview=profile,passed=True,proof=ms(record["proof"]),
                         wall=ms(record["wall"])))
    return document(arms)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--replay",type=Path,help="Only audit and render the two stored controls")
    args=parser.parse_args()
    if args.replay:
        args.replay.write_text(render(args.archive.resolve(),args.folder.resolve()))
    else:
        control(args.archive.resolve(),args.folder.resolve())
