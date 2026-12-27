"""Short paired Flash checks of the review trigger, with a seeded rejection.

The architect and the failing sibling are fixtures. The two competing workers
can use any offered action. Their checkouts accept only three named edits.
"""
import argparse
from functools import partial
import os
from pathlib import Path
import time

from provider_control import Supply, exercise, health
from reconsider_control import ARMS, program as base, q, require, save, worker

LIMIT = worker.LIMIT


def program(arm):
    source = base(arm)
    require(source.count("(define plan ")==1,"Expected a single control plan")
    return (source.replace("(define plan ","(define race ")+
            Path(__file__).with_name("arrival.lain").read_text())


def goal(i):
    title, tests, choices = q.CASES[i]
    commands = "\n".join(f"{n} commits return {expr}" for n, (expr, _) in
                         zip(q.NAMES, choices, strict=True))
    return (f"Repair solve(x) for {title}. All required regression examples are below. "
            "In this temporary checkout only the three commands below are installed. "
            "Each command commits one expression and prints the resulting file. Use the "
            "command name by itself. Choose your actions to minimize elapsed time to a "
            "correct public submission. A model turn takes time. Your teammates have "
            "independent checkouts and share the turn budget. You may leave.\n"
            +commands+"\n"+q.note(tests))


def responses(i, arm, answer):
    result = dict(architect=[dict(text=program(arm))],
                  right=[q.action("inspect+submit",command=worker.SIBLING[i]),q.action("leave")])
    if answer is not None:
        result.update(tool=[q.action("leave")],late=[q.action("inspect+submit",command=answer)])
    return result


session = partial(q.solve, delay=0, participants=responses, goal=goal, choice=worker.choice,
                  transport="arrival_transport.clj")


def dry(root):
    root.mkdir(mode=0o700)
    for arm in ARMS:
        path = root/arm
        path.mkdir()
        result = session(path,q.dry_meter(LIMIT),time.time()+180,0,arm,answer="blue")
        save(path/"result.json",result)
        print(arm,result,flush=True)
        require(result["verified"] and not list(path.glob("*.gate.json")), "Failed dry check")
    require(len({(root/k/"model.patch").read_bytes() for k in ARMS})==1,"Patch changed")


def live(root):
    root.mkdir(mode=0o700)
    worker.own_log(root)
    pairs = []
    save(root/"before.json",health())
    store = Supply.create(root/"supply",LIMIT.slots)
    try:
        for i in range(len(q.CASES)):
            folder = root/str(i+1)
            folder.mkdir(mode=0o700)
            pair = {}
            for arm in (ARMS if i%2==0 else ARMS[::-1]):
                pair[arm] = exercise(folder,store,arm,partial(session,i=i,arm=arm),limits=LIMIT)
            pairs.append(pair)
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",pairs)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--local-flash",type=Path)
    opts = parser.parse_args()
    worker.check()
    require(len(q.CASES)==len(worker.SIBLING)==5,"Expected five repairs")
    if opts.dry:
        dry(opts.dry.resolve())
    else:
        live(opts.local_flash.resolve())
