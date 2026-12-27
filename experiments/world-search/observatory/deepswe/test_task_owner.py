"""Real process exits and receipts with a local stand-in for Docker. No provider calls."""
from dataclasses import replace
from functools import partial
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import signal
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import task_owner as o
import task_adapter as a
import registered as reg
import submission as s
import workspaces as w
import capture
from meter import Limits
from inference import PATH
from test_meter import request, usage

IMAGE = "sha256:"+"f"*64
LAUNCH = o.Task(1,"tiny",IMAGE,"1"*40,"Test","collect",6,4)
LIMIT = Limits(tokens=100000)
CID, VID = "2"*64, "3"*64
PATCH = b"test\x00\n"


class Worker:
    """Use the production handshake, timer, account and attempt contexts."""
    initialize = ":"
    def __init__(self,name,action):
        self.name,self.action = name,action

    def mounts(self,address):
        if self.name=="ddb":
            return []
        assert Path(address).is_socket()
        return [dict(type="bind",source=str(Path(address).parent),target="/bridge",read_only=True)]

    def run(self,task,log,owner,cid,retire):
        assert cid==CID and not (log.path/"grading").exists()
        if self.action=="crash":
            account = owner.meter.supply
            account.bind(account.tool(IMAGE),"6"*64)
            log.event("collector","resize",units=4)
            log.event("peer","opened")
            log.event("collector","resize",units=2)
            os._exit(73)
        if self.action=="torn":
            log.event("collector","resize",units=4)
            with (log.path/"events.jsonl").open("ab") as out:
                out.write(b'{"kind":"partial')
            os._exit(73)
        if self.action=="hang":
            time.sleep(20)
        if self.action=="pending":
            gateway = HTTPConnection(*owner.meter.address,timeout=4)
            gateway.request("POST",PATH,json.dumps(request()),
                            {"X-Request-Id":"10000000-0000-0000-0000-000000000001"})
            assert gateway.getresponse().status==200 and owner.meter.status()["active"]==1
            os._exit(74)
        if self.action=="signal":
            os.kill(os.getpid(),signal.SIGKILL)
        if self.action=="empty":
            os._exit(0)
        if self.action=="late":
            o.write(log.path.parent/"handoff.json",{"container":cid,"at":owner.deadline+1})
            os._exit(0)
        if self.action=="cancel":
            raise a.Unverified("Withdrawn")
        return a.Delivery(s.digest(PATCH),dict(stop="done"))


class Engine:
    """Only provide engine effects. The orchestration, accounting and metadata checks are real."""
    def __init__(self):
        self.meta = {}
        self.removed = []
        self.failure = None
        self.commands = []

    def __call__(self,*cmd,**opts):
        self.commands.append(cmd)
        if cmd[0]=="create":
            name = cmd[2]
            labels = dict(x[8:].split("=",1) for x in cmd if x.startswith("--label="))
            cid = CID if labels["lain.workspace"]=="collector" else VID
            mounts = []
            for item in cmd:
                if item.startswith("type=bind"):
                    _,src,dst,flag = item.split(",")
                    mounts.append(dict(Type="bind",Source=src[4:],Destination=dst[4:],
                                       RW=flag!="readonly" or self.failure=="mount"))
            if self.failure=="unknown":
                raise TimeoutError("Create outcome unknown")
            self.meta[cid] = dict(Id=cid,Name="/"+name,Image=IMAGE,Mounts=mounts,
                    HostConfig=dict(NetworkMode="none"),Config=dict(Labels=labels),
                    State=dict(Status="created",Running=False))
            if self.failure=="lost":
                raise TimeoutError("Create reply lost")
            return cid.encode()
        if cmd[0]=="start":
            cid = cmd[-1]
            if cid==VID:
                if opts.get("limit")!=o.VERIFIER_BYTES:
                    raise AssertionError("Wrong verifier output budget")
                if self.failure=="grading":
                    raise TimeoutError("Late verifier")
                self.meta[cid]["State"] = dict(Status="exited",ExitCode=0,OOMKilled=False)
                return (cid[:12]+"\n").encode()
            self.meta[cid]["State"] = dict(Status="running",Running=True)
            return cid.encode()
        if cmd[0]=="inspect":
            return json.dumps([self.meta[cmd[-1]]]).encode()
        if cmd[0]=="ps":
            return b"".join((cid+"\n").encode() for cid,m in self.meta.items()
                             if cmd[-1] in ("id="+cid,"name=^"+m["Name"]+"$"))
        if cmd[0]=="rm":
            self.removed.append(self.meta.pop(cmd[-1]))
            return b""
        if cmd[0]=="exec":
            if "/usr/bin/timeout" not in cmd:
                return b""
            if self.failure=="collection":
                raise TimeoutError("Late collection")
            return (("d"*40)+"\n0\n"+s.digest(PATCH)+"\n").encode()+PATCH
        raise AssertionError(cmd)


