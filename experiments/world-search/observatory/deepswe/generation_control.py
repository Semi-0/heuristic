"""Offline replay of a cut turn through the normal OpenSession and counted grants.

Only the fixture selectors execute. The replies and usage are synthetic.
There is no live mode and no generated source or command runs on the host.
"""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import time

from audit_worker import History
from meter import Meter, TurnLimits
from command_control import LIMIT, goal, q, require, save, worker

VARIABLE = TurnLimits(**dict(asdict(LIMIT),output=4096),minimum_output=256)
BASE = '(define base (plan:team (data:vector "tool")))'
CHOOSE = """(define choose
  (network [row board]
    (data:get (data:record true (data:get board :output-max) false 2048)
              (= (data:get row :reasoning) (data:get row :cap)))))"""
RULES = dict(
    fixed=BASE+'\n'+CHOOSE+'\n(define plan (generation:after-cut "tool" choose base))',
    variable=BASE+'\n'+CHOOSE+"""
(define ordinary (plan:map-offers (generation:for "tool" (plan:always 2048)) base))
(define plan (generation:after-cut "tool" choose ordinary))""")
COST = dict(cap=2048,completion=2048,reasoning=2048)


def responses(i,arm,answer):
    # The first reply would have changed the checkout if accepted.
    return dict(architect=[dict(text=RULES[arm],completion=64)],tool=[
        dict(q.action("inspect",command="amber"),truncated=True,completion=2048,reasoning=2048),
        dict(q.action("inspect",command="blue"),completion=30,reasoning=12),
        dict(q.action("submit"),completion=16,reasoning=4)])


def inspect(path):
    history=History(path)
    events=list(history.events.values())
    def get(kind):
        return [e for e in events if e["kind"]==kind]
    arm=path.name
    credits=[e["decision"] for e in get("order")]
    require([e["status"] for e in credits]==["scheduled"]*4 and
            [e["role"] for e in get("model_request")]==["architect","tool","tool","tool"]
            and [e["action"] for e in get("intent")]==["invalid","inspect","submit"]
            and [e["operation"] for e in get("launched")]==["blue"],
            "Unexpected extra work or truncated action")
    expected=[2048,4096 if arm=="variable" else 2048,2048]
    require([e["projection"]["reserve"] for e in get("context")[1:]]==expected,
            "Reserve differs from the intended cap")
    fault,=[e for e in get("evidence") if e.get("fault")]
    require(fault["generation"]==COST and fault["readers"]==["tool"]
            and fault["fault"]=="cut-action","Invalid diagnostic")
    for n,(order,request,cap) in enumerate(zip(credits[1:],get("model_request")[1:],expected,strict=True)):
        messages=json.loads((path/(request["id"]+".json")).read_text())
        header=json.loads(messages[2]["content"])
        allowance=header["generation_budget"]
        facts=order["observations"]
        require(header["policy"]==RULES[arm] and header["worker"]=="tool" and
                allowance["this_turn"]==cap and header["remaining"]==2-n and
                header["experiment"]["events"]==facts["timeline"],"Incorrect turn context")
        if arm=="variable":
            require(order["outputs"]==[dict(role="tool",tokens=cap)] and
                    (allowance["min"],allowance["max"])==(256,4096),"Wrong authorized limit")
        else:
            require(allowance["fixed"] and "outputs" not in order and facts["output-fixed"]==cap,
                    "Fixed profile changed")
        if n:
            cut,=[e for e in facts["timeline"] if e["kind"]=="cut-action"]
            require(cut["source"]=="tool" and cut["id"]==fault["observation"] and
                    all(cut[k]==v for k,v in COST.items()),"Policy missing the cost")
        if n==1:
            diag,=[json.loads(m["content"]) for m in messages[3:]]
            require(diag["ref"]==fault["ref"] and diag["generation"]==COST and
                    "amber" not in str(diag),"Wrong worker feedback")
    result=json.loads((path/"result.json").read_text())
    require(len(get("verified"))==len(get("promoted"))==1 and result["verified"]
            and get("verified")[0]["proof"]["premise-count"]==3 and
            result["patch"]==get("promoted")[0]["digest"],"Missing independent proof")
    return dict(arm=arm,reserves=expected,proof=get("verified")[0]["seconds"],
                wall=result["wall"],patch=result["patch"],grants=result["grants"])


def exercise(root):
    root.mkdir(mode=0o700)
    for arm,limits in (("fixed",LIMIT),("variable",VARIABLE)):
        path=root/arm
        path.mkdir()
        meter=q.dry_meter(limits)
        meter.status=lambda:dict(active=0,held=0,closed=False,free=limits.tokens,used=0,calls=0)
        meter.observe=lambda board:Meter.observe(meter,board)
        result=q.solve(path,meter,time.time()+180,0,arm,delay=0,participants=responses,goal=goal,
                       transport="agenda_transport.clj",choice=worker.choice)
        save(path/"result.json",result)
        print(inspect(path),flush=True)
    require(len({(root/k/"model.patch").read_bytes() for k in RULES})==1,"Patch changed")


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    exercise(parser.parse_args().folder.resolve())
