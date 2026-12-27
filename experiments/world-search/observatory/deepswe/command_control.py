"""Offer an optional command continuation to a single worker, without a timing gate."""
import argparse
from dataclasses import replace
from functools import partial
import os
from pathlib import Path
import time

import worker_control as worker
from worker_control import q, require, save

ARMS = ("ordinary", "optional")
LIMIT = replace(worker.LIMIT, calls=4, tokens=4*worker.LIMIT.context)
PLAN = """(define plan (plan:catalog (plan:always (data:vector "worker" "exit"))
                   (plan:team (data:vector "tool"))))"""


def ordinary(source):
    # The unmodified portfolio still defines the constructor. Disconnect
    # only its port, the two attached signals and the offer in the guide.
    binding = " :commands check-on-success"
    start = source.index("Optional inspect+submit")
    end = source.index("Lain locals", start)
    require(source.count(binding)==1, "Changed command port")
    plain = (source[:start]+source[end:]).replace(binding, "")
    rows = plain.splitlines(keepends=True)
    removed = [r for r in rows if "@inspect+submit" in r or "@share+submit" in r]
    require(len(removed)==3, "Changed signal bindings")
    return "".join(r for r in rows if r not in removed)


def goal(i,cases=q.CASES):
    title, tests, choices = cases[i]
    commands = "\n".join(f"{n} commits return {expr}" for n, (expr, _) in
                         zip(q.NAMES, choices, strict=True))
    return (f"Repair solve(x) for {title}. All required regression examples are below. "
            "In this temporary checkout only the three commands below are installed. "
            "Each command commits one expression and prints the resulting file. Use the "
            "command name by itself. Choose your actions to minimize elapsed time to a "
            "correct public submission. A model turn takes time. You have at most three "
            "turns and may leave.\n"+commands+"\n"+q.note(tests))


def script(i,arm,answer):
    # In a live session, only the opening planner has a scripted answer.
    result = dict(architect=[dict(text=PLAN)])
    if answer is not None:
        result["tool"] = answer
    return result


session = partial(worker.solve, script=script, task=goal, record=q.control.Record)


def dry(root):
    root.mkdir(mode=0o700)
    with worker.programs(root, ARMS, ordinary) as dirs:
        for arm in ARMS:
            path=root/arm
            path.mkdir(mode=0o700)
            if arm=="ordinary":
                actions=[q.action("inspect",command="blue"), q.action("submit")]
            else:
                actions=[q.action("inspect+submit",command="blue")]
            result=session(path, q.dry_meter(LIMIT), time.time()+180,
                           i=0,arm=arm,where=dirs[arm],answer=actions)
            save(path/"result.json",result)
            require(result["verified"] and result["grants"]==len(actions)+1, "Wrong proof or cost")
            require(not list(path.glob("*.gate.json")), "Unwanted synchronization")
            print(arm,result,flush=True)
    require(len({(root/arm/"model.patch").read_bytes() for arm in ARMS})==1,"Patch changed")


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    args=parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--local-flash",type=Path)
    opts=parser.parse_args()
    worker.check()
    if opts.dry:
        dry(opts.dry.resolve())
    else:
        worker.live(opts.local_flash.resolve(), arms=ARMS, baseline=ordinary, limits=LIMIT,
                    session=session,private_log=True)
