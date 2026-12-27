"""One genuine Autolith ACP channel against an offline model script in Harbor."""
import asyncio
from contextlib import contextmanager
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

from fixture import Control, SHELL
from handoff import checked

WIRED = Path(os.environ.get("WIRED_ROOT", "/home/lain/projects/wired-autolith-lain-20261219"))
CACHE = Path(os.environ.get("WIRED_CACHE", "/home/lain/reports/wired-autolith-lain-20261219"))
# Wired prepends its own benchmark directories while importing ACP. Leaving
# these ahead of the caller shadows the local delivery control and swe package.
# Its actor fixtures also import a different top-level module named controls.
_search_path = sys.path.copy()
_local_controls = sys.modules.pop("controls",None)
try:
    sys.path.insert(0, str(WIRED/"benchmarks/autolith-lain"))
    from acp import Client, IMAGES, MODEL, PREFERENCES
    from actors import bridge, message
finally:
    sys.path[:] = _search_path
    if _local_controls is None:
        sys.modules.pop("controls",None)
    else:
        sys.modules["controls"] = _local_controls

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from acp_stdio import FRAME, Stdio


class BoundedClient(Client):
    """Keep Wired's RPC semantics. Limit the queue, accumulated reply and event log."""
    def __init__(self, process, server, deadline, port):
        self.p, self.server, self.deadline = process, server, deadline
        self.seq = self.answer = 0
        self.port = port
        self.messages = self

    def send(self, **packet):
        self.port.send(dict(jsonrpc="2.0",**packet))

    def rpc(self, method, **params):
        self.answer = 0
        return super().rpc(method,**params)

    def get(self, timeout):
        msg = self.port.get(timeout)
        if msg and msg.get("method")=="session/update" and "id" not in msg:
            update = msg["params"]["update"]
            if update.get("sessionUpdate")=="tool_call":
                self.answer = 0
            elif update.get("sessionUpdate")=="agent_message_chunk":
                content = update.get("content",{})
                if content.get("type")=="text":
                    self.answer += len(content.get("text","").encode("utf-8"))
                    if self.answer>FRAME:
                        raise ValueError("ACP assistant reply too large")
        return msg

# The separate verifier gets none of these read-only mounts.
def mount(source, target):
    return dict(type="bind", source=str(source.resolve(strict=True)), target=target, read_only=True)


@contextmanager
def channel(root):
    calls = []

    def step(body):
        if body["model"] != MODEL or not body["stream"] or len(calls) >= 2:
            raise ValueError("Unexpected ACP request")
        calls.append(body["messages"])
        if len(calls) == 1:
            return message(tools=[("t_5_shell__run", {"command": SHELL})])
        return message("submitted")

    with scripted(root, step) as mounts:
        yield mounts
        if len(calls) != 2 or not any(m["role"] == "tool" and "PATCH_RECORDED" in m["content"]
                                      for m in calls[-1]):
            raise ValueError("Missing ACP feedback in the final request")


@contextmanager
def scripted(root, step):
    if not callable(step):
        raise ValueError("Expected a loopback script")
    with bridge(observations=root/"acp", script=step) as server:
        yield relay_mounts(server.server_address)


def relay_mounts(address):
    seed = CACHE / "controls/15-acp/agent/state"
    if Path(address).name != "model" or not Path(address).is_socket():
        raise ValueError("Expected a private model socket")
    mounts = [mount(CACHE/"compat-release/current", "/opt/autolith"),
              mount(Path("/usr/bin/bwrap"), "/usr/bin/bwrap"),
              mount(WIRED/"adapters/relay.py", "/relay.py"),
              mount(Path(address).parent, "/bridge")]
    mounts.extend(mount(seed/rel, "/home/agent/"+rel) for rel in IMAGES)
    return mounts


