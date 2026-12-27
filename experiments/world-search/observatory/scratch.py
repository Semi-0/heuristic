"""Checked writable filesystems for otherwise read-only tool images.

Sizes and the application split come from the caller. The port accounts for
Docker's additional /dev and /dev/shm and verifies the mounted file systems
before a tool can receive an instruction. This mode requires a seeded /app.
"""
from dataclasses import dataclass
import json
import os
from types import MappingProxyType
from volumes import Volume, TARGET, SPACE

MIB = 1 << 20
DEV = 64
PATHS = {"app":"/app","tmp":"/tmp","logs":"/logs","home":"/home/agent","shm":"/dev/shm"}
# Run only before control transfers to any agent. No paths or inputs come
# from an agent and no host filesystem paths are returned.
PROBE = r'''
import json,os
mounts = {}
for line in open("/proc/self/mountinfo"):
    layout,details = line.rstrip().split(" - ",1)
    fields = layout.split()
    dst = fields[4]
    mode = set(fields[5].split(","))
    fs = details.split()[0]
    if dst=="/":
        assert "ro" in mode
        mounts[dst] = ["ro",0,0]
    elif dst=="/workspace":
        assert "ro" in mode
        mounts[dst] = ["ro",0,0]
    elif dst=="/workspace/space":
        assert fs=="fuse.fuse2fs" and {"rw","nosuid","nodev"}<=mode
        flags = set(details.split()[2].split(","))
        assert "default_permissions" in flags and "allow_other" not in flags
        assert os.getuid()!=0 and "user_id="+str(os.getuid()) in flags
        assert os.path.realpath("/app")=="/workspace/space/project"
        st = os.statvfs(dst)
        mounts[dst] = [fs,st.f_frsize*st.f_blocks,st.f_frsize*st.f_bavail,os.stat(dst).st_dev]
    elif "rw" in mode:
        if fs in ("proc","devpts","mqueue") or dst.startswith("/proc/"):
            continue
        assert dst in {"/app","/tmp","/logs","/home/agent","/dev","/dev/shm"} and fs=="tmpfs"
        assert dst not in mounts
        st = os.statvfs(dst)
        mounts[dst] = [fs,st.f_frsize*st.f_blocks,st.f_frsize*st.f_bavail]
print(json.dumps(mounts))
'''


def require(test,reason):
    if not test:
        raise ValueError(reason)


def amount(grant):
    require(type(grant) in (dict,MappingProxyType) and grant.keys()==PATHS.keys() and
            all(type(n) is int and 0<n<=20480 for n in grant.values()),"Invalid scratch grant")
    return DEV+sum(grant.values())


@dataclass(frozen=True)
class Scratch:
    limit: int
    collector: dict
    worker: dict | None = None
    volumes: dict | None = None

    def __post_init__(self):
        require(type(self.limit) is int and 0<self.limit<=20480 and
                amount(self.collector)<=self.limit,"Invalid scratch ceiling")
        object.__setattr__(self,"collector",MappingProxyType(dict(self.collector)))
        if self.worker is not None:
            amount(self.worker)
            object.__setattr__(self,"worker",MappingProxyType(dict(self.worker)))
        if self.volumes is not None:
            require(type(self.volumes) is dict and "collector" in self.volumes,"No collector volume")
            disks = {role:Volume(**v) for role,v in self.volumes.items()}
            object.__setattr__(self,"volumes",MappingProxyType(disks))
            self.partition([r for r in disks if r!="collector"])
            require(len({v.source for v in disks.values()})==len({v.device for v in disks.values()})==len(disks)
                    and all(v.mib==(self.collector if r=="collector" else self.worker)["app"]
                            for r,v in disks.items()),"Invalid volume partition")

    def volume(self,role):
        return None if self.volumes is None else self.volumes[role]

    def partition(self,roles):
        require(self.worker or not roles,"No scratch grant for workers")
        grants = {"collector":amount(self.collector),**{r:amount(self.worker) for r in roles}}
        require(len(grants)==1+len(roles) and sum(grants.values())<=self.limit,
                "Aggregate scratch ceiling exceeded")
        require(self.volumes is None or grants.keys()<=self.volumes.keys(),"Unprovisioned role")
        return grants


def mounts(grant,disk=None):
    amount(grant)
    owner = "" if disk is None else f",uid={os.getuid()},gid={os.getgid()}"
    return {path:f"rw,exec,nosuid,nodev,size={grant[key]}m,mode={'1777' if key=='tmp' else '755'}"+owner
            for key,path in PATHS.items() if key!="shm" and (key!="app" or disk is None)}


