"""Opt-in synthetic binary fixture. No benchmark inputs or real completions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import tempfile
import time

from task_adapter import LEGACY_DIALOGUE, Native, SETUP, Task, docker, require, submit, write
from task_adapter import portfolio as bind_portfolio
from capture import exact
from fixture import BASE, COLLECT, IMAGE, INIT, PROMPT, SHELL, VERIFY
from handoff import reconcile
from meter import Limits
from supervision import ClientMeter, Supervisor, channel
from supply import Supply
from workspaces import args, retire_owned

RULE = """(define choose (portfolio:front 1))
(define accepted (choose strategy:observations))
(define wake-on (data:vector))
(define on-wake (portfolio:repeat choose))"""
LIMITS = Limits(tokens=131072,calls=4)


def portfolio(**kwargs):
    return bind_portfolio(assembly=LEGACY_DIALOGUE, **kwargs)


class Simulated:
    def __init__(self,task):
        self.task = task
        self.calls = 0

    def __call__(self,body):
        from meter_control import message
        self.calls += 1
        ms = body["messages"]
        if body.get("tools"):
            require(ms[1]["content"][0]["text"]==self.task.goal,"Wrong native goal")
            if self.calls==1:
                return message(tools=[("t_5_shell__run",dict(command=SHELL))])
            require(self.calls==2 and any(m["role"]=="tool" and "PATCH_RECORDED" in m["content"]
                                          for m in ms), "No native observation")
            return message("Committed the requested change.")
        require(ms[1]["content"]==self.task.goal, "Wrong agent goal")
        if "replaces the active policy" in ms[0]["content"]:
            require(self.calls==1,"Scripted allocation was rejected")
            require("portfolio:front" in ms[0]["content"],"Missing allocation interface")
            return message(RULE)
        if self.calls==2:
            return message(json.dumps(dict(action="inspect",command=SHELL)))
        require(self.calls==3 and "PATCH_RECORDED" in ms[-1]["content"],"No worker observation")
        return message(json.dumps(dict(action="submit")))


def independent(task, path, submission):
    # A separate, mount-free instance of the same offline base. The stock
    # fixture initializes a clean repository and applies only the binary diff.
    script = """set -euo pipefail
mkdir -p /logs/artifacts /logs/verifier
cat >/logs/artifacts/model.patch
""" + VERIFY + """
cat /logs/verifier/container /logs/verifier/received.sha256 /logs/verifier/reward.json
"""
    raw = exact(["docker","run","--rm","-i","--network=none","--pull=never",*args(8),
                 "--cap-drop=ALL","--security-opt=no-new-privileges","--entrypoint=/bin/bash",
                 task.image,"-c",script],data=(path/"model.patch").read_bytes(),timeout=60)
    cid, received, reward = raw.decode().strip().splitlines()[-3:]
    require(cid!=submission.producer[:12] and len(cid)==12 and json.loads(reward)=={"reward":1},
            "Synthetic grade or separation failed")
    digest = reconcile(dict(patch=submission.patch),path/"model.patch",received.split()[0])
    write(path/"control.json",dict(verifier=cid,received=digest,score=1))


def exercise(path,task,agent,store):
    from meter_control import endpoint
    path.mkdir(mode=0o700)
    agent.initialize = INIT+"\n"+SETUP
    script = Simulated(task)
    mode = "unix" if agent.name=="autolith" else "http"
    start = time.monotonic()
    deadline = start+task.seconds
    with endpoint(path,script) as upstream, ThreadPoolExecutor(max_workers=1) as pool:
        owner,remote = channel()
        service = Supervisor(store,path/"meter.jsonl",LIMITS,mode,upstream,deadline)
        job = pool.submit(service.serve,owner)
        try:
            with store.owner() as account, ClientMeter.connect(remote.detach(),account) as meter:
                receipt = submit(task,path/"task",agent,meter,deadline)
        finally:
            remote.close()
            balance = job.result()
            write(path/"balance.json",balance)
            if service.token:
                store.recover(service.token,retire_owned)
    require(balance["closed"] and balance["calls"]==script.calls==(2 if mode=="unix" else 3)
            and not any(balance[k] for k in ("active","held","unresolved","preparing"))
            and store.charges(service.token)==dict(calls=script.calls,used=balance["used"],busy=0,held=0),
            "Wrong settlement")
    independent(task,path/"task",receipt)
    print(agent.name,script.calls,receipt.patch,round(time.monotonic()-start,3),flush=True)
    return receipt.patch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--native-only",action="store_true")
    opt = parser.parse_args()
    os.umask(0o077)
    root = Path(tempfile.mkdtemp(prefix="synthetic-",dir=opt.out.resolve(strict=True)))
    print(root,flush=True)
    iid = docker("image","inspect","--format","{{.Id}}",IMAGE).decode().strip()
    task = Task(0,"binary-fixture",iid,BASE,PROMPT,COLLECT,160,30)
    store = Supply.create(root/"supply",LIMITS.slots)
    if opt.native_only:
        native = exercise(root/"native",task,Native(),store)
        write(root/"terminal.json",dict(client="autolith",grade=1,patch=native,scripted=True))
        return
    ddb = exercise(root/"ddb",task,portfolio(log_bytes=1048576),store)
    native = exercise(root/"native",task,Native(),store)
    require(ddb==native,"Different committed patches")
    write(root/"terminal.json",dict(grade=[1,1],patch=ddb,scripted=True))


if __name__=="__main__":
    main()
