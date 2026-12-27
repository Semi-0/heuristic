"""Cross the two real clients under one scripted provider and two owner losses."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time

from recover_control import Crash, LIMIT, Scenario, collector
from combined_control import Combined, Replies
from acp_control import Autolith, relay_mounts
from arm64 import IMAGE
from fixture import BASE, INIT, PROMPT, SHELL
from meter_control import endpoint, message
from attempt import Attempt
from supervision import Supervisor, ClientMeter, channel
from supply import Supply
from workspaces import args, docker, limits, require, retire_container, retire_owned


def committed(cid):
    require(docker("exec",cid,"bash","-ec","cd /app; git show HEAD:result.bin")==bytes([0,42,255]),
            "Wrong committed bytes")
    patch = docker("exec",cid,"bash","-ec",f"cd /app; git diff --binary {BASE} HEAD")
    return dict(digest=sha256(patch).hexdigest(),size=len(patch))


def ddb(path, meter, signals, lost):
    class Repair(Replies):
        def observe(self, role, kind):
            if kind=="backjump":
                signals.sendall(b"backjump")
                require(signals.recv(64)==b"ready","Missing test release")

        def close(self):
            signals.sendall(b"finish")
            super().close()

    driver = Combined(case="race",logs_dir=path)
    driver.limits,driver.account = meter.limits,meter.supply
    driver.meter_factory = lambda *args,**kwargs:meter
    driver.relay = lambda *_:nullcontext(meter.address)
    driver.winner = "tool"
    driver.responses = Crash if lost else Repair
    cid = collector(meter.supply)
    result = driver.run_portfolio(path,cid,dict(head=BASE,dirty=False),PROMPT)
    return dict(result=result,**committed(cid))


def acp(path, meter, signals):
    # The supervisor owns this disposable ACP sandbox and its mounts.
    signals.sendall(meter.address.encode())
    cid = signals.recv(128).decode()
    with Attempt(path/"attempt.jsonl",meter,time.monotonic()+80) as owner:
        with Autolith.session(cid,path/"acp.log",output=meter.limits.output) as (client,key,events):
            def interrupt():
                require(signals.recv(64)==b"interrupt" and meter.status()["active"]==1,
                        "Expected outstanding ACP prompt")
                owner.record("overlap")
                os._exit(73)
            threading.Thread(target=interrupt,daemon=True).start()
            client.rpc("session/prompt",sessionId=key,prompt=[dict(type="text",text=PROMPT)])
            raise RuntimeError("The ACP interruption never fired")


def child(path, fd, signal):
    os.set_inheritable(signal,False)
    with (socket.socket(fileno=signal) as signals, Supply(path.parent/"store").owner() as account,
          ClientMeter.connect(fd,account) as meter):
        signals.settimeout(90)
        require(meter.limits==LIMIT,"Budget drift")
        if path.name=="acp":
            acp(path,meter,signals)
        else:
            result = ddb(path,meter,signals,path.name=="first")
            (path/"result.json").write_text(json.dumps(result)+"\n")


class Handoff:
    def __init__(self, root):
        self.root = root
        self.store = Supply.create(root/"store",LIMIT.slots)
        self.ddb = Scenario(None)
        self.acp_started = threading.Event()
        self.acp_release = threading.Event()
        self.calls = 0
        self.start = time.monotonic()
        self.pending = None
        self.previous = None
        self.groups = []

    def log(self, kind, **facts):
        with (self.root/"lifecycle.jsonl").open("a") as out:
            out.write(json.dumps(dict(kind=kind,seconds=time.monotonic()-self.start,**facts))+"\n")

    def answer(self, body):
        if not body.get("tools"):
            return self.ddb.answer(body)
        self.calls += 1
        require(body["tool_choice"]=="auto","Missing native ACP interface")
        if self.calls==1:
            return message(tools=[("t_5_shell__run", {"command":SHELL})])
        require(self.calls==2 and any(m["role"]=="tool" and "PATCH_RECORDED" in m["content"]
                                      for m in body["messages"]), "Missing shell feedback")
        self.acp_started.set()
        require(self.acp_release.wait(100),"Missing ACP release")
        return message("obsolete")

    def release(self, event, service, kind):
        old = self.previous
        require(old.stopped.is_set() and not self.pending.done() and
                self.store.charges(old.token)["busy"]==1,"Premature regrant")
        self.log(kind,balance=self.store.charges(old.token),outside=service.meter.supply.snapshot())
        event.set()
        status = self.pending.result(timeout=10)
        require(status["closed"] and not status["active"] and not status["unresolved"]
                and not self.store.outstanding(old.token),"Previous client did not settle")
        self.log("released",balance=self.store.charges(old.token),outside=service.meter.supply.snapshot())

    def stage(self, name, pool, upstream):
        path = self.root/name
        path.mkdir(mode=0o700)
        (path/"tmp").mkdir(mode=0o700)
        acp_mode = name=="acp"
        service = Supervisor(self.store,path/"meter.jsonl",LIMIT,"unix" if acp_mode else "http",
                             upstream,time.monotonic()+130)
        listener,client = channel()
        parent,signals = channel()
        parent.settimeout(90)
        future = pool.submit(service.serve,listener)
        self.log("starting",client=name)
        with (parent,client,signals,subprocess.Popen(
                [sys.executable,"-B",__file__,"--child",str(path),str(client.fileno()),str(signals.fileno())],
                pass_fds=(client.fileno(),signals.fileno()),start_new_session=True,
                env=dict(os.environ,TMPDIR=str(path/"tmp"))) as process):
            client.close()
            signals.close()
            self.groups.append((name,process.pid))
            cid = None
            try:
                if acp_mode:
                    address = parent.recv(512).decode()
                    mounts = [opt for m in relay_mounts(address) for opt in
                              ("--mount",f"type=bind,src={m['source']},dst={m['target']},readonly")]
                    cid = docker("run","--rm","--detach","--network=none","--pull=never",*args(8),
                         "--security-opt=no-new-privileges","--label=lain.workspace=acp",*mounts,
                         "--entrypoint=/usr/bin/sleep",IMAGE,"120").decode().strip()
                    self.log("sandbox",cid=cid,limits=limits(cid,8))
                    docker("exec",cid,"bash","-c",INIT+"\n"+Autolith.setup_script())
                    parent.sendall(cid.encode())
                    require(self.acp_started.wait(40),"No ACP tool feedback")
                    self.log("committed",**committed(cid))
                    self.release(self.ddb.release,service,"tool-feedback")
                    self.ddb.first = False
                    self.ddb.peer.clear()
                    self.ddb.release.clear()
                    parent.sendall(b"interrupt")
                if name=="next":
                    require(parent.recv(64)==b"backjump","No independent refutation")
                    self.release(self.acp_release,service,"backjump")
                    self.ddb.refuted.set()
                    parent.sendall(b"ready")
                    require(parent.recv(64)==b"finish","No terminal proof")
                    self.ddb.finish.set()
                code = process.wait(timeout=80)
                require(service.stopped.wait(5),"Supervisor missed exit")
                self.log("exit",client=name,code=code,balance=self.store.charges(service.token))
                require(code==(0 if name=="next" else 73),"Unexpected solver exit")
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                if cid is not None:
                    retire_container(cid)
                if service.token:
                    removed = self.store.recover(service.token,retire_owned)
                    self.log("reaped",client=name,workspaces=removed,sandbox=bool(cid),
                             balance=self.store.charges(service.token))
        if name!="next":
            require(not future.done() and len(self.store.outstanding(service.token))==1,
                    "Old stream missed")
            self.previous,self.pending = service,future
        else:
            status = future.result(timeout=10)
            require(status["closed"] and not status["active"] and not status["unresolved"],
                    "Terminal status")
            self.log("settled",balance=self.store.charges(service.token))

    def exercise(self):
        require(ctypes.CDLL(None).prctl(36,1,0,0,0)==0,"Expected a Linux subreaper")
        with endpoint(self.root,self.answer) as port, ThreadPoolExecutor(max_workers=2) as pool:
            try:
                for name in ("first","acp","next"):
                    self.stage(name,pool,port)
            finally:
                self.ddb.release.set()
                self.ddb.finish.set()
                self.acp_release.set()
        for name,pid in self.groups:
            statuses = []
            while True:
                try:
                    _,status = os.waitpid(-pid,0)
                    statuses.append(os.waitstatus_to_exitcode(status))
                except ChildProcessError:
                    break
            self.log("descendants",client=name,statuses=statuses)
        self.log("complete")


if __name__=="__main__":
    if len(sys.argv)==5 and sys.argv[1]=="--child":
        child(Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("out",type=Path)
        directory = Path(tempfile.mkdtemp(prefix="handoff-",dir=parser.parse_args().out.resolve(strict=True)))
        print(directory,flush=True)
        Handoff(directory).exercise()
