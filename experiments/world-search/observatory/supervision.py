"""An attempt's inference stream lives in its supervisor, outside the solve process.

The trusted launcher gives the solver one end of a private socket pair. The
model client gets only the existing OpenSession or Unix inference address.
There is one counter, one reservation and one upstream stream per request.
"""
from contextlib import contextmanager
from dataclasses import asdict
import json
import os
import re
import socket
import threading
import time

from inference import Gateway, count, encode
from meter import Meter, decode_limits, require
from supply import Account


def channel():
    return socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)


def receive(sock):
    data = sock.recv(4097)
    require(len(data)<=4096, "Oversized control record")
    return data


class _Receiver(Account):
    """Only this process reads the upstream stream. Exit may race its terminator."""
    def settle(self, uid, usage, finish):
        # The store transitions only from attached to detached. If cleanup
        # won the race, confirm the still outstanding ID on the detached path.
        # Meter accepts an abort only for a specifically withdrawn stream.
        if self.store._settle(self.token,uid,usage,finish,False,withdrawn=finish=="abort"):
            return
        require(self.store._settle(self.token,uid,usage,finish,True,withdrawn=finish=="abort"),
                "Stale terminal receipt")


class Supervisor:
    """Serve one trusted solver. The launcher owns the route and hard deadline.

    Run serve in a supervisor thread with the solver's process as the only
    other holder of the control channel. Drop the launcher's copy of that end
    immediately after spawn. Admission closes on EOF. Joining serve waits for
    upstream drainage, not for the solver to return.
    """
    def __init__(self, store, journal, limits, client, upstream, deadline, *, measure=count,
                 abortable=False):
        self.store, self.journal, self.limits = store, journal, limits
        self.client, self.upstream = client, upstream
        self.deadline, self.measure = deadline, measure
        require(type(abortable) is bool and (not abortable or client=="http"),"Invalid abort route")
        self.abortable = abortable
        self.meter = self.token = None
        self.stopped = threading.Event()

    def serve(self, sock):
        with sock:
            try:
                sock.settimeout(max(.01,self.deadline-time.monotonic()))
                token = receive(sock).decode("ascii")
                require(re.fullmatch("[a-f0-9]{32}",token), "Invalid account")
                account = _Receiver(self.store,token)
                account.snapshot()  # Must belong to this provider and still be live.
                self.token = token
                self.meter = Meter(self.journal,self.limits,supply=account)
                gateway = Gateway(self.meter,self.client,self.upstream,self.deadline,self.measure,
                                  abortable=self.abortable)
                with gateway.listen() as address:
                    try:
                        # The trusted supervisor can now provision the client sandbox
                        # from this address without accepting paths from a solver.
                        self.meter.address = address
                        sock.sendall(encode(dict(address=address,limits=asdict(self.limits),
                                                 abortable=self.abortable)))
                        while time.monotonic()<self.deadline:
                            sock.settimeout(max(.01,self.deadline-time.monotonic()))
                            op = receive(sock)
                            if not op:
                                break
                            if self.abortable and op.startswith(b"withdraw "):
                                gateway.withdraw(op[9:].decode("ascii"))
                            elif op==b"stop":
                                self.meter.stop()
                            else:
                                require(op==b"status", "Unknown control request")
                            sock.sendall(encode(self.meter.status()))
                    except (ConnectionError,TimeoutError):
                        pass
                    finally:
                        self.meter.stop()
                        self.stopped.set()
                return self.meter.status()
            finally:
                self.stopped.set()


class ClientMeter:
    """Status, policy observations and cancellation only. No settlement API."""
    observe = Meter.observe

    def __init__(self, sock, account, info):
        self.sock, self.supply = sock, account
        self.address = info["address"]
        self.abortable = info.get("abortable") is True
        self.limits = decode_limits(info["limits"])
        require(self.limits.slots==account.slots, "Provider ceiling mismatch")
        self.lock = threading.Lock()

    @classmethod
    @contextmanager
    def connect(cls, fd, account):
        os.set_inheritable(fd,False)
        with socket.socket(fileno=fd) as sock:
            sock.settimeout(10)
            sock.sendall(account.token.encode("ascii"))
            yield cls(sock,account,json.loads(receive(sock)))

    def request(self, op):
        with self.lock:
            self.sock.sendall(op)
            data = receive(self.sock)
            if not data:
                raise ConnectionError("Inference supervisor closed")
            return json.loads(data)

    def status(self):
        return self.request(b"status")

    def withdraw(self, uid):
        require(self.abortable, "Provider does not support withdrawal")
        self.request(b"withdraw "+uid.encode("ascii"))

    def stop(self):
        self.request(b"stop")
