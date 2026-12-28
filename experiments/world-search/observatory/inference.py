"""One metered chat boundary for the OpenSession HTTP client and native Unix relay.

Only the trusted owner chooses the destination. A cancelled client cannot spend
its reservation again while the provider stream is still draining.
"""
from contextlib import contextmanager
from hashlib import sha256
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socket
import socketserver
import tempfile
import threading
import time
import uuid

from meter import count, packet, Refused, require
from provider_trace import Archive

PATH = "/v1/chat/completions"
ABORT_PATH = "/inference/v1/abort_requests"


def encode(body):
    return json.dumps(body, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def do_POST(self):
        gate = self.server.gate
        meter = gate.meter
        uid = str(uuid.uuid4())
        if self.path != PATH:
            return self.send_error(404)
        try:
            if gate.client == "http":
                uid = str(uuid.UUID(self.headers["X-Request-Id"]))
            size = int(self.headers["Content-Length"])
            require(not self.headers.get("Transfer-Encoding") and 0 < size <= 32*1024*1024,
                    "Unexpected request framing")
        except (ValueError, TypeError, AttributeError):
            return self.send_error(400)
        try:
            meter.begin(uid)
        except Refused:
            return self.send_error(403)
        self.recording = None
        try:
            self.dispatch(gate, meter, uid, size)
        finally:
            if self.recording:
                self.recording.close(meter)

    def dispatch(self, gate, meter, uid, size):
        phase = "packet"
        try:
            body = packet(json.loads(self.rfile.read(size)), meter.limits)
            left = gate.deadline - time.monotonic()
            require(left > 0, "Expired")
            phase = "count"
            start = time.monotonic()
            prompt = gate.measure(body, min(left, 30))
            cost = time.monotonic()-start
            # Only the rendered input is counted. An output ceiling can shrink
            # without changing that input. Never expand a grant, break a fixed
            # contract or silently invalidate a requested reasoning budget.
            requested = body["max_tokens"]
            room = meter.limits.context - prompt
            if (room < requested and meter.limits.permits(room)
                    and body.get("thinking_token_budget", 0) < room):
                body["max_tokens"] = room
            wire = encode(body)
            meter.log("count", uid, cost=cost, digest=sha256(wire).hexdigest(), requested_cap=requested,
                      tools=len(body.get("tools", [])), messages=len(body["messages"]))
            phase = "archive"
            require(time.monotonic() < gate.deadline, "Expired")
            if gate.archive:
                self.recording = gate.archive.start(uid,wire)
                require(time.monotonic() < gate.deadline, "Expired")
            phase = "reserve"
            meter.reserve(uid, prompt, body["max_tokens"])
        except Refused:
            return self.send_error(403)
        except Exception as exc:
            meter.reject(uid, type(exc).__name__, phase=phase)
            return self.send_error(400)
        self.forward(uid, wire)

    def forward(self, uid, wire):
        gate = self.server.gate
        meter = gate.meter
        started = False
        conn = http.client.HTTPConnection("127.0.0.1", gate.upstream,
                                          timeout=max(.01, gate.deadline-time.monotonic()))
        timer = None
        try:
            conn.connect()
            sock = conn.sock
            def expire():
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
            delay = gate.deadline - time.monotonic()
            require(delay > 0, "Expired")
            timer = threading.Timer(delay, expire)
            timer.daemon = True
            timer.start()
            conn.request("POST", PATH, wire, {"Content-Type": "application/json", "X-Request-Id": uid})
            with conn.getresponse() as response:
                require(response.status == 200 and
                        response.getheader("Content-Type", "").startswith("text/event-stream"),
                        "Missing stream")
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                except OSError:
                    meter.cancel(uid)
                started = True
                self.drain(uid, response)
        except Exception as exc:
            with meter.lock:
                if uid in meter.pending and uid not in meter.unresolved:
                    meter.uncertain(uid, type(exc).__name__)
            if not started:
                self.send_error(502)
        finally:
            if timer:
                timer.cancel()
            conn.close()

    def drain(self, uid, response):
        gate = self.server.gate
        meter = gate.meter
        recording = getattr(self, "recording", None)
        usage = finish = None
        requested = False
        while True:
            line = response.readline(4*1024*1024)
            if recording and line:
                recording.append(line, meter)
            require(line and line.endswith(b"\n"), "Incomplete provider stream")
            if line.startswith(b"data:"):
                payload = line[5:].strip()
                if payload == b"[DONE]":
                    if recording:
                        recording.terminal = True
                    if meter.settle(uid, usage, finish, withdrawn=requested):
                        try:
                            self.wfile.write(b"data: [DONE]\n\n")
                        except OSError:
                            meter.log("delivery-failed", uid)
                    return
                chunk = json.loads(payload)
                require(not chunk.get("error") and len(chunk["choices"]) <= 1, "Invalid stream")
                if gate.abortable:
                    require(chunk.get("id")=="chatcmpl-"+uid, "Wrong provider stream")
                if chunk.get("usage") is not None:
                    require(usage is None, "Duplicate usage")
                    usage = chunk["usage"]
                for choice in chunk["choices"]:
                    require(finish is None and choice.get("index", 0) == 0, "Extra choice")
                    finish = choice.get("finish_reason")
                # The first matching chunk proves this request has reached the engine.
                # An abort POST never terminates this reader or settles its lease.
                if gate.abortable and not requested and finish is None and gate.take_withdrawal(uid):
                    gate.abort(uid)
                    requested = True
            if uid not in meter.cancelled:
                try:
                    self.wfile.write(line)
                except OSError:
                    meter.cancel(uid)


class UnixServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = False


class Gateway:
    def __init__(self, meter, client, upstream, deadline, measure=count, *, archive=None,
                 abortable=False):
        require(client in ("http", "unix") and type(upstream) is int and 0 < upstream < 65536,
                "Invalid local route")
        self.meter, self.client, self.upstream = meter, client, upstream
        self.deadline, self.measure = deadline, measure
        self.abortable = abortable
        self.withdrawals = set()
        self.archive = archive
        if upstream == 18320 and archive is None:
            self.archive = Archive(meter.path.with_suffix(".streams"))
        require(self.archive is None or isinstance(self.archive,Archive), "Invalid trace archive")

    def withdraw(self, uid):
        """Only the private owner channel can mark a grant. A mark may precede dispatch."""
        require(self.abortable and str(uuid.UUID(uid))==uid, "Expected private request UUID")
        with self.meter.lock:
            if uid in self.withdrawals:
                return
            require(len(self.withdrawals)<self.meter.limits.calls, "Too many withdrawals")
            self.withdrawals.add(uid)

    def take_withdrawal(self, uid):
        # A mark alone may refer to a fixture, a queued call, or a request
        # that already finished. Only a matching stream can act on the mark.
        with self.meter.lock:
            if uid not in self.withdrawals or uid not in self.meter.pending:
                return False
            self.meter.log("withdraw",uid)
            return True

    def abort(self, uid):
        """Ask the local vLLM scale-out endpoint once. Keep draining on every outcome."""
        self.meter.log("abort-request",uid)
        conn = http.client.HTTPConnection("127.0.0.1",self.upstream,
                                          timeout=max(.01,min(1,self.deadline-time.monotonic())))
        status = None
        try:
            conn.request("POST",ABORT_PATH,encode(dict(request_ids=["chatcmpl-"+uid])),
                         {"Content-Type":"application/json"})
            with conn.getresponse() as response:
                status = response.status
        except (OSError,http.client.HTTPException):
            pass
        finally:
            conn.close()
        self.meter.log("abort-reply",uid,status=status)

    @contextmanager
    def listen(self):
        with tempfile.TemporaryDirectory() as folder:
            server = (ThreadingHTTPServer(("127.0.0.1", 0), Handler) if self.client == "http"
                      else UnixServer(str(Path(folder)/"model"), Handler))
            server.daemon_threads = False
            with server:
                server.gate = self
                thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .025})
                thread.start()
                try:
                    yield server.server_address
                finally:
                    self.meter.stop()
                    server.shutdown()
                    thread.join()
