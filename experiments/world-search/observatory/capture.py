"""Bounded subprocess IO. A partial observation can never stand in for exact bytes."""
from dataclasses import dataclass
from hashlib import sha256
import os
from select import PIPE_BUF
import selectors
import subprocess
import time

from retained import Segment, Retained, BLOCK

# A stream keeps equal windows at either end. The offset space is always
# that of the original bytes, even after truncation or UTF-8 replacement.
WINDOW = 64 * 1024
EXACT = 8 * 1024 * 1024


class Incomplete(ValueError):
    """The command finished, but its output cannot be used as an exact value."""


@dataclass(frozen=True)
class Capture:
    size: int
    digest: str
    head: bytes
    tail: bytes
    middle: Retained | None = None

    def __len__(self):
        return self.size

    @property
    def kept(self):
        return len(self.head)+len(self.tail)

    @property
    def stored(self):
        return self.middle.length if self.middle else 0

    def complete(self):
        if self.size!=self.kept:
            raise Incomplete(f"Expected exact output, received {self.size} bytes, kept {self.kept}")
        return self.head+self.tail

    def ranges(self):
        if self.size==self.kept+self.stored:
            return [[0,self.size]]
        return [[0,len(self.head)+self.stored],[self.size-len(self.tail),self.size]]

    def read(self, offset, length):
        if type(offset) is not int or type(length) is not int or length<=0:
            raise ValueError("Invalid byte range")
        for start,end in self.ranges():
            if start<=offset<end:
                if self.kept==self.size:
                    return self.complete()[offset:offset+length]
                if not self.stored:
                    block = self.tail if start else self.head
                    return block[offset-start:offset-start+length]
                tail = self.size-len(self.tail)
                if offset>=tail:
                    return self.tail[offset-tail:offset-tail+length]
                # Never turn a large spill into one in-memory value. Stop at
                # the first hole, even when the tail has the requested bytes.
                stop = min(end,offset+min(length,BLOCK))
                prefix = self.head[offset:stop]
                at = offset+len(prefix)
                middle = self.middle.read(at-len(self.head),min(tail,stop)-at) if at<min(tail,stop) else b""
                return prefix+middle+self.tail[:max(0,stop-tail)]
        raise ValueError("Offset outside retained ranges")

    def excerpt(self, limit):
        if self.size<=limit:
            return self.complete().decode("utf-8","replace")
        half = limit//2
        if half<=0 or 2*half>self.kept:
            raise ValueError("Invalid excerpt size")
        head = self.read(0,half)
        tail = self.read(self.size-half,half)
        return (head.decode("utf-8","replace")+"\n[... "+str(self.size-2*half)+
                " bytes omitted ...]\n"+tail.decode("utf-8","replace"))


class Collector:
    def __init__(self, limit=WINDOW, allowance=None):
        if type(limit) is not int or limit<2 or limit%2:
            raise ValueError("Expected two equal byte windows")
        self.half = limit//2
        self.head, self.tail = bytearray(), bytearray()
        self.size, self.digest = 0, sha256()
        self.segment = Segment(allowance) if allowance else None
        self.sealed = False

    def feed(self, block):
        if self.sealed:
            raise ValueError("Completed stream")
        self.size += len(block)
        self.digest.update(block)
        prefix = min(self.half-len(self.head),len(block))
        self.head.extend(block[:prefix])
        if prefix<len(block):
            if self.segment:
                # Preserve evictions even if one read is bigger than both windows.
                excess = len(self.tail)+len(block)-prefix-self.half
                if excess>0:
                    self.segment.feed(self.tail[:excess])
                    if excess>len(self.tail):
                        self.segment.feed(block[prefix:prefix+excess-len(self.tail)])
            self.tail.extend(block[max(prefix,len(block)-self.half):])
            if len(self.tail)>self.half:
                del self.tail[:-self.half]

    def result(self):
        self.sealed = self.segment is not None
        return Capture(self.size,self.digest.hexdigest(),bytes(self.head),bytes(self.tail),
                       self.segment.finish() if self.segment else None)


def observed(value):
    """Allow small in-process effects to supply ordinary bytes."""
    if isinstance(value,Capture):
        return value
    stream = Collector()
    stream.feed(value)
    return stream.result()


def drain(process, *, data=None, limit=WINDOW, timeout=None, allowance=None):
    """Service both pipes and optional stdin without buffering a whole log.

    A timeout only terminates the local client. The workspace owner must
    still confirm physical removal before reusing its grant.
    """
    deadline = None if timeout is None else time.monotonic()+timeout
    def remaining():
        if deadline is None:
            return None
        left = deadline-time.monotonic()
        if left<=0:
            raise subprocess.TimeoutExpired(process.args,timeout)
        return left

    with process, selectors.DefaultSelector() as selector:
        try:
            stdout = Collector(limit,allowance)
            stderr = Collector(min(limit,WINDOW),allowance)
            selector.register(process.stdout,selectors.EVENT_READ,stdout)
            selector.register(process.stderr,selectors.EVENT_READ,stderr)
            if data:
                pending = memoryview(data)
                selector.register(process.stdin,selectors.EVENT_WRITE)
            elif process.stdin:
                process.stdin.close()
            while selector.get_map():
                for key,mask in selector.select(remaining()):
                    if mask & selectors.EVENT_WRITE:
                        try:
                            n = os.write(key.fd,pending[:PIPE_BUF])
                            pending = pending[n:]
                            if pending:
                                continue
                        except BrokenPipeError:
                            pass
                    else:
                        block = os.read(key.fd,65536)
                        if block:
                            key.data.feed(block)
                            continue
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
            return process.wait(timeout=remaining()),stdout.result(),stderr.result()
        except BaseException:
            process.kill()
            raise


def exact(command, *, data=None, timeout=30, limit=EXACT):
    """For metadata, public checks and patches. Never parse a truncated prefix."""
    process = subprocess.Popen(command,stdin=subprocess.PIPE if data else subprocess.DEVNULL,
                               stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    code,out,err = drain(process,data=data,timeout=timeout,limit=limit)
    if code:
        raise subprocess.CalledProcessError(code,command,output=out.head,stderr=err.head+err.tail)
    return out.complete()
