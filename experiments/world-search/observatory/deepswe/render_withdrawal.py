"""Read the two scripted HTTP controls and render confirmed slot handoffs."""
import argparse
from contextlib import closing
from dataclasses import asdict, replace
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3

from audit_live_review import LIMIT, confirm_retirement, verify_repair, History, ledger, program
from audit_meter import read, rows
from inference import encode
from journal_replay import document, ms, trace
from meter import packet, require, valid_usage

SWITCH=Path(__file__).with_name("withdraw.lain").read_text()


def accounting(root,limits,requests):
    """Match charges to the original streams, never to an acknowledgement."""
    paid=rows(root,"meter.jsonl")
    second=["request","count","reserve","settle"] if len(requests)==2 else []
    require([e["event"] for e in paid]==["open","request","count","reserve","withdraw","abort-request",
                                        "abort-reply","settle",*second,"close"] and
            paid[0]["limits"]==asdict(limits) and paid[6]["status"]==200,"Wrong provider timeline")
    active=used=0
    for i,e in enumerate(paid):
        if e["event"]=="reserve":
            active+=1
        if e["event"]=="settle":
            used+=10
            active-=1
        require(i==e["seq"] and (not i or paid[i-1]["seconds"]<=e["seconds"]) and
                0<=active<=1 and e["active"]==active and not e["unresolved"] and
                e["held"]==active*(8+limits.output) and e["used"]==used and
                e["used"]+e["held"]+e["free"]==limits.tokens,"Invalid occupancy or spending")
    require(paid[-1]["closed"] and not active and used==len(requests)*10,"Wrong terminal balance")
    sent={r["requestId"]:r for r in (read(p) for p in (root/"traces").glob("*/*.request.json.gz"))}
    replies={r["requestId"]:r for r in (read(p) for p in (root/"traces").glob("*/*.response.json.gz"))}
    require(set(sent)==set(replies)=={r["id"] for r in requests},"Different request IDs")
    calls=[]
    for n,req in enumerate(requests):
        events=paid[1:8] if n==0 else paid[8:-1]
        uid=events[0]["id"]
        finish="stop" if n else "abort"
        receipt=events[-1]
        require(all(e["id"]==uid for e in events) and receipt["finish"]==finish and
                receipt["prompt"]==events[2]["prompt"]==8 and receipt["completion"]==2
                and all(uid not in (root/name).read_text() for name in ("leases.jsonl","events.jsonl")),
                "Provider identity, usage or privacy mismatch")
        request,reply=sent[req["id"]],replies[req["id"]]
        response=reply["response"]
        require(request["call"]==reply["call"] and sha256(encode(packet(request["request"],limits))).hexdigest()==events[1]["digest"]
                and response["finish-reason"]==finish and response["usage"]["completion_tokens"]==2
                and valid_usage(8,limits.output,response["usage"],finish,withdrawn=n==0),
                "Changed request or reply")
        calls.append((uid,8,limits.output,2,finish))
    with closing(sqlite3.connect((root/"supply/supply.db").resolve().as_uri()+"?mode=ro",uri=True)) as db:
        require(db.execute("select slots from provider").fetchall()==[(limits.slots,)]
                and db.execute("select detached from owners").fetchall()==[(1,)]
                and set(db.execute("select calls.id,prompt,cap,completion,finish from calls join owners on calls.owner=owners.id"))==set(calls),
                "Supply differs from recorded withdrawals")
    return paid,used


def arm(root,replace_worker):
    limits=replace(LIMIT,slots=1) if replace_worker else LIMIT
    source=SWITCH if replace_worker else program("during")
    result=json.loads((root/"result.json").read_text())
    require(result["arm"]==("replace" if replace_worker else "during") and result["case"]==4,
            "Unexpected control")
    h=History(root)
    def get(kind,role=None):
        return [r for r in h.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    ledger(root,h,get,result,limits,source,["right"])
    checks,jumps,winner,proof=verify_repair(root,3,get,result)
    retired,=get("retired")
    require(winner=="late" and not get("intent",retired["role"]),"Obsolete reply acted")
    if replace_worker:
        timer,=get("timer")
        old,=get("model_request","tool")
        new,=get("model_request","late")
        stop,=[o for o in get("order") if o["decision"].get("cancel")]
        require(len(jumps)==1 and retired["request"]==old["id"] and
                stop["decision"]["cancel"]==[old["lease"]] and not stop["decision"]["issued"] and
                old["seconds"]<timer["seconds"]<=stop["seconds"]<=retired["seconds"]<new["seconds"]<proof,
                "Missing timer or premature replacement")
    else:
        _,review=get("model_request","architect")
        info=dict(action="retired",request=review["seconds"],response=retired["seconds"])
        require(len(jumps)==2 and retired["request"]==review["id"] and
                confirm_retirement(root,get,info,proof),"No scoped proof withdrawal")
    requests=[old,new] if replace_worker else [review]
    paid,charged=accounting(root,limits,requests)
    view=trace(root,scripts=(source,),scripted=True)
    events=view["events"]
    withdrawal,=[e for e in events if e["k"]==("order" if replace_worker else "verified")
                 and (not replace_worker or e.get("stops"))]
    receipt,=[e for e in events if e["k"]=="retired"]
    withdrawal["withdrawSlot"]=True
    receipt["releasedSlot"]=True
    after=ms(paid[7]["seconds"]-paid[6]["seconds"])
    reuse=ms(paid[10]["seconds"]-paid[7]["seconds"]) if replace_worker else None
    profile=dict(capacity=limits.slots,afterAck=after,reuse=reuse,charged=charged,
                 retire=ms(retired["seconds"]),gap=receipt["t"]-withdrawal["t"])
    return dict(view,fixture=True,pair=1 if replace_worker else 2,calls=len(requests),
                label="Reassign a single slot" if replace_worker else "Withdraw a review at proof",
                release=profile,passed=True,proof=ms(proof),wall=ms(result["wall"]))


def render(root):
    return document([arm(root/"replace",True),arm(root/"proof",False)])


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("out",type=Path)
    opts=parser.parse_args()
    opts.out.write_text(render(opts.folder.resolve()))
