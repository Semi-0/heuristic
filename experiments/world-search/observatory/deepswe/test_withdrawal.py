"""Private request withdrawal and terminal accounting on a local streaming stub."""
import argparse
from dataclasses import replace
from functools import partial
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from contextlib import closing
import http.client
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import uuid

from test_meter import request, usage
from inference import ABORT_PATH, Gateway, PATH, encode
from meter import Limits, MODEL, require
from supply import Supply
from supervision import ClientMeter, Supervisor, channel
from audit_meter import rows


class Stream:
    """Acknowledge the control POST separately from completing the original request."""
    def __init__(self):
        self.open=threading.Event()
        self.stopping=threading.Event()
        self.release=threading.Event()
        self.aborts=[]
        self.replacement=None
        self.code=200
        self.finish="abort"
        self.done=True
        self.foreign=False

    @contextmanager
    def server(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(handler,*args):
                pass

            def do_POST(handler):
                body=json.loads(handler.rfile.read(int(handler.headers["Content-Length"])))
                if handler.path==ABORT_PATH:
                    self.aborts.append(body)
                    handler.send_response(self.code)
                    handler.end_headers()
                    self.stopping.set()
                    return
                require(handler.path==PATH,"Unexpected model path")
                uid=handler.headers["X-Request-Id"]
                replacement=self.replacement if self.aborts else None
                aid="chatcmpl-"+("other" if self.foreign else uid)
                handler.send_response(200)
                handler.send_header("Content-Type","text/event-stream")
                handler.end_headers()
                def chunk(reason=None):
                    delta=dict(content=replacement) if replacement and reason is None else {}
                    msg=dict(id=aid,model=MODEL,choices=[dict(index=0,delta=delta,finish_reason=reason)])
                    handler.wfile.write(b"data: "+encode(msg)+b"\n\n")
                try:
                    chunk()
                    self.open.set()
                    deadline=time.monotonic()+35
                    while not self.release.wait(.03):
                        if time.monotonic()>deadline:
                            return
                        chunk()
                    chunk("stop" if replacement else self.finish)
                    data=dict(id=aid,model=MODEL,choices=[],usage=usage())
                    handler.wfile.write(b"data: "+encode(data)+b"\n\n")
                    if self.done:
                        handler.wfile.write(b"data: [DONE]\n\n")
                except OSError:
                    pass

        with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
            thread=threading.Thread(target=server.serve_forever,args=(.01,))
            thread.start()
            try:
                yield server.server_port
            finally:
                self.release.set()
                server.shutdown()
                thread.join()


@contextmanager
def route(root,stream,limits,*,enabled=True):
    store=Supply.create(root/"supply",limits.slots)
    with stream.server() as port, store.owner() as account, ThreadPoolExecutor(1) as pool:
        service=Supervisor(store,root/"meter.jsonl",limits,"http",port,time.monotonic()+180,
                           measure=lambda *_:8,abortable=enabled)
        listener,remote=channel()
        task=pool.submit(service.serve,listener)
        with ClientMeter.connect(remote.detach(),account) as meter:
            try:
                yield meter
            finally:
                stream.release.set()
        task.result(timeout=5)


def send(address,uid):
    with closing(http.client.HTTPConnection(*address,timeout=5)) as conn:
        conn.request("POST",PATH,encode(request()),{"X-Request-Id":uid})
        with conn.getresponse() as res:
            return res.status,res.read()


class Withdrawal(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.stream=Stream()
        self.uid=str(uuid.uuid4())
        self.limits=Limits(60000,calls=4,slots=1)
        self.pool=self.enterContext(ThreadPoolExecutor(2))

    def start(self,enabled=True):
        meter=self.enterContext(route(self.root,self.stream,self.limits,enabled=enabled))
        reply=self.pool.submit(send,meter.address,self.uid)
        self.assertTrue(self.stream.open.wait(3))
        return meter,reply

    def test_only_a_terminal_receipt_allows_reuse(self):
        meter,reply=self.start()
        self.addCleanup(self.stream.release.set)
        meter.withdraw(str(uuid.uuid4()))
        meter.withdraw(self.uid)
        meter.withdraw(self.uid)
        self.assertTrue(self.stream.stopping.wait(2))
        self.assertEqual(self.stream.aborts,[dict(request_ids=["chatcmpl-"+self.uid])])
        self.assertEqual(meter.status()["held"],12296)
        self.assertEqual(send(meter.address,str(uuid.uuid4()))[0],403)
        self.assertFalse(reply.done())
        self.assertEqual(meter.supply.store.outstanding(meter.supply.token),[self.uid])
        self.stream.release.set()
        self.assertIn(b"[DONE]",reply.result(3)[1])
        self.assertEqual(meter.status()["used"],10)
        self.assertEqual(meter.status()["held"],0)
        self.stream.finish="stop"
        self.assertIn(b"[DONE]",send(meter.address,str(uuid.uuid4()))[1])
        self.assertEqual(meter.supply.store.charges(meter.supply.token),dict(calls=2,busy=0,held=0,used=20))
        ledger=rows(self.root,"meter.jsonl")
        self.assertEqual([r["finish"] for r in ledger if r["event"]=="settle"],["abort","stop"])

    def test_refused_abort_keeps_original_reader(self):
        self.stream.finish="stop"
        self.stream.code=404
        meter,reply=self.start()
        meter.withdraw(self.uid)
        self.assertTrue(self.stream.stopping.wait(2))
        self.assertEqual(meter.status()["active"],1)
        self.stream.release.set()
        self.assertIn(b"[DONE]",reply.result(3)[1])
        self.assertEqual(meter.status()["used"],10)

    def test_archived_abort_needs_withdrawal_and_no_early_refund(self):
        from audit_review import account
        import provider_control
        from provider_trace import Archive
        path=self.root/"arm"
        def run(folder,meter,deadline):
            meter.withdraw(self.uid)  # Before the first byte of this stream.
            future=self.pool.submit(send,meter.address,self.uid)
            self.assertTrue(self.stream.stopping.wait(2))
            self.stream.release.set()
            self.assertIn(b"[DONE]",future.result(3)[1])
            return dict(done=True)
        store=Supply.create(self.root/"supply",1)
        # Capture the same last-hop bytes as the live gateway without contacting it.
        with self.stream.server() as port, patch.object(provider_control,"PORT",port), \
                patch.object(provider_control,"Supervisor",partial(Supervisor,measure=lambda *_:8)), \
                patch("supervision.Gateway",side_effect=lambda *a,**kw:Gateway(
                    *a,**kw,archive=Archive(path/"meter.streams"))):
            provider_control.exercise(self.root,store,"arm",run,limits=self.limits,abortable=True)
        def audit():
            return account(path,True,set(),{},limits=self.limits,allow_withdrawal=True)
        data,wire=audit()
        self.assertEqual((data["abortStatus"],data["tokens"],wire["finish"]),(200,10,"abort"))
        with self.assertRaises(ValueError):
            account(path,True,set(),{},limits=self.limits)
        journal=rows(path,"meter.jsonl")
        ack,=[e for e in journal if e["event"]=="abort-reply"]
        ack.update(active=0,held=0,free=self.limits.tokens)
        (path/"meter.jsonl").write_text("".join(json.dumps(e)+"\n" for e in journal))
        with self.assertRaises(ValueError):
            audit()

    def test_ack_without_done_holds_capacity(self):
        self.stream.done=False
        meter,reply=self.start()
        meter.withdraw(self.uid)
        self.assertTrue(self.stream.stopping.wait(2))
        self.stream.release.set()
        self.assertNotIn(b"[DONE]",reply.result(3)[1])
        self.assertEqual(meter.status()["unresolved"],1)
        self.assertEqual(meter.supply.store.outstanding(meter.supply.token),[self.uid])

    def test_unauthorized_abort_does_not_settle(self):
        meter,reply=self.start()
        self.stream.release.set()
        self.assertNotIn(b"[DONE]",reply.result(3)[1])
        self.assertEqual(meter.status()["unresolved"],1)

    def test_mismatched_response_id_never_reaches_abort_route(self):
        self.stream.foreign=True
        meter,reply=self.start()
        meter.withdraw(self.uid)
        self.assertNotIn(b"[DONE]",reply.result(3)[1])
        self.assertFalse(self.stream.aborts)
        self.assertEqual(meter.status()["unresolved"],1)

    def test_disabled_by_default(self):
        meter,reply=self.start(enabled=False)
        with self.assertRaises(ValueError):
            meter.withdraw(self.uid)
        self.stream.finish="stop"
        self.stream.release.set()
        self.assertIn(b"[DONE]",reply.result(3)[1])
        self.assertFalse(self.stream.aborts)


def control(root,replace_worker):
    """Drive the normal Lain proof path and abort a real HTTP stream carrying fixed bytes."""
    from live_review import LIMIT, session, save
    from arrival_control import goal
    from author_context import participants
    from render_withdrawal import arm, SWITCH
    root.mkdir(mode=0o700)
    stream=Stream()
    limits=replace(LIMIT,slots=1) if replace_worker else LIMIT
    if replace_worker:
        source=SWITCH
        def replies(i,arm,answer):
            return dict(architect=[dict(text=source)],right=participants(i,"compact",None)["right"])
        stream.replacement=participants(3,"compact",None)["late"][0]["text"]
        session_args=dict(arm="replace",participants=replies,goal=goal)
    else:
        session_args=dict(arm="during")
    def finish():
        require(stream.stopping.wait(110),"No request to stop the outstanding turn")
        time.sleep(.2)
        stream.release.set()
    with route(root,stream,limits) as meter, ThreadPoolExecutor(1) as pool:
        ack=pool.submit(finish)
        try:
            result=session(root,meter,time.time()+160,3,**session_args,transport="withdraw_transport.clj")
            ack.result(timeout=2)
            save(root/"result.json",result)
            charged=20 if replace_worker else 10
            require(meter.status()["used"]==charged and meter.status()["active"]==0,"Bad balance")
        finally:
            stream.stopping.set()
            stream.release.set()
    view=arm(root,replace_worker)
    require(stream.aborts==[dict(request_ids=["chatcmpl-"+rows(root,"meter.jsonl")[1]["id"]])],
            "Unexpected abort target")
    print(view["release"],view["proof"],view["wall"])


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control",type=Path,required=True)
    parser.add_argument("--replace",action="store_true")
    args=parser.parse_args()
    control(args.control.resolve(),args.replace)
