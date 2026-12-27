"""Offline solve comparison with delayed, scripted completions and real token counts."""
import argparse
import json
import os
from pathlib import Path
import sys
import threading
import time
from unittest.mock import patch

from meter_control import HERE, Meter, Limits, message, script, require
from metered_bridge import session
from provider_control import TASK,save

WINDOW = 13888
BUDGET = Limits(tokens=131072,calls=4)
RULE = "(define prioritize (feed:combine feed:unsuccessful feed:all))"
PROGRAM = """(define choose (portfolio:front %s))
(define accepted (choose strategy:observations))
(define wake-on (data:vector))
(define on-wake (portfolio:repeat choose))"""
WORDS = ("cedar","elm","pine")


def exercise(path,mode):
    sys.path.insert(0,str(HERE.parent/"flash"))
    with patch.dict(os.environ,OBS_ALLOCATION_DIR=str(path)):
        from test_port import a,LIBRARY,SolveSession
        from turn_control import open_scope
    path.mkdir(mode=0o700)
    library = "\n".join([LIBRARY,*[(HERE.parent/f).read_text() for f in ("allowance.lain","front.lain")]])
    parallel = mode!="serial"
    width = 1 if mode=="narrow" else 2
    gate = threading.Event()
    entered = threading.Event()
    log = a.solve.Journal(path)
    meter = Meter(path/"meter.jsonl",BUDGET)
    def answer(body):
        ms = body["messages"]
        if "Revise your evidence ranking" in ms[0]["content"]:
            require(not entered.is_set() and TASK not in str(ms),"Duplicate or mixed author turn")
            if parallel:
                require(len(ms)==3 and "Decision" not in str(ms) and "noise" not in str(ms)
                        and "private" not in str(ms),"Private evidence in review")
            entered.set()
            if mode=="stop":
                require(gate.wait(45),"Solver waited for obsolete review")
            else:
                time.sleep(3.4)
            return message(RULE)
        require(ms[1]["content"]==TASK and len(ms)==4,"Lost solver packet")
        parts = ms[-1]["content"].split()
        time.sleep(1.8)
        return message(parts[1] if parts[0]=="Decision" else "unknown")

    start = time.monotonic()
    stop = start+150
    with script(path,"http",meter,answer,stop) as address, \
         patch.dict(os.environ,OBS_VIEW_TRACE=str(path/"replay")), \
         session(a.solve.BridgeSessions,log,address,BUDGET.slots) as send:
        ticket = open_scope(send)
        port = SolveSession(send,path,log.event,["writer"],BUDGET.calls,PROGRAM%width,library,
                            counted=True,reviewers={"writer":"critic"} if parallel else None)

        def observed():
            return meter.observe(dict(roster=dict(authors=["writer"],goals=["signal"],done=[],repair=[])))
        def dispatch():
            require(port.order(["writer"],observed())["status"]=="scheduled","No worker order")
            uid = log.event("writer","model_request",lease=port.pending["writer"])
            frame = port.start_turn("writer",uid,int((time.time()+stop-time.monotonic())*1000),
                subject="signal",protocol="Return only the code word.",feedback="observed",
                updates=[dict(role="user",content="private solver metadata")],
                before=[dict(role="user",content=TASK)],limit=WINDOW)
            if frame.get("reviewer"):
                port.offer_reviews([(uid,frame)],observed())
            return uid
        def collect(expected):
            while time.monotonic()<stop:
                match = None
                for item in port.poll()["ready"]:
                    author = bool(item.get("author"))
                    text = item.get("result",{}).get("text")
                    log.event(item["lease"][1],"receipt",request=item["id"],lease=item["lease"],
                              status=item["status"],author=author,text=text,balance=meter.status())
                    if item["id"]==expected:
                        match = item
                    elif not author or item["status"]!="accepted":
                        raise ValueError("Unexpected peer receipt")
                if match is not None:
                    return match
                time.sleep(.015)
            raise TimeoutError("Missing completion")
        try:
            answers = []
            expected = WORDS[:1] if mode=="stop" else WORDS
            for i,word in enumerate(expected):
                for name,text,code in [(f"failure{i}","Decision "+word,7+2*i),(f"log{i}","noise",0)]:
                    port.remember(name,"shell","signal",text+" x"*950,["writer"],exit_code=code)
                    log.event("writer","observation",ref=name,exit=code,text=text)
                row = collect(dispatch())
                if row.get("author"):
                    require(not parallel and not answers,"Unexpected author")
                    row = collect(dispatch())
                require(row["status"]=="accepted" and not row.get("author"),"No worker receipt")
                answers.append(row["result"]["text"])
                log.event("writer","decision",index=i,correct=word==answers[-1],balance=meter.status())
            require(answers==list(expected),"Missing current diagnosis")
            port.verify(send("resume",ticket=ticket["ticket"],value=True))
            proof = time.monotonic()-start
            balance = meter.status()
            log.event("goal","proof-balance",balance=balance)
            if mode=="stop":
                require(entered.is_set() and balance["active"]==1 and len(port.active)==1,
                        "Expected outstanding author at proof")
                gate.set()
                late = collect(next(iter(port.active)))
                require(late.get("author") and late["status"]=="retired" and "result" not in late,
                        "Retired reply escaped")
            require(not port.active and not port.pending,"Open grants")
            send("cancel")
        finally:
            gate.set()
    wall = time.monotonic()-start
    result = dict(mode=mode,answers=answers,proof=proof,wall=wall,atProof=balance,
                  remaining=port.remaining,terminal=meter.status())
    save(path/"result.json",result)
    print(mode,round(proof,3),round(wall,3),meter.status(),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    parser.add_argument("mode",choices=("serial","parallel","stop","narrow"))
    args = parser.parse_args()
    os.umask(0o077)
    exercise(args.path.resolve(),args.mode)
