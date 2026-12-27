"""Single-owner tool boundary. Docker handles belong to the port, never the policy.

The collector and all live branch containers divide the same eight units.
Only this owner changes limits. Effects may run concurrently in different
containers. A release must have a physical receipt before it creates credit.
"""
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import time

from capture import EXACT, drain, exact
from retained import LogStore
import scratch as storage

TOTAL = 8
HOME = "collector"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def args(units):
    require(type(units) is int and 1 <= units <= TOTAL, "Invalid resource grant")
    return [f"--cpus={units/4}", f"--memory={units}g", f"--memory-swap={units}g",
            f"--pids-limit={32*units}"]


def partition(plan, allowed):
    roles, units, primary = plan["roles"], plan["units"], plan["primary"]
    args(units)
    args(primary)
    require(isinstance(roles, list) and roles and all(type(r) is str and r in allowed
            and r != HOME for r in roles) and len(roles) == len(set(roles)), "Unknown or repeated role")
    require(primary + units*len(roles) <= TOTAL, "Resource ceiling exceeded")
    return {HOME:primary, **dict.fromkeys(roles, units)}


def docker(*command, data=None, timeout=30, limit=EXACT):
    return exact(["docker", *command],data=data,timeout=timeout,limit=limit)


def inspect(cid, *, timeout=30):
    require(re.fullmatch("[0-9a-f]{64}", cid), "Expected full task container ID")
    meta, = json.loads(docker("inspect", "--type=container", cid, timeout=timeout))
    require(meta["Id"] == cid and meta["State"]["Running"] and
            meta["HostConfig"]["NetworkMode"] == "none", "Task container is not offline")
    return meta


def limits(cid, units):
    # Read the host's cgroup, independent of in-container paths and commands.
    path = Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope"
    cpu, period = map(int, (path/"cpu.max").read_text().split())
    memory, swap, pids = (int((path/key).read_text()) for key in
                          ("memory.max", "memory.swap.max", "pids.max"))
    require(cpu*4 == units*period and (memory,swap,pids) == (units<<30,0,units*32),
            "Kernel resource limit disagrees with grant")
    return dict(cpu=cpu, period=period, memory=memory, swap=swap, pids=pids)


def retire_container(cid):
    """Release an owned tool container. Its cgroup must disappear as well."""
    require(re.fullmatch("[a-f0-9]{64}", cid), "Expected full task container ID")
    try:
        docker("rm", "--force", cid)
    except subprocess.CalledProcessError:
        # Auto-removal may race an explicit release. Confirm below.
        if docker("ps","-aq","--no-trunc","--filter","id="+cid).strip():
            raise
    require(not docker("ps","-aq","--no-trunc","--filter","id="+cid).strip(),
            "Container removal unconfirmed")
    path = Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope"
    deadline = time.monotonic()+3
    while path.exists() and time.monotonic() < deadline:
        time.sleep(.025)
    require(not path.exists(), "Outstanding branch cgroup")


def create_workspace(image, units, lifetime, *, account=None, scratch=None, disk=None):
    """Persist the identity before start, even across a lost Docker reply."""
    opts = ["--rm", "--pull=never", "--network=none", "--label=lain.workspace=isolated",
            "--cap-drop=ALL", "--security-opt=no-new-privileges", "--ulimit=core=0",
            *args(units), *(storage.options(scratch,disk) if scratch is not None else ()),
            "--entrypoint=/usr/bin/sleep", image, str(lifetime)]
    if account is None:
        return docker("run","-d",*opts).decode().strip()
    name = account.tool(image)
    cid = docker("create","--name",name,"--label=lain.owner="+account.token,*opts).decode().strip()
    account.bind(name,cid)
    docker("start",cid)
    return cid


def check_owned(meta, token, name, image, cid, *, kind, mounts, volumes=()):
    labels = meta["Config"]["Labels"]
    if kind=="isolated" and volumes:
        require(not mounts and len(meta["Mounts"])==1 and meta["Mounts"][0]["Source"] in volumes,
                "Foreign branch volume")
        mounts = [(meta["Mounts"][0]["Source"],storage.TARGET)]
    else:
        require(kind=="collector" or not mounts,"Unexpected workspace mount")
    require(kind in ("isolated","collector","verifier")
            and meta["Id"]==cid and meta["Name"]=="/"+name
            and meta["Image"]==image and meta["HostConfig"]["NetworkMode"]=="none"
            and labels.get("lain.owner")==token and labels.get("lain.workspace")==kind
            and sorted((m["Type"],m["Source"],m["Destination"],m["RW"]) for m in meta["Mounts"])
                == sorted(("bind",src,dst,False) for src,dst in mounts),
            "Foreign workspace")


