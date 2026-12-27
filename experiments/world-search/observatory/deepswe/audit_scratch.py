"""Read the storage fixtures without contacting a solver, model or task image."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from audit_finished import journal
from check_grader import require
from scratch import DEV, MIB, PATHS, Scratch
from task_owner import read
from workspaces import docker


def audit(root, *, check_host=False):
    policy = read(root/"policy.json")
    terminal = read(root/"checked/terminal.json")
    image = terminal["image"]
    require(policy["plan"]==dict(primary=4,units=1,effect="split",roles=["left","right","tool","late"])
            and "multiple values for keyword argument 'after'" in (root/"physical.log").read_text(),
            "Unexpected layout or first interruption")
    all_ids,all_names = set(),set()
    result = {}
    for trial in ("control","checked"):
        run = root/trial
        require(read(run/"policy.json")==policy,"Changed storage plan")
        uri = (run/"supply/supply.db").resolve(strict=True).as_uri()+"?mode=ro"
        with closing(sqlite3.connect(uri,uri=True)) as db:
            require(not db.execute("SELECT id FROM calls").fetchall(),"Unexpected inference")
            owners = dict(db.execute("SELECT id,detached FROM owners"))
            inventory = list(db.execute("SELECT name,owner,image,cid,removed FROM tools"))
        used = set()
        success = trial=="checked"
        require(len(owners)==(3 if success else 2) and set(owners.values())=={1} and
                len(inventory)==(6 if success else 5) and
                {r[1] for r in inventory}==owners.keys(),"Incomplete ownership")
        for name,owner,iid,cid,removed in inventory:
            require(removed==1 and iid==image and cid and cid not in all_ids and name not in all_names,
                    "Unretired or reused tool")
            all_names.add(name)
            all_ids.add(cid)
        for mode in (["branch","native"] if success else ["branch"]):
            folder = run/mode
            identity = read(folder/"owner.json")
            cid = read(folder/"handle.json")["container"]
            require((identity["name"],identity["owner"],image,cid,1) in inventory
                    and read(folder/"removed.json")==dict(owner=identity["owner"],name=identity["name"])
                    and len(identity["mounts"])==(8 if mode=="native" else 0),"Missing collector removal")
            used.add(cid)
            events = journal(folder/"events.jsonl")
            config = Scratch(**policy[mode])
            roles = policy["plan"]["roles"] if mode=="branch" else []
            expected = config.partition(roles)
            layout = [e for e in events if e["kind"]=="mounts"]
            require([e["role"] for e in layout]==list(expected)
                    and events[0]["limit"]==sum(expected.values())==20480
                    and events[-1]["kind"]==("removed" if success else "aborted")
                    and events[-1]["container"]==cid,"Wrong lifetime or aggregate")
            for row in layout:
                grant = config.collector if row["role"]=="collector" else config.worker
                caps = {"/dev":DEV,**{v:grant[k] for k,v in PATHS.items()}}
                mounts = row["mounted"]
                require(set(mounts)==set(caps)|{"/"} and mounts["/"]==["ro",0,0]
                        and sum(caps.values())==row["mib"]==expected[row["role"]]
                        and all(mounts[p][:2]==["tmpfs",n*MIB] and 0<=mounts[p][2]<=n*MIB
                                for p,n in caps.items()),"Unexpected measured ceiling")
            live = {"collector":cid}
            previous = {}
            spaces = []
            for e in events:
                role,kind = e["role"],e["kind"]
                require(previous.get(role)==e["after"],"Broken causal chain")
                previous[role] = e["id"]
                if kind=="opened":
                    worker = e["containers"][role]
                    require(worker not in used and role not in live,"Duplicate branch")
                    used.add(worker)
                    live[role] = worker
                if kind=="released":
                    del live[role]
                if "grants" in e:
                    require(sum(g["units"] for g in e["grants"].values())<=8 and
                            set(e["grants"])==set(live) and all(0<g["units"]<=8 and
                            g["cpu"]*4==g["period"]*g["units"] and g["memory"]==g["units"]<<30
                            and g["swap"]==0 and g["pids"]==32*g["units"] for g in e["grants"].values()),
                            "Wrong tool grants")
                    current = {k:expected[k] for k in live}
                    require(e["containers"]==live and
                            e["scratch"]==dict(mib=current,free=20480-sum(current.values())),
                            "Early or excessive release")
                if kind=="space":
                    require(set(live)==set(expected) and e["written"]==e["free"]==4*MIB
                            and e["root"]=="EROFS" and e["full"]=="ENOSPC"
                            and e["shmem_full"]-e["shmem_before"]==e["written"]
                            and e["shmem_free"]==e["shmem_before"],"Incorrect release or memory cost")
                    spaces.append(role)
            require(live=={"collector":cid} and spaces==(list(expected) if success else []),
                    "Missing release or space receipt")
            if roles:
                require([e["tools"] for e in events if e["kind"]=="retired"]==[4],"Unconfirmed retirement")
            if success:
                require(events[-1]["seconds"]<=terminal["wall"][mode]<60,"Invalid control clock")
                result[mode]=dict(grants=expected,capacity_mib=sum(expected.values()),
                                  held_mib=4*len(spaces),wall=terminal["wall"][mode])
        require(used=={r[3] for r in inventory},"Unregistered container")
    if check_host:
        for cid in all_ids:
            require(not (Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope").exists(),"Active cgroup")
        for key in ["id="+c for c in all_ids]+["name=^/"+n+"$" for n in all_names]:
            require(not docker("ps","-aq","--no-trunc","--filter",key).strip(),"Active tool")
    return dict(tools=len(all_ids),initial="interrupted",corrected="verified",measured=result)


def export(root,dest):
    dest.mkdir(mode=0o700)
    policy = read(root/"policy.json")
    here = Path(__file__).resolve().parent
    source = (here.parent/"scratch.lain").read_text()+"\n"+(here/"scratch_control.lain").read_text()
    for mode in ("branch","native"):
        config = policy[mode]
        roles = policy["plan"]["roles"] if mode=="branch" else []
        sizes = Scratch(**config).partition(roles)
        events = []
        units = {"collector":8}
        for item in journal(root/"checked"/mode/"events.jsonl"):
            kind = item["kind"]
            if kind not in {"created","resize","opened","released","space","removed"}:
                continue
            if kind=="created":
                require(item["limits"]==dict(cpu=200000,period=100000,memory=8<<30,pids=256,swap=0),
                        "Unexpected collector limits")
            elif kind=="removed":
                units = {}
            elif "grants" in item:
                units = {role:g["units"] for role,g in item["grants"].items()}
            mib = {role:sizes[role] for role in units}
            action = {"created":"resize","removed":"released"}.get(kind,kind)
            row = dict(seq=len(events),ms=round(item["seconds"]*1000),action=action,units=units,
                       type="workspace",role=item["role"],scratch=dict(mib=mib,free=config["limit"]-sum(mib.values())))
            if not events:
                row.update(roles=roles,mode="Storage",native=not roles,source=source,
                           title="Four branches" if roles else "Native mounts",ceiling=config["limit"])
            if kind=="space":
                row.update(written=item["written"]//MIB,charged=(item["shmem_full"]-item["shmem_before"])//MIB,
                           restored=(item["shmem_full"]-item["shmem_free"])//MIB)
            events.append(row)
        with (dest/(mode+".jsonl")).open("x") as out:
            for row in events:
                out.write(json.dumps(row,ensure_ascii=False)+"\n")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--check-host",action="store_true")
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    result = audit(args.root,check_host=args.check_host)
    if args.export:
        export(args.root,args.export)
    print(json.dumps(result,indent=2))
