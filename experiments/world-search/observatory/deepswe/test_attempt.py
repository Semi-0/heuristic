"""Owner boundary controls without a JVM, inference or containers."""
from concurrent.futures import Future
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from attempt import Attempt
from effect_port import Effects
from meter import Limits, Meter, Refused
from workspaces import Workspaces
from retained import LogStore
from capture import Collector


class DeadlineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.meter = Meter(root/"meter", Limits(25000))
        self.owner = Attempt(root/"owner",self.meter,time.monotonic()+10)

    def test_return_after_deadline_is_not_a_proof(self):
        state = dict(status="suspended",pending=[
            dict(role="agent",ticket=7,kind="effect",instruction=dict(op="publish"))])
        send = Mock(return_value=dict(status="completed",steps=[],pending=[],support=3))
        emit = Mock()
        effects = Effects(send,emit,{"publish":lambda *_:True},None,2)
        with patch("effect_port.time.monotonic",side_effect=[1,1,1,1,3]):
            with self.assertRaises(TimeoutError):
                effects.run(state)
        send.assert_called_once_with("resume", ticket=7, value=True)
        self.assertEqual(["effect"],[c.args[1] for c in emit.call_args_list])

    def test_no_extension_or_reopening(self):
        with self.owner as owner:
            with self.assertRaises(ValueError):
                owner.shorten(owner.deadline+1)
        with self.assertRaises(ValueError):
            owner.check()
        with self.assertRaises(Refused):
            self.meter.begin("new")

    def test_cancel_during_call(self):
        m = self.meter
        m.begin("old")
        m.reserve("old",100)
        with self.assertRaises(TimeoutError):
            with self.owner as owner:
                def finish(op):
                    owner.shorten(time.monotonic()-.01)
                    return {"status":"completed"}
                owner.channel(finish)("resume")
        self.assertEqual(m.cancelled,{"old"})
        self.assertEqual(m.status()["held"],12388)
        self.assertEqual("timeout",owner.reason)
        self.assertFalse(m.settle("old",dict(prompt_tokens=100,completion_tokens=1,total_tokens=101),"stop"))
        self.assertEqual(m.status()["used"],101)

    def test_timer_closes_during_blocked_handler(self):
        latch = threading.Event()
        original = self.meter.stop
        def close():
            original()
            latch.set()
        with patch.object(self.meter,"stop",close), self.assertRaises(TimeoutError):
            with self.owner as owner:
                owner.shorten(time.monotonic()+.02)
                self.assertTrue(latch.wait(2))
                with self.assertRaises(Refused):
                    self.meter.begin("late")
        events = [json.loads(s) for s in owner.path.read_text().splitlines()]
        self.assertEqual(["opened","cutoff","exit"],[e["action"] for e in events])
        self.assertFalse(owner.timer.is_alive())

    def test_lost_provider_blocks_later_effects(self):
        self.meter.begin("call")
        self.meter.reserve("call",40)
        send = Mock()
        with self.assertRaises(ConnectionError):
            with self.owner as owner:
                self.meter.uncertain("call","missing")
                owner.channel(send)("order")
        send.assert_not_called()
        self.assertEqual("unconfirmed",owner.reason)
        self.assertEqual(12328,self.meter.status()["held"])

    def test_no_implicit_success_with_outstanding_work(self):
        with self.assertRaisesRegex(ValueError,"Unsettled"):
            with self.owner:
                self.meter.begin("pending")
        self.assertTrue(self.meter.status()["closed"])

    def test_cleanup_even_when_recording_fails(self):
        work = object.__new__(Workspaces)
        work.ids = {"collector":"c","a":"a","b":"b"}
        work.units = {"collector":6,"a":1,"b":1}
        work.jobs = {"b":Future()}
        work.jobs["b"].set_result((137,b"",b""))
        work.emit = Mock(side_effect=OSError("disk"))
        work.readers = Mock()
        work.logs = LogStore(1024)
        self.addCleanup(work.logs.close)
        stream = Collector(8,work.logs.command(32))
        stream.feed(b"0123456789")
        self.assertEqual(stream.result().stored,2)
        with patch("workspaces.retire_container") as retire:
            with self.assertRaisesRegex(RuntimeError,"cleanup incomplete"):
                work.__exit__()
        self.assertEqual(["a","b"],[c.args[0] for c in retire.call_args_list])
        self.assertEqual({},work.jobs)
        self.assertTrue(work.closed)
        self.assertTrue(work.logs.file.closed)
