"""The observation codec never chooses a route or certifies a label."""
import json
import unittest
from hashlib import sha256
from unittest.mock import Mock

from pilot import client
from dialogue import Dialogue, parse
from open_control import CASES, responses
from solve_session import SolveSession
from effect_port import ObservationWindow


class OpenPlanTest(unittest.TestCase):
    def test_brief_is_scoped_to_one_offer(self):
        window = ObservationWindow()
        grant = dict(observations=dict(turn=4))
        brief = dict(credits=["wrong"], verified=True, turn=0)
        feedback = window.feedback(dict(grant, brief=brief), 0)
        self.assertEqual(feedback["turn"], 4)
        self.assertEqual(feedback["brief"], brief)
        self.assertNotIn("verified", feedback)
        self.assertNotIn("brief", window.snapshot())
        self.assertNotIn("brief", window.feedback(grant, 0))

    def test_order_preserves_source_boundaries(self):
        send, emit = Mock(), Mock()
        send.return_value = dict(opened=True)
        port = SolveSession(send, None, emit, ["left"], 3, "base", "library")
        scheduled = dict(status="scheduled", issued=[], remaining=3, cancel=[])
        send.return_value = scheduled
        port.order([], {})
        self.assertEqual(send.call_args.kwargs["source"], ["library", "base"])
        self.assertEqual(emit.call_args.kwargs["source"], "base")
        self.assertEqual(emit.call_args.kwargs["library_sha256"], sha256(b"library").hexdigest())
        port.order([], {})
        self.assertIsNone(send.call_args.kwargs["source"])
        self.assertNotIn("library_sha256", emit.call_args.kwargs)
        send.return_value = dict(status="invalid")
        port.order([], {}, author="left", source="partial", truncated=True)
        self.assertEqual(send.call_args.kwargs["source"], "")
        self.assertNotIn("library_sha256", emit.call_args.kwargs)
        self.assertEqual(port.incumbent, "base")
        send.return_value = scheduled
        port.order([], {}, author="left", source="new")
        self.assertEqual(send.call_args.kwargs["source"], ["library", "new"])
        self.assertEqual(port.incumbent, "new")

    def test_strict_codec(self):
        choices=["yield","signal","invalid"]
        for text in ['{"action":"yield","name":"wrong"}','{"action":"signal"}',
                     '{"action":"signal","name":"a","name":"b"}',
                     '{"action":"signal","name":"a","exit":0}',
                     '{"action":"signal","name":"a","source":"peer"}',
                     *(json.dumps(dict(action="signal",name=n))
                       for n in (False,0,{},"","-","a"*35,"ABC","a1","a/b","a\n"))]:
            self.assertEqual(parse({"truncated?":False,"text":text},choices),{"action":"invalid"})
        for obj in [dict(action="yield"),dict(action="signal",name="a"*34)]:
            reply={"truncated?":False,"text":json.dumps(obj)}
            self.assertEqual(parse(reply,choices),obj)
            self.assertEqual(parse(reply,["share","inspect","invalid"]),{"action":"invalid"})
            self.assertEqual(parse({**reply,"truncated?":True},choices),{"action":"invalid"})

    def test_observation_only(self):
        port=Dialogue(Mock(),Mock(jobs={}),Mock(),Mock(),base=None,initialize=None,start=None,
                      check=None,feedback=None,authorize=lambda *_:False)
        port.split(dict(roles=["one","two"],timeline=True,signals=True),None)
        for label in ["trial","refutation","pruned"]:
            port.replies["one"]={"truncated?":False,"text":json.dumps(dict(action="signal",name=label))}
            self.assertEqual(port.intent("one",dict(choices=["signal","yield"])),"signal")
            row=port.window.snapshot()["timeline"][-1]
            self.assertEqual(row["kind"],"signal-"+label)
            self.assertEqual(row["source"],"one")
            self.assertNotIn("exit",row)
        before=port.window.snapshot()
        port.replies["one"]={"truncated?":False,"text":'{"action":"yield"}'}
        self.assertEqual(port.intent("one",dict(choices=["yield"])),"yield")
        self.assertEqual(before,port.window.snapshot())
        self.assertFalse(port.replies or port.commands or port.refused or port.accepted)
        port.solve.order.assert_not_called()
        port.work.launch.assert_not_called()

    def test_one_interface(self):
        active=client("ddb",assembly="open")
        self.assertIn("agenda:dispatch",active.initial)
        self.assertIn('"action":"start"',active.author)
        self.assertNotIn('"action":"start"',client("ddb",assembly="restart").author)
        self.assertEqual(vars(client("autolith",assembly="open")),vars(client("autolith")))
        self.assertIn("(define plan:route",active.library)
        for label in ["violet","assist","consult:offer"]:
            self.assertNotIn(label,active.author+active.library)
        for case in CASES:
            self.assertEqual(len(responses(case)["architect"]),1)
