"""A solve-local append-only byte store. No file names or offsets cross the tool port."""
from tempfile import TemporaryFile
from threading import Lock

BLOCK = 65536


def size(n):
    if type(n) is not int or not 0<=n<2**63:
        raise ValueError("Invalid log byte limit")
    return n


class LogStore:
    """One anonymous file and one hard payload limit shared by all concurrent commands."""

    def __init__(self, limit):
        self.limit, self.used = size(limit), 0
        self.lock = Lock()
        self.file = None
        self.closed = False

    def command(self, requested):
        return Allowance(self,requested) if size(requested) and self.limit else None

    def status(self):
        with self.lock:
            return dict(limit=self.limit,used=self.used,remaining=self.limit-self.used)

    def check(self):
        if self.closed:
            raise ValueError("Log store closed")

    def append(self, block):
        with self.lock:
            self.check()
            if self.file is None:
                self.file = TemporaryFile(mode="w+b")
            start = self.file.seek(0,2)
            if start+len(block)>self.used or self.file.write(block)!=len(block):
                raise OSError("Could not retain output")
            return start

    def read(self, start, count):
        with self.lock:
            self.check()
            self.file.seek(start)
            data = self.file.read(count)
            if len(data)!=count:
                raise OSError("Incomplete retained output")
            return data

    def close(self):
        with self.lock:
            self.closed = True
            if self.file is not None:
                self.file.close()


class Allowance:
    """Both streams of a command draw from this cap as bytes leave the RAM windows."""

    def __init__(self, store, requested):
        self.store, self.remaining = store, requested

    def charge(self, n):
        store = self.store
        with store.lock:
            store.check()
            count = min(n,self.remaining,store.limit-store.used)
            store.used += count
            self.remaining -= count
            return count


class Segment:
    """One stream's consecutive middle bytes. Index memory scales with blocks, not writes."""

    def __init__(self, allowance):
        self.allowance = allowance
        self.offsets = []
        self.pending = bytearray()
        self.length = 0

    def flush(self):
        if self.pending:
            self.offsets.append(self.allowance.store.append(self.pending))
            self.pending.clear()

    def feed(self, evicted):
        count = self.allowance.charge(len(evicted))
        data = memoryview(evicted)[:count]
        self.length += count
        while data:
            part = data[:BLOCK-len(self.pending)]
            self.pending.extend(part)
            data = data[len(part):]
            if len(self.pending)==BLOCK:
                self.flush()

    def finish(self):
        self.flush()
        return Retained(self.allowance.store,tuple(self.offsets),self.length)


class Retained:
    def __init__(self, store, offsets, length):
        self.store, self.offsets, self.length = store, offsets, length

    def read(self, at, n):
        if not (0<=at<self.length and 0<n<=BLOCK and at+n<=self.length):
            raise ValueError("Invalid retained range")
        result = bytearray()
        while n:
            block, offset = divmod(at,BLOCK)
            count = min(n,BLOCK-offset)
            result.extend(self.store.read(self.offsets[block]+offset,count))
            at += count
            n -= count
        return bytes(result)
