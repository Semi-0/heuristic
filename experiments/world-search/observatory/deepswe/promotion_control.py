"""Opt-in known-input transport controls. No model or solver, no retry path."""
import argparse
from functools import partial
import json
import os
from pathlib import Path
import sys
import time

import task_owner as owner
from check_grader import digest, pinned, require, write
from check_promotion import cursor, observations
from fork_control import source, PAIR
from meter import Limits
from pristine import Seed, admitted
from registered import remaining
from scratch import Scratch
from submission import verify
from supply import Supply
from task_adapter import Branches, Delivery, DDB, SETUP, exportable
from volumes import provision
from workspace_probe import grant
from workspaces import docker

LIMITS = Limits(tokens=32768,calls=1)
REFERENCE = "0cb437d8678f69447056fa9f2f7e0fc4d1a69068c721239930af53d86fe5fcc1"
# Hold an open file in the writable nested mount until physical removal.
BUSY = r'''
cd /app
exec 8>.git/held
printf 'open\n' >&8
echo "$$" >/tmp/writer
exec sleep 320
'''
WITNESS = r'''
cd /app
for n in {1..100}; do test -s /tmp/writer && break; sleep .02; done
pid=$(cat /tmp/writer)
kill -0 "$pid"
test /proc/"$pid"/fd/8 -ef .git/held
test "$(cat .git/held)" = open
'''
INSTALL = r'''
git apply --index --binary --whitespace=nowarn -
git -c core.hooksPath=/dev/null commit -qm fixture
test -z "$(git status --porcelain)"
'''
BUILD = r'''
test "$(ls /sys/class/net)" = lo
test -z "$(git status --porcelain)"
if git diff --quiet "$BASE" HEAD; then exit 31; fi
export GOPROXY=off GOTOOLCHAIN=local GOMAXPROCS=2
mkdir -p /workspace/space/out /workspace/space/build
export GOTMPDIR=/workspace/space/build
go build -p 2 -mod=readonly -o /workspace/space/out/ ./...
test -n "$(ls /workspace/space/out/)"
test -z "$(git status --porcelain)"
'''


class Probe:
    """Trusted fixture bound to the same worker process and owner as the DDB port."""
    name = "ddb"
    initialize = SETUP
    mounts = staticmethod(DDB.mounts)

    def __init__(self,mode,plan,scratch,reference=None):
        require(mode in ("loss","reference") and (reference is None)==(mode=="loss"),
                "Unexpected fixture")
        self.mode,self.plan,self.scratch,self.reference = mode,plan,scratch,reference

    def run(self,task,log,attempt,cid,retire):
        roles = self.plan["roles"]
        work = Branches(cid,task.base,roles,log.event,account=attempt.meter.supply,
                        deadline=attempt.deadline,check=attempt.check,scratch=Scratch(**self.scratch))
        if self.mode=="loss":
            # A deliberate process loss cannot execute local finally handlers.
            work.split(self.plan,self.initialize)
            writer = work.ids["late"]
            docker("exec","-d",writer,"/bin/bash","-euc",BUSY)
            work.run("late",WITNESS)
            log.event("late","holding",container=writer)
            os._exit(73)

        with work,cursor(log,roles,attempt.meter.address,guard=attempt.check) as policy:
            split = policy.sample(observations(roles))
            require(split==self.plan,"Unexpected fixture layout")
            work.split(split,self.initialize)
            work.launch("late",BUSY)
            docker("exec",work.ids["late"],"/bin/bash","-euc",WITNESS)
            log.event("late","holding",container=work.ids["late"])
            # No solver ever receives or observes reference bytes. The fixed
            # controller installs them in an ephemeral git repository only.
            patch = pinned(Path(self.reference),REFERENCE)
            work.run("right",INSTALL,patch)
            versions = {r:work.snapshot(r) for r in ("left","right")}
            require(versions["right"].patch==patch and not versions["left"].patch,"Fixture drift")
            for role,candidate in versions.items():
                log.event(role,"candidate",digest=candidate.digest,head=candidate.head)
            passed = None
            checks = {}
            while not policy.finished:
                attempt.check()
                plan = policy.sample(observations(roles,versions,work.jobs,passed))
                effect,role = plan["effect"],plan["id"]
                candidate = versions[role]
                if effect=="check":
                    require(role not in checks,"Repeated immutable check")
                    with grant(work,plan,candidate):
                        started = time.monotonic()
                        work.launch(role,"BASE="+task.base+"\n"+BUILD)
                        arrived,(code,out,err) = work.receive(min(240,remaining(attempt.deadline)))
                        require(arrived==role,"Background writer exited unexpectedly")
                        elapsed = time.monotonic()-started
                        if code not in (0,31):
                            (log.path/"build-error.log").write_bytes(err.head+err.tail)
                            raise ValueError("Build failed")
                        passed = code==0 and exportable(work,role,candidate)
                    checks[role] = passed
                    log.event(role,"screened",passed=passed,exit=code,digest=candidate.digest,
                              elapsed=elapsed,stdout=out.digest,stderr=err.digest)
                elif effect=="retain":
                    require(checks.get(role) is True,"Unverified retention")
                    docker("exec",work.ids["late"],"/bin/bash","-euc",WITNESS)
                    log.event("late","holding",container=work.ids["late"])
                    work.retain(plan,candidate)
                elif effect=="promote":
                    require(checks.get(role) is True and policy.finished,"Unverified publication")
                    work.publish(role,candidate)
                else:
                    raise ValueError("No deliverable fixture")
            require(work.published and work.published.digest==REFERENCE and
                    checks=={"left":False,"right":True},"Wrong delivery")
            return Delivery(REFERENCE,dict(stop="fixture",checks=checks))


