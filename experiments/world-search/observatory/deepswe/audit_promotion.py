"""Independent, read-only reconciliation of checked publication and forced retirement."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile

from audit_finished import finished, journal
from audit_race import budget
from check_grader import digest, pinned, require
from check_promotion import library, observations
from fork_control import source
from pristine import Seed, admitted
from promotion_control import LIMITS, Probe, REFERENCE
from scratch import DEV, MIB, PATHS, Scratch
from submission import verifier_inputs
from task_owner import follow_child, read, Journal
from volume_image import solver_image
from volumes import SPACE, TARGET
from workspaces import docker


def ownership(path,layer,task,mode,mounted,ids,seen):
    work = path/"owner/task"
    uri = (path/"supply/supply.db").as_uri()+"?mode=ro"
    with closing(sqlite3.connect(uri,uri=True)) as db:
        require(not db.execute("SELECT id FROM calls").fetchall(),"Unexpected inference")
        owners = dict(db.execute("SELECT id,detached FROM owners"))
        inventory = list(db.execute("SELECT cid,name,owner,image,removed FROM tools"))
    grade = mode=="reference"
    require(len(owners)==2+int(grade) and set(owners.values())=={1} and
            len(inventory)==5+int(grade) and {e[2] for e in inventory}==owners.keys(),
            "Missing owner")
    for cid,label,token,image,removed in inventory:
        require(removed==1 and cid and cid not in seen and label not in seen.values(),
                "Unretired or duplicate workspace")
        seen[cid] = label
    def receipt(folder,kind,iid,mounts):
        cid = read(folder/"handle.json")["container"]
        owner = read(folder/"owner.json")
        require(owner["image"]==iid and owner["mounts"]==mounts and owner["kind"]==kind and
                (cid,owner["name"],owner["owner"],iid,1) in inventory and
                read(folder/"removed.json")==dict(owner=owner["owner"],name=owner["name"]),
                "Missing retirement")
        return cid
    collector = receipt(work,"collector",layer["image"],[[mounted["collector"]["source"],TARGET]])
    require(ids["collector"]==collector,"Wrong collector")
    worker = journal(path/"owner/lifecycle.jsonl")[1]["owner"]
    branches = {cid for cid,_,token,image,_ in inventory if image==layer["image"] and token==worker}
    require(len(branches)==4 and branches==set(ids.values())-{collector},"Unowned branch")
    if grade:
        require(receipt(work/"grading","verifier",task.image,[]) not in ids.values(),"Reused verifier")


def disk_layout(stream,policy,layer,events,mode):
    roles = policy["plan"]["roles"]
    mounted = {e["role"]:{k:e[k] for k in ("source","device","capacity","mib","baseline")}
               for e in stream if e["action"]=="mounted"}
    layout = Scratch(**policy["branch"],volumes=mounted)
    sizes = layout.partition(roles)
    require(list(mounted)==list(sizes) and sum(sizes.values())==20480 and
            [(e["role"],e["device"]) for e in stream if e["action"]=="unmounted"]==
            [(r,mounted[r]["device"]) for r in reversed(mounted)] and
            [e["role"] for e in events if e["kind"]=="mounts"]==list(sizes),"Disk lifetime differs")
    prior,ids,gaps = {},{},[]
    for e in events:
        role = e["role"]
        if prior.get(role)!=e["after"]:
            # The original owner did not receive the child's cursor after
            # process loss. Account explicitly for the precise stale edge.
            chain = [row for row in events if row["role"]=="collector"]
            require(mode=="loss" and role=="collector" and e["kind"]=="aborted" and
                    [row["kind"] for row in chain]==["mounts","created","clean","resize","resize",
                                                     "aborted","interrupted"] and
                    e["after"]==chain[2]["id"] and prior[role]==chain[4]["id"] and not gaps,
                    "Broken causal journal")
            gaps.append(dict(role=role,action="aborted",skipped=["resize","resize"]))
        prior[role] = e["id"]
        if e["kind"]=="mounts":
            v = layout.volume(role)
            tmp = {"/dev":DEV,**{v:layout.collector[k] for k,v in PATHS.items() if k!="app"}}
            m = e["mounted"]
            require(v.baseline==layer["image"] and set(m)==set(tmp)|{"/",TARGET,SPACE} and
                    m["/"]==m[TARGET]==["ro",0,0] and m[SPACE][:2]==["fuse.fuse2fs",v.capacity] and
                    m[SPACE][-1]==v.device and 0<m[SPACE][2]<=v.capacity and
                    all(m[p][:2]==["tmpfs",n*MIB] for p,n in tmp.items()) and
                    sizes[role]==e["mib"]==sum(tmp.values())+v.mib,"Changed mount or capacity")
        if "grants" in e:
            units = budget(e)
            for role,cid in e["containers"].items():
                require(ids.setdefault(role,cid)==cid,"Replaced workspace")
            live = {k:sizes[k] for k in units}
            held = {k:v["mib"] for k,v in mounted.items() if k not in live}
            free = layout.limit-sum(live.values())-sum(held.values())
            require(free>=0 and e["scratch"]==dict(mib=live,free=free,reserved=held),
                    "Unaccounted disk reservation")
    require(ids.keys()==sizes.keys() and len(set(ids.values()))==5,"Wrong roster")
    return mounted,ids,gaps


def publication(path,clock,events,roles):
    def select(kind):
        return [e for e in events if e["kind"]==kind]
    decisions = select("proposal")
    require(decisions[0]["source"]==library() and all(x["decision"].get("reused") for x in decisions[1:])
            and [bool(x["decision"].get("continuation")) for x in decisions]==[True]*4+[False],
            "Unverified continuation")
    queue = ["left","right"]
    require([e["observations"] for e in decisions]==[observations(roles),
            observations(roles,queue,["late"]),observations(roles,queue,["late"],False),
            observations(roles,queue,["late"],True),observations(roles,queue,[],True)],
            "Changed roster or evidence")
    require([e["decision"]["plan"] for e in decisions]==[
            dict(effect="split",primary=4,units=1,roles=roles),
            dict(effect="check",primary=1,units=4,id="left"),
            dict(effect="check",primary=1,units=4,id="right"),
            dict(effect="retain",units=4,id="right",release=["left","tool","late"]),
            dict(effect="promote",id="right")],"Wrong policy sequence")
    require([(e["role"],e["grants"][e["role"]]["units"]) for e in select("resize")]==[
        ("collector",8),("collector",4),("collector",1),("left",4),("left",1),("collector",4),
        ("collector",1),("right",4),("right",1),("collector",4),("right",4),("collector",8)],
        "Check grant or restoration differs")
    current = {}
    for e in events:
        if "grants" in e:
            current = budget(e)
        if e["kind"]=="launched" and e["role"] in queue:
            require(current[e["role"]]==4 and current["collector"]==1 and current["late"]==1,
                    "Build grant differs")
    left,right = select("candidate")
    bad,good = select("screened")
    promoted, = select("promoted")
    require([e["role"] for e in (left,right,bad,good)]==queue*2 and
            digest(b"")==left["digest"]==bad["digest"] and not bad["passed"] and bad["exit"]==31 and
            right["digest"]==good["digest"]==promoted["digest"]==clock["patch"]==REFERENCE and
            good["passed"] and good["exit"]==0 and right["head"]==promoted["head"] and
            promoted["submitted"]==read(path/"task/submission.json")["head"] and
            read(path/"task/submission.json")["dirty"] is False,"Promotion mismatch")
    release = select("release-requested")
    arrivals = select("arrived")
    require([(x["role"],x["busy"]) for x in release]==[
                ("left",False),("tool",False),("late",True),("right",False)] and
            [x["role"] for x in select("released")]==[x["role"] for x in release] and
            [(x["role"],x["exit"]) for x in arrivals]==[("left",31),("right",0),("late",137)] and
            [x["role"] for x in select("launched")]==["late","left","right"],"Wrong tool result")
    order = [decisions[0],select("holding")[0],decisions[1],arrivals[0],bad,decisions[2],
             arrivals[1],good,decisions[3],select("holding")[1],release[2],arrivals[2],
             select("released")[2],decisions[-1],select("released")[-1],promoted]
    require(all(a["seconds"]<b["seconds"] for a,b in zip(order,order[1:])),"Wrong causal order")
    lease, = [json.loads(s) for s in (path/"task/leases.jsonl").read_text().splitlines()]
    require(lease["action"]=="open" and not lease["issued"] and not lease["busy"] and
            lease["idle"]==4 and not select("model_request"),"Unexpected inference grant")
    clock.update(opening=decisions[0]["seconds"]+clock["offset"],checks=[bad["elapsed"],good["elapsed"]],
                 proposals=sum(e["elapsed"] for e in decisions),
                 cancellation=select("released")[2]["seconds"]-release[2]["seconds"],
                 promoted=promoted["seconds"]+clock["offset"],reused=4,
                 verification_bytes=(path/"task/grading/verify.bin").stat().st_size,
                 score=read(path/"task/grading/grade.json")["score"])


def audit(root,host=False):
    task,layer = source(root.parent)
    if host:
        solver_image(task,layer)
    base = root.parent/"forks/base"
    selection = read(base/"admission.json")["selected"]
    seed = admitted(selection,layer["image"],Seed.load(base))
    require(seed and Seed.measure(seed.path)==seed.digest and task.image==layer["original"]!=seed.image,
            "Changed baseline")
    policy = read(root.parent/"storage/policy.json")
    reference = root.parent/"grading/results/01-reference"
    pinned(reference/"model.patch",REFERENCE)
    summary,seen = {},{}
    for mode in ("loss","reference"):
        folder = root/mode
        path = folder/"owner"
        work = path/"task"
        disks = journal(folder/"disks.jsonl")
        events = journal(work/"events.jsonl")
        life = journal(path/"lifecycle.jsonl")
        terminal = read(path/"terminal.json")
        require([e["action"] for e in disks]==["opening"]+["mounted"]*5+["ready","finished"]+
                ["unmounted"]*5+["closed"] and not list(folder.glob("volume-*")) and
                disks[0]["mode"]==mode and disks[0]["task"]==task.identity()==terminal["task"] and
                disks[0]["solver"]==layer["image"] and read(work/"solver-image.json")==layer and
                read(folder/"admission.json")==selection and read(folder/"policy.json")==policy and
                disks[7]["wall"]==terminal["wall"]<=disks[7]["seconds"]-disks[6]["seconds"] and
                terminal["status"]==disks[7]["status"],"Wrong disk control")
        mounted,ids,gaps = disk_layout(disks,policy,layer,events,mode)
        ownership(folder,layer,task,mode,mounted,ids,seen)
        client = Probe(mode,policy["plan"],dict(policy["branch"],volumes=mounted),
                       str(reference/"model.patch") if mode=="reference" else None)
        require(read(path/"request.json")["arguments"]==vars(client) and
                read(path/"balance.json")==dict(active=0,calls=0,closed=True,free=LIMITS.tokens,
                held=0,preparing=0,unresolved=0,used=0) and
                life[4]["kind"]=="branches-retired" and life[4]["count"]==4 and
                [e["container"] for e in events if e["kind"]=="holding"]==
                [ids["late"]]*(1 if mode=="loss" else 2),"Missing ownership or writer evidence")
        if mode=="loss":
            offset = task.seconds-read(work/"opened.json")["seconds"]
            held, = [e for e in events if e["kind"]=="holding"]
            require([e["kind"] for e in life]==["opening","connected","admitted","exit",
                    "branches-retired","settled"] and life[3]["code"]==73 and
                    life[2]["seconds"]<held["seconds"]+offset<life[3]["seconds"] and
                    terminal["status"]=="interrupted" and terminal["phase"]=="solve" and
                    [e["kind"] for e in events[-2:]]==["aborted","interrupted"] and
                    not any((path/f).exists() for f in ("handoff.json","task/model.patch","task/retired.json",
                                                        "task/grading","task/submission.json")),
                    "Loss was not contained")
            clock = dict(wall=terminal["wall"],offset=offset,exit=life[3]["seconds"],
                         recovery=life[4]["seconds"]-life[3]["seconds"],retired=life[4]["seconds"])
            # Exercise the corrected parent against the actual recorded child
            # prefix. Leave the interrupted trace and its stale edge intact.
            raw = (work/"events.jsonl").read_bytes().splitlines(keepends=True)
            clean = next(i for i,e in enumerate(events) if e["kind"]=="clean")
            with tempfile.TemporaryDirectory() as tmp:
                replay = Journal(Path(tmp))
                (replay.path/"events.jsonl").write_bytes(b"".join(raw[:-2]))
                replay.last["collector"] = events[clean]["id"]
                follow_child(replay,sum(map(len,raw[:clean+1])),"collector")
                require(replay.last["collector"]==[e["id"] for e in events if e["kind"]=="resize"][-1],
                        "Could not recover the child journal")
                clock["reconnected"] = True
        else:
            clock,log = finished(path,task,client,LIMITS,verifier_inputs(root.parent/"grading",task))
            require(events==log and clock["reward"]==1 and
                    pinned(work/"model.patch",REFERENCE)==(reference/"model.patch").read_bytes() and
                    read(work/"grading/verifier/reward.json")==read(reference/"verifier/reward.json"),
                    "Grade or submission differs from archive")
            publication(path,clock,events,policy["plan"]["roles"])
        clock.update(gaps=gaps,outer=disks[-1]["seconds"],provisioned=disks[6]["seconds"],
                     release=disks[-1]["seconds"]-disks[7]["seconds"],status=terminal["status"])
        summary[mode] = clock
    require(len(seen)==11,"Incomplete inventory")
    if host:
        tools = docker("ps","-a","--no-trunc","--format","{{.ID}} {{.Names}}").decode().split()
        require(not set(tools).intersection(set(seen)|set(seen.values())) and
                not any((Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope").exists() for cid in seen)
                and str(root) not in Path("/proc/self/mountinfo").read_text(),"Residual tool or disk")
    return dict(**summary,containers=len(seen),calls=0)


def export(root,data,dest):
    """Emit selected public facts and the policy. Keep tool output and patches private."""
    dest.mkdir(mode=0o700)
    for mode in ("loss","reference"):
        path = root/mode/"owner"
        clock = data[mode]
        events = journal(path/"task/events.jsonl")
        rows = []
        roles = read(root/mode/"policy.json")["plan"]["roles"]
        def add(at,role,action,**kw):
            rows.append(dict(type="workspace",seq=len(rows),ms=round(at*1000),role=role,
                             action=action,**kw))
        for event in events:
            kind,role = event["kind"],event["role"]
            t = event["seconds"]+clock["offset"]
            if "grants" in event:
                add(t,role,kind,units=budget(event))
            elif kind in ("runtime","launched","arrived","holding","release-requested","promoted"):
                add(t,role,kind,**{k:event[k] for k in ("exit","busy","fresh") if k in event})
            elif kind=="proposal":
                plan = event["decision"]["plan"]
                fields = dict(effect=plan["effect"],cost=round(event["elapsed"]*1000))
                if plan["effect"]=="split":
                    fields.update(source=event["source"],count=len(plan["roles"]))
                elif plan["effect"]=="check":
                    fields.update(target=plan["id"],grant=plan["units"])
                else:
                    fields.update(selected=plan["id"])
                add(t,role,kind,**fields)
            elif kind=="screened":
                add(t,role,kind,**{"pass":event["passed"]},
                    result="Offline build and patch check passed" if event["passed"] else "Empty diff rejected")
        if mode=="loss":
            add(clock["exit"],"goal","lost")
            add(clock["retired"],"goal","recovered",units={"collector":4})
            add(clock["wall"],"collector","removed",units={})
            note = "Forced exit · No submission. The original abort link skipped two resize events."
            title = "Forced retirement"
        else:
            add(clock["submitted"],"goal","submitted")
            add(clock["through_removal"],"collector","released",units={})
            add(clock["wall"],"goal","graded",grade=clock["reward"],
                wall=round(1000*clock["wall"]),verifier=round(1000*clock["grading"]))
            note = "Known SCC patch · No solver or generation. Clock includes grading and excludes disk setup and release."
            title = "Checked promotion"
        rows[0].update(title=title,note=note,roles=roles,mode="Offline")
        with (dest/(mode+".jsonl")).open("x") as out:
            for row in rows:
                print(json.dumps(row,ensure_ascii=False),file=out)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--check-host",action="store_true")
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    data = audit(root,args.check_host)
    if args.export:
        export(root,data,args.export)
    print(json.dumps(data,indent=2))
