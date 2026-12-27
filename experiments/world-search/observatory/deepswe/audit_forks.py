"""Reconcile pristine setup controls with the independent grade. No solver or inference."""
import argparse
from contextlib import closing
import io
import json
from pathlib import Path
import sqlite3
import tarfile

from audit_finished import journal, verified
from audit_submission import audit as archived
from check_grader import digest, require
from fork_control import source
from pristine import Seed, admitted
from submission import Submission, verifier_inputs
from task_owner import VERIFIER_BYTES, read
from capture import Collector, EXACT
from scratch import DEV, MIB, PATHS, Scratch
from volume_image import solver_image
from volumes import TARGET, SPACE
from workspaces import docker


def reports(root):
    controls = archived(root.parent,root.parent/"adapter/prompts")
    require(controls==read(root/"controls.json"),"Changed archive")
    sizes = {}
    for row in controls:
        name = f'{row["pair"]:02d}-{row["mode"]}'
        folder = root.parent/"grading/results"/name
        if row["source"]=="raw":
            packet = (folder/"verify.bin").read_bytes()
        else:
            # The first SCC pair retained top-level reports only. This is
            # a size estimate for those reports, never a recovered wire.
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf,mode="w:",format=tarfile.GNU_FORMAT) as tar:
                tar.add(folder/"verifier",arcname=".")
            end = read(folder/"end.json")
            packet = (end["verifier"][:12]+"\n"+end["committed"]+"\n").encode()+buf.getvalue()
        sink = Collector(VERIFIER_BYTES)
        for i in range(0,len(packet),65536):
            sink.feed(packet[i:i+65536])
        require(packet==sink.result().complete(),"Report did not survive capture")
        sizes[name] = dict(bytes=len(packet),source=row["source"],reward=row["reward"])
    return sizes


