"""One disposable, scripted native ACP cancellation. No benchmark or grading."""
import argparse
import json
from pathlib import Path
import shlex
import sys
import tempfile
import time

from acp_control import Autolith, MODEL, message, scripted
from arm64 import IMAGE
from fixture import INIT, PROMPT
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from workspaces import args, docker, limits, require, retire_container

WAIT = """
import os,time
from pathlib import Path
Path('/tmp/entered').write_text(str(os.getpid()))
for _ in range(600):
    with open('/tmp/ticks','ab') as stream: stream.write(b'.')
    time.sleep(.05)
Path('/tmp/late').write_text('finished')
"""
OBSERVE = """
import time
from pathlib import Path
deadline=time.monotonic()+5
p=Path('/tmp/entered')
while not p.exists() and time.monotonic()<deadline: time.sleep(.025)
pid=int(p.read_text())
assert Path('/proc',str(pid)).exists()
print(pid)
"""
PROBE = """
import sys, json
from pathlib import Path
stat = Path('/proc',sys.argv[1],'stat')
ticks = Path('/tmp/ticks')
try:
    status=stat.read_text().split(') ')[1][0]
except FileNotFoundError:
    status='gone'
print(json.dumps(dict(status=status,ticks=ticks.stat().st_size if ticks.exists() else 0,
                      late=Path('/tmp/late').exists())))
"""


def check(root, native_only):
    calls, state = [], {}
    start = time.monotonic()
    def step(body):
        require(body["model"]==MODEL and body["stream"], "Wrong model request")
        calls.append(time.monotonic()-start)
        if len(calls)==1:
            return message(tools=[("t_5_shell__run", {"command":"python3 -c "+shlex.quote(WAIT)})])
        return message("unexpected late reply")

    def observe(kind, event):
        if kind=="acp-end" and event.get("method")=="session/prompt":
            state["terminal"] = time.monotonic()-start
        if kind=="acp-tool" and event["status"]=="in_progress" and "sent" not in state:
            state["pid"] = int(docker("exec",cid,"python3","-c",OBSERVE))
            state["sent"] = time.monotonic()-start
            client.send(method="session/cancel", params=dict(sessionId=session))

    def retire(owned):
        require(owned == cid, "Attempted to retire the wrong container")
        retire_container(owned)
        state["removed"] = time.monotonic()-start

    with scripted(root,step) as mounts:
        options = [opt for m in mounts for opt in
                   ("--mount",f"type=bind,src={m['source']},dst={m['target']},readonly")]
        cid = docker("run","--rm","--detach","--network=none","--pull=never",*args(8),
                     "--security-opt=no-new-privileges","--label=lain.workspace=acp",
                     *options, "--entrypoint=/usr/bin/sleep",IMAGE,"90").decode().strip()
        try:
            state["limits"] = limits(cid,8)
            docker("exec",cid,"bash","-c",INIT+"\n"+Autolith.setup_script())
            with Autolith.session(cid,root/"acp.log",observe,
                                   None if native_only else retire) as (client,session,events):
                answer, _ = client.rpc("session/prompt", sessionId=session,
                                       prompt=[dict(type="text",text=PROMPT)])
                state.update(stop=answer.get("stopReason"))
                pid = state["pid"]
                def probe():
                    return json.loads(docker("exec",cid,"python3","-c",PROBE,str(pid)))
                if native_only:
                    state["at_terminal"] = probe()
                    time.sleep(.5)
                    state["after_grace"] = probe()
            state.update(events=events, calls=calls, close=time.monotonic()-start)
            if native_only:
                state["after_close"] = probe()
                state["native_stopped"] = (state["after_grace"]["status"] in ("gone","Z") and
                    state["after_grace"]["ticks"] == state["at_terminal"]["ticks"])
        finally:
            if "removed" not in state:
                retire(cid)
            (root/"result.json").write_text(json.dumps(state,indent=2)+"\n")
    print(state["stop"],round(state["terminal"]-state["sent"],3), "s to terminal",
          round(state["removed"]-state["sent"],3), "s to removal", len(calls), "requests")
    require(state["stop"]=="cancelled" and len(calls)==1 and state["removed"]-state["sent"]<10,
            "Unconfirmed cancellation boundary")
    if native_only:
        require(state["native_stopped"] and not state["after_close"]["late"],
                "Native tool outlived session cancellation")
    else:
        require(state["terminal"]<=state["removed"]<=state["close"] and
                events[-1][0]=="sandbox-retired", "Missing terminal retirement")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--native-only",action="store_true")
    opt = parser.parse_args()
    path = Path(tempfile.mkdtemp(prefix="acp-stop-",dir=opt.out.resolve(strict=True)))
    print(path,flush=True)
    check(path,opt.native_only)
