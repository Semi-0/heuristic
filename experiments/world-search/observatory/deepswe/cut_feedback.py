"""Five paired local decisions about new small repairs, with no manufactured live cut.

The script supplies only a Lain plan. The same worker chooses each action with
the same tool menu. Only a fixed expression selected by name can be committed.
"""
import argparse
from functools import partial
import os
from pathlib import Path
import time

import command_control as commands
from generation_control import BASE, VARIABLE, q, require, save, worker
from meter import Meter
from provider_control import Supply, exercise, health

ARMS=("steady","responsive")
ANSWERS=("coral","blue","amber","blue","coral")
CASES=[
    ("Last decimal digit of the absolute value", [(-12,2),(0,0),(98,8),(10,0)],
     [("x % 10",lambda x:x%10),("abs(x) // 10",lambda x:abs(x)//10),
      ("abs(x) % 10",lambda x:abs(x)%10)]),
    ("First word, or empty for blank input", [(" a b","a"),("",""),(" a ","a"),("  \tc d","c")],
     [('x.partition(" ")[0]',lambda x:x.partition(" ")[0]),
      ('(x.split() or [""])[0]',lambda x:(x.split() or [""])[0]),
      ('x.strip()',lambda x:x.strip())]),
    ("Distance from the nearest multiple of ten", [(-7,3),(10,0),(16,4),(24,4),(5,5)],
     [("min(x % 10, -x % 10)",lambda x:min(x%10,-x%10)),("x % 10",lambda x:x%10),
      ("10 - x % 10",lambda x:10-x%10)]),
    ("Remove just the first slash if present", [("/a/b","a/b"),("a/b","a/b"),("//a","/a"),("","")],
     [('x.lstrip("/")',lambda x:x.lstrip("/")),('x.removeprefix("/")',lambda x:x.removeprefix("/")),
      ('x.replace("/", "", 1)',lambda x:x.replace("/", "", 1))]),
    ("Signed integer division by four toward zero", [(-7,-1),(7,1),(0,0),(-8,-2),(3,0)],
     [("x // 4",lambda x:x//4),("abs(x) // 4",lambda x:abs(x)//4),
      ("x // 4 if x >= 0 else -((-x) // 4)",lambda x:x//4 if x>=0 else -((-x)//4))])]
goal=partial(commands.goal,cases=CASES)


def program(arm):
    require(arm in ARMS,"Unknown condition")
    after = '(data:get board :output-max)' if arm=="responsive" else '2048'
    return BASE+f"""
(define ordinary (plan:map-offers (generation:for "tool" (plan:always 2048)) base))
(define choose
  (network [row board]
    (data:get (data:record true {after} false 2048)
      (and (not (= (data:get row :cap) :none))
           (= (data:get row :reasoning) (data:get row :cap))))))
(define plan (generation:after-cut "tool" choose ordinary))"""


def responses(i,arm,answer):
    result=dict(architect=[dict(text=program(arm))])
    if answer is not None:
        result["tool"]=[dict(text="",truncated=True,completion=2048,reasoning=2048),
                        q.action("inspect",command=answer),q.action("submit")]
    return result


session=partial(q.solve,delay=0,participants=responses,goal=goal,
                choice=worker.choice,cases=CASES,transport="worker_transport.clj")


def preflight():
    worker.check()
    require(len(CASES)==len(ANSWERS)==5 and not {case[0] for case in CASES}&{c[0] for c in q.CASES},
            "Unexpected or repeated fixtures")
    for i,(_,tests,choices) in enumerate(CASES):
        good=[name for name,(expr,fn) in zip(q.NAMES,choices,strict=True)
              if all(fn(x)==expected for x,expected in tests) and q.valid(i,q.body(expr),CASES)]
        require(good==[ANSWERS[i]],"Ambiguous suite")


def dry(root):
    root.mkdir(mode=0o700)
    for arm in ARMS:
        path=root/arm
        path.mkdir()
        meter=q.dry_meter(VARIABLE)
        meter.status=lambda:dict(active=0,held=0,closed=False,free=VARIABLE.tokens,used=0,calls=0)
        meter.observe=lambda board:Meter.observe(meter,board)
        result=session(path,meter,time.time()+180,0,arm,answer=ANSWERS[0],transport="agenda_transport.clj")
        save(path/"result.json",result)
        from audit_cut_feedback import control
        print(control(path),flush=True)
    require(len({(root/k/"model.patch").read_bytes() for k in ARMS})==1,"Patch changed")


def live(root):
    root.mkdir(mode=0o700)
    worker.own_log(root)
    pairs=[]
    save(root/"before.json",health())
    store=Supply.create(root/"supply",VARIABLE.slots)
    try:
        for i in range(len(CASES)):
            folder=root/str(i+1)
            folder.mkdir(mode=0o700)
            pair={}
            for arm in (ARMS if i%2==0 else ARMS[::-1]):
                pair[arm]=exercise(folder,store,arm,partial(session,i=i,arm=arm),limits=VARIABLE)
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
    opts=parser.parse_args()
    preflight()
    if opts.dry:
        dry(opts.dry.resolve())
    else:
        live(opts.local_flash.resolve())
