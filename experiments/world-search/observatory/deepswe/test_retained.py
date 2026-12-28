"""Independent byte, visibility and concurrency checks. No external processes."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from retained import LogStore, BLOCK
from capture import Collector, Incomplete, WINDOW, observed
from dialogue import Dialogue, parse, shell_output


class Logs(unittest.TestCase):
    def store(self, size):
        store = LogStore(size)
        self.addCleanup(store.close)
        return store

    def test_expanded_shell_result_keeps_middle_and_error(self):
        out = observed(b"a"*12000+b"middle"+b"z"*12000)
        err = observed(("Δ"*1200).encode())
        fields, streams = shell_output(out,err,True)
        self.assertEqual(fields,dict(stdout=out.complete().decode(),stderr=err.complete().decode()))
        self.assertFalse(streams)
        old, streams = shell_output(out,err,False)
        self.assertNotIn("middle",old["stdout"])
        self.assertEqual(set(streams),{"stdout","stderr"})
        self.assertEqual(old["read"]["offset"],0)

    def test_expanded_shell_distinguishes_a_missing_middle_from_a_stored_one(self):
        half = WINDOW//4
        raw = b"a"*half+b"hidden"+b"z"*half
        missing = Collector(2*half)
        missing.feed(raw)
        fields, _ = shell_output(missing.result(),observed(b""),True)
        self.assertNotIn("read",fields)
        self.assertIn("not captured",fields["units"])
        log = self.store(100)
        c = Collector(2*half,log.command(100))
        c.feed(raw)
        solve = Mock(retracted=set())
        port = Dialogue(solve,Mock(logs=log),None,Mock(),base=None,initialize=None,start=None,
                        check=None,feedback=None,authorize=lambda *_:True)
        port.roles = ["a","b"]
        port.full_solve = True
        port.commands["a"] = "run"
        port.tool_result("a",dict(op="shell",readers=["a"]),0,c.result(),b"")
        entry = json.loads(solve.remember.call_args.args[3])
        self.assertNotIn("hidden",entry["stdout"])
        action = entry["read"]
        self.assertEqual(action["offset"],half)
        self.assertEqual(port.read_output("b",action),1)
        self.assertEqual(port.read_output("a",action),0)
        page = json.loads(solve.remember.call_args.args[3])
        self.assertEqual(page["text"],raw[half:].decode())
        self.assertEqual(solve.remember.call_args.kwargs["needs"],["turn-1"])
        solve.retracted.add("turn-1")
        self.assertEqual(port.read_output("a",action),1)

    def test_expanded_shell_counts_escaped_bytes_in_both_streams(self):
        out,err = observed(b"\0"*WINDOW),observed(b"\xff"*WINDOW)
        fields,streams = shell_output(out,err,True)
        shown = {k:fields[k] for k in ("stdout","stderr")}
        self.assertLessEqual(len(json.dumps(shown,ensure_ascii=False).encode()),WINDOW)
        self.assertEqual(set(streams),set(shown))
        self.assertGreater(fields["read"]["offset"],0)

    def test_fragmentation_crosses_head_file_blocks_and_tail(self):
        raw = bytes(range(251))*811
        for n in (1,39,8192,65536,len(raw)):
            log = self.store(len(raw))
            c = Collector(32,log.command(len(raw)))
            for start in range(0,len(raw),n):
                c.feed(raw[start:start+n])
            item = c.result()
            self.assertEqual([[0,len(raw)]],item.ranges())
            self.assertEqual(len(raw)-32,item.stored)
            self.assertEqual(4,len(item.middle.offsets))
            self.assertEqual(sha256(raw).hexdigest(),item.digest)
            for at in (0,15,16,17,BLOCK+1,BLOCK*2,len(raw)-100,len(raw)-1):
                self.assertEqual(item.read(at,512),raw[at:at+512])
            with self.assertRaises(Incomplete):
                item.complete()
            with self.assertRaises(ValueError):
                c.feed(b"more")

    def test_partial_allowance_does_not_skip_holes(self):
        log = self.store(7)
        c = Collector(8,log.command(500))
        c.feed(b"abcdefghijklmnopqrstuvwxyz")
        item = c.result()
        self.assertEqual([[0,11],[22,26]],item.ranges())
        self.assertEqual(b"defghijk",item.read(3,23))
        with self.assertRaises(ValueError):
            item.read(11,1)
        self.assertEqual(b"wxyz",item.read(22,99))
        self.assertEqual(7,log.file.seek(0,2))
        log.close()
        self.assertTrue(log.file.closed)
        with self.assertRaises(ValueError):
            item.read(4,1)

    def test_short_or_opted_out_uses_no_file(self):
        log = self.store(100000)
        for n,budget in [(32,90),(64,0)]:
            c = Collector(32,log.command(budget))
            c.feed(b"x"*n)
            self.assertEqual(c.result().stored,0)
        self.assertIsNone(log.file)
        self.assertEqual(log.status(),dict(limit=100000,used=0,remaining=100000))

    def test_one_allowance_both_streams(self):
        log = self.store(2000)
        grant = log.command(37)
        streams = [Collector(16,grant) for _ in range(2)]
        streams[0].feed(b"a"*33)
        streams[1].feed(b"b"*101)
        self.assertEqual([s.result().stored for s in streams],[17,20])
        self.assertEqual(log.used,37)

    def test_interleaving_and_global_limit(self):
        log = self.store(7*BLOCK+37)
        def run(k):
            data = bytes([k])*BLOCK*2
            c = Collector(32,log.command(BLOCK+11))
            for i in range(0,len(data),1033):
                c.feed(data[i:i+1033])
            return c.result()
        with ThreadPoolExecutor(max_workers=8) as pool:
            items = list(pool.map(run,range(12)))
        self.assertEqual(log.limit,log.used)
        self.assertEqual(log.limit,sum(item.stored for item in items))
        self.assertEqual(log.limit,log.file.seek(0,2))
        for k,item in enumerate(items):
            self.assertLessEqual(item.stored,BLOCK+11)
            for start,end in item.ranges():
                for offset in range(start,end,512):
                    self.assertEqual(bytes([k])*min(512,end-offset),item.read(offset,512))

    def test_storage_error_never_returns_a_page(self):
        log = self.store(3000)
        c = Collector(8,log.command(500))
        c.feed(b"abcdefghij")
        with patch.object(log,"append",side_effect=OSError("full")),self.assertRaises(OSError):
            c.result()

    def test_retention_is_only_for_valid_shell_actions(self):
        def read(**fields):
            return parse({"text":json.dumps(fields),"truncated?":False},
                         ["inspect","share","submit","revise","invalid"])["action"]
        for v in (True,-1,None,0.5,"20",2**63):
            self.assertEqual(read(action="share",command="ok",retain=v),"invalid")
        self.assertEqual(read(action="submit",retain=7),"invalid")
        self.assertEqual(read(action="inspect",output="turn-1",stream="stdout",offset=1,retain=7),"invalid")
        self.assertEqual(read(action="inspect",command="ok",retain=13),"inspect")

    def test_read_requires_a_visible_live_source(self):
        log = self.store(200000)
        work = Mock(logs=log)
        solve = Mock(retracted=set())
        port = Dialogue(solve,work,None,Mock(),base=None,initialize=None,start=None,
                        check=None,feedback=None,authorize=lambda *_:True)
        port.roles = ["a","b"]
        port.replies["a"] = {"text":json.dumps(dict(action="inspect",command="run",retain=70000)),
                             "truncated?":False}
        self.assertEqual(port.intent("a",dict(choices=["inspect"])),"inspect")
        port.shell("a",dict(readers=["a"]))
        work.launch.assert_called_once_with("a","run",retain=70000)
        c = Collector(65536,log.command(70000))
        c.feed(b"x"*60000+b"hidden"+b"y"*60000)
        port.tool_result("a",dict(op="shell",readers=["a"]),0,c.result(),b"")
        self.assertNotIn("hidden",solve.remember.call_args.args[3])
        action = dict(output="turn-1",stream="stdout",offset=60000)
        self.assertEqual(port.read_output("b",action),1)
        error = json.loads(solve.remember.call_args.args[3])["error"]
        self.assertEqual(port.read_output("a",action),0)
        self.assertIn("hidden",solve.remember.call_args.args[3])
        self.assertEqual(solve.remember.call_args.kwargs["needs"],["turn-1"])
        solve.retracted.add("turn-1")
        self.assertEqual(port.read_output("a",action),1)
        self.assertEqual(error,json.loads(solve.remember.call_args.args[3])["error"])
        work.launch.assert_called_once()
