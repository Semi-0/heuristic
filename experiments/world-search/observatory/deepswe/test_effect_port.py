"""Receipt, withdrawal and late completion checks without Docker or transport."""
from pathlib import Path
import queue
import sys
import time
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from effect_port import Effects, ObservationWindow, WorkspaceEffects


def arm(role, ticket):
    return dict(role=role,ticket=ticket,kind="effect",instruction=dict(op="wait"))


class Tickets(unittest.TestCase):
    def setUp(self):
        self.launch = Mock(return_value=None)
        self.poll = Mock()
        self.send = Mock()
        self.emit = Mock()
        self.pump = Effects(self.send,self.emit,dict(wait=self.launch),self.poll,time.monotonic()+10)

    def test_parked_sibling_and_cut(self):
        slow = arm("slow",1)
        self.poll.side_effect = [("fast",2,False),("retry",3,True),("publish",4,True)]
        self.send.side_effect = [dict(status="suspended",steps=[],pending=[slow,arm("retry",3)]),
                                 dict(status="suspended",steps=[],pending=[arm("publish",4)]),
                                 dict(status="completed",steps=[],pending=[])]
        self.pump.run(dict(status="suspended",pending=[slow,arm("fast",2)]))
        self.assertEqual([x.args[0] for x in self.launch.call_args_list],["slow","fast","retry","publish"])
        self.emit.assert_any_call("slow","withdraw",ticket=1,op="wait")

    def test_stale_delivery(self):
        self.poll.return_value = ("worker",1,True)
        with self.assertRaisesRegex(ValueError,"Late"):
            self.pump.run(dict(status="suspended",pending=[arm("worker",2)]))
        self.send.assert_not_called()

    def test_ticket_reuse(self):
        self.poll.return_value = ("worker",1,True)
        self.send.return_value = dict(status="suspended",steps=[],pending=[arm("new",1)])
        with self.assertRaisesRegex(ValueError,"Stale"):
            self.pump.run(dict(status="suspended",pending=[arm("worker",1)]))
        self.launch.assert_called_once()

    def test_duplicate_arms_or_tickets(self):
        for other in (arm("a",2),arm("b",1)):
            with self.assertRaisesRegex(ValueError,"Duplicate"):
                self.pump.dispatch([arm("a",1),other])
        self.launch.assert_not_called()