class Autolith(Control):
    @staticmethod
    def name():
        return "lain-acp-control"

    @staticmethod
    def setup_script():
        init = ('(register-openai-compatible-provider :name "local-flash" '
                ':endpoint "http://127.0.0.1:18320/v1/chat/completions" '
                f':models (list (list :name "{MODEL}" :context-window 131072)) '
                ':api-key-environment-variable "BENCH_LOCAL_KEY")')
        return f"""
            set -eu
            mkdir -p /home/agent/.config/autolith
            cd /home/agent/.config/autolith
            echo {shlex.quote(PREFERENCES)} >preferences.sexp
            echo {shlex.quote(init)} >init.lisp
        """

    async def act(self, environment, instruction):
        await checked(environment, self.setup_script())
        ps = await environment._run_docker_compose_command(["ps", "-q", "main"])
        container = ps.stdout.strip()
        if not re.fullmatch("[a-f0-9]{64}", container):
            raise ValueError("Expected one Harbor main container")
        return await asyncio.to_thread(self.prompt, container, instruction)

    def prompt(self, container, instruction):
        with self.session(container, self.logs_dir/"acp.log") as (client, session, events):
            result, text = client.rpc("session/prompt", sessionId=session,
                                      prompt=[dict(type="text",text=instruction)])
            if result.get("stopReason") != "end_turn" or text != "submitted":
                raise ValueError("Incomplete ACP submission")
        return dict(acp=events)

    @staticmethod
    @contextmanager
    def session(container, path, observe=None, retire=None, *, output=8192, deadline=None):
        """Only an owner of a disposable sandbox can supply the retire callback.
        A cancelled prompt cannot certify that its shell descendants exited.
        """
        if type(output) is not int or output <= 0:
            raise ValueError("Expected an output limit")
        env = dict(HOME="/home/agent", AUTOLITH_MAX_OUTPUT_TOKENS=str(output), AUTOLITH_MODEL=MODEL,
                   AUTOLITH_MODEL_PROVIDER="local-flash", AUTOLITH_TELEMETRY="off",
                   LANG="C.UTF-8", DO_NOT_TRACK="1", BENCH_LOCAL_KEY="fixture-only")
        command = ["docker", "exec", "-i", "-w", "/app"]
        for key, value in env.items():
            command += ["-e", key+"="+value]
        command += [container, "python3", "/relay.py", "pi", "/opt/autolith/bin/autolith",
                    "--permissions", "full", "acp"]
        events = []
        retired = False
        class Events:
            def event(self, kind, **fields):
                nonlocal retired
                if len(events)>=4096 or any(v is not None and
                        (type(v) not in (int,str) or len(str(v))>256) for v in fields.values()):
                    raise ValueError("ACP event limit exceeded")
                events.append((kind, fields))
                if observe:
                    observe(kind, fields)
                if (kind=="acp-end" and fields.get("method")=="session/prompt"
                        and fields.get("stop")=="cancelled" and retire is not None):
                    retired = True
                    retire(container)
        with subprocess.Popen(command,bufsize=0,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as process:
            cutoff = [time.time()+110 if deadline is None else deadline]
            port = Stdio(process,cutoff)
            client = BoundedClient(process,Events(),cutoff,port)
            try:
                client.rpc("initialize", protocolVersion=1, clientCapabilities={},
                           clientInfo={"name": "lain-control", "version": "1"})
                session = client.rpc("session/new", cwd="/app", mcpServers=[])[0]["sessionId"]
                info, _ = client.rpc("_autolith/state", sessionId=session)
                if info.get("outcome") != "ok" or MODEL not in str(info["value"]):
                    raise ValueError("Autolith model mismatch")
                yield client, session, events
                if not retired:
                    client.rpc("session/close", sessionId=session)
                    if port.finish():
                        raise ValueError("ACP process did not close cleanly")
            except BaseException:
                # The ACP stream can disappear without a terminal prompt.
                # Only a caller that owns this disposable sandbox can retire it.
                if retire is not None and not retired:
                    retired = True
                    retire(container)
                raise
            finally:
                events.append(("acp-io",port.close(path)))
            if retired:
                events.append(("sandbox-retired",dict(exit=process.returncode)))
