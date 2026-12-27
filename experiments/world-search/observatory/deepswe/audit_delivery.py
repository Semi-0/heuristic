"""Check both sides of the supervised binary fixture and export a redacted replay."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from audit_adapter import inspect
from delivery_control import LIMITS, build, clients, inputs, sample
from audit_dialogue import project_events
from audit_finished import finished, journal
from audit_race import budget
from audit_meter import rows
from adapter_control import RULE
from check_grader import require
from task_owner import read
from workspaces import docker


def check_leases(work,log):
    grants = rows(work,"leases.jsonl")
    request = [e["lease"] for e in log if e["kind"]=="model_request"]
    require([g["action"] for g in grants]==["open"]+["observed","scheduled","accepted"]*3+["verified"]
            and [g["seq"] for g in grants]==list(range(len(grants)))
            and all(g["capacity"]==4 and not g["cancel"] for g in grants)
            and grants[-1]["sealed"] and grants[-1]["remaining"]==1 and grants[-1]["premise-count"]==3
            and request==[e["lease"] for e in log if e["kind"]=="model_reply"],
            "Missing inference grant or lease settlement")
    orders = [e["decision"] for e in log if e["kind"]=="order"]
    for i,(order,ticket,alias) in enumerate(zip(orders,request,["W1","W2","W2"],strict=True)):
        issued,closed = grants[2+3*i:4+3*i]
        require(order["issued"]==[dict(request=ticket,role=ticket[1])]
                and issued["issued"]==issued["busy"]==[[ticket[0],alias]]==[closed["receipt"]]
                and issued["remaining"]==closed["remaining"]==order["remaining"]==3-i
                and issued["idle"]==order["idle"]==3 and closed["idle"]==4 and not closed["busy"],
                "Unmatched request or free capacity")


def audit(root, *, check_host=False):
    uri = (root/"supply/supply.db").resolve(strict=True).as_uri()+"?mode=ro"
    with closing(sqlite3.connect(uri,uri=True)) as db:
        owners = dict(db.execute("SELECT id,detached FROM owners"))
        inventory = list(db.execute("SELECT name,owner,image,cid,removed FROM tools"))
        calls = dict(db.execute("SELECT id,owner FROM calls"))
    require(len(owners)==6 and set(owners.values())=={1} and len(calls)==5
            and len({row[3] for row in inventory})==len(inventory)==8,
            "Incomplete tool or account history")
    image, = {r[2] for r in inventory}
    task = sample(image)
    require(all(cid and removed==1 for _,_,_,cid,removed in inventory),"Unretired tool")
    tools = {cid:(token,name) for name,token,_,cid,_ in inventory}
    used, seen, wires = {}, set(), {}
    result = {}
    for client in clients():
        path = root/client.name
        work = path/"task"
        ddb = client.name=="ddb"
        clock,log = finished(path,task,client,LIMITS,inputs(),build=build)
        meta = inspect(path,None)
        owner = clock.pop("worker_owner")
        seen.add(owner)
        wires.update({r["id"]:owner for r in rows(path,"wire.jsonl")})
        for folder,kind in [(work,"collector"),(work/"grading","verifier")]:
            record = read(folder/"owner.json")
            cid = read(folder/"handle.json")["container"]
            require(cid in tools,"Unregistered tool")
            token,name = tools[cid]
            mounts = {dest for _,dest in record["mounts"]}
            native = not ddb and kind=="collector"
            require(record==dict(owner=token,name=name,kind=kind,image=image,mounts=record["mounts"])
                    and read(folder/"removed.json")==dict(owner=token,name=name)
                    and len(record["mounts"])==len(mounts)==(8 if native else 0)
                    and (not native or {"/bridge","/opt/autolith","/relay.py","/usr/bin/bwrap"}<=mounts),
                    "Unexpected mounts or tool registration")
            used[cid] = token
            seen.add(token)
        collector = read(work/"handle.json")["container"]
        require(log[0]["kind"]=="created" and log[0]["limits"]==dict(cpu=200000,period=100000,
                memory=8<<30,swap=0,pids=256),"Wrong collector budget")
        branches = {}
        for event in log:
            if "grants" in event:
                budget(event)
                require(event["containers"]["collector"]==collector,"Collector changed")
                for role,cid in event["containers"].items():
                    if role!="collector":
                        require(branches.setdefault(role,cid)==cid,"Replaced workspace")
        require(len(branches)==len(set(branches.values()))==clock["branches"]==(4 if ddb else 0)
                and sorted(branches)==sorted(e["role"] for e in log if e["kind"]=="released"),
                "Unbalanced tool lifetime")
        used.update({cid:owner for cid in branches.values()})
        def time_of(kind, index=0):
            return clock["offset"]+[e["seconds"] for e in log if e["kind"]==kind][index]
        if ddb:
            check_leases(work,log)
            clock.update(architect=time_of("model_request"),worker=time_of("model_request",1),
                         proof=time_of("verified"),receipts=meta["receipts"],startup=meta["opening"],
                         tool_start=time_of("launched"),tool_end=time_of("arrived"))
            require(clock["architect"]<clock["worker"]<clock["tool_start"] and
                    clock["tool_end"]<clock["proof"]<clock["submitted"],"Incorrect DDB dispatch")
        else:
            clock.update(tool_start=time_of("acp-tool"),tool_end=time_of("acp-tool",1))
        require(clock["admitted"]<clock["tool_start"]<clock["tool_end"]<clock["submitted"]
                and read(work/"control.json")==dict(verifier=read(path/"terminal.json")["verifier"],
                            received=clock["patch"],score=clock["reward"]),"Wrong tool or grade receipt")
        result[client.name] = dict(clock,**{k:meta[k] for k in ("calls","prompt","simulated",
                                                                 "tokenizer","dirty")})
    first,second = result.values()
    require(used=={cid:token for cid,(token,_) in tools.items()} and len(used)==8
            and seen==owners.keys() and wires==calls and first["start"]+first["wall"]<=second["start"]
            and first["patch"]==second["patch"] and first["reward"]==second["reward"]==1
            and (root/"ddb/task/model.patch").read_bytes()==(root/"autolith/task/model.patch").read_bytes()
            and read(root/"terminal.json")==dict(scripted=True,patch=first["patch"],clients=list(result)),
            "Mismatched assignments, terminals or ownership")
    if check_host:
        for cid,(_,name) in tools.items():
            for key in ("id="+cid,"name=^/"+name+"$"):
                require(not docker("ps","-aq","--no-trunc","--filter",key).strip(),"Unretired tool")
            require(not (Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope").exists(),"Active cgroup")
    return dict(clients=result,owners=len(owners),tools=len(tools),calls=len(calls))


def export(root, report, dest):
    dest.mkdir(mode=0o700)
    ddb,native = report["clients"].values()
    log = journal(root/"ddb/task/events.jsonl")
    events = [dict(e,seconds=e["seconds"]+ddb["offset"]) for e in log]
    project_events(events,dict(selection="left",pages=0),dest/"work.jsonl",
                   streams=True,programs={"allocation":RULE})
    for name,clock in [("work",ddb),("native",native)]:
        target = dest/(name+".jsonl")
        n = len(rows(dest,target.name)) if target.exists() else 0
        with target.open("a") as out:
            def emit(at,role,action,**fields):
                nonlocal n
                row = dict(type="workspace",seq=n,ms=round(at*1000),role=role,action=action,**fields)
                out.write(json.dumps(row,ensure_ascii=False)+"\n")
                n += 1
            if name=="native":
                emit(clock["admitted"],"collector","resize",native=True,roles=[],title="Autolith",
                     units=dict(collector=8),mode="Scripted")
                emit(clock["tool_start"],"collector","launched")
                emit(clock["tool_end"],"collector","observed")
            emit(clock["submitted"],"goal","submitted")
            emit(clock["through_removal"],"collector","released",units={})
            emit(clock["wall"],"goal","graded",grade=clock["reward"],
                 wall=round(1000*clock["wall"]),verifier=round(1000*clock["grading"]))
    stages = [
        ("admitted","Open task","Start supervision, connect the client and check the clean collector."),
        ("tool_start","To first tool","DDB opens Lain, prepares four workspaces and accepts a scripted policy. Autolith opens its ACP session. Both receive scripted replies."),
        ("tool_end","Tool observation","From the launch or in-progress event to the client’s result event. The two clients report tool boundaries differently."),
        ("submitted","Submit","Receive the observation, close the session and hand off the committed patch. DDB also checks and promotes the candidate."),
        ("through_removal","Collect and retire","Reap the solver, reconcile charges, collect the binary diff and retire the collector."),
        ("wall","Independent grade","Both fresh verifiers received the same 215 bytes. Both passed the isolation and byte checks.")]
    a = b = 0
    with (dest/"comparison.jsonl").open("x") as out:
        for i,(key,label,detail) in enumerate(stages):
            end,other = round(ddb[key]*1000),round(native[key]*1000)
            event = dict(type="phase",seq=i,label=label,detail=detail,ms=end,baseline=other,
                         duration=end-a,prior=other-b)
            if i==0:
                event.update(title="Task clocks",mode="Scripted",series=["Autolith","DDB"],
                             note="Synthetic patch · Scripted replies · No model generation")
            out.write(json.dumps(event,ensure_ascii=False)+"\n")
            a,b = end,other


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--check-host",action="store_true")
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    report = audit(args.root,check_host=args.check_host)
    if args.export:
        export(args.root,report,args.export)
    print(json.dumps(report,indent=2))
