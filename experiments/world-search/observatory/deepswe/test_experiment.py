"""Observation boundaries. No effects, model, JVM or network."""
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dialogue import Dialogue
from effect_port import ObservationWindow
from pilot import client
from swe.bridge_session import ActivityClock


class Observations(unittest.TestCase):
    def test_clock_uses_receipts_and_preserves_a_measured_zero(self):
        clock = ActivityClock()
        def emit(kind, t, uid, role="left", **data):
            clock.observe(dict(kind=kind, role=role, seconds=t, id=uid, **data))
        emit("model_request",0,"other","architect")
        emit("model_request",1,"a")
        emit("model_reply",1,"b",request="a",result="secret")
        emit("model_request",2,"c")
        emit("retired",2.5,"old",request="a")
        emit("launched",2.5,"d","right")
        first = clock.snapshot(["left","right"],3000,3500)
        emit("retired",3.25,"e",request="c")
        emit("arrived",4,"f","right")
        self.assertEqual(first,{"elapsed-ms":3000,"remaining-ms":500,"workers":{
            "left":{"last-model-ms":0,"model-ms":1000},"right":{"tool-ms":500}}})
        self.assertEqual(clock.snapshot(["left","right"],4000,3500),
                         {"elapsed-ms":4000,"remaining-ms":0,"workers":{
                             "left":{"last-model-ms":1250},"right":{"last-tool-ms":1500}}})

    def port(self, *, enabled=True, roles=("left","right")):
        solve=Mock(active={},pending={})
        work=Mock(jobs={})
        meter=Mock()
        meter.observe.side_effect=lambda board:board
        adapter=Dialogue(solve,work,meter,Mock(),base=None,initialize=None,start=None,
                         check=None,feedback=None,authorize=lambda *_:True)
        adapter.split(dict(roles=list(roles),timeline=enabled),None)
        return adapter

    def test_receipt_scope(self):
        port=self.port()
        for readers in (["left"],["right","left"]):
            port.commands["left"]="echo secret"
            port.tool_result("left",dict(op="shell",readers=readers),3,b"data",b"secret")
        rows=port.window.snapshot()["timeline"]
        self.assertEqual(len(rows),2)
        self.assertEqual({k:v for k,v in rows[-1].items() if k!="ms"},
                         dict(kind="trial",source="left",exit=3,id=2))
        port=self.port(roles=["one"])
        port.commands["one"]="echo private"
        port.tool_result("one",dict(op="shell",readers=["one"]),1,b"",b"error")
        self.assertEqual(len(port.window.rows),1)

    def test_snapshot_is_bounded_and_stable(self):
        window=ObservationWindow()
        first=window.snapshot()
        for _ in range(10):
            window.observe("left","trial",exit=0)
        rows=window.snapshot()["timeline"]
        self.assertEqual([r["id"] for r in rows],list(range(4,12)))
        self.assertEqual([r["id"] for r in first["timeline"]],[1])
        self.assertEqual([r["ms"] for r in rows],sorted(r["ms"] for r in rows))

    def test_rejected_program_cannot_change_retention(self):
        port=self.port()
        order=lambda:port.order("order",dict(ready=["left"],purpose="followup"))
        facts=dict(turn=4,capacity=2,busy=0,draining=0,roster=dict(running=[]))
        port.solve.order.return_value=dict(status="scheduled",idle=2,observations=facts,
            retained=[dict(op="load",source="raw program")])
        self.assertEqual(order(),0)
        self.assertEqual(port.window.actions,[dict(op="load")])
        port.solve.order.return_value=dict(status="invalid",retained=[dict(op="rewrite")])
        self.assertEqual(order(),-1)
        info=port.window.feedback(dict(observations=facts),time.monotonic_ns())
        self.assertEqual(info["retained"],[dict(op="load")])
        self.assertNotIn("raw program",json.dumps(info))
        self.assertNotIn("retained",port.solve.order.call_args.args[1])

    def test_opt_in_and_catalog(self):
        self.assertIsNone(self.port(enabled=False).window)
        with self.assertRaises(ValueError):
            self.port(roles=["not a role"])
        agent=client("ddb",assembly="experiment")
        self.assertIn("experiment:prefer",agent.library)
        self.assertIn("strategy:prior",agent.author)
        self.assertIn("experiment:adopt",agent.author)
        self.assertEqual(agent.initial,client("ddb",assembly="agenda").initial)
