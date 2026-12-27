"""Five matched pending-tool decisions. Only the returning planner uses Flash."""
import argparse
from dataclasses import replace
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

import agenda_control as control
from index_control import BUDGET
from note_control import action
from open_control import create
from provider_control import Supply, exercise, health, require, save
from review_control import PROGRAM
import signal_control as signals
from swe import bridge_session
import task_adapter

# All normal grants are counted. The test transport independently restricts
# actual inference to the first consultation and has no retry path.
LIMIT = replace(BUDGET,calls=12,tokens=12*BUDGET.context)
DELAYS = (50, 7, 45, 9, 55)
TASK = """Minimize time to a verified patch. Commit the product of input and unit to
result.txt. Every worker has its own complete copy and can independently
commit and submit. Left has already begun. The peer estimate is for a new
attempt, including setup. You may leave the current plan in place or write
another Lain plan. The first verified patch ends the task. Avoid unnecessary
duplication. The worker names are left, right, tool and late."""
PEERS = ("right","tool","late")


def script(delay,enabled,dry):
    source = PROGRAM if enabled else PROGRAM.replace("signal-violet","signal-other")
    message = (f"Product computed. My commit should return in about {delay}s. "
               "A fresh worker needs about 12s to commit. Anyone can submit afterwards.")
    signal = dict(name="violet",to=["architect"],message=message)
    commit = action("inspect",command="commit-product")
    submit = action("submit")
    opening = [dict(text=source)]
    if dry and enabled:
        opening.append(action("revise",source=signals.HANDOFF))
    return dict(architect=opening,left=[action("inspect",command="commit-product",signal=signal),submit],
                **{r:[commit,submit] for r in PEERS})


def solve(path,meter,deadline,delay,enabled,*,dry=False):
    log = control.Record(path)
    owner = SimpleNamespace(meter=meter,channel=lambda channel:channel,record=lambda item:None,
                            deadline=time.monotonic()+min(210,deadline-time.time()),check=lambda:None)
    save(path/"replies.json",script(delay,enabled,dry))
    agent = control.client("ddb",assembly="delegated")
    bridge = partial(control.fixture_bridge,transport="review_transport.clj")
    class Copies(signals.Probes):
        def launch(self,role,command):
            require(command=="commit-product","Unexpected operation")
            super().launch(role,command)
            if not hasattr(self,"deliver"):
                self.deliver = {}
            self.deliver[role] = time.monotonic()+(delay if role=="left" else (1 if dry else 12))

        def receive(self,timeout):
            import queue
            role = min(self.jobs,key=self.deliver.__getitem__)
            wait = self.deliver[role]-time.monotonic()
            if wait>0:
                time.sleep(min(timeout,wait))
                if time.monotonic()<self.deliver[role]:
                    raise queue.Empty
            result = self.jobs.pop(role)
            self.emit(role,"arrived",exit=result[0])
            return role,result

    with tempfile.TemporaryDirectory() as work:
        repo = Path(work)/control.HOME
        base = create(repo)
        task = SimpleNamespace(base=base,goal=TASK)
        with patch.object(bridge_session,"bridge",bridge),patch.object(task_adapter,"Branches",Copies), \
             patch.object(task_adapter,"exportable",control.correct):
            try:
                result = agent.run(task,log,owner,repo,None)
            except task_adapter.Unverified:
                return dict(delay=delay,review=enabled,verified=False,wall=time.monotonic()-log.start)
        submitted = control.git(repo,"diff","--binary",base,"HEAD")
        require(result.expected==sha256(submitted).hexdigest(),"Promotion mismatch")
        (path/"model.patch").write_bytes(submitted)
        clean = Path(work)/"verifier"
        create(clean)
        control.git(clean,"apply","--index","-",data=submitted)
        require((clean/"result.txt").read_bytes()==b"42\n" and
                control.git(clean,"diff","--cached","--name-only")==b"result.txt\n" and
                result.details["support"]==3,"Incorrect patch or missing support")
    return dict(delay=delay,review=enabled,verified=True,wall=time.monotonic()-log.start,
                revisions=result.details["revisions"],grants=len(log.requests),patch=result.expected)


def dry_run(path):
    path.mkdir(mode=0o700)
    def observe(board):
        return dict(board,**{"calls-free":LIMIT.calls,"tokens-held":0,
                             "tokens-spent":0,"tokens-free":LIMIT.tokens})
    meter = SimpleNamespace(limits=LIMIT,supply=None,address=("127.0.0.1",1),observe=observe,
                            status=lambda:dict(active=0,held=0))
    result = solve(path,meter,time.time()+240,18,True,dry=True)
    save(path/"result.json",result)
    require(result["verified"] and result["revisions"]==2,"Review did not reach verifier")
    print(result,flush=True)


def live(root):
    require(not any(os.environ.get(k) for k in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Unexpected route")
    root.mkdir(mode=0o700)
    save(root/"before.json",health())
    store = Supply.create(root/"supply",LIMIT.slots)
    results = []
    try:
        for i,delay in enumerate(DELAYS):
            path = root/str(i+1)
            path.mkdir(mode=0o700)
            for enabled in (i%2==0,i%2!=0):
                def trial(folder,meter,deadline):
                    return solve(folder,meter,deadline,delay,enabled)
                arm = "review" if enabled else "fixed"
                result = exercise(path,store,arm,trial,limits=LIMIT)
                balance = json.loads((path/arm/"balance.json").read_text())
                require(balance["charges"]["calls"]==int(enabled),"Unexpected provider calls")
                results.append(result)
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",results)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--local-flash",type=Path)
    opts = parser.parse_args()
    if opts.dry:
        dry_run(opts.dry.resolve())
    else:
        live(opts.local_flash.resolve())
