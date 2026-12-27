"""Local pipes only. No provider, benchmark, Docker or Autolith process."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from queue import Empty
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from acp_control import Autolith, BoundedClient, MODEL
from acp_stdio import Stdio, FRAME

PRELUDE = """
import json,os,sys,time
def emit(**data):
    print(json.dumps(dict(jsonrpc="2.0",**data)),flush=True)
"""
INIT = """
for reply in [{},dict(sessionId="fake"),dict(outcome="ok",value=%r)]:
    emit(id=json.loads(input())["id"],result=reply)
request = json.loads(input())
""" % MODEL
PROCESS = subprocess.Popen


class Transport(unittest.TestCase):
    def test_native_import_does_not_shadow_local_task_or_audit(self):
        # Fresh interpreters cover the client-first and audit-first entrypoints.
        for first in ("acp_control","audit_delivery"):
            script = f"""
import {first}
import acp_control, audit_delivery, controls, delivery_control
from pathlib import Path
from swe import bridge_session
from task_adapter import Native
assert Path(controls.__file__).resolve().parent == Path.cwd()
assert Path(delivery_control.__file__).resolve().parent == Path.cwd()
assert Path(bridge_session.__file__).resolve().parent == Path.cwd().parent/"swe"
assert issubclass(delivery_control.BinaryNative,Native)
assert callable(acp_control.bridge) and acp_control.message("ok")
"""
            subprocess.run([sys.executable,"-B","-c",script],check=True,
                           cwd=Path(__file__).resolve().parent,timeout=12)

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.log = Path(directory.name)/"acp.log"

    @contextmanager
    def pipes(self, code, timeout=5):
        with PROCESS([sys.executable,"-c",PRELUDE+code],stdin=-1,stdout=-1,stderr=-1,bufsize=0) as p:
            port = Stdio(p,[time.time()+timeout])
            try:
                yield port
            finally:
                self.receipt = port.close(self.log)
                self.assertIsNotNone(p.poll())

    def test_fragmented_utf8_and_multiple_frames(self):
        with self.pipes(r"""
a = '{"jsonrpc":"2.0","text":"☃"}\n'.encode()
i = a.index(226)+1
os.write(1,a[:i])
time.sleep(.02)
os.write(1,a[i:]+a)
""") as port:
            self.assertEqual(["☃","☃"],[port.get(2)["text"] for _ in range(2)])
            self.assertEqual(0,port.finish())
        self.assertTrue(self.receipt["drained"])
        self.assertEqual(2,self.receipt["frames"])

    def test_large_stderr_while_sending_and_after_reply(self):
        with self.pipes("""
os.write(2,b"a"*2000000)
emit(size=len(input()))
os.write(2,b"b"*2000000)
""") as port:
            msg = {"body":"a"*400000}
            port.send(msg)
            self.assertEqual(len(json.dumps(msg)),port.get(2)["size"])
            self.assertEqual(0,port.finish())
        self.assertEqual(b"a"*32768+b"b"*32768,self.log.read_bytes())
        self.assertEqual(4000000,self.receipt["stderr"])
        self.assertEqual(sha256(b"a"*2000000+b"b"*2000000).hexdigest(),self.receipt["digest"])

    def test_invalid_incomplete_or_oversize(self):
        for code in ('print("invalid")','print("[]")','print("{}")','os.write(1,b"{}")',
                     'os.write(1,b"a"*1100000)','os.write(1,b"\\xff\\n")'):
            with self.subTest(code=code), self.pipes(code) as port:
                with self.assertRaises(ValueError):
                    port.get(2)

    def test_send_limit_and_stalled_reader(self):
        with self.pipes('time.sleep(5)',.15) as port:
            with self.assertRaises(ValueError):
                port.send({"x":"x"*FRAME})
            with self.assertRaises(Empty):
                port.send({"x":"x"*500000})

    def test_flood(self):
        for limit in ("WIRE","FRAMES"):
            with self.subTest(limit=limit), patch("acp_stdio."+limit,1), self.pipes(
                    "emit(id=1); emit(id=2)") as port:
                with self.assertRaises(ValueError):
                    port.get(2)
                    port.get(2)

    def test_read_deadline_applies_to_backlog(self):
        with self.pipes("emit(id=1); emit(id=2)") as port:
            self.assertEqual(1,port.get(2)["id"])
            port.deadline[0] = time.time()-1
            with self.assertRaises(Empty):
                port.get(2)

    def test_cumulative_answer(self):
        with self.pipes("""
for i in range(3):
    emit(method='session/update',params=dict(update=dict(sessionUpdate='agent_message_chunk',
              content=dict(type='text',text='x'*400000))))
""") as port:
            client = BoundedClient(port.p,None,port.deadline,port)
            for _ in range(2):
                client.get(2)
            with self.assertRaisesRegex(ValueError,"assistant reply"):
                client.get(2)

    def test_retire_once_and_reject_trailing_corruption(self):
        for code,error in [
                ('emit(id=4,result={}); input(); emit(id=5,result={}); os.write(1,b"x")',ValueError),
                ('emit(method="session/update",params=dict(update=dict(sessionUpdate="tool_call",'
                 'toolCallId="x"*257)))',ValueError),
                ('os.write(1,b"x"*1100000)',ValueError),
                ('sys.exit(1)',RuntimeError)]:
            retired = []
            def fake(command, **kw):
                return PROCESS([sys.executable,"-c",PRELUDE+INIT+code],**kw)
            with self.subTest(code=code), patch("acp_control.subprocess.Popen",fake), self.assertRaises(error):
                with Autolith.session("only",self.log,retire=retired.append) as (client,sid,events):
                    client.rpc("session/prompt",sessionId=sid,prompt=[])
            self.assertEqual(["only"],retired)
            self.assertIsNotNone(client.p.poll())
            self.assertEqual("acp-io",events[-1][0])
