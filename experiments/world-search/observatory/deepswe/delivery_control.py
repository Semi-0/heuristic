"""One uninterrupted, offline binary handoff per real client. No benchmark or inference."""
from functools import partial
import json
import os
from pathlib import Path
import sys

import task_owner as owner
from adapter_control import LIMITS, Simulated, portfolio
from check_grader import digest, payload, require, write
from fixture import BASE, COLLECT, IMAGE, INIT, PROMPT
from owner_control import build
from submission import verify_committed
from supply import Supply
from task_adapter import DDB, Native, SETUP
from task_input import Task
from workspaces import docker


# Only the synthetic base needs Git initialization. Keep the fixture out of
# client arguments, which are serialized once and used to construct the child.
class BinaryPortfolio(DDB):
    initialize = INIT+"\n"+SETUP


class BinaryNative(Native):
    initialize = INIT+"\n"+SETUP


CLIENTS = {"ddb":BinaryPortfolio, "autolith":BinaryNative}


def clients():
    return BinaryPortfolio(**vars(portfolio(log_bytes=1048576))), BinaryNative()


def sample(iid):
    return Task(0,"binary-fixture",iid,BASE,PROMPT,COLLECT,160,30)


# Both reports are computed from the applied bytes and the verifier environment.
# The same scorer runs on temporary directories in the negative unit controls.
SCORER = r'''
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

root, out = map(Path,sys.argv[1:])
target = root/"app/result.bin"
cases = {"p2p":("isolated",not any((root/name).exists() for name in
                                  ("bridge","opt/autolith/bin/autolith","relay.py"))),
         "f2p":("bytes",target.is_file() and not target.is_symlink() and
                        target.read_bytes()==bytes([0,42,255]))}
suite = ET.Element("testsuite")
rows, reward = [], {}
for kind,(name,ok) in cases.items():
    case = ET.SubElement(suite,"testcase",classname="binary",name=name)
    if not ok:
        ET.SubElement(case,"failure")
    rows.append(dict(name=f"[{kind}] binary.{name}",status="passed" if ok else "failed"))
    reward.update({kind:float(ok),kind+"_total":1,kind+"_passed":int(ok)})
passed = sum(ok for name,ok in cases.values())
reward.update(reward=int(passed==2),partial=passed/2)
summary = dict(tests=2,passed=passed,failed=2-passed,skipped=0,pending=0,other=0)
(out/"reports").mkdir()
ET.ElementTree(suite).write(out/"reports/results.xml")
(out/"ctrf.json").write_text(json.dumps(dict(results=dict(tests=rows,summary=summary))))
(out/"reward.json").write_text(json.dumps(reward))
'''


def inputs():
    config = dict(base_commit=BASE,grade=dict(format="junit",reports=["/logs/verifier/reports/results.xml"]),
                  p2p_node_ids=["binary.isolated"],f2p_node_ids=["binary.bytes"])
    script = b"""#!/bin/bash
set -euo pipefail
cd /app
test ! -e result.bin
if test -s /logs/artifacts/model.patch; then
    git apply --index --binary /logs/artifacts/model.patch
fi
python -I /tests/grader.py / /logs/verifier
"""
    return {"config.json":json.dumps(config).encode(),"test.sh":script,
            "test.patch":b"","grader.py":SCORER.encode()}


def exercise(root):
    # Import the native transport only in the launcher. Its upstream project
    # registers a top-level controls module that clashes with the local audit.
    from meter_control import endpoint
    root.mkdir(mode=0o700)
    payload(inputs(),b"")
    image = docker("image","inspect","--format","{{.Id}}",IMAGE).decode().strip()
    task = sample(image)
    store = Supply.create(root/"supply",LIMITS.slots)
    def grade(path,*,run):
        return verify_committed(task,path,inputs,run=partial(run,build=build))

    patches = []
    for client in clients():
        path = root/client.name
        script = Simulated(task)
        with endpoint(path,script) as upstream:
            result = owner.once(path,task,client,store,LIMITS,upstream,grade,
                                launch=partial(owner.spawn,program=__file__))
        work = path/"task"
        # Preserve the earlier adapter audit format, derived from the verifier
        # wire and grade. The full audit also rebuilds both from raw inputs.
        vid,received,_ = (work/"grading/verify.bin").read_bytes().split(b"\n",2)
        patch = (work/"model.patch").read_bytes()
        require(result["status"]=="graded" and result["reward"]==1 and result["verifier"]==vid.decode()
                and result["patch"]==received.decode()==digest(patch)
                and owner.read(path/"balance.json")["calls"]==script.calls==
                (3 if client.name=="ddb" else 2),"Missing grade or mismatched handoff")
        write(work/"control.json",dict(verifier=vid.decode(),received=received.decode(),score=result["reward"]))
        patches.append(patch)
        print(client.name,result["status"],script.calls,round(result["wall"],3),flush=True)
    require(patches[0]==patches[1],"Different committed bytes")
    write(root/"terminal.json",dict(scripted=True,patch=digest(patches[0]),clients=list(CLIENTS)))


if __name__=="__main__":
    os.umask(0o077)
    if len(sys.argv)==4:
        owner.child(Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),clients=CLIENTS)
    elif len(sys.argv)==2:
        exercise(Path(sys.argv[1]).resolve())
    else:
        raise SystemExit("Supply one new private directory")
