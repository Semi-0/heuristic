"""Fixed setup and clean-base control. No solver, candidate search or model calls."""
import argparse
from dataclasses import replace
from functools import partial
import json
import os
from pathlib import Path
import time

from task_adapter import Branches, Journal, SETUP, docker, sandbox, require, write
from task_input import materialize
from task_owner import read, verifier
from submission import collect, verify
from volume_image import solver_image
from scratch import Scratch
from supply import Supply
from workspaces import retire_owned
from volumes import provision

PAIR = 1
CHECK = r'''
test "$(ls /sys/class/net)" = lo
test -d "$GOPATH/pkg/mod"
test ! -e .git/private-probe
test ! -e /tests
test ! -e /solution
export GOPROXY=off GOTOOLCHAIN=local GOMAXPROCS=1
go list -mod=readonly -deps -test ./... | LC_ALL=C sort | sha256sum
'''
READ = r'''
cat .git/private-probe
unlink .git/private-probe
test -z "$(git status --porcelain)"
'''


def source(root):
    task = materialize(root,root/"adapter/prompts",PAIR)
    catalog = read(root/"volume/assignments.json")
    layer = read(root/"volume"/catalog[task.name]["receipt"])
    return task,layer


def measure(root,path,policy,arm,*,seed=None):
    task,layer = source(root)
    plan = policy["plan"]
    roles = plan["roles"] if arm=="branch" else []
    store = Supply.create(path/"supply",4)
    start = time.monotonic()
    def event(action,**fields):
        with (path/"lifetime.jsonl").open("a") as out:
            print(json.dumps(dict(action=action,seconds=time.monotonic()-start,**fields)),file=out)
    folder = path/"collector"
    folder.mkdir(mode=0o700)
    log = Journal(folder)
    deadline = start+360
    event("opening",arm=arm,task=task.identity(),solver=layer["image"])
    tool = replace(task,image=solver_image(task,layer))
    options = dict(seed=seed) if seed is not None else {}
    try:
        with provision(path,root/"volume/tools",policy[arm],roles,event,**options) as config:
            layout = Scratch(**config)
            event("provisioned")
            with sandbox(tool,[],deadline,log,store=store,scratch=layout) as (cid,_):
                event("collector",cid=cid)
                token = None
                try:
                    with store.owner() as account,Branches(cid,task.base,roles,log.event,
                            account=account,deadline=deadline,scratch=layout) as work:
                        token = account.token
                        if roles:
                            work.split(plan,SETUP)
                        event("ready",roles=list(work.ids))
                        # Put a distinct sentinel at one path on every disk simultaneously.
                        fingerprints = {}
                        for role in work.ids:
                            fingerprints[role] = work.run(role,CHECK).split()[0].decode()
                            work.run(role,"cat >.git/private-probe",role.encode())
                        for role in work.ids:
                            require(work.run(role,READ).decode()==role,"Cross-workspace contamination")
                        require(len(set(fingerprints.values()))==1,"Dependency tree differs")
                        event("isolated",fingerprints=fingerprints)
                        # A normal publish releases branches and restores the
                        # collector. Exercise the clean-base case without publishing.
                        for role in roles:
                            work.release(role)
                        if roles:
                            work.resize("collector",8)
                finally:
                    if token:
                        allowed = [layout.volume(r).source for r in roles]
                        count = store.recover(token,partial(retire_owned,volumes=allowed))
                        event("recovered",branches=count)
                receipt = collect(task,cid,folder,expected=read(root/"grading/results/01-base/end.json")["committed"],
                                  layer=layer)
                require(not receipt.dirty and receipt.head==task.base and
                        not (folder/"model.patch").read_bytes(),"Not the clean base")
                event("collected",digest=receipt.patch)
            write(folder/"retired.json",dict(producer=cid,patch=receipt.patch))
            event("removed")
        event("closed")
    except BaseException as e:
        event("interrupted",error=type(e).__name__)
        if getattr(e,"stderr",None):
            (path/"stderr.log").write_bytes(e.stderr[:4096])
        raise
    print(arm,round(time.monotonic()-start,3),flush=True)


def negative(root,path):
    task,_ = source(root)
    log = [json.loads(s) for s in (path/"lifetime.jsonl").read_text().splitlines()]
    require(log[-1]["action"]=="closed" and log[0]["task"]==task.identity()
            and not (path/"collector/grading").exists(),"Require a retired pristine collector")
    result = verify(root,root/"adapter/prompts",PAIR,path/"collector",run=partial(verifier,Supply(path/"supply")))
    actual = read(path/"collector/grading/verifier/reward.json")
    baseline = read(root/"grading/results/01-base/verifier/reward.json")
    require(result["score"]["reward"]==0 and actual==baseline,"Different baseline grade")
    print(json.dumps(dict(seconds=result["seconds"],score=actual),indent=2))


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("mode",choices=("branch","native","negative"))
    parser.add_argument("--seed",type=Path)
    args = parser.parse_args()
    if args.mode=="negative":
        negative(args.root,args.dest)
    else:
        args.dest.mkdir(mode=0o700)
        policy = read(args.root/"storage/policy.json")
        write(args.dest/"policy.json",policy)
        if args.seed:
            from pristine import Seed, admitted
            layer = source(args.root)[1]
            decision = read(args.seed/"admission.json")["selected"]
            seed = admitted(decision,layer["image"],Seed.load(args.seed))
            write(args.dest/"decision.json",decision)
        else:
            seed = None
        measure(args.root,args.dest,policy,args.mode,seed=seed)
