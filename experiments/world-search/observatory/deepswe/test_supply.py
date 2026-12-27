"""Receipt, ownership and concurrent capacity checks without Docker or inference."""
import concurrent.futures
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from meter import Meter, Limits, Refused
from supply import Supply
from workspaces import retire_owned

USAGE = dict(prompt_tokens=64,completion_tokens=12,total_tokens=76)
RECEIPT = {"state":"released","request-id":"old","usage":USAGE,"finish":"stop"}


class SupplyTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.store = Supply.create(self.root/"provider",2)
        self.limits = Limits(60000,slots=2)

    def test_competing_owners_share_a_physical_ceiling(self):
        barrier = threading.Barrier(6)
        def race(i):
            other = Supply(self.store.root)
            with other.owner() as a:
                meter = Meter(self.root/str(i), self.limits, supply=a)
                meter.begin(str(i))
                barrier.wait(timeout=10)
                try:
                    meter.reserve(str(i),64)
                    return None
                except Refused as e:
                    self.assertEqual(0,meter.status()["preparing"])
                    return str(e)
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            outcomes = list(pool.map(race,range(6)))
        self.assertCountEqual([None,None,"slots","slots","slots","slots"],outcomes)
        with self.store.owner() as observer:
            self.assertEqual(dict(limit=2,outside=2,unresolved=2),observer.snapshot())

    def test_own_reservations_are_already_on_the_lain_board(self):
        with self.store.owner() as a, self.store.owner() as b:
            self.assertIsNone(a.reserve("old",64,100))
            self.assertEqual(dict(limit=2,outside=0,unresolved=0),a.snapshot())
            self.assertEqual(dict(limit=2,outside=1,unresolved=0),b.snapshot())
            self.assertFalse(self.store.confirm(a.token,RECEIPT))
            self.assertEqual("duplicate",b.reserve("old",64,100))
            self.assertIsNone(b.reserve("new",64,100))
            self.assertEqual("slots",b.reserve("overflow",64,100))
            a.settle("old",USAGE,"stop")
            self.assertIsNone(b.reserve("third",64,100))
            self.assertEqual(dict(calls=1,used=76,held=0,busy=0),self.store.charges(a.token))

    def test_unconfirmed_survives_close_bad_usage_and_reopen(self):
        with self.store.owner() as a:
            m = Meter(self.root/"meter",self.limits,supply=a)
            m.begin("old")
            m.reserve("old",64)
            with self.assertRaises(ValueError):
                m.settle("old",dict(USAGE,prompt_tokens=63),"stop")
            m.stop()
        store = Supply(self.store.root)
        with store.owner() as b:
            self.assertEqual(dict(limit=2,outside=1,unresolved=1),b.snapshot())
            self.assertFalse(store.confirm(b.token,RECEIPT))
            self.assertFalse(store.confirm(a.token,dict(RECEIPT,state="cancel")))
            self.assertFalse(store.confirm(a.token,{**RECEIPT,"request-id":"other"}))
            for bad in [None,dict(USAGE,total_tokens=75),dict(USAGE,completion_tokens=True),
                        dict(USAGE,prompt_tokens=65),dict(USAGE,completion_tokens=12289,total_tokens=12353)]:
                with self.assertRaises(ValueError):
                    store.confirm(a.token,dict(RECEIPT,usage=bad))
            self.assertEqual(dict(calls=1,used=0,held=12352,busy=1),store.charges(a.token))
            self.assertTrue(store.confirm(a.token,RECEIPT))
            self.assertFalse(store.confirm(a.token,RECEIPT))
            self.assertEqual(dict(calls=1,used=76,held=0,busy=0),store.charges(a.token))
            self.assertEqual(0,b.snapshot()["outside"])
        with self.assertRaises(ValueError):
            a.reserve("stale",64,100)

    def test_live_lock_and_partial_cleanup(self):
        cleanup = Mock()
        with self.store.owner() as a:
            a.tool("sha256:"+"a"*64)
            a.tool("sha256:"+"b"*64)
            with self.assertRaises(BlockingIOError):
                self.store.recover(a.token,cleanup)
            cleanup.assert_not_called()
        cleanup.side_effect = [OSError("lost daemon"),None,None]
        with self.assertRaisesRegex(RuntimeError,"incomplete"):
            self.store.recover(a.token,cleanup)
        self.assertEqual(2,cleanup.call_count)
        self.assertEqual(1,self.store.recover(a.token,cleanup))
        self.assertEqual(0,self.store.recover(a.token,cleanup))
        self.assertEqual(cleanup.call_args_list[0],cleanup.call_args_list[2])

    def test_label_mismatch_cannot_remove_a_container(self):
        cid,owner,image,name = "a"*64,"b"*32,"sha256:"+"c"*64,"lain-tool-"+"d"*32
        meta = dict(Id=cid,Name="/"+name,Image=image,Mounts=[],HostConfig=dict(NetworkMode="none"),
                    Config=dict(Labels={"lain.owner":"c"*32,"lain.workspace":"isolated"}))
        with patch("workspaces.docker",side_effect=[cid.encode(),json.dumps([meta]).encode()]), \
             patch("workspaces.retire_container") as retire:
            with self.assertRaisesRegex(ValueError,"Foreign"):
                retire_owned(owner,name,image,cid)
            retire.assert_not_called()
        with patch("workspaces.docker",return_value=b""):
            with self.assertRaisesRegex(ValueError,"unconfirmed"):
                retire_owned(owner,name,image,None)

    def test_no_accidental_reset_or_different_ceiling(self):
        with self.assertRaises(FileExistsError):
            Supply.create(self.store.root,2)
        with self.store.owner() as a:
            with self.assertRaisesRegex(ValueError,"ceiling"):
                Meter(self.root/"meter",Limits(20000),supply=a)