def execute(root,dest,mode):
    task,layer = source(root)
    policy = owner.read(root/"storage/policy.json")
    base = root/"forks/base"
    selection = owner.read(base/"admission.json")["selected"]
    seed = admitted(selection,layer["image"],Seed.load(base))
    require(seed and Seed.measure(seed.path)==seed.digest,"No clean source")
    ref = root/"grading/results/01-reference/model.patch"
    if mode=="reference":
        require(len(pinned(ref,REFERENCE))==30046,"Wrong reference")
    dest.mkdir(mode=0o700)
    write(dest/"policy.json",policy)
    write(dest/"admission.json",selection)
    store = Supply.create(dest/"supply",LIMITS.slots)
    path = dest/"owner"
    start = time.monotonic()

    def event(action,**fields):
        with (dest/"disks.jsonl").open("a") as out:
            print(json.dumps(dict(action=action,seconds=time.monotonic()-start,**fields)),file=out)
    event("opening",mode=mode,task=task.identity(),solver=layer["image"])
    try:
        with provision(dest,root/"volume/tools",policy["branch"],policy["plan"]["roles"],
                       event,seed=seed) as layout:
            client = Probe(mode,policy["plan"],layout,str(ref) if mode=="reference" else None)
            event("ready")
            try:
                owner.once(path,task,client,store,LIMITS,1,partial(verify,root,root/"adapter/prompts",PAIR),
                           launch=partial(owner.spawn,program=__file__),layer=layer)
            except ValueError as exc:
                if mode!="loss" or str(exc)!="Solver exited abnormally":
                    raise
            terminal = owner.read(path/"terminal.json")
            require(owner.read(path/"balance.json")["calls"]==0,"Unexpected inference")
            if mode=="loss":
                require(terminal["status"]=="interrupted" and not (path/"task/grading").exists()
                        and not (path/"task/model.patch").exists(),"Unexpected collection after loss")
            else:
                require(terminal["status"]=="graded" and terminal["reward"]==1
                        and terminal["patch"]==REFERENCE,"Unexpected grade")
            event("finished",status=terminal["status"],wall=terminal["wall"])
        require(Seed.measure(seed.path)==seed.digest,"Changed source")
        event("closed")
    except BaseException as e:
        event("interrupted",error=type(e).__name__)
        raise
    print(mode,terminal["status"],round(terminal["wall"],3),round(time.monotonic()-start,3),flush=True)


if __name__=="__main__":
    os.umask(0o077)
    if len(sys.argv)==4 and sys.argv[2].isdecimal() and sys.argv[3].isdecimal():
        owner.child(Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),clients=dict(ddb=Probe))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("root",type=Path)
        parser.add_argument("dest",type=Path)
        parser.add_argument("mode",choices=("loss","reference"))
        args = parser.parse_args()
        execute(args.root.resolve(),args.dest.resolve(),args.mode)
