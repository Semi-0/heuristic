"""Make one versioned baseline, before any client or private input exists."""
import argparse
from dataclasses import asdict
import os
from pathlib import Path
import subprocess
import time

from volume_image import VERIFY, solver_image
from scratch import check
from volumes import volume
from workspaces import create_workspace, inspect, limits, require, docker, retire_container
from check_grader import write
from pristine import Seed


def prepare(dest,tools,layout,task,layer):
    start = time.monotonic()
    dest.mkdir(mode=0o700)
    image = solver_image(task,layer)
    disk_path = dest/"base.ext4"
    with volume(dest,tools,layout["app"],save=disk_path) as disk:
        cid = create_workspace(image,8,300,scratch=layout,disk=disk)
        try:
            meta = inspect(cid)
            budget = limits(cid,8)
            require(meta["Image"]==image and len(meta["Mounts"])==1,"Unexpected preparation tool")
            before = time.monotonic()
            mounts = check(docker,cid,meta,layout,disk)
            copied = time.monotonic()-before
            actual = docker("exec",cid,"/bin/bash","-c",VERIFY,"check",task.base,timeout=140)
            trees = dict(s.split() for s in actual.decode().splitlines())
            require(trees==layer["trees"],"Pristine content mismatch")
        finally:
            retire_container(cid)
    subprocess.run(["e2fsck","-fn",disk_path],check=True,timeout=60)
    receipt = Seed(disk_path,image,layout["app"],Seed.measure(disk_path))
    details = asdict(receipt)
    del details["path"]
    write(dest/"sealed.json",dict(details,seconds=time.monotonic()-start,copy=copied,trees=trees,
          head=task.base,original=task.image,bytes=disk_path.stat().st_blocks*512,
          limits=budget,container=cid,mounts=mounts))
    return receipt


if __name__=="__main__":
    from fork_control import source,read
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("dest",type=Path)
    args = parser.parse_args()
    task,layer = source(args.root)
    policy = read(args.root/"storage/policy.json")
    print(prepare(args.dest,args.root/"volume/tools",policy["branch"]["worker"],task,layer))
