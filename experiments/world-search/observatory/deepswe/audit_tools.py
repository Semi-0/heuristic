"""Replay workspace and binary visibility receipts. No Docker starts, agents or task tests."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from audit_finished import journal
from audit_layers import audit as layers
from audit_race import budget
from check_grader import digest
from tool_matrix import checker,script
from tool_facts import NAMES
from tool_sources import inputs,folder,read,require
from pristine import Seed, admitted
from scratch import DEV, MIB, PATHS, Scratch
from volumes import SPACE, TARGET
from workspaces import docker


def outcome(raw):
    output,sep,status = raw.rpartition(b"\nexit=")
    require(sep and status.strip().isdigit() and status.strip()==str(int(status)).encode(),
            "Invalid tool exit")
    header,_,details = output.partition(b"\n")
    tools = json.loads(header)
    require(isinstance(tools,dict) and set(tools)==set(NAMES.split())
        and all(x is None or isinstance(x,str) and x.startswith("/") for x in tools.values()),
        "Invalid binary manifest")
    code = int(status)
    require((code==0)==details.endswith(b"toolchain-ok\n"),"Unconfirmed command completion")
    return dict(passed=code==0,exit=code,tools=tools,output=digest(raw))


def tools_db(dest,images):
    with closing(sqlite3.connect((dest/"supply/supply.db").as_uri()+"?mode=ro",uri=True)) as db:
        require(not db.execute("SELECT id FROM calls").fetchall(),"Unexpected inference")
        owners = dict(db.execute("SELECT id,detached FROM owners"))
        inventory = list(db.execute("SELECT cid,name,owner,image,removed FROM tools"))
    require(len(owners)==3*images and set(owners.values())=={1} and {r[2] for r in inventory}==owners.keys()
            and len(inventory)==len({r[1] for r in inventory})==len({r[0] for r in inventory})==6*images
            and all(cid and retired==1 for cid,_,_,_,retired in inventory),"Incomplete tool retirement")
    return {cid:(name,token,image) for cid,name,token,image,_ in inventory}


def inspect(path,subject,layer,policy,check,inventory,seen,*,project_go=False):
    native = path.name=="native"
    roles = [] if native else policy["plan"]["roles"]
    disks = journal(path/"disks.jsonl")
    log = journal(path/"events.jsonl")
    disk = {e["role"]:{k:e[k] for k in ("source","device","capacity","mib","baseline")}
            for e in disks if e["action"]=="mounted"}
    layout = Scratch(**policy[path.name],volumes=disk)
    sizes = layout.partition(roles)
    require([e["action"] for e in disks]==["opening"]+["mounted"]*len(sizes)+["ready","retired"]+
            ["unmounted"]*len(sizes)+["closed"] and disks[0]["image"]==layer["image"] and
            disks[0]["base"]==subject.base and disks[0]["tasks"]==layer["tasks"] and
            list(sizes)==list(disk) and sum(sizes.values())==20480 and
            [(e["role"],e["device"]) for e in disks if e["action"]=="unmounted"]==
            [(r,disk[r]["device"]) for r in reversed(disk)] and not list(path.glob("volume-*")),
            "Incorrect disk lifecycle")
    cid = read(path/"handle.json")["container"]
    owner = read(path/"owner.json")
    require(owner["image"]==layer["image"] and inventory[cid]==(owner["name"],owner["owner"],owner["image"])
            and [disk["collector"]["source"],TARGET] in owner["mounts"] and
            len(owner["mounts"])==(9 if native else 1) and owner["kind"]=="collector" and
            read(path/"removed.json")==dict(owner=owner["owner"],name=owner["name"]) and
            log[-1]["kind"]=="removed" and log[-1]["container"]==cid,"Invalid collector")
    by_kind = lambda k:[e for e in log if e["kind"]==k]
    require([e["role"] for e in by_kind("mounts")]==list(sizes) and
            [e["role"] for e in by_kind("opened")]==roles and
            [e["role"] for e in by_kind("released")]==roles and
            [e["base"] for e in by_kind("clean")]==[subject.base],"Missing opening or release")
    previous,ids = {},{"collector":cid}
    live = {"collector":8}
    for e in log:
        role = e["role"]
        require(previous.get(role)==e["after"],"Broken role history")
        previous[role] = e["id"]
        if e["kind"]=="mounts":
            v = layout.volume(role)
            grant = layout.collector if role=="collector" else layout.worker
            tmp = {"/dev":DEV,**{v:grant[k] for k,v in PATHS.items() if k!="app"}}
            m = e["mounted"]
            require(v.baseline==layer["image"] and set(m)==set(tmp)|{"/",TARGET,SPACE} and
                    m["/"]==m[TARGET]==["ro",0,0] and m[SPACE][:2]==["fuse.fuse2fs",v.capacity] and
                    m[SPACE][-1]==v.device and 0<m[SPACE][2]<=v.capacity and
                    all(m[p][:2]==["tmpfs",n*MIB] for p,n in tmp.items()) and
                    sizes[role]==e["mib"]==sum(tmp.values())+v.mib,"Changed mount or capacity")
        if "grants" in e:
            live = budget(e)
            for r,value in e["containers"].items():
                require(ids.setdefault(r,value)==value,"Changed container")
            held = {r:v["mib"] for r,v in disk.items() if r not in live}
            active = {r:sizes[r] for r in live}
            free = layout.limit-sum(held.values())-sum(active.values())
            require(free>=0 and e["scratch"]==dict(mib=active,reserved=held,free=free),"Disk overdraw")
        if e["kind"]=="build":
            expected = {"collector":8} if native else dict.fromkeys(roles,policy["plan"]["units"])
            if not native:
                expected.update({"collector":check["primary"],check["id"]:check["units"]})
            require(live==expected and role==("collector" if native else check["id"]),"Different check grant")
    require(ids.keys()==sizes.keys() and len(set(ids.values()))==len(sizes)
            and not seen.intersection(ids.values()) and all(inventory[k][2]==layer["image"] for k in ids.values()),
            "Reused tool or image mismatch")
    seen.update(ids.values())
    result = read(path/"result.json")
    build, = by_kind("build")
    observed, = by_kind("observed")
    n = 8 if native else check["units"]
    output = outcome((path/"output.log").read_bytes())
    require(build["script"]==digest(script(subject,project_go=project_go).encode()) and
            build["limits"]==dict(cpu=25000*n,period=100000,pids=32*n,swap=0,memory=n<<30)
            and build["container"]==ids[build["role"]]==result["container"] and
            result==dict(output,elapsed=observed["elapsed"],container=build["container"],units=n,wall=result["wall"])
            and all(observed[k]==output[k] for k in ("exit","passed","output"))
            and build["role"]==observed["role"] and 0<observed["elapsed"]<=observed["seconds"]-build["seconds"]
            and log[-1]["seconds"]<=disks[-1]["seconds"]<=result["wall"],"Wrong tool observation")
    return result


def audit(root,host=False):
    require(layers(root.parent/"volume",host)==read(root.parent/"volume/assignments.json"),
            "Wrong assignment catalog")
    policy = read(root.parent/"storage/policy.json")
    check = checker(root)
    dest = root/"matrix"
    inventory = tools_db(dest,9)
    choices = read(root/"choices.json")
    observations = read(root/"sources/observations.json")
    terminal = read(dest/"terminal.json")
    require(len(choices)==len(observations)==9,"Missing decision")
    rows,results,seen,makers = [],{},set(),set()
    for i,subject,layer in inputs(root.parent):
        path = folder(root,i)
        seal = read(path/"sealed.json")
        choice = choices[i-1]
        seed = admitted(choice,layer["image"],Seed.load(path))
        require(seed and Seed.measure(seed.path)==seed.digest and seal["head"]==subject.base and
                seal["trees"]==layer["trees"] and seal["original"]==subject.image and
                seed.mib==policy["branch"]["worker"]["app"] and seal["seconds"]>seal["copy"]>0
                and not list(path.glob("volume-*")) and observations[i-1]==
                dict(number=i,source=seed.image,requested=layer["image"],required=seed.mib,
                     smallest=seed.mib,sealed=True),"Bad source, observation or decision")
        makers.add(seal["container"])
        pair = {}
        for arm in ("branch","native"):
            key = f"{i}/{arm}"
            result = inspect(dest/key,subject,layer,policy,check,inventory,seen)
            pair[arm] = result
            results[key] = result["passed"]
        same = pair["branch"]["tools"]==pair["native"]["tools"]
        rows.append(dict(number=i,tasks=layer["tasks"],preparation=seal["seconds"],bytes=seal["bytes"],
                         reused=i==1,same_paths=same,**pair))
    require(len(makers)==9 and seen==inventory.keys() and not seen.intersection(makers)
            and results==terminal["outcomes"] and
            sum(r[k]["wall"] for r in rows for k in ("branch","native"))<=terminal["seconds"],
            "Incomplete matrix")
    additional = {}
    project = root/"project-go"
    if project.exists():
        extra = tools_db(project,1)
        i,task,layer = list(inputs(root.parent))[7]
        require(i==8 and task.name.startswith("ytt-") and not seen.intersection(extra),"Unexpected project toolchain")
        for arm in ("branch","native"):
            path = project/str(i)/arm
            rec = inspect(path,task,layer,policy,check,extra,seen,project_go=True)
            require(rec["tools"]==rows[i-1][arm]["tools"],"Changed tool location")
            additional[arm] = rec
            if rec["passed"]:
                require(b"go version go1.25.7 linux/arm64" in (path/"output.log").read_bytes(),
                        "Unexpected compiler selection")
        end = read(project/"terminal.json")
        require(end["outcomes"]=={f"8/{k}":v["passed"] for k,v in additional.items()} and
                sum(r["wall"] for r in additional.values())<=end["seconds"],"Incorrect follow-up receipt")
        additional["seconds"] = end["seconds"]
        inventory.update(extra)
    builds = [Counter(s for s in (dest/"9"/arm/"output.log").read_text().splitlines()
                      if s.strip().startswith("Compiling ")) for arm in ("branch","native")]
    require(builds[0]==builds[1] and builds[0],"Different Rust compilation sets")
    if host:
        current = docker("ps","-a","--no-trunc","--format","{{.ID}} {{.Names}}").decode().split()
        require(not set(current).intersection(seen|makers|{r[0] for r in inventory.values()})
                and not any((Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope").exists() for cid in seen|makers)
                and str(root) not in Path("/proc/self/mountinfo").read_text(),"Residual tool or disk")
    return dict(rows=rows,seconds=terminal["seconds"],passed=sum(results.values()),project_go=additional,
                same_paths=sum(r["same_paths"] for r in rows),rust_compilations=builds[0].total(),
                admission=float((root/"lain-seconds").read_text()),containers=len(seen),calls=0)


def export(report,path):
    path.mkdir(mode=0o700)
    titles = dict(anko="Anko",scc="SCC",ytt="ytt",httpx="HTTPX",gql="gql",optique="Optique",
                  obsidian="Obsidian Linter",csstree="CSSTree",wasmi="Wasmi")
    rows = list(report["rows"])
    if report["project_go"]:
        rows.append(dict(tasks=["cached"],same_paths=rows[7]["same_paths"],**report["project_go"]))
        titles.update(ytt="ytt (base Go)",cached="ytt (cached Go)")
    for key,label in (("elapsed","Tool time"),("wall","With workspace setup")):
        total = [0,0]
        with (path/(key+".jsonl")).open("x") as out:
            for i,r in enumerate(rows):
                family = r["tasks"][0].split("-")[0]
                arms = (r["branch"],r["native"])
                delta = [round(1000*arm[key]) for arm in arms]
                total = [a+b for a,b in zip(total,delta)]
                status = " · ".join(name+(" passed" if arm["passed"] else f' exited {arm["exit"]}')
                                    for name,arm in zip(("DDB layout","Native layout"),arms))
                detail = status+(". Same tool paths." if r["same_paths"] else ". Different tool paths.")
                if family=="ytt" and report["project_go"]:
                    detail+=" The base compiler is 1.25.5. The project requires at least 1.25.7."
                if family=="cached":
                    detail+=" Both layouts selected Go 1.25.7 from the local cache."
                row = dict(seq=i,type="phase",label=titles[family],detail=detail,
                           baseline=total[0],ms=total[1],prior=delta[0],duration=delta[1])
                if not i:
                    row.update(title=label,mode="Offline",series=["DDB layout","Native layout"],
                               note="Nine images · One CPU for the DDB check, two for native. No agents. Totals exclude preparing shared sources.")
                print(json.dumps(row,ensure_ascii=False),file=out)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--check-host",action="store_true")
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    data = audit(args.root.resolve(),args.check_host)
    if args.export:
        export(data,args.export)
    print(json.dumps(data,indent=2))
