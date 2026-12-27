"""Count bytes and inodes without starting an image or extracting an archive."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tarfile
import time

from check_grader import BUILDS, pinned, require


def inspect_tree(cid, folder):
    entries = size = blocks = links = inaccessible = 0
    with subprocess.Popen(["docker","cp",cid+":"+folder,"-"],stdout=subprocess.PIPE) as stream:
        with tarfile.open(fileobj=stream.stdout,mode="r|",bufsize=262144) as tar:
            for entry in tar:
                entries += 1
                require(entries<=300000 and size<=5<<30,"Unexpected archive size")
                if entry.isfile():
                    size += entry.size
                    blocks += (entry.size+4095)//4096
                    inaccessible += int(not entry.mode & 4)
                elif entry.isdir():
                    blocks += 1
                    inaccessible += int(entry.mode & 5 != 5)
                else:
                    require(entry.issym() or entry.islnk(),"Unexpected inode")
                    links += 1
        while stream.stdout.read(262144):
            pass
        require(stream.wait(timeout=10)==0 and entries>0,"Incomplete inventory")
    return dict(entries=entries,bytes=size,estimated=4096*blocks,links=links,restricted=inaccessible)


def inventory(root):
    def docker(*args):
        return subprocess.check_output(["docker",*args],timeout=30).decode().strip()
    data = json.loads(pinned(root/"builds/inventory.json",BUILDS))
    for image in data["images"]:
        iid = image["iid"]
        start = time.monotonic()
        require(re.fullmatch("sha256:[a-f0-9]{64}",iid) and
                docker("image","inspect","--format","{{.Architecture}} {{.Id}}",iid)=="arm64 "+iid,
                "Unpinned input")
        cid = docker("create","--pull=never","--network=none","--read-only","--cap-drop=ALL",
                     "--security-opt=no-new-privileges","--label=lain.workspace=inventory",
                     "--entrypoint=/bin/false",iid)
        require(re.fullmatch("[a-f0-9]{64}",cid),"Missing container")
        try:
            trees = {"/app":inspect_tree(cid,"/app")}
            recipe = (root/"native"/image["tasks"][0]/"Dockerfile").read_text()
            if "RUN go mod download" in recipe:
                trees["/root/go"] = inspect_tree(cid,"/root/go")
            if "RUN cargo fetch" in recipe:
                trees["/root/.cargo/registry"] = inspect_tree(cid,"/root/.cargo/registry")
            require(docker("inspect","--format","{{.State.Status}} {{.Image}}",cid)=="created "+iid,
                    "Unexpected start or identity")
        finally:
            docker("rm",cid)
        print(json.dumps(dict(tasks=image["tasks"],image=iid,cid=cid,trees=trees,
                              seconds=time.monotonic()-start)),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    inventory(parser.parse_args().root)
