"""Inference transport and reservation controls. No model or Docker."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from meter import Limits, Meter, MODEL, TEMPLATE, TurnLimits, packet, token_input, Refused
from inference import Gateway, Handler


def request():
    return dict(model=MODEL, messages=[dict(role="user",content="hello")],
                stream=True, stream_options={"include_usage":True}, max_completion_tokens=12288)


def usage(prompt=8, completion=2):
    return dict(prompt_tokens=prompt, completion_tokens=completion, total_tokens=prompt+completion)


class Profile(unittest.TestCase):
    def test_lower_grants_require_an_explicit_range(self):
        bounds = TurnLimits(65536,output=1024,minimum_output=16)
        for n in (16,300,1024):
            self.assertEqual(packet(dict(request(),max_completion_tokens=n),bounds)["max_tokens"],n)
        for n in (None,False,1.5,0,-1,15,1025):
            with self.assertRaises(ValueError):
                packet(dict(request(),max_completion_tokens=n),bounds)
        for minimum in (0,-1,True,1025):
            with self.assertRaises(ValueError):
                TurnLimits(65536,output=1024,minimum_output=minimum)

    def test_same_wire_settings(self):
        a = request()
        b = dict(request(), max_tokens=12288, temperature=1.0, chat_template_kwargs=TEMPLATE)
        b.pop("max_completion_tokens")
        self.assertEqual(packet(a,Limits(20000)),packet(b,Limits(20000)))

    def test_native_compaction_requires_one_declared_tool_and_a_bounded_grant(self):
        bounds = TurnLimits(262144,output=32768,minimum_output=256)
        choice = dict(type="function",function=dict(name="t_10_compaction__submit"))
        raw = dict(request(),tools=[choice],tool_choice=choice)
        raw.pop("max_completion_tokens")
        body = packet(raw,bounds)
        self.assertEqual(body["max_tokens"],32768)
        self.assertEqual(body["tool_choice"],choice)
        self.assertEqual(packet(body,bounds),body)
        self.assertEqual(packet(dict(raw,max_tokens=900),bounds)["max_tokens"],900)
        with self.assertRaises(ValueError):
            packet(raw,Limits(262144))
        for change in (dict(tools=[]),dict(tools=[choice,choice]),dict(tools=[dict(type="function")]),
                       dict(tool_choice="auto"),dict(max_tokens=32769),dict(max_tokens=0),
                       dict(max_tokens=1024,tool_choice=dict(type="function",function=dict(name="other")))):
            with self.subTest(change=change), self.assertRaises(ValueError):
                packet(dict(raw,**change),bounds)

    def test_untrusted_overrides(self):
        for changed in [dict(model="other"),dict(stream=False),dict(max_tokens=12288),
                        dict(max_completion_tokens=8192),dict(max_completion_tokens=True),
                        dict(temperature=True),dict(temperature=.8),dict(seed=3),
                        dict(chat_template_kwargs=dict(enable_thinking=False)),
                        dict(messages=[dict(role="user",content=[dict(type="image_url")])]),
                        dict(tool_choice="auto"),dict(stream_options={"include_usage":1})]:
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                packet(dict(request(),**changed),Limits(50000))

    def test_count_only_alias_and_tools(self):
        a = request()
        a.update(tools=[dict(type="function")],tool_choice="auto")
        a["messages"] += [dict(role="assistant",content="",reasoning_content="a"),
                          dict(role="assistant",content="",reasoning="b",reasoning_content="c")]
        original = deepcopy(a)
        body = packet(a,Limits(40000))
        payload = token_input(body)
        self.assertEqual([m["reasoning"] for m in payload["messages"][1:]],["a","b"])
        self.assertEqual(payload["tools"],a["tools"])
        self.assertEqual(a,original)
        self.assertEqual(body["messages"],original["messages"])


class ContextAdmission(unittest.TestCase):
    def dispatch(self, limits, prompt, **changes):
        path = Path(self.enterContext(tempfile.TemporaryDirectory()))/"receipts"
        meter = Meter(path, limits)
        handler = object.__new__(Handler)
        handler.send_error = Mock()
        handler.forward = Mock()
        handler.recording = None
        gate = Gateway(meter, "unix", 42, time.monotonic()+5, measure=lambda *_: prompt)
        raw = dict(request(), max_completion_tokens=limits.output)
        raw.update(changes)
        data = json.dumps(raw).encode()
        handler.rfile = BytesIO(data)
        meter.begin("request")
        handler.dispatch(gate, meter, "request", len(data))
        return handler, meter, [json.loads(row) for row in path.read_text().splitlines()]

    def test_long_prompt_reserves_and_traces_the_actual_wire_cap(self):
        from hashlib import sha256
        limits = TurnLimits(262144, output=32768, minimum_output=256)
        for prompt, expected in ((98304,32768), (99763,31309), (130816,256)):
            with self.subTest(prompt=prompt):
                handler, meter, rows = self.dispatch(limits, prompt)
                handler.send_error.assert_not_called()
                handler.forward.assert_called_once()
                wire = handler.forward.call_args.args[1]
                self.assertEqual(json.loads(wire)["max_tokens"], expected)
                self.assertEqual(rows[2]["digest"], sha256(wire).hexdigest())
                self.assertEqual(rows[2]["requested_cap"], 32768)
                self.assertEqual(rows[3]["cap"], expected)
                self.assertEqual(meter.status()["held"], prompt+expected)
                meter.settle("request", usage(prompt, 2), "stop")
                self.assertEqual(meter.status()["used"], prompt+2)
                self.assertEqual(meter.status()["held"], 0)

    def test_unusable_space_does_not_forward_or_leave_a_hold(self):
        for limits, prompt in ((TurnLimits(262144,output=32768,minimum_output=256),130817),
                               (TurnLimits(262144,output=32768),131073),
                               (Limits(262144,output=32768),99763)):
            handler, meter, rows = self.dispatch(limits, prompt)
            handler.forward.assert_not_called()
            handler.send_error.assert_called_once_with(403)
            self.assertEqual(rows[-1]["reason"], "context")
            self.assertEqual(meter.status()["held"], 0)
            self.assertEqual(meter.status()["preparing"], 0)

    def test_never_increase_smaller_request(self):
        handler, meter, rows = self.dispatch(TurnLimits(262144,output=32768),
                                             99763, max_completion_tokens=1024)
        self.assertEqual(rows[-1]["cap"], 1024)
        self.assertEqual(meter.status()["held"], 99763+1024)


class Ledger(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()))/"receipts"
        self.m = Meter(self.path, Limits(48,calls=6,slots=2,context=32,output=16))

    def begin(self, name="r", prompt=8):
        self.m.begin(name)
        self.m.reserve(name,prompt)

    def test_cancel_does_not_refund(self):
        self.begin()
        self.m.cancel("r")
        self.assertEqual(self.m.observe({})["tokens-held"],24)
        self.assertFalse(self.m.settle("r",usage(),"stop"))
        self.assertEqual(self.m.status()["free"],38)
        with self.assertRaises(ValueError):
            self.m.settle("r",usage(),"stop")
        with self.assertRaises(ValueError):
            self.m.reserve("r",8)
        with self.assertRaises(Refused):
            self.m.begin("r")

    def test_different_turn_sizes_cannot_borrow_each_others_reserve(self):
        self.m = Meter(self.path.with_name("variable"),TurnLimits(48,slots=2,context=32,output=16))
        for key,cap in (("slow",13),("short",2)):
            self.m.begin(key)
            self.m.reserve(key,8,cap)
        self.assertEqual(31,self.m.status()["held"])
        self.m.cancel("slow")
        self.assertEqual(31,self.m.status()["held"])
        self.assertTrue(self.m.settle("short",usage(completion=2),"length"))
        self.assertEqual(21,self.m.status()["held"])
        self.assertFalse(self.m.settle("slow",usage(completion=5),"stop"))
        self.assertEqual(25,self.m.status()["free"])
        self.m.begin("invalid")
        self.m.reserve("invalid",8,3)
        with self.assertRaisesRegex(ValueError,"terminal evidence"):
            self.m.settle("invalid",usage(completion=4),"stop")
        self.assertEqual(11,self.m.status()["held"])
        self.assertEqual(1,self.m.status()["unresolved"])

    def test_unconfirmed_blocks_reuse(self):
        self.begin()
        self.m.uncertain("r","TimeoutError")
        self.assertEqual(self.m.status()["held"],24)
        self.assertEqual(self.m.observe({})["tokens-free"],0)
        with self.assertRaises(Refused):
            self.m.begin("x")
        with self.assertRaises(ValueError):
            self.m.settle("r",usage(),"stop")

    def test_usage_must_reconcile(self):
        self.begin()
        with self.assertRaises(ValueError):
            self.m.settle("r",usage(7),"stop")
        self.assertEqual(self.m.status()["unresolved"],1)
        self.assertEqual(self.m.status()["used"],0)

    def test_stop_during_preparation(self):
        self.m.begin("a")
        self.m.stop()
        with self.assertRaises(Refused):
            self.m.reserve("a",8)
        self.assertEqual(self.m.status()["preparing"],0)
        self.assertEqual(self.m.status()["calls"],1)

    def test_context_limit_and_total_are_separate(self):
        with self.assertRaisesRegex(Refused,"context"):
            self.begin("too-long",17)
        self.begin("a",16)
        with self.assertRaisesRegex(Refused,"tokens"):
            self.begin("b",1)
        self.m.settle("a",usage(16,16),"length")
        self.assertEqual(self.m.status()["free"],16)
        self.assertEqual(self.m.status()["calls"],3)

    def test_concurrent_reservations(self):
        barrier = threading.Barrier(6)
        def run(i):
            barrier.wait(timeout=5)
            try:
                self.begin(str(i))
                return True
            except Refused:
                return False
        with ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(sum(pool.map(run,range(6))),2)
        with self.assertRaisesRegex(Refused,"calls"):
            self.begin("one more")
        for i,row in enumerate(map(json.loads,self.path.read_text().splitlines())):
            self.assertEqual(i,row["seq"])
            self.assertEqual(row["free"]+row["used"]+row["held"],48)
            self.assertLessEqual(row["active"],2)
            self.assertGreaterEqual(row["free"],0)


class Stream(unittest.TestCase):
    def setUp(self):
        path = Path(self.enterContext(tempfile.TemporaryDirectory()))/"receipts"
        self.m = Meter(path,Limits(48,slots=1,context=32,output=16))
        self.m.begin("r")
        self.m.reserve("r",8)
        self.handler = object.__new__(Handler)
        self.handler.server = SimpleNamespace(gate=Gateway(self.m,"http",42,time.monotonic()+3))
        self.handler.send_error = Mock()
        self.handler.send_response = Mock()
        self.handler.send_header = Mock()
        self.handler.end_headers = Mock()
        self.handler.wfile = BytesIO()
        self.stream = b'data: {"choices":[{"finish_reason":"stop"}]}\n\n'
        self.stats = b'data: '+json.dumps(dict(choices=[],usage=usage())).encode()+b'\n\n'
        self.end = b'data: [DONE]\n\n'

    def feed(self, body, status=200):
        response = BytesIO(body)
        response.status = status
        response.getheader = lambda key, fallback: "text/event-stream"
        with patch("inference.http.client.HTTPConnection") as conn:
            conn.return_value.getresponse.return_value = response
            self.handler.forward("r",b"{}")
            conn.return_value.request.assert_called_once()

    def test_disconnect_drains_and_spends(self):
        self.handler.wfile = Mock()
        self.handler.wfile.write.side_effect = BrokenPipeError()
        self.feed(self.stream+self.stats+self.end)
        self.assertIn("r",self.m.cancelled)
        self.assertEqual(self.m.status()["used"],10)
        self.assertFalse(self.m.status()["active"])

    def test_missing_done(self):
        self.feed(self.stream+self.stats)
        self.assertEqual(self.m.status()["held"],24)
        self.assertTrue(self.m.status()["closed"])
        self.assertNotIn(self.end,self.handler.wfile.getvalue())

    def test_missing_usage(self):
        self.feed(self.stream+self.end)
        self.assertEqual(self.m.status()["unresolved"],1)
        self.assertNotIn(self.end,self.handler.wfile.getvalue())

    def test_duplicate_usage(self):
        self.feed(self.stream+self.stats+self.stats+self.end)
        self.assertEqual(self.m.status()["unresolved"],1)
        self.assertNotIn(self.end,self.handler.wfile.getvalue())

    def test_upstream_http_failure(self):
        self.feed(b"",503)
        self.assertEqual(self.m.status()["unresolved"],1)
        self.handler.send_error.assert_called_once_with(502)
        self.assertEqual(self.m.status()["calls"],1)
        self.assertEqual(self.m.status()["held"],24)
