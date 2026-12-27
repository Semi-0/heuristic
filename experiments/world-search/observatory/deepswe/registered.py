"""Keep a private handle to a disposable tool from before create through removal."""
from contextlib import contextmanager
from functools import partial
import json
import time

from check_grader import write
from workspaces import check_owned, docker, require, retire_owned


def remaining(deadline):
    left = deadline-time.monotonic()
    if left<=0:
        raise TimeoutError("Stage deadline reached")
    return left


@contextmanager
def registered(store, path, kind, image, command, deadline, *, mounts=()):
    """The supervisor, separate from the solver, owns exactly this container.

    Record a name before create. Never guess which containers to retire if
    creation lost its reply. A missing, unbound name stays unresolved.
    """
    require(kind in ("collector","verifier") and (kind=="collector" or not mounts)
            and command[:3]==["docker","run","--rm"] and "--network=none" in command
            and "--pull=never" in command and image in command,"Unsupported task sandbox")
    allowed = tuple((m["source"],m["target"]) for m in mounts)
    require(all(m["read_only"] is True and m["type"]=="bind" for m in mounts),
            "Unsupported task mount")
    retire = partial(retire_owned,kind=kind,mounts=allowed)
    token = None
    try:
        with store.owner() as account:
            token = account.token
            name = account.tool(image)
            # Keep stopped containers until the owner checks the exit and removes
            # them. A lost docker start response cannot discard their identity.
            options = ["--name",name,"--label=lain.owner="+token,"--label=lain.workspace="+kind]
            write(path/"owner.json",dict(owner=token,name=name,kind=kind,image=image,mounts=allowed))
            cid = docker("create",*options,*command[3:],timeout=min(30,remaining(deadline))).decode().strip()
            account.bind(name,cid)
            write(path/"handle.json",dict(container=cid))
            meta, = json.loads(docker("inspect","--type=container",cid,timeout=min(30,remaining(deadline))))
            check_owned(meta,token,name,image,cid,kind=kind,mounts=allowed)
            require(meta["State"]["Status"]=="created","Unexpected sandbox state")
            yield cid
    finally:
        if token:
            count = store.recover(token,retire)
            require(count==1,"Missing tool handle")
            write(path/"removed.json",dict(owner=token,name=name))