class Retirement(unittest.TestCase):
    def setUp(self):
        self.emit = Mock()
        self.port = Mock(active={},pending={},closed=True)
        self.adapter = WorkspaceEffects(self.port,Mock(),Mock(),self.emit,base=None,
            initialize=None,start=None,command=None,check=None,feedback=None)
        self.adapter.meter.status.return_value = {"active":0}
        self.adapter.work.jobs = {}
        self.job = dict(id="r",lease=[2,"a"],status="retired")

    def test_clock_keeps_busy_consultant_out_of_eligible_roles(self):
        sample = {"elapsed-ms":300,"remaining-ms":60,
                  "workers":{"left":{},"architect":{"model-ms":50,"last-model-ms":100}}}
        self.adapter.clock = Mock(return_value=sample)
        self.adapter.split(dict(roles=["left"],clock=True,reconsider=True),None)
        self.adapter.meter.observe.side_effect = lambda board:board
        self.adapter.replies["architect"] = {}
        self.port.order.return_value = {"status":"exhausted"}
        self.adapter.order("goal",dict(ready=["left"],consultants=["architect"],purpose="work"))
        eligible,board = self.port.order.call_args.args
        self.assertEqual(eligible,["left"])
        self.assertEqual(board["roster"]["authors"],["left"])
        self.assertNotIn("consultants",board["roster"])
        self.assertEqual(board["roster"]["clock-roles"],["left","architect"])
        self.adapter.clock.assert_called_once_with(["left","architect"])
        self.assertEqual(board["clock"],sample)

    def test_timer_keeps_the_lease(self):
        self.adapter.window = ObservationWindow()
        self.port.active = {"r":[2, "a"]}
        self.port.poll.return_value = dict(ready=[], alarm=dict(delay=50, turn=2))
        ticket = {"inference":arm("inference",3), "@clock":arm("@clock",4)}
        self.adapter.alarm = dict(delay=50,turn=2)
        self.assertEqual(self.adapter.receive(ticket,time.monotonic()+1), ("@clock",4,True))
        self.assertIsNone(self.adapter.alarm)
        self.assertEqual(self.port.active, {"r":[2,"a"]})
        self.emit.assert_called_once_with("goal","timer",delay=50,turn=2)
        row = self.adapter.window.snapshot()["timeline"][-1]
        self.assertEqual((row["source"],row["kind"]),("session","timer"))
        self.port.poll.return_value = dict(ready=[self.job], alarm=dict(delay=50,turn=2))
        self.adapter.alarm = dict(delay=50,turn=2)
        with self.assertRaisesRegex(ValueError, "Unexpected timer"):
            self.adapter.receive(ticket,time.monotonic()+1)

    def test_ready_tool_precedes_timer(self):
        self.adapter.alarm = dict(delay=50,turn=2)
        self.adapter.work.jobs = {"a":1}
        self.adapter.work.receive.return_value = "a",(0,"ok","")
        self.adapter.tool_result = Mock(return_value=0)
        waiting = {"@clock":arm("@clock",4),"a":arm("a",8)}
        self.assertEqual(self.adapter.receive(waiting,time.monotonic()+1), ("a",8,0))
        self.adapter.work.receive.assert_called_once_with(0)
        self.port.poll.assert_not_called()
        self.emit.assert_not_called()

    def test_untimed_tool_does_not_query_model_port(self):
        self.adapter.work.jobs = {"a":1}
        self.adapter.work.receive.return_value = "a",(0,"ok","")
        self.adapter.tool_result = Mock(return_value=0)
        self.assertEqual(self.adapter.receive({"a":arm("a",8)},time.monotonic()+1), ("a",8,0))
        self.port.poll.assert_not_called()

    def test_tool_only_clock_and_stale_owner(self):
        self.adapter.window = ObservationWindow()
        self.adapter.work.jobs = {"a":1}
        self.adapter.work.receive.side_effect = queue.Empty
        self.adapter.alarm = dict(delay=50,turn=4)
        waiting = {"@clock":arm("@clock",4),"a":arm("a",8)}
        self.port.poll.return_value = dict(ready=[],alarm=dict(delay=50,turn=2))
        with self.assertRaisesRegex(ValueError, "Unexpected timer"):
            self.adapter.receive(waiting,time.monotonic()+1)
        self.emit.assert_not_called()
        self.port.poll.return_value = dict(ready=[],alarm=dict(delay=50,turn=4))
        self.assertEqual(self.adapter.receive(waiting,time.monotonic()+1), ("@clock",4,True))
        self.emit.assert_called_once_with("goal","timer",delay=50,turn=4)
        self.adapter.work.launch.assert_not_called()

    def test_explicit_idle_timer_waits_once_without_a_worker(self):
        self.adapter.window = ObservationWindow()
        self.adapter.alarm = dict(delay=50,turn=4)
        self.adapter.await_idle = True
        waiting = {"@clock":arm("@clock",4)}
        self.port.poll.side_effect = [dict(ready=[]),dict(ready=[],alarm=dict(delay=50,turn=4))]
        self.assertEqual(self.adapter.receive(waiting,time.monotonic()+1),("@clock",4,True))
        self.assertFalse(self.adapter.await_idle)
        self.assertEqual(self.adapter.receive(waiting,time.monotonic()+1),("@clock",4,False))
        self.assertEqual(self.port.poll.call_count,2)
        self.emit.assert_called_once_with("goal","timer",delay=50,turn=4)
        self.port.order.assert_not_called()

    def test_idle_or_superseded_timer_is_silent(self):
        for alarm,jobs in ((dict(delay=50,turn=4),{}), (None,{"a":1})):
            self.adapter.alarm, self.adapter.work.jobs = alarm,jobs
            self.assertEqual(self.adapter.receive({"@clock":arm("@clock",4)},time.monotonic()+1),
                             ("@clock",4,False))
            self.assertIsNone(self.adapter.alarm)
        self.port.poll.assert_not_called()
        self.emit.assert_not_called()

    def test_grant_count_has_a_single_recipient(self):
        self.adapter.grant_count = 0
        with self.assertRaisesRegex(ValueError, "No pending count"):
            self.adapter.grants("a",{})
        self.assertEqual(self.adapter.grants("order",{}),0)
        with self.assertRaisesRegex(ValueError, "No pending count"):
            self.adapter.grants("order",{})

    def test_withdrawn_reply_is_inert(self):
        self.adapter.window = ObservationWindow()
        self.adapter.completions.append(self.job)
        self.assertEqual(self.adapter.receive({"inference":arm("inference",3)},time.monotonic()+1),
                         ("inference",3,"withdrawn"))
        self.assertEqual(self.adapter.replies,{})
        row = self.adapter.window.snapshot()["timeline"][-1]
        self.assertEqual((row["source"],row["kind"]),("a","retired"))
        self.assertEqual(set(row), {"source","kind","id","ms"})

    def test_logical_retirement_before_provider(self):
        self.adapter.meter.status.side_effect = [
            dict(active=1,held=12000),dict(active=0,preparing=1),dict(active=0,held=0)]
        self.adapter.drain(time.monotonic()+2)
        self.assertEqual(self.adapter.meter.status.call_count,3)
        self.port.poll.assert_not_called()

    def test_unsettled_provider_never_creates_credit(self):
        for state,error in [(dict(active=1),TimeoutError),(dict(active=1,unresolved=1),ConnectionError),
                            (dict(active=0,held=1),ValueError)]:
            self.adapter.meter.status.return_value = state
            with self.assertRaises(error):
                self.adapter.drain(time.monotonic())
        self.adapter.meter.settle.assert_not_called()

    def test_retired_payload(self):
        self.adapter.completions.append(dict(self.job,result="unexpected"))
        with self.assertRaisesRegex(ValueError,"exposed"):
            self.adapter.drain(time.monotonic()+1)
        self.emit.assert_not_called()

    def test_buffered_result(self):
        self.port.closed = False
        self.adapter.completions.append(dict(self.job,status="accepted",result="obsolete"))
        with self.assertRaisesRegex(ValueError,"before verification"):
            self.adapter.drain(time.monotonic()+1)
        self.port.closed = True
        self.adapter.drain(time.monotonic()+1)
        self.emit.assert_called_once_with("a","ignored",request="r",lease=[2,"a"])
