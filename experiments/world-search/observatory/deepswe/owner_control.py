"""Opt-in disposable lifetime checks. No benchmark tasks, providers or agent sessions."""
from functools import partial
import json
import os
from pathlib import Path
import signal
import sys

import task_owner as owner
from check_grader import START, command, digest, payload, require, write
from fixture import BASE, IMAGE, INIT, COLLECT
from meter import Limits
from submission import verify_committed
from supply import Supply
from task_adapter import Branches, DDB, Native, Delivery, SETUP
from task_input import Task
from workspaces import docker, limits

SHELL = """
set -eu
cd /app
echo "durable" >handoff.txt
git add handoff.txt
git commit -qm handoff
echo "uncommitted" >handoff.txt
"""
TEST = r"""#!/bin/bash
set -euo pipefail
cd /app
git apply --index /logs/artifacts/model.patch
test "$(cat handoff.txt)" = durable
test ! -e /bridge
test ! -e /opt/autolith/bin/autolith
mkdir -p /logs/verifier/reports
cd /logs/verifier
cat >reports/results.xml <<'EOF'
<testsuite><testcase classname="handoff" name="isolated"/><testcase classname="handoff" name="commit"/></testsuite>
EOF
cat >ctrf.json <<'EOF'
{"results":{"tests":[{"name":"[p2p] handoff.isolated","status":"passed"},{"name":"[f2p] handoff.commit","status":"passed"}],"summary":{"tests":2,"passed":2,"failed":0,"skipped":0,"pending":0,"other":0}}}
EOF
cat >reward.json <<'EOF'
{"reward":1,"partial":1.0,"p2p":1.0,"p2p_passed":1,"p2p_total":1,"f2p":1.0,"f2p_passed":1,"f2p_total":1}
EOF
"""


class Probe:
    initialize = INIT+"\n"+SETUP
    def __init__(self, mode):
        self.mode = mode

    @property
    def name(self):
        return "autolith" if self.mode=="mounted" else "ddb"

    def mounts(self,address):
        if self.mode=="mounted":
            return Native().mounts(address)
        return DDB.mounts(address)

    def run(self,task,log,attempt,cid,retire):
        if self.mode=="branch":
            # Kill this controller with a live background command inside an
            # independently registered worker. No graceful workspace unwind.
            work = Branches(cid,BASE,["busy"],log.event,account=attempt.meter.supply,
                            deadline=attempt.deadline,check=attempt.check)
            work.split(dict(primary=6,roles=["busy"],units=2),self.initialize)
            peer = work.ids["busy"]
            docker("exec","-d",peer,"/bin/bash","-ec","echo $$ >/tmp/pid; exec sleep 45")
            docker("exec",peer,"/bin/bash","-ec",
                   'for n in {1..100}; do test -s /tmp/pid && break; sleep .01; done; kill -0 "$(cat /tmp/pid)"')
            write(log.path/"probe.json",dict(cid=cid,worker=peer,limits=limits(peer,2),busy=True))
            os._exit(73)
        require(self.mode in ("mounted","release"),"Unknown lifetime check")
        if self.mode=="mounted":
            docker("exec",cid,"/bin/bash","-ec",
                   "test -S /bridge/model && test -r /home/agent/.local/share/autolith/release-images")
        docker("exec",cid,"/bin/bash","-ec",SHELL)
        patch = docker("exec",cid,"/bin/bash","-ec",f"cd /app; git diff --binary {BASE} HEAD")
        write(log.path/"probe.json",dict(cid=cid,patch=digest(patch)))
        if self.mode=="mounted":
            os.kill(os.getpid(),signal.SIGKILL)
        return Delivery(digest(patch),dict(stop="test"))


def inputs():
    config = dict(grade=dict(format="junit",reports=["/logs/verifier/reports/results.xml"]),
                  p2p_node_ids=["handoff.isolated"],f2p_node_ids=["handoff.commit"])
    return {"config.json":json.dumps(config).encode(),"test.sh":TEST.encode(),
            "test.patch":b"","grader.py":b"# This synthetic check is self-contained in test.sh.\n"}


def build(*args):
    # The disposable base has no repository. Initialize only the verifier's
    # empty repo before running the standard offline collection checks.
    cmd = command(*args)
    cmd[cmd.index("-c")+1] = INIT+"\n"+cmd[cmd.index("-c")+1]
    require(START in cmd[cmd.index("-c")+1],"Unexpected verifier")
    return cmd


def exercise(root):
    payload(inputs(),b"")  # Check the full verifier envelope before opening any workspace.
    root.mkdir(mode=0o700)
    image = docker("image","inspect","--format","{{.Id}}",IMAGE).decode().strip()
    task = Task(0,"owner-loss-control",image,BASE,"Check physical retirement.",COLLECT,45,10)
    store = Supply.create(root/"supply",4)

    def grade(path,*,run):
        return verify_committed(task,path,inputs,run=partial(run,build=build))

    for mode in ("branch","mounted","release"):
        path = root/mode
        try:
            owner.once(path,task,Probe(mode),store,Limits(tokens=32768,calls=1),
                       1,grade,launch=partial(owner.spawn,program=__file__))
        except ValueError as exc:
            if str(exc)!="Solver exited abnormally" or mode=="release":
                raise
        terminal = owner.read(path/"terminal.json")
        expected = 73 if mode=="branch" else -signal.SIGKILL if mode=="mounted" else 0
        events = [json.loads(row) for row in (path/"lifecycle.jsonl").read_text().splitlines()]
        require([r["code"] for r in events if r["kind"]=="exit"]==[expected]
                and owner.read(path/"balance.json")["calls"]==0 and (path/"task/probe.json").exists(),
                "Wrong interruption or inference")
        if mode=="release":
            require(terminal["status"]=="graded" and terminal["reward"]==1,"Missing control grade")
        else:
            require(terminal["status"]=="interrupted" and not (path/"task/model.patch").exists()
                    and not (path/"task/grading").exists(),"Unapproved handoff")
        print(mode,terminal["status"],round(terminal["wall"],3),flush=True)


if __name__=="__main__":
    os.umask(0o077)
    if len(sys.argv)==4:
        owner.child(Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),clients=dict(ddb=Probe,autolith=Probe))
    elif len(sys.argv)==2:
        exercise(Path(sys.argv[1]).resolve())
    else:
        raise SystemExit("Supply one new private directory")
