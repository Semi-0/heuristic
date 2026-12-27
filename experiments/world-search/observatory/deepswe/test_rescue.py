"""An admitted alternate is a Lain decision. The driver only relays receipts."""
import json
import unittest
from unittest.mock import Mock

from effect_port import ObservationWindow
from observe_pilot import project
from solve_session import SolveSession


class RescueTest(unittest.TestCase):
    def setUp(self):
        self.send=Mock(return_value={"opened":True})
        self.port=SolveSession(self.send,None,Mock(),["a"],2,"base")
        self.scheduled=dict(status="scheduled",issued=[],remaining=2,cancel=[])
        self.send.return_value=dict(self.scheduled,rescue=0)
        self.port.order(["a"],{})

    def test_only_the_flow_can_request_reentry(self):
        self.send.return_value=dict(status="invalid",recoverable=0)
        self.assertEqual(self.port.order(["a"],{})["recoverable"],0)
        self.assertEqual(self.port.remaining,2)
        self.assertEqual(self.port.incumbent,"base")
        self.assertNotIn("recover",self.send.call_args.kwargs)
        self.send.return_value=dict(self.scheduled,reentry=0)
        self.port.order(["a"],{},recover=True)
        self.assertTrue(self.send.call_args.kwargs["recover"])
        self.assertIsNone(self.send.call_args.kwargs["source"])
        self.assertEqual((self.port.revisions,self.port.rejected),(0,0))
        with self.assertRaises(ValueError):
            self.port.order(["a"],{},source="other",recover=True)

    def test_rejected_proposal_and_unhandled_failure(self):
        self.send.return_value=dict(status="invalid",error="no grant")
        self.port.order(["a"],{},author="a",source="new")
        self.assertEqual((self.port.incumbent,self.port.rejected),("base",1))
        for recover in (False,True):
            with self.assertRaisesRegex(ValueError,"no grant"):
                self.port.order(["a"],{},recover=recover)

    def test_grant_scope(self):
        window=ObservationWindow()
        decision=dict(observations=dict(turn=3))
        self.assertEqual(window.feedback(dict(decision,reentry=0),0)["reentry"],0)
        self.assertNotIn("reentry",window.feedback(decision,0))
        self.assertNotIn("reentry",window.snapshot())

    def test_link_without_revealing_the_label(self):
        def event(status="scheduled",**fields):
            return dict(kind="order",role="goal",elapsed=1,seconds=1,
                        decision=dict(status=status,**fields))
        plan=event(rescue=64261)
        bad=event("invalid",recoverable=64261,error="secret")
        good=event(reentry=64261,observations={"resume-at":64261})
        rows=project([plan,event("invalid"),bad,event("consume"),good],0)
        self.assertEqual(rows[4]["failedWake"],2)
        self.assertEqual(rows[2]["rescueFrom"],0)
        self.assertEqual(rows[4]["rescueFrom"],0)
        self.assertNotRegex(json.dumps(rows),"64261|secret")
        for history in ([bad],[plan,good],[plan,bad,good,good],[plan,event(),bad],
                        [plan,bad,bad],[plan,event("invalid",recoverable=4)],
                        [plan,bad,event(reentry=64261,observations={"resume-at":1})],
                        [plan,bad,event(reentry=64261)],[event(rescue=True)],[event(rescue=65536)]):
            with self.assertRaises(ValueError):
                project(history,0)
