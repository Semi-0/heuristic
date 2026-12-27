"""Private, per-attempt capture of the exact last-hop request and provider SSE.

Only the gateway owns this directory. The raw first line is the normalized
JSON request. The rest is the stream through the terminal data line, even
if the caller has disconnected. Keep the two separate from public replay.
"""
from hashlib import sha256
import gzip
from pathlib import Path
import threading
import time
import uuid

from meter import require

RESPONSE = 32 * 1024**2
BUDGET = 4 * 1024**3


class Archive:
    """Budget the raw bytes, including concurrent reservations, before dispatch."""
    def __init__(self, path, *, budget=BUDGET, response=RESPONSE):
        require(type(response) is int and type(budget) is int and 0<response<=budget,
                "Invalid trace limits")
        self.path = Path(path)
        self.path.mkdir(mode=0o700)
        self.free, self.response = budget, response
        self.lock = threading.Lock()

    def start(self, uid, wire):
        require(str(uuid.UUID(uid))==uid and b"\n" not in wire, "Invalid trace key or framing")
        with self.lock:
            size = len(wire)+1+self.response
            require(self.free>=size, "Provider trace capacity reached")
            # An open or write failure can leave a partial record. Keep the
            # charge in that case, and never replace a previous transcript.
            self.free -= size
        return Recording(self, uid, wire)


class Recording:
    def __init__(self, archive, uid, wire):
        self.archive, self.uid = archive, uid
        self.started = time.monotonic_ns()
        self.first = None
        self.request = len(wire)
        self.size = 0
        self.error = None
        self.terminal = False
        self.digest = sha256()
        self.file = gzip.open(archive.path/(uid+".stream.gz"),"xb",compresslevel=1)
        try:
            self.file.write(wire+b"\n")
            self.file.flush()
        except BaseException:
            self.file.close()
            raise

    def append(self, line, meter):
        if self.error:
            return
        if self.first is None:
            self.first = time.monotonic_ns()-self.started
        try:
            if self.size+len(line)>self.archive.response:
                raise OverflowError("Provider trace exceeded stream allowance")
            self.file.write(line)
            self.digest.update(line)
            self.size += len(line)
        except (OverflowError, OSError) as exc:
            # Close admission but continue reading from the provider. A
            # recording failure never creates a refund or frees a slot.
            self.error = type(exc).__name__
            meter.stop()

    def close(self, meter):
        try:
            self.file.close()
        except OSError as exc:
            self.error = type(exc).__name__
            meter.stop()
        with self.archive.lock:
            if not self.error:
                self.archive.free += self.archive.response-self.size
        meter.log("trace", self.uid, request_bytes=self.request, response_bytes=self.size,
                  response_sha256=self.digest.hexdigest(), first_ns=self.first,
                  elapsed_ns=time.monotonic_ns()-self.started, terminal=self.terminal,
                  error=self.error)
