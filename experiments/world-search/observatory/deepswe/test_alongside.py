"""Checks for two independent actions authorized by a single worker reply."""
import json
from unittest import TestCase
from unittest.mock import Mock

from pilot import client
from dialogue import Dialogue, parse
from observe_pilot import project

BOTH = ("inspect+revise", "share+revise")
OLD = ("inspect", "share", "revise", "submit", "leave")


def reply(name, **fields):
    return {"text": json.dumps({"action": name, **fields}), "truncated?": False}


class AlongsideTest(TestCase):
    def test_strict_envelope(self):
        for name in BOTH:
            example = reply(name, source="a", command="pwd")
            for bad in [reply(name), reply(name, command="pwd"), reply(name, source="b"),
                        dict(example, **{"truncated?": True}),
                        dict(example, text=example["text"][:-1]+',"source":"evil"}')]:
                self.assertEqual(parse(bad, BOTH), {"action":"invalid"})
            good = dict(command="pwd", source="(define a 1)")
            for extra in [dict(command=" \n"), dict(command="\0"), dict(command=[]),
                          dict(source=1), dict(source=" "), dict(source="a\0b"), dict(output="turn-1"),
                          dict(readers=["x"]), dict(author="a"), dict(retain=False),
                          dict(retain=-1), dict(retain=2**63)]:
                self.assertEqual(parse(reply(name, **{**good, **extra}), BOTH), {"action":"invalid"})
            for fields in [good, dict(good, retain=0), dict(good, retain=100)]:
                message = reply(name, **fields)
                self.assertEqual(parse(message, OLD), {"action":"invalid"})
                self.assertEqual(parse(message, BOTH), dict(action=name, **fields))

    def test_authorization_and_rejection_are_independent(self):
        for name in BOTH:
            solve, work, emit = Mock(), Mock(jobs={}), Mock()
            solve.author_receipt = dict(error="unknown role")
            solve.order.return_value = dict(status="invalid")
            port = Dialogue(solve, work, Mock(), emit, base=None, initialize=None, start=None,
                            check=None, feedback=None, authorize=lambda r,c:False)
            port.roles = ["a","b"]
            port.replies["a"] = reply(name, source="proposed", command="pwd")
            self.assertEqual(port.intent("a", dict(choices=BOTH)), name)
            solve.order.assert_not_called()
            self.assertEqual(port.order("order",dict(ready=["b"],purpose="revision",author="a")),-1)
            self.assertEqual(solve.order.call_args.kwargs,dict(source="proposed",author="a",truncated=False))
            args = solve.remember.call_args.args
            self.assertEqual((args[1], args[4]), ("diagnostic", ["a"]))
            self.assertEqual(json.loads(args[3])["reason"],"unknown role")
            with self.assertRaisesRegex(ValueError, "outside fixture"):
                port.shell("a", dict(readers=["a"]))
            work.launch.assert_not_called()

    def test_reject_incomplete_before_either_effect(self):
        port = Dialogue(Mock(),Mock(jobs={}),Mock(),Mock(),base=None,initialize=None,start=None,
                        check=None,feedback=None,authorize=Mock())
        port.roles = ["a"]
        for name in BOTH:
            message = reply(name, source="proposed", command="pwd")
            message["truncated?"] = True
            port.replies["a"] = message
            self.assertEqual(port.intent("a", dict(choices=BOTH)), "invalid")
            self.assertFalse(port.replies or port.commands)
        port.solve.order.assert_not_called()
        port.work.launch.assert_not_called()

    def test_projection_is_bounded_and_links_both_arms(self):
        def event(k, r="left", **data):
            return dict(kind=k,role=r,seconds=1.0,raw="never-publish",**data)
        events = [event("intent",action="share+revise",source="never-publish"),
                  event("intent","right",action="signal",name="never-publish"),
                  event("launched",command="never-publish"),
                  event("order",decision=dict(status="invalid"),elapsed=0.1),
                  event("withdraw",op="shell"),event("withdraw",op="arrival"),
                  event("intent",action="yield")]
        rows = project(events,0)
        self.assertNotIn("never-publish",json.dumps(rows))
        self.assertEqual((len(rows),rows[2]["intent"],rows[3]["intent"],rows[4]["launch"]),(6,0,0,2))
        with self.assertRaises(ValueError):
            project([event("intent",action="free text")],0)

    def test_profile(self):
        profile = client("ddb",assembly="open")
        self.assertIn("plan:team",profile.author)
        self.assertNotIn("+revise",profile.author)
        self.assertEqual(vars(client("autolith",assembly="open")),vars(client("autolith")))
