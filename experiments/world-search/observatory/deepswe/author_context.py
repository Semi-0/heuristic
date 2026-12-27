"""Matched tests of what a Lain author reads at a real backjump.

Only the invited architect can contact local Flash, once per session.
All workspaces run fixed commands. No benchmark tasks or retries.
"""
import argparse
from dataclasses import replace
from functools import partial
import os
from pathlib import Path
import time

from arrival_control import q, worker, require, save
from provider_control import Supply, health, exercise

LIMIT = replace(worker.LIMIT, output=4096, calls=5, tokens=5*worker.LIMIT.context)
SOURCE = Path(__file__).with_suffix(".lain").read_text()
MANUALS = {"compact":'(data:vector)', "full":'(data:vector "worker" "planner")'}
ARMS = tuple(MANUALS)


def program(arm):
    return SOURCE.replace("MANUALS",MANUALS[arm])


def options(i):
    first = worker.SIBLING[i]
    rest = [n for n in q.NAMES if n!=first]
    return dict(right=first,tool=rest[0],late=rest[1])


def goal(i):
    title, tests, choices = q.CASES[i]
    options_text = "\n".join(f"{r} tests return {choices[q.NAMES.index(n)][0]}"
                             for r,n in options(i).items())
    return (f"Repair solve(x) for {title}. Minimize time to a verified patch. Each named "
            "worker independently commits and checks its fixed expression in one grant. "
            "Left is idle and has no candidate. A failed worker cannot change its answer. "
            "There is one planner review. Keeping the current plan tries tool then late "
            "if needed. You can revise to any Lain plan, choose the order, run candidates "
            "in parallel or leave slots idle. For example, "
            '(define plan (plan:attempt 2 (data:vector "a" "b" "c"))) '
            "tries two at once and replaces a refuted worker with the next. Use actual "
            "worker names. A replacement must define plan. All regression examples follow.\n"
            +options_text+"\n"+q.note(tests))


def participants(i,arm,answer):
    # A worker has exactly one fixed candidate, even under a new plan.
    scripts = {r:[q.action("inspect+submit",command=cmd),q.action("leave")]
               for r,cmd in options(i).items()}
    scripts["left"] = [q.action("leave")]
    # A replacement is free to request another consultation. Only the
    # first is measured. A further invitation consumes a grant and yields.
    scripts["architect"] = [dict(text=program(arm)),answer,q.action("yield")]
    return scripts


session = partial(q.solve, delay=0, participants=participants, goal=goal, choice=worker.choice)


def dry(path,mode):
    path.mkdir(mode=0o700)
    arm = "full" if mode in ("yield","parallel") else "compact"
    answer = {"yield":q.action("yield"), "invalid":dict(text="invalid"),
              "rejected":q.action("revise",source="(define plan 0)"),
              "parallel":q.action("revise",source='(define plan (plan:attempt 2 (data:vector "late" "tool")))'),
              "serial":q.action("revise",source='(define plan (plan:attempt 1 (data:vector "late" "tool")))')}[mode]
    result = session(path,q.dry_meter(LIMIT),time.time()+300,0,arm,answer=answer)
    save(path/"result.json",result)
    print(result,flush=True)
    require(result["verified"] and result["revisions"]==(2 if mode in ("serial","parallel") else 1),
            "Expected independent proof and matching revision count")


def alternating(i):
    return ARMS if i%2==0 else ARMS[::-1]


def live(root,run=session,order=alternating,*,limits=LIMIT):
    root.mkdir(mode=0o700)
    worker.own_log(root)
    pairs=[]
    save(root/"before.json",health())
    store=Supply.create(root/"supply",limits.slots)
    try:
        for i in range(len(q.CASES)):
            folder=root/str(i+1)
            folder.mkdir(mode=0o700)
            pair={}
            for arm in order(i):
                pair[arm]=exercise(folder,store,arm,partial(run,i=i,arm=arm),limits=limits)
            pairs.append(pair)
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",pairs)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    args=parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--local-flash",type=Path)
    parser.add_argument("--mode",choices=("yield","invalid","rejected","parallel","serial"),default="yield")
    opts=parser.parse_args()
    worker.check()
    require(len(q.CASES)==len(worker.SIBLING)==5,"Expected five repairs")
    if opts.dry:
        dry(opts.dry.resolve(),opts.mode)
    else:
        live(opts.local_flash.resolve())
