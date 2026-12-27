"""Replay a recorded Flash handoff locally without contacting the provider."""
import json
import os
from pathlib import Path
import sys
import threading
import time
from unittest.mock import patch

from audit_concurrent_feedback import clients
from audit_worker import History, load
from check_overlap import bridge
from live_pace import CASE, LIMITS, choice, goal, pilot, q, require, worker, save
from meter import Meter

PROFILE = "receipted"


def recorded(path):
    events = History(path).events.values()
    _, opening, repair, review, _ = [e for e in events if e["kind"]=="model_request"]
    replies = clients(path,"response")

    def answer(request):
        reply = replies[request["id"]]["response"]
        require(reply["finish-reason"]=="stop", "Incomplete answer")
        return dict(text=reply["text"])

    start, fix, wait = map(answer, (opening,repair,review))
    require(json.loads(start["text"])["workers"]=={"late":"coral+submit"}
            and json.loads(fix["text"])==dict(action="share+submit",command="coral")
            and json.loads(wait["text"])==dict(action="yield"), "Unexpected recording")
    return dict(architect=[start,wait], late=[dict(fix,wait="reviewed")])


def run(prior, target):
    live = prior/"live/paced"
    scripts = recorded(live)
    target.mkdir(mode=0o700)

    class Delivery(q.control.Record):
        def event(self,role,kind,**fields):
            key = super().event(role,kind,**fields)
            if role=="architect" and kind=="intent" and fields["action"]=="yield":
                (target/"reviewed").touch()
            return key

    def release():
        (target/"expired").touch()
        (target/"reviewed").touch()

    meter = q.dry_meter(LIMITS)
    meter.observe = Meter(target/"meter.jsonl", LIMITS).observe
    guard = threading.Timer(165, release)
    guard.start()
    try:
        with patch.object(q.control,"fixture_bridge",bridge):
            result = q.solve(target,meter,time.time()+1100,CASE,PROFILE,delay=0,
                             participants=lambda *_: scripts,goal=goal,choice=choice,
                             record=Delivery,reporter=None,transport="agenda_transport.clj",
                             agent=pilot.client("ddb",assembly=PROFILE))
        save(target/"result.json",result)
        print(result,flush=True)
        require(not (target/"expired").exists() and (target/"reviewed").exists()
                and result["verified"] and result["patch"]==load(live/"result.json")["patch"],
                "Review missed or repair changed")
    finally:
        guard.cancel()
        guard.join()


if __name__=="__main__":
    os.umask(0o077)
    worker.check()
    run(*map(Path,sys.argv[1:]))
