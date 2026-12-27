"""Prepare immutable input files for paired tool probes without loading task text."""
import argparse
import json
import os
from pathlib import Path
from types import SimpleNamespace
import time

from volume_image import BUILDS, pinned, require
from seal_workspace import prepare
from task_owner import read
from check_grader import write
from pristine import Seed


def inputs(root):
    inventory = json.loads(pinned(root/"builds/inventory.json",BUILDS))
    assignments = read(root/"volume/assignments.json")
    require(len(inventory["images"])==9 and len(assignments)==10,"Wrong inventory")
    for number,entry in enumerate(inventory["images"],1):
        name = entry["tasks"][0]
        layer = read(root/"volume"/assignments[name]["receipt"])
        require(layer["original"]==entry["iid"] and layer["head"]==entry["base"]
                and layer["tasks"]==entry["tasks"] and
                all(assignments[t]["image"]==layer["image"] for t in entry["tasks"]),
                "Changed image binding")
        subject = SimpleNamespace(name=name,image=entry["iid"],base=entry["base"],collect_seconds=0)
        yield number,subject,layer


def folder(path,i):
    # Reuse the previously checked clean SCC source, never a candidate fork.
    return path.parent/"forks/base" if i==1 else path/"sources"/str(i)


def sources(root):
    dest = root/"sources"
    dest.mkdir(mode=0o700)
    start = time.monotonic()
    policy = read(root.parent/"storage/policy.json")
    grant = policy["branch"]["worker"]
    smallest = min(grant["app"],policy["branch"]["collector"]["app"],policy["native"]["collector"]["app"])
    records = []
    for i,subject,layer in inputs(root.parent):
        path = folder(root,i)
        if i!=1:
            prepare(path,root.parent/"volume/tools",grant,subject,layer)
        info = read(path/"sealed.json")
        seed = Seed.load(path)
        require(seed.image==layer["image"] and seed.digest==Seed.measure(seed.path)
                and info["trees"]==layer["trees"] and info["head"]==subject.base and
                info["original"]==subject.image,"Invalid clean source")
        records.append(dict(number=i,source=seed.image,requested=layer["image"],required=seed.mib,
                            smallest=smallest,sealed=True))
        print(i,subject.name,round(time.monotonic()-start,3),flush=True)
    write(dest/"observations.json",records)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    sources(parser.parse_args().directory.resolve())
