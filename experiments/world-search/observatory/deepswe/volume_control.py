"""Offline disk controls. Only the cached, synthetic Git fixture may be supplied."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
import socket
import tempfile
import time

import delivery_control as fixture
from scratch_control import shmem
from scratch import MIB, Scratch
from task_adapter import Branches, Journal, SETUP, docker, sandbox, require, write
from volumes import provision
from workspaces import retire_owned

CHECK = r'''
set -euo pipefail
test "$(id -u)" != 0
test /app -ef .
test "$(cat .build/link)" = "warm seed"
test "$(.build/check)" = ready
test "$(ls /sys/class/net)" = lo
test -z "$(git status --porcelain)"
git rev-parse HEAD
go version
rustc --version
cargo --version
node --version
python3 --version
git --version
'''
WRITE = r'''
import json,os,sys,errno
from pathlib import Path
for p in ("/workspace/bad","/opt/lain-source/.build/invalid"):
    try:
        Path(p).write_bytes(b"bad")
    except OSError as e:
        assert e.errno==errno.EROFS,e
    else:
        raise AssertionError("Writable parent or seed")
dst=Path(".build/private")
assert not dst.exists()
def info():
    st=os.statvfs(".")
    return st.f_frsize*st.f_bavail
before=info()
with dst.open("xb") as f:
    f.write(sys.argv[1].encode().ljust(4194304,b"."))
    f.flush()
    os.fsync(f.fileno())
print(json.dumps(dict(before=before,held=info(),dev=os.stat(".").st_dev)))
'''
FREE = r'''
from pathlib import Path
import os,sys
p=Path(".build/private")
assert p.read_bytes()==sys.argv[1].encode().ljust(4194304,b".")
p.unlink()
st=os.statvfs(".")
print(st.f_frsize*st.f_bavail)
'''


def physical(path, task, store, client, plan):
    from acp_control import Autolith
    path.mkdir(mode=0o700)
    log = Journal(path)
    layout = Scratch(**client.scratch)
    deadline = log.start+task.seconds

    def inspect(role_cid):
        role,cid = role_cid
        def execute(*args):
            return docker("exec","-w","/app",cid,*args)
        head,*tools = execute("bash","-c",CHECK).decode().splitlines()
        require(head==task.base and len(tools)==6,"Wrong Git seed or missing tools")
        initial = shmem(cid)
        data = json.loads(execute("python3","-I","-S","-c",WRITE,role))
        return dict(role=role,container=cid,head=head,tools=tools,shmem_before=initial,shmem_full=shmem(cid),**data)

    def exercise(ids):
        with ThreadPoolExecutor(max_workers=len(ids)) as pool:
            writes = list(pool.map(inspect,ids.items()))
        for row in writes:
            role = row.pop("role")
            cid = ids[role]
            released = int(docker("exec","-w","/app",cid,"python3","-I","-S","-c",FREE,role))
            log.event(role,"space",reclaimed=released,**row)
            require(row["dev"]==layout.volume(role).device and row["before"]-row["held"]>=4*MIB
                    and released>=row["held"]+4*MIB,"Disk evidence missing")
            docker("exec","-w","/app",cid,"bash","-ec",
                   "echo ok > staged; git add staged; git restore --staged staged; unlink staged; "
                   'test -z "$(git status --porcelain)"')

    with tempfile.TemporaryDirectory() as tmp,socket.socket(socket.AF_UNIX) as sock:
        address = str(Path(tmp)/"model")
        sock.bind(address)
        mounts = client.mounts(address) if client.name=="autolith" else []
        with sandbox(task,mounts,deadline,log,store=store,scratch=layout) as (cid,_):
            if mounts:
                docker("exec",cid,"bash","-ec",Autolith.setup_script()+
                       "\ntest -S /bridge/model && test -r /home/agent/.local/share/autolith/release-images")
                exercise({"collector":cid})
            else:
                token = None
                try:
                    with store.owner() as account,Branches(cid,task.base,plan["roles"],log.event,
                            account=account,deadline=deadline,scratch=layout) as work:
                        token = account.token
                        work.split(plan,SETUP)
                        exercise(work.ids)
                finally:
                    if token:
                        allowed = [layout.volume(r).source for r in plan["roles"]]
                        store.recover(token,partial(retire_owned,volumes=allowed))
    return dict(wall=time.monotonic()-log.start)


def delivery(path,task,store,client):
    from meter_control import endpoint
    def grade(work,*,run):
        return fixture.verify_committed(task,work,fixture.inputs,run=partial(run,build=fixture.build))
    script = fixture.Simulated(task)
    with endpoint(path,script) as upstream:
        terminal = fixture.owner.once(path,task,client,store,fixture.LIMITS,upstream,grade)
    require(terminal["reward"]==1 and script.calls==(3 if client.name=="ddb" else 2),
            "Wrong grade or scripted calls")
    return dict(wall=terminal["wall"],patch=terminal["patch"],calls=script.calls)


def control(root,tools,policy,image,kind,arm):
    require(policy["branch"]["limit"]==policy["native"]["limit"]==20480,"Wrong supply")
    root.mkdir(mode=0o700)
    write(root/"policy.json",policy)
    task = fixture.sample(image)
    store = fixture.Supply.create(root/"supply",fixture.LIMITS.slots)
    start = time.monotonic()
    def event(action,**fields):
        with (root/"disks.jsonl").open("a") as out:
            print(json.dumps(dict(action=action,seconds=time.monotonic()-start,**fields)),file=out)
    roles = policy["plan"]["roles"] if arm=="branch" else []
    event("opening",mode=kind,arm=arm,image=image)
    try:
        with provision(root,tools,policy[arm],roles,event) as profile:
            client = fixture.portfolio(log_bytes=1048576,scratch=profile) if roles else fixture.Native(scratch=profile)
            path = root/client.name
            event("ready")
            result = (physical(path,task,store,client,policy["plan"]) if kind=="physical"
                      else delivery(path,task,store,client))
            event("finished",**result)
    except BaseException as e:
        event("interrupted",error=type(e).__name__)
        raise
    event("closed")
    print(client.name,kind,result,"including provisioning",round(time.monotonic()-start,3),flush=True)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("tools",type=Path)
    parser.add_argument("policy",type=Path)
    parser.add_argument("image",type=Path)
    parser.add_argument("kind",choices=["physical","delivery"])
    parser.add_argument("arm",choices=["branch","native"])
    args = parser.parse_args()
    control(args.directory.resolve(),args.tools.resolve(),json.loads(args.policy.read_text()),
            args.image.read_text().strip(),args.kind,args.arm)