def check_run(path,task,image,policy,seed,choice,inventory):
    branch = path.name!="single"
    cold = path.name=="cold"
    arm = "branch" if branch else "native"
    roles = policy["plan"]["roles"] if branch else []
    config = Scratch(**policy[arm])
    grants = config.partition(roles)
    require(read(path/"policy.json")==policy and sum(grants.values())==20480,"Changed policy")
    if not cold:
        require(read(path/"decision.json")==choice and admitted(choice,image,seed)==seed,"Wrong admission")
    log = journal(path/"lifetime.jsonl")
    stages = {e["action"]:e for e in log if e["action"] not in ("mounted","unmounted")}
    mount = {e["role"]:e for e in log if e["action"]=="mounted"}
    release = [(e["role"],e["device"]) for e in log if e["action"]=="unmounted"]
    opening = log[0]
    end = "interrupted" if cold else "closed"
    require([e["action"] for e in log]==["opening"]+["mounted"]*len(grants)+
            ["provisioned","collector","ready","isolated","recovered"]+
            ([] if cold else ["collected","removed"])+["unmounted"]*len(grants)+[end] and
            opening["task"]==task.identity() and opening["arm"]==arm and opening["solver"]==image
            and stages["ready"]["roles"]==list(grants)==list(mount)
            and len({m["device"] for m in mount.values()})==len(grants)
            and release==[(r,mount[r]["device"]) for r in reversed(grants)]
            and stages["recovered"]["branches"]==len(roles) and not list(path.glob("volume-*")),
            "Incomplete disk lifetime")
    fingerprints = stages["isolated"]["fingerprints"]
    require(fingerprints.keys()==grants.keys() and len(set(fingerprints.values()))==1
            and len(fingerprints["collector"])==64,"Mismatched dependency inventory")

    with closing(sqlite3.connect((path/"supply/supply.db").as_uri()+"?mode=ro",uri=True)) as db:
        require(not db.execute("SELECT id FROM calls").fetchall(),"Unexpected inference")
        owners = dict(db.execute("SELECT id,detached FROM owners"))
        tools = {cid:(name,owner,iid,removed) for cid,name,owner,iid,removed in
                 db.execute("SELECT cid,name,owner,image,removed FROM tools")}
    require(len(tools)==len(grants)+int(not cold) and set(owners.values())=={1}
            and len(owners)==(2 if cold else 3) and {v[1] for v in tools.values()}<=owners.keys()
            and len(owners.keys()-{v[1] for v in tools.values()})==int(not branch)
            and all(cid and v[3]==1 for cid,v in tools.items()) and not inventory.intersection(tools),
            "Unretired or reused tool")
    inventory.update(tools)

    def removed(folder,kind,iid,mounts):
        owner = read(folder/"owner.json")
        cid = read(folder/"handle.json")["container"]
        require(owner["image"]==iid and owner["mounts"]==mounts and owner["kind"]==kind
                and tools[cid]==(owner["name"],owner["owner"],iid,1)
                and read(folder/"removed.json")==dict(owner=owner["owner"],name=owner["name"]),
                "Missing retirement")
        return cid

    folder = path/"collector"
    cid = removed(folder,"collector",image,[[mount["collector"]["source"],TARGET]])
    events = journal(folder/"events.jsonl")
    require(stages["collector"]["cid"]==cid==events[-1]["container"]
            and events[-1]["kind"]==("aborted" if cold else "removed")
            and [e["role"] for e in events if e["kind"]=="mounts"]==list(grants)
            and [e["role"] for e in events if e["kind"]=="opened"]==roles
            and [e["role"] for e in events if e["kind"]=="released"]==roles,
            "Wrong collector or branch lifetime")
    live,seen,prior = {"collector":cid},{cid},{}
    for e in events:
        role,kind = e["role"],e["kind"]
        require(prior.get(role)==e["after"],"Broken causal chain")
        prior[role] = e["id"]
        if kind=="mounts":
            m,values = mount[role],e["mounted"]
            spec = config.collector if role=="collector" else config.worker
            caps = {"/dev":DEV,**{v:spec[k] for k,v in PATHS.items() if k!="app"}}
            fs,total,free,device = values[SPACE]
            require(set(values)==set(caps)|{"/",TARGET,SPACE} and values["/"]==values[TARGET]==["ro",0,0]
                    and all(values[k][:2]==["tmpfs",n*MIB] for k,n in caps.items())
                    and fs=="fuse.fuse2fs" and device==m["device"]
                    and 0<free<=total==m["capacity"]<=spec["app"]*MIB
                    and e["mib"]==grants[role]==m["mib"]+sum(caps.values())
                    and m.get("baseline")== (None if cold else image),"Wrong disk observation")
        if kind=="opened":
            worker = e["containers"][role]
            require(worker not in seen and role not in live,"Repeated worker")
            seen.add(worker)
            live[role] = worker
        if kind=="released":
            del live[role]
        if "grants" in e:
            sizes = {r:grants[r] for r in live}
            reserved = {r:m["mib"] for r,m in mount.items() if r not in live}
            free = config.limit-sum(sizes.values())-sum(reserved.values())
            require(live==e["containers"] and live.keys()==e["grants"].keys() and free>=0 and
                    e["scratch"]==dict(mib=sizes,reserved=reserved,free=free) and
                    sum(g["units"] for g in e["grants"].values())<=8,"Workspace overdraw")
            for g in e["grants"].values():
                n = g["units"]
                require(0<n<=8 and g==dict(units=n,cpu=25000*n,period=100000,memory=n<<30,
                                             swap=0,pids=n*32),"Unexpected grant")
    require(live=={"collector":cid} and len(seen)==len(grants)
            and all(tools[c][2]==image for c in seen),"Unaccounted workspace")
    result = dict(seconds={k:e["seconds"] for k,e in stages.items()},end=end,
                  dependencies=fingerprints["collector"],workspaces=len(grants))
    grading = folder/"grading"
    if cold:
        require(not grading.exists() and not (folder/"submission.json").exists()
                and "Kernel resource limit disagrees with grant" in (path.parent/"cold-branch.log").read_text(),
                "Lost initial collection failure")
        return result
    receipt = Submission(**read(folder/"submission.json"))
    receipt.check(task)
    require(receipt.producer==cid and not receipt.dirty and receipt.head==task.base and
            receipt.patch==digest(b"")==stages["collected"]["digest"] and
            (folder/"model.patch").read_bytes()==b"" and
            read(folder/"retired.json")==dict(producer=cid,patch=receipt.patch),"Changed base")
    removed(grading,"verifier",task.image,[])
    if branch:
        require(not (grading/"grade.json").exists() and not (grading/"verify.bin").exists()
                and f"received 14336078 bytes, kept {EXACT}" in (path.parent/"shared-negative.log").read_text(),
                "Lost incomplete capture")
        result["interruption"] = "incomplete verifier archive"
    else:
        tests = verifier_inputs(path.parent.parent/"grading",task)
        grade = verified(folder,task,receipt,tests)
        result["wire"] = (grading/"verify.bin").stat().st_size
        require(EXACT<result["wire"]<=VERIFIER_BYTES and grade["score"]["reward"]==0 and
                read(grading/"verifier/reward.json")==read(path.parent.parent/"grading/results/01-base/verifier/reward.json"),
                "Unexpected clean grade")
        result.update(grade=grade["score"],grading=grade["seconds"])
    return result


