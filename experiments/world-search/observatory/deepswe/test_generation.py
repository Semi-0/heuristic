"""Generation feedback across the model, journal, public plan and replay boundaries."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from dialogue import Dialogue, cut_usage, worker_turn
from meter import Limits, Meter, TurnLimits
from observe_pilot import project


def budget(limits):
    meter = SimpleNamespace(limits=limits, status=lambda:dict(
        closed=False,free=limits.tokens,held=0,used=0,calls=0))
    return Meter.observe(meter,{"roster":{"authors":["left","right"]},
                                "output-fixed":15,"output-min":1,"output-max":50})


def header(board,role):
    solve = Mock(remaining=0,revisions=1,incumbent="policy",memory=None)
    worker_turn(solve,role,"id",1000,goal="work",board=board,purpose="repair",limit=131072)
    return json.loads(solve.start_turn.call_args.kwargs["updates"][0]["content"])


def response(n=2048,reasoning=2048):
    return {"text":'{"action":"inspect","command":"NEVER-PUBLISH"}',"truncated?":True,
            "usage":dict(completion_tokens=n,total_tokens=2071,
                         completion_tokens_details=dict(reasoning_tokens=reasoning,secret="NEVER-PUBLISH"))}


class Feedback(unittest.TestCase):
    def test_fixed_cap_is_visible_but_not_adjustable(self):
        board=budget(Limits(100000,output=2048))
        self.assertNotIn("output-min",board)
        self.assertNotIn("output-max",board)
        self.assertEqual(header(board,"left")["generation_budget"],
            dict(this_turn=2048,fixed=True,includes="reasoning and final response tokens"))

    def test_each_role_gets_its_own_cap(self):
        board=budget(TurnLimits(100000,output=4096,minimum_output=128))
        self.assertNotIn("output-fixed",board)
        board["allocation"]=dict(output_limits={"left":900})
        for name,n in (("left",900),("right",4096)):
            self.assertEqual(header(board,name)["generation_budget"],
                dict(this_turn=n,min=128,max=4096,includes="reasoning and final response tokens"))

    def test_counts_are_bounded_and_optional(self):
        for cap in (None,False,0,131072):
            self.assertFalse(cut_usage(response(),cap))
        self.assertFalse(cut_usage(dict(response(),**{"truncated?":False}),2048))
        for bad in (None,False,-1,2049,5.5,"1"):
            self.assertFalse(cut_usage(response(n=bad),2048))
            self.assertEqual(cut_usage(response(reasoning=bad),2048),dict(cap=2048,completion=2048))
        self.assertEqual(cut_usage(response(2000,0),2048)["reasoning"],0)

    def test_only_the_measurement_crosses_the_boundary(self):
        solve,work,emit=Mock(memory=None),Mock(),Mock()
        port=Dialogue(solve,work,Mock(),emit,base=None,initialize=None,start=None,check=None,
                      feedback=None,authorize=None)
        port.split({"roles":["left","right"],"timeline":True,"action-feedback":True},None)
        port.reserves.update(left=2048,right=4096)
        for role in ("right","left"):
            port.replies[role]=response()
            self.assertEqual(port.intent(role,dict(choices=["inspect","invalid"])),"invalid")
            args=solve.remember.call_args.args
            self.assertEqual(args[4],[role])
            stats=dict(cap=port.reserves[role],completion=2048,reasoning=2048)
            self.assertEqual(json.loads(args[3])["generation"],stats)
            self.assertEqual(emit.call_args_list[-2].kwargs["generation"],stats)
            row=port.window.rows[-1]
            self.assertEqual(row,dict(id=row["id"],ms=row["ms"],source=role,kind="cut-action",**stats))
        self.assertNotIn("NEVER-PUBLISH",str((solve.remember.call_args_list,emit.call_args_list)))
        self.assertFalse(port.commands)
        work.launch.assert_not_called()

    def test_view_checks_the_original_reserve_and_repeated_boards(self):
        def event(kind,**extra):
            return dict(kind=kind,role="left",seconds=0.1,**extra)
        stats=dict(cap=2048,completion=2048,reasoning=2048)
        fault=dict(kind="cut-action",source="left",id=2,ms=0)
        journal=[event("model_request",id="private"),
                 event("context",request="private",projection=dict(
                       ids=[],version=0,tokens=23,reserve=2048)),
                 event("model_reply",request="private",usage=response()["usage"])]
        def show(cost,entry):
            order=event("order",elapsed=0,decision=dict(status="scheduled",
                        observations=dict(timeline=[dict(fault,**entry)])))
            return project(journal+[event("evidence",category="diagnostic",ref="ref",readers=["left"],
                   fault="cut-action",observation=2,generation=cost),order,order],0)
        view=show(stats,stats)
        self.assertEqual(view[3]["generation"],stats)
        self.assertNotIn("NEVER-PUBLISH",json.dumps(view))
        self.assertEqual(view[-1]["diagnostics"],[3])
        for bad in (dict(stats,cap=3000),dict(stats,completion=True),dict(stats,reasoning=0),
                    dict(stats,detail="private"),dict(cap=2048,completion=2048)):
            with self.assertRaises(ValueError):
                show(bad,bad)
            with self.assertRaises(ValueError):
                show(stats,bad)
