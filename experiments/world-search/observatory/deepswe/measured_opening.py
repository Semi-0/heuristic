"""One real planner grant per repair. Fixed local expressions and no model shell."""
import argparse
from dataclasses import replace
from functools import partial
import os
from pathlib import Path
import time

from audit_review_decision import audit as previous
from author_context import options, participants, q, require, save, worker
from pilot import LOG_BYTES
from provider_control import LIMITS, Supply, exercise, health
from task_adapter import portfolio

LIMIT=replace(LIMITS,calls=6,tokens=6*LIMITS.context)
CONTROL=Path(__file__).with_suffix(".lain").read_text()


def other(i):
    return (i+1)%len(q.CASES)


def costs(prior,i):
    # Both the current case and the subsequent transfer case are held out.
    keep=[p for j,p in enumerate(prior) if j not in (i,other(i))]
    require(len(prior)==5 and len(keep)==3,"Expected five repairs")
    def column(arm,key):
        return [round(1000*p[arm][key]) for p in keep]
    return {"planner-ms":column("history","decision"),
            "with-review-ms":column("history","feedbackToGrant"),
            "autonomous-ms":column("skip","feedbackToGrant"),
            "proof-ms":column("skip","proof"),"wall-ms":column("skip","wall")}


def goal(i):
    title,tests,expressions=q.CASES[i]
    choices="\n".join(f"{r} tests return {expressions[q.NAMES.index(n)][0]}"
                       for r,n in options(i).items())
    return (f"Repair solve(x) for {title}. Author a complete Lain plan for the shortest "
            "time to verified repair. The plan will also be tried on another repair where "
            "the winning worker may change. Choose your own strategy, order and parallelism. "
            "Each of right, tool and late will commit and submit its own fixed candidate "
            "on its first grant. A refuted worker has no other candidate. Left has none. "
            "There are no direct shell operations for the planner. Only this opening uses "
            "a live model. Further review invitations consume a grant and yield. "
            "The harness handles all worker actions. Each grant with a candidate targets "
            "a public check within 30000 ms. No need to wait for all alternatives. "
            "board.measurements holds aligned observations in milliseconds from three "
            "other repairs. planner-ms is the duration of a planner decision. "
            "with-review-ms and autonomous-ms are backjump to next worker grant with "
            "and without a synchronous decision. proof-ms and wall-ms are end to end "
            "times without that decision. These observations are also available via "
            "(data:get strategy:observations :measurements). You may use or ignore them.\n"
            +choices+"\n"+q.note(tests))


def scripts(i,first=None):
    team=participants(i,"compact",None)
    team["architect"]=[None if first is None else dict(text=first)]+[q.action("yield")]*(LIMIT.calls-1)
    return team


def session(path,meter,deadline,*,i,arm,values,source=None):
    (path/"opening-only").touch(exist_ok=False)
    save(path/"measurements.json",values)
    def fixed(index,condition,answer):
        return scripts(index,source)
    def named(index,role,command):
        if options(index).get(role)!=command:
            return None
        return worker.choice(index,role,command)
    agent=portfolio(log_bytes=LOG_BYTES,assembly="delegated",measurements=values)
    return q.solve(path,meter,deadline,i,arm,delay=0,participants=fixed,goal=goal,choice=named,
                   agent=agent,reporter=None)


def control(root):
    root.mkdir(mode=0o700)
    for name,sequence,source in (
            ("tool",[10,20,40],CONTROL),("late",[10,40,20],CONTROL),
            ("parallel",[10,40,20],'(define plan (plan:attempt 3 (data:vector "tool" "late" "right")))'),
            ("invalid",[10,20,40],"(define plan 0)")):
        path=root/name
        path.mkdir(mode=0o700)
        values={k+"-ms":[v] for k,v in zip(("right","tool","late"),sequence,strict=True)}
        result=session(path,q.dry_meter(LIMIT),time.time()+300,i=3,arm=name,values=values,source=source)
        save(path/"result.json",result)
        print(name,result,flush=True)
        require(result["verified"]==(name!="invalid"),"Control failed")
        if name in ("tool","late"):
            require(result["grants"]==(4 if name=="tool" else 3),"Control allocation changed")


def live(root,prior):
    root.mkdir(mode=0o700)
    worker.own_log(root)
    save(root/"before.json",health())
    store=Supply.create(root/"supply",LIMIT.slots)
    trials=[]
    try:
        for i in range(len(q.CASES)):
            job=partial(session,i=i,arm="opening",values=costs(prior,i))
            trials.append(exercise(root,store,str(i+1),job,limits=LIMIT))
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",trials)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    args=parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--local-flash",type=Path)
    parser.add_argument("--evidence",type=Path,nargs=2,metavar=("DECISIONS","REVIEWS"))
    opts=parser.parse_args()
    require(bool(opts.local_flash)==bool(opts.evidence),"Live openings need two earlier archives")
    worker.check()
    if opts.dry:
        control(opts.dry.resolve())
    else:
        live(opts.local_flash.resolve(),previous(*opts.evidence)["trials"])
