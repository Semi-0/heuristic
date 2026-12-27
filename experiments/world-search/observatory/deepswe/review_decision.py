"""Measure whether a returning planner uses review costs from other problems.

Cost inputs exclude the current repair and carry no task text, patch, worker
or winning hypothesis. Only the Lain plan determines future invitations.
"""
import argparse
from dataclasses import replace
from functools import partial
import os
from pathlib import Path
import time

from audit_live_review import audit
from author_context import LIMIT as PRIOR, live, options, participants, q, require, save, worker

ARMS=("history","blind")
LIMIT=replace(PRIOR,calls=6,tokens=6*PRIOR.context)
SOURCE=Path(__file__).with_suffix(".lain").read_text()
QUESTION=("Choose whether to get a second opinion. Signal during, wait or skip. "
          "Yield keeps the order. You can also revise the plan.")


def receipts(path):
    trials=audit(path)["trials"]
    require(len(trials)==5 and all(all(r["verified"] and r["patch"]==g["skip"]["patch"]
            for r in g.values()) for g in trials),"Expected the completed matched reference")
    return trials


def measurements(trials,i,arm):
    require(arm in ARMS and 0<=i<len(trials),"Invalid comparison")
    result={"manuals":[]}
    if arm=="history":
        for name in ("during","wait","skip"):
            for metric in ("proof","wall"):
                result[name+"-"+metric+"-ms"]=[round(1000*g[name][metric])
                    for j,g in enumerate(trials) if j!=i]
    return result


def program(values):
    def column(xs):
        require(all(type(x) is int and x>=0 for x in xs),"Expected numeric observations")
        return "(data:vector"+"".join(" "+str(x) for x in xs)+")"
    data="(data:record "+" ".join(":"+k+" "+column(v) for k,v in values.items())+")"
    return SOURCE.replace("MEASUREMENTS",data).replace("QUESTION",QUESTION)


def goal(i):
    title,tests,choices=q.CASES[i]
    candidates="\n".join(f"{r} tests return {choices[q.NAMES.index(n)][0]}"
                         for r,n in options(i).items())
    return (f"Repair solve(x) for {title}. Minimize time to a verified patch, then full wall "
            "including model release. Each worker tests one fixed expression per grant. "
            "Left is idle. After Right fails, Tool then Late can run as needed. "
            "The optional second opinion is another Flash call with the same evidence. "
            "It can replace the policy or yield. During starts it alongside Tool. Wait holds "
            "work until it answers. Skip runs the workers directly. A late review occupies "
            "one slot until it returns, even after verification. Prior proof and wall times "
            "in the brief, if present, cover other solved repairs. Each column uses the "
            "same repair order. No previous timing includes this decision call. "
            "A replacement may define any Lain plan. For example (define plan "
            '(plan:attempt 2 (data:vector "a" "b"))) tries two workers together. '
            "Use actual worker names.\n"+candidates+"\n"+q.note(tests))


def scripts(i,values,reply,second):
    team=participants(i,"compact",reply)
    team["architect"]=[dict(text=program(values)),reply,second,q.action("yield")]
    return team


def session(path,meter,deadline,i,arm,*,trials,reply=None,second=None):
    values=measurements(trials,i,arm)
    (path/"second-consultation").touch(exist_ok=False)
    save(path/"measurements.json",values)
    def fixed(index,condition,answer):
        return scripts(index,values,reply,second)
    return q.solve(path,meter,deadline,i,arm,delay=0,participants=fixed,goal=goal,choice=worker.choice)


def order(i):
    return ARMS if i%2==0 else ARMS[::-1]


def dry(path,trials,answer):
    path.mkdir(mode=0o700)
    arm="blind" if answer in ("wait","yield") else "history"
    first={"yield":q.action("yield"),"revise":q.action("revise",source=
        '(define plan (plan:attempt 1 (data:vector "late")))')}.get(answer,q.action("signal",name=answer))
    second=dict(q.action("yield"),delay_ms=18000 if answer=="during" else 0)
    result=session(path,q.dry_meter(LIMIT),time.time()+300,3,arm,trials=trials,reply=first,second=second)
    save(path/"result.json",result)
    print(result,flush=True)
    require(result["verified"] and result["grants"]=={"skip":5,"wait":6,"during":6,"yield":5,"revise":4}[answer],"Unexpected control outcome")


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    args=parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--local-flash",type=Path)
    parser.add_argument("--answer",choices=("during","wait","skip","yield","revise"))
    opts=parser.parse_args()
    require(bool(opts.dry)==bool(opts.answer),"Provide an answer only with scripted controls")
    worker.check()
    past=receipts(opts.archive.resolve())
    if opts.dry:
        dry(opts.dry.resolve(),past,opts.answer)
    else:
        live(opts.local_flash.resolve(),partial(session,trials=past),order,limits=LIMIT)
