"""Storage admission, accounting and cleanup contracts without Docker."""
import json
import unittest
from unittest.mock import Mock, patch

import task_adapter as adapter
from scratch import DEV, MIB, PATHS, Scratch, amount, mounts, validate
from workspaces import Workspaces

G = dict(app=3640,home=128,tmp=256,logs=4,shm=4)
PLAN = dict(roles=["one","two","three","four"],primary=4,units=1)
CONFIG = dict(limit=20480,collector=G,worker=G)


class StorageTests(unittest.TestCase):
    def test_ceiling_and_geometry(self):
        supply = Scratch(**CONFIG)
        self.assertEqual(sum(supply.partition(PLAN["roles"]).values()),20480)
        self.assertEqual(sum(supply.partition(["one"]).values()),8192)
        for bad in (True,0,1.0,20481,-1):
            with self.assertRaises(ValueError):
                Scratch(**dict(CONFIG,limit=bad))
            with self.assertRaises(ValueError):
                amount(dict(G,tmp=bad))
        for grant in (dict(G,other=1),{},None):
            with self.assertRaises(ValueError):
                amount(grant)
        for bad in (PLAN["roles"]+["five"],["one","one"],["collector"]):
            with self.assertRaises(ValueError):
                supply.partition(bad)
        with self.assertRaises(ValueError):
            Scratch(20480,G).partition(["one"])

    def test_before_effects(self):
        work = object.__new__(Workspaces)
        work.closed,work.published,work.ids = False,None,{"collector":"c"}
        work.roles = set(PLAN["roles"])
        work.scratch = Scratch(**dict(CONFIG,limit=20479))
        work.resize = Mock()
        with patch("workspaces.create_workspace") as create, self.assertRaisesRegex(ValueError,"ceiling"):
            work.split(PLAN,"")
        create.assert_not_called()
        work.resize.assert_not_called()

    def test_admission_snapshot_cannot_change(self):
        source = dict(G)
        supply = Scratch(20480,source,source)
        source["app"] = 20024
        self.assertEqual(supply.partition(["one"]),dict(collector=4096,one=4096))
        with self.assertRaises(TypeError):
            supply.worker["tmp"] = 512

    def test_mounted_capacity(self):
        host = dict(ReadonlyRootfs=True,Tmpfs=mounts(G),ShmSize=G["shm"]*MIB,
                    LogConfig=dict(Type="none"),Privileged=False)
        meta = dict(HostConfig=host,Mounts=[dict(RW=False)])
        actual = {dst:["tmpfs",G[k]*MIB,0] for k,dst in PATHS.items()}
        actual.update({"/":["ro",0,0],"/dev":["tmpfs",DEV*MIB,0]})
        self.assertEqual(validate(G,meta,actual)["mib"],4096)
        for wrong in [dict(actual,**{"/app":["tmpfs",4096,0]}),dict(actual,**{"/":["rw",0,0]}),
                      dict(actual,extra=["tmpfs",4096,0]),dict(actual,**{"/tmp":["tmpfs",256*MIB,-1]})]:
            with self.assertRaises(ValueError):
                validate(G,meta,wrong)
        for altered in [dict(meta,Mounts=[dict(RW=True)]),
                        *[dict(meta,HostConfig=dict(host,**{key:value})) for key,value in
                          [("ReadonlyRootfs",False),("Tmpfs",{}),("Privileged",True),("ShmSize",1)]]]:
            with self.assertRaises(ValueError):
                validate(G,altered,actual)

    def test_immutable_grant_until_removed(self):
        work = object.__new__(Workspaces)
        work.scratch = Scratch(**CONFIG)
        work.ids = {"collector":"c","one":"w"}
        work.sizes = work.scratch.partition(["one"])
        work.units = {"collector":4,"one":4}
        work.jobs,work.emit = {},Mock()
        with patch("workspaces.limits",return_value={}),patch("workspaces.retire_container") as retire:
            retire.side_effect = ValueError("unconfirmed")
            with self.assertRaises(ValueError):
                work.release("one")
            work.record("state","collector")
            self.assertEqual(work.emit.call_args.kwargs["scratch"]["free"],12288)
            retire.side_effect = None
            work.release("one")
            self.assertEqual(work.emit.call_args.kwargs["scratch"]["free"],16384)

    def test_boundary_preserves_layout(self):
        for client in (adapter.Native(scratch=CONFIG),adapter.portfolio(log_bytes=0,scratch=CONFIG)):
            copy = type(client)(**json.loads(json.dumps(vars(client))))
            self.assertEqual(adapter.scratch_for(copy),Scratch(**CONFIG))
        self.assertIsNone(adapter.scratch_for(adapter.Native()))


if __name__=="__main__":
    unittest.main()