class ReportCapture(unittest.TestCase):
    def test_exact_verifier_stream_is_bounded_separately(self):
        size = 14336078
        self.assertLess(capture.EXACT,size)
        # Substitute a local process for docker, keeping the real pipe reader.
        def exact(command,**options):
            return capture.exact([sys.executable,"-c",
                "import sys; sys.stdout.buffer.write(b'x'*int(sys.argv[1]))",command[-1]],**options)
        with patch.object(w,"exact",exact):
            with self.assertRaises(capture.Incomplete):
                w.docker(str(size))
            self.assertEqual(w.docker(str(size),limit=o.VERIFIER_BYTES),b"x"*size)
            with self.assertRaises(capture.Incomplete):
                w.docker(str(o.VERIFIER_BYTES+1),limit=o.VERIFIER_BYTES)


class Ownership(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.store = o.Supply.create(self.root/"provider",4)
        self.run_dir = self.root/"run"
        self.engine = Engine()
        for module in (a,reg,s,w,o):
            self.enterContext(patch.object(module,"docker",self.engine))
        for module in (a,s):
            self.enterContext(patch.object(module,"limits",return_value={}))
        self.grades = 0

    def grade(self,path,*,run):
        self.grades += 1
        self.assertEqual(self.engine.meta,{})
        self.assertTrue((path/"retired.json").exists())
        self.assertTrue((path/"removed.json").exists())
        self.assertTrue((path.parent/"balance.json").exists())
        dest = path/"grading"
        dest.mkdir()
        raw = run(dest,"verify",IMAGE,LAUNCH.base,"submission",None,b"")
        self.assertTrue((dest/"removed.json").exists())
        return dict(task=LAUNCH.name,producer=CID[:12],verifier=raw.decode().strip(),
                    patch=s.digest(PATCH),score=dict(reward=0))

    def exercise(self,action,name="ddb",seconds=6,port=1,*,started=None):
        return o.once(self.run_dir,replace(LAUNCH,seconds=seconds),Worker(name,action),
                      self.store,LIMIT,port,self.grade,launch=partial(o.spawn,program=__file__),started=started)

    def test_setup_debits_submission_deadline_and_wall(self):
        started = time.monotonic()-10
        row = self.exercise("complete",seconds=20,started=started)
        self.assertEqual(o.read(self.run_dir/"request.json")["deadline"],started+20)
        self.assertGreaterEqual(row["submitted"],10)
        self.assertGreater(row["wall"],row["submitted"])

    def test_expired_setup_never_launches_solver(self):
        with self.assertRaises(TimeoutError):
            self.exercise("complete",started=time.monotonic()-10)
        self.interrupted("timeout","opening")
        self.assertFalse((self.run_dir/"request.json").exists())

    def interrupted(self,status="interrupted",phase="solve"):
        row = o.read(self.run_dir/"terminal.json")
        self.assertEqual((row["status"],row["phase"]),(status,phase))
        self.assertFalse((self.run_dir/"task/retired.json").exists())
        self.assertEqual(0,self.grades)

    def test_success_and_unsolved_grade_are_distinct(self):
        row = self.exercise("complete")
        self.assertEqual((row["status"],row["reward"]),("graded",0))
        self.assertLess(row["submitted"],row["through_removal"])
        self.assertLess(row["through_removal"],row["wall"])
        self.assertEqual(self.engine.meta,{})
        self.assertEqual(self.grades,1)
        with self.assertRaises(FileExistsError):
            self.exercise("complete")

    def test_collector_survives_child_loss_until_fenced(self):
        with self.assertRaisesRegex(ValueError,"exited abnormally"):
            self.exercise("crash")
        self.interrupted()
        log = [json.loads(r) for r in (self.run_dir/"lifecycle.jsonl").read_text().splitlines()]
        self.assertEqual([r["count"] for r in log if r["kind"]=="branches-retired"],[1])
        self.assertEqual([r["code"] for r in log if r["kind"]=="exit"],[73])
        self.assertEqual(self.engine.meta,{})
        self.assertFalse((self.run_dir/"task/submission.json").exists())
        stream = (self.run_dir/"task/events.jsonl").read_text().splitlines()
        rows = [e for e in map(json.loads,stream) if e["role"]=="collector"]
        self.assertEqual([e["kind"] for e in rows[-4:]],["resize","resize","aborted","interrupted"])
        self.assertEqual([e["after"] for e in rows[1:]],[e["id"] for e in rows[:-1]])

    def test_partial_event_preserves_original_failure_and_previous_link(self):
        with self.assertRaisesRegex(ValueError,"exited abnormally"):
            self.exercise("torn")
        self.interrupted()
        stream = (self.run_dir/"task/events.jsonl").read_bytes().splitlines()
        self.assertEqual(stream[-3],b'{"kind":"partial')
        self.assertEqual(json.loads(stream[-2])["after"],json.loads(stream[-4])["id"])
        log = (self.run_dir/"lifecycle.jsonl").read_text().splitlines()
        self.assertIn("journal-gap",[json.loads(s)["kind"] for s in log])
        self.assertEqual(self.engine.meta,{})

    def test_mounted_solver_dies(self):
        with self.assertRaises(ValueError):
            self.exercise("signal","autolith")
        self.interrupted()
        self.assertEqual(self.engine.meta,{})
        mount, = self.engine.removed[0]["Mounts"]
        self.assertEqual((mount["Destination"],mount["RW"]),("/bridge",False))

    def test_foreign_mount_not_retired(self):
        self.engine.failure = "mount"
        with self.assertRaisesRegex(RuntimeError,"retirement incomplete"):
            self.exercise("complete","autolith")
        self.interrupted()
        self.assertFalse(self.engine.removed)
        self.assertFalse((self.run_dir/"task/removed.json").exists())

    def test_recover_lost_create_by_name(self):
        self.engine.failure = "lost"
        with self.assertRaises(TimeoutError):
            self.exercise("complete")
        self.interrupted("timeout")
        self.assertEqual(self.engine.meta,{})
        self.assertEqual(len(self.engine.removed),1)

    def test_unknown_create_not_credited(self):
        self.engine.failure = "unknown"
        with self.assertRaisesRegex(RuntimeError,"retirement incomplete"):
            self.exercise("complete")
        self.interrupted()
        self.assertFalse((self.run_dir/"task/removed.json").exists())

    def test_no_handoff_after_clean_exit(self):
        with self.assertRaises(FileNotFoundError):
            self.exercise("empty")
        self.interrupted()

    def test_late_handoff(self):
        with self.assertRaisesRegex(ValueError,"late handoff"):
            self.exercise("late")
        self.interrupted()

    def test_explicit_no_submission_is_not_a_crash(self):
        with self.assertRaises(a.Unverified):
            self.exercise("cancel")
        self.interrupted("unverified")
        self.assertEqual(self.engine.meta,{})

    def test_solver_deadline(self):
        with self.assertRaises(TimeoutError):
            self.exercise("hang",seconds=.7)
        self.interrupted("timeout")
        self.assertEqual(self.engine.meta,{})
        self.assertLess(o.read(self.run_dir/"terminal.json")["wall"],4)

    def test_collector_deadline(self):
        self.engine.failure = "collection"
        with self.assertRaises(TimeoutError):
            self.exercise("complete")
        self.interrupted("timeout","collection")
        self.assertGreater(o.read(self.run_dir/"terminal.json")["submitted"],0)
        self.assertEqual(self.engine.meta,{})

    def test_grade_deadline(self):
        self.engine.failure = "grading"
        with self.assertRaises(TimeoutError):
            self.exercise("complete")
        row = o.read(self.run_dir/"terminal.json")
        self.assertEqual((row["status"],row["phase"]),("timeout","grading"))
        self.assertEqual(self.engine.meta,{})

    def test_no_grade_on_unsettled_usage(self):
        p = self.root/"journal"
        p.write_text(json.dumps(dict(event="reserve",id="pending",prompt=1))+"\n")
        balance = dict(used=0,held=0,closed=True,active=0,unresolved=0,preparing=0,calls=1)
        charges = dict(used=0,held=0,busy=0,calls=0)
        with self.assertRaises(ValueError):
            o.reconcile(balance,charges,p)
        p.write_text("")
        with self.assertRaises(ValueError):
            o.reconcile(balance,dict(charges,busy=1),p)

    def pending(self, *, done):
        release = threading.Event()
        observed = []
        class Stream(BaseHTTPRequestHandler):
            def log_message(self,*_):
                pass

            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(200)
                self.send_header("Content-Type","text/event-stream")
                self.end_headers()
                if release.wait(5) and done:
                    body = dict(choices=[dict(finish_reason="stop")],usage=usage())
                    self.wfile.write(b"data: "+o.encode(body)+b"\n\ndata: [DONE]\n\n")

        recover = self.store.recover
        def fenced(token,retire):
            count = recover(token,retire)
            if self.store.outstanding(token):
                observed.append(self.store.charges(token))
                release.set()
            return count
        with (ThreadingHTTPServer(("127.0.0.1",0),Stream) as server,
              patch.object(self.store,"recover",side_effect=fenced),
              patch.object(o,"Supervisor",partial(o.Supervisor,measure=lambda *_:8))):
            thread = threading.Thread(target=server.serve_forever,args=(.01,))
            thread.start()
            try:
                with self.assertRaisesRegex(ValueError,"exited abnormally"):
                    self.exercise("pending",port=server.server_port)
            finally:
                release.set()
                server.shutdown()
                thread.join()
        self.interrupted()
        self.assertEqual(observed,[dict(calls=1,used=0,held=12296,busy=1)])
        rows = [json.loads(row) for row in (self.run_dir/"lifecycle.jsonl").read_text().splitlines()]
        self.assertEqual([r["code"] for r in rows if r["kind"]=="exit"],[74])
        self.assertEqual(rows[-1]["kind"],"settled" if done else "outstanding")
        self.assertEqual(rows[-1]["charges"],dict(calls=1,used=10,held=0,busy=0) if done else observed[0])

    def test_inflight_usage_after_crash(self):
        self.pending(done=True)

    def test_inflight_missing_receipt_after_crash(self):
        self.pending(done=False)


if __name__=="__main__":
    o.child(Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),clients=dict(ddb=Worker,autolith=Worker))
