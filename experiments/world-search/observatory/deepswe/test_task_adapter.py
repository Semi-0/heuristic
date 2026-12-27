"""Faults at the common task boundary. No Docker or provider required."""
from dataclasses import replace
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

import submission as s
import task_adapter as a
from task_input import Task, materialize

CID = "1"*64
HEAD = "2"*40
BODY = b"binary patch\x00\xff\n"
IMAGE = "sha256:"+"3"*64
TASK = Task(1,"sample",IMAGE,"0"*40,"Fix this.","collect-command",10800,300)


class Boundary(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.info = self.enterContext(patch.object(s,"inspect",return_value=dict(Image=IMAGE)))
        self.limit = self.enterContext(patch.object(s,"limits"))
        self.command = self.enterContext(patch.object(s,"docker"))
        self.raw = HEAD.encode()+b"\n5\n"+s.digest(BODY).encode()+b"\n"+BODY
        self.command.return_value = self.raw

    def test_exact_export_and_no_overwrite(self):
        receipt = s.collect(TASK,CID,self.home,expected=s.digest(BODY))
        self.assertTrue(receipt.dirty)
        receipt.check(TASK)
        self.limit.assert_called_once_with(CID,8)
        self.assertEqual((self.home/"model.patch").read_bytes(),BODY)
        self.assertIn(TASK.collect,self.command.call_args.args[-1])
        self.assertEqual(self.command.call_args.args[-4],str(TASK.collect_seconds))
        with self.assertRaises(FileExistsError):
            s.collect(TASK,CID,self.home)

    def test_empty_base_distinct_from_missing(self):
        self.command.return_value = f"{TASK.base}\n0\n{s.digest(b'')}\n".encode()
        receipt = s.collect(TASK,CID,self.home)
        self.assertFalse(receipt.dirty)
        self.assertEqual((self.home/"model.patch").read_bytes(),b"")

    def test_stale_selection_or_truncated_output(self):
        with self.assertRaises(ValueError):
            s.collect(TASK,CID,self.home,expected="0"*64)
        self.command.return_value = self.raw[:-1]
        with self.assertRaises(ValueError):
            s.collect(TASK,CID,self.home)
        self.assertFalse((self.home/"model.patch").exists())

    def test_wrong_image(self):
        self.info.return_value = dict(Image="changed")
        with self.assertRaises(ValueError):
            s.collect(TASK,CID,self.home)
        self.command.assert_not_called()

    def test_reject_other_task_on_same_image(self):
        receipt = s.collect(TASK,CID,self.home)
        for task in (replace(TASK,number=2),replace(TASK,instruction="Different test."),
                     replace(TASK,base=HEAD),replace(TASK,collect="other")):
            with self.assertRaises(ValueError):
                receipt.check(task)

    def test_no_grade_before_retirement_or_after_change(self):
        r = s.collect(TASK,CID,self.home)
        with patch.object(s,"materialize",return_value=TASK), patch.object(s,"verifier_inputs") as fetch:
            with self.assertRaises(FileNotFoundError):
                s.verify(self.home,self.home,1,self.home)
            s.write(self.home/"retired.json",dict(producer=CID,patch=r.patch))
            (self.home/"model.patch").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                s.verify(self.home,self.home,1,self.home)
            fetch.assert_not_called()

    def test_wrong_verifier(self):
        r = s.collect(TASK,CID,self.home)
        for host,sha in ((CID[:12],r.patch),("f"*12,"0"*64)):
            raw = f"{host}\n{sha}\n".encode()
            with self.assertRaises(ValueError):
                s.receive(TASK,CID[:12],r.patch,self.home,self.home,{},raw)
        self.assertFalse((self.home/"verifier").exists())

    def test_invalid_assignment(self):
        for number in (0,-1,True,11,"1"):
            with self.assertRaises(ValueError):
                materialize(self.home,self.home,number)

    def test_deadline_is_absolute(self):
        with patch.object(time,"monotonic",return_value=110.5):
            self.assertEqual(a.lifetime(10800),10690)
            with self.assertRaises(TimeoutError):
                a.lifetime(110.5)

    def test_retire_on_bad_mount(self):
        with patch.object(a,"docker",return_value=CID.encode()), \
             patch.object(a,"inspect",return_value={"Image":IMAGE,"Mounts":[
                 dict(Source="/private",Destination="/tests",RW=False)]}), \
             patch.object(a,"retire_container") as retire:
            with self.assertRaises(ValueError):
                with a.sandbox(TASK,[],time.monotonic()+2,Mock()):
                    self.fail("Unexpected admission")
            retire.assert_called_once_with(CID)
