"""Controller death and independent terminal evidence on both model routes."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import http.client
import json
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
import unittest
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from inference import PATH
from meter import Limits, TurnLimits
from supervision import Supervisor, ClientMeter, channel
from supply import Supply
from test_meter import request, usage


class UnixConnection(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(4)
        self.sock.connect(self.host)


class Supervision(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.store = Supply.create(self.root/"provider",1)
        self.limits = Limits(20000,slots=1)
        self.pool = self.enterContext(ThreadPoolExecutor(max_workers=4))
        self.start = threading.Event()
        self.finish = threading.Event()
        self.wire = []
        self.end = True

    @contextmanager
    def server(self):
        class Script(BaseHTTPRequestHandler):
            def log_message(handler,*args):
                pass

            def do_POST(handler):
                self.wire.append((handler.headers["X-Request-Id"],
                                  json.loads(handler.rfile.read(int(handler.headers["Content-Length"])))))
                self.start.set()
                if not self.finish.wait(5):
                    return
                handler.send_response(200)
                handler.send_header("Content-Type","text/event-stream")
                handler.end_headers()
                body = dict(choices=[dict(finish_reason="stop")],usage=usage())
                handler.wfile.write(b"data: "+json.dumps(body).encode()+b"\n\n")
                if self.end:
                    handler.wfile.write(b"data: [DONE]\n\n")

        with ThreadingHTTPServer(("127.0.0.1",0),Script) as server:
            self.pool.submit(server.serve_forever,.01)
            try:
                yield server.server_port
            finally:
                self.finish.set()
                server.shutdown()

    def send(self, route, address, output=12288):
        conn = (UnixConnection(address,timeout=4) if route=="unix" else
                http.client.HTTPConnection(*address,timeout=4))
        try:
            body = dict(request(),max_completion_tokens=output)
            conn.request("POST",PATH,json.dumps(body),{"X-Request-Id":str(uuid.uuid4())})
            with conn.getresponse() as response:
                return response.read()
        finally:
            conn.close()

    def exercise(self, route, *, lost=True, done=True, detach=True, output=12288):
        self.end = done
        with self.server() as port, ExitStack() as owner, ExitStack() as control:
            account = owner.enter_context(self.store.owner())
            listener,remote = channel()
            service = Supervisor(self.store,self.root/"meter",self.limits,route,port,
                                 time.monotonic()+8,measure=lambda *_:8)
            pending = self.pool.submit(service.serve,listener)
            meter = control.enter_context(ClientMeter.connect(remote.detach(),account))
            self.assertEqual(self.limits,meter.limits)
            response = self.pool.submit(self.send,route,meter.address,output)
            self.assertTrue(self.start.wait(3))
            self.assertEqual(8+output,meter.observe({})["tokens-held"])
            self.assertEqual(self.wire[0][1]["max_tokens"],output)
            if isinstance(self.limits,TurnLimits):
                self.assertEqual(meter.observe({})["output-max"],self.limits.output)
                self.assertEqual(meter.observe({})["output-min"],self.limits.minimum_output)
            if lost:
                control.close()
                self.assertTrue(service.stopped.wait(2))
                self.assertFalse(pending.done())
            if detach:
                owner.close()
            with self.store.owner() as other:
                self.assertEqual(dict(limit=1,outside=1,unresolved=int(detach)),other.snapshot())
                self.assertEqual("slots",other.reserve("too-early",8,12288))
                self.finish.set()
                answer = response.result(timeout=3)
                self.assertEqual(b"[DONE]" in answer,done and not lost)
                if not lost:
                    self.assertEqual(10,meter.status()["used"])
                    meter.stop()
                    control.close()
                result = pending.result(timeout=3)
                self.assertTrue(result["closed"])
                self.assertEqual(int(not done),result["unresolved"])
                self.assertEqual(1,len(self.wire))
                self.assertEqual([self.wire[0][0]] if not done else [],
                                 self.store.outstanding(account.token))
                self.assertEqual(dict(calls=1,used=10 if done else 0,
                        held=0 if done else 8+output,busy=int(not done)),self.store.charges(account.token))
                self.assertEqual(None if done else "slots",other.reserve("after",8,12288))

    def test_bounded_turn_survives_disconnect(self):
        self.limits = TurnLimits(20000,slots=1,minimum_output=16)
        self.exercise("http",output=160)

    def test_http_lost_owner(self):
        self.exercise("http")

    def test_unix_lost_owner(self):
        self.exercise("unix")

    def test_receipt_before_cleanup(self):
        self.exercise("unix",detach=False)

    def test_truncated_while_detached(self):
        self.exercise("http",done=False)

    def test_healthy(self):
        self.exercise("http",lost=False,detach=False)

    def test_control_cannot_settle(self):
        with self.store.owner() as account, self.server() as port:
            listener,remote = channel()
            with remote:
                service = Supervisor(self.store,self.root/"meter",self.limits,"http",port,time.monotonic()+5)
                pending = self.pool.submit(service.serve,listener)
                remote.sendall(account.token.encode())
                self.assertTrue(remote.recv(1024))
                remote.sendall(b"settle")
                with self.assertRaisesRegex(ValueError,"Unknown control"):
                    pending.result(timeout=3)
                self.assertEqual([],self.wire)
                self.assertTrue(service.meter.status()["closed"])
