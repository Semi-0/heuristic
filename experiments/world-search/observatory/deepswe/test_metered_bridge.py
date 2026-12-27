"""Control the lease lifecycle without a JVM, a model or the kernel."""
from contextlib import contextmanager
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from metered_bridge import Interpreter, session


class Leases(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.owner = self.enterContext(Interpreter(self.home/"owner",4))
        self.attempts = []
        self.endpoints = []
        self.closed = []
        self.reply = None

    @contextmanager
    def factory(self, root, *, environment):
        @contextmanager
        def issue(journal):
            def channel(op,**fields):
                if op=="seek":
                    self.endpoints.append((environment["OBS_INFERENCE_PORT"],fields))
                    if self.reply is not None:
                        return {"trace-scope":self.reply,"opening":{}}
                    if "meter-port" in fields:
                        scope = uuid.uuid4().hex
                        (root/"model-traces"/scope).mkdir(parents=True)
                        return {"trace-scope":scope,"opening":{}}
                return {"cancelled":True}
            yield channel
        try:
            yield Mock(issue=issue,close=lambda:self.closed.append("discard"))
        finally:
            self.closed.append("exit")

    def lease(self,port,**kw):
        path = self.home/str(len(self.attempts))
        path.mkdir()
        self.attempts.append(path)
        return session(self.factory,Mock(path=path),("127.0.0.1",port),kw.get("slots",4),
                       kw.get("owner",self.owner))

    def test_scoped_traces_and_ports(self):
        for port in [49341,49218]:
            with self.lease(port) as send:
                self.assertEqual(send("seek",runner="portfolio"),dict(opening={}))
                send("cancel")
        self.assertEqual(self.endpoints,[("lease",{"runner":"portfolio","meter-port":p})
                                        for p in (49341,49218)])
        targets = [(p/"model-traces").resolve(strict=True) for p in self.attempts]
        self.assertNotEqual(*targets)
        self.assertTrue(all(t.parent==self.owner.root/"model-traces" for t in targets))
        self.assertFalse(self.closed)

    def test_cold_legacy_channel(self):
        with self.lease(49341,owner=None) as send:
            send("seek")
            send("cancel")
        self.assertEqual(self.endpoints,[("49341",{})])
        self.assertEqual(self.closed,["exit"])
        self.assertFalse((self.attempts[0]/"model-traces").exists())

    def test_overlapping_owners_do_not_mutate_the_driver(self):
        before = dict(os.environ)
        with self.lease(49341) as warm, self.lease(49342,owner=None) as cold:
            self.assertEqual(os.environ,before)
            warm("seek")
            cold("seek")
            cold("cancel")
            warm("cancel")
        self.assertEqual(self.endpoints,[("lease",{"meter-port":49341}),("49342",{})])

    def test_invalid_quota_and_route(self):
        for port in (0,-1,65536,18320,"1",False):
            with self.assertRaises(ValueError),self.lease(port):
                self.fail()
        with self.assertRaises(ValueError),self.lease(49495,slots=2):
            self.fail()
        self.assertFalse(self.endpoints)

    def test_no_aliases_or_existing_trace_target(self):
        for self.reply in ("../escape","a"*32):
            with self.assertRaises(ValueError),self.lease(49341) as send:
                send("seek")
        self.assertEqual(self.closed,["discard"]*2)

    def test_no_retargeting_or_overlap(self):
        with self.lease(49341) as send:
            with self.assertRaises(ValueError),self.lease(49342):
                self.fail()
            with self.assertRaisesRegex(ValueError,"owner"):
                send("seek",**{"meter-port":49344})
            self.assertFalse(self.endpoints)
            send("seek")
            send("cancel")
        self.assertFalse(self.closed)

    def test_exit_discards_even_if_cancel_succeeds(self):
        with self.assertRaises(TimeoutError),self.lease(49341) as send:
            send("seek")
            send("cancel")
            raise TimeoutError
        self.assertEqual(self.closed,["discard"])
        self.owner.close()
        with self.assertRaises(ValueError),self.lease(49341):
            self.fail()
