"""Copy a verified, private, never-agent-writable baseline into a new workspace.

The digest covers file size and every allocated byte with its offset.
Unallocated ranges are holes. All access to the sealed source is read-only.
"""
from dataclasses import dataclass
from hashlib import sha256
import errno
import json
import os
from pathlib import Path
import re
import stat
import subprocess

from volumes import MIB, require


def transfer(src,dst=None):
    """Stream allocated extents only. Never copy a path or a symlink from the filesystem inside."""
    before = os.fstat(src)
    require(stat.S_ISREG(before.st_mode) and before.st_uid==os.getuid()
            and stat.S_IMODE(before.st_mode)==0o400 and before.st_nlink==1,"Unsealed source")
    size = before.st_size
    start = 0
    digest = sha256(b"disk-v1\0"+size.to_bytes(8,"big"))
    while start<size:
        try:
            offset = os.lseek(src,start,os.SEEK_DATA)
        except OSError as e:
            if e.errno==errno.ENXIO:
                break
            raise
        end = os.lseek(src,offset,os.SEEK_HOLE)
        require(start<=offset<end<=size,"Invalid extent")
        digest.update(offset.to_bytes(8,"big")+end.to_bytes(8,"big"))
        while offset<end:
            data = os.pread(src,min(end-offset,1<<20),offset)
            require(data,"Short read from baseline")
            digest.update(data)
            if dst is not None:
                written = os.pwrite(dst,data,offset)
                require(written==len(data),"Incomplete workspace copy")
            offset += len(data)
        start = end
    after = os.fstat(src)
    require(before.st_ctime_ns==after.st_ctime_ns and before.st_size==after.st_size,"Baseline changed")
    return digest.hexdigest()


@dataclass(frozen=True)
class Seed:
    path: Path
    image: str
    mib: int
    digest: str

    def __post_init__(self):
        require(type(self.mib) is int and 32<=self.mib<=20480 and
                re.fullmatch("sha256:[0-9a-f]{64}",self.image) and re.fullmatch("[0-9a-f]{64}",self.digest),
                "Malformed baseline receipt")

    @classmethod
    def load(cls,folder):
        info = json.loads((folder/"sealed.json").read_bytes())
        return cls(folder/"base.ext4",info["image"],info["mib"],info["digest"])

    @staticmethod
    def measure(path):
        fd = os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
        try:
            return transfer(fd)
        finally:
            os.close(fd)

    def fork(self,target,mib):
        require(type(mib) is int and self.mib<=mib<=20480,"Baseline does not fit")
        fd = os.open(self.path,os.O_RDONLY|os.O_NOFOLLOW)
        created = False
        try:
            require(os.fstat(fd).st_size==self.mib*MIB,"Wrong baseline geometry")
            with target.open("xb") as out:
                created = True
                out.truncate(self.mib*MIB)
                require(transfer(fd,out.fileno())==self.digest,"Changed baseline")
                out.truncate(mib*MIB)
            if mib>self.mib:
                # Operate only on a fresh, unmounted regular file.
                for cmd in (["e2fsck","-pf"],["resize2fs"]):
                    subprocess.run([*cmd,target],stdout=subprocess.PIPE,check=True,timeout=60)
            require(target.stat().st_size==mib*MIB,"Incorrect fork size")
        except BaseException:
            if created:
                target.unlink(missing_ok=True)
            raise
        finally:
            os.close(fd)


def admitted(decision,image,seed):
    """Resolve a Lain source choice. Invalid or stale choices never silently fall back."""
    if decision=={"method":"copy"}:
        return None
    require(decision=={"method":"fork","source":image} and seed and seed.image==image,
            "Unavailable baseline selection")
    return seed
