"""Scripted binary task through the unmodified timed client and verifier interfaces."""
from functools import partial
import json
import os
from pathlib import Path
import sys
import threading
import time

import delivery_control as fixture
from audit_finished import finished
from fixture import SHELL
from meter import Limits, require
from supply import Supply

LIMITS = Limits(tokens=131072,calls=7,context=14208)
WORK = """(define choose
  (portfolio:with-reviews
    (network [b]
      (define team (if (data:matches? (data:record :reviewing 1) b)
                     (portfolio:ready b) (data:vector "left")))
      (allocation:workers b (allocation:among team (portfolio:ready b)) 30000))
    (network [b] ((allowance:fits 2 (data:get b :review-window)) b))))
(define accepted (choose strategy:observations))
(define wake-on (data:vector))
(define on-wake (portfolio:repeat choose))"""
RANK = "(define prioritize (feed:combine feed:unsuccessful feed:all))"
FAIL = "printf 'diagnosis'; printf ' x%.0s' {1..890}; exit 7"
NOISE = "printf 'build'; printf ' x%.0s' {1..890}"


class Responses:
    def __init__(self):
        self.steps = 0
        self.reviewed = threading.Event()

    def __call__(self,body):
        from meter_control import message
        ms = body["messages"]
        system = ms[0]["content"]
        if "replaces the active policy" in system:
            return message(WORK)
        if "Revise your evidence ranking" in system:
            require(len(ms)==3 and not self.reviewed.is_set() and "diagnosis" not in str(ms)
                    and "result.bin" not in str(ms) and "build" not in str(ms),"Cross-reader leak")
            self.reviewed.set()
            return message(RANK)
        self.steps += 1
        require(json.loads(ms[2]["content"])["worker"]=="left","Wrong worker")
        if self.steps==3:
            require("diagnosis" in ms[-1]["content"] and "build" not in ms[-1]["content"]
                    and self.reviewed.wait(15),"Missing concurrent review")
            time.sleep(.5)
        if self.steps==4:
            require("PATCH_RECORDED" in str(ms),"Missing commit evidence")
            return message('{"action":"submit"}')
        command = [FAIL,NOISE,SHELL][self.steps-1]
        return message(json.dumps(dict(action="inspect",command=command)))


def audit(root):
    path = root/"ddb"
    task = fixture.sample(fixture.owner.read(path/"request.json")["task"]["image"])
    clock,events = finished(path,task,fixture.clients()[0],LIMITS,fixture.inputs(),build=fixture.build)
    frames = [e for e in events if e["kind"]=="context"]
    contexts = [e["projection"] for e in frames]
    require(clock["reward"]==1 and len(frames)==6 and
            [e["role"] for e in frames]==["architect","left","left","left","review-left","left"]
            and contexts[3]["ids"]==contexts[3]["observed"]==["turn-1"]
            and contexts[3]["rescue"]=="selected" and contexts[3]["review"]=="invite"
            and contexts[4]["ids"]==[] and contexts[4]["review"]=="delegated"
            and any(e["kind"]=="model_reply" and e.get("author") and e["role"]=="review-left"
                    for e in events),"Missing delivered evidence or review")
    log = fixture.owner.read(path/"balance.json")
    require(log["calls"]==6 and log["closed"] and not log["held"] and not log["active"],
            "Incomplete charges")
    return dict(clock=clock,calls=log["calls"],tokens=log["used"],
                reviews=[c.get("review") for c in contexts],selected=[c["ids"] for c in contexts])


def run(root):
    from meter_control import endpoint
    root.mkdir(mode=0o700)
    image = fixture.docker("image","inspect","--format","{{.Id}}",fixture.IMAGE).decode().strip()
    task = fixture.sample(image)
    path = root/"ddb"
    store = Supply.create(root/"supply",LIMITS.slots)
    def grade(work,*,run):
        return fixture.verify_committed(task,work,fixture.inputs,run=partial(run,build=fixture.build))
    with endpoint(path,Responses()) as upstream:
        fixture.owner.once(path,task,fixture.clients()[0],store,LIMITS,upstream,grade,
                           launch=partial(fixture.owner.spawn,program=fixture.__file__))


if __name__=="__main__":
    os.umask(0o077)
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--audit",action="store_true")
    args = parser.parse_args()
    root = args.directory.resolve()
    if not args.audit:
        run(root)
    print(json.dumps(audit(root),indent=2))
