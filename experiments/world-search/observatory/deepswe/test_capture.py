"""Bounded subprocess IO, exact values, page access and receipt identity."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tracemalloc
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from capture import Collector, Incomplete, WINDOW, drain, exact, observed
from dialogue import Dialogue, parse
from solve_session import SolveSession


class Streams(unittest.TestCase):
    def test_fragmentation(self):
        for size in (0,1,7,8,9,16,17,100,10000):
            raw = bytes(i%256 for i in range(size))
            for chunk in (1,7,8,9,17,10001):
                reader = Collector(16)
                for offset in range(0,size,chunk):
                    reader.feed(raw[offset:offset+chunk])
                item = reader.result()
                self.assertEqual(len(item),size)
                self.assertEqual(item.kept,min(size,16))
                self.assertEqual(sha256(raw).hexdigest(),item.digest)
                if size<=16:
                    self.assertEqual(item.complete(),raw)
                else:
                    with self.assertRaises(Incomplete):
                        item.complete()
                    self.assertEqual(item.read(6,5),raw[6:8])
                    self.assertEqual(item.read(size-8,20),raw[-8:])
                    with self.assertRaises(ValueError):
                        item.read(8,1)
                if size>8:
                    expected = raw[:4].decode()+"\n[... "+str(size-8)+" bytes omitted ...]\n"
                    self.assertEqual(item.excerpt(8),expected+raw[-4:].decode("utf-8","replace"))

    def test_both_pipes_while_stdin_is_blocked(self):
        script = """import sys
sys.stderr.buffer.write(b'e' * 262144)
sys.stderr.flush()
sys.stdout.buffer.write(sys.stdin.buffer.read())"""
        data = bytes(range(256))*2048
        self.assertEqual(data,exact([sys.executable,"-c",script],data=data,timeout=4))

    def test_oversized_exact_and_failure(self):
        with self.assertRaises(Incomplete):
            exact([sys.executable,"-c","print('x'*999)"],limit=512)
        with self.assertRaises(subprocess.CalledProcessError) as failed:
            exact([sys.executable,"-c","import sys;print('x'*999);sys.exit(23)"],limit=512)
        self.assertEqual(failed.exception.returncode,23)
        self.assertLessEqual(len(failed.exception.output),512)

    def test_timeout_after_pipes_close(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            exact([sys.executable,"-c","import os,time;os.close(1);os.close(2);time.sleep(20)"],timeout=.15)

    def test_whole_stream_cost(self):
        script = """import os
for i in range(512):
    os.write(2,b'e'*65536)
    os.write(1,b'x'*65536)
raise SystemExit(7)"""
        proc = subprocess.Popen([sys.executable,"-c",script],
                                stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        tracemalloc.start()
        try:
            code,out,err = drain(proc,timeout=10)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(code,7)
        for data,byte in [(out,b"x"),(err,b"e")]:
            h = sha256()
            for _ in range(512):
                h.update(byte*65536)
            self.assertEqual((len(data),data.kept,data.digest),(33554432,WINDOW,h.hexdigest()))
        print("Drained",len(out)+len(err),"bytes, kept",out.kept+err.kept,"peak Python bytes",peak)
        self.assertLess(peak,2*1024*1024)


class Lookup(unittest.TestCase):
    def setUp(self):
        self.solve = Mock(retracted=set())
        self.work = Mock()
        self.port = Dialogue(self.solve,self.work,None,Mock(),base=None,initialize=None,start=None,
                             check=None,feedback=None,authorize=Mock(return_value=False))
        self.port.roles = ["a","b"]
        self.port.commands["a"] = "run"
        self.output = b"x"*8000+b"private-detail"+b"y"*90000
        self.port.tool_result("a",dict(op="shell",readers=["a"]),0,observed(self.output),b"")
        self.action = dict(action="inspect",output="turn-1",stream="stdout",offset=8000)

    def request(self, role, **args):
        self.port.replies[role] = {"text":json.dumps(dict(self.action,**args)),"truncated?":False}
        return self.port.intent(role,dict(choices=["inspect","share","invalid"]))

    def read(self, role, **args):
        self.assertEqual(self.request(role,**args),"inspect")
        return self.port.shell(role,dict(op="shell",readers=[role]))

    def test_page_is_private_and_needs_the_original(self):
        self.assertNotIn("private-detail",self.solve.remember.call_args.args[3])
        self.assertEqual(self.read("a"),0)
        evidence = self.solve.remember.call_args
        self.assertEqual(evidence.kwargs["needs"],["turn-1"])
        self.assertEqual(evidence.args[-1],["a"])
        self.assertEqual(json.loads(evidence.args[3])["text"],self.output[8000:8512].decode())
        self.work.launch.assert_not_called()
        self.port.authorize.assert_not_called()
        self.assertFalse(self.port.accepted)

    def test_no_cross_reader_or_silent_gap(self):
        for actor,kwargs in [("b",{}),("a",dict(offset=40000)),("a",dict(stream="stderr")),
                             ("a",dict(output="turn-137"))]:
            self.assertEqual(self.read(actor,**kwargs),1)
            evidence = self.solve.remember.call_args
            self.assertEqual(evidence.args[1],"diagnostic")
            self.assertNotIn("private-detail",evidence.args[3])
        self.assertEqual(self.request("a"),"inspect")
        with self.assertRaisesRegex(ValueError,"private reader"):
            self.port.shell("a",dict(readers=["a","b"]))
        self.work.launch.assert_not_called()

    def test_retraction(self):
        client = object.__new__(SolveSession)
        client.closed,client.counted,client.retracted = False,True,self.solve.retracted
        client.send,client.emit = Mock(return_value={"withdrawn":["turn-1"]}),Mock()
        client.retract("turn-1")
        self.assertEqual(self.read("a"),1)
        self.work.launch.assert_not_called()

    def test_invalid_queries(self):
        for bad in [dict(action="share"),dict(offset=-1),dict(offset=False),dict(offset=2**63),
                    dict(command="pwd"),dict(stream="stdin"),dict(output="../other")]:
            self.assertEqual(self.request("a",**bad),"invalid")
        self.assertEqual(parse({"truncated?":True,"text":json.dumps(self.action)},["inspect"]),
                         {"action":"invalid"})
        self.work.launch.assert_not_called()

    def test_oversized_diff_has_no_proof(self):
        self.work.snapshot.side_effect = Incomplete()
        self.assertEqual(self.port.submit("a",{}),"empty")
        self.assertFalse(self.port.snapshots)
        self.assertFalse(self.port.accepted)
        self.assertEqual(self.solve.remember.call_args.args[1],"diagnostic")
