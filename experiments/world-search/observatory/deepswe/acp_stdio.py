"""Bound the local ACP transport. The disposable workspace owns remote cleanup."""
import json
import os
from queue import Empty
from select import PIPE_BUF
import selectors
import time

from capture import Collector

FRAME = 1 << 20
WIRE = 64 << 20
FRAMES = 100_000
CHUNK = 65536


class Stdio:
    """Single-reader newline JSON. Leave backpressure on the pipe between RPCs."""

    def __init__(self, process, deadline):
        self.p, self.deadline = process, deadline
        self.selector = selectors.DefaultSelector()
        for pipe in (process.stdout,process.stderr):
            self.selector.register(pipe, selectors.EVENT_READ)
        self.pending = bytearray()
        self.errors = Collector()
        self.frames = self.received = self.sent = self.peak = 0

    def _step(self, until, outgoing=None):
        left = until-time.monotonic()
        if left <= 0:
            raise Empty
        for key, mask in self.selector.select(left):
            if mask & selectors.EVENT_WRITE:
                written = os.write(key.fd,outgoing[:PIPE_BUF])
                outgoing = outgoing[written:]
                continue
            block = os.read(key.fd,CHUNK)
            if not block:
                self.selector.unregister(key.fileobj)
                key.fileobj.close()
            elif key.fileobj is self.p.stderr:
                self.errors.feed(block)
            else:
                self.received += len(block)
                self.pending.extend(block)
                self.peak = max(self.peak,len(self.pending))
                # During a blocked write we cannot hand off another incoming RPC.
                if len(self.pending)>FRAME+CHUNK:
                    raise ValueError("ACP backlog exceeded")
            if self.received+self.sent+self.errors.size>WIRE:
                raise ValueError("ACP wire limit exceeded")
        return outgoing

    def send(self, packet):
        data = json.dumps(packet).encode("utf-8")
        if len(data)>FRAME or self.sent+self.received+self.errors.size+len(data)+1>WIRE:
            raise ValueError("ACP send limit exceeded")
        until = time.monotonic()+(self.deadline[0]-time.time())
        pending = memoryview(data+b"\n")
        self.selector.register(self.p.stdin,selectors.EVENT_WRITE)
        try:
            while pending:
                rest = self._step(until,pending)
                self.sent += len(pending)-len(rest)
                pending = rest
                if self.sent+self.received+self.errors.size>WIRE:
                    raise ValueError("ACP wire limit exceeded")
        finally:
            self.selector.unregister(self.p.stdin)

    def get(self, timeout):
        until = time.monotonic()+min(timeout,self.deadline[0]-time.time())
        return self._next(until)

    def _next(self, until):
        start = 0
        while True:
            if time.monotonic()>=until:
                raise Empty
            end = self.pending.find(b"\n",start)
            if (end if end>=0 else len(self.pending))>FRAME:
                raise ValueError("ACP frame too large")
            if end>=0:
                self.frames += 1
                if self.frames>FRAMES:
                    raise ValueError("Too many ACP frames")
                msg = json.loads(self.pending[:end].decode("utf-8"))
                del self.pending[:end+1]
                if not isinstance(msg,dict) or msg.get("jsonrpc")!="2.0":
                    raise ValueError("Invalid ACP envelope")
                return msg
            if self.p.stdout.closed:
                if self.pending:
                    raise ValueError("Incomplete ACP frame")
                return None
            start = len(self.pending)
            self._step(until)

    def finish(self):
        """Close the input, drain both streams and reap the local client."""
        until = time.monotonic()+5
        self.p.stdin.close()
        if self._next(until) is not None:
            raise ValueError("Unexpected ACP traffic after close")
        while self.selector.get_map():
            self._step(until)
        return self.p.wait(timeout=max(0,until-time.monotonic()))

    def close(self, path):
        self.selector.close()
        if self.p.poll() is None:
            self.p.kill()
        self.p.wait()
        captured = self.errors.result()
        path.write_bytes(captured.head+captured.tail)
        return dict(frames=self.frames,stdout=self.received,stdin=self.sent,peak=self.peak,
                    stderr=captured.size,kept=captured.kept,digest=captured.digest,
                    drained=self.p.stdout.closed and self.p.stderr.closed,exit=self.p.returncode)
