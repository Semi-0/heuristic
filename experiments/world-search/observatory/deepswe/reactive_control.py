"""Measure whether a late observation should release work during a review.

Only the on-report predicate changes. One local planner request per session.
No repository from a benchmark and no command selected by a model.
"""
import argparse
from functools import partial
import os
from pathlib import Path
import time
from types import SimpleNamespace

import question_control as q
from note_control import action
from provider_control import Supply, exercise, health, require, save

DELAY = 6
ARMS = ("progress","answer")
QUESTION = ("Choose order and parallelism. Revise with a Lain plan, signal one of amber, "
            "blue, coral or all, or yield. A late report can arrive while you think.")
SOURCE = Path(__file__).with_name("reactive.lain").read_text()


def program(arm,source=SOURCE):
    require(arm in ARMS,"Unknown handoff")
    return source.replace("ON-REPORT",str(arm=="progress").lower()).replace("QUESTION",QUESTION)


def task(i):
    title,_,choices = q.CASES[i]
    options = "\n".join(f"{r} ({n}) tests {expr}" for r,n,(expr,_) in
                        zip(q.CANDIDATES,q.NAMES,choices,strict=True))
    return (f"Repair the Python function {title}. Minimize time to a verified patch. "
            "Each worker has its own checkout. Wrong patches are refuted by the verifier. "
            "You can use parallel attempts when uncertain. Each extra worker costs two grants. "
            "Only one planner consultation is available. The reporter left shares the rest "
            f"after {DELAY} seconds. Your current input is fixed. "
            "An individual signal tries that worker first, all tries workers concurrently. "
            "To set your own order and width, revise with Lain. For example, "
            '(define plan (plan:attempt 2 (data:vector "tool" "late" "right"))) '
            "tries the first two, replacing any refuted candidate with the next. "
            "Any valid plan is allowed.\n"+options)


def participants(i,arm,answer=None,*,source=SOURCE):
    entries = q.script(i,"early")
    entries["architect"] = [dict(text=program(arm,source))]
    if answer is not None:
        entries["architect"].append(answer)
    for r in q.CANDIDATES:
        entries[r].append(action("leave"))
    return entries


def solve(path,meter,deadline,i,arm,answer=None):
    return q.solve(path,meter,deadline,i,arm,answer=answer,delay=DELAY,
                   participants=participants,goal=task)


def dry(path,mode):
    path.mkdir(mode=0o700)
    def observe(board):
        return dict(board,**{"calls-free":q.LIMIT.calls,"tokens-held":0,
                            "tokens-spent":0,"tokens-free":q.LIMIT.tokens})
    meter = SimpleNamespace(limits=q.LIMIT,supply=None,address=("127.0.0.1",1),observe=observe,
                            status=lambda:dict(active=0,held=0))
    answer = {"progress":dict(action("signal",name="amber"),delay_ms=30000),
              "answer":dict(action("signal",name="amber"),delay_ms=16000),
              "revision":action("revise",source='(define plan (plan:attempt 2 (data:vector "late" "tool" "right")))'),
              "invalid":dict(text="invalid")}[mode]
    result = solve(path,meter,time.time()+300,0,"answer" if mode=="answer" else "progress",answer)
    save(path/"result.json",result)
    print(result,flush=True)
    require(result["verified"],"Expected a verified fixture")


def live(root):
    require(not any(os.environ.get(k) for k in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Unexpected route")
    q.check_cases()
    root.mkdir(mode=0o700)
    save(root/"before.json",health())
    store = Supply.create(root/"supply",q.LIMIT.slots)
    pairs = []
    try:
        for i in range(len(q.CASES)):
            folder = root/str(i+1)
            folder.mkdir(mode=0o700)
            pair = {}
            for arm in (ARMS if i%2==0 else ARMS[::-1]):
                pair[arm] = exercise(folder,store,arm,partial(solve,i=i,arm=arm),limits=q.LIMIT)
            pairs.append(pair)
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",pairs)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dry",type=Path)
    group.add_argument("--local-flash",type=Path)
    parser.add_argument("--mode",choices=(*ARMS,"revision","invalid"),default="progress")
    args = parser.parse_args()
    if args.dry:
        dry(args.dry.resolve(),args.mode)
    else:
        live(args.local_flash.resolve())
