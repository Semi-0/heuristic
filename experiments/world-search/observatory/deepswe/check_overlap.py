"""Replay a recorded review with its metered latency on a separate local clock."""
import json
import math
import os
from pathlib import Path
import sys
import threading
import time
from unittest.mock import patch

from audit_concurrent_feedback import clients
from audit_planner_context import audit
from consult_planner import CASE, PROFILE, OPEN, LIMIT, choice, client, goal, participants, q, require, save, worker
from dialogue import parse

HERE = Path(__file__).resolve().parent
ARM = "overlap"


def source():
    old = "(plan:milestones roster (step:backup spare control) 60000 120000"
    require(OPEN.count(old) == 1 and OPEN.endswith('"))'), "Unexpected original declaration")
    definition = (HERE.parent/"overlap.lain").read_text()
    edited = OPEN.replace(old, "(plan:overlap roster control 60000 120000 120000")
    return definition+"\n"+edited[:-2]+" spare))"


def recorded(prior):
    live = prior/"live"
    info = audit(live)
    require(not info["verified"] and info["withdrawn"] and info["terminal"]=="retired"
            and not info["revised"], "Expected the missed consultation")
    answer, = clients(live/PROFILE, "response").values()
    reply = answer["response"]
    action = parse(reply, ("signal","revise","yield"))
    require(action["action"]=="revise" and reply["finish-reason"]=="stop", "No usable review")
    timing = info["timing"]
    return reply["text"], math.ceil(1000*(timing["settled"]-timing["start"]))


def scripts(i, arm, answer):
    result = participants(i, arm, None)
    first, review, *_ = result["architect"]
    require(review == {"live":True}, "Expected the first planner review")
    result["architect"][0] = q.action("start", **dict(
        workers=json.loads(first["text"])["workers"], source=source()))
    result["architect"][1] = dict(text=answer, wait="reply-ready")
    require(all("live" not in item for turns in result.values() for item in turns), "Offline only")
    return result


def bridge(path, *, environment, transport):
    require(transport=="agenda_transport.clj" and str(environment["OBS_INFERENCE_PORT"])=="1",
            "The replay must be offline")
    return q.bridge_session.interpreter(path,
        ["bash",str(HERE.parent/"swe"/"interpreter.sh"),str(HERE/transport),str(path)],
        environment=environment)


def run(prior, target):
    text, ms = recorded(prior)
    target.mkdir(mode=0o700)
    save(target/"control.json",dict(delayMs=ms, grants=LIMIT.calls, slots=LIMIT.slots))
    timers, reviews = [], set()

    class Delivery(q.control.Record):
        def event(self, role, kind, **fields):
            key = super().event(role,kind,**fields)
            if role == "architect" and kind == "model_request" and fields.get("purpose") == "consult":
                reviews.add(key)
            if kind == "context" and fields["request"] in reviews and not timers:
                timer = threading.Timer(ms/1000, (target/"reply-ready").touch)
                timers.append(timer)
                timer.start()
            return key

    try:
        with patch.object(q.control,"fixture_bridge",bridge):
            result=q.solve(target,q.dry_meter(LIMIT),time.time()+7200,CASE,ARM,delay=0,
                           goal=goal,choice=choice,answer=text,participants=scripts,record=Delivery,
                           reporter=None,transport="agenda_transport.clj",agent=client())
        save(target/"result.json",result)
        print(result,flush=True)
    finally:
        for timer in timers:
            timer.cancel()
            timer.join()


if __name__=="__main__":
    os.umask(0o077)
    worker.check()
    run(*map(Path,sys.argv[1:]))