def options(grant,disk=None):
    mounted = mounts(grant,disk)
    require(disk is None or disk.mib==grant["app"],"Mismatched disk grant")
    return ["--read-only","--log-driver=none","--env=GIT_CONFIG_GLOBAL=/tmp/agent.gitconfig",
            "--env=XDG_CACHE_HOME="+(SPACE+"/cache" if disk else "/tmp/cache"),f"--shm-size={grant['shm']}m",
            *(disk.options() if disk is not None else ()),
            *(f"--tmpfs={p}:{opts}" for p,opts in mounted.items())]


def validate(grant,meta,measured,disk=None):
    expected = {"/dev":DEV,**{path:grant[k] for k,path in PATHS.items() if disk is None or k!="app"}}
    host = meta["HostConfig"]
    require(host["ReadonlyRootfs"] is True and host["Tmpfs"]==mounts(grant,disk)
            and host["ShmSize"]==grant["shm"]*MIB and host["LogConfig"]["Type"]=="none"
            and not host["Privileged"] and not any(m["RW"] for m in meta["Mounts"]),
            "Unexpected writable tool configuration")
    extra = set()
    if disk is not None:
        extra = {TARGET,SPACE}
        require(disk.mib==grant["app"] and measured.get(TARGET)==["ro",0,0]
                and meta["Config"]["User"]==f"{os.getuid()}:{os.getgid()}" and not host["CapAdd"]
                and [(m["Type"],m["Source"]) for m in meta["Mounts"] if m["Destination"]==TARGET]
                    ==[("bind",disk.source)],"Unexpected disk mount")
        kind,size,free,dev = measured.get(SPACE,[None]*4)
        require(kind=="fuse.fuse2fs" and size==disk.capacity and dev==disk.device
                and 0<=free<=size,"Incorrect disk capacity or identity")
    require(measured.get("/")==["ro",0,0] and measured.keys()==set(expected)|{"/"}|extra,
            "Unexpected writable filesystem")
    for dst,mib in expected.items():
        kind,size,free = measured[dst]
        require(kind=="tmpfs" and size==mib*MIB and 0<=free<=size,
                "Incorrect mounted scratch capacity")
    return dict(mib=amount(grant),mounted=measured)


SEED = """
set -euo pipefail
test ! -e /workspace/space/project
cp -a --no-preserve=ownership /opt/lain-source /workspace/space/project
test /app -ef /workspace/space/project
# Docker creates intermediate bind directories as root. Keep the seed
# read-only and let new state live on the same limited disk as the project.
shopt -s nullglob
for tree in /opt/lain-cache/*; do
    cp -a --no-preserve=ownership "$tree" /workspace/space/
done
# fuse2fs may add owner-write on create or mask group/other writes.
# Restore those modes without following symlinks or changing the source.
python3 -I -S - <<'PY'
import os,stat
def restore(source,destination):
    for folder,dirs,files in os.walk(source,topdown=False):
        names = files+dirs
        if folder==source:
            names.append(".")
        for name in names:
            path = os.path.join(folder,name)
            mode = os.lstat(path).st_mode
            if (stat.S_ISREG(mode) or stat.S_ISDIR(mode)) and (not mode & stat.S_IWUSR or mode & 0o022):
                target = os.path.join(destination,os.path.relpath(path,source))
                assert stat.S_IFMT(os.lstat(target).st_mode)==stat.S_IFMT(mode)
                os.chmod(target,stat.S_IMODE(mode))
restore("/opt/lain-source","/workspace/space/project")
if os.path.isdir("/opt/lain-cache"):
    for entry in os.listdir("/opt/lain-cache"):
        restore("/opt/lain-cache/"+entry,"/workspace/space/"+entry)
PY
"""

LINKS = """
set -euo pipefail
test /app -ef /workspace/space/project
shopt -s nullglob
mkdir -p "$XDG_DATA_HOME" "$XDG_CACHE_HOME"
for path in "$HOME"/.local/share/*/*; do
    app=$(basename "$(dirname "$path")")
    mkdir -p "$XDG_DATA_HOME/$app"
    ln -s "$path" "$XDG_DATA_HOME/$app/"
done
for path in "$HOME"/.cache/*; do
    ln -s "$path" "$XDG_CACHE_HOME/"
done
"""


def check(docker,cid,meta,grant,disk=None):
    raw = docker("exec",cid,"python3","-I","-S","-c",PROBE)
    result = validate(grant,meta,json.loads(raw),disk)
    if disk is not None:
        require(disk.baseline is None or disk.baseline==meta["Image"],"Wrong workspace baseline")
        docker("exec",cid,"/bin/bash","-c",(SEED if disk.baseline is None else "")+LINKS,timeout=120)
    return result
