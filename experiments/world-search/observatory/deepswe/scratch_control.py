"""Physical storage boundary only. No solves, benchmark images, credentials or provider calls."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

from task_adapter import Branches, Journal, Native, SETUP, Task, docker, sandbox, require, write
from fixture import BASE, IMAGE, INIT, COLLECT
from scratch import MIB, Scratch
from supply import Supply
from workspaces import retire_owned

FILL = r'''
import errno,os,sys,json
from pathlib import Path
role = sys.argv[1]
for dst in ("/var/scratch-limit-probe","/root/scratch-limit-probe"):
    try:
        Path(dst).write_bytes(b"test")
    except OSError as e:
        assert e.errno==errno.EROFS, e
    else:
        raise AssertionError("Writable root")
p = Path("/logs/held")
assert not p.exists()
count = 0
with p.open("xb",buffering=0) as f:
    block = role.encode().ljust(65536,b".")
    while count<=4*1024*1024:
        try:
            count += f.write(block)
        except OSError as e:
            assert e.errno==errno.ENOSPC,e
            break
assert count==4*1024*1024
print(json.dumps(dict(role=role,written=count,root="EROFS",full="ENOSPC")))
'''
FREE = r'''
import json,os,sys
from pathlib import Path
p = Path("/logs/held")
with p.open("rb") as f:
    assert f.read(65536)==sys.argv[1].encode().ljust(65536,b".")
assert not os.statvfs("/logs").f_bavail
p.unlink()
s = os.statvfs("/logs")
assert s.f_bavail==s.f_blocks
print(json.dumps(dict(free=s.f_bavail*s.f_frsize)))
'''


def shmem(cid):
    path = Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope"/"memory.stat"
    return int(dict(line.split() for line in path.read_text().splitlines())["shmem"])


def exercise_mounts(ids,log):
    # All writers hold the same filename simultaneously, in separate namespaces.
    def perform(item):
        role,cid = item
        before = shmem(cid)
        usage = json.loads(docker("exec",cid,"python3","-I","-S","-c",FILL,role))
        require(usage["role"]==role,"Wrong scratch identity")
        return dict(**usage,shmem_before=before,shmem_full=shmem(cid))
    with ThreadPoolExecutor(max_workers=len(ids)) as pool:
        results = list(pool.map(perform,ids.items()))
    for result in results:
        role = result.pop("role")
        freed = json.loads(docker("exec",ids[role],"python3","-I","-S","-c",FREE,role))
        require(freed["free"]==result["written"]==4*MIB,"Incorrect release")
        log.event(role,"space",shmem_free=shmem(ids[role]),**result,**freed)


def exercise(root,config):
    from acp_control import Autolith
    require(config["branch"]["limit"]==config["native"]["limit"]==20480 and
            config["plan"]["roles"]==["left","right","tool","late"],"Unexpected control policy")
    root.mkdir(mode=0o700)
    write(root/"policy.json",config)
    store = Supply.create(root/"supply",4)
    iid = docker("image","inspect","--format","{{.Id}}",IMAGE).decode().strip()
    task = Task(0,"temporary-storage",iid,BASE,"Check write limits.",COLLECT,60,10)
    init = INIT+"\n"+SETUP
    clocks = {}
    for mode in ("branch","native"):
        path = root/mode
        path.mkdir(mode=0o700)
        scratch = Scratch(**config[mode])
        log = Journal(path)
        deadline = log.start+task.seconds
        with tempfile.TemporaryDirectory() as tmp,socket.socket(socket.AF_UNIX) as sock:
            address = str(Path(tmp)/"model")
            sock.bind(address)  # Deliberately never listen.
            mounts = Native().mounts(address) if mode=="native" else []
            with sandbox(task,mounts,deadline,log,initialize=init,store=store,scratch=scratch) as (cid,_):
                if mode=="native":
                    docker("exec",cid,"/bin/bash","-ec",Autolith.setup_script()+
                           "\ntest -S /bridge/model && test -r /home/agent/.local/share/autolith/release-images")
                    exercise_mounts(dict(collector=cid),log)
                else:
                    account = None
                    try:
                        with store.owner() as account,Branches(cid,BASE,config["plan"]["roles"],
                                   log.event,account=account,deadline=deadline,scratch=scratch) as work:
                            work.split(config["plan"],init)
                            exercise_mounts(work.ids,log)
                    finally:
                        if account is not None:
                            log.event("goal","retired",tools=store.recover(account.token,retire_owned))
                # Test the collection path after exhausting and reclaiming its mount.
                docker("exec",cid,"/bin/bash","-ec",COLLECT+"\ntest ! -s /logs/artifacts/model.patch")
        clocks[mode] = time.monotonic()-log.start
        print(mode,round(clocks[mode],3),flush=True)
    write(root/"terminal.json",dict(wall=clocks,image=iid))


if __name__=="__main__":
    os.umask(0o077)
    try:
        exercise(Path(sys.argv[1]).resolve(),json.loads(Path(sys.argv[2]).read_bytes()))
    except subprocess.CalledProcessError as error:
        print(error.stderr.decode(errors="replace")[:640],file=sys.stderr)
        raise
