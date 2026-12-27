"""Disposable, single-user disk images. No global mounts, loop devices or privileged tools.

The supervisor owns the files and foreground FUSE processes. Docker gets
only the read-only export directory with one writable nested filesystem.
No host paths are derived from workspace roles or requests.
"""
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass, asdict
import os
from pathlib import Path
import subprocess
import tempfile
import time

MIB = 1 << 20
TARGET = "/workspace"
SPACE = TARGET + "/space"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


@dataclass(frozen=True)
class Volume:
    source: str
    device: int
    capacity: int
    mib: int
    baseline: str | None = None

    def __post_init__(self):
        require(isinstance(self.source,str) and Path(self.source).is_absolute()
                and Path(self.source).name == "export" and ".." not in Path(self.source).parts
                and not set(self.source).intersection(',:"\n\r')
                and all(type(n) is int and n>0 for n in (self.device,self.capacity,self.mib))
                and self.capacity<=self.mib*MIB,"Invalid disk receipt")

    def verify(self):
        parent = Path(self.source)
        dst = parent/"space"
        require(parent.resolve()==parent and not dst.is_symlink() and list(parent.iterdir())==[dst]
                and parent.stat().st_uid==os.getuid()!=0 and not (parent.stat().st_mode & 0o077)
                and dst.is_mount() and dst.stat().st_dev==self.device,"Missing private volume")
        st = os.statvfs(dst)
        require(st.f_frsize*st.f_blocks==self.capacity,"Disk capacity changed")

    def mount(self):
        return dict(type="bind",source=self.source,target=TARGET,read_only=True)

    def options(self):
        self.verify()
        return ["--user",f"{os.getuid()}:{os.getgid()}","--workdir=/",
                "--mount",f"type=bind,src={self.source},dst={TARGET},readonly,bind-recursive=writable",
                "--env=HOME=/home/agent",f"--env=XDG_STATE_HOME={SPACE}/state",
                f"--env=XDG_DATA_HOME={SPACE}/data",
                "--env=RUSTUP_HOME=/root/.rustup",
                f"--env=CARGO_HOME={SPACE}/cargo",f"--env=GOPATH={SPACE}/go"]


@contextmanager
def volume(root, tools, mib, *, seed=None, save=None):
    """Make a sparse fixed-size disposable image. Never descend into its contents on cleanup."""
    require(type(mib) is int and 32<=mib<=20480 and os.getuid()!=0, "Invalid disk grant")
    require(save is None or seed is None,"Cannot reseal a fork")
    exe = (tools/"usr/bin/fuse2fs").resolve(strict=True)
    lib = (tools/"lib"/(os.uname().machine+"-linux-gnu")).resolve(strict=True)
    work = Path(tempfile.mkdtemp(dir=root,prefix="volume-")).resolve()
    export = work/"export"
    dst = export/"space"
    disk = work/"scratch.ext4"
    proc = None
    verified = False
    try:
        export.mkdir(mode=0o700)
        dst.mkdir(mode=0o700)
        if seed is None:
            with disk.open("xb") as file:
                file.truncate(mib*MIB)
            subprocess.run(["mkfs.ext4","-q","-m","0","-O","^has_journal",
                            "-E",f"root_owner={os.getuid()}:{os.getgid()}",disk],check=True,timeout=15)
        else:
            seed.fork(disk,mib)
        # Git opens newly created objects for writing with mode 0444. Delegate
        # permissions to the kernel, avoiding a second check inside fuse2fs.
        proc = subprocess.Popen([exe,"-f",disk,dst,"-o",
            "rw,nodev,nosuid,no_default_opts,default_permissions,fakeroot,use_ino"],
            env={"PATH":"/usr/bin:/bin","LD_LIBRARY_PATH":str(lib)},stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,start_new_session=True)
        until = time.monotonic()+5
        while not dst.is_mount() and proc.poll() is None and time.monotonic()<until:
            time.sleep(.015)
        require(proc.poll() is None and dst.is_mount(),"Volume failed to mount")
        st = os.statvfs(dst)
        result = Volume(str(export),dst.stat().st_dev,st.f_frsize*st.f_blocks,mib,
                        seed.image if seed is not None else None)
        result.verify()
        yield result
        verified = True
    finally:
        if proc is not None:
            if dst.is_mount():
                subprocess.run(["fusermount3","-u",dst],check=True,timeout=10)
            status = proc.wait(timeout=10)
            require(status==0 and not dst.is_mount(),"Volume release unconfirmed")
        dst.rmdir()
        export.rmdir()
        try:
            if save is not None and verified:
                disk.chmod(0o400)
                os.link(disk,save)
        finally:
            disk.unlink(missing_ok=True)
            work.rmdir()


@contextmanager
def provision(root, tools, policy, roles, emit, *, seed=None):
    """One volume per admitted workspace. All shares are supplied by the Lain layout."""
    from scratch import Scratch
    layout = Scratch(**policy)
    grants = layout.partition(roles)
    require(layout.volumes is None, "Already provisioned")
    require(os.statvfs(root).f_bavail*os.statvfs(root).f_frsize>=layout.limit*MIB,
            "Insufficient free space")
    volumes = {}

    def release(lease,role,device):
        lease.close()
        emit("unmounted",role=role,device=device)

    with ExitStack() as stack:
        for role in grants:
            grant = layout.collector if role=="collector" else layout.worker
            lease = ExitStack()
            disk = lease.enter_context(volume(root,tools,grant["app"],**({"seed":seed} if seed else {})))
            stack.callback(release,lease,role,disk.device)
            volumes[role] = asdict(disk)
            emit("mounted",role=role,**volumes[role])
        profile = dict(policy,volumes=volumes)
        Scratch(**profile).partition(roles)
        yield profile
