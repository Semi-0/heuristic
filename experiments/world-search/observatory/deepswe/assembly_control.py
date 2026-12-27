"""Scripted, binary Git fixture through the ordinary DDB process and grader.

No task or model endpoint is accepted. A deliberately held response is released
only after the real public proof (or a bounded test timeout).
"""
import argparse
from functools import partial
import json
import os
from pathlib import Path
import threading
import time

import delivery_control as fixture
from check_grader import digest, require, write
from fixture import SHELL
from pilot import client, settings
from task_owner import once, read
from volumes import provision

RULE = """(define choose (portfolio:front 2))
(define accepted (choose strategy:observations))
(define wake-on (data:vector))
(define on-wake (portfolio:repeat choose))"""


class Responses:
    def __init__(self, path, goal, mode):
        self.path, self.goal, self.mode = path, goal, mode
        self.stop = threading.Event()
        self.started = threading.Event()
        self.author = threading.Event()
        self.steps = 0

    def wait_for_proof(self):
        stop = time.monotonic()+60
        with (self.path/"task/events.jsonl").open("rb") as events:
            pending = b""
            while time.monotonic()<stop and not self.stop.is_set():
                pending += events.read()
                *lines,pending = pending.split(b"\n")
                if any(json.loads(line)["kind"]=="verified" for line in lines):
                    return
                self.stop.wait(.04)
        raise TimeoutError("No proof while another request was active")

    def __call__(self, body):
        from meter_control import message
        ms = body["messages"]
        require(ms[1]["content"]==self.goal and not body.get("tools"),"Unexpected fixture request")
        if "replaces the active policy" in ms[0]["content"]:
            require(not self.author.is_set() and self.started.wait(10),"Expected a running worker")
            self.author.set()
            if self.mode=="late":
                self.wait_for_proof()
            return message(RULE)
        header = json.loads(ms[2]["content"])
        role = header["worker"]
        if role=="left" and not self.started.is_set():
            self.started.set()
            if self.mode=="revise":
                self.wait_for_proof()
                return message('{"action":"leave"}')
        require(role==("right" if self.mode=="revise" else "left")
                and header["revisions"]==int(self.mode=="revise"),"Wrong worker or policy")
        require(self.author.wait(25),"No simultaneous author request")
        self.steps += 1
        if self.steps==1:
            return message(json.dumps(dict(action="inspect",command=SHELL)))
        require(self.steps==2 and any("PATCH_RECORDED" in m["content"] for m in ms[3:]),
                "Missing local commit feedback")
        return message('{"action":"submit"}')


def control(folder, mode):
    from meter_control import endpoint
    root = folder.parent.parent
    policy = read(root/"storage/policy.json")
    image = (root/"volume/fixture.id").read_text().strip()
    require(image=="sha256:a72bdfad106c4994cdcc695ed65d9633b820af313dafaa47d378d12048398f71",
            "Wrong offline Git fixture")
    require(mode in ("revise","late") and folder.name==mode, "Expected a new fixture directory")
    folder.mkdir(mode=0o700)
    started = time.monotonic()
    path = folder/"ddb"
    record = dict(mode=mode, start=started, status="interrupted")
    def event(action,**fields):
        with (folder/"disks.jsonl").open("a") as out:
            print(json.dumps(dict(action=action,seconds=time.monotonic()-started,**fields)),file=out)
    try:
        frozen = read(folder.parent/"foreground.json")
        require(frozen["storage"]==policy and settings(assembly="foreground")==frozen["settings"],
                "Unexpected launch settings")
        task = fixture.sample(image)
        supply = fixture.Supply.create(folder/"supply",fixture.LIMITS.slots)
        responses = Responses(path,task.goal,mode)
        def grade(work,*,run):
            return fixture.verify_committed(task,work,fixture.inputs,run=partial(run,build=fixture.build))
        event("opening",image=image)
        with provision(folder,root/"volume/tools",policy["branch"],policy["plan"]["roles"],event) as scratch:
            agent = client("ddb",scratch,assembly="foreground")
            require(settings(agent)==frozen["settings"],"Changed assembly")
            event("ready")
            with endpoint(path,responses) as upstream:
                try:
                    result = once(path,task,agent,supply,fixture.LIMITS,upstream,grade,started=started)
                finally:
                    responses.stop.set()
            event("retired")
        event("closed")
        balance = read(path/"balance.json")
        require(result["status"]=="graded" and result["reward"]==1 and result["start"]==started
                and responses.steps==2 and balance["calls"]==(4 if mode=="revise" else 3)
                and result["patch"]==digest((path/"task/model.patch").read_bytes()),
                "Incorrect grade, charges or submitted patch")
        record.update(status="graded",reward=result["reward"],patch=result["patch"],
                      through_grade=result["wall"],submitted=result["submitted"],calls=balance["calls"])
    except BaseException as error:
        record.update(reason=type(error).__name__)
        raise
    finally:
        record.update(wall=time.monotonic()-started)
        write(folder/"terminal.json",record)
    print(json.dumps(record),flush=True)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("mode", choices=("revise","late"))
    args = parser.parse_args()
    control(args.folder.resolve(),args.mode)
