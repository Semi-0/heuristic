"""Fixed tool commands and scripted model replies in disposable, offline Docker workspaces.

Use the installed portfolio's split, shell, receipt, retention and publication
unchanged. Only the fixture sets up the inputs, measures live processes and
checks the expected product. No task dataset, evaluator or inference service.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import time
from types import SimpleNamespace
from unittest.mock import patch

from agenda_control import Limits, Record, bridge_session, client, offline, task_adapter
from arm64 import IMAGE
from fixture import BASE, INIT
from pilot import settings
from workspaces import HOME, docker, require

TEAM = ("left", "right", "tool", "late")
STARTS = {"one": ("late",), "four": TEAM}
GOAL = "Read /tmp/value and /tmp/unit and commit their product to result.txt in /app."
INITIALIZE = INIT + "\nprintf '6\\n' > /tmp/value\nprintf '7\\n' > /tmp/unit\n"
STAMP = """python -I -c 'import time; print(time.monotonic_ns())'"""
ENTER = STAMP + " >/tmp/entered\n"
# Both arms impose the same 750 ms observation window on the fast operation.
FAST = ENTER + r"""
sleep 0.75
test ! -e decoy
n=$(( $(cat /tmp/value) * $(cat /tmp/unit) ))
printf '%s\n' "$n" > result.txt
git add result.txt
git commit -qm product
printf 'committed=%s' "$n"
""" + STAMP + " >/tmp/finished\n"
SLOW = ENTER + r"""
printf 'independent\n' > decoy
git add decoy
git commit -qm independent
echo $$ >/tmp/pid
exec sleep 120
"""
CHECK = r"""
cd /app
cat /tmp/entered
if test -f /tmp/finished; then
    cat /tmp/finished
    test ! -e decoy
    git show HEAD:result.txt
else
    pid=$(cat /tmp/pid)
    test "$pid" -gt 1
    test ! -e result.txt
    git show HEAD:decoy
    cat /proc/"$pid"/comm
    tr '\0' ' ' </proc/"$pid"/cmdline
fi
"""


def script(case):
    commands = {role:(FAST if role=="late" else SLOW) for role in STARTS[case]}
    return dict(architect=[dict(text=json.dumps(dict(action="start",workers=commands)))],
                late=[dict(text=json.dumps(dict(action="submit")))])


def probe(work,role,candidate):
    if not task_adapter_check(work,role,candidate):
        return False
    return work.run(role,"git show HEAD:result.txt")==b"42\n"


task_adapter_check = task_adapter.exportable


class Witness(Record):
    """Sample only after the accepted check, before returning its receipt."""
    def __init__(self,path,case):
        super().__init__(path)
        self.names = STARTS[case]
        self.ids = {}

    def event(self,role,kind,**fields):
        uid = super().event(role,kind,**fields)
        if kind=="opened":
            self.ids.update(fields["containers"])
        if kind=="checked" and fields["passed"]:
            start = time.monotonic_ns()
            samples = {}
            for name in self.names:
                raw = docker("exec",self.ids[name],"/bin/bash","-euo","pipefail","-c",CHECK)
                samples[name] = raw.decode().strip().splitlines()
            finish = time.monotonic_ns()
            super().event(HOME,"process-sample",start=start,end=finish,samples=samples,check=uid)
        return uid


def run(folder,case):
    folder.mkdir(mode=0o700)
    log = Witness(folder,case)
    agent = client("ddb")
    agent.initialize = INITIALIZE
    image = docker("image","inspect","--format","{{.Id}}",IMAGE).decode().strip()
    require(image=="sha256:12b4433edbd403cd190cecb6c2fd19c8615b9a103df5f4efceb0fdbfa50eb489",
            "Wrong offline image")
    task = SimpleNamespace(base=BASE,goal=GOAL,image=image,collect_seconds=15)
    bound = Limits(calls=24,slots=4,tokens=24*131072)
    def observe(board):
        return dict(board,**{"calls-free":bound.calls-len(log.requests),
                    "tokens-held":0,"tokens-spent":0,"tokens-free":bound.tokens})
    meter = SimpleNamespace(limits=bound,supply=None,address=("127.0.0.1",1),observe=observe,
                            status=lambda:dict(active=0,held=0))
    owner = SimpleNamespace(meter=meter,channel=lambda channel:channel,record=lambda item:None,
                            deadline=log.start+150,check=lambda:None)
    (folder/"replies.json").write_text(json.dumps(script(case),indent=2))
    (folder/"settings.json").write_text(json.dumps(settings(agent),indent=2))
    with task_adapter.sandbox(task,[],owner.deadline,log,initialize=INITIALIZE) as (cid,retire):
        with patch.object(bridge_session,"bridge",offline),patch.object(task_adapter,"exportable",probe):
            result = agent.run(task,log,owner,cid,retire)
        patch_bytes = docker("exec",cid,"git","-C","/app","diff","--binary",BASE,"HEAD")
        require(sha256(patch_bytes).hexdigest()==result.expected and
                docker("exec",cid,"git","-C","/app","show","HEAD:result.txt")==b"42\n",
                "Lost committed product")
        (folder/"model.patch").write_bytes(patch_bytes)
    wall = time.monotonic()-log.start
    require(len(log.ids)==5 and len(set(log.ids.values()))==5,"Incomplete workspace list")
    for role,container in log.ids.items():
        require(not docker("ps","-aq","--no-trunc","--filter","id="+container).strip() and
                not (Path("/sys/fs/cgroup/system.slice")/f"docker-{container}.scope").exists(),
                "Outstanding resource")
        log.event(role,"absence",container=container)
    record = dict(case=case,wall=wall,patch=result.expected,image=image,details=result.details,
                  calls=len(log.requests),origin=log.start,elapsed=time.monotonic()-log.start)
    (folder/"result.json").write_text(json.dumps(record,indent=2))
    print(record,flush=True)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("case",choices=STARTS)
    args = parser.parse_args()
    run(args.folder.resolve(),args.case)
