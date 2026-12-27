"""Fixed offline tool checks. No agents, assignment text, requests, grades or retries."""
import argparse
from functools import partial
import json
import os
from pathlib import Path
import socket
import tempfile
import time

from tool_sources import inputs, folder, read, require, write
from task_adapter import Branches, Journal, Native, SETUP, docker, sandbox
from check_grader import digest
from pristine import Seed, admitted
from probe import PROBES
from scratch import Scratch
from supply import Supply
from volume_image import solver_image
from tool_facts import NAMES
from volumes import provision
from workspace_probe import grant
from workspaces import HOME, limits, retire_owned

VISIBLE = r'''
test /app -ef .
test "$(ls /sys/class/net)" = lo
test "$(id -u)" != 0
test ! -e /solution
test ! -e /tests
test "$(git rev-parse HEAD)" = "$BASE"
test -z "$(git status --porcelain)"
python3 -I -S - <<'PY'
import json,shutil
tools = "__NAMES__".split()
print(json.dumps({t:shutil.which(t) for t in tools},sort_keys=True))
PY
'''.replace("__NAMES__", NAMES)
ENV = r'''
export COREPACK_ENABLE_NETWORK=0 PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_INDEX=1
export CARGO_NET_OFFLINE=true RUSTUP_NO_UPDATE_CHECK=1
export GOTOOLCHAIN=local GOTMPDIR=/workspace/space/build
mkdir -p "$GOTMPDIR"
'''
END = r'''
test "$(git rev-parse HEAD)" = "$BASE"
test -z "$(git status --porcelain)"
echo toolchain-ok
'''


def script(subject, *, project_go=False):
    family = subject.name.split("-")[0]
    require(not project_go or family=="ytt","Unexpected compiler control")
    # Distinguish the base compiler from a toolchain already cached by
    # the pinned repository. The Go proxy and container network stay off.
    env = ENV.replace("GOTOOLCHAIN=local ","") if project_go else ENV
    return "BASE="+subject.base+"\n"+VISIBLE+env+PROBES[family]+"\n"+END


def checker(root):
    # Reuse the proposal tested in the isolated Lain worker. No live solver.
    events = (root.parent/"promotion/policy/events.jsonl").read_text().splitlines()
    plans = [row["decision"]["plan"] for row in map(json.loads,events) if row["kind"]=="proposal"]
    require(plans[0]==read(root.parent/"storage/policy.json")["plan"] and
            plans[2]==dict(effect="check",id="left",primary=1,units=4),"Changed witness")
    return plans[2]


def exercise(path,subject,layer,store,profile,plan,check,*,project_go=False):
    from acp_control import Autolith
    arm = path.name
    native = arm=="native"
    layout = Scratch(**profile)
    log = Journal(path)
    deadline = log.start+420
    image = solver_image(subject,layer)
    target = type(subject)(**dict(vars(subject),image=image))
    command = script(subject,project_go=project_go)

    def test(cid,role,units):
        budget = limits(cid,units)
        log.event(role,"build",container=cid,limits=budget,script=digest(command.encode()))
        # Deliver the same bytes via the same non-login shell. Preserve errors
        # as data so a missing tool on one side cannot suppress the other side.
        start = time.monotonic()
        raw = docker("exec","-w","/app",cid,"/bin/bash","-c",
                     'bash -euo pipefail -c "$1" 2>&1\nprintf "\\nexit=%s\\n" "$?"',
                     "probe",command,timeout=min(305,deadline-time.monotonic()))
        elapsed = time.monotonic()-start
        (path/"output.log").write_bytes(raw)
        output,sep,status = raw.rpartition(b"\nexit=")
        require(sep and status.strip().isdigit() and limits(cid,units)==budget,"Missing tool receipt")
        tools = json.loads(output.splitlines()[0])
        ok = int(status)==0 and output.endswith(b"toolchain-ok\n")
        log.event(role,"observed",passed=ok,exit=int(status),elapsed=elapsed,output=digest(raw))
        return dict(passed=ok,exit=int(status),elapsed=elapsed,tools=tools,
                    output=digest(raw),container=cid,units=units)

    with tempfile.TemporaryDirectory() as tmp,socket.socket(socket.AF_UNIX) as sock:
        address = str(Path(tmp)/"model")
        sock.bind(address)  # No listener or gateway.
        mounts = Native().mounts(address) if native else []
        with sandbox(target,mounts,deadline,log,store=store,scratch=layout) as (cid,_):
            if native:
                docker("exec",cid,"/bin/bash","-ec",Autolith.setup_script()+
                       "\ntest -S /bridge/model && test -r /home/agent/.local/share/autolith/release-images"
                       " && test -x /opt/autolith/bin/autolith")
                return test(cid,HOME,8)
            token = None
            try:
                with store.owner() as account,Branches(cid,subject.base,plan["roles"],log.event,
                        account=account,deadline=deadline,scratch=layout) as work:
                    token = account.token
                    work.split(plan,SETUP)
                    role = check["id"]
                    candidate = work.snapshot(role)
                    require(candidate.head==subject.base and not candidate.patch,"Changed start")
                    with grant(work,check,candidate):
                        return test(work.ids[role],role,check["units"])
            finally:
                if token:
                    allowed = [layout.volume(r).source for r in plan["roles"]]
                    count = store.recover(token,partial(retire_owned,volumes=allowed))
                    require(count==len(plan["roles"]),"Missing branch release")


def control(root,*,project_go=False):
    dest = root/("project-go" if project_go else "matrix")
    dest.mkdir(mode=0o700)
    choices = read(root/"choices.json")
    policy = read(root.parent/"storage/policy.json")
    check = checker(root)
    require(len(choices)==9,"Missing admissions")
    store = Supply.create(dest/"supply",4)
    start = time.monotonic()
    report = {}
    for i,subject,layer in inputs(root.parent):
        if project_go and not subject.name.startswith("ytt-"):
            continue
        seed = admitted(choices[i-1],layer["image"],Seed.load(folder(root,i)))
        require(seed,"No admitted baseline")
        for arm in ("branch","native"):
            path = dest/str(i)/arm
            path.mkdir(mode=0o700,parents=True)
            opened = time.monotonic()
            def event(action,**fields):
                with (path/"disks.jsonl").open("a") as out:
                    print(json.dumps(dict(action=action,seconds=time.monotonic()-opened,**fields)),file=out)
            roles = policy["plan"]["roles"] if arm=="branch" else []
            event("opening",image=layer["image"],base=subject.base,tasks=layer["tasks"])
            try:
                with provision(path,root.parent/"volume/tools",policy[arm],roles,event,seed=seed) as config:
                    event("ready")
                    result = exercise(path,subject,layer,store,config,policy["plan"],check,
                                      project_go=project_go)
                    event("retired")
                event("closed")
            except BaseException as e:
                event("interrupted",error=type(e).__name__)
                if getattr(e,"stderr",None):
                    (path/"error.log").write_bytes(e.stderr[:4096])
                raise
            result.update(wall=time.monotonic()-opened)
            write(path/"result.json",result)
            report[f"{i}/{arm}"] = result["passed"]
            print(i,subject.name,arm,result["exit"],round(result["elapsed"],3),
                  round(result["wall"],3),flush=True)
        require(Seed.measure(seed.path)==seed.digest,"Changed source")
    write(dest/"terminal.json",dict(outcomes=report,seconds=time.monotonic()-start))
    print(sum(report.values()),"of",len(report),"passed",flush=True)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--project-go",action="store_true",help="Separate ytt cached compiler check only")
    args = parser.parse_args()
    control(args.directory.resolve(),project_go=args.project_go)
