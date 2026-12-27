"""An offline provider survives abrupt owner exit. There are no live completions."""
import argparse
import ctypes
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

from combined_control import Combined, Replies, COMMANDS, HERE, LIMITS, message, TOOLS, script
from stop_control import Overlap
from arm64 import IMAGE
from fixture import BASE, INIT, PROMPT
from inference import Gateway
from meter import Meter, require
from supply import Supply
from workspaces import create_workspace, docker, retire_owned

LIMIT = replace(LIMITS,slots=2)
RULE = (HERE/"guarded.lain").read_text()


class Crash(Overlap):
    def observe(self, role, kind):
        super().observe(role,kind)
        if role=="tool" and kind=="launched":
            # Simulate the loss of the owner itself. Bypass Python finally
            # blocks only in the dedicated disposable child.
            os._exit(73)


class Provider(Meter):
    """The independent provider delivers usage even after the client exits."""
    def __init__(self, path):
        super().__init__(path,replace(LIMIT,calls=12,tokens=133120))
        self.held = self.receipt = None
        self.done = threading.Event()

    def settle(self, uid, usage, finish):
        accepted = super().settle(uid,usage,finish)
        if uid==self.held:
            self.receipt = {"request-id":uid,"state":"released","usage":usage,"finish":finish}
            self.done.set()
        return accepted


class Scenario:
    def __init__(self, provider):
        self.provider = provider
        self.first = True
        self.peer = threading.Event()
        self.release = threading.Event()
        self.finish = threading.Event()
        self.refuted = threading.Event()

    def answer(self, body):
        ms = body["messages"]
        if ms[0]["role"]=="system":
            require(ms[1]["content"]==PROMPT,"Unexpected task")
            return message(RULE)
        require(ms[0]["content"]==PROMPT,"Unexpected worker")
        role = ms[1]["content"]
        require(role in ("tool","late"),"Unexpected role")
        if role=="late":
            event = self.release if self.first else self.finish
            self.peer.set()
            require(event.wait(105),"Missing provider release")
            return message("obsolete")
        if self.first:
            require(self.peer.wait(20),"Missing peer")
            command = TOOLS["left"]
        elif len(ms)==2:
            require(not self.release.is_set(),"Stale commitment was cleared early")
            command = COMMANDS["bad"]
        else:
            require(self.refuted.is_set() and "Public check rejected" in ms[-1]["content"],
                    "Missing correction feedback")
            require(self.peer.wait(20),"No restored peer grant")
            command = COMMANDS["good"]
        return message(json.dumps(dict(command=command)))


def collector(account):
    iid = docker("image","inspect","--format","{{.Id}}",IMAGE).decode().strip()
    cid = create_workspace(iid,8,180,account=account)
    docker("exec",cid,"bash","-ec",INIT)
    return cid


def portfolio(root, account, port, replies):
    driver = Combined(case="race",logs_dir=root)
    driver.limits,driver.account = LIMIT,account
    driver.winner = "tool"
    driver.responses = lambda *_:replies
    driver.relay = lambda path,client,meter,respond,until: Gateway(meter,client,port,until).listen()
    cid = collector(account)
    result = driver.run_portfolio(root,cid,dict(head=BASE,dirty=False),PROMPT)
    require(docker("exec",cid,"bash","-ec","cd /app; git show HEAD:result.bin")==bytes([0,42,255]),
            "Collector contents changed")
    return result


def lose_owner(root, port):
    # The caller only starts this mode with an ephemeral scripted gateway.
    require(1024<port<65536 and port!=18320,"Unexpected test gateway")
    with Supply(root/"store").owner() as account:
        (root/"token").write_text(account.token)
        portfolio(root/"first",account,port,Crash("lost",PROMPT))
        raise RuntimeError("The interruption never fired")


def exercise(root):
    # Reap all descendants of the short-lived test owner, including its JVM.
    require(ctypes.CDLL(None).prctl(36,1,0,0,0)==0,"Expected Linux subreaper support")
    Supply.create(root/"store",LIMIT.slots)
    for name in ("provider","first","next","tmp"):
        (root/name).mkdir(mode=0o700)
    provider = Provider(root/"provider/meter.jsonl")
    scenario = Scenario(provider)
    start = time.monotonic()
    def log(kind, **facts):
        with (root/"lifecycle.jsonl").open("a") as out:
            out.write(json.dumps(dict(kind=kind,seconds=time.monotonic()-start,**facts))+"\n")

    with script(root/"provider","http",provider,scenario.answer,start+150) as address:
        try:
            with subprocess.Popen([sys.executable,"-B",__file__,"--child",str(root),str(address[1])],
                                  env=dict(os.environ,TMPDIR=str(root/"tmp")),
                                  start_new_session=True) as child:
                try:
                    code = child.wait(timeout=85)
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait()
                    store = Supply(root/"store")
                    token = (root/"token").read_text()
                    log("owner-exit",code=child.returncode,balance=store.charges(token))
                    removed = store.recover(token,retire_owned)
                    log("reaped",tools=removed,balance=store.charges(token))
            require(code==73 and removed==5 and store.recover(token,retire_owned)==0,
                    "Unexpected exit or incomplete retirement")
            provider.held, = store.outstanding(token)
            require(provider.held in provider.pending and not provider.done.is_set(),
                    "Provider did not survive with a live request")
            scenario.first = False
            scenario.peer.clear()

            class Surviving(Replies):
                def observe(self, role, kind):
                    if kind=="backjump":
                        log("independent-backjump",supply=account.snapshot())
                        scenario.release.set()
                        require(provider.done.wait(10),"No independent terminal receipt")
                        receipt = provider.receipt
                        require(store.confirm(token,receipt) and not store.confirm(token,receipt),
                                "Unmatched or duplicate terminal receipt")
                        log("confirmed",supply=account.snapshot(),balance=store.charges(token),receipt=receipt)
                        scenario.refuted.set()

                def close(self):
                    scenario.finish.set()
                    super().close()

            with store.owner() as account:
                try:
                    log("opened",supply=account.snapshot())
                    result = portfolio(root/"next",account,address[1],Surviving("tool",PROMPT))
                    log("proved",balance=store.charges(account.token),result=result)
                finally:
                    new = account.token
            log("closed",tools=store.recover(new,retire_owned),balance=store.charges(new))
        finally:
            scenario.release.set()
            scenario.finish.set()
            if "new" in locals():
                Supply(root/"store").recover(new,retire_owned)
    # This process is the test group's subreaper. Never wait for unrelated jobs.
    statuses = []
    while True:
        try:
            _,status = os.waitpid(-child.pid,0)
            statuses.append(os.waitstatus_to_exitcode(status))
        except ChildProcessError:
            break
    log("complete",children=statuses,provider=provider.status())


if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="--child":
        lose_owner(Path(sys.argv[2]),int(sys.argv[3]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("out",type=Path)
        directory = Path(tempfile.mkdtemp(prefix="lost-",dir=parser.parse_args().out.resolve(strict=True)))
        print(directory,flush=True)
        exercise(directory)
