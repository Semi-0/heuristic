"""Private event journal and scoped leases on the trusted OpenSession interpreter."""
import contextlib
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import threading
import time
import uuid

HERE = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bridge(root, *, environment=None):
    return interpreter(root, [HERE / "bridge.sh"], environment=environment)


@contextlib.contextmanager
def interpreter(root, command, *, environment):
    """Share the process lifetime and JSON protocol with offline transports."""
    # Keep compiler output private to one interpreter. The opening clock
    # includes generation, even when the solve never needs an authoring JVM.
    with (tempfile.TemporaryDirectory(prefix="lain-compiler-") as classes,
          sp.Popen(command, stdin=sp.PIPE, stdout=sp.PIPE,
                   env=dict(os.environ if environment is None else environment,
                            LAIN_MODEL_TRACE_DIR=str(root / "model-traces"),
                            OBS_COMPILER_DIR=classes), text=True, encoding="utf-8") as jvm):
        def send(op, **payload):
            jvm.stdin.write(json.dumps(dict(op=op, **payload), ensure_ascii=False) + "\n")
            jvm.stdin.flush()
            line = jvm.stdout.readline()
            require(bool(line), "Lain driver exited")
            return json.loads(line)
        try:
            yield send
        finally:
            with contextlib.suppress(BrokenPipeError):
                jvm.stdin.close()
            try:
                jvm.wait(timeout=15)
            except sp.TimeoutExpired:
                jvm.kill()
                jvm.wait()


class BridgeSessions(contextlib.ExitStack):
    """Lease the trusted interpreter to one solve at a time.

    Start inside the first timed seek. Never retry a solve or send its
    inputs to an uncleared interpreter. Authoring workers are solve-local.
    """
    def __init__(self,root,*,environment=None):
        super().__init__()
        self.root=root
        self.environment=None if environment is None else dict(environment)
        self.channel=None
        self.busy=False

    def __exit__(self,*args):
        self.channel=None
        return super().__exit__(*args)

    def _acquire(self,journal):
        start=time.monotonic()
        if self.channel is not None:
            try:
                idle=self.channel("ready").get("idle") is True
            except (OSError,ValueError):
                idle=False
            if not idle:
                self.close()
        fresh=self.channel is None
        if fresh:
            process=(bridge(self.root) if self.environment is None else
                     bridge(self.root,environment=self.environment))
            self.channel=self.enter_context(process)
            require(self.channel("ready").get("idle") is True,"New interpreter is busy")
        journal.event("architect","runtime",fresh=fresh,elapsed=time.monotonic()-start)

    @contextlib.contextmanager
    def issue(self,journal):
        require(not self.busy,"Concurrent bridge lease")
        self.busy=True
        scope=uuid.uuid4().hex
        started=finished=released=False

        def send(op,**fields):
            nonlocal started,finished
            require(not released and not finished and "scope" not in fields,"Invalid solve scope")
            require((op=="seek") == (not started),"Expected one opening seek")
            if not started:
                self._acquire(journal)
                started=True
            result=self.channel(op,scope=scope,**fields)
            if op=="cancel":
                require(result.get("cancelled") is True,"Solve was not closed")
                finished=True
            return result

        try:
            yield send
        finally:
            self.busy=False
            released=True
            if not finished:
                self.close()


class ActivityClock:
    """Durations at a journal boundary. No payloads or absolute timestamps."""
    def __init__(self):
        self.pending = {}
        self.last = {}

    def observe(self, row):
        role, kind = row["role"], row["kind"]
        now = int(row["seconds"]*1000)
        if kind in ("model_request","launched"):
            service = "model" if kind=="model_request" else "tool"
            self.pending[role,service] = (now,row["id"])
        elif kind in ("model_reply","retired","ignored","arrived"):
            service = "tool" if kind=="arrived" else "model"
            key = role,service
            start = self.pending.get(key)
            if start and (service=="tool" or row.get("request")==start[1]):
                self.last[key] = now-start[0]
                del self.pending[key]

    def snapshot(self, roles, elapsed, budget):
        workers = {role:{} for role in roles}
        for (role,service), (started,_) in self.pending.items():
            if role in workers:
                workers[role][service+"-ms"] = elapsed-started
        for (role,service), duration in self.last.items():
            if role in workers:
                workers[role]["last-"+service+"-ms"] = duration
        return {"elapsed-ms":elapsed,"remaining-ms":max(0,budget-elapsed),"workers":workers}


class Journal:
    def __init__(self, path):
        self.path = path
        self.last = {}
        self.at = {}
        self.start = time.monotonic()
        self.requests = []
        self.request_times = {}
        self.activity = ActivityClock()
        self.tokens = 0
        self.lock = threading.Lock()

    def event(self, role, kind, **fields):
        with self.lock:
            return self._append(role, kind, fields)

    def clock(self, roles, deadline):
        with self.lock:
            now = int((time.monotonic()-self.start)*1000)
            return self.activity.snapshot(roles, now, int((deadline-self.start)*1000))

    def _append(self, role, kind, fields):
        event_id = str(uuid.uuid4())
        elapsed = time.monotonic() - self.start
        row = dict(id=event_id, after=self.last.get(role), seconds=elapsed,
                   role=role, kind=kind, **fields)
        with (self.path / "events.jsonl").open("a") as out:
            out.write(json.dumps(row) + "\n")
        self.last[role] = event_id
        self.activity.observe(row)
        self.at[role] = elapsed
        if kind == "model_request":
            self.requests.append(elapsed)
            self.request_times[event_id] = elapsed
        return event_id
