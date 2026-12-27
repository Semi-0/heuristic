"""Recheck compatibility receipts and bind each image to its original assignment."""
import argparse
import json
from pathlib import Path
import re
from types import SimpleNamespace

from volume_image import BUILDS, MIB, pinned, recipe, require, solver_image
from workspaces import docker


def audit(root,host=False):
    inventory = json.loads(pinned(root.parent/"builds/inventory.json",BUILDS))
    data = {}
    seen = set()
    for i,entry in enumerate(inventory["images"],1):
        source, = [p for p in root.glob("*/"+str(i)+"/receipt.json")]
        receipt = json.loads(source.read_bytes())
        image = receipt["image"]
        require(receipt["tasks"]==entry["tasks"] and image==(source.parent/"image.id").read_text().strip()
                and image!=receipt["original"]==entry["iid"] and receipt["head"]==entry["base"]
                and receipt["limits"]==dict(cpu=25000,period=100000,memory=1<<30,swap=0,pids=32)
                and receipt["container"] not in seen and receipt["copy"]>0
                and receipt["copy"]+receipt["preparation"]<receipt["wall"]
                and (source.parent/"Dockerfile").read_text()==recipe(entry,1000,1000),
                "Wrong identity, limits, clock or recipe")
        seen.add(receipt["container"])
        fs,ceiling,free,device = receipt["measured"]
        require(fs=="fuse.fuse2fs" and device>0 and 0<receipt["remaining"]<free<=ceiling<=3640*MIB
                and not list(source.parent.glob("volume-*")),"Disk mismatch")
        recipe_text = (root.parent/"native"/entry["tasks"][0]/"Dockerfile").read_text()
        expected = {"project"}
        if "RUN go mod download" in recipe_text:
            expected.add("go")
        if "RUN cargo fetch" in recipe_text:
            expected.add("cargo")
        require(receipt["trees"].keys()==expected and
                all(re.fullmatch("[a-f0-9]{64}",v) for v in receipt["trees"].values()),
                "Missing project or cache check")
        for task in entry["tasks"]:
            require(task not in data,"Repeated assignment")
            if host:
                binding = SimpleNamespace(name=task,image=entry["iid"],base=entry["base"])
                require(solver_image(binding,receipt)==image,"Host image mismatch")
            data[task] = dict(receipt=str(source.relative_to(root)),image=image,copy=receipt["copy"],
                              remaining_mib=round(receipt["remaining"]/MIB,1),checked=sorted(expected))
    require(len(data)==10 and len({d["image"] for d in data.values()})==9,"Incomplete image set")
    if host:
        require(not seen.intersection(docker("ps","-aq","--no-trunc").decode().splitlines()) and
                not any((Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope").exists() for cid in seen)
                and not list(root.rglob("volume-*/scratch.ext4")) and
                str(root) not in Path("/proc/self/mountinfo").read_text(),"Unretired probe")
    return data


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--check-host",action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(args.root,args.check_host),indent=2))