def retire_owned(token, name, image, cid, *, kind="isolated", mounts=(), volumes=()):
    """Recover only a registered workspace. Never sweep a whole label or group."""
    require(re.fullmatch("lain-tool-[a-f0-9]{32}",name) and re.fullmatch("[a-f0-9]{32}",token)
            and (cid is None or re.fullmatch("[a-f0-9]{64}",cid)), "Invalid tool identity")
    key = "id="+cid if cid else "name=^/"+name+"$"
    ids = docker("ps","-aq","--no-trunc","--filter",key).decode().splitlines()
    if ids:
        found, = ids
        meta, = json.loads(docker("inspect","--type=container",found))
        require(not cid or found==cid, "Foreign workspace")
        check_owned(meta,token,name,image,found,kind=kind,mounts=mounts,volumes=volumes)
        retire_container(found)
    else:
        # A create with no ID may still be in flight. Keep it unresolved.
        require(cid is not None, "Container creation unconfirmed")
        require(not (Path("/sys/fs/cgroup/system.slice")/f"docker-{cid}.scope").exists(),
                "Outstanding branch cgroup")


@dataclass(frozen=True)
class Snapshot:
    role: str
    container: str
    head: str
    digest: str
    patch: bytes


class Workspaces:
    scratch = None

    def __init__(self, collector, base, roles, emit, *, check=None, account=None, log_bytes=0,
                 scratch=None):
        require(re.fullmatch("[a-f0-9]{40}", base), "Invalid Git base")
        self.check = check or (lambda: None)
        self.account = account
        self.scratch = scratch
        if scratch is not None:
            self.sizes = scratch.partition([])
        self.logs = LogStore(log_bytes)
        self.base, self.emit = base, emit
        self.roles, self.ids = set(roles), {HOME:collector}
        self.units, self.jobs = {HOME:TOTAL}, {}
        self.image = inspect(collector)["Image"]
        self.published, self.closed = None, False
        self.resize(HOME, TOTAL)
        self.readers, self.arrivals = ThreadPoolExecutor(max_workers=TOTAL), Queue()

    def record(self, action, role):
        grants = {r:dict(units=n, **limits(self.ids[r],n)) for r,n in self.units.items()}
        require(sum(self.units.values()) <= TOTAL, "Resource ceiling exceeded")
        extra = {}
        if self.scratch is not None:
            live = {k:self.sizes[k] for k in self.ids}
            extra["scratch"] = dict(mib=live,free=self.scratch.limit-sum(live.values()))
            if self.scratch.volumes:
                # The supervisor retains disk images until the enclosing attempt
                # exits. Only the tool's temporary mounts have been released.
                reserved = {k:v.mib for k,v in self.scratch.volumes.items() if k not in live}
                extra["scratch"]["reserved"] = reserved
                extra["scratch"]["free"] -= sum(reserved.values())
        self.emit(role, action, grants=grants, containers=dict(self.ids),**extra)

    def resize(self, role, units):
        require(not self.closed and role in self.ids and role not in self.jobs, "Inactive or busy role")
        require(sum(v for k,v in self.units.items() if k != role) + units <= TOTAL,
                "Resource ceiling exceeded")
        self.check()
        docker("update", *args(units), self.ids[role])
        self.units[role] = units
        self.record("resize", role)

    def run(self, role, script, data=None):
        require(not self.closed and role in self.ids and role not in self.jobs, "Inactive or busy role")
        self.check()
        return docker("exec", "-i", "-w", "/app", self.ids[role], "/bin/bash", "-euo",
                      "pipefail", "-c", script, data=data)

    def split(self, plan, initialize, lifetime=300):
        require(not self.closed and set(self.ids) == {HOME} and self.published is None,
                "Cannot open a second portfolio")
        grants = partition(plan, self.roles)
        if self.scratch is not None:
            self.sizes = self.scratch.partition(plan["roles"])
        self.resize(HOME, grants.pop(HOME))
        for role, units in grants.items():
            self.check()
            disk = self.scratch.volume(role) if self.scratch is not None else None
            cid = create_workspace(self.image,units,lifetime,account=self.account,
                                   scratch=self.scratch.worker if self.scratch is not None else None,disk=disk)
            require(re.fullmatch("[a-f0-9]{64}", cid) and cid not in self.ids.values(), "Invalid branch")
            self.ids[role], self.units[role] = cid, units
            meta = inspect(cid)
            require(len(meta["Mounts"])==int(disk is not None) and meta["Image"] == self.image,
                    "Unexpected branch mounts or image")
            if self.scratch is not None:
                self.emit(role,"mounts",**storage.check(docker,cid,meta,self.scratch.worker,disk))
            self.run(role, initialize + '\ntest "$(git rev-parse HEAD)" = ' + self.base +
                     '\ntest -z "$(git status --porcelain)"')
            self.record("opened", role)

    def launch(self, role, command, *, retain=0):
        require(not self.closed and self.published is None and role != HOME and role in self.ids
                and role not in self.jobs, "Missing or busy branch")
        self.check()
        allowance = self.logs.command(retain)
        job = subprocess.Popen(
            ["docker","exec","-w","/app",self.ids[role],"/bin/bash","-euo","pipefail","-c",command],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        future = self.jobs[role] = self.readers.submit(drain,job,allowance=allowance)
        future.add_done_callback(lambda task: self.arrivals.put((role,task)))
        self.emit(role, "launched")

    def receive(self, timeout):
        deadline = time.monotonic()+timeout
        while self.jobs:
            role, future = self.arrivals.get(timeout=max(0, deadline-time.monotonic()))
            if self.jobs.get(role) is future:
                return role, self.finish(role, 0)
        raise ValueError("No outstanding tools")

    def finish(self, role, timeout):
        result = self.jobs[role].result(timeout=timeout)
        del self.jobs[role]
        self.emit(role, "arrived", exit=result[0])
        return result

    def release(self, role):
        require(role != HOME and role in self.ids, "Missing branch")
        cid = self.ids[role]
        busy = role in self.jobs
        # A failed journal write must never keep a branch running.
        try:
            self.emit(role, "release-requested", busy=busy, container=cid)
        finally:
            retire_container(cid)
            if busy:
                self.finish(role, 10)
            del self.ids[role], self.units[role]
        self.record("released", role)

    def snapshot(self, role):
        raw = self.run(role, f'git merge-base --is-ancestor {self.base} HEAD\n'
                             f'git rev-parse HEAD\ngit diff --binary {self.base} HEAD')
        head, patch = raw.split(b"\n",1)
        require(re.fullmatch(rb"[a-f0-9]{40}",head), "Invalid commit")
        return Snapshot(role,self.ids[role],head.decode(),sha256(patch).hexdigest(),patch)

    def retain(self, plan, candidate):
        role, release, units = plan["id"], plan["release"], plan["units"]
        args(units)
        require(role != HOME and candidate.role == role and self.ids.get(role) == candidate.container
                and isinstance(release,list) and len(set(release)) == len(release)
                and set(release) == set(self.ids)-{HOME,role}
                and units+self.units[HOME] <= TOTAL, "Invalid retention plan")
        require(candidate == self.snapshot(role), "Stale candidate")
        for peer in release:
            self.release(peer)
        self.resize(role, units)

    def publish(self, role, candidate):
        require(role != HOME and set(self.ids) == {HOME,role} and not self.jobs
                and self.published is None and candidate.role == role and candidate.patch
                and candidate == self.snapshot(role), "Unconfirmed or stale selection")
        # Transfer immutable committed bytes only, after the last branch is gone.
        self.release(role)
        self.resize(HOME, TOTAL)
        self.run(HOME, f'test "$(git rev-parse HEAD)" = {self.base}\n' +
                 r'''test -z "$(git status --porcelain)"
git apply --index --binary --whitespace=nowarn -
git -c user.name=Collector -c user.email=collector@example.invalid -c core.hooksPath=/dev/null commit -qm promoted
''', candidate.patch)
        receipt = self.snapshot(HOME)
        require(receipt.patch == candidate.patch, "Promotion changed the patch")
        self.published = receipt
        self.emit(role,"promoted", head=candidate.head, submitted=receipt.head, digest=receipt.digest)
        return receipt

    def __enter__(self):
        return self

    def __exit__(self, *_):
        errors = []
        for role in list(self.ids):
            if role != HOME:
                try:
                    self.release(role)
                except Exception as exc:
                    errors.append(exc)
        self.closed = True
        try:
            self.readers.shutdown(wait=not errors)
        finally:
            self.logs.close()
        if errors:
            raise RuntimeError("Branch cleanup incomplete") from errors[0]
