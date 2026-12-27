"""Test both live gateway routes with a local scripted provider."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import gzip
from hashlib import sha256
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from inference import Gateway, PATH, encode
from meter import Limits, Meter, packet
from provider_trace import Archive
from test_meter import request, usage
from test_supervision import UnixConnection


class Capture(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.m = Meter(self.root/"meter.jsonl",Limits(tokens=50000))
        self.pool = self.enterContext(ThreadPoolExecutor(max_workers=3))
        self.uid = str(uuid.uuid4())
        self.incoming = []
        self.ready = threading.Event()
        self.finish = threading.Event()
        self.sse = b'data: '+encode(dict(choices=[dict(finish_reason="stop")],usage=usage()))+b'\n\ndata: [DONE]\n\n'

    @contextmanager
    def endpoint(self, route, archive):
        class Service(BaseHTTPRequestHandler):
            def log_message(handler,*args):
                pass

            def do_POST(handler):
                self.incoming.append((handler.headers["X-Request-Id"],
                                      handler.rfile.read(int(handler.headers["Content-Length"]))))
                self.ready.set()
                if not self.finish.wait(5):
                    return
                handler.send_response(200)
                handler.send_header("Content-Type","text/event-stream")
                handler.end_headers()
                handler.wfile.write(self.sse)

        with ThreadingHTTPServer(("127.0.0.1",0),Service) as server:
            self.pool.submit(server.serve_forever,.01)
            try:
                gate = Gateway(self.m,route,server.server_port,time.monotonic()+7,lambda *_:8,archive=archive)
                with gate.listen() as address:
                    try:
                        yield address
                    finally:
                        self.finish.set()
            finally:
                server.shutdown()

    def send(self,route,address):
        conn = (UnixConnection(address,timeout=5) if route=="unix" else
                http.client.HTTPConnection(*address,timeout=5))
        try:
            conn.request("POST",PATH,encode(request()),{"X-Request-Id":self.uid})
            with conn.getresponse() as response:
                return response.status,response.read()
        finally:
            conn.close()

    def test_live_required(self):
        g = Gateway(self.m,"unix",18320,0)
        self.assertEqual(self.root/"meter.streams",g.archive.path)
        self.assertEqual(g.archive.path.stat().st_mode & 0o777,0o700)
        with self.assertRaises(FileExistsError):
            Gateway(self.m,"http",18320,0)
        with self.assertRaises(ValueError):
            Gateway(self.m,"http",18320,0,archive=False)

    def verify_capture(self,route,cancel):
        archive = Archive(self.root/"private",budget=2048,response=1024)
        with self.endpoint(route,archive) as address:
            reply = self.pool.submit(self.send,route,address)
            self.assertTrue(self.ready.wait(3))
            if cancel:
                self.m.stop()
                self.assertEqual(self.m.status()["held"],12296)
            self.finish.set()
            status,data = reply.result(timeout=3)
            self.assertEqual(status,200)
            self.assertEqual(data,b"" if cancel else self.sse)
        (uid,body), = self.incoming
        self.assertEqual(body,encode(packet(request(),self.m.limits)))
        with gzip.open(archive.path/(uid+".stream.gz")) as src:
            self.assertEqual(src.readline(),body+b"\n")
            self.assertEqual(src.read(),self.sse[:-1])
        self.assertEqual(archive.free,2048-len(body)-len(self.sse))
        log = list(map(json.loads,self.m.path.read_text().splitlines()))
        trace, = [e for e in log if e["event"]=="trace"]
        self.assertEqual(trace["response_sha256"],sha256(self.sse[:-1]).hexdigest())
        self.assertTrue(trace["terminal"] and trace["first_ns"]<=trace["elapsed_ns"])
        self.assertFalse(trace["error"])
        self.assertEqual(self.m.used,10)

    def test_http(self):
        self.verify_capture("http",False)

    def test_unix_cancelled(self):
        self.verify_capture("unix",True)

    def test_exhausted_before_dispatch(self):
        archive = Archive(self.root/"private",budget=512,response=512)
        with self.endpoint("http",archive) as addr:
            status,_ = self.send("http",addr)
        self.assertEqual((status,self.incoming,self.m.calls,self.m.used),(400,[],1,0))
        self.assertFalse(self.m.preparing or self.m.pending)

    def test_overflow_drains(self):
        archive = Archive(self.root/"private",budget=2048,response=16)
        with self.endpoint("unix",archive) as addr:
            self.finish.set()
            status,data = self.send("unix",addr)
        self.assertEqual((status,data,self.m.used),(200,b"",10))
        self.assertTrue(self.m.cancelled and self.m.closed)
        self.assertFalse(self.m.pending or self.m.unresolved)
        trace, = [e for e in map(json.loads,self.m.path.read_text().splitlines()) if e["event"]=="trace"]
        self.assertEqual(trace["error"],"OverflowError")

    def test_concurrent_budget_and_identity(self):
        archive = Archive(self.root/"private",budget=1070,response=1024)
        with self.assertRaises(ValueError):
            archive.start("../bad",b"{}")
        a = archive.start(self.uid,b"{}")
        with self.assertRaises(ValueError):
            archive.start(str(uuid.uuid4()),b"{}")
        a.close(self.m)
        with self.assertRaises(FileExistsError):
            archive.start(self.uid,b"{}")