def audit(root,host=False):
    task,layer = source(root.parent)
    require(layer["original"]==task.image and layer["head"]==task.base and task.name in layer["tasks"],
            "Wrong assignment")
    image = solver_image(task,layer) if host else layer["image"]
    policy = read(root.parent/"storage/policy.json")
    seal = read(root/"base/sealed.json")
    seed = Seed.load(root/"base")
    require(seed.image==image and seal["original"]==task.image and seal["head"]==task.base and
            seal["trees"]==layer["trees"] and seed.mib==policy["branch"]["worker"]["app"] and
            seed.path.stat().st_size==seed.mib*MIB and Seed.measure(seed.path)==seed.digest and
            0<seal["copy"]<seal["seconds"] and "Pass 5:" in (root/"seal.log").read_text(),
            "Invalid seal")
    choices = read(root/"base/admission.json")
    require(choices==dict(selected=dict(method="fork",source=image),
                          **{k:dict(method="copy") for k in ("open","small","wrong","declined")}),
            "Unexpected policy decision")
    inventory = {seal["container"]}
    runs = {name:check_run(root/name,task,image,policy,seed,choices["selected"],inventory)
            for name in ("cold","shared","single")}
    require(len({x["dependencies"] for x in runs.values()})==1 and len(inventory)==14,
            "Dependency or container count mismatch")
    if host:
        current = set(docker("ps","-aq","--no-trunc").decode().split())
        require(not inventory.intersection(current) and str(root) not in Path("/proc/self/mountinfo").read_text(),
                "Remaining tool or mount")
    cold,warm = [runs[name]["seconds"]["ready"] for name in ("cold","shared")]
    admission = float((root/"lain-seconds").read_text())
    first = seal["seconds"]+admission+warm
    require(0<admission and warm>0 and cold>0,"Invalid clock")
    return dict(runs=runs,containers=len(inventory),calls=0,seal=seal["seconds"],admission=admission,
                first=first,saved=cold-first,percent=100*(1-first/cold),controls=reports(root))


def export(root,dest,result):
    dest.mkdir(mode=0o700)
    def save(name,rows):
        with (dest/(name+".jsonl")).open("x") as out:
            for i,row in enumerate(rows):
                print(json.dumps(dict(seq=i,**row),ensure_ascii=False),file=out)
    src = (Path(__file__).resolve().parents[1]/"scratch.lain").read_text()
    cold,shared = [result["runs"][k]["seconds"] for k in ("cold","shared")]
    prep = result["seal"]+result["admission"]
    phases = []
    a = b = 0
    def phase(label,detail,left,right):
        nonlocal a,b
        x,y = round(left*1000),round(right*1000)
        phases.append(dict(type="phase",label=label,detail=detail,baseline=x,ms=y,prior=x-a,duration=y-b))
        a,b = x,y
    phase("Prepare clean copy","Create and check one clean source, then unmount it.",0,result["seal"])
    phase("Admit in Lain","Include one cold policy evaluation before reuse.",0,prep)
    phase("Provision disks","Give each workspace its own bounded filesystem.",cold["provisioned"],prep+shared["provisioned"])
    phase("Open collector","Check the pinned commit and collector limits.",cold["collector"],prep+shared["collector"])
    phase("Open four branches","Stop at readiness. The separate-copy control later failed during collection.",
          cold["ready"],prep+shared["ready"])
    phases[0].update(mode="Offline",title="Workspace setup",series=["Separate copies","First use"],
                     note="SCC · Five workspaces. First use sums three measured intervals. No solver or inference.",
                     source=src)
    save("timing",phases)
    workspace = []
    for row in journal(root/"shared/collector/events.jsonl"):
        if row["kind"] not in ("resize","opened","released","removed"):
            continue
        workspace.append(dict(type="workspace",action=row["kind"],role=row["role"],
                              units={k:g["units"] for k,g in row.get("grants",{}).items()},
                              ms=round(1000*row["seconds"])))
    workspace[0].update(mode="Offline",roles=read(root/"shared/policy.json")["plan"]["roles"],
                        source=src,title="Grants during reuse")
    save("work",workspace)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--check-host",action="store_true")
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    data = audit(root,args.check_host)
    if args.export:
        export(root,args.export,data)
    print(json.dumps(data,indent=2))
