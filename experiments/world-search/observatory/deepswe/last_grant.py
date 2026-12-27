"""Exercise OpenSession review after the final grant. No inference or external task."""
import argparse
from dataclasses import replace
import os
from pathlib import Path
import time

from arrival_control import goal, q, require, save, worker
from audit_worker import History, ledger, load, patch_bytes
from journal_replay import document, ms, trace

LIMIT=replace(worker.LIMIT,calls=4,tokens=4*worker.LIMIT.context)
SOURCES={"keep":"at_limit.lain","withdraw":"last_grant.lain"}
OPEN='(define prior-team (plan:team (data:vector "right" "tool" "late")))\n'


def program(arm):
    return OPEN+Path(__file__).with_name(SOURCES[arm]).read_text()


def replies(i,arm,answer):
    # Deliver the same two independent solutions in the same order. Only
    # the plan controls which leases remain eligible when the first arrives.
    good=q.action("inspect+submit",command="blue")
    return dict(architect=[dict(text=program(arm))],
                right=[q.action("inspect+submit",command="amber")],
                late=[dict(good,wait="reviewed")],tool=[dict(good,wait="settled")])


class Receipt(q.control.Record):
    def event(self,role,kind,**fields):
        key=super().event(role,kind,**fields)
        if kind=="order" and fields["decision"].get("observations",{}).get("remaining")==0:
            (self.path/"reviewed").touch()
        if kind=="verified" or (role=="late" and kind=="retired"):
            (self.path/"settled").touch()
        return key


def audit(path,arm):
    h=History(path)
    def get(kind):
        return [r for r in h.events.values() if r["kind"]==kind]
    result=load(path/"result.json")
    ledger(path,h,get,result,LIMIT,program(arm),["right","tool","late"])
    orders=[e for e in get("order") if e["decision"].get("observations",{}).get("remaining")==0]
    review=orders[0]
    d=review["decision"]
    jump,=get("backjump")
    proof,=get("verified")
    failed,passed=get("checked")
    stopped,=get("retired")
    withdrawn=arm=="withdraw"
    winner="tool" if withdrawn else "late"
    loser="late" if withdrawn else "tool"
    expected=[stopped["lease"]] if withdrawn else []
    require(result["verified"] and result["grants"]==4 and
            load(path/"replies.json")==replies(0,arm,None) and
            all(r["decision"]["remaining"]==0 and not r["decision"]["issued"] for r in orders)
            and d["cancel"]==expected and d["idle"]==2
            and d["offer"]["credits"]==(["left","left"] if withdrawn else [])
            and set(d["observations"]["roster"]["running"])=={"late","tool"}
            and not failed["passed"] and failed["role"]==jump["role"]=="right"
            and failed["digest"]==jump["digest"] and jump["supports"]==1
            and passed["passed"] and passed["role"]==winner and stopped["role"]==loser
            and [r["role"] for r in get("launched")]==["right",winner]
            and jump["seconds"]<review["seconds"]<passed["seconds"]<proof["seconds"]
            and ((stopped["seconds"]<passed["seconds"]) if withdrawn else
                 (stopped["seconds"]>proof["seconds"]))
            and proof["proof"]["premise-count"]==3 and proof["remaining"]==0
            and (path/"model.patch").read_bytes()==patch_bytes(q.CASES[0][2][1][0]),
            "Invalid review, withdrawal or proof")
    view=trace(path,scripts=(program(arm),),scripted=True)
    summary=dict(arm=arm,grants=result["grants"],decision=d["offer"],winner=winner,
                 discarded=loser,proof=proof["seconds"],patch=result["patch"],events=len(view["events"]))
    return summary,view


def render(root):
    arms=[]
    for arm,record in zip(SOURCES,load(root/"verified.json"),strict=True):
        path=root/arm
        summary,view=audit(path,arm)
        require(record==summary,"Changed review receipt")
        title="Keep both workers" if arm=="keep" else "Withdraw one worker"
        arms.append(dict(view,pair=len(arms)+1,label="After the last grant · "+title,
                         fixture=True,passed=True,calls=summary["grants"],
                         proof=ms(summary["proof"]),wall=ms(load(path/"result.json")["wall"]),
                         lastGrant=dict(winner=summary["winner"],retired=summary["discarded"])))
    return document(arms)


def control(root):
    root.mkdir(mode=0o700)
    outcomes=[]
    for arm in SOURCES:
        path=root/arm
        path.mkdir()
        result=q.solve(path,q.dry_meter(LIMIT),time.time()+150,0,arm,delay=0,participants=replies,
                       record=Receipt,goal=goal,choice=worker.choice,transport="agenda_transport.clj")
        save(path/"result.json",result)
        summary,_=audit(path,arm)
        outcomes.append(summary)
        print(outcomes[-1],flush=True)
    require(len({o["patch"] for o in outcomes})==1,"Unmatched patches")
    save(root/"verified.json",outcomes)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--replay",type=Path,help="Only audit existing receipts and write a local replay")
    args=parser.parse_args()
    root=args.folder.resolve()
    if args.replay:
        args.replay.write_text(render(root))
    else:
        control(root)
