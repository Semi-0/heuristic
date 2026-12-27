"""Meter the real client channels against an ephemeral scripted SSE server only."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import queue
import sys
import tempfile
import threading
import time
from unittest.mock import patch

from acp_control import Autolith, relay_mounts, message
from arm64 import IMAGE
from fixture import INIT, PROMPT, SHELL
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from inference import Gateway, PATH
from meter import Limits, Meter, MODEL, TEMPLATE, count, require
from workspaces import args, docker, limits, retire_container
from attempt import Attempt

# Deliberately small test budget to cross the two-turn threshold while a peer drains.
LIMITS = Limits(tokens=66560, calls=6)
PROFILE = dict(model=MODEL, stream=True, temperature=1.0, max_tokens=LIMITS.output,
               chat_template_kwargs=TEMPLATE, stream_options={"include_usage": True})


@contextmanager
def endpoint(root, respond):
    errors = []
    lock = threading.Lock()
    class Serve(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            try:
                raw = self.rfile.read(int(self.headers["Content-Length"]))
                body = json.loads(raw)
                uid = self.headers["X-Request-Id"]
                profile = {k:v for k,v in body.items() if k not in ("tools", "messages", "tool_choice")}
                require(profile == PROFILE and self.path == PATH, "Wrong provider envelope")
                n = count(body)
                with lock, (root/"wire.jsonl").open("a") as out:
                    out.write(json.dumps(dict(id=uid, digest=sha256(raw).hexdigest(),
                        prompt=n, profile=profile, tools=len(body.get("tools", [])),
                        messages=len(body["messages"]))) + "\n")
                chunks = respond(body)
                if chunks is None:
                    # Explicit fixture fault. Close without headers or usage.
                    self.close_connection = True
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for chunk in chunks:
                    if chunk.get("usage"):
                        chunk["usage"] = dict(prompt_tokens=n, completion_tokens=40, total_tokens=n+40)
                    self.wfile.write(b"data: " + json.dumps(chunk).encode() + b"\n\n")
                self.wfile.write(b"data: [DONE]\n\n")
            except Exception as exc:
                errors.append(type(exc).__name__)
    with ThreadingHTTPServer(("127.0.0.1", 0), Serve) as provider:
        require(provider.server_port != 18320, "Expected ephemeral local server")
        thread = threading.Thread(target=provider.serve_forever, kwargs=dict(poll_interval=.025))
        thread.start()
        try:
            yield provider.server_port
        finally:
            provider.shutdown()
            thread.join()
    require(not errors, f"Script failures {errors}")


@contextmanager
def script(root, client, meter, respond, deadline):
    with endpoint(root,respond) as port, Gateway(meter,client,port,deadline).listen() as address:
        yield address


def run_ddb(root, meter):
    sys.path.insert(0, str(HERE.parent/"flash"))
    with patch.dict(os.environ, OBS_ALLOCATION_DIR=str(root)):
        from test_port import a, LIBRARY, SolveSession
        from turn_control import collect, deadline, open_scope
    revision = (HERE/"metered.lain").read_text()
    release = threading.Event()
    entered = threading.Event()
    replied = []
    def answer(body):
        ms = body["messages"]
        tag = ms[0]["content"]
        if ms[0]["role"] == "system":
            board = json.loads(ms[-1]["content"])["board"]
            require(board["tokens-free"] == LIMITS.tokens and board["remaining"] == 5
                    and "replaces the active policy" in tag, "Author did not see fresh budget")
            return message(revision)
        if tag == "hedge":
            entered.set()
            require(release.wait(30), "Unreleased slow peer")
            return message("obsolete")
        if tag == "scout":
            require(entered.wait(15), "Peer never started")
            return message("east")
        require(tag == "confirm" and ms[-1] == dict(role="user",content="Scout observed east."),
                "Missing live feedback")
        return message("east")

    roles = ["architect", "scout", "hedge", "confirm", "other"]
    def facts():
        return meter.observe(dict(roster=dict(authors=roles[1:], goals=["route"]*4, done=[], repair=[])))
    journal = a.solve.Journal(root)
    with script(root, "http", meter, answer, time.monotonic()+120) as address, \
         patch.dict(os.environ, OBS_INFERENCE_PORT=str(address[1]), LAIN_FLASH_PROJECTS="0",
                    OBS_INFERENCE_SLOTS=str(LIMITS.slots),
                    OBS_COUNTED_TURNS="1"), a.solve.BridgeSessions(root) as sessions, \
         sessions.issue(journal) as send:
        ticket = open_scope(send)
        port = SolveSession(send, root, journal.event, roles, LIMITS.calls,
                            (HERE/"author.lain").read_text(), LIBRARY+"\n"+
                            (HERE.parent/"allowance.lain").read_text(), counted=True)
        def request(role):
            return journal.event(role, "model_request", lease=port.pending[role])
        def start(role):
            uid = request(role)
            info = port.start_turn(role, uid, deadline(), subject="route", limit=27648,
                     before=[dict(role="user", content=role)])
            require(info["reserve"] == LIMITS.output and info["status"]=="ready", "Projection failed")
            return uid
        port.order(roles, facts())
        uid = request("architect")
        port.start_author("architect",uid,deadline(),board=facts(),goal="Find an open route.",
                          contract="Allocate a search with allowance:hedge. Return Lain.",
                          subject="route", limit=LIMITS.context)
        result = collect(port, uid)
        require(result["text"]==revision and not result["truncated?"], "Missing revision")
        order = port.order(roles[1:], facts(), source=result["text"],author="architect")
        require(list(port.pending)==["scout","hedge"] and order["idle"]==2,
                f"Expected two grants, got {order.get('error',order['status'])}")
        try:
            scout, slow = start("scout"), start("hedge")
            first = collect(port, scout)
            require(first["text"]=="east" and not release.is_set(), "Unexpected hypothesis")
            port.remember("peer","public","route","Scout observed "+first["text"]+".",["confirm"])
            board = facts()
            require(board["tokens-held"]>0 and board["tokens-free"]<2*27648 and
                    board["calls-free"]>=2, "Expected pressure from a reservation")
            order = port.order(["confirm","other"],board)
            require(list(port.pending)==["confirm"] and order["cancel"]==[port.active[slow]],
                    "Expected the policy to narrow and withdraw")
            final = collect(port, start("confirm"))
            require(final["text"]=="east" and meter.status()["active"]==1, "Late peer blocked feedback")
            journal.event("confirm","accepted",balance=meter.status())
            port.verify(send("resume",ticket=ticket["ticket"],value=final["text"]=="east"))
            require(meter.status()["active"] == 1, "Proof waited for a draining peer")
        finally:
            release.set()
        until = time.monotonic()+10
        while not replied and time.monotonic()<until:
            replied.extend(port.poll()["ready"])
            time.sleep(.01)
        late, = replied
        require(late["id"]==slow and late["status"]=="retired" and "result" not in late,
                "Late response leaked")
        send("cancel")
    return dict(revisions=port.revisions, withdrawals=port.withdrawals, verified=port.closed,
                remaining=port.remaining, retired=late["status"])


def run_acp(root, meter, mode):
    evidence = {}
    expected = {"timeout":queue.Empty,"disconnect":RuntimeError}
    try:
        with Attempt(root/"attempt.jsonl",meter,time.monotonic()+60) as owner:
            exercise_acp(root,meter,mode,owner,evidence)
    except (queue.Empty,RuntimeError) as error:
        # Recognize the injected failure only after both transports close.
        if (mode not in expected or not isinstance(error,expected[mode])
                or evidence.get("stop")!=mode or owner.reason!=mode):
            raise
    return evidence


def exercise_acp(root, meter, mode, owner, evidence):
    calls = []
    timeout = mode == "timeout"
    disconnect = mode == "disconnect"
    gone = threading.Event()
    stalled = threading.Event()
    def answer(body):
        calls.append(len(body["messages"]))
        require(body.get("tools") and body.get("tool_choice")=="auto", "Missing native tools")
        if timeout or disconnect:
            stalled.set()
            if disconnect:
                # Break only the test's own docker-exec stdio channel while the
                # sandbox and model connection are still alive.
                client.p.kill()
            require(gone.wait(15), "Timeout did not retire sandbox")
            return message("obsolete")
        if len(calls)==1:
            return message(tools=[("t_5_shell__run", {"command": SHELL})])
        require(len(calls)==2 and any(m["role"]=="tool" and "PATCH_RECORDED" in m["content"]
                                      for m in body["messages"]), "Missing shell feedback")
        return message("submitted")

    start = time.monotonic()
    def retire(owned):
        require(cid == owned, "Wrong sandbox")
        if timeout or disconnect:
            owner.stop(mode)
        else:
            meter.stop()
        evidence["at_stop"] = meter.status()
        retire_container(owned)
        evidence["retired"] = time.monotonic()-start
        owner.record("container-closed")
        gone.set()

    with script(root, "unix", meter, answer, owner.deadline) as address:
        options = [opt for m in relay_mounts(address) for opt in
                   ("--mount",f"type=bind,src={m['source']},dst={m['target']},readonly")]
        cid = docker("run","--rm","--detach","--network=none","--pull=never",*args(8),
                     "--security-opt=no-new-privileges","--label=lain.workspace=acp",
                     *options, "--entrypoint=/usr/bin/sleep",IMAGE,"90").decode().strip()
        try:
            evidence["limits"] = limits(cid,8)
            docker("exec",cid,"bash","-c",INIT+"\n"+Autolith.setup_script())
            try:
                with Autolith.session(cid,root/"acp.log",retire=retire,output=LIMITS.output) as session:
                    client, key, events = session
                    evidence.update(events=events,messages=calls)
                    if timeout:
                        client.deadline[0] = time.time()+3
                    result, text = client.rpc("session/prompt", sessionId=key,
                                  prompt=[dict(type="text",text=PROMPT)])
                    require(not timeout and result.get("stopReason")=="end_turn" and text=="submitted",
                            "Unexpected ACP termination")
                    evidence["stop"] = result["stopReason"]
            except queue.Empty:
                require(timeout and stalled.is_set() and gone.is_set() and
                        evidence["at_stop"]["active"]==1, "Timeout did not cover active inference")
                evidence["stop"] = "timeout"
                raise
            except RuntimeError as exc:
                require(disconnect and "ACP exited before session/prompt" in str(exc)
                        and stalled.is_set() and gone.is_set() and evidence["at_stop"]["active"]==1,
                        "Unconfirmed channel loss")
                evidence["stop"] = "disconnect"
                raise
        finally:
            if not gone.is_set():
                retire(cid)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("case",choices=("ddb","acp","timeout","disconnect"))
    opt = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix=opt.case+"-",dir=opt.out.resolve(strict=True)))
    print(root,flush=True)
    start = time.monotonic()
    meter = Meter(root/"meter.jsonl",LIMITS)
    result = run_ddb(root,meter) if opt.case=="ddb" else run_acp(root,meter,opt.case)
    status = meter.status()
    require(status["calls"]=={"ddb":4,"acp":2,"timeout":1,"disconnect":1}[opt.case] and status["used"]>0
            and not status["active"] and not status["preparing"] and status["closed"], "Incomplete meter")
    row = dict(case=opt.case, balance=status, result=result, wall=time.monotonic()-start)
    (root/"result.json").write_text(json.dumps(row,indent=2)+"\n")
    print(opt.case, status, row["wall"])
