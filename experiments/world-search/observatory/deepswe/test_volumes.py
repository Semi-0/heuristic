"""Offline contracts for the private disk and retained ownership boundaries."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import task_adapter
from scratch import DEV, MIB, PATHS, Scratch, mounts, validate
from volumes import Volume, SPACE, TARGET, provision
from volume_image import recipe, solver_image
from task_input import Task
import submission
from workspaces import Workspaces, check_owned


GRANT = dict(tmp=256,logs=4,home=128,shm=4,app=3640)
CONFIG = dict(limit=8192,worker=GRANT,collector=GRANT)


def disk(i):
    return dict(source=f"/private/volume-{i}/export",device=i,capacity=3500*MIB,mib=3640)


def plan():
    return dict(CONFIG,volumes={"collector":disk(1),"peer":disk(2)})


class DiskTests(unittest.TestCase):
    def test_isolated_immutable_roles(self):
        src = plan()
        layout = Scratch(**src)
        src["volumes"]["peer"]["device"] = 1
        self.assertEqual(layout.volume("peer").device,2)
        with self.assertRaises(ValueError):
            layout.partition(["other"])
        for wrong in [dict(device=1),dict(source=disk(1)["source"]),dict(capacity=3641*MIB),
                      dict(mib=3641),dict(source="/tmp/a,readonly/export"),dict(source="/tmp/../export")]:
            model = plan()
            model["volumes"]["peer"].update(wrong)
            with self.assertRaises(ValueError):
                Scratch(**model)

    def test_unavailable_after_close(self):
        with self.assertRaises((ValueError,FileNotFoundError)):
            Volume(**disk(1)).options()

    def test_physical_receipt_required(self):
        v = Volume(**disk(1))
        uid = f"{os.getuid()}:{os.getgid()}"
        host = dict(ReadonlyRootfs=True,Tmpfs=mounts(GRANT,v),ShmSize=4*MIB,
                    LogConfig=dict(Type="none"),Privileged=False,CapAdd=[])
        meta = dict(HostConfig=host,Config=dict(User=uid),
                    Mounts=[dict(Type="bind",Source=v.source,Destination=TARGET,RW=False)])
        measured = {dst:["tmpfs",GRANT[k]*MIB,0] for k,dst in PATHS.items() if k!="app"}
        measured.update({"/":["ro",0,0],"/dev":["tmpfs",DEV*MIB,0],TARGET:["ro",0,0],
                         SPACE:["fuse.fuse2fs",v.capacity,100,v.device]})
        self.assertEqual(validate(GRANT,meta,measured,v)["mib"],4096)
        for key,row in [(TARGET,["rw",0,0]),(SPACE,["fuse.fuse2fs",v.capacity,100,3]),
                        (SPACE,["tmpfs",v.capacity,1,v.device]),("/other",["rw",1,1])]:
            with self.assertRaises(ValueError):
                validate(GRANT,meta,{**measured,key:row},v)
        for change in (dict(CapAdd=["DAC_OVERRIDE"]),dict(Privileged=True),dict(ReadonlyRootfs=False)):
            with self.assertRaises(ValueError):
                validate(GRANT,dict(meta,HostConfig=dict(host,**change)),measured,v)

    def test_disk_held_beyond_branch_removal(self):
        workspace = object.__new__(Workspaces)
        workspace.scratch = Scratch(**plan())
        workspace.sizes = workspace.scratch.partition(["peer"])
        workspace.ids = {"collector":"c"}
        workspace.units = {"collector":4}
        workspace.emit = Mock()
        with patch("workspaces.limits",return_value={}):
            workspace.record("released","peer")
        self.assertEqual(workspace.emit.call_args.kwargs["scratch"],
                         dict(mib={"collector":4096},reserved={"peer":3640},free=456))

    def test_retirement_only_for_registered_disk(self):
        v = Volume(**disk(2))
        meta = dict(Id="cid",Name="/n",Image="image",HostConfig=dict(NetworkMode="none"),
                    Config=dict(Labels={"lain.owner":"token","lain.workspace":"isolated"}),
                    Mounts=[dict(Type="bind",Source=v.source,Destination=TARGET,RW=False)])
        def run(paths):
            check_owned(meta,"token","n","image","cid",kind="isolated",mounts=(),volumes=paths)
        run([v.source])
        for bad in [[],[disk(1)["source"]]]:
            with self.assertRaises(ValueError):
                run(bad)
        meta["Mounts"][0]["RW"] = True
        with self.assertRaises(ValueError):
            run([v.source])

    def test_preflight_validates_before_allocation_and_unwinds_on_failure(self):
        events = []
        @contextmanager
        def fake(root,tools,amount):
            i = len(events)+1
            yield Volume(**disk(i))
            events.append(("released",i))
        def emit(key,**values):
            events.append((key,values["device"]))
        with tempfile.TemporaryDirectory() as temp,patch("volumes.volume",fake),\
             patch("volumes.os.statvfs",return_value=Mock(f_bavail=8192,f_frsize=MIB)):
            with self.assertRaises(ValueError):
                with provision(Path(temp),None,CONFIG,["peer","extra"],emit):
                    self.fail("Overcommitted volume")
            self.assertFalse(events)
            with self.assertRaisesRegex(RuntimeError,"abort"):
                with provision(Path(temp),None,CONFIG,["peer"],emit):
                    raise RuntimeError("abort")
        self.assertEqual(events,[("mounted",1),("mounted",2),("released",2),("unmounted",2),
                                 ("released",1),("unmounted",1)])

    def test_pinned_local_recipe(self):
        entry = dict(iid="sha256:"+"a"*64,local_tag="localhost/lain-deepswe-arm64/test:abc")
        self.assertIn("1000:1000",recipe(entry,1000,1000))
        for bad in [dict(entry,local_tag="remote:latest"),dict(entry,iid="wrong"),
                    dict(entry,local_tag=entry["local_tag"]+"\nRUN echo untrusted")]:
            with self.assertRaises(ValueError):
                recipe(bad,1000,1000)
        with self.assertRaises(ValueError):
            recipe(entry,0,0)

    def test_collection_keeps_original_task_identity(self):
        source = "sha256:"+"1"*64
        prepared = "sha256:"+"2"*64
        task = Task(1,"sample",source,"0"*40,"Fix.","collect",300,30)
        receipt = dict(image=prepared,original=source,tasks=["sample"],head=task.base,
                       trees={"project":"3"*64},remaining=10)
        parent = dict(Id=source,Architecture="arm64",RootFS={"Layers":["base"]})
        child = dict(parent,Id=prepared,RootFS={"Layers":["base","mount"]},Config={"WorkingDir":"/"})
        with patch("volume_image.docker",return_value=json.dumps([parent,child])) as meta:
            self.assertEqual(solver_image(task,receipt),prepared)
            for change in (dict(head="1"*40),dict(original=prepared),dict(remaining=0),dict(tasks=["other"])):
                with self.assertRaises(ValueError):
                    solver_image(task,dict(receipt,**change))
            with tempfile.TemporaryDirectory() as tmp,patch("submission.limits"),\
                 patch("submission.inspect",return_value=dict(Image=prepared)),\
                 patch("submission.docker") as run:
                body = b"test"
                run.return_value = b"4"*40+b"\n0\n"+submission.digest(body).encode()+b"\n"+body
                with self.assertRaises(ValueError):
                    submission.collect(task,"a"*64,Path(tmp))
                result = submission.collect(task,"a"*64,Path(tmp),layer=receipt)
                self.assertEqual(result.task["image"],source)
                result.check(task)
            child["RootFS"]["Layers"][0] = "different"
            meta.return_value = json.dumps([parent,child])
            with self.assertRaises(ValueError):
                solver_image(task,receipt)
