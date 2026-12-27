"""Recheck both scripted portfolio handoffs from archived receipts, without a solver."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from audit_dialogue import project_events
from audit_finished import finished, journal
from audit_meter import rows, reconcile_meter, trace_packets
from audit_race import budget
from audit_retained import startup
from assembly_control import RULE, SHELL, fixture, require, read, settings, client
from scratch import Scratch
from workspaces import docker


def audit_case(folder, frozen, ids):
    revised = folder.name=="revise"
    winner,stop = ("right","left") if revised else ("left","architect")
    root = folder.parent.parent
    terminal = read(folder/"terminal.json")
    path = folder/"ddb"
    work = path/"task"
    task = fixture.sample((root/"volume/fixture.id").read_text().strip())
    policy = read(root/"storage/policy.json")
    limits = fixture.LIMITS
    roles = policy["plan"]["roles"]
    disks = journal(folder/"disks.jsonl")
    require(disks[0]["image"]==task.image and frozen["storage"]==policy and
            [e["action"] for e in disks]==["opening"]+["mounted"]*5+["ready","retired"]+
            ["unmounted"]*5+["closed"] and not list(folder.glob("volume-*")), "Unclosed disks")
    mounted = {e["role"]:{k:e[k] for k in ("source","device","capacity","mib","baseline")}
               for e in disks if e["action"]=="mounted"}
    config = dict(policy["branch"],volumes=mounted)
    require(sum(Scratch(**config).partition(roles).values())==20480 and
            [*mounted]==["collector",*roles] and
            [(e["role"],e["device"]) for e in disks if e["action"]=="unmounted"]==
            [(k,mounted[k]["device"]) for k in reversed(mounted)], "Wrong storage partition")
    agent = client("ddb",config,assembly="foreground")
    require(settings(agent)==frozen["settings"],"Changed package")
    clock, log = finished(path,task,agent,limits,fixture.inputs(),build=fixture.build)
    require(clock["start"]==terminal["start"] and clock["reward"]==terminal["reward"]==1
            and terminal["mode"]==folder.name and terminal["status"]=="graded"
            and clock["submitted"]==terminal["submitted"] and clock["patch"]==terminal["patch"]
            and disks[6]["seconds"]<clock["offset"] and clock["wall"]==terminal["through_grade"]
            and clock["wall"]<=disks[7]["seconds"]<=disks[-1]["seconds"]<=terminal["wall"]
            and (work/"model.patch").read_bytes()==(root/"volume/ddb/ddb/task/model.patch").read_bytes()
            and (work/"model.patch").stat().st_size==215,"Unmatched grade or terminal clock")
    count = 4 if revised else 3
    costs,balance,wire = reconcile_meter(path,"ddb",count,clock["wall"],tokens=limits.tokens,calls=limits.calls)
    require(terminal["calls"]==count and balance==read(path/"balance.json"),"Wrong terminal usage")
    packets, contexts, requests = trace_packets(work,wire,log)
    with closing(sqlite3.connect((folder/"supply/supply.db").as_uri()+"?mode=ro",uri=True)) as db:
        owners = dict(db.execute("SELECT id,detached FROM owners"))
        inventory = list(db.execute("SELECT name,owner,image,cid,removed FROM tools"))
        calls = {r[0]:r[1:] for r in db.execute("SELECT id,owner,prompt,cap,completion,finish FROM calls")}
    require(len(owners)==3 and set(owners.values())=={1} and len(inventory)==6 and
            calls=={k:(clock["worker_owner"],v["prompt"],12288,40,"stop") for k,v in wire.items()},
            "Unsettled supply")
    expected = {}
    for location,kind in ((work,"collector"),(work/"grading","verifier")):
        owner = read(location/"owner.json")
        cid = read(location/"handle.json")["container"]
        require(owner["kind"]==kind and owner["image"]==task.image and
                read(location/"removed.json")==dict(owner=owner["owner"],name=owner["name"]) and
                len(owner["mounts"])==int(kind=="collector"),"Wrong mount or retirement")
        expected[cid] = owner["owner"]
    branches = {}
    for item in log:
        if "grants" in item:
            budget(item)
            for role,cid in item["containers"].items():
                if role!="collector":
                    require(branches.setdefault(role,cid)==cid,"Branch identity changed")
    expected.update({cid:clock["worker_owner"] for cid in branches.values()})
    require(set(branches)==set(roles) and len(expected)==6 and {t[3] for t in inventory}==expected.keys()
            and set(expected.values())==owners.keys(),"Unknown tool owner")
    for name,owner,image,cid,removed in inventory:
        require(cid not in ids and name not in ids.values() and removed==1 and owner==expected[cid]
                and image==task.image,"Missing physical retirement")
        ids[cid] = name
    select = lambda kind:[r for r in log if r["kind"]==kind]
    ledger = rows(work,"leases.jsonl")
    grants = [grant for e in ledger for grant in e["issued"]]
    require([r["role"] for r in requests]==(["left","architect","right","right"] if revised else
                                            ["left","architect","left"]) and
            grants==[[r["lease"][0],"W"+str(1+["architect",*roles].index(r["role"]))] for r in requests]
            and ledger[-1]["sealed"] and ledger[-1]["idle"]==4 and ledger[-1]["remaining"]==4-count
            and max(len(r["busy"]) for r in ledger)==2,"Wrong grants or capacity")
    for r, grant in zip(requests,grants,strict=True):
        uid, role = r["id"],r["role"]
        reply, = [e for e in log if e["kind"] in ("model_reply","retired") and e["request"]==uid]
        entry, = [e for e in ledger if e.get("receipt")==grant]
        ms, text = packets[uid]
        require(reply["lease"]==r["lease"] and reply["role"]==role
                and entry["action"]==("retired" if role==stop else "accepted")
                and reply["kind"]==("retired" if role==stop else "model_reply")
                and ms[1]["content"]==task.goal,"Unbound response")
        if role=="architect":
            require(text==RULE and r["purpose"]=="author","Wrong proposal")
        else:
            require(json.loads(ms[2]["content"])["worker"]==role,"Wrong context owner")
            if role==stop:
                require(json.loads(text)==dict(action="leave"),"Wrong obsolete response")
    changes = [e for e in select("order") if e["role"]=="architect"]
    require(len(changes)==int(revised) and read(work/"delivery.json")["revisions"]==int(revised)
            and (not revised or (changes[0]["source"]==RULE and
                changes[0]["decision"]["issued"]==[dict(request=requests[2]["lease"],role="right")])),
            "Unconfirmed strategy revision")
    inspect,submit = [r for r in requests if r["role"]==winner]
    require(json.loads(packets[inspect["id"]][1])==dict(action="inspect",command=SHELL)
            and json.loads(packets[submit["id"]][1])==dict(action="submit")
            and "PATCH_RECORDED" in packets[submit["id"]][0][-1]["content"]
            and contexts[submit["id"]]["ids"]==["turn-1"]
            and [e["role"] for e in select("intent")]==[winner,winner]
            and select("evidence")[0]["readers"]==[winner]
            and select("output")[0]["exit"]==0,"Missing commit evidence")
    verified, = select("verified")
    retired, = select("retired")
    accepted, = select("checked")
    promoted, = select("promoted")
    require(accepted["passed"] and accepted["role"]==promoted["role"]==winner
            and accepted["digest"]==promoted["digest"]==clock["patch"]
            and verified["proof"]==dict(status="verified", **{"premise-count":3},cancel=[retired["lease"]])
            and verified["seconds"]<retired["seconds"] and retired["role"]==stop
            and sorted(e["role"] for e in select("released"))==sorted(roles),"Wrong proof or winner")
    late = next(r for r in requests if r["role"]==stop)
    held = contexts[late["id"]]["tokens"]+limits.output
    require(held==[e for e in journal(path/"meter.jsonl") if e["event"]=="settle"][-2]["held"],
            "Incorrect outstanding reservation")
    at = lambda event:clock["offset"]+event["seconds"]
    times = dict(setup=disks[6]["seconds"],worker=at(requests[0]),author=at(requests[1]),
                 tool=at(select("launched")[0]),observed=at(select("arrived")[0]),
                 feedback=at(submit),promoted=at(promoted),proof=at(verified),retired=at(retired),
                 submitted=clock["submitted"],removed=clock["through_removal"],
                 graded=clock["wall"],wall=terminal["wall"])
    require(list(times.values())==sorted(times.values()),"Reversed milestones")
    stages = startup(work)
    stages["resize"] += clock["offset"]
    require(abs(sum(stages.values())-times["worker"])<1e-6, "Unreconciled opening")
    return dict(times=times,startup=stages,winner=winner,stop=stop,held=held,calls=count,used=balance["used"],
                peak=costs["peak_held"],patch=clock["patch"],grade=clock["reward"],
                collection=clock["collection"],grading=clock["grading"],offset=clock["offset"],
                revisions=len(changes))


def audit(root,host=False):
    frozen, baseline = read(root/"foreground.json"), read(root.parent/"toolchains/pilot.json")
    allowed = {"policy","assembly","topology"}
    require(frozen["storage"]==baseline["storage"] and frozen["pairs"]==baseline["pairs"]
            and read(root/"bindings.json")==read(root.parent/"toolchains/endpoint.json")
            and {k:v for k,v in frozen["settings"].items() if k not in allowed}==
                {k:v for k,v in baseline["settings"].items() if k not in allowed}, "Comparison changed")
    ids = {}
    result = {k:audit_case(root/k,frozen,ids) for k in ("revise","late")}
    if host:
        live = set(docker("ps","-a","--no-trunc","--format","{{.ID}} {{.Names}}").decode().split())
        require(not live.intersection(set(ids)|set(ids.values()))
                and not any((Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope").exists() for cid in ids)
                and str(root) not in Path("/proc/self/mountinfo").read_text(),"Unreleased tool or disk")
    return result


def export(root, report, dest):
    dest.mkdir(mode=0o700)
    initial = (Path(__file__).parent/"foreground_initial.lain").read_text()
    for mode,c in report.items():
        events = [dict(e,seconds=e["seconds"]+c["offset"])
                  for e in journal(root/mode/"ddb/task/events.jsonl")]
        target = dest/(mode+".jsonl")
        project_events(events,dict(selection=c["winner"],pages=0),target,
                       streams=True,programs={"allocation":RULE})
        view = rows(dest,target.name)
        view[0].update(title="Revised team" if mode=="revise" else "Late author",
                       note="Scripted Git fixture · Worker first · Four available slots")
        runtime, = [e for e in view if e["action"]=="runtime"]
        runtime.update(fresh=True)
        orders = [e for e in view if e["action"]=="order"]
        orders[0].update(source=initial,first=round(1000*c["times"]["worker"]),
                         startup={k:round(1000*v) for k,v in c["startup"].items()})
        require(view[-1]["action"]=="verified" and sum("source" in e for e in orders)==1+c["revisions"],
                "Unmatched handoff projection")
        view[-1].update(held=c["held"])
        def append(at,role,action,**fields):
            view.append(dict(seq=len(view),type="workspace",role=role,action=action,
                             ms=round(1000*c["times"][at]),**fields))
        append("retired",c["stop"],"retired")
        append("submitted","goal","submitted")
        append("removed","collector","released",units={})
        append("wall","goal","graded",grade=c["grade"],wall=round(1000*c["times"]["wall"]),
               verifier=round(1000*c["grading"]))
        target.write_text("".join(json.dumps(e,ensure_ascii=False)+"\n" for e in view),encoding="utf-8")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--check-host",action="store_true")
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    result = audit(args.root.resolve(),args.check_host)
    if args.export:
        export(args.root.resolve(),result,args.export)
    print(json.dumps(result,indent=2))
