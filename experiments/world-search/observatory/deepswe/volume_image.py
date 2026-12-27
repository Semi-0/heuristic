"""Offline compatibility layers for pinned solver images, separate from the verifier.

Checks only archive integrity, filesystem access and Git status. No solver,
task instructions, test commands, model or grader are opened.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from check_grader import BUILDS, pinned, require
from scratch import MIB, check
from volumes import volume
from workspaces import create_workspace, docker, inspect, limits, retire_container

# Normalize ownership and timestamps only. Hash file names, contents, modes,
# hard links and symlinks before the move and after copying into the user disk.
HASH = r'''
set -euo pipefail
tree() {
    tar --sort=name --format=gnu --owner=0 --group=0 --numeric-owner --mtime=@0 -C "$1" -cf - . |
        sha256sum | cut -d' ' -f1
}
'''
PREPARE = HASH + r'''
test -d /app/.git && test ! -L /app
test ! -e /opt/lain-source
mkdir /opt/lain-cache
tree /app > /opt/lain-project.sha256
mv /app /opt/lain-source
ln -s /workspace/space/project /app
chmod 711 /root
if test -d /root/go/pkg/mod; then
    tree /root/go > /opt/lain-go.sha256
    cp -a /root/go /opt/lain-cache/go
fi
if test -d /root/.cargo/registry; then
    tree /root/.cargo/registry > /opt/lain-cargo.sha256
    mkdir /opt/lain-cache/cargo
    cp -a /root/.cargo/registry /opt/lain-cache/cargo/
fi
chown -hR "$1" /opt/lain-source /opt/lain-cache
'''
VERIFY = HASH + r'''
test "$(id -u)" != 0
test "$(ls /sys/class/net)" = lo
test -w /app
verify_tree() {
    result=$(tree "$2")
    test "$result" = "$(cat /opt/lain-"$1".sha256)"
    printf '%s %s\n' "$1" "$result"
}
verify_tree project /app
if test -e /opt/lain-go.sha256; then verify_tree go "$GOPATH"; fi
if test -e /opt/lain-cargo.sha256; then verify_tree cargo "$CARGO_HOME/registry"; fi
cd /app
test "$(git rev-parse HEAD)" = "$1"
test -z "$(git remote)"
test -z "$(git -c core.fsmonitor=false status --porcelain)"
test -w .git/objects
'''


def recipe(entry,uid,gid):
    require(re.fullmatch(r"localhost/lain-deepswe-arm64/[a-z0-9-]+:[a-z0-9-]+",entry["local_tag"])
            and re.fullmatch("sha256:[0-9a-f]{64}",entry["iid"])
            and type(uid) is type(gid) is int and min(uid,gid)>0,"Wrong image or identity")
    cmd = json.dumps(["/bin/bash","-c",PREPARE,"prepare",f"{uid}:{gid}"])
    return f'FROM {entry["local_tag"]}\nWORKDIR /\nRUN {cmd}\n'


def solver_image(task,receipt):
    """Bind the host's probe to this assignment. Keep task.image for grading."""
    image = receipt["image"]
    require(task.image==receipt["original"]!=image and task.base==receipt["head"]
            and task.name in receipt["tasks"] and re.fullmatch("sha256:[0-9a-f]{64}",image)
            and re.fullmatch("[0-9a-f]{64}",receipt["trees"]["project"])
            and receipt["remaining"]>0,"Mismatched workspace receipt")
    original,layer = json.loads(docker("image","inspect",task.image,image))
    require(original["Id"]==task.image and layer["Id"]==image
            and original["RootFS"]["Layers"]==layer["RootFS"]["Layers"][:-1]
            and layer["Architecture"]==original["Architecture"]=="arm64"
            and not layer["Config"].get("Volumes") and layer["Config"]["WorkingDir"]=="/",
            "Unverified workspace image")
    return image


def prepare(entry,path):
    tag = entry["local_tag"]
    text = recipe(entry,os.getuid(),os.getgid())
    (path/"Dockerfile").write_text(text)
    original, = json.loads(docker("image","inspect",tag))
    require(original["Id"]==entry["iid"] and original["Architecture"]=="arm64"
            and not original["Config"].get("Volumes") and not original["Config"].get("OnBuild"),
            "Unexpected base image")
    with (path/"build.log").open("xb") as out:
        subprocess.run(["docker","build","--network=none","--pull=false","--rm","--force-rm",
                        "--iidfile",str(path/"image.id"),"-"],env=dict(os.environ,DOCKER_BUILDKIT="0"),
                       input=text.encode(),stdout=out,stderr=subprocess.STDOUT,check=True,timeout=240)
    image = (path/"image.id").read_text().strip()
    meta, = json.loads(docker("image","inspect",image))
    layers = original["RootFS"]["Layers"]
    require(meta["Id"]==image!=original["Id"] and meta["RootFS"]["Layers"][:-1]==layers
            and meta["Config"]["WorkingDir"]=="/" and not meta["Config"].get("Volumes")
            and docker("image","inspect","--format","{{.Id}}",tag).decode().strip()==entry["iid"],
            "Image lineage changed")
    return image


def probe(entry,path,tools,grant,units):
    start = time.monotonic()
    image = prepare(entry,path)
    built = time.monotonic()-start
    with volume(path,tools,grant["app"]) as disk:
        cid = create_workspace(image,units,240,scratch=grant,disk=disk)
        try:
            meta = inspect(cid)
            budget = limits(cid,units)
            require(meta["Image"]==image and len(meta["Mounts"])==1,"Unexpected tool")
            before = time.monotonic()
            mounts = check(docker,cid,meta,grant,disk)
            copied = time.monotonic()-before
            try:
                output = docker("exec",cid,"/bin/bash","-c",VERIFY,"check",entry["base"],timeout=110)
            except subprocess.CalledProcessError as e:
                (path/"failure.log").write_bytes(e.output+e.stderr)
                raise
            digests = dict(line.split() for line in output.decode().splitlines())
            st = os.statvfs(Path(disk.source)/"space")
            remaining = st.f_frsize*st.f_bavail
            require("project" in digests and remaining>0,"Missing project or full disk")
        finally:
            retire_container(cid)
    return dict(tasks=entry["tasks"],original=entry["iid"],image=image,head=entry["base"],container=cid,
                preparation=built,copy=copied,wall=time.monotonic()-start,trees=digests,limits=budget,
                measured=mounts["mounted"]["/workspace/space"],remaining=remaining)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("directory",type=Path)
    parser.add_argument("tools",type=Path)
    parser.add_argument("numbers",type=int,nargs="+")
    args = parser.parse_args()
    entries = json.loads(pinned(args.root/"builds/inventory.json",BUILDS))["images"]
    layout = json.loads((args.root/"storage/policy.json").read_bytes())
    require(len(set(args.numbers))==len(args.numbers) and all(1<=n<=len(entries) for n in args.numbers),
            "Expected unique pinned image indices")
    for number in args.numbers:
        path = args.directory/str(number)
        path.mkdir(mode=0o700,parents=True)
        result = probe(entries[number-1],path,args.tools,layout["branch"]["worker"],layout["plan"]["units"])
        (path/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
        print(number,result["tasks"][0],round(result["copy"],3),round(result["remaining"]/MIB,1),flush=True)
