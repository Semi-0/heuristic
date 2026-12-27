"""Reconcile local inventories, synthetic deliveries, disk measurements and interruptions."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from audit_delivery import check_leases, export
from audit_finished import finished, journal
from audit_meter import rows, reconcile_meter
from check_grader import BUILDS, pinned, require
import delivery_control as fixture
from scratch import DEV, MIB, PATHS, Scratch
from task_owner import read
from volumes import SPACE, TARGET
from workspaces import docker


def audit(root,host=False):
    policy = read(root.parent/"storage/policy.json")
    task = fixture.sample((root/"fixture.id").read_text().strip())
    images = rows(root,"inventory.jsonl")
    builds = json.loads(pinned(root.parent/"builds/inventory.json",BUILDS))
    require([(r["image"],r["tasks"]) for r in images]==[(e["iid"],e["tasks"]) for e in builds["images"]]
            and len(images)==9 and sum(len(r["tasks"]) for r in images)==10,"Inventory drift")
    summary = {e["tasks"][0]:{key:sum(t[key] for t in e["trees"].values())
               for key in ("bytes","entries","estimated","restricted")} for e in images}
    names, ids = set(),set()
    controls = {}
    clients = {}
    for trial in ["native","branch","acp","state","ddb","autolith"]:
        folder = root/trial
        require(read(folder/"policy.json")==policy,"Changed workspace grants")
        stream = journal(folder/"disks.jsonl")
        opening = stream[0]
        arm = "branch" if trial in ("branch","ddb") else "native"
        name = "ddb" if arm=="branch" else "autolith"
        physical = trial in ("native","branch")
        failed = trial in ("acp","state")
        path = folder/name
        work = path if physical else path/"task"
        roles = policy["plan"]["roles"] if arm=="branch" else []
        config = policy[arm]
        grants = Scratch(**config).partition(roles)
        require(opening["image"]==task.image and opening["arm"]==arm and
                opening["mode"]==("physical" if physical else "delivery") and
                stream[-1]["action"]==("interrupted" if failed else "closed"),"Wrong lifecycle")
        volumes = {e["role"]:{k:e[k] for k in ("source","device","capacity","mib")}
                   for e in stream if e["action"]=="mounted"}
        layout = Scratch(**config,volumes=volumes)
        require(set(volumes)==set(grants) and sum(grants.values())==20480 and
                not any(Path(v.source).parent.exists() for v in layout.volumes.values()),
                "Outstanding or mismatched volumes")
        retired = {e["role"]:e["device"] for e in stream if e["action"]=="unmounted"}
        if trial!="acp":
            require(retired=={r:v.device for r,v in layout.volumes.items()},"Missing disk retirement")
        uri = (folder/"supply/supply.db").resolve(strict=True).as_uri()+"?mode=ro"
        with closing(sqlite3.connect(uri,uri=True)) as db:
            inventory = list(db.execute("SELECT name,owner,image,cid,removed FROM tools"))
            owners = dict(db.execute("SELECT id,detached FROM owners"))
            calls = dict(db.execute("SELECT id,owner FROM calls"))
        require(set(owners.values())=={1} and len(inventory)==len(grants)+int(not physical and not failed),
                "Incomplete ownership")
        for label,owner,image,cid,removed in inventory:
            require(removed==1 and owner in owners and image==task.image and cid and cid not in ids
                    and label not in names,"Unreleased tool or duplicate handle")
            names.add(label)
            ids.add(cid)
        events = journal(work/"events.jsonl")
        by_role = {e["role"]:e for e in events if e["kind"]=="mounts"}
        require(by_role.keys()==grants.keys(),"Incomplete mount inventory")
        for role,receipt in by_role.items():
            disk = layout.volume(role)
            measured = receipt["mounted"]
            grant = layout.collector if role=="collector" else layout.worker
            tmp = {"/dev":DEV,**{v:grant[k] for k,v in PATHS.items() if k!="app"}}
            require(set(measured)==set(tmp)|{"/",TARGET,SPACE} and
                    measured["/"]==measured[TARGET]==["ro",0,0] and
                    measured[SPACE][:2]==["fuse.fuse2fs",disk.capacity] and measured[SPACE][-1]==disk.device
                    and all(measured[p][:2]==["tmpfs",n*MIB] for p,n in tmp.items())
                    and receipt["mib"]==grants[role]==sum(tmp.values())+disk.mib,"Incorrect geometry")
        outer = stream[-1]["seconds"]
        if physical:
            data = [e for e in events if e["kind"]=="space"]
            require(not calls and len(data)==len(grants) and {e["container"] for e in data}=={r[3] for r in inventory}
                    and all(e["before"]==e["reclaimed"]==e["held"]+4*MIB and
                            e["head"]==task.base and e["shmem_before"]==e["shmem_full"] and
                            e["dev"]==layout.volume(e["role"]).device and len(e["tools"])==6 for e in data),
                    "Missing Git, tools or write evidence")
            controls[trial] = dict(wall=outer,held_mib=4*len(data),shmem_delta=0,
                                   capacities={r:d.capacity for r,d in layout.volumes.items()})
        elif failed:
            require(not calls and read(path/"terminal.json")["status"]=="interrupted" and
                    read(path/"balance.json")["calls"]==0 and not (work/"submission.json").exists(),
                    "Unexpected work after failure")
            controls[trial] = dict(interrupted=True,wall=outer,retirement_receipt=bool(retired))
        else:
            profile = dict(config,volumes=volumes)
            client = fixture.portfolio(log_bytes=1048576,scratch=profile) if roles else fixture.Native(scratch=profile)
            clock,log = finished(path,task,client,fixture.LIMITS,fixture.inputs(),build=fixture.build)
            n = 3 if roles else 2
            meter,balance,wire = reconcile_meter(path,"ddb" if roles else "acp",n,clock["wall"],
                    tokens=fixture.LIMITS.tokens,calls=fixture.LIMITS.calls)
            require(balance==read(path/"balance.json") and calls=={k:clock["worker_owner"] for k in wire}
                    and clock["reward"]==1 and clock["branches"]==len(roles)
                    and read(work/"grading/owner.json")["mounts"]==[]
                    and (work/"model.patch").stat().st_size==215,"Wrong charges or delivery")
            ready, = [e for e in stream if e["action"]=="ready"]
            done, = [e for e in stream if e["action"]=="finished"]
            require(clock["patch"]==done["patch"] and n==done["calls"] and
                    clock["wall"]==done["wall"]<=done["seconds"]-ready["seconds"]<outer,
                    "Invalid outer clock")
            def instant(kind,index=0):
                return clock["offset"]+[e["seconds"] for e in log if e["kind"]==kind][index]
            if roles:
                check_leases(work,log)
                clock.update(architect=instant("model_request"),worker=instant("model_request",1),
                             proof=instant("verified"),tool_start=instant("launched"),tool_end=instant("arrived"))
            else:
                clock.update(tool_start=instant("acp-tool"),tool_end=instant("acp-tool",1))
            require(clock["admitted"]<clock["tool_start"]<clock["tool_end"]<clock["submitted"],
                    "Tool time outside submission")
            clients[name] = dict(clock,outer=outer,provision=ready["seconds"],calls=n,
                                 prompt=meter["prompt"],simulated=meter["simulated"])
    require(clients["ddb"]["patch"]==clients["autolith"]["patch"] and
            (root/"ddb/ddb/task/model.patch").read_bytes()==(root/"autolith/autolith/task/model.patch").read_bytes(),
            "Committed bytes differ")
    if host:
        tracked = ids|{e["cid"] for e in images}
        require(not tracked.intersection(docker("ps","-aq","--no-trunc").decode().splitlines()) and
                not names.intersection(docker("ps","-a","--format","{{.Names}}").decode().splitlines())
                and not any((Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope").exists() for cid in tracked)
                and str(root) not in Path("/proc/self/mountinfo").read_text(),"Host cleanup incomplete")
    return dict(clients=clients,controls=controls,registered=len(ids),images=summary)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--check-host",action="store_true")
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    result = audit(args.root,args.check_host)
    if args.export:
        export(args.root/"ddb",result,args.export)
    print(json.dumps(result,indent=2))
