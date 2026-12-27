"""Interrupt one controlled generation while another worker continues.

Use a recorded Flash opening and repair with one added sibling and a
controlled reviewer. No provider, external command or benchmark assignment.
"""
import json
import os
from pathlib import Path
import sys
import threading
import time
from unittest.mock import patch

from audit_concurrent_feedback import clients
from check_dispatch_outcome import CASE, History, LIMITS, bridge, choice, goal, pilot, q, require, worker, save
from meter import Meter

PROFILE = "interrupt"
LABEL = "interrupt-late"
NOTE = "That operation failed. Use the offered name alone, then verify."


def script(path):
    history = History(path)
    replies = clients(path,"response")
    requests = [r for r in history.events.values() if r["kind"]=="model_request"]
    start,repair = [json.loads(replies[r["id"]]["response"]["text"]) for r in requests[:2]]
    require(start["action"]=="start" and list(start["workers"])==["late"] and
            repair==dict(action="share+submit",command="coral"), "Unexpected recording")
    start["workers"]["right"]="blue"
    review = dict(action="signal",name=LABEL,to=["late"],message=NOTE)
    note = dict(worker="architect",label=LABEL,unverified_message=NOTE)
    return dict(architect=[dict(text=json.dumps(start)),dict(text=json.dumps(review)),
                           dict(text=json.dumps(dict(action="yield")))],
                right=[dict(wait="replacement",text=json.dumps(dict(action="leave")))],
                late=[dict(wait="withdrawn",text=json.dumps(dict(action="inspect",command="stale"))),
                      dict(cases=[dict(observed=note,wait="sibling",text=json.dumps(repair))])])


def run(recording,target):
    scripts = script(recording/"live/early")
    target.mkdir(mode=0o700)
    contexts = []

    class Delivery(q.control.Record):
        def event(self,role,kind,**fields):
            key = super().event(role,kind,**fields)
            if kind=="order" and any(r=="late" for _,r in fields["decision"].get("cancel",[])):
                (target/"withdrawn").touch()
            if role=="late" and kind=="context":
                contexts.append(key)
                if len(contexts)==2:
                    (target/"replacement").touch()
            if role=="right" and kind=="intent" and fields.get("action")=="leave":
                (target/"sibling").touch()
            return key

    def release():
        for name in ("expired","withdrawn","replacement","sibling"):
            (target/name).touch()

    meter = q.dry_meter(LIMITS)
    meter.observe = Meter(target/"meter.jsonl", LIMITS).observe
    guard = threading.Timer(185,release)
    guard.start()
    try:
        with patch.object(q.control,"fixture_bridge",bridge):
            result=q.solve(target,meter,time.time()+1100,CASE,PROFILE,delay=0,
                           participants=lambda *_: scripts,goal=goal,choice=choice,
                           record=Delivery,reporter=None,transport="agenda_transport.clj",
                           agent=pilot.client("ddb",assembly=PROFILE))
        save(target/"result.json",result)
        print(result,flush=True)
        require(not (target/"expired").exists() and result["verified"] and len(contexts)==2 and
                (target/"model.patch").read_bytes()==(recording/"live/early/model.patch").read_bytes(),
                "Withdrawal or repair failed")
    finally:
        guard.cancel()
        guard.join()


if __name__=="__main__":
    os.umask(0o077)
    worker.check()
    run(*map(Path,sys.argv[1:]))
