"""An attempt owns admission. Each transport still owns its physical receipts."""
import json
from pathlib import Path
import threading
import time

from workspaces import require


class Unverified(RuntimeError):
    """The search ended without a witness."""


class Attempt:
    """One monotonic deadline for tool and model admission, including final delivery.

    The gate surrounds the transport contexts. Closing admission can happen
    from the timer thread, but only the caller can join workers and report
    settlement. A missing provider receipt remains charged after shutdown.
    """

    def __init__(self, path, meter, deadline):
        self.path, self.meter = Path(path), meter
        self.path.touch(mode=0o600, exist_ok=False)
        self.start = time.monotonic()
        self.lock = threading.RLock()
        self.reason = self.timer = None
        self.deadline = deadline
        self.done = False

    def record(self, action):
        with self.path.open("a") as out:
            out.write(json.dumps(dict(action=action, seconds=time.monotonic()-self.start,
                     limit=self.deadline-self.start, reason=self.reason,
                     balance=self.meter.status()), allow_nan=False)+"\n")

    def __enter__(self):
        self.record("opened")
        self.shorten(self.deadline)
        return self

    def shorten(self, deadline):
        """An enclosing owner may impose a tighter deadline at any point."""
        with self.lock:
            require(not self.done and not self.reason and deadline <= self.deadline,
                    "Invalid deadline extension")
            if self.timer:
                self.timer.cancel()
            self.deadline = deadline
            self.timer = threading.Timer(max(0,deadline-time.monotonic()),self.stop,("timeout",))
            self.timer.daemon = True
            self.timer.start()

    def stop(self, reason):
        with self.lock:
            if not self.done and not self.reason:
                self.reason = reason
                self.meter.stop()
                self.record("cutoff")

    def check(self):
        with self.lock:
            require(not self.done, "Attempt already closed")
            balance = self.meter.status()
            if balance["unresolved"]:
                self.stop("unconfirmed")
            elif time.monotonic() >= self.deadline:
                self.stop("timeout")
            elif balance["closed"]:
                self.stop("closed")
            if self.reason == "timeout":
                raise TimeoutError("Attempt deadline reached")
            if self.reason == "unconfirmed":
                raise ConnectionError("Missing terminal inference receipt")
            if self.reason:
                raise RuntimeError("Attempt stopped")

    def abort(self, error):
        # Capture the cause before scope teardown can obscure it.
        if self.meter.status()["unresolved"]:
            self.stop("unconfirmed")
        elif isinstance(error, TimeoutError) or time.monotonic() >= self.deadline:
            self.stop("timeout")
        elif isinstance(error, Unverified):
            self.stop("unverified")
        else:
            self.stop("error")

    def channel(self, send):
        """Check the boundary even when one effect sends several messages."""
        def guarded(op, **payload):
            self.check()
            if op=="order" and self.meter.supply is not None:
                payload["external"] = self.meter.supply.snapshot()
            result = send(op, **payload)
            self.check()
            return result
        return guarded

    def __exit__(self, kind, error, trace):
        with self.lock:
            self.timer.cancel()
            if error is not None:
                self.abort(error)
            elif time.monotonic() >= self.deadline:
                self.stop("timeout")
            self.meter.stop()
            balance = self.meter.status()
            if balance["active"] or balance["preparing"]:
                self.stop("unconfirmed")
            self.done = True
            self.record("exit")
        self.timer.join()
        if error is None:
            if self.reason == "timeout":
                raise TimeoutError("Late completion")
            require(not self.reason, "Unsettled attempt")
