"""Read the three lifetime controls and any separate saved-patch grade."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from owner_control import inputs, payload
from submission import Submission, digest, grade, require
from task_input import Task
from task_owner import read, reconcile
from workspaces import docker


def audit(root, *, check_host=False):
    control = root/"control"
    tools = {}
    owners = set()
    for path in [control,root/"saved"]:
        if not path.exists():
            continue
        uri = (path/"supply/supply.db").resolve(strict=True).as_uri()+"?mode=ro"
        with closing(sqlite3.connect(uri,uri=True)) as db:
            require(not db.execute("SELECT id FROM calls").fetchall(),"Unexpected inference")
            for token,detached in db.execute("SELECT * FROM owners"):
                require(detached==1 and token not in owners,"Owner still attached or repeated")
                owners.add(token)
            for name,token,image,cid,removed in db.execute("SELECT * FROM tools"):
                require(removed==1 and token in owners and cid and cid not in tools,"Unretired tool")
                tools[cid] = (name,token,image)

    used = set()
    def physical(folder, kind):
        entry = read(folder/"owner.json")
        cid = read(folder/"handle.json")["container"]
        name,token,image = tools[cid]
        require(entry==dict(name=name,owner=token,image=image,kind=kind,mounts=entry["mounts"])
                and read(folder/"removed.json")==dict(owner=token,name=name)
                and cid not in used,"Retirement mismatch")
        used.add(cid)
        return cid,entry["mounts"]

    report = {}
    for mode,code in (("branch",73),("mounted",-9),("release",0)):
        path = control/mode
        meta = read(path/"terminal.json")
        task = Task(**read(path/"request.json")["task"])
        require(task.number==0 and task.name=="owner-loss-control" and meta["task"]==task.identity(),
                "Wrong control")
        work = path/"task"
        probe = read(work/"probe.json")
        events = [json.loads(row) for row in (path/"lifecycle.jsonl").read_text().splitlines()]
        expected = ["opening","connected","admitted","exit","branches-retired"]
        expected.extend(["settled"] if code else ["handoff","settled","grading"])
        stamps = [r["seconds"] for r in events]
        cid,mounts = physical(work,"collector")
        require([r["kind"] for r in events]==expected and stamps==sorted(stamps)
                and 0<=stamps[0]<stamps[-1]<=meta["wall"] and events[3]["code"]==code
                and events[1]["owner"] in owners and cid==probe["cid"]==events[2]["container"]
                and task.image==tools[cid][2] and events[4]["count"]==int(mode=="branch")
                and bool(mounts)==(mode=="mounted"),"Invalid lifetime chain")
        if mode=="branch":
            peer = probe["worker"]
            require(probe["busy"] and tools[peer][1:]==(events[1]["owner"],task.image)
                    and probe["limits"]["memory"]==2<<30 and peer not in used,"Missing live branch")
            used.add(peer)
        if mode=="mounted":
            targets = {dst for src,dst in mounts}
            require({"/bridge","/opt/autolith","/relay.py","/usr/bin/bwrap"}<=targets,
                    "Missing mounted client resources")
        settlement = events[-1 if code else -2]
        require(settlement["balance"]==read(path/"balance.json") and settlement["balance"]["calls"]==0,
                "Unexpected charges")
        reconcile(settlement["balance"],settlement["charges"],path/"meter.jsonl")
        row = report[mode] = dict(exit=code,status=meta["status"],wall=meta["wall"],
            mounts=len(mounts),after_exit=meta["wall"]-stamps[3])
        if code:
            require(meta["status"]=="interrupted" and not (path/"handoff.json").exists()
                    and not any((work/f).exists() for f in ("model.patch","retired.json","grading","submission.json")),
                    "False handoff")
        else:
            receipt = Submission(**read(work/"submission.json"))
            receipt.check(task)
            require(receipt.dirty and receipt.producer==cid and receipt.patch==meta["patch"]==
                    probe["patch"]==digest((work/"model.patch").read_bytes()) and
                    read(work/"retired.json")==dict(producer=cid,patch=receipt.patch) and
                    0<meta["submitted"]<meta["through_removal"]<=meta["wall"],"Patch mismatch")
            row.update(patch=receipt.patch,submitted=meta["submitted"],collection=meta["collection"])
            separate = meta["status"]=="interrupted"
            folder = root/"saved" if separate else work
            if separate:
                require(meta["reason"]=="KeyError" and meta["phase"]=="grading" and
                        not list((work/"grading").iterdir()) and "reward" not in meta and
                        all((work/f).read_bytes()==(folder/f).read_bytes() for f in
                            ("model.patch","submission.json","retired.json")),"Unbound saved patch")
            dest = folder/"grading"
            vid,verifier_mounts = physical(dest,"verifier")
            proof,grade_row = read(dest/"verify.json"),read(dest/"grade.json")
            raw = (dest/"verify.bin").read_bytes()
            test = inputs()
            source = grade(json.loads(test["config.json"]),dest/"verifier")
            require(not verifier_mounts and vid!=cid and tools[vid][2]==task.image and
                    proof["exit"]==0 and proof["input_sha256"]==digest(payload(test,(work/"model.patch").read_bytes()))
                    and proof["output_sha256"]==digest(raw) and raw.split(b"\n",2)[:2]==
                    [vid[:12].encode(),receipt.patch.encode()] and grade_row["patch"]==receipt.patch
                    and grade_row["producer"]==cid[:12] and grade_row["verifier"]==vid[:12]
                    and grade_row["score"]==source and source["reward"]==1,"Verifier mismatch")
            if separate:
                saved = read(folder/"independent.json")
                require(saved["patch"]==receipt.patch and saved["score"]==source and
                        saved["source"]=="control/release","Wrong independent grade")
                row["separate_wall"] = saved["wall"]
            else:
                require(meta["reward"]==1,"Lost primary grade")
            row.update(separate=separate,reward=source["reward"])
    require(len(used)==len(tools)==5,"Unexpected tool count")
    if check_host:
        for cid,(name,*_) in tools.items():
            for key in ("id="+cid,"name=^/"+name+"$"):
                require(not docker("ps","-aq","--no-trunc","--filter",key).strip(),"Live owned container")
            require(not (Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope").exists(),"Active cgroup")
    return dict(observed=report,owners=len(owners),tools=len(tools),calls=0)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    parser.add_argument("--check-host",action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(args.path,check_host=args.check_host),indent=2))
